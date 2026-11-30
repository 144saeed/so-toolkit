import json
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from rich.console import Console

from so_manager import get_repo_root
from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()
BIN_DIR = Path.home() / ".local" / "bin"
APPS_DIR = Path.home() / ".local" / "share" / "applications"


def _write_desktop(app_name: str, content: str) -> None:
    APPS_DIR.mkdir(parents=True, exist_ok=True)
    desktop_file = APPS_DIR / f"{app_name}.desktop"
    desktop_file.write_text(content.strip() + "\n", encoding="utf-8")
    desktop_file.chmod(0o755)
    subprocess.run(
        ["update-desktop-database", str(APPS_DIR)], check=False, capture_output=True
    )


class CustomInstaller(InstallerPlugin):
    method = "custom"
    supports_upgrade = True

    def is_installed(self, item: CatalogItem) -> bool:
        binary = item.raw.get("binary", "")
        if not binary:
            return False
        if binary.startswith("/"):
            return Path(binary).exists()
        return bool(shutil.which(binary))

    def install(self, item: CatalogItem) -> None:
        _install_custom(item)


def _install_custom(item: CatalogItem) -> None:
    key = item.key
    BIN_DIR.mkdir(parents=True, exist_ok=True)

    if key == "uv":
        if shutil.which("uv"):
            subprocess.run(["uv", "self", "update"], check=True)
        else:
            subprocess.run(
                ["bash", "-c", "curl -fsSL https://astral.sh/uv/install.sh | sh"],
                check=True,
            )
        console.print("[green][✔] uv installed/updated.[/green]")

    elif key == "fnm":
        subprocess.run(
            [
                "bash",
                "-c",
                "curl -fsSL https://fnm.vercel.app/install | bash -s -- --skip-shell",
            ],
            check=True,
        )
        console.print("[green][✔] fnm installed/updated.[/green]")

    elif key == "antigravity_cli":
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

    elif key == "zotero":
        url = "https://www.zotero.org/download/client/dl?platform=linux-x86_64"
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
        )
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
            subprocess.run(["sudo", "rm", "-rf", "/opt/zotero"], check=True)
            subprocess.run(["sudo", "mv", str(top_dir), "/opt/zotero"], check=True)
            subprocess.run(["sudo", "chmod", "-R", "a+rX", "/opt/zotero"], check=True)

            symlink = BIN_DIR / "zotero"
            if symlink.exists() or symlink.is_symlink():
                symlink.unlink()
            symlink.symlink_to("/opt/zotero/zotero")

            _write_desktop(
                "zotero",
                """
[Desktop Entry]
Type=Application
Name=Zotero
Comment=Zotero Standalone reference manager
Exec=/opt/zotero/zotero -url %U
Icon=/opt/zotero/icons/icon128.png
Terminal=false
Categories=Office;Database;
MimeType=x-scheme-handler/zotero;
""",
            )
        console.print("[green][✔] Zotero installed to /opt/zotero.[/green]")

    elif key == "ab_download_manager":
        api_url = (
            "https://api.github.com/repos/amir1376/ab-download-manager/releases/latest"
        )
        req = urllib.request.Request(api_url, headers={"User-Agent": "so-manager"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            release = json.loads(resp.read().decode("utf-8"))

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
            urllib.request.urlretrieve(asset_url, archive)
            if install_dir.exists():
                shutil.rmtree(install_dir)
            install_dir.mkdir(parents=True)
            with tarfile.open(archive, "r:gz") as tf:
                tf.extractall(install_dir)

        bin_target = next(install_dir.rglob("bin/ABDownloadManager"), None)
        if bin_target:
            symlink = BIN_DIR / "ABDownloadManager"
            if symlink.exists() or symlink.is_symlink():
                symlink.unlink()
            symlink.symlink_to(bin_target)
        console.print("[green][✔] AB Download Manager installed.[/green]")

    elif key == "vscode_extensions":
        ext_file = get_repo_root() / "data" / "vscode_extensions.txt"
        if not shutil.which("code") or not ext_file.exists():
            console.print(
                "[yellow][!] VS Code CLI or extensions list missing.[/yellow]"
            )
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

    elif key == "antigravity_client":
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


register_installer(CustomInstaller())
