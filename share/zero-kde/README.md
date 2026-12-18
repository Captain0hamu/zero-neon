# Zero Neon — active KDE appearance

Native Plasma/KWin 6.8.4 components only: Zero Neon user color scheme,
floating dock, floating status panel, and a CPU/RAM/network telemetry rail.
Native blur, Magic Lamp and Wobbly Windows effects are enabled.
No external plasmoid, compiled decoration plugin or extra wallpaper daemon.

Active animated wallpaper:
`~/Pictures/ZeroNeon/NeonCat.gif` (80 frames, 12.5 fps, 6.4-second loop).
Plasma's built-in image wallpaper plays it; the original still images remain
in `~/Pictures/WallpaperSlideshow/`.

Current settings live in the normal `~/.config` KDE files.
`hud.js` is the idempotent telemetry configuration definition;
`remove-hud.js` removes only that telemetry panel through the native API.
One-time setup and wallpaper-render scripts were removed after verification.

Original-appearance rollback:

```sh
python3 ~/.local/share/zero-kde/restore.py
```

The rollback retains virtual desktops to avoid moving open windows.
Appearance snapshots are in `~/.local/state/zero-kde/`.
The pre-Nix/HUD-stage layout is also saved under `~/.local/state/zero-nix/`.
Do not copy applet config files over a running Plasma; use the rollback API.
