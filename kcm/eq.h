// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QObject>
#include <QJsonArray>
#include <QJsonObject>
#include <memory>

// Sole writer of the DSP configuration. The internal filters
// update their own fields in the same pages (see som31.c and estereo.c).
class Equalizer final : public QObject {
    Q_OBJECT
public:
    explicit Equalizer(QObject *parent = nullptr);
    ~Equalizer() override;
    static bool initializePanels();
    void start();
    QJsonObject state() const;
    QString command(QString op, QJsonObject args = {});
    void setBindings(QJsonArray channels);
    void setMultichannel(bool active);
    void setDevice(QString name, QString title, QString serial, QStringList channels);

Q_SIGNALS:
    void changed();
    void notice(QString message);
    void bindingChanged(int id, QJsonObject binding);

private:
    struct Impl;
    std::unique_ptr<Impl> d;
};
