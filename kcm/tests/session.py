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
def linked(name):
    eq=state()['eq']
    return (eq['online'] and eq['device']==name and
            pactl('get-default-sink').strip()==name and
            'som31.dsp:output_FL\n  |-> '+name+':playback_FL' in sp.check_output(['pw-link','-l'],text=True))
def streams(): return json.loads(pactl('--format=json','list','sink-inputs'))
def stream(name): return next((x for x in streams() if x['properties'].get('application.name')==name),{})
def vol(name):
    v=stream(name)
    return round(next(iter(v['volume'].values()))['value']/65536,3) if v else None
def multi():return struct.unpack_from('=I',Path(os.environ['SOM31_PANEL']).read_bytes(),56)[0]
def check_playback():
    # A link alone does not prove Pulse acknowledged stream creation. Send
    # 200 ms of silence and require both the drain and the DSP to progress.
    suffix={0:'',1:'.verde',4:'.multi'}[state()['eq']['output']]
    panel=Path(os.environ['SOM31_PANEL']+suffix)
    def ticks():return struct.unpack_from('=I',panel.read_bytes(),8)[0]
    before=ticks()
    sp.run(['pacat','--playback','--client-name=Google Chrome','--stream-name=Playback',
            '--format=float32le','--rate=48000','--channels=2','--latency-msec=30'],
           input=bytes(9600*2*4),timeout=4,check=True)
    assert ticks()!=before, 'O áudio não passou pelo equalizador'
