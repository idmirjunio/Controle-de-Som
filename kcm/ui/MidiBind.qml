// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Layouts

GridLayout {
    id: row
    required property var owner
    required property string actionKey
    required property string label
    property string detail: ""
    property bool stacked: false
    readonly property var address: owner.keys[actionKey]
    readonly property bool waiting: owner.midi.learning === actionKey
    readonly property string binding: address ? ((address[1] === "note" ? "Nota " : "CC ") + address[2] + " · canal " + (address[0] + 1)) : ""
    Layout.fillWidth: true
    columns: stacked ? 2 : 3
    columnSpacing: 6
    rowSpacing: 2
    Layout.minimumWidth: 0
    ColumnLayout {
        Layout.columnSpan: row.stacked ? 2 : 1
        Layout.minimumWidth: 0
        spacing: 1
        Layout.fillWidth: true
        QQC.Label {
            text: row.label
            textFormat: Text.PlainText
            Layout.fillWidth: true
            wrapMode: Text.Wrap
        }
        QQC.Label {
            visible: !!row.detail
            text: row.detail
            textFormat: Text.PlainText
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            opacity: 0.72
        }
    }
    QQC.Button {
        Layout.fillWidth: row.stacked
        Layout.minimumWidth: 0
        text: row.waiting ? "Cancelar" : (row.binding || "Associar")
        Accessible.name: text + " · " + row.label
        highlighted: row.waiting
        onClicked: row.owner.send(row.waiting ? "cancel" : "learn", {action: row.actionKey})
    }
    QQC.ToolButton {
        icon.name: "edit-clear"
        implicitWidth: 32
        enabled: !!row.address
        Accessible.name: "Desfazer vínculo de " + row.label
        QQC.ToolTip.text: Accessible.name
        QQC.ToolTip.visible: hovered
        onClicked: row.owner.send("forget",{action:row.actionKey})
    }
}
