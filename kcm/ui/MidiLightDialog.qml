// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Controls.Dialog {
    required property var shared
    signal save(var args)
    parent: Controls.Overlay.overlay
    anchors.centerIn: parent
    modal: true
    width: Math.min(510, parent ? parent.width-32 : 470)

    function ledLabels(action) {
        if (action.startsWith("dev:select:sink:")) return ["Saída padrão","Outra saída"]
        if (action.startsWith("mix:")) return ["Mixagem ativa","Outra mixagem"]
        if (action === "bank:toggle") return ["Filter","Bass"]
        if (action.startsWith("yt:playlist:")) return ["Playlist em uso","Outra playlist"]
        switch (action.slice(3)) {
        case "toggle": case "play": case "pause": return ["Reproduzindo","Pausado"]
        case "repeat": return ["Repetir fila","Repetir faixa","Sem repetição"]
        case "one": case "all": case "none": case "shuffle": return ["Ativado","Desativado"]
        case "mute": return ["Sem som","Com som"]
        case "fullscreen": return ["Tela cheia","Janela"]
        case "like": case "dislike": return ["Marcado","Desmarcado"]
        default: return ["Ao executar","Em repouso"]
        }
    }

    id: light
    property string action
    property string port
    property var labels: []
    title: "Luz MIDI"
    function edit(key, text) {
        action = key
        port = shared.midi.editing
        const props = shared.opts?.controllers?.[port]?.leds?.[key] || {}
        const binding = shared.midi.keys?.[key]
        const addr = props.key || binding || [0,"note",0]
        title = "Luz MIDI · " + text
        custom.checked = !!props.key || !binding || binding[1] !== "note"
        kind.currentIndex = addr[1]==="note" ? 0 : 1
        number.value = addr[2]
        channel.value = addr[0]+1
        labels = ledLabels(key)
        for (let i=0; i<labels.length; ++i) {
            const row = rules.itemAt(i)
            const state = props.states?.[i] || [(key==="yt:pause" ? i===1 : i<labels.length-1) ? 1 : 0,2]
            row.mode = state[0]
            row.freq = Math.round(state[1]*10)
        }
        open()
    }
    contentItem: ColumnLayout {
        spacing: Kirigami.Units.largeSpacing
        Controls.CheckBox { id: custom; text: "Usar endereço MIDI personalizado" }
        RowLayout {
            enabled: custom.checked
            Layout.fillWidth: true
            Controls.ComboBox { id: kind; model: ["Nota", "CC"] }
            Controls.SpinBox { id: number; from: 0; to: 127; Accessible.name: "Número MIDI" }
            Item { Layout.fillWidth: true }
            Controls.Label { text: "Canal" }
            Controls.SpinBox { id: channel; from: 1; to: 16; Accessible.name: "Canal MIDI" }
        }
        Controls.Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            opacity: .77
            text: "Por padrão, a luz usa a nota associada. Para uma luz por CC, informe o endereço."
        }
        Kirigami.Separator { Layout.fillWidth: true }
        Repeater {
            id: rules
            model: 3
            delegate: RowLayout {
                id: ledRow
                required property int index
                property alias mode: modeSelect.currentIndex
                property alias freq: hz.value
                Layout.fillWidth: true
                visible: index < light.labels.length
                Controls.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: light.labels[ledRow.index] || ""
                }
                Controls.ComboBox { id: modeSelect; model: ["Desligada","Ligada","Piscar"] }
                Controls.SpinBox {
                    id: hz
                    from: 2; to: 80
                    enabled: modeSelect.currentIndex === 2
                    textFromValue: (v,loc) => Number(v/10).toLocaleString(loc,'f',1)+" Hz"
                    Accessible.name: "Frequência da luz"
                }
            }
        }
        Controls.Button {
            text: "Restaurar padrão"
            icon.name: "edit-undo"
            onClicked: {
                light.save({uid:light.port,action:light.action,reset:true})
                light.close()
            }
        }
    }
    standardButtons: Controls.Dialog.Save | Controls.Dialog.Cancel
    onAccepted: {
        let states = []
        for (let i=0; i<labels.length; ++i) {
            const row = rules.itemAt(i)
            // qmllint disable missing-property
            states.push([row.mode,row.freq/10])
            // qmllint enable missing-property
        }
        light.save({uid:port,action:action, states:states,
            key:custom.checked ? [channel.value-1,kind.currentIndex===0?"note":"cc",number.value] : null})
    }
}
