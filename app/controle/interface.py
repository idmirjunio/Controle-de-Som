"""Controles em português para a mixagem, os dispositivos e o aprendizado MIDI."""
import uuid
import youtube
from arrastar import instalar_arraste
from bandas import targets, db_text, hz_text, channel_state, tone_outputs,tone_max,tone_setting,TONE_NAMES
from audio import tone_profile_key,tone_frequency,tone_limit
from knob import BandDial, KnobDialog
from PyQt6.QtWidgets import QSpinBox,QProgressBar
from PyQt6.QtCore import Qt, QTimer, QSignalBlocker
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QApplication,QWidget,QFrame,QSlider,QHBoxLayout,QVBoxLayout,
    QGridLayout,QScrollArea,QCheckBox,QMenu,QInputDialog,QDialog,QDialogButtonBox,
    QFormLayout,QLineEdit,QMessageBox,QComboBox,QLabel,QSizePolicy)
from painel import lab, button, row, combo, card, spin, H, V, CENTER, NAMES, LABELS
from motor import MASTER,OTHER,SPECIAL,ACTIONS,fmt,midi_ports,port_name
import serial.tools.list_ports
from ajustes_midi import gear,LightDialog,PlaylistDialog,ControllerDialog
from controladoras import BANK_NAMES,BANK_KEYS
from dispositivos import action as device_action,LABELS as CHANNEL_NAMES
from wheels import WHEEL_NAMES,defaults as wheel_defaults
from urllib.parse import unquote

STYLE="""
QFrame#region {background:#141e2b;border:1px solid #293849;border-radius:9px}
QFrame#region QLabel,QFrame#region QCheckBox,QFrame#crossbox QLabel,QFrame#crossbox QCheckBox,QFrame#crossbox QSlider {background:transparent}
QFrame#crossbox {background:#17242e;border:1px solid #304751;border-radius:10px}
QLabel#break {background:#304051;min-height:1px;max-height:1px}
QPushButton#gear {background:#263549;color:#90efda;border:1px solid #405572;padding:2px;font-size:18px}
QPushButton#gear:hover {border-color:#6be1c0;background:#2d4851}
QPushButton#nav {padding:8px 10px}
QFrame#deck {background:#1a2331;border:1px solid #324056;border-radius:12px}
QFrame#deck QLabel,QFrame#deck QSlider,QFrame#deck QCheckBox,QFrame#card QFrame#clear,QFrame#deck QWidget#clear {background:transparent}
QLabel#pct{font-size:29px;font-weight:650;color:#82ebce}
QLabel#dim{color:#93a8c0;font-size:12px}
QLabel#live{color:#6de2c2;font-size:12px;font-weight:600}
QLabel#alert{color:#ffd18f;font-weight:600}
QLabel#brand{font-size:19px;font-weight:700}
QLabel#name{font-size:15px;font-weight:650}
QPushButton#nav{background:transparent;border:0;color:#a8b6cb;font-size:14px;font-weight:600;padding:9px 11px}
QPushButton#nav:hover{background:#202c3e}
QPushButton#nav:checked{background:#1b3937;color:#8bf4d7}
QPushButton#type,QPushButton#typeEQ {border-radius:5px;padding:4px 8px;font-size:12px;font-weight:600;background:#253246;color:#b7cde3;border:1px solid #34465f}
QPushButton#typeEQ {background:#193c3b;color:#86ecd1;border-color:#256159}
QPushButton#type:hover,QPushButton#typeEQ:hover {border-color:#69dabe}
QPushButton#mini {padding:5px 9px;font-size:12px}
QPushButton#more {background:transparent;border:0;color:#b6c6da;padding:4px;font-size:16px;min-width:25px}
QPushButton#more:hover {background:#36445a;color:white}
QSlider#mix::groove:vertical{background:#344254;width:7px;border-radius:3px;margin:8px 0}
QSlider#mix::handle:vertical{height:14px;margin:0 -12px;background:#d5fff2;border-radius:4px;border:1px solid #5cdebd}
QSlider#mix::add-page:vertical{background:#56cbae;border-radius:3px}
QSlider#mix[muted="true"]::add-page:vertical{background:#b48154}
QSlider#mix[muted="true"]::handle:vertical{background:#ffd29d;border-color:#be8a57}
QLineEdit,QSpinBox{background:#101925;border:1px solid #40516a;border-radius:6px;padding:6px}
QScrollBar:vertical{background:transparent;width:10px}
QScrollBar:horizontal{background:transparent;height:12px}
QScrollBar::handle{background:#40516a;border-radius:5px;min-height:28px;min-width:28px}
QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0}
QScrollBar::add-page,QScrollBar::sub-page{background:none}
QLabel#divider{background:#2a3548;max-height:1px;min-height:1px}
"""
def section(layout,name):
    v=card(layout,12)
    v.parentWidget().setObjectName('region')
    v.setSpacing(7)
    v.addWidget(lab(name,'key'))
    return v

def act(menu,text,fn,checked=None):
    a=menu.addAction(text)
    if checked is not None:
        a.setCheckable(True)
        a.setChecked(checked)
    a.triggered.connect(lambda _=False:fn())
    return a

def clear(layout):
    while layout.count():
        item=layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():clear(item.layout())

def scroll_page():
    sc=QScrollArea()
    sc.setWidgetResizable(True)
    body=QWidget()
    sc.setWidget(body)
    v=QVBoxLayout(body)
    v.setContentsMargins(20,12,20,16)
    v.setSpacing(13)
    return sc,v

def checked(label,value,fn):
    w=QCheckBox(label)
    w.setChecked(value)
    w.clicked.connect(fn)
    return w

def name_input(parent,title,initial=''):
    text,ok=QInputDialog.getText(parent,title,'Nome',text=initial)
    return text.strip()[:80] if ok else ''

def binding_buttons(layout,m,action):
    key=m.key(action)
    b=button(fmt(key) if key else 'Associar',lambda:m.learn(action),style='mini')
    b.setMinimumWidth(146)
    b.setToolTip('Clique e mova um controle ou aperte um botão na controladora')
    layout.addWidget(b)
    clear_btn=button('×',lambda:m.bind(action,None),style='mini')
    clear_btn.setToolTip('Desvincular')
    clear_btn.setEnabled(bool(key))
    layout.addWidget(clear_btn)
    return b

