import shutil
import subprocess
from pathlib import Path

from rich.console import Console

from so_manager.bg.engine import (
    SYSTEMD_DIR,
    WALLPAPER_DIR,
    apply_wallpaper,
    get_config,
    run_fetch,
    set_config,
)
from so_manager.ui import fzf_choose_one

console = Console()

_SCHEDULE_LABELS = {
    "hourly": "1h",
    "*-*-* 00/2:00:00": "2h",
    "*-*-* 00/6:00:00": "6h",
    "*-*-* 08,20:00:00": "12h",
    "daily": "Daily",
}


def _get_current_schedule() -> str:
    timer_file = SYSTEMD_DIR / "sobg.timer"
    if not timer_file.exists():
        return "not set"
    for line in timer_file.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("OnCalendar="):
            raw = line.split("=", 1)[1].strip()
            return _SCHEDULE_LABELS.get(raw, raw)
    return "unknown"


def install_timer(calendar: str = "*-*-* 08,20:00:00") -> None:
    SYSTEMD_DIR.mkdir(parents=True, exist_ok=True)
    so_bin = shutil.which("so") or str(Path.home() / ".local" / "bin" / "so")

    service_content = f"""[Unit]
Description=SO Wallpaper Changer Engine

[Service]
Type=oneshot
Environment="DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%U/bus"
ExecStart={so_bin} bg fetch
"""
    timer_content = f"""[Unit]
Description=Timer for SO Wallpaper Changer

[Timer]
OnCalendar={calendar}
Persistent=true

[Install]
WantedBy=timers.target
"""
    (SYSTEMD_DIR / "sobg.service").write_text(service_content, encoding="utf-8")
    (SYSTEMD_DIR / "sobg.timer").write_text(timer_content, encoding="utf-8")
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    subprocess.run(
        ["systemctl", "--user", "enable", "--now", "sobg.timer"], check=False
    )
    console.print(f"[green][✔] Wallpaper timer enabled ({calendar}).[/green]")


def toggle_timer() -> None:
    res = subprocess.run(
        ["systemctl", "--user", "is-active", "sobg.timer"],
        check=False,
        capture_output=True,
        text=True,
    )
    if res.stdout.strip() == "active":
        subprocess.run(
            ["systemctl", "--user", "disable", "--now", "sobg.timer"], check=False
        )
        console.print("[yellow][!] Wallpaper timer disabled.[/yellow]")
    else:
        if not (SYSTEMD_DIR / "sobg.timer").exists():
            install_timer()
        else:
            subprocess.run(
                ["systemctl", "--user", "enable", "--now", "sobg.timer"], check=False
            )
            console.print("[green][✔] Wallpaper timer enabled.[/green]")


def interactive_bg_menu() -> None:
    while True:
        cfg = get_config()
        res = subprocess.run(
            ["systemctl", "--user", "is-active", "sobg.timer"],
            check=False,
            capture_output=True,
            text=True,
        )
        timer_state = res.stdout.strip() or "inactive"
        current_sched = _get_current_schedule()
        count = len(list(WALLPAPER_DIR.glob("*.jpg"))) if WALLPAPER_DIR.exists() else 0

        options = [
            "1) Fetch Next Wallpaper (Now)",
            "2) Browse & Apply Saved Wallpaper",
            f"3) Change Category [Current: {cfg.get('CATEGORY')}]",
            f"4) Change Retention Limit [Current: {count}/{cfg.get('MAX_RETENTION')}]",
            f"5) Toggle Auto-Timer [Status: {timer_state}]",
            f"6) Set Timer Interval [Current: {current_sched}]",
            "q) Back",
        ]
        choice = fzf_choose_one(options, prompt="Wallpaper Manager")
        if not choice or choice.startswith("q)"):
            break

        if choice.startswith("1)"):
            run_fetch()
        elif choice.startswith("2)"):
            files = (
                sorted(WALLPAPER_DIR.glob("*.jpg"), reverse=True)
                if WALLPAPER_DIR.exists()
                else []
            )
            if not files:
                console.print("[yellow]No cached wallpapers found.[/yellow]")
                continue
            picked = fzf_choose_one([str(p) for p in files], prompt="Select Wallpaper")
            if picked:
                apply_wallpaper(Path(picked))
                console.print(f"[green][✔] Applied {Path(picked).name}[/green]")
        elif choice.startswith("3)"):
            cat = fzf_choose_one(
                [
                    "bing",
                    "nature",
                    "architecture",
                    "dark",
                    "minimalist",
                    "space",
                    "Custom...",
                ],
                prompt="Category",
            )
            if cat == "Custom...":
                cat = input("Enter custom search topic: ").strip()
            if cat:
                set_config("CATEGORY", cat)
        elif choice.startswith("4)"):
            val = input("Max wallpapers to keep in cache: ").strip()
            if val.isdigit():
                set_config("MAX_RETENTION", val)
        elif choice.startswith("5)"):
            toggle_timer()
        elif choice.startswith("6)"):
            sched = fzf_choose_one(
                [
                    "hourly",
                    "*-*-* 00/2:00:00",
                    "*-*-* 00/6:00:00",
                    "*-*-* 08,20:00:00",
                    "daily",
                ],
                prompt="Select OnCalendar Schedule",
            )
            if sched:
                install_timer(sched)
