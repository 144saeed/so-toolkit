# Modern Interactive Shell Replacements
alias ls='eza --icons'
alias ll='eza -la --icons --git'
alias tree='eza --tree --icons'
alias mcat='bat --style=plain'
alias mfind='fd'
alias mgrep='rg'

# Unified SO CLI Shortcuts
alias so-dev='so dev init'
alias so-dev-up='so dev update'
alias so-bg='so bg'
alias so-update='so update'
alias so-clean='so clean'

# Fast Node Manager (fnm) auto-environment
if command -v fnm &>/dev/null; then
    eval "$(fnm env --use-on-cd)"
fi

# Reduce ESC key timeout in Zsh to avoid accidental Alt+Key triggers
export KEYTIMEOUT=1
bindkey -r '\ec' 2>/dev/null || true
bindkey -r '^[c' 2>/dev/null || true
