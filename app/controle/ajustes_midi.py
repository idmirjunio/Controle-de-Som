"""Janelas auxiliares para as portas, as regras de luz e a biblioteca do player."""
import uuid,re
from urllib.parse import urlsplit,parse_qs
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QFormLayout,QLineEdit,QSpinBox,QCheckBox,
    QDialogButtonBox,QLabel,QMessageBox)
from painel import lab,button,spin,row,combo,card

def buttons(dialog,layout,save='Salvar'):
    b=QDialogButtonBox()
    b.addButton('Cancelar',QDialogButtonBox.ButtonRole.RejectRole)
    b.addButton(save,QDialogButtonBox.ButtonRole.AcceptRole).setObjectName('primary')
    b.accepted.connect(dialog.accept)
    b.rejected.connect(dialog.reject)
    layout.addWidget(b)
    return b

def gear(label,fn):
    b=button('',fn,style='gear')
    b.setAccessibleName(label)
    b.setToolTip(label)
    icon=QIcon.fromTheme('settings-configure')
    if icon.isNull():b.setText('⚙')
    else:b.setIcon(icon)
    b.setFixedSize(34,31)
    return b

class LightDialog(QDialog):
    def __init__(self,window,action,label):
        super().__init__(window)
        self.setWindowTitle('Luzes • '+label)
        self.setMinimumWidth(510)
        self.m=window.m
        self.uid=self.m.editing
        self.action=action
        yt=self.m.youtube
        layout=QVBoxLayout(self)
        layout.setContentsMargins(20,18,20,16)
        layout.setSpacing(14)
        layout.addWidget(lab(label,'h2'))
        panel=card(layout)
        panel.addWidget(lab('LUZ DO BOTÃO','key'))
        rules,custom=yt.rules(self.uid,action)
        self.custom=QCheckBox('Usar um endereço de luz diferente do botão associado')
        self.custom.setChecked(bool(custom))
        panel.addWidget(self.custom)
        key=custom or self.m.key(action) or [0,'note',0]
        r=row(panel)
        self.kind=combo(['Nota','CC'])
        self.kind.setCurrentIndex(int(key[1]=='cc'))
        self.number=QSpinBox()
        self.number.setRange(0,127)
        self.number.setValue(key[2])
        self.channel=QSpinBox()
        self.channel.setRange(1,16)
        self.channel.setValue(key[0]+1)
        r.addWidget(self.kind);r.addWidget(self.number)
        r.addStretch();r.addWidget(lab('Canal MIDI','hint'));r.addWidget(self.channel)
        for w in [self.kind,self.number,self.channel]:
            self.custom.toggled.connect(w.setEnabled)
            w.setEnabled(bool(custom))
        panel.addWidget(lab('Automático usa a nota do vínculo. Para uma luz por CC, informe o endereço.','hint'))
        panel=card(layout)
        panel.addWidget(lab('ESTADO NO YOUTUBE MUSIC','key'))
        self.rows=[]
        for name,(mode,freq) in zip(yt.states(action),rules):
            r=row(panel)
            r.addWidget(lab(name),1)
            choice=combo(['Desligada','Ligada','Piscar'])
            choice.setCurrentIndex(mode)
            hz=spin(.2,8,.1,1,' Hz')
            hz.setValue(freq)
            hz.setEnabled(mode==2)
            choice.currentIndexChanged.connect(lambda v,w=hz:w.setEnabled(v==2))
            self.rows.append((choice,hz))
            r.addWidget(choice);r.addWidget(hz)
        panel.addWidget(lab('1 Hz equivale a uma piscada por segundo.','hint'))
        buttons(self,layout)
    def apply(self):
        key=[self.channel.value()-1,('note','cc')[self.kind.currentIndex()],self.number.value()] if self.custom.isChecked() else None
        self.m.configs[self.uid]['leds'][self.action]=dict(key=key,states=[[c.currentIndex(),h.value()] for c,h in self.rows])
        self.m.youtube.lights()
        self.m.save()

