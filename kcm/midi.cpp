// SPDX-License-Identifier: GPL-3.0-or-later
// Controle de Som. Native port of the local NativMix 1.1.4 MIDI/USB integration.
// Original NativMix by Christian Möllmann. ALSA sequencer and nonblocking TTY I/O.
#include "midi.h"
#include <QtCore>
#include <QDBusConnection>
#include <alsa/asoundlib.h>
#include <termios.h>
#include <fcntl.h>
#include <unistd.h>
#include <cmath>

namespace MidiPrivate {
using Obj = QJsonObject;
using Arr = QJsonArray;
using Val = QJsonValue;
QString idString() { return QUuid::createUuid().toString(QUuid::Id128); }
bool isLocal(const QString &key) { return key.startsWith("vol:") || key.startsWith("mute:") || key=="cross"; }
bool continuous(const QString &key) {
    return key.startsWith("vol:") || key=="cross" || key.startsWith("level:") ||
        key.startsWith("dev:volume:") || key=="bank:left" || key=="bank:right" ||
        (key.startsWith("wheel:") && !key.endsWith(":touch"));
}
int code(int ch, bool note, int n) { return (ch << 8) | (int(note)<<7) | n; }
int code(const Arr &a) {
    if (a.size()!=3 || a[0].toInt(-1)<0 || a[0].toInt()>15 || a[2].toInt(-1)<0 || a[2].toInt()>127 ||
        !(a[1]=="note" || a[1]=="cc")) return -1;
    return code(a[0].toInt(), a[1]=="note", a[2].toInt());
}
Arr address(int k) { return {k>>8, (k&128)?"note":"cc", k&127}; }
QString keyLabel(int k) {
    return QString("%1 %2 · canal %3").arg((k&128)?"Nota":"CC").arg(k&127).arg((k>>8)+1);
}
Obj defaultWheels(const QString &name) {
    const bool starlight=name.contains("Starlight",Qt::CaseInsensitive);
    Obj keys;
    if (starlight) for (int side=0;side<2;++side) {
        QString base=QString("wheel:%1:").arg(side);
        keys[base+"touch"]=Arr{side+1,"note",8};
        keys[base+"top"]=Arr{side+1,"cc",10};
        keys[base+"edge"]=Arr{side+1,"cc",9};
    }
    return {{"enabled",starlight},{"sensitivity",1.},{"acceleration",.45},{"bend",12.},{"encoding",0},
            {"debounce",16},{"invert",false},{"scratch",true},{"pitch",true},{"noise",0},{"keys",keys}};
}
void merge(Obj &a, const Obj &b) {
    for (auto it=b.begin();it!=b.end();++it) a[it.key()]=it.value();
}
Obj localKeys(const Obj &profile) {
    Obj out;
    for (const auto item:profile["channels"].toArray()) {
        const Obj c=item.toObject();
        const QString index=QString::number(c["index"].toInt());
        for (bool mute:{false,true}) {
            const QString prefix=mute?"midi_mute_":"midi_";
            if (c[prefix+"cc"].isDouble())
                out[(mute?"mute:":"vol:")+index]=Arr{c[prefix+"channel"].toInt(),c[prefix+"kind"].toString("cc"),c[prefix+"cc"]};
        }
    }
    if (profile["crossfader_midi_cc"].isDouble())
        out["cross"]=Arr{profile["crossfader_midi_channel"].toInt(),"cc",profile["crossfader_midi_cc"]};
    return out;
}
QStringList serialDevices() {
    QStringList result;
    for (const QString &name:QDir("/dev").entryList({"ttyUSB*","ttyACM*"},QDir::System|QDir::Files,QDir::Name))
        result.append("/dev/"+name);
    return result;
}
const QMap<int,speed_t> speeds={{9600,B9600},{19200,B19200},{38400,B38400},{57600,B57600},
                                 {115200,B115200},{230400,B230400}};
struct Pot {
    QList<int> samples;
    double last=-1;
    bool eq=false, inverted=false, hold=false;
    bool update(int raw,double threshold,double exponent) {
        if (!eq) {
            samples.append(raw);
            if (samples.size()>5) samples.removeFirst();
            raw=std::accumulate(samples.cbegin(),samples.cend(),0)/samples.size();
        }
        double v=qBound(0,raw,1023)/1023.;
        if (inverted) v=1.-v;
        if (eq) {
            if (std::abs(v-.5)<=.005) v=.5;
            if (last==v || (v!=0 && v!=.5 && v!=1 && std::abs(v-last)<qMax(threshold,.002))) return false;
        } else {
            v=std::pow(v,exponent);
            v=v>.99?1:(v<.005?0:v);
            if (std::abs(v-last)<threshold) return false;
        }
        const bool send=last>=0 || (!hold && !eq);
        last=v;
        if (send) hold=false;
        return send;
    }
};
struct Endpoint {
    QString name;
    int client=-1, port=-1;
    bool output=false;
    int addr() const { return (client<<8)|port; }
};
struct Port {
    Endpoint hw;
    int bank=0;
    qint64 switched=-1000;
    QHash<int,int> leds,feedback,takeover;
    QHash<int,qint64> muteSuppress;
    QHash<int,QPair<int,qint64>> echo;
};
}

using namespace MidiPrivate;

