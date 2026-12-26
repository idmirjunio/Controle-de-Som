from pathlib import Path
import os,sys,tempfile,time,shutil,copy,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app/controle'),str(ROOT/'app/controle/lib')]
base=tempfile.TemporaryDirectory()
os.environ.update(QT_QPA_PLATFORM='offscreen',SOM31_CONFIG=base.name+'/config',SOM31_PANEL=base.name+'/panel',PULSE_SERVER='unix:'+base.name+'/absent',XDG_RUNTIME_DIR=base.name)
from motor import CONF
from janela import *
from painel import init
from ajustes_midi import LightDialog,ControllerDialog,PlaylistDialog
from wheels import Gesture,relative,defaults
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtCore import QEvent
import youtube
shutil.copytree(Path.home()/'.config/som31',CONF,ignore=shutil.ignore_patterns('youtube-local.json'))
app=QApplication([])
app.setStyleSheet(CSS+STYLE)
init()
w=Som()
m=w.m
w.resize(1010,835)
w.pages[0][4095]=2
w.follow_output()
m.online=True
m.ports['main'].status(True)
w.show()
def grab(name,widget=w):
    app.processEvents();app.sendPostedEvents(None,QEvent.Type.DeferredDelete)
    app.processEvents()
    widget.grab().save(str(ROOT/'tests'/(name+'.png')))
def state(**args):
    s=dict(m.youtube.state,api=True,basic=True,title='Faixa de demonstração',artist='Artista',position=66,duration=212,status='Conectado',bridge=True,scratch='pronto')
    s.update(args)
    m.youtube.changed.emit(s)
state(playing=True)
assert [b.text() for b in w.nav]==['Mixer','Equalizador','Controles MIDI','Wheels']
assert [b.text() for b in w.controls.sections]==['Dispositivos','Knobs','Comandos','YouTube Music']
grab('mixer-real')
before=m.c.all_channels()
assert not m.prepare_bank()
bank=m.bank_config('main')
assert len(set(bank['targets']))==4
assert m.c.all_channels()[:len(before)]==before
assert not m.prepare_bank()
w.pages[0][4095]=3
w.follow_output()
for n,i in enumerate(bank['targets']):
    assert m.c.is_detented(i)
    m.midi._handle_cc(1+n%2,2 if n<2 else 1,100)
    assert m.c.eq_binding(i)['profiles']['duplo']['gain']>0
print('Quatro Detented nativos, controles anteriores preservados')
w.select(2)
w.controls.select(1);grab('knobs-novos')
w.controls.select(2);grab('comandos-novos')
w.request('youtube');grab('youtube-novo')
w.controls.sc.verticalScrollBar().setValue(w.controls.sc.verticalScrollBar().maximum());grab('playlist-nova')
for i in range(4):
    w.controls.youtube.group.setCurrentIndex(i)
    assert 'yt:like' in w.controls.youtube.names and 'yt:playlist:full' in w.controls.youtube.names
w.controls.youtube.group.setCurrentIndex(0)
dlg=LightDialog(w,'yt:toggle','Reproduzir / pausar')
dlg.rows[0][0].setCurrentIndex(2)
dlg.rows[1][0].setCurrentIndex(1)
dlg.show();grab('luzes-novas',dlg);dlg.apply();dlg.close()
class Out:
    def __init__(self):self.values={}
    def send(self,msg):self.values[msg.channel,msg.note]=msg.velocity
out=Out()
def check(now,playing,expected):
    orig=youtube.time
    class Clock:
        monotonic=lambda:now
    youtube.time=Clock
    state(playing=playing)
    m.midi._sync_lights(out)
    youtube.time=orig
    assert out.values[1,7]==expected
check(10.1,True,127);check(10.3,True,0);check(10.3,False,127)
w.controls.youtube.led.click()
m.midi._sync_lights(out)
assert not any(out.values.values())
w.controls.youtube.led.click()
dlg=PlaylistDialog(w,None)
dlg.name.setText('Minha playlist');dlg.url.setText('https://music.youtube.com/playlist?list=PL123abc');dlg.accept()
m.execute(dlg.action)
assert m.youtube.worker.jobs.get_nowait()[1]==dict(name='Minha playlist',id='PL123abc',shuffle=True)
print('Luzes por estado, frequência e playlist configurável OK')
w.request('wheels');grab('wheels-novo')
dlg=ControllerDialog(w.controls,[m.c.midi_device,'Controladora teste'])
dlg.show();grab('geral-nova',dlg);dlg.close()
w.controls.devices([dict(name='som31.caixas',title='Caixa de som',kind='sink',card='som31.placa',channels=['front-left','front-right'],profiles=[],active='estereo-rosa'),dict(name='fone',title='Fone de ouvido',kind='sink',card='real',channels=['aux0','aux1'],profiles=[('pro-audio','Pro Audio')],active='pro-audio')])
w.select(2);w.controls.select(0);grab('dispositivos-novos')
for page in (w.controls.sc,w.wheels.sc):print('Rolagem lateral',page.horizontalScrollBar().maximum())
uid=m.add_port('Controladora teste')
assert m.key('yt:toggle') is None
assert not m.bind('yt:next',(1,'note',7))
m.ports[uid].reader._handle_note(1,7,127)
assert m.youtube.worker.jobs.get_nowait()[0]=='next'
assert m.key('yt:toggle','main')==[1,'note',7]
assert not m.bind('bank:toggle',(0,'note',40))
assert not m.bind('bank:left',(0,'cc',44))
m.bank_config(uid).update(enabled=True,targets=list(bank['targets']))
m.refresh()
port=m.ports[uid]
assert port.reader._cc_map[(0,44)]==bank['targets'][0]
port.reader._handle_note(0,40,127)
assert port.reader._cc_map[(0,44)]==bank['targets'][2]
m.learn('wheel:0:touch')
m.midi._handle_note(1,3,127)
assert m.learning
port.reader._handle_note(3,8,127)
assert m.key('wheel:0:touch')==[3,'note',8]
m.switch('next')
m.save()
w.shutdown()
w=Som();m=w.m
assert m.editing==uid and uid in m.ports
assert m.key('wheel:0:touch')==[3,'note',8]
assert m.youtube.rules('main','yt:toggle')[0]==[[2,2],[1,2]]
m.remove_port(uid)
assert m.key('yt:toggle')==[1,'note',7]
print('Duas controladoras, troca de banco, aprendizado e persistência OK')
w.shutdown()
o=defaults('Starlight')
assert relative(1)==1 and relative(127)==-1 and relative(63,1)==-1 and relative(65,2)==-1
g=Gesture()
g.feed('a','touch',127,o,1)
g.feed('a','touch',0,o,1.004)
assert g.poll(1.05) is None
g.feed('a','touch',127,o,2)
g.feed('a','top',127,o,2.012)
assert g.poll(2.02)[1]<0
for i in range(10000):g.feed('a','top',1,o,2.03)
assert g.poll(2.033) is None
assert g.poll(2.055)==('scratch',.5)
g.feed('a','touch',0,o,2.08)
assert g.poll(2.1)[0]=='release'
g.feed('a','edge',127,o,2.14)
assert g.poll(2.15)[1]<0
print('Rajada de 10 mil eventos, direção, limite, toque e soltura OK')
