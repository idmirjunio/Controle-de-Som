// Som 3.1 — filtro LADSPA executado no PipeWire. Sem chamadas de sistema no processamento.
#include <ladspa.h>
#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include "tone.h"
#define RING 8192
#define FADE 1920
#define COUNT 11
typedef struct { double gain, delay, b[COUNT][5]; } Settings;
typedef struct { double cinema,swap,reverse,inverted; Settings ch[4]; } Preset;
typedef struct {
    _Atomic uint32_t seq,rate,tick,clips;
    float in[6],out[4];
    _Atomic uint32_t multi,testing;
    Preset preset;
    Tone tone[4][TONE_SLOTS];
} Panel;
_Static_assert(offsetof(Panel,preset)==64 && offsetof(Panel,tone)==64+232*8 && sizeof(Panel)<=4088,"Layout");
typedef struct {double x1,x2,y1,y2;} Hist;
typedef struct { Preset cfg; Tone tone[4][TONE_SLOTS]; ToneChannel tone_state[4];
    Hist hist[4][COUNT]; double ring[4][RING]; } Bank;
typedef struct {
    float *p[10]; Panel *ui;
    Bank bank[2]; int current,fade,pos; uint32_t seen;
    double center;
    int hold;
} Engine;
static LADSPA_Handle create(const LADSPA_Descriptor *d,unsigned long hz){
    (void)d;
    const char *path=getenv("SOM31_PANEL");
    if(!path || hz!=48000)return NULL;
    int f=open(path,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if(f<0)return NULL;
    struct stat s;
    if(fstat(f,&s)||!S_ISREG(s.st_mode)||s.st_uid!=getuid()||s.st_size!=4096){close(f);return NULL;}
    Panel *u=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,f,0);close(f);
    if(u==MAP_FAILED)return NULL;
    Engine *e=calloc(1,sizeof(*e));
    if(!e){munmap(u,4096);return NULL;}
    e->ui=u;u->rate=hz;
    return e;
}
static void connect_port(LADSPA_Handle h,unsigned long i,float *buf){if(i<10)((Engine*)h)->p[i]=buf;}
static void reset(LADSPA_Handle h){
    Engine *e=h;
    memset(e->bank,0,sizeof(e->bank));
    e->pos=e->fade=e->current=e->seen=e->hold=0;e->center=0;
}
static void read_cfg(Engine *e){
    Panel *u=e->ui;unsigned seq=atomic_load(&u->seq);
    if(seq==e->seen || (seq&1) || e->fade || !seq)return;
    Preset c; Tone tones[4][TONE_SLOTS];
    memcpy(&c,&u->preset,sizeof(c));
    memcpy(tones,u->tone,sizeof(tones));
    atomic_thread_fence(memory_order_seq_cst);
    if(seq!=atomic_load(&u->seq))return;
    Bank *old=&e->bank[e->current], *nw=&e->bank[1-e->current];
    if(e->seen){
        memcpy(nw,old,sizeof(Bank));
        nw->cfg=c;
        for(int i=0;i<4;i++)update_tones(nw->tone[i],&nw->tone_state[i],tones[i],i,i);
        e->fade=FADE;
    } else {old->cfg=c;memcpy(old->tone,tones,sizeof(tones));}
    e->seen=seq;
}
static inline double section(double x, const double *b, Hist *s){
    double y=b[0]*x+b[1]*s->x1+b[2]*s->x2-b[3]*s->y1-b[4]*s->y2;
    if(!isfinite(y)||fabs(y)>1e7)y=0;
    if(fabs(y)<1e-25)y=0;
    s->x2=s->x1;s->x1=x;s->y2=s->y1;s->y1=y;
    return y;
}
static inline void process(Bank *b,const double *in,double *out,int pos,double center){
    const Preset *p=&b->cfg;
    double l=in[0]+.70710678*in[4], r=in[1]+.70710678*in[5];
    // Le graves antes dos EQs. O centro sintetizado não é somado duas vezes ao sub.
    double src[4]={l,r,in[2]+.25*p->cinema*center*(in[0]+in[1]),
        .5*(l+r)+.5*in[2]+in[3]};
    for(int c=0;c<4;c++){
        double x=src[c];
        const Settings *s=&p->ch[c];
        for(int i=0;i<COUNT;i++)x=section(x,s->b[i],&b->hist[c][i]);
        x=process_tones(x,b->tone[c],&b->tone_state[c],c,0);
        b->ring[c][pos]=x;
        int del=(int)fmin(4800,fmax(0,s->delay));
        int target=c;
        if((c>1 && p->swap>.5)||(c<2 && p->reverse>.5))target^=1;
        if(p->inverted>.5)target^=2;
        out[target]=b->ring[c][(pos-del)&(RING-1)]*s->gain;
    }
}
static void run(LADSPA_Handle h,unsigned long n){
    Engine *e=h; Panel *u=e->ui;read_cfg(e);
    float inpk[6]={0},outpk[4]={0};unsigned hot=0;
    int multi=u->multi,testing=u->testing;
    for(unsigned long k=0;k<n;k++){
        double in[6],a[4],b[4];
        for(int j=0;j<6;j++){
            double x=e->p[j]?e->p[j][k]:0;
            in[j]=isfinite(x)?x:0;
            if(fabs(in[j])>inpk[j])inpk[j]=fabs(in[j]);
        }
        if(multi || fabs(in[2])+fabs(in[3])+fabs(in[4])+fabs(in[5])>1e-8)e->hold=24000;
        if(e->hold)e->hold--;
        double target=(e->hold||testing)?0.0:1.0;
        e->center+=(target-e->center)*.003;
        process(&e->bank[e->current],in,a,e->pos,e->center);
        if(e->fade){
            process(&e->bank[1-e->current],in,b,e->pos,e->center);
            double t=(double)e->fade/FADE;
            for(int j=0;j<4;j++)a[j]=t*a[j]+(1-t)*b[j];
            if(!--e->fade)e->current=1-e->current;
        }
        for(int j=0;j<4;j++){
            double v=isfinite(a[j])?a[j]:0;
            if(fabs(v)>.88){
                hot=1;
                v=copysign(.88+.10*tanh((fabs(v)-.88)/.10),v);
            }
            if(fabs(v)>outpk[j])outpk[j]=fabs(v);
            if(e->p[j+6])e->p[j+6][k]=(float)v;
        }
        e->pos=(e->pos+1)&(RING-1);
    }
    double decay=exp(-(double)n/10500.);
    for(int i=0;i<6;i++)u->in[i]=fmax(inpk[i],u->in[i]*decay);
    for(int i=0;i<4;i++)u->out[i]=fmax(outpk[i],u->out[i]*decay);
    if(hot)u->clips++;
    u->tick++;
}
static void cleanup(LADSPA_Handle h){ Engine *e=h;munmap(e->ui,4096);free(e); }
static const char *const names[]={"FL","FR","FC","LFE","RL","RR","Esquerda","Direita","Rosa1","Rosa2"};
static const LADSPA_PortDescriptor ports[]={9,9,9,9,9,9,10,10,10,10};
static const LADSPA_PortRangeHint hints[10]={{0}};
static const LADSPA_Descriptor desc={
    .UniqueID=940317,.Label="som31",.Properties=LADSPA_PROPERTY_INPLACE_BROKEN,
    .Name="Controle de Som 3.1",.Maker="Som 3.1",.Copyright="MIT",
    .PortCount=10,.PortDescriptors=ports,.PortNames=names,.PortRangeHints=hints,
    .instantiate=create,.connect_port=connect_port,.activate=reset,.run=run,.cleanup=cleanup};
const LADSPA_Descriptor *ladspa_descriptor(unsigned long i){return i==0?&desc:NULL;}
