# OVERDRIVE // rice

Palette switching and a once-per-boot neon intro for Bash on Linux. Built
with Nix for x86_64 and aarch64. The default package includes Oh My Posh,
JetBrains Mono Nerd Font and Fastfetch. `#rice` is the CLI alone.

```bash
nix profile install github:Captain0hamu/overdrive-rice
# Add these lines to interactive Bash startup, after aliases:
export RICE_PROMPT="$HOME/.config/oh-my-posh/distrous-nixos.omp.json"
source <(rice init)
```

Point `RICE_PROMPT` at your own Oh My Posh JSON. Without one, the shell
keeps its existing prompt. Use JetBrainsMono Nerd Font Mono in Kitty.
The intro runs only in the first interactive local Kitty of each boot;
set `RICE_INTRO=0` before initialization to skip it. Ctrl+C skips animation.

```bash
rice                     # palette swatches
rice neon                # or matrix, cyberpunk, vaporwave, blood, monochrome
rice random
rice replay              # animation + Fastfetch
rice off                 # stop wallpaper motion
rice on
rice reset               # original prompt, terminal colours and wallpaper
```

Each switch reads your original prompt and `~/.config/fastfetch/config.jsonc`,
then writes overlays to `$XDG_STATE_HOME/overdrive-rice` (usually
`~/.local/state/overdrive-rice`). Reselect a palette after editing a source.
The Bash hook refreshes the prompt and Kitty colours on the next command.
Bare `fastfetch` uses the overlay; explicit arguments bypass it. Fastfetch
hex colours and the indexed colours from preset 31 are supported.

## Home Manager + Plasma 6

Add `inputs.rice.url = "github:Captain0hamu/overdrive-rice";` and
`inputs.rice.inputs.nixpkgs.follows = "nixpkgs";` to your flake. Pass
`inputs` via `extraSpecialArgs`. Example module:

```nix
{ inputs, pkgs, ... }:
let rice = inputs.rice.packages.${pkgs.stdenv.hostPlatform.system}.default;
in {
  home.packages = [ rice ];
  programs.bash.enable = true;
  programs.bash.initExtra = ''source ${rice}/share/overdrive-rice/init.bash'';
  xdg.dataFile."plasma/wallpapers/org.nixos.overdrive".source =
    "${rice}/share/plasma/wallpapers/org.nixos.overdrive";
}
```

For all-window Kitty reload, append `globinclude ../../.local/state/overdrive-rice/kitty.conf`
to `~/.config/kitty/kitty.conf` and `export RICE_KITTY_INCLUDE=1` before sourcing the hook.
Kitty requires a relative glob. Adjust it relative to the directory containing
`kitty.conf` if you use custom XDG paths. An absent file after `rice reset` is expected.
This uses Kitty's SIGUSR1 reload, not remote control.

In a local KDE session `rice` applies an accent and remembers the previous
selection colour for reset. With the plugin installed, standard local image
wallpapers get a CPU-driven tint, zoom, jitter and signal tears via KDE's
`cpu/all/usage` sensor. No images are bundled. Other wallpaper plugins are
skipped. Log back in after installing if Plasma has not discovered the plugin.
Set `RICE_PLASMA=0` to keep changes terminal-only.