struct Midi::Engine {
    Midi *m;
    Obj config,opts,profile,player;
    QString editing="main",learning,ignorePort,serialPath;
    QElapsedTimer time;
    qint64 blockedUntil=0;
    int ignore=-1;
    QHash<QString,qint64> userCommands;
    QMap<QString,Port> connected;
    QHash<QString,int> banks;
    QMap<QString,Endpoint> choices;
    QHash<int,QPair<double,bool>> feedbackData;
    QHash<int,qint64> lastSent;
    QMap<int,double> pending;
    QTimer learnTimer, pulseTimer, blink, scan, reconnect;
    snd_seq_t *seq=nullptr;
    int local=-1, tty=-1;
    QSocketNotifier *midiNotifier=nullptr, *serialNotifier=nullptr;
    QByteArray received;
    QStringList serialNames;
    QVector<Pot> pots;
    int stable=0, candidate=-1;
    QString output;
    bool started=false, sleeping=false;
    explicit Engine(Midi *owner):m(owner) {
        time.start();
        for (auto *t:{&learnTimer,&pulseTimer,&blink,&scan}) t->setSingleShot(true);
        QObject::connect(&learnTimer,&QTimer::timeout,m,[this]{cancel(); Q_EMIT m->changed();});
        QObject::connect(&pulseTimer,&QTimer::timeout,m,[this]{flush();});
        QObject::connect(&blink,&QTimer::timeout,m,[this]{updateLeds();});
        QObject::connect(&scan,&QTimer::timeout,m,[this]{rescan();});
        QObject::connect(&reconnect,&QTimer::timeout,m,[this]{rescan();});
    }
    Obj hardware() const {return config["hardware"].toObject();}
    Obj settings() const {return config["settings"].toObject();}
    QString mode() const {return hardware()["input_mode"].toString("midi_only");}
    QString pid() const {return profile["id"].toString(config["active_profile"].toString());}
    Obj controllers() const {return opts["controllers"].toObject();}
    Obj controller(const QString &uid) const {return controllers()[uid].toObject();}
    void setController(const QString &uid,const Obj &port) {
        Obj all=controllers(); all[uid]=port; opts["controllers"]=all;
    }
    Obj globals(const QString &uid) const {
        auto bindings = (uid=="main"?opts:controller(uid))["bindings"].toObject();
        bindings.remove("mode:0");
        bindings.remove("mode:1");
        return bindings;
    }
    void setGlobals(const QString &uid,const Obj &g) {
        if (uid=="main") opts["bindings"]=g;
        else {Obj c=controller(uid); c["bindings"]=g; setController(uid,c);}
    }
    Obj bank(const QString &uid) const {
        return controller(uid)["banks"].toObject().value(pid()).toObject({{"enabled",false},{"targets",Arr{Val(),Val(),Val(),Val()}}});
    }
    void setBank(const Obj &b) {
        Obj c=controller(editing), all=c["banks"].toObject();
        all[pid()]=b; c["banks"]=all; setController(editing,c);
    }
    Obj mixKeys(const QString &uid) const {
        return uid=="main"?localKeys(profile):controller(uid)["mixes"].toObject()[pid()].toObject();
    }
    Obj keys(const QString &uid) const {
        Obj all=controller(uid)["wheels"].toObject()["keys"].toObject();
        merge(all,mixKeys(uid)); merge(all,globals(uid)); return all;
    }
    bool detented(int i) const {
        return profile["channels"].toArray().at(i).toObject()["knob_type"]=="detented";
    }
    void normalize();
    QString conflict(const QString &act,int k) const;
    void assign(const QString &act, int k);
    QString prepare(const Arr &positions);
    QString request(const QString &op,const Obj &a);
    void cancel() {learning.clear(); learnTimer.stop();}
    void rescan();
    void openMidi();
    void disconnect(const QString &uid);
    void closeMidi();
    void readMidi();
    void midiEvent(const QString &uid,int k,int value);
    void flush();
    void send(Port &p,int k,int value);
    void sendFeedback(const QString &uid,int id,double value,bool muted);
    void updateLeds();
    void openSerial();
    void closeSerial();
    void readSerial();
    void processFrame(const QByteArray &line);
    void resetPots(bool profileChanged);
    void save() {
        normalize();
        Q_EMIT m->edited(config,opts,profile);
        Q_EMIT m->changed();
    }
};

void Midi::Engine::normalize() {
    Obj all=controllers();
    if (!all.contains("main")) all["main"]=Obj();
    for (const auto &uid:all.keys()) {
        Obj c=all[uid].toObject();
        if (uid=="main") {
            c["device"]=hardware()["midi_device"].toString(c["device"].toString());
            c["feedback"]=settings()["midi_fader_feedback"].toBool(c["feedback"].toBool());
        }
        const QString dev=c["device"].toString();
        if (c["alias"].toString().isEmpty()) c["alias"]=dev.isEmpty()?QString("Principal"):dev.section(':',0,0);
        if (!c.contains("enabled")) c["enabled"]=true;
        if (!c.contains("lights")) c["lights"]=opts["youtube"].toObject()["lights"].toBool(true);
        if (!c.contains("wheels")) c["wheels"]=defaultWheels(dev);
        all[uid]=c;
    }
    opts["controllers"]=all;
    editing=opts["editing"].toString("main");
    if (!all.contains(editing)) editing="main";
    opts["editing"]=editing;
}

QString Midi::Engine::conflict(const QString &act,int k) const {
    if (k<0) return "Endereço MIDI inválido.";
    if (continuous(act) && (k&128)) return "Gire ou mova o controle.";
    if (act.endsWith(":touch") && !(k&128)) return "Toque a superfície que envia uma nota MIDI.";
    const Obj here=keys(editing);
    auto inUse=[&](const Obj &map) {
        for (auto it=map.constBegin();it!=map.constEnd();++it)
            if (it.key()!=act && code(it.value().toArray())==k) return it.key();
        return QString();
    };
    QString used=inUse(here);
    if (!used.isEmpty()) return "Endereço já associado a "+used+".";
    if (isLocal(act)) return {};
    const QString root=qEnvironmentVariable("SOM31_CONFIG",QDir::homePath()+"/.config/som31");
    const QDir dir(root+"/mixer/profiles");
    for (const QString &f:dir.entryList({"profile-*.json"},QDir::Files)) {
        QFile file(dir.filePath(f));
        if (!file.open(QIODevice::ReadOnly)) continue;
        const Obj other=QJsonDocument::fromJson(file.readAll()).object();
        const QString id=other["id"].toString();
        if (id==pid()) continue;
        const Obj map=editing=="main"?localKeys(other):controller(editing)["mixes"].toObject()[id].toObject();
        if (!inUse(map).isEmpty()) return QString("Endereço usado na mixagem “%1”.").arg(other["name"].toString());
    }
    return {};
}

