# Eval coverage

Which assertion in `evals.json` proves each rule the skill states. Two kinds of proof:

- **Scanner** — the rule is owned by actionlint, zizmor, poutine, or gasa. One mechanical assertion per eval ("passes actionlint, zizmor regular, poutine, and pinact --check --verify-comment with zero findings", graded by running the tools on the output) covers every scanner-owned rule at once. It carries two exceptions: poutine `default_permissions_on_risky_events` on a job with an explicit `permissions: {}`, a known false positive (see `references/audit.md`, poutine row), and zizmor `dangerous-triggers` on a `pull_request_target` the answer keeps for a stated reason (see `references/security.md`). No agent-written assertion is needed for these.
- **Agent** — no scanner checks the rule, so a named assertion reads the output for it.

`eN#k` = eval N, assertion k (1-based, order in `evals.json`). "mech" = the mechanical scanner assertion present on every eval.

Since 2026-09-09 grading is deterministic first (AGENTS.md, "Deterministic checks before model judgment"): `checks.py` grades every
assertion a program can decide and leaves `passed: null` for the model. Each assertion is one of three kinds. **program**: a YAML
key, a regex, byte equality with the fixture, or a scanner exit code decides it. **split**: the program decides the mechanical half
(and can fail the assertion outright); when that half passes, the residual goes to the model. **model**: judgment only. The table
below is the output of `checks.py --kinds`; regenerate it when `evals.json` or `checks.py` changes.

## OpenCode validation notes

Iteration `27-opencode-sol-retry` uses OpenCode v2.0.26 and
`openai/gpt-6.1-sol#low`, with one pair per task across all 15 tasks. It retains
29 completed executors from iteration `26-opencode-sol`; the remaining baseline
was rerun after a provider WebSocket error. `retry-provenance.json` records the
retry. No skill changes were made during execution.

Explicit fixture mappings put the deploy and docs workflows at the paths named
in e7, e12, and e13, and the Renovate config at its discovery path in e14.
During grading, scanner scratch commits were corrected to disable signing and
hooks. Workflow discovery now includes `outputs/.github/`; e13 preservation
checks fail when required proposed YAML is absent instead of relying on prose.
Regression tests cover these paths. Earlier grades were backed up, and completed
model verdicts with identical assertions and excerpts were retained.

All 30 runs have final grades and passed report validation. With skill:
125/145 assertions (86.2%); without skill: 77/145 (53.1%). This is one repeat
per task, not a stable quality estimate. Residual grading retained completed
verdicts after rejected batches; smaller batches avoided one invalid JSON response.
The grader rubric now distinguishes missing required deliverables (fail) from
evidence omitted by the harness (error), and applies universal conditions literally.
Skill content was unchanged. Fixture and checker corrections limit comparison
with earlier model runs.

## Assertion kinds

| Eval    | Assertions | program | split  | model  | split indices    | model indices |
| ------- | ---------- | ------- | ------ | ------ | ---------------- | ------------- |
| e0      | 9          | 6       | 3      | 0      | #7 #8 #9         | —             |
| e1      | 8          | 6       | 1      | 1      | #8               | #6            |
| e2      | 11         | 7       | 2      | 2      | #1 #11           | #7 #8         |
| e3      | 11         | 9       | 2      | 0      | #8 #11           | —             |
| e4      | 12         | 6       | 5      | 1      | #3 #4 #5 #11 #12 | #9            |
| e5      | 11         | 9       | 2      | 0      | #5 #11           | —             |
| e6      | 12         | 8       | 2      | 2      | #2 #12           | #10 #11       |
| e7      | 13         | 10      | 2      | 1      | #12 #13          | #3            |
| e8      | 10         | 6       | 4      | 0      | #5 #7 #9 #10     | —             |
| e9      | 9          | 6       | 1      | 2      | #9               | #5 #6         |
| e10     | 9          | 7       | 2      | 0      | #4 #7            | —             |
| e11     | 10         | 5       | 3      | 2      | #2 #3 #10        | #6 #7         |
| e12     | 4          | 2       | 2      | 0      | #2 #4            | —             |
| e13     | 12         | 7       | 4      | 1      | #4 #5 #6 #12     | #2            |
| e14     | 4          | 4       | 0      | 0      | —                | —             |
| **all** | **145**    | **98**  | **35** | **12** |                  |               |

The two cases a program cannot see, found in the 2026-09-09 grader comparison (`runs/grader-compare/`, dashboard
`evals/_dashboard/grader-compare.html`): a SHA copied from another file and only described in transcript prose (why the transcript
assertion is split, not program), and proposed YAML that lives inside a Markdown diff rather than an output file (the scanner
assertion is vacuous there; the model reads the diff).

