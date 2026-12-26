"""Mixer da sessão. Os perfis de saída do PipeWire são independentes das mixagens."""
import copy
import json
import logging
import os
from pathlib import Path
import re
import time

import youtube
from bandas import hz_text, position_db,TONE_NAMES
import mido
import pulsectl
from PyQt6.QtCore import QObject, QTimer, pyqtSignal, pyqtSlot
from nativmix.audio.manager import PipeWireManager, _AudioListenerThread, _is_internal_stream
from nativmix.hardware.arduino import ArduinoThread
from nativmix.hardware.midi import MidiThread, ensure_midi_backend, port_names
from nativmix.utils.config_manager import ConfigManager
from nativmix.utils.profile_manager import ProfileManager, default_channels
from nativmix.utils.media_control import event_is_press
from controladoras import Controllers, continuous, Devices
from nativmix.utils.midi_commands import CommandCooldown, launch_user_command
from nativmix.utils.sleep_watcher import SleepWatcher
from audio import LABELS, NAMES, CONF,TONE_SLOTS

MASTER, OTHER = 'System Master', 'Other Apps'
SPECIAL = {OTHER:'Outros aplicativos'}
ACTIONS = {**{f'out:{i}':name for i,name in enumerate(LABELS)},
           'out:next':'Próxima saída', 'mode:0':'3.1 · Música', 'mode:1':'3.1 · Cinema',
           **{f'level:{i}':f'{s} · Volume' for i,s in enumerate(NAMES)},
           **{f'silent:{i}':f'{s} · Silenciar' for i,s in enumerate(NAMES)},
           'mix:next':'Próxima mixagem','mix:prev':'Mixagem anterior'}
def port_name(name):
    return re.sub(r' \d+:\d+$','',name or '')

def midi_ports():
    try:
        ensure_midi_backend()
        return list(port_names(mido.get_input_names()))
    except Exception:
        return []

def fmt(key):
    if not key:return 'Sem vínculo'
    return f'{"Nota" if key[1]=="note" else "CC"} {key[2]}  ·  canal {key[0]+1}'

def write_json(file, data):
    tmp=file.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    tmp.replace(file)

def migrate(directory, original):
    """Cópia única e isolada. Nenhum comando de shell é importado."""
    if directory.exists():return
    import tempfile
    from shutil import rmtree
    directory.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(dir=directory.parent,prefix='.mixer-'))
    try:
        (temp/'profiles').mkdir()
        data=json.loads((original/'config.json').read_text())
        data['hardware']['midi_device']=port_name(data['hardware'].get('midi_device'))
        data['settings'].pop('midi_user_commands',None)
        data['settings']['check_for_updates']=False
        for path in (original/'profiles').glob('profile-*.json'):
            if not re.fullmatch(r'profile-\d+', path.stem):continue
            p=json.loads(path.read_text())
            assert p['id']==path.stem and isinstance(p['channels'],list)
            for i,ch in enumerate(p['channels']):
                if ch.get('index')!=i:raise ValueError('Canal inválido na mixagem')
            write_json(temp/'profiles'/path.name,p)
        if not re.fullmatch('profile-[0-9]+',data['active_profile']) or not (temp/'profiles'/(data['active_profile']+'.json')).exists():
            raise ValueError('Não encontrei a mixagem ativa')
        write_json(temp/'config.json',data)
        write_json(temp/'controle.json',dict(bindings={},commands={},login30=True))
        temp.rename(directory)
    except Exception:
        rmtree(temp)
        raise

