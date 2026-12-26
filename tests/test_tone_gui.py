"""Integração das configurações Detented com os perfis reais do painel."""
from pathlib import Path
import sys,tempfile,os,copy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'app/controle'),str(ROOT/'app/controle/lib')]
tmp=tempfile.TemporaryDirectory()
os.environ.update(QT_QPA_PLATFORM='offscreen',SOM31_CONFIG=tmp.name+'/config',
                  SOM31_PANEL=tmp.name+'/panel',PULSE_SERVER='unix:'+tmp.name+'/absent',XDG_RUNTIME_DIR=tmp.name)
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from motor import migrate,CONF
from janela import Som,CSS,STYLE
from bandas import tone_setting
from audio import init,load,tone_profile_key,tone_records,physical_channels,tone_layers
from knob import KnobDialog
app=QApplication([])
app.setStyleSheet(CSS+STYLE)
migrate(CONF/'mixer',Path.home()/'.var/app/net.knoellix.NativMix/config/nativmix')
init()
w=Som();w.show();m,c=w.m,w.m.c
w.resize(1100,830)
def route(r):
    w.pages[0][4095]=r
    w.follow_output()
    app.processEvents()
def gain(i):
    return tone_setting(c.eq_binding(i),tone_profile_key(w.data,w.output))['gain']
def add(category,adaptive,outputs):
    m.add_channel(dict(scope='tone',category=category,adaptive=adaptive,freq=(85,1000,6000)[category],q=.7,auto=True,outputs=outputs))
    app.processEvents()
    return m.visible()[-1]
# Configure an existing detented card using the modal UI.
def setup():
    dlg=app.activeModalWidget()
    assert isinstance(dlg,KnobDialog)
    dlg.kind.setCurrentIndex(1);dlg.family.setCurrentIndex(1)
    dlg.behavior.setCurrentIndex(1)
    dlg.outputs[3].setChecked(True)
    dlg.grab().save(str(ROOT/'tests/adaptativo-dialogo.png'))
    dlg.ok.click()
QTimer.singleShot(0,setup)
w.deck.strips[7].kind.click()
app.processEvents()
assert c.eq_binding(7)['scope']=='tone' and c.eq_binding(7)['category']==0
assert c.eq_binding(7)['profiles']['musica']['adaptive']
assert not c.get_app_names(7)
assert c.eq_binding(7)['outputs']==[3]
assert m.key('vol:7')==(0,'cc',3)
assert gain(7)==0
w.apply_midi_gain(7,3.)
assert gain(7)==1.5
assert w.deck.strips[7].slider.value()==15
route(1);assert gain(7)==0 and w.deck.strips[7].slider.isEnabled()
w.apply_midi_gain(7,6.)
assert gain(7)==3
route(2)
assert gain(7)==0 and not w.deck.strips[7].slider.isEnabled()
w.apply_midi_gain(7,6.);assert gain(7)==0
route(3);assert gain(7)==0 and w.deck.strips[7].slider.isEnabled()
w.apply_gain(7,-4)
route(0);assert gain(7)==1.5
w.mode(1);assert gain(7)==0
w.apply_gain(7,2);w.mode(0);assert gain(7)==1.5
route(3);assert gain(7)==-4
route(1);assert gain(7)==3
route(0)
# Five more independent knobs, covering the six combinations.
ids=[7]
for cat,ad in ((0,False),(1,False),(1,True),(2,False),(2,True)):
    ids.append(add(cat,ad,[0,1,2,3]))
for i in ids[1:]:w.apply_gain(i,2.)
assert gain(7)==1.5 and all(gain(i)==2. for i in ids[1:])
assert len(tone_records(w.p))==6
assert len(tone_layers(w.p,w.data,0)[3])==6
assert len(tone_layers(w.p,w.data,0)[0])==5
old=len(m.visible())
m.add_channel(dict(scope='tone',category=2,adaptive=True,freq=6000,q=.7,auto=True,outputs=[3]))
assert len(m.visible())==old
# Knob profile-specific frequency and behavior edited in the actual dialog.
route(3);idx=ids[-1]
def edit():
    dlg=app.activeModalWidget();dlg.behavior.setCurrentIndex(0);dlg.auto.setChecked(False)
    dlg.center.setValue(4700);dlg.width.setValue(.95);dlg.ok.click()
QTimer.singleShot(0,edit)
w.deck.strips[idx].kind.click()
assert tone_setting(c.eq_binding(idx),'duplo')['freq']==4700
assert not tone_setting(c.eq_binding(idx),'duplo')['adaptive']
route(0);assert tone_setting(c.eq_binding(idx),'musica')['freq']==6000
assert tone_setting(c.eq_binding(idx),'musica')['adaptive']
w.deck.sc.horizontalScrollBar().setValue(w.deck.sc.horizontalScrollBar().maximum())
app.processEvents();w.grab().save(str(ROOT/'tests/adaptativo-knobs.png'))
m.new_profile('Cópia',True)
assert gain(7)==1.5
w.apply_gain(7,0.);assert gain(7)==0.
m.switch('prev');assert gain(7)==1.5
m.set_knob(ids[-1],False,{})
assert len(tone_records(w.p))==5
w.shutdown()
w=Som()
assert tone_setting(w.m.c.eq_binding(7),'musica')['gain']==1.5
assert len(tone_records(w.p))==5
w.shutdown()
print('OK: diálogo real, seis combinações, destinos físicos, cinco presets, vínculos MIDI, limites, perfis de mixagem e persistência')
