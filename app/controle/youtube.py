"""Cliente local do plugin API Server do YouTube Music (Pear Desktop).

Só a fila de ações e os sinais Qt atravessam a fronteira da interface.
Nenhuma ação deste módulo usa o seletor genérico de reprodutor.
"""
import http.client
import json
import logging
import math
import os
from pathlib import Path
import queue
import secrets
import subprocess
import tempfile
import threading
import time
from urllib.parse import quote

import dbus
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from websockets.sync.client import connect

APP = 'com.github.th_ch.youtube_music'
SERVICE = 'org.mpris.MediaPlayer2.YoutubeMusic'
BASE = 'org.mpris.MediaPlayer2'
PLAYER = BASE + '.Player'
PATH = '/org/mpris/MediaPlayer2'
HOST, PORT = '127.0.0.1', 26538
MODES = ('NONE', 'ALL', 'ONE')
PRESET = {
    'yt:toggle': (1, 'note', 7), 'yt:previous': (1, 'note', 6),
    'yt:next': (1, 'note', 5), 'yt:back': (6, 'note', 0),
    'yt:forward': (6, 'note', 1), 'yt:shuffle': (6, 'note', 2),
    'yt:repeat': (6, 'note', 3),
}
BUTTONS = dict(zip(PRESET.values(), ('PLAY', 'CUE', 'SYNC', 'HOT CUE 1', 'HOT CUE 2', 'HOT CUE 3', 'HOT CUE 4')))
GROUPS = {
    'Transporte': {
        'toggle': 'Reproduzir / pausar', 'previous': 'Faixa anterior', 'next': 'Próxima faixa',
        'back': 'Voltar', 'forward': 'Avançar', 'shuffle': 'Embaralhar fila', 'repeat': 'Alternar repetição',
    },
    'Reprodução e saltos': {
        'play': 'Reproduzir', 'pause': 'Pausar', 'restart': 'Reiniciar faixa',
        **{direction + str(n): f'{name} {n} s' for n in (5, 10, 30)
           for direction, name in [('back', 'Voltar'), ('forward', 'Avançar')]},
    },
    'Repetição': {
        'all': 'Repetir fila',
        'one': 'Repetir faixa', 'none': 'Desativar repetição',
    },
    'Volume e janela': {
        'mute': 'Ativar / desativar som', 'down': 'Diminuir volume interno',
        'up': 'Aumentar volume interno', 'raise': 'Mostrar janela', 'fullscreen': 'Alternar tela cheia',
    },
}
ACTIONS = {'yt:' + k: name for group in GROUPS.values() for k, name in group.items()}
INTERACTIONS={'yt:like':'Curtir / remover curtida','yt:dislike':'Não gostei / remover avaliação'}
ACTIONS.update(INTERACTIONS)
METHODS = {'toggle': 'PlayPause', 'play': 'Play', 'pause': 'Pause', 'next': 'Next', 'previous': 'Previous'}
EMPTY = dict(reaction='',muted=False,playlist='',bridge=False,scratch='',library=[],fullscreen=False,title='', artist='', duration=0, position=0, playing=False, shuffle=False, repeat='NONE')
# The URL of a WebSocket contains a bearer credential. Never send frame/handshake logs to the journal.
WS_LOG = logging.Logger('som31.private')
WS_LOG.addHandler(logging.NullHandler())
WS_LOG.propagate = False


def jump(action, step):
    for direction, sign in (('back', -1), ('forward', 1)):
        if action.startswith(direction):
            return sign * int(action[len(direction):] or step)
    return 0


def number(raw):
    try:
        f = float(raw)
        return int(f) if math.isfinite(f) and 0 < f < 2**31 else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def event(state, msg):
    if 'song' in msg:
        song = msg['song'] or {}
        state.update(playlist=str(song.get('playlistId') or ''),reaction='',title=str(song.get('title') or ''), artist=str(song.get('artist') or ''),
                     duration=number(song.get('songDuration')), position=number(song.get('elapsedSeconds')),
                     playing=bool(song and not song.get('isPaused', True)))
    if 'isPlaying' in msg:
        state['playing'] = bool(msg['isPlaying'])
    if 'position' in msg:
        state['position'] = number(msg['position'])
    if msg.get('repeat') in MODES:
        state['repeat'] = msg['repeat']
    if 'muted' in msg:state['muted']=bool(msg['muted'])
    if 'shuffle' in msg:
        state['shuffle'] = bool(msg['shuffle'])


