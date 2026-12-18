#!/usr/bin/env python3
"""Restore the saved native KDE appearance live, without restarting the session."""
import configparser
import os
from pathlib import Path
import shutil
import subprocess

home = Path.home()
state = home / ".local/state/zero-kde"
backup = Path((state / "latest").read_text().strip())
os.environ.update(XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}",
                  DBUS_SESSION_BUS_ADDRESS=f"unix:path=/run/user/{os.getuid()}/bus",
                  WAYLAND_DISPLAY="wayland-1", DISPLAY=":0", QT_QPA_PLATFORM="wayland")


def run(*args):
    return subprocess.check_output(args, text=True)


def kwin(path, method, *args):
    return run("qdbus6", "org.kde.KWin", path, method, *args)


subprocess.run(["plasma-apply-colorscheme", "ZeroBefore"], check=True)
subprocess.run(["plasma-apply-desktoptheme",
                (backup / "original-theme").read_text().strip()], check=True)
# Serialized native layout reuses existing desktops and recreates only the panels.
layout = (backup / "layout.js").read_text()
layout = layout.replace("plasma.loadSerializedLayout(layout);", """
var old = panels();
for (var i = 0; i < old.length; ++i) old[i].remove();
plasma.loadSerializedLayout(layout);
""")
print(run("qdbus6", "org.kde.plasmashell", "/PlasmaShell",
          "org.kde.PlasmaShell.evaluateScript", layout))
# Keep the new panel IDs; do not overwrite applet files under a running Plasma.
for name in ("kdeglobals", "kwinrc", "breezerc", "kcminputrc", "dolphinrc"):
    src = backup / "config" / name
    target = home / ".config" / name
    if src.exists():
        if name == "kwinrc":
            current = configparser.ConfigParser(interpolation=None)
            current.optionxform = str
            current.read(target)
            restored = configparser.ConfigParser(interpolation=None)
            restored.optionxform = str
            restored.read(src)
            for group in current.sections():
                if group == "Desktops" or group.startswith("Tiling"):
                    restored[group] = dict(current[group])
            with target.open("w") as f:
                restored.write(f, space_around_delimiters=False)
        else:
            shutil.copy2(src, target)
    elif name in (backup / "originally-absent").read_text().splitlines():
        target.unlink(missing_ok=True)
kwin("/KWin", "org.kde.KWin.reconfigure")
original = set((backup / "loaded-effects.txt").read_text().splitlines())
for effect in ("blur", "magiclamp", "wobblywindows", "squash"):
    method = "loadEffect" if effect in original else "unloadEffect"
    kwin("/Effects", "org.kde.kwin.Effects." + method, effect)
    if effect in original:
        kwin("/Effects", "org.kde.kwin.Effects.reconfigureEffect", effect)
print("Original palette, panels, wallpaper and effects restored. "
      "Additional virtual desktops are retained to avoid moving your windows.")
