#include <LayerShellQt/Window>
#include <QtDBus>
#include "visuals.h"

using namespace tv;
static const QString service = "org.zeroneon.FX";
static const QString notifyService = "org.freedesktop.Notifications";
static const QString notifyPath = "/org/freedesktop/Notifications";
static const QString lockService = "org.freedesktop.ScreenSaver";
static auto bus() { return QDBusConnection::sessionBus(); }

class Overlay : public QRasterWindow {
    QElapsedTimer clock;
    QTimer ticks, idle;
    QRegion last;
    QList<Dot> track;
    QList<Shot> shots;
    QString channelName;
    qint64 switchTime = -1000;
    double speed = 1;
    Artwork art;
public:
    Bulletin bulletin;
    int paints = 0;
    QMap<QString,int> totals;
    qint64 now() const { return clock.elapsed(); }
    Overlay() {
        clock.start();
        QSettings kde(QDir::homePath()+"/.config/kdeglobals",QSettings::IniFormat);
        speed = std::clamp(kde.value("KDE/AnimationDurationFactor",1.).toDouble(),.2,3.);
        auto f = format();
        f.setAlphaBufferSize(8);
        setFormat(f);
        setFlags(Qt::FramelessWindowHint | Qt::WindowTransparentForInput | Qt::WindowDoesNotAcceptFocus);
        setTitle("Zero Neon FX");
        using Layer = LayerShellQt::Window;
        auto *surface = Layer::get(this);
        surface->setLayer(Layer::LayerOverlay);
        surface->setScope("zero-fx");
        surface->setKeyboardInteractivity(Layer::KeyboardInteractivityNone);
        surface->setExclusiveZone(-1);
        surface->setActivateOnShow(false);
        surface->setAnchors({Layer::AnchorTop,Layer::AnchorLeft,Layer::AnchorRight,Layer::AnchorBottom});
        surface->setDesiredSize(QSize(0,0));
        resize(screen()->size());
        ticks.setTimerType(Qt::PreciseTimer);
        connect(&ticks,&QTimer::timeout,this,&Overlay::tick);
        idle.setSingleShot(true);
        connect(&idle,&QTimer::timeout,this,&QWindow::hide);
    }
    void wake() {
        idle.stop();
        if (!isVisible()) show();
        if (!ticks.isActive() || ticks.interval()>16) {
            ticks.start(16);
            tick();
        }
    }
    void scene(const QJsonArray &a) {
        const QString op = a.at(0).toString();
        const qint64 t = now();
        if (op=="cursor") {
            QPointF pos(a.at(1).toDouble(),a.at(2).toDouble());
            if (!track.empty() && (track.last().pos==pos || t-track.last().t>105)) track.clear();
            track << Dot{pos,t};
        } else if (op=="channel") {
            int n=a.at(1).toInt();
            channelName=QString("CH %1").arg(n,2,10,QChar('0'));
            QString label=a.at(2).toString().simplified().left(24);
            if (!label.isEmpty() && !label.startsWith("Desktop ")) channelName+="  "+label;
            switchTime=t;
        } else if (op=="beam" || op=="return" || op=="blast") {
            const QRectF rect(a.at(1).toDouble(),a.at(2).toDouble(),a.at(3).toDouble(),a.at(4).toDouble());
            if (!rect.isValid() || !rect.intersects(QRectF(QPointF(),screen()->size()))) return;
            shots.removeIf([&](const Shot &s){return s.rect==rect && s.name!="blast";});
            if (shots.size()>=6) shots.removeFirst();
            int delay = op=="blast" ? 840 : op=="beam" ? 926 : 540;
            shots << Shot{op,rect,t,int(delay*speed)};
        } else return;
        ++totals[op];
        wake();
    }
    void tick() {
        const qint64 t = now();
        while (!track.isEmpty() && t-track.first().t>285) track.removeFirst();
        shots.removeIf([t](const Shot &e){return t-e.start>=e.duration;});
        QRegion area;
        if (t-switchTime<940 || !shots.empty()) area=QRect(QPoint(),size());
        else if (!track.empty()) {
            QRect cover;
            for (const auto &dot:track) cover |= QRect(dot.pos.toPoint(),QSize(1,1));
            area |= cover.adjusted(-24,-24,24,24);
        }
        if (t<bulletin.until) area |= QRect(0,height()-296,618,172);
        else if (bulletin.until) bulletin={};
        update(last|area);
        last=area;
        if (area.isEmpty()) {
            ticks.stop();
            idle.start(1800);
        } else ticks.setInterval(track.empty() && shots.empty() && t-switchTime>=940 ? 40 : 16);
    }
    void reset() {
        track.clear();
        shots.clear();
        switchTime=-1000;
        bulletin={};
        ticks.stop();
        hide();
    }
    void paintEvent(QPaintEvent *event) override {
        ++paints;
        QPainter p(this);
        p.setCompositionMode(QPainter::CompositionMode_Source);
        p.fillRect(event->rect(),Qt::transparent);
        p.setCompositionMode(QPainter::CompositionMode_SourceOver);
        p.setRenderHints(QPainter::Antialiasing | QPainter::SmoothPixmapTransform);
        const qint64 t=now();
        for (const Shot &s:shots) {
            const double x=sat(double(t-s.start)/s.duration);
            if (s.name=="blast") art.blast(p,s,x);
            else art.saucer(p,s,x,width());
        }
        if (t-switchTime<940) art.channel(p,size(),channelName,(t-switchTime)/940.);
        art.news(p,bulletin,t,height());
        art.ribbon(p,track,t);
    }
};

