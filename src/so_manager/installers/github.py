import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from rich.console import Console

from so_manager import utils
from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin
from so_manager.utils import (
    download_file,
    extract_archive,
    github_latest_release,
    is_binary_installed,
    load_versions,
    remove_version,
    save_version,
)

console = Console()


class GitHubReleaseInstaller(InstallerPlugin):
    method = "github"
    supports_upgrade = True
    required = ("repo", "asset_pattern", "binary")

    def is_installed(self, item: CatalogItem) -> bool:
        return is_binary_installed(item.raw.get("binary", ""))

    def is_managed(self, item: CatalogItem) -> bool:
        return item.key in load_versions()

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
            (utils.BIN_DIR / target_bin).unlink(missing_ok=True)
        remove_version(item.key)
        console.print(
            f"[green][✔] {item.key} binaries removed from {utils.BIN_DIR}.[/green]"
        )


def _install_github_release(item: CatalogItem) -> None:
    repo = item.raw["repo"]
    pattern = re.compile(item.raw["asset_pattern"], re.IGNORECASE)
    binary_name = item.raw["binary"]
    extra_binaries = item.raw.get("extra_binaries", [])
    install_type = item.raw.get("install_type", "binary")

    console.print(f"[blue][*] Querying GitHub releases for {repo}...[/blue]")
    release = github_latest_release(repo)

    tag = release.get("tag_name", "unknown")
    versions = load_versions()
    if (
        tag != "unknown"
        and versions.get(item.key) == tag
        and is_binary_installed(binary_name)
    ):
        console.print(f"[dim][SKIP] {item.key} is already at {tag}.[/dim]")
        return

    asset_url = None
    asset_name = ""
    asset_digest = ""
    for asset in release.get("assets", []):
        name = asset.get("name", "")
        if name.endswith((".sha256", ".asc", ".sig", ".md5")):
            continue
        if pattern.search(name):
            asset_url = asset.get("browser_download_url")
            asset_name = name
            asset_digest = asset.get("digest") or ""
            break

    if not asset_url:
        console.print(
            f"[red][✘] No asset matching '{item.raw['asset_pattern']}' found in {repo} ({tag}).[/red]"
        )
        return

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        download_path = tmp_path / asset_name

        console.print(f"[blue][*] Downloading {asset_name} ({tag})...[/blue]")
        download_file(asset_url, download_path, timeout=60)

        if asset_digest.startswith("sha256:"):
            expected = asset_digest.split(":", 1)[1].lower()
            with open(download_path, "rb") as f:
                actual = hashlib.file_digest(f, "sha256").hexdigest().lower()
            if actual != expected:
                raise RuntimeError(
                    f"SHA256 mismatch for {asset_name}: expected {expected}, got {actual}"
                )

        if install_type == "deb" or asset_name.endswith(".deb"):
            subprocess.run(
                ["sudo", "apt", "install", "-y", str(download_path)], check=True
            )
            save_version(item.key, tag)
            console.print(f"[green][✔] {item.key} ({tag}) installed via .deb.[/green]")
            return

        extract_dir = tmp_path / "extracted"
        extract_dir.mkdir()
        if asset_name.endswith((".tar.gz", ".tgz", ".tar.xz", ".tar.bz2", ".zip")):
            extract_archive(download_path, extract_dir)
        else:
            shutil.copy2(download_path, extract_dir / binary_name)

        utils.BIN_DIR.mkdir(parents=True, exist_ok=True)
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
                dest = utils.BIN_DIR / target_bin
                tmp_dest = dest.with_name(f".{dest.name}.so-new")
                try:
                    shutil.copy2(found, tmp_dest)
                    tmp_dest.chmod(0o755)
                    os.replace(tmp_dest, dest)
                finally:
                    tmp_dest.unlink(missing_ok=True)
            else:
                console.print(
                    f"[yellow][!] Binary '{target_bin}' not found inside archive.[/yellow]"
                )

        save_version(item.key, tag)
        console.print(f"[green][✔] {item.key} updated to {tag}.[/green]")


register_installer(GitHubReleaseInstaller())
