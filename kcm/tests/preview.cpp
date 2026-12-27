// SPDX-License-Identifier: GPL-3.0-or-later
#include <QApplication>
#include <QQuickWindow>
#include <QQuickItem>
#include <QTimer>
#include <KQuickConfigModule>
#include <KQuickConfigModuleLoader>
#include <KPluginMetaData>
#include <QDir>
int main(int argc,char **argv) {
    QApplication app(argc,argv);
    QIcon::setThemeName("breeze");
    auto md=KPluginMetaData::findPluginById("plasma/kcms/systemsettings","kcm_som31");
    if(!md.isValid()){qCritical("Plugin not found");return 2;}
    QQuickWindow window;
    auto result=KQuickConfigModuleLoader::loadModule(md,&app,{"mixer"});
    if(!result){qCritical()<<result.errorString;return 3;}
    auto *kcm=result.plugin;
    auto *item=kcm->mainUi();
    if(!item){qCritical()<<kcm->errorString();return 4;}
    item->setParentItem(window.contentItem());
    int w=qEnvironmentVariableIntValue("PREVIEW_WIDTH");
    window.resize(w?w:946,744);
    item->setSize(window.size());
    window.show();
    QTimer timer;
    int index=0;
    QStringList pages{"mixer","eq","midi","wheels","youtube"};
    QObject::connect(&timer,&QTimer::timeout,&app,[&]{
        if(!kcm->property("connected").toBool()){app.exit(5);return;}
        QString path=qEnvironmentVariable("SHOTS")+"/"+pages[index]+".png";
        if(!window.grabWindow().save(path)){app.exit(6);return;}
        if(++index>=pages.size()){app.quit();return;}
        kcm->activationRequested({pages[index]});
    });
    timer.start(650);
    int rc=app.exec();
    item->setParentItem(nullptr);
    delete kcm;
    return rc;
}