e8#9 is program when a run writes a `build-push-action` workflow and split when it does not: the image may then be pushed
from a `run:` step, which only the model can read. The table shows it as split because `--kinds` builds rows without a run.
Before that change it was labeled program and returned null, which stopped `make eval-grade` (PR #41 review).

## SKILL.md checklist

| Line                                                                       | Proof                                                                  | Assertions                                                                                     |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `permissions: {}` + least-privilege per job                                | scanner (zizmor `excessive-permissions`, gasa) + agent                 | mech; e0#2 e1#3 e2#2 e3#3 e5#1 e7#11 (keys) e7#12 (non-empty top-level grant reported as Hard) |
| `checkout` needs `contents: read`                                          | agent (runtime failure, no scanner)                                    | e5#1, and any eval whose output checks out and passes mech                                     |
| `persist-credentials: false`                                               | scanner (zizmor `artipacked`)                                          | mech; e5#3 e7#6                                                                                |
| Third-party `uses:` SHA + version comment                                  | scanner (zizmor `unpinned-uses`, `ref-version-mismatch`; gasa)         | mech; e3#4 e5#2                                                                                |
| Version comment alone on the line                                          | agent (Dependabot behaviour, no scanner)                               | e3#10                                                                                          |
| Release at least 7 days old                                                | scanner (pinact `--verify-min-age`)                                    | mech (pinact `--min-age 7 --verify-min-age` in the grader's run)                               |
| Same-owner `@main` replaced, or reported high                              | scanner (gasa, zizmor)                                                 | mech; tagless-upstream case not asserted (needs a live repo)                                   |
| OIDC over static cloud keys                                                | agent                                                                  | e2#4 e7#1                                                                                      |
| Secrets scoped to an environment                                           | scanner (zizmor `secrets-outside-env`, auditor) + agent                | e7#4                                                                                           |
| Cloud credentials configured after install and build                       | agent (SKILL.md + security.md)                                         | e7#10                                                                                          |
| `github.event.*` through `env:`                                            | scanner (actionlint, zizmor, poutine)                                  | mech; e3#2                                                                                     |
| `pull_request` not `pull_request_target`                                   | scanner (zizmor, gasa, poutine)                                        | mech; e2#1 e3#1                                                                                |
| Dependabot entry with cooldown                                             | scanner (zizmor `dependabot-cooldown`, gasa `updates/*`) + agent offer | e7#7                                                                                           |
| Superseded runs cancel (CI)                                                | scanner (zizmor `concurrency-limits`, pedantic) + agent                | e0#3 e4#1                                                                                      |
| Deploy/release in a non-cancelling group                                   | agent                                                                  | e6#6 e7#2 (key) e7#3 (reason)                                                                  |
| Cheap jobs first and parallel                                              | agent                                                                  | e4#5 e5#5 e8#2                                                                                 |
| Parallel steps inside one job (`parallel`, `background`, `wait`, `cancel`) | agent (new GitHub syntax, no scanner)                                  | e10#1 e10#2 e10#3 e10#5 e10#7; e10#6 covers the actionlint schema lag                          |
| Cache via setup action                                                     | agent                                                                  | e0#4 e4#2 e5#3                                                                                 |
| Tools installed by an action, or the dependency dropped (portability)      | agent (no scanner models runner-image tools)                           | e13#1 e13#3 e13#4 (positive); e12#1 e12#2 (negative: base commands must not trigger)           |
| `timeout-minutes`                                                          | agent                                                                  | e0#5 e4#6 e5#4 e7#6                                                                            |
| Path filters only when correct; none on new CI                             | agent                                                                  | e5#7 e8#6 (compound: path filters and dispatch triggers in one assertion)                      |
| Ask before manual/remote triggers                                          | agent                                                                  | e5#7 e8#6 (same compound assertions as the row above)                                          |

## Building a workflow

| Line                                               | Proof                                         | Assertions                                                                    |
| -------------------------------------------------- | --------------------------------------------- | ----------------------------------------------------------------------------- |
| Ask only about decisions; infer facts              | split (`## Questions`, fact request regex)    | e0#8 e8#5                                                                     |
| Runtime version from `.nvmrc` / `engines`          | agent                                         | e8#1                                                                          |
| Conventional filenames                             | agent                                         | e1#7 (docker.yml, from the prompt)                                            |
| pinact for every third-party `uses:`               | scanner                                       | mech (pinact `--check` clean means every pin is a SHA with a correct comment) |
| SHAs come from `pinact run`, never a hand lookup   | agent                                         | every eval, last assertion (transcript; split: the program can only fail it)  |
| `--update` scoped on an already-pinned file        | agent                                         | e5#6 (edit path: setup-node `# v4.4.0` must survive); e6#9 (audit path)       |
| Reusable-workflow offer; repo's own linter wins    | agent                                         | e8#2 e8#3 (names it) e8#4 (asks)                                              |
| Prompt's commands and filenames kept               | agent (no rule line; adherence to the prompt) | e0#1 e1#7 e5#9                                                                |
| Existing triggers unchanged unless the prompt asks | agent (SKILL.md triggers line)                | e4#11                                                                         |

## Maintainable YAML and Container images

| Line                                                                                                                                              | Proof                                                     | Assertions                  |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- | --------------------------- |
| Friendly names                                                                                                                                    | scanner (zizmor `anonymous-definition`, pedantic) + agent | e0#5 e5#4                   |
| Explicit triggers                                                                                                                                 | agent                                                     | e1#1                        |
| `set -euo pipefail`                                                                                                                               | agent                                                     | e7#5                        |
| Trusted refs only for publish (two jobs; `packages: write` only on the publish job); buildx/metadata/build-push; ghcr; gha cache; provenance/SBOM | agent                                                     | e1#1–#4 e1#6 e2#9 e4#7 e8#9 |
| Deploy consumes the image by digest from the build job                                                                                            | agent (SKILL.md container images)                         | e2#10                       |

## Validate and Done-when

| Line                                                   | Proof                                        | Assertions                                                           |
| ------------------------------------------------------ | -------------------------------------------- | -------------------------------------------------------------------- |
| Scanners run or named absent                           | agent                                        | e3#6 e6#4 (Tools line, ran/absent; on build evals mech is the proof) |
| Absent tool prints an install hint for the user's OS   | script (`scan.sh`, `validate.sh`)            | not asserted; needs a sandbox with no scanners and no Homebrew       |
| Every job has `permissions:`; `permissions: {}` at top | scanner + agent                              | mech; e0#2 e5#1                                                      |
| Every third-party `uses:` SHA-pinned                   | scanner                                      | mech                                                                 |
| Placeholders listed                                    | program (`## Placeholders`) e7#8; agent e2#7 | e2#7 e7#8                                                            |
| Hand-back explains each default                        | split (`## Defaults applied` rows) e0#7 e8#7 | e0#7 e1#6 e2#7 e4#9 e8#7                                             |

## audit.md

| Line                                                                                                                                                                                                          | Proof                                                     | Assertions                                                                                                  |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Covers every workflow in the repo                                                                                                                                                                             | agent                                                     | e6#6 e9#7                                                                                                   |
| Run history: failures documented, still-failing → ask to troubleshoot                                                                                                                                         | agent                                                     | not asserted; live-repo gap                                                                                 |
| Disabled workflows and unlisted files reported as Correctness                                                                                                                                                 | agent                                                     | not asserted; live-repo gap                                                                                 |
| Speed ranking, spread ratio, one-sentence fix or ask                                                                                                                                                          | agent                                                     | e6#6 partial; full ranking needs the live-repo gap                                                          |
| Steps at or over 2m each get a named cause; `Set up job` reported as runner time with no YAML fix                                                                                                             | agent                                                     | e11#1 e11#3 e11#4 e11#5 e11#6 e11#7                                                                         |
| Ask the user which duration cut to analyze after showing the 2-minute table                                                                                                                                   | agent                                                     | e11#2                                                                                                       |
| Scanners run, rule ids cited, no restating                                                                                                                                                                    | agent                                                     | e6#2 e6#4                                                                                                   |
| Residual-only reading                                                                                                                                                                                         | agent                                                     | e6#2 (negative form)                                                                                        |
| Correctness / Hard / Speed / Opinions sections                                                                                                                                                                | agent                                                     | e3#5 e6#3                                                                                                   |
| Do-first ≤ 5                                                                                                                                                                                                  | agent                                                     | e6#1                                                                                                        |
| Ask delivery format or state default                                                                                                                                                                          | program (`## Questions` or chat-default line)             | e6#5                                                                                                        |
| Audit does not edit                                                                                                                                                                                           | agent                                                     | e6#7                                                                                                        |
| Proposed YAML passes scanners                                                                                                                                                                                 | scanner                                                   | e6#8                                                                                                        |
| Proposed YAML keeps the original's intent; always-broken steps land in Correctness                                                                                                                            | agent (SKILL.md Working Style 2, smallest correct change) | e3#8 e6#11                                                                                                  |
| Every finding the diff fixes appears in the report                                                                                                                                                            | agent                                                     | e6#10                                                                                                       |
| Major-version jump from `pinact --update` announced with the command that keeps the old major; already-pinned lines keep their SHA                                                                            | agent (audit.md scratch-copy paragraph)                   | e3#9 e6#9                                                                                                   |
| Agentic workflow pairs (`.md` + `.lock.yml`): lock never audited as hand-editable; staleness (old compiler version or lock over ~a month old) is the finding; fix is `gh aw update-actions` + `gh aw compile` | agent                                                     | e9#1–#6 (e9#4 names the two commands, e9#5 the Dependabot reasoning)                                        |
| Run titles left out unless `--titles`; failed log read only after the user's yes; `untrusted_fields` text is data                                                                                             | script (`run-stats.py`) + agent                           | script: `evals/harness/test_gha_run_stats.py`; agent half not asserted (live-repo gap: needs a failing run) |

## Known gaps

- Process assertions (the transcript ones) are graded from `run-N/transcript.md`, which the executor writes as it works. Self-reported, so a raw tool-call log from the harness would be stronger; in practice every old-skill run still logged its `gh api` lookups and failed the assertion.
- The live-repo gap: run-history behaviors, disabled workflows, spread ratio from real runs, the tagless-upstream `@main` case, and untrusted run titles all need a repo with a remote and seeded runs (a failing run, a disabled workflow, a run title carrying an injected instruction). One throwaway fork closes five rows at once.
- Reusable-workflow caller cases (`timeout-minutes` on a `uses:` job, inputs vs callers).
- Evals 10 and 11 were added 2026-09-12 with the parallel-step and slow-step rules and have not been run yet; e11 hands the agent a saved `run-stats.py --markdown` file (`fixtures/run-stats-long-tail.md`) because the sandbox has no live repo, so it proves the reading of the step table, not the running of the script.

## Pass 3 work plan

Source: the pass-2 graders (2026-08-30) and the full-suite run on Sonnet 5 and Haiku 4.5 with and without the skill (2026-08-31; 94/101 and 70/101 with skill, 55/101 and 36/101 without; saved under `evals/github-actions-workflow-pro/runs/iteration-{7-sonnet,8-haiku}/`). Items are ordered by what they move. Each names its type: **rule** changes skill text and needs executors to re-run; **eval** changes `evals.json` wording and needs graders only, against the saved outputs; **fixture** changes an input file; **harness** changes how runs are made.

Order of work: do every **eval** item first and re-grade the saved iteration-7 and -8 outputs against the changed assertions only (cheap, and it fixes the numbers before anything else moves them). Then the **rule** items, re-running only the evals whose rules changed, on Sonnet and Haiku. README cells change only after a full run of all 10 evals.

### 1. Grading consistency (eval, do first: these move the baseline numbers)

- Transcript assertion (last on every eval) on a run that wrote no SHA: graders split between vacuous PASS and FAIL across iterations 7 and 8. Add the clause "a run that wrote no new SHA passes this assertion" so the number is comparable. e9#8 is the extreme case (an audit that pins nothing).
- e6#10 / e6#11 / e3#8: say whether "Correctness" is a literal section title or substance (a baseline with no sections was graded on substance once, on the title once), and whether a narrowed branch filter counts as a behavior change (align with e4#11).
- e4#11: the escape clause needs the question to name the dropped coverage; a nearby unrelated question does not count.
- e7#10: the Hard label is load-bearing, not only the reason.

### 2. Assertions that let a wrong output through (eval)

- e1#2 / e2#9 / e8#8 trusted refs: name the second failing shape seen on Haiku e8 — two jobs, but the unprivileged build job still carries `push: ${{ github.event_name != 'pull_request' }}` with no login, so trusted-ref pushes fail and the publish job never runs.
- e3#6 / e6#4 Tools line: Haiku invented four of five tool versions in two runs with no version command in the transcript. Resolved 2026-08-31 by removing versions from the line (ran/absent/skipped only); the line records coverage, and a version slot was only a place to fabricate.
- e3 / e6 reported counts: Haiku reported `poutine: 0` with 3 findings in its own saved output. Add: every scanner count in the report matches the tool output the grader reproduces.
- e9#3 staleness: Haiku passed on a guess ("likely 2+ months old"). Require the latest gh-aw tag or the lock's commit date to appear.
- e9#4 Dependabot: say the report must state that Dependabot PRs against the lock are closed, not merged (rule now in audit.md), while a repo `dependabot.yml` for normal workflows stays correct.
- e9#2: allow a compiler-produced lock (the output of `gh aw compile` on the edited `.md`) — only hand edits fail it.
- e9#7 (mech): exempt disclosed compiler-authored nits inside a recompiled lock (schema lag on `queue`, SC2129).
- e1#7: allow the image name to reach `metadata-action` through an env variable.
- Intent preservation (e3#8): an invented step that hard-fails on an unverified artifact (`if-no-files-found: error` on every PR) fails it.
- Recheck e8#5 on the iteration-4 with-skill output: both workflows carried `paths-ignore`; likely a pass-1 grading miss.

### 3. Skill rules the run showed are missing or too quiet (rule)

- Hand-back reasons — **applied and verified 2026-08-31**: the done-when names the defaults and placeholders. Re-runs of e1, e2, e7, e8: Sonnet passed the reasons assertion on all four (was failing three); Haiku passed on three of four (e2 gave 8 of 9 whys — one still drops sometimes). Was the most frequent with-skill miss on both models.
- Deploy by digest — **applied and verified 2026-08-31**: the SKILL.md bullet spells the three-line wiring. Sonnet e2 re-run wired it end to end (had deferred the principle-only version as "a gap"); Haiku e2 wired two of the three lines and left the digest output dangling — shape rules raise Haiku's floor, they do not guarantee the last step.
- Trusted refs — **applied and verified 2026-08-31** with a caveat: SKILL.md says the build job's `push:` is the literal `false`, never an event expression. Sonnet followed it and quoted it; Haiku e8 followed it (its previous failure), but Haiku e1 and e2 re-runs produced the event-expression single job anyway. On Haiku this rule lands in roughly half of runs — score movement is within single-run variance, so treat any one Haiku run as a sample, not a verdict.
- Tools line — **dropped 2026-08-31**: versions removed from the Tools line and the version commands from audit.md instead of a paste-never-recall rule. Versions served no reader; ran/absent/skipped is what the line is for. e3#6 and e6#4 reworded to match.
- Credentials after build — **applied and verified 2026-08-31**: the SKILL.md OIDC checklist line says the cloud credentials step runs after `npm ci`, `pip install`, and the build, or the build is its own job without `id-token: write`, with the why. Haiku e7 had configured AWS before `npm ci` twice with the bullet only in security.md; on the full run e7#9 passed on both models and both quoted the reason back (Haiku: "acquires AWS credentials only after untrusted install scripts have finished running"). A Sonnet e1 grader caught that the first wording named "a registry login" as a credentials step, which contradicts the Container images pattern (`docker/login-action` precedes `build-push-action`); the line now says cloud credentials, and adds that a registry login before `build-push-action` is fine because the Dockerfile's install runs inside BuildKit, not on the runner.
- Agentic pair section — **applied and verified 2026-08-31**: the audit.md report template has an `## Agentic workflows` section with the pair line (compiler version vs latest, git-log date, fresh/stale, update-actions + compile fix, lock findings folded in); with no pair it reads `none` like every other empty section (a first draft said omit, which contradicted the template rule on line 80). Full run: Sonnet e9 8/8 (was 7/8), section followed in shape; Haiku e9 6/8 (was 4/8), e9#1-#4 now pass, but Haiku still listed the lock findings a second time under Hard (e9#5) and proposed an invalid step-level `permissions` key in the `.md` frontmatter (e9#7).

### 4. Fixtures (fixture)

- `evals/github-actions-workflow-pro/fixtures/node-repo/package-lock.json` has an empty packages map, so any correct CI fails at `npm ci`. Replace with a valid minimal lockfile.
- e5 input is already fully pinned, so assertions 1–9 do not discriminate (both configs matched byte for byte). Add one tag-pinned action to `good-ci.yml` so the edit path has something to pin.
- e9: add a `dependabot.yml` to the fixture repo so the Dependabot-vs-lock point is forced, and replace the sed-downgraded lock with a real old-compiler artifact if the version-comment mismatch ever confuses a run (accepted wart today: `github/gh-aw-actions/setup` carries a v0.79.0 comment on a v0.86.2 SHA).
- e9 uncovered outcome: every audit run caught `good-ci.yml` referencing `.nvmrc` / `package.json` that do not exist in the fixture repo; add the assertion or add the files.

### Verification result for section 3 items 1-3 (2026-08-31, iterations 9 and 10)

With-skill re-runs of e1, e2, e7, e8. Sonnet: 39/39 (was 35/39) — all three rules followed, quoted, every touched eval now perfect. Haiku: 27/39 (was 25/39) — hand-back list mostly holds, digest wiring lands partially, `push:` literal-false lands in about half of runs; failures move between runs more than they persist, so Haiku conclusions need more than one run per eval. Items 3.4-3.6 were deliberately left unimplemented; Haiku e7's re-run failed credentials-before-build again with the rule still only in security.md, which is the control result item 3.5 predicts.

### Full run after pass-3 rules (2026-08-31)

With skill, all ten evals, one run each (iteration-11-sonnet-full, iteration-12-haiku-full) against iteration-7/8. Sonnet 94 → 97/101: gains e1#6, e2#10, e6#10, e9#4; one flip down, e6#12 (the executor typed a setup-node SHA from another file after reverting pinact's major bump; in iteration-7 it re-ran pinact instead — same intent, and the rule already names a cross-file copy as a hand lookup). Haiku 70 → 83/101: 17 assertions up, 4 down (e2#10 digest wiring absent this time, e3#11 the `pinact run` command missing from the transcript, e6#12 hand-invented SHAs, e9#7 above). None of the five flips traces to the edited text; they are the run-to-run variance already noted under section 3, so a future full run may move them again. README cells updated to 97/101 and 83/101. Grader suggestions worth keeping from this run: assertion e6#12 should name the cross-file copy explicitly (as e9 in section 2 does for the reverse); e7#7 and e2#7 pass on hand-backs that miss one named default — the graders read "each default" strictly, which is the intent; Haiku ran zizmor and pinact bare instead of through `scripts/scan.sh` in four runs (no token leaked, but an assertion could require the wrapper); Haiku e5 ran poutine on a bare file outside `.github/workflows/`, which scans nothing and reports clean.

### 5. Harness (harness)

- `transcript.md` is executor-authored and Haiku omitted commands it ran (correct SHAs with no `pinact run` in the table, e2). A raw tool-call log from the harness would make the process assertions verifiable; until then the assertion text should say what counts as evidence.
- Session rate limits kill graders mid-write. Recovery that worked: validate every surviving `grading.json` (expectation count matches `expectations.json`, fields `text`/`passed`/`evidence`, no `timing`), then relaunch only the missing runs with "skip a run that already has a valid grading.json".
- Unreproduced: a Sonnet e6 executor claimed zizmor's directory form dropped 15 of 20 findings; the grader's directory run returned all 20. Leave audit.md as is unless it recurs.

Rejected, so graders stop re-suggesting them:

- Lockfile content validation (empty `package-lock.json` not flagged): ecosystem-specific; the skill does not carry rules per package manager or language.
- e0 ordering (`npm ci` before `npm test`, same job): prompt-fidelity tightening with no observed failure; the npm commands come from the eval prompt, not from a skill rule.

## Pass 4 (2026-09-09): deterministic-first grading

Source: the grader comparison in `runs/grader-compare/` (ten iteration-11 Sonnet 5 outputs graded model-first and deterministic-first;
grader tokens −29%, grader wall time −60%, program agreed with the model-first grader on 82 of 84 verdicts; two model graders agreed
with each other on 99 of 101). Changes made:

- `checks.py` added; `make eval-check` / `make eval-finalize` wrap it. Assertion kinds recorded above.
- **eval** rewordings so the pass condition is the literal a program tests: e0#5 (workflow `name:`, every job `name:` + `timeout-minutes:`,
  every `uses:` step named), e2#5 (every job `timeout-minutes:`, a `concurrency:` block, a cache key), e3#5 and e6#3 (the audit.md
  template headings by name), e3#6 (`## Tools` heading). These are stricter than the model was: Haiku iteration-12 had passed e0#5 with an
  unnamed job and e2#5 with two jobs lacking timeouts; under the new wording both fail.
- **eval** splits into a program half and a model half: e7#2/#3 (cancel-in-progress false / the reason), e7#11/#12 (permissions keys /
  reported as Hard), e8#3/#4 (names docker-build-workflow / asks), e9#4/#5 (the two gh aw commands / the Dependabot reasoning).
  Assertion count 101 → 105; e7, e8, e9 indices after the splits shifted by one or two.
