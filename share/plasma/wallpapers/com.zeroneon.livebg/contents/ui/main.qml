import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root

    Image {
        anchors.fill: parent
        source: "file:///home/arch/Pictures/ZeroNeon/ZeroNeon-Geo.jpg"
        fillMode: Image.PreserveAspectCrop
        smooth: true
        asynchronous: true
    }

    Canvas {
        id: fx
        anchors.fill: parent
        property real t: 0
        property var stars: []

        Component.onCompleted: {
            var arr = [];
            for (var i = 0; i < 34; i++) {
                arr.push({
                    x: Math.random(),
                    y: Math.random(),
                    vx: (Math.random() - 0.5) * 0.00028,
                    vy: -0.00012 - Math.random() * 0.00025,
                    r: 1.0 + Math.random() * 2.0,
                    hue: i % 3 === 0 ? "#5be0ef" : (i % 3 === 1 ? "#b784ff" : "#e596f6"),
                    phase: Math.random() * Math.PI * 2
                });
            }
            stars = arr;
        }

        Timer {
            interval: 40
            running: true
            repeat: true
            onTriggered: {
                fx.t += 0.018;
                for (var i = 0; i < fx.stars.length; i++) {
                    var s = fx.stars[i];
                    s.x += s.vx;
                    s.y += s.vy;
                    if (s.y < -0.02) { s.y = 1.02; s.x = Math.random(); }
                    if (s.x < -0.02) s.x = 1.02;
                    if (s.x > 1.02) s.x = -0.02;
                }
                fx.requestPaint();
            }
        }

        onPaint: {
            var ctx = getContext("2d");
            var w = width;
            var h = height;
            if (w <= 0 || h <= 0) return;
            ctx.clearRect(0, 0, w, h);

            // Soft breathing aurora orbs
            var ox1 = w * (0.28 + 0.08 * Math.sin(t * 0.7));
            var oy1 = h * (0.35 + 0.06 * Math.cos(t * 0.5));
            var g1 = ctx.createRadialGradient(ox1, oy1, 10, ox1, oy1, w * 0.28);
            g1.addColorStop(0, "rgba(183, 132, 255, 0.14)");
            g1.addColorStop(1, "rgba(183, 132, 255, 0.0)");
            ctx.fillStyle = g1;
            ctx.fillRect(0, 0, w, h);

            var ox2 = w * (0.72 + 0.07 * Math.cos(t * 0.6));
            var oy2 = h * (0.68 + 0.06 * Math.sin(t * 0.8));
            var g2 = ctx.createRadialGradient(ox2, oy2, 10, ox2, oy2, w * 0.26);
            g2.addColorStop(0, "rgba(91, 224, 239, 0.12)");
            g2.addColorStop(1, "rgba(91, 224, 239, 0.0)");
            ctx.fillStyle = g2;
            ctx.fillRect(0, 0, w, h);

            // Subtle neon constellation links + glowing motes
            ctx.lineWidth = 0.7;
            for (var i = 0; i < stars.length; i++) {
                var a = stars[i];
                var ax = a.x * w;
                var ay = a.y * h;
                for (var j = i + 1; j < stars.length; j++) {
                    var b = stars[j];
                    var dx = ax - b.x * w;
                    var dy = ay - b.y * h;
                    var dist = Math.sqrt(dx * dx + dy * dy);
                    if (dist < 145) {
                        var alpha = (1 - dist / 145) * 0.16;
                        ctx.strokeStyle = "rgba(183, 132, 255, " + alpha.toFixed(3) + ")";
                        ctx.beginPath();
                        ctx.moveTo(ax, ay);
                        ctx.lineTo(b.x * w, b.y * h);
                        ctx.stroke();
                    }
                }
                var pulse = 0.45 + 0.55 * Math.abs(Math.sin(t * 1.4 + a.phase));
                ctx.globalAlpha = pulse;
                ctx.fillStyle = a.hue;
                ctx.beginPath();
                ctx.arc(ax, ay, a.r, 0, Math.PI * 2);
                ctx.fill();
            }
            ctx.globalAlpha = 1.0;
        }
    }
}
