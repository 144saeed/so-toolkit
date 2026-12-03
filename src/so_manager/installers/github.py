import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()
BIN_DIR = Path.home() / ".local" / "bin"
VERSIONS_FILE = Path.home() / ".local" / "share" / "so" / "versions.json"


def _load_versions() -> dict[str, str]:
    if not VERSIONS_FILE.exists():
        return {}
    try:
        return json.loads(VERSIONS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_version(key: str, tag: str) -> None:
    if not tag or tag == "unknown":
        return
    VERSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    versions = _load_versions()
    versions[key] = tag
    VERSIONS_FILE.write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")


def _remove_version(key: str) -> None:
    versions = _load_versions()
    if key in versions:
        del versions[key]
        VERSIONS_FILE.write_text(
            json.dumps(versions, indent=2) + "\n", encoding="utf-8"
        )


class GitHubReleaseInstaller(InstallerPlugin):
    method = "github"
    supports_upgrade = True

    def is_installed(self, item: CatalogItem) -> bool:
        from so_manager.utils import is_binary_installed

        return is_binary_installed(item.raw.get("binary", ""))

    def install(self, item: CatalogItem) -> None:
        _install_github_release(item)

    def uninstall(self, item: CatalogItem) -> None:
        if item.raw.get("install_type") == "deb":
            console.print(
                f"[yellow][!] '{item.key}' was installed via .deb; remove it with 'sudo apt remove {item.raw['binary']}'.[/yellow]"
            )
            return
        targets = [item.raw["binary"], *item.raw.get("extra_binaries", [])]
        for target_bin in targets:
            (BIN_DIR / target_bin).unlink(missing_ok=True)
        _remove_version(item.key)
        console.print(f"[green][✔] {item.key} binaries removed from {BIN_DIR}.[/green]")


def _install_github_release(item: CatalogItem) -> None:
    repo = item.raw["repo"]
    pattern = re.compile(item.raw["asset_pattern"], re.IGNORECASE)
    binary_name = item.raw["binary"]
    extra_binaries = item.raw.get("extra_binaries", [])
    install_type = item.raw.get("install_type", "binary")

    console.print(f"[blue][*] Querying GitHub releases for {repo}...[/blue]")
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "so-manager"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")

    with urllib.request.urlopen(req, timeout=15) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    from so_manager.utils import is_binary_installed

    tag = release.get("tag_name", "unknown")
    versions = _load_versions()
    if (
        tag != "unknown"
        and versions.get(item.key) == tag
        and is_binary_installed(binary_name)
    ):
        console.print(f"[dim][SKIP] {item.key} is already at {tag}.[/dim]")
        return

    asset_url = None
    asset_name = ""
    for asset in release.get("assets", []):
        name = asset.get("name", "")
        if name.endswith((".sha256", ".asc", ".sig", ".md5")):
            continue
        if pattern.search(name):
            asset_url = asset.get("browser_download_url")
            asset_name = name
            break

    if not asset_url:
        console.print(
            f"[red][✘] No asset matching '{item.raw['asset_pattern']}' found in {repo} ({tag}).[/red]"
        )
        return

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        download_path = tmp_path / asset_name
        from so_manager.utils import download_file

        console.print(f"[blue][*] Downloading {asset_name} ({tag})...[/blue]")
        download_file(asset_url, download_path, timeout=60)

        if install_type == "deb" or asset_name.endswith(".deb"):
            subprocess.run(
                ["sudo", "apt", "install", "-y", str(download_path)], check=True
            )
            _save_version(item.key, tag)
            console.print(f"[green][✔] {item.key} ({tag}) installed via .deb.[/green]")
            return

        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()
        if asset_name.endswith((".tar.gz", ".tgz", ".tar.xz")):
            with tarfile.open(download_path, "r:*") as tf:
                tf.extractall(extract_dir)
        elif asset_name.endswith(".zip"):
            with zipfile.ZipFile(download_path, "r") as zf:
                zf.extractall(extract_dir)
        else:
            shutil.copy2(download_path, extract_dir / binary_name)

        BIN_DIR.mkdir(parents=True, exist_ok=True)
        targets = [binary_name, *extra_binaries]
        for target_bin in targets:
            found = next(
                (
                    p
                    for p in extract_dir.rglob("*")
                    if p.is_file() and p.name in {target_bin, f"{target_bin}.bin"}
                ),
                None,
            )
            if found:
                dest = BIN_DIR / target_bin
                shutil.copy2(found, dest)
                dest.chmod(0o755)
            else:
                console.print(
                    f"[yellow][!] Binary '{target_bin}' not found inside archive.[/yellow]"
                )

        _save_version(item.key, tag)
        console.print(f"[green][✔] {item.key} updated to {tag}.[/green]")


register_installer(GitHubReleaseInstaller())
