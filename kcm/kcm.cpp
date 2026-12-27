// SPDX-License-Identifier: GPL-3.0-or-later
#include <KQuickConfigModule>
#include <QQuickItem>
#include <QQuickWindow>
#include <KPluginFactory>
#include <QJsonObject>
#include <QJsonDocument>
#include <QLocalSocket>
#include <QTimer>
#include <QStandardPaths>
#include <QProcess>

class SomModule final: public KQuickConfigModule {
    Q_OBJECT
    Q_PROPERTY(QVariantMap dataModel READ dataModel NOTIFY dataChanged)
    Q_PROPERTY(int page READ page NOTIFY pageChanged)
    Q_PROPERTY(bool connected READ connected NOTIFY dataChanged)
    Q_PROPERTY(QString message READ message NOTIFY messageChanged)
public:
    SomModule(QObject *parent,const KPluginMetaData &meta,const QVariantList &args)
        :KQuickConfigModule(parent,meta){
        setButtons(NoAdditionalButton);
        setSupportsInstantApply(true);
        activate(args);
        connect(this,&KAbstractConfigModule::activationRequested,this,&SomModule::activate);
        retry.setSingleShot(true);
        connect(&retry,&QTimer::timeout,this,&SomModule::open);
        connect(&socket,&QLocalSocket::connected,this,[this]{send("listen",{});});
        connect(&socket,&QLocalSocket::readyRead,this,[this]{
            while(socket.canReadLine()){
                auto packet=QJsonDocument::fromJson(socket.readLine()).object();
                if(packet.contains("notice")){msg=packet["notice"].toString();Q_EMIT messageChanged();}
                if(packet.contains("state")){
                    auto next=packet["state"].toObject();
                    if(!packet.value("delta").toBool())model.clear();
                    for(auto i=next.begin();i!=next.end();++i)model[i.key()]=i.value().toVariant();
                    Q_EMIT dataChanged();
                }
                if(packet.contains("hide") && mainUi() && mainUi()->isVisible() && mainUi()->window() && mainUi()->window()->isActive())mainUi()->window()->showMinimized();
            }
        });
        auto reconnect=[this]{model.clear();Q_EMIT dataChanged();retry.start(1500);};
        connect(&socket,&QLocalSocket::disconnected,this,reconnect);
        connect(&socket,&QLocalSocket::errorOccurred,this,reconnect);
        open();
    }
    ~SomModule() override{socket.disconnect(this);socket.abort();}
    QVariantMap dataModel()const{return model;}
    int page()const{return tab;}
    QString message()const{return msg;}
    bool connected()const{return !model.isEmpty();}
    Q_INVOKABLE void send(QString op,QVariantMap args){
        if(socket.state()!=QLocalSocket::ConnectedState)return;
        auto packet=QJsonObject{{"op",op},{"args",QJsonObject::fromVariantMap(args)}};
        socket.write(QJsonDocument(packet).toJson(QJsonDocument::Compact)+'\n');
    }
    Q_INVOKABLE void restart(){
        if(!qEnvironmentVariableIsSet("SOM31_TEST"))QProcess::startDetached("systemctl",{"--user","start","som31-controle.service"});
        retry.start(300);
    }
Q_SIGNALS:
    void dataChanged();
    void pageChanged();
    void messageChanged();
private:
    void open(){
        if(socket.state()==QLocalSocket::UnconnectedState)
            socket.connectToServer(QStandardPaths::writableLocation(QStandardPaths::RuntimeLocation)+"/som31/controle.sock");
    }
    void activate(const QVariantList &args){
        if(args.isEmpty())return;
        int i=QStringList{"mixer","eq","midi","wheels","youtube"}.indexOf(args.first().toString());
        if(i>=0){tab=i;Q_EMIT pageChanged();}
    }
    QLocalSocket socket;
    QTimer retry;
    QVariantMap model;
    int tab=0;
    QString msg;
};
K_PLUGIN_CLASS_WITH_JSON(SomModule,"kcm_som31.json")
#include "kcm.moc"
