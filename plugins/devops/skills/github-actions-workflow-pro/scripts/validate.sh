#!/usr/bin/env bash
# validate.sh — run actionlint, zizmor, poutine, and pinact --check on workflow files in one call.
#
# Why: the Validate step used to be four commands, each a tool call the model paid for on every
# pass, and a forgotten flag on one of them changed the result. One call, fixed flags, one summary.
# zizmor and pinact run through scan.sh, which sets the GitHub token inside its own process, so the
# token never appears in a command line, trace, or transcript.
#
# Usage:
#   scripts/validate.sh [--container] [--dir <repo-root>] <workflow-file>...
#     --dir        repository root poutine scans (default: current directory; poutine reads
#                  <root>/.github/workflows itself and ignores the file list)
#     --container  a tool that is not installed runs from its official image through scan.sh
#                  (actionlint, zizmor, poutine; pinact has none), so the user installs nothing
#
# Output: each tool's findings under a "== <tool>" header and a per-tool "clean" or "findings" line
# ("error" when docker could not run an image), then one summary line: "validate: clean" or
# "validate: N tool(s) reported findings".
# A tool that is not installed prints "<tool>: absent (<hint>)" and does not fail the run; the hint comes
# from scan.sh: the brew formula where Homebrew exists, otherwise references/install-tools.md, plus the
# --container option when Docker is present. The caller reports it by name.
#
# Exit codes: 0 clean, 1 at least one tool reported findings, 2 bad arguments.
set -euo pipefail
set +x

here="$(cd "$(dirname "$0")" && pwd)"
scan="$here/scan.sh"
root="."
container=""
files=()

usage() { sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dir) root="${2:?--dir needs a path}"; shift 2 ;;
    --container) container="--container"; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "validate.sh: unknown option $1" >&2; usage; exit 2 ;;
    *) files+=("$1"); shift ;;
  esac
done
[ ${#files[@]} -gt 0 ] || { echo "validate.sh: no workflow files given" >&2; usage; exit 2; }

if [ -n "$container" ] && ! docker info >/dev/null 2>&1; then
  echo "validate.sh: --container needs a running Docker daemon; a tool that is not installed is reported absent" >&2
fi

fail=0
absent=()

run_tool() {
  # run_tool <tool> <args...>; scan.sh picks the local binary or the image, and the tool's own
  # exit code decides clean vs findings
  local name="$1" state; shift
  if ! state="$("$scan" ${container:+"$container"} --probe "$name" 2>/dev/null)"; then
    echo "$name: absent (${state#absent })"
    absent+=("$name")
    return 0
  fi
  printf '\n== %s\n' "$name"
  local code=0
  "$scan" ${container:+"$container"} "$name" "$@" || code=$?
  if [ "$code" -eq 0 ]; then
    echo "$name: clean"
  elif [ "$state" = container ] && [ "$code" -eq 125 ]; then
    # 125 is docker's own failure (no pull, no start), so the tool never ran
    echo "$name: error (docker could not run the image; the tool did not run)"
    fail=$((fail + 1))
  else
    echo "$name: findings"
    fail=$((fail + 1))
  fi
}

run_tool actionlint "${files[@]}"
run_tool zizmor --no-progress --collect=all "${files[@]}"
run_tool poutine analyze_local "$root" --quiet --disable-version-check --fail-on-violation
run_tool pinact run --check --verify-comment --min-age 7 --verify-min-age "${files[@]}"

echo
if [ "$fail" -eq 0 ]; then
  if [ ${#absent[@]} -gt 0 ]; then
    echo "validate: clean (absent: ${absent[*]})"
  else
    echo "validate: clean"
  fi
else
  echo "validate: $fail tool(s) reported findings"
  exit 1
fi
