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

# Bundle a specific profile (e.g., just mix core | devutils | devconfigs)
mix target:
    @python3 devutils/scripts/run_mix.py {{target}}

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
