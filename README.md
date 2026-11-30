# `so-toolkit` — Modular Ubuntu System Orchestrator & AI DevUtils CLI

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Managed by uv](https://img.shields.io/badge/managed%20by-uv-purple.svg)](https://github.com/astral-sh/uv)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`so-toolkit`** (`so`) is a modular, declarative command-line orchestrator for Ubuntu systems and AI-assisted software development workflows. It unifies fresh-machine provisioning, multi-source package management, external Git toolkit integration, dynamic desktop wallpapers, and per-project AI context bundling into a single fast CLI.

---

## Core Architecture

`so-toolkit` follows a **Modular Monolith** design built around auto-discovered installer plugins and XDG configuration layering:

1. **Plugin-Based Package & Toolkit Registry (`so install`, `so list`, `so update`):**
   * **`apt` & `apt_repo`**: Standard Ubuntu packages and third-party repositories with automatic GPG keyring management.
   * **`flatpak`**: Flathub desktop applications.
   * **`github`**: Direct binary and `.deb` releases fetched from GitHub Releases API.
   * **`uv_tool`**: Isolated global Python CLI tools (such as `ruff`) managed via `uv`.
   * **`git_repo`**: Clones external GitHub toolkits into `~/.local/share/so/repos/` and integrates them via `uv_tool`, `~/.local/bin` symlinks, or Zsh plugin sourcing.
   * **`custom`**: Specialized installers (e.g., `uv`, `fnm`, Zotero, VS Code extensions sync).
2. **XDG User Configuration Layering (`~/.config/so/catalog.toml`):**
   * Built-in `data/catalog.toml` provides curated `core`, `science`, and `extra` profiles.
   * Run `so config init` to create `~/.config/so/catalog.toml` for personal overrides and custom repositories without modifying tracked repository files.
3. **AI-Ready Project DevUtils (`so dev init` / `so dev update`):**
   * Scaffolds a self-contained `justfile` + `devutils/` workflow in any repository.
   * Generates clean directory trees (`just tree-all`), packs token-estimated XML context bundles via `repomix` (`just mix <profile>`), copies bundles directly to the Wayland/X11 clipboard (`just clip <target>`), and runs `ruff` formatting/linting prior to bundling (`just prep`).
4. **Dynamic Wallpaper Engine (`so bg`):**
   * Resolution-aware wallpaper fetcher supporting Wallhaven and Bing with automatic cache retention and `systemd --user` timers.
5. **Environment Diagnostics (`so doctor`):**
   * Verifies CLI dependencies, `PATH` configuration, XDG config state, and background timers with actionable remediation hints.

---

## Quick Start

```bash
git clone https://github.com/144saeed/so-toolkit.git ~/Projects/so-toolkit
cd ~/Projects/so-toolkit
./bootstrap.sh
source ~/.zshrc
```

Verify your environment and launch the interactive `fzf` dashboard:

```bash
so doctor
so
```

---

## CLI Reference

### System & Package Management

| Command | Description |
| --- | --- |
| `so` | Launch interactive `fzf` main menu |
| `so list [--profile core\|science\|extra]` | Display catalog items and current installation status |
| `so install` | Interactively select packages via `fzf` |
| `so install --default` | Install all items marked `default = true` |
| `so install --profile science` | Install all items belonging to a specific profile |
| `so install <key1> <key2>` | Install specific catalog entries by key |
| `so update` | Upgrade installed GitHub/custom/git tools, APT, and Flatpak packages |
| `so clean` | Clean user trash, thumbnail caches, APT cache, and unused Flatpak runtimes |
| `so doctor` | Inspect system dependencies, `PATH`, user config, and systemd timers |

### Project AI DevUtils (`so dev`)

| Command | Description |
| --- | --- |
| `so dev init [path]` | Initialize `justfile` and `devutils/` scaffolding in a project |
| `so dev update [path]` | Upgrade core `devutils` scripts without touching `bundles.json` or `project.just` |
| `just prep` | Run `ruff check --fix` & `ruff format` (if Python), then rebuild all trees and bundles |
| `just mix <profile>` | Pack a specific Repomix bundle defined in `devutils/configs/bundles.json` |
| `just clip <target>` | Copy a generated bundle or tree report directly to the system clipboard |

### Personal Overrides (`~/.config/so/catalog.toml`)

Initialize your personal override catalog:

```bash
so config init
```

Add custom external GitHub toolkits or override default flags in `~/.config/so/catalog.toml`:

```toml
[git_repo.my_custom_toolkit]
profile = "core"
default = true
category = "Toolkits"
desc = "Personal GitHub CLI toolkit"
url = "https://github.com/username/repo.git"
install_mode = "uv_tool" # options: uv_tool | symlink | shell_source
```

---

## License

Released under the [MIT License](LICENSE).
