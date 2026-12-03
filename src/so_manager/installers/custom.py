import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from rich.console import Console

from so_manager import get_repo_root
from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin
from so_manager.installers.github import _load_versions, _save_version
from so_manager.utils import download_file, is_binary_installed, safe_symlink

console = Console()
BIN_DIR = Path.home() / ".local" / "bin"
APPS_DIR = Path.home() / ".local" / "share" / "applications"

_CUSTOM_HANDLERS: dict[str, Callable[[], None]] = {}


def _github_request(url: str) -> urllib.request.Request:
    req = urllib.request.Request(url, headers={"User-Agent": "so-manager"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    return req


def custom_handler(key: str) -> Callable[[Callable[[], None]], Callable[[], None]]:
    def decorator(fn: Callable[[], None]) -> Callable[[], None]:
        _CUSTOM_HANDLERS[key] = fn
        return fn

    return decorator


def _write_desktop(app_name: str, content: str) -> None:
    APPS_DIR.mkdir(parents=True, exist_ok=True)
    desktop_file = APPS_DIR / f"{app_name}.desktop"
    desktop_file.write_text(content.strip() + "\n", encoding="utf-8")
    desktop_file.chmod(0o755)
    subprocess.run(
        ["update-desktop-database", str(APPS_DIR)], check=False, capture_output=True
    )


@custom_handler("uv")
def _install_uv() -> None:
    if shutil.which("uv"):
        subprocess.run(["uv", "self", "update"], check=True)
    else:
        subprocess.run(
            ["bash", "-c", "curl -fsSL https://astral.sh/uv/install.sh | sh"],
            check=True,
        )
    console.print("[green][✔] uv installed/updated.[/green]")


@custom_handler("fnm")
def _install_fnm() -> None:
    api_url = "https://api.github.com/repos/Schniz/fnm/releases/latest"
    req = _github_request(api_url)
    with urllib.request.urlopen(req, timeout=15) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    tag = release.get("tag_name", "unknown")
    if (
        tag != "unknown"
        and _load_versions().get("fnm") == tag
        and is_binary_installed("fnm")
    ):
        console.print(f"[dim][SKIP] fnm is already at {tag}.[/dim]")
        return

    subprocess.run(
        [
            "bash",
            "-c",
            "curl -fsSL https://fnm.vercel.app/install | bash -s -- --skip-shell",
        ],
        check=True,
    )
    _save_version("fnm", tag)
    console.print(f"[green][✔] fnm updated to {tag}.[/green]")


@custom_handler("antigravity_cli")
def _install_antigravity_cli() -> None:
    if shutil.which("agy"):
        subprocess.run(["agy", "update"], check=True)
    else:
        subprocess.run(
            [
                "bash",
                "-c",
                "curl -fsSL https://antigravity.google/cli/install.sh | bash",
            ],
            check=True,
        )
    console.print("[green][✔] Antigravity CLI (agy) installed/updated.[/green]")


@custom_handler("zotero")
def _install_zotero() -> None:
    url = "https://www.zotero.org/download/client/dl?platform=linux-x86_64"
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    try:
        head_req = urllib.request.Request(url, headers=headers, method="HEAD")
        with urllib.request.urlopen(head_req, timeout=15) as head_resp:
            resolved_url = head_resp.url
    except urllib.error.HTTPError:
        get_req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(get_req, timeout=15) as get_resp:
            resolved_url = get_resp.url

    version_id = Path(resolved_url.split("?")[0]).name
    install_dir = Path.home() / ".local" / "share" / "zotero"
    if (
        version_id
        and _load_versions().get("zotero") == version_id
        and is_binary_installed("zotero")
    ):
        console.print(f"[dim][SKIP] zotero is already at {version_id}.[/dim]")
        return

    req = urllib.request.Request(resolved_url, headers=headers)
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "zotero.tar.xz"
        console.print("[blue][*] Downloading Zotero tarball...[/blue]")
        with (
            urllib.request.urlopen(req, timeout=30) as resp,
            open(archive, "wb") as out,
        ):
            shutil.copyfileobj(resp, out)

        extract_dir = Path(tmp) / "extracted"
        extract_dir.mkdir()
        with tarfile.open(archive, "r:*") as tf:
            tf.extractall(extract_dir)

        top_dir = next(extract_dir.iterdir())
        if install_dir.exists():
            shutil.rmtree(install_dir)
        install_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(top_dir), str(install_dir))

        safe_symlink(install_dir / "zotero", BIN_DIR / "zotero")
        _write_desktop(
            "zotero",
            f"""
[Desktop Entry]
Type=Application
Name=Zotero
Comment=Zotero Standalone reference manager
Exec={install_dir}/zotero -url %U
Icon={install_dir}/icons/icon128.png
Terminal=false
Categories=Office;Database;
MimeType=x-scheme-handler/zotero;
""",
        )
    _save_version("zotero", version_id)
    console.print(f"[green][✔] Zotero installed to {install_dir}.[/green]")


@custom_handler("ab_download_manager")
def _install_abdm() -> None:
    api_url = (
        "https://api.github.com/repos/amir1376/ab-download-manager/releases/latest"
    )
    req = _github_request(api_url)
    with urllib.request.urlopen(req, timeout=15) as resp:
        release = json.loads(resp.read().decode("utf-8"))

    tag = release.get("tag_name", "unknown")
    if (
        tag != "unknown"
        and _load_versions().get("ab_download_manager") == tag
        and is_binary_installed("ABDownloadManager")
    ):
        console.print(f"[dim][SKIP] ab_download_manager is already at {tag}.[/dim]")
        return

    asset_url = next(
        (
            a["browser_download_url"]
            for a in release.get("assets", [])
            if "linux_x64.tar.gz" in a.get("name", "").lower()
        ),
        None,
    )
    if not asset_url:
        console.print(
            "[red][✘] Could not locate ABDownloadManager Linux x64 release.[/red]"
        )
        return

    install_dir = Path.home() / ".local" / "ABDownloadManager"
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "abdm.tar.gz"
        console.print("[blue][*] Downloading AB Download Manager...[/blue]")
        download_file(asset_url, archive, timeout=60)
        if install_dir.exists():
            shutil.rmtree(install_dir)
        install_dir.mkdir(parents=True)
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(install_dir)

    bin_target = next(install_dir.rglob("bin/ABDownloadManager"), None)
    if bin_target:
        safe_symlink(bin_target, BIN_DIR / "ABDownloadManager")
    _save_version("ab_download_manager", tag)
    console.print(f"[green][✔] AB Download Manager updated to {tag}.[/green]")


@custom_handler("vscode_extensions")
def _install_vscode_extensions() -> None:
    ext_file = get_repo_root() / "data" / "vscode_extensions.txt"
    if not shutil.which("code") or not ext_file.exists():
        console.print("[yellow][!] VS Code CLI or extensions list missing.[/yellow]")
        return
    res = subprocess.run(
        ["code", "--list-extensions"], check=False, capture_output=True, text=True
    )
    installed = {line.strip().lower() for line in res.stdout.splitlines()}
    wanted = [
        line.strip()
        for line in ext_file.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    missing = [ext for ext in wanted if ext.lower() not in installed]
    if missing:
        args = ["code", "--force"]
        for ext in missing:
            args.extend(["--install-extension", ext])
        subprocess.run(args, check=True)
    console.print("[green][✔] VS Code extensions synced.[/green]")


@custom_handler("antigravity_client")
def _install_antigravity_client() -> None:
    console.print(
        "[yellow][!] Antigravity Desktop Client requires manual tar.gz archive path.[/yellow]"
    )
    tar_str = input("Enter path to Antigravity tar.gz: ").strip()
    icon_str = input("Enter path to icon file: ").strip()
    tar_p = Path(tar_str).expanduser()
    icon_p = Path(icon_str).expanduser()
    if not tar_p.is_file() or not icon_p.is_file():
        console.print("[red][✘] Archive or icon file not found.[/red]")
        return
    subprocess.run(["sudo", "mkdir", "-p", "/opt/antigravity-client"], check=True)
    subprocess.run(
        [
            "sudo",
            "tar",
            "-xzf",
            str(tar_p),
            "-C",
            "/opt/antigravity-client/",
            "--strip-components=1",
        ],
        check=True,
    )
    sandbox_bin = Path("/opt/antigravity-client/chrome-sandbox")
    if sandbox_bin.exists():
        subprocess.run(["sudo", "chown", "root:root", str(sandbox_bin)], check=True)
        subprocess.run(["sudo", "chmod", "4755", str(sandbox_bin)], check=True)
    ext = icon_p.suffix
    subprocess.run(
        ["sudo", "cp", str(icon_p), f"/opt/antigravity-client/app-icon{ext}"],
        check=True,
    )
    _write_desktop(
        "antigravity",
        f"""
[Desktop Entry]
Name=Antigravity
Comment=Google Antigravity Agentic Platform
Exec=/opt/antigravity-client/antigravity %U
Terminal=false
Type=Application
Icon=/opt/antigravity-client/app-icon{ext}
Categories=Development;IDE;
""",
    )
    console.print("[green][✔] Antigravity Desktop Client installed.[/green]")


class CustomInstaller(InstallerPlugin):
    method = "custom"
    supports_upgrade = True

    def is_installed(self, item: CatalogItem) -> bool:
        return is_binary_installed(item.raw.get("binary", ""))

    def install(self, item: CatalogItem) -> None:
        handler = _CUSTOM_HANDLERS.get(item.key)
        if not handler:
            console.print(
                f"[red][✘] No custom handler registered for '{item.key}'.[/red]"
            )
            return
        BIN_DIR.mkdir(parents=True, exist_ok=True)
        handler()


register_installer(CustomInstaller())