void Midi::Engine::assign(const QString &act,int k) {
    const bool bound=k>=0;
    const Val channel=bound?(k>>8):0;
    const Val num=bound?Val(k&127):Val();
    if (isLocal(act) && editing=="main") {
        if (act=="cross") {
            profile["crossfader_midi_cc"]=num; profile["crossfader_midi_channel"]=channel;
            return;
        }
        Arr channels=profile["channels"].toArray();
        const int i=act.section(':',1).toInt();
        if (i<0 || i>=channels.size()) return;
        Obj c=channels.at(i).toObject();
        const bool mute=act.startsWith("mute:");
        const QString pre=mute?"midi_mute_":"midi_";
        c[pre+"cc"]=num; c[pre+"channel"]=channel;
        if (mute) c[pre+"kind"]=bound && (k&128)?"note":"cc";
        else c["midi_bindings"]=Arr{Obj{{"cc",num},{"midi_channel",channel}}};
        channels[i]=c; profile["channels"]=channels;
        return;
    }
    Obj p=controller(editing);
    const auto change=[&](Obj o) {
        if (bound) o[act]=address(k); else o.remove(act);
        return o;
    };
    if (isLocal(act)) {
        Obj mixes=p["mixes"].toObject();
        mixes[pid()]=change(mixes[pid()].toObject()); p["mixes"]=mixes;
    } else if (act.startsWith("wheel:")) {
        Obj w=p["wheels"].toObject(); w["keys"]=change(w["keys"].toObject()); p["wheels"]=w;
    } else {
        setGlobals(editing,change(globals(editing))); return;
    }
    setController(editing,p);
}

QString Midi::Engine::prepare(const Arr &positions) {
    if (mode()=="usb") return "Ative a entrada MIDI.";
    const int desired[]={code(1,false,2),code(2,false,2),code(1,false,1),code(2,false,1)};
    const QString labels[]={"Graves","Graves · Sub","Médios","Agudos"};
    Arr channels=profile["channels"].toArray(), order=profile["channel_order"].toArray(), targets;
    if (order.isEmpty()) for (int i=0;i<channels.size();++i) order.append(i);
    int count[32]={};
    Arr mainOutputs, subOutputs;
    if (positions.isEmpty()) {
        mainOutputs={0,1,2};
        subOutputs={3};
    } else {
        if (positions.size()>32) return "Mapa de canais inválido.";
        for (int i=0; i<positions.size(); ++i)
            (positions[i]=="LFE" ? subOutputs : mainOutputs).append(i);
    }
    Obj current=mixKeys(editing);
    for (const auto item:channels) {
        Obj c=item.toObject(),b=c["eq_binding"].toObject();
        if (c["knob_type"]!="detented" || b["scope"]!="tone" || (mode()=="midi_only" && !c["is_midi"].toBool())) continue;
        for (const auto v:b["outputs"].toArray()) if (v.toInt(-1)>=0 && v.toInt()<32) count[v.toInt()]++;
    }
    for (int n=0;n<4;++n) {
        QString owner;
        for (auto it=current.constBegin();it!=current.constEnd();++it)
            if (code(it.value().toArray())==desired[n]) owner=it.key();
        if (!owner.isEmpty()) {
            const int i=owner.section(':',1).toInt();
            if (!owner.startsWith("vol:") || !detented(i)) return "Um dos controles já está em uso. Libere o vínculo antes de continuar.";
            targets.append(i); continue;
        }
        const QString error=conflict("vol:new",desired[n]);
        if (!error.isEmpty()) return error;
        const Arr outputs=n==1 ? subOutputs : mainOutputs;
        for (const auto v:outputs) if (++count[v.toInt()]>6) return "Cada caixa aceita até seis knobs de faixa.";
        const int index=channels.size();
        const Obj eq{{"scope","tone"},{"category",qMax(0,n-1)},{"adaptive",true},{"auto",true},
                     {"freq",n==3?6000:(n==2?1000:85)},{"q",.7},{"outputs",outputs},{"profiles",Obj()}};
        Obj c{{"index",index},{"label",labels[n]},{"is_midi",true},{"knob_type","detented"},
              {"mode","app"},{"app_names",Arr()},{"inverted",false},{"volume",.3},{"eq_binding",eq},
              {"cross_side","none"},{"midi_mute_cc",Val()},{"midi_cc",Val()},{"hardware_id",Val()}};
        channels.append(c); order.append(index); targets.append(index);
    }
    profile["channels"]=channels; profile["channel_order"]=order; config["channel_order"]=order;
    Obj hw=hardware(); hw["midi_channel_count"]=int(channels.size())-profile["channel_count"].toInt(hw["num_channels"].toInt()); config["hardware"]=hw;
    for (int n=0;n<4;++n) assign("vol:"+QString::number(targets[n].toInt()),desired[n]);
    Obj b=bank(editing); b["targets"]=targets; setBank(b);
    Q_EMIT m->notice("Quatro posições prontas. Ajuste as faixas e os canais no Mixer.");
    return {};
}

