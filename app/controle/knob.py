"""Controles do ganho de uma banda do EQ, com trava em 0 dB."""
import math

from PyQt6.QtCore import Qt, QPointF, QRectF, QSize
from PyQt6.QtGui import QColor, QPainter, QPen, QLinearGradient
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDial,
                            QVBoxLayout, QGridLayout, QWidget, QCheckBox,QDoubleSpinBox)
from painel import lab, row, card
from bandas import catalog, channel_state, hz_text, position_db, targets,db_text,tone_setting,tone_outputs
from audio import NAMES,TONE_DEFAULTS,TONE_SLOTS,tone_profile_key,tone_frequency,physical_channels


class BandDial(QDial):
    """Valor em décimos de dB. Cada metade do curso tem sua própria escala."""
    def __init__(self):
        super().__init__()
        self.setRange(-120, 60)
        self.setValue(0)
        self.setSingleStep(1)
        self.setPageStep(10)
        self.setMinimumSize(116, 116)
        self.setMaximumSize(164, 164)
        self.setCursor(Qt.CursorShape.SizeVerCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip('Arraste para cima ou para baixo. Use as setas para ajustar 0,1 dB.\nClique duas vezes para voltar a 0 dB.')
        self.start = None

    def sizeHint(self):
        return QSize(156, 156)

    def fraction(self):
        return self.value() / (120 if self.value() < 0 else self.maximum())

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width()/2, self.height()/2)
        scale = min(self.width(),self.height())/160
        p.scale(scale,scale)
        if not self.isEnabled():
            p.setOpacity(.42)
        angle = self.fraction()*135
        accent = QColor('#6ce2c1' if angle >= 0 else '#8abaf5')
        def point(a,r):
            t = math.radians(a)
            return QPointF(math.sin(t)*r,-math.cos(t)*r)
        ring = QRectF(-54,-54,108,108)
        p.setPen(QPen(QColor('#38485e'),6,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.drawArc(ring,225*16,-270*16)
        p.setPen(QPen(accent,6,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        if angle:p.drawArc(ring,90*16,round(-angle*16))
        for k in range(-12,13):
            p.setPen(QPen(accent if not k else QColor('#8b9fb7' if k%3==0 else '#4b5a72'), 2.6 if not k else 1.25))
            p.drawLine(point(k*11.25,62),point(k*11.25,72 if not k else 68 if k%3==0 else 65))
        fill = QLinearGradient(0,-45,0,46)
        fill.setColorAt(0,QColor('#36465e'))
        fill.setColorAt(1,QColor('#1f2a3d'))
        p.setPen(QPen(accent if self.hasFocus() else QColor('#50647d'),1.5))
        p.setBrush(fill)
        p.drawEllipse(QPointF(),44,44)
        p.setPen(QPen(accent,4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.drawLine(point(angle,21),point(angle,37))
        p.setPen(QColor('#b4c6db'))
        for x,label in [(-49,'−12'),(0,'0'),(49,f'+{self.maximum()/10:g}')]:
            p.drawText(QRectF(x-20,52,40,22),Qt.AlignmentFlag.AlignCenter,label)
        p.end()

    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:
            self.start=(e.globalPosition(), self.fraction())
            self.setSliderDown(True)
            e.accept()

    def mouseMoveEvent(self,e):
        if self.start is not None and e.buttons() & Qt.MouseButton.LeftButton:
            origin,start=self.start
            delta=e.globalPosition()-origin
            scale=500 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 115
            value=start+(delta.x()-delta.y())/scale
            if abs(value)<.024:value=0
            value=max(-1.,min(1.,value))
            self.setValue(round(value*(120 if value<0 else self.maximum())))
            e.accept()

    def mouseReleaseEvent(self,e):
        self.start=None
        self.setSliderDown(False)
        e.accept()

    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton:
            # Com ganhos diferentes, o mostrador já está no centro.
            if self.value()==0:self.valueChanged.emit(0)
            else:self.setValue(0)
            e.accept()

    def wheelEvent(self,e):
        if e.angleDelta().y():
            self.setValue(self.value()+(1 if e.angleDelta().y()>0 else -1))
        e.accept()


class KnobDialog(QDialog):
    def __init__(self, window, index=None):
        super().__init__(window)
        self.w=window
        self.index=index
        self.profile_key=tone_profile_key(window.data,window.output)
        c=window.m.c
        existing=index is not None
        self.setWindowTitle('Configurar knob' if existing else 'Novo canal')
        self.setMinimumWidth(460)
        v=QVBoxLayout(self)
        v.setContentsMargins(20,18,20,18)
        v.setSpacing(14)
        v.addWidget(lab('Tipo de knob','h2'))
        self.kind=QComboBox()
        self.kind.addItems(['Standard  ·  Padrão','Detented  ·  Com trava central'])
        self.kind.setCurrentIndex(int(existing and c.is_detented(index)))
        v.addWidget(self.kind)
        self.summary=lab('','hint')
        self.summary.setWordWrap(True)
        v.addWidget(self.summary)
        box=card(v)
        self.settings=box.parentWidget()
        options=row(box)
        options.addWidget(lab('Faixa'))
        self.family=QComboBox()
        self.family.addItems(['Banda específica do EQ','Graves','Médios','Agudos'])
        options.addWidget(self.family,1)
        self.initial=c.eq_binding(index) if existing else dict(hz=125,outputs=[])
        tone_initial=(tone_setting(self.initial,self.profile_key)
                      if self.initial.get('scope')=='tone' else
                      dict(freq=85.,q=.7,auto=True,adaptive=False,gain=0.))
        self.family.setCurrentIndex(1+self.initial['category'] if self.initial.get('scope')=='tone' else 0)
        line=row(box)
        self.old_label=lab('Banda de frequência')
        line.addWidget(self.old_label)
        self.freq=QComboBox()
        self.freq.setMinimumWidth(184)
        self.freq.setAccessibleName('Banda de frequência')
        line.addWidget(self.freq,1)
        self.available=catalog(window.data)
        current={b['freq'] for ch in window.p['channels'] for b in ch['bands']}
        old_hz=self.initial.get('hz',125)
        for hz in sorted(set(self.available)|{old_hz}):
            extra='' if hz in current else '  ·  outro perfil' if hz in self.available else '  ·  ausente'
            self.freq.addItem(hz_text(hz)+extra,hz)
            if hz==old_hz:self.freq.setCurrentIndex(self.freq.count()-1)
        self.tone_box=QWidget()
        tone_grid=QGridLayout(self.tone_box)
        tone_grid.setContentsMargins(0,0,0,0)
        tone_grid.addWidget(lab('Comportamento'),0,0)
        self.behavior=QComboBox()
        self.behavior.addItems(['Fixo','Adaptativo'])
        self.behavior.setCurrentIndex(int(tone_initial['adaptive']))
        tone_grid.addWidget(self.behavior,0,1)
        self.auto=QCheckBox('Frequência adequada a cada caixa')
        self.auto.setChecked(tone_initial['auto'])
        tone_grid.addWidget(self.auto,1,0,1,2)
        tone_grid.addWidget(lab('Centro em Hz'),2,0)
        self.center=QDoubleSpinBox()
        self.center.setRange(20,20000)
        self.center.setDecimals(1)
        self.center.setValue(tone_initial['freq'])
        tone_grid.addWidget(self.center,2,1)
        tone_grid.addWidget(lab('Largura Q'),3,0)
        self.width=QDoubleSpinBox()
        self.width.setRange(.1,16.)
        self.width.setSingleStep(.1)
        self.width.setValue(tone_initial['q'])
        tone_grid.addWidget(self.width,3,1)
        box.addWidget(self.tone_box)
        box.addWidget(lab('CANAIS DO EQUALIZADOR','key'))
        self.outputs=[]
        self.labels=[]
        grid=QGridLayout()
        grid.setVerticalSpacing(12)
        box.addLayout(grid)
        for i,name in enumerate(NAMES):
            cb=QCheckBox(name)
            cb.setChecked(i in self.initial['outputs'])
            cb.toggled.connect(self.update_details)
            self.outputs.append(cb)
            grid.addWidget(cb,i,0)
            state=lab('','hint')
            state.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
            self.labels.append(state)
            grid.addWidget(state,i,1)
        self.hint=lab('','hint')
        self.hint.setWordWrap(True)
        self.hint.setMinimumHeight(38)
        box.addWidget(self.hint)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.ok.setText('Salvar' if existing else 'Adicionar')
        self.ok.setObjectName('primary')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Cancelar')
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        v.addWidget(self.buttons)
        self.freq.currentIndexChanged.connect(self.update_details)
        self.family.currentIndexChanged.connect(self.update_details)
        self.family.currentIndexChanged.connect(self.family_changed)
        self.auto.toggled.connect(self.update_details)
        self.behavior.currentIndexChanged.connect(self.update_details)
        self.center.valueChanged.connect(self.update_details)
        self.width.valueChanged.connect(self.update_details)
        self.kind.currentIndexChanged.connect(self.update_details)
        self.update_details()

    def binding(self):
        if self.family.currentIndex():
            category=self.family.currentIndex()-1
            same=self.initial.get('scope')=='tone' and self.initial['category']==category
            profiles=dict(self.initial.get('profiles',{})) if same else {}
            setting=dict(freq=self.center.value(),adaptive=bool(self.behavior.currentIndex()),
                         q=self.width.value(),auto=self.auto.isChecked(),
                         gain=tone_setting(self.initial,self.profile_key)['gain'] if same else 0.)
            profiles[self.profile_key]=setting
            default={k:v for k,v in setting.items() if k!='gain'}
            if same:default={k:self.initial[k] for k in default}
            return dict(scope='tone',category=category,**default,profiles=profiles,
                        outputs=[i for i,cb in enumerate(self.outputs) if cb.isChecked()])
        return dict(hz=self.freq.currentData(),outputs=[i for i,cb in enumerate(self.outputs) if cb.isChecked()])
    def family_changed(self,i):
        if i>0:
            self.center.setValue(TONE_DEFAULTS[i-1])

    def update_details(self):
        eq=self.kind.currentIndex()==1
        self.settings.setVisible(eq)
        tone=eq and self.family.currentIndex()>0
        self.summary.setText(('Controle a intensidade de graves, médios ou agudos. No modo Adaptativo, o reforço diminui em trechos fortes.' if tone else
            'Controle o ganho de uma banda entre −12 e +6 dB. A trava central fica em 0 dB. O ganho só muda ao mover o knob.') if eq else
            'Controle o volume de aplicativos ou dispositivos. Configure o destino pelo menu ••• do canal.')
        for widget in (self.old_label,self.freq):widget.setVisible(eq and not tone)
        self.tone_box.setVisible(tone)
        self.center.setEnabled(not self.auto.isChecked())
        self.ok.setEnabled(True)
        if eq:
            b=self.binding()
            if tone:
                available=set(physical_channels(self.w.data,self.w.output))
                settings=tone_setting(b,self.profile_key)
                counts=[0]*4
                for j in self.w.m.visible():
                    if j==self.index or not self.w.m.c.is_detented(j):continue
                    other=self.w.m.c.eq_binding(j)
                    if other.get('scope')=='tone':
                        for i in other['outputs']:counts[i]+=1
                full=False
                for i,(cb,label) in enumerate(zip(self.outputs,self.labels)):
                    cb.setEnabled(counts[i]<TONE_SLOTS or cb.isChecked())
                    if counts[i]>=TONE_SLOTS:
                        label.setText('Limite de knobs')
                        full|=cb.isChecked()
                    elif i not in available:label.setText('Outro perfil')
                    else:label.setText(hz_text(tone_frequency(b['category'],i) if settings['auto'] else settings['freq']))
                self.ok.setEnabled(not full)
                self.hint.setText('Máximo de seis controles de faixa por caixa. Desmarque os canais no limite.' if full else
                    'Cada caixa usa seu limite de reforço. Canais fora deste perfil continuam vinculados. Modo e ajuste são salvos no perfil atual.')
                self.layout().activate()
                self.adjustSize()
                return
            hz=b['hz']
            possible=self.available.get(hz,set())
            matches=targets(self.w.p,dict(hz=hz,outputs=list(range(4))))
            for i,(cb,label) in enumerate(zip(self.outputs,self.labels)):
                allowed=i in possible or (hz==self.initial.get('hz') and i in self.initial['outputs'])
                cb.setEnabled(allowed or cb.isChecked())
                label.setText(channel_state(self.w.p,i,matches.get(i)) if i in possible else 'Banda indisponível')
                if cb.isChecked() and not allowed:self.ok.setEnabled(False)
            if not self.ok.isEnabled():
                tip='Escolha outra frequência ou desmarque os canais com banda indisponível.'
            elif not b['outputs']:
                tip='Sem canais selecionados, o knob fica livre para configurar depois.'
            else:
                tip='Os vínculos voltam a funcionar quando o canal e a frequência estiverem disponíveis.'
                if self.w.p['link'] and len(set(b['outputs']) & {0,1})==1:
                    tip+=' As frontais estão vinculadas no EQ e serão ajustadas juntas.'
            self.hint.setText(tip)
        self.layout().activate()
        self.adjustSize()
