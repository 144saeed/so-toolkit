import subprocess
from pathlib import Path

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()
_APT_UPDATED = False


class AptInstaller(InstallerPlugin):
    method = "apt"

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
        subprocess.run(["sudo", "mkdir", "-p", "/etc/apt/keyrings"], check=True)

        cmd_key = f"curl -fsSL '{key_url}' | gpg --dearmor | sudo tee '{keyring_path}' > /dev/null"
        subprocess.run(["bash", "-c", cmd_key], check=True)
        subprocess.run(["sudo", "chmod", "a+r", str(keyring_path)], check=True)

        signed_repo = repo_line.replace("deb [", f"deb [signed-by={keyring_path} ")
        if "deb [" not in repo_line:
            signed_repo = repo_line.replace(
                "deb ", f"deb [signed-by={keyring_path}] ", 1
            )

        subprocess.run(
            ["sudo", "tee", str(list_path)],
            input=f"{signed_repo}\n",
            text=True,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        global _APT_UPDATED
        subprocess.run(["sudo", "apt", "update"], check=True)
        _APT_UPDATED = True
        subprocess.run(["sudo", "apt", "install", "-y", pkg], check=True)
        console.print(f"[green][✔] {pkg} installed.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        pkg = item.raw["package"]
        console.print(f"[yellow][*] Removing '{pkg}'...[/yellow]")
        subprocess.run(["sudo", "apt", "remove", "-y", pkg], check=True)
        console.print(f"[green][✔] {pkg} removed.[/green]")


register_installer(AptInstaller())
register_installer(AptRepoInstaller())