def save_private(path, values):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as stream:
        tmp = Path(stream.name)
        try:
            json.dump(values, stream)
            stream.flush()
            os.fchmod(stream.fileno(), 0o600)
            os.fsync(stream.fileno())
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


class Denied(Exception):
    pass


class LocalAPI:
    def __init__(self, root):
        self.file = root / 'youtube-local.json'
        try:
            saved = json.loads(self.file.read_text())
        except (OSError, ValueError):
            saved = {}
        self.client = saved.get('client') or 'Controle-de-Som-' + secrets.token_hex(16)
        self.token = saved.get('token', '')
        # If the player dialog outlives its HTTP request, wait for the user's
        # actual grant. Never write the player's client list or send a second
        # authorization prompt on a timer.
        self.pending = bool(saved.get('client') and not self.token and saved.get('pending', True))
        self.config = Path.home()/'.var/app'/APP/'config/YouTube Music/config.json'

    def granted_late(self):
        if not self.pending:
            return False
        try:
            plugin = json.loads(self.config.read_text())['plugins']['api-server']
            return (plugin.get('enabled') and plugin.get('hostname') == HOST
                    and plugin.get('port') == PORT and plugin.get('authStrategy') == 'AUTH_AT_FIRST'
                    and self.client in plugin.get('authorizedClients', []))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return False

    def available(self):
        # Don't offer a stored token to a different program occupying this port.
        result = subprocess.run(['/usr/bin/ss', '-H', '-lntp', 'sport = :' + str(PORT)],
                                capture_output=True, text=True, timeout=1)
        return any(line.split()[3:4] == [f'{HOST}:{PORT}'] and '"youtube-music"' in line
                   for line in result.stdout.splitlines())

    def request(self, path, payload=None, auth=False):
        # HTTPConnection uses neither desktop proxy settings nor redirects.
        conn = http.client.HTTPConnection(HOST, PORT, timeout=180 if auth else 9 if payload and payload.get('kind') in ('playlist','checkPlaylist') else 1.2)
        headers = {} if auth else {'Authorization': 'Bearer ' + self.token}
        data = None
        if payload:
            headers['Content-Type'] = 'application/json'
            data = json.dumps(payload)
        try:
            conn.request('POST' if payload is not None else 'GET', path, data, headers)
            response = conn.getresponse()
            if response.status in (401, 403):
                raise Denied()
            if response.status not in (200, 204):
                raise OSError('Resposta inesperada')
            raw = response.read(2**20)
            return json.loads(raw) if raw else {}
        finally:
            conn.close()

    def authorize(self):
        save_private(self.file, dict(client=self.client, pending=True))
        answer = self.request('/auth/' + quote(self.client, safe=''), {}, auth=True)
        token = answer['accessToken']
        if not isinstance(token, str) or not token:
            raise Denied()
        save_private(self.file, dict(client=self.client, token=token))
        return token

    def get(self, route):
        return self.request('/api/v1/' + route)

    def listen(self):
        return connect(f'ws://{HOST}:{PORT}/api/v1/ws?token=' + quote(self.token, safe=''),
                       proxy=None, open_timeout=1.2, close_timeout=.25, ping_interval=12,
                       ping_timeout=5, max_size=4*1024**2, logger=WS_LOG)

    def send(self, key, seconds, step):
        payload = {}
        delta = jump(key, seconds)
        if delta:
            route = 'go-back' if delta < 0 else 'go-forward'
            payload = {'seconds': abs(delta)}
        elif key == 'restart':
            route, payload = 'seek-to', {'seconds': 0}
        elif key in ('up', 'down'):
            current = round(self.get('volume')['state'])
            v = current + (step if key == 'up' else -step)
            route, payload = 'volume', {'volume': max(0, min(100, v))}
        elif key == 'fullscreen':
            route, payload = 'fullscreen', {'state': not self.get('fullscreen')['state']}
        elif key == 'repeat' or key.upper() in MODES:
            count = 1
            if key != 'repeat':
                current = self.get('repeat-mode')['mode']
                count = (MODES.index(key.upper()) - MODES.index(current)) % 3
                if not count:
                    return
            route, payload = 'switch-repeat', {'iteration': count}
        else:
            route = {'toggle': 'toggle-play', 'mute': 'toggle-mute'}.get(key, key)
        self.request('/api/v1/' + route, payload)


