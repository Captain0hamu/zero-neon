"""Run in the Arch Plasma session: /usr/bin/python3 capture-demo.py OUTPUT_DIR"""
import argparse
import json
from pathlib import Path
import re
import signal
import subprocess
import time
import uuid
from gi.repository import Gio, GLib

parser = argparse.ArgumentParser(description="Capture a Zero Neon demo with Spectacle")
parser.add_argument("output", type=Path, help="New output folder")
parser.add_argument("--lead", type=float, default=0.17, help="Spectacle startup time, seconds")
args = parser.parse_args()
signal.signal(signal.SIGTERM, signal.default_int_handler)
signal.signal(signal.SIGHUP, signal.default_int_handler)
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)


def call(name, path, interface, method, params=None):
    result = bus.call_sync(name, path, interface, method, params, None,
                           Gio.DBusCallFlags.NONE, 3000, None)
    return result.unpack()


def status():
    return json.loads(call("org.zeroneon.FX", "/FX", "org.zeroneon.FX", "Status")[0])


manager = "org.kde.KWin.VirtualDesktopManager"
props = "org.freedesktop.DBus.Properties"


def desktops(method, params, interface=manager):
    return call("org.kde.KWin", "/VirtualDesktopManager", interface, method, params)


def get(key):
    return desktops("Get", GLib.Variant("(ss)", (manager, key)), props)[0]


def switch(key):
    desktops("Set", GLib.Variant("(ssv)", (manager, "current", GLib.Variant("s", key))), props)


initial = status()
if initial["locked"] or initial["quiet"]:
    raise SystemExit("Unlock Plasma and disable Do Not Disturb before capture.")
dest = args.output.resolve()
dest.mkdir(mode=0o700, parents=True, exist_ok=False)
original = get("current")
temp_name = "FX-" + uuid.uuid4().hex[:8]
temp_id = None
captures = []
try:
    # A layer-shell effect cancels KWin's Show Desktop. Instead, use a separate
    # workspace for a few seconds; only remove the exact ID created here.
    desktops("createDesktop", GLib.Variant("(us)", (get("count"), temp_name)))
    temp_id = next(key for _, key, name in get("desktops") if name == temp_name)
    switch(temp_id)
    time.sleep(1.12)
    if get("current") != temp_id or status()["locked"]:
        raise SystemExit("Capture desktop is unavailable.")
    subprocess.run([Path.home()/".local/bin/zero-fx", "demo"], check=True)
    start = time.monotonic()
    for offset, name in [(0.32, "ufo"), (1.25, "boom"), (2.02, "vhs"),
                         (2.43, "channel"), (3.66, "news"), (4.28, "news-2")]:
        time.sleep(max(0, start + offset - args.lead - time.monotonic()))
        if get("current") != temp_id or status()["locked"]:
            print("Desktop changed; stopping capture.")
            break
        path = dest / (name + ".png")
        job = subprocess.Popen(["spectacle", "-i", "-n", "-b", "-f", "-o", path])
        captures.append((job, path))
    for job, path in captures:
        if job.wait(timeout=7) or not path.is_file():
            raise RuntimeError(f"No screenshot: {path}")
        print(path.name, path.stat().st_size)
finally:
    for job, _ in captures:
        if job.poll() is None:
            job.terminate()
    if temp_id:
        if get("current") == temp_id:
            switch(original)
        desktops("removeDesktop", GLib.Variant("(s)", (temp_id,)))
        # Plasma 6.8 leaves a per-output tiling entry for the removed desktop.
        rc = Path.home()/".config/kwinrc"
        if rc.exists() and all(key != temp_id for _, key, _ in get("desktops")):
            pattern = r"^\[Tiling\]\[" + re.escape(temp_id) + r"\]\[([0-9a-f-]+)\]$"
            for output in re.findall(pattern, rc.read_text(), re.MULTILINE):
                for key in ("tiles", "padding"):
                    subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", "Tiling",
                                    "--group", temp_id, "--group", output, "--key", key, "--delete"],
                                   check=True)
print("Desktop restored:", get("current") == original, status())
