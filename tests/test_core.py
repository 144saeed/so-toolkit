import subprocess
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from so_manager import cli, utils
from so_manager.installers import apt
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
    monkeypatch.setattr(utils, "VERSIONS_FILE", vfile)

    assert utils.load_versions() == {}
    utils.save_version("zotero", "7.0.1")
    assert utils.load_versions() == {"zotero": "7.0.1"}


def test_apt_repo_rollback_on_failure(tmp_path: Path, monkeypatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(apt, "download_file", lambda url, dest: dest.write_text("k"))

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[:3] == ["sudo", "apt", "update"]:
            raise subprocess.CalledProcessError(1, cmd)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(apt.subprocess, "run", fake_run)
    item = CatalogItem(
        "demo",
        "apt_repo",
        "core",
        True,
        "Dev",
        "",
        {
            "package": "demo",
            "binary": "demo",
            "key_url": "https://example.com/key.asc",
            "repo_line": "deb [arch=amd64] https://example.com/repo stable main",
        },
    )

    with pytest.raises(subprocess.CalledProcessError):
        apt.AptRepoInstaller().install(item)

    assert ["sudo", "rm", "-f", "/etc/apt/sources.list.d/demo.list"] in calls


def test_extract_archive_rejects_tar_slip(tmp_path: Path) -> None:
    tar_path = tmp_path / "evil.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tf:
        info = tarfile.TarInfo(name="../../evil.txt")
        info.size = 4
        import io

        tf.addfile(info, io.BytesIO(b"evil"))

    with pytest.raises(tarfile.TarError):
        utils.extract_archive(tar_path, tmp_path / "out")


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
    monkeypatch.setattr(CatalogItem, "is_installed", lambda self: True)
    monkeypatch.setattr(
        cli, "_dispatch_install", lambda item: dispatched.append(item.key) or True
    )
    monkeypatch.setattr(
        cli,
        "get_installer",
        lambda _: SimpleNamespace(supports_upgrade=True, is_managed=lambda item: True),
    )

    cli._run_update(autoremove=False)

    assert dispatched == ["gh"]


def test_dispatch_install_continues_and_exits_nonzero(monkeypatch) -> None:
    import json

    import typer

    item_bad = CatalogItem("bad", "github", "core", True, "Dev", "", {})
    item_ok = CatalogItem("good", "github", "core", True, "Dev", "", {})
    monkeypatch.setattr(cli, "load_catalog", lambda: [item_bad, item_ok])

    calls: list[str] = []

    class FakeInstaller:
        def install(self, item: CatalogItem) -> None:
            calls.append(item.key)
            if item.key == "bad":
                raise json.JSONDecodeError("bad json", "", 0)

    monkeypatch.setattr(cli, "get_installer", lambda _: FakeInstaller())

    with pytest.raises(typer.Exit) as exc_info:
        cli.install_packages(keys=["bad", "good"])
    assert exc_info.value.exit_code == 1
    assert calls == ["bad", "good"]


def test_self_uninstall_removes_only_so_block(tmp_path: Path, monkeypatch) -> None:
    zshrc = tmp_path / ".zshrc"
    zshrc.write_text(
        "export FOO=1\n"
        "# >>> SO PACKAGES INITIALIZATION >>>\n"
        "export SO_MANAGER_ROOT=/tmp/so\n"
        "# <<< SO PACKAGES INITIALIZATION <<<\n"
        "export BAR=2\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(cli.shutil, "which", lambda _: None)

    cli.self_uninstall(yes=True)

    assert zshrc.read_text(encoding="utf-8") == "export FOO=1\nexport BAR=2\n"


def test_self_update_runs_git_pull_and_uv_reinstall(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / ".git").mkdir()
    calls: list[list[str]] = []

    monkeypatch.setattr(cli, "get_repo_root", lambda: tmp_path)
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        cli.subprocess,
        "run",
        lambda cmd, **kwargs: calls.append(cmd) or SimpleNamespace(returncode=0),
    )

    cli.self_update()

    assert ["git", "-C", str(tmp_path), "pull", "--ff-only"] in calls
    assert ["uv", "tool", "install", "--force", "--editable", str(tmp_path)] in calls


def test_all_system_runs_clean_even_when_update_fails(monkeypatch) -> None:
    import typer

    cleaned: list[bool] = []
    monkeypatch.setattr(cli, "_run_update", lambda **kwargs: ["gh"])
    monkeypatch.setattr(cli, "clean_system", lambda yes=False: cleaned.append(yes))

    with pytest.raises(typer.Exit) as exc_info:
        cli.all_system(yes=True)

    assert exc_info.value.exit_code == 1
    assert cleaned == [True]


def test_menu_survives_failed_update(monkeypatch) -> None:
    choices = iter(["4) Full System Update", "q) Exit"])
    monkeypatch.setattr(
        cli.shutil, "which", lambda name: "/usr/bin/fzf" if name == "fzf" else None
    )
    monkeypatch.setattr(cli, "fzf_choose_one", lambda *a, **kw: next(choices))
    monkeypatch.setattr(cli, "_run_update", lambda **kwargs: ["gh"])
    monkeypatch.setattr("builtins.input", lambda *a: "")

    ctx = SimpleNamespace(invoked_subcommand=None)
    cli.main_callback(ctx)


def test_self_updating_custom_ownership(monkeypatch) -> None:
    from so_manager.installers.custom import CustomInstaller

    monkeypatch.setattr(
        "so_manager.installers.custom.is_binary_installed", lambda _: True
    )
    installer = CustomInstaller()
    uv_item = CatalogItem("uv", "custom", "core", True, "Dev", "", {"binary": "uv"})
    zotero_item = CatalogItem(
        "zotero", "custom", "core", True, "Docs", "", {"binary": "zotero"}
    )

    rustup_item = CatalogItem(
        "rustup", "custom", "core", False, "Dev", "", {"binary": "rustup"}
    )

    assert installer.is_managed(uv_item) is True
    assert installer.is_managed(rustup_item) is True
    assert installer.is_managed(zotero_item) is False


def test_cargo_installer_managed_and_install(monkeypatch) -> None:
    from so_manager.installers.cargo import CargoInstaller

    calls: list[list[str]] = []
    monkeypatch.setattr(
        "so_manager.installers.cargo.shutil.which",
        lambda name: "/usr/bin/cargo" if name == "cargo" else None,
    )

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd == ["cargo", "install", "--list"]:
            return SimpleNamespace(
                returncode=0,
                stdout="bacon v3.0.0:\n    bacon\nripgrep v14.0.0:\n    rg\n",
            )
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr("so_manager.installers.cargo.subprocess.run", fake_run)

    installer = CargoInstaller()
    bacon = CatalogItem(
        "bacon", "cargo", "core", False, "Dev", "", {"package": "bacon", "locked": True}
    )
    other = CatalogItem(
        "other", "cargo", "core", False, "Dev", "", {"package": "other"}
    )

    assert installer.is_managed(bacon) is True
    assert installer.is_managed(other) is False

    installer.install(bacon)
    installer.uninstall(bacon)

    assert ["cargo", "install", "--locked", "bacon"] in calls
    assert ["cargo", "uninstall", "bacon"] in calls
