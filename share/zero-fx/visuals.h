#pragma once
#include <QtGui>
#include <cmath>

namespace tv {
constexpr double tau = 6.28318530718;
inline double sat(double x) { return std::clamp(x, 0., 1.); }
inline double smooth(double x) { x = sat(x); return x*x*(3-2*x); }
inline QPointF unit(double angle) { return {std::cos(angle), std::sin(angle)}; }
inline QColor tint(QColor c, double alpha) { c.setAlphaF(sat(alpha)); return c; }
inline QFont font(QString family, int size, int weight = QFont::Bold) {
    QFont f(family);
    f.setPixelSize(size);
    f.setWeight(QFont::Weight(weight));
    return f;
}
inline void glow(QPainter &p, QPointF at, double r, QColor c) {
    QRadialGradient g(at, r);
    g.setColorAt(0, c);
    g.setColorAt(.38, tint(c, .52*c.alphaF()));
    g.setColorAt(1, tint(c, 0));
    p.setBrush(g);
    p.setPen(Qt::NoPen);
    p.drawEllipse(at,r,r);
}
inline void sparkle(QPainter &p, QPointF v, double r, QColor c) {
    QPolygonF poly;
    for (int i=0; i<8; ++i) poly << v + unit(i*tau/8) * (i%2 ? .21*r : r);
    p.setPen(Qt::NoPen);
    p.setBrush(c);
    p.drawPolygon(poly);
}

struct Dot { QPointF pos; qint64 t; };
struct Bulletin {
    QString app, title, detail;
    qint64 start = 0, until = 0, speech = 0;
    QByteArray mouth;
};
struct Shot {
    QString name;
    QRectF rect;
    qint64 start;
    int duration;
};

struct Artwork {
    QImage ship, cow, presenter, staticTV;
    Artwork() {
        const auto dir = QCoreApplication::applicationDirPath() + "/assets/";
        ship = QImage(dir+"ufo.png").convertToFormat(QImage::Format_ARGB32_Premultiplied);
        cow = QImage(dir+"cow.png").convertToFormat(QImage::Format_ARGB32_Premultiplied);
        presenter = QImage(dir+"news.png").convertToFormat(QImage::Format_RGB32);
        if (ship.isNull() || cow.isNull() || presenter.size() != QSize(608,5440))
            qFatal("missing Zero Neon artwork");
        staticTV = QImage(600,360,QImage::Format_RGB32);
        QRandomGenerator noise(5247);
        for (int y=0; y<staticTV.height(); ++y) {
            auto line = reinterpret_cast<QRgb *>(staticTV.scanLine(y));
            const int level = noise.bounded(45);
            for (int x=0; x<staticTV.width(); ++x) {
                int g = noise.bounded(176) + level;
                line[x] = qRgb(g, g+5, g+20);
            }
        }
    }

