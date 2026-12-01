# Catalog & XDG Overrides

`so-toolkit` layers a built-in catalog (`data/catalog.toml`) with your personal XDG configuration (`~/.config/so/catalog.toml`).

Initialize your personal override file:

```bash
so config init
```

Any `[method.key]` section in `~/.config/so/catalog.toml` merges with or overrides the built-in entry of the same key.

## Supported Installer Methods

| Method     | Required Fields                                 | Optional Fields                          |                 |                                         |
| ---------- | ----------------------------------------------- | ---------------------------------------- | --------------- | --------------------------------------- |
| `apt`      | `packages = [...]`                              | `profile`, `default`, `category`, `desc` |                 |                                         |
| `apt_repo` | `package`, `binary`, `key_url`, `repo_line`     | `profile`, `default`, `category`, `desc` |                 |                                         |
| `flatpak`  | `app_id`                                        | `profile`, `default`, `category`, `desc` |                 |                                         |
| `github`   | `repo`, `asset_pattern`, `binary`               | `extra_binaries`, `install_type = "deb"` |                 |                                         |
| `uv_tool`  | `package`                                       | `binary` (defaults to `key`)             |                 |                                         |
| `git_repo` | `url`, `install_mode` (`uv_tool`                | `symlink`                                | `shell_source`) | `bin_target`, `source_script`, `binary` |
| `custom`   | Python handler registered via `@custom_handler` | `binary`                                 |                 |                                         |

## Example: Adding a Flatpak & GitHub Toolkit

```toml
[flatpak.spotify]
profile = "extra"
default = false
category = "Media"
desc = "Spotify Desktop Client"
app_id = "com.spotify.Client"

[git_repo.my_zsh_plugin]
profile = "core"
default = true
category = "Shell"
desc = "Custom Zsh helper"
url = "[https://github.com/username/my-zsh-plugin.git](https://github.com/username/my-zsh-plugin.git)"
install_mode = "shell_source"
source_script = "plugin.zsh"
```
