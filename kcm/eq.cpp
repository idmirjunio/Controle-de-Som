// SPDX-License-Identifier: GPL-3.0-or-later
#include "eq.h"
#include <QDir>
#include <QCoreApplication>
#include <QElapsedTimer>
#include <QFileInfo>
#include <QJsonDocument>
#include <QProcess>
#include <QSaveFile>
#include <QSignalBlocker>
#include <QTimer>
#include <QUrl>
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstring>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

namespace {
using Object = QJsonObject;
using Array = QJsonArray;
using Value = QJsonValue;
constexpr double pi = 3.14159265358979323846;
constexpr int panelSize = 4096, sampleRate = 48000, toneSlots = 6;
const QStringList profiles{"musica", "verde", "rosa", "duplo"};
const QString invalid = QStringLiteral("Perfil incompleto ou com valores fora dos limites.");
const QString unavailable = QStringLiteral("Este ajuste não está disponível no perfil atual.");
const QString rejected = QStringLiteral("Ajuste inválido.");
const QStringList speakers{"Esquerda", "Direita", "Central", "Subwoofer"};

QString settingsFile()
{
    return qEnvironmentVariable("SOM31_CONFIG", QDir::homePath() + "/.config/som31") + "/perfis.json";
}

QString pagePath(int output)
{
    const auto runtime = qEnvironmentVariable("XDG_RUNTIME_DIR", "/run/user/" + QString::number(getuid()));
    const auto base = qEnvironmentVariable("SOM31_PANEL", runtime + "/som31/painel.bin");
    return output ? base + "." + profiles[output] : base;
}

// Keep existing knob assignments when importing the active legacy 3.1 profile.
QString bindingKey(const Object &data, int output)
{
    return output ? profiles[output] : data["surroundBinding"].toString();
}

Object profileAt(const Object &data, int index)
{
    return index == 0 ? data["surround"].toObject() : data["stereo"][profiles[index]].toObject();
}

void putProfile(Object &data, int index, const Object &profile)
{
    if (index == 0) {
        data["surround"] = profile;
    } else {
        auto stereo = data.value("stereo").toObject();
        stereo[profiles[index]] = profile;
        data["stereo"] = stereo;
    }
}

Array defaultBands(int index, bool stereo)
{
    Array out;
    if (stereo) {
        for (double f : {31.5, 63.})
            out.append(Object{{"freq",f}, {"gain",0}, {"q",1.4}, {"kind",0}, {"on",true}});
    }
    for (double f : (index == 3 ? QList<double>{25,31.5,40,50,63,80,100,125}
                                : QList<double>{125,250,500,1000,2000,4000,8000,12000,16000})) {
        out.append(Object{{"freq",f}, {"gain",0}, {"q",index == 3 ? 2.5 : 1.4}, {"kind",0}, {"on",true}});
    }
    return out;
}

Object newProfile(bool stereo, bool reverse = true)
{
    Array channels;
    for (int i = 0; i < (stereo ? 2 : 4); i++) {
        Object c{{"level",100}, {"delay",0}, {"mute",false}, {"invert",false},
                 {"bypass",false}, {"bands",defaultBands(i,stereo)}};
        if (!stereo) c["cut"] = 120;
        channels.append(c);
    }
    Object p{{"link",false}, {"channels",channels}};
    if (stereo) p["flip"] = Array{false,reverse};
    else p["tie"] = true;
    return p;
}

void addStereo(Object &d)
{
    if (d.contains("stereo")) return;
    const Object p = newProfile(true, d.value("inverted").toBool() && d.value("reverse").toBool());
    d["stereo"] = Object{{"verde",p}, {"rosa",p}, {"duplo",p}};
}

Object defaults()
{
    Object p = newProfile(false);
    Object d{{"version",2}, {"surroundBinding","musica"}, {"swap",true}, {"reverse",true},
             {"inverted",true}, {"surround",p}};
    addStereo(d);
    return d;
}

bool number(const Value &v, double low, double high)
{
    return v.isDouble() && v.toDouble() >= low && v.toDouble() <= high;
}

bool integer(const Value &v, int high)
{
    return v.toInt(-1) >= 0 && v.toInt() <= high;
}

bool validate(const Object &data)
{
    if (data["version"].toInt() != 2 || (data["surroundBinding"] != "musica" && data["surroundBinding"] != "cinema") || !data["swap"].isBool()
        || !data["reverse"].isBool() || !data["inverted"].isBool()
        || data["stereo"].toObject().size() != 3) return false;
    for (int k = 0; k < profiles.size(); ++k) {
        const Object p = profileAt(data,k);
        const bool stereo = k != 0;
        const Array channels = p["channels"].toArray();
        if (!p["link"].isBool() || channels.size() != (stereo ? 2 : 4)) return false;
        if (p.contains("tone_knobs") && !p["tone_knobs"].isArray()) return false;
        const Array tones = p["tone_knobs"].toArray();
        if (tones.size() > 128) return false;
        int counts[4]{};
        for (const Value &t : tones) {
            if (!integer(t["category"],2) || !number(t["gain"],-12,3) || !number(t["freq"],20,20000)
                || !number(t["q"],.1,16) || !t["adaptive"].isBool() || !t["auto"].isBool()
                || !t["outputs"].isArray() || t["outputs"].toArray().size() > 4) return false;
            for (const Value &i : t["outputs"].toArray())
                if (!integer(i,3) || ++counts[i.toInt()] > toneSlots) return false;
        }
        if (stereo) {
            const Array flip = p["flip"].toArray();
            if (flip.size() != 2 || !flip[0].isBool() || !flip[1].isBool()) return false;
        } else if (!p["tie"].isBool()) return false;
        for (int i = 0; i < channels.size(); i++) {
            const Object c = channels[i].toObject();
            if (!number(c["level"],0,100) || !number(c["delay"],0,100) || !c["mute"].isBool()
                || !c["invert"].isBool() || !c["bypass"].isBool()) return false;
            if (stereo && c.contains("cut")) return false;
            if (!stereo && (!number(c["cut"],60,200)
                || (p["tie"].toBool() && c["cut"] != channels[0]["cut"]))) return false;
            const Array bands = c["bands"].toArray();
            if (bands.size() != (stereo ? 11 : i == 3 ? 8 : 9)) return false;
            for (const Value &b : bands)
                if (!b["on"].isBool() || !number(b["gain"],-12,6) || !number(b["freq"],20,20000)
                    || !number(b["q"],.1,16) || !integer(b["kind"],2)) return false;
        }
        if (p["link"].toBool() && channels[0]["bands"] != channels[1]["bands"]) return false;
    }
    return true;
}

QString readFile(const QString &path, Object &result, bool *full = nullptr)
{
    QFile f(path);
    if (!QFileInfo(path).isFile()) return "Arquivo de perfil ausente.";
    if (!f.open(QIODevice::ReadOnly)) return f.errorString();
    if (f.size() > 131072) return "Arquivo de perfil muito grande.";
    auto data = QJsonDocument::fromJson(f.read(131073)).object();
    if (full) *full = data.contains("stereo");
    if (data["version"].toInt() == 1) {
        const auto legacy = data.take("profiles").toArray();
        const auto mode = data.take("mode");
        if (legacy.size() != 2 || !integer(mode,1)) return invalid;
        data["surround"] = legacy.at(mode.toInt());
        data["surroundBinding"] = mode.toInt() ? "cinema" : "musica";
        data["version"] = 2;
    }
    addStereo(data);
    if (!validate(data)) return invalid;
    result = data;
    return {};
}

QString saveFile(const QString &path, const Object &data)
{
    if (!validate(data)) return invalid;
    QSaveFile f(path);
    const QByteArray bytes = QJsonDocument(data).toJson(QJsonDocument::Compact);
    if (bytes.size() > 131072) return "Arquivo de perfil muito grande.";
    if (!f.open(QIODevice::WriteOnly) || !f.setPermissions(QFileDevice::ReadOwner | QFileDevice::WriteOwner)
        || f.write(bytes) != bytes.size() || !f.commit()) return "Falha ao salvar. " + f.errorString();
    return {};
}

Array mapping(const Object &data)
{
    Array map;
    for (int i = 0; i < 4; i++) {
        int pin = i;
        if (data[i < 2 ? "reverse" : "swap"].toBool()) pin ^= 1;
        if (data["inverted"].toBool()) pin ^= 2;
        map.append(pin);
    }
    return map;
}

Array physical(const Object &data, int output)
{
    if (!output) return {0,1,2,3};
    const Array map = mapping(data);
    Array result;
    for (int pin = (output == 2 ? 2 : 0); pin < (output == 1 ? 2 : 4); ++pin)
        for (int i = 0; i < 4; ++i)
            if (map[i].toInt() == pin) result.append(i);
    return result;
}

using Coeff = std::array<double,5>;
constexpr Coeff identity{1,0,0,0,0};
enum Shape { Peak, LowShelf, HighShelf, HighPass, LowPass, Detector };
constexpr double butterworth = 0.7071067811865475244;

Coeff biquad(int shape, double freq, double q, double gain = 0)
{
    const double w = 2*pi*freq/sampleRate, c = std::cos(w), a = std::sin(w)/(2*q);
    if (shape == Detector) return {a/(1+a),0,-a/(1+a),-2*c/(1+a),(1-a)/(1+a)};
    if (shape == HighPass || shape == LowPass) {
        const double sign = shape == HighPass ? 1 : -1;
        const double b0 = (1+sign*c)/2;
        return {b0/(1+a),-sign*2*b0/(1+a),b0/(1+a),-2*c/(1+a),(1-a)/(1+a)};
    }
    if (gain == 0) return identity;
    const double A = std::pow(10.,gain/40.);
    if (shape == Peak) {
        const double a0 = 1+a/A;
        return {(1+a*A)/a0,-2*c/a0,(1-a*A)/a0,-2*c/a0,(1-a/A)/a0};
    }
    const double r = 2*std::sqrt(A)*a, x = A+1, y = A-1;
    const double sign = shape == LowShelf ? 1 : -1;
    const double a0 = x+sign*y*c+r;
    return {A*(x-sign*y*c+r)/a0,sign*2*A*(y-sign*x*c)/a0,A*(x-sign*y*c-r)/a0,
            -sign*2*(y+sign*x*c)/a0,(x+sign*y*c-r)/a0};
}

struct Channel {
    double gain, delay;
    Coeff biquads[11];
};
struct Tone {
    float gain, mode;
    Coeff peak, detector;
};
struct Surround {
    double reserved, swap, reverse, inverted;
    Channel ch[4];
};
struct Stereo {
    double flip[2];
    Channel ch[2];
};
static_assert(sizeof(Surround)==232*8 && sizeof(Stereo)==116*8 && sizeof(Tone)==88);
static_assert(64+sizeof(Surround)+4*toneSlots*sizeof(Tone)<=4088);

struct Transfer {
    std::vector<Coeff> base, eq;
    explicit Transfer(const Object &channel, int index)
    {
        if (channel.contains("cut"))
            base.assign(2,biquad(index==3 ? LowPass : HighPass,channel["cut"].toDouble(),butterworth));
        for (const Value &b : channel["bands"].toArray()) {
            eq.push_back(b["on"].toBool() && !channel["bypass"].toBool()
                ? biquad(b["kind"].toInt(),b["freq"].toDouble(),b["q"].toDouble(),b["gain"].toDouble()) : identity);
        }
    }

