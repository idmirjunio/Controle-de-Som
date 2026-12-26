from pathlib import Path
import os,sys,ctypes as C,copy,tempfile
import numpy as np
root=Path(__file__).resolve().parents[1]
src=root/'app'
sys.path.insert(0,str(src))
tmp=tempfile.TemporaryDirectory()
os.environ['SOM31_PANEL']=tmp.name+'/painel.bin'
os.environ['SOM31_CONFIG']=tmp.name+'/config'
from audio import *
lib=C.CDLL(str(root/'ferramentas/nativo/build/som31.so'))
ptr=C.c_void_p
class Descriptor(C.Structure):
    _fields_=[('id',C.c_ulong),('label',C.c_char_p),('props',C.c_int),('name',C.c_char_p),('maker',C.c_char_p),('license',C.c_char_p),('count',C.c_ulong),('ports',ptr),('names',ptr),('ranges',ptr),('impl',ptr),('create',C.CFUNCTYPE(ptr,ptr,C.c_ulong)),('connect',C.CFUNCTYPE(None,ptr,C.c_ulong,ptr)),('reset',C.CFUNCTYPE(None,ptr)),('run',C.CFUNCTYPE(None,ptr,C.c_ulong)),('adding',ptr),('gain',ptr),('deactivate',ptr),('cleanup',C.CFUNCTYPE(None,ptr))]
lib.ladspa_descriptor.restype=C.POINTER(Descriptor)
d=lib.ladspa_descriptor(0).contents
mm=panel(True)
h=d.create(C.byref(d),48000)
assert h
def render(state,f,inputs=[0],solo=-1):
    apply(mm,state,solo)
    d.reset(h)
    n=24000;t=np.arange(n)/48000
    a=np.zeros((10,n),np.float32)
    for i in inputs:a[i]=.03*np.sin(2*np.pi*f*t)
    for i in range(10):d.connect(h,i,a[i].ctypes.data)
    d.run(h,n)
    return a[6:].copy()
def pk(a):return abs(a[:,12000:]).max(axis=1)
s=defaults();s.update(swap=False,reverse=False,inverted=False)
for i in range(6):
    a=pk(render(s,1000,[i]));print('Entrada',i, a)
    assert np.argmax(a)==[0,1,2,3,0,1][i]
for f in [50,120,1000]:
    a=pk(render(s,f))
    if f==50:assert a[3]>a[0]*5
    if f==120:assert .48<a[0]/(.82*.03)<.52
    if f==1000:assert a[3]<a[0]*.001
s['mode']=1
assert pk(render(s,900,[0,1]))[2]>.01
assert pk(render(s,900,[0,1,2]))[2]<.025
assert pk(render(s,900,[0,1,2]))[2]>.024
s['mode']=0
for ci in range(4):
    ch=s['profiles'][0]['channels'][ci]
    for bi,b in enumerate(ch['bands']):
        f=b['freq']
        before=render(s,f,[0,1,2,3])
        b['gain']=-6
        after=render(s,f,[0,1,2,3])
        assert np.array_equal(np.delete(before,ci,axis=0),np.delete(after,ci,axis=0))
        ratio=pk(after)[ci]/pk(before)[ci]
        assert .48<ratio<.53,(ci,f,ratio)
        for kind in (1,2):
            b['kind']=kind
            assert np.isfinite(render(s,f,[0,1,2,3])).all()
        b['kind']=0;b['gain']=0
    ch['mute']=True;assert not render(s,120,[0,1,2,3])[ci].any()
    ch['mute']=False
    assert not np.delete(render(s,120,[0,1,2,3],ci),ci,axis=0).any()
    print('EQ isolado validado',NAMES[ci],len(ch['bands']),'bandas')
s['swap']=True
assert np.argmax(pk(render(s,1000,[2])))==3
s['mode']=1;s['profiles'][1]['channels'][0]['bands'][2]['gain']=4.5
save(s);assert s==load()
assert s['profiles'][0]['channels'][0]['bands'][2]['gain']==0
s['mode']=0
s['profiles'][0]['channels'][0]['invert']=True
assert np.array_equal(render(s,500)[0],-render(dict(defaults(),reverse=False,swap=False,inverted=False),500)[0])
s['profiles'][0]['channels'][0]['delay']=10
assert np.allclose(render(s,500)[0,480:],-render(dict(defaults(),reverse=False,swap=False,inverted=False),500)[0,:-480])
assert max(abs(render(s,120,[0,1,2,3,4,5])).ravel())<1
s=defaults()
for i in range(4):
    a=pk(render(s,75 if i==3 else 1000,[i]))
    assert np.argmax(a)==mapping(s)[i]==3-i
print('Ordem real',mapping(s))
# Limiter, stability on mid-playback edits and digital silence.
s=defaults();apply(mm,s);d.reset(h)
a=np.zeros((10,48000),np.float32)
for i in range(10):d.connect(h,i,a[i].ctypes.data)
d.run(h,48000);assert not a[6:].any()
t=np.arange(48000)/48000
a[:6]=np.sin(2*np.pi*60*t)
d.run(h,48000)
assert np.max(abs(a[6:]))<.981 and struct.unpack_from('=I',mm,12)[0]
for i in range(4):
    s['mode']=1-i%2
    for c in s['profiles'][s['mode']]['channels']:
        for b in c['bands']:b.update(gain=6,kind=i%3,q=1.4)
    apply(mm,s);d.run(h,48000)
    assert np.max(abs(a[6:]))<.981 and np.isfinite(a[6:]).all()
print('Silêncio digital, transições e limitador validados')
d.cleanup(h)
print('Filtros, perfis, polaridade, atraso, solo, silêncio, canais e crossover OK')
