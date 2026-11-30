import tomllib
from pathlib import Path

from so_manager import get_repo_root
from so_manager.installers import registered_methods
from so_manager.installers.base import CatalogItem

USER_CONFIG_DIR = Path.home() / ".config" / "so"
USER_CATALOG_PATH = USER_CONFIG_DIR / "catalog.toml"


def _parse_catalog_file(path: Path) -> dict[str, CatalogItem]:
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    parsed: dict[str, CatalogItem] = {}
    methods = set(registered_methods()) | {
        "apt",
        "apt_repo",
        "flatpak",
        "github",
        "custom",
        "git_repo",
        "uv_tool",
    }

    for method in methods:
        section = data.get(method, {})
        if not isinstance(section, dict):
            continue
        for key, cfg in section.items():
            parsed[f"{method}.{key}"] = CatalogItem(
                key=key,
                method=method,
                profile=cfg.get("profile", "core"),
                default=bool(cfg.get("default", False)),
                category=cfg.get("category", "General"),
                desc=cfg.get("desc", ""),
                raw=cfg,
            )
    return parsed


def load_catalog() -> list[CatalogItem]:
    base_path = get_repo_root() / "data" / "catalog.toml"
    merged = _parse_catalog_file(base_path)
    user_items = _parse_catalog_file(USER_CATALOG_PATH)
    merged.update(user_items)
    return list(merged.values())


def init_user_config() -> Path:
    USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not USER_CATALOG_PATH.exists():
        USER_CATALOG_PATH.write_text(
            "# Personal user overrides and custom packages for so-toolkit\n"
            "# Any entry here merges with or overrides built-in catalog.toml items.\n\n",
            encoding="utf-8",
        )
    return USER_CATALOG_PATH