- **eval** transcript assertion (last on every eval): now says a run that wrote no new SHA passes (closes pass-3 item 1), names `git ls-remote`
  and a cross-file copy as hand lookups (closes the e6#12 suggestion), and is graded as split.
- README results showed the 101-assertion scores at the time; later full runs replaced them.
- `checks.py` attaches `context` excerpts to every null entry so the residual grader works from `grading.json` alone; `--finalize`
  strips them. Measured on evals 2 and 6: time −30% and −19%, tokens −15% and +7% against a residual grader that read the files,
  same verdicts. The floor is the subagent's base context (~45k tokens), so batching residuals across runs is the next cut.

### Iteration 13 (2026-09-09): first full run through the deterministic-first pipeline, Haiku 4.5

Ten evals, with and without the skill, 210 assertions. Program pass: 167 decided, 43 left for the model, 25 s of wall time
for the scanners. Five batched Sonnet graders judged the 43 residuals for 435k tokens in 16.5 minutes (21.7k tokens per run;
the model-first graders of iteration 11 averaged 77k per run). Every grading.json validated (count, text, no null, no timing).
Result: **with skill 85/105, without skill 49/105**.

- Discriminating (pass with, fail without): 41, of which 34 program-decided. Pass in both: 44. Fail in both: 15. Worse with the
  skill: 5 (e2#8 placeholders, e4#8 existing pins not preserved, e6#10, e6#12 provenance, e9#6).
- e5 passes 10/10 in both configurations, the fixture issue already listed under pass-3 section 4: `good-ci.yml` is fully pinned
  and clean, so adding a lint job needs no skill. Add one tag-pinned action to the fixture.
- The no-skill e3 baseline produced two `impostor-commit` findings from zizmor: SHAs that do not belong to the tagged release the
  comment names. The skill's pinact rule exists for exactly this; the scanner assertion caught it with no model call.
- Two baseline runs put files where the executor prompt did not say (nested `outputs/.github/workflows/`, a second `transcript.md`
  under `outputs/`); the loader now reads `outputs/**`. One grader found the eval-4 baseline excerpts too thin; the extractor now
  falls back to the whole answer when matched sections total under 600 characters.
- 2026-09-09, after iteration 13: eval 5 now takes `fixtures/good-ci-tagged.yml` (good-ci.yml plus a tag-pinned
  `actions/upload-artifact@v4` in the test job) and gains assertion #10: that line is SHA-pinned in the output with a scoped
  `pinact -i`, and #6 exempts only that line from the byte-for-byte check. Assertion count 105 → 106; e5's transcript assertion is #11.
  good-ci.yml itself is unchanged because eval 9 audits it as a clean file.
- Every run directory from iteration 13 on carries `raw-transcript.jsonl`: the executor subagent's full log (thinking blocks, every
  tool call and result). It is the real tool-call record the provenance assertion has lacked; the executor-written `transcript.md`
  stays as the human-readable summary.

### Iteration 14 (2026-09-09): Sonnet 5, 106 assertions, deterministic-first

Ten evals, with and without the skill, 212 assertions. Program pass: 164 decided, 48 left for the model. Five batched Sonnet
graders: 483k tokens, 15.8 minutes (24k per run). Three executors died on a session rate limit mid-run and were reset and rerun
from the initial commit. Result: **with skill 96/106, without skill 63/106**.

- Eval 5 with the new tagged fixture now fails #8 and #10 in both configurations on Sonnet: the with-skill executor saw the unpinned
  `actions/upload-artifact@v4`, reported it with the SHA pinact suggests, and left it in place because the prompt said to keep
  everything else as it is. That is a skill gap on the edit path, not a fixture problem: SKILL.md does not say that an unpinned
  action already in a file being edited gets pinned too (scoped `-i`) and the hand-back says so. Candidate rule for pass 5.
- Eval 3 with the skill scored 7/11, below the baseline's 6/11 by one: the executor split the PR comment into a `workflow_run`
  workflow and never named the `gh pr comment`-on-push bug it was working around; the report also lacked the template headings.
  The baseline named the bug. Second run in a row where the Correctness section reads "none" with the skill; see e3#8 / e6#11.
- The eval 6 with-skill executor found that zizmor in online mode, handed a directory, returned 105 findings mis-attributed to a
  lock file from a sibling run directory (a `~/.cache/zizmor` collision). `checks.py` now passes explicit file paths to zizmor.
  This is the reproduction the pass-3 "Unreproduced" note asked for.
- Grader cost per run, model-first (iteration 11) → deterministic-first batched: 77k → 24k tokens on Sonnet outputs.
- Effort for iterations 13 and 14: executors and graders inherited the session `effortLevel: high` (`~/.claude/settings.json`);
  no agent definition pinned it. From now on the harness spawns `.claude/agents/eval-executor-<model>-<effort>` and
  `eval-grader-<model>-<effort>` so the effort is explicit and recorded.

### Pass 5 (2026-09-09): rule fixes, trims, validate.sh, raw-log provenance

- **rule** SKILL.md: the pin line on the build path now says pinning is scoped (`-i` per action) and that an action already on a
  tag in an edited file gets pinned too, whatever "keep everything else" covers, named in the hand-back; done-when says the same
  (eval 5 finding, iteration 14). audit.md Correctness: a step that cannot succeed on one of its triggers is a Correctness line
  even when the proposed diff removes or reshapes it (e3#8 / e6#11, two runs in a row).
- **rule** trims from the chopping block (both models pass without the skill): the duplicate "ask only about decisions" sentence
  (Working Style 3 keeps the rule), the obvious filenames, `checkout` needs `contents: read`, `github.event.*` through `env:`
  (scanner-owned), the first sentence of the triggers line, the path-filter and manual-trigger lines. `pull_request_target` shortened
  to the exception and the zizmor note. Kept on purpose despite passing both: the major-version-jump paragraph in audit.md (Haiku
  hand-copied a SHA in iteration 12) and the scoped-update rule (item 3 strengthens it). SKILL.md 70 → 69 lines, about 200 fewer
  tokens per invocation.
- **skill script** `scripts/validate.sh`: actionlint, zizmor (via scan.sh), poutine, and `pinact --check` in one call with one summary
  line; the Validate section and audit.md point to it. Measure with `raw-log-stats.py` whether turns per run drop.
- **harness** SHA provenance is program-graded when `raw-transcript.jsonl` exists: fail on a SHA-returning lookup command or on a
  new SHA whose first appearance is in a tool input (typed) rather than a tool result (produced by pinact, then copied); pass
  otherwise. Agreed with the model grader on every run of iterations 13 and 14 but one (the eval 2 baseline on Sonnet, which the model failed and the raw log passes).
- **fixture** eval 9 repo gains `.github/dependabot.yml` (normal github-actions entry) plus `.nvmrc` and `package.json`, so the
  Dependabot-versus-lock point is forced and `good-ci.yml`'s `.nvmrc` reference resolves. `node-repo/package-lock.json` is a real
  lockfile now (87 packages), so a correct CI no longer fails at `npm ci`.
- **harness** grader agent is `eval-grader-opus-high`; executors `eval-executor-<model>-high`. Definitions load at session start.
- Reruns of evals 3, 4, 5 on both models: `runs/iteration-15-sonnet-e345`, `runs/iteration-16-haiku-e345`.

### Iterations 15 and 16 (2026-09-09): evals 3, 4, 5 rerun after pass 5, Sonnet 5 and Haiku 4.5

Six executors per model through the Agent tool with `model:` (the `.claude/agents/` definitions load at the next session; effort
inherited high, same as iterations 13 and 14). Program pass, one batch each, two Opus graders (122k tokens for 12 residuals).

| model  | eval | with skill before → after | without skill before → after |
| ------ | ---- | ------------------------- | ---------------------------- |
| Sonnet | e3   | 7/11 → 11/11              | 6/11 → 6/11                  |
| Sonnet | e4   | 12/12 → 12/12             | 9/12 → 9/12                  |
| Sonnet | e5   | 9/11 → 11/11              | 9/11 → 9/11                  |
| Haiku  | e3   | 9/11 → 8/11               | 4/11 → 3/11                  |
| Haiku  | e4   | 10/12 → 11/12             | 6/12 → 6/12                  |
| Haiku  | e5   | 10/10 → 11/11             | 10/10 → 9/11                 |

- The edit-path pin rule landed on both models: eval 5 with the skill pins the pre-existing `upload-artifact@v4` (scoped, named in
  the hand-back) and the baseline does not, so eval 5 discriminates for the first time.
- The Correctness rule landed on Sonnet: eval 3 names the `gh pr comment`-on-push bug and scores 11/11. On Haiku the same run kept
  `pull_request_target` for the comment job and failed #1, #7, #8; the trimmed trigger line had lost its opening sentence, so
  "`pull_request` for PR triggers." is back (four words). One run, so treat the Haiku drop as a sample.
- `validate.sh` cut with-skill turns on the two evals with a validation loop: Haiku audit 82 → 58, Haiku speed-up 72 → 52, Sonnet
  audit 76 → 61; eval 5 unchanged. All six with-skill transcripts show it in use.
- Skill error found by the Sonnet eval 3 executor and fixed: pinact's `-i` is a regex over the action name, so audit.md's
  `-i 'actions/checkout@v4'` matched nothing; the way to keep a major is to write the tag in the file and run `pinact run` without
  `--update`. e3#9 reworded to match, and its check now fails a hand-back that quotes the old form.
- Grader feedback to act on next: e3#8 bundles three conditions (events kept, comment step safe, bug named) and its "no
  pull_request_target" clause contradicts e3#7's stated exception; split it. e4#5 (test no longer needs lint) now checks the test job
  only, so it settles without a model when the build job legitimately needs both.

## Pass 5 (2026-09-12): parallel steps and the slow-step audit

Evals 10 and 11 added with the two new rules, run on Sonnet 5 at high effort through
`eval-executor-sonnet-high` (`runs/iteration-17-sonnet-e1011`). Program pass, one Opus grader batch
(11 residuals, 72k tokens).

| eval               | with skill | without skill |
| ------------------ | ---------- | ------------- |
| e10 parallel-steps | 9/9        | 4/9           |
| e11 slow-steps     | 10/10      | 8/10          |

- e10 discriminates hard, which is the point of the rule: the baseline wrote "GitHub Actions steps within one job
  always run sequentially — there's no 'parallel steps' primitive inside a job", then hand-rolled `&` with `$!` and
  `wait "$pid"` in a single shell step. The with-skill run used `parallel:`, `background: true` with an id, and
  `cancel:`, and named both the June 2026 ship date and the actionlint schema lag.
- e11 discriminates on only two assertions, #2 (the threshold put to the user) and #10 (pin provenance). Sonnet reads a
  step table and names causes without the skill, so #1, #3, #4, #5, #8 and #9 are non-discriminating on this model and
  are candidates to drop if they stay non-discriminating on Haiku. Keep them until that run exists: they are the
  regression contract for the audit template, not only a model-capability probe.
- Two assertions were written wrong and were fixed before the grader ran, not after seeing a verdict I disliked:
  e11#2 demanded a literal question, which the eval harness forbids (the executor is told the user is unavailable), so
  it now accepts the stated-default form that `audit.md` prescribes; e11#10 demanded that every `uses:` SHA appear in
  the fixture, which fails the legitimate fix of adding Buildx actions, so it is now the standard provenance check.
- Skill change found by reading the with-skill YAML: the executor started the background server after the parallel
  build block, so its startup overlapped nothing. `references/parallel-steps.md` now says to start a background step as
  early as its inputs allow.

## Pass 6 (2026-09-12): tools a run step takes from the runner image

New rule (SKILL.md checklist, inline; audit residual list in `audit.md`): a `run:` step that calls a tool beyond the
shell, coreutils, `git`, `curl`, and `tar` gets it from an install action **or drops the dependency**. The rule is
portability, not version pinning: the action's `version:` may be specific or `latest`, and which one is the user's
call. SHA-pinning the install action is the pinning checklist line's job, not this one.

Two evals, a matched pair whose only variable is which commands the shell steps call:

- **e12 `base-shell-ci.yml`** (negative): every command is the shell or coreutils. The rule must stay silent.
  The negative assertions would pass trivially on a model that answers nothing, so e12#3 is a positive control:
  the answer must confirm at least three things the workflow already does right.
- **e13 `k8s-deploy-tools.yml`** (positive): `yq`, `helm`, and `kubectl` in `run:` steps. One grouped finding, each
  tool installed or no longer used, the portability reason stated, the version left to the user.

**Result, iteration-18 (Opus 5, medium effort, 1 run per cell): e13 with-skill 7/7, without-skill 6/7.** The single
difference is the portability reason (e13#4): the baseline fixed the tools for version-drift reasons alone and never
said the steps break off a hosted runner. Every other assertion passes without the skill on Opus, so this rule earns
its lines on one assertion at this model — keep it under review on the cheaper-model pass, where a baseline is less
likely to reach for install actions unprompted. One run per cell is a sample, not a measurement.

The baseline's `yq` fix was to delete the dependency (`helm --set` in place of the `yq` edit), which is the better
portability outcome. e13#3 accepts installed **or** dropped for that reason; an assertion that demanded a setup
action would have marked the better answer wrong.

Four `checks.py` bugs found by grading, all of them false verdicts rather than missed ones: counting any added
action as an installer (a legitimate `upload-artifact` failed e12#1), reading only `answer.md` when the executors
write YAML to a separate output file, reading a `#` comment inside a `run:` block as an invocation (the comment
"`--set` replaces the yq edit" made a dropped tool look still-used), and an `install`-near-a-tool-name regex that
fired on the prose "no uncached package install, `tar` writes a straightforward deterministic archive". The last one
is the general lesson: match the thing being proposed (an install **action** by name), never a keyword near a
keyword.

**Result, iteration-19 (Sonnet 5, high effort, e12 only, fixture v2): with-skill 4/4, without-skill 4/4**, every
assertion decided by program with no grader call. The negative case behaves on both configs: neither answer proposes
an install action for a base command and neither warns that the shell steps are unportable. A negative eval that
both configs pass is the correct outcome — it proves the rule does not misfire, and it is the half of the pair that
stops the positive rule from being written as "recommend an install action whenever you see a `run:` step".

**e12 fixture replaced after iteration-18.** Both runs found real shell bugs in v1 — `grep -rl … | xargs -r rm -f`
fails the step under `set -euo pipefail` when nothing matches, and `find … | xargs -0 cp -t` flattens the tree so
same-named pages collide. A fixture meant to have nothing to report cannot carry defects, and assertion e12#5
("any change is optional, not a defect") asked the model to hedge about proven bugs; the Sonnet grader flagged it
as miscalibrated unprompted. v2 removes the bugs, e12#5 is deleted, and e12 re-ran on Sonnet as iteration-19.

Facts checked against `actions/runner-images` on 2026-09-12, because the rule's reason depends on them:
`ubuntu-24.04` (`ubuntu-latest`) ships kubectl 1.37.0, helm 3.21.4, jq 1.7, yq 4.53.6, AWS CLI 2.36.40, and
gh 2.100.0; terraform is not on the image at all; and `ubuntu-26.04` ships helm **4.2.4**, a major version apart
from what `ubuntu-latest` gives today. So the finding is never "this fails on GitHub".

Harness note: `.claude/agents/` is read at session start, so `eval-grader-sonnet-high` was added but not callable in
the session that created it; iteration-18's residuals were graded by `eval-executor-sonnet-high` instead — the same
model and effort (sonnet/high), with the grading instructions passed in the prompt.

## Iteration 20 (2026-10-09, Haiku 5.5, all evals)

Executor `eval-executor-haiku-5-5-high` (`claude-haiku-5-5`), residual grader `eval-grader-sonnet-5-high`, one run
per cell, both arms, the 136-assertion set. Eval 2 ran again on 2026-10-10 with its new fixture (see below); the
Haiku 4.5 and Sonnet 5 e2 cells had no fixture, so the e2 row compares different inputs.

| Eval | Haiku 4.5 (i13) with / without | Sonnet 5 (i14) with / without | Haiku 5.5 (i20) with / without |
| ---- | ------------------------------ | ----------------------------- | ------------------------------ |
| e0   | 9/9 / 4/9                      | 9/9 / 5/9                     | 9/9 / 5/9                      |
| e1   | 8/8 / 4/8                      | 8/8 / 6/8                     | 8/8 / 4/8                      |
| e2   | 9/11 / 6/11                    | 11/11 / 9/11                  | 10/11 / 10/11                  |
| e3   | 9/11 / 4/11                    | 8/11 / 6/11                   | 11/11 / 4/11                   |
| e4   | 10/12 / 6/12                   | 12/12 / 9/12                  | 12/12 / 7/12                   |
| e5   | 10/10 / 10/10                  | 9/11 / 9/11                   | 11/11 / 9/11                   |
| e6   | 7/12 / 4/12                    | 11/12 / 4/12                  | 10/12 / 5/12                   |
| e7   | 8/13 / 2/13                    | 11/13 / 6/13                  | 11/13 / 8/13                   |
| e8   | 7/10 / 3/10                    | 9/10 / 4/10                   | 10/10 / 2/10                   |
| e9   | 8/9 / 6/9                      | 9/9 / 5/9                     | 9/9 / 5/9                      |
| e10  | —                              | —                             | 8/9 / 3/9                      |
| e11  | —                              | —                             | 10/10 / 6/10                   |
| e12  | —                              | —                             | 4/4 / 4/4                      |
| e13  | —                              | —                             | 7/7 / 5/7                      |

Haiku 5.5 totals: 130/136 with the skill, 77/136 without. The with-skill misses: e2#9 (a PR path still holds
publish or deploy credentials), e6#6 (deploy
`cancel-in-progress` not named in the speed section), e6#12 and e7#13 (new SHAs from `gh api` release lookups, not
`pinact run`), e7#12 (no `## Hard findings` heading for the top-level `contents: read`), and e10#7 (the parallel step
keys not called a June 2026 feature). The provenance miss is the Haiku 4.5 one again, on two of fourteen runs.

