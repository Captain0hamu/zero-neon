from pathlib import Path
from subprocess import run
import os
import tempfile
base=Path(__file__).resolve().parents[1]
source=(base/'share/overdrive-rice/source/main.qml').read_text()
# Test the actual sensor and decoder in a standalone off-screen window, then
# replay an ascending and descending sensor signal without loading the CPU.
source=source.replace('WallpaperItem {','Item {').replace('accentColor: configuration.Accent','''
    width: 640; height: 360
    property bool motionTest: true
    property var configuration: ({Accent: "#ff22cb", Motion: motionTest,
        Style:"neon", Image: "@GROOVE@"})
    property real sample: -1
    property int step: 0
    property int n: 0
    Connections {
        target: dance
        function onCurrentFrameChanged() { root.n++ }
    }
    Timer {
        interval: 1250; running: true; repeat: true
        onTriggered: {
            const timeline=[-1, 32, 22, 74, 97, 59, 40, 12, 0, 0]
            const expected=[-1,   1,  1,  2,  2,  2,  1,  0, 0, 0]
            const stage=root.pressure
            console.log("input",root.sample,"actual",cpu.value,"smoothed",root.load,
                "stage",stage,"rate",dance.speed,"url",dance.source,"frames",dance.frameCount,
                "changes",root.n,"paused",dance.paused)
            if ((root.step>0 && stage !== expected[root.step]) ||
                !Number.isFinite(Number(cpu.value)) ||
                dance.status !== Image.Ready ||
                dance.frameCount !== (stage === 0 ? 200 : 80) ||
                (root.step < 8 && root.n < 5) ||
                (root.step === 9 && (root.n > 0 || !dance.paused))) {
                console.error("probe failed",root.step)
                Qt.exit(2)
                return
            }
            root.n=0
            root.step++
            if (root.step === timeline.length) { console.log("probe passed");Qt.quit();return }
            root.sample=timeline[root.step]
            if(root.step===8) root.motionTest=false
        }
    }
    ''').replace('Number(cpu.value) || 0','root.sample >= 0 ? root.sample : Number(cpu.value) || 0')
with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp)/'Probe.qml'
    file.write_text(source.replace('@GROOVE@',(base/'wallpaper/gif/CosmicGroove.gif').as_uri()))
    run(['qml6','-platform','offscreen',str(file)],env={**os.environ,'QT_QUICK_BACKEND':'software'},timeout=22,check=True)
