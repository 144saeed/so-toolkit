from pathlib import Path
import subprocess
from rich.console import Console
from so_manager.registry import CatalogItem

console = Console()


def install_apt(item: CatalogItem) -> None:
    pkgs = item.raw.get("packages", [])
    if not pkgs:
        return
    console.print(f"[blue][*] Installing APT group '{item.key}' ({len(pkgs)} packages)...[/blue]")
    subprocess.run(["sudo", "apt", "update"], check=True)
    subprocess.run(["sudo", "apt", "install", "-y", *pkgs], check=True)
    console.print(f"[green][✔] {item.key} installed.[/green]")


def install_apt_repo(item: CatalogItem) -> None:
    pkg = item.raw["package"]
    key_url = item.raw["key_url"]
    repo_line = item.raw["repo_line"]
    keyring_path = Path(f"/etc/apt/keyrings/{item.key}.gpg")
    list_path = Path(f"/etc/apt/sources.list.d/{item.key}.list")

    console.print(f"[blue][*] Configuring repository and installing '{pkg}'...[/blue]")
    subprocess.run(["sudo", "mkdir", "-p", "/etc/apt/keyrings"], check=True)

    # Download and dearmor GPG key cleanly via shell pipeline
    cmd_key = f"curl -fsSL '{key_url}' | gpg --dearmor | sudo tee '{keyring_path}' > /dev/null"
    subprocess.run(["bash", "-c", cmd_key], check=True)
    subprocess.run(["sudo", "chmod", "a+r", str(keyring_path)], check=True)

    # Inject signed-by attribute into repo line
    signed_repo = repo_line.replace("deb [", f"deb [signed-by={keyring_path} ")
    if "deb [" not in repo_line:
        signed_repo = repo_line.replace("deb ", f"deb [signed-by={keyring_path}] ", 1)

    subprocess.run(
        ["sudo", "tee", str(list_path)],
        input=f"{signed_repo}\n",
        text=True,
        stdout=subprocess.DEVNULL,
        check=True,
    )
    subprocess.run(["sudo", "apt", "update"], check=True)
    subprocess.run(["sudo", "apt", "install", "-y", pkg], check=True)
    console.print(f"[green][✔] {pkg} installed.[/green]")
