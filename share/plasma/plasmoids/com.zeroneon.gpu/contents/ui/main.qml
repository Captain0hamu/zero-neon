import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.plasma5support as Plasma5Support

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation
    Layout.fillWidth: true
    Layout.minimumHeight: 175
    Layout.preferredHeight: 195

    property int gpuUtil: 0
    property int gpuTemp: 0
    property int vramUsed: 0
    property int vramTotal: 6141

    Plasma5Support.DataSource {
        id: exec
        engine: "executable"
        connectedSources: ["nvidia-smi --query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total --format=csv,noheader,nounits"]
        interval: 2500
        onNewData: function(sourceName, data) {
            var out = (data["stdout"] || "").trim();
            if (!out) return;
            var parts = out.split(",");
            if (parts.length >= 4) {
                root.gpuUtil = Math.round(parseFloat(parts[0]) || 0);
                root.gpuTemp = Math.round(parseFloat(parts[1]) || 0);
                root.vramUsed = Math.round(parseFloat(parts[2]) || 0);
                root.vramTotal = Math.round(parseFloat(parts[3]) || 6141);
                ring.requestPaint();
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 6
        spacing: 4

        Text {
            Layout.alignment: Qt.AlignHCenter
            text: "GPU // RTX 4050"
            color: "#d9d1ea"
            font.family: "JetBrainsMono Nerd Font Mono"
            font.pixelSize: 11
            font.letterSpacing: 0.6
        }

        Item {
            Layout.alignment: Qt.AlignHCenter
            width: 108
            height: 108

            Canvas {
                id: ring
                anchors.fill: parent
                onPaint: {
                    var ctx = getContext("2d");
                    ctx.clearRect(0, 0, width, height);
                    var cx = width / 2;
                    var cy = height / 2;
                    var r = 44;

                    // Background track
                    ctx.lineWidth = 7;
                    ctx.strokeStyle = "#35284d";
                    ctx.beginPath();
                    ctx.arc(cx, cy, r, 0, Math.PI * 2);
                    ctx.stroke();

                    // Active neon arc
                    var pct = Math.max(0.02, Math.min(1.0, root.gpuUtil / 100.0));
                    var start = -Math.PI / 2;
                    var end = start + pct * Math.PI * 2;
                    var grad = ctx.createLinearGradient(0, 0, width, height);
                    grad.addColorStop(0, "#b784ff");
                    grad.addColorStop(1, "#5be0ef");
                    ctx.strokeStyle = grad;
                    ctx.lineCap = "round";
                    ctx.beginPath();
                    ctx.arc(cx, cy, r, start, end);
                    ctx.stroke();
                }
            }

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 0
                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.gpuUtil + "%"
                    color: "#f6f1ff"
                    font.family: "JetBrainsMono Nerd Font Mono"
                    font.pixelSize: 16
                    font.bold: true
                }
                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.gpuTemp + "°C"
                    color: "#5be0ef"
                    font.family: "JetBrainsMono Nerd Font Mono"
                    font.pixelSize: 10
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Rectangle { width: 3; height: 11; radius: 1; color: "#b784ff" }
            Text {
                text: "VRAM"
                color: "#a89dc2"
                font.family: "JetBrainsMono Nerd Font Mono"
                font.pixelSize: 10
            }
            Item { Layout.fillWidth: true }
            Text {
                text: root.vramUsed + " / " + root.vramTotal + " MiB"
                color: "#eeeaff"
                font.family: "JetBrainsMono Nerd Font Mono"
                font.pixelSize: 10
            }
        }
    }
}
