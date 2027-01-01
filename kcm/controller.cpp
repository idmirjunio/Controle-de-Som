// SPDX-License-Identifier: GPL-3.0-or-later
// Som31. The session controller owns the mixer and all user settings.
#include "audio.h"
#include "eq.h"
#include "midi.h"
#include "player.h"
#include <QCoreApplication>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCall>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QLocalServer>
#include <QLocalSocket>
#include <QLockFile>
#include <QProcess>
#include <QRegularExpression>
#include <QSaveFile>
#include <QStandardPaths>
#include <QTimer>
#include <QSocketNotifier>
#include <csignal>
#include <fcntl.h>
#include <cerrno>
static int wakeup[2];
static void stopRequest(int){int old=errno;const char c=1;ssize_t sent=::write(wakeup[1],&c,1);(void)sent;errno=old;}
#include <sys/stat.h>
#include <unistd.h>
using J=QJsonObject;
using A=QJsonArray;
using V=QJsonValue;
static QString run,base;
static const QStringList pages{"mixer","eq","midi","wheels","youtube"};
static QByteArray encode(J obj){return QJsonDocument(obj).toJson(QJsonDocument::Compact);}
static J read(QString name){
    QFile f(base+"/"+name+".json");
    if(!f.open(QIODevice::ReadOnly))return {};
    return QJsonDocument::fromJson(f.readAll()).object();
}
static bool writeJson(QString name,J data){
    QSaveFile f(base+"/"+name+".json");
    auto bytes=QJsonDocument(data).toJson();
    return f.open(QIODevice::WriteOnly)&&f.write(bytes)==bytes.size()&&f.commit();
}
static bool launch(QString tab){
    if(qEnvironmentVariableIsSet("SOM31_TEST"))return false;
    if(tab=="knobs")tab="mixer";
    return QProcess::startDetached("systemsettings",{"kcm_som31","--args",pages.contains(tab)?tab:"mixer"});
}
static QString label(const J &c,int hw){
    QString title=c["label"].toString();
    if(!title.isEmpty())return title;
    if(c["knob_type"]=="detented"){
        auto b=c["eq_binding"].toObject();
        if(b["scope"]=="tone")return QStringList{"Graves","Médios","Agudos"}.value(b["category"].toInt());
        return QString::number(b["hz"].toDouble())+" Hz";
    }
    if(c["mode"]=="master")return "Master";
    QStringList apps;
    for(auto a:c["app_names"].toArray())apps<< (a=="Other Apps"?QString("Outros aplicativos"):a.toString());
    if(!apps.isEmpty())return apps.join(" + ");
    int i=c["index"].toInt();
    if(c["mode"]=="hardware")return "Dispositivo";
    return i<hw?QString("USB %1").arg(i+1):QString("Canal %1").arg(i+1-hw);
}
static J blank(int i,bool midi){
    return {{"index",i},{"is_midi",midi},{"inverted",false},{"mode","app"},{"app_names",A{}},{"hardware_id",V()},
            {"volume",.30},{"midi_bindings",A{J{{"cc",V()},{"midi_channel",0}}}},{"midi_channel",0},{"midi_cc",V()},
            {"midi_mute_channel",0},{"midi_mute_cc",V()},{"cross_side","none"}};
}
struct Session:QObject {
    Audio audio;
    Equalizer eq;
    Midi midi;
    Player player;
    QLocalServer server;
    QSet<QLocalSocket*> clients;
    QTimer persist,notify;
    QMap<QString,J> profiles;
    J cfg,opts,profile,previous;
    QSet<int> muted;
    bool test=qEnvironmentVariableIsSet("SOM31_TEST"),dirty=false,controls=true,foreground=false;
    int page=0;
    QString pid()const{return profile["id"].toString();}
    int hw()const{return profile["channel_count"].toInt();}
    A channels()const{return profile["channels"].toArray();}
    J at(int i)const{return channels().at(i).toObject();}
    void put(int i,J c){auto a=channels();if(i>=0&&i<a.size()){a[i]=c;profile["channels"]=a;}}
    bool visible(int i)const{
        QString mode=cfg["hardware"]["input_mode"].toString();
        return i>=0&&i<channels().size()&&(i<hw()?mode!="midi_only":mode!="usb");
    }
    int masterChannel()const{
        const auto list=channels();
        for(int i=0;i<list.size();++i)
            if(list.at(i)["mode"]=="master" && list.at(i)["knob_type"]!="detented" && visible(i))return i;
        return -1;
    }
    int volumeTarget(int i,int master)const{
        const auto channel=at(i);
        if(master>=0 && channel["mode"]=="hardware" && channel["hardware_id"]==audio.defaultOutput())
            return master;
        return i;
    }
    A view()const{
        A list;
        const int master=masterChannel();
        double f=profile["crossfader_position"].toDouble(.5);
        bool cross=profile["crossfader_enabled"].toBool();
        for(auto v:profile["channel_order"].toArray()){
            int i=v.toInt(-1);if(!visible(i))continue;
            J c=at(i);
            QString side=c["cross_side"].toString();
            c["id"]=i;c["title"]=label(c,hw());c["muted"]=muted.contains(i);
            c["factor"]=!cross?1.:side=="a"?qMin(1.,2.*(1.-f)):side=="b"?qMin(1.,2.*f):1.;
            c["adopt"]=!(cross&&side!="none")&&!loginOverride.contains(i);
            c["usbCross"]=profile["crossfader_usb_channel_index"].toInt(-1)==i;
            if(i==master){
                c["mode"]="hardware";
                c["master"]=true;
                c["hardware_id"]=audio.defaultOutput();
            }else if(volumeTarget(i,master)!=i){
                // Only the master writes to the default output when both faders address it.
                c["volume"]=at(master)["volume"];
                c["muted"]=muted.contains(master);
                c["mirrorsMaster"]=true;
            }
            list.append(c);
        }
        return list;
    }
    QSet<int> loginOverride;
    void normalize(){
        A a=channels(),order;
        int n=0;
        for(int i=0;i<a.size();i++){
            auto c=a.at(i).toObject();c["index"]=i;
            if(c["mode"]=="hardware" && c["hardware_id"]=="sink:som31.caixas"){
                // Existing mixer bindings follow the system output after the virtual card is retired.
                c["hardware_id"]=V();
                c["label"]="";
                c["mode"]="master";
                c["cross_side"]="none";
            }
            if(c["app_names"].toArray()==A{"System Master"}){
                c["app_names"]=A{};
                c["mode"]="master";
                c["cross_side"]="none";
            }
            if(!c["is_midi"].toBool())n++;
            a[i]=c;
        }
        for(auto v:profile["channel_order"].toArray())if(v.toInt(-1)>=0&&v.toInt()<a.size()&&!order.contains(v))order.append(v);
        for(int i=0;i<a.size();i++)if(!order.contains(i))order.append(i);
        profile["channels"]=a;profile["channel_count"]=n;profile["channel_order"]=order;
        cfg["active_profile"]=pid();cfg["channel_order"]=order;
        auto h=cfg["hardware"].toObject();h["num_channels"]=n;h["midi_channel_count"]=int(a.size())-n;cfg["hardware"]=h;
        profiles[pid()]=profile;
    }
    void broadcast(J packet){
        auto line=encode(packet)+'\n';
        for(auto s:std::as_const(clients))if(s->bytesToWrite()<1024*1024)s->write(line);
    }
    void note(QString msg){
        if(msg.isEmpty())return;
        broadcast({{"notice",msg}});
    }
    void notifyPlayer(const QString &title){
        if(test)return;
        auto message=QDBusMessage::createMethodCall("org.freedesktop.Notifications",
            "/org/freedesktop/Notifications","org.freedesktop.Notifications","Notify");
        message << "Controle de Som" << uint(0) << "audio-card" << "YouTube Music"
                << title.toHtmlEscaped() << QStringList{} << QVariantMap{} << 2200;
        QDBusConnection::sessionBus().asyncCall(message);
    }
    void update(){if(!clients.isEmpty()&&!notify.isActive())notify.start(30);}
    void mark(){
        dirty=true;persist.start(300);update();
    }
    bool save(){
        persist.stop();
        if(!dirty)return true;
        profiles[pid()]=profile;
        bool ok=writeJson("profiles/"+pid(),profile)&&writeJson("config",cfg)&&writeJson("controle",opts);
        if(!ok)note("Falha ao salvar a mixagem. Verifique o espaço disponível.");
        dirty=!ok;return ok;
    }
    void feedback(){
        for(const V c:view())if(c["knob_type"]!="detented")
            midi.feedback(c["id"].toInt(),c["volume"].toDouble(),c["muted"].toBool());
    }
    void configure(bool device=false,bool reset=false){
        normalize();
        if(reset)midi.configure(cfg,opts,profile);else midi.sync(cfg,opts,profile);
        player.configure(opts);
        auto list=view();eq.setBindings(list);
        if(controls)audio.configure(list,false,device);
        feedback();update();
    }
    void changedLevels(){
        midi.sync(cfg,opts,profile);
        if(controls)audio.configure(view());
        feedback();mark();
    }
    void live(int i,double v,bool m){
        if(!visible(i))return;
        J c=at(i);if(c["knob_type"]=="detented")return;
        if(m)muted.insert(i);else muted.remove(i);
        c["volume"]=v;put(i,c);midi.feedback(i,v,m);midi.sync(cfg,opts,profile);
        mark();
        if(!syncPending){
            syncPending=true;
            QTimer::singleShot(0,this,[this]{syncPending=false;if(controls)audio.remember(view());});
        }
    }
    bool syncPending=false;
    void level(int i,double v,bool fromUi=false){
        if(!visible(i))return;
        v=qBound(0.,v,1.);
        auto c=at(i);
        if(c["knob_type"]=="detented"){
            double db=qAbs(v-.5)<=.5/127+1e-8?0.:qRound((v-.5)*(v<.5?240:120))/10.;
            note(eq.command("gain",{{"id",i},{"db",db}}));return;
        }
        if(profile["crossfader_usb_channel_index"].toInt(-1)==i){
            if(profile["crossfader_enabled"].toBool()){profile["crossfader_position"]=v;changedLevels();}
            return;
        }
        if(fromUi && i<hw())midi.takeover(i,v);
        i=volumeTarget(i,masterChannel());
        if(fromUi)muted.remove(i);
        c=at(i);c["volume"]=v;put(i,c);changedLevels();
    }
    void toggle(int i){
        if(!visible(i)||at(i)["knob_type"]=="detented")return;
        i=volumeTarget(i,masterChannel());
        if(!muted.remove(i))muted.insert(i);changedLevels();
    }
    void switchTo(QString target){
        auto keys=profiles.keys();int n=keys.size();
        if(target=="next"||target=="prev")target=keys[(keys.indexOf(pid())+(target=="next"?1:-1)+n)%n];
        if(pid()==target||!profiles.contains(target)||!save())return;
        midi.command("cancel");profile=profiles.value(target);muted.clear();loginOverride.clear();
        configure(true,true);mark();save();
    }
    void adjustControllers(QString from,QString to={},int drop=-1){
        J all=opts["controllers"].toObject();
        for(auto uid:all.keys()){
            auto c=all[uid].toObject();
            for(QString field:{"banks","mixes"}){
                J map=c[field].toObject();
                if(!map.contains(from))continue;
                if(!to.isEmpty())map[to]=map[from];
                else if(drop<0)map.remove(from);
                else if(field=="banks"){
                    auto bank=map[from].toObject();auto list=bank["targets"].toArray();
                    for(int j=0;j<list.size();j++){
                        int x=list.at(j).toInt(-1);
                        if(x==drop)list[j]=V();else if(x>drop)list[j]=x-1;
                    }
                    bank["targets"]=list;map[from]=bank;
                }else{
                    J old=map[from].toObject(),next;
                    for(QString k:old.keys()){
                        QString key=k;
                        if(k.startsWith("vol:")||k.startsWith("mute:")){
                            int x=k.section(':',1).toInt();if(x==drop)continue;
                            if(x>drop)key=k.section(':',0,0)+":"+QString::number(x-1);
                        }next[key]=old[k];
                    }map[from]=next;
                }
                c[field]=map;
            }
            if(to.isEmpty()&&drop<0){
                for (const auto &field : {"bindings","leds"}) {
                    auto bindings=c[field].toObject();
                    bindings.remove("mix:"+from);
                    c[field]=bindings;
                }
            }
            all[uid]=c;
        }
        if(to.isEmpty()&&drop<0){auto g=opts["bindings"].toObject();g.remove("mix:"+from);opts["bindings"]=g;}
        opts["controllers"]=all;
    }
    void create(QString name,bool duplicate,int usb=-1){
        QString id;int n=0;do{id="profile-"+QString::number(++n);}while(profiles.contains(id)||QFile::exists(base+"/profiles/"+id+".json"));
        J next=profile;next["id"]=id;next["name"]=name;
        if(duplicate)adjustControllers(pid(),id);
        else{
            int count=usb<0?hw():usb;
            A arr;for(int i=0;i<count;i++)arr.append(blank(i,false));
            for(int i=hw();i<channels().size();i++){
                auto ch=usb<0?blank(arr.size(),true):at(i);ch["index"]=int(arr.size());arr.append(ch);
            }
            next["channels"]=arr;next["channel_count"]=count;
            if(usb>=0)next["channel_order"]=A{};
            next["crossfader_enabled"]=false;next["crossfader_position"]=.5;
            for(auto k:{"crossfader_usb_channel_index","crossfader_midi_cc","midi_switch_cc"})next[k]=V();
        }
        profiles[id]=next;mark();switchTo(id);
    }
    void action(QString a,int value){
        if(a.startsWith("mix:"))switchTo(a.mid(4));
        else if(a.startsWith("yt:"))player.executeMidi(a);
        else if(a.startsWith("dev:"))audio.control(a,value/127.);
        else if(a=="out:next")audio.control(a,0);
        else if(a=="cross"){profile["crossfader_position"]=qBound(0.,value/127.,1.);changedLevels();}
        else note(eq.command("route",{{"action",a},{"value",value}}));
    }
    QString mix(QString op,J a){
        int i=a["id"].toInt(-1);V v=a.value("value");
        QString name=v.toString().trimmed().left(80);
        if(op=="switch"){switchTo(name);return {};}
        if(op=="new"||op=="duplicate"||op=="rename"){
            if(name.isEmpty())return "Informe um nome.";
            if(op!="rename"){create(name,op=="duplicate");return {};}
            profile["name"]=name;
        }else if(op=="delete"){
            if(profiles.size()<2 || a["profile"]!=pid())return "Selecione uma mixagem que possa ser removida.";
            QString old=pid();switchTo("next");if(pid()==old||dirty)return "Não foi possível salvar a mudança.";
            if(!QFile::remove(base+"/profiles/"+old+".json"))return "Não foi possível remover a mixagem.";
            profiles.remove(old);adjustControllers(old);
        }else if(op=="add"){
            if(channels().size()>=128)return "Limite de canais atingido.";
            A arr=channels();arr.append(blank(arr.size(),true));profile["channels"]=arr;
        }else if(op=="compact"){
            auto p=cfg["settings"].toObject();p["compact_mode"]=v.toBool();cfg["settings"]=p;
        }else if(op=="restore")profile["restore_fader_positions"]=v.toBool();
        else if(op=="enabled")profile["crossfader_enabled"]=v.toBool();
        else if(op=="cross"){
            profile["crossfader_position"]=qBound(0.,v.toDouble(),1.);changedLevels();return {};
        }else{
            if(!visible(i))return "Canal fora da mixagem.";
            J ch=at(i);
            if(op=="volume"){level(i,v.toDouble(),true);return {};}
            if(op=="mute"){toggle(i);return {};}
            if(op=="name")ch["label"]=name;
            else if(op=="invert")ch["inverted"]=v.toBool();
            else if(op=="side" && QStringList{"none","a","b"}.contains(name))ch["cross_side"]=name;
            else if(op=="usbCross"&&i<hw()){
                profile["crossfader_usb_channel_index"]=v.toBool()?V(i):V();
                if(v.toBool()){ch["app_names"]=A{};ch["hardware_id"]=V();ch["mode"]="app";}
            }else if(op=="order"){
                auto order=profile["channel_order"].toArray();int dest=v.toInt(-1);
                if(!visible(dest))return "Destino indisponível.";
                int from=order.toVariantList().indexOf(i),to=order.toVariantList().indexOf(dest);
                if(from<0||to<0)return "Ordem de canais inválida.";
                order.removeAt(from);order.insert(to,i);profile["channel_order"]=order;
            }else if(op=="remove"&&i>=hw()){
                adjustControllers(pid(),{},i);A arr=channels(),order;
                arr.removeAt(i);profile["channels"]=arr;
                for(auto id:profile["channel_order"].toArray())if(id.toInt()!=i)order.append(id.toInt()-(id.toInt()>i));
                profile["channel_order"]=order;
                QSet<int> next;for(int x:std::as_const(muted))if(x!=i)next.insert(x-(x>i));muted=next;
            }else if(op=="knob"){
                auto b=a["binding"].toObject();
                if(v.toBool()){
                    QSet<int> picked;
                    for(auto x:b["outputs"].toArray()){
                        int o=x.toInt(-1);if(o<0||o>=32||picked.contains(o))return "Destino inválido.";
                        picked.insert(o);
                        if(b["scope"]=="tone"){
                            int count=0;for(const V t:view())if(t["id"]!=i&&t["knob_type"]=="detented"&&t["eq_binding"]["scope"]=="tone"&&t["eq_binding"]["outputs"].toArray().contains(o))count++;
                            if(count>=6)return "Cada caixa aceita até seis controles de faixa.";
                        }
                    }
                    if(b["scope"]=="tone"){
                        if(b["category"].toInt(-1)<0||b["category"].toInt()>2||b["freq"].toDouble()<20||b["freq"].toDouble()>20000||b["q"].toDouble()<.1||b["q"].toDouble()>16)return "Faixa de frequência inválida.";
                    }else if(b["hz"].toDouble()<20||b["hz"].toDouble()>20000)return "Frequência inválida.";
                    if(ch["mode"]=="master")ch["mode"]="app";
                    ch["eq_binding"]=b;if(profile["crossfader_usb_channel_index"]==i)profile["crossfader_usb_channel_index"]=V();
                }
                ch["knob_type"]=v.toBool()?"detented":"standard";
            }else if(op=="master" && v.isBool()){
                if(ch["knob_type"]=="detented" || profile["crossfader_usb_channel_index"]==i)
                    return "Selecione um canal de volume.";
                const int master=masterChannel();
                if(v.toBool() && master>=0 && master!=i)
                    return "Outro canal já controla o Master.";
                ch["mode"]=v.toBool()?"master":"app";
                ch["hardware_id"]=V();
                ch["app_names"]=A{};
                ch["routing_paused_apps"]=A{};
                ch["cross_side"]="none";
                ch["label"]="";
            }else if(op=="device"){
                bool clear=ch["hardware_id"]==name||name.isEmpty();
                ch["hardware_id"]=clear?V():V(name);ch["mode"]=clear?"app":"hardware";
                ch["label"]=clear?QString():a["label"].toString();if(!clear)ch["app_names"]=A{};
            }else if(op=="pause"||op=="app"){
                if(name.isEmpty()||name.compare("System Master",Qt::CaseInsensitive)==0)return "Escolha um aplicativo.";
                QString key=op=="app"?"app_names":"routing_paused_apps";
                A names=ch[key].toArray();
                if(names.contains(name))names.removeAt(names.toVariantList().indexOf(name));
                else {
                    if(op=="app"){
                        for(int j=0;j<channels().size();j++)if(j!=i){
                            J other=at(j);A app=other["app_names"].toArray();
                            if(app.contains(name)){
                                if(!a["move"].toBool())return "Aplicativo já atribuído a outro canal.";
                                app.removeAt(app.toVariantList().indexOf(name));other["app_names"]=app;put(j,other);
                            }
                        }
                        if(name=="Other Apps"||names.contains("Other Apps")||ch["mode"]=="hardware"||ch["mode"]=="master"){names=A{};ch["label"]="";}
                        ch["mode"]="app";ch["hardware_id"]=V();
                    }names.append(name);
                }
                ch[key]=names;
            }else return "Operação desconhecida.";
            if(op!="remove")put(i,ch);
        }
        configure(op=="device"||op=="master"||op=="knob"||op=="remove",op=="remove"||op=="add");mark();return {};
    }
    J state()const{
        A list;
        for(auto it=profiles.cbegin();it!=profiles.cend();++it)
            list.append(J{{"id",it.key()},{"name",it.value()["name"]}});
        return {{"config",cfg},{"opts",opts},{"profile",profile},{"profiles",list},{"channels",view()},
                {"apps",A::fromStringList(audio.apps())},{"devices",audio.devices()},{"levels",audio.levels()},{"online",audio.online},
                {"eq",eq.state()},{"midi",midi.state()},{"player",player.state()},{"controls",controls}};
    }
    void publish(){
        if(clients.isEmpty())return;
        auto next=state();J delta;
        for(auto it=next.begin();it!=next.end();++it)if(previous.value(it.key())!=it.value())delta[it.key()]=it.value();
        previous=next;
        if(!delta.isEmpty())broadcast({{"delta",true},{"state",delta}});
    }
    void startControls(){
        controls=true;QFile::remove(run+"/paused");
        configure(true,true);midi.start();
        if(!test)player.start();
        update();
    }
    QString command(QString op,J args){
        if(op=="view"){
            page=args["page"].toInt();foreground=args["shown"].toBool();
            if(!foreground||page!=1)eq.command("leave");
            if(!foreground)midi.command("cancel");
            return {};
        }
        if(op=="start"){if(!controls)startControls();return {};}
        if(op=="autostart"){opts["autostart"]=args["value"].toBool();mark();save();midi.sync(cfg,opts,profile);player.configure(opts);return {};}
        if(op=="pause"){
            if(!save())return "Falha ao salvar.";
            QFile f(run+"/paused");
            if(!f.open(QIODevice::WriteOnly))return "Não foi possível pausar.";
            f.close();
            // Relaunch under systemd in detector-only mode, dropping all player and MIDI resources.
            QTimer::singleShot(100,this,[]{QCoreApplication::exit(75);});return {};
        }
        auto part=op.section('.',1);
        if(op.startsWith("eq."))return eq.command(part,args);
        if(!controls)return "Ative o controle da sessão.";
        if(op=="audio.control"){
            const auto action=args["action"].toString();
            const double volume=args["value"].toDouble(0);
            if(!action.startsWith("dev:") || volume<0 || volume>1 ||
               (action.startsWith("dev:volume:") && !args["value"].isDouble()))return "Ajuste de áudio inválido.";
            audio.control(action,volume);
            return {};
        }
        if(op.startsWith("mix."))return mix(part,args);
        if(op=="midi.prepare"){
            const auto current=eq.state();
            return midi.command(part,{{"positions",current["layout"]=="multi" ? current["positions"] : V()}});
        }
        if(op.startsWith("midi."))return midi.command(part,args);
        if(op.startsWith("player."))return player.command(part,args);
        return "Comando desconhecido.";
    }
    QByteArray legacy(QString cmd){
        if(cmd=="estado"){
            auto m=midi.state(),p=player.state(),e=eq.state();A names;
            for(const V c:view())names.append(c["title"]);
            J yt;for(auto k:{"api","basic","pairing","status","playing"})yt[k]=p[k];
            int count=0;for(auto key:opts["bindings"].toObject().keys())if(key.startsWith("yt:"))count++;
            return encode({{"audio",audio.online},{"midi",m["connected"]},{"usb",m["serial"]},{"perfil",e["output"]},{"saida",e["device"]},
                           {"mixagem",profile["name"]},{"visivel",foreground},{"aba",page},{"canais",names},{"bandeja",false},
                           {"mapa",e["positions"]},{"filtro",e["online"]},{"pid",qint64(getpid())},{"youtube",yt},{"controladoras",int(m["ports"].toArray().size())},
                           {"wheels",p["scratch"]},{"botoes_youtube",count},{"nativo",true},{"controles",controls}});
        }
        if(cmd=="sair"){if(test)QTimer::singleShot(30,qApp,&QCoreApplication::quit);else command("pause",{});}
        else if(cmd=="ocultar")broadcast({{"hide",true}});
        else if(cmd=="mixagem"||cmd.startsWith("mixagem "))switchTo(cmd.mid(8));
        else if(cmd=="yt-conectar"){player.command("connect",{});launch("youtube");}
        else if(pages.contains(cmd)||cmd=="mostrar"||cmd=="knobs")launch(cmd=="mostrar"?pages.value(page):cmd);
        else if(cmd.startsWith("mudo ")||cmd.startsWith("volume ")){
            auto parts=cmd.simplified().split(' ');int idx=parts.value(1).toInt()-1;
            auto v=view().at(idx).toObject();if(v.isEmpty()||v["knob_type"]=="detented")return "erro";
            int id=v["id"].toInt();
            if(parts[0]=="mudo")toggle(id);
            else{
                bool ok;int vol=parts.value(2).toInt(&ok);
                if(!ok||vol<0||vol>100)return "erro";
                level(id,vol/100.,true);
            }
        }else return "erro";
        return "ok";
    }
    void receive(QLocalSocket *s){
        while(s->canReadLine()){
            if(s->bytesAvailable()>1024*1024){s->abort();return;}
            auto line=s->readLine().trimmed();
            if(!line.startsWith('{')){
                s->write(legacy(QString::fromUtf8(line))+'\n');s->disconnectFromServer();return;
            }
            auto data=QJsonDocument::fromJson(line).object();
            QString op=data["op"].toString();
            if(op=="listen"){
                clients.insert(s);notify.stop();previous=state();
                broadcast({{"state",previous}});
            }else{
                QString error=command(op,data["args"].toObject());
                if(!clients.contains(s))s->write(encode({{"ok",error.isEmpty()},{"error",error}})+'\n');
                else if(!error.isEmpty())s->write(encode({{"notice",error}})+'\n');
            }
        }
        if(s->bytesAvailable()>1024*1024)s->abort();
    }
    bool start(){
        QDir dir(base+"/profiles");
        if(!dir.exists()&&!QDir().mkpath(dir.path()))return false;
        cfg=read("config");opts=read("controle");
        if((cfg.isEmpty()&&QFile::exists(base+"/config.json"))||(opts.isEmpty()&&QFile::exists(base+"/controle.json")))return false;
        if(cfg.isEmpty())cfg=J{{"version",9},{"hardware",J{{"input_mode","midi_only"},{"baud_rate",9600}}},{"settings",J{{"volume_exponent",2.0}}}};
        if(opts.isEmpty())opts=J{{"bindings",J{}},{"commands",J{}},{"controllers",J{{"main",J{{"enabled",true},{"alias","Principal"}}}}}};
        for(auto name:dir.entryList({"profile-*.json"},QDir::Files)){
            name.chop(5);auto p=read("profiles/"+name);
            if(p["id"]!=name||!p["channels"].isArray())return false;
            profiles[name]=p;
        }
        if(profiles.isEmpty()){
            profiles["profile-1"]=J{{"id","profile-1"},{"name","Principal"},{"channels",A{blank(0,true),blank(1,true)}}};
            dirty=true;
        }
        profile=profiles.value(cfg["active_profile"].toString(),profiles.first());normalize();
        persist.setSingleShot(true);notify.setSingleShot(true);
        connect(&persist,&QTimer::timeout,this,&Session::save);
        connect(&notify,&QTimer::timeout,this,&Session::publish);
        connect(&audio,&Audio::notice,this,&Session::note);
        connect(&audio,&Audio::updated,this,&Session::update);
        connect(&audio,&Audio::outputChanged,&eq,&Equalizer::setDevice);
        connect(&audio,&Audio::outputChanged,this,[this]{
            if(controls)audio.configure(view(),false,true);
        });
        connect(&audio,&Audio::multi,&eq,&Equalizer::setMultichannel);
        connect(&audio,&Audio::live,this,&Session::live);
        connect(&eq,&Equalizer::notice,this,&Session::note);
        connect(&eq,&Equalizer::changed,this,&Session::update);
        connect(&audio,&Audio::outputChanged,&midi,&Midi::setOutput);
        connect(&eq,&Equalizer::bindingChanged,this,[this](int id,J binding){
            if(!visible(id))return;
            auto c=at(id);c["eq_binding"]=binding;put(id,c);midi.sync(cfg,opts,profile);mark();
        });
        connect(&midi,&Midi::notice,this,&Session::note);
        connect(&midi,&Midi::changed,this,&Session::update);
        connect(&midi,&Midi::level,this,[this](int i,double value){level(i,value);});
        connect(&midi,&Midi::mute,this,&Session::toggle);
        connect(&midi,&Midi::wheel,&player,&Player::wheel);
        connect(&midi,&Midi::action,this,&Session::action);
        connect(&midi,&Midi::usbCount,this,[this](int n){
            if(!controls||n==hw()||n<1||n>128)return;
            for(auto it=profiles.cbegin();it!=profiles.cend();++it)if(it.value()["channel_count"]==n){switchTo(it.key());return;}
            create(QString("Arduino · %1 canais").arg(n),false,n);
        },Qt::QueuedConnection);
        connect(&midi,&Midi::edited,this,[this](J config,J o,J p){
            bool reset=cfg["hardware"]!=config["hardware"]||cfg["settings"]!=config["settings"];
            cfg=config;opts=o;profile=p;configure(reset,reset);mark();
        });
        connect(&player,&Player::edited,this,[this](J o){opts=o;midi.sync(cfg,opts,profile);mark();});
        connect(&player,&Player::notice,this,&Session::note);
        connect(&player,&Player::midiCompleted,this,&Session::notifyPlayer);
        connect(&player,&Player::changed,this,[this]{midi.lights(player.state());update();});
        eq.start();
        bool first=!QFile::exists(run+"/mixagem-iniciada");
        if(first){
            QFile marker(run+"/mixagem-iniciada");if(!marker.open(QIODevice::WriteOnly))return false;
            if(opts["login30"].toBool())for(const V v:view())if(v["app_names"].toArray()==A{"YouTube Music"}){
                int i=v["id"].toInt();loginOverride.insert(i);auto c=at(i);c["volume"]=.30;put(i,c);dirty=true;
            }
            if(!opts["autostart"].toBool(true)){QFile paused(run+"/paused");if(!paused.open(QIODevice::WriteOnly))return false;}
        }
        controls=!QFile::exists(run+"/paused");
        if(controls)startControls();else{midi.sync(cfg,opts,profile);player.configure(opts);}
        save();audio.start();
        connect(&server,&QLocalServer::newConnection,this,[this]{
            while(auto s=server.nextPendingConnection()){
                s->setReadBufferSize(1024*1024+1);
                connect(s,&QLocalSocket::disconnected,this,[this,s]{
                    if(clients.remove(s)&&clients.isEmpty()){
                        foreground=false;eq.command("leave");midi.command("cancel");previous={};save();
                    }
                    s->deleteLater();
                });
                connect(s,&QLocalSocket::readyRead,this,[this,s]{receive(s);});
                if(s->bytesAvailable())receive(s);
            }
        });
        server.setSocketOptions(QLocalServer::UserAccessOption);
        QLocalServer::removeServer(run+"/controle.sock");
        return server.listen(run+"/controle.sock");
    }
    ~Session(){
        for(auto s:std::as_const(clients))s->disconnect(this);
        server.close();midi.stop();eq.command("leave");save();
    }
};
int main(int argc,char **argv){
    umask(0077);
    QCoreApplication app(argc,argv);
    run=QStandardPaths::writableLocation(QStandardPaths::RuntimeLocation)+"/som31";
    base=qEnvironmentVariable("SOM31_CONFIG",QDir::homePath()+"/.config/som31")+"/mixer";
    const QString cmd=app.arguments().mid(1).join(' ');
    if(cmd!="--serve"){
        if(cmd.isEmpty()||pages.contains(cmd)||cmd=="knobs")return !launch(cmd);
        QLocalSocket s;s.connectToServer(run+"/controle.sock");
        if(!s.waitForConnected(1200))return 1;
        s.write(cmd.toUtf8()+'\n');s.flush();
        while(!s.canReadLine())if(!s.waitForReadyRead(3000))return 1;
        QByteArray reply=s.readLine();fwrite(reply.data(),1,reply.size(),stdout);
        return reply.startsWith("erro");
    }
    if(!QDir().mkpath(run))return 1;
    QLockFile lock(run+"/painel.lock");if(!lock.tryLock(500))return 2;
    if(pipe2(wakeup,O_NONBLOCK|O_CLOEXEC)<0)return 3;
    struct sigaction action{};action.sa_handler=stopRequest;sigemptyset(&action.sa_mask);
    sigaction(SIGTERM,&action,nullptr);sigaction(SIGINT,&action,nullptr);
    QSocketNotifier signalsFd(wakeup[0],QSocketNotifier::Read);
    QObject::connect(&signalsFd,&QSocketNotifier::activated,&app,&QCoreApplication::quit);
    Session session;
    if(!session.start()){qCritical("Não foi possível carregar os perfis ou abrir o socket.");return 4;}
    return app.exec();
}
