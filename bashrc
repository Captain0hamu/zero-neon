# >>> zero Nix environment >>>
if [ -r "$HOME/.config/nix/env.bash" ]; then
    . "$HOME/.config/nix/env.bash"
fi
# <<< zero Nix environment <<<

#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]\$ '

# >>> zero-neon prompt >>>
if [[ -r "$HOME/.local/share/zero-shell/active.bash" ]]; then
    source "$HOME/.local/share/zero-shell/active.bash"
fi
# <<< zero-neon prompt <<<

# >>> zero Nix interactive >>>
if [[ -r "$HOME/.config/nix/interactive.bash" ]]; then
    source "$HOME/.config/nix/interactive.bash"
fi
# <<< zero Nix interactive <<<
