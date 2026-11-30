import shutil
import subprocess
from rich.console import Console
from so_manager.registry import CatalogItem

console = Console()


def install_flatpak(item: CatalogItem) -> None:
    if not shutil.which("flatpak"):
        console.print("[red][✘] Flatpak CLI not found. Install 'dev_base' first.[/red]")
        return

    app_id = item.raw["app_id"]
    console.print(f"[blue][*] Ensuring Flathub remote & installing {app_id}...[/blue]")
    subprocess.run(
        ["flatpak", "remote-add", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"],
        check=True,
    )
    subprocess.run(["flatpak", "install", "-y", "flathub", app_id], check=True)
    console.print(f"[green][✔] {item.key} ({app_id}) installed.[/green]")
