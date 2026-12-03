import shutil
import subprocess
import urllib.error
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from so_manager.bg.engine import run_fetch
from so_manager.bg.manager import install_timer, interactive_bg_menu
from so_manager.dev.manager import init_or_update_devutils
from so_manager.doctor import run_doctor
from so_manager.installers import get_installer
from so_manager.installers.base import CatalogItem
from so_manager.registry import init_user_config, load_catalog
from so_manager.ui import fzf_choose_one, fzf_select_items, render_catalog_table

app = typer.Typer(
    name="so",
    help=(
        "[bold cyan]SO Toolkit[/bold cyan] — Modular Ubuntu System Orchestrator & "
        "AI-Ready Project DevUtils CLI.\n\n"
        "Run [bold]so[/bold] without arguments to launch the interactive fzf dashboard.\n\n"
        "[dim]Examples:\n"
        "  so install --default          Install all core default packages\n"
        "  so install --profile science  Install scientific/HPC toolchain\n"
        "  so dev init                   Scaffold AI context bundler in current project\n"
        "  so doctor                     Run system & dependency health diagnostics[/dim]"
    ),
    rich_markup_mode="rich",
    invoke_without_command=True,
    no_args_is_help=False,
)
dev_app = typer.Typer(
    help="Scaffold and update per-project AI context bundling & Ruff recipes (devutils)",
    rich_markup_mode="rich",
)
bg_app = typer.Typer(
    help="Manage dynamic desktop wallpapers (Wallhaven/Bing) and systemd timers",
    rich_markup_mode="rich",
)
config_app = typer.Typer(
    help="Manage personal XDG configuration overrides (~/.config/so)",
    rich_markup_mode="rich",
)

app.add_typer(dev_app, name="dev", rich_help_panel="Project & Desktop Modules")
app.add_typer(bg_app, name="bg", rich_help_panel="Project & Desktop Modules")
app.add_typer(config_app, name="config", rich_help_panel="Diagnostics & Configuration")

console = Console()


def _dispatch_install(item: CatalogItem) -> None:
    installer = get_installer(item.method)
    if not installer:
        console.print(
            f"[red][✘] No installer plugin registered for method '{item.method}'.[/red]"
        )
        return
    try:
        installer.install(item)
    except (
        subprocess.CalledProcessError,
        urllib.error.URLError,
        OSError,
        KeyError,
    ) as exc:
        console.print(f"[red][✘] Failed to install '{item.key}': {exc}[/red]")


@app.callback()
def main_callback(ctx: typer.Context) -> None:
    """Launch interactive fzf main menu when 'so' is run without subcommands."""
    if ctx.invoked_subcommand is not None:
        return

    while True:
        choice = fzf_choose_one(
            [
                "1) Catalog Status        - View all packages & installation status",
                "2) Selective Install     - Pick packages/tools to install (fzf)",
                "3) Default Setup         - Install all default core packages",
                "4) Full System Update    - Upgrade APT, Flatpak, GitHub & custom tools",
                "5) Update & Clean (All)  - Run full upgrade followed by system cleanup",
                "6) Wallpaper Manager     - Configure dynamic backgrounds (soBg)",
                "7) Init Project DevUtils - Setup AI bundling in current directory",
                "8) System Cleanup        - Clean trash, cache, and unused packages",
                "q) Exit",
            ],
            prompt="SO Main Menu",
        )
        if not choice or choice.startswith("q)"):
            break

        if choice.startswith("1)"):
            render_catalog_table(load_catalog())
            input("Press ENTER to return...")
        elif choice.startswith("2)"):
            selected = fzf_select_items(load_catalog(), prompt="Install")
            for item in selected:
                _dispatch_install(item)
            if selected:
                input("Press ENTER to return...")
        elif choice.startswith("3)"):
            for item in load_catalog():
                if item.default:
                    _dispatch_install(item)
            input("Press ENTER to return...")
        elif choice.startswith("4)"):
            update_system()
            input("Press ENTER to return...")
        elif choice.startswith("5)"):
            all_system()
            input("Press ENTER to return...")
        elif choice.startswith("6)"):
            interactive_bg_menu()
        elif choice.startswith("7)"):
            init_or_update_devutils(update_only=False)
            input("Press ENTER to return...")
        elif choice.startswith("8)"):
            clean_system()
            input("Press ENTER to return...")


@app.command("list", rich_help_panel="Package & System Management")
def list_packages(
    profile: Annotated[
        str | None,
        typer.Option("--profile", "-p", help="Filter by profile (core/science/extra)"),
    ] = None,
) -> None:
    """Display declarative catalog and current installation status."""
    items = load_catalog()
    if profile:
        items = [i for i in items if i.profile == profile]
    render_catalog_table(items)


