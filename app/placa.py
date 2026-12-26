"""Reconfigura apenas o pino rosa da ALC662 na placa H310C do idmir."""
from pathlib import Path
import os,re,subprocess as sp,sys,time
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
check(os.geteuid()==0 and os.environ.get('PKEXEC_UID')=='1000','Use a autenticação do KDE.')
check(sys.argv[1:] in (['ativar'],['restaurar']),'Modo inválido')
four=sys.argv[1]=='ativar'
hw=Path('/sys/class/sound/hwC0D1')
proc=Path('/proc/asound/card0/codec#1')
pin=hw/'user_pin_configs'
mirror='0x18 0x01119150'
quad='0x18 0x01019111'
old,new=(mirror,quad) if four else (quad,mirror)
before=pin.read_text()
check((hw/'vendor_id').read_text().strip()=='0x10ec0662' and (hw/'subsystem_id').read_text().strip()=='0x10ec0000' and Path('/proc/asound/card0/id').read_text().strip()=='PCH','Placa diferente')
check(old in before.splitlines() and '0x14 0x01014110' in before and '0x1b 0x0221413f' in before and 'indep_hp = yes' in (hw/'hints').read_text(),'Estado dos pinos inesperado.')
env=dict(HOME='/home/idmir',USER='idmir',LOGNAME='idmir',XDG_RUNTIME_DIR='/run/user/1000',DBUS_SESSION_BUS_ADDRESS='unix:path=/run/user/1000/bus',PATH='/usr/bin:/usr/sbin',LC_ALL='C.UTF-8')
u=dict(user=1000,group=1000,extra_groups=[],env=env,cwd='/')
def user(*args):
    return sp.check_output(args,**u,text=True,timeout=15)
def wp(what):return user('/usr/bin/systemctl','--user',what,'wireplumber.service')
def mixer(*args):return user('/usr/bin/amixer','-c','PCH',*args)
def setmix(name,val):mixer('-q','cset','name='+name,val)
def configure(q):
    controls=mixer('controls')
    print(controls,flush=True)
    setmix('Independent HP','Enabled')
    for name in ['Headphone']+(['Front','Surround'] if q else ['Line Out','Speaker']):
        setmix(name+' Playback Volume','87,87')
        setmix(name+' Playback Switch','on,on')
    setmix('Master Playback Volume','87')
    setmix('Master Playback Switch','on')
    if 'PCM Playback Volume' in controls:setmix('PCM Playback Volume','252,252')
    check('values=1' in mixer('cget','name=Independent HP').split(' : ')[-1],'Fone dependente')
def validate(q):
    check('Alt Analog' in Path('/proc/asound/pcm').read_text(),'Fone ausente')
    ps=[]
    try:
        for dev,count in [(0,4 if q else 2),(2,2)]:
            ps.append(sp.Popen(['/usr/bin/aplay','-q','-D',f'hw:PCH,{dev}','-c',str(count),'-f','S16_LE','-r','48000','-t','raw','-d','1','/dev/zero'],**u))
        time.sleep(.42)
        codec=proc.read_text()
        def node(n):return codec.split('Node 0x'+n+' [')[1].split('Node ')[0]
        tags=[]
        for n in ['14','18','1b']:
            section=node(n)
            check('OUT' in section.split('Pin-ctls:')[1].splitlines()[0] and 'Amp-Out vals:  [0x00 0x00]' in section,'Saída desativada '+n)
            mix='0c' if n=='14' else re.search('0x(0[cde])[*]',section)[1]
            check('Amp-In vals:  [0x00 0x00]' in node(mix),'Mixer desligado '+mix)
            dac={'0c':'02','0d':'03','0e':'04'}[mix]
            tags.append(tuple(map(int,re.search('Converter: stream=([0-9]+), channel=([0-9]+)',node(dac)).groups())))
            print('Porta',n,'DAC',dac,'fluxo e canal',tags[-1],flush=True)
        a,b,h=tags
        check(a[0] and h[0] and a[0]!=h[0] and a[1]==h[1]==0 and b==(a[0],2 if q else 0),'Fluxos não independentes')
        check(all(p.wait(timeout=4)==0 for p in ps),'Falha de reprodução')
    finally:
        for p in ps:
            if p.poll() is None:p.terminate()
            p.wait(timeout=3)
def reconfig():
    (hw/'reconfig').write_text('1\n')
    time.sleep(.25)
check(wp('is-active').strip()=='active','Gerenciador de áudio inativo')
for target in ['sink-inputs','source-outputs']:
    check(not user('/usr/bin/pactl','list','short',target).strip(),'Pause a reprodução/gravação antes da troca.')
changed=False
try:
    wp('stop')
    check(all(x.read_text().strip()=='closed' for x in Path('/proc/asound/card0').glob('pcm*/sub*/status')),'Placa ocupada')
    pin.write_text(new+'\n')
    try:
        reconfig()
        changed=True
        configure(four)
        validate(four)
        check(pin.read_text()==before.replace(old,new),'Configuração inesperada')
        sp.run(['/usr/sbin/alsactl','store','PCH'],check=True,timeout=8)
    except BaseException as err:
        print('Desfazendo a mudança:',repr(err),flush=True)
        pin.write_text(old+'\n')
        if changed or getattr(err,'errno',0)!=16:
            reconfig()
            configure(not four)
            validate(not four)
        raise
finally:
    wp('start')
print('Placa validada',sys.argv[1])
