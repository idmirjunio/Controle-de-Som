// SPDX-License-Identifier: GPL-3.0-or-later
// Bancada isolada, reproduzindo respostas da API do Pear Desktop apenas em memória.
#include "../player.cpp"
#include <QCoreApplication>
#include <QTemporaryDir>
#include <QEventLoop>
#include <QTcpServer>
#include <QWebSocketServer>
#include <cassert>
#include <sys/stat.h>

using Obj = QJsonObject;
using Arr = QJsonArray;
static void until(const std::function<bool()> &ok) {
    QElapsedTimer t;
    t.start();
    while (!ok()) {
        QCoreApplication::processEvents(QEventLoop::AllEvents, 10);
        if (t.elapsed()>3000) qFatal("Tempo esgotado");
    }
}

class Basic : public QObject {
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface","org.mpris.MediaPlayer2.Player")
    Q_PROPERTY(QString PlaybackStatus READ status)
    Q_PROPERTY(QVariantMap Metadata READ metadata)
    Q_PROPERTY(qlonglong Position READ position)
public:
    QString status() const {return "Playing";}
    QVariantMap metadata() const {
        return {{"xesam:title","Teste básico"},{"xesam:artist",QStringList{"Artista"}},
                {"mpris:length",qlonglong(100000000)}};
    }
    qlonglong position() const {return 17000000;}
    int toggles = 0;
    qlonglong delta = 0;
public Q_SLOTS:
    void PlayPause(){ ++toggles; }
    void Seek(qlonglong offset){delta=offset;}
};

struct Mock : QObject {
    QTcpServer http;
    QWebSocketServer ws{"Teste",QWebSocketServer::NonSecureMode};
    QList<QPair<QString,Obj>> requests;
    QString reaction = "INDIFFERENT";
    bool revoked = false;
    Mock() {
        assert(http.listen(QHostAddress::LocalHost,0));
        connect(&ws,&QWebSocketServer::newConnection,this,[this]{
            auto socket=ws.nextPendingConnection();
            assert(QUrlQuery(socket->requestUrl()).queryItemValue("token")=="test-key");
            socket->sendTextMessage(R"({"song":{"title":"Teste","artist":"Banda","songDuration":332},"isPlaying":true,"position":42,"shuffle":true,"repeat":"ONE"})");
            connect(socket,&QWebSocket::disconnected,socket,&QObject::deleteLater);
        });
        connect(&http,&QTcpServer::newConnection,this,[this]{
            auto c = http.nextPendingConnection();
            connect(c,&QTcpSocket::disconnected,c,&QObject::deleteLater);
            connect(c,&QTcpSocket::readyRead,this,[this,c]{
                QByteArray input=c->peek(65536);
                int end=input.indexOf("\r\n\r\n");
                if (end<0) return;
                auto lines=input.left(end).split('\n');
                if (input.toLower().contains("upgrade: websocket")) {
                    c->disconnect(this);
                    ws.handleConnection(c);
                    return;
                }
                int n=0;
                for (auto line:lines) if(line.toLower().startsWith("content-length:"))
                    n=line.mid(15).trimmed().toInt();
                if (input.size()<end+4+n) return;
                c->read(end+4+n);
                const auto route=lines.first().split(' ')[1];
                auto body=QJsonDocument::fromJson(input.mid(end+4,n)).object();
                int status=200;
                Obj data;
                if (route.startsWith("/auth/")) {
                    assert(!input.contains("Authorization:"));
                    data["accessToken"]="test-key";
                } else {
                    assert(input.contains("Bearer test-key"));
                    if (revoked) status=403;
                    const QString key=QString::fromLatin1(route.mid(8));
                    if (lines.first().startsWith("POST")) requests.append({key,body});
                    if (key=="som31") {
                        const QString kind=body["kind"].toString();
                        data["ok"]=true;
                        if (kind=="status") {
                            data["version"]=1;
                            data["scratch"]="pronto";
                            data["playlists"]=Arr{Obj{{"name","full"},{"id","ID_TEST"}}};
                        } else if (kind=="like" || kind=="dislike") {
                            reaction=reaction==kind.toUpper() ? "INDIFFERENT" : kind.toUpper();
                            data["target"]=reaction;
                        }
                    } else if (key=="song") data={{"title","Teste"},{"artist","Banda"},{"isPaused",false}};
                    else if (key=="volume") data["state"]=99;
                    else if (key=="repeat-mode") data["mode"]="ONE";
                    else if (key=="like-state") data["state"]=reaction;
                    else if (key=="fullscreen") data["state"]=false;
                }
                auto bytes=QJsonDocument(data).toJson(QJsonDocument::Compact);
                c->write("HTTP/1.1 "+QByteArray::number(status)+" Test\r\nContent-Type: application/json\r\nContent-Length: "+
                    QByteArray::number(bytes.size())+"\r\nConnection: close\r\n\r\n"+bytes);
                c->disconnectFromHost();
            });
        });
    }
};