@app.command("install", rich_help_panel="Package & System Management")
def install_packages(
    keys: Annotated[
        list[str] | None,
        typer.Argument(help="Specific catalog keys to install"),
    ] = None,
    default: Annotated[
        bool,
        typer.Option("--default", "-d", help="Install all items marked default=true"),
    ] = False,
    profile: Annotated[
        str | None,
        typer.Option(
            "--profile", "-p", help="Install all items in a profile (e.g., science)"
        ),
    ] = None,
) -> None:
    """Install packages by key, --default flag, --profile, or interactive fzf selection."""
    catalog = load_catalog()
    by_key = {item.key: item for item in catalog}

    if default:
        targets = [i for i in catalog if i.default]
    elif profile:
        targets = [i for i in catalog if i.profile == profile]
    elif keys:
        targets = []
        for k in keys:
            if k in by_key:
                targets.append(by_key[k])
            else:
                console.print(f"[red][✘] Unknown catalog key: '{k}'[/red]")
    else:
        targets = fzf_select_items(catalog, prompt="Select packages to install")

    for item in targets:
        _dispatch_install(item)


@app.command("uninstall", rich_help_panel="Package & System Management")
def uninstall_packages(
    keys: Annotated[
        list[str],
        typer.Argument(help="Catalog keys to uninstall"),
    ],
) -> None:
    """Uninstall packages by catalog key."""
    by_key = {item.key: item for item in load_catalog()}
    for k in keys:
        item = by_key.get(k)
        if not item:
            console.print(f"[red][✘] Unknown catalog key: '{k}'[/red]")
            continue
        installer = get_installer(item.method)
        if not installer:
            continue
        try:
            installer.uninstall(item)
        except (NotImplementedError, subprocess.CalledProcessError, OSError) as exc:
            console.print(f"[red][✘] Failed to uninstall '{k}': {exc}[/red]")


def _run_step(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        console.print(
            f"[yellow][!] '{label}' exited with code {res.returncode}.[/yellow]"
        )


def _run_update(autoremove: bool = True) -> None:
    console.print("[bold blue]=== [1/3] Updating Ubuntu APT Packages ===[/bold blue]")
    _run_step(["sudo", "apt", "update"], "apt update")
    _run_step(["sudo", "apt", "upgrade", "-y"], "apt upgrade")
    if autoremove:
        _run_step(["sudo", "apt", "autoremove", "-y"], "apt autoremove")

    if shutil.which("flatpak"):
        console.print(
            "\n[bold blue]=== [2/3] Updating Flatpak Applications ===[/bold blue]"
        )
        _run_step(["flatpak", "update", "-y"], "flatpak update")
        if autoremove:
            _run_step(["flatpak", "uninstall", "--unused", "-y"], "flatpak uninstall")

    console.print(
        "\n[bold blue]=== [3/3] Updating Installed External & Custom Tools ===[/bold blue]"
    )
    for item in load_catalog():
        installer = get_installer(item.method)
        if (
            installer
            and installer.supports_upgrade
            and item.raw.get("supports_upgrade", True)
            and item.is_installed()
        ):
            _dispatch_install(item)

    console.print("[bold green][✔] Full system upgrade completed![/bold green]")


@app.command("update", rich_help_panel="Package & System Management")
def update_system() -> None:
    """Upgrade APT (first, for single sudo prompt), Flatpak, and external tools."""
    _run_update(autoremove=True)


@app.command("clean", rich_help_panel="Package & System Management")
def clean_system() -> None:
    """Clean trash, thumbnail cache, APT cache, and unused Flatpak runtimes."""
    console.print("[blue][*] Cleaning user trash and thumbnail caches...[/blue]")
    for rel in (".local/share/Trash", ".cache/thumbnails"):
        target = Path.home() / rel
        if target.exists():
            for child in target.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)

    subprocess.run(["sudo", "apt", "autoremove", "-y"], check=False)
    subprocess.run(["sudo", "apt", "clean"], check=False)
    if shutil.which("flatpak"):
        subprocess.run(["flatpak", "uninstall", "--unused", "-y"], check=False)

    console.print("[green][✔] System cleanup finished.[/green]")


@app.command("all", rich_help_panel="Package & System Management")
def all_system() -> None:
    """Run full system update followed by system cleanup."""
    _run_update(autoremove=False)
    console.print()
    clean_system()


@app.command("doctor", rich_help_panel="Diagnostics & Configuration")
def doctor_cmd() -> None:
    """Run system diagnostics and verify dependencies, PATH, and timers."""
    run_doctor()


