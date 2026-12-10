# `so-toolkit` — Modular Ubuntu System Orchestrator & AI DevUtils CLI

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Managed by uv](https://img.shields.io/badge/managed%20by-uv-purple.svg)](https://github.com/astral-sh/uv)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`so-toolkit`** (`so`) is a modular, declarative CLI for Ubuntu (`amd64` / `x86_64`) provisioning, multi-source package orchestration, dynamic desktop wallpapers, and per-project AI context bundling.

## Highlights

- **Zero-Leak Plugin Architecture:** Auto-discovers built-in installers (`apt`, `apt_repo`, `flatpak`, `github`, `uv_tool`, `cargo`, `git_repo`, `custom`) plus external user plugins in `~/.config/so/plugins/*.py`.
- **XDG Config Layering:** Override or extend the built-in catalog without touching tracked files via `~/.config/so/catalog.toml`.
- **Security-First `sudo` Ordering:** `so update` and `so all` execute root `apt` operations upfront before running user-space downloads (note: `.deb` releases like Obsidian may prompt for `sudo` again if the credential cache expires).
- **AI-Ready Project DevUtils (`so dev`):** Scaffolds `just` + `ruff` / `cargo` + `repomix` workflows with token estimation and clipboard integration.
- **Zero-Daemon Wallpaper Engine (`so bg`):** Uses `systemd --user` timers and native GNOME `gsettings` with zero background CPU/RAM overhead.
- **Clean Exit (`so self-uninstall`):** Removes the CLI, `systemd` timer, and `~/.zshrc` block cleanly while keeping your installed apps intact.

## Quick Start

```bash
git clone https://github.com/144saeed/so-toolkit.git ~/Projects/so-toolkit
cd ~/Projects/so-toolkit
./bootstrap.sh
source ~/.zshrc

```

`bootstrap.sh` only installs base prerequisites (`curl`, `git`, `fzf`, `zsh`, `uv`) and links `so`—nothing from the catalog is installed automatically.

```bash
so doctor              # Verify environment & dependencies
so                     # Launch interactive fzf dashboard
so install --default   # Or install all core default packages

```

### Upgrading from `v1.2.x`

If you installed an earlier version before `so self-update` was added:

```bash
cd ~/Projects/so-toolkit && git pull && uv tool install --force --editable .
```

For future releases, simply run `so self-update`. If you previously initialized `devutils` in other repositories, run `so dev update` inside them to sync the updated templates.

## Documentation

- [Architecture & Plugin System](docs/architecture.md) — Plugin contracts, Mermaid diagram, and writing custom plugins
- [Catalog & XDG Overrides](docs/catalog-and-overrides.md) — All 8 installer methods and `~/.config/so/catalog.toml` examples
- [AI Project DevUtils Workflow](docs/devutils-workflow.md) — `just prep`, `repomix` bundles, and `ruff` integration
- [CLI Reference](docs/cli-reference.md) — Complete command and flag reference

## License

Released under the [MIT License](LICENSE).
