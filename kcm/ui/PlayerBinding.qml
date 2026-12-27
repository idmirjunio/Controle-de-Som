// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

RowLayout {
    id: root
    required property var midiState
    required property string action
    signal midi(string op, var args)
    readonly property var address: midiState.keys?.[action] || null
    readonly property bool listening: midiState.learning === action

    function addressLabel(k) {
        if (!k) return "Associar"
        const tag = ({"1,note,7":"PLAY", "1,note,6":"CUE", "1,note,5":"SYNC",
                      "6,note,0":"HOT CUE 1 · E", "6,note,1":"HOT CUE 2 · E",
                      "6,note,2":"HOT CUE 3 · E", "6,note,3":"HOT CUE 4 · E",
                      "7,note,0":"HOT CUE 1 · D"})[k.join(",")]
        return tag || ((k[1] === "note" ? "Nota " : "CC ") + k[2] + " · " + (k[0]+1))
    }

    spacing: 2
    Controls.Button {
        Layout.preferredWidth: Math.min(implicitWidth+4, 155)
        text: root.listening ? "Cancelar" : root.addressLabel(root.address)
        highlighted: root.listening
        onClicked: root.midi(root.listening ? "cancel" : "learn", {action:root.action})
        Controls.ToolTip.visible: hovered
        Controls.ToolTip.text: root.listening ? "Cancelar associação" : root.address ?
            "Alterar vínculo MIDI · canal " + (root.address[0]+1) + " · " + root.address[1] + " " + root.address[2] :
            "Associar um controle MIDI"
    }
    Controls.ToolButton {
        enabled: !!root.address && !root.listening
        text: "Desassociar"
        display: Controls.AbstractButton.IconOnly
        icon.name: "edit-clear"
        onClicked: root.midi("forget", {action:root.action})
        Controls.ToolTip.visible: hovered
        Controls.ToolTip.text: text
    }
}
