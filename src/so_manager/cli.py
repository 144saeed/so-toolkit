import contextlib
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from so_manager import get_repo_root
from so_manager.bg.engine import run_fetch
from so_manager.bg.manager import install_timer, interactive_bg_menu
from so_manager.dev.manager import init_or_update_devutils
from so_manager.doctor import run_doctor
from so_manager.installers import get_installer
from so_manager.installers.base import CatalogItem
from so_manager.registry import init_user_config, load_catalog
from so_manager.ui import fzf_choose_one, fzf_select_items, render_catalog_table
from so_manager.utils import ZSHRC_END_MARK, ZSHRC_START_MARK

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


def _dispatch_install(item: CatalogItem) -> bool:
    installer = get_installer(item.method)
    if not installer:
        console.print(
            f"[red][✘] No installer plugin registered for method '{item.method}'.[/red]"
        )
        return False
    try:
        installer.install(item)
        return True
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red][✘] Failed to install '{item.key}': {exc}[/red]")
        return False


def _print_dry_run(items: list[CatalogItem], action: str) -> None:
    console.print(f"[bold cyan]Dry run ({action}):[/bold cyan]")
    for item in items:
        status = "installed" if item.is_installed() else "missing"
        console.print(f"  - {item.key} ({item.method}, {status})")


def _print_run_summary(action: str, ok: int, skipped: int, failed: list[str]) -> None:
    fail_str = f" ({', '.join(failed)})" if failed else ""
    console.print(
        f"\n[bold]Summary:[/bold] [green]✔ {ok} {action}[/green] · "
        f"[dim]⏭ {skipped} skipped[/dim] · "
        f"[red]✘ {len(failed)} failed{fail_str}[/red]"
    )


@app.callback()
def main_callback(ctx: typer.Context) -> None:
    """Launch interactive fzf main menu when 'so' is run without subcommands."""
    if ctx.invoked_subcommand is not None:
        return

    if not shutil.which("fzf"):
        console.print(ctx.get_help())
        raise typer.Exit(0)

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
            _run_update(autoremove=True)
            input("Press ENTER to return...")
        elif choice.startswith("5)"):
            with contextlib.suppress(typer.Exit):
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
    missing: Annotated[
        bool,
        typer.Option("--missing", help="Show only missing items"),
    ] = False,
    installed: Annotated[
        bool,
        typer.Option("--installed", help="Show only installed items"),
    ] = False,
) -> None:
    """Display declarative catalog and current installation status."""
    items = load_catalog()
    if profile:
        items = [i for i in items if i.profile == profile]
    if missing and not installed:
        items = [i for i in items if not i.is_installed()]
    elif installed and not missing:
        items = [i for i in items if i.is_installed()]
    items.sort(key=lambda i: (i.profile, i.category, i.key))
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
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Show items to install without executing"),
    ] = False,
) -> None:
    """Install packages by key, --default flag, --profile, or interactive fzf selection."""
    if (default or profile) and keys:
        console.print(
            "[yellow][!] Ignoring positional keys when --default or --profile is set.[/yellow]"
        )

    catalog = load_catalog()
    by_key = {item.key: item for item in catalog}
    failed: list[str] = []

    if default:
        targets = [i for i in catalog if i.default]
    elif profile:
        targets = [i for i in catalog if i.profile == profile]
        if not targets:
            console.print(
                f"[yellow][!] No catalog items found for profile '{profile}'.[/yellow]"
            )
            raise typer.Exit(1)
    elif keys:
        targets = []
        for k in keys:
            if k in by_key:
                targets.append(by_key[k])
            else:
                console.print(f"[red][✘] Unknown catalog key: '{k}'[/red]")
                failed.append(k)
    else:
        targets = fzf_select_items(catalog, prompt="Select packages to install")

    if dry_run:
        _print_dry_run(targets, "install")
        return

    ok = 0
    for item in targets:
        if _dispatch_install(item):
            ok += 1
        else:
            failed.append(item.key)

    if targets or failed:
        _print_run_summary("installed", ok, 0, failed)
    if failed:
        raise typer.Exit(1)


@app.command("uninstall", rich_help_panel="Package & System Management")
def uninstall_packages(
    keys: Annotated[
        list[str],
        typer.Argument(help="Catalog keys to uninstall"),
    ],
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Show items to uninstall without executing"),
    ] = False,
) -> None:
    """Uninstall packages by catalog key."""
    by_key = {item.key: item for item in load_catalog()}
    targets: list[CatalogItem] = []
    failed: list[str] = []
    for k in keys:
        item = by_key.get(k)
        if not item:
            console.print(f"[red][✘] Unknown catalog key: '{k}'[/red]")
            failed.append(k)
        else:
            targets.append(item)

    if dry_run:
        _print_dry_run(targets, "uninstall")
        return

    ok = 0
    for item in targets:
        installer = get_installer(item.method)
        if not installer:
            failed.append(item.key)
            continue
        try:
            installer.uninstall(item)
            ok += 1
        except (NotImplementedError, subprocess.CalledProcessError, OSError) as exc:
            console.print(f"[red][✘] Failed to uninstall '{item.key}': {exc}[/red]")
            failed.append(item.key)

    if targets or failed:
        _print_run_summary("uninstalled", ok, 0, failed)
    if failed:
        raise typer.Exit(1)


