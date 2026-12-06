from pathlib import Path

from so_manager import registry


def test_load_catalog_merges_user_overrides(tmp_path: Path, monkeypatch) -> None:
    user_cfg = tmp_path / "catalog.toml"
    user_cfg.write_text(
        '[github.gh]\ndesc = "Custom GH override"\n'
        '[flatpak.custom_app]\napp_id = "org.example.App"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(registry, "USER_CATALOG_PATH", user_cfg)

    items = {f"{item.method}.{item.key}": item for item in registry.load_catalog()}

    assert "github.gh" in items
    assert items["github.gh"].desc == "Custom GH override"
    assert items["github.gh"].raw["repo"] == "cli/cli"
    assert items["github.gh"].raw["binary"] == "gh"
    assert items["github.gh"].default is True
    assert "flatpak.custom_app" in items
    assert items["flatpak.custom_app"].raw["app_id"] == "org.example.App"


def test_load_catalog_enabled_false_hides_item(tmp_path: Path, monkeypatch) -> None:
    user_cfg = tmp_path / "catalog.toml"
    user_cfg.write_text("[github.gh]\nenabled = false\n", encoding="utf-8")
    monkeypatch.setattr(registry, "USER_CATALOG_PATH", user_cfg)

    keys = {item.key for item in registry.load_catalog()}
    assert "gh" not in keys


def test_load_catalog_preserves_file_order(tmp_path: Path, monkeypatch) -> None:
    user_cfg = tmp_path / "catalog.toml"
    user_cfg.write_text("", encoding="utf-8")
    monkeypatch.setattr(registry, "USER_CATALOG_PATH", user_cfg)

    keys = [item.key for item in registry.load_catalog()]
    assert keys.index("dev_base") < keys.index("telegram")
    assert keys.index("uv") < keys.index("ruff")


def test_load_catalog_rejects_duplicate_bare_keys(tmp_path: Path, monkeypatch) -> None:
    import pytest

    user_cfg = tmp_path / "catalog.toml"
    user_cfg.write_text('[flatpak.gh]\napp_id = "org.example.GH"\n', encoding="utf-8")
    monkeypatch.setattr(registry, "USER_CATALOG_PATH", user_cfg)

    with pytest.raises(SystemExit, match="Duplicate catalog key 'gh'"):
        registry.load_catalog()


def test_broken_user_plugin_is_skipped(tmp_path: Path, monkeypatch) -> None:
    from so_manager import installers

    plugins_dir = tmp_path / "plugins"
    plugins_dir.mkdir()
    (plugins_dir / "broken.py").write_text(
        "raise RuntimeError('boom')\n", encoding="utf-8"
    )

    monkeypatch.setattr(installers, "USER_PLUGINS_DIR", plugins_dir)
    monkeypatch.setattr(installers, "_DISCOVERED", False)

    methods = installers.registered_methods()
    assert "github" in methods