class Desktop:
    """Private session connection owned by the worker, with a single fixed target."""
    bus = None

    def query(self):
        if not self.bus or not self.bus.get_is_connected():
            self.bus = dbus.SessionBus(private=True)
        if not self.bus.name_has_owner(SERVICE):
            return None
        self.player = self.bus.get_object(SERVICE, PATH, introspect=False)
        info = self.player.GetAll(PLAYER, dbus_interface='org.freedesktop.DBus.Properties', timeout=.6)
        meta = info.get('Metadata', {})
        return dict(title=str(meta.get('xesam:title', '')), artist=', '.join(meta.get('xesam:artist', [])),
                    position=number(info.get('Position', 0)/1e6), duration=number(meta.get('mpris:length', 0)/1e6),
                    playing=info.get('PlaybackStatus') == 'Playing', shuffle=bool(info.get('Shuffle')),
                    repeat={'Track': 'ONE', 'Playlist': 'ALL'}.get(info.get('LoopStatus'), 'NONE'))

    def send(self, key, seconds, position):
        delta = jump(key, seconds)
        if key == 'raise':
            self.player.Raise(dbus_interface=BASE, timeout=.8)
        elif key in METHODS:
            getattr(self.player, METHODS[key])(dbus_interface=PLAYER, timeout=.8)
        elif delta or key == 'restart':
            self.player.Seek(dbus.Int64((delta or -position)*1000000), dbus_interface=PLAYER, timeout=.8)
        else:
            return False
        return True

    def launch(self):
        launcher=Path.home()/'.local/lib/som31/iniciar-youtube'
        cmd=[str(launcher)] if launcher.is_file() else ['/usr/bin/flatpak','run',APP]
        subprocess.run(['/usr/bin/systemd-run','--user','--quiet','--collect','--',*cmd],
                       timeout=3,check=True,capture_output=True)


