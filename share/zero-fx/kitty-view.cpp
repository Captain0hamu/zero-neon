// A foreground SSH helper. Kitty requests individual JPEGs; mpv gets a
// continuous H.264 stream. Exits on disconnect or screen lock.
#include <QtCore>
#include <QtDBus>
#include <QtGui>
#include <QMediaCaptureSession>
#include <QScreenCapture>
#include <QVideoSink>
#include <QVideoFrame>
#include <unistd.h>
#include "mpv-stream.h"

int main(int argc, char **argv) {
    QGuiApplication app(argc,argv);
    app.setQuitOnLastWindowClosed(false);
    if (argc!=4 && argc!=5) return 2;
    const QString mode=QString::fromLatin1(argv[1]);
    const bool video=mode=="mpv" || mode=="mpv-snap";
    const bool portal=mode=="portal" || mode=="mpv";
    if (!portal && !video && mode!="snap") return 2;
    const int width=std::clamp(atoi(argv[2]),320,1920);
    const int fps=std::clamp(atoi(argv[3]),1,video ? (portal ? 60 : 2) : 20);
    QDBusInterface lock("org.freedesktop.ScreenSaver","/ScreenSaver","org.freedesktop.ScreenSaver");
    lock.setTimeout(1500);
    auto available = [&] {
        QDBusReply<bool> r=lock.call("GetActive");
        if (r.isValid() && !r.value()) return true;
        qWarning("Screen locked or KDE session unavailable.");
        return false;
    };
    if (!available()) return 3;
    MpvStream stream(width,fps,argc==5 && QString::fromLatin1(argv[4])=="cpu");
    QTemporaryDir tmp(qEnvironmentVariable("XDG_RUNTIME_DIR")+"/kitty-view-XXXXXX");
    if (!tmp.isValid()) return 4;
    const auto path=tmp.filePath("frame.jpg");
    QProcess shot;
    QTimer check;
    check.setInterval(800);
    QObject::connect(&check,&QTimer::timeout,[&]{if (!available()) app.exit(3);});
    check.start();
    bool requested=false;
    auto send = [&](QImage image) {
        if (image.isNull()) {
            qWarning("Desktop capture returned no image.");
            app.exit(5);
            return;
        }
        if (!available()) { app.exit(3); return; }
        if (video) { stream.send(image); return; }
        if (image.width()>width) image=image.scaledToWidth(width,Qt::SmoothTransformation);
        QByteArray frame;
        QBuffer buffer(&frame);
        buffer.open(QIODevice::WriteOnly);
        if (!image.save(&buffer,"JPEG",79)) { app.exit(5); return; }
        auto size=qToBigEndian(quint32(frame.size()));
        if (fwrite(&size,1,4,stdout)!=4 ||
            fwrite(frame.data(),1,frame.size(),stdout)!=size_t(frame.size()) || fflush(stdout)) {
            app.exit(1);
        }
        requested=false;
    };
    QObject::connect(&shot,&QProcess::finished,[&](int code,QProcess::ExitStatus st){
        if (code || st!=QProcess::NormalExit) {
            qWarning("Spectacle could not capture the screen.");
            app.exit(5);
            return;
        }
        QImage image(path);
        QFile::remove(path);
        send(image);
    });
    QObject::connect(&shot,&QProcess::errorOccurred,[&](auto){ app.exit(5); });
    QVideoSink sink;
    QMediaCaptureSession session;
    std::unique_ptr<QScreenCapture> capture;
    QVideoFrame latest;
    QImage screen;
    if (portal) {
        capture=std::make_unique<QScreenCapture>();
        session.setScreenCapture(capture.get());
        session.setVideoSink(&sink);
        capture->setMaximumFrameRate(fps);
        QObject::connect(&sink,&QVideoSink::videoFrameChanged,&app,[&](const QVideoFrame &f){
            if (!f.isValid()) return;
            latest=f;
            if (requested) send(latest.toImage());
        });
        QObject::connect(capture.get(),&QScreenCapture::errorOccurred,&app,[&](auto, const QString &err){
            qWarning().noquote()<<err;
            app.exit(6);
        });
        QObject::connect(capture.get(),&QScreenCapture::activeChanged,&app,[&](bool active){
            if (!active) app.quit();
        });
        QTimer::singleShot(0, capture.get(), &QScreenCapture::start);
    }
    QElapsedTimer sinceShot;
    auto snapshot = [&] {
        sinceShot.start();
        shot.start("/usr/bin/spectacle",{"-i","-b","-n","-p","-f","-o",path});
    };
    QChronoTimer videoClock(std::chrono::nanoseconds(1'000'000'000 / fps));
    if (video && portal) {
        videoClock.setTimerType(Qt::PreciseTimer);
        QObject::connect(&videoClock,&QChronoTimer::timeout,[&] {
            if (stream.busy()) return;
            // Use only the newest frame and release its PipeWire buffer.
            if (latest.isValid()) {
                screen=latest.toImage();
                latest=QVideoFrame();
            }
            if (!screen.isNull()) send(screen);
        });
        videoClock.start();
    } else if (video) {
        // Spectacle can take slightly longer than a tick. Start the next
        // capture as soon as both the interval and the previous shot finish.
        QObject::connect(&shot,&QProcess::finished,[&] {
            const int delay=std::max<qint64>(0,1000/fps-sinceShot.elapsed());
            QTimer::singleShot(delay, Qt::PreciseTimer, &app, snapshot);
        });
        snapshot();
    }
    QSocketNotifier input(STDIN_FILENO,QSocketNotifier::Read);
    QObject::connect(&input,&QSocketNotifier::activated,[&]{
        char c;
        if (read(STDIN_FILENO,&c,1)!=1 || c=='q') { app.quit(); return; }
        if (!available()) { app.exit(3); return; }
        if (c=='d') {
            auto demo=QDBusMessage::createMethodCall("org.zeroneon.FX","/FX","org.zeroneon.FX","Demo");
            QDBusConnection::sessionBus().send(demo);
            return;
        }
        if (video || c!='n' || requested) return;
        requested=true;
        if (portal) {
            if (latest.isValid()) send(latest.toImage());
        } else {
            snapshot();
        }
    });
    int result=app.exec();
    if (shot.state()!=QProcess::NotRunning) {
        shot.disconnect();
        shot.kill();
        shot.waitForFinished(1500);
    }
    if (capture) capture->stop();
    return result;
}
