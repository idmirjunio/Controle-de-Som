// SPDX-License-Identifier: GPL-3.0-or-later
// Cliente assíncrono da API local do Pear Desktop. Nunca publica a credencial
// no estado compartilhado com o KCM, nas notificações ou nos logs.
#include "player.h"

#include <QDBusConnection>
#include <QDBusArgument>
#include <QDBusPendingReply>
#include <QDBusServiceWatcher>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QMap>
#include <QNetworkAccessManager>
#include <QNetworkProxy>
#include <QNetworkReply>
#include <QProcess>
#include <QQueue>
#include <QRegularExpression>
#include <QSaveFile>
#include <QTcpSocket>
#include <QTimer>
#include <QUrlQuery>
#include <QUuid>
#include <QWebSocket>
#include <cmath>
#include <functional>

namespace {
const QString service("org.mpris.MediaPlayer2.YoutubeMusic");
const QString path("/org/mpris/MediaPlayer2");
const QString iface("org.mpris.MediaPlayer2.Player");
const QString appId("com.github.th_ch.youtube_music");
const QString host("127.0.0.1");
const QStringList modes{"NONE", "ALL", "ONE"};
const QJsonObject actionLabels{
    {"toggle","Reproduzir / pausar"},{"play","Reproduzir"},{"pause","Pausar"},
    {"next","Próxima faixa"},{"previous","Faixa anterior"},{"restart","Reiniciar faixa"},
    {"shuffle","Embaralhar fila"},{"repeat","Alternar repetição"},{"all","Repetir fila"},
    {"one","Repetir faixa"},{"none","Desativar repetição"},{"mute","Ativar / desativar som"},
    {"up","Aumentar volume interno"},{"down","Diminuir volume interno"},
    {"raise","Mostrar janela"},{"fullscreen","Alternar tela cheia"},
    {"like","Curtir / remover curtida"},{"dislike","Não gostei / remover avaliação"},
    {"back","Voltar"},{"forward","Avançar"},{"back5","Voltar 5 s"},{"forward5","Avançar 5 s"},
    {"back10","Voltar 10 s"},{"forward10","Avançar 10 s"},{"back30","Voltar 30 s"},{"forward30","Avançar 30 s"}
};
const QStringList actions = actionLabels.keys();
const QJsonObject emptyState{{"playlist",""},{"reaction",""},{"bridge",false},{"scratch",""},
    {"library",QJsonArray()},{"fullscreen",false},{"title",""},{"artist",""},{"duration",0},
    {"position",0},{"playing",false},{"shuffle",false},{"muted",false},{"repeat","NONE"}};
const QString permissionError("Não foi possível salvar a autorização local do YouTube Music.");
const QString waiting("Em repouso");

QJsonObject readObject(const QString &fileName)
{
    QFile file(fileName);
    if (!file.open(QIODevice::ReadOnly) || file.size() > 8388608) return {};
    return QJsonDocument::fromJson(file.readAll()).object();
}

int jump(const QString &key, int step)
{
    const int len = key.startsWith("back") ? 4 : key.startsWith("forward") ? 7 : 0;
    if (!len) return 0;
    return (len == 4 ? -1 : 1) * (key.size() == len ? step : key.mid(len).toInt());
}

bool validListId(const QString &id)
{
    static const QRegularExpression re(R"(^[a-zA-Z0-9_-]{2,160}$)");
    return re.match(id).hasMatch();
}

int seconds(QJsonValue value)
{
    return int(qBound(0., value.toVariant().toDouble(), 2147483647.));
}

QJsonObject wheelOptions(const QJsonObject &opts, const QString &uid)
{
    return opts.value("controllers")[uid]["wheels"].toObject();
}

struct Gesture {
    QString owner, lastSide;
    QMap<QString, QPair<qint64,bool>> pending;
    qint64 touched = 0, last = 0, sent = -1000;
    double delta = 0, bend = 0;
    bool release = false, active = false;

    void reset()
    {
        const bool sendRelease = active || release;
        *this = {};
        release = sendRelease;
    }

    void feed(const QString &source, const QString &kind, int value,
              const QJsonObject &opt, qint64 now)
    {
        if (kind == "touch") {
            if (!opt["scratch"].toBool(true)) return;
            const bool down = value > 0;
            if (down == (owner == source)) pending.remove(source);
            else if (!pending.contains(source))
                pending.insert(source, {now + opt["debounce"].toInt(16), down});
            return;
        }
        const int mode = opt["encoding"].toInt();
        int step = (mode == 1 ? value - 64 : value == 64 ? 0 :
                    value < 64 ? value : mode == 2 ? 64 - value : value - 128);
        if (std::abs(step) <= opt["noise"].toInt()) return;
        if (opt["invert"].toBool()) step = -step;
        const double speed = source == lastSide ? qMax(0., 1. - (now-last)/55.) : 0;
        const double amount = step * opt["sensitivity"].toDouble(1.) *
            (1. + opt["acceleration"].toDouble(.45) * speed * speed);
        last = now;
        lastSide = source;
        if (owner == source || pending.value(source).second) {
            if (owner.isEmpty() || owner == source) delta = qBound(-.5, delta + amount * .013, .5);
        } else if (owner.isEmpty() && kind == "edge" && opt["pitch"].toBool(true)) {
            const double maxBend = qBound(.01, opt["bend"].toDouble(12.) / 100., 2.);
            bend = qBound(-maxBend, bend + amount * .024, maxBend);
        }
    }