// One bounded, in-memory utterance. The phoneme engine receives plain text
// on stdin, and neither notification contents nor audio are written to disk.
class Announcer : public QObject, protected QDBusContext {
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface","org.kde.NotificationWatcher")
    Overlay &hud;
    QDBusServiceWatcher watch;
    QString owner;
    QProcess synth, player;
    QTimer watchdog;
    uint liveId=0;
    bool quiet=true;
    const QString muteFlag=QDir::homePath()+"/.local/state/zero-fx/muted";
    void stopVoice() {
        watchdog.stop();
        for (auto p:{&synth,&player}) {
            if (p->state()!=QProcess::NotRunning) {
                p->kill();
                p->waitForFinished(250);
            }
        }
    }
    void registerWatcher() {
        subscribed=false;
        quiet=true;
        owner=bus().interface()->serviceOwner(notifyService).value();
        if (owner.isEmpty()) return;
        QDBusInterface mgr(notifyService,notifyPath,"org.kde.NotificationManager",bus());
        QDBusReply<void> reply=mgr.call("RegisterWatcher");
        subscribed=reply.isValid();
        QDBusInterface notifications(notifyService,notifyPath,notifyService,bus());
        quiet=notifications.property("Inhibited").toBool();
        if (!subscribed) qWarning("KDE notification watcher registration failed");
    }
    static QString text(QString s) {
        s=s.left(800);
        if (s.contains('<') || s.contains('&')) s=QTextDocumentFragment::fromHtml(s).toPlainText();
        return s.simplified().left(160);
    }
    void play(int code,QProcess::ExitStatus status) {
        watchdog.stop();
        auto data=synth.readAllStandardOutput();
        if (status!=QProcess::NormalExit || code || data.isEmpty() || locked || quiet ||
            muted || hud.now()>=hud.bulletin.until) return;
        auto &b=hud.bulletin;
        // One 40 ms lip pose per block of mono 48 kHz signed 16-bit samples.
        for (qsizetype i=0;i<data.size();i+=3840) {
            int peak=0;
            for (qsizetype j=i;j+1<qMin(i+3840,data.size());j+=12)
                peak=qMax(peak,std::abs(int(qFromLittleEndian<qint16>(data.constData()+j))));
            b.mouth.append(char(peak>6300 ? 3 : peak>2600 ? 2 : peak>550 ? 1 : 0));
        }
        b.speech=hud.now()+85;
        b.until=qMax(b.until,b.speech+data.size()/96+515);
        player.start("/usr/bin/paplay",{"--raw","--format=s16le","--rate=48000","--channels=1",
                     "--latency-msec=70","--volume=43000","--client-name=Zero Neon","--stream-name=News Flash"});
        player.write(data);
        player.closeWriteChannel();
    }
public:
    bool subscribed=false, locked=true, muted=false;
    int newsCount=0, played=0;
    explicit Announcer(Overlay &o): hud(o),watch(notifyService,bus(),QDBusServiceWatcher::WatchForOwnerChange) {
        muted=QFileInfo::exists(muteFlag);
        connect(&synth,&QProcess::finished,this,&Announcer::play);
        connect(&player,&QProcess::finished,this,[this](int code,QProcess::ExitStatus state){
            if (code==0 && state==QProcess::NormalExit) ++played;
        });
        watchdog.setSingleShot(true);
        connect(&watchdog,&QTimer::timeout,&synth,&QProcess::kill);
        if (!bus().registerObject("/NotificationWatcher",this,QDBusConnection::ExportAllSlots))
            qFatal("Cannot register the notification watcher");
        bus().connect(lockService,"/ScreenSaver",lockService,"ActiveChanged",this,SLOT(lockChanged(bool)));
        bus().connect(notifyService,notifyPath,"org.freedesktop.DBus.Properties","PropertiesChanged",this,
                      SLOT(inhibitChanged(QString,QVariantMap,QStringList)));
        connect(&watch,&QDBusServiceWatcher::serviceOwnerChanged,this,[this]{
            subscribed=false;
            owner.clear();
            quiet=true;
            dismiss();
            QTimer::singleShot(600,this,&Announcer::registerWatcher);
        });
        QDBusInterface locker(lockService,"/ScreenSaver",lockService,bus());
        QDBusReply<bool> r=locker.call("GetActive");
        locked=r.isValid() && r.value();
        registerWatcher();
    }
    bool silent() const {return quiet || locked;}
    void mute(bool value) {
        QFile f(muteFlag);
        if (value) {
            if (!f.open(QIODevice::WriteOnly)) qWarning("Could not remember mute preference");
            stopVoice();
        } else f.remove();
        muted=value;
    }
    void dismiss() {
        stopVoice();
        hud.bulletin={};
        liveId=0;
    }
    void announce(uint id,QString app,QString title,QString detail) {
        if (silent()) return;
        const auto now=hud.now();
        if (id && liveId && now<hud.bulletin.until &&
            (id==liveId || (title==hud.bulletin.title && now-hud.bulletin.start<1750))) return;
        dismiss();
        liveId=id;
        ++newsCount;
        hud.bulletin={app,title,detail,now,now+5100,0,{}};
        hud.wake();
        if (muted) return;
        QString line=title;
        if (!detail.isEmpty() && title!=detail) line+="。"+detail;
        line.replace(QRegularExpression(R"((https?://|www\.)\S+)",QRegularExpression::CaseInsensitiveOption),"リンク");
        const auto home=QCoreApplication::applicationDirPath();
        synth.start(home+"/voice/bin/python3",{"-I","-B",home+"/speak.py"});
        synth.write(("速報です。"+line.left(57)).toUtf8());
        synth.closeWriteChannel();
        watchdog.start(4500);
    }
private slots:
    void lockChanged(bool b) {
        locked=b;
        if (locked) {
            dismiss();
            hud.reset();
        }
    }
    void inhibitChanged(const QString &iface,const QVariantMap &values,const QStringList &) {
        if (iface!=notifyService || !values.contains("Inhibited")) return;
        quiet=values.value("Inhibited").toBool();
        if (quiet) dismiss();
    }
public slots:
    void Notify(uint id,const QString &app,uint replaces,const QString &,const QString &title,
                const QString &body,const QStringList &,const QVariantMap &hints,int) {
        if (message().service()!=owner || silent() || replaces || hints.contains("value") ||
            hints.value("urgency",1).toInt()==0 || hints.value("suppress-sound").toBool() ||
            hints.value("x-kde-private").toBool() || hints.value("sensitive").toBool()) return;
        const QString a=text(app);
        QString summary=text(title),detail=text(body);
        if (summary.isEmpty()) {summary=detail; detail.clear();}
        if (summary.isEmpty()) return;
        static const QRegularExpression secret(
            R"(認証|暗証|確認コード|パスワード|パスコード|ワンタイム|\b(?:OTP|PIN|2FA|passcode|password)\b|verification code|\b\d{4,8}\b)",
            QRegularExpression::CaseInsensitiveOption);
        if (secret.match(summary+" "+detail).hasMatch()) {
            summary="新しい通知が届きました";
            detail.clear();
        }
        announce(id,a,summary,detail);
    }
    void CloseNotification(uint id) {
        if (message().service()==owner && id==liveId) dismiss();
    }
};

