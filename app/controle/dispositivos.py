"""Perfis e canais de saída/entrada, com nomes estáveis entre reconexões."""
from urllib.parse import quote,unquote
import threading
from collections import OrderedDict
from PyQt6.QtCore import QObject,pyqtSignal
import pulsectl
from audio import SINK,CARD

LABELS={'front-left':'Esquerda','front-right':'Direita','front-center':'Central','lfe':'Subwoofer',
        'rear-left':'Traseira esquerda','rear-right':'Traseira direita','mono':'Mono',
        'aux0':'Esquerda','aux1':'Direita','side-left':'Lateral esquerda','side-right':'Lateral direita'}
def action(op,kind,name,detail=''):
    return ':'.join(['dev',op,kind,quote(name,safe=''),quote(detail,safe='')])

def inventory(pulse):
    cards={x.index:x for x in pulse.card_list()}
    result=[]
    seen=set()
    for kind,items in [('sink',pulse.sink_list()),('source',pulse.source_list())]:
        for d in items:
            if d.name.endswith('.monitor') or d.name=='som31.realtek':continue
            c=cards.get(d.card)
            seen.add(d.card)
            result.append(dict(kind=kind,name=d.name,title='Microfone' if 'USB_Condenser_Microphone' in d.name else d.description,
                channels=list(d.channel_list), card=c.name if c else '', profiles=profiles(c),
                active=c.profile_active.name if c and c.profile_active else ''))
    for idx,c in cards.items():
        if idx not in seen and c.name!=CARD and c.profile_active and c.profile_active.name=='off':
            result.append(dict(kind='card',name=c.name,card=c.name,title=c.proplist.get('device.description',c.name),
                profiles=profiles(c),active='off',channels=[]))
    return sorted(result,key=lambda d:(d['name']!=SINK,d['kind']=='card',d['kind'],d['title']))

def profiles(c):
    if not c or c.name==CARD:return []
    return [(x.name,'Desligado' if x.name=='off' else x.description or x.name) for x in c.profile_list
            if x.available]

def apply(p,cache,key,value):
    _,op,kind,raw,detail=key.split(':',4)
    name,detail=unquote(raw),unquote(detail)
    if kind=='card':
        c=next(c for c in p.card_list() if c.name==name)
        if op!='profile' or detail not in dict(profiles(c)):raise ValueError()
        p.card_profile_set(c,detail)
        return
    dev=next(d for d in (p.sink_list() if kind=='sink' else p.source_list()) if d.name==name)
    if op=='select':p.default_set(dev)
    elif op=='mute' and not detail:p.mute(dev,not dev.mute)
    elif op=='volume' and not detail:p.volume_set_all_chans(dev,value/127.)
    else:
        index=dev.channel_list.index(detail)
        ck=(kind,name,detail)
        old=dev.volume.values[index]
        if op=='mute':
            if old>0:cache[ck]=old
            new=0 if old>0 else cache.pop(ck,.3)
        else:new=value/127.
        dev.volume.values[index]=new
        p.volume_set(dev,dev.volume)

class Devices(QObject):
    changed=pyqtSignal(list)
    error=pyqtSignal(str)
    def __init__(self,parent):
        super().__init__(parent)
        self.pending=OrderedDict()
        self.serial=0
        self.condition=threading.Condition()
        self.done=False
        self.cache={}
        self.thread=threading.Thread(target=self.run,daemon=True,name='Dispositivos de áudio')
    def enqueue(self,key,value):
        with self.condition:
            if self.done or len(self.pending)>96:return
            self.serial+=1
            self.pending[(key,0 if key.startswith('dev:volume:') else self.serial)]=value
            self.condition.notify()
    def stop(self):
        with self.condition:
            self.done=True
            self.condition.notify()
        if self.thread.is_alive():self.thread.join(1.)
    def run(self):
        last=None
        while not self.done:
            try:
                with pulsectl.Pulse('som31-dispositivos') as p:
                    current=inventory(p)
                    if current!=last:self.changed.emit(current);last=current
                    with self.condition:
                        if not self.pending and not self.done:self.condition.wait(2.5)
                        batch,self.pending=self.pending,OrderedDict()
                    if self.done:return
                    for (key,_),value in batch.items():
                        try:apply(p,self.cache,key,value)
                        except (StopIteration,ValueError,pulsectl.PulseError):
                            self.error.emit('Este dispositivo, perfil ou canal está indisponível.')
            except (OSError,pulsectl.PulseError):
                with self.condition:
                    self.pending.clear()
                    if not self.done:self.condition.wait(2)
