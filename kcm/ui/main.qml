// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kcmutils as KCM
import org.kde.kirigami as K

KCM.AbstractKCM {
    id: root
    implicitWidth: K.Units.gridUnit * 52
    implicitHeight: K.Units.gridUnit * 40
    readonly property var snapshot: kcm.dataModel
    readonly property var tabs: ["Mixer","Equalizador","Controles MIDI","Wheels","YouTube Music"]
    property int selected: kcm.page
    readonly property bool activeSession: !!root.snapshot.controls
    readonly property bool online: kcm.connected
    readonly property string learning: root.snapshot.midi?.learning || ""
    property string alert: ""
    function request(op, args) { kcm.send(op, args || {}) }
    function showPage(i) {
        if (i !== selected) {
            if (learning) request("midi.cancel")
            selected = i
        }
        report()
    }
    function report() {
        if (online) request("view", { page:selected, shown:visible })
    }
    onVisibleChanged: report()
    onOnlineChanged: report()
    Component.onCompleted: report()
    Connections {
        target: kcm
        function onPageChanged() { root.showPage(kcm.page) }
        function onMessageChanged() { root.alert = kcm.message; dismiss.restart() }
    }
    Timer { id: dismiss; interval: 5100; onTriggered: root.alert = "" }
    Shortcut { enabled: root.visible; sequence: "Ctrl+1"; onActivated: root.showPage(0) }
    Shortcut { enabled: root.visible; sequence: "Ctrl+2"; onActivated: root.showPage(1) }
    Shortcut { enabled: root.visible; sequence: "Ctrl+3"; onActivated: root.showPage(2) }
    Shortcut { enabled: root.visible; sequence: "Ctrl+4"; onActivated: root.showPage(3) }
    Shortcut { enabled: root.visible; sequence: "Ctrl+5"; onActivated: root.showPage(4) }
    Shortcut { enabled: root.visible && root.learning.length > 0; sequence: "Esc"; onActivated: root.request("midi.cancel") }
    ColumnLayout {
        anchors.fill: parent
        spacing: K.Units.smallSpacing
        C.TabBar {
            Layout.fillWidth: true
            visible: root.width > 675
            currentIndex: root.selected
            Repeater {
                model: root.tabs
                C.TabButton {
                    required property int index
                    required property string modelData
                    text: modelData
                    onClicked: root.showPage(index)
                }
            }
        }
        C.ComboBox {
            visible: root.width <= 675
            Layout.fillWidth: true
            model: root.tabs
            currentIndex: root.selected
            onActivated: index => root.showPage(index)
        }
        K.InlineMessage {
            Layout.fillWidth: true
            visible: root.learning.length > 0 || root.alert.length > 0
            type: K.MessageType.Information
            text: root.learning ? "Associe " + root.learning + " movendo um controle ou pressionando um botão." : root.alert
            actions: K.Action {
                text: "Cancelar"
                visible: !!root.learning
                onTriggered: root.request("midi.cancel")
            }
        }
        Loader {
            Layout.fillHeight: true
            Layout.fillWidth: true
            active: root.online && (root.activeSession || root.selected === 1)
            sourceComponent: [mixer, equalizer, midi, wheels, youtube][root.selected]
        }
        K.PlaceholderMessage {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.online || (!root.activeSession && root.selected !== 1)
            icon.name: "audio-card"
            text: root.online ? "Controles em pausa" : "Aguardando o controlador de som"
            explanation: root.online ? "O equalizador e a detecção multicanal continuam ativos." : "O módulo vai se reconectar automaticamente."
            helpfulAction: K.Action {
                text: root.online ? "Ativar controles" : "Iniciar serviço"
                onTriggered: root.online ? root.request("start") : kcm.restart()
            }
        }
        K.Separator { Layout.fillWidth: true }
        RowLayout {
            Layout.fillWidth: true
            K.Icon { source: root.snapshot.online ? "audio-volume-high" : "audio-volume-muted"; implicitWidth: 18; implicitHeight: 18 }
            C.Label {
                Layout.fillWidth: true
                elide: Text.ElideRight
                text: {
                    if (!root.online) return "Aguardando conexão"
                    const list = [root.snapshot.online ? "Áudio conectado" : "Aguardando áudio"]
                    if (!root.activeSession) list.push("Controles em pausa")
                    else {
                        if (root.snapshot.config?.hardware?.input_mode !== "usb") {
                            const live = (root.snapshot.midi?.ports || []).filter(p=>p.online).map(p=>p.alias)
                            list.push(live.length ? live.join(" + ") : "Aguardando MIDI")
                        }
                        if (root.snapshot.config?.hardware?.input_mode !== "midi_only")
                            list.push(root.snapshot.midi?.serial ? "Arduino conectado" : "Aguardando Arduino")
                    }
                    return list.join("  ·  ")
                }
            }
            C.ToolButton {
                id: manage
                enabled: root.online
                icon.name: "configure"
                text: "Sessão"
                onClicked: menu.open()
                C.Menu {
                    id: menu
                    y: -height
                    x: manage.width-width
                    C.MenuItem {
                        text: "Ativar controles ao entrar no KDE"
                        checkable: true
                        checked: root.snapshot.opts?.autostart !== false
                        onTriggered: root.request("autostart",{value:checked})
                    }
                    C.MenuItem {
                        text: root.activeSession ? "Pausar mixer e controladoras" : "Ativar mixer e controladoras"
                        onTriggered: root.request(root.activeSession ? "pause" : "start")
                    }
                }
            }
        }
    }
    Component {
        id: mixer
        Mixer { shared: root.snapshot; onSend: (op,args) => root.request(op,args) }
    }
    Component {
        id: equalizer
        Equalizer {
            model: root.snapshot.eq || ({})
            devices: root.snapshot.devices || []
            controls: !!root.snapshot.controls
            onSend: (op,args) => root.request("eq."+op,args)
            onSelectOutput: name => root.request("audio.control",{action:"dev:select:sink:"+encodeURIComponent(name)+":"})
        }
    }
    Component {
        id: midi
        Midi {
            shared: root.snapshot
            model: root.snapshot.midi || ({})
            onSend: (op,args) => root.request("midi."+op,args)
            onPlayerCommand: (op,args) => root.request("player."+op,args)
        }
    }
    Component {
        id: wheels
        Wheels {
            shared: root.snapshot; model: root.snapshot.player || ({})
            onSend: (op,args) => root.request("player."+op,args)
            onMidi: (op,args) => root.request("midi."+op,args)
        }
    }
    Component {
        id: youtube
        Youtube {
            shared: root.snapshot; model: root.snapshot.player || ({})
            onSend: (op,args) => root.request("player."+op,args)
            onMidi: (op,args) => root.request("midi."+op,args)
        }
    }
}
