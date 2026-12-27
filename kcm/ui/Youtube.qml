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
    readonly property var controller: shared?.opts?.controllers?.[uid] || ({})
    readonly property var settings: player.settings || shared?.opts?.youtube || ({})
    readonly property var playlists: settings.playlists || ({})
    readonly property var entries: Object.keys(playlists)
    readonly property var groups: [
        [["toggle","Reproduzir / pausar"],["previous","Faixa anterior"],["next","Próxima faixa"],
         ["back","Voltar"],["forward","Avançar"],["shuffle","Embaralhar fila"],["repeat","Alternar repetição"]],
        [["play","Reproduzir"],["pause","Pausar"],["restart","Reiniciar faixa"],
         ["back5","Voltar 5 s"],["forward5","Avançar 5 s"],["back10","Voltar 10 s"],
         ["forward10","Avançar 10 s"],["back30","Voltar 30 s"],["forward30","Avançar 30 s"]],
        [["all","Repetir fila"],["one","Repetir faixa"],["none","Desativar repetição"]],
        [["mute","Ativar / desativar som"],["down","Diminuir volume interno"],
         ["up","Aumentar volume interno"],["raise","Mostrar janela"],["fullscreen","Alternar tela cheia"]]
    ]

    function timeLabel(value) {
        let n = Math.floor(value || 0)
        const mm = Math.floor(n / 60)
        return (mm >= 60 ? Math.floor(mm / 60) + ":" + ("0" + mm%60).slice(-2) : mm)
            + ":" + ("0" + (n%60)).slice(-2)
    }

    function ledLabels(action) {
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

    component ActionRow : RowLayout {
        id: row
        required property string action
        required property string title
        readonly property bool hot: root.player.lastAction === action
        Layout.fillWidth: true
        Controls.Label {
            Layout.fillWidth: true
            Layout.minimumWidth: 56
            text: row.title
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            font.bold: row.hot
            color: row.hot ? Kirigami.Theme.activeTextColor : Kirigami.Theme.textColor
        }
        PlayerBinding {
            action: row.action
            midiState: root.ports
            onMidi: (op,args) => root.midi(op,args)
        }
        Controls.ToolButton {
            text: "Configurar luz MIDI"
            display: Controls.AbstractButton.IconOnly
            icon.name: "preferences-system"
            Controls.ToolTip.visible: hovered
            Controls.ToolTip.text: text
            onClicked: light.edit(row.action,row.title)
        }
        Controls.Button {
            text: "Usar"
            onClicked: root.send("execute",{action:row.action})
            Controls.ToolTip.visible: hovered
            Controls.ToolTip.text: ["yt:like","yt:dislike"].includes(row.action) ?
                "Altera a avaliação na sua conta do YouTube Music" : row.title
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
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Kirigami.Heading { level: 2; text: "YouTube Music" }
                    Controls.Label {
                        Layout.fillWidth: true
                        text: root.player.status || "Verificando conexão…"
                        opacity: .78
                        wrapMode: Text.Wrap
                    }
                }
                Controls.Button {
                    visible: !root.player.api
                    enabled: !root.player.pairing
                    text: "Conectar"
                    onClicked: root.send("connect",{})
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "Autorize a conexão na janela do YouTube Music."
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
                        Kirigami.Icon {
                            source: "media-playlist-audio"
                            implicitWidth: Kirigami.Units.iconSizes.medium
                            implicitHeight: implicitWidth
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Controls.Label {
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                                text: root.player.title || "Nenhuma faixa selecionada"
                                font.bold: true
                            }
                            Controls.Label {
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                                text: [root.player.artist, root.player.shuffle ? "Aleatório" : "",
                                    root.player.repeat==="ALL" ? "Repetir fila" :
                                    root.player.repeat==="ONE" ? "Repetir faixa" : ""].filter(Boolean).join("  ·  ")
                                opacity: .75
                                visible: !!text
                            }
                        }
                        Repeater {
                            model: [["previous","media-skip-backward","Anterior"],
                                ["toggle","media-playback-start","Reproduzir"],["next","media-skip-forward","Próxima"]]
                            delegate: Controls.ToolButton {
                                required property var modelData
                                readonly property bool pause: modelData[0]==="toggle" && !!root.player.playing
                                display: Controls.AbstractButton.IconOnly
                                icon.name: pause ? "media-playback-pause" : modelData[1]
                                text: pause ? "Pausar" : modelData[2]
                                onClicked: root.send("execute",{action:"yt:" + modelData[0]})
                                Controls.ToolTip.visible: hovered
                                Controls.ToolTip.text: text
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Controls.Label { text: root.timeLabel(root.player.position); opacity: .77 }
                        Controls.ProgressBar {
                            Layout.fillWidth: true
                            to: Math.max(1,root.player.duration || 0)
                            value: root.player.position || 0
                        }
                        Controls.Label { text: root.player.duration ? root.timeLabel(root.player.duration) : "–:––"; opacity: .77 }
                    }
                    Kirigami.Separator { Layout.fillWidth: true }
                    GridLayout {
                        columns: root.width > 560 ? 3 : 2
                        columnSpacing: Kirigami.Units.largeSpacing
                        Layout.fillWidth: true
                        Controls.CheckBox {
                            text: "Luzes MIDI"
                            checked: root.controller.lights ?? true
                            onToggled: root.send("lights",{uid:root.uid,value:checked})
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Controls.Label { Layout.fillWidth: true; text: "Salto" }
                            Controls.SpinBox {
                                from: 1; to: 120
                                value: root.settings.seconds || 10
                                textFromValue: v => v+" s"
                                onValueModified: root.send("setting",{key:"seconds",value:value})
                                Accessible.name: "Salto, em segundos"
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Controls.Label { Layout.fillWidth: true; text: "Passo de volume"; wrapMode: Text.Wrap }
                            Controls.SpinBox {
                                from: 1; to: 50
                                value: root.settings.volume || 5
                                textFromValue: v => v+" %"
                                onValueModified: root.send("setting",{key:"volume",value:value})
                                Accessible.name: "Passo de volume, em porcentagem"
                            }
                        }
                    }
                }
            }
            Controls.Frame {
                Layout.fillWidth: true
                padding: Kirigami.Units.largeSpacing
                ColumnLayout {
                    anchors.fill: parent
                    RowLayout {
                        Layout.fillWidth: true
                        Kirigami.Heading { level: 3; text: "Comandos"; visible: root.width > 580 }
                        Controls.ComboBox {
                            id: group
                            model: ["Transporte","Reprodução e saltos","Repetição","Volume e janela"]
                            Layout.fillWidth: true
                            onActivated: root.midi("cancel",{})
                        }
                        Controls.Button {
                            icon.name: "edit-undo"
                            text: "Restaurar padrão"
                            onClicked: defaults.open()
                        }
                    }
                    Controls.Label {
                        text: "Clique em Associar e pressione um botão MIDI. A engrenagem configura a luz de cada ação."
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        opacity: .78
                    }
                    Repeater {
                        model: root.groups[group.currentIndex] || []
                        delegate: ActionRow {
                            required property var modelData
                            action: "yt:"+modelData[0]
                            title: modelData[1]+(["back","forward"].includes(modelData[0]) ?
                                " "+(root.settings.seconds || 10)+" s" : "")
                        }
                    }
                }
            }
            Controls.Frame {
                Layout.fillWidth: true
                padding: Kirigami.Units.largeSpacing
                ColumnLayout {
                    anchors.fill: parent
                    RowLayout {
                        Layout.fillWidth: true
                        Kirigami.Heading { level: 3; text: "Playlists"; Layout.fillWidth: true }
                        Controls.Button {
                            text: "Adicionar playlist"
                            icon.name: "list-add"
                            onClicked: playlist.edit("")
                        }
                    }
                    Controls.Label { text: "Adicione uma playlist e escolha um botão."; visible: !root.entries.length }
                    Repeater {
                        model: root.entries.length
                        delegate: ColumnLayout {
                            id: entry
                            required property int index
                            readonly property string action: root.entries[index] || ""
                            readonly property var dataItem: root.playlists[entry.action] || ({})
                            Layout.fillWidth: true
                            Kirigami.Separator { visible: entry.index > 0; Layout.fillWidth: true }
                            ActionRow { action: entry.action; title: entry.dataItem.name || "" }
                            RowLayout {
                                Layout.fillWidth: true
                                Controls.CheckBox {
                                    text: "Aleatória"
                                    checked: !!entry.dataItem.shuffle
                                    onToggled: root.send("playlist",{action:entry.action, name:entry.dataItem.name,
                                        id:entry.dataItem.id, shuffle:checked})
                                }
                                Item { Layout.fillWidth: true }
                                Controls.Button {
                                    flat: true
                                    text: "Editar"
                                    icon.name: "document-edit"
                                    onClicked: playlist.edit(entry.action)
                                }
                                Controls.Button {
                                    flat: true
                                    text: "Remover atalho"
                                    icon.name: "list-remove"
                                    onClicked: { remove.action = entry.action; remove.open() }
                                }
                            }
                        }
                    }
                }
            }
            Controls.Frame {
                Layout.fillWidth: true
                padding: Kirigami.Units.largeSpacing
                ColumnLayout {
                    anchors.fill: parent
                    Kirigami.Heading { text: "Interações"; level: 3 }
                    ActionRow { action: "yt:like"; title: "Curtir / remover curtida" }
                    ActionRow { action: "yt:dislike"; title: "Não gostei / remover avaliação" }
                }
            }
        }
    }

    component Prompt : Controls.Dialog {
        parent: Controls.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        width: Math.min(510, parent ? parent.width-32 : 470)
        standardButtons: Controls.Dialog.Ok | Controls.Dialog.Cancel
    }
    Prompt {
        id: defaults
        implicitHeight: implicitHeaderHeight + implicitFooterHeight + 2*spacing + topPadding + bottomPadding + 5*Kirigami.Units.gridUnit
        title: "Restaurar botões da Starlight"
        Controls.Label {
            width: defaults.availableWidth
            text: "Substituir os vínculos do YouTube Music pelos sete botões do lado esquerdo? Os controles dos outros recursos serão preservados."
            wrapMode: Text.Wrap
        }
        onAccepted: root.midi("youtubeDefaults",{})
    }
    Prompt {
        id: remove
        implicitHeight: implicitHeaderHeight + implicitFooterHeight + 2*spacing + topPadding + bottomPadding + 4*Kirigami.Units.gridUnit
        property string action
        title: "Remover atalho"
        Controls.Label {
            width: remove.availableWidth
            text: "Remover este atalho e seus vínculos MIDI? A playlist do YouTube será preservada."
            wrapMode: Text.Wrap
        }
        onAccepted: root.send("removePlaylist",{action:action})
    }
    Prompt {
        id: playlist
        property string action
        property var library: []
        title: "Playlist do YouTube Music"
        function edit(key) {
            const entry = root.playlists[key] || {}
            action = key
            library = [{name:"Informar nome ou link…", id:""}].concat(root.player.library || [])
            choice.currentIndex = 0
            listName.text = entry.name || ""
            url.text = entry.id || ""
            shuffled.checked = entry.shuffle ?? true
            open()
        }
        contentItem: ColumnLayout {
            spacing: Kirigami.Units.largeSpacing
            Controls.Label { text: "Escolher na biblioteca" }
            Controls.ComboBox {
                id: choice
                Layout.fillWidth: true
                textRole: "name"
                model: playlist.library
                onActivated: index => {
                    listName.text = index ? model[index].name : ""
                    url.text = model[index].id
                }
            }
            Controls.TextField { id: listName; Layout.fillWidth: true; placeholderText: "Nome da playlist"; maximumLength: 120 }
            Controls.TextField { id: url; Layout.fillWidth: true; placeholderText: "Link ou ID da playlist (opcional)" }
            Controls.Label {
                Layout.fillWidth: true
                text: "Se o nome se repetir ou não aparecer na biblioteca, cole o link."
                wrapMode: Text.Wrap
            }
            Controls.CheckBox { id: shuffled; text: "Começar em ordem aleatória" }
        }
        standardButtons: Controls.Dialog.Save | Controls.Dialog.Cancel
        onAccepted: root.send("playlist",{action:action, name:listName.text, id:url.text, shuffle:shuffled.checked})
    }

    Prompt {
        id: light
        property string action
        property string port
        property var labels: []
        title: "Luz MIDI"
        function edit(key, text) {
            action = key
            port = root.uid
            const props = root.controller.leds?.[key] || {}
            const addr = props.key || root.ports.keys?.[key] || [0,"note",0]
            title = "Luz MIDI · " + text
            custom.checked = !!props.key
            kind.currentIndex = addr[1]==="note" ? 0 : 1
            number.value = addr[2]
            channel.value = addr[0]+1
            labels = root.ledLabels(key)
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
            Controls.Label { text: "1 Hz equivale a uma piscada por segundo."; opacity: .77 }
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
            root.send("led",{uid:port,action:action, states:states,
                key:custom.checked ? [channel.value-1,kind.currentIndex===0?"note":"cc",number.value] : null})
        }
    }
}
