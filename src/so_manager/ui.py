import shutil
import subprocess

from rich.console import Console
from rich.table import Table

from so_manager.registry import CatalogItem

console = Console()


def render_catalog_table(items: list[CatalogItem]) -> None:
    table = Table(title="SO System Catalog", show_lines=False)
    table.add_column("Key", style="cyan", no_wrap=True)
    table.add_column("Method", style="magenta")
    table.add_column("Profile", style="yellow")
    table.add_column("Status", justify="center")
    table.add_column("Description", style="white")

    for item in items:
        installed = item.is_installed()
        status_str = (
            "[green]✔ Installed[/green]" if installed else "[dim]✘ Missing[/dim]"
        )
        prof_str = f"{item.profile}*" if item.default else item.profile
        table.add_row(item.key, item.method, prof_str, status_str, item.desc)

    console.print(table)
    console.print("[dim]* Included in --default profile[/dim]\n")


def fzf_select_items(
    items: list[CatalogItem], prompt: str = "Select items"
) -> list[CatalogItem]:
    if not shutil.which("fzf"):
        console.print("[red]Error: 'fzf' is required for interactive selection.[/red]")
        return []

    lines = []
    item_map = {}
    for item in items:
        mark = "✔" if item.is_installed() else " "
        line = f"[{mark}] {item.key:<22} | {item.profile:<7} | {item.category:<13} | {item.desc}"
        lines.append(line)
        item_map[item.key] = item

    res = subprocess.run(
        [
            "fzf",
            "--multi",
            "--prompt",
            f"{prompt} (TAB to mark, ENTER to confirm) > ",
            "--header",
            "[✔] Installed | [ ] Missing",
            "--layout=reverse",
            "--border=rounded",
        ],
        check=False,
        input="\n".join(lines),
        text=True,
        capture_output=True,
    )

    if res.returncode != 0 or not res.stdout.strip():
        return []

    selected: list[CatalogItem] = []
    for out_line in res.stdout.strip().splitlines():
        key = out_line.split("|")[0].replace("[✔]", "").replace("[ ]", "").strip()
        if key in item_map:
            selected.append(item_map[key])
    return selected


def fzf_choose_one(options: list[str], prompt: str = "Choose action") -> str | None:
    if not shutil.which("fzf"):
        return None
    res = subprocess.run(
        [
            "fzf",
            "--prompt",
            f"{prompt} > ",
            "--layout=reverse",
            "--border=rounded",
        ],
        check=False,
        input="\n".join(options),
        text=True,
        capture_output=True,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return None
    return res.stdout.strip()
