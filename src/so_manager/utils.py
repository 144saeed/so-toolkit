import json
import os
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path

BIN_DIR = Path.home() / ".local" / "bin"
VERSIONS_FILE = Path.home() / ".local" / "share" / "so" / "versions.json"
ZSHRC_START_MARK = "# >>> SO PACKAGES INITIALIZATION >>>"
ZSHRC_END_MARK = "# <<< SO PACKAGES INITIALIZATION <<<"


def is_binary_installed(binary: str) -> bool:
    if not binary:
        return False
    if binary.startswith("/"):
        return Path(binary).exists()
    return bool(shutil.which(binary))


def safe_symlink(target: Path, link_path: Path) -> None:
    link_path.parent.mkdir(parents=True, exist_ok=True)
    if link_path.exists() or link_path.is_symlink():
        link_path.unlink()
    link_path.symlink_to(target)


def download_file(
    url: str,
    dest: Path,
    timeout: int = 30,
    headers: dict[str, str] | None = None,
) -> None:
    req_headers = {"User-Agent": "so-manager"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as out:
        shutil.copyfileobj(resp, out)


def load_versions(versions_file: Path | None = None) -> dict[str, str]:
    target = versions_file or VERSIONS_FILE
    if not target.exists():
        return {}
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_version(key: str, tag: str, versions_file: Path | None = None) -> None:
    if not tag or tag == "unknown":
        return
    target = versions_file or VERSIONS_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    versions = load_versions(target)
    versions[key] = tag
    target.write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")


def remove_version(key: str, versions_file: Path | None = None) -> None:
    target = versions_file or VERSIONS_FILE
    versions = load_versions(target)
    if key in versions:
        del versions[key]
        target.write_text(json.dumps(versions, indent=2) + "\n", encoding="utf-8")


def _get_github_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    if shutil.which("gh"):
        res = subprocess.run(
            ["gh", "auth", "token"],
            check=False,
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    return None


def github_latest_release(repo: str, timeout: int = 15) -> dict:
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "so-manager"})
    token = _get_github_token()
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def extract_archive(archive_path: Path, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    name = archive_path.name.lower()
    if name.endswith((".tar.gz", ".tgz", ".tar.xz", ".tar.bz2")):
        with tarfile.open(archive_path, "r:*") as tf:
            tf.extractall(dest_dir, filter="data")
    elif name.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(dest_dir)
    else:
        raise ValueError(f"Unsupported archive format: {archive_path.name}")
