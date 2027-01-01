// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.kirigami as Kirigami

C.Dialog {
    id: root
    property var eq: ({})
    signal save(int id, bool detented, var binding)

    property int channelId: -1
    property string profileKey: ""
    property var initial: ({})
    property var outputs: []
    property var frequencies: []
    readonly property bool detented: kind.currentIndex === 1
    readonly property bool tone: detented && family.currentIndex > 0
    readonly property int category: family.currentIndex - 1
    readonly property real hz: frequencies[band.currentIndex]?.hz ?? 125
    readonly property bool sameTone: initial.scope === "tone" && initial.category === category
    readonly property bool wrongProfile: !!profileKey && profileKey !== eq?.key
    readonly property bool invalidTarget: detented && outputs.some(i => !allowed(i))
    readonly property bool canSave: !wrongProfile && !invalidTarget && channelId >= 0
    readonly property var names: {
        const active = eq.names || []
        // Older profiles also expose inactive targets for the other pair.
        if (eq.layout === "multi") return active
        return ["Esquerda","Direita","Central","Subwoofer"].map((name,i) => active[i] || name)
    }
    readonly property var centers: [85,1000,6000]
    readonly property var profileNames: ({musica:"3.1", cinema:"3.1", verde:"Estéreo"})
    readonly property int gap: Kirigami.Units.smallSpacing
    readonly property int space: Kirigami.Units.largeSpacing

    modal: true
    parent: C.Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(510, parent ? parent.width - 2*space : 510)
    standardButtons: C.Dialog.Save | C.Dialog.Cancel
    onOpened: {
        standardButton(C.Dialog.Save).enabled = Qt.binding(() => root.canSave)
        scroll.contentItem.contentY = 0
    }
    onAccepted: if (canSave) save(channelId,detented,makeBinding())

    function formatHz(hz) {
        return Number(hz).toString().replace(".",",") + " Hz"
    }
    function configure(channel) {
        channelId = channel.id
        title = "Configurar knob · " + (channel.title || "Canal " + (channelId+1))
        profileKey = eq?.key || ""
        initial = channel.eq_binding || ({hz:125,outputs:[]})
        outputs = (initial.outputs || []).slice()
        kind.currentIndex = channel.knob_type === "detented" ? 1 : 0
        family.currentIndex = initial.scope === "tone" ? 1+initial.category : 0
        const active = eq?.profile?.channels || []
        const current = initial.hz || 125
        const list = (eq?.catalog || []).map(b => ({
            hz:b.hz,
            outputs:b.outputs,
            text:formatHz(b.hz) + (active.some(c => c.bands.some(t => t.freq === b.hz)) ? "" : " · outro perfil")
        }))
        if (!list.some(x => x.hz === current)) {
            list.push({hz:current, outputs:[], text:formatHz(current)+" · ausente"})
            list.sort((a,b) => a.hz-b.hz)
        }
        frequencies = list
        band.currentIndex = list.findIndex(x => x.hz === current)
        loadTone()
        open()
    }
    function loadTone() {
        const defaults = {auto:true,adaptive:false,q:0.7,freq:centers[category] || 85}
        const setting = sameTone ? Object.assign({},defaults,initial,initial.profiles?.[profileKey] || {}) : defaults
        adaptive.currentIndex = setting.adaptive ? 1 : 0
        automatic.checked = setting.auto
        frequency.value = Math.round(setting.freq * 10)
        quality.value = Math.round(setting.q * 100)
    }
    function makeBinding() {
        if (!detented) return initial
        if (!tone) return {hz:hz,outputs:outputs}
        const stored = sameTone ? Object.assign({},initial.profiles || {}) : {}
        const setting = {
            freq:frequency.value / 10,
            adaptive:adaptive.currentIndex === 1,
            q:quality.value / 100,
            auto:automatic.checked,
            gain:stored[profileKey]?.gain ?? 0
        }
        stored[profileKey] = setting
        const base = sameTone ? initial : setting
        return {scope:"tone",category:category,outputs:outputs,profiles:stored,
                freq:base.freq,q:base.q,adaptive:base.adaptive,auto:base.auto}
    }
    function setChannel(i, on) {
        const next = outputs.filter(n => n !== i)
        if (on) next.push(i)
        outputs = next.sort((a,b) => a-b)
    }
    function allowed(i) {
        if (i >= names.length) return true
        if (tone) {
            const used = (eq?.profile?.tone_knobs || []).filter(t => t.outputs.includes(i)).length
            const own = initial.scope === "tone" && (initial.outputs || []).includes(i)
                && eq?.gains?.[String(channelId)]?.states?.some(state => state.id === i && state.freq !== undefined)
            return used - (own ? 1 : 0) < 6
        }
        return (frequencies[band.currentIndex]?.outputs || []).includes(i)
            || (hz === initial.hz && (initial.outputs || []).includes(i))
    }
    function description(i) {
        if (tone) {
            if (!allowed(i)) return "Limite de knobs"
            if (!(eq?.physical || []).includes(i)) return "Outro perfil"
            const sub = eq.layout === "multi" ? eq.positions[i] === "LFE" : i === 3
            const center = automatic.checked ? (category === 0 && !sub ? 150 : centers[category]) : frequency.value/10
            return formatHz(center) + " · até +" + (category===0 && !sub ? "1" : "3") + " dB"
        }
        if (!(frequencies[band.currentIndex]?.outputs || []).includes(i)) return "Banda indisponível"
        const c = eq?.profile?.channels?.[i]
        if (!c) return "Canal fora deste perfil"
        const b = c.bands.find(item => item.freq === hz)
        if (!b) return "Sem essa banda neste perfil"
        if (c.bypass) return "EQ desligado"
        if (!b.on) return "Banda desativada"
        return (b.gain > 0 ? "+" : "") + b.gain.toFixed(1).replace(".",",") + " dB"
    }
    function hint() {
        if (wrongProfile) return "O perfil de saída mudou. Abra o ajuste novamente para editar o perfil atual."
        if (invalidTarget) return tone
            ? "Cada caixa permite seis controles de faixa. Desmarque as caixas que atingiram o limite."
            : "Escolha outra frequência ou desmarque os canais com banda indisponível."
        if (!outputs.length) return "Sem canais selecionados, o knob fica livre para configurar depois."
        if (tone) return "Os limites de reforço são compartilhados por caixa. O modo e a frequência são salvos em " + (profileNames[profileKey] || eq.deviceTitle) + "."
        const linked = eq?.profile?.link && outputs.includes(0) !== outputs.includes(1)
        return "Os vínculos voltam a funcionar quando o canal e a frequência estiverem disponíveis."
            + (linked ? " As frontais estão vinculadas e serão ajustadas juntas." : "")
    }

    component Decimal: C.SpinBox {
        id: box
        property int decimals: 1
        readonly property int factor: Math.pow(10,decimals)
        editable: true
        stepSize: 10
        Layout.fillWidth: true
        validator: DoubleValidator {
            bottom: box.from / box.factor
            top: box.to / box.factor
            decimals: box.decimals
            locale: box.locale.name
            notation: DoubleValidator.StandardNotation
        }
        textFromValue: (v, locale) => Number(v / factor).toLocaleString(locale,"f",decimals)
        valueFromText: (text, locale) => Math.round(Number.fromLocaleString(locale,text) * factor)
    }

    contentItem: C.ScrollView {
        id: scroll
        clip: true
        contentWidth: availableWidth
        implicitHeight: Math.min(form.implicitHeight,Math.max(180,(root.parent?.height || 740)-180))
        C.ScrollBar.horizontal.policy: C.ScrollBar.AlwaysOff
        ColumnLayout {
            id: form
            width: scroll.availableWidth
            spacing: root.space
            C.ComboBox {
                id: kind
                Layout.fillWidth: true
                Accessible.name: "Tipo de knob"
                model: ["Standard · Padrão","Detented · Com trava central"]
            }
            C.Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: !root.detented ? "Controle o volume de aplicativos ou dispositivos. Escolha o destino pelo menu do canal."
                    : root.tone ? "Controle graves, médios ou agudos. No modo adaptativo, o reforço diminui nos trechos fortes."
                    : "Ajuste uma banda entre −12 e +6 dB. A trava central fica em 0 dB. O ganho só muda quando o knob se move."
            }
            GridLayout {
                id: options
                visible: root.detented
                Layout.fillWidth: true
                columns: root.width < 390 ? 1 : 2
                columnSpacing: root.space
                rowSpacing: root.gap
                C.Label { text: "Faixa" }
                C.ComboBox {
                    id: family
                    Layout.fillWidth: true
                    Accessible.name: "Faixa"
                    model: ["Banda específica do EQ","Graves","Médios","Agudos"]
                    onActivated: root.loadTone()
                }
                C.Label { text: "Frequência"; visible: !root.tone }
                C.ComboBox {
                    id: band
                    Layout.fillWidth: true
                    visible: !root.tone
                    model: root.frequencies
                    textRole: "text"
                    valueRole: "hz"
                    Accessible.name: "Banda de frequência"
                }
                C.Label { text: "Comportamento"; visible: root.tone }
                C.ComboBox {
                    id: adaptive
                    Layout.fillWidth: true
                    visible: root.tone
                    model: ["Fixo","Adaptativo"]
                    Accessible.name: "Comportamento"
                }
                C.CheckBox {
                    id: automatic
                    visible: root.tone
                    Layout.columnSpan: options.columns
                    text: "Frequência adequada a cada caixa"
                }
                C.Label { text: "Centro (Hz)"; visible: root.tone }
                Decimal {
                    id: frequency
                    visible: root.tone
                    enabled: !automatic.checked
                    from: 200; to: 200000
                    Accessible.name: "Centro em Hz"
                }
                C.Label { text: "Fator Q"; visible: root.tone }
                Decimal {
                    id: quality
                    visible: root.tone
                    decimals: 2
                    from: 10; to: 1600
                    Accessible.name: "Fator Q"
                }
            }
            Kirigami.Separator {
                visible: root.detented
                Layout.fillWidth: true
            }
            ColumnLayout {
                visible: root.detented
                Layout.fillWidth: true
                spacing: root.gap
                C.Label { text: "Canais do equalizador"; font.bold: true }
                Repeater {
                    model: root.names.length
                    delegate: RowLayout {
                        id: row
                        required property int index
                        Layout.fillWidth: true
                        C.CheckBox {
                            Layout.maximumWidth: root.width * 0.48
                            text: root.names[row.index]
                            C.ToolTip.visible: hovered && implicitWidth > width
                            C.ToolTip.text: text
                            checked: root.outputs.includes(row.index)
                            enabled: checked || root.allowed(row.index)
                            onClicked: root.setChannel(row.index,checked)
                        }
                        C.Label {
                            Layout.fillWidth: true
                            horizontalAlignment: Text.AlignRight
                            text: root.description(row.index)
                            wrapMode: Text.Wrap
                            opacity: 0.8
                        }
                    }
                }
            }
            C.Label {
                visible: root.detented || root.wrongProfile
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                color: root.invalidTarget || root.wrongProfile ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor
                text: root.hint()
            }
        }
    }
}