class Controller : public QObject {
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface","org.zeroneon.FX")
    Overlay &hud;
    Announcer &voice;
public:
    Controller(Overlay &o,Announcer &v): hud(o),voice(v) {}
public slots:
    void Event(const QString &payload) {
        if (!voice.locked && payload.size()<512) hud.scene(QJsonDocument::fromJson(payload.toUtf8()).array());
    }
    void Mute(bool yes) { voice.mute(yes); }
    QString Status() {
        QJsonObject state{{"watcher",voice.subscribed},{"muted",voice.muted},{"quiet",voice.silent()},
                          {"locked",voice.locked},{"news",voice.newsCount},{"spoken",voice.played},
                          {"frames",hud.paints},{"onscreen",hud.isExposed()}};
        for (auto i=hud.totals.cbegin();i!=hud.totals.cend();++i) state[i.key()]=i.value();
        return QString::fromUtf8(QJsonDocument(state).toJson(QJsonDocument::Compact));
    }
    void Demo() {
        if (voice.locked) return;
        const auto c=hud.screen()->geometry().center();
        hud.scene({"beam",c.x()-385,165,770,605});
        QTimer::singleShot(950,this,[this,c]{ if (!voice.locked) hud.scene({"blast",c.x()-390,190,780,615}); });
        QTimer::singleShot(1840,this,[this]{ if (!voice.locked) hud.scene({"channel",4,"PLAY"}); });
        QTimer::singleShot(2660,this,[this]{
            voice.announce(0,"ZERO NEON  //  CH 04","未確認飛行物体を観測","牛が一頭、宇宙へ旅立ちました。");
        });
    }
};

