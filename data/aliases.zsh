# Modern Interactive Shell Replacements
alias ls='eza --icons'
alias ll='eza -la --icons --git'
alias tree='eza --tree --icons'
command -v batcat >/dev/null 2>&1 && alias bat='batcat'
command -v fdfind >/dev/null 2>&1 && alias fd='fdfind'
alias mcat='bat --style=plain'
alias mfind='fd'
alias mgrep='rg'

# Unified SO CLI Shortcuts
alias so-dev='so dev init'
alias so-dev-up='so dev update'
alias so-bg='so bg'
alias so-update='so update'
alias so-clean='so clean'

# Rust / Cargo toolchain binaries
if [ -d "$HOME/.cargo/bin" ]; then
    export PATH="$HOME/.cargo/bin:$PATH"
fi

# Fast Node Manager (fnm) auto-environment
if command -v fnm &>/dev/null; then
    eval "$(fnm env --use-on-cd)"
fi

if command -v starship &>/dev/null; then
    eval "$(starship init zsh)"
fi

if command -v zoxide &>/dev/null; then
    eval "$(zoxide init zsh)"
fi

# Load external shell toolkits installed via [git_repo.*] (install_mode = "shell_source")
if [ -d "$HOME/.config/so/plugins.d" ]; then
    for plugin_file in "$HOME/.config/so/plugins.d"/*.zsh(N); do
        source "$plugin_file"
    done
fi

# Reduce ESC key timeout in Zsh to avoid accidental Alt+Key triggers
export KEYTIMEOUT=1
bindkey -r '\ec' 2>/dev/null || true
bindkey -r '^[c' 2>/dev/null || true