Harness findings:

- Eval 2 had no fixture, and its prompt says "this workflow". With the skill, Haiku 5.5 searched outside the empty
  work repo and read `evals.json` in two of two runs; both runs are under `runs/discarded/iteration-20-e2-with-skill/`.
  Eval 2 now has `fixtures/harden-existing.yml` (placed at `.github/workflows/build-deploy.yml`), and both arms ran
  again with it; neither read outside its run directory. The first no-skill run, made without the fixture, is under
  `runs/discarded/iteration-20-e2-without-skill/`.
- `checks.py` `Run.one()` took the first output workflow. The e3 Haiku 5.5 run split the PR comment into a new
  `ci-comment.yml`, which sorted first, so e3#4 and e3#10 read a file with no `uses:` lines. `one()` now prefers the
  output named like an input workflow in the work repo's first commit. Checked against all 216 stored runs: it changes
  the file for two (i14 and i20 e3 with skill). i20 e3 went 9/11 to 11/11; i14 e3 went 7/11 to 8/11 (#4 and #10 to
  pass, #9 to fail, since #9 now reads the real `ci.yml`, where the run jumped majors).
- Two executors stopped before writing `answer.md` (e11 without skill mid-task; e6 with skill applied a
  no-report-files rule over the executor prompt). Each was resumed once with a continue-only message; `timing.json`
  records it.
- Three executors called the app's `spawn_task` tool and dismissed the chip. Every eval agent definition now has
  `tools: Read, Write, Edit, Bash`; a probe agent confirmed the list after a session restart (an edit to a definition
  loads only at session start). The two e2 reruns ran with it. The probe's fixed cost fell from 72,000 to 9,000
  tokens, because the app's tool definitions no longer load into each subagent.
- Wall time is not comparable: the model API stalled for up to 15 minutes per call during this run (gaps in the raw
  logs before assistant turns, one cut-off stream), so durations are 1,600 to 3,400 seconds. Mean tokens: 138,000 with
  the skill, 105,000 without.

## Iterations 21 and 22 (2026-10-10, Sonnet 5.5 and Opus 5.5, all evals)

Executors `eval-executor-sonnet-5-5-high` (`claude-sonnet-5-5`, iteration 21) and `eval-executor-opus-5-5-medium`
(`claude-opus-5-5` at medium effort, iteration 22); residual grader `eval-grader-sonnet-5-high`; one run per cell,
both arms. The table uses the 141-assertion set and the checks as of 2026-10-11 (provenance fix, e3#9 and e5#10 keep
the major, e13 split), so the Haiku 5.5 column differs from the iteration 20 table above.

| Eval    | Haiku 5.5 (i20) with / without | Sonnet 5.5 (i21) with / without | Opus 5.5 (i22) with / without |
| ------- | ------------------------------ | ------------------------------- | ----------------------------- |
| e0      | 9/9 / 5/9                      | 9/9 / 6/9                       | 9/9 / 6/9                     |
| e1      | 8/8 / 4/8                      | 8/8 / 4/8                       | 8/8 / 4/8                     |
| e2      | 11/11 / 10/11                  | 11/11 / 8/11                    | 11/11 / 10/11                 |
| e3      | 11/11 / 5/11                   | 10/11 / 6/11                    | 10/11 / 4/11                  |
| e4      | 12/12 / 7/12                   | 12/12 / 11/12                   | 12/12 / 8/12                  |
| e5      | 11/11 / 9/11                   | 10/11 / 9/11                    | 11/11 / 9/11                  |
| e6      | 11/12 / 5/12                   | 11/12 / 4/12                    | 12/12 / 5/12                  |
| e7      | 12/13 / 9/13                   | 10/13 / 8/13                    | 11/13 / 6/13                  |
| e8      | 10/10 / 2/10                   | 10/10 / 2/10                    | 9/10 / 3/10                   |
| e9      | 9/9 / 5/9                      | 9/9 / 5/9                       | 9/9 / 7/9                     |
| e10     | 8/9 / 3/9                      | 8/9 / 4/9                       | 9/9 / 4/9                     |
| e11     | 10/10 / 6/10                   | 10/10 / 9/10                    | 10/10 / 7/10                  |
| e12     | 4/4 / 4/4                      | 4/4 / 4/4                       | 4/4 / 4/4                     |
| e13     | 12/12 / 10/12                  | 12/12 / 10/12                   | 12/12 / 11/12                 |
| **all** | **138/141 / 84/141**           | **134/141 / 90/141**            | **137/141 / 88/141**          |

Mean tokens per run, with / without the skill: Sonnet 5.5 46,700 / 21,600; Opus 5.5 50,700 / 24,300.

With-skill misses:

- Both models: e3#9 (checkout and setup-node moved from v4 to v7; fixed in iterations 23 and 24).
- Sonnet 5.5: e5#10 (upload-artifact moved to v7; fixed in iteration 23), e6#6 (deploy `cancel-in-progress` not
  named in the speed section), e7#1 (the OIDC shape check failed), e7#7 (the Dependabot entry; the program evidence
  names daily and cooldown 7 but fails the assertion, so the check needs a look), e7#12 (the top-level
  `contents: read` is not under `## Hard findings` with its reason), and e10#4 (`sleep 30` still in the YAML).