class Mixer(QObject,Controllers):
    bank_changed=pyqtSignal()
    updated=pyqtSignal()
    volumes=pyqtSignal()
    status=pyqtSignal()
    notice=pyqtSignal(str)
    learned=pyqtSignal()
    route=pyqtSignal(str,int)
    eq_gain=pyqtSignal(int,float)
    def __init__(self,login=False):
        super().__init__()
        self.root=CONF/'mixer'
        self.root.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.local=self.root/'controle.json'
        self.opts=json.loads(self.local.read_text()) if self.local.exists() else dict(bindings={},commands={},login30=False)
        self.c=c=ConfigManager(self.root/'config.json',self.root/'profiles')
        self.pm=pm=ProfileManager(self.root/'profiles')
        profiles=pm.list_profiles()
        if not profiles:raise ValueError('Nenhuma mixagem disponível')
        active=c.active_profile_id if c.active_profile_id in [p['id'] for p in profiles] else profiles[0]['id']
        pm.set_active_silently(active)
        self.load_profile()
        self.backend=b=PipeWireManager(c)
        self.midi=MidiThread(c.midi_device,c.input_mode)
        self.usb=u=ArduinoThread(port=c.hardware_port,num_channels=c.hw_channel_count,
              inverted=c.invert_map,threshold=c.threshold,input_mode=c.input_mode,
              baud_rate=c.baud_rate,auto_search_device=c.auto_search_device)
        self.sleep=SleepWatcher(self)
        self.sleep.preparing_for_sleep.connect(u.prepare_for_sleep)
        self.sleep.resumed_from_sleep.connect(u.resume_from_sleep)
        self.cool=CommandCooldown()
        self.learning=None
        self.block_until=0
        self.last_key=None
        self.online=self.connected=self.serial=self.started=False
        self.save_timer=QTimer(self,singleShot=True,interval=350)
        self.save_timer.timeout.connect(self.save)
        self.learn_timer=QTimer(self,singleShot=True,interval=15000)
        self.learn_timer.timeout.connect(self.cancel)
        self.active_apps=set()
        self.others=[]
        b.other_apps_changed.connect(self.other_apps)
        b.routing_status_changed.connect(self.streams)
        b.status_changed.connect(self.audio_status)
        b.channel_volume_changed.connect(self.changed_volume)
        b.mute_state_changed.connect(self.muted)
        c.mapping_changed.connect(b.on_mapping_changed)
        u.connection_changed.connect(self.usb_status)
        u.channel_count_changed.connect(self.usb_count)
        u.volumes_changed.connect(self.usb_levels)
        u.eq_changed.connect(self.usb_eq)
        self.youtube=youtube.Youtube(self)
        self.setup_ports()
        if not self.youtube.settings.get('initialized'):
            self.youtube_defaults(initial=True)
        if not self.youtube.settings.get('full_setup'):
            key=(7,'note',0)
            if ('starlight' in self.configs['main']['device'].lower() and
                'yt:playlist:full' in self.youtube.playlists and not self.conflict('yt:playlist:full',key,'main')):
                self.globals_for('main').setdefault('yt:playlist:full',list(key))
            self.youtube.settings['full_setup']=True
        self.capture_live()
        if login and self.opts.get('login30'):
            for i in self.visible():
                if c.get_app_names(i)==['YouTube Music']:c.set_channel_volume(i,.30)
        self.configure()
        self.save()
    @property
    def name(self):
        return self.pm.active_profile['name']
    def visible(self):
        return [i for i in self.c.get_channel_order() if
                (i<self.c.hw_channel_count and self.c.input_mode!='midi_only') or
                (i>=self.c.hw_channel_count and self.c.input_mode!='usb')]
    def label(self,i):
        c=self.c
        if c.is_detented(i):
            binding=c.eq_binding(i)
            return c.get_channel_label(i) or (TONE_NAMES[binding['category']] if binding.get('scope')=='tone' else hz_text(binding['hz']))
        apps=c.get_app_names(i)
        hw=c.get_hardware_id(i)
        return c.get_channel_label(i) or (' + '.join(SPECIAL.get(a,a) for a in apps) if apps else
              ('Dispositivo' if hw else f'USB {i+1}' if i<c.hw_channel_count else f'Canal {i+1-c.hw_channel_count}'))
    def load_profile(self):
        c=self.c
        profile=self.pm.active_profile
        c.active_profile_id=profile['id']
        count=sum(not ch.get('is_midi') for ch in profile['channels'])
        c.apply_profile(profile)
        c._data['hardware'].update(num_channels=count,midi_channel_count=len(profile['channels'])-count)
        self.restore=bool(profile.get('restore_fader_positions'))
    def capture_live(self,devices_only=False):
        # Preserve the selected output, its volume and each already playing app on handoff.
        c,b=self.c,self.backend
        try:
            with pulsectl.Pulse('som31-leitura') as p:
                devices={'sink:'+s.name:s for s in p.sink_list()}
                devices.update({'source:'+s.name:s for s in p.source_list() if '.monitor' not in s.name})
                streams={}
                for s in p.sink_input_list():
                    if not _is_internal_stream(s.proplist):
                        info=_AudioListenerThread._build_stream_info(s)
                        if info:streams[info.app_name]=s
                for i in self.visible():
                    if c.is_detented(i):continue
                    apps=c.get_app_names(i)
                    dev=devices.get(c.get_hardware_id(i))
                    if dev is None and not devices_only and len(apps)==1:
                        dev=streams.get(apps[0])
                    if dev is None:continue
                    if c.get_crossfader_enabled() and c.get_cross_side(i)!='none':continue
                    c.set_channel_volume(i,min(1.,dev.volume.value_flat))
                    b._channel_muted[i]=bool(dev.mute)
                    if dev.mute:b._muted_at_volume[i]=c.get_channel_volume(i)
        except pulsectl.PulseError:pass
    def start(self):
        self.started=True
        self.backend.start()
        self.sleep.start()
        self.usb.start()
        self.devices.thread.start()
        self.wheels.thread.start()
        for port in self.ports.values():port.reader.start()
        self.youtube.start()
    def stop(self):
        self.cancel()
        self.save_timer.stop()
        self.wheels.stop()
        self.devices.stop()
        self.youtube.stop()
        if self.started:
            self.started=False
            self.sleep.stop()
            self.usb.stop()
            for port in self.ports.values():port.reader.stop()
            self.backend.stop()
        self.save()
    def save(self):
        self.save_timer.stop()
        c=self.c
        try:
            self.pm.save_current(c.all_channels(),c.get_channel_order(),crossfader=c.get_crossfader_state())
            c.save()
            write_json(self.local,self.opts)
        except OSError:
            logging.exception('Falha ao gravar a mixagem')
            self.notice.emit('Não foi possível salvar a mixagem.')
    def configure(self):
        c=self.c
        self.usb.reload_settings(c)
        self.configure_ports()
        self.youtube.lights()
        self.feedback()
    def feedback(self):
        for uid,port in self.ports.items():
            if port.online and self.configs[uid]['feedback']:
                port.reader.request_fader_sync([(i,self.c.get_channel_volume(i)) for i in self.visible() if not self.c.is_detented(i)])
                port.reader.request_mute_feedback([(i,self.backend.is_channel_muted(i)) for i in self.visible() if not self.c.is_detented(i)])
    def refresh(self):
        self.configure()
        self.save()
        self.updated.emit()
    def audio_status(self,status,text):
        self.online=status=='stable'
        self.status.emit()
    def midi_status(self,connected):
        self.connected=connected
        self.status.emit()
        if connected:QTimer.singleShot(250,self.feedback)
    def usb_status(self,connected):
        self.serial=connected
        self.status.emit()
    def other_apps(self,items):
        self.others=items
    def streams(self):
        self.active_apps={s.app_name for s in self.backend._active_streams.values()}
        self.volumes.emit()
    def changed_volume(self,i,v):
        if i not in self.visible():return
        c=self.c
        if c.is_detented(i):return
        c.set_channel_volume(i,min(1.,v))
        self.volumes.emit()
        self.save_timer.start()
        for port in self.ports.values():port.reader.request_fader_sync([(i,c.get_channel_volume(i))])
    def muted(self,i,state):
        self.volumes.emit()
        for port in self.ports.values():port.reader.request_mute_feedback([(i,state)])
    def set_volume(self,i,v):
        if i not in self.visible():return
        if self.c.is_detented(i):
            self.eq_gain.emit(i,position_db(v))
            return
        self.backend.set_channel_volume(i,min(1.,max(0.,v)))
        if i<self.c.hw_channel_count:self.usb.set_channel_takeover(i,v)
    @pyqtSlot(list)
    def incoming(self,items):
        if self.learning or time.monotonic()<self.block_until:return
        normal=[]
        for i,v in items:
            if i not in self.visible():continue
            if self.c.is_detented(i):self.eq_gain.emit(i,position_db(v))
            else:normal.append((i,v))
        items=normal
        if items:
            self.backend.apply_midi_volumes(items)
            self.save_timer.start()
            self.volumes.emit()
    def usb_eq(self,i,value):
        if self.c.input_mode!='midi_only' and i<self.c.hw_channel_count and self.c.is_detented(i):
            self.eq_gain.emit(i,position_db(value))
    def usb_levels(self,values):
        if self.c.input_mode=='midi_only':return
        n=self.c.hw_channel_count
        values=values[:n]
        if len(values)!=n:return
        self.backend.apply_poti_volumes(values)
        for i,v in enumerate(values):
            if self.c.is_detented(i):continue
            if i==self.c.get_crossfader_usb_channel_index():
                if self.c.get_crossfader_enabled():self.cross(v)
            else:self.c.set_channel_volume(i,v)
        self.save_timer.start()
        self.volumes.emit()
    def usb_count(self,n):
        if n==self.c.hw_channel_count or self.c.input_mode=='midi_only':return
        self.save()
        for p in self.pm.list_profiles():
            if p['channel_count']==n:
                self.switch(p['id'])
                return
        chans=default_channels(n)
        for old in self.c.all_channels()[self.c.hw_channel_count:]:
            old['index']=len(chans)
            chans.append(old)
        self.switch(self.pm.create(f'Arduino · {n} canais',n,chans))
    def cross(self,pos):
        self.c.set_crossfader_position(pos)
        self.backend.reapply_all_channel_volumes()
        self.save_timer.start()
        self.volumes.emit()
    def reset_channels(self,adopt=False):
        c,b=self.c,self.backend
        b._channel_muted.clear()
        b._muted_at_volume.clear()
        self.capture_live(devices_only=not adopt)
        b._poti_volumes={i:c.get_channel_volume(i) for i in self.visible()}
        b._last_applied_volumes.clear()
        b._update_thread_states()
        if self.started:
            b.sync_app_routes()
            b.reapply_all_channel_volumes()
        self.refresh()
    def switch(self,target):
        pm=self.pm
        old=pm.active_profile_id
        ids=[s['id'] for s in pm.list_profiles()]
        if target in ('next','prev'):target=ids[(ids.index(old)+(1 if target=='next' else -1))%len(ids)]
        if target==old or target not in ids:return
        self.cancel()
        self.save()
        pm.switch(target)
        self.load_profile()
        self.usb.set_takeover_pending({i:self.c.get_channel_volume(i) for i in range(self.c.hw_channel_count) if not self.c.is_detented(i)} if self.restore else {})
        self.reset_channels()
        if not self.restore and self.usb.has_real_data:self.usb_levels(self.usb.get_last_volumes())
    def new_profile(self,name,duplicate):
        c=self.c
        if duplicate:
            channels=c.all_channels()
        else:
            channels=default_channels(len(c.all_channels()))
            for i,ch in enumerate(channels):
                ch.update(is_midi=i>=c.hw_channel_count,volume=.30)
        target=self.pm.create(name,c.hw_channel_count,channels,c.get_channel_order(),crossfader=c.get_crossfader_state() if duplicate else None)
        if duplicate:
            for cfg in self.configs.values():
                for field in ('banks','mixes'):
                    old=cfg[field].get(self.pm.active_profile_id)
                    if old:cfg[field][target]=copy.deepcopy(old)
        self.switch(target)
    def remove_channel(self,i):
        self.cancel()
        self.drop_index(i)
        self.c.remove_midi_channel(i)
        self.reset_channels()
    def set_knob(self,i,detented,binding):
        if i not in self.visible():return
        if detented and not self.tone_binding_allowed(i,binding):return
        self.cancel()
        c=self.c
        c.set_knob(i,detented,binding)
        self.backend._update_thread_states()
        self.backend._last_applied_volumes.clear()
        self.refresh()
    def add_channel(self,binding=None):
        if binding is not None and not self.tone_binding_allowed(None,binding):return
        self.c.add_midi_channel()
        i=self.c.num_channels-1
        self.c.set_channel_volume(i,.30)
        if binding is not None:self.c.set_knob(i,True,binding)
        self.backend._poti_volumes[i]=.30
        self.backend._update_thread_states()
        self.refresh()
    def tone_binding_allowed(self,index,binding):
        if binding.get('scope')!='tone':return True
        counts=[0]*4
        for j in self.visible():
            if j==index or not self.c.is_detented(j):continue
            b=self.c.eq_binding(j)
            if b.get('scope')=='tone':
                for target in b['outputs']:counts[target]+=1
        if any(counts[i]>=TONE_SLOTS for i in binding['outputs']):
            self.notice.emit('Cada caixa aceita até seis knobs de faixa.')
            return False
        return True
    def actions(self):
        return {**ACTIONS,'bank:toggle':'Trocar Bass / Filter','bank:left':'Knob esquerdo','bank:right':'Knob direito',
                **{a:'Playlist · '+v['name'] for a,v in self.youtube.playlists.items()},**{k:'YouTube Music · '+name for k,name in youtube.ACTIONS.items()},**{'mix:'+p['id']:'Mixagem · '+p['name'] for p in self.pm.list_profiles()},
                **{k:v['name'] for k,v in self.opts['commands'].items()}}
    def youtube_defaults(self,initial=False):
        bindings=self.globals_for('main' if initial else self.editing)
        if not initial:
            self.cancel()
            for name in list(bindings):
                if name in youtube.ACTIONS:del bindings[name]
        skipped=[]
        for name,key in youtube.PRESET.items():
            if name in bindings or self.conflict(name,key):
                skipped.append(youtube.BUTTONS[key])
            else:
                bindings[name]=list(key)
        self.youtube.settings['initialized']=True
        if not initial:
            self.refresh()
            self.notice.emit('Botões já ocupados · '+', '.join(skipped) if skipped else 'Padrão da Starlight restaurado.')
    def learn(self,action):
        self.learning=action
        self.wheels.release()
        for port in self.ports.values():port.reader.set_media_learn_active(True)
        self.learn_timer.start()
        self.learned.emit()
    def cancel(self):
        self.learning=None
        self.learn_timer.stop()
        for port in self.ports.values():port.reader.set_media_learn_active(False)
        self.learned.emit()
    @pyqtSlot(int,int,int)
    def cc(self,ch,num,v):self.event_key((ch,'cc',num),v)
    @pyqtSlot(int,int,int)
    def note(self,ch,num,v):self.event_key((ch,'note',num),v)
    def event_key(self,key,value,uid="main"):
        if uid not in self.ports or not self.configs[uid]['enabled']:return
        now=time.monotonic()
        if now<self.block_until and (uid,key)==self.last_key:return
        is_press=event_is_press(key[1],value)
        if self.learning:
            if uid!=self.editing:return
            if self.learning.endswith(':touch') and key[1]!='note':return
            if continuous(self.learning) and key[1]!='cc':return
            if not is_press and not continuous(self.learning):return
            action=self.learning
            self.last_key=(uid,key)
            self.block_until=now+.25
            self.cancel()
            reason=self.bind(action,key)
            self.notice.emit(reason or 'Controle associado  ·  '+fmt(key))
            return
        action=self.ports[uid].actions.get(key)
        if action is None:return
        if action=='bank:toggle' and is_press:self.toggle_bank(uid)
        elif action=='cross':
            if self.c.get_crossfader_enabled():self.cross(value/127.)
        elif action.startswith('bank:'):return
        elif continuous(action) or is_press:
            self.execute(action,value)
    def execute(self,action,value=127):
        if action in youtube.ACTIONS or action in self.youtube.playlists:
            self.youtube.execute(action)
        elif action.startswith('dev:'):self.devices.enqueue(action,value)
        elif action in self.opts['commands']:
            if self.cool.allow(action,time.monotonic()):
                if not launch_user_command(self.opts['commands'][action]['command']):self.notice.emit('Não foi possível executar o comando.')
        elif action.startswith('mix:'):self.switch(action[4:])
        else:self.route.emit(action,value)
