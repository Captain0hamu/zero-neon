import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation

    Layout.minimumWidth: row.implicitWidth + 8
    Layout.preferredWidth: row.implicitWidth + 8
    Layout.maximumWidth: row.implicitWidth + 8
    Layout.fillHeight: true

    TaskManager.VirtualDesktopInfo {
        id: vdInfo
    }

    TaskManager.TasksModel {
        id: tasksModel
        filterByVirtualDesktop: true
        virtualDesktop: vdInfo.currentDesktop
        property string activeTitle: ""

        function updateActive() {
            var idx = tasksModel.activeTask;
            if (idx && idx.valid) {
                var t = tasksModel.data(idx, 0);
                activeTitle = t ? String(t) : "";
            } else {
                activeTitle = "";
            }
        }
        onActiveTaskChanged: updateActive()
        onDataChanged: updateActive()
        onCountChanged: updateActive()
        Component.onCompleted: updateActive()
    }

    function labelFor(idx, rawName) {
        var n = (rawName || "").trim();
        if (idx === 0 && (n === "" || n === "Desktop 1" || n === "1")) {
            return "MAIN";
        }
        return n.toUpperCase();
    }

    function stepDesktop(delta) {
        var count = vdInfo.desktopIds.length;
        if (count <= 1) return;
        var cur = vdInfo.desktopIds.indexOf(vdInfo.currentDesktop);
        if (cur < 0) cur = 0;
        var next = (cur + delta + count) % count;
        vdInfo.requestActivate(vdInfo.desktopIds[next]);
    }

    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 8

        // Custom Canvas-drawn Neon Arch Emblem Pill (zero font dependency)
        Rectangle {
            Layout.preferredHeight: 28
            Layout.preferredWidth: 32
            radius: 14
            color: "#c8171223"
            border.width: 1
            border.color: "#885be0ef"

            Canvas {
                anchors.centerIn: parent
                width: 16
                height: 16
                onPaint: {
                    var ctx = getContext("2d");
                    ctx.clearRect(0, 0, width, height);
                    var grad = ctx.createLinearGradient(0, 0, width, height);
                    grad.addColorStop(0, "#5be0ef");
                    grad.addColorStop(1, "#b784ff");
                    ctx.fillStyle = grad;
                    ctx.beginPath();
                    ctx.moveTo(8, 1);
                    ctx.lineTo(14.5, 14.5);
                    ctx.quadraticCurveTo(10.8, 12.2, 8, 12.2);
                    ctx.quadraticCurveTo(5.2, 12.2, 1.5, 14.5);
                    ctx.closePath();
                    ctx.fill();

                    // Inner cutout
                    ctx.fillStyle = "#171223";
                    ctx.beginPath();
                    ctx.ellipse(6.5, 8.2, 3, 4.2);
                    ctx.fill();
                }
            }
        }

        // Frosted workspace dock container
        Rectangle {
            Layout.preferredHeight: 28
            Layout.preferredWidth: wsRow.implicitWidth + 10
            radius: 14
            color: "#b8120e1e"
            border.width: 1
            border.color: "#55b784ff"

            WheelHandler {
                onWheel: function(event) {
                    if (event.angleDelta.y > 0) root.stepDesktop(-1);
                    else if (event.angleDelta.y < 0) root.stepDesktop(1);
                }
            }

            RowLayout {
                id: wsRow
                anchors.centerIn: parent
                spacing: 4

                Repeater {
                    model: vdInfo.desktopIds.length

                    delegate: Rectangle {
                        id: pill
                        required property int index
                        readonly property var deskId: vdInfo.desktopIds[index]
                        readonly property bool isActive: deskId === vdInfo.currentDesktop
                        readonly property string deskLabel: root.labelFor(index, vdInfo.desktopNames[index])
                        property bool hovered: false

                        Layout.preferredHeight: 22
                        Layout.preferredWidth: pillRow.implicitWidth + (isActive ? 18 : 14)
                        radius: 11

                        Behavior on Layout.preferredWidth {
                            NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
                        }

                        gradient: isActive ? activeGrad : null
                        color: isActive ? "transparent" : (hovered ? "#cc2a2042" : "#701b152b")
                        border.width: isActive ? 0 : 1
                        border.color: hovered ? "#aa5be0ef" : "#35b784ff"

                        Gradient {
                            id: activeGrad
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.0; color: "#b784ff" }
                            GradientStop { position: 1.0; color: "#5be0ef" }
                        }

                        RowLayout {
                            id: pillRow
                            anchors.centerIn: parent
                            spacing: 5

                            Rectangle {
                                width: isActive ? 6 : 5
                                height: isActive ? 6 : 5
                                radius: 3
                                color: isActive ? "#0f0c18" : (pill.hovered ? "#5be0ef" : "#7e6aa8")
                            }

                            Text {
                                text: pill.isActive ? ("0" + (pill.index + 1) + " " + pill.deskLabel) : pill.deskLabel
                                font.family: "JetBrainsMono Nerd Font Mono"
                                font.pixelSize: 11
                                font.bold: pill.isActive
                                font.letterSpacing: 0.6
                                color: pill.isActive ? "#0f0c18" : (pill.hovered ? "#eeeaff" : "#a89dc2")
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onEntered: pill.hovered = true
                            onExited: pill.hovered = false
                            onClicked: vdInfo.requestActivate(pill.deskId)
                        }
                    }
                }
            }
        }

        // Sleek Active Window Pill
        Rectangle {
            visible: tasksModel.activeTitle.length > 0
            Layout.preferredHeight: 28
            Layout.preferredWidth: Math.min(activeRow.implicitWidth + 20, 210)
            radius: 14
            color: "#a8141022"
            border.width: 1
            border.color: "#445be0ef"

            RowLayout {
                id: activeRow
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                spacing: 6

                Rectangle {
                    width: 6
                    height: 6
                    radius: 3
                    color: "#e596f6"
                }

                Text {
                    Layout.fillWidth: true
                    text: tasksModel.activeTitle
                    elide: Text.ElideRight
                    color: "#d9d1ea"
                    font.family: "JetBrainsMono Nerd Font Mono"
                    font.pixelSize: 11
                }
            }
        }
    }
}