class Strip(QFrame):
    def __init__(self,page,i,number):
        super().__init__()
        self.setObjectName('deck')
        self.page,self.i,self.m=page,i,page.m
        m,c=self.m,self.m.c
        self.setMinimumWidth(157 if c.compact_mode else 183)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        v=QVBoxLayout(self)
        v.setContentsMargins(14,10,14,14)
        v.setSpacing(8)
        r=row(v,5)
        self.eq=c.is_detented(i)
        numero=self.numero=lab(f'{number:02}   /   '+('MIDI' if i>=c.hw_channel_count else 'USB'),'key')
        r.addWidget(numero)
        r.addStretch()
        side=c.get_cross_side(i)
        if side!='none':
            numero.setText(f'{number:02}   /   '+('MIDI' if i>=c.hw_channel_count else 'USB'))
            group=lab(side.upper(),'live')
            group.setToolTip('Grupo '+side.upper()+' da transição')
            r.addWidget(group)
        self.more=button('•••',self.menu,style='more')
        self.more.setToolTip('Opções do canal')
        self.more.setAccessibleName('Opções de '+m.label(i))
        r.addWidget(self.more)
        self.kind=button('Detented  ▾' if self.eq else 'Standard  ▾',lambda:page.configure_knob(i),style='typeEQ' if self.eq else 'type')
        self.kind.setToolTip('Configurar tipo, frequência e canais do equalizador')
        v.addWidget(self.kind)
        title=self.title=lab(m.label(i),'name',True)
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        title.setToolTip(m.label(i))
        title.setFixedHeight(44)
        title.setMinimumWidth(1)
        title.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        v.addWidget(title)
        instalar_arraste(self,numero,title)
        self.state=lab('','dim',True)
        self.state.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        v.addWidget(self.state)
        self.val=lab('','pct',True)
        v.addWidget(self.val)
        r=row(v,0)
        r.addStretch()
        if self.eq:
            self.slider=BandDial()
            self.slider.setAccessibleName('Ganho · '+m.label(i))
            self.slider.valueChanged.connect(lambda x:page.w.apply_gain(i,x/10))
            r.addWidget(self.slider,0,Qt.AlignmentFlag.AlignCenter)
            self.mute=button('Zerar ganho',lambda:page.w.apply_gain(i,0) if self.slider.isEnabled() else page.configure_knob(i))
        else:
            self.slider=QSlider(V)
            self.slider.setObjectName('mix')
            self.slider.setRange(0,100)
            self.slider.setMinimumHeight(86 if c.compact_mode else 144)
            self.slider.setFixedWidth(40)
            self.slider.setAccessibleName(m.label(i))
            self.slider.valueChanged.connect(lambda x:m.set_volume(i,x/100))
            r.addWidget(self.slider)
            self.mute=button('Silenciar',lambda:m.backend.toggle_mute(i),True,'mute')
        r.addStretch()
        v.setStretchFactor(r,1)
        v.addWidget(self.mute)
        if not c.compact_mode:
            if i>=c.hw_channel_count:
                key=m.key('vol:'+str(i))
                self.assoc=button(fmt(key) if key else ('Associar ganho' if self.eq else 'Associar volume'),lambda:m.learn(f'vol:{i}'),style='mini')
                self.assoc.setToolTip('Vincular o ganho à controladora MIDI' if self.eq else 'Vincular volume à controladora MIDI')
                v.addWidget(self.assoc)
            else:v.addWidget(lab(f'Entrada USB {i+1}','hint',True))
        if not self.eq and not c.get_app_names(i) and not c.get_hardware_id(i):
            self.mute.setText('+ Escolher destino')
            self.mute.setCheckable(False)
            self.mute.clicked.disconnect()
            self.mute.clicked.connect(self.menu)
        self.refresh()
    def refresh_eq(self):
        binding=self.m.c.eq_binding(self.i)
        p=self.page.w.p
        if binding.get('scope')=='tone':
            data,route=self.page.w.data,self.page.w.output
            setting=tone_setting(binding,tone_profile_key(data,route))
            matches=tone_outputs(data,binding,route)
            names=['E','D','C','Sub']
            label=' + '.join(names[i] for i in sorted(matches))
            if not matches:label='Fora deste perfil'
            elif len(matches)<len(binding['outputs']):label+=f' · +{len(binding["outputs"])-len(matches)}'
            self.state.setText(label+' · '+('Adaptativo' if setting['adaptive'] else 'Fixo') if matches else label)
            maximum=tone_max(data,binding,route)
            gain=min(maximum,setting['gain'])
            with QSignalBlocker(self.slider):
                self.slider.setMaximum(round(maximum*10))
                self.slider.setValue(round(gain*10))
            self.slider.setEnabled(bool(matches))
            self.val.setText(db_text(gain) if matches else '—')
            self.kind.setText('Detented · '+TONE_NAMES[binding['category']])
            details=['Fixo' if not setting['adaptive'] else 'Adaptativo · reduz reforços quando a faixa fica forte']
            for i in binding['outputs']:
                freq=tone_frequency(binding['category'],i) if setting['auto'] else setting['freq']
                details.append(f'{NAMES[i]} · '+(f'{hz_text(freq)} · máximo +{tone_limit(binding["category"],i):g} dB' if i in matches else 'Fora deste perfil'))
            details.append('Quando há mais de um reforço da mesma faixa, o limite é compartilhado.')
            details='\n'.join(details)
            self.state.setToolTip(details)
            self.val.setToolTip(details)
            self.mute.setText('Zerar ganho' if matches else 'Configurar…')
            return
        matches=targets(p,binding)
        gains={band['gain'] for band in matches.values()}
        active=list(matches)
        missing=set(binding['outputs'])-set(active)
        quiet=[i for i,band in matches.items() if p['channels'][i]['bypass'] or not band['on']]
        short=['E','D','C','Sub']
        names=' + '.join(short[i] for i in active)
        if not binding['outputs']:names='Sem canais'
        elif not matches:names='Fora deste perfil'
        elif missing:names+='  ·  +'+str(len(missing))+' em espera'
        elif quiet:names+='  ·  EQ inativo' if len(quiet)==len(active) else '  ·  EQ parcial'
        elif set(active)-set(binding['outputs']):names+='  ·  vinculados'
        self.state.setText(names)
        details=[hz_text(binding['hz'])]
        for i in sorted(set(active)|missing):
            details.append(NAMES[i]+' · '+channel_state(p,i,matches.get(i)))
        tip='\n'.join(details)
        self.state.setToolTip(tip)
        self.val.setToolTip(tip)
        self.kind.setText(('Detented  ·  '+hz_text(binding['hz'])) if self.m.c.get_channel_label(self.i) else 'Detented  ▾')
        gain=next(iter(gains)) if len(gains)==1 else 0.
        with QSignalBlocker(self.slider):self.slider.setValue(round(gain*10))
        self.slider.setEnabled(bool(matches))
        self.val.setText(db_text(gain) if len(gains)==1 else 'Vários' if gains else '—')
        self.mute.setText('Zerar ganho' if matches else 'Configurar…')
    def refresh(self):
        if self.eq:
            self.refresh_eq()
            return
        m,i=self.m,self.i
        c=m.c
        apps=c.get_app_names(i)
        muted=m.backend.is_channel_muted(i)
        value=round(c.get_channel_volume(i)*100)
        with QSignalBlocker(self.slider):self.slider.setValue(value)
        self.val.setText(f'{value}%')
        if self.mute.isCheckable():
            self.mute.setChecked(muted)
            self.mute.setText('Ativar som' if muted else 'Silenciar')
        if self.slider.property('muted')!=muted:
            self.slider.setProperty('muted',muted)
            self.slider.style().polish(self.slider)
        own=c.get_crossfader_usb_channel_index()==i
        self.slider.setEnabled(not own)
        self.mute.setEnabled(not own)
        active=[a for a in apps if a in m.active_apps]
        if own:text='Transição A/B'
        elif OTHER in apps:text=f'{len(m.others)} sem canal próprio'
        elif c.get_hardware_id(i):text='Dispositivo'
        elif not apps:text='Livre'
        elif not active:text='Em espera'
        elif len(apps)==1:text='●  Em uso'
        else:text=f'{len(active)} de {len(apps)} em uso'
        self.state.setText(text)
        self.state.setToolTip('\n'.join(m.others if OTHER in apps else apps))
    def menu(self):
        m,c,i=self.m,self.m.c,self.i
        menu=QMenu(self)
        names=c.get_app_names(i)
        usb=i<c.hw_channel_count
        act(menu,'Tipo e vínculos do knob…',lambda:self.page.configure_knob(i))
        menu.addSeparator()
        if self.eq:
            if usb:act(menu,'Inverter controle USB',lambda:self.page.invert(i),c.invert_map[i])
            else:
                act(menu,'Associar ganho MIDI…',lambda:m.learn(f'vol:{i}'))
                if m.key(f'vol:{i}'):act(menu,'Desvincular ganho MIDI',lambda:m.bind(f'vol:{i}',None))
                if m.key(f'mute:{i}'):act(menu,'Liberar botão de mudo do Standard',lambda:m.bind(f'mute:{i}',None))
        elif c.get_crossfader_usb_channel_index()==i:
            act(menu,'Liberar controle A/B',lambda:self.page.usb_cross(None))
        else:
            apps=menu.addMenu('Aplicativos')
            for name in sorted(set(names)|{s.app_name for s in m.backend.get_active_streams()},key=str.lower):
                if name not in SPECIAL and name.strip().casefold()!=MASTER.casefold():act(apps,name,lambda n=name:self.page.app(i,n),name in names)
            act(apps,'Digitar nome…',lambda:self.page.manual(i))
            if names and not any(a in SPECIAL for a in names):
                pause=menu.addMenu('Pausar roteamento automático')
                for name in names:
                    act(pause,name,lambda n=name:self.page.pause(i,n),c.is_app_routing_paused(i,name))
            for name,display in SPECIAL.items():
                act(menu,display,lambda n=name:self.page.app(i,n),name in names)
            hw=menu.addMenu('Dispositivo de áudio')
            for kind,devs in [('sink',m.backend.get_real_sinks()),('source',m.backend.get_real_sources())]:
                for desc,name in devs:
                    code=kind+':'+name
                    act(hw,desc,lambda d=code,t=desc:self.page.hardware(i,d,t),c.get_hardware_id(i)==code)
            menu.addSeparator()
            side=menu.addMenu('Transição A/B')
            for k,t in [('none','Sem grupo'),('a','Grupo A'),('b','Grupo B')]:
                act(side,t,lambda k=k:self.page.side(i,k),c.get_cross_side(i)==k)
            if usb:act(side,'Usar como controle A/B',lambda:self.page.usb_cross(i))
            if not usb:
                midi=menu.addMenu('Vínculos MIDI')
                for k,t in [('vol','volume'),('mute','mudo')]:
                    key=f'{k}:{i}'
                    act(midi,'Associar '+t+'…',lambda k=key:m.learn(k))
                    if m.key(key):act(midi,'Desvincular '+t,lambda k=key:m.bind(k,None))
            else:act(menu,'Inverter controle USB',lambda:self.page.invert(i),c.invert_map[i])
        menu.addSeparator()
        act(menu,'Renomear canal…',lambda:self.page.rename(i))
        if not usb:act(menu,'Excluir canal…',lambda:self.page.remove(i))
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        menu.deleteLater()

