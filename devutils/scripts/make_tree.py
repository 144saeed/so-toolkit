import fnmatch
import json
import sys
from pathlib import Path

BUNDLES_PATH = Path("devutils/configs/bundles.json")
REPORTS_DIR = Path("devutils/reports")


def is_ignored(name: str, ignore_patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(name, pat) for pat in ignore_patterns)


def build_tree(
    current_dir: Path,
    prefix: str,
    depth: int,
    max_depth: int,
    ignore_patterns: list[str],
    collapse_dirs: list[str],
) -> list[str]:
    if depth > max_depth:
        return []

    try:
        entries = sorted(
            current_dir.iterdir(),
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
    except PermissionError:
        return [f"{prefix}[Permission Denied]"]

    entries = [e for e in entries if not is_ignored(e.name, ignore_patterns)]
    lines = []

    for idx, entry in enumerate(entries):
        is_last = idx == len(entries) - 1
        connector = "└── " if is_last else "├── "
        extension = "    " if is_last else "│   "

        if entry.is_dir():
            rel_path = entry.as_posix().lstrip("./")
            if entry.name in collapse_dirs or rel_path in collapse_dirs:
                try:
                    file_count = sum(1 for _ in entry.rglob("*") if _.is_file())
                except OSError:
                    file_count = 0
                lines.append(
                    f"{prefix}{connector}{entry.name}/ [{file_count} files collapsed]"
                )
            else:
                lines.append(f"{prefix}{connector}{entry.name}/")
                lines.extend(
                    build_tree(
                        entry,
                        prefix + extension,
                        depth + 1,
                        max_depth,
                        ignore_patterns,
                        collapse_dirs,
                    )
                )
        else:
            lines.append(f"{prefix}{connector}{entry.name}")

    return lines


def generate_profile(name: str, cfg: dict) -> None:
    root = Path(cfg.get("root", "."))
    if not root.exists():
        print(f"[SKIP] Tree '{name}': root path '{root}' does not exist.")
        return

    max_depth = cfg.get("max_depth", 5)
    ignore_patterns = cfg.get("ignore", [])
    collapse_dirs = cfg.get("collapse_dirs", [])

    header = f"{root.resolve().name}/" if str(root) == "." else f"{root}/"
    tree_lines = [header] + build_tree(
        root, "", 1, max_depth, ignore_patterns, collapse_dirs
    )

    out_file = REPORTS_DIR / f"tree-{name}.txt"
    out_file.write_text("\n".join(tree_lines) + "\n", encoding="utf-8")
    print(f"[OK] Generated {out_file}")


def main() -> None:
    if not BUNDLES_PATH.exists():
        print(f"Error: {BUNDLES_PATH} not found.")
        sys.exit(1)

    data = json.loads(BUNDLES_PATH.read_text(encoding="utf-8"))
    profiles = data.get("trees", {})
    target = sys.argv[1] if len(sys.argv) > 1 else "all"

    if target == "all":
        for name, cfg in profiles.items():
            generate_profile(name, cfg)
    elif target in profiles:
        generate_profile(target, profiles[target])
    else:
        print(
            f"Unknown tree profile '{target}'. Available: {', '.join(profiles.keys())}"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
