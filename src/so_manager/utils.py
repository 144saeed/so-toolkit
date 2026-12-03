import shutil
import urllib.request
from pathlib import Path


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
