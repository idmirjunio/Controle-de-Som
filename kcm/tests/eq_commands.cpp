// SPDX-License-Identifier: GPL-3.0-or-later
#include "../eq.h"
#include <QCoreApplication>
#include <QFile>
#include <QJsonDocument>
#include <QTemporaryDir>
#include <QDebug>
#include <cstring>

using Object=QJsonObject;
using Array=QJsonArray;
#define CHECK(test) do { if (!(test)) qFatal("Check '%s' failed at line %d", #test,__LINE__); } while(0)

int main(int argc, char **argv)
{
    QCoreApplication app(argc,argv);
    QTemporaryDir dir;
    CHECK(dir.isValid());
    const auto page=dir.filePath("panel");
    CHECK(qputenv("SOM31_PANEL",page.toUtf8()));
    CHECK(qputenv("SOM31_CONFIG",dir.path().toUtf8()));
    CHECK(Equalizer::initializePanels());
    QFile file(page);
    CHECK(file.open(QIODevice::ReadWrite));
    auto *mem=file.map(0,4096);
    CHECK(mem);
    {
        Equalizer eq;
        eq.start();
        auto command=[&](QString op,Object a={}) {
            auto failure=eq.command(op,a);
            if (!failure.isEmpty()) qFatal("%s: %s",qPrintable(op),qPrintable(failure));
        };
        auto state=[&]() {return QJsonValue(eq.state());};
        auto channel=[&](int index) {return state()["profile"]["channels"][index];};
        auto renameArgs=[&](QString name) {
            const auto s=state();
            return Object{{"mapKey",s["mapKey"]},{"position",s["positions"][s["selected"].toInt()]},{"value",name}};
        };
        CHECK(state()["online"]==false);
        eq.setDevice("teste","Teste","",{"front-left","front-right","front-center","lfe"});
        CHECK(state()["layout"]=="3.1");
        CHECK(!eq.command("output",{{"value",1}}).isEmpty());
        CHECK(state()["key"]=="musica");
        eq.setMultichannel(true);
        CHECK(mem[56]==1);
        eq.setMultichannel(false);
        CHECK(mem[56]==0);
        command("watch",{{"on",true}});
        CHECK(state()["plot"]["curve"].toArray().size()==256);
        if (argc==2) {
            QFile snap(QString::fromLocal8Bit(argv[1]));
            CHECK(snap.open(QIODevice::WriteOnly));
            snap.write(QJsonDocument(eq.state()).toJson());
        }
        command("link",{{"value",true}});
        command("band",{{"band",1},{"field","gain"},{"value",2}});
        CHECK(channel(0)["bands"][1]["gain"]==2 && channel(1)["bands"][1]["gain"]==2);
        command("channel",{{"field","cut"},{"value",75}});
        CHECK(channel(3)["cut"]==75);
        command("tie",{{"value",false}});
        command("channel",{{"field","cut"},{"value",115}});
        CHECK(channel(3)["cut"]==75 && channel(0)["cut"]==115);
        CHECK(!eq.command("channel",{{"field","cut"},{"value",360}}).isEmpty());
        CHECK(channel(0)["cut"]==115);
        // Each 3.1 channel has gain, delay and eleven biquads after the four route flags.
        auto checkSolo = [&](int selected) {
            for (int i = 0; i < 4; ++i) {
                double gain;
                std::memcpy(&gain, mem + 64 + (4 + i * 57) * sizeof(double), sizeof(gain));
                CHECK((gain != 0.) == (selected < 0 || selected == i));
            }
        };
        command("solo",{{"value",true}});
        checkSolo(0);
        CHECK(state()["solo"]==0);
        command("select",{{"value",3}});
        CHECK(state()["solo"]==3);
        checkSolo(3);
        const QByteArray beforeRename(reinterpret_cast<const char *>(mem),4096);
        command("rename",renameArgs("  Sub da sala  "));
        CHECK(state()["names"][3]=="Sub da sala" && state()["positions"][3]=="LFE");
        CHECK(!std::memcmp(mem,beforeRename.constData(),4096));
        command("rename",renameArgs(" "));
        CHECK(state()["names"][3]=="Subwoofer");
        command("leave");
        CHECK(state()["solo"]==-1);
        checkSolo(-1);
        command("copy",{{"value",2}});
        CHECK(channel(2)["bands"].toArray().size()==9);
        CHECK(channel(2)["bands"][0]["freq"]==25);
        CHECK(!eq.command("clone",{}).isEmpty());
        CHECK(!eq.command("mode",{{"value",1}}).isEmpty());
        CHECK(channel(0)["cut"]==115);
        command("route",{{"action","silent:0"},{"value",127}});
        CHECK(channel(0)["mute"]==true);
        command("route",{{"action","level:0"},{"value",64}});
        CHECK(channel(0)["level"]==50);
        CHECK(!eq.command("route",{{"action","mode:0"},{"value",127}}).isEmpty());
        CHECK(state()["key"]=="musica");
        CHECK(channel(0)["mute"]==true);
        const Object fixed{{"id",6},{"knob_type","detented"},{"eq_binding",Object{{"hz",250},{"outputs",Array{1}}}}};
        const Object tone{{"id",4},{"knob_type","detented"},{"eq_binding",Object{{"scope","tone"},{"category",0},{"outputs",Array{0,1}},
                         {"auto",true},{"adaptive",true},{"freq",85},{"q",.7},{"profiles",Object{}}}}};
        eq.setBindings({fixed,tone});
        CHECK(state()["gains"]["4"]["max"]==1);
        CHECK(state()["gains"]["6"]["db"]==2);
        command("gain",{{"id",6},{"db",-9}});
        CHECK(channel(1)["bands"][1]["gain"]==-9 && channel(0)["bands"][1]["gain"]==-9);
        int id=-1;
        QObject::connect(&eq,&Equalizer::bindingChanged,[&](int n,Object b){
            id=n; CHECK(b.value("profiles")["musica"]["gain"]==1);
        });
        command("gain",{{"id",4},{"db",6}});
        CHECK(id==4 && state()["gains"]["4"]["db"]==1);
        const auto exportFile=dir.filePath("teste.json");
        command("export",{{"path",exportFile}});
        command("restore");
        CHECK(channel(0)["cut"]==120 && state()["gains"]["6"]["db"]==0);
        command("import",{{"path",exportFile}});
        CHECK(channel(0)["cut"]==115 && state()["gains"]["6"]["db"]==-9);
        eq.setDevice("fone","Fone","",{"front-left","front-right"});
        command("select",{{"value",0}});
        CHECK(state()["output"]==1 && state()["key"]=="verde" && channel(0)["bands"].toArray().size()==11);
        CHECK(state()["gains"]["4"]["available"]==true);
        command("flip",{{"side",0},{"value",true}});
        command("band",{{"band",0},{"field","gain"},{"value",-7}});
        command("copy",{{"value",1}});
        command("rename",renameArgs("Monitor E"));
        const auto stale=renameArgs("Nome de outra saída");
        eq.setDevice("fone2","Fone 2","",{"front-left","front-right"});
        CHECK(!eq.command("rename",stale).isEmpty() && state()["names"][0]=="Esquerda");
        eq.setDevice("outro","Outro","",{"aux0","aux1"});
        command("select",{{"value",1}});
        CHECK(state()["key"]=="verde" && channel(1)["bands"][0]["gain"]==-7);
        const QStringList aux{"aux0","aux1","aux2","aux3"};
        eq.setDevice("placa","AUX","",aux);
        CHECK(state()["layout"]=="multi" && state()["positions"][3]=="AUX3");
        CHECK(state()["names"][3]=="AUX3" && channel(3)["bands"].toArray().size()==11);
        command("select",{{"value",3}});
        CHECK(!eq.command("rename",renameArgs(QString(81,'a'))).isEmpty());
        CHECK(!eq.command("rename",renameArgs("A\nB")).isEmpty());
        command("rename",renameArgs("Retorno DJ"));
        command("band",{{"band",10},{"field","gain"},{"value",-6}});
        CHECK(channel(0)["bands"][10]["gain"]==0);
        command("copy",{{"value",2}});
        CHECK(channel(2)["bands"][10]["gain"]==-6);
        CHECK(state()["names"][2]=="AUX2" && state()["names"][3]=="Retorno DJ");
        command("export",{{"path",exportFile}});
        command("rename",renameArgs(""));
        CHECK(state()["names"][3]=="AUX3");
        command("restore");
        CHECK(channel(3)["bands"][10]["gain"]==0);
        command("import",{{"path",exportFile}});
        CHECK(channel(3)["bands"][10]["gain"]==-6 && state()["names"][3]=="Retorno DJ");
        eq.setDevice("outra","AUX","",aux);
        CHECK(channel(3)["bands"][10]["gain"]==0 && state()["names"][3]=="AUX3");
        eq.setDevice("placa","Mono","",{"mono"});
        CHECK(state()["names"].toArray().size()==1 && state()["names"][0]=="Mono");
        CHECK(!eq.command("link",{{"value",true}}).isEmpty());
        CHECK(!eq.command("select",{{"value",1}}).isEmpty());
        eq.setDevice("placa","Inválido","",{"aux0","aux0"});
        CHECK(state()["layout"]=="");
        eq.setDevice("placa","Inválido","",{"unknown"});
        CHECK(state()["layout"]=="");
        QStringList many;
        for (int i=0; i<32; ++i) many.append("aux"+QString::number(i));
        eq.setDevice("placa","32 canais","",many);
        eq.setBindings({Object{{"id",7},{"knob_type","detented"},{"eq_binding",Object{{"hz",1000},{"outputs",Array{31}}}}}});
        command("gain",{{"id",7},{"db",-8}});
        CHECK(channel(31)["bands"][5]["gain"]==-8 && channel(3)["bands"][5]["gain"]==0);
        command("save");
    }
    {
        Equalizer next;
        next.start();
        next.setDevice("placa","Renomeada","",{"aux0","aux1","aux2","aux3"});
        CHECK(next.state().value("profile")["channels"][3]["bands"][10]["gain"]==-6);
        CHECK(next.state().value("names")[3]=="Retorno DJ");
        next.setDevice("fone","Fone","",{"front-left","front-right"});
        CHECK(next.state().value("names")[0]=="Monitor E");
        CHECK(next.state().value("profile")["channels"][1]["bands"][0]["gain"]==-7);
    }
    qInfo("Profiles, validation, routes, bindings, solo cleanup, import, export and restart OK.");
}
