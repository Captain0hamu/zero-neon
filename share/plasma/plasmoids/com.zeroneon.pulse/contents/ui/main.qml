pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.ksysguard.sensors as Sensors

PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Layout.minimumWidth: 30
    Layout.preferredWidth: 30
    Layout.maximumWidth: 30
    Layout.fillHeight: true
    toolTipMainText: "CPU  //  " + Math.round(load * 100) + "%"
    toolTipSubText: "ZERO NEON  •  PULSE"

    Sensors.Sensor {
        id: cpu
        sensorId: "cpu/all/usage"
        enabled: root.visible
        updateRateLimit: 800
    }
    property real load: Math.max(0, Math.min(1, Number(cpu.value) / 100 || 0))
    Behavior on load { NumberAnimation { duration: 480 } }
    readonly property int halfBeat: 1350 - 1100 * Math.sqrt(load)
    property real beat: 0
    SequentialAnimation on beat {
        running: root.visible
        loops: Animation.Infinite
        NumberAnimation { to: 1; duration: root.halfBeat; easing.type: Easing.InOutSine }
        NumberAnimation { to: 0; duration: root.halfBeat; easing.type: Easing.InOutSine }
    }
    readonly property color cold: Qt.rgba(0.18 + 0.82 * load, 0.98 - 0.7 * load, 1 - 0.77 * load, 1)
    readonly property color hot: Qt.rgba(0.79 + 0.21 * load, 0.33 - 0.24 * load, 1 - 0.55 * load, 1)
    Row {
        anchors.centerIn: parent
        spacing: 2
        height: 32
        Repeater {
            model: 5
            Rectangle {
                required property int index
                anchors.verticalCenter: parent.verticalCenter
                width: 3
                radius: 1.5
                color: index % 2 ? root.hot : root.cold
                height: 4 + (1 - Math.abs(2 - index) * 0.35) * (6 + 18 * root.load + 5 * root.beat)
                opacity: 0.65 + root.beat * 0.35
            }
        }
    }
    // Follow the real panel surface as it dodges windows, floats and resizes.
    readonly property var panelSurface: {
        let p = root.parent
        while (p && !("bottomFloatingPadding" in p)) p = p.parent
        return p
    }
    Item {
        id: rails
        parent: root.panelSurface || root
        visible: root.visible && root.panelSurface !== null && root.panelSurface.bottomEdge
        enabled: false
        z: 800
        x: (root.panelSurface?.leftFloatingPadding || 0) + 14
        width: Math.max(0, parent.width - 2 * x)
        y: (root.panelSurface?.fixedTopFloatingPadding || 0)
           + (root.panelSurface?.fixedBottomFloatingPadding || 0) * (1 - (root.panelSurface?.floatingness || 0))
        height: parent.height - (root.panelSurface?.fixedTopFloatingPadding || 0)
                - (root.panelSurface?.fixedBottomFloatingPadding || 0)
        opacity: 0.48 + 0.24 * root.load + 0.28 * root.beat
        Repeater {
            model: 2
            Item {
                required property int index
                width: rails.width
                y: index ? rails.height - 3 : 3
                opacity: index ? 1 : 0.62
                Repeater {
                    model: [12, 7, 4, 2]
                    Rectangle {
                        required property int modelData
                        width: parent.width
                        height: modelData
                        y: -height / 2
                        radius: height / 2
                        opacity: 0.94 * Math.pow(2 / height, 1.5)
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: "transparent" }
                            GradientStop { position: 0.08; color: root.cold }
                            GradientStop { position: 0.32; color: root.hot }
                            GradientStop { position: 0.50; color: root.cold }
                            GradientStop { position: 0.68; color: root.hot }
                            GradientStop { position: 0.92; color: root.cold }
                            GradientStop { position: 1; color: "transparent" }
                        }
                    }
                }
                Repeater {
                    model: 2
                    Rectangle {
                        required property int index
                        width: 12 + 32 * root.load
                        height: 2
                        y: -1
                        x: (parent.width - width) * (0.50 + (index ? 1 : -1) * 0.41 * root.beat)
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: "transparent" }
                            GradientStop { position: 0.5; color: "white" }
                            GradientStop { position: 1; color: "transparent" }
                        }
                    }
                }
            }
        }
    }
    Timer {
        interval: 2400
        running: true
        onTriggered: console.info("ZeroPulse: dock", rails.visible, rails.width, rails.height,
                                  "cpu", Math.round(root.load * 100), "beat", root.beat)
    }
}
