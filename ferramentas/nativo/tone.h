/* Controles de faixa adicionais. Nenhuma alocação ou chamada de sistema no áudio. */
#ifndef SOM31_TONE_H
#define SOM31_TONE_H
#include <math.h>
#include <string.h>
#define TONE_SLOTS 6
typedef struct { float gain,mode; double peak[5],detect[5]; } Tone;
typedef struct { double x1,x2,y1,y2; } ToneHistory;
typedef struct {
    ToneHistory detector,filter;
    double energy;
} ToneState;
typedef struct {
    ToneState slots[TONE_SLOTS];
    ToneHistory protection[4];
} ToneChannel;
_Static_assert(sizeof(Tone)==88,"Tone ABI");
static inline double tone_section(double x,const double *b,ToneHistory *s){
    double y=b[0]*x+b[1]*s->x1+b[2]*s->x2-b[3]*s->y1-b[4]*s->y2;
    if(!isfinite(y)||fabs(y)>1e7||fabs(y)<1e-25)y=0;
    s->x2=s->x1;s->x1=x;s->y2=s->y1;s->y1=y;
    return y;
}
static inline double protect_pair(double x,const double *b,ToneHistory *s){
    return tone_section(tone_section(x,b,&s[0]),b,&s[1]);
}
static inline int has_tones(const Tone *tones){
    for(int i=0;i<TONE_SLOTS;i++)if(tones[i].gain!=0)return 1;
    return 0;
}
static inline int bass_boost(const Tone *tones){
    for(int i=0;i<TONE_SLOTS;i++)if(tones[i].mode>=2 && tones[i].gain>0)return 1;
    return 0;
}
static inline void update_tones(Tone *dest,ToneChannel *state,const Tone *src,int old_speaker,int new_speaker){
    if(old_speaker!=new_speaker || bass_boost(dest)!=bass_boost(src))
        memset(state->protection,0,sizeof(state->protection));
    for(int i=0;i<TONE_SLOTS;i++){
        if(memcmp(&dest[i],&src[i],sizeof(Tone))!=0){
            /* Preserva o detector em mudanças de ganho, se a frequência for a mesma. */
            if(memcmp(dest[i].detect,src[i].detect,sizeof(src[i].detect))!=0)
                memset(&state->slots[i],0,sizeof(ToneState));
            else
                memset(&state->slots[i].filter,0,sizeof(ToneHistory));
        }
    }
    memcpy(dest,src,TONE_SLOTS*sizeof(Tone));
}
static inline double process_tones(double x,const Tone *tones,ToneChannel *state,int speaker,int stereo){
    /* Dois biquads Butterworth em série, 24 dB/oitava. */
    static const double hp60[5]={0.99446178895819504,-1.9889235779163901,0.99446178895819504,-1.9888929058996532,0.98895424993312653};
    static const double hp150[5]={0.98621192462708218,-1.9724238492541644,0.98621192462708218,-1.9722337291952659,0.9726139693130631};
    static const double lp150[5]={9.5060029449247743e-05,0.00019012005889849549,9.5060029449247743e-05,-1.9722337291952659,0.9726139693130631};
    if(speaker==3){
        if(!stereo || bass_boost(tones))x=protect_pair(x,hp60,state->protection);
        if(stereo && bass_boost(tones))x=protect_pair(x,lp150,state->protection+2);
    } else if(stereo && bass_boost(tones))x=protect_pair(x,hp150,state->protection);
    double source=x;
    for(int i=0;i<TONE_SLOTS;i++){
        const Tone *t=&tones[i];
        if(t->gain==0)continue;
        ToneState *s=&state->slots[i];
        double wet=tone_section(x,t->peak,&s->filter);
        double mix=1.;
        if(((int)t->mode&1) && t->gain>0){
            double sample=tone_section(source,t->detect,&s->detector);
            double power=sample*sample;
            double alpha=power>s->energy?0.001041124:0.000069442;
            s->energy+=alpha*(power-s->energy);
            if(s->energy<=0.001)mix=1.;             /* -30 dBFS RMS */
            else if(s->energy>=0.0316227766)mix=0.;  /* -15 dBFS RMS */
            else mix=(-15.-10.*log10(s->energy))/15.;
        }
        x+=mix*(wet-x);
    }
    return x;
}
#endif