class MixerPage:
    def __init__(self,window):
        self.w,self.m=window,window.m
        self.sc,self.v=scroll_page()
        m=self.m
        r=row(self.v)
        r.addWidget(lab('Mixagem','h2'))
        self.profiles=combo([])
        self.profiles.setMinimumWidth(165)
        self.profiles.activated.connect(lambda i:m.switch(self.profiles.itemData(i)))
        r.addWidget(self.profiles)
        self.options=button('Opções',self.profile_menu)
        r.addWidget(self.options)
        r.addStretch()
        self.port_menu=ControllerMenu(window,r)
        self.compact=button('Compacto',self.density,True)
        r.addWidget(self.compact)
        self.add=button('+ Canal',lambda:self.configure_knob(None),style='primary')
        r.addWidget(self.add)
        # Só os canais rolam para os lados. O cabeçalho e a transição ficam no lugar.
        self.page=self.sc
        self.sc=QScrollArea()
        self.sc.setWidgetResizable(True)
        self.sc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body=QWidget()
        self.sc.setWidget(body)
        self.striprow=QHBoxLayout(body)
        self.striprow.setContentsMargins(0,0,0,0)
        self.striprow.setSpacing(12)
        self.v.addWidget(self.sc,1)
        self.v.addSpacing(2)
        self.v.addWidget(lab('','break'))
        self.crossbox=card(self.v,14)
        self.crossbox.parentWidget().setObjectName('crossbox')
        r=row(self.crossbox,10)
        self.toggle=checked('Transição A/B',False,self.toggle_cross)
        r.addWidget(self.toggle)
        self.a=lab('A','live')
        self.b=lab('B','live')
        self.cross=QSlider(H)
        self.cross.setRange(0,1000)
        self.cross.setAccessibleName('Transição A/B')
        self.cross.valueChanged.connect(lambda x:m.cross(x/1000))
        r.addWidget(self.a)
        r.addWidget(self.cross,1)
        r.addWidget(self.b)
        r.addWidget(button('Centro',lambda:m.cross(.5),style='mini'))
        self.crosslearn=button('Associar MIDI',lambda:m.learn('cross'),style='mini')
        r.addWidget(self.crosslearn)
        self.hint=lab('','hint')
        self.hint.setWordWrap(True)
        self.crossbox.addWidget(self.hint)
        r=row(self.v)
        r.addWidget(lab('Arraste o número ou o nome para reordenar.','hint'))
        r.addStretch()
        self.info=lab('','hint')
        r.addWidget(self.info)
        self.strips={}
        m.volumes.connect(self.levels)
        m.updated.connect(self.build)
        self.build()
    def configure_knob(self,i):
        pid=self.m.pm.active_profile_id
        output=self.w.output
        key=tone_profile_key(self.w.data,output)
        self.m.cancel()
        dlg=KnobDialog(self.w,i)
        try:
            if not dlg.exec():return
            if self.m.pm.active_profile_id!=pid or key!=tone_profile_key(self.w.data,self.w.output):
                self.w.note('A mixagem mudou. Abra as opções novamente.')
                return
            detented=bool(dlg.kind.currentIndex())
            binding=dlg.binding()
            if i is None:
                self.m.add_channel(binding if detented else None)
                QTimer.singleShot(0,lambda:self.sc.horizontalScrollBar().setValue(self.sc.horizontalScrollBar().maximum()))
            else:
                self.m.set_knob(i,detented,binding)
        finally:dlg.deleteLater()
    def eq_levels(self):
        for strip in self.strips.values():
            if strip.eq:strip.refresh_eq()
    def build(self):
        m=self.m
        c=m.c
        self.profiles.clear()
        for p in m.pm.list_profiles():self.profiles.addItem(p['name'],p['id'])
        self.profiles.setCurrentIndex(self.profiles.findData(m.pm.active_profile_id))
        self.compact.setChecked(c.compact_mode)
        self.add.setEnabled(c.input_mode!='usb')
        clear(self.striprow)
        self.strips={}
        for number,i in enumerate(m.visible(),1):
            self.strips[i]=s=Strip(self,i,number)
            self.striprow.addWidget(s,1)
        if not self.strips:self.striprow.addWidget(lab('Adicione um canal para começar.','hint',True))
        self.sc.setMinimumHeight(self.striprow.minimumSize().height()+18)
        self.toggle.setChecked(c.get_crossfader_enabled())
        self.cross.setEnabled(self.toggle.isChecked())
        self.crosslearn.setText(fmt(m.key('cross')) if m.key('cross') else 'Associar MIDI')
        groups=['  +  '.join(m.label(i) for i in m.visible() if c.get_cross_side(i)==k) for k in ['a','b']]
        self.hint.setText(f'A  ·  {groups[0] or "Sem canais"}      /      B  ·  {groups[1] or "Sem canais"}' if any(groups)
                        else 'Use ••• em cada canal para escolher o grupo A ou B. No centro, os dois grupos tocam no volume ajustado.')
        self.hint.setVisible(not c.compact_mode)
        self.levels()
    def levels(self):
        for i,s in self.strips.items():
            if i in self.m.visible():s.refresh()
        with QSignalBlocker(self.cross):self.cross.setValue(round(self.m.c.get_crossfader_position()*1000))
        self.info.setText(f'{len(self.strips)} canais   ·   Ajustes salvos automaticamente')
    def profile_menu(self):
        menu=QMenu(self.w)
        m=self.m
        act(menu,'Nova mixagem…',lambda:self.profile('new'))
        act(menu,'Duplicar…',lambda:self.profile('copy'))
        act(menu,'Renomear…',lambda:self.profile('rename'))
        menu.setToolTipsVisible(True)
        restore=act(menu,'Restaurar posições USB ao trocar',self.restore,m.restore)
        restore.setToolTip('Ao trocar para esta mixagem, usa os volumes USB salvos até você mover cada controle.\nSe desmarcado, usa as posições atuais do Arduino. Não altera MIDI nem o ganho do EQ.')
        menu.addSeparator()
        act(menu,'Excluir mixagem…',lambda:self.profile('delete')).setEnabled(len(m.pm.list_profiles())>1)
        menu.exec(self.options.mapToGlobal(self.options.rect().bottomLeft()))
        menu.deleteLater()
    def profile(self,op):
        m=self.m
        pid=m.pm.active_profile_id
        if op=='delete':
            if not self.w.ask('Excluir mixagem',f'Excluir “{m.name}” e seus ajustes de volume?'):return
            m.switch('next')
            m.pm.delete(pid)
            m.forget_profile(pid)
        else:
            name=name_input(self.w,'Nome da mixagem',m.name if op=='rename' else '')
            if not name:return
            if op=='rename':m.pm.rename(pid,name)
            else:m.new_profile(name,op=='copy')
        m.refresh()
    def restore(self):
        m=self.m
        p=m.pm.active_profile
        m.restore=p['restore_fader_positions']=not m.restore
        m.pm.save_profile(p)
    def density(self,on):
        self.m.c.compact_mode=on
        self.m.refresh()
    def toggle_cross(self,on):
        self.m.c.set_crossfader_enabled(on)
        self.m.cross(self.m.c.get_crossfader_position())
        self.m.refresh()
    def side(self,i,side):
        self.m.c.set_cross_side(i,side)
        self.m.cross(self.m.c.get_crossfader_position())
        self.m.refresh()
    def usb_cross(self,i):
        c=self.m.c
        if i is not None:
            if not self.w.ask('Usar para transição','Remover os destinos deste controle USB e usá-lo para a transição A/B?'):return
            c.set_app_names(i,[])
        c.set_crossfader_usb_channel_index(i)
        self.m.refresh()
    def invert(self,i):
        self.m.c.set_inverted(i,not self.m.c.invert_map[i])
        self.m.refresh()
    def manual(self,i):
        name=name_input(self.w,'Aplicativo como aparece no áudio do KDE')
        if name:self.app(i,name)
    def app(self,i,name):
        m,c=self.m,self.m.c
        if name.strip().casefold()==MASTER.casefold() or c.is_detented(i):return
        names=c.get_app_names(i)
        if name in names:
            c.remove_app_name(i,name)
        else:
            old=c.find_channel_for_app(name)
            if old is not None and old!=i and not self.w.ask('Mover aplicativo',f'Mover {SPECIAL.get(name,name)} para este canal?'):return
            if name in SPECIAL or any(a in SPECIAL for a in names) or c.get_hardware_id(i):
                c.set_app_names(i,[])
                c.set_hardware_id(i,None)
                c.set_channel_label(i,'')
                c.set_channel_mode(i,'app')
            c.update_mapping(name,i)
        m.refresh()
    def pause(self,i,n):
        c=self.m.c
        c.set_app_routing_paused(i,n,not c.is_app_routing_paused(i,n))
        self.m.backend._update_thread_states()
        self.m.backend.sync_app_routes(i)
        self.m.refresh()
    def hardware(self,i,code,title):
        c=self.m.c
        c.set_app_names(i,[])
        remove=c.get_hardware_id(i)==code
        c.set_channel_mode(i,'app' if remove else 'hardware')
        c.set_hardware_id(i,None if remove else code)
        c.set_channel_label(i,'' if remove else title)
        self.m.capture_live(True)
        self.m.backend._poti_volumes[i]=c.get_channel_volume(i)
        self.m.backend._update_thread_states()
        self.m.refresh()
    def rename(self,i):
        s,ok=QInputDialog.getText(self.w,'Renomear canal','Nome do canal (vazio usa o destino)',text=self.m.c.get_channel_label(i) or '')
        if ok:
            self.m.c.set_channel_label(i,s.strip()[:60])
            self.m.refresh()
    def remove(self,i):
        if self.w.ask('Excluir canal',f'Remover o canal “{self.m.label(i)}” desta mixagem?'):self.m.remove_channel(i)

