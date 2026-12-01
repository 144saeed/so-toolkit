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
    assert "flatpak.custom_app" in items
    assert items["flatpak.custom_app"].raw["app_id"] == "org.example.App"
