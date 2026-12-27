// SPDX-License-Identifier: GPL-3.0-or-later
// Preserve the existing precise-volume login preference, then replace this
// one-shot helper with the same version-aware launcher used by the KDE menu.
#include <QCoreApplication>
#include <QFile>
#include <QSaveFile>
#include <QDir>
#include <QJsonDocument>
#include <QJsonObject>
#include <unistd.h>

static bool prepareVolume(const QString &filename) {
    QFile input(filename);
    if (!input.open(QIODevice::ReadOnly)) return false;
    const auto original = input.readAll();
    const auto parsed = QJsonDocument::fromJson(original);
    if (!parsed.isObject()) return false;
    auto config = parsed.object();
    if (config.contains("plugins") && !config.value("plugins").isObject()) return false;
    auto plugins = config.value("plugins").toObject();
    auto volume = plugins.value("precise-volume").toObject();
    if (volume.value("enabled").toBool() && volume.value("savedVolume").toInt()==30) return true;
    volume["enabled"]=true;
    volume["savedVolume"]=30;
    plugins["precise-volume"]=volume;
    config["plugins"]=plugins;
    QSaveFile output(filename);
    if (!output.open(QIODevice::WriteOnly) || !output.setPermissions(input.permissions())) return false;
    auto content=QJsonDocument(config).toJson();
    return output.write(content)==content.size() && output.commit();
}

int main(int argc,char **argv) {
    QCoreApplication application(argc,argv);
    const auto home=QDir::homePath();
    const auto config=home+"/.var/app/com.github.th_ch.youtube_music/config/YouTube Music/config.json";
    if (!prepareVolume(config)) qWarning("Não foi possível definir o volume inicial. Mantendo os ajustes existentes.");
    QByteArray launcher=QFile::encodeName(home+"/.local/lib/som31/iniciar-youtube");
    argv[0]=launcher.data();
    execv(argv[0],argv);
    return 1;
}
