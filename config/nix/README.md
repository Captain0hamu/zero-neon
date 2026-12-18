# Zero Nix — installed workstation configuration

Arch Linux x86_64; Nix 2.35.6, single-user, no extra Nix daemon.
Plasma/KWin, Kitty, fastfetch and GPU drivers remain managed by Arch.

`flake.nix` and `flake.lock` define the user-local CLI suite and development
shell. The nixpkgs registry is pinned to the exact lock-file revision.
oh-my-posh remains version 24.11.4. Only the official Nix cache is configured.

At an idle Bash prompt:

```sh
source ~/.bashrc
nx-dev       # GCC / GDB / clangd / CMake / Ninja development shell
nx-apply     # Reapply the locked CLI tool profile
nx-rollback  # Return to the previous CLI profile generation
nx-stress    # Overdrive wallpaper: 40%, 75%, 100% CPU for 10s each; Ctrl+C stops
```

Explicit updates only:

```sh
cd ~/.config/nix
cp flake.lock flake.lock.before-update
nix flake update nixpkgs
./activate.sh
```

Installed CLI tools include bat, btop, direnv, eza, fd, fzf, jq, just,
ripgrep, zoxide, uv, nix-output-monitor, nixfmt, nil, shellcheck, shfmt,
CMake, Ninja, make, pkg-config, Python, Git, delta, binutils, file, strace and stress-ng.

The native-development shell passed the C++20 build, CTest, clangd check
(zero errors), and GDB execution on this machine. One-time installers and
smoke-test fixtures were removed after verification. Pre-change configuration
and recorded checks are under `~/.local/state/zero-nix/`.

`env.bash` preserves Arch's desktop data paths; `interactive.bash` adds
zoxide/fzf/direnv hooks without replacing the prompt hook. Projects are never
automatically `direnv allow`ed. No scheduled GC or automatic updates are enabled.
