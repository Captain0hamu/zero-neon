#pragma once
#include <QCoreApplication>
#include <QImage>
#include <QProcess>

// FFmpeg writes Annex B H.264 directly to the SSH channel. At most one raw
// frame can be waiting for the encoder; a slow link must not queue old frames.
class MpvStream {
    QProcess encoder;
    QSize input;
    int width, fps;
    bool cpu;
public:
    MpvStream(int width, int fps, bool cpu) : width(width), fps(fps), cpu(cpu) {
        encoder.setProcessChannelMode(QProcess::ForwardedChannels);
        QObject::connect(&encoder, &QProcess::errorOccurred, [](auto) {
            qWarning("Could not run FFmpeg.");
            QCoreApplication::exit(7);
        });
        QObject::connect(&encoder, &QProcess::finished, [](int, QProcess::ExitStatus) {
            qWarning("Video encoder stopped.");
            QCoreApplication::exit(7);
        });
    }
    ~MpvStream() {
        encoder.disconnect();
        if (encoder.state() != QProcess::NotRunning) {
            encoder.kill();
            encoder.waitForFinished(1500);
        }
    }
    bool busy() const { return encoder.bytesToWrite() > 0; }

    void send(const QImage &frame) {
        if (busy()) return;
        if (input.isEmpty()) {
            input = frame.size();
            const int scaled = std::min(width, input.width()) & ~1;
            const int kbps = std::clamp(scaled * scaled / 400 * std::max(30, fps) / 30, 1200, 16000);
            QStringList options = {
                "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pixel_format", "bgra",
                "-video_size", QString("%1x%2").arg(input.width()).arg(input.height()),
                "-framerate", QString::number(fps), "-i", "pipe:0", "-an",
                "-vf", QString("scale=%1:-2:flags=fast_bilinear,format=yuv420p").arg(scaled)
            };
            if (cpu) {
                options << "-c:v" << "libx264" << "-preset" << "ultrafast" << "-tune" << "zerolatency"
                        << "-crf" << "20";
            } else {
                options << "-c:v" << "h264_nvenc" << "-preset" << "p2" << "-tune" << "ull"
                        << "-delay" << "0" << "-zerolatency" << "1" << "-rc" << "vbr"
                        << "-cq" << "21" << "-b:v" << QString::number(kbps) + "k";
            }
            options << "-maxrate" << QString::number(kbps) + "k"
                    << "-bufsize" << QString::number(kbps / 2) + "k"
                    << "-g" << QString::number(fps) << "-bf" << "0"
                    << "-flush_packets" << "1" << "-f" << "h264" << "pipe:1";
            encoder.start("/usr/bin/ffmpeg", options);
        }
        if (input != frame.size()) {
            qWarning("Screen resolution changed. Reconnect the viewer.");
            QCoreApplication::exit(7);
            return;
        }
        QImage pixels = frame.convertToFormat(QImage::Format_RGB32);
        if (pixels.bytesPerLine() != 4 * input.width()) pixels = pixels.copy();
        if (encoder.write(reinterpret_cast<const char *>(pixels.constBits()), pixels.sizeInBytes()) < 0)
            QCoreApplication::exit(7);
    }
};