class PlayerTest {
public:
    static void run() {
        assert(qEnvironmentVariableIsSet("SOM31_PLAYER_FAKE_SESSION"));
        QTemporaryDir tmp;
        assert(tmp.isValid());
        qputenv("SOM31_CONFIG",tmp.path().toUtf8());
        qputenv("HOME",tmp.path().toUtf8());
        assert(QDir(tmp.path()).mkdir("mixer"));
        Obj opts{{"controllers",Obj{{"main",Obj{{"enabled",true},{"wheels",Obj{{"enabled",true},{"debounce",0}}}}}}},
                 {"bindings",Obj{{"yt:playlist:full",Arr{7,"note",0}}}}};
        Basic basic;
        auto bus=QDBusConnection::sessionBus();
        assert(bus.registerService(service));
        assert(bus.registerObject(path,&basic,QDBusConnection::ExportAllProperties|QDBusConnection::ExportAllSlots));
        Mock server;
        Player p;
        auto &e=*p.d;
        e.port=server.http.serverPort();
        p.configure(opts);
        p.start();
        until([&]{return e.basic;});
        assert(e.info["title"]=="Teste básico" && e.info["position"]==17 && e.info["playing"].toBool());
        QStringList notifications;
        QObject::connect(&p,&Player::midiCompleted,[&](const QString &title){ notifications.append(title); });
        p.executeMidi("yt:toggle");
        assert(p.command("execute",{{"action","yt:back5"}}).isEmpty());
        p.executeMidi("yt:back30");
        until([&]{return basic.toggles==1 && basic.delta==-30000000 && !e.sending;});
        assert(notifications==QStringList({"Reproduzir / pausar","Voltar 30 s"}));
        assert(e.token.isEmpty());
        // Bancada em porta efêmera. Não consultar nem modificar o player da sessão.
        e.probing=true;
        e.authorize();
        until([&]{return !e.pairing;});
        e.probeResult(true);
        until([&]{return e.online && e.info["bridge"].toBool() && e.info["position"]==42;});
        assert(e.info["repeat"]=="ONE" && e.info["shuffle"].toBool());
        assert(e.playlists["yt:playlist:full"].toObject()["id"]=="ID_TEST");
        assert(!QJsonDocument(p.state()).toJson().contains("test-key"));
        struct stat st{};
        assert(!stat(e.privatePath.toLocal8Bit().constData(),&st) && (st.st_mode&0777)==0600);
        qInfo("OK · MPRIS, autorização, WebSocket, biblioteca, token privado");
        for (const auto &key : actions) {
            if (key=="raise") continue;
            p.executeMidi("yt:"+key);
            until([&]{return !e.sending && e.queue.isEmpty();});
        }
        assert(server.requests.contains({"toggle-play",{}}));
        assert(server.requests.contains({"volume",{{"volume",100}}}));
        assert(server.requests.contains({"volume",{{"volume",94}}}));
        assert(server.requests.contains({"go-back",{{"seconds",30}}}));
        assert(server.requests.contains({"go-forward",{{"seconds",10}}}));
        assert(server.requests.contains({"switch-repeat",{{"iteration",2}}}));
        assert(server.requests.contains({"seek-to",{{"seconds",0}}}));
        assert(server.requests.contains({"fullscreen",{{"state",true}}}));
        p.executeMidi("yt:dislike");
        until([&]{return !e.sending;});
        assert(e.phase("yt:dislike")==0);
        p.executeMidi("yt:dislike");
        until([&]{return !e.sending;});
        assert(e.info["reaction"]=="INDIFFERENT");
        p.executeMidi("yt:playlist:full");
        until([&]{return !e.playlistBusy;});
        assert(server.requests.constLast().second["id"]=="ID_TEST");
        assert(notifications.last()=="Playlist · full");
        assert(p.command("playlist",{{"name","Teste"},{"id","https://music.youtube.com/playlist?list=AB_123"}}).isEmpty());
        assert(!p.command("playlist",{{"name","Teste"},{"id","https://music.youtube.com/?x=1"}}).isEmpty());
        assert(p.command("led",{{"action","dev:select:sink:fone:"},{"states",Arr{Arr{1,2},Arr{0,2}}}}).isEmpty());
        assert(p.command("led",{{"action","yt:repeat"},{"states",Arr{Arr{2,.5},Arr{1,2},Arr{0,2}}}}).isEmpty());
        assert(p.command("removePlaylist",{{"action","yt:playlist:full"}}).isEmpty());
        assert(!e.opts["bindings"].toObject().contains("yt:playlist:full"));
        qInfo("OK · comandos, avaliação, playlists, LEDs");
        p.wheel("main","wheel:0:touch",127);
        for (int i=0;i<10000;i++) p.wheel("main","wheel:0:top",1);
        until([&]{return e.progress=="Scratch";});
        assert(server.requests.constLast().second["amount"].toDouble()==.5);
        p.wheel("main","wheel:0:touch",0);
        until([&]{return e.progress==waiting;});
        assert(server.requests.constLast().second["kind"]=="release");
        p.wheel("main","wheel:1:edge",127);
        until([&]{return e.progress=="Pitch bend";});
        assert(server.requests.constLast().second["amount"].toDouble()<0);
        assert(p.command("wheel",{{"key","bend"},{"value",200}}).isEmpty());
        assert(!p.command("wheel",{{"key","bend"},{"value",201}}).isEmpty());
        Gesture gesture;
        for(int i=0;i<4;++i) gesture.feed("main:1","edge",63,wheelOptions(e.opts,"main"),i);
        assert(gesture.poll(25)["amount"]==2.);
        const auto confirmed=notifications.size();
        server.revoked=true;
        p.executeMidi("yt:toggle");
        until([&]{return e.token.isEmpty() && !e.sending;});
        assert(notifications.size()==confirmed);
        assert(!e.online && !readObject(e.privatePath).contains("token"));
        assert(basic.toggles==1);
        p.executeMidi("yt:toggle");
        until([&]{return basic.toggles==2;});
        qInfo("OK · scratch, 10 mil giros, soltura, pitch bend, revogação sem duplicar ação");
    }
};
#include "player_test.moc"
int main(int argc,char **argv) {
    QCoreApplication app(argc,argv);
    PlayerTest::run();
}
