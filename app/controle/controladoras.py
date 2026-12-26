"""Um leitor por porta. A seleção na interface só muda o que está sendo editado."""
import copy,uuid,time
from PyQt6.QtCore import QObject,pyqtSlot,QTimer
from nativmix.hardware.midi import MidiThread
from nativmix.utils.media_control import event_is_press
import wheels
from dispositivos import Devices

LOCAL=('vol:','mute:','cross')
BANK_NAMES=('Bass • esquerda','Bass • direita','Filter • esquerda','Filter • direita')
BANK_KEYS=((1,'cc',2),(2,'cc',2),(1,'cc',1),(2,'cc',1))
def continuous(k):
    return k.startswith(('level:','vol:','cross','dev:volume:','bank:left','bank:right')) or (k.startswith('wheel:') and not k.endswith(':touch'))

class Port(QObject):
    def __init__(self,m,uid,reader):
        super().__init__(m)
        self.m,self.uid,self.reader=m,uid,reader
        self.online=False
        self.actions={}
        self.bank=0
        self.last_bank=-1.
        reader.connection_changed.connect(self.status)
        reader.midi_cc_received.connect(self.cc)
        reader.midi_note_received.connect(self.note)
        reader.midi_volumes_changed.connect(m.incoming)
        reader.midi_mute_toggled.connect(self.mute)
        reader.wheel_event=lambda key,value:m.wheels.receive(uid,key,value)
        m.sleep.resumed_from_sleep.connect(reader.restart_midi)
    @pyqtSlot(int)
    def mute(self,i):
        if not self.m.learning and self.uid in self.m.ports and i in self.m.visible() and not self.m.c.is_detented(i):
            self.m.backend.toggle_mute(i)
    @pyqtSlot(bool)
    def status(self,online):
        if self.uid not in self.m.ports or self.online==online:return
        self.online=online
        if not online:self.m.wheels.release(self.uid)
        self.m.midi_status(any(port.online for port in self.m.ports.values()))
        if online:QTimer.singleShot(150,self.m.feedback)
    @pyqtSlot(int,int,int)
    def cc(self,ch,num,v):self.m.event_key((ch,'cc',num),v,self.uid)
    @pyqtSlot(int,int,int)
    def note(self,ch,num,v):self.m.event_key((ch,'note',num),v,self.uid)

