import json
import os
import random
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from rich.console import Console

from so_manager.utils import download_file

console = Console()

WALLPAPER_DIR = Path.home() / ".local" / "share" / "so_wallpapers" / "managed"
CONFIG_DIR = Path.home() / ".config" / "sobg"
CONFIG_FILE = CONFIG_DIR / "config.conf"
SYSTEMD_DIR = Path.home() / ".config" / "systemd" / "user"


def get_config() -> dict[str, str]:
    cfg = {"CATEGORY": "nature", "MAX_RETENTION": "25"}
    if CONFIG_FILE.exists():
        for line in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def set_config(key: str, val: str) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    cfg = get_config()
    cfg[key] = str(val)
    lines = [f'{k}="{v}"' for k, v in cfg.items()]
    CONFIG_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _get_resolution() -> str:
    if shutil.which("gnome-monitor-config"):
        res = subprocess.run(
            ["gnome-monitor-config", "-L"], check=False, capture_output=True, text=True
        )
        m = re.search(r"\d{3,4}x\d{3,4}", res.stdout)
        if m:
            return m.group(0)
    if shutil.which("xrandr"):
        res = subprocess.run(["xrandr"], check=False, capture_output=True, text=True)
        for line in res.stdout.splitlines():
            if "*" in line:
                m = re.search(r"\d{3,4}x\d{3,4}", line)
                if m:
                    return m.group(0)
    return "1920x1080"


def _fetch_bing(target: Path) -> bool:
    try:
        api = "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=en-US"
        with urllib.request.urlopen(api, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        rel_url = (data.get("images") or [{}])[0].get("url", "")
        if not rel_url:
            return False
        download_file(f"https://www.bing.com{rel_url}", target, timeout=20)
        return target.exists() and target.stat().st_size > 0
    except (urllib.error.URLError, json.JSONDecodeError, OSError, TimeoutError):
        return False


def _fetch_wallhaven(target: Path, category: str) -> bool:
    try:
        res = _get_resolution()
        q = urllib.parse.quote(category)
        api = f"https://wallhaven.cc/api/v1/search?q={q}&atleast={res}&sorting=random"
        req = urllib.request.Request(api, headers={"User-Agent": "so-manager"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        img_url = (data.get("data") or [{}])[0].get("path", "")
        if not img_url:
            return False
        req_img = urllib.request.Request(img_url, headers={"User-Agent": "so-manager"})
        with (
            urllib.request.urlopen(req_img, timeout=20) as resp,
            open(target, "wb") as f,
        ):
            shutil.copyfileobj(resp, f)
        return target.exists() and target.stat().st_size > 0
    except (urllib.error.URLError, json.JSONDecodeError, OSError, TimeoutError):
        return False


def apply_wallpaper(img_path: Path) -> None:
    os.environ.setdefault(
        "DBUS_SESSION_BUS_ADDRESS", f"unix:path=/run/user/{os.getuid()}/bus"
    )
    uri = f"file://{img_path.resolve()}"
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.background", "picture-options", "zoom"],
        check=False,
    )
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri],
        check=False,
    )
    subprocess.run(
        ["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri],
        check=False,
    )


def _clean_old(max_retention: int, keep: Path | None = None) -> None:
    files = sorted(WALLPAPER_DIR.glob("*.jpg"), key=lambda p: p.stat().st_mtime)
    if len(files) > max_retention:
        for old in files[: len(files) - max_retention]:
            if keep and old.resolve() == keep.resolve():
                continue
            old.unlink(missing_ok=True)


def run_fetch() -> None:
    WALLPAPER_DIR.mkdir(parents=True, exist_ok=True)
    cfg = get_config()
    category = cfg.get("CATEGORY", "nature")
    try:
        max_ret = max(1, int(cfg.get("MAX_RETENTION", "25")))
    except ValueError:
        max_ret = 25

    target = WALLPAPER_DIR / f"wallpaper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    ok = (
        _fetch_bing(target)
        if category.lower() == "bing"
        else _fetch_wallhaven(target, category)
    )

    if ok:
        apply_wallpaper(target)
        _clean_old(max_ret, keep=target)
        console.print(f"[green][✔] Wallpaper updated ({target.name})[/green]")
    else:
        target.unlink(missing_ok=True)
        cached = list(WALLPAPER_DIR.glob("*.jpg"))
        if cached:
            fallback = random.choice(cached)
            apply_wallpaper(fallback)
            console.print(
                f"[yellow][!] Download failed; applied cached wallpaper ({fallback.name})[/yellow]"
            )
        else:
            console.print(
                "[red][✘] Failed to download wallpaper and no cache available.[/red]"
            )