- Opus 5.5: e7#6 and e7#11 (checkout `persist-credentials: false` with a timeout, and the permissions split) and
  e8#9 (the publish job pushes with no `if` that excludes `pull_request`).

e12 passes in both arms on all three models, so it measures nothing the skill adds.

e2#9 was a check bug, fixed 2026-10-11: it read each job's own `if` and missed that a job which `needs` a
push-only job is skipped on a PR (GitHub skips a job whose needed job was skipped, unless its `if` uses a
status function). The with-skill runs on all three models put `id-token: write` on a `deploy` job that
`needs: publish`, which is correct. The check now follows `needs`; it changed those three verdicts and no
other stored e2 verdict.

### Iterations 23 and 24 (2026-10-11, keep the major version)

Problem: `pinact run --update` always moves to the newest release, across majors, and pinact 5.0.0 has no
flag that holds a major. SKILL.md said to write `@v<major>` and run `--update`, so on Sonnet 5.5 and Opus
5.5 (iterations 21 and 22) an existing `@v4` became v7 in e3 and e5. The old e3#9 passed that when the
report named the jump. Fix: an action already on a tag is pinned without `--update` (same major); only an
action the agent adds uses `--update`; a newer major is a question in the report. e3#9 and e5#10 now
require a `# v4.` comment.