def clock_text(seconds):
    minutes, seconds = divmod(seconds,60)
    hours, minutes = divmod(minutes,60)
    return (f'{hours}:' if hours else '')+f'{minutes:02}:{seconds:02}'


class YoutubePanel:
    def __init__(self,page):
        self.page,self.m=page,page.m
        self.yt=page.m.youtube
        self.opts=self.yt.settings
        self.box=card(page.v,16)
        self.box.setSpacing(8)
        r=row(self.box)
        r.addWidget(lab('YouTube Music','h2'))
        self.state=lab('','live')
        self.connection=lab('','hint')
        r.addWidget(self.state)
        r.addStretch()
        r.addWidget(self.connection)
        self.connect=button('Conectar',lambda:self.yt.execute('yt:connect'),style='mini')
        self.connect.setToolTip('Permita o acesso do Controle de Som no aviso do YouTube Music.')
        r.addWidget(self.connect)
        r=row(self.box)
        self.title=lab('','name')
        self.artist=lab('','hint')
        for label in (self.title,self.artist):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        r.addWidget(self.title,3)
        r.addWidget(self.artist,2)
        self.position,self.duration=lab('','hint'),lab('','hint')
        r=row(self.box,9)
        r.addWidget(self.position)
        self.bar=QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet('QProgressBar{background:#334258;border:0;border-radius:3px}QProgressBar::chunk{background:#64dfbe;border-radius:3px}')
        r.addWidget(self.bar,1)
        r.addWidget(self.duration)
        r=row(self.box,9)
        self.led=checked('Luzes MIDI',self.m.configs[self.m.editing]['lights'],lambda v:self.change('lights',v))
        r.addWidget(self.led)
        r.addStretch()
        for name,label,maximum,suffix in [('seconds','Salto',120,' s'),('volume','Passo de volume',50,' %')]:
            r.addWidget(lab(label,'hint'))
            box=QSpinBox()
            box.setRange(1,maximum)
            box.setSuffix(suffix)
            box.setValue(self.opts[name])
            box.setKeyboardTracking(False)
            box.valueChanged.connect(lambda v,k=name:self.change(k,v))
            r.addWidget(box)
        self.box.addWidget(lab('','divider'))
        r=row(self.box)
        self.group=combo(list(youtube.GROUPS))
        self.group.currentIndexChanged.connect(self.select)
        r.addWidget(self.group)
        self.indicators=lab('','hint')
        r.addWidget(self.indicators)
        r.addStretch()
        r.addWidget(button('Restaurar padrão',self.restore,style='mini'))
        self.tip=lab('','hint')
        self.tip.setWordWrap(True)
        self.box.addWidget(self.tip)
        self.rows=QVBoxLayout()
        self.rows.setSpacing(12)
        page.v.addLayout(self.rows)
        self.yt.changed.connect(self.update)
        self.yt.sent.connect(self.feedback)
        self.highlight=QTimer(page.w,singleShot=True,interval=420)
        self.highlight.timeout.connect(lambda:self.feedback(''))
        self.names={}
        self.update(self.yt.state)

    def show(self,on):
        clear(self.rows)
        self.names={}
        self.box.parentWidget().setVisible(on)
        if on:
            self.bindings()
            self.update(self.yt.state)

    def select(self):
        self.m.cancel()
        self.bindings()

    def change(self,key,value):
        if key=="lights":self.m.configs[self.m.editing]["lights"]=value
        else:self.opts[key]=value
        self.m.save_timer.start()
        self.yt.lights()
        if key=='seconds':self.bindings()

    def restore(self):
        if self.page.w.ask('Restaurar padrão','Substituir os vínculos do YouTube Music pelos sete botões do lado esquerdo? Os controles de outros recursos serão preservados.'):
            self.m.youtube_defaults()

    def bindings(self):
        clear(self.rows)
        self.names={}
        self.led.setChecked(self.m.configs[self.m.editing]['lights'])
        v=card(self.rows,14)
        r=row(v)
        r.addWidget(lab('Comandos de mídia','h2'))
        r.addStretch()

        self.tip.setText('Clique em Associar e pressione o botão. A engrenagem configura a luz de cada ação.')
        for key,label in youtube.GROUPS[self.group.currentText()].items():
            if key in ('back','forward'):label+=f" {self.opts['seconds']} s"
            self.item(v,'yt:'+key,label)
        v=card(self.rows,14)
        r=row(v)
        r.addWidget(lab('Playlist','h2'));r.addStretch()
        r.addWidget(button('+ Playlist',lambda:self.playlist(None),style='mini'))
        for action,entry in self.yt.playlists.items():
            label=entry['name']
            r=self.item(v,action,label,entry)
        if not self.yt.playlists:v.addWidget(lab('Adicione uma playlist e escolha um botão para iniciar.','hint'))
        v=card(self.rows,14)
        v.addWidget(lab('Interações','h2'))
        for action,label in youtube.INTERACTIONS.items():self.item(v,action,label)

    def item(self,layout,action,label,entry=None):
        r=row(layout,6)
        name=self.names[action]=lab(label)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setWordWrap(True)
        r.addWidget(name,1)
        if entry:
            if tuple(self.m.key(action) or ())==(7,'note',0):r.addWidget(lab('HOT CUE 1 · D','key'))
            r.addWidget(checked('Aleatória',entry['shuffle'],lambda v:self.shuffle(entry,v)))
            r.addWidget(button('Editar',lambda:self.playlist(action),style='mini'))
            remove=button('−',lambda:self.remove_playlist(action),style='mini')
            remove.setToolTip('Excluir atalho de playlist')
            r.addWidget(remove)
        else:
            tag=youtube.BUTTONS.get(tuple(self.m.key(action) or ()))
            if tag:r.addWidget(lab(tag,'key'))
        binding_buttons(r,self.m,action)
        r.addWidget(gear('Configurar luz • '+label,lambda:self.lights(action,label)))
        b=button('Usar',lambda:self.m.execute(action),style='mini')
        if action in youtube.INTERACTIONS:b.setToolTip('Altera a avaliação na conta do YouTube Music')
        r.addWidget(b)
        return r
    def shuffle(self,entry,v):
        entry['shuffle']=v
        self.m.save_timer.start()
    def lights(self,action,label):
        dlg=LightDialog(self.page.w,action,label)
        if dlg.exec():dlg.apply()
        dlg.deleteLater()
    def playlist(self,action):
        dlg=PlaylistDialog(self.page.w,action)
        dlg.exec()
        dlg.deleteLater()
    def remove_playlist(self,action):
        if self.page.w.ask('Remover atalho','Excluir este atalho e os vínculos MIDI? A playlist do YouTube será preservada.'):
            self.yt.playlists.pop(action,None)
            for uid,cfg in self.m.configs.items():
                self.m.globals_for(uid).pop(action,None)
                cfg['leds'].pop(action,None)
            self.m.refresh()

    def feedback(self,action):
        for key,label in self.names.items():
            label.setStyleSheet('color:#72edc9;font-weight:650' if action==key else '')
        if action:self.highlight.start()

    def update(self,data):
        if not self.box.parentWidget().isVisible() and getattr(self.page,'which',0)!=3:return
        self.connection.setText(data['status'])
        self.connect.setVisible(not data['api'])
        self.connect.setEnabled(not data['pairing'])
        self.state.setText('●  Reproduzindo' if data['playing'] else ('Pausado' if data['title'] else ''))
        for label,text in ((self.title,data['title'] or 'Nenhuma faixa selecionada'),(self.artist,data['artist'])):
            label.setText(label.fontMetrics().elidedText(text,Qt.TextElideMode.ElideRight,max(100,label.width())))
            label.setAccessibleName(text)
        self.position.setText(clock_text(data['position']))
        self.duration.setText(clock_text(data['duration']) if data['duration'] else '–:––')
        self.bar.setRange(0,max(1,data['duration']))
        self.bar.setValue(min(data['position'],data['duration']))
        states=[]
        if data['shuffle']:states.append('Aleatório')
        if data['repeat']=='ALL':states.append('Repetir fila')
        if data['repeat']=='ONE':states.append('Repetir faixa')
        self.indicators.setText('  ·  '.join(states))


