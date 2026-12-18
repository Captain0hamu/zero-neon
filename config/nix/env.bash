# This file is also safe before .bashrc's non-interactive early return.
if [ -r "$HOME/.nix-profile/etc/profile.d/nix.sh" ] && [ "${__ZERO_NIX_BOOTSTRAP_SOURCED-}" != 1 ]; then
    __zero_xdg_was_set=${XDG_DATA_DIRS+x}
    __zero_xdg_value=${XDG_DATA_DIRS-}
    . "$HOME/.nix-profile/etc/profile.d/nix.sh"
    # Keep Arch's desktop data search paths; only CLI paths are being managed.
    if [ "$__zero_xdg_was_set" = x ]; then
        export XDG_DATA_DIRS="$__zero_xdg_value"
    else
        unset XDG_DATA_DIRS
    fi
    unset __zero_xdg_was_set __zero_xdg_value
    __ZERO_NIX_BOOTSTRAP_SOURCED=1
fi
export NIX_PATH="${NIX_PATH:-nixpkgs=flake:nixpkgs}"
export ZERO_NIX_PROFILE="$HOME/.local/state/nix/profiles/zero-tools"
if [ -d "$ZERO_NIX_PROFILE/bin" ]; then
    case ":$PATH:" in
        *":$ZERO_NIX_PROFILE/bin:"*) ;;
        *) export PATH="$ZERO_NIX_PROFILE/bin:$PATH" ;;
    esac
fi