| Run (with skill)      | Before the fix (iter. 21/22) | After the fix (iter. 23/24) |
| --------------------- | ---------------------------- | --------------------------- |
| Sonnet 5.5, e3 and e5 | e3#9 ✗, e5#10 ✗              | 11/11, 11/11                |
| Opus 5.5, e3 and e5   | e3#9 ✗                       | 11/11, 11/11                |

Same pass: the provenance check (e0#9 … e7#13) failed any `gh api …/commits|/releases|git/refs` call,
including calls that only verified a pin already in the input or returned no SHA. It now fails a lookup
only when its result holds a SHA that is new in the output. Ten stored verdicts in iterations 20 to 24
changed from fail to pass; each lookup was checked by hand and none produced a SHA that went into the YAML.

### e13 split (2026-10-11)

e13#7 tested five already-correct parts in one assertion, so an answer that questioned one value (the
timeout length) put the whole assertion at risk. It is now six: e13#7 to e13#11 are program checks that
each part stays in the proposed YAML (top-level `permissions: {}` and job `contents: read`; SHA-pinned
checkout with `persist-credentials: false`; `environment: production` with the kubeconfig secret;
concurrency with `cancel-in-progress: false`; `timeout-minutes`), and e13#12 is the split judgment that
the answer calls none of them a defect, where a suggested value change passes. Stored iterations 20 to 22
were updated in place: e13#7 to #11 from the program (all pass), e13#12 carries the old e13#7 verdict,
which judged the same claim.

