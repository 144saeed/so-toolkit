import importlib.util
from pathlib import Path


def _load_run_mix():
    script_path = (
        Path(__file__).resolve().parents[1] / "devutils" / "scripts" / "run_mix.py"
    )
    spec = importlib.util.spec_from_file_location("run_mix", script_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_deep_merge_preserves_siblings() -> None:
    run_mix = _load_run_mix()
    base = {
        "output": {"style": "xml", "filePath": "devutils/reports/repomix-all.txt"},
        "ignore": {"useGitignore": True, "customPatterns": ["*.tmp"]},
    }
    override = {
        "output": {"style": "markdown"},
        "ignore": {"useGitignore": False},
    }

    merged = run_mix._deep_merge(base, override)

    assert merged["output"]["style"] == "markdown"
    assert merged["output"]["filePath"] == "devutils/reports/repomix-all.txt"
    assert merged["ignore"]["useGitignore"] is False
    assert merged["ignore"]["customPatterns"] == ["*.tmp"]


def test_dev_init_backs_up_existing_justfile(tmp_path: Path) -> None:
    from so_manager.dev.manager import init_or_update_devutils

    jf = tmp_path / "justfile"
    jf.write_text("custom:\n\techo hi\n", encoding="utf-8")

    init_or_update_devutils(target_dir=tmp_path, update_only=False)

    assert (tmp_path / "justfile.pre-so.bak").exists()
    assert "# managed-by: so dev" in jf.read_text(encoding="utf-8")


def test_template_and_repo_devutils_do_not_drift() -> None:
    root = Path(__file__).resolve().parents[1]
    tpl = root / "src" / "so_manager" / "templates" / "devutils"
    assert (tpl / "run_mix.py").read_text(encoding="utf-8") == (
        root / "devutils" / "scripts" / "run_mix.py"
    ).read_text(encoding="utf-8")
    assert (tpl / "make_tree.py").read_text(encoding="utf-8") == (
        root / "devutils" / "scripts" / "make_tree.py"
    ).read_text(encoding="utf-8")
    assert (tpl / "dev.just").read_text(encoding="utf-8") == (
        root / "devutils" / "just" / "dev.just"
    ).read_text(encoding="utf-8")
    assert (tpl / "justfile").read_text(encoding="utf-8") == (
        root / "justfile"
    ).read_text(encoding="utf-8")


def test_make_tree_anchored_ignore() -> None:
    import importlib.util

    script_path = (
        Path(__file__).resolve().parents[1] / "devutils" / "scripts" / "make_tree.py"
    )
    spec = importlib.util.spec_from_file_location("make_tree", script_path)
    assert spec and spec.loader
    make_tree = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_tree)

    assert make_tree.is_ignored("devutils", "src/x/devutils", ["/devutils"]) is False
    assert make_tree.is_ignored("devutils", "devutils", ["/devutils"]) is True


def test_bg_engine_handles_empty_wallhaven(monkeypatch, tmp_path: Path) -> None:
    import io
    import json

    from so_manager.bg import engine

    class FakeResp:
        def __enter__(self):
            return io.BytesIO(json.dumps({"data": []}).encode("utf-8"))

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(engine, "_get_resolution", lambda: "1920x1080")
    monkeypatch.setattr(engine.urllib.request, "urlopen", lambda *a, **kw: FakeResp())
    assert engine._fetch_wallhaven(tmp_path / "w.jpg", "nonexistent") is False


def test_bg_engine_handles_empty_bing(monkeypatch, tmp_path: Path) -> None:
    import io
    import json

    from so_manager.bg import engine

    class FakeResp:
        def __enter__(self):
            return io.BytesIO(json.dumps({"images": []}).encode("utf-8"))

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(engine.urllib.request, "urlopen", lambda *a, **kw: FakeResp())
    assert engine._fetch_bing(tmp_path / "b.jpg") is False
