import QtQuick
import QtQuick.Effects
import org.kde.plasma.plasmoid
import org.kde.ksysguard.sensors as Sensors

WallpaperItem {
    id: root
    clip: true
    accentColor: configuration.Accent
    readonly property string styleName: configuration.Style
    readonly property color accent: configuration.Accent
    readonly property bool enabledFx: configuration.Motion
    readonly property string original: configuration.Image
    readonly property bool isGif: /\.gif$/i.test(original)
    readonly property bool isGroove: /\/CosmicGroove\.gif$/.test(original)

    Sensors.Sensor {
        id: cpu
        sensorId: "cpu/all/usage"
        enabled: root.enabledFx && root.visible
        updateRateLimit: 1000
    }
    property real load: !enabledFx ? 0 : Math.max(0, Math.min(100, Number(cpu.value) || 0))
    Behavior on load {
        NumberAnimation { duration: 760; easing.type: Easing.InOutQuad }
    }
    // Use separate rising and falling thresholds: short spikes must not
    // repeatedly restart a loop when the CPU hovers near a boundary.
    property int pressure: 0
    onLoadChanged: {
        if (load >= 65) pressure = 2
        else if (load <= 18) pressure = 0
        else if ((pressure === 0 && load >= 25) ||
                 (pressure === 2 && load <= 54)) pressure = 1
    }
    readonly property real tempo: Math.round(82 + load * 0.72) / 100
    readonly property string variant: pressure === 2 ? "-Overdrive" : "-Rush"
    readonly property string clipPath: isGroove && pressure > 0
        ? original.slice(0, -4) + variant + ".gif" : original
    function ramp(from, to) { return Math.max(0, Math.min(1, (load - from) / (to - from))) }
    readonly property real heat: ramp(48, 95)
    readonly property real shake: ramp(79, 100)
    readonly property real glitch: ramp(94, 100)
    property real dx: 0
    property real dy: 0
    Timer {
        interval: 75
        running: root.visible && root.shake > 0
        repeat: true
        onTriggered: {
            root.dx = (Math.random() - 0.5) * 0.022 * root.width
            root.dy = (Math.random() - 0.5) * 0.016 * root.height
        }
    }

    Rectangle { anchors.fill: parent; color: "black" }
    Item {
        width: parent.width
        height: parent.height
        x: root.dx * root.shake
        y: root.dy * root.shake
        scale: 1 + (root.isGroove ? 0.03 : 0.06) * root.heat
                 + (root.isGroove ? 0.055 : 0.23) * root.shake
        transformOrigin: Item.Center
        Item {
            anchors.fill: parent
            id: face
            Image {
                anchors.fill: parent
                source: root.isGif ? "" : root.original
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
            }
            AnimatedImage {
                id: dance
                anchors.fill: parent
                cache: false
                asynchronous: true
                retainWhileLoading: true
                fillMode: Image.PreserveAspectCrop
                property string failed: ""
                source: !root.isGif ? "" :
                        root.clipPath === failed ? root.original : root.clipPath
                onStatusChanged: {
                    if (status === Image.Error && source.toString() !== root.original)
                        failed = source.toString()
                }
                speed: root.tempo
                paused: !root.enabledFx || !root.visible
            }
            layer.enabled: root.styleName !== "neon" || root.load > 20
            layer.effect: MultiEffect {
                saturation: (root.styleName === "neon" ? 0 : -1)
                            + (root.isGroove ? 0.25 : 1) * root.ramp(20, 65)
            }
        }
        Rectangle {
            anchors.fill: parent
            color: root.accent
            opacity: root.styleName === "neon" || root.styleName === "monochrome" ? 0 : 0.27
            Behavior on color { ColorAnimation { duration: 450 } }
        }
        Repeater {
            model: root.glitch > 0 ? 2 : 0
            MultiEffect {
                required property int index
                width: parent.width
                height: parent.height
                x: index ? 14 : -14
                source: face
                colorization: 1
                colorizationColor: index ? "cyan" : "red"
                opacity: 0.35 * root.glitch
            }
        }
        Rectangle {
            anchors.fill: parent
            color: "#ff0827"
            opacity: (root.isGroove ? 0.14 : 0.29) * root.heat
        }
    }
    // Short signal tears only at saturation. No fullscreen flashing.
    Repeater {
        model: root.glitch > 0 ? 7 : 0
        Rectangle {
            required property int index
            x: ((index * 0.31 + Math.abs(root.dx) / 80) % 1) * root.width
            y: (index + 1) * root.height / 9 + root.dy
            width: root.width * 0.21
            height: index % 3 + 1
            opacity: root.glitch * 0.75
            color: index % 2 ? "#00ffe1" : "#ff0099"
        }
    }
    Rectangle {
        anchors { left: parent.left; bottom: parent.bottom; leftMargin: 36; bottomMargin: 68 }
        height: 68
        width: 284
        color: "#dd090718"
        border.color: root.glitch > 0 ? "#ff3155" : root.accent
        opacity: root.ramp(59, 65)
        visible: opacity > 0
        Text {
            anchors { top: parent.top; left: parent.left; margins: 12 }
            font { family: "monospace"; pixelSize: 13; bold: true }
            color: "#ffffff"
            text: "CPU // " + Math.round(root.load) + "%   " +
                  (root.load >= 95 ? "I CAN'T EVEN" : root.load >= 80 ? "SEND HELP" : "OVERDRIVE")
        }
        Rectangle {
            x: 12; y: 43; height: 8; width: 260
            color: "#352c45"
            Rectangle {
                height: parent.height
                width: parent.width * root.load / 100
                color: root.load >= 95 ? "#ff3155" : root.accent
            }
        }
    }
}