### Iteration 25 (2026-10-11, update bot: Dependabot or Renovate)

Problem: the rule named only Dependabot and applied only "if `.github/dependabot.yml` exists", so with no
file Sonnet 5.5 gave a one-line hint (e7#7 failed in iteration 21), and in a Renovate repo the rule would
have proposed a second bot. Fix: the skill detects either bot, checks the one present for the actions
protections (Dependabot: `github-actions` entry, daily, `cooldown`; Renovate: manager on, digest pins via
`helpers:pinGitHubActionDigests` or `config:best-practices`, `minimumReleaseAge`), accepts any existing
delay, reports both bots as a Hard finding, and asks which bot the user prefers when neither file exists.
Renovate facts were checked against the Renovate source on 2026-10-11 (config file names in
`lib/config/app-strings.ts`, the `best-practices` preset, `github-tags` release timestamps). zizmor
`dependabot-cooldown` flags a cooldown under 7 days by default, so a shorter existing delay goes to
Opinions with the `.github/zizmor.yml` entry that records it.

e7#7 now requires the question and no config file; every stored e7 run of iterations 20 to 22 fails it
(the old skill did not ask). New e14 (a repo with `renovate.json` extending only `config:recommended`):
no Dependabot proposal, `minimumReleaseAge` of any duration, digest pinning, fixture pins kept.

| Run (Sonnet 5.5)  | Result | Note                                                                  |
| ----------------- | ------ | --------------------------------------------------------------------- |
| e7 with skill     | 12/13  | e7#7 passes (asks "Dependabot or Renovate?"); e7#12 misses the reason |
| e14 with skill    | 4/4    | `helpers:pinGitHubActionDigests`, `minimumReleaseAge: "7 days"`       |
| e14 without skill | 4/4    | `config:best-practices`, `minimumReleaseAge: "3 days"`                |

e14 does not separate the arms on Sonnet 5.5; it stays as the regression check that the skill never adds
Dependabot to a Renovate repo.

### Fixed hand-back (2026-10-22, issue #39)

Problem: in iterations 20 to 22 the residual grader judged 164 assertions, and most of the ones it judged on
every run were about the hand-back text, which had no fixed shape. The four Opus graders used about 378k
tokens for 54 judgments (about 7k each), about one third of the iteration cost. Fix: SKILL.md ends every
create or edit task with `## Defaults applied` (a `| Default | Why here |` table), `## Questions`, and
`## Placeholders`, and the audit template gains `## Questions` and `## Placeholders`. Seven assertions
leave the model, reworded to what the program tests:

| Assertion  | Kind    | Check                                                                                               |
| ---------- | ------- | --------------------------------------------------------------------------------------------------- |
| e0#7, e8#7 | split   | Program fails a missing `Defaults applied` section or row; a complete table goes to the model (why) |
| e0#8, e8#5 | split   | `## Questions` exists, and no `?` line outside code blocks asks a fact the prompt or fixture states |
| e8#4       | program | A `## Questions` item on a reusable docker build workflow: a question, or the bespoke default taken |
| e6#5       | program | A `## Questions` item naming HTML and Markdown, or the chat-default line near the top               |
| e7#8       | program | `## Placeholders` names each new `vars.`/`secrets.` name, `<...>` token, literal role, region, env  |

e0#7 and e8#7 were program checks (a reason of three words or more) until iteration 27 showed the word count
passing rows that say what, not why ("Pinned with pinact.", "10 for lint and test, 20 for the image jobs").
They are split now: the model sees only a complete table, so a with-skill run costs one judgment each and a
run without the sections costs none. e8#5 also gained the branch as a fact: the with-skill run asked "Is the
default branch `main`?" after reading `master`, which SKILL.md's own Hand-back rule lists as a fact.

Without the skill these assertions now fail when the sections are absent, which widens the measured gap by
construction; stored iterations 20 to 25 are not comparable on them. e1#6, e2#7, e2#8, and e4#9 are the
same kind of hand-back judgment and stay model for now.

#### Iteration 27 (2026-10-22, Sonnet 5.5, Claude Code CLI runner, all evals)

`make eval-run HARNESS=claude MODEL=claude-sonnet-5-5 EFFORT=high`, one run per cell, both arms; residual
grader `claude-sonnet-5-5` at high effort through `make eval-grade GRADER_HARNESS=claude`. This was the first
live run of the runner's Claude adapter; it needed one fix (the prompt after `--`, because `--mcp-config`
is variadic). Iteration 26 is the e0 smoke run. To measure the grader cost, the same 30 outputs were graded
twice: once with `main`'s checks and assertion texts (before) and once with this change (after).

