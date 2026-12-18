"""Render palette overlays without writing to managed configuration files."""
import colorsys
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import shutil
import runpy
import fcntl

base = Path(__file__).parent
config = Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config"))
state = Path(os.getenv("XDG_STATE_HOME", Path.home() / ".local/state")) / "overdrive-rice"
state.mkdir(parents=True, exist_ok=True)
current = state / "theme"
prompt = Path(os.getenv("RICE_PROMPT", config / "oh-my-posh/zero-neon.omp.json"))
fetch = config / "fastfetch/config.jsonc"
plasma = ("KDE" in os.getenv("XDG_CURRENT_DESKTOP", "") and
          not os.getenv("SSH_CONNECTION") and os.getenv("RICE_PLASMA") != "0" and
          shutil.which("plasma-apply-colorscheme"))
# Accent, cyan channel, highlight, deep contrast, terminal background.
palettes = {
    "neon":       ("#ff22cb", "#00ebff", "#ffe600", "#7725ff", "#232627"),
    "cyberpunk":  ("#ffed00", "#00efff", "#ff9552", "#0050bb", "#070c22"),
    "matrix":     ("#34ff59", "#42ed95", "#baff45", "#006339", "#001607"),
    "vaporwave":  ("#ff75d6", "#61f4ff", "#ffc0a4", "#8b36cf", "#241034"),
    "blood":      ("#ff314b", "#ff7259", "#ffb88b", "#ab0737", "#1d0309"),
    "monochrome": ("#f0f0f0", "#bebebe", "#ffffff", "#525252", "#101010"),
}


def wallpaper(reset=False, **settings):
    if not plasma:
        return
    data = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local/share"))
    if not (data / "plasma/wallpapers/org.nixos.overdrive/metadata.json").is_file():
        return
    # Only keys and values defined below reach the Plasma script.
    script = "var reset=" + json.dumps(reset) + """; var ds = desktops();
    for (var i=0; i<ds.length; ++i) {
      var d=ds[i];
      if (reset) {
        if (d.wallpaperPlugin==="org.nixos.overdrive") d.wallpaperPlugin="org.kde.image";
        continue;
      }
      if (d.wallpaperPlugin!=="org.kde.image" && d.wallpaperPlugin!=="org.nixos.overdrive") continue;
      d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
      var image=d.readConfig("Image","");
      if (!/^file:.*\\.(png|jpg|jpeg|webp|avif|bmp|gif)$/i.test(image)) continue;
      d.wallpaperPlugin="org.nixos.overdrive";
      d.currentConfigGroup=["Wallpaper","org.nixos.overdrive","General"];
      d.writeConfig("Image",image);
    """
    for key, value in settings.items():
        script += f"d.writeConfig({json.dumps(key)}, {json.dumps(value)});\n"
    script += '} print(ds.length);'
    subprocess.run(["busctl", "--user", "call", "org.kde.plasmashell", "/PlasmaShell",
                    "org.kde.PlasmaShell", "evaluateScript", "s", script],
                   stdout=subprocess.DEVNULL, check=True, timeout=6)


def write(path, text):
    temp = path.with_suffix(path.suffix + ".new")
    temp.write_text(text)
    temp.replace(path)


def render(name):
    accent, cool, bright, deep, bg = palettes[name]

    def recolor(match):
        original = match[0]
        rgb = [v / 255 for v in bytes.fromhex(original[1:])]
        hue, saturation, value = colorsys.rgb_to_hsv(*rgb)
        if saturation < .1 or value < .35:
            return original
        if value < .65:
            return deep
        if .11 <= hue < .25:
            return bright
        if .25 <= hue < .63:
            return cool
        return accent

    for source, target in ((prompt, "prompt.omp.json"), (fetch, "fetch.jsonc")):
        if not source.is_file():
            (state / target).unlink(missing_ok=True)
            continue
        text = re.sub(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])", recolor, source.read_text())
        if source == fetch:
            for index, color in zip((166, 196, 208, 220, 46, 51),
                                    (deep, accent, cool, bright, cool, accent)):
                text = text.replace("{#@%d}" % index, "{#" + color + "}")
        write(state / target, text)

    colors = [bg, accent, cool, bright, cool, accent, bright, "#f0f0f0"]
    kitty = f"""background {bg}
foreground #f8f8ff
cursor {accent}
selection_background {deep}
selection_foreground #ffffff
active_tab_background {accent}
active_tab_foreground {bg}
inactive_tab_background {bg}
inactive_tab_foreground {cool}
"""
    kitty += "".join(f"color{i} {c}\n" for i, c in enumerate(colors + ["#888888"] + colors[1:]))
    write(state / "kitty.conf", kitty)


def theme(name):
    reset = name == "reset"
    if reset:
        for file in ("prompt.omp.json", "fetch.jsonc", "kitty.conf"):
            (state / file).unlink(missing_ok=True)
    else:
        render(name)
    write(current, name + "\n")
    print(f"OVERDRIVE // {name.upper()}")
    if os.getenv("RICE_KITTY_INCLUDE") == "1" and os.getenv("KITTY_WINDOW_ID") and not os.getenv("SSH_CONNECTION"):
        subprocess.run(["pkill", "-USR1", "-u", str(os.getuid()), "-x", r"kitty|\.kitty-wrapped"])
    if plasma:
        backup = state / "selection"
        if reset:
            wallpaper(reset=True)
            if not backup.exists():
                return
            accent = backup.read_text()
        else:
            if not backup.exists():
                rgb = subprocess.check_output(["kreadconfig6", "--file", "kdeglobals", "--group",
                    "Colors:Selection", "--key", "BackgroundNormal", "--default", "61,174,233"],
                    text=True).strip()
                write(backup, "#" + bytes(map(int, rgb.split(",")[:3])).hex())
            accent = palettes[name][0]
            wallpaper(Style=name, Accent=accent)
        subprocess.run([plasma, "--accent-color", accent], timeout=10, check=True)
        if reset:
            backup.unlink()


def main():
    active = current.read_text().strip() if current.exists() else "reset"
    arg = sys.argv[1] if len(sys.argv) == 2 else "help"
    if arg in ("help", "--help", "list", "status"):
        print(f"ARCH // OVERDRIVE   [{active}]")
        for name, colors in palettes.items():
            swatch = "".join("\033[38;2;%d;%d;%dm██" % tuple(bytes.fromhex(c[1:])) for c in colors[:4])
            print(f"  {swatch}\033[0m  rice {name}")
        print("  rice random | reset | on | off | replay | init")
    elif arg == "init":
        print((base / "init.bash").read_text())
    elif arg == "replay":
        runpy.run_path(str(base / "intro.py"))
        args = ["--config", str(state / "fetch.jsonc")] if (state / "fetch.jsonc").exists() else []
        subprocess.run(["fastfetch", *args], check=True)
    elif arg in ("on", "off"):
        data = Path(os.getenv("XDG_DATA_HOME", Path.home() / ".local/share"))
        if not plasma or not (data / "plasma/wallpapers/org.nixos.overdrive/metadata.json").exists():
            sys.exit("CPU effects require a local Plasma session and the wallpaper plugin.")
        wallpaper(Motion=arg == "on")
        print("CPU effects:", arg)
    elif arg == "random":
        theme(random.choice([name for name in palettes if name != active]))
    elif arg in palettes or arg == "reset":
        theme(arg)
    else:
        sys.exit("Unknown preset. Run rice to list themes.")


if __name__ == "__main__":
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main()
