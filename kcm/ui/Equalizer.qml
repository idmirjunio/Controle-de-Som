// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as C
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami

Item {
    id: root
    property var model: ({})
    signal send(string op, var args)

    readonly property var eq: model || ({})
    readonly property bool ready: !!eq.profile
    readonly property int route: eq.output || 0
    readonly property var profile: eq.profile || ({})
    readonly property int selected: eq.selected || 0
    readonly property var channels: profile.channels || []
    readonly property var channel: channels[selected] || ({})
    readonly property var bands: channel.bands || []
    readonly property var names: ["Esquerda", "Direita", "Central", "Subwoofer"]
    readonly property var outputs: ["3.1 · Música e Cinema", "Estéreo · verde traseiro", "Estéreo · rosa traseiro", "Estéreo · rosa + verde"]
    readonly property var descriptions: ["", "Somente a saída verde traseira.", "Somente a saída rosa traseira.", "O mesmo estéreo é reproduzido nas duas portas."]
    readonly property int gap: Kirigami.Units.smallSpacing
    readonly property int space: Kirigami.Units.largeSpacing
    readonly property bool changing: eq.pending >= 0 || !!eq.busy
    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property color ink: Kirigami.Theme.textColor
    property bool advanced: false
    property int selectedBand: 0
    readonly property int bandIndex: Math.max(0, Math.min(selectedBand,bands.length-1))
    readonly property var band: bands[bandIndex] || ({})
    property string lastCurve: ""
    property bool loaded: false

    function watch() {
        if (!loaded || !ready) return
        if (visible) send("watch", {on:true})
        else send("leave", {})
    }
    Component.onCompleted: { loaded = true; watch() }
    onReadyChanged: watch()
    onVisibleChanged: watch()
    onEqChanged: {
        const graph = JSON.stringify(eq.plot || {})
        if (graph !== lastCurve) {
            lastCurve = graph
            plot.requestPaint()
        }
    }
    onInkChanged: if (loaded) plot.requestPaint()
    onAccentChanged: if (loaded) plot.requestPaint()

    function edit(field, value) { send("channel", {field:field, value:value}) }
    function editBand(field, value, index) {
        send("band", {field:field, value:value, band:index === undefined ? bandIndex : index})
    }
    function hz(value) {
        return value >= 1000 ? Number((value/1000).toFixed(2)).toString().replace(".",",") + "k" : Number(value).toString().replace(".",",")
    }
    function decimal(value) { return Number(value || 0).toLocaleString(Qt.locale(), "f", 1) }
    function ask(title, message, op, args) {
        question.title = title
        question.message = message
        question.op = op
        question.args = args
        question.open()
    }

    component Hint: C.Label {
        opacity: 0.78
        font: Kirigami.Theme.smallFont
        wrapMode: Text.Wrap
    }
    component DecimalInput: C.SpinBox {
        id: decimalBox
        property int places: 1
        readonly property int factor: Math.pow(10, places)
        property real current: 0
        signal edited(real number)
        editable: true
        value: Math.round(current * factor)
        validator: DoubleValidator {
            bottom: decimalBox.from/decimalBox.factor
            top: decimalBox.to/decimalBox.factor
            decimals: decimalBox.places
            notation: DoubleValidator.StandardNotation
            locale: decimalBox.locale.name
        }
        textFromValue: (value, locale) => Number(value / factor).toLocaleString(locale, "f", places)
        valueFromText: (text, locale) => Math.round(Number.fromLocaleString(locale, text) * factor)
        onValueModified: edited(value/factor)
        implicitWidth: Math.max(124, Kirigami.Units.gridUnit * 7)
    }
    component Modal: C.Dialog {
        modal: true
        parent: C.Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(480, parent ? parent.width - root.space * 2 : 480)
        standardButtons: C.Dialog.Ok | C.Dialog.Cancel
    }

    C.ScrollView {
        id: scroll
        anchors.fill: parent
        clip: true
        contentWidth: availableWidth
        C.ScrollBar.horizontal.policy: C.ScrollBar.AlwaysOff
        ColumnLayout {
            id: main
            width: scroll.availableWidth
            spacing: root.space
            visible: root.ready
            RowLayout {
                Layout.fillWidth: true
                C.ComboBox {
                    Layout.fillWidth: true
                    Layout.minimumWidth: 130
                    Layout.maximumWidth: 300
                    model: root.outputs
                    currentIndex: root.route
                    enabled: !root.changing
                    Accessible.name: "Perfil da caixa de som"
                    onActivated: index => root.send("output", {value:index})
                }
                C.ComboBox {
                    Layout.preferredWidth: 120
                    visible: !root.route
                    enabled: !root.changing
                    model: ["Música","Cinema"]
                    currentIndex: root.eq.mode || 0
                    Accessible.name: "Modo 3.1"
                    onActivated: index => root.send("mode", {value:index})
                }
                Item { Layout.fillWidth: true }
                C.ToolButton {
                    id: options
                    icon.name: "application-menu"
                    text: "Ajustes EQ"
                    display: main.width < 540 ? C.AbstractButton.IconOnly : C.AbstractButton.TextBesideIcon
                    enabled: !root.changing
                    onClicked: settingsMenu.popup()
                    C.Menu {
                        id: settingsMenu
                        C.MenuItem {text: "Salvar agora"; icon.name: "document-save"; onTriggered: root.send("save", {})}
                        C.MenuItem {
                            text: "Copiar para o outro modo…"
                            enabled: !root.route
                            onTriggered: root.ask("Copiar modo 3.1", "Substituir os ajustes de " +
                                (root.eq.mode ? "Música" : "Cinema") + " pelos do modo atual?", "clone", {})
                        }
                        C.MenuItem {
                            text: "Restaurar perfil atual…"
                            icon.name: "edit-undo"
                            onTriggered: root.ask("Restaurar ajustes", "Restaurar os canais deste perfil? A ordem dos cabos será mantida.", "restore", {})
                        }
                        C.MenuSeparator {}
                        C.MenuItem {text: "Exportar todos os perfis…"; icon.name: "document-export"; onTriggered: exportDialog.open()}
                        C.MenuItem {text: "Importar perfis…"; icon.name: "document-import"; onTriggered: importDialog.open()}
                        C.MenuSeparator {}
                        C.MenuItem {
                            text: "Ligação das caixas 3.1…"
                            enabled: !root.route
                            onTriggered: {
                                ports.currentIndex = root.eq.inverted ? 1 : 0
                                reverse.checked = root.eq.reverse
                                swap.checked = root.eq.swap
                                wiring.open()
                            }
                        }
                        C.MenuItem { text: "Sobre o chiado…"; icon.name: "help-about"; onTriggered: noise.open() }
                    }
                }
            }
            Kirigami.InlineMessage {
                Layout.fillWidth: true
                visible: !root.eq.online || root.eq.valid === false || root.eq.clipping === true
                type: Kirigami.MessageType.Warning
                text: root.eq.valid === false ? root.eq.status : (!root.eq.online ? "Filtro indisponível. Aguardando a saída Caixa de som…" : "Pico alto. O limitador foi acionado.")
            }
            GridLayout {
                Layout.fillWidth: true
                columns: main.width < 510 ? 2 : root.channels.length || 1
                uniformCellWidths: true
                enabled: !root.changing
                Repeater {
                    model: root.channels.length
                    delegate: C.Button {
                        id: speaker
                        required property int index
                        readonly property real db: root.eq.levels?.[index] ?? -100
                        readonly property var ch: root.channels[index] || ({})
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        checked: root.selected === index
                        text: root.names[index] + (ch.mute ? " · mudo" : "")
                        onClicked: root.send("select", {value:index})
                        contentItem: ColumnLayout {
                            spacing: root.gap
                            C.Label {
                                Layout.fillWidth: true
                                text: speaker.text
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                font.bold: speaker.checked
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                implicitHeight: 5
                                radius: 2
                                color: Qt.alpha(root.ink, 0.12)
                                Rectangle {
                                    width: parent.width * Math.max(0,Math.min(1,1 + speaker.db/60))
                                    height: parent.height
                                    radius: 2
                                    color: speaker.db >= -1 ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.positiveTextColor
                                }
                            }
                            Hint {
                                Layout.alignment: Qt.AlignHCenter
                                text: (speaker.db <= -60 ? "−∞" : root.decimal(speaker.db)) + " dB"
                            }
                        }
                    }
                }
            }
            Hint {
                Layout.fillWidth: true
                text: root.eq.solo >= 0 ? "Ouvindo apenas " + root.names[root.eq.solo].toLowerCase() + ". Desmarque “Ouvir só esta” para ouvir todas."
                    : root.route ? root.descriptions[root.route]
                    : root.eq.mode ? "Cinema · Reforça a central no estéreo e preserva o centro original no 5.1."
                                   : "Música · A central permanece em silêncio nas faixas estéreo."
            }

            C.Frame {
                Layout.fillWidth: true
                enabled: !root.changing
                contentItem: ColumnLayout {
                    spacing: root.gap
                    RowLayout {
                        Layout.fillWidth: true
                        C.CheckBox {
                            text: "EQ ativo"
                            checked: !root.channel.bypass
                            onClicked: root.edit("bypass", !checked)
                        }
                        Hint {
                            Layout.fillWidth: true
                            visible: main.width > 470
                            text: "Margem " + root.decimal(root.eq.plot?.margin) + " dB"
                        }
                        Item { Layout.fillWidth: true }
                        C.Button {
                            text: root.advanced ? "Barras" : "Avançado"
                            icon.name: root.advanced ? "view-media-equalizer" : "configure"
                            onClicked: root.advanced = !root.advanced
                        }
                    }
                    Canvas {
                        id: plot
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.max(114, Math.min(166, scroll.height*0.2))
                        onPaint: {
                            const ctx = getContext("2d")
                            ctx.reset()
                            const g = root.eq.plot
                            if (!g?.curve?.length || width < 100) return
                            const sub = root.selected === 3
                            const left=33, right=width-20, top=10, bottom=height-24
                            const x = f => left + Math.log(f/20)/Math.log(sub ? 17.5 : 1000)*(right-left)
                            const y = db => top + (9-Math.max(-21,Math.min(9,db)))/30*(bottom-top)
                            ctx.font = "11px sans-serif"
                            ctx.textBaseline = "middle"
                            ctx.textAlign = "right"
                            ctx.fillStyle = Qt.alpha(root.ink, 0.8)
                            for (const db of [6,0,-6,-12,-18]) {
                                ctx.strokeStyle = Qt.alpha(root.ink, db===0 ? 0.37 : 0.12)
                                ctx.beginPath()
                                ctx.moveTo(left,y(db))
                                ctx.lineTo(right,y(db))
                                ctx.stroke()
                                ctx.fillText(String(db),left-6,y(db))
                            }
                            ctx.textAlign = "center"
                            const grid = sub ? [20,30,50,80,120,200,300]
                                : (width>470 ? [20,50,100,200,500,1000,2000,5000,10000,20000] : [20,100,500,2000,10000,20000])
                            for (const f of grid) {
                                ctx.beginPath()
                                ctx.moveTo(x(f),top)
                                ctx.lineTo(x(f),bottom)
                                ctx.stroke()
                                ctx.fillText(root.hz(f),x(f),bottom+12)
                            }
                            for (let layer=0; layer<2; ++layer) {
                                const points = layer ? g.curve : g.base
                                ctx.beginPath()
                                for (let i=0; i<points.length; ++i) {
                                    const pos=left+i/(points.length-1)*(right-left)
                                    if (!i) ctx.moveTo(pos,y(points[i]))
                                    else ctx.lineTo(pos,y(points[i]))
                                }
                                ctx.strokeStyle = layer ? root.accent : Qt.alpha(root.ink,0.52)
                                ctx.lineWidth = layer ? 2.3 : 1.3
                                ctx.stroke()
                                if (layer) {
                                    ctx.lineTo(right,bottom)
                                    ctx.lineTo(left,bottom)
                                    ctx.closePath()
                                    const grad=ctx.createLinearGradient(0,top,0,bottom)
                                    grad.addColorStop(0,Qt.alpha(root.accent,0.32))
                                    grad.addColorStop(1,Qt.alpha(root.accent,0.025))
                                    ctx.fillStyle = grad
                                    ctx.fill()
                                }
                            }
                        }
                    }
                    Flickable {
                        id: sliders
                        visible: !root.advanced
                        Layout.fillWidth: true
                        Layout.preferredHeight: 178
                        contentWidth: Math.max(width,root.bands.length*46)
                        contentHeight: height
                        flickableDirection: Flickable.HorizontalFlick
                        clip: true
                        C.ScrollBar.horizontal: C.ScrollBar {}
                        Row {
                            anchors.fill: parent
                            Repeater {
                                model: root.bands.length
                                delegate: ColumnLayout {
                                    id: fader
                                    required property int index
                                    readonly property var b: root.bands[index] || ({})
                                    width: sliders.contentWidth/Math.max(1,root.bands.length)
                                    height: sliders.height-(sliders.contentWidth > sliders.width ? 14 : 0)
                                    spacing: root.gap
                                    Hint {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: (fader.b.gain>0 ? "+" : "") + root.decimal(fader.b.gain)
                                        color: fader.b.gain === 0 ? root.ink : root.accent
                                    }
                                    C.Slider {
                                        Layout.fillHeight: true
                                        Layout.alignment: Qt.AlignHCenter
                                        orientation: Qt.Vertical
                                        from: -12
                                        to: 6
                                        stepSize: 0.1
                                        enabled: fader.b.on === true
                                        value: fader.b.gain || 0
                                        Accessible.name: root.hz(fader.b.freq) + " Hz"
                                        onMoved: root.editBand("gain",Math.round(value*10)/10,fader.index)
                                        C.ToolTip.visible: hovered || pressed
                                        C.ToolTip.text: fader.b.freq + " Hz · " + root.decimal(value) + " dB"
                                    }
                                    Hint { Layout.alignment: Qt.AlignHCenter; text: root.hz(fader.b.freq) }
                                }
                            }
                        }
                    }
                    GridLayout {
                        visible: root.advanced
                        Layout.fillWidth: true
                        columns: main.width > 680 ? 3 : main.width > 410 ? 2 : 1
                        uniformCellWidths: true
                        columnSpacing: root.space
                        rowSpacing: root.gap
                        ColumnLayout {
                            Layout.fillWidth: true
                            Hint { text: "Banda" }
                            C.ComboBox {
                                Layout.fillWidth: true
                                model: root.bands.length
                                currentIndex: root.bandIndex
                                displayText: (root.bandIndex+1) + " · " + root.hz(root.band.freq) + " Hz"
                                delegate: C.ItemDelegate {
                                    required property int index
                                    width: parent ? parent.width : implicitWidth
                                    text: (index+1) + " · " + root.hz(root.bands[index]?.freq) + " Hz"
                                }
                                onActivated: index => root.selectedBand=index
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Hint { text: "Tipo de filtro" }
                            C.ComboBox {
                                Layout.fillWidth: true
                                model: ["Pico", "Prateleira grave", "Prateleira aguda"]
                                currentIndex: root.band.kind || 0
                                onActivated: index => root.editBand("kind",index)
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Hint { text: "Frequência (Hz)" }
                            DecimalInput {
                                Layout.fillWidth: true
                                from: 200; to: 200000; stepSize: 10
                                current: root.band.freq || 20
                                onEdited: number => root.editBand("freq",number)
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Hint { text: "Ganho (dB)" }
                            DecimalInput {
                                Layout.fillWidth: true
                                from: -120; to: 60
                                current: root.band.gain || 0
                                onEdited: number => root.editBand("gain",number)
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Hint { text: "Fator Q" }
                            DecimalInput {
                                Layout.fillWidth: true
                                from: 10; to: 1600; places: 2; stepSize: 10
                                current: root.band.q || 1
                                onEdited: number => root.editBand("q",number)
                            }
                        }
                        C.CheckBox {
                            text: "Banda ativa"
                            checked: root.band.on === true
                            onClicked: root.editBand("on",checked)
                        }
                    }
                    Hint {
                        Layout.fillWidth: true
                        visible: root.advanced
                        text: "Um fator Q maior estreita a faixa. A curva mostra o sinal antes da compensação de ganho."
                    }
                    Flow {
                        Layout.fillWidth: true
                        spacing: root.gap
                        C.CheckBox {
                            text: root.route ? "Vincular EQ E/D" : "Vincular EQ das frontais"
                            checked: !!root.profile.link
                            nextCheckState: () => checkState
                            onClicked: {
                                if (!checked && JSON.stringify(root.channels[0].bands) !== JSON.stringify(root.channels[1].bands))
                                    root.ask("Vincular equalização", "Aplicar a equalização de " + root.names[root.selected===1 ? 1 : 0] + " nas duas caixas?", "link", {value:true})
                                else root.send("link",{value:!checked})
                            }
                        }
                        C.Button {
                            text: "Copiar EQ…"
                            icon.name: "edit-copy"
                            onClicked: { copyTarget.currentIndex=0; copyDialog.open() }
                        }
                        C.Button { text: "Zerar EQ"; icon.name: "edit-clear"; onClicked: root.send("flat",{}) }
                    }
                }
            }
            C.Frame {
                Layout.fillWidth: true
                contentItem: ColumnLayout {
                    spacing: root.gap
                    RowLayout {
                        Layout.fillWidth: true
                        enabled: !root.changing
                        C.Label { text: "Volume" }
                        C.Slider {
                            Layout.fillWidth: true
                            Layout.minimumWidth: 64
                            from: 0; to: 100; stepSize: 1
                            value: root.channel.level || 0
                            onMoved: root.edit("level",Math.round(value))
                        }
                        C.Label { text: Math.round(root.channel.level || 0) + "%" }
                        C.ToolButton {
                            text: "Silenciar"
                            icon.name: root.channel.mute ? "audio-volume-muted" : "audio-volume-high"
                            display: C.AbstractButton.IconOnly
                            checked: !!root.channel.mute
                            onClicked: root.edit("mute",!root.channel.mute)
                            C.ToolTip.visible: hovered
                            C.ToolTip.text: text
                        }
                        C.Button {
                            text: "Ouvir só esta"
                            checked: root.eq.solo === root.selected
                            onClicked: root.send("solo",{value:!checked})
                        }
                    }
                    Flow {
                        Layout.fillWidth: true
                        spacing: root.space
                        enabled: !root.changing
                        RowLayout {
                            visible: root.route===0
                            C.Label { text: root.selected===3 ? "Passa-baixas (Hz)" : "Passa-altas (Hz)" }
                            DecimalInput {
                                places: 0
                                from: 60; to: 200
                                current: root.channel.cut || 120
                                onEdited: number => root.edit("cut",number)
                            }
                        }
                        C.CheckBox {
                            visible: root.route===0
                            text: "Vincular cortes"
                            checked: !!root.profile.tie
                            onClicked: root.send("tie",{value:checked})
                        }
                        Repeater {
                            model: 2
                            delegate: C.CheckBox {
                                required property int index
                                visible: root.route===index+1 || root.route===3
                                text: (index===0 ? "Verde" : "Rosa") + " · trocar E/D"
                                checked: root.profile.flip?.[index] === true
                                onClicked: root.send("flip",{side:index,value:checked})
                            }
                        }
                        RowLayout {
                            C.Label { text: "Atraso (ms)" }
                            DecimalInput {
                                from: 0; to: 1000
                                current: root.channel.delay || 0
                                onEdited: number => root.edit("delay",number)
                            }
                        }
                        C.CheckBox {
                            text: "Inverter polaridade"
                            checked: !!root.channel.invert
                            onClicked: root.edit("invert",checked)
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Hint {
                            Layout.fillWidth: true
                            text: (root.eq.playing ? "Reproduzindo" : "Em repouso") + " · 48 kHz · "
                                + (root.route ? "Faixa completa" : "Corte de 24 dB/oitava") + " · " + (root.eq.status || "")
                        }
                        C.Button {
                            enabled: root.eq.pending < 0 && !!root.eq.online
                            text: root.eq.busy ? "Parar teste" : "Testar caixa"
                            icon.name: root.eq.busy ? "media-playback-stop" : "media-playback-start"
                            onClicked: root.send(root.eq.busy ? "stopTest" : "test",{})
                        }
                    }
                }
            }
        }
    }
    Modal {
        id: question
        property string message
        property string op
        property var args
        contentItem: ColumnLayout {
            C.Label {
                Layout.fillWidth: true
                text: question.message
                wrapMode: Text.Wrap
            }
        }
        onAccepted: root.send(op,args)
    }
    Modal {
        id: wiring
        title: "Ligação das caixas 3.1"
        contentItem: ColumnLayout {
            C.Label { text: "Pause a reprodução antes de alterar. A ligação vale para Música e Cinema."; wrapMode: Text.Wrap; Layout.fillWidth: true }
            C.ComboBox {
                id: ports
                Layout.fillWidth: true
                model: ["Verde nas frontais, rosa no centro e sub", "Rosa nas frontais, verde no centro e sub"]
            }
            C.CheckBox {id: reverse; text: "Trocar esquerda e direita das frontais"}
            C.CheckBox {id: swap; text: "Primeiro lado no sub, segundo na central"}
        }
        onAccepted: root.send("wiring",{inverted:ports.currentIndex===1,reverse:reverse.checked,swap:swap.checked})
    }
    Modal {
        id: noise
        title: "Chiado em repouso"
        standardButtons: C.Dialog.Close
        contentItem: ColumnLayout {
            C.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "Pause a música e observe os medidores. O símbolo −∞ indica nível abaixo da escala ou ausência de reprodução.\n\nO equalizador atua na saída digital. Se o chiado persistir com o cabo desconectado, verifique a alimentação, os cabos e o amplificador. Desligue os aparelhos antes de alterar as conexões."
            }
        }
    }
    Modal {
        id: copyDialog
        title: "Copiar equalização"
        readonly property var choices: {
            let list=[]
            for (let r=root.route ? 1 : 0; r <= (root.route ? 3 : 0); ++r)
                for (let i=0; i<root.channels.length; ++i)
                    if (r!==root.route || i!==root.selected)
                        list.push({label:root.names[i]+" · "+root.outputs[r],output:r,value:i})
            return list
        }
        contentItem: ColumnLayout {
            C.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "Substituir a equalização do destino pela de " + root.names[root.selected] + "? Canais vinculados são atualizados juntos."
            }
            C.ComboBox {
                id: copyTarget
                Layout.fillWidth: true
                model: copyDialog.choices
                textRole: "label"
            }
            Hint {
                Layout.fillWidth: true
                visible: !root.route
                text: "Entre o subwoofer e outra caixa são copiadas oito bandas. A nona, quando presente, fica neutra."
            }
        }
        onAccepted: if (copyTarget.currentIndex>=0) root.send("copy",choices[copyTarget.currentIndex])
    }
    Dialogs.FileDialog {
        id: exportDialog
        title: "Exportar todos os perfis"
        fileMode: Dialogs.FileDialog.SaveFile
        nameFilters: ["Perfis (*.json)"]
        defaultSuffix: "json"
        onAccepted: root.send("export",{path:selectedFile.toString()})
    }
    Dialogs.FileDialog {
        id: importDialog
        title: "Importar perfis"
        nameFilters: ["Perfis (*.json)"]
        onAccepted: root.ask("Importar perfis", "Substituir os perfis incluídos no arquivo? A ligação física atual será mantida.", "import", {path:selectedFile.toString()})
    }
}