    QJsonObject poll(qint64 now)
    {
        QString first;
        qint64 firstWhen = 0;
        for (auto i = pending.cbegin(); i != pending.cend(); ++i) {
            if (i->first <= now && (first.isEmpty() || i->first < firstWhen)) {
                first = i.key();
                firstWhen = i->first;
            }
        }
        while (!first.isEmpty()) {
            const bool down = pending.take(first).second;
            if (down && owner.isEmpty()) {
                owner = first;
                touched = now;
                active = false;
                bend = 0;
            } else if (!down && owner == first) reset();
            first.clear();
            for (auto i = pending.cbegin(); i != pending.cend(); ++i)
                if (i->first <= now) { first = i.key(); break; }
        }
        if (!owner.isEmpty() && now - qMax(last,touched) > 4000) reset();
        if (release) {
            release = false;
            return {{"kind","release"},{"amount",0}};
        }
        if (now - sent < 22) return {};
        const bool touch = !owner.isEmpty();
        if (touch ? (active && !delta && now - sent < 140) : !bend) return {};
        sent = now;
        active = true;
        double amount = touch ? std::exchange(delta,0.) : std::exchange(bend,0.);
        return {{"kind",touch ? "scratch" : "bend"},{"amount",std::round(amount * 1e5) / 1e5}};
    }
};
} // namespace

class Player::Engine final : public QObject {
public:
    explicit Engine(Player *parent) : QObject(parent), q(parent)
    {
        clock.start();
        const auto root = qEnvironmentVariable("SOM31_CONFIG", QDir::homePath()+"/.config/som31");
        privatePath = root + "/mixer/youtube-local.json";
        auto auth = readObject(privatePath);
        client = auth["client"].toString();
        token = auth["token"].toString();
        pending = !client.isEmpty() && token.isEmpty() && auth["pending"].toBool(true);
        if (client.isEmpty()) client = "Controle-de-Som-" + QUuid::createUuid().toString(QUuid::Id128);
        net.setProxy(QNetworkProxy::NoProxy);
        net.setRedirectPolicy(QNetworkRequest::ManualRedirectPolicy);
        ws.setProxy(QNetworkProxy::NoProxy);
        ws.setMaxAllowedIncomingMessageSize(4*1024*1024);
        ws.setMaxAllowedIncomingFrameSize(4*1024*1024);
        connect(&ws, &QWebSocket::textMessageReceived, this, [this](const QString &text) {
            if (online) {
                applyEvent(QJsonDocument::fromJson(text.toUtf8()).object());
                publish();
            }
        });
        connect(&ws, &QWebSocket::connected, this, [this] {
            wsOpening.stop();
            ping.start(12000);
            publish();
        });
        connect(&ws, &QWebSocket::disconnected, this, [this] {
            ping.stop();
            pingDeadline.stop();
            wsOpening.stop();
            // A API HTTP continua útil quando o plugin não oferece WebSocket.
            publish();
        });
        wsOpening.setSingleShot(true);
        pingDeadline.setSingleShot(true);
        connect(&wsOpening,&QTimer::timeout,&ws,&QWebSocket::abort);
        connect(&pingDeadline,&QTimer::timeout,&ws,&QWebSocket::abort);
        connect(&ping,&QTimer::timeout,this,[this]{ ws.ping(); pingDeadline.start(5000); });
        connect(&ws,&QWebSocket::pong,this,[this]{ pingDeadline.stop(); });
        connect(&refresh,&QTimer::timeout,this,[this]{ update(); });
        wheelTick.setTimerType(Qt::PreciseTimer);
        connect(&wheelTick,&QTimer::timeout,this,[this]{ pollWheel(); });
        wheelIdle.setSingleShot(true);
        connect(&wheelIdle,&QTimer::timeout,this,[this]{
            if (gesture.owner.isEmpty() && !wheelBusy) { progress = waiting; publish(); }
        });
        flashTick.setSingleShot(true);
        connect(&flashTick,&QTimer::timeout,this,[this]{ publish(); });
        published = emptyState;
        published["status"] = "Verificando conexão…";
    }

    ~Engine() override
    {
        // Não deixar sockets emitirem callbacks durante a destruição.
        ws.disconnect(this);
        ws.abort();
        for (auto reply : net.findChildren<QNetworkReply*>()) reply->disconnect(this);
    }

    Player *q;
    quint16 port = 26538;
    QString endpoint() const { return host + ":" + QString::number(port); }
    QJsonObject opts, settings, playlists, info = emptyState, published;
    QElapsedTimer clock;
    QTimer refresh, ping, pingDeadline, wsOpening, flashTick, wheelTick, wheelIdle;
    QNetworkAccessManager net;
    QWebSocket ws;
    QDBusServiceWatcher watcher;
    QString client, token, privatePath, problem, lastAction, progress = waiting;
    bool pending = false, pairing = false, online = false, basic = false, probing = false;
    bool querying = false, playlistBusy = false, sending = false, wheelBusy = false;
    bool started = false, requestedPair = false;
    qint64 starting = 0, nextProbe = 0, nextBridge = 0, nextWs = 0, nextGrant = 0;
    int generation = 0;
    QMap<QString,qint64> flashes;
    struct Request {
        QString action;
        qint64 when;
        bool midi;
    };
    QQueue<Request> queue;
    QString midiTitle;
    Gesture gesture;
    using Reply = std::function<void(int,QJsonObject)>;

