import tomllib
from pathlib import Path

from rich.console import Console

from so_manager import get_repo_root
from so_manager.installers import get_installer, registered_methods
from so_manager.installers.base import CatalogItem

USER_CONFIG_DIR = Path.home() / ".config" / "so"
USER_CATALOG_PATH = USER_CONFIG_DIR / "catalog.toml"
_console = Console()
_WARNED_UNKNOWN_METHODS: set[str] = set()


def _read_toml(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"[so] Invalid TOML in {path}: {exc}") from None


def load_catalog() -> list[CatalogItem]:
    base_path = get_repo_root() / "data" / "catalog.toml"
    data = _read_toml(base_path)
    user_data = _read_toml(USER_CATALOG_PATH)

    for method, section in user_data.items():
        if not isinstance(section, dict):
            continue
        base_section = data.setdefault(method, {})
        for key, cfg in section.items():
            if not isinstance(cfg, dict):
                continue
            existing = base_section.get(key)
            if isinstance(existing, dict):
                existing.update(cfg)
            else:
                base_section[key] = dict(cfg)

    known_methods = set(registered_methods())
    items: list[CatalogItem] = []
    seen_keys: dict[str, str] = {}

    for method, section in data.items():
        if not isinstance(section, dict):
            continue
        if method not in known_methods:
            if method not in _WARNED_UNKNOWN_METHODS:
                _WARNED_UNKNOWN_METHODS.add(method)
                _console.print(
                    f"[yellow][!] Unknown catalog method [{method}] ignored.[/yellow]"
                )
            continue

        installer = get_installer(method)
        required_fields = installer.required if installer else ()

        for key, cfg in section.items():
            if not isinstance(cfg, dict) or not cfg.get("enabled", True):
                continue
            if key in seen_keys:
                raise SystemExit(
                    f"[so] Duplicate catalog key '{key}' in [{method}.{key}] "
                    f"(already defined in [{seen_keys[key]}.{key}])."
                )
            seen_keys[key] = method

            missing = [f for f in required_fields if f not in cfg]
            if missing:
                raise SystemExit(
                    f"[so] Catalog entry [{method}.{key}] missing required field(s): "
                    f"{', '.join(missing)}"
                )

            items.append(
                CatalogItem(
                    key=key,
                    method=method,
                    profile=cfg.get("profile", "core"),
                    default=bool(cfg.get("default", False)),
                    category=cfg.get("category", "General"),
                    desc=cfg.get("desc", ""),
                    raw=cfg,
                )
            )
    return items


def init_user_config() -> Path:
    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not USER_CATALOG_PATH.exists():
        USER_CATALOG_PATH.write_text(
            "# Personal user overrides and custom packages for so-toolkit\n"
            "# Any entry here merges with or overrides built-in catalog.toml items.\n\n",
            encoding="utf-8",
        )
    return USER_CATALOG_PATH
