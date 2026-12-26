#!/usr/bin/python3
import sys,time,subprocess as sp
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF, QProcess, QLockFile, QStandardPaths
from PyQt6.QtGui import QColor,QPainter,QPen,QPainterPath,QLinearGradient,QIcon,QFont
from PyQt6.QtWidgets import (QApplication,QWidget,QFrame,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,QPushButton,QToolButton,QComboBox,QMenu,QMessageBox,QFileDialog,QSlider,QDoubleSpinBox,QCheckBox,QStackedWidget,QScrollArea,QSizePolicy,QAbstractSpinBox)
from audio import *
H=Qt.Orientation.Horizontal
V=Qt.Orientation.Vertical
CENTER=Qt.AlignmentFlag.AlignCenter
ACC='#65e1c1'
CSS="""
QPushButton::menu-indicator{subcontrol-position:right center;right:4px}
QWidget{color:#eaf0f7;background:#121720;font-family:"Noto Sans";font-size:13px}
QFrame#card{background:#1a2230;border:1px solid #2d394b;border-radius:13px}
QFrame#card QLabel,QFrame#card QCheckBox,QFrame#card QSlider,QLabel{background:transparent}
QLabel#h1{font-size:22px;font-weight:700}
QLabel#h2{font-size:16px;font-weight:650}
QLabel#hint{font-size:12px;color:#aab9cd}
QLabel#key{font-size:11px;color:#8fa5bd;font-weight:650;letter-spacing:1px}
QPushButton,QToolButton,QComboBox,QDoubleSpinBox{background:#243045;border:1px solid #36455d;border-radius:7px;padding:7px 12px;font-weight:500}
QDoubleSpinBox{padding:6px 5px;min-width:62px}
QComboBox{padding:6px 9px}
QComboBox QAbstractItemView{background:#213046;selection-background-color:#335678;padding:5px}
QPushButton:hover,QToolButton:hover,QDoubleSpinBox:focus,QComboBox:hover{background:#2a3b51;border-color:#6286a4}
QPushButton:pressed{background:#3e566c}
QPushButton:checked,QPushButton#primary{background:#60debc;border:1px solid #60debc;color:#10221e;font-weight:650}
QPushButton#primary:hover{background:#83ebcf}
QPushButton#channel{font-size:15px;font-weight:600;text-align:left;border-radius:10px;padding:10px 13px 22px;color:#d8e2f0;background:#1b2433}
QPushButton#channel:checked{background:#173934;border:1px solid #54cbb0;color:#89f0d4}
QPushButton#channel:hover{border-color:#74bfae}
QPushButton#mute:checked{background:#ffc381;color:#32210f;border-color:#ffc381}
QPushButton:disabled,QComboBox:disabled,QDoubleSpinBox:disabled,QLabel:disabled{color:#697d96}
QSlider::groove:vertical{background:#37475f;width:5px;border-radius:2px;margin:5px 0}
QSlider::add-page:vertical{background:#48bda0;border-radius:2px}
QSlider::handle:vertical{background:#edfffb;height:12px;margin:0 -7px;border:1px solid #8ed9cd;border-radius:4px}
QSlider::groove:horizontal{height:5px;background:#37475f;border-radius:2px}
QSlider::sub-page:horizontal{background:#53ceaf;border-radius:2px}
QSlider::handle:horizontal{width:12px;background:#dffff6;margin:-5px 0;border-radius:6px}
QCheckBox{spacing:7px}
QCheckBox::indicator{height:15px;width:15px;border-radius:4px;background:#121925;border:1px solid #566882}
QCheckBox::indicator:checked{background:#6ae2c1;border:3px solid #216552;width:11px;height:11px}
QMenu{background:#202b3c;padding:6px;border:1px solid #354258}
QMenu::item{padding:7px 20px;border-radius:4px}
QMenu::item:selected{background:#315366}
QMenu::separator{height:1px;background:#405064;margin:5px 4px}
QScrollArea,QStackedWidget{border:0;background:transparent}
QToolTip{color:white;background:#192435;border:1px solid #3f5978;padding:5px}
"""
def lab(s,style='',center=False):
    o=QLabel(s);o.setObjectName(style)
    if center:o.setAlignment(CENTER)
    return o
def button(text,fn=None,toggle=False,style=''):
    b=QPushButton(text);b.setObjectName(style);b.setCheckable(toggle)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if fn:b.clicked.connect(fn)
    return b
def row(layout,space=10):
    r=QHBoxLayout();r.setSpacing(space);layout.addLayout(r);return r
