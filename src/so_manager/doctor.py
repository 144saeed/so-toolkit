import os
import shutil
import subprocess
from pathlib import Path

from rich.console import Console
from rich.table import Table

from so_manager import get_repo_root
from so_manager.bg.manager import timer_active
from so_manager.registry import USER_CATALOG_PATH

console = Console()


def _check_timer() -> tuple[bool, str]:
    if not shutil.which("systemctl"):
        return False, "systemctl unavailable"
    active = timer_active()
    return active, "active" if active else "inactive (run: so bg enable)"


def run_doctor() -> None:
    table = Table(title="SO Toolkit System Diagnostics", show_lines=False)
    table.add_column("Component", style="cyan", no_wrap=True)
    table.add_column("Status", justify="center")
    table.add_column("Details / Remediation", style="white")

    checks: list[tuple[str, bool, str]] = []

    # 1. Core CLI binaries
    cli_tools = [
        ("uv", "so install uv"),
        ("fzf", "sudo apt install fzf"),
        ("just", "so install terminal_modern"),
        ("ruff", "so install ruff"),
        ("fnm", "so install fnm"),
        ("node", "fnm install --lts"),
        ("git", "sudo apt install git"),
        ("rustup", "so install rustup"),
        ("cargo", "so install rustup"),
        ("rustc", "so install rustup"),
    ]
    for tool, fix_hint in cli_tools:
        path = shutil.which(tool)
        checks.append(
            (f"CLI: {tool}", bool(path), path if path else f"Missing -> {fix_hint}")
        )

    # 2. Repomix availability (global or via npx)
    repomix_path = shutil.which("repomix") or shutil.which("npx")
    checks.append(
        (
            "Bundler: repomix",
            bool(repomix_path),
            repomix_path if repomix_path else "Missing -> install Node via fnm",
        )
    )

    # 3. Clipboard utility (Wayland / X11)
    clip_path = shutil.which("wl-copy") or shutil.which("xclip")
    checks.append(
        (
            "Clipboard",
            bool(clip_path),
            clip_path if clip_path else "Missing -> sudo apt install wl-clipboard",
        )
    )

    # 4. PATH & Repository Root
    path_entries = os.environ.get("PATH", "").split(":")
    local_bin = str(Path.home() / ".local" / "bin")
    in_path = local_bin in path_entries
    checks.append(
        (
            "PATH (~/.local/bin)",
            in_path,
            "Configured" if in_path else "Add ~/.local/bin to PATH in ~/.zshrc",
        )
    )

    cargo_bin = str(Path.home() / ".cargo" / "bin")
    cargo_in_path = cargo_bin in path_entries
    checks.append(
        (
            "PATH (~/.cargo/bin)",
            cargo_in_path,
            "Configured"
            if cargo_in_path
            else "Add ~/.cargo/bin to PATH (source ~/.zshrc)",
        )
    )

    repo_root = get_repo_root()
    checks.append(("Toolkit Root", repo_root.exists(), str(repo_root)))

    # 5. User XDG Config Layer
    checks.append(
        (
            "User Catalog",
            USER_CATALOG_PATH.exists(),
            str(USER_CATALOG_PATH)
            if USER_CATALOG_PATH.exists()
            else "Not initialized (run: so config init)",
        )
    )

    # 6. Login Shell & APT Health
    shell_path = os.environ.get("SHELL", "")
    is_zsh = Path(shell_path).name == "zsh"
    checks.append(
        (
            "Default Shell",
            is_zsh,
            shell_path
            if is_zsh
            else f"{shell_path or 'unknown'} (aliases.zsh requires zsh)",
        )
    )

    if shutil.which("apt-cache"):
        apt_res = subprocess.run(
            ["apt-cache", "policy"],
            check=False,
            capture_output=True,
            text=True,
        )
        apt_err = [
            line.strip()
            for line in (apt_res.stderr or "").splitlines()
            if "Conflicting values" in line or line.startswith("E:")
        ]
        checks.append(
            (
                "APT Sources (config)",
                not apt_err,
                "No config conflicts" if not apt_err else apt_err[0],
            )
        )

    # 7. Wallpaper Systemd Timer
    timer_ok, timer_msg = _check_timer()
    checks.append(("Wallpaper Timer", timer_ok, timer_msg))

    for name, ok, detail in checks:
        status_str = "[green]✔ OK[/green]" if ok else "[yellow]! WARN[/yellow]"
        table.add_row(name, status_str, detail)

    console.print(table)
