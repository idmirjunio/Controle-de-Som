"""Controle de Som — filtros 3.1 e estéreo. As frequências são dadas em Hz."""
import math, os, json, struct, mmap, tempfile, copy
from pathlib import Path
import numpy as np
HOME=Path.home()
BASE=Path(__file__).resolve().parent
CONF=Path(os.environ.get('SOM31_CONFIG',HOME/'.config/som31'))
FILE=CONF/'perfis.json'
RUN=Path(os.environ.get('XDG_RUNTIME_DIR','/run/user/'+str(os.getuid())))/'som31'
PANEL=Path(os.environ.get('SOM31_PANEL',RUN/'painel.bin'))
SINK='som31.caixas'
CARD='som31.placa'
KEYS=('som31','estereo-verde','estereo-rosa','estereo-duplo')
LABELS=('3.1 — Música e Cinema','Estéreo — verde traseiro','Estéreo — rosa traseiro','Estéreo — rosa + verde')
STEREO=('verde','rosa','duplo')
FREQ=[125,250,500,1000,2000,4000,8000,12000,16000]
SUB=[25,31.5,40,50,63,80,100,125]
NAMES=['Esquerda','Direita','Central','Subwoofer']
MODES=['Música','Cinema']
TYPES=['Pico','Prateleira grave','Prateleira aguda']
TONE_NAMES=('Graves','Médios','Agudos')
TONE_DEFAULTS=(85.,1000.,6000.)
TONE_Q=.7
RATE=48000
IDENT=(1.,0.,0.,0.,0.)
FULL=[31.5,63]+FREQ
def fullbands():
    return [dict(freq=f,gain=0.,q=1.4,kind=0,on=True) for f in FULL]
def stereo_profile(reverse=True):
    return dict(link=False,flip=[False,reverse],channels=[
        dict(level=100,delay=0.,mute=False,invert=False,bypass=False,bands=fullbands()) for _ in range(2)])
def with_stereo(d):
    if 'stereo' not in d:
        d['stereo']={key:stereo_profile(bool(d['inverted'] and d['reverse'])) for key in STEREO}
    return d
def bands(i):
    return [dict(freq=f,gain=0.,q=1.4 if i!=3 else 2.5,kind=0,on=True) for f in (SUB if i==3 else FREQ)]
def profile():
    return dict(link=False,tie=True,channels=[dict(level=100,delay=0.,mute=False,invert=False,bypass=False,cut=120,bands=bands(i)) for i in range(4)])
TONE_SLOTS=6
TONE_STRUCT=struct.Struct('=2f10d')
TONE_BYTES=4*TONE_SLOTS*TONE_STRUCT.size

def physical_channels(d,route):
    """Identidades constantes do 3.1 na ordem dos pinos de cada rota."""
    if route==0:return list(range(4))
    order=mapping(d)
    physical=[order.index(i) for i in range(4)]
    return physical[:2] if route==1 else physical[2:] if route==2 else physical

def tone_profile_key(d,route):
    return STEREO[route-1] if route else ('musica','cinema')[d['mode']]

def all_profiles(d):
    return [(0,'musica',d['profiles'][0]),(0,'cinema',d['profiles'][1])]+[
        (i+1,key,d['stereo'][key]) for i,key in enumerate(STEREO)]

def tone_records(p):
    return p.get('tone_knobs',[])

def tone_limit(category,speaker):
    return 1. if category==0 and speaker!=3 else 3.

def tone_frequency(category,speaker):
    return (85. if speaker==3 else 150.) if category==0 else TONE_DEFAULTS[category]

def tone_layers(p,d,route):
    result=[]
    for speaker in physical_channels(d,route):
        records=[t for t in tone_records(p) if speaker in t['outputs']]
        totals=[sum(max(0.,t['gain']) for t in records if t['category']==k) for k in range(3)]
        layers=[]
        for t in records:
            category=t['category']
            gain=t['gain']
            if gain>0:
                gain*=min(1.,tone_limit(category,speaker)/totals[category])
            freq=tone_frequency(category,speaker) if t['auto'] else t['freq']
            layers.append(dict(gain=gain,freq=freq,q=t['q'],adaptive=t['adaptive'],category=category))
        result.append(layers)
    return result

