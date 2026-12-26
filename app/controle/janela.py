"""Janela única com acesso pelo menu, pela bandeja e por atalhos locais."""
import sys, os, json, signal, time, socket, logging, subprocess
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QSystemTrayIcon,QMenu,QLabel,QMessageBox,QStyle,QDialog,QSizePolicy)
from PyQt6.QtCore import Qt,QTimer,QLockFile,QEvent,QSize
from PyQt6.QtNetwork import QLocalServer
from PyQt6.QtGui import QIcon, QShortcut, QKeySequence
from painel import Window, CSS, lab, button, row, RUN, BASE, LABELS, PANEL
from motor import Mixer
from bandas import set_gain,tone_outputs,tone_max,tone_setting,tone_record,gain_for_position
from audio import all_profiles,tone_profile_key
from interface import STYLE, MixerPage, ControlsPage,WheelsPage,act
from controladoras import continuous

PAGES=['mixer','eq','midi','wheels']  # Preserve existing shortcuts and saved commands.
PAGE_NAMES=('Mixer','Equalizador','Controles MIDI','Wheels')
SOCKET=RUN/'controle.sock'
SERVICE='som31-controle.service'

class Som(Window):
    def __init__(self,login=False):
        super().__init__()
        self.setWindowTitle('Controle de Som 3.1')
        self.setWindowIcon(QIcon(str(BASE/'som31.svg')))
        self.setMinimumSize(820,540)
        self.m=m=Mixer(login)
        self.shutdown_done=False
        self.layout().removeWidget(self.eq_scroll)
        self.layout().setSpacing(0)
        self.manage.menu().addSeparator()
        self.manage.menu().addAction('Sair do Controle de Som',QApplication.quit)
        nav=row(self.layout(),6)
        nav.setContentsMargins(20,12,20,12)
        icon=QLabel()
        icon.setPixmap(self.windowIcon().pixmap(32,32))
        nav.addWidget(icon)
        nav.addWidget(lab('Controle de Som','brand'))
        nav.addSpacing(14)
        self.nav=[]
        for i,text in enumerate(PAGE_NAMES):
            b=button(text,lambda _,i=i:self.select(i),True,'nav')
            nav.addWidget(b)
            self.nav.append(b)
            QShortcut(QKeySequence(f'Ctrl+{i+1}'),self,activated=lambda i=i:self.select(i))
        self.light=lab('Iniciando…','dim')
        self.light.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.light.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        nav.addWidget(self.light,1)
        self.layout().addWidget(lab('','divider'))
        self.message=QWidget()
        bar=QHBoxLayout(self.message)
        bar.setContentsMargins(22,5,22,2)
        self.text=lab('','alert')
        bar.addWidget(self.text,1)
        self.abort=button('Cancelar',m.cancel,style='mini')
        bar.addWidget(self.abort)
        self.layout().addWidget(self.message)
        self.message.hide()
        self.timeout=QTimer(self,singleShot=True,interval=4300)
        self.timeout.timeout.connect(self.message.hide)
        self.pages_ui=QStackedWidget()
        self.layout().addWidget(self.pages_ui,1)
        self.deck=MixerPage(self)
        self.controls=ControlsPage(self)
        self.wheels=WheelsPage(self)
        for widget in (self.deck.page,self.eq_scroll,self.controls.sc,self.wheels.sc):self.pages_ui.addWidget(widget)
        m.eq_gain.connect(self.apply_midi_gain)
        m.status.connect(self.status_update)
        m.updated.connect(self.status_update)
        m.updated.connect(self.sync_tones)
        self.sync_tones()
        m.route.connect(self.command)
        m.learned.connect(self.learning)
        m.notice.connect(self.note)
        self.tray=QSystemTrayIcon(self.windowIcon(),self)
        self.tray.setToolTip('Controle de Som 3.1')
        self.menu=QMenu(self)
        for i,name in enumerate(PAGE_NAMES):
            act(self.menu,name,lambda i=i:self.open_page(i))
        act(self.menu,'YouTube Music',lambda:self.request('youtube'))
        self.menu.addSeparator()
        act(self.menu,'Sair',QApplication.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.tray_click)
        QShortcut(QKeySequence('Esc'),self,activated=m.cancel)
        QShortcut(QKeySequence('Ctrl+Q'),self,activated=QApplication.quit)
        self.last_inode=None
        self.select(0)
        self.status_update()
        self.resize(min(1010,self.screen().availableGeometry().width()-42),
                    min(848,self.screen().availableGeometry().height()-55))
    def autostart(self,value=None):
        cmd=['systemctl','--user','is-enabled' if value is None else 'enable' if value else 'disable',SERVICE]
        try:
            ok=subprocess.run(cmd,capture_output=True,timeout=5).returncode==0
        except (OSError,subprocess.SubprocessError):ok=False
        if value is not None and not ok:self.note('Não foi possível mudar a inicialização.')
        return ok
    def tray_click(self,reason):
        if reason==QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible() and self.isActiveWindow():self.close()
            else:self.open_page(self.pages_ui.currentIndex())
    def open_page(self,i):
        self.select(i)
        self.showNormal()
        self.raise_()
        self.activateWindow()
    def select(self,i):
        self.m.cancel()
        if i!=1 and self.solo!=-1 and not self.busy:
            self.toggleSolo(False)
            self.reload()
        self.pages_ui.setCurrentIndex(i)
        for j,b in enumerate(self.nav):b.setChecked(i==j)
        if i==0:self.deck.eq_levels()
        self.timer.setInterval(65 if i==1 else 160)
        if i==1:self.meters()
    def note(self,text):
        if not self.isVisible() and 'YouTube Music' in text:
            self.tray.showMessage('Controle de Som',text,QSystemTrayIcon.MessageIcon.Information,3200)
        self.abort.hide()
        self.text.setText(text)
        self.message.show()
        self.timeout.start(2000 if text.startswith('YouTube Music  ·') else 4300)
    def learning(self):
        self.timeout.stop()
        k=self.m.learning
        if k:
            move=continuous(k)
            text=self.m.actions().get(k,'')
            if not text and k=='cross':text='Transição A/B'
            if not text and k.startswith('dev:'):text='Dispositivo de áudio'
            if not text and k.startswith('wheel:'):text='Wheels · '+('Toque' if k.endswith('touch') else 'Giro')
            if not text:
                index=int(k.split(':')[1])
                field='Ganho' if self.m.c.is_detented(index) else 'Volume'
                text=self.m.label(index)+' · '+(field if move else 'Silenciar')
            self.text.setText(text+('   /   Gire ou mova o controle…' if move else '   /   Pressione um botão…'))
            self.abort.show()
            self.message.show()
        else:self.message.hide()
    def status_update(self):
        m=self.m
        if not m.online:text='Conectando ao áudio…'
        elif m.c.input_mode=='usb':text='Arduino conectado' if m.serial else 'Aguardando Arduino'
        elif not m.connected:text='Aguardando MIDI'
        else:
            text=' + '.join(m.configs[uid]['alias'] for uid,p in m.ports.items() if p.online)
            if not text:text='Selecione uma controladora'
            if m.c.input_mode=='hybrid':text+='  +  USB' if m.serial else '  ·  USB ausente'
        self.light.setText(('●  ' if m.online and (m.connected or m.serial) else '○  ')+text[:44])
        self.light.setObjectName('live' if m.online and (m.connected or m.serial) else 'dim')
        self.light.style().polish(self.light)
    def refresh(self):
        super().refresh()
        if hasattr(self,'deck'):self.deck.eq_levels()
    def sync_tones(self,push=True):
        bindings=[self.m.c.eq_binding(i) for i in self.m.visible() if self.m.c.is_detented(i)]
        bindings=[b for b in bindings if b.get('scope')=='tone' and b['outputs']]
        changed=False
        for route,key,p in all_profiles(self.data):
            records=[tone_record(b,key) for b in bindings]
            if p.get('tone_knobs',[])!=records:
                p['tone_knobs']=records
                changed=True
        if changed and push:
            self.push_all()
            self.saver.start(280)
            if hasattr(self,'deck'):self.deck.eq_levels()
        return changed
    def changed(self):
        if hasattr(self,'m') and self.sync_tones(False):self.push_all()
        super().changed()
    def apply_midi_gain(self,i,db):
        binding=self.m.c.eq_binding(i)
        if binding.get('scope')=='tone' and db>0:
            self.follow_output()
            db=db*tone_max(self.data,binding,self.output)/6.
        self.apply_gain(i,db)
    def apply_gain(self,i,db):
        if i not in self.m.visible() or not self.m.c.is_detented(i):return
        self.follow_output()
        if self.busy or self.pending is not None:
            self.deck.eq_levels()
            return
        binding=self.m.c.eq_binding(i)
        if binding.get('scope')=='tone':
            if not tone_outputs(self.data,binding,self.output):return
            key=tone_profile_key(self.data,self.output)
            setting=tone_setting(binding,key)
            value=round(gain_for_position(binding,self.data,self.output,db),1)
            changed=setting['gain']!=value
            if changed:
                setting['gain']=value
                self.m.c.set_tone_gain(i,key,setting)
                self.m.save_timer.start()
        else:
            changed=set_gain(self.p,binding,db)
        if changed:
            self.changed()
            self.syncAdv()
        else:self.deck.eq_levels()
    def command(self,action,value):
        if self.busy or self.pending is not None:return
        self.follow_output()
        typ,_,tail=action.partition(':')
        if typ=='out':
            self.set_output((self.output+1)%4 if tail=='next' else int(tail))
        elif typ=='mode':
            if not self.output:self.mode(int(tail))
            else:
                self.set_output(0)
                if self.pending is not None:self.pending_mode=int(tail)
                elif not self.output:self.mode(int(tail))
        elif typ in ('level','silent'):
            i=int(tail)
            if i>=len(self.p['channels']):return
            ch=self.p['channels'][i]
            if typ=='silent':ch['mute']=not ch['mute']
            else:ch['level']=round(value*100/127)
            self.reload()
            self.changed()
    def meters(self):
        if not hasattr(self,'m'):return super().meters()
        try:ident=PANEL.stat().st_ino
        except OSError:ident=None
        if self.last_inode is not None and ident!=self.last_inode:
            for mm in self.pages:mm.close()
            self.mm=None
            self.pages=[]
        self.last_inode=ident
        if self.pages_ui.currentIndex()==1 and self.isVisible() or self.mm is None:super().meters()
        else:self.follow_output()
        if self.pending is None and hasattr(self,'pending_mode'):
            mode=self.pending_mode
            del self.pending_mode
            if not self.output:self.mode(mode)
    def closeEvent(self,event):
        if self.busy:
            event.ignore()
            return
        event.ignore()
        self.m.cancel()
        if self.solo!=-1:
            self.toggleSolo(False)
            self.reload()
        if self.saver.isActive():self.write()
        self.m.save()
        self.hide()
        self.timer.setInterval(220)
    def showEvent(self,e):
        super().showEvent(e)
        self.timer.setInterval(65 if self.pages_ui.currentIndex()==1 else 160)
    def shutdown(self):
        if self.shutdown_done:return
        self.shutdown_done=True
        self.tray.hide()
        self.timer.stop()
        if self.job is not None:
            self.canceled=True
            self.job.kill()
            self.job.waitForFinished(700)
        self.solo=-1
        self.push()
        if self.saver.isActive():self.write()
        self.m.stop()
        for mm in self.pages:mm.close()
        self.mm=None
        self.pages=[]
    def report(self):
        return dict(audio=self.m.online,midi=self.m.connected,usb=self.m.serial,perfil=self.output,
            mixagem=self.m.name,visivel=self.isVisible(),aba=self.pages_ui.currentIndex(),
            canais=[self.m.label(i) for i in self.m.visible()],bandeja=self.tray.isSystemTrayAvailable(),
            filtro=self.mm is not None,pid=os.getpid(),
            youtube={k:self.m.youtube.state[k] for k in ('api','basic','pairing','status','playing')},
            controladoras=len(self.m.ports),wheels=self.m.youtube.state.get('scratch',''),
            botoes_youtube=sum(k.startswith('yt:') for k in self.m.opts['bindings']))
    def request(self,cmd):
        if cmd=='knobs':cmd='mixer'
        if cmd=='estado':return json.dumps(self.report(),ensure_ascii=False)
        if cmd in PAGES:self.open_page(PAGES.index(cmd))
        elif cmd in ('youtube','yt-conectar'):
            self.controls.select(3)
            self.open_page(2)
            if cmd=='yt-conectar':self.m.youtube.execute('yt:connect')
        elif cmd=='mostrar':self.open_page(self.pages_ui.currentIndex())
        elif cmd=='ocultar':self.close()
        elif cmd=='--bandeja':pass
        elif cmd=='sair':QTimer.singleShot(0,QApplication.quit)
        elif cmd.startswith('mixagem '):self.m.switch(cmd.split(' ',1)[1])
        elif cmd.startswith(('mudo ','volume ')):
            parts=cmd.split()
            try:
                i=int(parts[1])-1
                if i<0:raise ValueError()
                ch=self.m.visible()[i]
                if self.m.c.is_detented(ch):return 'erro'
                if parts[0]=='mudo':self.m.backend.toggle_mute(ch)
                else:
                    v=int(parts[2])
                    if not 0<=v<=100:raise ValueError()
                    self.m.set_volume(ch,v/100.)
            except (IndexError,ValueError):return 'erro'
        else:return 'erro'
        return 'ok'

