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
