// SPDX-License-Identifier: GPL-3.0-or-later
// Uses synthetic ALSA events and an isolated pseudoterminal. No real MIDI port or user files.
#include "../midi.cpp"
#include <pty.h>
#include <cassert>
#include <iostream>

class MidiTest {
public:
    static void run() {
        QTemporaryDir data;
        assert(data.isValid());
        qputenv("SOM31_CONFIG",data.path().toUtf8());
        Obj hw{{"input_mode","midi_only"},{"num_channels",1},{"midi_device","DJControl Starlight:DJControl Starlight MIDI 1"}};
        Obj config{{"hardware",hw},{"settings",Obj{{"midi_fader_feedback",true}}}};
        Obj profile{{"id","test"},{"channels",Arr{Obj{{"index",0},{"is_midi",false}},Obj{{"index",1},{"is_midi",true},{"midi_cc",3},{"midi_channel",0}}}},
                     {"channel_count",1},{"channel_order",Arr{0,1}}};
        Midi m;
        m.configure(config,{},profile);
        auto &e=*m.e;
        int updates=0,resize=0;
        QString fired,spin;
        QHash<int,double> vals;
        QObject::connect(&m,&Midi::edited,[&](Obj cfg,Obj opts,Obj pf) { ++updates;m.configure(cfg,opts,pf); });
        QObject::connect(&m,&Midi::action,[&](QString act,int){fired=act;});
        QObject::connect(&m,&Midi::wheel,[&](QString,QString key,int){spin=key;});
        QObject::connect(&m,&Midi::level,[&](int id,double v){vals[id]=v;});
        QObject::connect(&m,&Midi::usbCount,[&](int n){resize=n;});
        assert(m.command("prepare").isEmpty());
        assert(m.command("prepare").isEmpty());
        assert(e.profile["channels"].toArray().size()==6);
        assert(e.bank("main")["targets"].toArray()==Arr({2,3,4,5}));
        assert(m.command("youtubeDefaults").isEmpty());
        e.midiEvent("main",code(1,true,7),100); assert(fired=="yt:toggle");
        e.midiEvent("main",code(1,false,10),1); assert(spin=="wheel:0:top");
        e.midiEvent("main",code(0,false,3),60); assert(vals[1]==60./127.);
        e.midiEvent("main",code(1,false,2),127); assert(vals[2]==1.);
        e.midiEvent("main",code(2,false,2),127); assert(vals[3]==1.);
        e.midiEvent("main",code(1,false,1),127); assert(vals[4]==1.);
        e.midiEvent("main",code(2,false,1),127); assert(vals[5]==1.);
        assert(!e.conflict("cross",code(1,false,1)).isEmpty());
        assert(!e.conflict("wheel:1:touch",code(1,false,20)).isEmpty());
        assert(m.command("add",{{"device","Controladora B"}}).isEmpty());
        QString uid=e.editing; assert(uid!="main");
        auto learn=[&](const QString &act,int k) {
            assert(m.command("learn",{{"action",act}}).isEmpty());
            assert(e.learning==act);
            e.midiEvent("main",k,127); assert(e.learning==act);
            e.midiEvent(uid,k,127); assert(e.learning.isEmpty());
            assert(code(e.keys(uid)[act].toArray())==k);
            e.blockedUntil=0;
        };
        learn("yt:next",code(1,true,7));
        e.midiEvent(uid,code(1,true,7),2); assert(fired=="yt:next");
        e.midiEvent("main",code(1,true,7),2);assert(fired=="yt:toggle");
        learn("wheel:0:touch",code(3,true,8));
        learn("bank:toggle",code(0,true,40));
        learn("bank:left",code(0,false,44));
        assert(m.command("bank",{{"enabled",true},{"slot",0},{"id",2}}).isEmpty());
        assert(m.command("bank",{{"slot",2},{"id",4}}).isEmpty());
        vals.clear(); e.lastSent.clear();
        e.midiEvent(uid,code(0,false,44),127); assert(vals[2]==1.);
        e.midiEvent(uid,code(0,true,40),127);
        e.midiEvent(uid,code(0,false,44),127); assert(vals[4]==1.);
        assert(m.command("remove",{{"uid",uid}}).isEmpty());
        assert(e.editing=="main");
        assert(m.command("command",{{"name","Botão"},{"command","true"}}).isEmpty());
        assert(e.opts["commands"].toObject().size()==1);
        assert(m.command("delete",{{"action",e.opts["commands"].toObject().keys().first()}}).isEmpty());
        assert(e.opts["commands"].toObject().isEmpty());
        auto &p=e.connected["main"]; p.hw.output=true;
        m.lights({{"api",true},{"phases",Obj{{"yt:toggle",0},{"yt:repeat",0}}}});
        assert(p.leds.value(code(1,true,7))==127 && p.leds.value(code(6,true,3))==126);
        m.lights({{"api",true},{"phases",Obj{{"yt:toggle",1}}}});
        assert(p.leds.value(code(1,true,7))==0);
        auto controller=e.controller("main");
        controller["leds"]=Obj{{"dev:select:sink:fone%20USB:",Obj{{"key",Arr{0,"note",46}},{"states",Arr{Arr{1,2},Arr{0,2}}}}}};
        e.setController("main",controller);
        m.lights({});
        m.setOutput("fone USB");
        assert(p.leds.value(code(0,true,46))==127);
        m.setOutput("virtual");
        assert(p.leds.value(code(0,true,46))==0);
        m.feedback(1,.5,false); assert(p.feedback.value(code(0,false,3))==64);
        vals.clear(); e.lastSent.clear();e.midiEvent("main",code(0,false,3),64);assert(vals.isEmpty());
        e.midiEvent("main",code(0,false,3),20); assert(vals[1]==20./127.);
        e.midiEvent("main",code(0,false,3),80);
        QThread::msleep(22); e.flush();assert(vals[1]==80./127.);
        assert(updates>=12);
        std::cout<<"MIDI: 4 knobs, 2 portas, conflitos, bancos, luzes, retorno, comandos, Wheels e aprendizagem OK\n";

        hw["input_mode"]="usb";
        hw["num_channels"]=3;
        config["hardware"]=hw;
        config["settings"]=Obj{{"threshold",.01},{"volume_exponent",3}};
        profile["channel_count"]=3;
        profile["channels"]=Arr{Obj{{"index",0}},Obj{{"index",1},{"knob_type","detented"}},
                                 Obj{{"index",2},{"knob_type","detented"},{"inverted",true}}};
        vals.clear();m.configure(config,{},profile);
        e.processFrame("512|512|512");
        assert(vals.size()==1 && vals[0]==std::pow(512./1023.,3));
        e.processFrame("512|513|511"); assert(vals.size()==1);
        e.processFrame("512|768|768"); assert(vals[1]==768./1023. && vals[2]==1.-768./1023.);
        e.processFrame("512|bad");e.processFrame("200|1"); e.processFrame("200|1");assert(resize==0);
        e.processFrame("200|1");assert(resize==2);
        profile["restore_fader_positions"]=true;
        profile["id"]="other";
        m.configure(config,{},profile);
        vals.clear();e.processFrame("200|512|512"); assert(vals.isEmpty());
        e.processFrame("950|0|1023"); assert(vals.size()==3 && vals[1]==0 && vals[2]==0);
        char path[128]={};int master=-1,slave=-1;
        assert(!openpty(&master,&slave,path,nullptr,nullptr));
        hw["port"]=QString::fromLocal8Bit(path);
        config["hardware"]=hw;
        m.configure(config,{},profile);
        e.openSerial(); assert(e.tty>=0);
        vals.clear();
        QByteArray frame("512|512|512\n512|700|0\n");
        assert(::write(master,frame.constData(),frame.size())==frame.size());
        for (int i=0;i<50 && vals.size()<3;++i) {
            QCoreApplication::processEvents();
            QThread::msleep(2);
        }
        assert(vals[1]==700./1023. && vals[2]==1.);
        e.closeSerial(); ::close(master);::close(slave);
        std::cout<<"USB: filtro, centralização, inversão, contagem, troca de perfil e pseudoterminal OK\n";
    }
};
int main(int argc,char**argv) {QCoreApplication app(argc,argv);MidiTest::run();}
