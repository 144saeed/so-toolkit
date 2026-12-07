# CLI Reference

## Package & System Management

| Command                                    | Description                                                                  |
| :----------------------------------------- | :--------------------------------------------------------------------------- |
| `so`                                       | Launch interactive `fzf` dashboard                                           |
| `so list [--profile ...] [--missing\|--installed]` | Show catalog items and installation status                                   |
| `so install [keys...] [--dry-run]`                 | Install specific keys or pick interactively via `fzf`                        |
| `so install --default [--dry-run]`                 | Install all items marked `default = true`                                    |
| `so install --profile <name> [--dry-run]`          | Install all items in a profile                                               |
| `so uninstall <keys...> [--dry-run]`               | Uninstall catalog items by key                                               |
| `so update [--dry-run]`                            | Upgrade APT (first), Flatpak, and all upgradeable external tools             |
| `so clean [--yes]`                                 | Clean trash, thumbnails, `apt autoremove/clean`, and unused Flatpak runtimes |
| `so all [--yes]`                                   | Run `so update` followed by `so clean`                                       |

## Diagnostics, Config & Lifecycle

| Command                     | Description                                                   |
| :-------------------------- | :------------------------------------------------------------ |
| `so doctor`                 | Verify CLI dependencies, `PATH`, XDG config, and `sobg.timer` |
| `so config init`            | Create `~/.config/so/catalog.toml`                            |
| `so config edit`            | Open `~/.config/so/catalog.toml` in `$EDITOR`                 |
| `so self-update`            | Update `so-toolkit` via git pull or `uv tool upgrade`         |
| `so self-uninstall [--yes]` | Remove `so-toolkit` CLI, `sobg.timer`, and `~/.zshrc` block   |

## Project & Desktop Modules

| Command                           | Description                                |
| :-------------------------------- | :----------------------------------------- |
| `so dev init [path]`              | Scaffold `devutils` in target project      |
| `so dev update [path]`            | Update `devutils` core scripts             |
| `so dev add-agy`                  | Add `google-antigravity` SDK via `uv`      |
| `so bg`                           | Launch interactive wallpaper manager       |
| `so bg fetch`                     | Download and apply a wallpaper immediately |
| `so bg enable [--schedule "..."]` | Enable `systemd --user` wallpaper timer    |