class PlaylistDialog(QDialog):
    def __init__(self,window,action):
        super().__init__(window)
        self.setWindowTitle('Playlist do YouTube Music')
        self.setMinimumWidth(510)
        self.m=window.m
        self.action=action or 'yt:playlist:'+uuid.uuid4().hex
        yt=self.m.youtube
        current=yt.playlists.get(action,{})
        layout=QVBoxLayout(self)
        layout.setContentsMargins(18,18,18,16)
        v=card(layout)
        v.addWidget(lab('Escolher na biblioteca','h2'))
        choices=self.choices=combo([])
        choices.addItem('Informar nome ou link…','')
        for entry in yt.state['library']:choices.addItem(entry['name'],entry['id'])
        v.addWidget(choices)
        self.name=QLineEdit(current.get('name',''))
        self.name.setPlaceholderText('Nome da playlist')
        self.name.setMaxLength(120)
        self.url=QLineEdit(current.get('id',''))
        self.url.setPlaceholderText('Link da playlist ou ID (opcional)')
        v.addWidget(self.name)
        v.addWidget(self.url)
        v.addWidget(lab('Se o nome se repetir ou não aparecer na biblioteca, cole o link.','hint'))
        self.shuffle=QCheckBox('Começar em ordem aleatória')
        self.shuffle.setChecked(current.get('shuffle',True))
        v.addWidget(self.shuffle)
        choices.activated.connect(self.pick)
        self.error=lab('','alert')
        layout.addWidget(self.error)
        buttons(self,layout)
    def pick(self,i):
        self.name.setText(self.choices.itemText(i) if i else '')
        self.url.setText(self.choices.itemData(i))
    def accept(self):
        name,code=self.name.text().strip(),self.url.text().strip()
        if '?' in code:
            try:code=parse_qs(urlsplit(code).query).get('list',['!'])[0]
            except ValueError:code='!'
        if not name or (code and not re.fullmatch('[a-zA-Z0-9_-]{2,160}',code)):
            self.error.setText('Confira o nome e o link da playlist.')
            return
        self.m.youtube.playlists[self.action]=dict(name=name,id=code,shuffle=self.shuffle.isChecked())
        self.m.refresh()
        super().accept()

class ControllerDialog(QDialog):
    def __init__(self,page,ports):
        super().__init__(page.w)
        self.page=page
        self.setWindowTitle('Configuração geral de controladoras')
        self.setMinimumWidth(570)
        m=self.m=page.m
        self.uid=m.editing
        cfg=m.configs[self.uid]
        lay=QVBoxLayout(self)
        lay.setContentsMargins(20,20,20,18);lay.setSpacing(12)
        v=card(lay)
        v.addWidget(lab('Controladoras MIDI','h2'))
        v.addWidget(lab('As portas ativas funcionam juntas. Selecione uma para editar seus vínculos.','hint'))
        self.selector=combo([])
        for uid,config in m.configs.items():
            status='Conectada' if m.ports[uid].online else 'Desconectada'
            self.selector.addItem(f"{config['alias']}   ·   {status}",uid)
        self.selector.setCurrentIndex(self.selector.findData(self.uid))
        self.selector.activated.connect(self.select)
        v.addWidget(self.selector)
        self.alias=QLineEdit(cfg['alias'])
        self.alias.setMaxLength(60)
        v.addWidget(self.alias)
        self.device=combo([])
        used=[config['device'] for uid,config in m.configs.items() if uid!=self.uid]
        for name in dict.fromkeys([cfg['device']]+ports):
            if name not in used:self.device.addItem(name or 'Selecione uma porta',name)
        v.addWidget(self.device)
        self.enabled=QCheckBox('Ativar esta controladora')
        self.enabled.setChecked(cfg['enabled'])
        self.feedback=QCheckBox('Enviar as posições e o estado de mudo do Mixer')
        self.feedback.setChecked(cfg['feedback'])
        v.addWidget(self.enabled);v.addWidget(self.feedback)
        r=row(v)
        self.remove=button('Remover…',self.drop,style='mini')
        self.remove.setEnabled(self.uid!='main')
        r.addWidget(self.remove);r.addStretch()
        r.addWidget(button('Reconectar',m.ports[self.uid].reader.restart_midi,style='mini'))
        v=card(lay)
        v.addWidget(lab('Adicionar uma controladora','name'))
        self.new=combo([])
        for name in ports:
            if name not in used+[cfg['device']] and not name.startswith('Midi Through'):self.new.addItem(name,name)
        r=row(v)
        add=button('Adicionar',self.add)
        if not self.new.count():
            self.new.addItem('Nenhuma outra porta MIDI disponível')
            add.setEnabled(False)
        r.addWidget(self.new,1);r.addWidget(add)
        lay.addWidget(button('Entrada MIDI, Arduino e inicialização…',self.general))
        buttons(self,lay)
    def general(self):
        self.accept()
        self.page.general()
    def save_current(self):
        m=self.m
        cfg=m.configs[self.uid]
        name=self.device.currentData() or ''
        if name!=cfg['device']:
            import wheels
            cfg['wheels']=wheels.defaults(name)
            if self.alias.text()==cfg['alias']:self.alias.setText(name.split(':')[0])
        cfg.update(device=name,alias=self.alias.text().strip() or name.split(':')[0] or 'Principal',
            enabled=self.enabled.isChecked(),feedback=self.feedback.isChecked())
        if self.uid=='main':
            m.c.midi_device=name
            m.c.midi_fader_feedback=cfg['feedback']
    def select(self,i):
        uid=self.selector.itemData(i)
        if uid==self.uid:return
        self.save_current()
        self.m.select_port(uid)
        self.done(2)
    def add(self):
        if self.m.add_port(self.new.currentData()):self.done(2)
    def drop(self):
        if self.page.w.ask('Remover controladora','Excluir os vínculos desta controladora? Os canais do Mixer serão mantidos.'):
            self.m.remove_port(self.uid)
            self.done(2)
    def accept(self):
        self.save_current()
        self.m.refresh()
        super().accept()
