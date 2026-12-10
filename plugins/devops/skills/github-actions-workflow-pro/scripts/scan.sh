#!/usr/bin/env bash
# scan.sh — run a scanner with the GitHub token set inside this process, from the local
# binary or, with --container, from the tool's official image.
#
# Why: zizmor (online audits) and pinact (tag resolution, min-age checks) read the
# token from the environment. Writing `GH_TOKEN=$(gh auth token) zizmor ...` on the
# caller's command line puts the token into shell traces (`set -x`), agent
# transcripts, and logs. This script fetches the token itself and exec's the tool,
# so the caller's command line, trace, and transcript only ever show `scan.sh`.
# A caller's `set -x` does not propagate into a child script.
#
# Usage:
#   scripts/scan.sh [--container] zizmor [zizmor args...]   # GH_TOKEN set from `gh auth token`
#   scripts/scan.sh pinact [pinact args...]                 # GITHUB_TOKEN set from `gh auth token`
#   scripts/scan.sh [--container] actionlint|poutine|gasa [args]   # no token needed locally
#                                                           # (gasa uses your gh login itself)
#   scripts/scan.sh [--container] --probe <tool>            # print how the tool would run; run nothing
#   scripts/scan.sh --help
#
# --container: a tool that is not installed runs from its official image instead, so the
# user installs nothing. An installed tool still runs locally. Images exist for actionlint
# (which bundles shellcheck), zizmor, poutine, and gasa; pinact publishes none. The repo
# is mounted read-only at its own path, so the same arguments work either way. The token
# reaches the container by variable name (`-e GH_TOKEN`), so its value stays out of the
# command line. gasa cannot read the git remote inside its image, so `owner/repo` from
# `origin` is added when the arguments name no repository.
#
# --probe prints `local`, `container`, or `absent <install hint>`, and exits 0 or 5.
#
# Token source: an already-exported GH_TOKEN / GITHUB_TOKEN wins (CI); otherwise
# `gh auth token`. If gh is not authenticated the tool still runs, and zizmor prints
# its own "offline mode" warning; pinact will fail on API calls and say so.
#
# Exit codes: the tool's own. 2 = bad arguments, 5 = tool not installed (the message names the
# brew formula where Homebrew exists, otherwise references/install-tools.md).
set -euo pipefail
set +x  # never trace inside this script, even if the caller exported SHELLOPTS

usage() { sed -n '2,35p' "$0" | sed 's/^# \{0,1\}//'; }

# Official images, pinned by tag and digest so a tag cannot change under the user.
# Last checked: 2026-12-10 (`make scanner-images-check` compares the tags with upstream).
IMAGE_ACTIONLINT="rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667"
IMAGE_ZIZMOR="ghcr.io/zizmorcore/zizmor:1.33.1@sha256:ecd3ffe6158de1322e05a044ed43749bee12b1dccb7e1a7859bc6ac4b2a1c516"
IMAGE_POUTINE="ghcr.io/boostsecurityio/poutine:1.1.6@sha256:722a8e0999b583c1540fe2974e691032b2d9d21b9256a17965132b6bfd0081b0"
IMAGE_GASA="ghcr.io/bretfisher/gasa:0.5.0@sha256:eb821c72f90c16cb44250320c41e1472906b05d4c969cef17f067a2915b30341"

container=0
probe=0
while [ $# -gt 0 ]; do
  case "$1" in
    --container) container=1; shift ;;
    --probe) probe=1; shift ;;
    *) break ;;
  esac
done

tool="${1:-}"
case "$tool" in
  ""|-h|--help) usage; [ -n "$tool" ]; exit 2 ;;
esac
shift

image=""
case "$tool" in
  actionlint) image="$IMAGE_ACTIONLINT" ;;
  zizmor) image="$IMAGE_ZIZMOR" ;;
  poutine) image="$IMAGE_POUTINE" ;;
  gasa) image="$IMAGE_GASA" ;;
  pinact|shellcheck) ;;
  *)
    echo "scan.sh: unknown tool '$tool' (zizmor, pinact, actionlint, poutine, gasa, shellcheck)" >&2
    exit 2
    ;;
