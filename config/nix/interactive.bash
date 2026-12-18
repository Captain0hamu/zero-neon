[[ $- == *i* ]] || return

# Add hooks after oh-my-posh, so direnv/zoxide can retain the installed prompt.
if command -v direnv >/dev/null 2>&1 && [[ -z ${__ZERO_DIRENV_HOOK-} ]]; then
    eval "$(direnv hook bash)"
    __ZERO_DIRENV_HOOK=1
fi
if command -v zoxide >/dev/null 2>&1 && [[ -z ${__ZERO_ZOXIDE_HOOK-} ]]; then
    eval "$(zoxide init bash)"
    __ZERO_ZOXIDE_HOOK=1
fi
if command -v fzf >/dev/null 2>&1 && [[ -z ${__ZERO_FZF_HOOK-} ]]; then
    source <(fzf --bash)
    __ZERO_FZF_HOOK=1
fi

nx-apply() { "$HOME/.config/nix/activate.sh"; }
nx-dev() { command nix develop "path:$HOME/.config/nix#default" "$@"; }
nx-rollback() { command nix profile rollback --profile "$ZERO_NIX_PROFILE" "$@"; }

# Exercise all three Overdrive wallpaper stages. Keep the trap local to this run.
nx-stress() (
    trap 'exit 130' INT
    local load
    for load in 40 75 100; do
        printf 'CPU: %s%% (10s)\n' "$load"
        command stress-ng --cpu 0 --cpu-load "$load" --timeout 10s || return
    done
)
