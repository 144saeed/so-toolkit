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


def test_parse_byte_size() -> None:
    import pytest

    run_mix = _load_run_mix()
    assert run_mix._parse_byte_size(500000) == 500000
    assert run_mix._parse_byte_size("500kb") == 500 * 1024
    assert run_mix._parse_byte_size("1.5 MB") == int(1.5 * 1024 * 1024)
    assert run_mix._parse_byte_size("2gb") == 2 * 1024**3

    with pytest.raises(ValueError):
        run_mix._parse_byte_size("0kb")
    with pytest.raises(ValueError):
        run_mix._parse_byte_size("invalid")


def test_run_bundle_split_output_and_latest_fallback(
    tmp_path: Path, monkeypatch
) -> None:
    import json

    run_mix = _load_run_mix()
    reports = tmp_path / "reports"
    reports.mkdir()
    notes = tmp_path / "notes.md"
    notes.write_text("Important project context", encoding="utf-8")

    monkeypatch.setattr(run_mix, "REPORTS_DIR", reports)
    monkeypatch.setattr(run_mix, "NOTES_PATH", notes)
    monkeypatch.setattr(run_mix.shutil, "which", lambda _: None)

    recorded_cmds: list[list[str]] = []
    recorded_cfg: dict = {}

    def fake_run(cmd: list[str], **kwargs):
        recorded_cmds.append(cmd)
        cfg_path = Path(cmd[cmd.index("-c") + 1])
        recorded_cfg.update(json.loads(cfg_path.read_text(encoding="utf-8")))
        (reports / "repomix-all.1.txt").write_text("part 1 body", encoding="utf-8")
        (reports / "repomix-all.2.txt").write_text("part 2 body", encoding="utf-8")

    monkeypatch.setattr(run_mix.subprocess, "run", fake_run)

    run_mix.run_bundle(
        "all",
        {"include": ["**/*"], "output": {"splitOutput": "500kb"}},
        is_system=False,
    )

    assert recorded_cmds[0][:3] == ["npx", "--yes", "repomix@latest"]
    assert recorded_cfg["output"]["splitOutput"] == 500 * 1024

    part1 = (reports / "repomix-all.1.txt").read_text(encoding="utf-8")
    part2 = (reports / "repomix-all.2.txt").read_text(encoding="utf-8")
    assert part1.startswith(
        "<project_notes>\nImportant project context\n</project_notes>"
    )
    assert "part 1 body" in part1
    assert part2 == "part 2 body"


def test_copy_to_clipboard_split_parts(tmp_path: Path, monkeypatch) -> None:
    run_mix = _load_run_mix()
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "repomix-all.1.txt").write_text("content part 1", encoding="utf-8")
    (reports / "repomix-all.2.txt").write_text("content part 2", encoding="utf-8")
    (reports / "repomix-all.3.txt").write_text("content part 3", encoding="utf-8")

    monkeypatch.setattr(run_mix, "REPORTS_DIR", reports)
    monkeypatch.setattr(
        run_mix, "_select_parts_fzf", lambda opts: ["repomix-all.2.txt"]
    )

    copied: list[str] = []
    monkeypatch.setattr(run_mix, "_write_clipboard_text", copied.append)

    run_mix.copy_to_clipboard("all")
    assert copied == ["content part 2"]

    copied.clear()
    run_mix.copy_to_clipboard("all.1")
    assert copied == ["content part 1"]

    copied.clear()
    run_mix.copy_to_clipboard("all.1,3")
    assert copied == ["content part 1\n\ncontent part 3"]

    copied.clear()
    run_mix.copy_to_clipboard("all.*")
    assert copied == ["content part 1\n\ncontent part 2\n\ncontent part 3"]


def test_copy_to_clipboard_multi_select_combines_parts(
    tmp_path: Path, monkeypatch
) -> None:
    run_mix = _load_run_mix()
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "repomix-all.1.txt").write_text("first part", encoding="utf-8")
    (reports / "repomix-all.2.txt").write_text("second part", encoding="utf-8")

    monkeypatch.setattr(run_mix, "REPORTS_DIR", reports)
    monkeypatch.setattr(
        run_mix,
        "_select_parts_fzf",
        lambda opts: ["repomix-all.1.txt", "repomix-all.2.txt"],
    )

    copied: list[str] = []
    monkeypatch.setattr(run_mix, "_write_clipboard_text", copied.append)

    run_mix.copy_to_clipboard("all")
    assert copied == ["first part\n\nsecond part"]
