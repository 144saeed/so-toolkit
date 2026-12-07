import shlex
import shutil
import subprocess
from pathlib import Path

from rich.console import Console

from so_manager import utils
from so_manager.installers import register_installer
from so_manager.installers.base import CatalogItem, InstallerPlugin

console = Console()
REPOS_DIR = Path.home() / ".local" / "share" / "so" / "repos"
SHELL_PLUGIN_DIR = Path.home() / ".config" / "so" / "plugins.d"


class GitRepoInstaller(InstallerPlugin):
    method = "git_repo"
    supports_upgrade = True
    required = ("url",)

    def _repo_path(self, item: CatalogItem) -> Path:
        return REPOS_DIR / item.key

    def is_installed(self, item: CatalogItem) -> bool:
        repo_dir = self._repo_path(item)
        if not (repo_dir / ".git").exists():
            return False
        mode = item.raw.get("install_mode", "symlink")
        if mode in {"uv_tool", "symlink"}:
            binary = item.raw.get("binary", item.key)
            return bool(shutil.which(binary))
        return True

    def install(self, item: CatalogItem) -> None:
        url = item.raw["url"]
        mode = item.raw.get("install_mode", "symlink")
        repo_dir = self._repo_path(item)
        REPOS_DIR.mkdir(parents=True, exist_ok=True)

        if (repo_dir / ".git").exists():
            console.print(
                f"[blue][*] Pulling latest updates for '{item.key}'...[/blue]"
            )
            subprocess.run(
                ["git", "-C", str(repo_dir), "config", "core.fileMode", "false"],
                check=False,
            )
            subprocess.run(
                ["git", "-C", str(repo_dir), "pull", "--ff-only"], check=True
            )
        else:
            console.print(
                f"[blue][*] Cloning toolkit '{item.key}' from {url}...[/blue]"
            )
            subprocess.run(
                ["git", "clone", "--depth", "1", "--", url, str(repo_dir)], check=True
            )
            subprocess.run(
                ["git", "-C", str(repo_dir), "config", "core.fileMode", "false"],
                check=False,
            )

        if mode == "uv_tool":
            if not shutil.which("uv"):
                console.print("[red][✘] 'uv' is required for uv_tool mode.[/red]")
                return
            subprocess.run(
                ["uv", "tool", "install", "--force", str(repo_dir)], check=True
            )

        elif mode == "symlink":
            from so_manager.utils import safe_symlink

            rel_target = item.raw["bin_target"]
            binary_name = item.raw.get("binary", Path(rel_target).name)
            src_bin = (repo_dir / rel_target).resolve()
            src_bin.chmod(0o755)
            safe_symlink(src_bin, utils.BIN_DIR / binary_name)

        elif mode == "shell_source":
            SHELL_PLUGIN_DIR.mkdir(parents=True, exist_ok=True)
            rel_script = item.raw["source_script"]
            src_script = (repo_dir / rel_script).resolve()
            loader = SHELL_PLUGIN_DIR / f"{item.key}.zsh"
            quoted = shlex.quote(str(src_script))
            loader.write_text(f"[ -f {quoted} ] && source {quoted}\n", encoding="utf-8")

        console.print(f"[green][✔] Toolkit '{item.key}' installed ({mode}).[/green]")

    def uninstall(self, item: CatalogItem) -> None:
        mode = item.raw.get("install_mode", "symlink")
        repo_dir = self._repo_path(item)
        if mode == "uv_tool" and shutil.which("uv"):
            pkg_name = item.raw.get("package", item.key)
            subprocess.run(["uv", "tool", "uninstall", pkg_name], check=False)
        elif mode == "symlink":
            binary_name = item.raw.get("binary", Path(item.raw["bin_target"]).name)
            (utils.BIN_DIR / binary_name).unlink(missing_ok=True)
        elif mode == "shell_source":
            (SHELL_PLUGIN_DIR / f"{item.key}.zsh").unlink(missing_ok=True)
        if repo_dir.exists():
            shutil.rmtree(repo_dir)
        console.print(f"[green][✔] Toolkit '{item.key}' removed.[/green]")


register_installer(GitRepoInstaller())
