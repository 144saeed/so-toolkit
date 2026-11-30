import os
from pathlib import Path


def get_repo_root() -> Path:
    env_root = os.environ.get("SO_MANAGER_ROOT")
    if env_root and Path(env_root).exists():
        return Path(env_root).resolve()
    pkg_dir = Path(__file__).resolve().parent
    if (pkg_dir / "data").exists():
        return pkg_dir
    return pkg_dir.parents[1]
