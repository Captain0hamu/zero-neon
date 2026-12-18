# Native Bash + a pinned oh-my-posh binary; no shell framework or startup network.
[[ $- == *i* ]] || return
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac

ff() { fastfetch "$@"; }
ffa() { command fastfetch --logo-type builtin --logo Arch "$@"; }

__zero_omp="$HOME/.local/state/nix/profiles/zero-tools/bin/oh-my-posh"
if [[ ! -x "$__zero_omp" ]]; then
    __zero_omp="$HOME/.local/bin/oh-my-posh"
fi
if [[ -r "$HOME/.local/share/overdrive-rice/current/share/overdrive-rice/init.bash" && -x "$HOME/.local/bin/rice" ]]; then
    source "$HOME/.local/share/overdrive-rice/current/share/overdrive-rice/init.bash"
elif [[ ${TERM-} != dumb && -x "$__zero_omp" ]]; then
    eval "$("$__zero_omp" init bash \
        --config "$HOME/.config/oh-my-posh/zero-neon.omp.json")"
fi

# One fetch per terminal session, not every `source ~/.bashrc` or nested bash.
if [[ -t 1 && ${TERM-} != dumb && -z ${ZERO_FETCH_SHOWN-} ]]; then
    export ZERO_FETCH_SHOWN=1
    if [[ -z ${NO_FASTFETCH-} ]]; then
        ff
    fi
fi