    void configure(const QJsonObject &o)
    {
        if (opts == o && !settings.isEmpty()) return;
        const auto oldControllers = opts["controllers"].toObject();
        const auto ports = oldControllers.keys();
        for (const auto &uid : ports) {
            if (wheelOptions(opts,uid) != wheelOptions(o,uid) ||
                !o["controllers"][uid]["enabled"].toBool(true)) {
                releaseWheel(uid);
            }
        }
        opts = o;
        settings = o["youtube"].toObject();
        if (!settings.contains("seconds")) settings["seconds"] = 10;
        if (!settings.contains("volume")) settings["volume"] = 5;
        if (!settings.contains("playlists")) {
            settings["playlists"] = QJsonObject{{"yt:playlist:full",
                QJsonObject{{"name","full"},{"id",""},{"shuffle",true}}}};
        }
        playlists = settings["playlists"].toObject();
        publish();
    }

    void save()
    {
        settings["playlists"] = playlists;
        opts["youtube"] = settings;
        Q_EMIT q->edited(opts);
        publish();
    }

    bool saveAuth()
    {
        QJsonObject data{{"client",client}};
        if (!token.isEmpty()) data["token"] = token;
        else data["pending"] = pending;
        const auto bytes = QJsonDocument(data).toJson(QJsonDocument::Compact);
        QSaveFile file(privatePath);
        file.setDirectWriteFallback(false);
        return file.open(QIODevice::WriteOnly)
            && file.setPermissions(QFileDevice::ReadOwner | QFileDevice::WriteOwner)
            && file.write(bytes) == bytes.size() && file.commit();
    }

    bool grantedLate() const
    {
        const auto file = QDir::homePath()+"/.var/app/"+appId+"/config/YouTube Music/config.json";
        const auto cfg = readObject(file).value("plugins")["api-server"].toObject();
        return cfg["enabled"].toBool() && cfg["hostname"].toString() == host &&
            cfg["port"].toInt() == port && cfg["authStrategy"].toString() == "AUTH_AT_FIRST" &&
            cfg["authorizedClients"].toArray().contains(client);
    }

    int phase(const QString &action) const
    {
        QString key = action.mid(3);
        if (key == "repeat") return info["repeat"] == "ALL" ? 0 : info["repeat"] == "ONE" ? 1 : 2;
        if (key == "play" || key == "pause" || key == "toggle") return !info["playing"].toBool();
        if (key == "mute") return !info["muted"].toBool();
        if (key == "fullscreen" || key == "shuffle") return !info[key].toBool();
        if (modes.contains(key.toUpper())) return info["repeat"] != key.toUpper();
        if (key == "like" || key == "dislike") return info["reaction"] != key.toUpper();
        if (playlists.contains(action) && !info["playlist"].toString().isEmpty() &&
            playlists.value(action)["id"] == info["playlist"]) return 0;
        return !flashes.contains(action);
    }

    void publish()
    {
        QString status;
        if (pairing) status = "Autorize no YouTube Music";
        else if (online) status = ws.isValid() ? "Conectado" : "Conectado · atualização periódica";
        else if (starting) status = "Abrindo YouTube Music…";
        else if (!problem.isEmpty()) status = problem;
        else if (pending && basic) status = "Controle básico · aguardando permissão";
        else if (basic) status = token.isEmpty() ? "Controle básico" : "Controle básico · reconectando";
        else status = started ? "YouTube Music fechado" : "Verificando conexão…";
        const auto now = clock.elapsed();
        qint64 earliest = now + 1000;
        for (auto i = flashes.begin(); i != flashes.end();) {
            if (i.value() <= now) i = flashes.erase(i);
            else { earliest = qMin(earliest, i.value()); ++i; }
        }
        if (!flashes.isEmpty()) flashTick.start(int(earliest-now));
        QJsonObject data = info, phases;
        for (const auto &k : actions) phases["yt:"+k] = phase("yt:"+k);
        for (const auto &k : playlists.keys()) phases[k] = phase(k);
        data["phases"] = phases;
        auto labels = actionLabels;
        for (const auto &key : {"back","forward"})
            labels[key] = QString("%1 · salto de %2 s").arg(actionLabels[key].toString()).arg(settings["seconds"].toInt(10));
        data["labels"] = labels;
        data["lastAction"] = flashes.contains(lastAction) ? lastAction : QString();
        data["api"] = online;
        data["basic"] = basic;
        data["pairing"] = pairing;
        data["status"] = status;
        data["progress"] = progress;
        data["settings"] = settings;
        if (!ready() && (!gesture.owner.isEmpty() || !gesture.pending.isEmpty()))
            releaseWheel({});
        if (data == published) return;
        published = data;
        Q_EMIT q->changed();
    }

    void flash(const QString &action)
    {
        flashes[action] = clock.elapsed() + 260;
        lastAction = action;
        publish();
    }

    void applyEvent(const QJsonObject &msg)
    {
        if (msg.contains("song")) {
            const auto song = msg["song"].toObject();
            info["playlist"] = song["playlistId"].toString();
            info["reaction"] = "";
            info["title"] = song["title"].toString();
            info["artist"] = song["artist"].toString();
            info["duration"] = seconds(song["songDuration"]);
            info["position"] = seconds(song["elapsedSeconds"]);
            info["playing"] = !song.isEmpty() && !song["isPaused"].toBool(true);
        }
        if (msg.contains("isPlaying")) info["playing"] = msg["isPlaying"].toBool();
        if (msg.contains("position")) info["position"] = seconds(msg["position"]);
        if (modes.contains(msg["repeat"].toString())) info["repeat"] = msg["repeat"];
        for (const auto k : {"muted","shuffle"}) if (msg.contains(k)) info[k] = msg[k].toBool();
    }

