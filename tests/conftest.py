from pathlib import Path

import pytest

from so_manager import installers, registry, utils
from so_manager.bg import engine as bg_engine
from so_manager.installers import apt, git_repo


@pytest.fixture(autouse=True)
def isolate_user_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(installers, "USER_PLUGINS_DIR", tmp_path / "plugins")
    monkeypatch.setattr(registry, "USER_CATALOG_PATH", tmp_path / "catalog.toml")
    monkeypatch.setattr(utils, "VERSIONS_FILE", tmp_path / "versions.json")
    monkeypatch.setattr(utils, "BIN_DIR", tmp_path / "bin")
    monkeypatch.setattr(git_repo, "REPOS_DIR", tmp_path / "repos")
    monkeypatch.setattr(git_repo, "SHELL_PLUGIN_DIR", tmp_path / "plugins.d")
    monkeypatch.setattr(bg_engine, "WALLPAPER_DIR", tmp_path / "wallpapers")

    apt._APT_UPDATED = False
