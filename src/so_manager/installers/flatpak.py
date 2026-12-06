import shutil
import subprocess

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()


class FlatpakInstaller(InstallerPlugin):
    method = "flatpak"
    required = ("app_id",)

    def is_installed(self, item: CatalogItem) -> bool:
        if not shutil.which("flatpak"):
            return False
        app_id = item.raw.get("app_id", "")
        res = subprocess.run(
            ["flatpak", "info", app_id], check=False, capture_output=True, text=True
        )
        return res.returncode == 0

    def install(self, item: CatalogItem) -> None:
        if not shutil.which("flatpak"):
            console.print(
                "[red][✘] Flatpak CLI not found. Install 'dev_base' first.[/red]"
            )
            return

        app_id = item.raw["app_id"]
        console.print(
            f"[blue][*] Ensuring Flathub remote & installing {app_id}...[/blue]"
        )
        subprocess.run(
            [
                "flatpak",
                "remote-add",
                "--if-not-exists",
                "flathub",
                "https://dl.flathub.org/repo/flathub.flatpakrepo",
            ],
            check=True,
        )
        subprocess.run(["flatpak", "install", "-y", "flathub", app_id], check=True)
        console.print(f"[green][✔] {item.key} ({app_id}) installed.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        if not shutil.which("flatpak"):
            return
        app_id = item.raw["app_id"]
        console.print(f"[yellow][*] Uninstalling Flatpak {app_id}...[/yellow]")
        subprocess.run(["flatpak", "uninstall", "-y", app_id], check=True)
        console.print(f"[green][✔] {item.key} ({app_id}) removed.[/green]")


register_installer(FlatpakInstaller())