QString Midi::Engine::request(const QString &op,const Obj &a) {
    QString act=a["action"].toString(), uid=a["uid"].toString(editing);
    Obj c=controller(editing), hw=hardware(), st=settings();
    auto allowedAction=[&] {
        static const QRegularExpression valid("^(cross|vol:[0-9]+|mute:[0-9]+|(?:bank|wheel|dev|level|silent|out|mix|yt|cmd):.+)$");
        if (!valid.match(act).hasMatch()) return false;
        if (isLocal(act) && act!="cross") {
            bool ok=false;
            int n=act.section(':',1).toInt(&ok);
            if (!ok || n<0 || n>=profile["channels"].toArray().size() || (act.startsWith("mute:") && detented(n))) return false;
        }
        return true;
    };
    cancel();
    if (op=="learn" || op=="forget") {
        if (!allowedAction()) return "Ação de vínculo inválida.";
        if (op=="learn") {
            if (mode()=="usb" || !c["enabled"].toBool(true)) return "Ative a entrada MIDI da controladora.";
            learning=act; learnTimer.start(15000); pending.clear();
            for (const auto &id:controllers().keys()) Q_EMIT m->wheel(id,"release",0);
            Q_EMIT m->notice(continuous(act)?"Mova o controle MIDI…":"Pressione o botão MIDI…");
            Q_EMIT m->changed(); return {};
        }
        assign(act,-1);
    } else if (op=="cancel") {
        Q_EMIT m->changed(); return {};
    } else if (op=="select") {
        if (!controllers().contains(uid)) return "Controladora desconhecida.";
        opts["editing"]=uid;
    } else if (op=="add" || op=="update") {
        const QString dev=a["device"].toString(c["device"].toString()).trimmed();
        if (dev.isEmpty() && op=="add") return "Selecione uma porta.";
        if (op=="add") {uid=idString(); c={};} else uid=editing;
        for (const auto &other:controllers().keys())
            if (!dev.isEmpty() && uid!=other && controller(other)["device"]==dev) return "Porta já selecionada em outra controladora.";
        if (c["device"]!=dev) c["wheels"]=defaultWheels(dev);
        QString alias=a["alias"].toString(c["alias"].toString()).trimmed().left(60);
        if (alias.isEmpty()) alias=dev.isEmpty()?"Principal":dev.section(':',0,0);
        c["alias"]=alias; c["device"]=dev;
        c["feedback"]=a["feedback"].toBool(c["feedback"].toBool());
        c["enabled"]=a["enabled"].toBool(c["enabled"].toBool(true));
        if (uid=="main") {
            hw["midi_device"]=dev; st["midi_fader_feedback"]=c["feedback"];
            config["hardware"]=hw; config["settings"]=st;
        }
        setController(uid,c); opts["editing"]=uid;
    } else if (op=="remove") {
        if (uid=="main") return "A controladora principal não pode ser removida.";
        Obj all=controllers(); all.remove(uid); opts["controllers"]=all; opts["editing"]="main"; banks.remove(uid);
    } else if (op=="reconnect") {
        disconnect(uid); closeSerial(); rescan(); Q_EMIT m->changed(); return {};
    } else if (op=="settings") {
        const QString input=a["mode"].toString(mode());
        if (input!="midi_only" && input!="usb" && input!="hybrid") return "Modo inválido.";
        const QString port=a["port"].toString(hw["port"].toString()).trimmed();
        if (!port.isEmpty() && (!port.startsWith("/dev/") || port.contains("/../"))) return "Informe um dispositivo em /dev/.";
        int rate=a["baud"].toInt(hw["baud_rate"].toInt(9600));
        if (!speeds.contains(rate)) return "Velocidade inválida.";
        if (hw["port"].toString()!=port || hw["baud_rate"].toInt()!=rate || input=="midi_only") closeSerial();
        hw["port"]=port.isEmpty()?Val():Val(port); hw["auto_search_device"]=port.isEmpty();
        hw["input_mode"]=input; hw["baud_rate"]=rate;
        st["threshold"]=qBound(.001,a["threshold"].toDouble(st["threshold"].toDouble(.01)),.1);
        st["volume_exponent"]=qBound(1.,a["exponent"].toDouble(st["volume_exponent"].toDouble(2)),3.);
        config["hardware"]=hw; config["settings"]=st;
        opts["login30"]=a["login30"].toBool(opts["login30"].toBool());
    } else if (op=="command") {
        Obj commands=opts["commands"].toObject();
        const QString name=a["name"].toString().trimmed(), line=a["command"].toString().trimmed();
        if (line.isEmpty() || name.isEmpty() || (!act.isEmpty() && !commands.contains(act))) return "Confira o nome e o comando.";
        if (act.isEmpty()) act="cmd:"+idString();
        commands[act]=Obj{{"name",name},{"command",line}}; opts["commands"]=commands;
    } else if (op=="delete") {
        Obj commands=opts["commands"].toObject();
        if (!commands.contains(act)) return "Comando não encontrado.";
        commands.remove(act); opts["commands"]=commands;
        for (const auto &id:controllers().keys()) {
            Obj g=globals(id); g.remove(act); setGlobals(id,g);
        }
    } else if (op=="bank") {
        Obj b=bank(editing);
        if (a.contains("enabled")) b["enabled"]=a["enabled"].toBool();
        if (a.contains("slot")) {
            const int n=a["slot"].toInt(-1),i=a["id"].toInt(-1);
            if (n<0 || n>3 || (i>=0 && !detented(i))) return "Destino inválido.";
            Arr targets=b["targets"].toArray();
            while (targets.size()<4) targets.append(Val());
            targets[n]=i<0?Val():Val(i); b["targets"]=targets;
        }
        setBank(b);
    } else if (op=="prepare") {
        const auto error=prepare(a["positions"].toArray());
        if (!error.isEmpty()) return error;
    } else if (op=="wheelDefaults") {
        const auto defaults=defaultWheels(c["device"].toString());
        for (const auto &key:defaults["keys"].toObject().keys()) {
            const QString reason=conflict(key,code(defaults["keys"].toObject()[key].toArray()));
            if (!reason.isEmpty() && !reason.contains("wheel:")) return reason;
        }
        c["wheels"]=defaults; setController(editing,c);
    } else if (op=="youtubeDefaults") {
        Obj g=globals(editing);
        for (const auto &k:g.keys()) if (k.startsWith("yt:") && !k.startsWith("yt:playlist:")) g.remove(k);
        setGlobals(editing,g);
        const QMap<QString,int> preset={{"toggle",code(1,true,7)},{"previous",code(1,true,6)},{"next",code(1,true,5)},
            {"back",code(6,true,0)},{"forward",code(6,true,1)},{"shuffle",code(6,true,2)},{"repeat",code(6,true,3)}};
        QStringList skipped;
        for (auto it=preset.cbegin();it!=preset.cend();++it) {
            const QString key="yt:"+it.key();
            if (!conflict(key,it.value()).isEmpty()) skipped.append(keyLabel(it.value()));
            else assign(key,it.value());
        }
        Q_EMIT m->notice(skipped.isEmpty()?"Padrão da Starlight restaurado.":"Controles em uso · "+skipped.join(", "));
    } else return "Comando MIDI desconhecido.";
    pending.clear(); lastSent.clear();
    save(); rescan();
    return {};
}

