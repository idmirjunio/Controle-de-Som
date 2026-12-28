// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QObject>
#include <QJsonObject>
#include <memory>

class Midi final : public QObject {
    Q_OBJECT
public:
    explicit Midi(QObject *parent=nullptr);
    ~Midi() override;
    void start();
    void configure(QJsonObject config, QJsonObject opts, QJsonObject profile);
    void sync(QJsonObject config, QJsonObject opts, QJsonObject profile);
    QJsonObject state() const;
    QString command(QString op, QJsonObject args = {});
    void takeover(int id, double value);
    void feedback(int id, double volume, bool muted);
    void setOutput(QString output);
    void lights(QJsonObject youtubeState);
    void stop();
Q_SIGNALS:
    void changed();
    void notice(QString text);
    void action(QString action, int value);
    void level(int id, double value);
    void mute(int id);
    void wheel(QString port, QString key, int value);
    void edited(QJsonObject config, QJsonObject opts, QJsonObject profile);
    void usbCount(int n);
private Q_SLOTS:
    void prepareSleep(bool asleep);
private:
    struct Engine;
    std::unique_ptr<Engine> e;
    friend class MidiTest;
};