    static QPointF port(QRectF r, int width) {
        return {qMax(154., qMin(width-154., r.center().x())), std::clamp(r.y()+r.height()*.11, 110., 185.)};
    }
    void saucer(QPainter &p, const Shot &s, double t, int width) const {
        const auto tip = port(s.rect,width);
        const bool up = s.name == "beam";
        double length = std::clamp(s.rect.bottom()-tip.y(), 220., 840.);
        double radius = std::clamp(s.rect.width()*.34, 130., 395.);
        const double fade = smooth(t/.12)*smooth((1-t)/.21);
        p.save();
        p.translate(tip);
        p.setOpacity(fade);
        p.save();
        const double focus = up ? smooth((t-.51)/.32) : 0.;
        p.scale(1-.82*focus, (.22+.78*smooth(t/.26))*(1-.90*focus));
        QLinearGradient cone(0,0,0,length);
        cone.setColorAt(0,QColor(199,255,245,207));
        cone.setColorAt(.16,QColor(50,255,238,105));
        cone.setColorAt(.70,QColor(122,103,255,49));
        cone.setColorAt(1,QColor(181,76,251,0));
        p.setPen(Qt::NoPen);
        p.setBrush(cone);
        p.drawPolygon(QPolygonF{{-26,0},{26,0},{radius,length},{-radius,length}});
        for (int i=0;i<=8;++i) {
            const double line = (i-4)/4.;
            p.setPen(QPen(QColor(130,255,255,i%4==0 ? 136 : 58),i%4==0 ? 2. : 1.));
            p.drawLine(QPointF(26*line,0),QPointF(radius*line,length*.92));
        }
        p.setBrush(Qt::NoBrush);
        for (int i=0;i<5;++i) {
            double h = std::fmod(4+i*.2+(up ? -1 : 1)*t*1.18,1.);
            double r = (27+(radius-27)*h);
            p.setPen(QPen(tint(QColor("#a8ffff"),.7*std::sin(tau*h/2)),2.3));
            p.drawEllipse(QPointF(0,h*length),r,r*.072);
        }
        for (int i=0;i<28;++i) {
            double h = std::fmod(3+i*.273-t*1.9,1.);
            double x = std::sin(i*71.2)*(22+(radius-32)*h);
            sparkle(p,{x,h*length},3+(i%5),tint(QColor("#cffcff"),.88*(1-h)));
        }
        p.restore();
        double m = up ? smooth((t-.06)/.68) : 1-smooth(t/.72);
        if (m<.98) {
            p.save();
            p.translate(std::sin(m*9)*30, (1-m)*length*.69);
            p.rotate(-44 + m*415);
            p.scale(1-.8*m,1-.8*m);
            p.drawImage(QRectF(-44,-29,88,58),cow);
            p.restore();
        }
        p.translate(0,-110*(1-fade));
        glow(p,{0,-25},146,QColor(151,80,255,145));
        p.rotate(8+std::sin(t*tau)*3);
        p.drawImage(QRectF(-147,-80,290,114),ship);
        for (int i=0;i<8;++i) {
            double a = i*0.39+.2;
            double x = 121*std::cos(a);
            double y = -x*.15-15+23*std::sin(a);
            glow(p,{x,y},12,(i+int(t*14))%3 ? QColor("#7af4ff") : QColor("#ff70fb"));
        }
        p.scale(1,.28);
        glow(p,{0,0},74,QColor(137,255,251,238));
        glow(p,{0,0},38,Qt::white);
        p.restore();
    }