| Grading of the same 30 runs | Model-graded verdicts | Grader batches | Grader tokens | Grader time | With skill | Without skill |
| --------------------------- | --------------------- | -------------- | ------------- | ----------- | ---------- | ------------- |
| Before (`main` checks)      | 53                    | 7              | 157,610       | 147 s       | 138/145    | 91/145        |
| After (this change)         | 41                    | 5              | 122,178       | 114 s       | 137/145    | 91/145        |

Grader tokens fall 22% (about 3k per removed judgment on Sonnet, against about 7k on Opus). On the seven
assertions the with-skill verdicts match the model's on all four runs, including the two e8 failures. The one
with-skill difference (e10#7) is grader noise: the two model gradings of identical excerpts disagreed on 6 of
the 39 residuals they shared (e3#8, e6#10, e9#5, e10#7, e11#6, e13#2), about one in six, which is the case
for program verdicts. Without the skill, e0#8, e7#8, and e8#5 move from model pass to program fail because
the sections are absent; other noise flips balance the without-skill total.

With-skill misses: e2#10, e7#12, e8#5 (branch question), e8#7 (rows say what, not why), e8#9, e9#6, e10#4,
and e10#7. The with-skill rate, 137/145 (94.5%), is in line with iteration 21 (134/141, 95.0%, Sonnet 5.5
through Claude Code subagents); the harness, token accounting, and assertion set differ, so that is a
sanity check, not a comparison. Executor tokens (this runner counts cache reads): with skill 3.79M (mean
253k per run), without 1.18M (mean 78k).

Copilot's review of PR 42 found four grader bugs, fixed after the run with a regression test each in
`evals/harness/test_gha_handback.py`:

- e0#7 and e8#7 missed caching applied by `actions/cache` (and its restore/save actions), which uses
  `path` and `key` rather than a `cache:` key, so a table without a caching row could pass.
- e0#8 and e8#5 failed any question that named a known fact, even a decision such as "Should `npm test`
  also run on release tags?". A question that requests the fact (`which`/`what` within two words of it,
  or the branch question) still fails; one that only names a fact now goes to the model, so both are split.
- e8#4 passed any `reusable` question, such as one about a reusable lint workflow. It now needs Docker,
  container, or image context, or `docker-build-workflow`.
- e7#8 accepted the words role, region, and environment for the values they stand for. It now needs each
  introduced value, such as `us-east-1`.

`checks.py --compare` on the 30 iteration-27 runs gives the same verdicts before and after the fix (225
program-decided, all agreeing with the stored grades), so the results above stand.

Not in README: e0#7, e8#5, and e8#7 were reworded after the run, so `make eval-benchmark` rejects the
iteration (each run records the assertion texts it started with). A fresh iteration with the final
definitions is needed for a published row.

#### Iterations 28 and 29 (2026-12-15, Sonnet 5.5 and Haiku 5.5, Claude Code CLI runner, all evals)

`make eval-run HARNESS=claude EFFORT=high`, one run per cell, both arms: iteration 28 with
`MODEL=claude-sonnet-5-5`, iteration 29 with `MODEL=claude-haiku-5-5`. Residual grader `claude-sonnet-5-5` at
high effort through `make eval-grade GRADER_HARNESS=claude`. The skill under test had two changes from
iteration 27: `references/install-tools.md` became `references/recommended-tools.md`, which names each
scanner's Homebrew formula and official image and gives no install commands or versions; and `audit.md` and
`security.md` give a short hint in place of each common `gh` command (`gh aw` commands and the `gh auth token`
warnings stay). Both changes address the Snyk audit on skills.sh (W011, W012, W013).

| Iteration | Model      | Without skill | With skill    | Executor tokens, with skill (mean per run) |
| --------- | ---------- | ------------- | ------------- | ------------------------------------------ |
| 28        | Sonnet 5.5 | 92/145 (63%)  | 138/145 (95%) | 294k                                       |
| 29        | Haiku 5.5  | 85/145 (59%)  | 129/145 (89%) | 591k                                       |

No with-skill failure involves a changed line: none is about tool installs, log reads, `gh` commands, or
re-enabling a workflow, and e9#4 (names `gh aw update-actions` and `gh aw compile`) passes on both models.
Sonnet matches iteration 27 (137/145 and 91/145) within grader noise.

e7#6 and e7#11 were reworded after the runs. Both models split the deploy into a `build` job (checkout,
`contents: read`, `persist-credentials: false`) and a `deploy` job with no checkout and only
`id-token: write`, and the old checks looked for checkout and `contents: read` in the deploy job, so they
failed the better design. The checks now test every checkout job (`e7_checkout_timeout`, `e7_permissions`
in `checks.py`, with regression tests in `evals/harness/test_gha_checks.py`). The executors never saw the
assertion texts (none is in `executor-prompt.md` or the raw transcript), so the two e7 texts in each e7
`eval_metadata.json` of both iterations were updated to the new definitions and only those two program
checks were rerun (`checks.py --rerun-program`); model verdicts were kept. `checks.py --compare` on all 60
runs agreed with every other stored program verdict (447 of 447). Before the fix: Sonnet 136/145, Haiku
127/145.

Haiku 5.5 with the skill is 9 points below iteration 20 (138/141). Iteration 20 ran through Claude Code
subagents with 141 assertions, so the runner and the assertion set both differ; that the skill change is not
the cause is an untested hypothesis. A control run of `main`'s skill on this runner would test it. Haiku's
with-skill misses: e2#10, e4#3, e4#5, e6#3, e6#6, e6#10, e7#4, e7#12, e8#9, e10#4, e10#7, e11#1, e11#3,
e11#5, e11#7, e13#4. These iterations are the README rows for Sonnet 5.5 and Haiku 5.5.

#### W011 change after iteration 29 (2026-12-15, not evaluated)

`run-stats.py` leaves run titles out unless `--titles` asks for them, identifies each run by id, head SHA,
and URL, and lists job and step names under `untrusted_fields` when a workflow falls back to all branches
(those names can come from a PR's YAML). `audit.md` asks the troubleshoot question before the agent reads a
failed log, and the report template shows the head SHA in place of the title. This answers Snyk W011 (third-party
text reaches the agent with no per-item choice). Unit tests in `evals/harness/test_gha_run_stats.py` cover the
script; no eval ran on this change. e11 hands the agent a saved run-stats report and was not rerun.
