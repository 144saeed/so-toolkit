import importlib
import importlib.util
import pkgutil
from pathlib import Path

from so_manager.installers.base import InstallerPlugin

_REGISTRY: dict[str, InstallerPlugin] = {}
_DISCOVERED = False
USER_PLUGINS_DIR = Path.home() / ".config" / "so" / "plugins"


def register_installer(plugin: InstallerPlugin) -> None:
    if plugin.method:
        _REGISTRY[plugin.method] = plugin


def _discover_plugins() -> None:
    global _DISCOVERED
    if _DISCOVERED:
        return

    # 1. Built-in plugins
    pkg_dir = Path(__file__).resolve().parent
    for module_info in pkgutil.iter_modules([str(pkg_dir)]):
        if module_info.name in {"__init__", "base"}:
            continue
        importlib.import_module(f"so_manager.installers.{module_info.name}")

    # 2. External user plugins (~/.config/so/plugins/*.py)
    if USER_PLUGINS_DIR.is_dir():
        for py_file in sorted(USER_PLUGINS_DIR.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location(
                f"so_user_plugin_{py_file.stem}", py_file
            )
            if spec and spec.loader:
                try:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                except Exception as exc:  # noqa: BLE001
                    from rich.console import Console

                    Console().print(
                        f"[yellow][!] Failed to load user plugin '{py_file.name}': {exc}[/yellow]"
                    )

    _DISCOVERED = True


def get_installer(method: str) -> InstallerPlugin | None:
    _discover_plugins()
    return _REGISTRY.get(method)


def registered_methods() -> list[str]:
    _discover_plugins()
    return list(_REGISTRY.keys())
