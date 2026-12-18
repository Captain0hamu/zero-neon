#!/usr/bin/env bash
set -euo pipefail
export LANG=C.UTF-8
source "$HOME/.config/nix/env.bash"
if ! command -v nix >/dev/null 2>&1; then
    printf >&2 'Nix is not installed. First run: ~/.config/nix/install-nix.sh\n'
    exit 20
fi
flake="path:$HOME/.config/nix"
if [[ ! -f "$HOME/.config/nix/flake.lock" ]]; then
    printf >&2 'Missing flake.lock; refusing an unpinned tool installation.\n'
    exit 21
fi
mkdir -p "$(dirname "$ZERO_NIX_PROFILE")"
nix flake check "$flake" --no-build --no-update-lock-file
revision=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["nodes"]["nixpkgs"]["locked"]["rev"])' \
    "$HOME/.config/nix/flake.lock")
nix registry add nixpkgs "github:NixOS/nixpkgs/$revision"
if [[ -f "$ZERO_NIX_PROFILE/manifest.json" ]]; then
    nix profile upgrade --profile "$ZERO_NIX_PROFILE" --all --no-update-lock-file
else
    nix profile add --profile "$ZERO_NIX_PROFILE" "$flake#default" --no-update-lock-file
fi
printf '\nActive user-local tool profile:\n'
nix profile list --profile "$ZERO_NIX_PROFILE"
printf '\nOpen a new shell, or at an idle prompt run: source ~/.bashrc\n'