def defaults():
    return with_stereo(dict(version=1,mode=0,swap=True,reverse=True,inverted=True,profiles=[profile(),profile()]))
def check(d):
    def verify(b):
        if not b:raise ValueError('Perfil incompleto ou com valores fora dos limites.')
    def num(v,l,h):verify(type(v) in (int,float) and l<=v<=h)
    def flags(v,*keys):
        for k in keys:verify(type(v[k])==bool)
    verify(isinstance(d,dict) and d.get('version')==1 and type(d['mode'])==int and d['mode'] in (0,1))
    flags(d,'swap','reverse','inverted')
    verify(type(d['profiles'])==list and len(d['profiles'])==2)
    with_stereo(d)
    verify(type(d['stereo'])==dict and set(d['stereo'])==set(STEREO))
    for j,p in enumerate(d['profiles']+[d['stereo'][k] for k in STEREO]):
        stereo=j>=2
        flags(p,'link')
        verify(type(p['channels'])==list and len(p['channels'])==(2 if stereo else 4))
        records=tone_records(p)
        verify(type(records)==list and len(records)<=128)
        for t in records:
            verify(type(t['category'])==int and 0<=t['category']<=2)
            num(t['gain'],-12,3);num(t['freq'],20,20000);num(t['q'],.1,16)
            flags(t,'adaptive','auto')
            verify(type(t['outputs'])==list and len(t['outputs'])<=4 and
                   all(type(i)==int and 0<=i<4 for i in t['outputs']))
        verify(all(sum(i in t['outputs'] for t in records)<=TONE_SLOTS for i in range(4)))
        if stereo:
            verify(type(p['flip'])==list and len(p['flip'])==2 and all(type(f)==bool for f in p['flip']))
        else:flags(p,'tie')
        for i,c in enumerate(p['channels']):
            num(c['level'],0,100);num(c['delay'],0,100)
            if not stereo:num(c['cut'],60,200)
            flags(c,'mute','invert','bypass')
            verify(type(c['bands'])==list and len(c['bands'])==(11 if stereo else 8 if i==3 else 9))
            for b in c['bands']:
                flags(b,'on');num(b['gain'],-12,6);num(b['freq'],20,20000);num(b['q'],.1,16)
                verify(type(b['kind'])==int and b['kind'] in (0,1,2))
        if not stereo and p['tie']:verify(len(set(c['cut'] for c in p['channels']))==1)
        if p['link']:verify(p['channels'][0]['bands']==p['channels'][1]['bands'])
    return d
def load(path=FILE):
    path=Path(path)
    if not path.exists() and path==FILE:return defaults()
    if path.stat().st_size>131072:raise ValueError('Arquivo de perfil muito grande.')
    return check(json.loads(path.read_text()))
