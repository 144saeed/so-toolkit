from pathlib import Path
from types import SimpleNamespace

from so_manager import cli
from so_manager.installers import apt, github
from so_manager.installers.base import CatalogItem


def test_apt_update_runs_only_once(monkeypatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(apt, "_APT_UPDATED", False)
    monkeypatch.setattr(
        apt.subprocess,
        "run",
        lambda cmd, **kwargs: calls.append(cmd) or SimpleNamespace(returncode=0),
    )

    installer = apt.AptInstaller()
    item1 = CatalogItem("g1", "apt", "core", True, "Term", "", {"packages": ["git"]})
    item2 = CatalogItem("g2", "apt", "core", True, "Term", "", {"packages": ["curl"]})

    installer.install(item1)
    installer.install(item2)

    update_calls = [c for c in calls if c[:3] == ["sudo", "apt", "update"]]
    assert len(update_calls) == 1


def test_versions_file_roundtrip(tmp_path: Path, monkeypatch) -> None:
    vfile = tmp_path / "versions.json"
    monkeypatch.setattr(github, "VERSIONS_FILE", vfile)

    assert github._load_versions() == {}
    github._save_version("zotero", "7.0.1")
    assert github._load_versions() == {"zotero": "7.0.1"}


def test_update_skips_items_with_supports_upgrade_false(monkeypatch) -> None:
    dispatched: list[str] = []

    item_auto = CatalogItem("gh", "github", "core", True, "Dev", "", {})
    item_manual = CatalogItem(
        "antigravity_client",
        "custom",
        "extra",
        False,
        "AI",
        "",
        {"supports_upgrade": False},
    )

    monkeypatch.setattr(cli, "load_catalog", lambda: [item_auto, item_manual])
    monkeypatch.setattr(cli.shutil, "which", lambda _: None)
    monkeypatch.setattr(
        cli.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0)
    )
    monkeypatch.setattr(
        cli,
        "get_installer",
        lambda _: SimpleNamespace(supports_upgrade=True),
    )
    monkeypatch.setattr(CatalogItem, "is_installed", lambda self: True)
    monkeypatch.setattr(
        cli, "_dispatch_install", lambda item: dispatched.append(item.key)
    )

    cli._run_update(autoremove=False)

    assert dispatched == ["gh"]
