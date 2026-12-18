# Zero Neon — active terminal setup

`active.bash` is sourced by `~/.bashrc`. It uses the pinned Nix-managed
oh-my-posh 24.11.4 when available, with the original user-local binary as fallback.
This is a live shell hook, not a leftover installer.

Active configuration:

- `~/.config/oh-my-posh/zero-neon.omp.json`
- `~/.config/fastfetch/config.jsonc`
- `~/.config/fastfetch/arzi-blocks.ansi`
- `~/.config/kitty/zero-neon.conf`
- `~/.local/share/fonts/ZeroNeon/`

`ff` uses the configured ANSI/Unicode block logo in both Kitty and SSH.
An existing overdrive-rice palette can supply its generated fastfetch config.
`ffa` always prints the built-in Arch ASCII logo. A startup fetch is printed once per terminal session.
`NO_FASTFETCH=1 bash` disables that startup output.

Original logo source: https://archlinux.org/art/
https://archlinux.org/static/logos/archlinux-logo-white-scalable.svg
The neon remix is not an official Arch Linux logo variant.
The current ARZI block logo is generated from the user-supplied image;
see `config/fastfetch/README.md` and `tools/build-arzi-logo.py` in this archive.

Nerd Font: JetBrainsMono Nerd Font Mono, nerd-fonts 3.5.1.
Downloaded binaries/font archives were checked against their release hashes.
One-time installer/render scripts and duplicate staging configs were removed.
Backups and recorded checks remain under `~/.local/state/zero-shell/`.