def save(d,path=FILE):
    check(d)
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        json.dump(d,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def biquad(kind,freq,q,g=0):
    # Coeficientes normalizados, em ordem b0 b1 b2 a1 a2.
    w=2*math.pi*freq/RATE;co=math.cos(w);a=math.sin(w)/(2*q);A=10**(g/40)
    if kind=='hp':b0=b2=(1+co)/2;b1=-2*b0;a0=1+a;a1=-2*co;a2=1-a
    elif kind=='lp':b0=b2=(1-co)/2;b1=2*b0;a0=1+a;a1=-2*co;a2=1-a
    elif not g:return IDENT
    elif kind==0:b0=1+a*A;b1=-2*co;b2=1-a*A;a0=1+a/A;a1=-2*co;a2=1-a/A
    else:
        r=2*math.sqrt(A)*a;x=A+1;y=A-1
        if kind==1:
            b0=A*(x-y*co+r);b1=2*A*(y-x*co);b2=A*(x-y*co-r)
            a0=x+y*co+r;a1=-2*(y+x*co);a2=x+y*co-r
        else:
            b0=A*(x+y*co+r);b1=-2*A*(y+x*co);b2=A*(x+y*co-r)
            a0=x-y*co+r;a1=2*(y-x*co);a2=x-y*co-r
    return b0/a0,b1/a0,b2/a0,a1/a0,a2/a0
def coeffs(c,i):
    cut=biquad('lp' if i==3 else 'hp',c['cut'],2**-.5) if 'cut' in c else IDENT
    eq=[biquad(b['kind'],b['freq'],b['q'],b['gain']) if b['on'] and not c['bypass'] else IDENT for b in c['bands']]
    return [cut,cut]+eq+[IDENT]*max(0,9-len(eq))
def detector(freq,q):
    w=2*math.pi*freq/RATE;a=math.sin(w)/(2*q);co=math.cos(w)
    return a/(1+a),0.,-a/(1+a),-2*co/(1+a),(1-a)/(1+a)
def tone_parameters(p,d,route=0):
    values=bytearray()
    for layers in tone_layers(p,d,route):
        for t in layers:
            mode=int(t['adaptive']) + (2 if t['category']==0 and t['gain']>0 else 0)
            values.extend(TONE_STRUCT.pack(t['gain'],mode,
                                          *biquad(0,t['freq'],t['q'],t['gain']),*detector(t['freq'],t['q'])))
        values.extend(bytes((TONE_SLOTS-len(layers))*TONE_STRUCT.size))
    values.extend(bytes(TONE_BYTES-len(values)))
    return bytes(values)
def response(bs,freqs):
    z=np.exp((-2j*np.pi/RATE)*freqs);z2=z*z;h=np.ones_like(z)
    for b0,b1,b2,a1,a2 in bs:
        if (b0,b1,b2,a1,a2)!=IDENT:h*=(b0+b1*z+b2*z2)/(1+a1*z+a2*z2)
    return 20*np.log10(np.maximum(1e-9,abs(h)))
GRID=np.geomspace(10,23000,1536)
def margin(bs):
    return max(0.,float(np.max(response(bs[2:],GRID))))
def mapping(d):
    order=[1,0] if d['reverse'] else [0,1]
    order.extend([3,2] if d['swap'] else [2,3])
    return [i^2 if d['inverted'] else i for i in order]
def parameters(d,solo=-1):
    p=d['profiles'][d['mode']]
    vals=[d['mode'],float(d['swap']),float(d['reverse']),float(d['inverted'])]
    for i,c in enumerate(p['channels']):
        bs=coeffs(c,i)
        gain=.82*(c['level']/100)**2 * 10**(-margin(bs)/20)
        if c['mute'] or solo not in (-1,i):gain=0.
        vals.extend([-gain if c['invert'] else gain,round(48*c['delay'])])
        for b in bs:vals.extend(b)
    return struct.pack('=232d',*vals)
def stereo_parameters(p,solo=-1,route=1):
    vals=list(map(float,p['flip']))
    for i,c in enumerate(p['channels']):
        bs=coeffs(c,i)
        gain=(c['level']/100)**2*10**(-margin(bs)/20)
        if c['mute'] or solo not in (-1,i):gain=0.
        vals.extend([-gain if c['invert'] else gain,round(48*c['delay'])])
        for b in bs[2:]:vals.extend(b)
    return struct.pack('=116d',*vals)
def panel(init=False,route=0):
    path=PANEL if not route else Path(str(PANEL)+'.'+STEREO[route-1])
    if init:
        PANEL.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        os.ftruncate(fd,4096)
    else:fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW)
    try:return mmap.mmap(fd,4096)
    finally:os.close(fd)
def apply(mm,d,solo=-1,route=0):
    buf=stereo_parameters(d['stereo'][STEREO[route-1]],solo,route) if route else parameters(d,solo)
    selected=d['stereo'][STEREO[route-1]] if route else d['profiles'][d['mode']]
    tone=tone_parameters(selected,d,route)
    n=(struct.unpack_from('=I',mm,0)[0]&0x7ffffffc)+4
    struct.pack_into('=I',mm,0,n-1);mm[64:64+len(buf)]=buf;mm[64+len(buf):64+len(buf)+len(tone)]=tone
    physical=physical_channels(d,route)
    mm[4088:4092]=bytes(physical+[255]*(4-len(physical)))
    struct.pack_into('=I',mm,0,n)
def init():
    try:state=load()
    except (KeyError,TypeError,ValueError,OSError):state=defaults()
    for route in range(len(KEYS)):
        with panel(True,route) as mm:
            mm[4:64]=bytes(60)
            apply(mm,state,route=route)
if __name__=='__main__':init()