    // Só a autorização usa uma rota sem credencial. O destino é fixo e não
    // seguimos redirecionamentos nem proxies configurados na sessão.
    void request(const QString &route, const QJsonValue &body, Reply done, int timeout = 1200)
    {
        const bool auth = route == "auth";
        const QString url = "http://" + endpoint() + (auth ? "/auth/" + QString::fromLatin1(
            QUrl::toPercentEncoding(client)) : "/api/v1/" + route);
        QNetworkRequest request{QUrl(url)};
        request.setTransferTimeout(timeout);
        request.setAttribute(QNetworkRequest::CookieLoadControlAttribute, QNetworkRequest::Manual);
        request.setAttribute(QNetworkRequest::CookieSaveControlAttribute, QNetworkRequest::Manual);
        if (!auth) request.setRawHeader("Authorization", "Bearer " + token.toUtf8());
        QNetworkReply *reply;
        if (body.isObject()) {
            auto payload = body.toObject();
            const auto data = payload.isEmpty() ? QByteArray() :
                QJsonDocument(payload).toJson(QJsonDocument::Compact);
            if (!payload.isEmpty()) request.setHeader(QNetworkRequest::ContentTypeHeader,"application/json");
            reply = net.post(request,data);
        } else reply = net.get(request);
        const int gen = generation;
        connect(reply, &QNetworkReply::readyRead, this, [reply] {
            if (reply->bytesAvailable() > 1024*1024) reply->abort();
        });
        connect(reply,&QNetworkReply::finished,this,[this,reply,gen,done=std::move(done),auth]{
            const auto code = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
            const auto raw = reply->isOpen() ? reply->readAll() : QByteArray();
            reply->deleteLater();
            if (gen != generation && !auth) { done(0,{}); return; }
            QJsonParseError err{};
            const auto data = raw.isEmpty() || raw == "null" ? QJsonObject() :
                QJsonDocument::fromJson(raw,&err).object();
            if (code == 401 || code == 403) {
                if (!auth) lost(true);
                done(code,{});
            } else if (reply->error() != QNetworkReply::NoError || err.error != QJsonParseError::NoError)
                done(0,{});
            else done(code,data);
        });
    }

    void lost(bool denied = false)
    {
        ++generation;
        online = false;
        ws.abort();
        info = emptyState;
        gesture = {};
        progress = waiting;
        net.clearConnectionCache();
        nextProbe = clock.elapsed() + 3000;
        if (denied) {
            token.clear();
            pending = false;
            problem = "Autorize novamente";
            if (!saveAuth()) Q_EMIT q->notice(permissionError);
        }
        publish();
    }

    void authorize()
    {
        if (online || pairing) return;
        requestedPair = false;
        pairing = pending = true;
        problem.clear();
        if (!saveAuth()) {
            pending = pairing = false;
            problem = permissionError;
            publish();
            return;
        }
        publish();
        request("auth",QJsonObject(),[this](int code,QJsonObject obj) {
            pairing = false;
            const auto received = obj["accessToken"].toString();
            if (code == 200 && !received.isEmpty() && !received.contains('\n') && !received.contains('\r')) {
                token = received;
                pending = false;
                problem.clear();
            } else if (code == 401 || code == 403 || code == 200) {
                pending = false;
                problem = "Acesso recusado";
            } else {
                problem = "Controle básico · verifique a permissão";
            }
            if (!saveAuth()) Q_EMIT q->notice(permissionError);
            nextProbe = 0;
            update();
        },180000);
    }

    void probeResult(bool valid)
    {
        probing = false;
        if (!valid) {
            if (online) lost();
            if (requestedPair) {
                requestedPair = false;
                problem = "Abra o YouTube Music com o servidor local ativo";
                Q_EMIT q->notice(problem);
            }
            publish();
            return;
        }
        if (requestedPair || (pending && nextGrant <= clock.elapsed() && grantedLate())) {
            nextGrant = clock.elapsed() + 30000;
            authorize();
        } else if (!token.isEmpty() && !online) {
            request("song",{},[this](int code,QJsonObject song){
                if (code != 200 && code != 204) return;
                online = true;
                problem.clear();
                applyEvent({{"song",song}});
                nextBridge = 0;
                nextWs = 0;
                nextProbe = clock.elapsed() + 5000;
                pollApi();
                publish();
            });
        }
    }

    void checkOwner()
    {
        // Uma sondagem sem credenciais evita iniciar um subprocesso quando o
        // servidor não está em execução. Confirme o proprietário antes do HTTP.
        if (probing || pairing) return;
        probing = true;
        nextProbe = clock.elapsed() + 5000;
        auto tcp = new QTcpSocket(this);
        tcp->setProxy(QNetworkProxy::NoProxy);
        connect(tcp,&QTcpSocket::errorOccurred,this,[this,tcp] {
            tcp->disconnect(this);
            tcp->deleteLater();
            probeResult(false);
        });
        connect(tcp,&QTcpSocket::connected,this,[this,tcp] {
            tcp->disconnect(this);
            tcp->abort();
            tcp->deleteLater();
            auto ss = new QProcess(this);
            connect(ss,&QProcess::errorOccurred,this,[this,ss](QProcess::ProcessError err){
                if (err == QProcess::FailedToStart) { ss->deleteLater(); probeResult(false); }
            });
            connect(ss,&QProcess::finished,this,[this,ss](int code, QProcess::ExitStatus exit){
                bool owner = false;
                const auto lines = QString::fromUtf8(ss->readAllStandardOutput()).split('\n');
                if (!code && exit == QProcess::NormalExit)
                    for (auto &line : lines) {
                        const auto fields = line.simplified().split(' ');
                        if (fields.value(3) == endpoint() && line.contains("\"youtube-music\""))
                            owner = true;
                    }
                ss->deleteLater();
                probeResult(owner);
            });
            ss->start("/usr/bin/ss", {"-H","-lntp","sport = :"+QString::number(port)});
            QTimer::singleShot(1000,ss,[ss]{ if(ss->state()!=QProcess::NotRunning) ss->kill(); });
        });
        tcp->connectToHost(QHostAddress::LocalHost, port);
        QTimer::singleShot(1200,tcp,[this,tcp]{
            if (tcp->state()==QTcpSocket::ConnectingState) {
                tcp->disconnect(this);
                tcp->abort();
                tcp->deleteLater();
                probeResult(false);
            }
        });
    }

