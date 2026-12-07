# Architecture & Plugin System

`so-toolkit` is built as a **Modular Monolith** with zero-leak plugin discovery. Installation methods are plugins; system-wide upgrade and cleanup phases for APT and Flatpak are built into the CLI.

## System Overview

```mermaid
flowchart TD
    CLI[Typer CLI / fzf UI] --> Registry[Catalog Registry]
    Registry -->|Merges| Builtin[data/catalog.toml]
    Registry -->|Overrides| UserCfg[~/.config/so/catalog.toml]
    CLI --> Discovery[Plugin Auto-Discovery]
    Discovery -->|pkgutil| BuiltinPlugins[src/so_manager/installers/*.py]
    Discovery -->|importlib| UserPlugins[~/.config/so/plugins/*.py]
    Discovery --> Base[InstallerPlugin ABC]

```

## Core Contracts

Every installer inherits from `InstallerPlugin` (`src/so_manager/installers/base.py`):

* `method: str` — The TOML section key (e.g., `apt`, `flatpak`, `github`).
* `supports_upgrade: bool` — If `True`, `so update` and `so all` will automatically upgrade installed items of this type.
* `is_installed(item: CatalogItem) -> bool` — Checks current system state.
* `install(item: CatalogItem) -> None` — Performs installation or upgrade.

## Writing a Custom Plugin

Drop any `.py` file into `~/.config/so/plugins/` (files starting with `_` are ignored). It will be auto-discovered at runtime:

```python
from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin


class CargoInstaller(InstallerPlugin):
    method = "cargo"
    supports_upgrade = True

    def is_installed(self, item: CatalogItem) -> bool:
        from so_manager.utils import is_binary_installed

        return is_binary_installed(item.raw.get("binary", item.key))

    def install(self, item: CatalogItem) -> None:
        import subprocess

        subprocess.run(["cargo", "install", item.raw["package"]], check=True)


register_installer(CargoInstaller())
```

Then use `[cargo.ripgrep]` directly in `~/.config/so/catalog.toml`.

## Execution Order & `sudo` Security

`so update` and `so all` execute in three phases: `sudo apt` operations first (Phase 1), `flatpak` updates (Phase 2), and managed `github`, `uv_tool`, `git_repo`, and `custom` tools (Phase 3). Running `apt` upfront avoids keeping `sudo` credentials alive during slow user-space transfers, though `.deb`-based GitHub releases may still request `sudo` when installed in Phase 3.
