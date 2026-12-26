"""Reordenação dos cartões de Knobs sem alterar os índices dos canais."""
from PyQt6.QtCore import QEvent, QObject, QPoint, QTimer, Qt
from PyQt6.QtWidgets import QApplication, QFrame, QLabel


def mover(m, i, posicao):
    """Insere o canal na posição visível indicada, preservando os canais ocultos."""
    visiveis = list(m.visible())
    if i not in visiveis or not 0 <= posicao < len(visiveis) or visiveis[posicao] == i:
        return False
    visiveis.remove(i)
    visiveis.insert(posicao, i)
    ordem = m.c.get_channel_order()
    ids = set(visiveis)
    novos = iter(visiveis)
    m.c.set_channel_order([next(novos) if canal in ids else canal for canal in ordem])
    # Uma mudança visual não deve reenviar níveis ou posições à controladora.
    m.save()
    m.updated.emit()
    return True


def instalar_arraste(strip, numero, title):
    """O número e o nome servem de alça. Os controles continuam independentes."""
    numero.setText('⠿  ' + ' '.join(numero.text().split()))
    alca = _Arraste(strip)
    for rotulo in (numero, title):
        rotulo.setCursor(Qt.CursorShape.OpenHandCursor)
        dica = 'Arraste para mudar a posição do canal'
        rotulo.setToolTip('\n'.join(filter(None, (rotulo.toolTip(), dica))))
        rotulo.installEventFilter(alca)
    strip.arraste = alca


class _Arraste(QObject):
    def __init__(self, strip):
        super().__init__(strip)
        self.strip = strip
        self.page = strip.page
        self.origem = None
        self.linha = None
        self.relogio = QTimer(self, interval=24)
        self.relogio.timeout.connect(self.rolar)

    def eventFilter(self, obj, event):
        tipo = event.type()
        if (self.linha is not None and tipo in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress)
                and event.key() == Qt.Key.Key_Escape):
            event.accept()
            if tipo == QEvent.Type.KeyPress:
                self.terminar()
            return True
        if (self.origem is None and tipo == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton):
            if len(self.page.strips) < 2:
                return False
            self.origem = obj
            self.inicio = event.globalPosition().toPoint()
            obj.setCursor(Qt.CursorShape.ClosedHandCursor)
            return True
        if obj != self.origem:
            # Após Esc, o Qt ainda entrega a soltura do botão à alça.
            return (self.origem is None and tipo == QEvent.Type.MouseButtonRelease
                    and event.button() == Qt.MouseButton.LeftButton)
        if tipo == QEvent.Type.MouseMove:
            if not event.buttons() & Qt.MouseButton.LeftButton:
                self.terminar()
                return False
            ponto = event.globalPosition().toPoint()
            if self.linha is None:
                if (ponto-self.inicio).manhattanLength() < QApplication.startDragDistance():
                    return True
                self.iniciar()
            self.ponto = self.page.sc.viewport().mapFromGlobal(ponto)
            self.indicar()
            return True
        if tipo == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            destino = None
            if self.linha is not None:
                self.ponto = self.page.sc.viewport().mapFromGlobal(event.globalPosition().toPoint())
                destino = self.indicar()
            self.terminar()
            if destino is not None:
                mover(self.strip.m, self.strip.i, destino)
            return True
        if tipo in (QEvent.Type.Hide, QEvent.Type.WindowDeactivate, QEvent.Type.UngrabMouse):
            self.terminar()
        return False

    def iniciar(self):
        viewport = self.page.sc.viewport()
        self.linha = QFrame(viewport)
        self.linha.setStyleSheet('background:#70edcf;border:0;border-radius:2px')
        self.etiqueta = QLabel(viewport)
        self.etiqueta.setTextFormat(Qt.TextFormat.PlainText)
        self.etiqueta.setStyleSheet('background:#70edcf;color:#0a2722;border-radius:6px;'
                                   'padding:5px 10px;font-weight:650')
        for item in (self.linha, self.etiqueta):
            item.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        # Intercepta Esc antes que ele acione um atalho da janela.
        QApplication.instance().installEventFilter(self)
        self.relogio.start()

    def rolar(self):
        viewport = self.page.sc.viewport()
        if not viewport.rect().contains(self.ponto):
            return
        x = self.ponto.x()
        passo = -16 if x < 42 else 16 if x >= viewport.width()-42 else 0
        if passo:
            barra = self.page.sc.horizontalScrollBar()
            barra.setValue(barra.value() + passo)
            self.indicar()

    def indicar(self):
        viewport = self.page.sc.viewport()
        origem = self.strip.mapTo(viewport, QPoint())
        if (not viewport.rect().contains(self.ponto)
                or not origem.y()-8 <= self.ponto.y() < origem.y()+self.strip.height()+8):
            self.linha.hide()
            self.etiqueta.hide()
            return None
        cartoes = list(self.page.strips.values())
        x = self.ponto.x()
        # Sobre um cartão, ele cede sua posição. Nos intervalos, usa a lacuna.
        destino = 0
        for pos, item in enumerate(cartoes):
            inicio = item.mapTo(viewport, QPoint()).x()
            if inicio <= x < inicio+item.width():
                destino = pos
                break
            if item is not self.strip and x >= inicio+item.width():
                destino += 1
        alvo = cartoes[destino]
        esquerda = alvo.mapTo(viewport, QPoint()).x()
        barra = esquerda-8 if esquerda <= origem.x() else esquerda+alvo.width()+4
        self.linha.setGeometry(max(0, min(barra, viewport.width()-4)), origem.y(), 4, alvo.height())
        self.linha.setVisible(alvo is not self.strip)
        nome = self.etiqueta.fontMetrics().elidedText(self.strip.m.label(self.strip.i),
                                                      Qt.TextElideMode.ElideRight, 168)
        self.etiqueta.setText(f'{destino+1:02}   {nome}')
        self.etiqueta.adjustSize()
        self.etiqueta.move(max(0, min(x+10, viewport.width()-self.etiqueta.width()-4)),
                           min(self.ponto.y()+14, viewport.height()-self.etiqueta.height()))
        self.etiqueta.show()
        return destino

    def terminar(self):
        self.origem.setCursor(Qt.CursorShape.OpenHandCursor)
        self.origem = None
        if self.linha is not None:
            QApplication.instance().removeEventFilter(self)
            self.relogio.stop()
            for item in (self.linha, self.etiqueta):
                item.hide()
                item.deleteLater()
            self.linha = self.etiqueta = None