    void library(const QJsonArray &array)
    {
        QJsonArray safe;
        for (const QJsonValue item : array) {
            const QString name = item["name"].toString().left(120);
            const QString id = item["id"].toString();
            if (!name.isEmpty() && validListId(id))
                safe.append(QJsonObject{{"name",name},{"id",id}});
        }
        info["library"] = safe;
        bool updated = false;
        for (const auto &action : playlists.keys()) {
            auto item = playlists[action].toObject();
            if (!item["id"].toString().isEmpty()) continue;
            QStringList matches;
            for (const QJsonValue v : safe)
                if (!v["name"].toString().compare(item["name"].toString(),Qt::CaseInsensitive))
                    matches.append(v["id"].toString());
            if (matches.size() == 1) {
                item["id"] = matches.constFirst();
                playlists[action] = item;
                updated = true;
            }
        }
        if (updated) save();
    }

    void pollApi()
    {
        const auto now = clock.elapsed();
        if (ws.state() == QAbstractSocket::UnconnectedState && now >= nextWs) {
            nextWs = now + 5000;
            QUrl url("ws://"+endpoint()+"/api/v1/ws");
            url.setQuery("token=" + QString::fromLatin1(QUrl::toPercentEncoding(token)));
            ws.open(url);
            wsOpening.start(1200);
        }
        if (!ws.isValid()) {
            request("song",{},[this](int code,QJsonObject data) {
                if (!online || ws.isValid()) return;
                if (code == 200 || code == 204) { applyEvent({{"song",data}}); publish(); }
                else if (!code) lost();
            });
            request("repeat-mode",{},[this](int code,QJsonObject data){
                if (code==200 && !ws.isValid()) { applyEvent({{"repeat",data["mode"]}}); publish(); }
            });
            request("shuffle",{},[this](int code,QJsonObject data){
                if (code==200 && !ws.isValid()) { applyEvent({{"shuffle",data["state"]}}); publish(); }
            });
        }
        request("like-state",{},[this](int code,QJsonObject data){
            if (code == 200) { info["reaction"] = data["state"].toString(); publish(); }
        });
        if (now < nextBridge) return;
        nextBridge = now + 4000;
        request("fullscreen",{},[this](int code,QJsonObject data) {
            if (code==200) { info["fullscreen"] = data["state"].toBool(); publish(); }
        });
        request("som31",QJsonObject{{"kind","status"}},[this](int code,QJsonObject data) {
            info["bridge"] = code==200 && data["version"].toInt() == 1;
            info["scratch"] = data["scratch"].toString();
            library(data["playlists"].toArray());
            publish();
        });
    }

