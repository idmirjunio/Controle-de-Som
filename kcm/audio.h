// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QObject>
#include <QJsonArray>
#include <QJsonObject>
#include <memory>
class Audio : public QObject {
    Q_OBJECT
public:
    Audio();
    ~Audio();
    void start();
    void remember(QJsonArray channels);
    void configure(QJsonArray channels, bool adopt=false, bool devices=false);
    void control(QString action,double volume);
    QString defaultOutput() const;
    QJsonObject levels() const;
    QJsonArray devices() const;
    QStringList apps() const;
    bool online=false;
signals:
    void updated();
    void outputChanged(QString name, QString title, QString serial, QStringList channels);
    void multi(bool value);
    void notice(QString text);
    void live(int id,double value,bool mute);
private:
    struct Engine;
    std::unique_ptr<Engine> e;
};
