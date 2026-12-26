"""Teste das combinações de faixa e modo nos filtros LADSPA reais."""
from pathlib import Path
import ctypes as C, sys, os, copy, tempfile
import numpy as np
root=Path(__file__).resolve().parents[1]
src=root/'app'
sys.path.insert(0,str(src))
tmp=tempfile.TemporaryDirectory()
os.environ['SOM31_PANEL']=tmp.name+'/painel.bin'
os.environ['SOM31_CONFIG']=tmp.name+'/config'
from audio import *
ptr=C.c_void_p
class Descriptor(C.Structure):
    _fields_=[('id',C.c_ulong),('label',C.c_char_p),('props',C.c_int),('name',C.c_char_p),
      ('maker',C.c_char_p),('license',C.c_char_p),('count',C.c_ulong),('ports',ptr),('names',ptr),
      ('ranges',ptr),('impl',ptr),('create',C.CFUNCTYPE(ptr,ptr,C.c_ulong)),
      ('connect',C.CFUNCTYPE(None,ptr,C.c_ulong,ptr)),('reset',C.CFUNCTYPE(None,ptr)),
      ('run',C.CFUNCTYPE(None,ptr,C.c_ulong)),('adding',ptr),('gain',ptr),('deactivate',ptr),
      ('cleanup',C.CFUNCTYPE(None,ptr))]
state=defaults()
init()
build=root/'ferramentas/nativo/build'
libs=[C.CDLL(str(build/name)) for name in ('som31.so','som31st.so')]
for lib in libs:lib.ladspa_descriptor.restype=C.POINTER(Descriptor)
descs=[libs[0].ladspa_descriptor(0).contents]+[libs[1].ladspa_descriptor(i).contents for i in range(3)]
def selected(d,route):
    return d['profiles'][d['mode']] if not route else d['stereo'][STEREO[route-1]]
def render(d,route,f,amp,input_index=0):
    with panel(route=route) as mm:
        apply(mm,d,route=route)
        desc=descs[route]
        h=desc.create(C.byref(desc),48000)
        assert h
        n=72000
        inputs=6 if route==0 else 2
        t=np.arange(n)/RATE
        a=np.zeros((desc.count,n),np.float32)
        a[input_index]=amp*np.sin(2*np.pi*f*t)
        if route:a[1-input_index]=a[input_index]
        for i in range(desc.count):desc.connect(h,i,a[i].ctypes.data)
        desc.reset(h);desc.run(h,n);desc.cleanup(h)
        return a[inputs:,n//2:].copy()
def rms(a):return np.sqrt(np.mean(a.astype(np.float64)**2,axis=1))
def layer(category,speaker,gain,adaptive,exacts=None):
    return dict(category=category,outputs=[speaker],gain=gain,adaptive=adaptive,auto=exacts is None,
                freq=exacts or TONE_DEFAULTS[category],q=.7)
for route in range(4):
    neutral=copy.deepcopy(state)
    speakers=physical_channels(neutral,route)
    for speaker in speakers:
        idx=mapping(neutral)[speaker] if route==0 else speakers.index(speaker)
        for category in range(3):
            # 3.1 sub only receives the bass range; other bands tested on all full range outputs.
            if not route and speaker==3 and category:continue
            if not route and speaker==2:
                neutral['mode']=1
            f=tone_frequency(category,speaker)
            input_index=speaker if not route else 0
            fixed=copy.deepcopy(neutral)
            selected(fixed,route)['tone_knobs']=[layer(category,speaker,tone_limit(category,speaker),False)]
            dyn=copy.deepcopy(fixed)
            selected(dyn,route)['tone_knobs'][0]['adaptive']=True
            f0=rms(render(fixed,route,f,.020,input_index))
            a0=rms(render(dyn,route,f,.020,input_index))
            f1=rms(render(fixed,route,f,.65,input_index))
            a1=rms(render(dyn,route,f,.65,input_index))
            assert f0[idx]>.0001,(route,speaker,category,f0)
            assert .98 < a0[idx]/f0[idx] < 1.02,(route,speaker,category,a0,f0)
            assert a1[idx]<f1[idx]*(.99 if category==0 and speaker!=3 else .96),(route,speaker,category,a1,f1)
            assert np.array_equal(np.delete(f1,idx),np.delete(a1,idx))
            cut=copy.deepcopy(dyn);selected(cut,route)['tone_knobs'][0]['gain']=-6.
            fixedcut=copy.deepcopy(cut);selected(fixedcut,route)['tone_knobs'][0]['adaptive']=False
            assert np.array_equal(render(cut,route,f,.20,input_index),render(fixedcut,route,f,.20,input_index))
    print('OK rota',route,'saídas físicas',speakers)
# Dois ganhos simultâneos da mesma faixa são preservados e repartem o limite.
p=state['profiles'][0]
p['tone_knobs']=[layer(0,3,3.,True),layer(0,3,3.,False,95)]
layers=tone_layers(p,state,0)[3]
assert len(layers)==2 and sum(t['gain'] for t in layers)==3.
assert len(tone_parameters(p,state,0))==TONE_BYTES==2112
assert 64+232*8+TONE_BYTES<4088
save(state);assert load()==state
print('OK: bandas simultâneas, limite, parâmetros e persistência')