    using Complex = std::complex<double>;
    static Complex z(double f) { return std::polar(1., -2*pi*f/sampleRate); }
    static double response(const std::vector<Coeff> &filters, Complex z)
    {
        const Complex square = z*z;
        Complex h = 1;
        for (const auto &b : filters)
            if (b != identity) h *= (b[0]+b[1]*z+b[2]*square)/(1.+b[3]*z+b[4]*square);
        return 20*std::log10(std::max(1e-9,std::abs(h)));
    }
    double margin() const
    {
        if (std::all_of(eq.begin(),eq.end(),[](const Coeff &b){return b==identity;})) return 0;
        static const auto grid = [] {
            std::array<Complex,1536> result{};
            for (size_t i=0; i<result.size(); ++i)
                result[i] = z(10*std::pow(2300.,double(i)/(result.size()-1)));
            return result;
        }();
        double m=0;
        for (Complex point : grid) m = std::max(m,response(eq,point));
        return m;
    }
};

Channel buildChannel(const Object &c, int index, int solo)
{
    Channel result{};
    const Transfer filters(c,index);
    auto out = std::copy(filters.base.begin(),filters.base.end(),std::begin(result.biquads));
    out = std::copy(filters.eq.begin(),filters.eq.end(),out);
    std::fill(out,std::end(result.biquads),identity);
    if (!c["mute"].toBool() && (solo < 0 || solo == index)) {
        const double level = c["level"].toDouble()/100.;
        result.gain = (c.contains("cut") ? .82 : 1.) * level*level * std::pow(10.,-filters.margin()/20.);
        if (c["invert"].toBool()) result.gain = -result.gain;
    }
    result.delay = std::nearbyint(48*c["delay"].toDouble());
    return result;
}

double toneLimit(int category, int speaker) { return category == 0 && speaker != 3 ? 1. : 3.; }
double centerFrequency(int category, int speaker)
{
    return category == 0 ? (speaker == 3 ? 85. : 150.) : (category == 1 ? 1000. : 6000.);
}

void buildTones(Tone (&tones)[toneSlots], int speaker, const Array &list)
{
    double totals[3]{};
    for (const Value &t : list)
        if (t["outputs"].toArray().contains(speaker)) totals[t["category"].toInt()] += std::max(0.,t["gain"].toDouble());
    int n = 0;
    for (const Value &t : list) {
        if (!t["outputs"].toArray().contains(speaker) || n >= toneSlots) continue;
        const int category = t["category"].toInt();
        double gain = t["gain"].toDouble();
        if (gain>0) gain *= std::min(1.,toneLimit(category,speaker)/totals[category]);
        const double f = t["auto"].toBool() ? centerFrequency(category,speaker) : t["freq"].toDouble();
        const double q = t["q"].toDouble();
        const int mode = int(t["adaptive"].toBool()) + 2*(category==0 && gain>0);
        tones[n++] = Tone{float(gain),float(mode),biquad(Peak,f,q,gain),biquad(Detector,f,q)};
    }
}

// The seq counter brackets all stores. The LADSPA callback picks up the
// complete configuration during the next block and crossfades over 40 ms.
struct Page {
    uchar *mem = nullptr;
    ino_t inode = 0;
    ~Page(){ close(); }
    void close() {
        if (mem) munmap(mem,panelSize);
        mem = nullptr;
    }
    bool open(int output, bool init)
    {
        close();
        const QByteArray path = QFile::encodeName(pagePath(output));
        int fd = ::open(path.constData(), O_RDWR|O_NOFOLLOW|O_CLOEXEC|(init ? O_CREAT : 0),0600);
        if (fd<0) return false;
        struct stat st{};
        bool ok = !fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid==getuid()
            && (init ? !ftruncate(fd,panelSize) : st.st_size==panelSize);
        if (ok) {
            auto ptr = mmap(nullptr,panelSize,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
            if (ptr != MAP_FAILED) {
                mem = static_cast<uchar *>(ptr);
                inode = st.st_ino;
                if (init) std::memset(mem+4,0,60);
            }
        }
        ::close(fd);
        return mem != nullptr;
    }
    quint32 get(int offset) const {
        return __atomic_load_n(reinterpret_cast<quint32 *>(mem+offset),__ATOMIC_ACQUIRE);
    }
    void set(int offset, quint32 value) {
        if (mem) __atomic_store_n(reinterpret_cast<quint32 *>(mem+offset),value,__ATOMIC_SEQ_CST);
    }
    void publish(const Object &data, int output, int solo)
    {
        if (!mem) return;
        const Object p = profileAt(data,output);
        const Array channels = p["channels"].toArray();
        Stereo stereo{};
        Surround surround{};
        if (output) {
            for (int i=0; i<2; ++i) {
                stereo.flip[i] = p["flip"][i].toBool();
                stereo.ch[i] = buildChannel(channels[i].toObject(),i,solo);
            }
        } else {
            surround.swap = data["swap"].toBool();
            surround.reverse = data["reverse"].toBool();
            surround.inverted = data["inverted"].toBool();
            for (int i=0; i<4; ++i) surround.ch[i] = buildChannel(channels[i].toObject(),i,solo);
        }
        const Array ids = physical(data,output);
        uchar pins[4]{255,255,255,255};
        Tone layers[4][toneSlots]{};
        for (int i=0; i<ids.size(); ++i) {
            pins[i] = ids[i].toInt();
            buildTones(layers[i],pins[i],p["tone_knobs"].toArray());
        }
        const quint32 commit = (get(0)&0x7ffffffcu)+4;
        set(0,commit-1);
        if (output) std::memcpy(mem+64,&stereo,sizeof(stereo));
        else std::memcpy(mem+64,&surround,sizeof(surround));
        std::memcpy(mem+64+(output ? sizeof(stereo) : sizeof(surround)),layers,sizeof(layers));
        std::memcpy(mem+4088,pins,sizeof(pins));
        set(0,commit);
    }
};

Object toneSetting(const Object &binding, const QString &key)
{
    const auto own = binding["profiles"][key].toObject();
    Object setting{{"gain",own.value("gain").toDouble()}};
    for (auto name : {"freq","q","auto","adaptive"})
        setting[name] = own.contains(name) ? own.value(name) : binding.value(name);
    return setting;
}

bool syncBindings(Object &data, const QMap<int,Object> &bindings, const QList<int> &order)
{
    bool changed = false;
    for (int k=0; k<profiles.size(); k++) {
        Array tones;
        for (int id : order) {
            const auto b = bindings.value(id);
            if (b["scope"] != "tone" || b["outputs"].toArray().isEmpty()) continue;
            auto t = toneSetting(b,bindingKey(data,k));
            t["outputs"] = b["outputs"];
            t["category"] = b["category"];
            tones.append(t);
        }
        auto p = profileAt(data,k);
        if (p.value("tone_knobs").toArray() == tones) continue;
        p["tone_knobs"] = tones;
        putProfile(data,k,p);
        changed = true;
    }
    return changed;
}

// Band bindings refer to frequency, including when a user edits a band in
// another profile. Linked front channels are treated as a pair.
QMap<int,int> targets(const Object &p, const Object &b)
{
    QMap<int,int> found;
    const auto channels = p["channels"].toArray();
    const auto outputs = b["outputs"].toArray();
    for (int i=0; i<channels.size(); ++i) {
        if (!outputs.contains(i) && !(i<2 && p["link"].toBool() && outputs.contains(1-i))) continue;
        const auto bands = channels[i]["bands"].toArray();
        for (int j=0; j<bands.size(); ++j) {
            if (bands[j]["freq"]==b["hz"]) {found.insert(i,j); break;}
        }
    }
    return found;
}

Object gainInfo(const Object &data, int output, const Object &b)
{
    const auto k = output;
    const Object p = profileAt(data,k);
    const auto outputs = b["outputs"].toArray();
    bool available = false, mixed = false;
    double value = 0, maximum = 6;
    Array states;
    if (b["scope"]=="tone") {
        const auto selected = toneSetting(b,bindingKey(data,k));
        const auto enabled = physical(data,output);
        maximum = 0;
        for (int i=0; i<4; ++i) {
            if (!outputs.contains(i)) continue;
            const bool active = enabled.contains(i);
            const auto limit = toneLimit(b["category"].toInt(),i);
            if (active) maximum = std::max(maximum,limit);
            const double freq = selected["auto"].toBool() ? centerFrequency(b["category"].toInt(),i) : selected["freq"].toDouble();
            states.append(Object{{"id",i},{"active",active},{"freq",freq},{"max",limit},{"adaptive",selected["adaptive"]}});
        }
        available = maximum > 0;
        if (!available) maximum=3;
        value = std::min(maximum,selected["gain"].toDouble());
    } else {
        const auto found = targets(p,b);
        for (int i=0; i<4; ++i) {
            if (!outputs.contains(i) && !found.contains(i)) continue;
            const auto c = p["channels"][i];
            const auto band = c["bands"][found.value(i,-1)];
            const double db = band["gain"].toDouble();
            if (found.contains(i)) {
                if (available && db != value) mixed = true;
                available = true;
                value = db;
            }
            states.append(Object{{"id",i},{"active",found.contains(i)},{"db",db},
                                 {"enabled",!c["bypass"].toBool() && band["on"].toBool()}});
        }
    }
    return {{"db",mixed ? 0. : value},{"min",-12},{"max",maximum},{"available",available},{"mixed",mixed},{"states",states}};
}

void setBands(Array &channels, int i, const Array &bands, bool link)
{
    auto c=channels.at(i).toObject();
    c["bands"] = bands;
    channels[i] = c;
    if (link && i<2) setBands(channels,1-i,bands,false);
}

Array catalog(const Object &data)
{
    QMap<double,Array> byFreq;
    for (int k=0; k<profiles.size(); ++k) {
        const auto channels = profileAt(data,k).value("channels").toArray();
        for (int i=0; i<channels.size(); ++i)
            for (const Value &b : channels[i]["bands"].toArray()) {
                auto &outputs = byFreq[b["freq"].toDouble()];
                if (!outputs.contains(i)) outputs.append(i);
            }
    }
    Array out;
    for (auto it=byFreq.cbegin(); it!=byFreq.cend(); ++it)
        out.append(Object{{"hz",it.key()},{"outputs",it.value()}});
    return out;
}

Object plot(const Object &channel, int index)
{
    Transfer filters(channel,index);
    if (index==3) {
        const auto protection = biquad(HighPass,60,butterworth);
        filters.base.insert(filters.base.end(),2,protection);
    }
    Array curve, base;
    constexpr int points = 256;
    for (int i=0; i<points; ++i) {
        const auto z = Transfer::z(20*std::pow(index==3 ? 17.5 : 1000., double(i)/(points-1)));
        const double db = Transfer::response(filters.base,z);
        base.append(std::round(db*100)/100.);
        curve.append(std::round((db+Transfer::response(filters.eq,z))*100)/100.);
    }
    return {{"curve",curve},{"base",base},{"margin",filters.margin()}};
}

QByteArray testTone(int index, int channels)
{
    QByteArray result(sampleRate*2*channels*sizeof(float),0);
    const double hz = index==3 ? 78 : 540;
    for (int i=0; i<sampleRate*2; ++i) {
        const double seconds = double(i)/sampleRate;
        float sample = float((index==3 ? .118 : .085)*std::sin(2*pi*hz*seconds)*std::pow(std::sin(pi*seconds*1.5),4));
        memcpy(result.data()+(channels*i+index)*sizeof(float),&sample,sizeof(float));
    }
    return result;
}
} // namespace

bool Equalizer::initializePanels()
{
    Object data=defaults();
    if (QFileInfo::exists(settingsFile())) {
        const QString error=readFile(settingsFile(),data);
        if (!error.isEmpty()) qWarning().noquote() << "Usando ajustes padrão." << error;
    }
    if (!QDir().mkpath(QFileInfo(pagePath(0)).absolutePath(), QFileDevice::ReadOwner | QFileDevice::WriteOwner | QFileDevice::ExeOwner))
        return false;
    for (int i=0; i<4; ++i) {
        Page page;
        if (!page.open(i,true)) {
            qWarning().noquote() << "Falha ao inicializar" << pagePath(i);
            return false;
        }
        page.publish(data,i,-1);
    }
    return true;
}

struct Equalizer::Impl {
    Equalizer &owner;
    Object data=defaults();
    Page pages[4];
    int output=0, selected=0, solo=-1;
    QString device, title, serial, layout;
    QProcess filter;
    QTimer deadline, retry;
    int failures=0;
    qint64 linkedSince=0;
    bool linked=false;
    QMap<int,Object> bindings;
    QList<int> order;
    QTimer meter, saveTimer, testDeadline;
    QElapsedTimer clock;
    QProcess *test=nullptr;
    quint32 lastTick=0, clips=0;
    qint64 lastActive=-1000, flash=0, lastCheck=-2000;
    bool watching=false, multi=false, hasMulti=false, valid=true;
    QString saved="Salvamento automático";
    Array levels;
    mutable Object snapshot, graph, graphChannel;
    Object profile() const { return profileAt(data,output); }
    bool online() const { return linked && pages[0].mem; }
    // Legacy files describe the wiring of two jacks. Named channels on a
    // system sink already specify their position, independently of that wiring.
    Object routedData() const {
        auto routed=data;
        for (auto key:{"swap","reverse","inverted"}) routed[key]=false;
        return routed;
    }
    explicit Impl(Equalizer &eq): owner(eq)
    {
        clock.start();
        filter.setProcessChannelMode(QProcess::ForwardedErrorChannel);
        retry.setSingleShot(true);
        QObject::connect(&retry,&QTimer::timeout,&owner,[this]{startFilter();});
        deadline.setSingleShot(true);
        QObject::connect(&deadline,&QTimer::timeout,&owner,[this]{
            filter.kill();
        });
        QObject::connect(&filter,&QProcess::readyReadStandardOutput,&owner,[this]{
            if (filter.canReadLine() && filter.readLine().trimmed()=="ready") {
                deadline.stop();
                linked=true;
                linkedSince=clock.elapsed();
                Q_EMIT owner.changed();
            }
        });
        QObject::connect(&filter,&QProcess::finished,&owner,[this]{
            deadline.stop();
            if (linked && clock.elapsed()-linkedSince>10000) failures=0;
            linked=false;
            stopTest(false);
            // A saída pode aparecer antes de o WirePlumber conseguir ligá-la.
            // Se a falha persistir, mantenha o áudio direto.
            if (failures<3) retry.start(500 << failures++);
            else Q_EMIT owner.notice("Não foi possível vincular o filtro à saída selecionada.");
            Q_EMIT owner.changed();
        });
        QObject::connect(&filter,&QProcess::errorOccurred,&owner,[this](QProcess::ProcessError error){
            if (error==QProcess::FailedToStart) {
                deadline.stop();
                Q_EMIT owner.notice("Não foi possível iniciar o filtro de áudio.");
                Q_EMIT owner.changed();
            }
        });
        saveTimer.setSingleShot(true);
        saveTimer.setInterval(280);
        testDeadline.setSingleShot(true);
        QObject::connect(&saveTimer,&QTimer::timeout,&owner,[this] {
            const auto message = save();
            if (!message.isEmpty()) Q_EMIT owner.notice(message);
            Q_EMIT owner.changed();
        });
        QObject::connect(&meter,&QTimer::timeout,&owner,[this]{poll();});
        QObject::connect(&testDeadline,&QTimer::timeout,&owner,[this]{stopTest(true);});
    }
    void start()
    {
        if (QFileInfo::exists(settingsFile())) {
            auto error=readFile(settingsFile(),data);
            valid = error.isEmpty();
            if (!valid) {
                saved = "Perfil inválido. Importe um perfil válido para recuperar.";
                Q_EMIT owner.notice(saved);
            }
        }
        poll();
        meter.start(220);
    }
    void stopFilter()
    {
        // An intentional stop (including destruction) must not publish state
        // via finished() while the session tears down its timers and clients.
        const QSignalBlocker block(filter);
        retry.stop();
        failures=0;
        deadline.stop();
        if (filter.state()!=QProcess::NotRunning) {
            filter.terminate();
            if (!filter.waitForFinished(300)) {filter.kill();filter.waitForFinished(300);}
        }
        linked=false;
    }
    void setDevice(QString name, QString description, QString id, QStringList channels)
    {
        stopTest(false);
        stopFilter();
        if (solo>=0) {solo=-1;publish();}
        device=name;
        title=description.isEmpty() ? name : description;
        serial=id;
        layout.clear();
        channels.sort();
        if (channels==QStringList{"front-left","front-right"}) layout="stereo";
        else if (channels==QStringList{"aux0","aux1"}) layout="aux";
        else if (channels==QStringList{"front-center","front-left","front-right","lfe"}) layout="3.1";
        // Reuse the existing stereo EQ bank without advertising a card profile.
        output=layout=="3.1" ? 0 : 1;
        selected=0;
        levels={};
        lastActive=-1000;
        flash=0;
        snapshot={};
        publish();
        startFilter();
    }
    void startFilter()
    {
        if (pages[output].mem && !device.isEmpty() && !layout.isEmpty() && !serial.isEmpty()) {
            lastTick=pages[output].get(8);
            clips=pages[output].get(12);
            const auto dir=qEnvironmentVariable("SOM31_ENGINE_DIR",QCoreApplication::applicationDirPath());
            deadline.start(3500);
            filter.start(dir+"/som31-filtro",{serial,layout});
        }
        Q_EMIT owner.changed();
    }
    void shutdown()
    {
        stopFilter();
        meter.stop();
        stopTest(false);
        if (solo>=0) { solo=-1; publish(); }
        if (saveTimer.isActive()) save();
        if (hasMulti) pages[0].set(56,0);
    }
    QString save()
    {
        saveTimer.stop();
        if (!valid) return invalid;
        if (!QDir().mkpath(QFileInfo(settingsFile()).absolutePath(), QFileDevice::ReadOwner | QFileDevice::WriteOwner | QFileDevice::ExeOwner))
            return "Não foi possível criar a pasta de perfis.";
        const auto error = saveFile(settingsFile(),data);
        saved = error.isEmpty() ? "Ajustes salvos" : "Falha ao salvar";
        return error;
    }
    void publish(bool all=false)
    {
        for (int i=0; i<4; ++i)
            if (all || i==output) pages[i].publish(routedData(),i,i==output ? solo : -1);
    }
    void update(bool persist, bool all=false)
    {
        snapshot = {};
        publish(all);
        if (persist && valid) {
            saved = "Salvando…";
            saveTimer.start();
        }
        Q_EMIT owner.changed();
    }
    void refreshPages()
    {
        struct stat st{};
        if (pages[0].mem && !lstat(QFile::encodeName(pagePath(0)).constData(),&st)
            && st.st_ino==pages[0].inode && st.st_size==panelSize) return;
        const bool wasOnline=pages[0].mem;
        if (test) stopTest(false);
        for (auto &p : pages) p.close();
        for (int i=0; i<4; ++i)
            if (!pages[i].open(i,false)) {
                for (auto &p : pages) p.close();
                if (wasOnline) Q_EMIT owner.changed();
                return;
            }
        if (hasMulti) pages[0].set(56,multi);
        for (auto &p : pages) p.set(60,0);
        publish(true);
        Q_EMIT owner.changed();
    }
    void poll()
    {
        const qint64 now=clock.elapsed();
        if (now-lastCheck>1000) {
            lastCheck=now;
            refreshPages();
        }
        if (!watching || !online()) return;
        auto &page=pages[output];
        const auto tick=page.get(8), peak=page.get(12);
        if (peak!=clips) { clips=peak; flash=now+1500; }
        if (tick!=lastTick) { lastTick=tick; lastActive=now; }
        const bool active=now-lastActive<280;
        const Array map=output ? Array{0,1} : Array{0,1,2,3};
        Array next;
        for (const Value &i : map) {
            float mag=0;
            if (active) memcpy(&mag,page.mem+40+i.toInt()*4,sizeof(float));
            next.append(std::round(200*std::log10(std::max(1.e-5f,mag)))/10.);
        }
        if (levels!=next || active || now<flash+100) {
            levels=next;
            Q_EMIT owner.changed();
        }
    }
    Object state() const
    {
        if (snapshot.isEmpty()) {
            const auto p=profile();
            Object gains;
            for (int id : order) gains[QString::number(id)]=gainInfo(routedData(),output,bindings.value(id));
            snapshot = {{"output",output},{"key",bindingKey(data,output)},{"profile",p},
                {"physical",physical(routedData(),output)},{"gains",gains},{"catalog",catalog(data)},
                {"inverted",data["inverted"]},{"reverse",data["reverse"]},{"swap",data["swap"]},
                {"selected",selected},{"solo",solo}};
        }
        auto result=snapshot;
        if (watching) {
            const auto c=profile().value("channels")[selected].toObject();
            if (c!=graphChannel) { graph=plot(c,selected); graphChannel=c; }
            result["plot"]=graph;
        }
        result["levels"]=levels;
        result["online"]=online();
        result["playing"]=online() && clock.elapsed()-lastActive<280;
        result["clipping"]=clock.elapsed()<flash;
        result["status"]=saved;
        result["valid"]=valid;
        result["busy"]=test!=nullptr;
        result["device"]=device;
        result["deviceTitle"]=title;
        result["layout"]=layout;
        result["pending"]=deadline.isActive() || retry.isActive() ? output : -1;
        return result;
    }