class Worker:
    def __init__(self, root, signals):
        self.api, self.desktop = LocalAPI(root), Desktop()
        self.signals = signals
        self.jobs = queue.Queue(32)
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.run, name='YouTube Music', daemon=True)
        self.state = EMPTY.copy()
        self.last = None
        self.ws = None
        self.online = self.basic = self.pairing = False
        self.pair_result = queue.SimpleQueue()
        self.retry = self.refresh = self.starting = 0
        self.problem = ''
        self.next_grant_check = 0
        self.bridge_check=0
        self.playlist_lock=threading.Lock()

    def publish(self):
        if self.pairing:
            label = 'Autorize no YouTube Music'
        elif self.online:
            label = 'Conectado' if self.ws else 'Conectado · atualização periódica'
        elif self.starting:
            label = 'Abrindo YouTube Music…'
        elif self.problem:
            label = self.problem
        elif self.api.pending and self.basic:
            label = 'Controle básico · aguardando permissão'
        elif self.basic:
            label = 'Controle básico' if not self.api.token else 'Controle básico · reconectando'
        else:
            label = 'YouTube Music fechado'
        snapshot = dict(self.state, status=label, api=self.online, basic=self.basic, pairing=self.pairing)
        if self.last != snapshot and not self.stopping.is_set():
            self.last = snapshot
            self.signals.changed.emit(snapshot)

    def disconnect(self):
        if self.ws:
            self.ws.close()
            self.ws = None
        self.online = False
        self.state.update(bridge=False,scratch='',library=[],reaction='')
        self.retry = time.monotonic() + 3

    def denied(self):
        self.disconnect()
        self.api.token = ''
        self.problem = 'Autorize novamente'
        self.api.pending = False
        save_private(self.api.file, dict(client=self.api.client, pending=False))

    def pair(self):
        if self.online or self.pairing:
            return
        if not self.api.available():
            self.problem = 'Abra o YouTube Music com o servidor local ativo'
            self.signals.notice.emit(self.problem)
            return
        self.pairing = True
        self.api.pending = True
        self.problem = ''
        def request():
            try:
                self.pair_result.put((self.api.authorize(), ''))
            except Denied:
                self.pair_result.put(('', 'Acesso recusado'))
            except Exception:
                self.pair_result.put(('', 'Controle básico · verifique a permissão'))
        threading.Thread(target=request, name='Autorização local', daemon=True).start()

    def update(self):
        now = time.monotonic()
        if self.pairing and not self.pair_result.empty():
            self.api.token, self.problem = self.pair_result.get()
            self.pairing = False
            if self.api.token:
                self.api.pending = False
            elif self.problem == 'Acesso recusado':
                self.api.pending = False
                save_private(self.api.file, dict(client=self.api.client, pending=False))
            self.retry = self.refresh = 0
        if self.ws:
            try:
                for _ in range(32):
                    event(self.state, json.loads(self.ws.recv(timeout=0)))
            except TimeoutError:
                pass
            except Exception:
                self.disconnect()
                self.refresh = 0
        if now < self.refresh:
            return
        self.refresh = now + (.7 if self.starting else 1.5)
        try:
            data = self.desktop.query()
        except (dbus.DBusException, OSError, RuntimeError):
            data = None
        self.basic = data is not None
        if not self.pairing and self.api.pending and now >= self.next_grant_check:
            self.next_grant_check = now + 3
            if self.api.granted_late():
                self.next_grant_check = now + 30
                self.pair()
        if self.api.token and not self.pairing and now >= self.retry and not self.ws:
            self.retry = now + 5
            try:
                if self.api.available():
                    event(self.state, {'song': self.api.get('song')})
                    self.online = True
                    self.problem = ''
                    try:
                        self.ws = self.api.listen()
                    except Exception:
                        self.ws = None
            except Denied:
                self.denied()
            except (OSError, ValueError, http.client.HTTPException, subprocess.SubprocessError):
                self.disconnect()
        if self.online and not self.ws:
            try:
                event(self.state, {'song': self.api.get('song')})
                event(self.state, {'repeat': self.api.get('repeat-mode').get('mode'),
                                   'shuffle': self.api.get('shuffle').get('state')})
            except Denied:
                self.denied()
            except Exception:
                self.disconnect()
        if not self.online:
            self.state.update(data or EMPTY)
        elif data and not self.state['title'] and data['title']:
            self.state.update(data)
        if self.online:
            try:
                self.state['reaction']=self.api.get('like-state').get('state') or ''
                if now>=self.bridge_check:
                    self.bridge_check=now+4
                    try:self.state['fullscreen']=bool(self.api.get('fullscreen').get('state'))
                    except Exception:pass
                    extra=self.api.request('/api/v1/som31',{'kind':'status'})
                    self.state.update(bridge=extra.get('version')==1,scratch=extra.get('scratch',''),
                        library=extra.get('playlists',[]))
            except Exception:
                self.state.update(bridge=False,scratch='')
        if self.starting:
            if self.state['playing']:
                self.starting = 0
            elif now > self.starting:
                self.starting = 0
                self.signals.notice.emit('Escolha uma faixa no YouTube Music para iniciar.')
            elif self.state['title'] and (self.basic or self.online):
                self.starting = 0
                self.send('play', 10, 5)

    def start_playlist(self,action,entry):
        if not self.online or not self.state['bridge']:
            self.signals.notice.emit('Abra o YouTube Music pelo atalho com a extensão para iniciar playlists.')
            return
        if not self.playlist_lock.acquire(False):
            self.signals.notice.emit('Aguarde a playlist anterior abrir.')
            return
        def task():
            try:
                if not self.api.available():raise ConnectionError()
                reply=self.api.request('/api/v1/som31',dict(kind='playlist',**entry))
                if not reply.get('ok'):
                    error={'missing':'Abra a playlist na biblioteca ou informe o link.',
                           'duplicate':'Há nomes iguais. Escolha a playlist pelo link.',
                           'button':'Não encontrei o botão de reprodução da playlist.'}
                    self.signals.notice.emit(error.get(reply.get('error'),'Não foi possível iniciar a playlist.'))
                    return
                self.signals.sent.emit(action)
            except Exception:
                self.signals.notice.emit('O YouTube Music não confirmou a playlist.')
            finally:self.playlist_lock.release()
        threading.Thread(target=task,name='Playlist do YouTube Music',daemon=True).start()

    def interact(self,key):
        before=self.api.get('like-state').get('state')
        if not before:
            self.signals.notice.emit('Selecione uma faixa no YouTube Music para avaliar.')
            return
        if self.state['bridge']:
            reply=self.api.request('/api/v1/som31',dict(kind=key))
            if not reply.get('target'):raise ValueError()
        else:
            if before==key.upper():
                self.signals.notice.emit('Abra o YouTube Music com a extensão para remover a avaliação.')
                return
            self.api.send(key,0,0)
        expected='INDIFFERENT' if before==key.upper() else key.upper()
        for _ in range(7):
            if self.stopping.wait(.085):return
            current=self.api.get('like-state').get('state')
            if current==expected:
                self.state['reaction']=current
                label={'LIKE':'Curtida adicionada','DISLIKE':'Marcado como “Não gostei”',
                       'INDIFFERENT':'Curtida removida' if key=='like' else '“Não gostei” removido'}[current]
                self.signals.notice.emit('YouTube Music  ·  '+label)
                self.signals.sent.emit('yt:'+key)
                return
        self.signals.notice.emit('O YouTube Music não confirmou a avaliação.')

    def send(self, key, seconds, step):
        # Never retry a transmitted command via a second transport. Its reply may just be late.
        if self.starting and key in ('toggle', 'play'):
            return
        if key == 'pause':
            self.starting = 0
        if self.online and key != 'raise':
            try:
                if key in ('like','dislike'):
                    self.interact(key)
                    return
                self.api.send(key, seconds, step)
            except Denied:
                self.denied()
                self.signals.notice.emit('Autorize a conexão novamente.')
                return
            except Exception:
                self.disconnect()
                self.signals.notice.emit('O YouTube Music não confirmou a ação.')
                return
        elif self.basic:
            if not self.desktop.send(key, seconds, self.state['position']):
                self.signals.notice.emit('Conecte o plugin do YouTube Music para usar esta ação.')
                return
        elif key in ('toggle', 'play'):
            self.desktop.launch()
            self.starting = time.monotonic() + 30
            self.problem = ''
            self.refresh = 0
            return
        else:
            self.signals.notice.emit('YouTube Music indisponível. Use PLAY para abrir.')
            return
        self.signals.sent.emit('yt:' + key)
        self.refresh = 0

    def run(self):
        try:
            while not self.stopping.is_set():
                try:
                    self.update()
                    self.publish()
                    try:
                        job = self.jobs.get(timeout=.06 if self.ws or self.pairing else .22)
                    except queue.Empty:
                        continue
                    if not job or self.stopping.is_set():
                        break
                    key, seconds, step, queued = job
                    if key.startswith('playlist:'):
                        self.start_playlist('yt:'+key,seconds)
                    elif key == 'connect':
                        self.pair()
                    elif time.monotonic() - queued < 3:
                        if not self.online:
                            self.refresh = 0
                            self.update()
                        self.send(key, seconds, step)
                except Exception:
                    self.signals.notice.emit('Não foi possível comunicar com o YouTube Music.')
                    self.stopping.wait(.6)
        finally:
            self.disconnect()
            if self.desktop.bus:
                self.desktop.bus.close()