static int preview() {
    Artwork art;
    QImage out(1280,800,QImage::Format_RGB32);
    out.fill(QColor("#291b46"));
    QPainter p(&out);
    p.setRenderHints(QPainter::Antialiasing|QPainter::SmoothPixmapTransform);
    art.channel(p,out.size(),"CH 03  LAB",.54);
    art.saucer(p,{"beam",{510,125,720,540},0,800},.36,out.width());
    art.blast(p,{"blast",{32,54,622,529},0,680},.43);
    art.news(p,{"ZERO NEON  //  CH 04","未確認飛行物体を観測","牛が一頭、宇宙へ旅立ちました。",0,4100,0,{}},1000,879);
    QList<Dot> trail;
    for (int i=0;i<18;++i) trail<<Dot{{644.+i*32,643.+std::sin(i*.4)*61},720+i*16};
    art.ribbon(p,trail,1000);
    p.end();
    return out.save("preview.png") ? 0 : 1;
}

int main(int argc,char **argv) {
    QGuiApplication app(argc,argv);
    app.setQuitOnLastWindowClosed(false);
    if (app.arguments().contains("--preview")) return preview();
    if (app.platformName()!="wayland") qFatal("Zero Neon needs the Wayland session");
    Overlay hud;
    Announcer voice(hud);
    Controller remote(hud,voice);
    if (!bus().registerObject("/FX",&remote,QDBusConnection::ExportAllSlots) || !bus().registerService(service))
        qFatal("Cannot claim Zero Neon control interface");
    return app.exec();
}
#include "overlay.moc"
