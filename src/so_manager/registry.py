from dataclasses import dataclass, field
from pathlib import Path
import shutil
import subprocess
import tomllib
from so_manager import get_repo_root


@dataclass
class CatalogItem:
    key: str
    method: str  # apt | apt_repo | flatpak | github | custom
    profile: str
    default: bool
    category: str
    desc: str
    raw: dict = field(default_factory=dict)

    def is_installed(self) -> bool:
        if self.method == "apt":
            pkgs = self.raw.get("packages", [])
            if not pkgs:
                return False
            res = subprocess.run(
                ["dpkg-query", "-W", "-f=${Status}\n", *pkgs],
                capture_output=True,
                text=True,
            )
            installed_lines = [
                line for line in res.stdout.splitlines() if "install ok installed" in line
            ]
            return len(installed_lines) == len(pkgs)

        if self.method == "apt_repo":
            binary = self.raw.get("binary", "")
            return bool(shutil.which(binary))

        if self.method == "flatpak":
            if not shutil.which("flatpak"):
                return False
            app_id = self.raw.get("app_id", "")
            res = subprocess.run(
                ["flatpak", "info", app_id],
                capture_output=True,
                text=True,
            )
            return res.returncode == 0

        if self.method in {"github", "custom"}:
            binary = self.raw.get("binary", "")
            if not binary:
                return False
            if binary.startswith("/"):
                return Path(binary).exists()
            return bool(shutil.which(binary))

        return False


def load_catalog() -> list[CatalogItem]:
    catalog_path = get_repo_root() / "data" / "catalog.toml"
    data = tomllib.loads(catalog_path.read_text(encoding="utf-8"))
    items: list[CatalogItem] = []

    for method in ("apt", "apt_repo", "flatpak", "github", "custom"):
        section = data.get(method, {})
        for key, cfg in section.items():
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
