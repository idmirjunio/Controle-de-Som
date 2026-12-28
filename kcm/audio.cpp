// SPDX-License-Identifier: GPL-3.0-or-later
#include "audio.h"
#include <pulse/pulseaudio.h>
#include <pulse/glib-mainloop.h>
#include <QTimer>
#include <QUrl>
#include <QFile>
#include <QSet>
#include <QHash>
#include <QElapsedTimer>
#include <QRegularExpression>
#include <algorithm>

namespace {
using J=QJsonObject;
using A=QJsonArray;
const QString filterName=QStringLiteral("som31.eq");
QString prop(pa_proplist *p,const char *key){return QString::fromUtf8(pa_proplist_gets(p,key));}
void drop(pa_operation *o){if(o)pa_operation_unref(o);}
QString resolve(pa_proplist *p) {
    QString name=prop(p,"application.name"),binary=prop(p,"application.process.binary");
    if(name.isEmpty())name=binary;
    if(name.isEmpty())name=prop(p,"media.name");
    if(name.isEmpty())name=prop(p,"node.name");
    static const QRegularExpression skip("loopback|monitor|peak detect|dummy|speech-dispatcher|nativmix",QRegularExpression::CaseInsensitiveOption);
    if(name.contains(skip)||prop(p,"media.class").contains(skip)||prop(p,"node.name").startsWith("som31.")||name=="Teste de caixas")return {};
    static const QRegularExpression generic("^(chromium|chromium-browser|chrome|electron|webrtc voiceengine|google chrome|web content|unknown)?$",QRegularExpression::CaseInsensitiveOption);
    if(!name.contains(generic))return name;
    QString hints=prop(p,"application.id")+" "+binary;
    int pid=prop(p,"application.process.id").toInt();
    for(int i=0;i<5 && pid>1;i++){
        QString root="/proc/"+QString::number(pid)+"/";
        QFile args(root+"cmdline"),st(root+"status"),flat(root+"root/.flatpak-info");
        if(args.open(QIODevice::ReadOnly))hints+=" "+QString::fromUtf8(args.read(8192).replace('\0',' '));
        if(!i && flat.open(QIODevice::ReadOnly))hints+=" "+QString::fromUtf8(flat.read(512));
        if(!st.open(QIODevice::ReadOnly))break;
        pid=QRegularExpression("PPid:\\s*([0-9]+)").match(QString::fromUtf8(st.readAll())).captured(1).toInt();
    }
    static const QList<QPair<QString,QString>> names={{"youtube_music","YouTube Music"},{"youtube-music","YouTube Music"},{"youtube music","YouTube Music"},{"pear-desktop","YouTube Music"},{"chatgpt","ChatGPT"},{"discordcanary","Discord Canary"},{"discordptb","Discord PTB"},{"vesktop","Vesktop"},{"discord","Discord"},{"spotify","Spotify"},{"vscode","VS Code"},{"/code/","VS Code"},{"telegram","Telegram"},{"whatsapp","WhatsApp"},{"signal-desktop","Signal"},{"zoom","Zoom"},{"teamspeak","TeamSpeak"},{"teams","Microsoft Teams"},{"slack","Slack"},{"brave","Brave"},{"vivaldi","Vivaldi"},{"opera","Opera"},{"msedge","Microsoft Edge"},{"google-chrome","Google Chrome"},{"chromium","Chromium"},{"chrome","Google Chrome"}};
    for(const auto &[s,label]:names)if(hints.contains(s,Qt::CaseInsensitive))return label;
    return name.isEmpty()?"Unknown":name;
}
struct Device {
    QString kind,name,title,serial;
    uint32_t index,card;
    pa_cvolume volume;
    bool mute;
    QStringList channels;
};
struct Stream {
    QString name;
    uint32_t id,sink;
    pa_cvolume volume;
    bool mute,corked;
};
double avg(const pa_cvolume&v){return double(pa_cvolume_avg(&v))/PA_VOLUME_NORM;}
pa_volume_t paVol(double v){return qRound(qBound(0.,v,1.)*PA_VOLUME_NORM);}
}
struct Audio::Engine {
    Audio &q;
    pa_glib_mainloop *loop=pa_glib_mainloop_new(nullptr);
    pa_context *ctx=nullptr;
    QTimer retry,coalesce;
    QElapsedTimer clock;
    QHash<QString,Device> devs;
    QHash<unsigned,J> cards;
    QHash<unsigned,Stream> streams;
    QHash<unsigned,qint64> routed;
    QHash<QString,pa_volume_t> lastVol;
    QSet<unsigned> guarded;
    A channels;
    QString defaultSink, defaultSource;
    uint32_t filterSink=PA_INVALID_INDEX;
    QStringList announced;
    bool onDefaultOutput(const Stream &s,const Device &output) const {
        return s.sink==output.index || (filterSink!=PA_INVALID_INDEX && s.sink==filterSink);
    }
    void syncOutput(){
        auto it=devs.constFind("sink:"+defaultSink);
        const Device d=q.online && it!=devs.cend() ? *it : Device{};
        const auto identity=QStringList{d.name,d.title,d.serial}+d.channels;
        if(identity==announced)return;
        announced=identity;
        routed.clear();
        emit q.outputChanged(d.name,d.title,d.serial,d.channels);
    }
    bool first=true,initial=false;
    explicit Engine(Audio &o):q(o) {
        clock.start();
        retry.setSingleShot(true);
        coalesce.setSingleShot(true);
        QObject::connect(&retry,&QTimer::timeout,&q,[this]{start();});
        QObject::connect(&coalesce,&QTimer::timeout,&q,[this]{
            bool multi=false;
            auto sp=devs.constFind("sink:"+defaultSink);
            if(sp!=devs.cend())for(const auto &s:std::as_const(streams))
                if(onDefaultOutput(s,*sp) && !s.corked && !s.mute && s.volume.channels>2){multi=true;break;}
            emit q.multi(multi);emit q.updated();
        });
    }
    ~Engine(){ close();pa_glib_mainloop_free(loop); }
    void close(){
        if(!ctx)return;
        pa_context_set_state_callback(ctx,nullptr,nullptr);
        pa_context_disconnect(ctx);pa_context_unref(ctx);ctx=nullptr;
        filterSink=PA_INVALID_INDEX;
        devs.clear();cards.clear();streams.clear();guarded.clear();routed.clear();defaultSink.clear();defaultSource.clear();
    }
    void changed(){ if(!coalesce.isActive())coalesce.start(16); }
    void start(){
        close();
        ctx=pa_context_new(pa_glib_mainloop_get_api(loop),"som31-controle");
        pa_context_set_state_callback(ctx,[](pa_context *c,void *data){
            auto &e=*static_cast<Engine*>(data);
            switch(pa_context_get_state(c)){
            case PA_CONTEXT_READY:
                e.initial=true;
                pa_context_set_subscribe_callback(c,event,data);
                drop(pa_context_subscribe(c,pa_subscription_mask_t(PA_SUBSCRIPTION_MASK_SINK_INPUT|PA_SUBSCRIPTION_MASK_SINK|PA_SUBSCRIPTION_MASK_SOURCE|PA_SUBSCRIPTION_MASK_SERVER|PA_SUBSCRIPTION_MASK_CARD),nullptr,data));
                drop(pa_context_get_server_info(c,server,data));
                drop(pa_context_get_card_info_list(c,card,data));
                drop(pa_context_get_sink_info_list(c,sink,data));
                drop(pa_context_get_source_info_list(c,source,data));
                drop(pa_context_get_sink_input_info_list(c,stream,data));break;
            case PA_CONTEXT_FAILED:case PA_CONTEXT_TERMINATED:
                e.q.online=false;e.defaultSink.clear();e.syncOutput();emit e.q.multi(false);emit e.q.updated();e.retry.start(1800);break;
            default:break;
            }
        },this);
        if(pa_context_connect(ctx,nullptr,PA_CONTEXT_NOAUTOSPAWN,nullptr)<0)retry.start(1800);
    }
    static void event(pa_context *c,pa_subscription_event_type_t t,uint32_t id,void *data){
        auto &e=*static_cast<Engine*>(data);
        auto op=t&PA_SUBSCRIPTION_EVENT_TYPE_MASK;
        bool del=op==PA_SUBSCRIPTION_EVENT_REMOVE;
        switch(t&PA_SUBSCRIPTION_EVENT_FACILITY_MASK){
        case PA_SUBSCRIPTION_EVENT_SINK_INPUT:
            if(del){e.streams.remove(id);e.guarded.remove(id);e.routed.remove(id);}
            else{
                drop(pa_context_get_sink_input_info(c,id,stream,data));
            }break;
        case PA_SUBSCRIPTION_EVENT_SINK:case PA_SUBSCRIPTION_EVENT_SOURCE:{
            bool output=(t&PA_SUBSCRIPTION_EVENT_FACILITY_MASK)==PA_SUBSCRIPTION_EVENT_SINK;
            if(del){
                if(output && id==e.filterSink)e.filterSink=PA_INVALID_INDEX;
                e.devs.removeIf([&](auto it){return it->index==id && it->kind==(output?"sink":"source");});
                if(output)e.syncOutput();
            }
            else if(output)drop(pa_context_get_sink_info_by_index(c,id,sink,data));
            else drop(pa_context_get_source_info_by_index(c,id,source,data));break;}
        case PA_SUBSCRIPTION_EVENT_CARD:
            if(del)e.cards.remove(id);else drop(pa_context_get_card_info_by_index(c,id,card,data));break;
        case PA_SUBSCRIPTION_EVENT_SERVER:drop(pa_context_get_server_info(c,server,data));break;
        }
        e.changed();
    }
    static void server(pa_context *,const pa_server_info *i,void *p){
        auto &e=*static_cast<Engine*>(p);
        if(!i)return;
        QString next=QString::fromUtf8(i->default_sink_name);
        e.defaultSource=QString::fromUtf8(i->default_source_name);
        // Never feed the filter back into itself if selected in an external mixer.
        if(next!=filterName && next!=e.defaultSink){
            e.defaultSink=next;
            e.syncOutput();
        }
        e.changed();
    }
    static void card(pa_context*,const pa_card_info*i,int,void*p){
        if(!i)return;
        auto &e=*static_cast<Engine*>(p);
        A choices;
        if(i->profiles2)
            for(unsigned j=0;j<i->n_profiles;j++){
                auto a=i->profiles2[j];if(a && a->available)choices.append(A{a->name,QString(a->name)=="off"?"Desligado":a->description});
            }
        e.cards[i->index]=J{{"name",i->name},{"title",prop(i->proplist,"device.description")},{"profiles",choices},{"active",i->active_profile?i->active_profile->name:""}};
        e.changed();
    }
    template<typename T>void device(const T*i,QString kind){
        if(!i)return;
        QString name=QString::fromUtf8(i->name);
        // PipeWire removes this fallback as soon as another sink appears.
        // Attaching the EQ to it would repeatedly remove and recreate both.
        if(kind=="sink" && name=="auto_null")return;
        // Pulse must see the EQ as a sink, but the Master and the device
        // selector always follow the output behind it.
        if(kind=="sink" && name==filterName){
            filterSink=i->index;
            changed();
            return;
        }
        if(kind=="source" && name.endsWith(".monitor"))return;
        QStringList labels;
        for(int j=0;j<i->channel_map.channels;j++)labels<<QString::fromUtf8(pa_channel_position_to_string(i->channel_map.map[j]));
        QString key=kind+":"+name;
        Device d{kind,name,name.contains("USB_Condenser_Microphone")?"Microfone":QString::fromUtf8(i->description),prop(i->proplist,"object.serial"),i->index,i->card,i->volume,!!i->mute,labels};
        devs[key]=d;
        if(kind=="sink" && name==defaultSink)syncOutput();
        if(!initial)for(auto v:channels){
            auto a=v.toObject();
            if(!a["mirrorsMaster"].toBool() && a["hardware_id"]==key && a["knob_type"]!="detented" && a["factor"].toDouble(1.)==1
               && (a["muted"].toBool()!=d.mute || qAbs(a["volume"].toDouble()-avg(d.volume))>.0001))
                emit q.live(a["id"].toInt(),qMin(1.,avg(d.volume)),d.mute);
        }
        changed();
    }
    static void sink(pa_context*,const pa_sink_info*i,int,void*p){static_cast<Engine*>(p)->device(i,"sink");}
    static void source(pa_context*,const pa_source_info*i,int,void*p){static_cast<Engine*>(p)->device(i,"source");}
    static void stream(pa_context *,const pa_sink_input_info*i,int end,void*p){
        auto &e=*static_cast<Engine*>(p);
        if(!i){
            if(e.initial && end){
                e.q.online=true;e.syncOutput();e.initial=false;
                e.apply(e.first,true);e.first=false;e.changed();
            }
            return;
        }
        auto &list=e.streams;
        QString name=resolve(i->proplist);
        bool fresh=!list.contains(i->index)||list.value(i->index).name!=name;
        Stream s{name,i->index,i->sink,i->volume,!!i->mute,!!i->corked};
        bool changed=fresh || list[i->index].sink!=s.sink || list[i->index].mute!=s.mute
                     || !pa_cvolume_equal(&list[i->index].volume,&s.volume);
        // Apply the saved level before unmuting a newly mapped application.
        if(!e.initial && fresh && !s.mute && !e.target(s.name).isEmpty()){
            e.guarded.insert(s.id);
            drop(pa_context_set_sink_input_mute(e.ctx,s.id,1,nullptr,nullptr));
        }
        list[s.id]=s;
        if(!e.initial && changed)e.update(s,false);
        e.changed();
    }
    J target(QString name){
        J other;
        if(name.isEmpty())return {};
        for(auto v:channels){
            auto a=v.toObject();
            if(a["knob_type"]=="detented"||a["mode"]=="hardware"||a["usbCross"].toBool())continue;
            for(auto val:a["app_names"].toArray()){
                QString app=val.toString();
                if(app.compare(name,Qt::CaseInsensitive)==0)return a;
                if(app=="Other Apps")other=a;
            }
        }return other;
    }
    void update(Stream s,bool adopt){
        bool muteGuard=guarded.remove(s.id);
        auto a=target(s.name);
        if(a.isEmpty()){
            if(muteGuard)drop(pa_context_set_sink_input_mute(ctx,s.id,0,nullptr,nullptr));
            return;
        }
        if(adopt && a["app_names"].toArray().size()==1 && a["app_names"].toArray().first()!="Other Apps" && a["adopt"].toBool()){
            emit q.live(a["id"].toInt(),qMin(1.,avg(s.volume)),s.mute);return;
        }
        auto dest=devs.constFind("sink:"+defaultSink);
        if(dest!=devs.cend() && s.sink!=PA_INVALID_INDEX && !onDefaultOutput(s,*dest) && !a["routing_paused_apps"].toArray().contains(s.name)
           && clock.elapsed()-routed.value(s.id,-3000)>2000){
            bool effects=false;
            for(const auto&d:std::as_const(devs))if(d.kind=="sink" && d.index==s.sink && d.name.contains("easyeffects",Qt::CaseInsensitive))effects=true;
            if(!effects){routed[s.id]=clock.elapsed();drop(pa_context_move_sink_input_by_index(ctx,s.id,dest->index,nullptr,nullptr));}
        }
        double v=a["volume"].toDouble()*a["factor"].toDouble(1.);
        bool muted=a["muted"].toBool();
        auto &entry=streams[s.id];
        if(qAbs(avg(s.volume)-v)>.0001){
            pa_cvolume_set(&entry.volume,s.volume.channels,paVol(v));
            drop(pa_context_set_sink_input_volume(ctx,s.id,&entry.volume,nullptr,nullptr));
        }
        if(s.mute!=muted||muteGuard){entry.mute=muted;drop(pa_context_set_sink_input_mute(ctx,s.id,muted,nullptr,nullptr));}
    }
    void write(Device &d, bool vol,bool mute){
        if(d.kind=="sink"){
            if(vol)drop(pa_context_set_sink_volume_by_index(ctx,d.index,&d.volume,nullptr,nullptr));
            if(mute)drop(pa_context_set_sink_mute_by_index(ctx,d.index,d.mute,nullptr,nullptr));
        }else{
            if(vol)drop(pa_context_set_source_volume_by_index(ctx,d.index,&d.volume,nullptr,nullptr));
            if(mute)drop(pa_context_set_source_mute_by_index(ctx,d.index,d.mute,nullptr,nullptr));
        }
    }
    void apply(bool adopt,bool devices){
        if(!q.online)return;
        for(auto s:std::as_const(streams))update(s,adopt);
        for(auto v:channels){
            auto a=v.toObject();QString k=a["hardware_id"].toString();
            if(a["mirrorsMaster"].toBool()||k.isEmpty()||!devs.contains(k)||a["knob_type"]=="detented"||a["mode"]!="hardware"||a["usbCross"].toBool())continue;
            Device &d=devs[k];
            if(devices){emit q.live(a["id"].toInt(),qMin(1.,avg(d.volume)),d.mute);continue;}
            double volume=a["volume"].toDouble()*a["factor"].toDouble(1.);
            bool vol=qAbs(avg(d.volume)-volume)>.0001,mute=d.mute!=a["muted"].toBool();
            if(vol)pa_cvolume_set(&d.volume,d.volume.channels,paVol(volume));
            d.mute=a["muted"].toBool();write(d,vol,mute);
        }
    }
};
Audio::Audio():e(new Engine(*this)){}
Audio::~Audio()=default;
void Audio::start(){e->start();}
void Audio::remember(A list){e->channels=list;}
void Audio::configure(A list,bool adopt,bool devices){e->channels=list;if(!e->initial)e->apply(adopt,devices);}
QStringList Audio::apps()const{
    QStringList l;
    for(const auto &s:std::as_const(e->streams))if(!s.name.isEmpty()&&!l.contains(s.name))l<<s.name;
    l.sort(Qt::CaseInsensitive);return l;
}
A Audio::devices() const{
    A list;QSet<unsigned> known;
    for(const auto &d:std::as_const(e->devs)){
        auto c=e->cards.value(d.card);known.insert(d.card);
        J a{{"kind",d.kind},{"channels",A::fromStringList(d.channels)},{"name",d.name},{"title",d.title},{"card",c["name"]},{"active",c["active"]},{"profiles",c["profiles"]}};
        if(d.kind=="sink" && d.name==e->defaultSink)list.prepend(a);else list.append(a);
    }
    for(auto i=e->cards.cbegin();i!=e->cards.cend();++i)if(!known.contains(i.key()) && i.value()["active"]=="off"){
        J a=i.value();a["card"]=a["name"];a["kind"]="card";a["channels"]=A{};list.append(a);
    }return list;
}
QString Audio::defaultOutput() const {
    const auto key="sink:"+e->defaultSink;
    return online && e->devs.contains(key) ? key : QString();
}
J Audio::levels() const {
    J result;
    for (auto it=e->devs.cbegin(); it!=e->devs.cend(); ++it) {
        const auto &d=it.value();
        A levels;
        for (int i=0; i<d.volume.channels; ++i)
            levels.append(double(d.volume.values[i])/PA_VOLUME_NORM);
        const auto &selected=d.kind=="sink" ? e->defaultSink : e->defaultSource;
        result[it.key()]=J{{"defaultDevice",d.name==selected},{"volume",avg(d.volume)},
                           {"muted",d.mute},{"channels",levels}};
    }
    return result;
}
void Audio::control(QString action,double volume){
    auto p=action.split(':');
    auto error=[this]{emit notice("Este dispositivo ou canal está indisponível.");};
    if(action=="out:next" && online){
        QStringList names;
        for(const auto &d:std::as_const(e->devs))if(d.kind=="sink")names<<d.name;
        if(names.isEmpty())return error();
        names.sort();
        auto next=names.at((names.indexOf(e->defaultSink)+1)%names.size());
        drop(pa_context_set_default_sink(e->ctx,next.toUtf8(),nullptr,nullptr));
        return;
    }
    if(p.size()!=5||!online)return error();
    QString name=QUrl::fromPercentEncoding(p[3].toUtf8()),detail=QUrl::fromPercentEncoding(p[4].toUtf8()),key=p[2]+":"+name;
    if(p[2]=="card"&&p[1]=="profile"){
        for(const auto &c:std::as_const(e->cards))if(c["name"]==name)for(auto v:c["profiles"].toArray())if(v.toArray().at(0)==detail){
            drop(pa_context_set_card_profile_by_name(e->ctx,name.toUtf8(),detail.toUtf8(),nullptr,nullptr));return;
        }return error();
    }
    if(!e->devs.contains(key))return error();
    auto &d=e->devs[key];
    if(p[1]=="select"){
        drop(p[2]=="sink"?pa_context_set_default_sink(e->ctx,name.toUtf8(),nullptr,nullptr):pa_context_set_default_source(e->ctx,name.toUtf8(),nullptr,nullptr));return;
    }
    bool mute=p[1]=="mute";
    if(!mute && p[1]!="volume")return error();
    auto v=paVol(volume);
    if(detail.isEmpty()){
        if(mute)d.mute=!d.mute;else pa_cvolume_set(&d.volume,d.volume.channels,v);
        e->write(d,!mute,mute);return;
    }
    int i=d.channels.indexOf(detail);if(i<0)return error();
    auto &x=d.volume.values[i];
    if(mute){if(x){e->lastVol[action]=x;x=0;}else x=e->lastVol.contains(action)?e->lastVol.take(action):paVol(.3);}
    else x=v;
    e->write(d,true,false);
}
