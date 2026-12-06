import subprocess
import tempfile
from pathlib import Path

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin
from so_manager.utils import download_file

console = Console()
_APT_UPDATED = False


class AptInstaller(InstallerPlugin):
    method = "apt"
    required = ("packages",)

    def is_installed(self, item: CatalogItem) -> bool:
        pkgs = item.raw.get("packages", [])
        if not pkgs:
            return False
        res = subprocess.run(
            ["dpkg-query", "-W", "-f=${Status}\n", *pkgs],
            check=False,
            capture_output=True,
            text=True,
        )
        installed_lines = [
            line for line in res.stdout.splitlines() if "install ok installed" in line
        ]
        return len(installed_lines) == len(pkgs)

    def install(self, item: CatalogItem) -> None:
        pkgs = item.raw.get("packages", [])
        if not pkgs:
            return
        global _APT_UPDATED
        console.print(
            f"[blue][*] Installing APT group '{item.key}' ({len(pkgs)} packages)...[/blue]"
        )
        if not _APT_UPDATED:
            subprocess.run(["sudo", "apt", "update"], check=True)
            _APT_UPDATED = True
        subprocess.run(["sudo", "apt", "install", "-y", *pkgs], check=True)
        console.print(f"[green][✔] {item.key} installed.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        pkgs = item.raw.get("packages", [])
        if not pkgs:
            return
        console.print(f"[yellow][*] Removing APT group '{item.key}'...[/yellow]")
        subprocess.run(["sudo", "apt", "remove", "-y", *pkgs], check=True)
        console.print(f"[green][✔] {item.key} removed.[/green]")


class AptRepoInstaller(InstallerPlugin):
    method = "apt_repo"
    required = ("package", "binary", "key_url", "repo_line")

    def is_installed(self, item: CatalogItem) -> bool:
        from so_manager.utils import is_binary_installed

        return is_binary_installed(item.raw.get("binary", ""))

    def install(self, item: CatalogItem) -> None:
        pkg = item.raw["package"]
        key_url = item.raw["key_url"]
        repo_line = item.raw["repo_line"]
        keyring_path = Path(f"/etc/apt/keyrings/{item.key}.gpg")
        list_path = Path(f"/etc/apt/sources.list.d/{item.key}.list")

        console.print(
            f"[blue][*] Configuring repository and installing '{pkg}'...[/blue]"
        )
        with tempfile.TemporaryDirectory() as tmp:
            asc_path = Path(tmp) / "key.asc"
            gpg_path = Path(tmp) / "key.gpg"
            download_file(key_url, asc_path)
            subprocess.run(
                [
                    "gpg",
                    "--batch",
                    "--yes",
                    "--dearmor",
                    "-o",
                    str(gpg_path),
                    str(asc_path),
                ],
                check=True,
            )
            subprocess.run(
                [
                    "sudo",
                    "install",
                    "-D",
                    "-m",
                    "0644",
                    str(gpg_path),
                    str(keyring_path),
                ],
                check=True,
            )

        signed_repo = repo_line.replace("deb [", f"deb [signed-by={keyring_path} ")
        if "deb [" not in repo_line:
            signed_repo = repo_line.replace(
                "deb ", f"deb [signed-by={keyring_path}] ", 1
            )

        global _APT_UPDATED
        try:
            subprocess.run(
                ["sudo", "tee", str(list_path)],
                input=f"{signed_repo}\n",
                text=True,
                stdout=subprocess.DEVNULL,
                check=True,
            )
            subprocess.run(["sudo", "apt", "update"], check=True)
            _APT_UPDATED = True
            subprocess.run(["sudo", "apt", "install", "-y", pkg], check=True)
        except subprocess.CalledProcessError:
            subprocess.run(["sudo", "rm", "-f", str(list_path)], check=False)
            raise
        console.print(f"[green][✔] {pkg} installed.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        pkg = item.raw["package"]
        console.print(f"[yellow][*] Removing '{pkg}'...[/yellow]")
        subprocess.run(["sudo", "apt", "remove", "-y", pkg], check=True)
        console.print(f"[green][✔] {pkg} removed.[/green]")


register_installer(AptInstaller())
register_installer(AptRepoInstaller())
