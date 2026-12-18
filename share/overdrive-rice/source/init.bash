[[ $- == *i* ]] || return 0
_rice_dir=${XDG_STATE_HOME:-$HOME/.local/state}/overdrive-rice
_rice_base=${RICE_PROMPT:-${XDG_CONFIG_HOME:-$HOME/.config}/oh-my-posh/zero-neon.omp.json}
export RICE_PROMPT=$_rice_base
_rice_last=
_rice_sync() {
    local rc=$? name=reset path=$_rice_base
    if [[ -r $_rice_dir/theme ]]; then name=$(<"$_rice_dir/theme"); fi
    if [[ $_rice_last != "$name" ]]; then
        _rice_last=$name
        if [[ $name != reset && -r $_rice_dir/prompt.omp.json ]]; then
            path=$_rice_dir/prompt.omp.json
        fi
        if [[ ${TERM-} != dumb && -r $path ]] && command -v oh-my-posh >/dev/null; then
            eval "$(oh-my-posh init bash --config "$path" --print)"
        fi
        if [[ -n ${KITTY_WINDOW_ID:-} && -z ${SSH_CONNECTION:-} && -t 1 &&
              ${RICE_KITTY_INCLUDE:-0} != 1 ]]; then
            if [[ $name == reset ]]; then
                printf '\e]104\a\e]110\a\e]111\a\e]112\a'
            elif [[ -r $_rice_dir/kitty.conf ]]; then
                local key color
                while read -r key color; do
                    [[ $color =~ ^#[0-9a-fA-F]{6}$ ]] || continue
                    case $key in
                        foreground) printf '\e]10;%s\a' "$color" ;;
                        background) printf '\e]11;%s\a' "$color" ;;
                        cursor) printf '\e]12;%s\a' "$color" ;;
                        color[0-9]|color1[0-5]) printf '\e]4;%s;%s\a' "${key#color}" "$color" ;;
                    esac
                done < "$_rice_dir/kitty.conf"
            fi
        fi
    fi
    return "$rc"
}
_rice_sync
if [[ " ${PROMPT_COMMAND[*]} " != *" _rice_sync "* ]]; then
    PROMPT_COMMAND=(_rice_sync "${PROMPT_COMMAND[@]}")
fi
unalias fastfetch 2>/dev/null || :
fastfetch() {
    if [[ $# == 0 && -s $_rice_dir/fetch.jsonc ]]; then
        command fastfetch --config "$_rice_dir/fetch.jsonc"
    else
        command fastfetch "$@"
    fi
}
complete -W 'neon cyberpunk matrix vaporwave blood monochrome random reset replay on off' rice
if [[ -n ${KITTY_WINDOW_ID:-} && -z ${SSH_CONNECTION:-} && -z ${SSH_TTY:-} &&
      $TERM == xterm-kitty && -t 0 && -t 1 && -z ${BASH_EXECUTION_STRING:-} &&
      ${RICE_INTRO:-1} != 0 && -z ${NO_FASTFETCH:-} ]] &&
    mkdir -p "$_rice_dir" &&
    ( flock -x 9
      boot=$(</proc/sys/kernel/random/boot_id)
      [[ -f $_rice_dir/boot && $(<"$_rice_dir/boot") == "$boot" ]] && exit 1
      printf '%s\n' "$boot" > "$_rice_dir/boot"
    ) 9>"$_rice_dir/intro.lock"; then
    command rice replay && export ZERO_FETCH_SHOWN=1
fi
