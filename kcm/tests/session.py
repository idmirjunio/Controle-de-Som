"""Integration against the isolated PipeWire server started by bench.sh."""
from pathlib import Path
import os, json, socket, subprocess as sp, struct, time
home=Path.home()
assert str(home).startswith('/tmp/som31-native.') and os.environ['PULSE_SERVER']=='unix:'+str(home)+'/run/pulse/native'
assert os.environ.get('SOM31_TEST')=='1'
def connect():
    s=socket.socket(socket.AF_UNIX)
    s.settimeout(4)
    s.connect(str(home/'run/som31/controle.sock'))
    return s
def cmd(op,**args):
    with connect() as s:
        s.sendall(json.dumps(dict(op=op,args=args)).encode()+b'\n')
        reply=json.loads(s.makefile('rb').readline())
        assert reply['ok'],(op,reply)
def state():
    with connect() as s:
        s.sendall(b'{"op":"listen"}\n')
        return json.loads(s.makefile('rb').readline())['state']
def until(fn):
    for _ in range(60):
        if fn():return
        time.sleep(.05)
    raise RuntimeError('State did not converge')
def pactl(*args):
    return sp.check_output(['pactl',*args],text=True)
def streams(): return json.loads(pactl('--format=json','list','sink-inputs'))
def stream(name): return next((x for x in streams() if x['properties'].get('application.name')==name),{})
def vol(name):
    v=stream(name)
    return round(next(iter(v['volume'].values()))['value']/65536,3) if v else None
def multi():return struct.unpack_from('=I',Path(os.environ['SOM31_PANEL']).read_bytes(),56)[0]
ps=[]
def play(name,count=2):
    p=sp.Popen(['pacat','--playback','--client-name',name,'--stream-name','Silencio','--channels',str(count),'--rate','48000'],stdin=open('/dev/zero','rb'))
    ps.append(p)
    until(lambda: stream(name))
    return p
try:
    s=state()
    print('Audio:',s['online'],'Volumes:',[c['volume'] for c in s['channels']],flush=True)
    assert s['online'] and s['eq']['online']
    original=s['profile']['id']
    cmd('mix.duplicate',value='Bancada')
    assert state()['profile']['id']!=original
    cmd('mix.add')
    id=state()['channels'][-1]['id']
    cmd('mix.app',id=id,value='Nativo')
    cmd('mix.volume',id=id,value=.28)
    p=play('Nativo')
    until(lambda:vol('Nativo')==.28)
    cmd('mix.mute',id=id)
    until(lambda:stream('Nativo')['mute'])
    cmd('mix.volume',id=id,value=.43)
    until(lambda:not stream('Nativo')['mute'] and vol('Nativo')==.43)
    cmd('mix.enabled',value=True)
    cmd('mix.side',id=id,value='a')
    cmd('mix.cross',value=.75)
    until(lambda:vol('Nativo')==.215)
    cmd('mix.cross',value=.5)
    until(lambda:vol('Nativo')==.43)
    p.terminate();p.wait()
    until(lambda:not stream('Nativo'))
    play('Nativo')
    until(lambda:vol('Nativo')==.43)
    print("Volume, mudo, transição, novos fluxos OK",flush=True)
    cmd('eq.output',value=0)
    until(lambda: state()['eq']['output']==0)
    p=play('Multicanal',6)
    until(lambda:multi()==1)
    pactl('set-sink-input-mute',str(stream('Multicanal')['index']),'1')
    until(lambda:multi()==0)
    assert stream("Multicanal")['mute']
    p.terminate();p.wait()
    print("Detecção multicanal e mudo OK",flush=True)
    for route in [1,2,3,0]:
        cmd('eq.output',value=route)
        until(lambda:state()['eq']['output']==route)
        until(lambda:vol('Nativo')==.43)
    cmd('mix.knob',id=id,value=True,binding={'hz':125,'outputs':[0,1]})
    cmd('eq.gain',id=id,db=-4,manual=True)
    assert state()['eq']['gains'][str(id)]['db']==-4
    cmd('mix.order',id=id,value=state()['channels'][0]['id'])
    assert state()['channels'][0]['id']==id
    cmd('mix.remove',id=id)
    cmd('mix.delete',profile=state()['profile']['id'])
    cmd('mix.switch',value=original)
    assert state()['profile']['channels']==s['profile']['channels']
    print('Perfis, ganho, ordem e restauração de mixagem OK',flush=True)
finally:
    for p in ps:
        if p.poll() is None:p.terminate();p.wait()
