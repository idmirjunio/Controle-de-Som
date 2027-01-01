// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kirigami as K

C.Frame {
    id: panel
    required property var device
    required property var midiOwner
    readonly property bool active: device.kind !== "card"
    readonly property var channels: device.channels || []
    readonly property var profiles: (device.profiles || []).map(p => p[1] || p[0])
    readonly property int profileIndex: (device.profiles || []).findIndex(p => p[0] === device.active)
    Layout.fillWidth: true
    Layout.minimumWidth: 0
    padding: K.Units.largeSpacing

    function key(op, part = "") {
        function quote(value) {
            return encodeURIComponent(value).replace(/[!'()*]/g, c => "%"+c.charCodeAt(0).toString(16).toUpperCase())
        }
        const card = op === "profile"
        return ["dev", op, card ? "card" : device.kind, quote(card ? device.card : device.name), quote(part)].join(":")
    }
    function profileKey(index) {
        return key("profile", device.profiles[index][0])
    }
    function channelName(index) {
        const names = {"front-left":"Esquerda","front-right":"Direita","front-center":"Central","lfe":"Subwoofer",
            "rear-left":"Traseira esquerda","rear-right":"Traseira direita","mono":"Mono",
            "side-left":"Lateral esquerda","side-right":"Lateral direita"}
        if (channels[index]?.startsWith("aux")) return channels[index].toUpperCase()
        return names[channels[index]] || channels[index]
    }
    function channelKey(index, mute) {
        return key(mute ? "mute" : "volume", channels[index])
    }
    function sections() {
        const list = []
        if (active) list.push({title:"Geral", items:[
            ["Usar como padrão do KDE", key("select")],
            ["Volume do dispositivo", key("volume")],
            ["Silenciar dispositivo", key("mute")]
        ]})
        if (profiles.length) {
            const items = profiles.map((name,i) => [name + (i === profileIndex ? " · Ativo" : ""), profileKey(i)])
            list.push({title:"Perfis de áudio", items:items})
        }
        if (channels.length) {
            const items = []
            for (let i=0; i<channels.length; ++i) {
                items.push([channelName(i)+" · Volume", channelKey(i,false)])
                items.push([channelName(i)+" · Mudo", channelKey(i,true)])
            }
            list.push({title:"Canais de áudio", items:items})
        }
        return list
    }

    ColumnLayout {
        anchors.left: parent.left
        anchors.right: parent.right
        spacing: K.Units.smallSpacing
        RowLayout {
            K.Heading {
                level: 4
                text: panel.device.title || panel.device.name
                textFormat: Text.PlainText
                Layout.fillWidth: true
                wrapMode: Text.Wrap
            }
            C.Label {
                text: ({"sink":"Saída","source":"Entrada","card":"Inativo"})[panel.device.kind] || ""
                opacity: .75
            }
        }
        ColumnLayout {
            id: group
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            readonly property var sections: panel.sections()
            readonly property var current: sections[categories.currentIndex]
            C.TabBar {
                id: categories
                Layout.fillWidth: true
                visible: count > 1
                onCurrentIndexChanged: if (panel.midiOwner?.midi.learning) panel.midiOwner.send("cancel",{})
                Repeater {
                    model: group.sections.length
                    C.TabButton {
                        required property int index
                        text: group.sections[index]?.title || ""
                    }
                }
            }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                uniformCellWidths: true
                columnSpacing: K.Units.largeSpacing * 2
                rowSpacing: K.Units.largeSpacing
                Repeater {
                    model: group.current?.items || []
                    MidiBind {
                        required property var modelData
                        owner: panel.midiOwner
                        label: modelData[0]
                        actionKey: modelData[1]
                        stacked: group.width < 735
                    }
                }
            }
        }
    }
}
