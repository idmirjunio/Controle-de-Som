// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: root
    property var model: ({})
    property var shared: ({})
    signal send(string op, var args)
    signal midi(string op, var args)
    readonly property var player: model || ({})
    readonly property var ports: shared?.midi || ({})
    readonly property string uid: ports.editing || shared?.opts?.editing || "main"
    readonly property var cfg: shared?.opts?.controllers?.[uid]?.wheels || ({})
    readonly property bool wide: width > 745

    function setValue(key, val) {
        root.send("wheel",{uid:root.uid, key:key, value:val})
    }

    component Switch : Controls.CheckBox {
        required property string field
        checked: !!root.cfg[field]
        onToggled: root.setValue(field,checked)
    }

    component Numeric : RowLayout {
        id: row
        required property string field
        required property string title
        required property int low
        required property int high
        property int step: 1
        property int scale: 1
        property string unit: ""
        Layout.fillWidth: true
        Controls.Label {
            Layout.fillWidth: true
            text: row.title
            wrapMode: Text.Wrap
        }
        Controls.SpinBox {
            Layout.preferredWidth: 126
            editable: true
            from: row.low
            to: row.high
            stepSize: row.step
            value: Math.round((root.cfg[row.field] || 0)*row.scale)
            textFromValue: (v, loc) => Number(v / row.scale).toLocaleString(loc, 'f',
                row.scale===1 ? 0 : row.scale===10 ? 1 : 2) + row.unit
            valueFromText: (s, loc) => Math.round(Number.fromLocaleString(loc, s.replace(row.unit, ""))*row.scale)
            onValueModified: root.setValue(row.field,value/row.scale)
            Accessible.name: row.title
        }
    }

    component Deck : Controls.Frame {
        id: deck
        required property int side
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        Layout.preferredWidth: 330
        padding: Kirigami.Units.largeSpacing
        ColumnLayout {
            anchors.fill: parent
            Kirigami.Heading {
                level: 3
                text: deck.side===0 ? "Roda esquerda" : "Roda direita"
            }
            Repeater {
                model: [["touch","Toque"],["top","Giro com toque"],["edge","Giro pela borda"]]
                delegate: RowLayout {
                    id: bindingRow
                    required property var modelData
                    Layout.fillWidth: true
                    Controls.Label {
                        Layout.fillWidth: true
                        text: bindingRow.modelData[1]
                        wrapMode: Text.Wrap
                    }
                    PlayerBinding {
                        midiState: root.ports
                        action: "wheel:" + deck.side + ":" + bindingRow.modelData[0]
                        onMidi: (op,args) => root.midi(op,args)
                    }
                }
            }
        }
    }

    Controls.ScrollView {
        id: scroll
        anchors.fill: parent
        contentWidth: availableWidth
        Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff
        clip: true
        ColumnLayout {
            width: scroll.availableWidth
            spacing: Kirigami.Units.largeSpacing

            RowLayout {
                Layout.fillWidth: true
                Kirigami.Icon {
                    source: "media-optical-audio"
                    implicitWidth: Kirigami.Units.iconSizes.medium
                    implicitHeight: implicitWidth
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 1
                    Kirigami.Heading { text: "Wheels"; level: 2 }
                    Controls.Label {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        opacity: .76
                        text: "YouTube Music  ·  " + (!root.player.bridge ? "aguardando extensão" :
                              root.player.scratch!=="pronto" ? "somente pitch bend" :
                              root.player.playing ? "conectado" : "pronto, em pausa")
                    }
                }
                PlayerPort {
                    midiState: root.ports
                    onMidi: (op,args) => root.midi(op,args)
                }
            }
            Controls.Frame {
                Layout.fillWidth: true
                padding: Kirigami.Units.largeSpacing
                ColumnLayout {
                    anchors.fill: parent
                    RowLayout {
                        Layout.fillWidth: true
                        Switch { field: "enabled"; text: "Ativar rodas" }
                        Item { Layout.fillWidth: true }
                        Controls.Label {
                            text: root.player.progress || "Em repouso"
                            color: Kirigami.Theme.activeTextColor
                        }
                    }
                    Controls.Label {
                        Layout.fillWidth: true
                        text: "As duas rodas atuam na faixa em reprodução. O primeiro toque tem prioridade."
                        wrapMode: Text.Wrap
                        opacity: .77
                    }
                    GridLayout {
                        columns: root.wide ? 2 : 1
                        Layout.fillWidth: true
                        columnSpacing: Kirigami.Units.gridUnit
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 330
                            Switch { text: "Scratch"; field: "scratch" }
                            Controls.Label {
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                text: "Toque a superfície e gire para frente ou para trás nos últimos segundos de áudio."
                                opacity: .77
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 330
                            Switch { text: "Pitch bend"; field: "pitch" }
                            Controls.Label {
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                text: "Gire a borda para variar a velocidade de reprodução por um instante."
                                opacity: .77
                            }
                        }
                    }
                }
            }
            GridLayout {
                columns: root.wide ? 2 : 1
                columnSpacing: Kirigami.Units.largeSpacing
                rowSpacing: columnSpacing
                Layout.fillWidth: true
                Deck { side: 0 }
                Deck { side: 1 }
            }
            Controls.Frame {
                Layout.fillWidth: true
                padding: Kirigami.Units.largeSpacing
                ColumnLayout {
                    anchors.fill: parent
                    spacing: Kirigami.Units.largeSpacing
                    Kirigami.Heading { text: "Resposta do giro"; level: 3 }
                    GridLayout {
                        columns: root.wide ? 2 : 1
                        columnSpacing: Kirigami.Units.gridUnit
                        Layout.fillWidth: true
                        Numeric { title: "Sensibilidade"; field: "sensitivity"; low: 1; high: 40; scale: 10; unit: " ×" }
                        Numeric { title: "Aceleração"; field: "acceleration"; low: 0; high: 200; step: 5; scale: 100 }
                        Numeric { title: "Pitch máximo"; field: "bend"; low: 1; high: 200; unit: " %" }
                        Numeric { title: "Estabilizar toque"; field: "debounce"; low: 0; high: 80; unit: " ms" }
                        Numeric { title: "Ignorar passos até"; field: "noise"; low: 0; high: 6 }
                        RowLayout {
                            Layout.fillWidth: true
                            Controls.Label { Layout.fillWidth: true; text: "Valores MIDI" }
                            Controls.ComboBox {
                                model: ["1 / 127 · relativo", "Centro em 64", "Sinal e magnitude"]
                                currentIndex: root.cfg.encoding || 0
                                onActivated: index => root.setValue("encoding",index)
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Switch { text: "Inverter direção"; field: "invert" }
                        Item { Layout.fillWidth: true }
                        Controls.Button {
                            icon.name: "edit-undo"
                            text: "Restaurar resposta"
                            onClicked: root.send("wheelResponse",{uid:root.uid})
                        }
                    }
                    Controls.Label {
                        text: "Na Starlight, mantenha o filtro em 0 para reconhecer passos unitários."
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        opacity: .77
                    }
                }
            }
        }
    }
}