void Midi::Engine::openMidi() {
    if (seq || !QFileInfo::exists("/dev/snd/seq")) return;
    if (snd_seq_open(&seq,"default",SND_SEQ_OPEN_DUPLEX,SND_SEQ_NONBLOCK)<0) {seq=nullptr; return;}
    snd_seq_set_client_name(seq,"Controle de Som 3.1");
    local=snd_seq_create_simple_port(seq,"Controladoras",SND_SEQ_PORT_CAP_WRITE|SND_SEQ_PORT_CAP_READ|
        SND_SEQ_PORT_CAP_NO_EXPORT,SND_SEQ_PORT_TYPE_APPLICATION);
    pollfd pfd{};
    if (local<0 || snd_seq_poll_descriptors(seq,&pfd,1,POLLIN)!=1) {closeMidi();return;}
    snd_seq_connect_from(seq,local,SND_SEQ_CLIENT_SYSTEM,SND_SEQ_PORT_SYSTEM_ANNOUNCE);
    midiNotifier=new QSocketNotifier(pfd.fd,QSocketNotifier::Read,m);
    QObject::connect(midiNotifier,&QSocketNotifier::activated,m,[this]{readMidi();});
}

void Midi::Engine::disconnect(const QString &id) {
    if (!connected.contains(id)) return;
    auto &p=connected[id];
    for (const int k:p.leds.keys()) if (p.leds.value(k)) send(p,k,0);
    if (seq) {
        snd_seq_disconnect_from(seq,local,p.hw.client,p.hw.port);
        if (p.hw.output) snd_seq_disconnect_to(seq,local,p.hw.client,p.hw.port);
    }
    connected.remove(id);
    Q_EMIT m->wheel(id,"release",0);
}
void Midi::Engine::closeMidi() {
    for (const auto &id:connected.keys()) disconnect(id);
    if (midiNotifier) {midiNotifier->setEnabled(false);midiNotifier->deleteLater();midiNotifier=nullptr;}
    if (seq) snd_seq_close(seq);
    seq=nullptr; local=-1; pending.clear(); blink.stop();
}
void Midi::Engine::rescan() {
    if (!started || sleeping || qEnvironmentVariableIsSet("SOM31_TEST")) return;
    const Obj old=m->state();
    openMidi();
    choices.clear();
    if (seq) {
        snd_seq_client_info_t *ci;
        snd_seq_port_info_t *pi;
        snd_seq_client_info_alloca(&ci);
        snd_seq_port_info_alloca(&pi);
        snd_seq_client_info_set_client(ci,-1);
        QList<Endpoint> found;
        QHash<QString,int> counts;
        while (snd_seq_query_next_client(seq,ci)>=0) {
            const int cl=snd_seq_client_info_get_client(ci);
            if (cl==SND_SEQ_CLIENT_SYSTEM || cl==snd_seq_client_id(seq)) continue;
            snd_seq_port_info_set_client(pi,cl); snd_seq_port_info_set_port(pi,-1);
            while (snd_seq_query_next_port(seq,pi)>=0) {
                const unsigned caps=snd_seq_port_info_get_capability(pi);
                constexpr unsigned in=SND_SEQ_PORT_CAP_READ|SND_SEQ_PORT_CAP_SUBS_READ;
                constexpr unsigned out=SND_SEQ_PORT_CAP_WRITE|SND_SEQ_PORT_CAP_SUBS_WRITE;
                if ((caps&in)!=in || (caps&SND_SEQ_PORT_CAP_NO_EXPORT)) continue;
                const QString name=QString::fromUtf8(snd_seq_client_info_get_name(ci))+":"+QString::fromUtf8(snd_seq_port_info_get_name(pi));
                found.append(Endpoint{name,cl,snd_seq_port_info_get_port(pi),(caps&out)==out});
                counts[name]++;
            }
        }
        for (auto ep:found) {
            if (counts[ep.name]>1) ep.name+=QString(" %1:%2").arg(ep.client).arg(ep.port);
            choices.insert(ep.name,ep);
        }
        auto active=[&](const QString &id) {
            const Obj c=controller(id);
            return c["enabled"].toBool(true) && mode()!="usb" && choices.contains(c["device"].toString());
        };
        for (const auto &id:connected.keys()) {
            const QString dev=controller(id)["device"].toString();
            if (!active(id) || dev!=connected[id].hw.name || choices.value(dev).addr()!=connected[id].hw.addr()) disconnect(id);
        }
        for (const auto &id:controllers().keys()) {
            if (connected.contains(id) || !active(id)) continue;
            Port p;
            p.hw=choices.value(controller(id)["device"].toString());
            if (snd_seq_connect_from(seq,local,p.hw.client,p.hw.port)<0) continue;
            if (p.hw.output && snd_seq_connect_to(seq,local,p.hw.client,p.hw.port)<0) p.hw.output=false;
            connected.insert(id,p);
            QTimer::singleShot(150,m,[this,id] {
                if (!connected.contains(id)) return;
                for (auto it=feedbackData.cbegin();it!=feedbackData.cend();++it)
                    sendFeedback(id,it.key(),it.value().first,it.value().second);
                updateLeds();
            });
        }
    }
    serialNames=serialDevices();
    if (mode()=="midi_only") closeSerial(); else openSerial();
    if (!seq || (mode()!="midi_only" && tty<0)) {
        if (!reconnect.isActive()) reconnect.start(2000);
    } else reconnect.stop();
    if (old!=m->state()) Q_EMIT m->changed();
}
void Midi::Engine::readMidi() {
    // A bounded batch lets timers and D-Bus run even during a scratch gesture.
    snd_seq_event_t *ev=nullptr;
    for (int i=0;i<128 && seq;++i) {
        int result=snd_seq_event_input(seq,&ev);
        if (result==-EAGAIN || result==-ENOSPC) return;
        if (result<0 || !ev) {closeMidi();scan.start(600);Q_EMIT m->changed();return;}
        if (ev->source.client==SND_SEQ_CLIENT_SYSTEM) {
            if (ev->type==SND_SEQ_EVENT_PORT_EXIT || ev->type==SND_SEQ_EVENT_PORT_START ||
                ev->type==SND_SEQ_EVENT_PORT_CHANGE || ev->type==SND_SEQ_EVENT_CLIENT_EXIT) scan.start(80);
            continue;
        }
        const bool note=(ev->type==SND_SEQ_EVENT_NOTEON || ev->type==SND_SEQ_EVENT_NOTEOFF);
        if (!note && ev->type!=SND_SEQ_EVENT_CONTROLLER) continue;
        const int ch=note?ev->data.note.channel:ev->data.control.channel;
        const int n=note?int(ev->data.note.note):int(ev->data.control.param);
        const int val=note?(ev->type==SND_SEQ_EVENT_NOTEON?int(ev->data.note.velocity):0):ev->data.control.value;
        if (ch>15 || n<0 || n>127 || val<0 || val>127) continue;
        for (const auto &id:connected.keys()) {
            const Endpoint h=connected.value(id).hw;
            if (h.client==ev->source.client && h.port==ev->source.port) {
                midiEvent(id,code(ch,note,n),val); break;
            }
        }
    }
    if (seq && snd_seq_event_input_pending(seq,0)>0) QTimer::singleShot(0,m,[this]{readMidi();});
}
void Midi::Engine::flush() {
    const auto now=time.elapsed();
    int wait=20;
    for (const int i:pending.keys()) {
        int left=20-int(now-lastSent.value(i,-100));
        if (left>0) {wait=qMin(wait,left);continue;}
        lastSent[i]=now;
        const double value=pending.take(i);
        Q_EMIT m->level(i,value);
    }
    if (!pending.isEmpty()) pulseTimer.start(wait);
}

