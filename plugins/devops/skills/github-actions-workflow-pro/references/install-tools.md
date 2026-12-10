# Installing the scanners

Read this when a tool is absent and the user wants it: the install command for a machine with no Homebrew (Linux without `brew`, Windows, or WSL), or a `docker run` sample when they would rather install nothing. Where `brew` exists, `scripts/scan.sh` and `scripts/validate.sh` already print the `brew install` command.

Find the system first, because the command depends on it: `uname -s` prints `Darwin` on macOS, `Linux` on Linux and inside WSL (there `uname -r` contains `microsoft`), and `MINGW` or `MSYS` in Git Bash on Windows. Offer the command from the matching column and wait, because installing software on the user's machine is their decision. A column with several commands lists them in the order to offer.

| Tool         | macOS                              | Linux                                                                                                                   | Windows (PowerShell)                                                                                            | Upstream install page                                            |
| ------------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `actionlint` | `brew install actionlint`          | `go install github.com/rhysd/actionlint/cmd/actionlint@latest`; Arch: `pacman -S actionlint`                            | `winget install actionlint`                                                                                     | <https://github.com/rhysd/actionlint/blob/main/docs/install.md>  |
| `shellcheck` | `brew install shellcheck`          | Debian, Ubuntu: `sudo apt install shellcheck`; Fedora: `sudo dnf install ShellCheck`; Arch: `pacman -S shellcheck`      | `winget install --id koalaman.shellcheck`                                                                       | <https://github.com/koalaman/shellcheck#installing>              |
| `zizmor`     | `brew install zizmor`              | `uv tool install zizmor` or `pipx install zizmor`; with Rust: `cargo install --locked zizmor`; Arch: `pacman -S zizmor` | `uv tool install zizmor` or `pipx install zizmor`                                                               | <https://docs.zizmor.sh/installation/>                           |
| `poutine`    | `brew install poutine`             | The Linux binary from its releases page, moved onto `PATH`                                                              | No Windows build: run it inside WSL                                                                             | <https://github.com/boostsecurityio/poutine#installation>        |
| `pinact`     | `brew install pinact`              | `go install github.com/suzuki-shunsuke/pinact/v5/cmd/pinact@latest`, or `mise use -g pinact@latest`                     | `scoop bucket add suzuki-shunsuke https://github.com/suzuki-shunsuke/scoop-bucket`, then `scoop install pinact` | <https://github.com/suzuki-shunsuke/pinact/blob/main/INSTALL.md> |
| `gasa`       | `brew install bretfisher/tap/gasa` | `go install github.com/bretfisher/gasa@latest`, or the Linux archive from its releases page                             | The Windows zip from its releases page, or `go install github.com/bretfisher/gasa@latest`                       | <https://github.com/bretfisher/gasa#install>                     |
| `gh`         | `brew install gh`                  | `sudo apt install gh` or `sudo dnf install gh`, after adding GitHub's package repository as the upstream page describes | `winget install --id GitHub.cli --source winget`                                                                | <https://github.com/cli/cli#installation>                        |

Last checked: 2026-12-09. The upstream page is the current source and this table is a hint, so when a command here fails, give the user the link from that row instead of trying variations.

Homebrew also runs on Linux and inside WSL. When the user has it or wants it, one command covers every row: `brew install actionlint shellcheck zizmor poutine pinact bretfisher/tap/gasa gh`.

`go install` puts the binary in `$(go env GOPATH)/bin`, and `uv tool install` and `pipx install` put it in `~/.local/bin`. When `command -v <tool>` still finds nothing after an install, check that directory is on `PATH` before reporting a failed install, because a fresh shell profile often leaves it out.

## Run from an official image instead

When the user would rather install nothing and Docker is running, give them the sample for that tool, run from the repo root. Each line uses the tool's own official image; `pinact` and `gh` publish none.

```bash
docker run --rm -v "$PWD:/repo:ro" --workdir /repo rhysd/actionlint:latest
docker run --rm -v "$PWD:/src:ro" -e GH_TOKEN ghcr.io/zizmorcore/zizmor:latest --collect=all /src
docker run --rm -v "$PWD:/repo:ro" ghcr.io/boostsecurityio/poutine:latest analyze_local /repo
docker run --rm -e GITHUB_TOKEN ghcr.io/bretfisher/gasa:latest run <owner>/<repo>
```

`-e GH_TOKEN` and `-e GITHUB_TOKEN` pass a token the user has already exported, by name, so its value stays out of the command. The actionlint image includes shellcheck. The skill's scripts run local binaries only, so a tool run this way still prints `absent` from `scripts/validate.sh`: report the container's result for that tool beside it.

## Windows: WSL or Git Bash

The skill's scripts are Bash, so on Windows they need WSL or Git Bash. Recommend WSL when both exist, because every tool in the table has a Linux build and `poutine` has no Windows one.

- **Inside WSL, install with the Linux column.** A tool installed on the Windows side is `<tool>.exe` from WSL, so `command -v <tool>` and the scripts report it absent even though the user installed it. Say that when the user is sure the tool is installed.
- **Inside WSL, the repo belongs in the Linux file system** (`~/code/<repo>`), not on a Windows drive (`/mnt/c/...`). Every file read on a mounted Windows drive crosses a slower file-sharing layer, so each scan and each `git` call takes longer there. When the repo is under `/mnt/`, say so once and continue; moving it is the user's decision.
- **In Git Bash, install with the Windows column.** The Windows package managers put `<tool>.exe` on `PATH`, and Git Bash finds it as `<tool>`. `poutine` reports absent there; name it in the hand-back as absent with the reason (no Windows build).
