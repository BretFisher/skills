# Recommended tools

Read this when a tool is absent. Tell the user which package or image gives them the tool, and let them install it or skip it, because installing software on their machine is their decision. Suggest the package name only: the user's own package manager picks the version, and the skill pins the actions in their workflows, not the tools on their machine.

| Tool         | Homebrew formula      | Official image                           |
| ------------ | --------------------- | ---------------------------------------- |
| `actionlint` | `actionlint`          | `rhysd/actionlint` (includes shellcheck) |
| `shellcheck` | `shellcheck`          | use the `actionlint` image               |
| `zizmor`     | `zizmor`              | `ghcr.io/zizmorcore/zizmor`              |
| `poutine`    | `poutine`             | `ghcr.io/boostsecurityio/poutine`        |
| `pinact`     | `pinact`              | none                                     |
| `gasa`       | `bretfisher/tap/gasa` | `ghcr.io/bretfisher/gasa`                |
| `gh`         | `gh`                  | none                                     |

Last checked: 2026-12-09.

Homebrew runs on macOS, Linux, and WSL. Where the user has no Homebrew, say that most tools are also in Linux and Windows package managers, and let them choose.

When the user runs a tool from its image, the container gets a token by name (`-e GH_TOKEN`, `-e GITHUB_TOKEN`) from one they already exported, so the token value never appears in a command or a transcript. The skill's scripts run local binaries only, so a tool run from its image still prints `absent` from `scripts/validate.sh`: report the container's result for that tool beside it.

## Windows: WSL or Git Bash

The skill's scripts are Bash, so on Windows they need WSL or Git Bash. Recommend WSL when both exist, because every tool in the table has a Linux build and `poutine` has no Windows one.

- **Inside WSL, install the Linux build.** A tool installed on the Windows side is `<tool>.exe` from WSL, so `command -v <tool>` and the scripts report it absent even though the user installed it. Say that when the user is sure the tool is installed.
- **Inside WSL, the repo belongs in the Linux file system** (`~/code/<repo>`), not on a Windows drive (`/mnt/c/...`). Every file read on a mounted Windows drive crosses a slower file-sharing layer, so each scan and each `git` call takes longer there. When the repo is under `/mnt/`, say so once and continue; moving it is the user's decision.
- **In Git Bash, install the Windows build.** The Windows package managers put `<tool>.exe` on `PATH`, and Git Bash finds it as `<tool>`. `poutine` reports absent there; name it in the hand-back as absent with the reason (no Windows build).
