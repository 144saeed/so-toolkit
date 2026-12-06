import shutil
import subprocess

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()


class UvToolInstaller(InstallerPlugin):
    method = "uv_tool"
    supports_upgrade = True
    required = ("package",)

    def is_installed(self, item: CatalogItem) -> bool:
        from so_manager.utils import is_binary_installed

        return is_binary_installed(item.raw.get("binary", item.key))

    def install(self, item: CatalogItem) -> None:
        if not shutil.which("uv"):
            console.print("[red][✘] 'uv' not found in PATH. Install 'uv' first.[/red]")
            return

        pkg = item.raw.get("package", item.key)
        console.print(
            f"[blue][*] Installing/upgrading Python CLI tool '{pkg}' via uv...[/blue]"
        )
        subprocess.run(["uv", "tool", "install", "--upgrade", pkg], check=True)
        console.print(f"[green][✔] {item.key} installed/updated via uv.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        if not shutil.which("uv"):
            return
        pkg = item.raw.get("package", item.key)
        console.print(f"[yellow][*] Uninstalling uv tool '{pkg}'...[/yellow]")
        subprocess.run(["uv", "tool", "uninstall", pkg], check=True)
        console.print(f"[green][✔] {item.key} removed.[/green]")


register_installer(UvToolInstaller())
