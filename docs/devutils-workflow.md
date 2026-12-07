# AI Project DevUtils (`so dev`)

`so dev` scaffolds a self-contained `justfile` + `devutils/` workflow into any repository for clean directory trees, Ruff linting/formatting, and token-estimated `repomix` AI context bundles.

## Setup & Safe Updates

```bash
so dev init          # Initialize in current directory
so dev update        # Upgrade core scripts without touching user configs
```

* **Overwritten on `update`:** `justfile`, `devutils/just/dev.just`, `devutils/scripts/*.py`
* **Preserved on `update`:** `devutils/configs/bundles.json`, `devutils/configs/notes.md`, `devutils/just/project.just`

## Daily Recipes

| Command              | Action                                                                     |
| -------------------- | -------------------------------------------------------------------------- |
| `just`               | List all recipes and show configured trees/bundles                         |
| `just lint`          | Run `ruff check .` (auto-skips non-Python projects)                        |
| `just fix`           | Run `ruff check --fix . && ruff format .`                                  |
| `just test`          | Run `pytest` if tests exist (auto-skips otherwise)                         |
| `just env-check`     | Scan `.venv` directories and save packages to `env-status.txt`             |
| `just freeze`        | Freeze paired `.venv` environments to `requirements.lock.txt`              |
| `just prep`          | Run `fix`, then rebuild all trees and `repomix` bundles                    |
| `just mix [name]`    | Pack a specific bundle (or pick interactively via `fzf` if omitted)        |
| `just clip <target>` | Copy a generated bundle or tree directly to Wayland/X11 clipboard          |
| `just sync`          | Auto-import extra `*.just` files from `devutils/just/` into `project.just` |
