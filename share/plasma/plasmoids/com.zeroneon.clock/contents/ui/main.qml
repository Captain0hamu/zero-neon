import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation

    Layout.minimumWidth: clockPill.implicitWidth + 6
    Layout.preferredWidth: clockPill.implicitWidth + 6
    Layout.maximumWidth: clockPill.implicitWidth + 6
    Layout.fillHeight: true

    property date now: new Date()

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.now = new Date()
    }

    Rectangle {
        id: clockPill
        anchors.centerIn: parent
        height: 28
        implicitWidth: clockRow.implicitWidth + 24
        radius: 14
        color: "#c0141022"
        border.width: 1
        border.color: "#66b784ff"

        RowLayout {
            id: clockRow
            anchors.centerIn: parent
            spacing: 8

            Rectangle {
                width: 6
                height: 6
                radius: 3
                color: "#5be0ef"
            }

            RowLayout {
                spacing: 1
                Text {
                    text: Qt.formatTime(root.now, "HH:mm")
                    color: "#f6f1ff"
                    font.family: "JetBrainsMono Nerd Font Mono"
                    font.pixelSize: 13
                    font.bold: true
                    font.letterSpacing: 0.8
                }
                Text {
                    text: ":" + Qt.formatTime(root.now, "ss")
                    color: "#5be0ef"
                    font.family: "JetBrainsMono Nerd Font Mono"
                    font.pixelSize: 11
                    font.bold: true
                }
            }

            Rectangle {
                width: 1
                height: 12
                color: "#55b784ff"
            }

            Text {
                text: Qt.formatDate(root.now, "ddd dd MMM").toUpperCase()
                color: "#caa3ff"
                font.family: "JetBrainsMono Nerd Font Mono"
                font.pixelSize: 11
                font.bold: true
                font.letterSpacing: 0.7
            }
        }
    }
}
