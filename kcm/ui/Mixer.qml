// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kirigami as K

Item {
    id: root
    required property var shared
    signal send(string op, var args)
    readonly property var profile: shared.profile || ({})
    readonly property var channels: shared.channels || []
    readonly property var midi: shared.midi || ({})
    readonly property var keys: midi.keys || ({})
    readonly property var eq: shared.eq || ({})
    readonly property bool compact: !!shared.config?.settings?.compact_mode
    readonly property int gap: K.Units.largeSpacing
    property int target: -1
    readonly property var current: channels.find(c => c.id === target) || ({})
    property int dragged: -1
    property int hoverId: -1
    property real pointerX: 0
    function mix(op,value,id) {
        send("mix."+op,{value:value,id:id === undefined ? target : id})
    }
    function edit(op,title,text) {
        entry.operation = op
        entry.title = title
        field.text = text || ""
        entry.open()
        field.forceActiveFocus()
        field.selectAll()
    }
    function confirm(text, callback) {
        confirmation.title = text
        confirmation.callback = callback
        confirmation.open()
    }
    function assign(name) {
        const old = (profile.channels || []).find(c=>c.index !== target && c.app_names?.includes(name))
        if (old) confirm("Mover " + name + " para este canal?",()=>send("mix.app",{id:target,value:name,move:true}))
        else mix("app",name)
    }
    function gain(id,db) {
        send("eq.gain",{id:id,db:Math.round(db*10)/10,manual:true})
    }
    function listApps() {
        return [...new Set([...(current.app_names || []),...(shared.apps || []),"Other Apps"])]
    }
    function dragAt(x) {
        pointerX = x
        const c = Math.floor((x + flick.contentX) / (strips.stripWidth + gap))
        hoverId = channels[Math.max(0,Math.min(channels.length-1,c))]?.id ?? -1
    }
    Timer {
        running: root.dragged >= 0
        repeat: true; interval: 24
        onTriggered: {
            const delta = root.pointerX < 35 ? -16 : root.pointerX > flick.width-35 ? 16 : 0
            if (delta) {
                flick.contentX = Math.max(0, Math.min(flick.contentWidth-flick.width, flick.contentX+delta))
                root.dragAt(root.pointerX)
            }
        }
    }
    KnobDialog {
        id: knob
        eq: root.eq
        onSave: (id,detented,binding) => root.send("mix.knob",{id:id,value:detented,binding:binding})
    }
    C.Dialog {
        id: entry
        property string operation
        parent: C.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        standardButtons: C.Dialog.Ok | C.Dialog.Cancel
        width: Math.min(400,parent ? parent.width-24:400)
        C.TextField { id: field; width: parent.width; maximumLength: 80; onAccepted: entry.accept() }
        onAccepted: {
            if (operation === "app") root.assign(field.text)
            else root.mix(operation,field.text)
        }
    }
    C.Dialog {
        id: confirmation
        property var callback
        parent: C.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        width: Math.min(450,parent ? parent.width-24:450)
        standardButtons: C.Dialog.Yes | C.Dialog.No
        onAccepted: callback()
    }
    ColumnLayout {
        anchors.fill: parent
        spacing: root.gap
        RowLayout {
            Layout.fillWidth: true
            C.Label {
                text: "Perfil de mixagem"
                font.bold: true
                textFormat: Text.PlainText
            }
            C.ComboBox {
                id: chooser
                Layout.fillWidth: true
                Layout.minimumWidth: 75
                Layout.maximumWidth: 350
                textRole: "name"
                valueRole: "id"
                model: root.shared.profiles || []
                currentIndex: (root.shared.profiles || []).findIndex(p=>p.id===root.profile.id)
                onActivated: i=>root.mix("switch",valueAt(i))
                Accessible.name: "Mixagem"
            }
            C.ToolButton {
                id: options
                text: "⋯"
                font.bold: true
                C.ToolTip.visible: hovered
                C.ToolTip.text: Accessible.name
                Accessible.name: "Opções de mixagem"
                onClicked: actions.open()
                C.Menu {
                    id: actions; y: options.height
                    C.MenuItem { text: "Nova mixagem…"; onTriggered: root.edit("new","Nova mixagem","") }
                    C.MenuItem { text: "Duplicar…"; onTriggered: root.edit("duplicate","Duplicar mixagem",root.profile.name+" · cópia") }
                    C.MenuItem { text: "Renomear…"; onTriggered: root.edit("rename","Renomear mixagem",root.profile.name) }
                    C.MenuItem {
                        text: "Restaurar volumes USB ao trocar"
                        checkable: true; checked: !!root.profile.restore_fader_positions
                        onTriggered: root.mix("restore",checked)
                    }
                    C.MenuItem {
                        text: "Exibir canais compactos"
                        checkable: true; checked: root.compact
                        onTriggered: root.mix("compact",checked)
                    }
                    C.MenuSeparator {}
                    C.MenuItem {
                        text: "Excluir mixagem…"
                        enabled: (root.shared.profiles || []).length > 1
                        onTriggered: root.confirm("Excluir “"+root.profile.name+"”?",()=>root.send("mix.delete",{profile:root.profile.id}))
                    }
                }
            }
            Item { Layout.fillWidth: true; visible: root.width>560 }
            C.CheckBox {
                checked: !!root.profile.crossfader_enabled
                text: root.width>630 ? "Transição A/B" : "A/B"
                onToggled: root.mix("enabled",checked)
            }
            C.Button {
                icon.name: "list-add"
                text: root.width>480 ? "Canal" : ""
                Accessible.name: "Adicionar canal MIDI"
                visible: root.shared.config?.hardware?.input_mode !== "usb"
                onClicked: {
                    root.send("mix.add",{})
                    endTimer.restart()
                }
                Timer { id: endTimer; interval: 200; onTriggered: flick.contentX = Math.max(0,flick.contentWidth-flick.width) }
            }
        }
        C.Frame {
            visible: !!root.profile.crossfader_enabled
            Layout.fillWidth: true
            padding: K.Units.smallSpacing
            background: Rectangle {
                color: "transparent"
                radius: 6
                border.color: Qt.alpha(K.Theme.textColor, .3)
            }
            RowLayout {
                anchors.fill: parent
                C.Label { text: "A"; font.bold: true }
                C.Slider {
                    id: cross
                    Layout.fillWidth: true
                    value: root.profile.crossfader_position ?? 0.5
                    onMoved: root.mix("cross",Math.abs(value-.5)<.013 ? .5 : value)
                    Accessible.name: "Transição de A para B"
                }
                C.Label { text: "B"; font.bold: true }
                C.ToolButton {
                    icon.name: "edit-undo"
                    Accessible.name: "Centralizar"
                    onClicked: root.mix("cross",.5)
                }
            }
        }
        Flickable {
            id: flick
            Layout.fillHeight: true; Layout.fillWidth: true
            contentWidth: strips.width
            contentHeight: strips.height + 16
            boundsBehavior: Flickable.StopAtBounds
            clip: true
            interactive: root.dragged < 0
            C.ScrollBar.horizontal: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
            C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
            Row {
                id: strips
                spacing: root.gap
                readonly property int minimum: root.compact ? 118 : 144
                readonly property int fit: Math.max(1,Math.min(root.channels.length,Math.floor((flick.width+spacing)/(minimum+spacing))))
                readonly property int stripWidth: Math.min(root.compact ? 166 : 228,Math.max(minimum,Math.floor((flick.width+spacing)/fit)-spacing))
                height: Math.max(335,flick.height-17)
                Repeater {
                    model: root.channels.length
                    C.Frame {
                        id: strip
                        required property int index
                        width: strips.stripWidth
                        height: strips.height
                        padding: root.compact ? 5 : 10
                        readonly property var ch: root.channels[index] || ({})
                        readonly property int cid: ch.id ?? -1
                        readonly property bool detent: ch.knob_type === "detented"
                        readonly property var gain: root.eq.gains?.[cid] || ({})
                        readonly property var mapping: root.keys["vol:"+strip.cid]
                        readonly property bool onAir: (ch.app_names || []).some(n=>(root.shared.apps || []).includes(n))
                        readonly property bool cross: !!ch.usbCross
                        readonly property real amount: strip.cross ? root.profile.crossfader_position ?? .5 : ch.volume || 0
                        readonly property color accent: K.Theme.highlightColor
                        background: Rectangle {
                            color: K.Theme.backgroundColor
                            radius: 6
                            border.width: root.hoverId === strip.cid ? 2 : 1
                            border.color: root.hoverId === strip.cid ? strip.accent : Qt.alpha(K.Theme.textColor,.19)
                        }
                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 5
                            RowLayout {
                                Layout.fillWidth: true
                                C.Label {
                                    id: title
                                    Layout.fillWidth: true
                                    text: (strip.index+1)+"  "+(strip.ch.title || "")
                                    font.bold: true
                                    elide: Text.ElideRight
                                    textFormat: Text.PlainText
                                    C.ToolTip.text: text
                                    C.ToolTip.visible: handle.containsMouse && truncated
                                    MouseArea {
                                        id: handle
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                                        preventStealing: true
                                        onPressed: root.dragged = strip.cid
                                        onPositionChanged: mouse => {
                                            if (pressed) root.dragAt(mapToItem(flick,mouse.x,mouse.y).x)
                                        }
                                        onReleased: {
                                            if (root.hoverId >= 0 && root.hoverId !== strip.cid)
                                                root.mix("order",root.hoverId,strip.cid)
                                            root.dragged = root.hoverId = -1
                                        }
                                        onCanceled: root.dragged = root.hoverId = -1
                                    }
                                }
                                C.ToolButton {
                                    text: "⋮"
                                    font.bold: true
                                    font.pixelSize: 18
                                    C.ToolTip.visible: hovered
                                    C.ToolTip.text: Accessible.name
                                    Layout.preferredWidth: 29
                                    Accessible.name: "Configurar "+strip.ch.title
                                    onClicked: { root.target=strip.cid; setup.open() }
                                }
                            }
                            K.Separator { Layout.fillWidth: true }
                            C.Label {
                                Layout.alignment: Qt.AlignHCenter
                                text: strip.detent ? (strip.gain.available ? strip.gain.mixed ? "Vários" : (strip.gain.db>0?"+":"")+Number(strip.gain.db).toFixed(1).replace(".",",")+" dB" : "—")
                                    : Math.round(strip.amount*100)+" %"
                                font.pixelSize: root.compact ? 19 : 23
                                color: strip.ch.muted ? K.Theme.disabledTextColor : K.Theme.textColor
                            }
                            C.Slider {
                                id: levelSlider
                                visible: !strip.detent
                                Layout.fillHeight: true
                                Layout.alignment: Qt.AlignHCenter
                                orientation: Qt.Vertical
                                value: strip.amount
                                enabled: !strip.cross || !!root.profile.crossfader_enabled
                                Accessible.name: strip.ch.title || "Volume"
                                onMoved: root.mix(strip.cross?"cross":"volume",value,strip.cid)
                                wheelEnabled: true
                            }
                            ColumnLayout {
                                visible: strip.detent
                                Layout.fillHeight: true
                                Layout.fillWidth: true
                                Item { Layout.fillHeight: true }
                                C.Dial {
                                    id: dial
                                    Layout.alignment: Qt.AlignHCenter
                                    Layout.preferredWidth: Math.min(strip.availableWidth,134)
                                    Layout.preferredHeight: Math.min(strip.availableWidth,134)
                                    from: -1; to: 1
                                    enabled: !!strip.gain.available
                                    wheelEnabled: true
                                    inputMode: C.Dial.Vertical
                                    value: (strip.gain.db || 0)/((strip.gain.db || 0)<0 ? 12 : strip.gain.max || 6)
                                    Accessible.name: strip.ch.title || "Ganho"
                                    onMoved: root.gain(strip.cid,Math.abs(value)<.022 ? 0 : value*(value<0 ? 12 : strip.gain.max || 6))
                                    TapHandler { onDoubleTapped: root.gain(strip.cid,0) }
                                }
                                C.Label {
                                    Layout.fillWidth: true
                                    horizontalAlignment: Text.AlignHCenter
                                    text: strip.gain.available ? "−12   ·   0   ·   +"+strip.gain.max : "Fora do perfil"
                                    opacity: .75
                                }
                                Item { Layout.fillHeight: true }
                            }
                            C.Label {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                elide: Text.ElideRight
                                opacity: .8
                                text: {
                                    if (strip.cross) return "Transição A/B"
                                    if (strip.ch.master) return "Saída padrão do KDE"
                                    if (strip.detent) {
                                        const b=strip.ch.eq_binding || {}
                                        if (b.scope!=="tone") return (b.hz || 0)+" Hz"
                                        return (b.profiles?.[root.eq.key]?.adaptive ?? b.adaptive) ? "Adaptativo" : "Fixo"
                                    }
                                    const group = strip.ch.cross_side
                                    const side = group && group!=="none" ? " · "+group.toUpperCase() : ""
                                    return (strip.ch.is_midi ? strip.mapping ? "CC "+strip.mapping[2]+" · "+(strip.mapping[0]+1) : "MIDI" : "USB")+side
                                }
                            }
                            C.Button {
                                Layout.fillWidth: true
                                visible: !strip.cross
                                icon.name: strip.detent?"audio-equalizer":strip.ch.muted?"audio-volume-muted":"audio-volume-high"
                                text: strip.detent ? "Detented" : strip.ch.muted ? "Ativar" : "Mudo"
                                highlighted: !strip.detent && !!strip.ch.muted
                                onClicked: strip.detent ? knob.configure(strip.ch) : root.mix("mute",true,strip.cid)
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                implicitHeight: 3; radius: 1
                                color: strip.onAir || strip.gain.available ? strip.accent : Qt.alpha(K.Theme.textColor,.13)
                            }
                        }
                    }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            C.ToolButton {
                visible: flick.contentWidth > flick.width
                enabled: flick.contentX > 0
                text: "‹"; Accessible.name: "Canais anteriores"
                onClicked: flick.contentX = Math.max(0, flick.contentX-strips.stripWidth-root.gap)
            }
            C.Label {
                Layout.fillWidth: true
                opacity: .75
                wrapMode: Text.Wrap
                text: root.channels.length ? "Arraste os títulos para ordenar os canais. Os ajustes são salvos automaticamente." : "Nenhum canal visível. Adicione um canal ou altere a entrada em Controles MIDI."
            }
            C.ToolButton {
                visible: flick.contentWidth > flick.width
                enabled: flick.contentX+flick.width < flick.contentWidth
                text: "›"; Accessible.name: "Próximos canais"
                onClicked: flick.contentX = Math.min(flick.contentWidth-flick.width, flick.contentX+strips.stripWidth+root.gap)
            }
        }
    }
    C.Dialog {
        id: setup
        title: root.current.title || "Canal"
        parent: C.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        width: Math.min(508,parent ? parent.width-24 : 508)
        height: Math.min(655,parent ? parent.height-24 : 655)
        standardButtons: C.Dialog.Close
        contentItem: C.ScrollView {
            id: settingsScroll
            clip: true
            contentWidth: availableWidth
            ColumnLayout {
                width: settingsScroll.availableWidth
                spacing: root.gap
                RowLayout {
                    C.Button { text: "Renomear…"; onClicked: root.edit("name","Nome do canal",root.current.label) }
                    C.Button { text: "Tipo de knob…"; onClicked: {setup.close();knob.configure(root.current)} }
                    Item { Layout.fillWidth: true }
                    C.ToolButton {
                        visible: !!root.current.is_midi
                        icon.name: "edit-delete"
                        Accessible.name: "Excluir canal"
                        onClicked: root.confirm("Remover este canal?",()=>{setup.close();root.mix("remove",true)})
                    }
                }
                C.CheckBox {
                    visible: !root.current.is_midi
                    checked: !!root.current.inverted
                    text: "Inverter controle USB"
                    onToggled: root.mix("invert",checked)
                }
                C.CheckBox {
                    visible: !root.current.is_midi && root.current.knob_type !== "detented"
                    checked: !!root.current.usbCross
                    text: "Usar para transição A/B"
                    onToggled: {
                        if(checked)root.confirm("Remover os destinos e usar para A/B?",()=>root.mix("usbCross",true))
                        else root.mix("usbCross",false)
                    }
                }
                ColumnLayout {
                    visible: !!root.current.is_midi
                    Layout.fillWidth: true
                    K.Heading { level: 3; text: "Vínculos MIDI" }
                    C.ComboBox {
                        Layout.fillWidth: true
                        model: root.midi.ports || []
                        textRole: "alias"
                        currentIndex: (root.midi.ports || []).findIndex(p=>p.uid===root.midi.editing)
                        onActivated: i => root.send("midi.select",{uid:root.midi.ports[i].uid})
                    }
                    Repeater {
                        model: root.current.knob_type === "detented" ? ["vol"] : ["vol","mute"]
                        RowLayout {
                            id: midiRow
                            required property string modelData
                            readonly property string action: modelData+":"+root.target
                            readonly property var binding: root.keys[action]
                            C.Label { Layout.fillWidth: true; text: midiRow.modelData==="mute"?"Mudo":root.current.knob_type==="detented"?"Ganho":"Volume" }
                            C.Button {
                                text: midiRow.binding ? (midiRow.binding[1]==="cc"?"CC ":"Nota ")+midiRow.binding[2]+" · "+(midiRow.binding[0]+1) : "Associar"
                                onClicked: {setup.close();root.send("midi.learn",{action:midiRow.action})}
                            }
                            C.ToolButton {
                                icon.name: "edit-clear"
                                enabled: !!midiRow.binding
                                Accessible.name: "Desvincular"
                                onClicked: root.send("midi.forget",{action:midiRow.action})
                            }
                        }
                    }
                }
                ColumnLayout {
                    visible: root.current.knob_type !== "detented" && !root.current.usbCross
                    Layout.fillWidth: true
                    C.CheckBox {
                        text: "Master · saída padrão do KDE"
                        enabled: !!root.current.master || !root.channels.some(c => c.master)
                        checked: !!root.current.master
                        onClicked: root.mix("master", checked)
                    }
                    C.ComboBox {
                        visible: !root.current.master
                        Layout.fillWidth: true
                        model: ["Sem grupo","Grupo A","Grupo B"]
                        currentIndex: Math.max(0,["none","a","b"].indexOf(root.current.cross_side))
                        onActivated: i => root.mix("side",["none","a","b"][i])
                    }
                    K.Heading { visible: !root.current.master; level: 3; text: "Aplicativos" }
                    Repeater {
                        model: setup.visible && !root.current.master ? root.listApps() : []
                        RowLayout {
                            id: appRow
                            required property string modelData
                            C.CheckBox {
                                Layout.fillWidth: true
                                checked: !!root.current.app_names?.includes(appRow.modelData)
                                text: appRow.modelData==="Other Apps"?"Outros aplicativos":appRow.modelData
                                onClicked: root.assign(appRow.modelData)
                            }
                            C.CheckBox {
                                visible: appRow.modelData!=="Other Apps" && !!root.current.app_names?.includes(appRow.modelData)
                                checked: !!root.current.routing_paused_apps?.includes(appRow.modelData)
                                text: "Pausar roteamento"
                                onClicked: root.mix("pause",appRow.modelData)
                            }
                        }
                    }
                    C.Button { visible: !root.current.master; text: "Digitar nome…"; onClicked: root.edit("app","Aplicativo como aparece no KDE","") }
                    K.Heading { visible: !root.current.master; level: 3; text: "Dispositivo de áudio" }
                    Repeater {
                        model: setup.visible && !root.current.master ? (root.shared.devices || []).filter(d=>d.kind!=="card") : []
                        C.CheckBox {
                            required property var modelData
                            readonly property string key: modelData.kind+":"+modelData.name
                            Layout.fillWidth: true
                            checked: root.current.hardware_id===key
                            text: modelData.title
                            onClicked: root.send("mix.device",{id:root.target,value:key,label:modelData.title})
                        }
                    }
                }
            }
        }
    }
}