@app.command("self-uninstall", rich_help_panel="Diagnostics & Configuration")
def self_uninstall(
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip confirmation prompt"),
    ] = False,
) -> None:
    """Remove so-toolkit CLI, systemd timer, and ~/.zshrc block (keeps installed apps)."""
    if not yes:
        confirm = typer.confirm(
            "Remove so-toolkit CLI, sobg timer, and ~/.zshrc integration? (Installed packages will remain)"
        )
        if not confirm:
            console.print("[yellow]Aborted.[/yellow]")
            return

    # 1. Disable & remove systemd user timer/service
    if shutil.which("systemctl"):
        subprocess.run(
            ["systemctl", "--user", "disable", "--now", "sobg.timer"],
            check=False,
            capture_output=True,
        )
        systemd_dir = Path.home() / ".config" / "systemd" / "user"
        for unit in ("sobg.timer", "sobg.service"):
            (systemd_dir / unit).unlink(missing_ok=True)
        subprocess.run(
            ["systemctl", "--user", "daemon-reload"],
            check=False,
            capture_output=True,
        )

    # 2. Clean ~/.zshrc integration block
    zshrc = Path.home() / ".zshrc"
    if zshrc.exists():
        import re

        text = zshrc.read_text(encoding="utf-8")
        pattern = re.compile(
            r"\n?# >>> SO PACKAGES INITIALIZATION >>>.*?# <<< SO PACKAGES INITIALIZATION <<<\n?",
            re.DOTALL,
        )
        cleaned = pattern.sub("\n", text).strip() + "\n"
        zshrc.write_text(cleaned, encoding="utf-8")

    # 3. Uninstall CLI via uv tool
    if shutil.which("uv"):
        subprocess.run(["uv", "tool", "uninstall", "so-toolkit"], check=False)

    console.print(
        "[green][✔] so-toolkit removed cleanly. Run 'source ~/.zshrc' to reload your shell.[/green]"
    )


# ------------------------------------------------------------------------------
# Subcommand Group: so dev
# ------------------------------------------------------------------------------
@dev_app.command("init")
def dev_init(
    path: Annotated[
        Path | None,
        typer.Argument(help="Target project directory (defaults to CWD)"),
    ] = None,
) -> None:
    """Initialize devutils (justfile, trees, repomix bundler) in a project."""
    init_or_update_devutils(target_dir=path, update_only=False)


@dev_app.command("update")
def dev_update(
    path: Annotated[
        Path | None,
        typer.Argument(help="Target project directory (defaults to CWD)"),
    ] = None,
) -> None:
    """Update devutils core scripts without overwriting user configs or project.just."""
    init_or_update_devutils(target_dir=path, update_only=True)


@dev_app.command("add-agy")
def dev_add_agy() -> None:
    """Add google-antigravity Python SDK to the current project via uv."""
    if not shutil.which("uv"):
        console.print("[red][✘] 'uv' not found in PATH.[/red]")
        raise typer.Exit(1)
    subprocess.run(["uv", "add", "google-antigravity"], check=True)


# ------------------------------------------------------------------------------
# Subcommand Group: so bg
# ------------------------------------------------------------------------------
@bg_app.callback(invoke_without_command=True)
def bg_callback(ctx: typer.Context) -> None:
    """Launch interactive wallpaper manager when 'so bg' is called without subcommand."""
    if ctx.invoked_subcommand is None:
        interactive_bg_menu()


@bg_app.command("fetch")
def bg_fetch() -> None:
    """Download and apply a new wallpaper immediately."""
    run_fetch()


@bg_app.command("enable")
def bg_enable(
    schedule: Annotated[
        str,
        typer.Option("--schedule", "-s", help="Systemd OnCalendar schedule"),
    ] = "*-*-* 08,20:00:00",
) -> None:
    """Install and enable the systemd user timer for automatic wallpapers."""
    install_timer(schedule)


# ------------------------------------------------------------------------------
# Subcommand Group: so config
# ------------------------------------------------------------------------------
@config_app.command("init")
def config_init() -> None:
    """Initialize user override catalog at ~/.config/so/catalog.toml."""
    path = init_user_config()
    console.print(f"[green][✔] User config ready at {path}[/green]")


@config_app.command("edit")
def config_edit() -> None:
    """Open user override catalog (~/.config/so/catalog.toml) in $EDITOR."""
    import os

    path = init_user_config()
    editor = os.environ.get("EDITOR") or shutil.which("micro") or "nano"
    subprocess.run([editor, str(path)], check=False)


if __name__ == "__main__":
    app()
