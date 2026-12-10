import shutil
import subprocess

from rich.console import Console

from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()


class CargoInstaller(InstallerPlugin):
    method = "cargo"
    supports_upgrade = True
    required = ("package",)

    def is_installed(self, item: CatalogItem) -> bool:
        from so_manager.utils import is_binary_installed

        return is_binary_installed(item.raw.get("binary", item.key))

    def is_managed(self, item: CatalogItem) -> bool:
        if not shutil.which("cargo"):
            return False
        res = subprocess.run(
            ["cargo", "install", "--list"],
            capture_output=True,
            text=True,
            check=False,
        )
        pkg = item.raw.get("package", item.key)
        return any(
            line.split()[0] == pkg
            for line in res.stdout.splitlines()
            if line and not line[0].isspace()
        )

    def install(self, item: CatalogItem) -> None:
        if not shutil.which("cargo"):
            console.print(
                "[red][✘] 'cargo' not found in PATH. Install 'rustup' first.[/red]"
            )
            return

        pkg = item.raw.get("package", item.key)
        locked = bool(item.raw.get("locked", False))
        use_binstall = bool(item.raw.get("binstall", True)) and bool(
            shutil.which("cargo-binstall")
        )

        if use_binstall:
            cmd = ["cargo", "binstall", "-y"]
        else:
            cmd = ["cargo", "install"]

        if locked:
            cmd.append("--locked")
        cmd.append(pkg)

        console.print(f"[blue][*] Installing/upgrading Rust crate '{pkg}'...[/blue]")
        subprocess.run(cmd, check=True)
        console.print(f"[green][✔] {item.key} installed/updated via cargo.[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        if not shutil.which("cargo"):
            return
        pkg = item.raw.get("package", item.key)
        console.print(f"[yellow][*] Uninstalling cargo crate '{pkg}'...[/yellow]")
        subprocess.run(["cargo", "uninstall", pkg], check=True)
        console.print(f"[green][✔] {item.key} removed.[/green]")


register_installer(CargoInstaller())
