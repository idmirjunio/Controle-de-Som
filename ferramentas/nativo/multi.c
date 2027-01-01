// SPDX-License-Identifier: MIT
// One independent signal path per port. All storage is allocated at setup.
#include <ladspa.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include "tone.h"

#define RING 8192
#define FADE 1920
typedef struct {
    MultiChannel cfg;
    ToneChannel tone;
    ToneHistory history[11];
    double ring[RING];
} Bank;

typedef struct {
    MultiPanel *panel;
    float *ports[2*SOM31_MAX_CHANNELS];
    unsigned count, pos, current, fade, seen;
    MultiChannel pending[SOM31_MAX_CHANNELS];
    Bank banks[];
} Engine;

static LADSPA_Handle create(const LADSPA_Descriptor *d, unsigned long rate) {
    const char *base = getenv("SOM31_PANEL");
    char path[PATH_MAX];
    if (!base || rate != 48000) return NULL;
    int n = snprintf(path, sizeof path, "%s.multi", base);
    if (n < 0 || (size_t)n >= sizeof path) return NULL;
    int fd = open(path, O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if (fd < 0) return NULL;
    struct stat st;
    MultiPanel *p = MAP_FAILED;
    if (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid == getuid() && st.st_size == sizeof *p)
        p = mmap(NULL,sizeof *p,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    close(fd);
    if (p == MAP_FAILED) return NULL;
    unsigned count = d->PortCount / 2;
    Engine *e = NULL;
    if (p->version == SOM31_MULTI_VERSION && p->count == count)
        e = calloc(1,sizeof *e + 2*count*sizeof(Bank));
    if (!e) { munmap(p,sizeof *p); return NULL; }
    e->count = count;
    e->panel = p;
    p->rate = rate;
    return e;
}

static void connect_port(LADSPA_Handle h, unsigned long i, float *buf) {
    Engine *e = h;
    if (i < 2*e->count) e->ports[i] = buf;
}

static void activate(LADSPA_Handle h) {
    Engine *e = h;
    memset(e->banks,0,2*e->count*sizeof(Bank));
    e->pos = e->current = e->fade = e->seen = 0;
}

static void read_cfg(Engine *e) {
    MultiPanel *p = e->panel;
    unsigned seq = __atomic_load_n(&p->seq,__ATOMIC_ACQUIRE);
    if (seq == e->seen || !seq || (seq&1) || e->fade) return;
    memcpy(e->pending,p->channels,e->count*sizeof(MultiChannel));
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    if (seq != __atomic_load_n(&p->seq,__ATOMIC_RELAXED)) return;
    for (unsigned i=0; i<e->count; ++i) {
        Bank *old = &e->banks[e->current+i];
        Bank *next = &e->banks[e->count-e->current+i];
        MultiChannel *c = &e->pending[i];
        if (!e->seen) { old->cfg = *c; continue; }
        *next = *old;
        update_tones(next->cfg.tones,&next->tone,c->tones,old->cfg.lfe,c->lfe);
        next->cfg = *c;
    }
    if (e->seen) e->fade = FADE;
    e->seen = seq;
}

static inline double sample(Bank *b, double x, unsigned pos) {
    const MultiChannel *c = &b->cfg;
    for (int j=0; j<11; ++j) x = tone_section(x,c->b[j],&b->history[j]);
    b->ring[pos] = x;
    x = b->ring[(pos-(unsigned)c->delay)&(RING-1)] * c->gain;
    return process_tones(x,c->tones,&b->tone,c->lfe ? 3 : 0,1);
}

static void run(LADSPA_Handle h, unsigned long n) {
    Engine *e = h;
    MultiPanel *p = e->panel;
    float peaks[SOM31_MAX_CHANNELS] = {0};
    int hot = 0;
    read_cfg(e);
    for (unsigned long k=0; k<n; ++k) {
        for (unsigned i=0; i<e->count; ++i) {
            double x = e->ports[i] ? e->ports[i][k] : 0;
            if (!isfinite(x)) x = 0;
            Bank *old = &e->banks[e->current+i];
            double y = sample(old,x,e->pos);
            if (e->fade) {
                Bank *next = &e->banks[e->count-e->current+i];
                double t = (double)e->fade/FADE;
                y = y*t + sample(next,x,e->pos)*(1-t);
            }
            if (!isfinite(y)) y = 0;
            if (fabs(y) > .88) {
                hot = 1;
                y = copysign(.88+.10*tanh((fabs(y)-.88)/.10),y);
            }
            peaks[i] = fmaxf(peaks[i],fabs(y));
            if (e->ports[e->count+i]) e->ports[e->count+i][k] = y;
        }
        if (e->fade && !--e->fade) e->current = e->count-e->current;
        e->pos = (e->pos+1)&(RING-1);
    }
    double decay = exp(-(double)n/10500.);
    for (unsigned i=0; i<e->count; ++i)
        p->output[i] = fmax(peaks[i],p->output[i]*decay);
    if (hot) __atomic_fetch_add(&p->clips,1,__ATOMIC_RELAXED);
    __atomic_fetch_add(&p->tick,1,__ATOMIC_RELEASE);
}

static void cleanup(LADSPA_Handle h) {
    Engine *e = h;
    munmap(e->panel,sizeof(MultiPanel));
    free(e);
}

// LADSPA port counts are immutable. Expose one descriptor per supported width.
static LADSPA_Descriptor descriptors[SOM31_MAX_CHANNELS];
static LADSPA_PortDescriptor ports[2*SOM31_MAX_CHANNELS];
static LADSPA_PortRangeHint hints[2*SOM31_MAX_CHANNELS];
static char labels[SOM31_MAX_CHANNELS][16], names[2*SOM31_MAX_CHANNELS][12];
static const char *port_names[SOM31_MAX_CHANNELS][2*SOM31_MAX_CHANNELS];

__attribute__((constructor)) static void init_descriptors(void) {
    for (unsigned i=0; i<SOM31_MAX_CHANNELS; ++i) {
        unsigned n = i+1;
        snprintf(labels[i],sizeof labels[i],"multi%u",n);
        snprintf(names[i],sizeof names[i],"In%u",n);
        snprintf(names[i+SOM31_MAX_CHANNELS],sizeof names[i],"Out%u",n);
        ports[i] = LADSPA_PORT_INPUT|LADSPA_PORT_AUDIO;
        ports[i+SOM31_MAX_CHANNELS] = LADSPA_PORT_OUTPUT|LADSPA_PORT_AUDIO;
        for (unsigned j=0; j<n; ++j) {
            port_names[i][j] = names[j];
            port_names[i][n+j] = names[SOM31_MAX_CHANNELS+j];
        }
        descriptors[i] = (LADSPA_Descriptor){
            .UniqueID=940321+i,.Label=labels[i],.Name=labels[i],.Maker="Controle de Som",
            .Copyright="MIT",.Properties=LADSPA_PROPERTY_INPLACE_BROKEN,.PortCount=2*n,
            .PortDescriptors=ports+SOM31_MAX_CHANNELS-n,.PortNames=port_names[i],
            .PortRangeHints=hints,.instantiate=create,.connect_port=connect_port,
            .activate=activate,.run=run,.cleanup=cleanup
        };
    }
}

const LADSPA_Descriptor *ladspa_descriptor(unsigned long i) {
    return i < SOM31_MAX_CHANNELS ? descriptors+i : NULL;
}