void Midi::Engine::midiEvent(const QString &uid,int k,int value) {
    const qint64 now=time.elapsed();
    auto &p=connected[uid];
    if (p.echo.contains(k)) {
        auto echo=p.echo.take(k);
        if (echo.first==value && echo.second>now) return;
    }
    const bool note=k&128, press=note?value>0:value==127;
    if (k==ignore && uid==ignorePort && now<blockedUntil) return;
    if (!learning.isEmpty()) {
        if (uid!=editing || (learning.endsWith(":touch") && !note) ||
            (continuous(learning)?note:!press)) return;
        const QString act=learning;
        cancel(); blockedUntil=now+250; ignore=k; ignorePort=uid;
        const QString reason=conflict(act,k);
        if (reason.isEmpty()) {assign(act,k);save();} else Q_EMIT m->changed();
        Q_EMIT m->notice(reason.isEmpty()?"Controle associado · "+keyLabel(k):reason);
        return;
    }
    const Obj c=controller(uid), b=bank(uid);
    if (!c["enabled"].toBool(true) || mode()=="usb") return;
    const Obj all=keys(uid);
    QString act;
    for (auto it=all.constBegin();it!=all.constEnd();++it) {
        if (code(it.value().toArray())!=k) continue;
        act=it.key();
        if (!act.startsWith("wheel:")) break;
    }
    if (act.isEmpty()) return;
    if (act.startsWith("wheel:")) {
        if (c["wheels"].toObject()["enabled"].toBool()) Q_EMIT m->wheel(uid,act,value);
        return;
    }
    if (act=="bank:toggle") {
        if (press && b["enabled"].toBool() && now-p.switched>=200) {
            p.switched=now; banks[uid]=1-banks.value(uid);
            updateLeds();
            Q_EMIT m->notice("Detented · "+QString(banks[uid]?"Filter":"Bass"));
            Q_EMIT m->changed();
        }
        return;
    }
    if (b["enabled"].toBool()) {
        int side=act=="bank:left"?0:act=="bank:right"?1:-1;
        const Arr targets=b["targets"].toArray();
        if (side<0 && act.startsWith("vol:") && all.contains("bank:toggle") &&
            c["device"].toString().contains("Starlight",Qt::CaseInsensitive) &&
            ((k&127)==1 || (k&127)==2) && ((k>>8)==1 || (k>>8)==2) &&
            targets.contains(act.section(':',1).toInt())) {
            int n=(k>>8)-1;
            if (!all.contains(n?"bank:right":"bank:left")) side=n;
        }
        if (side>=0) {
            const int target=targets.at(2*banks.value(uid)+side).toInt(-1);
            if (target>=0 && detented(target)) act="vol:"+QString::number(target);
        }
    }
    if (act.startsWith("bank:")) return;
    if (act.startsWith("vol:") || act.startsWith("mute:")) {
        const int i=act.section(':',1).toInt();
        const Obj ch=profile["channels"].toArray().at(i).toObject();
        if (ch.isEmpty() || (!ch["is_midi"].toBool() && mode()=="midi_only")) return;
        if (act.startsWith("mute:")) {
            if (press && now>=p.muteSuppress.value(k) && !detented(i)) Q_EMIT m->mute(i);
        } else if (!note) {
            if (p.takeover.contains(k) && std::abs(value-p.takeover.value(k))<=6) return;
            // This port already has the physical value. Sending it back would
            // re-arm takeover and turn each smooth sweep into 7-step jumps.
            p.takeover.remove(k);
            p.feedback[k]=value;
            pending.insert(i,value/127.); flush();
        }
        return;
    }
    if (!press && !continuous(act)) return;
    if (act.startsWith("cmd:")) {
        if (now-userCommands.value(act,-1000)<500) return;
        const QString line=opts["commands"].toObject()[act].toObject()["command"].toString();
        if (line.isEmpty()) return;
        userCommands[act]=now;
        if (!qEnvironmentVariableIsSet("SOM31_TEST") && !QProcess::startDetached("/bin/sh",{"-c",line})) Q_EMIT m->notice("Não foi possível iniciar o comando.");
        return;
    }
    if (act=="cross" && !profile["crossfader_enabled"].toBool()) return;
    Q_EMIT m->action(act,value);
}

