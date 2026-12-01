# `so-toolkit` — Modular Ubuntu System Orchestrator & AI DevUtils CLI

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Managed by uv](https://img.shields.io/badge/managed%20by-uv-purple.svg)](https://github.com/astral-sh/uv)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`so-toolkit`** (`so`) is a modular, declarative CLI for Ubuntu provisioning, multi-source package orchestration, dynamic desktop wallpapers, and per-project AI context bundling.

## Highlights

- **Zero-Leak Plugin Architecture:** Auto-discovers built-in installers (`apt`, `apt_repo`, `flatpak`, `github`, `uv_tool`, `git_repo`, `custom`) plus external user plugins in `~/.config/so/plugins/*.py`.
- **XDG Config Layering:** Override or extend the built-in catalog without touching tracked files via `~/.config/so/catalog.toml`.
- **Security-First `sudo` Ordering:** `so update` and `so all` execute root `apt` operations upfront in a single prompt before running user-space downloads.
- **AI-Ready Project DevUtils (`so dev`):** Scaffolds `just` + `ruff` + `repomix` workflows with token estimation and clipboard integration.
- **Zero-Daemon Wallpaper Engine (`so bg`):** Uses `systemd --user` timers and native GNOME `gsettings` with zero background CPU/RAM overhead.
- **Clean Exit (`so self-uninstall`):** Removes the CLI, `systemd` timer, and `~/.zshrc` block cleanly while keeping your installed apps intact.

## Quick Start

```bash
git clone [https://github.com/144saeed/so-toolkit.git](https://github.com/144saeed/so-toolkit.git) ~/Projects/so-toolkit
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

## Documentation

* [Architecture & Plugin System](https://www.google.com/search?q=docs/architecture.md) — Plugin contracts, Mermaid diagram, and writing custom plugins
* [Catalog & XDG Overrides](https://www.google.com/search?q=docs/catalog-and-overrides.md) — All 7 installer methods and `~/.config/so/catalog.toml` examples
* [AI Project DevUtils Workflow](https://www.google.com/search?q=docs/devutils-workflow.md) — `just prep`, `repomix` bundles, and `ruff` integration
* [CLI Reference](https://www.google.com/search?q=docs/cli-reference.md) — Complete command and flag reference

## License

Released under the [MIT License](https://www.google.com/search?q=LICENSE).