def card(layout,margin=16):
    w=QFrame();w.setObjectName('card');v=QVBoxLayout(w);v.setContentsMargins(margin,margin,margin,margin);v.setSpacing(10);layout.addWidget(w);return v
def spin(lo,hi,step,dec,suffix=''):
    e=QDoubleSpinBox();e.setRange(lo,hi);e.setDecimals(dec);e.setSingleStep(step);e.setSuffix(suffix)
    e.setKeyboardTracking(False);e.setAlignment(CENTER);e.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    return e
def combo(names):
    c=QComboBox();c.addItems(names);return c
def fmt(f):
    return (f'{f/1000:g}k' if f>=1000 else f'{f:g}').replace('.',',')
def line(p,x1,y1,x2,y2):p.drawLine(QPointF(x1,y1),QPointF(x2,y2))
class Channel(QPushButton):
    def __init__(self,name):
        super().__init__(name);self.setObjectName('channel');self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor);self.setMinimumHeight(63)
        self.db=-100;self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
    def paintEvent(self,event):
        super().paintEvent(event);p=QPainter(self);w=self.width();h=self.height()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#39495a'))
        p.drawRoundedRect(QRectF(14,h-16,w-28,4),2,2)
        if self.db>-60:
            p.setBrush(QColor(ACC if self.db<-4 else '#f5b774'))
            p.drawRoundedRect(QRectF(14,h-16,(w-28)*min(1,(self.db+60)/60),4),2,2)
        p.setPen(QColor('#bacad6'));p.setFont(QFont('Noto Sans',8))
        p.drawText(QRectF(0,12,w-13,22),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,'−∞' if self.db<=-60 else f'{self.db:.0f} dB')
        p.end()
