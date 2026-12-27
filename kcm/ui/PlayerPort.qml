// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

Controls.ComboBox {
    id: root
    required property var midiState
    signal midi(string op, var args)
    Layout.preferredWidth: 205
    Layout.maximumWidth: 325
    Layout.fillWidth: true
    model: []
    function loadPorts() {
        const next = midiState.ports || []
        if (JSON.stringify(next)!==JSON.stringify(model)) model = next
    }
    onMidiStateChanged: loadPorts()
    Component.onCompleted: loadPorts()
    textRole: "alias"
    valueRole: "uid"
    currentIndex: model.findIndex(p => p.uid===midiState.editing)
    displayText: currentIndex<0 ? "Selecione a controladora" : currentText
    onActivated: root.midi("select",{uid: currentValue})
    Accessible.name: "Controladora MIDI"
    Controls.ToolTip.text: model[currentIndex]?.device || "Controladora"
    Controls.ToolTip.visible: hovered
}