    QString startTest()
    {
        const auto c=profile().value("channels")[selected];
        if (!online() || c["mute"].toBool() || !c["level"].toDouble())
            return "Verifique a saída, o volume e o mudo desta caixa.";
        const int count=output ? 2 : 6;
        test=new QProcess(&owner);
        pages[output].set(60,1);
        pages[output].publish(routedData(),output,selected);
        QObject::connect(test,&QProcess::finished,&owner,[this](int code,QProcess::ExitStatus status) {
            stopTest(code!=0 || status!=QProcess::NormalExit);
        });
        QObject::connect(test,&QProcess::errorOccurred,&owner,[this](QProcess::ProcessError){stopTest(true);});
        testDeadline.start(5500);
        test->start("pw-play",{"--target",serial,"--properties",
            "{ node.dont-fallback=true node.dont-move=true node.name=som31.teste application.name=\"Teste de caixas\" }",
            "--raw","--format","f32","--channels",QString::number(count),"--rate","48000",
            "--channel-map",output ? "FL,FR" : "FL,FR,FC,LFE,RL,RR","-"});
        if (test) { test->write(testTone(selected,count)); test->closeWriteChannel(); }
        Q_EMIT owner.changed();
        return {};
    }
    void stopTest(bool error)
    {
        if (!test) return;
        testDeadline.stop();
        auto *proc=test;
        test=nullptr;
        QObject::disconnect(proc,nullptr,&owner,nullptr);
        if (proc->state()!=QProcess::NotRunning) proc->kill();
        proc->deleteLater();
        pages[output].set(60,0);
        publish();
        if (error) Q_EMIT owner.notice("Não foi possível testar a caixa selecionada.");
        Q_EMIT owner.changed();
    }
    QString gain(const Object &args)
    {
        const int id=args["id"].toInt(-1);
        if (!bindings.contains(id) || !args["db"].isDouble()) return rejected;
        const Object b=bindings.value(id);
        const auto info=gainInfo(routedData(),output,b);
        if (!info["available"].toBool()) return {};
        const double maximum=info["max"].toDouble();
        double db=args["db"].toDouble();
        if (db>0 && !args["manual"].toBool()) db*=maximum/6;
        db=std::nearbyint(std::clamp(db,-12.,maximum)*10)/10;
        if (b["scope"]=="tone") {
            auto next=b;
            auto settings=b["profiles"].toObject();
            const auto key=bindingKey(data,output);
            auto current=toneSetting(b,key);
            if (current.value("gain").toDouble()==db) return {};
            current["gain"]=db;
            settings[key]=current;
            next["profiles"]=settings;
            bindings[id]=next;
            syncBindings(data,bindings,order);
            update(true);
            Q_EMIT owner.bindingChanged(id,next);
        } else {
            auto p=profile();
            auto channels=p.value("channels").toArray();
            const auto found=targets(p,b);
            for (auto it=found.cbegin(); it!=found.cend(); ++it) {
                auto bands=channels.at(it.key())["bands"].toArray();
                auto band=bands.at(it.value()).toObject();
                band["gain"]=db;
                bands[it.value()]=band;
                setBands(channels,it.key(),bands,false);
            }
            p["channels"]=channels;
            if (profile()==p) return {};
            putProfile(data,output,p);
            update(true);
        }
        return {};
    }
};

Equalizer::Equalizer(QObject *parent): QObject(parent),d(std::make_unique<Impl>(*this)) {}
Equalizer::~Equalizer() { d->shutdown(); }
void Equalizer::start() { d->start(); }
Object Equalizer::state() const { return d->state(); }

void Equalizer::setDevice(QString name, QString title, QString serial, QStringList channels)
{
    d->setDevice(name,title,serial,channels);
}

void Equalizer::setMultichannel(bool active)
{
    d->hasMulti=true;
    d->multi=active;
    d->pages[0].set(56,active);
}

void Equalizer::setBindings(Array channels)
{
    QList<int> order;
    QMap<int,Object> bindings;
    for (const Value &ch : channels) {
        const int id=ch["id"].toInt(ch["index"].toInt(-1));
        if (id<0 || ch["knob_type"]!="detented" || bindings.contains(id)) continue;
        order.append(id);
        bindings[id]=ch["eq_binding"].toObject();
    }
    auto next=d->data;
    const bool updated=syncBindings(next,bindings,order);
    if (updated && !validate(next)) {
        Q_EMIT notice("Verifique os controles de faixa. O limite é de seis por caixa.");
        return;
    }
    if (!updated && d->bindings==bindings && d->order==order) return;
    d->bindings=bindings;
    d->order=order;
    d->snapshot={};
    if (updated) {
        d->data=next;
        if (d->test) d->stopTest(false);
        d->update(true,true);
    } else Q_EMIT changed();
}

QString Equalizer::command(QString op, Object args)
{
    if (op=="watch" || op=="leave") {
        d->watching=op=="watch" && args.value("on").toBool(true);
        const int period = d->watching ? 65 : 220;
        if (d->meter.interval() != period) d->meter.setInterval(period);
        if (!d->watching) {
            d->stopTest(false);
            if (d->solo>=0) { d->solo=-1; d->update(false); }
        } else {
            d->poll();
            Q_EMIT changed();
        }
        return {};
    }
    if (op=="stopTest") {d->stopTest(false); return {};}
    if (d->test) return "Aguarde o fim do teste.";
    const Value value=args.value("value");
    const int idx=d->selected;
    const bool stereo=d->output!=0;
    if (op=="gain") return d->gain(args);
    if (op=="test") return d->startTest();
    if (op=="save") {
        auto error=d->save();
        Q_EMIT changed();
        return error;
    }
    if (op=="export" || op=="import") {
        auto path=args.value("path").toString();
        if (path.startsWith("file:")) path=QUrl(path).toLocalFile();
        if (!QDir::isAbsolutePath(path)) return "Escolha um arquivo local.";
        if (op=="export") {
            if (!path.endsWith(".json",Qt::CaseInsensitive)) path += ".json";
            return saveFile(path,d->data);
        }
        Object imported;
        bool full=false;
        if (auto error=readFile(path,imported,&full); !error.isEmpty()) return error;
        auto next=d->data;
        next["surround"]=imported.value("surround");
        next["surroundBinding"]=imported.value("surroundBinding");
        if (full) {
            for (int k=1; k<profiles.size(); ++k) {
                auto p=profileAt(imported,k);
                p["flip"]=profileAt(next,k).value("flip");
                putProfile(next,k,p);
            }
        }
        syncBindings(next,d->bindings,d->order);
        if (!validate(next)) return invalid;
        d->data=next;
        d->valid=true;
        d->solo=-1;
        d->update(true,true);
        return {};
    }

    auto next=d->data;
    const int k=d->output;
    auto p=d->profile();
    auto channels=p.value("channels").toArray();
    auto channel=channels.at(idx).toObject();
    auto bands=channel.value("bands").toArray();

    if (op=="route") {
        const auto action=args.value("action").toString();
        const auto type=action.section(':',0,0), tail=action.section(':',1,1);
        bool ok=false;
        const int i=tail.toInt(&ok);
        if (!ok || i<0) return rejected;
        if (i>=channels.size()) return {};
        auto target=channels.at(i).toObject();
        if (type=="level" && number(value,0,127)) target["level"]=std::round(value.toDouble()*100/127.);
        else if (type=="silent") target["mute"]=!target.value("mute").toBool();
        else return rejected;
        channels[i]=target;
    } else if (op=="select") {
        if (!integer(value,channels.size()-1)) return rejected;
        d->selected=value.toInt();
        if (d->solo>=0) d->solo=d->selected;
        d->snapshot={};
        if (d->solo>=0) d->publish();
        Q_EMIT changed();
        return {};
    } else if (op=="solo" && value.isBool()) {
        d->solo=value.toBool() ? idx : -1;
        d->update(false);
        return {};
    } else if (op=="restore") {
        auto replacement=newProfile(stereo);
        if (stereo) replacement["flip"]=p.value("flip");
        p=replacement;
        channels=p.value("channels").toArray();
        d->solo=-1;
    } else if (op=="flip" && stereo && integer(args.value("side"),1)) {
        auto flip=p.value("flip").toArray();
        flip[args.value("side").toInt()]=value;
        p["flip"]=flip;
    } else if (op=="channel" || op=="tie") {
        auto field=args.value("field").toString();
        if (op=="tie") {
            if (stereo || !value.isBool()) return rejected;
            p["tie"]=value;
            field="cut";
        } else {
            const QStringList fields{"level","mute","bypass","delay","invert","cut"};
            if (!fields.contains(field) || (field=="cut" && stereo)) return rejected;
            channel[field]=value;
            channels[idx]=channel;
        }
        if (field=="cut" && p.value("tie").toBool()) {
            for (int i=0; i<channels.size(); i++) {
                auto c=channels.at(i).toObject();
                c["cut"]=channel.value("cut");
                channels[i]=c;
            }
        }
    } else if (op=="band" || op=="flat") {
        if (op=="flat") {
            channel["bypass"]=false;
            channels[idx]=channel;
            bands=defaultBands(idx,stereo);
        } else {
            const QString field=args.value("field").toString();
            const int j=args.value("band").toInt(-1);
            const QStringList fields{"freq","gain","q","kind","on"};
            if (!fields.contains(field) || j<0 || j>=bands.size()) return rejected;
            auto b=bands.at(j).toObject();
            b[field]=value;
            bands[j]=b;
        }
        setBands(channels,idx,bands,p.value("link").toBool());
    } else if (op=="link" && value.isBool()) {
        p["link"]=value;
        const int source=idx<2 ? idx : 0;
        if (value.toBool()) setBands(channels,1-source,channels.at(source)["bands"].toArray(),false);
    } else if (op=="copy") {
        const int out=args.value("output").toInt(d->output);
        if (out<0 || out>=4 || (out!=0)!=stereo) return rejected;
        const int dest=out;
        auto target=profileAt(next,dest);
        auto others=target.value("channels").toArray();
        if (!integer(value,others.size()-1)) return rejected;
        const int i=value.toInt();
        auto copied=defaultBands(i,stereo);
        for (int j=0; j<std::min(copied.size(),bands.size()); j++) copied[j]=bands.at(j);
        setBands(others,i,copied,target.value("link").toBool());
        if (k==dest) channels=others;
        else {
            target["channels"]=others;
            putProfile(next,dest,target);
        }
    } else return unavailable;

    p["channels"]=channels;
    putProfile(next,k,p);
    if (op=="restore") syncBindings(next,d->bindings,d->order);
    if (!validate(next)) return invalid;
    d->data=next;
    d->update(true,op=="copy");
    return {};
}
