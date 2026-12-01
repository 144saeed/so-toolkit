# Clean all generated reports
clean:
    @rm -f devutils/reports/*.txt devutils/reports/*.xml devutils/reports/*.md
    @echo "Reports cleaned."

# Check Python code quality and imports with ruff (skips non-Python projects)
lint:
    @if command -v ruff >/dev/null 2>&1 && { [ -f pyproject.toml ] || find . -maxdepth 4 -not -path '*/.venv/*' -not -path '*/node_modules/*' -name '*.py' -print -quit | grep -q .; }; then \
        ruff check .; \
    else \
        echo "[SKIP] No Python files detected or ruff not installed."; \
    fi

# Auto-fix Python lint issues and format code with ruff
fix:
    @if command -v ruff >/dev/null 2>&1 && { [ -f pyproject.toml ] || find . -maxdepth 4 -not -path '*/.venv/*' -not -path '*/node_modules/*' -name '*.py' -print -quit | grep -q .; }; then \
        ruff check --fix . && ruff format .; \
    else \
        echo "[SKIP] No Python files detected or ruff not installed."; \
    fi

# Run pytest if tests/ or test_*.py files and pytest are available
test:
    @if { [ -d tests ] || find . -maxdepth 4 -not -path '*/.venv/*' -not -path '*/node_modules/*' -name 'test_*.py' -print -quit | grep -q .; }; then \
        if [ -x .venv/bin/pytest ]; then \
            .venv/bin/pytest; \
        elif command -v pytest >/dev/null 2>&1; then \
            pytest; \
        else \
            echo "[SKIP] pytest not installed."; \
        fi; \
    else \
        echo "[SKIP] No tests detected."; \
    fi

# Scan all .venv directories and save installed packages to devutils/reports/env-status.txt
env-check:
    @mkdir -p devutils/reports
    @python3 -c 'import shutil, subprocess; from pathlib import Path; venvs = sorted(p for p in Path(".").rglob(".venv") if p.is_dir()); out = Path("devutils/reports/env-status.txt"); lines = []; [lines.extend([f"=== {v} ===", subprocess.run([shutil.which("uv"), "pip", "list", "--python", str(v / "bin/python")] if shutil.which("uv") else [str(v / "bin/pip"), "list"], capture_output=True, text=True).stdout.strip(), ""]) for v in venvs if (v / "bin/python").exists()]; out.write_text("\n".join(lines) if lines else "No .venv directories found.\n", encoding="utf-8"); print(f"[OK] Scanned {len(venvs)} .venv(s) -> {out}")'

# Update requirements.txt for isolated .venv environments that already use requirements.txt
freeze:
    @found=0; \
    for req in $(find . -maxdepth 3 -name 'requirements.txt' -not -path '*/.venv/*' -not -path '*/node_modules/*'); do \
        dir=$(dirname "$req"); \
        if [ -x "$dir/.venv/bin/pip" ]; then \
            "$dir/.venv/bin/pip" freeze > "$req"; \
            echo "[OK] Froze $dir/.venv -> $req"; \
            found=1; \
        fi; \
    done; \
    if [ "$found" -eq 0 ]; then \
        echo "[SKIP] No requirements.txt paired with a .venv found."; \
    fi

# Format/fix code first, then rebuild all AI context bundles
prep: fix mix-all

# Clean and build all project trees and repomix bundles
mix-all: clean tree-all bundle-all status

# Generate all configured directory trees
tree-all:
    @python3 devutils/scripts/make_tree.py all

# Generate a specific directory tree (e.g., just tree full)
tree target:
    @python3 devutils/scripts/make_tree.py {{target}}

# Bundle all project repomix profiles defined in bundles.json
bundle-all:
    @python3 devutils/scripts/run_mix.py all

# Bundle a specific profile (or pick interactively with fzf if no target is given)
mix target="":
    @python3 devutils/scripts/run_mix.py {{target}}

# Enable devutils repomix bundling in mix-all
devutils-on:
    @python3 -c 'import json; from pathlib import Path; p = Path("devutils/configs/bundles.json"); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; d["bundle_devutils"] = True; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8"); print("[OK] bundle_devutils -> True")'

# Disable devutils repomix bundling in mix-all
devutils-off:
    @python3 -c 'import json; from pathlib import Path; p = Path("devutils/configs/bundles.json"); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; d["bundle_devutils"] = False; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=2) + "\n", encoding="utf-8"); print("[OK] bundle_devutils -> False")'

# Force-build the devutils repomix bundle regardless of toggle state
mix-devutils:
    @mkdir -p devutils/reports
    @python3 devutils/scripts/run_mix.py --devutils --force

# Copy a generated report file directly to system clipboard
clip target:
    @python3 devutils/scripts/run_mix.py --clip {{target}}

# Auto-import any extra *.just files in devutils/just/ into project.just
sync:
    @python3 devutils/scripts/run_mix.py --sync

# Show configured trees, bundles, and current report token estimates
info:
    @python3 devutils/scripts/run_mix.py --info

# Show size and estimated tokens of generated files in reports/
status:
    @python3 devutils/scripts/run_mix.py --status

# Add google-antigravity Python SDK locally via uv
add-agy:
    @uv add google-antigravity
