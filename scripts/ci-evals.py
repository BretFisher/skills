#!/usr/bin/env python3
"""Run the evals of each skill that a pull request changes, and write a Markdown result.

Why: a skill change is otherwise merged on reading. This script runs the same evals
on the skill from the base branch and on the skill from the pull request, so a
reviewer sees if the change helped.

The eval definitions, checks.py, the harness, and the Makefile always come from the
base ref. Only the skill folder comes from the pull request, because a pull request
must not change the check that judges it.

Usage:
  ci-evals.py [--base origin/main] [--limit 3] [--model ID] [--grader-model ID]
              [--effort high] [--jobs 2] [--out skill-evals.md]

Needs git, make, yq (mikefarah), and a signed-in `claude` CLI. Every run calls the model.
Exit 1 when a run did not finish; the pass rates never change the exit code.
"""

import argparse
import concurrent.futures
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ("eval-run", "eval-check", "eval-grade", "eval-finalize", "eval-benchmark")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def changed_skills(base):
    paths = git("diff", "--name-only", f"{base}...HEAD", "--", "plugins").split()
    return sorted({p.split("/")[3] for p in paths if re.match(r"plugins/[^/]+/skills/[^/]+/", p)})


def export(base, dest, skills=()):
    """Copy the base ref to dest, then replace each named skill folder with the working tree's copy."""
    dest.mkdir()
    archive = subprocess.run(["git", "archive", base], cwd=ROOT, check=True, capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(archive)).extractall(dest, filter="data")
    for skill in skills:
        for old in dest.glob(f"plugins/*/skills/{skill}"):
            shutil.rmtree(old)
        for new in ROOT.glob(f"plugins/*/skills/{skill}"):
            shutil.copytree(new, dest / new.relative_to(ROOT))
    return dest


def run_evals(copy, skill, ids, args):
    """Run every make step for one skill in one copy. Return the gradings, or None when a step failed."""
    options = [f"SKILL={skill}", "ITER=ci", "HARNESS=claude", "GRADER_HARNESS=claude", f"MODEL={args.model}",
               f"GRADER_MODEL={args.grader_model}", f"EFFORT={args.effort}", f"EVALS={ids}", f"JOBS={args.jobs}"]
    with open(copy / f"{skill}.log", "w") as log:
        for step in STEPS:
            if subprocess.run(["make", "-C", str(copy), step, *options], stdout=log, stderr=subprocess.STDOUT).returncode:
                print(f"{copy.name}: {skill}: {step} failed\n{(copy / f'{skill}.log').read_text()[-3000:]}", flush=True)
                return None
    gradings = {}
    for path in sorted(copy.glob(f"evals/{skill}/runs/iteration-ci/eval-*/*/run-*/grading.json")):
        tokens = json.loads((path.parent / "timing.json").read_text())["total_tokens"]
        gradings[(path.parts[-4], path.parts[-3])] = (json.loads(path.read_text())["expectations"], tokens)
    return gradings


def score(gradings, config):
    verdicts = [e["passed"] for (_, c), (exps, _) in gradings.items() if c == config for e in exps]
    return sum(verdicts), len(verdicts)


def cell(passed, total):
    return f"{passed}/{total} ({passed / total:.0%})"


def report(skill, base, pr):
    if base is None or pr is None:
        return f"| {skill} | run failed | | | |", []
    (bp, bt), (pp, pt) = score(base, "with_skill"), score(pr, "with_skill")
    none = [cell(*score(g, "without_skill")) for g in (base, pr)]
    row = (f"| {skill} | {none[0]} and {none[1]} | {cell(bp, bt)} | {cell(pp, pt)} | "
           f"{(pp / pt - bp / bt) * 100:+.0f} points |")
    flips = []
    for key, (exps, _) in sorted(pr.items()):
        if key[1] == "with_skill":
            before = {e["text"]: e["passed"] for e in base.get(key, ([], 0))[0]}
            flips += [f"- {skill}, {key[0]}: {'fail to pass' if e['passed'] else 'pass to fail'}: {e['text']}"
                      for e in exps if e["text"] in before and before[e["text"]] != e["passed"]]
    return row, flips


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="origin/main", help="Trusted ref that supplies the evals and the harness")
    parser.add_argument("--limit", type=int, default=3, help="Run only the first N evals of each skill; 0 runs all")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--grader-model", default="claude-haiku-5-5")
    parser.add_argument("--effort", default="high")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--out", type=Path, default=ROOT / "skill-evals.md")
    args = parser.parse_args()

    skills, notes = [], []
    for skill in changed_skills(args.base):
        if "evals.json" in git("ls-tree", "--name-only", args.base, f"evals/{skill}/"):
            skills.append(skill)
        else:
            notes.append(f"- {skill}: skipped, because `{args.base}` has no evals for it.")
    temp = Path(tempfile.mkdtemp(prefix="ci-evals-"))
    copies = [export(args.base, temp / "base"), export(args.base, temp / "pr", skills)]
    rows, flips, tokens, failed = [], [], 0, False
    with concurrent.futures.ThreadPoolExecutor() as pool:
        for skill in skills:
            evals = json.loads((copies[0] / f"evals/{skill}/evals.json").read_text())["evals"]
            ids = ",".join(str(e["id"]) for e in evals[:args.limit or None])
            base, pr = pool.map(lambda copy: run_evals(copy, skill, ids, args), copies)
            failed |= base is None or pr is None
            tokens += sum(t for g in (base, pr) if g for _, t in g.values())
            row, changed = report(skill, base, pr)
            rows.append(row)
            flips += changed
            notes.append(f"- {skill}: ran evals {ids}; `{args.base}` has {len(evals)}.")
    lines = ["## Skill evals", ""]
    if rows:
        lines += [f"Model `{args.model}`, effort `{args.effort}`, one run for each eval, {tokens:,} executor tokens. "
                  f"The evals and the graders come from `{args.base}`. This result is advisory.", "",
                  f"| Skill | No skill (two runs) | Skill on `{args.base}` | Skill in this PR | Change |",
                  "| --- | --- | --- | --- | --- |", *rows, "",
                  "The two no-skill runs use the same prompts, so their difference shows the noise of one run.", ""]
        lines += ["Assertions with a different verdict in this PR:", "", *flips, ""] if flips else []
    else:
        lines += ["This pull request changes no skill that has evals.", ""]
    args.out.write_text("\n".join(lines + notes) + "\n")
    print(args.out.read_text())
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