def send(cmd):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(3)
        s.connect(str(SOCKET))
        s.sendall((cmd+'\n').encode())
        return s.recv(16384).decode().strip()

def main():
    cmd=' '.join(sys.argv[1:]) or 'mostrar'
    if cmd=='knobs':cmd='mixer'
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=QLockFile(str(RUN/'painel.lock'))
    if not lock.tryLock(10):
        for _ in range(35):
            try:
                result=send(cmd)
                print(result)
                return int(result=='erro')
            except (FileNotFoundError,ConnectionRefusedError):time.sleep(.1)
        print('O painel já está aberto e não respondeu.',file=sys.stderr)
        return 1
    if cmd not in PAGES+['mostrar','--bandeja']:return 1
    app=QApplication(sys.argv)
    app.setApplicationName('som31')
    app.setDesktopFileName('som31')
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(CSS+STYLE)
    app.setWindowIcon(QIcon(str(BASE/'som31.svg')))
    startup=RUN/'mixagem-iniciada'
    login=cmd=='--bandeja' and os.environ.get('SOM31_ENTRADA')=='1' and not startup.exists()
    win=Som(login=login)
    startup.touch(mode=0o600,exist_ok=True)
    ipc=QLocalServer()
    ipc.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(str(SOCKET))
    if not ipc.listen(str(SOCKET)):raise RuntimeError(ipc.errorString())
    def connect():
        s=ipc.nextPendingConnection()
        def read():
            if not s.canReadLine():
                if s.bytesAvailable()>1024:s.disconnectFromServer()
                return
            data=bytes(s.readLine(1024)).decode(errors='replace').strip()
            s.write((win.request(data)+'\n').encode())
            s.disconnectFromServer()
        s.disconnected.connect(s.deleteLater)
        s.readyRead.connect(read)
        if s.bytesAvailable():read()
    ipc.newConnection.connect(connect)
    app.aboutToQuit.connect(win.shutdown)
    for sig in (signal.SIGINT,signal.SIGTERM):signal.signal(sig,lambda *_:app.quit())
    win.m.start()
    win.tray.show()
    if cmd!='--bandeja':win.open_page(PAGES.index(cmd) if cmd in PAGES else 0)
    result=app.exec()
    ipc.close()
    lock.unlock()
    return result