class Youtube(QObject):
    changed = pyqtSignal(dict)
    notice = pyqtSignal(str)
    sent = pyqtSignal(str)

    def __init__(self, mixer):
        super().__init__(mixer)
        self.m = mixer
        self.settings = mixer.opts.setdefault('youtube', {})
        for key, default in [('lights', True), ('seconds', 10), ('volume', 5)]:
            self.settings.setdefault(key, default)
        self.playlists=self.settings.setdefault('playlists',{'yt:playlist:full':dict(name='full',id='',shuffle=True)})
        self.worker = Worker(mixer.root, self)
        self.state = dict(EMPTY, status='Verificando conexão…', api=False, basic=False, pairing=False)
        self.flashes = {}
        self.timer = QTimer(self, singleShot=True, interval=180)
        self.timer.timeout.connect(self.lights)
        self.changed.connect(self.receive)
        self.sent.connect(self.flash)
        self.notice.connect(mixer.notice.emit)

    def start(self):
        self.worker.thread.start()

    def stop(self):
        self.worker.stopping.set()
        self.timer.stop()
        for port in self.m.ports.values():port.reader.set_player_lights({})
        if self.worker.thread.is_alive():
            try:
                self.worker.jobs.put_nowait(None)
            except queue.Full:
                pass
            self.worker.thread.join(2)

    def execute(self, action):
        if action not in ACTIONS and action not in self.playlists and action != 'yt:connect':
            return
        try:
            self.worker.jobs.put_nowait((action[3:], self.playlists.get(action,self.settings['seconds']), self.settings['volume'], time.monotonic()))
        except queue.Full:
            self.notice.emit('Aguarde o YouTube Music responder.')

    def receive(self, data):
        self.state = data
        for entry in self.playlists.values():
            if entry.get('id'):continue
            matches=[v['id'] for v in data.get('library',[]) if v['name'].casefold()==entry['name'].casefold()]
            if len(matches)==1:
                entry['id']=matches[0]
                self.m.save_timer.start()
        self.lights()

    def flash(self,action):
        self.flashes[action]=time.monotonic()+.26
        self.lights()

    def states(self,action):
        if action in ('yt:play','yt:pause','yt:toggle'):return ('Reproduzindo','Pausado')
        if action=='yt:repeat':return ('Repetir fila','Repetir faixa','Sem repetição')
        if action in ('yt:one','yt:all','yt:none','yt:shuffle'):return ('Ativado','Desativado')
        if action=='yt:mute':return ('Sem som','Com som')
        if action=='yt:fullscreen':return ('Tela cheia','Janela')
        if action in INTERACTIONS:return ('Marcado','Desmarcado')
        if action in self.playlists:return ('Playlist em uso','Outra playlist')
        return ('Ao executar','Em repouso')

    def phase(self,action):
        s=self.state
        if action=='yt:repeat':return ('ALL','ONE','NONE').index(s['repeat'])
        if action in ('yt:toggle','yt:play','yt:pause'):on=s['playing']
        elif action=='yt:shuffle':on=s['shuffle']
        elif action=='yt:mute':on=s['muted']
        elif action=='yt:fullscreen':on=s['fullscreen']
        elif action in ('yt:one','yt:all','yt:none'):on=s['repeat']==action[3:].upper()
        elif action in INTERACTIONS:on=s['reaction']==action[3:].upper()
        elif action in self.playlists:on=bool(s['playlist'] and s['playlist']==self.playlists[action].get('id')) or action in self.flashes
        else:on=action in self.flashes
        return 0 if on else 1

    def rules(self,uid,action):
        custom=self.m.configs[uid]['leds'].get(action,{})
        n=len(self.states(action))
        defaults=[[int(i<n-1),2.] for i in range(n)]
        if action=='yt:pause':defaults.reverse()
        return custom.get('states',defaults),custom.get('key')

    def lights(self):
        now=time.monotonic()
        self.flashes={k:t for k,t in self.flashes.items() if t>now}
        next_tick=min(self.flashes.values(),default=now+100)-now
        for uid,port in self.m.ports.items():
            cfg=self.m.configs[uid]
            values={}
            if cfg['lights'] and cfg['enabled'] and (self.state['api'] or self.state['basic']):
                bindings=self.m.globals_for(uid)
                for action in set(bindings)|set(cfg['leds']):
                    if action not in ACTIONS and action not in self.playlists:continue
                    rules,override=self.rules(uid,action)
                    key=override or bindings.get(action)
                    if not key or (key[1]=='cc' and not override):continue
                    key=tuple(key)
                    mode,hz=rules[self.phase(action)]
                    on=mode==1
                    if mode==2:
                        t=now*hz*2
                        on=int(t)%2==0
                        next_tick=min(next_tick,(1-t%1)/(hz*2))
                    value=(126 if key[0] in (6,7) and 'starlight' in cfg['device'].lower() else 127) if on else 0
                    values[key]=max(value,values.get(key,0))
            port.reader.set_player_lights(values)
        if next_tick<99:self.timer.start(max(12,round(next_tick*1000)+1))
        else:self.timer.stop()