def _run_step(cmd: list[str], label: str) -> None:
    res = subprocess.run(cmd, check=False)
    if res.returncode != 0:
        console.print(
            f"[yellow][!] '{label}' exited with code {res.returncode}.[/yellow]"
        )


def _run_update(autoremove: bool = True, dry_run: bool = False) -> list[str]:
    upgrade_targets: list[CatalogItem] = []
    skipped = 0
    for item in load_catalog():
        installer = get_installer(item.method)
        if not installer or not installer.supports_upgrade:
            continue
        if item.raw.get("supports_upgrade", True) and installer.is_managed(item):
            upgrade_targets.append(item)
        else:
            skipped += 1

    if dry_run:
        _print_dry_run(upgrade_targets, "update")
        return []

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
    ok = 0
    failed: list[str] = []
    for item in upgrade_targets:
        if _dispatch_install(item):
            ok += 1
        else:
            failed.append(item.key)

    _print_run_summary("updated", ok, skipped, failed)
    return failed


@app.command("update", rich_help_panel="Package & System Management")
def update_system(
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run", help="Show external tools to update without executing"
        ),
    ] = False,
) -> None:
    """Upgrade APT (first, for single sudo prompt), Flatpak, and external tools."""
    if _run_update(autoremove=True, dry_run=dry_run):
        raise typer.Exit(1)


@app.command("clean", rich_help_panel="Package & System Management")
def clean_system(
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Empty Trash without confirmation"),
    ] = False,
) -> None:
    """Clean trash, thumbnail cache, APT cache, and unused Flatpak runtimes."""
    empty_trash = yes or typer.confirm("Permanently empty user Trash?", default=False)
    console.print("[blue][*] Cleaning user caches...[/blue]")
    rel_paths = [".cache/thumbnails"]
    if empty_trash:
        rel_paths.insert(0, ".local/share/Trash")
    for rel in rel_paths:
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
def all_system(
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Empty Trash without confirmation"),
    ] = False,
) -> None:
    """Run full system update followed by system cleanup."""
    failed = _run_update(autoremove=False)
    console.print()
    clean_system(yes=yes)
    if failed:
        raise typer.Exit(1)


@app.command("doctor", rich_help_panel="Diagnostics & Configuration")
def doctor_cmd() -> None:
    """Run system diagnostics and verify dependencies, PATH, and timers."""
    run_doctor()


@app.command("self-update", rich_help_panel="Diagnostics & Configuration")
def self_update() -> None:
    """Update so-toolkit itself via git pull (editable) or uv tool upgrade."""
    repo_root = get_repo_root()
    if (repo_root / ".git").exists() and shutil.which("git"):
        console.print(f"[blue][*] Pulling latest changes in {repo_root}...[/blue]")
        try:
            subprocess.run(
                ["git", "-C", str(repo_root), "pull", "--ff-only"],
                check=True,
            )
            if shutil.which("uv"):
                subprocess.run(
                    ["uv", "tool", "install", "--force", "--editable", str(repo_root)],
                    check=True,
                )
        except subprocess.CalledProcessError as exc:
            console.print(f"[red][✘] Self-update failed: {exc}[/red]")
            raise typer.Exit(1) from None
        console.print("[green][✔] so-toolkit updated.[/green]")
        return

    if shutil.which("uv"):
        console.print("[blue][*] Upgrading so-toolkit via uv...[/blue]")
        try:
            subprocess.run(["uv", "tool", "upgrade", "so-toolkit"], check=True)
        except subprocess.CalledProcessError as exc:
            console.print(f"[red][✘] Self-update failed: {exc}[/red]")
            raise typer.Exit(1) from None
        console.print("[green][✔] so-toolkit updated.[/green]")
        return

    console.print("[red][✘] Neither a git repository nor 'uv' was found.[/red]")
    raise typer.Exit(1)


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
        text = zshrc.read_text(encoding="utf-8")
        pattern = re.compile(
            rf"\n?{re.escape(ZSHRC_START_MARK)}.*?{re.escape(ZSHRC_END_MARK)}\n?",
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
    path = init_user_config()
    editor = os.environ.get("EDITOR") or shutil.which("micro") or "nano"
    subprocess.run([*shlex.split(editor), str(path)], check=False)


if __name__ == "__main__":
    app()
