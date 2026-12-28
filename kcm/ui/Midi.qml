// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as QQC
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: root
    property var model: ({})
    property var shared: ({})
    signal send(string op, var args)
    signal playerCommand(string op, var args)
    readonly property var midi: root.model || ({})
    readonly property var keys: midi.keys || ({})
    readonly property var port: ports.find(p => p.uid === midi.editing) || ({})
    readonly property var opts: shared?.opts || ({})
    readonly property var hardware: shared?.config?.hardware || ({})
    readonly property var settings: shared?.config?.settings || ({})
    readonly property var bank: midi.bank || ({})
    readonly property bool nativeKnobs: (port.device || "").toLowerCase().includes("starlight")
    readonly property var bankNames: ["Bass · esquerda","Bass · direita","Filter · esquerda","Filter · direita"]
    // Cache lists separately. Meter and playback updates must not destroy focused editors.
    property var ports: []
    property var devices: []
    property var profiles: []
    property var commands: []
    property var playerLights: []
    property var knobs: []
    property var missing: []
    property var available: []
    property var unused: []
    property var serialPorts: []
    property var opConfirm: ({})
    function distinct(name, values) {
        if (JSON.stringify(root[name]) !== JSON.stringify(values))
            root[name] = values
    }
    function updateLists() {
        distinct("ports", midi.ports || [])
        distinct("devices", shared?.devices || [])
        distinct("profiles", (shared?.profiles || []).map(p => ({name:p.name,id:p.id})))
        distinct("commands", Object.entries(opts.commands || {}).map(([k,c]) => ({id:k,name:c.name,line:c.command})))
        const player = shared?.player || {}
        const actions = Object.entries(player.labels || {}).map(([k,title]) => ({key:"yt:"+k,title:title}))
        for (const [key,playlist] of Object.entries(player.settings?.playlists || {}))
            actions.push({key:key,title:"Playlist · "+playlist.name})
        actions.sort((a,b) => a.title.localeCompare(b.title, "pt-BR", {numeric:true}))
        distinct("playerLights",actions)
        const channels = shared?.profile?.channels || []
        const targets = [{id:-1,name:"Sem destino"}]
        for (const ch of channels) {
            if (ch.knob_type !== "detented" || (ch.is_midi && hardware.input_mode === "usb") ||
                (!ch.is_midi && hardware.input_mode === "midi_only"))
                continue
            const eq = ch.eq_binding || {}
            const name = ch.label || (eq.scope === "tone" ? ["Graves","Médios","Agudos"][eq.category] : (eq.hz || 0) + " Hz")
            targets.push({id:ch.index,name:(ch.index+1)+" · "+name})
        }
        distinct("knobs", targets)
        const ids = devices.map(d => d.name).concat(devices.map(d => d.card))
        const missingKeys = []
        for (const key of Object.keys(keys)) {
            if (!key.startsWith("dev:")) continue
            const parts=key.split(":")
            try {
                const name=decodeURIComponent(parts[3])
                if (!ids.includes(name)) missingKeys.push({key:key,name:name+" · "+decodeURIComponent(parts[4] || parts[1])})
            } catch (_) {}
        }
        distinct("missing", missingKeys)
        const used = ports.map(p => p.device)
        const free = (midi.available || []).filter(name => !used.includes(name))
        distinct("available", [port.device || ""].concat(free))
        distinct("unused", free.filter(name => !name.startsWith("Midi Through")))
        const serial = ["Automática"].concat(midi.serialPorts || [])
        if (hardware.port && !serial.includes(hardware.port)) serial.push(hardware.port)
        distinct("serialPorts",serial)
    }
    onModelChanged: refresh.restart()
    onSharedChanged: refresh.restart()
    Component.onCompleted: updateLists()
    Timer { id: refresh; interval: 0; onTriggered: root.updateLists() }
    function selectPort(index) {
        if (index>=0 && index<ports.length) send("select",{uid:ports[index].uid})
    }
    function ownerName(slot) {
        const ch=1+(slot%2), cc=slot<2?2:1
        for (const target of knobs) {
            const key=keys["vol:"+target.id]
            if (key && key[0]===ch && key[1]==="cc" && key[2]===cc) return target.name
        }
        return "Livre"
    }
    function confirm(title,op,args) {
        opConfirm = {title:title, op:op,args:args}
        ask.open()
    }
    QQC.Dialog {
        id: ask
        parent: QQC.Overlay.overlay
        anchors.centerIn: parent
        modal: true
        title: root.opConfirm.title || ""
        standardButtons: QQC.Dialog.Yes | QQC.Dialog.Cancel
        onAccepted: root.send(root.opConfirm.op,root.opConfirm.args)
    }
    QQC.Dialog {
        id: editCommand
        parent: QQC.Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(520,parent ? parent.width - 32 : 520)
        property string commandId: ""
        modal: true
        title: commandId ? "Editar comando" : "Adicionar comando"
        standardButtons: QQC.Dialog.Save | QQC.Dialog.Cancel
        function edit(c) {
            commandId=c.id||""
            commandName.text=c.name||""
            commandText.text=c.line||""
            open()
            commandName.forceActiveFocus()
        }
        onAccepted: root.send("command",{action:commandId,name:commandName.text,command:commandText.text})
        contentItem: ColumnLayout {
            QQC.TextField { id: commandName; placeholderText:"Nome"; Layout.fillWidth:true }
            QQC.TextField { id: commandText; placeholderText:"Comando"; Layout.fillWidth:true }
            QQC.Label {
                Layout.fillWidth:true
                text: "O botão associado executará este comando na sua sessão."
                wrapMode: Text.Wrap
            }
        }
    }

    component Title: Kirigami.Heading {
        level: 4
        textFormat: Text.PlainText
        Layout.fillWidth: true
        wrapMode: Text.Wrap
    }
    component Hint: QQC.Label {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        opacity: 0.78
    }
    component Section: QQC.Frame {
        Layout.fillWidth: true
        padding: 14
    }
    component Bind: MidiBind { owner:root }

    ColumnLayout {
        anchors.fill:parent
        spacing: Kirigami.Units.smallSpacing
        RowLayout {
            Layout.fillWidth:true
            QQC.Label {text:"Controladora"}
            QQC.ComboBox {
                Layout.fillWidth:true
                Layout.maximumWidth:420
                model:root.ports
                textRole:"alias"
                currentIndex:root.ports.findIndex(p => p.uid===root.midi.editing)
                onActivated:index => root.selectPort(index)
            }
            QQC.Label {
                text: !root.port.enabled ? "Desativada" : root.port.online ? "Conectada" : "Desconectada"
                color: root.port.online ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
            }
            Item {Layout.fillWidth:true}
            QQC.ToolButton {
                icon.name:"settings-configure"
                Accessible.name:"Configurar controladoras e Arduino"
                QQC.ToolTip.visible:hovered
                QQC.ToolTip.text:Accessible.name
                onClicked:tabs.currentIndex=4
            }
        }
        QQC.TabBar {
            id:tabs
            Layout.fillWidth:true
            onCurrentIndexChanged: {
                if (root.midi.learning) root.send("cancel",{})
                if (scroll && scroll.contentItem) scroll.contentItem.contentY=0
            }
            QQC.TabButton {text:"Dispositivos"}
            QQC.TabButton {text:"Mixers"}
            QQC.TabButton {text:"Comandos"}
            QQC.TabButton {text:"Luzes"}
            QQC.TabButton {text:"Configuração"}
        }
        QQC.ScrollView {
            id:scroll
            Layout.fillHeight:true
            Layout.fillWidth:true
            clip:true
            contentWidth:availableWidth
            QQC.ScrollBar.horizontal.policy:QQC.ScrollBar.AlwaysOff
            Loader {
                width: Math.max(0,scroll.availableWidth - 14)
                sourceComponent:[devicesView,knobsView,commandsView,lightsView,settingsView][tabs.currentIndex] || null
            }
        }
    }

    Component {
        id:devicesView
        ColumnLayout {
            spacing:12
            Hint { text:root.devices.length ? "Clique em Associar e, em seguida, mova o controle ou pressione o botão desejado." : "Aguardando dispositivos de áudio…" }
            Bind {
                visible: root.devices.filter(d => d.kind==="sink").length > 1
                label: "Próxima saída do KDE"
                actionKey: "out:next"
            }
            Repeater {
                model:root.devices
                delegate: DevicePanel {
                    required property var modelData
                    device: modelData
                    midiOwner: root
                }
            }
            Title {visible:root.missing.length>0;text:"Dispositivos ausentes"}
            Repeater {
                model: root.missing
                delegate: Bind {
                    required property var modelData
                    label:modelData.name
                    actionKey:modelData.key
                }
            }
        }
    }

    Component {
        id:knobsView
        ColumnLayout {
            spacing:12
            Section {
                ColumnLayout {
                    anchors.left:parent.left
                    anchors.right:parent.right
                    Title {text:"Mixagens do Mixer"}
                    Bind {label:"Próxima mixagem";actionKey:"mix:next"}
                    Bind {label:"Mixagem anterior";actionKey:"mix:prev"}
                    Repeater {
                        model:root.profiles
                        delegate: Bind {
                            required property var modelData
                            label:modelData.name
                            actionKey:"mix:"+modelData.id
                        }
                    }
                    Bind {label:"Transição A/B";actionKey:"cross"}
                }
            }
            Section {
                ColumnLayout {
                    anchors.left:parent.left
                    anchors.right:parent.right
                    RowLayout {
                        Title {text:"Detented · Bass / Filter"}
                        QQC.Button {visible:root.nativeKnobs;text:"Preparar os 4 knobs";onClicked:root.send("prepare",{})}
                    }
                    Hint {visible:root.nativeKnobs;text:"Na Starlight, a posição Bass usa CC 2 e a posição Filter usa CC 1 em cada lado."}
                    Repeater {
                        model:root.nativeKnobs?root.bankNames:[]
                        delegate: RowLayout {
                            required property string modelData
                            required property int index
                            Layout.fillWidth:true
                            QQC.Label {text:parent.modelData;Layout.fillWidth:true}
                            QQC.Label {text:root.ownerName(parent.index);textFormat:Text.PlainText}
                        }
                    }
                    QQC.CheckBox {
                        text:"Usar um botão MIDI para alternar Bass e Filter"
                        checked:!!root.bank.enabled
                        onClicked:root.send("bank",{enabled:checked})
                    }
                    ColumnLayout {
                        visible:!!root.bank.enabled
                        Layout.fillWidth:true
                        Hint {text:"Banco ativo · "+(root.midi.currentBank?"Filter":"Bass")}
                        Bind {label:"Botão de troca";actionKey:"bank:toggle"}
                        Bind {label:"Giro esquerdo";actionKey:"bank:left"}
                        Bind {label:"Giro direito";actionKey:"bank:right"}
                        Repeater {
                            model:root.bankNames
                            delegate: RowLayout {
                                id:slot
                                required property string modelData
                                required property int index
                                Layout.fillWidth:true
                                QQC.Label {text:slot.modelData;Layout.fillWidth:true}
                                QQC.ComboBox {
                                    Layout.preferredWidth:250
                                    textRole:"name"
                                    model:root.knobs
                                    currentIndex:Math.max(0,root.knobs.findIndex(k=>k.id===(root.bank.targets||[])[slot.index]))
                                    onActivated:i=>root.send("bank",{slot:slot.index,id:root.knobs[i].id})
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    Component {
        id:commandsView
        ColumnLayout {
            spacing:12
            RowLayout {
                Title {text:"Comandos pessoais"}
                QQC.Button {text:"Adicionar comando";icon.name:"list-add";onClicked:editCommand.edit({})}
            }
            Hint {visible:!root.commands.length;text:"Crie um comando para poder associá-lo a um botão da controladora."}
            Repeater {
                model:root.commands
                delegate: Section {
                    id:cmd
                    required property var modelData
                    ColumnLayout {
                        anchors.left:parent.left
                        anchors.right:parent.right
                        Bind {label:cmd.modelData.name;detail:cmd.modelData.line;actionKey:cmd.modelData.id}
                        RowLayout {
                            Item {Layout.fillWidth:true}
                            QQC.Button {text:"Editar";icon.name:"document-edit";onClicked:editCommand.edit(cmd.modelData)}
                            QQC.Button {text:"Excluir";icon.name:"edit-delete";onClicked:root.confirm("Excluir o comando e o vínculo MIDI?","delete",{action:cmd.modelData.id})}
                        }
                    }
                }
            }
        }
    }
    MidiLightDialog {
        id: light
        shared: root.shared
        onSave: args => root.playerCommand("led",args)
    }
    component Indicator: RowLayout {
        id: indicator
        required property string actionKey
        required property string title
        readonly property var rule: root.opts.controllers?.[root.midi.editing]?.leds?.[actionKey]
        readonly property var address: rule?.key || root.keys[actionKey]
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        ColumnLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            spacing: 1
            QQC.Label {
                Layout.fillWidth: true
                text: indicator.title
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
            }
            QQC.Label {
                Layout.fillWidth: true
                readonly property var addr: indicator.address
                text: !indicator.rule && !indicator.actionKey.startsWith("yt:") ? "Desativada" :
                      !addr || (!indicator.rule?.key && addr[1]!=="note") ? "Sem endereço" :
                      (addr[1]==="note" ? "Nota " : "CC ")+addr[2]+" · canal "+(addr[0]+1)
                opacity: .7
                wrapMode: Text.Wrap
            }
        }
        QQC.ToolButton {
            text: "Configurar luz de " + indicator.title
            icon.name: "settings-configure"
            display: QQC.AbstractButton.IconOnly
            QQC.ToolTip.visible: hovered
            QQC.ToolTip.text: text
            onClicked: light.edit(indicator.actionKey,indicator.title)
        }
    }
    component LightGrid: GridLayout {
        Layout.fillWidth: true
        columns: 2
        uniformCellWidths: true
        columnSpacing: Kirigami.Units.largeSpacing * 2
        rowSpacing: Kirigami.Units.largeSpacing
    }
    Component {
        id: lightsView
        ColumnLayout {
            spacing: Kirigami.Units.largeSpacing
            QQC.Switch {
                text: "Ativar luzes MIDI"
                checked: root.opts.controllers?.[root.midi.editing]?.lights ?? true
                onToggled: root.playerCommand("lights",{uid:root.midi.editing,value:checked})
            }
            Section {
                ColumnLayout {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    Title { text: "Saída padrão do KDE" }
                    LightGrid {
                        Repeater {
                            model: root.devices.filter(d => d.kind==="sink")
                            Indicator {
                                required property var modelData
                                title: modelData.title || modelData.name
                                actionKey: "dev:select:sink:"+encodeURIComponent(modelData.name).replace(/[!'()*]/g, c => "%"+c.charCodeAt(0).toString(16).toUpperCase())+":"
                            }
                        }
                    }
                    Kirigami.Separator { Layout.fillWidth: true }
                    Title { text: "Mixagens e banco" }
                    LightGrid {
                        Repeater {
                            model: root.profiles
                            Indicator {
                                required property var modelData
                                title: modelData.name
                                actionKey: "mix:"+modelData.id
                            }
                        }
                        Indicator { title: "Banco Bass / Filter"; actionKey: "bank:toggle" }
                    }
                }
            }
            Section {
                ColumnLayout {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    Title { text: "YouTube Music" }
                    LightGrid {
                        Repeater {
                            model: root.playerLights
                            Indicator {
                                required property var modelData
                                title: modelData.title
                                actionKey: modelData.key
                            }
                        }
                    }
                }
            }
        }
    }
    Component {
        id:settingsView
        ColumnLayout {
            spacing:12
            Section {
                ColumnLayout {
                    anchors.left:parent.left
                    anchors.right:parent.right
                    Title {text:"Controladora selecionada"}
                    Hint {text:"Todas as portas ativas funcionam juntas. A seleção determina quais vínculos serão editados."}
                    GridLayout {
                        columns:2
                        Layout.fillWidth:true
                        QQC.Label {text:"Nome"}
                        QQC.TextField {id:nameField;Layout.fillWidth:true;text:root.port.alias||"";maximumLength:60}
                        QQC.Label {text:"Porta MIDI"}
                        QQC.ComboBox {id:device;Layout.fillWidth:true;model:root.available;currentIndex:0;displayText:currentText||"Selecione uma porta"}
                        Item {}
                        QQC.CheckBox {id:enabledBox;text:"Ativar esta controladora";checked:!!root.port.enabled}
                        Item {}
                        QQC.CheckBox {id:feedbackBox;text:"Enviar volume e mudo do Mixer";checked:!!root.port.feedback}
                    }
                    RowLayout {
                        QQC.Button {
                            visible:root.midi.editing!=="main"
                            text:"Remover"
                            icon.name:"list-remove"
                            onClicked:root.confirm("Remover a controladora e seus vínculos?","remove",{uid:root.midi.editing})
                        }
                        Item {Layout.fillWidth:true}
                        QQC.Button {text:"Reconectar";icon.name:"view-refresh";onClicked:root.send("reconnect",{})}
                        QQC.Button {
                            text:"Salvar"
                            icon.name:"document-save"
                            onClicked:root.send("update",{alias:nameField.text,device:device.currentText,enabled:enabledBox.checked,feedback:feedbackBox.checked})
                        }
                    }
                    QQC.ToolSeparator {orientation:Qt.Horizontal;Layout.fillWidth:true}
                    Title {text:"Outra controladora"}
                    RowLayout {
                        QQC.ComboBox {
                            id:newDevice
                            Layout.fillWidth:true
                            model:root.unused
                            enabled:count>0
                            displayText:currentText||"Nenhuma outra porta disponível"
                        }
                        QQC.Button {text:"Adicionar";icon.name:"list-add";enabled:newDevice.count>0;onClicked:root.send("add",{device:newDevice.currentText})}
                    }
                }
            }
            Section {
                ColumnLayout {
                    anchors.left:parent.left
                    anchors.right:parent.right
                    Title {text:"Entrada MIDI e Arduino"}
                    GridLayout {
                        columns:2
                        Layout.fillWidth:true
                        QQC.Label {text:"Usar"}
                        QQC.ComboBox {
                            id:input
                            Layout.fillWidth:true
                            property var modes:["midi_only","usb","hybrid"]
                            model:["MIDI","USB · Arduino","MIDI + USB"]
                            currentIndex:Math.max(0,modes.indexOf(root.hardware.input_mode))
                        }
                        QQC.Label {text:"Porta do Arduino";visible:usb.visible}
                        QQC.ComboBox {
                            id:usb
                            visible:input.currentIndex!==0
                            Layout.fillWidth:true
                            model:root.serialPorts
                            editable:true
                            currentIndex:Math.max(0,root.serialPorts.indexOf(root.hardware.port))
                        }
                        QQC.Label {text:"Velocidade";visible:usb.visible}
                        QQC.ComboBox {
                            id:baud
                            visible:usb.visible
                            Layout.fillWidth:true
                            model:[9600,19200,38400,57600,115200,230400]
                            currentIndex:Math.max(0,model.indexOf(root.hardware.baud_rate||9600))
                        }
                        QQC.Label {text:"Curva de volume";visible:usb.visible}
                        RowLayout {
                            visible:usb.visible
                            Layout.fillWidth:true
                            QQC.Slider {id:exponent;Layout.fillWidth:true;from:1;to:3;stepSize:0.1;value:root.settings.volume_exponent||2}
                            QQC.Label {text:exponent.value.toLocaleString(Qt.locale(),"f",1)}
                        }
                        QQC.Label {text:"Variação mínima";visible:usb.visible}
                        RowLayout {
                            visible:usb.visible
                            Layout.fillWidth:true
                            QQC.Slider {id:threshold;Layout.fillWidth:true;from:0.1;to:10;stepSize:0.1;value:100*(root.settings.threshold||0.01)}
                            QQC.Label {text:threshold.value.toLocaleString(Qt.locale(),"f",1)+"%"}
                        }
                    }
                    Hint {visible:usb.visible;text:root.midi.serial?"Conectado em "+root.midi.path:"Aguardando Arduino"}
                    QQC.CheckBox {id:login;text:"YouTube Music em 30% ao entrar no KDE";checked:!!root.opts.login30}
                    QQC.Button {
                        text:"Salvar entrada"
                        icon.name:"document-save"
                        Layout.alignment:Qt.AlignRight
                        onClicked:root.send("settings",{mode:input.modes[input.currentIndex],port:usb.editText==="Automática"?"":usb.editText,
                            baud:Number(baud.currentText),threshold:threshold.value/100,exponent:exponent.value,login30:login.checked})
                    }
                }
            }
            Hint {text:"Controle de Som · baseado em NativMix 1.1.4 de Christian Möllmann · GPLv3+"}
        }
    }
}
