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
| `just lint`          | Run `ruff check .` (Python) and/or `cargo clippy` (Rust)                   |
| `just fix`           | Run `ruff check --fix . && ruff format .` and/or `cargo fmt` + `clippy`    |
| `just test`          | Run `pytest` and/or `cargo test` if applicable                             |
| `just env-check`     | Scan `.venv` directories and save packages to `env-status.txt`             |
| `just freeze`        | Freeze paired `.venv` environments to `requirements.lock.txt`              |
| `just prep`          | Run `fix`, then rebuild all trees and `repomix` bundles                    |
| `just mix [name]`    | Pack a specific bundle (or pick interactively via `fzf` if omitted)        |
| `just clip <target>` | Copy a generated bundle or tree directly to Wayland/X11 clipboard          |
| `just sync`          | Auto-import extra `*.just` files from `devutils/just/` into `project.just` |

## Splitting Large Bundles (`splitOutput`)

To prevent oversized context files, configure `output.splitOutput` per profile in `devutils/configs/bundles.json` using either raw bytes or human-readable units (`kb`, `mb`, `gb`):

```json
{
  "repomix": {
    "all": {
      "include": ["**/*"],
      "output": {
        "splitOutput": "500kb"
      }
    }
  }
}
```

* Output naming: Repomix splits along top-level directory boundaries into numbered parts (repomix-all.1.txt, repomix-all.2.txt, etc.).

* **Notes & Clipboard:** If `devutils/configs/notes.md` is present, `<project_notes>` is injected at the top of part 1. Running `just clip all` opens a multi-select `fzf` menu (`Tab` to mark multiple parts and concatenate them into the clipboard), or you can target parts directly via `just clip all.1`, `just clip all.1,2`, `just clip all.1-3`, or `just clip "all.*"`.

* Repomix resolution: Uses a globally installed repomix binary if available, falling back automatically to npx --yes repomix@latest.