class Controllers:
    def setup_ports(self):
        self.devices=Devices(self)
        self.devices.error.connect(self.notice.emit)
        self.wheels=wheels.Wheels(self.youtube)
        self.ports={}
        self.configs=self.opts.setdefault('controllers',{})
        self.configs.setdefault('main',{})
        self.editing=self.opts.get('editing','main')
        if self.editing not in self.configs:self.editing='main'
        for uid,cfg in self.configs.items():
            if uid=='main':
                cfg.update(device=self.c.midi_device or '',feedback=self.c.midi_fader_feedback)
                cfg.setdefault('enabled',True)
            self.create_port(uid)
        self.opts.setdefault('bindings',{})
        for k in ('play_pause','previous','next','stop'):self.opts['bindings'].pop(k,None)
    def create_port(self,uid):
        cfg=self.configs[uid]
        name=cfg['device']
        cfg.setdefault('alias',name.split(':')[0] or 'Principal')
        cfg.setdefault('wheels',wheels.defaults(name))
        cfg.setdefault('mixes',{})
        cfg.setdefault('banks',{})
        cfg.setdefault('leds',{})
        cfg.setdefault('lights',self.youtube.settings.get('lights',True))
        if uid!='main':cfg.setdefault('bindings',{})
        reader=self.midi if uid=='main' else MidiThread(name,self.c.input_mode)
        self.ports[uid]=Port(self,uid,reader)
    def add_port(self,device):
        if not device or device in [c['device'] for c in self.configs.values()]:return
        uid=uuid.uuid4().hex
        self.configs[uid]=dict(device=device,enabled=True,feedback=False)
        self.create_port(uid)
        self.select_port(uid)
        if self.started:self.ports[uid].reader.start()
        return uid
    def remove_port(self,uid):
        if uid=='main':return
        self.cancel()
        port=self.ports.pop(uid)
        if self.started:port.reader.stop()
        port.deleteLater()
        del self.configs[uid]
        self.select_port('main')
        self.midi_status(any(p.online for p in self.ports.values()))
    def select_port(self,uid):
        if uid not in self.ports:return
        self.cancel()
        self.editing=self.opts['editing']=uid
        self.refresh()
    def globals_for(self,uid):
        return self.opts['bindings'] if uid=='main' else self.configs[uid]['bindings']
    def mix_keys(self,uid,pid=None):
        pid=pid or self.pm.active_profile_id
        if uid!='main':return self.configs[uid]['mixes'].setdefault(pid,{})
        if pid==self.pm.active_profile_id:channels=self.c.all_channels();cross=self.c.get_crossfader_state()
        else:cross=self.pm.load(pid);channels=cross['channels']
        out={}
        for ch in channels:
            i=ch['index']
            for prefix,pre in (('vol','midi_'),('mute','midi_mute_')):
                num=ch.get(pre+'cc')
                if num is not None:out[f'{prefix}:{i}']=(ch.get(pre+'channel',0),ch.get(pre+'kind','cc'),num)
        if cross.get('crossfader_midi_cc') is not None:out['cross']=(cross['crossfader_midi_channel'],'cc',cross['crossfader_midi_cc'])
        return out
    def bank_config(self,uid):
        return self.configs[uid]['banks'].setdefault(self.pm.active_profile_id,{'targets':[None]*4,'enabled':False})
    def configure_ports(self):
        self.configs['main'].update(device=self.c.midi_device or '',feedback=self.c.midi_fader_feedback)
        wheel_map={}
        for uid,port in self.ports.items():
            cfg=self.configs[uid]
            m=port.reader
            m.set_device(cfg['device'])
            m.set_mode(self.c.input_mode if cfg['enabled'] else 'usb')
            m.set_fader_feedback_enabled(cfg['feedback'])
            keys=self.mix_keys(uid)
            vol=self.c.get_all_midi_mappings() if uid=='main' else {
                (k[0],k[2]):int(a[4:]) for a,k in keys.items() if a.startswith('vol:')}
            mute=self.c.get_all_midi_mute_mappings() if uid=='main' else {
                tuple(k):int(a[5:]) for a,k in keys.items() if a.startswith('mute:') and not self.c.is_detented(int(a[5:]))}
            port.actions={tuple(k):a for a,k in self.globals_for(uid).items()}
            if keys.get('cross'):port.actions[tuple(keys['cross'])]='cross'
            bank=self.bank_config(uid)
            if bank['enabled']:
                for n,i in enumerate(bank['targets']):
                    if i is None or not self.c.is_detented(i):continue
                    key=self.key(('bank:left','bank:right')[n%2],uid)
                    if n//2!=port.bank:continue
                    if key:
                        port.actions.pop(tuple(key),None)
                        vol[key[0],key[2]]=i
                    elif self.key('bank:toggle',uid) and 'starlight' in cfg['device'].lower():
                        for msg in (1,2):
                            address=(1+n%2,msg)
                            if vol.get(address) in bank['targets']:vol[address]=i
            m.update_mappings(vol,{i for i in self.visible() if self.c.is_detented(i)})
            m.update_mute_mappings(mute)
            m.update_media_bindings(set(port.actions))
            if uid=='main':self.action_map=port.actions
            w=cfg['wheels']
            wheel_map[uid]=dict(copy.deepcopy(w),map={tuple(k):a for a,k in w['keys'].items()
                    if tuple(k) not in port.actions and tuple(k) not in mute and
                    not (k[1]=='cc' and (k[0],k[2]) in vol)})
        self.wheels.configure(wheel_map)
    def key(self,action,uid=None):
        uid=uid or self.editing
        if action.startswith('wheel:'):return self.configs[uid]['wheels']['keys'].get(action)
        if action.startswith(LOCAL):
            k=self.mix_keys(uid).get(action)
            return tuple(k) if k else None
        return self.globals_for(uid).get(action)
    def conflict(self,action,key,uid=None):
        uid=uid or self.editing
        if not key:return ''
        key=tuple(key)
        if continuous(action) and key[1]!='cc':return 'Gire ou mova o controle.'
        if action.endswith(':touch') and key[1]!='note':return 'Toque a superfície que envia uma nota MIDI.'
        for a,k in {**self.globals_for(uid),**self.configs[uid]['wheels']['keys']}.items():
            if a!=action and tuple(k)==key:return 'Já associado a '+self.actions().get(a,a)
        for p in self.pm.list_profiles():
            if action.startswith(LOCAL) and p['id']!=self.pm.active_profile_id:continue
            for a,k in self.mix_keys(uid,p['id']).items():
                if a!=action and tuple(k)==key:return f'Controle já usado na mixagem “{p["name"]}”.'
        return ''
    def assign(self,uid,action,key):
        ch,kind,num=key or (0,'cc',None)
        if action.startswith(LOCAL) and uid=='main':
            if action=='cross':self.c.set_crossfader_midi_binding(num,ch)
            elif action.startswith('vol:'):self.c.set_midi_cc(int(action[4:]),num,ch)
            else:self.c.set_midi_mute_cc(int(action[5:]),num,ch,kind)
        else:
            store=(self.mix_keys(uid) if action.startswith(LOCAL) else self.configs[uid]['wheels']['keys']
                   if action.startswith('wheel:') else self.globals_for(uid))
            if key:store[action]=list(key)
            else:store.pop(action,None)
    def bind(self,action,key):
        error=self.conflict(action,key)
        if error:return error
        self.assign(self.editing,action,key)
        self.refresh()
        return ''
    def prepare_bank(self):
        uid=self.editing
        keys=self.mix_keys(uid)
        targets=[]
        for key in BANK_KEYS:
            owner=next((a for a,k in keys.items() if tuple(k)==key),None)
            if owner and (not owner.startswith('vol:') or not self.c.is_detented(int(owner[4:]))):
                return 'Um dos quatro controles já está em uso. Libere o vínculo antes de continuar.'
            if not owner and self.conflict('vol:new',key):return 'Um dos quatro controles já está em uso.'
            targets.append(int(owner[4:]) if owner else None)
        if self.c.input_mode=='usb':return 'Ative a entrada MIDI.'
        counts=[0]*4
        for i in self.visible():
            b=self.c.eq_binding(i)
            if self.c.is_detented(i) and b.get('scope')=='tone':
                for x in b['outputs']:counts[x]+=1
        outputs=[[0,1,2],[3],[0,1,2],[0,1,2]]
        for n,i in enumerate(targets):
            if i is None:
                for x in outputs[n]:counts[x]+=1
        if max(counts)>6:return 'Alguma caixa ultrapassaria seis knobs. Libere uma faixa antes de continuar.'
        for n,i in enumerate(targets):
            if i is not None:continue
            self.c.add_midi_channel()
            i=self.c.num_channels-1
            self.c.set_knob(i,True,dict(scope='tone',category=(0,0,1,2)[n],adaptive=True,outputs=outputs[n]))
            self.c.set_channel_label(i,('Graves','Graves · Sub','Médios','Agudos')[n])
            self.assign(uid,f'vol:{i}',BANK_KEYS[n])
            targets[n]=i
        self.bank_config(uid).update(targets=targets)
        self.backend._update_thread_states()
        self.refresh()
        return ''
    def drop_index(self,i):
        for uid,cfg in self.configs.items():
            if uid!='main':
                keys=self.mix_keys(uid)
                updated={}
                for a,k in keys.items():
                    if a.startswith(('vol:','mute:')):
                        typ,n=a.split(':');n=int(n)
                        if n==i:continue
                        a=f'{typ}:{n-int(n>i)}'
                    updated[a]=k
                keys.clear();keys.update(updated)
            bank=self.bank_config(uid)
            bank['targets']=[None if j in (None,i) else j-int(j>i) for j in bank['targets']]
    def forget_profile(self,pid):
        for uid,cfg in self.configs.items():
            for key in ('mixes','banks'):cfg[key].pop(pid,None)
            self.globals_for(uid).pop('mix:'+pid,None)
    def toggle_bank(self,uid):
        port=self.ports[uid]
        if time.monotonic()-port.last_bank<.2:return
        port.last_bank=time.monotonic()
        if not self.bank_config(uid)['enabled']:return
        port.bank=1-port.bank
        self.configure_ports()
        self.notice.emit('Detented  ·  '+('Filter' if port.bank else 'Bass'))
        self.bank_changed.emit()