class ControllerMenu:
    def __init__(self,w,layout):
        self.w,self.m=w,w.m
        self.select=combo([])
        self.select.setMinimumWidth(182)
        self.select.setMaximumWidth(295)
        self.select.setToolTip('Controladora cujos vínculos serão editados')
        self.select.activated.connect(lambda i:self.m.select_port(self.select.itemData(i)))
        layout.addWidget(self.select)
        layout.addWidget(gear('Configurar controladoras',lambda:w.controls.settings()))
        self.m.updated.connect(self.refresh)
        self.m.status.connect(self.refresh)
        self.refresh()
    def refresh(self):
        with QSignalBlocker(self.select):
            self.select.clear()
            for uid,cfg in self.m.configs.items():
                self.select.addItem(('●  ' if self.m.ports[uid].online else '○  ')+cfg['alias'],uid)
            self.select.setCurrentIndex(self.select.findData(self.m.editing))

class ControlsPage:
    def __init__(self,window):
        self.w,self.m=window,window.m
        self.sc,self.v=scroll_page()
        self.sections=[]
        self.inventory=[]
        self.which=0
        r=row(self.v,6)
        for i,label in enumerate(('Dispositivos','Knobs','Comandos','YouTube Music')):
            b=button(label,lambda _,i=i:self.select(i),True)
            self.sections.append(b)
            r.addWidget(b)
        r.addStretch()
        self.select_device=ControllerMenu(window,r)
        self.box=QVBoxLayout()
        self.box.setSpacing(12)
        self.v.addLayout(self.box)
        self.youtube=YoutubePanel(self)
        self.v.addStretch()
        self.m.devices.changed.connect(self.devices)
        self.m.updated.connect(self.build)
        self.m.bank_changed.connect(self.build)
        self.select(0)
    def devices(self,inventory):
        self.inventory=inventory
        if self.which==0:self.build()
    def select(self,i):
        self.which=i
        self.m.cancel()
        self.build()
        self.sc.verticalScrollBar().setValue(0)
    def item(self,box,text,key,detail=None):
        r=row(box,8)
        name=lab(text)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setWordWrap(True)
        r.addWidget(name,1)
        if detail:r.addWidget(lab(detail,'hint'))
        binding_buttons(r,self.m,key)
        return r
    def build(self):
        clear(self.box)
        m=self.m
        for i,b in enumerate(self.sections):b.setChecked(i==self.which)
        self.youtube.show(self.which==3)
        if self.which==3:return
        tip=lab('Clique em Associar. Mova o controle para ajustar o volume ou pressione um botão para executar a ação.','hint')
        tip.setWordWrap(True)
        self.box.addWidget(tip)
        if self.which==0:
            if not self.inventory:self.box.addWidget(lab('Aguardando dispositivos de áudio…','dim'))
            cards=set()
            for d in self.inventory:
                v=card(self.box,15)
                title=row(v)
                title.addWidget(lab(d['title'],'h2'))
                title.addStretch()
                title.addWidget(lab({'sink':'Saída','source':'Entrada','card':'Inativo'}[d['kind']],'live' if d['kind']!='card' else 'hint'))
                def key(op,ch=''):return device_action(op,d['kind'],d['name'],ch)
                if d['kind']!='card':
                    self.item(v,'Usar este dispositivo',key('select'),'Padrão do KDE')
                    self.levels(v,'Dispositivo inteiro',key('volume'),key('mute'))
                if d['name']=='som31.caixas':
                    sub=section(v,'Perfis da caixa de som')
                    for action,label in ACTIONS.items():
                        if action.startswith(('out:','mode:')):self.item(sub,label,action)
                    sub=section(v,'Canais do equalizador')
                    for i,name in enumerate(NAMES):
                        self.levels(sub,name+('  ·  só 3.1' if i>1 else ''),f'level:{i}',f'silent:{i}')
                else:
                    if d['channels']:
                        sub=section(v,'Canais')
                        for ch in d['channels']:self.levels(sub,CHANNEL_NAMES.get(ch,ch),key('volume',ch),key('mute',ch))
                    if d['profiles'] and d['card'] not in cards:
                        cards.add(d['card'])
                        sub=section(v,'Perfis disponíveis')
                        if d['card']=='alsa_card.pci-0000_00_1f.3':
                            sub.addWidget(lab('O fone frontal e as caixas independentes usam Pro Audio. Outro perfil pode interrompê-los.','alert'))
                        for code,name in d['profiles']:
                            self.item(sub,name,device_action('profile','card',d['card'],code),'Ativo' if d['active']==code else '')
            available={d['name'] for d in self.inventory}|{d['card'] for d in self.inventory}
            missing=[]
            for action in m.globals_for(m.editing):
                if action.startswith('dev:'):
                    _,op,kind,dev,part=action.split(':')
                    if unquote(dev) not in available:missing.append((action,op,dev,part))
            if missing:
                v=card(self.box)
                v.addWidget(lab('Vínculos de dispositivos ausentes','h2'))
                for key,op,dev,part in missing:self.item(v,unquote(dev)+' · '+unquote(part or op),key)
        elif self.which==1:
            v=card(self.box)
            v.addWidget(lab('Mixagens do Mixer','h2'))
            for key,text in m.actions().items():
                if key.startswith('mix:'):self.item(v,text,key)
            self.item(v,'Transição A/B','cross','Controle deslizante')
            self.banks()
        else:
            v=card(self.box)
            v.addWidget(lab('Comandos pessoais','h2'))
            for key,item in m.opts['commands'].items():
                r=self.item(v,item['name'],key)
                r.addWidget(button('Editar',lambda _,k=key:self.command(k),style='mini'))
                r.addWidget(button('Excluir',lambda _,k=key:self.delete(k),style='mini'))
            if not m.opts['commands']:v.addWidget(lab('Adicione um comando para vinculá-lo a um botão MIDI.','hint'))
            v.addWidget(button('+ Adicionar comando',lambda:self.command(None)))
    def levels(self,v,name,vol,mute):
        r=row(v,7)
        r.addWidget(lab(name),1)
        r.addWidget(lab('Volume','hint'))
        binding_buttons(r,self.m,vol)
        r.addSpacing(8)
        r.addWidget(lab('Mudo','hint'))
        binding_buttons(r,self.m,mute)
    def banks(self):
        m=self.m
        uid=m.editing
        bank=m.bank_config(uid)
        v=card(self.box)
        r=row(v)
        r.addWidget(lab('Detented • Bass / Filter','h2'))
        r.addStretch()
        if 'starlight' in m.configs[uid]['device'].lower():
            r.addWidget(button('Preparar os 4 knobs',self.prepare,style='primary'))
            tip=lab('Na Starlight, Bass envia CC 2 e Filter envia CC 1 em cada lado. O botão físico alterna esses endereços.','hint')
            tip.setWordWrap(True)
            v.addWidget(tip)
            sub=section(v,'Controles nativos da Starlight')
            for name,key in zip(BANK_NAMES,BANK_KEYS):
                i=next((n for n in m.visible() if m.c.is_detented(n) and m.key(f'vol:{n}')==key),None)
                r=row(sub)
                r.addWidget(lab(name),1)
                r.addWidget(lab(fmt(key),'hint'))
                r.addWidget(lab(m.label(i) if i is not None else 'Livre','live' if i is not None else 'dim'))
        v.addWidget(checked('Ler um botão MIDI separado para alternar Bass e Filter',bank['enabled'],self.enable_bank))
        if not bank['enabled']:return
        sub=section(v,'Banco atual  ·  '+('Filter' if m.ports[uid].bank else 'Bass'))
        self.item(sub,'Botão de troca','bank:toggle')
        hint=lab('Para controles com o mesmo CC nos dois bancos, associe os giros abaixo e escolha os quatro destinos Detented no Mixer.','hint')
        hint.setWordWrap(True)
        sub.addWidget(hint)
        for side,name in [('left','Giro esquerdo'),('right','Giro direito')]:self.item(sub,name,'bank:'+side)
        grid=QGridLayout()
        sub.addLayout(grid)
        for n,label in enumerate(BANK_NAMES):
            dest=combo([])
            dest.addItem('Sem destino',None)
            for i in m.visible():
                if m.c.is_detented(i):dest.addItem(f'{m.visible().index(i)+1}  ·  {m.label(i)}',i)
            dest.setCurrentIndex(max(0,dest.findData(bank['targets'][n])))
            dest.activated.connect(lambda index,n=n,w=dest:self.bank_dest(n,w.itemData(index)))
            grid.addWidget(lab(label,'hint'),n//2*2,n%2)
            grid.addWidget(dest,n//2*2+1,n%2)
    def bank_dest(self,n,i):
        self.m.bank_config(self.m.editing)['targets'][n]=i
        self.m.refresh()
    def enable_bank(self,on):
        self.m.bank_config(self.m.editing)['enabled']=on
        self.m.refresh()
    def prepare(self):
        error=self.m.prepare_bank()
        self.w.note(error or 'Quatro posições prontas. Ajuste as faixas e os canais no Mixer.')
    def settings(self):
        while True:
            dialog=ControllerDialog(self,midi_ports())
            result=dialog.exec()
            dialog.deleteLater()
            if result!=2:break
    def command(self,key):
        dialog=QDialog(self.w)
        dialog.setWindowTitle('Comando pessoal')
        dialog.setMinimumWidth(540)
        form=QFormLayout(dialog)
        current=self.m.opts['commands'].get(key,{})
        name=QLineEdit(current.get('name',''))
        line=QLineEdit(current.get('command',''))
        form.addRow('Nome',name)
        form.addRow('Comando',line)
        form.addRow(lab('Ao pressionar o botão, este comando será executado na sua sessão.','hint'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if not dialog.exec() or not line.text().strip() or not name.text().strip():return
        self.m.opts['commands'][key or 'cmd:'+uuid.uuid4().hex]=dict(name=name.text().strip(),command=line.text().strip())
        self.m.refresh()
    def delete(self,key):
        if self.w.ask('Comando pessoal','Excluir o comando e seu vínculo MIDI?'):
            self.m.opts['commands'].pop(key)
            for uid in self.m.ports:self.m.globals_for(uid).pop(key,None)
            self.m.refresh()
    def general(self):
        m,c=self.m,self.m.c
        dialog=QDialog(self.w)
        dialog.setWindowTitle('Controladora e inicialização')
        dialog.setMinimumWidth(530)
        form=QFormLayout(dialog)
        form.setSpacing(14)
        mode=combo(['MIDI','USB · Arduino','MIDI + USB'])
        modes=['midi_only','usb','hybrid']
        mode.setCurrentIndex(modes.index(c.input_mode))
        form.addRow('Usar',mode)
        usb=combo(['Automática']+[p.device for p in serial.tools.list_ports.comports()])
        usb.setEditable(True)
        usb.setCurrentText(c.hardware_port or 'Automática')
        form.addRow('Porta do Arduino',usb)
        baud=combo([str(n) for n in [9600,19200,38400,57600,115200,230400]])
        baud.setCurrentText(str(c.baud_rate))
        form.addRow('Velocidade da porta',baud)
        exponent=spin(1,3,.1,2)
        exponent.setValue(c.get_volume_exponent())
        form.addRow('Curva de volume USB',exponent)
        threshold=spin(.1,10,.1,1,' %')
        threshold.setValue(100*c.threshold)
        form.addRow('Variação mínima USB',threshold)
        def enable(index):
            for widget in [usb,baud,exponent,threshold]:widget.setEnabled(index!=0)
        mode.currentIndexChanged.connect(enable)
        enable(mode.currentIndex())
        login=QCheckBox('YouTube Music em 30% ao entrar no KDE')
        login.setChecked(m.opts.get('login30',False))
        form.addRow('',login)
        start=QCheckBox('Iniciar na bandeja do KDE')
        start.setChecked(self.w.autostart())
        form.addRow('',start)
        form.addRow(lab('Controle de volume   ·   NativMix 1.1.4   ·   Christian Möllmann   ·   GPLv3+','hint'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if not dialog.exec():return
        if start.isChecked()!=self.w.autostart():self.w.autostart(start.isChecked())
        c.input_mode=modes[mode.currentIndex()]
        port=usb.currentText().strip()
        c.hardware_port=None if port=='Automática' or not port else port
        c.auto_search_device=c.hardware_port is None
        m.usb.set_port(c.hardware_port)
        c.baud_rate=int(baud.currentText())
        c.set_volume_exponent(exponent.value())
        c.threshold=threshold.value()/100.
        m.opts['login30']=login.isChecked()
        m.reset_channels(True)
        m.midi.restart_midi()

class WheelsPage:
    def __init__(self,window):
        self.w,self.m=window,window.m
        self.sc,self.v=scroll_page()
        r=row(self.v)
        r.addWidget(lab('Wheels','h1'))
        self.bridge=lab('','live')
        r.addWidget(self.bridge,1)
        self.menu=ControllerMenu(window,r)
        self.box=QVBoxLayout()
        self.box.setSpacing(12)
        self.v.addLayout(self.box)
        self.v.addStretch()
        self.m.updated.connect(self.build)
        self.m.youtube.changed.connect(self.status)
        self.build()
    def status(self,s):
        text='YouTube Music  ·  '
        if not s.get('bridge'):text+='aguardando extensão'
        elif s.get('scratch')!='pronto':text+='somente pitch bend'
        elif not s['playing']:text+='pronto  ·  pausado'
        else:text+='conectado'
        self.bridge.setText(text)
    def change(self,k,v):
        self.m.configs[self.m.editing]['wheels'][k]=v
        self.m.configure_ports()
        self.m.save_timer.start()
    def build(self):
        clear(self.box)
        m=self.m
        self.status(m.youtube.state)
        opt=m.configs[m.editing]['wheels']
        v=card(self.box,16)
        r=row(v)
        r.addWidget(checked('Ativar rodas',opt['enabled'],lambda val:self.change('enabled',val)))
        r.addStretch()
        status=lab('Em repouso','live')
        r.addWidget(status)
        m.wheels.progress.connect(status.setText)
        v.addWidget(lab('As duas rodas atuam na faixa em reprodução. O primeiro toque tem prioridade.','hint'))
        play=row(v,15)
        for key,title,tip in [('scratch','Scratch','Toque a superfície e gire para frente ou para trás.'),('pitch','Pitch bend','Gire a borda para variar a velocidade por um instante.')]:
            sub=section(play,'Superfície' if key=='scratch' else 'Borda')
            sub.addWidget(checked(title,opt[key],lambda val,k=key:self.change(k,val)))
            note=lab(tip,'hint');note.setWordWrap(True);sub.addWidget(note)
        r=row(self.box,12)
        for side in range(2):
            v=card(r,15)
            v.addWidget(lab('Roda esquerda' if side==0 else 'Roda direita','h2'))
            for k,name in WHEEL_NAMES.items():
                line=row(v,5)
                line.addWidget(lab(name),1)
                binding_buttons(line,m,f'wheel:{side}:{k}')
        v=card(self.box)
        v.addWidget(lab('Resposta do giro','h2'))
        grid=QGridLayout()
        grid.setHorizontalSpacing(14);grid.setVerticalSpacing(12)
        v.addLayout(grid)
        for n,(k,title,lo,hi,step,dec,unit) in enumerate([
             ('sensitivity','Sensibilidade',.1,4,.1,1,' ×'),('acceleration','Aceleração',0,2,.05,2,''),
             ('bend','Pitch máximo',1,35,1,0,' %'),('debounce','Estabilizar toque',0,80,1,0,' ms'),
             ('noise','Ignorar passos até',0,6,1,0,'')]):
            f=spin(lo,hi,step,dec,unit)
            f.setButtonSymbols(f.ButtonSymbols.UpDownArrows)
            f.setValue(opt[k])
            f.valueChanged.connect(lambda val,k=k:self.change(k,val))
            grid.addWidget(lab(title),n//2,(n%2)*2)
            grid.addWidget(f,n//2,(n%2)*2+1)
        encoding=combo(['1 / 127  ·  relativo','Centro em 64','Sinal e magnitude'])
        encoding.setCurrentIndex(opt['encoding'])
        encoding.activated.connect(lambda val:self.change('encoding',val))
        grid.addWidget(lab('Valores MIDI'),2,2);grid.addWidget(encoding,2,3)
        r=row(v)
        r.addWidget(checked('Inverter direção',opt['invert'],lambda val:self.change('invert',val)))
        r.addStretch()
        r.addWidget(button('Restaurar resposta',self.restore,style='mini'))
        tip=lab('Na Starlight, mantenha o filtro em 0 para reconhecer passos unitários. O scratch usa os últimos segundos de áudio.','hint')
        tip.setWordWrap(True)
        v.addWidget(tip)
    def restore(self):
        cfg=self.m.configs[self.m.editing]
        opt=cfg['wheels']
        opt.update({k:v for k,v in wheel_defaults(cfg['device']).items() if k not in ('keys','enabled')})
        self.m.refresh()