class Curve(QWidget):
    def __init__(self):
        super().__init__();self.setMinimumHeight(108);self.setMaximumHeight(160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.data=None
    def refresh(self,c,i):
        freq=np.geomspace(20,350 if i==3 else 20000,480)
        bs=coeffs(c,i)
        base=bs[:2]
        if i==3 and 'cut' in c:
            protect=[biquad('hp',60,2**-.5)]*2
            bs=bs+protect
            base=base+protect
        self.data=(freq,response(bs,freq),response(base,freq),i)
        self.update()
    def paintEvent(self,e):
        if self.data is None:return
        f,db,base,i=self.data
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setFont(QFont('Noto Sans',8))
        left=33;top=8;bottom=self.height()-23;right=self.width()-21
        X=lambda v:left+math.log(v/20)/math.log(f[-1]/20)*(right-left)
        Y=lambda v:top+(9-max(-21,min(9,v)))/30*(bottom-top)
        for v in [6,0,-6,-12,-18]:
            p.setPen(QColor('#405266' if v==0 else '#2b3747'));line(p,left,Y(v),right,Y(v))
            p.setPen(QColor('#9dafc2'));p.drawText(QRectF(0,Y(v)-8,26,16),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,str(v))
        for freq in ([20,30,50,80,120,200,300] if i==3 else [20,50,100,200,500,1000,2000,5000,10000,20000]):
            x=X(freq);p.setPen(QColor('#2b3747'));line(p,x,top,x,bottom)
            p.setPen(QColor('#9dafc2'));p.drawText(QRectF(x-20,bottom+2,40,19),CENTER,fmt(freq))
        for vals,color in [(base,'#788ea5'),(db,ACC)]:
            curve=QPainterPath();curve.moveTo(left,Y(vals[0]))
            for v,g in zip(f[1:],vals[1:]):curve.lineTo(X(v),Y(g))
            if vals is db:
                area=QPainterPath(curve);area.lineTo(right,bottom);area.lineTo(left,bottom);area.closeSubpath()
                grad=QLinearGradient(0,top,0,bottom);grad.setColorAt(0,QColor('#485bdfc5'));grad.setColorAt(1,QColor('#0066e0bd'))
                p.fillPath(area,grad)
            p.setPen(QPen(QColor(color),2 if vals is db else 1.3));p.drawPath(curve)
        p.end()
class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Controle de Som');self.setWindowIcon(QIcon(str(BASE/'som31.svg')))
        self.setMinimumSize(850,565);self.resize(1000,815)
        self.mm=None;self.busy=False;self.idx=0;self.solo=-1;self.last=-1;self.hot=-1;self.lastT=0
        self.job=None;self.flash=0;self.loading=True
        self.data=load();self.output=0;self.pages=[];self.pending=None;self.canceled=False
        root=QVBoxLayout(self);root.setContentsMargins(0,0,0,0)
        scroll=self.eq_scroll=QScrollArea();scroll.setWidgetResizable(True);root.addWidget(scroll)
        body=QWidget();scroll.setWidget(body);v=QVBoxLayout(body);v.setContentsMargins(20,16,20,15);v.setSpacing(13)
        r=row(v)
        r.addWidget(lab('Caixa de som','h2'))
        self.selector=combo(LABELS);self.selector.setAccessibleName('Perfil da Caixa de som')
        self.selector.setToolTip('Usar este perfil na Caixa de som do KDE')
        self.selector.setMinimumWidth(230);self.selector.activated.connect(self.set_output)
        r.addWidget(self.selector)
        self.modeBtns=[]
        for i,name in enumerate(MODES):
            b=button(name,lambda _,i=i:self.mode(i),True);b.setMinimumWidth(98);r.addWidget(b);self.modeBtns.append(b)
        r.addStretch()
        self.manage=button('Ajustes EQ');r.addWidget(self.manage)
        m=QMenu(self.manage);self.manage.setMenu(m)
        m.addAction('Salvar agora',self.explicit)
        self.cloneAction=m.addAction('Copiar para o outro modo…',self.clone)
        m.addAction('Restaurar ajustes atuais…',self.restore_mode)
        m.addAction('Exportar todos os perfis…',self.export)
        m.addAction('Importar perfis…',self.importfile)
        m.addSeparator();self.routeAction=m.addAction('Ligação das caixas 3.1…',self.route)
        m.addAction('Sobre o chiado…',self.noise)
        r=row(v);self.chan=[]
        for i,n in enumerate(NAMES):
            c=Channel(n);r.addWidget(c,1);self.chan.append(c);c.clicked.connect(lambda _,i=i:self.choose(i))
        self.notice=lab('','hint');self.notice.setWordWrap(True);v.addWidget(self.notice)
        box=card(v,15);r=row(box)
        self.head=lab('Equalizador','h2');r.addWidget(self.head)
        self.space=lab('','hint');r.addWidget(self.space);r.addStretch()
        self.eqcheck=QCheckBox('EQ ativo');self.eqcheck.clicked.connect(lambda on:self.edit('bypass',not on));r.addWidget(self.eqcheck)
        self.tab=[]
        for i,n in enumerate(('Barras','Avançado')):
            b=button(n,lambda _,i=i:self.tabchange(i),True);r.addWidget(b);self.tab.append(b)
        self.curve=Curve();box.addWidget(self.curve)
        self.stack=QStackedWidget();box.addWidget(self.stack)
        basic=QWidget();basic.setStyleSheet('background:transparent');self.stack.addWidget(basic)
        g=QHBoxLayout(basic);g.setContentsMargins(5,0,5,0);g.setSpacing(5)
        scale=QVBoxLayout();g.addLayout(scale);scale.addWidget(lab('dB','hint',True));scale.addWidget(lab('+6','hint',True))
        scale.addStretch(1);scale.addWidget(lab('0','hint',True));scale.addStretch(2);scale.addWidget(lab('−12','hint',True));scale.addWidget(lab('Hz','hint',True))
        self.groups=[];self.sliders=[];self.flabels=[];self.glabels=[]
        for j in range(len(FULL)):
            w=QWidget();col=QVBoxLayout(w);col.setContentsMargins(0,0,0,0);col.setSpacing(2);g.addWidget(w,1)
            val=lab('0.0','',True);col.addWidget(val)
            s=QSlider(V);s.setRange(-120,60);s.setPageStep(10);s.setMinimumHeight(108);s.setAccessibleName('Faixa '+str(j+1));s.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            s.valueChanged.connect(lambda x,j=j:self.band(j,'gain',x/10))
            col.addWidget(s,1,Qt.AlignmentFlag.AlignHCenter);freq=lab('','hint',True);col.addWidget(freq)
            self.groups.append(w);self.sliders.append(s);self.flabels.append(freq);self.glabels.append(val)
        adv=QWidget();adv.setObjectName('avancado');adv.setStyleSheet('QWidget#avancado{background:transparent}');self.stack.addWidget(adv);av=QVBoxLayout(adv);av.setContentsMargins(4,10,4,8)
        g=QGridLayout();av.addLayout(g);g.setHorizontalSpacing(12)
        self.picker=QComboBox();self.picker.currentIndexChanged.connect(self.syncAdv)
        self.kind=combo(TYPES);self.freq=spin(20,20000,1,1,' Hz');self.gain=spin(-12,6,.1,1,' dB')
        self.q=spin(.1,16,.1,2);self.enabled=QCheckBox('Ativa')
        for j,(n,w) in enumerate([('Banda',self.picker),('Tipo',self.kind),('Frequência',self.freq),('Ganho',self.gain),('Fator Q',self.q),('Banda',self.enabled)]):
            g.addWidget(lab(n,'hint'),0,j);g.addWidget(w,1,j)
        for w,k in [(self.freq,'freq'),(self.gain,'gain'),(self.q,'q')]:
            w.valueChanged.connect(lambda value,k=k:self.band(self.picker.currentIndex(),k,value))
        self.kind.currentIndexChanged.connect(lambda value:self.band(self.picker.currentIndex(),'kind',value))
        self.enabled.clicked.connect(lambda on:self.band(self.picker.currentIndex(),'on',on))
        av.addWidget(lab('Quanto maior o fator Q, mais estreita a faixa. A curva mostra o sinal antes da compensação de ganho.','hint'))
        self.stack.setMinimumHeight(159);self.stack.setMaximumHeight(210)
        r=row(box);self.link=QCheckBox('Vincular EQ das frontais');self.link.clicked.connect(self.linkeq);r.addWidget(self.link)
        r.addStretch();r.addWidget(button('Copiar EQ…',self.copyeq));r.addWidget(button('Zerar EQ',self.flat))
        box=card(v,14);r=row(box)
        self.vol=QSlider(H);self.vol.setRange(0,100);self.vol.setMinimumWidth(115)
        self.vol.valueChanged.connect(lambda x:self.edit('level',x));self.value=lab('100%');self.value.setMinimumWidth(46)
        r.addWidget(lab('Volume','h2'));r.addWidget(self.vol,1);r.addWidget(self.value)
        self.mute=button('Silenciar',lambda on:self.edit('mute',on),True,'mute');r.addWidget(self.mute)
        self.isolate=button('Ouvir só esta',self.toggleSolo,True);r.addWidget(self.isolate)
        self.testbtn=button('▶   Testar',self.test,False,'primary');r.addWidget(self.testbtn)
        r=row(box);self.cut=spin(60,200,1,0,' Hz');self.cut.valueChanged.connect(lambda x:self.edit('cut',x))
        self.tie=QCheckBox('Vincular cortes');self.tie.clicked.connect(self.linkcut)
        self.delay=spin(0,100,.1,1,' ms');self.delay.valueChanged.connect(lambda x:self.edit('delay',x))
        self.inv=QCheckBox('Inverter polaridade');self.inv.clicked.connect(lambda x:self.edit('invert',x))
        self.cutLabel=lab('Corte');r.addWidget(self.cutLabel);r.addWidget(self.cut);r.addWidget(self.tie)
        self.flip=[]
        for j,name in enumerate(('Verde','Rosa')):
            opt=QCheckBox(name+' · trocar E/D')
            opt.setToolTip('Inverter esquerda e direita na saída '+name.lower()+' apenas neste perfil')
            opt.clicked.connect(lambda on,j=j:self.flip_lr(j,on))
            self.flip.append(opt);r.addWidget(opt)
        r.addStretch();r.addWidget(lab('Atraso'));r.addWidget(self.delay);r.addWidget(self.inv)
        r=row(v);self.status=lab('Verificando áudio…','hint');r.addWidget(self.status);r.addStretch()
        self.warn=lab('','hint');r.addWidget(self.warn)
        self.saved=lab('Salvamento automático','hint');r.addWidget(self.saved)
        self.saver=QTimer(self);self.saver.setSingleShot(True);self.saver.timeout.connect(self.write)
        self.timer=QTimer(self);self.timer.timeout.connect(self.meters);self.timer.start(65)
        self.tabchange(0);self.loading=False;self.reload()
        self.openpanel();self.meters()
    @property
    def p(self):
        if self.output:return self.data['stereo'][STEREO[self.output-1]]
        return self.data['profiles'][self.data['mode']]
    @property
    def c(self):return self.p['channels'][self.idx]
    def openpanel(self):
        try:
            self.pages=[panel(route=i) for i in range(len(KEYS))]
        except (OSError,ValueError):
            self.mm=None
            return
        self.mm=self.pages[0]
        self.follow_output()
        self.push_all()
    def set_output(self,i):
        if self.busy or self.pending is not None or i==self.output:return
        self.selector.setCurrentIndex(self.output)
        try:
            sp.run(['pactl','set-card-profile',CARD,KEYS[i]],capture_output=True,timeout=2,check=True)
        except (OSError,sp.SubprocessError):
            QMessageBox.warning(self,'Perfil indisponível','Verifique a Caixa de som nas configurações de áudio do KDE.')
            return
        self.pending=(i,time.monotonic()+2)
        self.selector.setEnabled(False)
        self.follow_output()
    def follow_output(self):
        if not self.pages:return
        route=self.pages[0][4095]
        if route>=len(KEYS):return
        if self.pending is not None:
            i,limit=self.pending
            if route==i or time.monotonic()>limit:
                self.pending=None;self.selector.setEnabled(True)
                if route!=i:self.saved.setText('A troca de perfil falhou')
        if route==self.output:return
        if self.job is not None:
            self.canceled=True;self.job.kill()
        if self.solo!=-1 or self.busy:
            self.solo=-1;self.push()
        self.output=route;self.mm=self.pages[route]
        self.idx=min(self.idx,len(self.p['channels'])-1)
        self.last=-1;self.lastT=0;self.flash=0;self.hot=-1
        for b in self.chan:b.db=-100;b.update()
        self.reload()
    def flip_lr(self,j,on):
        if self.output:
            self.p['flip'][j]=on;self.changed()
    def tabchange(self,i):
        self.stack.setCurrentIndex(i)
        for j,b in enumerate(self.tab):b.setChecked(i==j)
        if i:self.syncAdv()
    def reload(self):
        self.loading=True;c=self.c
        stereo=bool(self.output)
        self.selector.setCurrentIndex(self.output)
        self.routeAction.setVisible(not stereo)
        self.cloneAction.setVisible(not stereo)
        for j,b in enumerate(self.chan):
            b.setVisible(j<len(self.p['channels']));b.setChecked(j==self.idx)
        for j,b in enumerate(self.modeBtns):
            b.setVisible(not stereo);b.setChecked(j==self.data['mode'])
        self.link.setText('Vincular EQ de esquerda e direita' if stereo else 'Vincular EQ das frontais')
        for w in (self.cut,self.cutLabel,self.tie):w.setVisible(not stereo)
        for j,opt in enumerate(self.flip):
            opt.setVisible(self.output in (j+1,3))
            if stereo:opt.setChecked(self.p['flip'][j])
        self.head.setText('EQ  ·  '+NAMES[self.idx]);self.vol.setValue(round(c['level']));self.mute.setChecked(c['mute'])
        self.inv.setChecked(c['invert']);self.eqcheck.setChecked(not c['bypass'])
        self.isolate.setChecked(self.solo==self.idx);self.link.setChecked(self.p['link']);self.tie.setChecked(self.p.get('tie',False))
        self.delay.setValue(c['delay']);self.cut.setValue(c.get('cut',120));self.cutLabel.setText('Passa-baixas' if self.idx==3 else 'Passa-altas')
        n=self.picker.currentIndex()
        self.picker.clear();self.picker.addItems([f'{i+1}  ·  {fmt(b["freq"])} Hz' for i,b in enumerate(c['bands'])])
        self.picker.setCurrentIndex(max(0,min(len(c['bands'])-1,n)))
        self.loading=False;self.refresh();self.syncAdv()
    def syncAdv(self,*args):
        if self.loading or not 0<=self.picker.currentIndex()<len(self.c['bands']):return
        self.loading=True;b=self.c['bands'][self.picker.currentIndex()]
        for w,k in [(self.freq,'freq'),(self.gain,'gain'),(self.q,'q')]:w.setValue(b[k])
        self.kind.setCurrentIndex(b['kind']);self.enabled.setChecked(b['on']);self.loading=False
    def refresh(self):
        self.loading=True
        for j,w in enumerate(self.groups):
            if j>=len(self.c['bands']):w.hide();continue
            w.show();b=self.c['bands'][j]
            self.flabels[j].setText(fmt(b['freq']));self.glabels[j].setText(f"{b['gain']:+.1f}" if b['gain'] else '0.0')
            self.sliders[j].setValue(round(10*b['gain']))
            self.sliders[j].setEnabled(b['on']);self.sliders[j].setToolTip(f"{b['freq']:g} Hz  •  {b['gain']:+.1f} dB")
            self.picker.setItemText(j,f"{j+1}  ·  {fmt(b['freq'])} Hz")
        self.curve.refresh(self.c,self.idx)
        self.value.setText(f"{self.c['level']:.0f}%")
        self.space.setText(f"Margem {margin(coeffs(self.c,self.idx)):.1f} dB")
        text='Música  ·  Em estéreo, a central fica em silêncio.' if not self.data['mode'] else 'Cinema  ·  Central reforçada em estéreo. O canal central de filmes 5.1 é preservado.'
        if self.output:
            text={1:'Somente a saída verde traseira.',2:'Somente a saída rosa traseira.',
                  3:'O mesmo estéreo sai pelas duas portas. Cada ajuste vale para o mesmo lado nas duas.'}[self.output]
        if self.solo>=0:text='Ouvindo somente '+NAMES[self.solo].lower()+'. Desmarque “Ouvir só esta” para ouvir todas.'
        self.notice.setText(text)
        for i,b in enumerate(self.chan[:len(self.p['channels'])]):
            b.setText(NAMES[i]+('  ×' if self.p['channels'][i]['mute'] else ''))
        self.loading=False
    def mode(self,i):
        self.solo=-1;self.data['mode']=i;self.reload();self.changed()
    def choose(self,i):
        self.idx=i
        if self.solo!=-1:self.solo=i
        self.reload();self.push()
    def edit(self,k,x):
        if self.loading:return
        self.c[k]=x
        if k=='cut' and self.p['tie']:
            for c in self.p['channels']:c['cut']=x
        self.changed()
    def band(self,j,k,x):
        if self.loading or not 0<=j<len(self.c['bands']):return
        self.c['bands'][j][k]=x
        self.propagate();self.changed()
    def propagate(self):
        if self.idx<2 and self.p['link']:
            self.p['channels'][1-self.idx]['bands']=copy.deepcopy(self.c['bands'])
    def linkeq(self,v):
        if v:
            source=self.idx if self.idx<2 else 0
            if self.p['channels'][0]['bands']!=self.p['channels'][1]['bands'] and not self.ask('Vincular equalização',f'Usar a equalização de {NAMES[source]} nas duas caixas frontais?'):
                self.link.setChecked(False);return
            self.p['channels'][1-source]['bands']=copy.deepcopy(self.p['channels'][source]['bands'])
        self.p['link']=v;self.changed()
    def linkcut(self,v):
        self.p['tie']=v;self.edit('cut',self.c['cut'])
    def toggleSolo(self,on):
        self.solo=self.idx if on else -1;self.refresh();self.push()
    def flat(self):
        self.c['bands']=fullbands() if self.output else bands(self.idx);self.c['bypass']=False;self.propagate()
        self.reload();self.changed()
    def copyeq(self):
        m=QMenu(self)
        for i,n in enumerate(NAMES[:len(self.p['channels'])]):
            if i!=self.idx:m.addAction('Copiar para '+n,lambda _,i=i:self.toeq(i))
        if self.output:
            m.addSeparator()
            for route in (1,2,3):
                if route==self.output:continue
                menu=m.addMenu(LABELS[route])
                for i,name in enumerate(NAMES[:2]):
                    menu.addAction(name,lambda _,r=route,i=i:self.copy_stereo(r,i))
        m.exec(self.cursor().pos())
    def copy_stereo(self,route,i):
        target=self.data['stereo'][STEREO[route-1]]
        label='os dois canais vinculados' if target['link'] else NAMES[i]
        if self.ask('Copiar equalização',f'Substituir o EQ de {label} em {LABELS[route]}?'):
            target['channels'][i]['bands']=copy.deepcopy(self.c['bands'])
            if target['link']:target['channels'][1-i]['bands']=copy.deepcopy(self.c['bands'])
            self.push_all();self.changed()
    def toeq(self,i):
        dest=self.p['channels'][i];src=self.c['bands'];n=len(dest['bands'])
        if not self.ask('Copiar equalização','Substituir o EQ de '+NAMES[i]+'?'+(' Serão copiadas as oito primeiras bandas. A nona, quando presente, ficará neutra.' if len(src)!=n else '')):return
        dest['bands']=copy.deepcopy(src[:n])+(fullbands() if self.output else bands(i))[len(src):]
        if self.p['link'] and i<2:self.p['channels'][1-i]['bands']=copy.deepcopy(dest['bands'])
        self.changed()
    def ask(self,title,text):
        return QMessageBox.question(self,title,text,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes
    def push(self):
        if self.mm is not None:apply(self.mm,self.data,self.solo,self.output)
    def push_all(self):
        for i,mm in enumerate(self.pages):apply(mm,self.data,self.solo if i==self.output else -1,i)
    def changed(self):
        self.refresh();self.push();self.saved.setText('Salvando…');self.saver.start(280)
    def write(self):
        try:
            save(self.data);self.saved.setText('Ajustes salvos')
        except Exception as err:self.saved.setText('Falha ao salvar');self.saved.setToolTip(str(err))
    def explicit(self):
        self.write()
        if self.saved.text()=='Ajustes salvos':QMessageBox.information(self,'Perfis','Os ajustes de todos os perfis foram salvos.')
    def clone(self):
        j=1-self.data['mode']
        if self.ask('Copiar perfil',f"Substituir os ajustes de {MODES[j]} pelos do modo atual?"):
            self.data['profiles'][j]=copy.deepcopy(self.p);self.changed()
    def restore_mode(self):
        label=LABELS[self.output] if self.output else '3.1 · '+MODES[self.data['mode']]
        if self.ask('Restaurar ajustes',f'Restaurar os canais de {label}? A ordem dos cabos será mantida.'):
            if self.output:
                new=stereo_profile();new['flip']=self.p['flip'][:]
                self.data['stereo'][STEREO[self.output-1]]=new
            else:self.data['profiles'][self.data['mode']]=profile()
            self.solo=-1;self.reload();self.changed()
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Exportar todos os perfis',str(HOME/'Documents'/'Controle de Som.json'),'Perfis (*.json)')
        if path:
            try:save(self.data,path)
            except Exception as e:QMessageBox.warning(self,'Falha ao exportar',str(e))
    def importfile(self):
        path,_=QFileDialog.getOpenFileName(self,'Importar perfis',str(HOME/'Documents'),'Perfis (*.json)')
        if not path:return
        try:
            d=load(path)
            full='stereo' in json.loads(Path(path).read_text())
            scope='todos os perfis' if full else 'apenas os modos Música e Cinema do 3.1'
            if self.ask('Importar perfis',f'Substituir {scope}? A ligação física atual será mantida.'):
                self.data['profiles']=d['profiles'];self.data['mode']=d['mode'];self.solo=-1
                if full:
                    for k in STEREO:d['stereo'][k]['flip']=self.data['stereo'][k]['flip'][:]
                    self.data['stereo']=d['stereo']
                self.reload();self.push_all();self.changed()
        except Exception as e:QMessageBox.warning(self,'Arquivo inválido',str(e))
    def route(self):
        from PyQt6.QtWidgets import QDialog,QDialogButtonBox
        d=QDialog(self);d.setWindowTitle('Ligação das caixas');v=QVBoxLayout(d);v.setSpacing(14)
        v.addWidget(lab('Ordem dos conectores traseiros','h2'))
        v.addWidget(lab('A ligação vale para os dois modos. Pause a reprodução antes de alterar.','hint'))
        pairs=combo(['Verde nas frontais    •    Rosa na central e no sub','Rosa nas frontais    •    Verde na central e no sub'])
        pairs.setCurrentIndex(int(self.data['inverted']));v.addWidget(pairs)
        rev=QCheckBox('Trocar esquerda e direita das frontais');rev.setChecked(self.data['reverse']);v.addWidget(rev)
        swap=QCheckBox('Primeiro lado no sub, segundo na central');swap.setChecked(self.data['swap']);v.addWidget(swap)
        v.addWidget(lab('Neste PC, foram testadas as frontais na rosa com as duas opções marcadas.','hint'))
        r=row(v);r.addStretch();r.addWidget(button('Cancelar',d.reject));r.addWidget(button('Aplicar',d.accept,False,'primary'))
        if d.exec():
            self.data.update(swap=swap.isChecked(),reverse=rev.isChecked(),inverted=bool(pairs.currentIndex()));self.changed()
    def noise(self):
        QMessageBox.information(self,'Chiado em repouso',
           'O equalizador age no áudio que sai do computador. Se o chiado persistir com o cabo desconectado, investigue o amplificador, a alimentação e o cabo. Uma entrada aberta pode captar interferência.\n\n'
           'Com os aparelhos desligados ao trocar cabos, compare uma fonte de áudio a bateria e uma alimentação USB de tensão e polaridade compatíveis. Use cabo curto e blindado. Evite unir os terminais negativos dos alto-falantes do PAM8403.\n\n'
           'Para comparar o sinal digital, pause a música e observe os medidores. O símbolo −∞ indica nível abaixo da escala ou ausência de reprodução.')
    def test(self):
        if self.job is not None:return
        if self.pending is not None:return
        if self.pages and self.pages[0][4095]!=self.output:
            self.follow_output();return
        if self.mm is None or self.c['mute'] or not self.c['level']:
            QMessageBox.information(self,'Teste','Verifique se o filtro está ativo e se a caixa selecionada tem volume e está sem o mudo.');return
        if SINK not in sp.check_output(['pactl','list','short','sinks'],text=True):
            QMessageBox.warning(self,'Sem saída','A saída Caixa de som está indisponível.');return
        self.busy=True;self.canceled=False;self.testRoute=self.output
        t=np.arange(96000)/48000
        count=2 if self.output else 6
        layout='FL,FR' if self.output else 'FL,FR,FC,LFE,RL,RR'
        buf=np.zeros((len(t),count),dtype='<f4')
        tone=np.sin(2*np.pi*(78 if self.idx==3 else 540)*t)
        buf[:,self.idx]=(.118 if self.idx==3 else .085)*tone*np.sin(np.pi*t*1.5)**4
        struct.pack_into('=I',self.mm,60,1);apply(self.mm,self.data,self.idx,self.output)
        self.testbtn.setText('Tocando…');self.setEnabled(False)
        self.job=QProcess(self)
        self.job.errorOccurred.connect(self.testError)
        self.job.finished.connect(self.endtest)
        self.job.start('pw-play',['--target',SINK,'--properties','{ node.dont-fallback=true node.dont-move=true node.name=som31.teste application.name="Teste de caixas" }','--raw','--format','f32','--channels',str(count),'--rate','48000','--channel-map',layout,'-'])
        if self.job is not None:self.job.write(buf.tobytes());self.job.closeWriteChannel()
        QTimer.singleShot(5500,self.stopOverdue)
        self.started=time.monotonic()
    def stopOverdue(self):
        if self.job and time.monotonic()-self.started>=5:self.job.kill()
    def testError(self,*args):
        self.endtest(1)
    def endtest(self,result=0,*args):
        if self.job is None:return
        job=self.job;self.job=None
        testmm=self.pages[self.testRoute]
        struct.pack_into('=I',testmm,60,0)
        apply(testmm,self.data,self.solo if self.testRoute==self.output else -1,self.testRoute)
        self.busy=False;self.setEnabled(True);self.testbtn.setText('▶   Testar')
        if result and not self.canceled:QMessageBox.warning(self,'Não foi possível testar','Cheque a saída Caixa de som. '+bytes(job.readAllStandardError()).decode(errors='replace')[:130])
        job.deleteLater()
    def meters(self):
        if self.mm is None:
            self.status.setText('Filtro indisponível');self.openpanel();return
        self.follow_output()
        now=time.monotonic()
        _,rate,tick,clips,*vals=struct.unpack_from('=4I10f',self.mm,0)
        if self.last!=tick:
            if self.last!=-1 and self.hot!=clips:self.flash=now+1.5
            self.hot=clips;self.last=tick;self.lastT=now if tick else 0
        active=now-self.lastT<.28
        source='Estéreo' if self.output else '3.1'
        self.status.setText(('●  Reproduzindo' if active else '○  Em repouso')+'   ·   48 kHz   ·   '+source)
        if now<self.flash:self.warn.setText('<font color="#ffb47e">Pico alto · limite atingido</font>')
        else:self.warn.setText('Faixa completa · sem corte' if self.output else 'Corte de 24 dB/oitava')
        for i,j in enumerate([0,1] if self.output else mapping(self.data)):
            item=self.chan[i]
            db=20*math.log10(max(1e-5,vals[6+j])) if active else -100
            if db!=item.db:item.db=db;item.update()
    def closeEvent(self,e):
        if self.busy:e.ignore();return
        self.timer.stop();self.saver.stop();self.solo=-1;self.push()
        for mm in self.pages:mm.close()
        self.pages=[];self.mm=None
        self.write();e.accept()
def main():
    app=QApplication(sys.argv);app.setApplicationName('som31');app.setDesktopFileName('som31');app.setStyleSheet(CSS)
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=QLockFile(str(RUN/'painel.lock'))
    if not lock.tryLock(20):
        QMessageBox.information(None,'Controle de Som','O painel já está aberto. Use a barra de tarefas para voltar a ele.');return
    win=Window()
    size=app.primaryScreen().availableGeometry();win.resize(min(1010,size.width()-45),min(825,size.height()-70))
    win.show();app.exec()
if __name__=='__main__':main()
