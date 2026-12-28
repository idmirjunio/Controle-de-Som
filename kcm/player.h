// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QObject>
#include <QJsonObject>

class Player final : public QObject {
    Q_OBJECT
public:
    explicit Player(QObject *parent = nullptr);
    ~Player() override;
    void start();
    void configure(QJsonObject opts);
    QJsonObject state() const;
    QString command(QString op, QJsonObject args);
    void executeMidi(QString action);
    void wheel(QString port, QString key, int value);
Q_SIGNALS:
    void changed();
    void notice(QString text);
    void midiCompleted(QString title);
    void edited(QJsonObject opts);
private:
    friend class PlayerTest;
    class Engine;
    Engine *d;
};
