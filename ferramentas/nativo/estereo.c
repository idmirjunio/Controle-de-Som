// SPDX-License-Identifier: MIT
// Dois canais de programa. No perfil duplo, copiar o resultado já equalizado.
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
#include <stdio.h>
#include <limits.h>
#include "tone.h"
#define RING 8192
#define FADE 1920
#define N 11
#define PAGE_BYTES 4096
typedef struct { double gain,delay,b[N][5]; } Channel;
typedef struct { double flip[2]; Channel ch[2]; } Config;
typedef struct {
    _Atomic uint32_t seq,rate,tick,clips;
    float input[6],output[4];
    uint32_t reserved[2];
    Config cfg;
    Tone tone[4][TONE_SLOTS];
} Page;
_Static_assert(offsetof(Page,cfg)==64 && offsetof(Page,tone)==64+8*116 && sizeof(Page)<=4088,"Parâmetros do estéreo");
typedef struct {double x1,x2,y1,y2;} History;
typedef struct {Config cfg;Tone tone[4][TONE_SLOTS];ToneChannel tone_state[4];
    uint8_t physical[4];History hist[2][N];double ring[2][RING];} Bank;
typedef struct {
    float *p[6]; Page *ui;
    Bank bank[2]; int current,fade,pos,first,pairs; uint32_t seen;
} Engine;

