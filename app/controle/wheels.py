"""Entrada MIDI relativa, acumulação por gesto e transporte separado da interface."""
import http.client
import json
import threading
import time
from PyQt6.QtCore import QObject, pyqtSignal
import youtube

WHEEL_NAMES = {'touch':'Toque', 'top':'Giro com toque', 'edge':'Giro pela borda'}
def defaults(device):
    native='starlight' in device.lower()
    return dict(enabled=native, sensitivity=1., acceleration=.45, bend=12., encoding=0, debounce=16,
                invert=False, scratch=True, pitch=True, noise=0,
                keys={f'wheel:{side}:{kind}':[side+1,typ,num] for side in range(2)
                      for kind,typ,num in [('touch','note',8),('top','cc',10),('edge','cc',9)]} if native else {})

def relative(value,mode=0):
    if mode==1:return value-64
    if value in (0,64):return 0
    if mode==2:return -(value-64) if value>64 else value
    return value-128 if value>64 else value

class Gesture:
    """Um único cursor no YouTube Music. O primeiro toque tem prioridade."""
    def __init__(self):
        self.owner=None
        self.pending={}
        self.delta=0.
        self.bend=0.
        self.release=False
        self.last=self.sent=self.touch_time=0.
        self.last_side=None
        self.active=False

    def feed(self,source,kind,value,opts,now):
        if kind=='touch':
            if not opts['scratch']:return
            down=value>0
            if down==(self.owner==source):self.pending.pop(source,None)
            elif source not in self.pending:self.pending[source]=(now+opts['debounce']/1000,down)
            return
        delta=relative(value,opts['encoding'])
        if abs(delta)<=opts['noise']:return
        if opts['invert']:delta=-delta
        speed=max(0.,1.-(now-self.last)/.055) if source==self.last_side else 0.
        distance=delta*opts['sensitivity']*(1+opts['acceleration']*speed**2)
        self.last,self.last_side=now,source
        if self.owner==source or self.pending.get(source,(0,False))[1]:
            if self.owner is None or self.owner==source:
                self.delta=max(-.5,min(.5,self.delta+distance*.013))
        elif self.owner is None and kind=='edge' and opts['pitch']:
            self.bend=max(-opts['bend']/100,min(opts['bend']/100,self.bend+distance*.024))
        # Um CC de superfície isolado após soltar a roda é descartado.

    def poll(self,now):
        for src,(when,down) in list(self.pending.items()):
            if when>now:continue
            del self.pending[src]
            if down and self.owner is None:
                self.owner=src
                self.bend=0.
                self.touch_time=now
                self.active=False
            elif not down and src==self.owner:self.reset()
        if self.owner and now-max(self.touch_time,self.last)>4:self.reset()
        if self.release:
            self.release=False
            return ('release',0.)
        if now-self.sent<.022:return
        if self.owner:
            if self.active and not self.delta and now-self.sent<.14:return
            value,self.delta=self.delta,0.
            kind='scratch'
        elif self.bend:
            value,self.bend=self.bend,0.
            kind='bend'
        else:return
        self.sent=now
        self.active=True
        return kind,round(value,5)

    def reset(self):
        send=self.active or self.release
        self.__init__()
        self.release=send

class Transport:
    """Uma conexão local reutilizável. Nenhum comando fica numa fila de rede."""
    def __init__(self,api):
        self.api=api
        self.conn=None
    def close(self):
        if self.conn:self.conn.close()
        self.conn=None
    def send(self,kind,amount):
        if not self.conn:
            if not self.api.token or not self.api.available():raise ConnectionError()
            self.conn=http.client.HTTPConnection(youtube.HOST,youtube.PORT,timeout=.25)
            self.conn.connect()
            self.conn.auto_open=False
        data=json.dumps(dict(kind=kind,amount=amount))
        self.conn.request('POST','/api/v1/som31',data,{'Content-Type':'application/json','Authorization':'Bearer '+self.api.token})
        r=self.conn.getresponse()
        result=json.loads(r.read(4096) or '{}')
        if r.status!=200:raise ConnectionError()
        if r.will_close:self.close()
        return result

class Wheels(QObject):
    progress=pyqtSignal(str)
    def __init__(self,yt):
        super().__init__(yt)
        self.lock=threading.Lock()
        self.engine=Gesture()
        self.transport=Transport(yt.worker.api)
        self.config={}
        self.ready=False
        self.done=threading.Event()
        self.thread=threading.Thread(target=self.run,name='Wheels • YTMusic',daemon=True)
        yt.changed.connect(self.status)
    def status(self,data):
        with self.lock:
            self.ready=bool(data.get('api') and data.get('bridge') and data.get('playing'))
            if not self.ready:self.engine.reset()
    def configure(self,config):
        with self.lock:
            if config!=self.config:self.engine.reset()
            self.config=config
    def release(self,port=None):
        with self.lock:
            if port is None or self.engine.owner is None or self.engine.owner[0]==port:self.engine.reset()
    def receive(self,port,key,value):
        with self.lock:
            options=self.config.get(port)
            if not options or not options['enabled']:return False
            action=options['map'].get(key)
            if not action:return False
            _,side,kind=action.split(':')
            if self.ready:self.engine.feed((port,side),kind,value,options,time.monotonic())
            return True
    def run(self):
        next_status=last_job=0
        while not self.done.wait(.005):
            now=time.monotonic()
            with self.lock:job=self.engine.poll(now)
            if not job:
                if self.transport.conn and now-last_job>1.5:self.transport.close()
                if last_job and now-last_job>.38:
                    self.progress.emit('Em repouso')
                    last_job=0
                continue
            last_job=now
            try:
                reply=self.transport.send(*job)
                if now>next_status or job[0]=='release':
                    self.progress.emit('Scratch indisponível' if reply.get('error') else
                        {'release':'Em repouso','bend':'Pitch bend','scratch':'Scratch'}[job[0]])
                    next_status=now+.12
            except Exception:
                self.transport.close()
                self.release()
                with self.lock:self.engine.release=False
                self.progress.emit('Aguardando o player')
                self.done.wait(.35)
        if self.transport.conn:
            try:self.transport.send('release',0)
            except Exception:pass
        self.transport.close()
    def stop(self):
        self.done.set()
        if self.thread.is_alive():self.thread.join(1.5)