void Midi::Engine::send(Port &p,int k,int value) {
    if (!seq || k<0 || !p.hw.output) return;
    snd_seq_event_t ev{};
    snd_seq_ev_set_source(&ev,local);
    snd_seq_ev_set_dest(&ev,p.hw.client,p.hw.port);
    snd_seq_ev_set_direct(&ev);
    if (k&128) {snd_seq_ev_set_noteon(&ev,k>>8,k&127,value);}
    else {snd_seq_ev_set_controller(&ev,k>>8,k&127,value);}
    if (snd_seq_event_output_direct(seq,&ev)<0 && !scan.isActive()) scan.start(500);
}
void Midi::Engine::sendFeedback(const QString &uid,int id,double value,bool muted) {
    if (!controller(uid)["feedback"].toBool() || detented(id) || !connected.contains(uid)) return;
    Port &p=connected[uid];
    if (!p.hw.output) return;
    const Obj map=mixKeys(uid);
    const int vol=code(map["vol:"+QString::number(id)].toArray()), mute=code(map["mute:"+QString::number(id)].toArray());
    const int pos=qRound(qBound(0.,value,1.)*127), button=muted?127:0;
    if (vol>=0 && !(vol&128) && p.feedback.value(vol,-1)!=pos) {
        p.feedback[vol]=pos; p.takeover[vol]=pos; send(p,vol,pos);
    }
    if (mute>=0 && !(mute&128) && p.feedback.value(mute,-1)!=button) {
        p.feedback[mute]=button; p.muteSuppress[mute]=time.elapsed()+150; send(p,mute,button);
        int cc=mute&127;
        if (cc>=5 && cc<=8) send(p,code(mute>>8,false,32+cc-5),muted?0:42);
    }
}

void Midi::Engine::updateLeds() {
    blink.stop();
    const double now=time.elapsed()/1000.;
    const Obj phases=player["phases"].toObject();
    int next=INT_MAX;
    for (const auto &id:connected.keys()) {
        auto &p=connected[id];
        if (!p.hw.output) continue;
        const Obj c=controller(id), leds=c["leds"].toObject(), bindings=globals(id);
        QHash<int,int> desired;
        if (c["lights"].toBool(true)) {
            Obj all=bindings; merge(all,leds);
            for (const auto &act:all.keys()) {
                const bool youtube=act.startsWith("yt:");
                if (youtube && !player["api"].toBool() && !player["basic"].toBool()) continue;
                if (!youtube && !leds.contains(act)) continue;
                const Obj spec=leds[act].toObject();
                int k=code(spec["key"].toArray());
                if (k<0) {
                    k=code(bindings[act].toArray());
                    if (k<0 || !(k&128)) continue;
                }
                const int last=act=="yt:repeat"?2:1;
                int phase=qBound(0,phases[act].toInt(last),last);
                if (act.startsWith("dev:select:sink:")) phase=QUrl::fromPercentEncoding(act.section(':',3,3).toUtf8())!=output;
                else if (act.startsWith("mix:")) phase=act!="mix:"+pid();
                else if (act=="bank:toggle") phase=!banks.value(id);
                else if (!youtube) continue;
                const Arr rule=spec["states"].toArray().at(phase).toArray();
                int mode=rule.at(0).toInt(act=="yt:pause"?phase==last:phase!=last);
                bool on=mode==1;
                if (mode==2) {
                    const double rate=2.*qBound(.2,rule.at(1).toDouble(2.),8.);
                    const double periods=now*rate;
                    on=(qint64(periods)%2)==0;
                    next=qMin(next,qMax(12,int((std::floor(periods)+1.-periods)*1000./rate)+1));
                }
                const int ch=k>>8;
                const int v=(ch==6 || ch==7) && c["device"].toString().contains("Starlight",Qt::CaseInsensitive)?126:127;
                desired[k]=qMax(desired.value(k),on?v:0);
            }
        }
        for (const int k:p.leds.keys()) if (!desired.contains(k) && p.leds.value(k)) send(p,k,0);
        for (const int k:desired.keys()) {
            const int v=desired[k];
            if (p.leds.value(k,-1)==v) continue;
            send(p,k,v);
            if (v) p.echo[k]={v,time.elapsed()+25};
        }
        p.leds=desired;
    }
    if (next!=INT_MAX) blink.start(next);
}

void Midi::Engine::openSerial() {
    if (tty>=0) return;
    const Obj hw=hardware();
    QString path=hw["port"].toString();
    if (hw["auto_search_device"].toBool(path.isEmpty()) && (path.isEmpty() || !QFileInfo::exists(path)))
        path=serialNames.value(0);
    if (path.isEmpty() || !path.startsWith("/dev/") || path.contains("/../")) return;
    int fd=::open(QFile::encodeName(path).constData(),O_RDWR|O_NOCTTY|O_NONBLOCK|O_CLOEXEC);
    if (fd<0) return;
    termios attr{};
    if (::tcgetattr(fd,&attr)!=0) {::close(fd); return;}
    ::cfmakeraw(&attr);
    attr.c_cflag|=CLOCAL|CREAD;
    attr.c_cflag&=~CRTSCTS;
    attr.c_cc[VMIN]=1;
    attr.c_cc[VTIME]=0;
    if (::cfsetspeed(&attr,speeds.value(hw["baud_rate"].toInt(),B9600))!=0 || ::tcsetattr(fd,TCSANOW,&attr)!=0) {
        ::close(fd); return;
    }
    ::tcflush(fd,TCIFLUSH);
    tty=fd; serialPath=path; received.clear(); stable=0;
    for (auto &pot:pots) {pot.last=-1; pot.samples.clear();}
    resetPots(false);
    serialNotifier=new QSocketNotifier(fd,QSocketNotifier::Read,m);
    QObject::connect(serialNotifier,&QSocketNotifier::activated,m,[this]{readSerial();});
}
void Midi::Engine::closeSerial() {
    if (serialNotifier) {serialNotifier->setEnabled(false);serialNotifier->deleteLater();serialNotifier=nullptr;}
    if (tty>=0) ::close(tty);
    tty=-1; serialPath.clear(); received.clear();
}
void Midi::Engine::readSerial() {
    if (tty<0) return;
    char data[4096];
    const auto n=::read(tty,data,sizeof data);
    if (n<0 && (errno==EINTR || errno==EAGAIN)) return;
    if (n<=0) {
        closeSerial(); reconnect.start(2000); Q_EMIT m->changed(); return;
    }
    received.append(data,n);
    int i;
    while ((i=received.indexOf('\n'))>=0) {
        const auto line=received.left(i).trimmed(); received.remove(0,i+1);
        processFrame(line);
    }
    if (received.size()>4096) received.clear();
}
void Midi::Engine::resetPots(bool profileChanged) {
    const int count=qBound(0,profile["channel_count"].toInt(hardware()["num_channels"].toInt(5)),256);
    const Arr channels=profile["channels"].toArray();
    pots.resize(count);
    for (int i=0;i<count;++i) {
        auto &pot=pots[i];
        bool eq=detented(i);
        bool inverted=channels.at(i).toObject()["inverted"].toBool(settings()["invert_map"].toArray().at(i).toBool());
        bool typeChanged=pot.eq!=eq;
        if (pot.inverted!=inverted || typeChanged || profileChanged) {
            pot=Pot();
            pot.inverted=inverted; pot.eq=eq;
            pot.hold=!eq && (typeChanged || (profileChanged && profile["restore_fader_positions"].toBool()));
        }
    }
}
void Midi::Engine::processFrame(const QByteArray &line) {
    auto fields=line.split('|');
    if (fields.isEmpty() || fields.size()>256) {stable=0; return;}
    QVector<int> frame;
    for (const auto &part:fields) {
        bool ok=false;
        int v=part.toInt(&ok);
        if (!ok) {stable=0; return;}
        frame.append(qBound(0,v,1023));
    }
    const int n=frame.size();
    if (n!=pots.size()) {
        if (candidate==n) ++stable;
        else {candidate=n;stable=1;}
        if (stable<3) return;
        pots.resize(n); Q_EMIT m->usbCount(n);
        if (n!=pots.size()) return;
    }
    stable=0;
    const double threshold=qBound(.001,settings()["threshold"].toDouble(.01),.1);
    const double exponent=qBound(1.,settings()["volume_exponent"].toDouble(2.),3.);
    for (int i=0;i<n && i<pots.size();++i) {
        auto &pot=pots[i];
        if (!pot.update(frame[i],threshold,exponent)) continue;
        if (profile["crossfader_usb_channel_index"].toInt(-1)==i && !pot.eq) {
            if (profile["crossfader_enabled"].toBool()) Q_EMIT m->action("cross",qRound(pot.last*127.));
        } else Q_EMIT m->level(i,pot.last);
    }
}

