import os
import shutil
from pathlib import Path

from rich.console import Console

console = Console()
JUSTFILE_MARKER = "# managed-by: so dev"


def _update_gitignore(project_dir: Path) -> None:
    gi = project_dir / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    patterns = ["# Editor & DevUtils", ".obsidian/", ".vscode/", "devutils/reports/"]

    is_python = any(
        (project_dir / marker).exists()
        for marker in ("pyproject.toml", "requirements.txt")
    )
    if not is_python:
        skip_dirs = {".git", ".venv", "node_modules", "__pycache__"}
        for _, dirs, files in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            if any(f.endswith(".py") for f in files):
                is_python = True
                break

    if is_python:
        patterns.extend(
            [
                "# Python",
                "__pycache__/",
                "*.py[cod]",
                ".venv/",
                ".pytest_cache/",
                ".ruff_cache/",
            ]
        )

    if (project_dir / "Cargo.toml").exists():
        patterns.extend(["# Rust", "target/"])

    added = False
    for pat in patterns:
        if pat not in existing:
            existing.append(pat)
            added = True

    if added or not gi.exists():
        gi.write_text("\n".join(existing).strip() + "\n", encoding="utf-8")


def init_or_update_devutils(
    target_dir: Path | None = None, update_only: bool = False
) -> None:
    proj = (target_dir or Path.cwd()).resolve()
    tpl_dir = Path(__file__).resolve().parents[1] / "templates" / "devutils"

    if update_only and not (proj / "devutils").exists():
        console.print(
            f"[red][✘] No devutils/ directory found in {proj}. Run 'so dev init' first.[/red]"
        )
        return

    for sub in ("just", "configs", "scripts", "reports"):
        (proj / "devutils" / sub).mkdir(parents=True, exist_ok=True)

    _update_gitignore(proj)

    jf = proj / "justfile"
    if (
        not update_only
        and jf.exists()
        and JUSTFILE_MARKER not in jf.read_text(encoding="utf-8")
    ):
        shutil.copy2(jf, jf.with_name("justfile.pre-so.bak"))
        console.print(
            "[yellow][!] Existing justfile backed up to justfile.pre-so.bak[/yellow]"
        )

    # Core runtime files (always written on init and --update)
    shutil.copy2(tpl_dir / "justfile", jf)
    shutil.copy2(tpl_dir / "dev.just", proj / "devutils" / "just" / "dev.just")
    shutil.copy2(
        tpl_dir / "make_tree.py", proj / "devutils" / "scripts" / "make_tree.py"
    )
    shutil.copy2(tpl_dir / "run_mix.py", proj / "devutils" / "scripts" / "run_mix.py")

    # Project-specific user files (created ONLY if missing; never overwritten on --update)
    project_just = proj / "devutils" / "just" / "project.just"
    if not project_just.exists():
        shutil.copy2(tpl_dir / "project.just", project_just)

    bundles_json = proj / "devutils" / "configs" / "bundles.json"
    if not bundles_json.exists():
        shutil.copy2(tpl_dir / "bundles.json", bundles_json)

    notes_md = proj / "devutils" / "configs" / "notes.md"
    if not notes_md.exists():
        notes_md.write_text("", encoding="utf-8")

    mode_str = "updated" if update_only else "initialized"
    console.print(f"[green][✔] devutils {mode_str} in {proj}[/green]")
    console.print("[dim]Run 'just' to inspect recipes and configured bundles.[/dim]")