def check_aux():
    # Record after the filter, including the mapping at both PipeWire nodes.
    import array, math
    raw=['--format=float32le','--rate=48000','--latency-msec=30']
    aux=['--channels=4','--channel-map=aux0,aux1,aux2,aux3']
    def record(values):
        data=array.array('f',(v*math.sin(i*math.pi/24) for i in range(14400) for v in values))
        with (home/'aux.raw').open('wb') as out:
            recorder=sp.Popen(['pw-record','--target','0','--properties','{ node.name=probe }',
                '--raw','--format=f32','--latency=256','--channels=4','--channel-map=AUX0,AUX1,AUX2,AUX3','-'],stdout=out)
            try:
                until(lambda:'probe:input_AUX3' in sp.check_output(['pw-link','-i'],text=True))
                for i in range(4):
                    sp.check_call(['pw-link',f'aux4:monitor_AUX{i}',f'probe:input_AUX{i}'])
                sp.run(['pacat','--playback',*raw,*(aux if len(values)==4 else ['--channels=2'])],
                       input=data.tobytes(),timeout=4,check=True)
                time.sleep(.15)
            finally:
                recorder.terminate()
                recorder.wait(timeout=3)
        samples=array.array('f',(home/'aux.raw').read_bytes())
        # Compare steady peaks after the 40 ms transition.
        start=next((i//4 for i,x in enumerate(samples) if abs(x)>1e-5),0)+4800
        return [max(map(abs,samples[start*4+i:(start+4800)*4:4]),default=0) for i in range(4)]
    cmd('eq.restore')
    stereo=record([.1,.2])
    native=record([.1,.2,.3,.4])
    print('AUX / estéreo e quatro canais:',stereo,native,flush=True)
    assert stereo[0]>.0001 and abs(stereo[1]/stereo[0]-2)<.05 and max(stereo[2:])<1e-6,stereo
    assert native[0]>.0001 and all(abs(v/native[0]-i-1)<.05 for i,v in enumerate(native)),native
    for selected in range(4):
        cmd('eq.select',value=selected)
        cmd('eq.band',band=5,field='gain',value=-6)
        after=record([.1,.2,.3,.4])
        assert all(abs(after[i]/native[i]-1)<.01 for i in range(4) if i!=selected),after
        assert .48<after[selected]/native[selected]<.53,after
        cmd('eq.flat')
    cmd('eq.restore')
    if os.environ.get('SOM31_PREVIEW_AUX'):
        eq=state()['eq']
        cmd('eq.rename',mapKey=eq['mapKey'],position='AUX3',value='Retorno DJ')
        renamed=state()['eq']
        assert renamed['names'][3]=='Retorno DJ' and renamed['positions']==eq['positions']
        for width in (610,946):
            shots=Path(os.environ['SHOTS'])/f'aux-{width}'
            shots.mkdir(exist_ok=True)
            sp.run(['build/bin/preview'],env=dict(os.environ,PREVIEW_WIDTH=str(width),SHOTS=str(shots)),
                   timeout=15,check=True)
ps=[]
def play(name,count=2):
    p=sp.Popen(['pacat','--playback','--client-name',name,'--stream-name','Silencio','--channels',str(count),'--rate','48000'],stdin=open('/dev/zero','rb'))
    ps.append(p)
    until(lambda: stream(name))
    return p
try:
    s=state()
    print('Audio:',s['online'],'Volumes:',[c['volume'] for c in s['channels']],flush=True)
    assert s['online'] and s['eq']['online'],s['eq']['layout']
    assert {d['name'] for d in s['devices'] if d['kind']=='sink'}=={'virtual','fone'}
    assert 'som31.placa' not in pactl('list','short','cards')
    assert linked('virtual') and s['eq']['layout']=='3.1'
    check_playback()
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
    p=play('Multicanal',6)
    until(lambda:multi()==1)
    pactl('set-sink-input-mute',str(stream('Multicanal')['index']),'1')
    until(lambda:multi()==0)
    assert stream("Multicanal")['mute']
    p.terminate();p.wait()
    print("Detecção multicanal e mudo OK",flush=True)
    for name in ['fone','virtual']:
        pactl('set-default-sink',name)
        until(lambda: linked(name))
        until(lambda:vol('Nativo')==.43)
        assert state()['eq']['output']==int(name=='fone')
        sinks={row.split()[1]:int(row.split()[0]) for row in pactl('list','short','sinks').splitlines()}
        assert set(sinks)=={'fone','virtual','som31.eq'}
        assert {d['name'] for d in state()['devices'] if d['kind']=='sink'}=={'fone','virtual'}
        assert 'sink:som31.eq' not in state()['levels']
        until(lambda:stream('Nativo').get('sink')==sinks['som31.eq'])
        assert 'som31.eq:playback_FL' in sp.check_output(['pw-link','-l'],text=True)
        check_playback()
    print('Troca de saída e reprodução Pulse pelo filtro em estéreo e 3.1 OK',flush=True)
    cmd('mix.knob',id=id,value=True,binding={'hz':125,'outputs':[0,1]})
    cmd('eq.gain',id=id,db=-4,manual=True)
    assert state()['eq']['gains'][str(id)]['db']==-4
    cmd('mix.order',id=id,value=state()['channels'][0]['id'])
    assert state()['channels'][0]['id']==id
    cmd('mix.remove',id=id)
    for channel in state()['channels']:
        if channel.get('master'):cmd('mix.master',id=channel['id'],value=False)
    cmd('mix.add')
    master=state()['channels'][-1]['id']
    cmd('mix.master',id=master,value=True)
    assert state()['channels'][-1]['master']
    cmd('mix.volume',id=master,value=.36)
    until(lambda: abs(state()['levels']['sink:virtual']['volume']-.36)<.001)
    cmd('audio.control',action='dev:volume:sink:fone:',value=.62)
    cmd('audio.control',action='dev:select:sink:fone:')
    until(lambda: state()['levels']['sink:fone']['defaultDevice'] and
          abs(state()['channels'][-1]['volume']-.62)<.001)
    cmd('mix.mute',id=master)
    until(lambda: state()['levels']['sink:fone']['muted'])
    cmd('audio.control',action='dev:mute:sink:fone:')
    until(lambda: not state()['channels'][-1]['muted'])
    cmd('audio.control',action='dev:volume:sink:fone:front-left',value=.24)
    until(lambda: abs(state()['levels']['sink:fone']['channels'][0]-.24)<.001)
    cmd('audio.control',action='dev:mute:sink:fone:front-left')
    until(lambda: state()['levels']['sink:fone']['channels'][0]==0)
    cmd('audio.control',action='dev:mute:sink:fone:front-left')
    until(lambda: abs(state()['levels']['sink:fone']['channels'][0]-.24)<.001)
    assert abs(state()['levels']['sink:fone']['channels'][1]-.62)<.001
    cmd('audio.control',action='dev:select:sink:virtual:')
    until(lambda: abs(state()['channels'][-1]['volume']-.36)<.001)
    cmd('mix.volume',id=master,value=s['levels']['sink:virtual']['volume'])
    until(lambda: abs(state()['levels']['sink:virtual']['volume']-s['levels']['sink:virtual']['volume'])<.001)
    cmd('mix.master',id=master,value=False)
    cmd('mix.remove',id=master)
    print('Master, saída padrão e edição dos canais de áudio OK',flush=True)
    cmd('mix.delete',profile=state()['profile']['id'])
    cmd('mix.switch',value=original)
    assert state()['profile']['channels']==s['profile']['channels']
    print('Perfis, ganho, ordem e restauração de mixagem OK',flush=True)
    node=next(x['id'] for x in json.loads(sp.check_output(['pw-dump'])) if x.get('info',{}).get('props',{}).get('node.name')=='virtual' and x['type']=='PipeWire:Interface:Node')
    sp.check_call(['pw-cli','destroy',str(node)])
    until(lambda: linked('fone'))
    assert 'sink:virtual' not in state()['levels']
    print('Reconexão após remoção do destino OK',flush=True)
    for name,positions in [
        ('mono','MONO'), ('aux4','AUX0 AUX1 AUX2 AUX3'), ('quad','FL FR RL RR'),
        ('twoone','FL FR LFE'), ('fiveone','FL FR RL RR FC LFE'),
        ('sevenone','FL FR FC LFE RL RR SL SR'), ('auxpair','AUX0 AUX1'),
        ('wide',' '.join('AUX'+str(i) for i in range(32)))]:
        sp.check_call(['pw-cli','create-node','adapter',
            '{ factory.name=support.null-audio-sink node.name='+name+
            ' media.class=Audio/Sink audio.position=[ '+positions+' ] object.linger=true }'])
        until(lambda:'sink:'+name in state()['levels'])
        pactl('set-default-sink',name)
        until(lambda:state()['eq']['device']==name and state()['eq']['online'])
        eq=state()['eq']
        assert eq['positions']==positions.split(),eq['positions']
        assert len(eq['profile']['channels'])==len(positions.split())
        links=sp.check_output(['pw-link','-l'],text=True)
        for ch in positions.split():
            assert 'som31.dsp:output_'+ch+'\n  |-> '+name+':playback_'+ch in links,links
        check_playback()
        if name=='aux4': check_aux()
        print('Filtro ativo:',name,positions,flush=True)
    pactl('set-default-sink','fone')
    until(lambda:linked('fone'))
    pactl('set-default-sink','som31.eq')
    until(lambda:pactl('get-default-sink').strip()=='som31.eq')
    check_playback()
    assert state()['eq']['device']=='fone'
    pactl('set-default-sink','fone')
    until(lambda:linked('fone'))
    sp.check_call(['pw-link','-d','som31.dsp:output_FL','fone:playback_FL'])
    until(lambda:linked('fone'))
    check_playback()
    print('Seleção externa do filtro e recuperação de um canal desconectado OK',flush=True)
finally:
    for p in ps:
        if p.poll() is None:p.terminate();p.wait()