    void queryBasic()
    {
        if (querying) return;
        querying = true;
        auto msg = QDBusMessage::createMethodCall(service,path,"org.freedesktop.DBus.Properties","GetAll");
        msg.setAutoStartService(false);
        msg << iface;
        auto call = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(msg,600),this);
        connect(call,&QDBusPendingCallWatcher::finished,this,[this,call]{
            const QDBusPendingReply<QVariantMap> reply = *call;
            call->deleteLater();
            querying = false;
            basic = !reply.isError();
            if (basic && (!online || info["title"].toString().isEmpty())) {
                const auto data = reply.value();
                const auto meta = qdbus_cast<QVariantMap>(data["Metadata"]);
                info["title"] = meta["xesam:title"].toString();
                info["artist"] = meta["xesam:artist"].toStringList().join(", ");
                info["duration"] = int(meta["mpris:length"].toLongLong()/1000000);
                info["position"] = int(data["Position"].toLongLong()/1000000);
                info["playing"] = data["PlaybackStatus"].toString()=="Playing";
                info["shuffle"] = data["Shuffle"].toBool();
                const QString mode = data["LoopStatus"].toString();
                info["repeat"] = mode=="Track" ? "ONE" : mode=="Playlist" ? "ALL" : "NONE";
            } else if (!basic && !online) info = emptyState;
            if (starting && info["playing"].toBool()) starting = 0;
            if (starting && (online || basic) && !info["title"].toString().isEmpty()) {
                starting = 0;
                enqueue("yt:play");
            }
            publish();
        });
    }

    void update()
    {
        const auto now = clock.elapsed();
        if (starting && now >= starting) {
            starting = 0;
            Q_EMIT q->notice("Escolha uma faixa no YouTube Music para iniciar.");
        }
        if (!started || basic || starting || (online && info["title"].toString().isEmpty()))
            queryBasic();
        if (!pairing && (requestedPair || ((!token.isEmpty() || pending) && now>=nextProbe)))
            checkOwner();
        if (online) pollApi();
        started = true;
        refresh.start(starting ? 700 : (online || basic) ? 1500 : 5000);
        publish();
    }

    void start()
    {
        if (started) return;
        watcher.setConnection(QDBusConnection::sessionBus());
        watcher.setWatchMode(QDBusServiceWatcher::WatchForOwnerChange);
        watcher.addWatchedService(service);
        connect(&watcher,&QDBusServiceWatcher::serviceOwnerChanged,this,
                [this](const QString &,const QString &oldOwner,const QString &newOwner) {
            if (!oldOwner.isEmpty()) {
                basic = false;
                lost();
            }
            if (!newOwner.isEmpty()) {
                problem.clear();
                nextProbe = 0;
                queryBasic();
                update();
                QTimer::singleShot(900,this,[this]{ queryBasic(); update(); });
            }
        });
        update();
    }

    void complete(const QString &key = {},const QString &error = {})
    {
        if (!error.isEmpty()) Q_EMIT q->notice(error);
        else {
            if (!key.isEmpty()) flash("yt:"+key);
            if (!midiTitle.isEmpty()) Q_EMIT q->midiCompleted(midiTitle);
        }
        midiTitle.clear();
        sending = false;
        QTimer::singleShot(0,this,[this]{ drain(); });
        if (basic && !online) QTimer::singleShot(100,this,[this]{queryBasic();});
    }

    void failure(int code)
    {
        if (!code && online) lost();
        complete({},code==401 || code==403 ? "Autorize a conexão novamente."
            : "O YouTube Music não confirmou a ação.");
    }

    void launch()
    {
        const auto launcher = QDir::homePath()+"/.local/lib/som31/iniciar-youtube";
        QStringList cmd{"--user","--quiet","--collect","--"};
        if (QFileInfo(launcher).isExecutable()) cmd << launcher;
        else cmd << "/usr/bin/flatpak" << "run" << appId;
        if (!QProcess::startDetached("/usr/bin/systemd-run",cmd)) {
            complete({},"Não foi possível iniciar o YouTube Music.");
            return;
        }
        if (!midiTitle.isEmpty()) midiTitle = "Abrindo o player";
        starting = clock.elapsed()+30000;
        problem.clear();
        complete();
        update();
    }

    void viaMpris(const QString &key,int delta)
    {
        static const QMap<QString,QString> methods{{"toggle","PlayPause"},{"play","Play"},
            {"pause","Pause"},{"next","Next"},{"previous","Previous"},{"raise","Raise"}};
        const bool seek = delta || key == "restart";
        const auto method = seek ? QString("Seek") : methods.value(key);
        if (method.isEmpty()) {
            complete({},"Conecte o plugin do YouTube Music para usar esta ação.");
            return;
        }
        auto msg = QDBusMessage::createMethodCall(service,path,
            key=="raise" ? QString("org.mpris.MediaPlayer2") : iface,method);
        msg.setAutoStartService(false);
        if (seek) msg << qint64(delta ? delta : -info["position"].toInt()) * 1000000;
        auto call = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(msg,800),this);
        connect(call,&QDBusPendingCallWatcher::finished,this,[this,call,key]{
            call->deleteLater();
            if (call->isError()) complete({},"O YouTube Music não confirmou a ação.");
            else complete(key);
        });
    }

    void playlist(const QString &action, bool midi)
    {
        if (!online || !info["bridge"].toBool()) {
            Q_EMIT q->notice("Abra o YouTube Music pelo atalho com a extensão para iniciar playlists.");
            return;
        }
        if (playlistBusy) {
            Q_EMIT q->notice("Aguarde a playlist anterior abrir.");
            return;
        }
        playlistBusy = true;
        auto payload = playlists[action].toObject();
        payload["kind"] = "playlist";
        request("som31", payload,[this,action,midi,name=payload["name"].toString()](int code,QJsonObject reply){
            playlistBusy = false;
            if (code == 200 && reply["ok"].toBool()) {
                flash(action);
                if (midi) Q_EMIT q->midiCompleted("Playlist · "+name);
                return;
            }
            const QMap<QString,QString> errors{{"missing","Abra a playlist na biblioteca ou informe o link."},
                {"duplicate","Há nomes iguais. Escolha a playlist pelo link."},
                {"button","Não encontrei o botão de reprodução da playlist."}};
            Q_EMIT q->notice(errors.value(reply["error"].toString(),"Não foi possível iniciar a playlist."));
        },9000);
    }

    void confirmReaction(QString key,QString expected,int retries = 7)
    {
        if (!retries || !online) {
            complete({},"O YouTube Music não confirmou a avaliação.");
            return;
        }
        QTimer::singleShot(85,this,[this,key,expected,retries]{
            if (!online) { failure(0); return; }
            request("like-state",{},[this,key,expected,retries](int code,QJsonObject obj){
                if (code != 200) { failure(code); return; }
                if (obj["state"] != expected) { confirmReaction(key,expected,retries-1); return; }
                info["reaction"] = expected;
                QString text = expected=="LIKE" ? "Curtida adicionada" :
                    expected=="DISLIKE" ? "Marcado como “Não gostei”" :
                    key=="like" ? "Curtida removida" : "“Não gostei” removido";
                if (!midiTitle.isEmpty()) midiTitle = text;
                Q_EMIT q->notice("YouTube Music  ·  "+text);
                complete(key);
            });
        });
    }

    void interact(QString key)
    {
        request("like-state",{},[this,key](int code,QJsonObject obj){
            if (code != 200) { failure(code); return; }
            const auto before = obj["state"].toString();
            if (before.isEmpty()) {
                complete({},"Selecione uma faixa no YouTube Music para avaliar.");
                return;
            }
            const bool bridge = info["bridge"].toBool();
            const bool remove = before == key.toUpper();
            if (!bridge && remove) {
                complete({},"Abra o YouTube Music com a extensão para remover a avaliação.");
                return;
            }
            const auto expected = remove ? QStringLiteral("INDIFFERENT") : key.toUpper();
            request(bridge ? "som31" : key,bridge ? QJsonObject{{"kind",key}} : QJsonObject(),
                [this,bridge,key,expected](int c,QJsonObject data){
                if ((c != 200 && c != 204) || (bridge && !data.contains("target"))) failure(c);
                else confirmReaction(key,expected);
            });
        });
    }

    void postAction(const QString &key,const QString &route, QJsonObject payload = {})
    {
        request(route, payload, [this,key](int code,QJsonObject) {
            // Não repetir por MPRIS uma ação já transmitida pela API.
            if (code!=200 && code!=204) { failure(code); return; }
            if (key=="fullscreen") info["fullscreen"] = !info["fullscreen"].toBool();
            complete(key);
        });
    }

    void send(const QString &key,int delta)
    {
        if (delta) postAction(key,delta < 0 ? "go-back" : "go-forward",{{"seconds",std::abs(delta)}});
        else if (key=="restart") postAction(key,"seek-to",{{"seconds",0}});
        else if (key=="up" || key=="down") {
            request("volume",{},[this,key](int code,QJsonObject data){
                if (code!=200 || !data["state"].isDouble()) {failure(code); return;}
                const auto vol = qRound(data["state"].toDouble());
                const auto step = settings["volume"].toInt(5);
                postAction(key,"volume",{{"volume",qBound(0,vol+(key=="up" ? step : -step),100)}});
            });
        } else if (key=="fullscreen") {
            request("fullscreen",{},[this,key](int code,QJsonObject data){
                if (code!=200 || !data["state"].isBool()) {failure(code); return;}
                info["fullscreen"] = data["state"].toBool();
                postAction(key,key,{{"state",!data["state"].toBool()}});
            });
        } else if (key=="repeat") postAction(key,"switch-repeat",{{"iteration",1}});
        else if (modes.contains(key.toUpper())) {
            request("repeat-mode",{},[this,key](int code,QJsonObject data){
                const int current = modes.indexOf(data["mode"].toString());
                if (code!=200 || current<0) {failure(code); return;}
                const int count = (modes.indexOf(key.toUpper()) - current + 3) % 3;
                if (count) postAction(key,"switch-repeat",{{"iteration",count}});
                else complete(key);
            });
        } else if (key=="like" || key=="dislike") interact(key);
        else postAction(key, key=="toggle" ? "toggle-play" : key=="mute" ? "toggle-mute" : key);
    }

    void drain()
    {
        if (sending) return;
        while (!queue.isEmpty()) {
            const auto [action,when,midi] = queue.dequeue();
            if (clock.elapsed()-when>3000) continue;
            const auto key = action.mid(3);
            const bool play = key=="toggle" || key=="play";
            if (starting && play) continue;
            if (key=="pause") starting = 0;
            const int delta = jump(key, settings["seconds"].toInt(10));
            midiTitle = midi ? published["labels"][key].toString() : QString();
            sending = true;
            if (online && key!="raise") send(key,delta);
            else if (basic) viaMpris(key,delta);
            else if (play) launch();
            else complete({},"YouTube Music indisponível. Use PLAY para abrir.");
            break;
        }
    }

    void enqueue(const QString &action, bool midi = false)
    {
        if (action=="yt:connect") {
            if (online || pairing) return;
            requestedPair = true;
            checkOwner();
            return;
        }
        if (playlists.contains(action)) { playlist(action,midi); return; }
        if (!action.startsWith("yt:") || !actions.contains(action.mid(3))) return;
        if (queue.size() >= 32) { Q_EMIT q->notice("Aguarde o YouTube Music responder."); return; }
        queue.enqueue({action, clock.elapsed(), midi});
        drain();
    }

    bool ready() const { return online && info["bridge"].toBool() && info["playing"].toBool(); }

    void releaseWheel(const QString &uid)
    {
        if (uid.isEmpty() || gesture.owner.isEmpty() || gesture.owner.startsWith(uid+":")) {
            gesture.reset();
            pollWheel();
        } else {
            gesture.pending.remove(uid+":0");
            gesture.pending.remove(uid+":1");
        }
    }

    void wheel(const QString &uid, const QString &key,int value)
    {
        if (key=="release") { releaseWheel(uid); return; }
        const auto cfg = wheelOptions(opts,uid);
        if (!ready() || !cfg["enabled"].toBool() || !opts["controllers"][uid]["enabled"].toBool(true)) return;
        const auto pieces = key.split(':');
        if (pieces.size()!=3 || pieces.first()!="wheel") return;
        gesture.feed(uid+":"+pieces[1],pieces[2],qBound(0,value,127),cfg,clock.elapsed());
        if (!wheelTick.isActive()) wheelTick.start(5);
    }

    void pollWheel()
    {
        if (wheelBusy) return;
        const auto data = gesture.poll(clock.elapsed());
        if (data.isEmpty()) {
            if (gesture.pending.isEmpty() && gesture.owner.isEmpty() && !gesture.bend) wheelTick.stop();
            return;
        }
        if (!online) {gesture = {}; wheelTick.stop(); return;}
        const auto kind = data["kind"].toString();
        wheelBusy = true;
        request("som31",data,[this,kind](int code,QJsonObject reply) {
            wheelBusy = false;
            if (code!=200) {
                gesture = {};
                progress = "Aguardando o player";
            } else if (reply.contains("error")) progress = "Scratch indisponível";
            else progress = kind=="release" ? waiting : (kind=="bend" ? "Pitch bend" : "Scratch");
            wheelIdle.start(380);
            publish();
            if (gesture.release) pollWheel();
        },250);
    }

    QString command(const QString &op, const QJsonObject &args)
    {
        QString action = args["action"].toString();
        if (op=="execute" || op=="connect") {
            if (op=="connect") action="yt:connect";
            if (!action.startsWith("yt:") || (action!="yt:connect" && !playlists.contains(action)
                                             && !actions.contains(action.mid(3)))) return "Ação inválida.";
            enqueue(action);
            return {};
        }
        auto controllers = opts["controllers"].toObject();
        const auto uid = args["uid"].toString(opts["editing"].toString("main"));
        const auto key = args["key"].toString();
        auto value = args["value"];
        if (op=="setting") {
            if ((key!="seconds" && key!="volume") || value.toInt()<1 ||
                value.toInt()>(key=="seconds" ? 120 : 50)) return "Confira o valor.";
            settings[key] = value;
        } else if (op=="playlist" || op=="removePlaylist") {
            if (!action.isEmpty() && !playlists.contains(action)) return "Atalho inexistente.";
            if (op=="removePlaylist") {
                if (action.isEmpty()) return "Escolha um atalho.";
                playlists.remove(action);
                auto bindings = opts["bindings"].toObject();
                bindings.remove(action);
                opts["bindings"] = bindings;
                for (const auto &id : controllers.keys()) {
                    auto cfg = controllers[id].toObject();
                    for (const auto k : {"bindings","leds"}) {
                        if (!cfg.contains(k)) continue;
                        auto map = cfg[k].toObject();
                        map.remove(action);
                        cfg[k] = map;
                    }
                    controllers[id] = cfg;
                }
                opts["controllers"] = controllers;
            } else {
                auto name = args["name"].toString().trimmed();
                auto code = args["id"].toString().trimmed();
                const bool link = code.contains('?');
                if (link) code = QUrlQuery(QUrl(code)).queryItemValue("list");
                if (name.isEmpty() || name.size()>120 || ((link || !code.isEmpty()) && !validListId(code)))
                    return "Confira o nome e o link da playlist.";
                if (action.isEmpty()) action = "yt:playlist:"+QUuid::createUuid().toString(QUuid::Id128);
                playlists[action] = QJsonObject{{"name",name},{"id",code},{"shuffle",args["shuffle"].toBool(true)}};
            }
        } else {
            if (!controllers.contains(uid)) return "Selecione uma controladora.";
            auto cfg = controllers[uid].toObject();
            if (op=="wheel") {
                auto wheelOpts = cfg["wheels"].toObject();
                static const QMap<QString,QPair<double,double>> bounds{
                    {"sensitivity",{.1,4}},{"acceleration",{0,2}},{"bend",{1,200}},
                    {"debounce",{0,80}},{"noise",{0,6}},{"encoding",{0,2}} };
                if (key=="enabled" || key=="pitch" || key=="scratch" || key=="invert") {
                    if (!value.isBool()) return "Opção inválida.";
                } else if (!bounds.contains(key) || !value.isDouble() ||
                           value.toDouble()<bounds[key].first || value.toDouble()>bounds[key].second)
                    return "Resposta da roda fora dos limites.";
                wheelOpts[key] = value;
                cfg["wheels"] = wheelOpts;
                releaseWheel(uid);
            } else if (op=="wheelResponse") {
                auto wheelOpts = cfg["wheels"].toObject();
                wheelOpts["sensitivity"] = 1.;
                wheelOpts["acceleration"] = .45;
                wheelOpts["bend"] = 12;
                wheelOpts["debounce"] = 16;
                wheelOpts["noise"] = wheelOpts["encoding"] = 0;
                wheelOpts["invert"] = false;
                wheelOpts["pitch"] = true;
                wheelOpts["scratch"] = true;
                cfg["wheels"] = wheelOpts;
                releaseWheel(uid);
            } else if (op=="lights" && value.isBool()) {
                cfg["lights"] = value;
            } else if (op=="led") {
                const bool youtube = action.startsWith("yt:") && (actions.contains(action.mid(3)) || playlists.contains(action));
                const bool indicator = action=="bank:toggle" || action.startsWith("mix:profile-")
                    || (action.startsWith("dev:select:sink:") && action.endsWith(':') && !action.section(':',3,3).isEmpty());
                if (!youtube && !indicator) return "Ação desconhecida.";
                auto leds = cfg["leds"].toObject();
                if (args["reset"].toBool()) {
                    leds.remove(action);
                } else {
                    const auto states = args["states"].toArray();
                    const auto addr = args["key"].toArray();
                    if (!addr.isEmpty() && (addr.size()!=3 || addr[0].toInt(-1)<0 || addr[0].toInt()>15
                        || (addr[1]!="note" && addr[1]!="cc") || addr[2].toInt(-1)<0 || addr[2].toInt()>127))
                        return "Endereço MIDI inválido.";
                    if (states.size()!=(action=="yt:repeat" ? 3 : 2)) return "Confira os estados da luz.";
                    for (auto row : states) {
                        if (row[0].toInt(-1)<0 || row[0].toInt()>2 || row[1].toDouble()<.2 || row[1].toDouble()>8)
                            return "Confira os valores de frequência e modo.";
                    }
                    leds[action] = QJsonObject{{"key",addr.isEmpty() ? QJsonValue() : QJsonValue(addr)},
                                               {"states",states}};
                }
                cfg["leds"] = leds;
            } else return "Comando do player desconhecido.";
            controllers[uid] = cfg;
            opts["controllers"] = controllers;
        }
        save();
        return {};
    }
};

Player::Player(QObject *parent) : QObject(parent), d(new Engine(this)) {}
Player::~Player() { delete d; }
void Player::start() { d->start(); }
void Player::configure(QJsonObject opts) { d->configure(opts); }
QJsonObject Player::state() const { return d->published; }
QString Player::command(QString op, QJsonObject args) { return d->command(op,args); }
void Player::executeMidi(QString action) { d->enqueue(action,true); }
void Player::wheel(QString port,QString key,int value) { d->wheel(port,key,value); }