esac

# Homebrew covers macOS and any Linux or WSL that has it; every other system gets the per-OS table.
# A tool with an image also names the container option, which installs nothing.
install_hint() {
  local formula="$tool" hint
  [ "$formula" = gasa ] && formula="bretfisher/tap/gasa"
  if command -v brew >/dev/null 2>&1; then
    hint="brew install $formula"
  else
    hint="install commands for this OS: references/install-tools.md"
  fi
  if [ -n "$image" ] && [ "$container" -eq 0 ] && command -v docker >/dev/null 2>&1; then
    hint="$hint; or add --container to run its image"
  fi
  echo "$hint"
}

how="absent"
if command -v "$tool" >/dev/null 2>&1; then
  how="local"
elif [ "$container" -eq 1 ] && [ -n "$image" ]; then
  if docker info >/dev/null 2>&1; then
    how="container"
  else
    echo "scan.sh: --container needs a running Docker daemon (docker info failed)" >&2
  fi
fi

if [ "$probe" -eq 1 ]; then
  if [ "$how" = absent ]; then
    echo "absent $(install_hint)"
    exit 5
  fi
  echo "$how"
  exit 0
fi

if [ "$how" = absent ]; then
  echo "scan.sh: $tool is not installed ($(install_hint))" >&2
  exit 5
fi

token=""
need_token() {
  if [ -n "${GH_TOKEN:-}" ]; then token="$GH_TOKEN"
  elif [ -n "${GITHUB_TOKEN:-}" ]; then token="$GITHUB_TOKEN"
  elif command -v gh >/dev/null 2>&1; then token="$(gh auth token 2>/dev/null || true)"
  fi
  if [ -z "$token" ]; then
    echo "scan.sh: no GitHub token (gh not authenticated); running $tool without one" >&2
  fi
}

# The variable a tool reads its token from; empty for a tool that needs none here.
token_var=""
case "$tool" in
  zizmor) token_var="GH_TOKEN" ;;
  pinact) token_var="GITHUB_TOKEN" ;;
  gasa) [ "$how" = container ] && token_var="GITHUB_TOKEN" ;;  # locally gasa uses the gh login itself
esac
if [ -n "$token_var" ]; then
  need_token
  [ -n "$token" ] && export "$token_var=$token"
fi

if [ "$how" = local ]; then
  exec "$tool" "$@"
fi

# Container run. The repo root is mounted read-only at the same path and the working directory
# is kept, so relative and absolute paths inside the repo mean the same thing as they do locally.
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
run=(docker run --rm -i -v "$root:$root:ro" -w "$PWD")
# The image's user is not the owner of the mounted repo, and git refuses such a repo without this.
run+=(-e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e "GIT_CONFIG_VALUE_0=*")
if [ -n "$token_var" ] && [ -n "$token" ]; then
  run+=(-e "$token_var")  # name only: docker copies the value from this process's environment
fi

if [ "$tool" = gasa ] && [ "${1:-}" = run ]; then
  named=0
  for arg in "$@"; do
    case "$arg" in
      -*|*/*/*|.*|/*) ;;
      */*) named=1 ;;
    esac
  done
  if [ "$named" -eq 0 ]; then
    slug="$(git config --get remote.origin.url 2>/dev/null \
      | sed -E -e 's#^(git@github\.com:|ssh://git@github\.com/|https?://github\.com/)##' -e 's#\.git$##' -e 's#/$##' || true)"
    case "$slug" in
      ""|*:*|*@*|*/*/*) ;;  # not a github.com owner/repo remote: gasa reports the missing argument itself
      */*) set -- "$@" "$slug" ;;
    esac
  fi
fi

exec "${run[@]}" "$image" "$@"