static LADSPA_Handle create(const LADSPA_Descriptor *d,unsigned long hz){
    const char *base=getenv("SOM31_PANEL");
    char path[PATH_MAX];
    if(!base || hz!=48000)return NULL;
    int n=snprintf(path,sizeof(path),"%s.%s",base,d->Label);
    if(n<0 || (size_t)n>=sizeof(path))return NULL;
    int fd=open(path,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return NULL;
    struct stat st;
    if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_uid!=getuid()||st.st_size!=PAGE_BYTES){close(fd);return NULL;}
    Page *u=mmap(NULL,PAGE_BYTES,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);
    if(u==MAP_FAILED)return NULL;
    Engine *e=calloc(1,sizeof(*e));
    if(!e){munmap(u,PAGE_BYTES);return NULL;}
    e->ui=u;u->rate=hz;
    e->first=!strcmp(d->Label,"rosa");
    e->pairs=d->PortCount==6?2:1;
    return e;
}
static void connect_port(LADSPA_Handle h,unsigned long i,float *buf){if(i<6)((Engine*)h)->p[i]=buf;}
static void reset(LADSPA_Handle h){
    Engine *e=h;
    memset(e->bank,0,sizeof(e->bank));
    e->pos=e->fade=e->current=e->seen=0;
}
static void read_cfg(Engine *e){
    Page *u=e->ui;unsigned seq=atomic_load(&u->seq);
    if(seq==e->seen || (seq&1) || e->fade || !seq)return;
    Config c; Tone tones[4][TONE_SLOTS];uint8_t physical[4];
    memcpy(&c,&u->cfg,sizeof(c));
    memcpy(tones,u->tone,sizeof(tones));
    memcpy(physical,(uint8_t*)u+4088,4);
    atomic_thread_fence(memory_order_seq_cst);
    if(seq!=atomic_load(&u->seq))return;
    Bank *old=&e->bank[e->current], *nw=&e->bank[1-e->current];
    if(e->seen){
        memcpy(nw,old,sizeof(Bank));
        nw->cfg=c;
        for(int i=0;i<4;i++)update_tones(nw->tone[i],&nw->tone_state[i],tones[i],old->physical[i],physical[i]);
        memcpy(nw->physical,physical,4);e->fade=FADE;
    } else {old->cfg=c;memcpy(old->tone,tones,sizeof(tones));memcpy(old->physical,physical,4);}
    e->seen=seq;
}
static inline double section(double x,const double *b,History *s){
    double y=b[0]*x+b[1]*s->x1+b[2]*s->x2-b[3]*s->y1-b[4]*s->y2;
    if(!isfinite(y)||fabs(y)>1e7||fabs(y)<1e-25)y=0;
    s->x2=s->x1;s->x1=x;s->y2=s->y1;s->y1=y;
    return y;
}
static inline void sample(Bank *b,const double *input,double *out,int pos){
    for(int ch=0;ch<2;ch++){
        double x=input[ch];
        const Channel *s=&b->cfg.ch[ch];
        for(int i=0;i<N;i++)x=section(x,s->b[i],&b->hist[ch][i]);
        b->ring[ch][pos]=x;
        int del=(int)fmin(4800,fmax(0,s->delay));
        out[ch]=b->ring[ch][(pos-del)&(RING-1)]*s->gain;
    }
}
static void run(LADSPA_Handle h,unsigned long n){
    Engine *e=h;Page *u=e->ui;read_cfg(e);
    float ip[2]={0},op[2]={0};unsigned hot=0;
    for(unsigned long k=0;k<n;k++){
        double in[2],a[2],b[2]={0};
        for(int i=0;i<2;i++){
            double v=e->p[i]?e->p[i][k]:0;
            in[i]=isfinite(v)?v:0;
            ip[i]=fmaxf(ip[i],fabs(in[i]));
        }
        Bank *old=&e->bank[e->current], *next=&e->bank[1-e->current];
        sample(old,in,a,e->pos);
        if(e->fade)sample(next,in,b,e->pos);
        double t=(double)e->fade/FADE;
        for(int ch=0;ch<2;ch++){
            for(int pair=0;pair<e->pairs;pair++){
                int side=pair+e->first;
                double v=a[ch^(old->cfg.flip[side]>.5)];
                int index=pair*2+ch;
                v=process_tones(v,old->tone[index],&old->tone_state[index],old->physical[index],1);
                if(e->fade){
                    double nv=b[ch^(next->cfg.flip[side]>.5)];
                    nv=process_tones(nv,next->tone[index],&next->tone_state[index],next->physical[index],1);
                    v=v*t+nv*(1-t);
                }
                if(!isfinite(v))v=0;
                // A configuração neutra mantém as amostras de entrada sem atenuação.
                if(fabs(v)>.88 && (has_tones(old->tone[index]) || (e->fade && has_tones(next->tone[index])))){
                    hot=1;v=copysign(.88+.10*tanh((fabs(v)-.88)/.10),v);
                } else if(fabs(v)>1){hot=1;v=copysign(1,v);}
                int program=ch^(old->cfg.flip[side]>.5);
                op[program]=fmaxf(op[program],fabs(v));
                float *p=e->p[2+pair*2+ch];if(p)p[k]=(float)v;
            }
        }
        if(e->fade && !--e->fade)e->current=1-e->current;
        e->pos=(e->pos+1)&(RING-1);
    }
    double decay=exp(-(double)n/10500.);
    for(int i=0;i<2;i++){
        u->input[i]=fmax(ip[i],u->input[i]*decay);
        u->output[i]=fmax(op[i],u->output[i]*decay);
    }
    if(hot)u->clips++;
    u->tick++;
}
static void cleanup(LADSPA_Handle h){Engine *e=h;munmap(e->ui,PAGE_BYTES);free(e);}
static const char *const names[]={"FL","FR","L","R","L2","R2"};
static const LADSPA_PortDescriptor ports[]={9,9,10,10,10,10};
static const LADSPA_PortRangeHint hints[6]={{0}};
#define ROUTE(id,label,title,n) { .UniqueID=id,.Label=label,.Properties=LADSPA_PROPERTY_INPLACE_BROKEN, \
    .Name=title,.Maker="Controle de Som",.Copyright="MIT",.PortCount=n,.PortDescriptors=ports, \
    .PortNames=names,.PortRangeHints=hints,.instantiate=create,.connect_port=connect_port, \
    .activate=reset,.run=run,.cleanup=cleanup }
static const LADSPA_Descriptor desc[]={
    ROUTE(940318,"verde","Estéreo verde",4),
    ROUTE(940319,"rosa","Estéreo rosa",4),
    ROUTE(940320,"duplo","Estéreo nas duas portas",6)
};
const LADSPA_Descriptor *ladspa_descriptor(unsigned long i){return i<3?&desc[i]:NULL;}