Midi::Midi(QObject *parent):QObject(parent),e(std::make_unique<Engine>(this)) {}
Midi::~Midi() {stop();}
void Midi::start() {
    if (e->started || qEnvironmentVariableIsSet("SOM31_TEST")) return;
    e->started=true;
    QDBusConnection::systemBus().connect("org.freedesktop.login1","/org/freedesktop/login1","org.freedesktop.login1.Manager",
                                        "PrepareForSleep",this,SLOT(prepareSleep(bool)));
    e->rescan();
}
void Midi::stop() {
    if (!e->started) return;
    e->started=false;
    QDBusConnection::systemBus().disconnect("org.freedesktop.login1","/org/freedesktop/login1","org.freedesktop.login1.Manager",
                                           "PrepareForSleep",this,SLOT(prepareSleep(bool)));
    e->cancel();e->reconnect.stop();e->scan.stop();e->pulseTimer.stop();
    e->closeSerial();e->closeMidi();
}
void Midi::prepareSleep(bool asleep) {
    e->sleeping=asleep;
    if (asleep) {
        e->cancel();e->closeSerial();e->closeMidi();
        Q_EMIT changed();
    } else e->scan.start(300);
}
void Midi::sync(Obj config,Obj opts,Obj profile) {
    const bool ledChanged=opts.value("controllers")!=e->opts.value("controllers") || opts.value("bindings")!=e->opts.value("bindings");
    const bool sameProfile=e->pid()==profile["id"].toString();
    e->config=config; e->opts=opts; e->profile=profile;
    e->normalize();
    if (sameProfile && e->mode()!="midi_only") e->resetPots(false);
    if (ledChanged && e->started) e->updateLeds();
}
void Midi::configure(Obj config,Obj opts,Obj profile) {
    const QString original=e->pid();
    const Obj prev=e->hardware();
    sync(config,opts,profile);
    bool switched=!original.isEmpty() && original!=e->pid();
    if (switched) {
        e->cancel();e->pending.clear();e->feedbackData.clear();
        for (auto &p:e->connected) {p.takeover.clear();p.feedback.clear();}
    }
    if (prev["port"]!=e->hardware()["port"] || prev["baud_rate"]!=e->hardware()["baud_rate"]) e->closeSerial();
    e->resetPots(switched);
    if (e->started) {e->rescan();e->updateLeds();}
}
Obj Midi::state() const {
    Arr ports;
    for (const auto &uid:e->controllers().keys()) {
        const Obj c=e->controller(uid);
        ports.append(Obj{{"uid",uid},{"online",e->connected.contains(uid)},{"alias",c["alias"]},
                         {"enabled",c["enabled"]},{"device",c["device"]},{"feedback",c["feedback"].toBool()}});
    }
    return {{"editing",e->editing},{"ports",ports},{"keys",e->keys(e->editing)},{"learning",e->learning},
            {"available",Arr::fromStringList(e->choices.keys())},{"connected",!e->connected.isEmpty()},
            {"serial",e->tty>=0},{"path",e->serialPath},{"serialPorts",Arr::fromStringList(e->serialNames)},
            {"bank",e->bank(e->editing)},{"currentBank",e->banks.value(e->editing)}};
}
QString Midi::command(QString op,Obj args) {return e->request(op,args);}
void Midi::takeover(int id,double /*value*/) {
    // Each potentiometer only emits its own changes. The session retains
    // the requested value until this physical control actually moves.
    if (id<0 || id>=e->pots.size() || e->pots[id].eq) return;
    auto &pot=e->pots[id];
    pot.samples.clear();
    pot.last=-1;
    pot.hold=true;
}
void Midi::feedback(int id,double volume,bool muted) {
    const auto value=qMakePair(volume,muted);
    if (e->feedbackData.contains(id) && e->feedbackData.value(id)==value) return;
    e->feedbackData[id]=value;
    for (const QString &uid:e->connected.keys()) e->sendFeedback(uid,id,volume,muted);
}
void Midi::setOutput(QString output) {
    if (e->output==output) return;
    e->output=output;
    e->updateLeds();
}
void Midi::lights(Obj youtubeState) {
    e->player=youtubeState;
    e->updateLeds();
}