    static void blast(QPainter &p,const Shot &s,double time) {
        double t = sat((time-.11)/.89);
        if (t<=0) return;
        p.save();
        p.translate(s.rect.center());
        double k = std::clamp(std::sqrt(s.rect.width()*s.rect.height())/710., .68, 1.36);
        p.scale(k,k);
        p.setOpacity(smooth((1-t)/.31));
        double front = 1-std::pow(1-t,3);
        glow(p,{0,0},300*front,QColor(255,82,49,145));
        p.setBrush(Qt::NoBrush);
        p.setPen(QPen(tint(QColor("#ff87d7"),(1-t)*.83),14*(1-t)+1));
        p.drawEllipse(QPointF(),280*front,180*front);
        p.setPen(QPen(tint(QColor("#fffac4"),1-t),3));
        p.drawEllipse(QPointF(),306*front,198*front);
        for (int i=0;i<52;++i) {
            const QPointF d = unit(i*2.3999);
            double radius = 115+(i*83)%239;
            auto q = d*(front*radius)+QPointF(0,90*t*t);
            p.setPen(QPen(i%3 ? QColor("#ffcf39") : QColor("#ff487e"),2+i%5,Qt::SolidLine,Qt::RoundCap));
            p.drawLine(q,q-d*(3+(1-t)*(14+i%7*7)));
            if (i%5==0) sparkle(p,q,10*(1-t)+2,Qt::white);
        }
        for (int i=0;i<13;++i) {
            auto q = unit(i*tau/13)*(128*front);
            q.ry() -= 83*t*t;
            double r = (37+i%4*9)*std::sin(t*tau*.5);
            p.setPen(QPen(QColor("#300e49"),3));
            p.setBrush(i%2 ? QColor("#ff522a") : QColor("#e82e62"));
            p.drawEllipse(q,r,r);
        }
        p.save();
        const double flare = smooth(t/.21)*(1-.68*smooth((t-.52)/.52));
        p.scale(flare,flare);
        for (int j=0;j<3;++j) {
            QPolygonF star;
            for (int i=0;i<36;++i) {
                auto q = unit(i*tau/36+.06*j)*((i%2 ? 113 : 186+(i*27)%81)*(1-.185*j));
                star << QPointF(q.x(),q.y()*.71);
            }
            p.setPen(QPen(j ? QColor("#ff6019") : QColor("#260e3f"),j ? 3 : 7,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
            p.setBrush(j==0 ? QColor("#ff482e") : j==1 ? QColor("#ffbd14") : QColor("#ffffad"));
            p.drawPolygon(star);
        }
        p.restore();
        p.rotate(-9+5*std::sin(t*7));
        double pop = smooth((t-.065)/.17)*(1+.19*std::sin(t*9));
        if (pop>.001) {
            p.scale(pop,pop);
            p.shear(-.18,0);
            QPainterPath letters;
            letters.addText(0,0,font("DejaVu Sans",74,QFont::Black),"BOOM!");
            p.translate(-letters.boundingRect().center());
            p.translate(3,6);
            p.strokePath(letters,QPen(QColor("#280d46"),13,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
            p.translate(-3,-6);
            p.strokePath(letters,QPen(QColor("#280d46"),10,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
            p.fillPath(letters,QColor("#fffbdf"));
        }
        p.restore();
    }

    void channel(QPainter &p, QSize sz, QString name, double t) const {
        p.save();
        int w=sz.width(), h=sz.height();
        const double strength=smooth((.46-t)/.37);
        if (strength>0) {
            p.setRenderHint(QPainter::SmoothPixmapTransform,false);
            p.setOpacity(.77*strength);
            int n=int(t*54);
            p.drawImage(QRect(0,0,w,h),staticTV,QRect((n*73)%110,(n*47)%80,480,270));
            QRandomGenerator rng(987+n);
            for (int i=0;i<44;++i) {
                p.fillRect(0,rng.bounded(h),w,1+rng.bounded(10),QColor(13,7,32,rng.bounded(166)));
            }
            const int roll=int(h*(1-std::fmod(t*3.8,1.)));
            p.fillRect(0,roll,w,16,QColor(13,10,39,198));
            for (int x=0;x<7;++x)
                p.fillRect(x*w/7,roll-43,1+w/7,42,QColor::fromHsv((6-x)*49,173,238,145));
            p.fillRect(0,roll-3,w,4,QColor("#f4effe"));
        }
        p.setOpacity(smooth((1-t)/.26));
        for (int i=1;i<h;i+=4) p.fillRect(0,i,w,1,QColor(13,0,32,53));
        p.translate(62,98);
        p.setFont(font("DejaVu Sans Mono",46));
        const double jitter=11.*strength*std::sin(t*91);
        for (auto pair : {qMakePair(5.,QColor("#160d30")),qMakePair(-3.,QColor("#fd288f")),
                          qMakePair(3.,QColor("#55bbfe")),qMakePair(0.,QColor("#acffcb"))}) {
            p.setPen(pair.second);
            p.drawText(QPointF(jitter+pair.first,pair.first==5 ? 5 : 0),name);
        }
        p.setFont(font("DejaVu Sans Mono",21));
        p.setPen(QColor("#210c39"));
        p.drawText(3,37,"▶ PLAY   SP   Hi-Fi");
        p.setPen(QColor("#fafffe"));
        p.drawText(0,34,"▶ PLAY   SP   Hi-Fi");
        p.restore();
    }

    static void ribbon(QPainter &p, const QList<Dot> &dots, qint64 now) {
        if (dots.size()<2) return;
        p.save();
        for (int i=1;i<dots.size();++i) {
            const QPointF a=dots[i-1].pos, b=dots[i].pos;
            QLineF line(a,b);
            if (line.length()<.5 || line.length()>370) continue;
            double life=sat(1-(now-dots[i].t)/285.);
            double alpha=smooth(life)*.85;
            auto n=line.normalVector().unitVector();
            auto normal=(n.p2()-n.p1())*life;
            p.setPen(QPen(tint(QColor("#ba67ff"),alpha*.31),22*life+1,Qt::SolidLine,Qt::RoundCap));
            p.drawLine(line);
            for (int j=-3;j<=3;++j) {
                const QPointF d=normal*(j*1.86);
                QColor c=QColor::fromHsv((358+(j+3)*48+int(dots[i].t/8))%360,194,255);
                p.setPen(QPen(tint(c,alpha),2.45*life+.38,Qt::SolidLine,Qt::RoundCap));
                p.drawLine(a+d,b+d);
            }
            if (dots[i].t/80!=dots[i-1].t/80)
                sparkle(p,b+normal*11,life*5,tint(Qt::white,alpha));
        }
        p.restore();
    }

    void news(QPainter &p,const Bulletin &b,qint64 now,int height) const {
        if (now>=b.until || now<b.start) return;
        const int age=int(now-b.start);
        const double appear=smooth(age/275.)*smooth((b.until-now)/280.);
        p.save();
        p.setOpacity(appear);
        p.translate(36-620*(1-appear),height-290);
        p.setPen(QPen(QColor("#160f31"),5));
        p.setBrush(QColor(23,11,46,244));
        p.drawRoundedRect(QRectF(0,0,568,158),14,14);
        p.setPen(QPen(QColor("#f057fc"),2));
        p.setBrush(Qt::NoBrush);
        p.drawRoundedRect(QRectF(1,1,566,156),13,13);
        p.save();
        QPainterPath mask;
        mask.addRoundedRect(QRectF(11,11,152,136),8,8);
        p.setClipPath(mask);
        const int ms=int(now-b.speech);
        int mouth=0;
        if (ms>=0 && ms/40<b.mouth.size()) mouth=b.mouth.at(ms/40);
        else if (b.mouth.isEmpty()) mouth=(age/90)%4;
        p.drawImage(QRect(11,11,152,136),presenter,QRect(mouth*152,(age/78%40)*136,152,136));
        p.restore();
        p.fillRect(178,15,112,28,QColor("#ef285c"));
        p.setFont(font("Noto Sans CJK JP",17));
        p.setPen(Qt::white);
        p.drawText(QRect(178,13,112,29),Qt::AlignCenter,"●  速報  LIVE");
        p.setPen(QColor("#74f9f5"));
        p.setFont(font("Noto Sans CJK JP",15));
        p.drawText(304,36,p.fontMetrics().elidedText(b.app,Qt::ElideRight,247));
        p.setPen(QColor("#fff6fe"));
        p.setFont(font("Noto Sans CJK JP",22));
        p.drawText(178,78,p.fontMetrics().elidedText(b.title,Qt::ElideRight,369));
        p.setPen(QColor("#e3cfee"));
        p.setFont(font("Noto Sans CJK JP",16,QFont::Medium));
        p.drawText(179,111,p.fontMetrics().elidedText(b.detail,Qt::ElideRight,370));
        p.fillRect(179,133,370,3,QColor("#513070"));
        p.fillRect(179,133,int(370.*(b.until-now)/(b.until-b.start)),3,QColor("#69f9f0"));
        p.restore();
    }
};
}
