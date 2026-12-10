# Eval research: fundamentals, findings, and improvements

This document records a review of the eval system in this repo, made on 2026-12-10.
It compares the system with two articles about evals and verification, and it lists the improvements that the review found.
[eval-design.md](eval-design.md) tells why the evals work the way they do. This document tells what other people teach about evals and what to change next.
The [docs index](README.md#terms) defines the words eval, assertion, run, executor, and grader.

## Sources

| Source                                                                                                                            | Author                   | Used for                                         |
| --------------------------------------------------------------------------------------------------------------------------------- | ------------------------ | ------------------------------------------------ |
| [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/index.html)                                                      | Hamel Husain, 2024-03-29 | The three levels of evals, and how to grade      |
| [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) | Addy Osmani, 2026-11-16  | Rules for checks that judge the work of an agent |
| [Claude Code plugin evals](https://code.claude.com/docs/en/plugin-evals)                                                          | Anthropic                | Repeats, pass thresholds for CI                  |
| [NVIDIA SkillEvaluator](https://docs.nvidia.com/skills/skillevaluator)                                                            | NVIDIA                   | Grader validation, pass@k, confidence intervals  |
| [microsoft/waza](https://github.com/microsoft/waza)                                                                               | Microsoft                | CI output formats, result history                |
| [agent-skill-eval](https://github.com/tardigrde/agent-skill-eval)                                                                 | tardigrde                | Repeats and intervals on a with/without design   |

Limits of this research:

- The two articles were read as condensed copies from a fetch tool. Each quote below was then compared with its page.
- The four tools were studied from their docs only. No tool was installed or run.
- The repo was read at commit `a74fddc`. Function names are given in place of line numbers, because line numbers change.

## The eval system in short

One eval is a prompt, its fixture files, and its assertions.
The runner executes each eval two times on the same model: one time with the skill and one time without it.
The score is the share of assertions that passed, and the gain is the difference between the two scores.

| Step | Command               | Model call | What it does                                                                                            |
| ---- | --------------------- | ---------- | ------------------------------------------------------------------------------------------------------- |
| 1    | `make eval-plan`      | no         | Validates the fixture map and prints the plan                                                           |
| 2    | `make eval-run`       | yes        | Makes a temporary git repo for each run, commits the fixtures, and starts the harness CLI for both arms |
| 3    | `make eval-check`     | no         | `checks.py` decides each assertion that a program can decide, and leaves `passed: null` on the rest     |
| 4    | `make eval-grade`     | yes        | A grader model with no tools decides the null assertions from excerpts                                  |
| 5    | `make eval-finalize`  | no         | Fails if a null stays                                                                                   |
| 6    | `make eval-benchmark` | no         | Rejects mixed models, missing evidence, and grades that differ from the assertions saved with the run   |

The two arms get the same prompt, fixtures, model, effort, and tools.
The only difference is one line in the executor prompt that tells the with-skill executor to load the skill (`execute_one` in `evals/harness/runner.py`).

Both arms force the skill in or out.
Thus these evals measure the content of a skill.
They do not measure if the description of the skill makes an agent load it. See [Trigger tests](#trigger-tests).

### The core files of a skill eval system

A skill eval system needs six parts. The other files in `evals/` support these six.

| Part           | In this repo                 | Purpose                                                              |
| -------------- | ---------------------------- | -------------------------------------------------------------------- |
| Definitions    | `evals/<skill>/evals.json`   | Prompts, the list of fixtures, and assertions                        |
| Fixtures       | `evals/<skill>/fixtures/`    | Input files that an eval gives to the executor                       |
| Program grader | `evals/<skill>/checks.py`    | Decides each assertion that a program can decide                     |
| Runner         | `evals/harness/runner.py`    | Paired runs in clean workspaces, with the model and the effort fixed |
| Model grader   | `evals/harness/grading.py`   | Decides the assertions that the program left open                    |
| Aggregator     | `evals/harness/reporting.py` | Validates an iteration and writes the scorecard                      |

Supporting files: `coverage.md` (the map from each rule to its assertion), `evals/harness/evidence.py` (necessary only for assertions about tool calls), `manifest.json` (hashes of all inputs), the `Makefile` targets, and `evals/eval.gitconfig`.

### Why the runner is specific to a harness

The job of the runner is to start an agent with no person present, with or without one skill, and to record what the agent did.
No standard covers a part of that job, so `runner.py` has one function for each harness (`ADAPTERS`), and each function does five things in its own way.

| Job                            | OpenCode adapter                                                        | Claude Code adapter                                                         |
| ------------------------------ | ----------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Start the agent, fix the model | `opencode run --standalone --model provider/model#variant`              | `claude --safe-mode -p --model <full ID> --effort <level>`                  |
| Isolate the context            | A temporary home and a generated `opencode.json` that denies by default | `--safe-mode`, an explicit tool list, and an empty MCP configuration        |
| Supply the skill               | Copies the skill into the temporary home; the agent loads it as a skill | Copies the skill to a folder; the prompt tells the agent to read `SKILL.md` |
| Read the native log            | `opencode_events` in `evidence.py` reads the session export             | `claude_events` in `evidence.py` reads the JSONL stream                     |
| Read token usage               | Token fields of each assistant message                                  | The `usage` object of the last result record                                |

The definitions, the fixtures, `checks.py`, and the shapes of `grading.json` and `benchmark.json` are the same for each harness.
The first eval workflow used Claude Code subagents from `.claude/agents/`, which is why the repo started with one harness.

Three changes would make the runner more neutral:

1. Add an adapter for each CLI. This is gap 6 in [eval-design.md](eval-design.md#gaps-and-plans), and the work is in progress.
2. Put the `if args.harness == "opencode"` branches in `runner.py`, `grading.py`, and `reporting.py` behind one adapter interface.
3. Make the tool log and the token usage optional for an adapter. Today each run must have a complete tool log, but the checkers of some skills, for example `k8s-podspec-pro`, grade only the output files.

## Fundamentals from the two articles

Each item gives the principle, what it means for a skill eval, and how this repo does it.

1. **Write evals for your own task.**
   Hamel Husain writes that unsuccessful LLM products share one root cause: "a failure to create robust evaluation systems".
   Generic benchmarks and generic frameworks are not sufficient.
   For a skill, each eval is a realistic user prompt and a list of assertions about the files that the agent wrote.
   This repo: done. Each skill has its own `evals.json` and its own `checks.py`.
2. **Start with cheap assertions (Level 1).**
   Assertions are like unit tests. Get them from the failures that you see, and run them on each change.
   This repo: done for the assertions. A program decides 58 of the 61 assertions of `k8s-podspec-pro`, and two of them came from a failure in a dry run.
   Gap: nothing runs the evals automatically. See [Evals in CI](#evals-in-ci).
3. **Look at the data (Level 2).**
   Hamel Husain: "You must remove all friction from the process of looking at data."
   Read traces until you learn nothing new.
   For a skill, read what the with-skill agent did, not only the score.
   This repo: done. Each run keeps `transcript.md` and the native log, and `make eval-view` writes a review page. [AGENTS.md](../AGENTS.md) says that the transcript is the design tool.
4. **Use pass or fail, and compare the model grader with a person.**
   Start with binary labels. Then measure how frequently the model grader agrees with a person.
   The agreement number alone is not sufficient when most verdicts are passes.
   This repo: assertions are binary, and a program decides most of them. Two model graders agreed on 99 of 101 verdicts ([eval-walkthrough.md](eval-walkthrough.md#why-deterministic-first)).
   Gap: no person has labelled the verdicts of the model grader. See [A check of the model grader](#a-check-of-the-model-grader).
5. **Compare with a control.**
   The verification article calls this a differential test: run the old system and the new system on the same inputs, and examine each difference.
   For a skill, the pair is `without_skill` and `with_skill`, or `old_skill` and `new_skill`.
   This repo: done. It is the base of the design.
   Gap: Level 3 in the Hamel Husain article is an A/B test with real users. Nothing here measures a skill in real sessions.
6. **The work must not see or change its checks.**
   The verification article: "If a change can modify the check that judges it, the check is broken."
   This repo: mostly done. The assertions stay outside the executor workspace, the folder names do not tell the test intent, and `make eval-benchmark` rejects an iteration when the graded assertion text differs from the text that was saved with the run.
   Limit: it compares saved files with saved files, so a change to `evals.json` or `checks.py` after the grading is not detected.
   Gaps: see [Executor isolation in the Claude Code adapter](#executor-isolation-in-the-claude-code-adapter) and [Evals in CI](#evals-in-ci).
7. **Do not trust one run, and do not publish a score from the set that you tuned on.**
   A test that is not stable teaches the agent to run it again.
   Keep the tuning set apart from a fixed test set, and stop tuning when the next gain only fits the eval.
   This repo: program grading removes the variance of the grader.
   Gaps: see [Repeats and variance](#repeats-and-variance) and [Held-out evals](#held-out-evals).
8. **Change each miss into a rule, then remove rules.**
   The verification article: "Test suites, verification steps and .md files only grow if you let them."
   For a skill, a failure gives an assertion, and the assertion gives a rule.
   An assertion that passes without the skill on each model shows a rule to delete.
   This repo: done. See items 6 and 10 in [lessons-learned.md](lessons-learned.md). This is the best reason to always run the baseline with no skill.
9. **Give the agent a check that it can run on its own work.**
   The verification article recommends a `verify` skill, and it tells you to run cheap checks first.
   For a skill, put a check script in the skill.
   This repo: done. `k8s-podspec-pro` has `hardening-check.py`, and `github-actions-workflow-pro` has `scan.sh`.
   Gap: see [The check script of a skill as an assertion](#the-check-script-of-a-skill-as-an-assertion).

Three smaller points from the articles apply to a CI gate:

- Start a new gate in observe mode. Record what it would block, examine the false positives, and only then enforce it.
- A pass rate of 100% is not the goal. The pass rate that you accept is a product decision.
- Record how each result was made. `manifest.json` does this: it holds the harness, its version, the model, the effort, and the hashes.

### The eval loop to teach

1. Write the task prompt.
2. Write assertions from the failures that you see.
3. Run the pair: with the skill and without it.
4. Grade with a program first, then with a model.
5. Read the transcript.
6. Add a rule for each miss, and remove each rule that the model follows without the skill.
7. Run again.

## Improvements

Each improvement has an issue, or a reason why it has none.
The designs to copy come from a comparison of skill eval tools, made on the same day.
That comparison found no tool that is better for this repo: no tool runs all the harnesses that this repo targets, and no tool has all of the with/without pair, a custom program grader for each skill, and the benchmark rules.
The tools do not agree on grading: agent-skill-eval grades deterministic assertions first and waza recommends deterministic graders, as this repo does, but `claude plugin eval` has no custom program grader and SkillEvaluator scores mainly with model judges.
The with/without design is now the usual design. `claude plugin eval`, SkillEvaluator, waza, and agent-skill-eval all use it.

### Held-out evals

Each skill is written against the same evals that give its published score.
Thus the with-skill score is a development score: it can be higher than the score on a task that the author did not see.
One compared tool has a design to adapt: the waza optimizer tunes a skill on one split of the tasks, then accepts the best candidate only if its score on a held-out split is not lower than the score of the first version.

- Add one or two evals for each skill that are not used while the skill is edited.
- Publish the held-out score apart from the development score.

Issue: [51](https://github.com/BretFisher/skills/issues/51)

### Repeats and variance

Most results have one repeat (gap 7 in [eval-design.md](eval-design.md#gaps-and-plans)), so the difference between two iterations can be chance.
`REPEAT=` exists, but `benchmark.md` reports only the mean and the standard deviation of the pass rate of each run.

- Use three repeats for each arm as the default for a published score. `claude plugin eval` uses this default.
- Report pass@k (a task passed in one or more of k runs) and pass^k (a task passed in all k runs).
- Report a confidence interval on each pass rate and on the gain. agent-skill-eval and SkillEvaluator use Wilson intervals, and agent-skill-eval uses a bootstrap interval on the difference.

Issue: [52](https://github.com/BretFisher/skills/issues/52)

### A check of the model grader

A program decides most assertions, but the model grader still decides some, and no person has compared its verdicts with their own.
The one with-skill failure in the `k8s-podspec-pro` result is an assertion that the model grades.

- Keep a small set of saved runs with a verdict from a person for each model-graded assertion.
- Report the false-pass rate and the false-fail rate of the grader, not only the agreement.
- Split the set into a tuning part and a held-out part, so that a change to the grader prompt is tested on verdicts it was not tuned on. SkillEvaluator does this in its `validate-grader` command.

Issue: [53](https://github.com/BretFisher/skills/issues/53)

### Result history

The results of each iteration are prose in `coverage.md` (gap 10 in [eval-design.md](eval-design.md#gaps-and-plans)).
The Hamel Husain article says to track results over time, with the versions of the tests and the prompts, outside the CI system.

- Write one machine-readable record for each validated iteration: skill, model, harness, effort, repeats, both scores, and the hashes from `manifest.json`.
- Build the README tables and a trend page from those records. waza has `compare` and `serve` commands for this.

Issue: [54](https://github.com/BretFisher/skills/issues/54)

### Evals in CI

Nothing runs the evals when a skill changes.
[Issue 24](https://github.com/BretFisher/skills/issues/24) plans a workflow that runs the evals of a changed skill on the PR, so this review opened no new issue.
The articles and the tools add four points to that plan:

- Read `evals.json` and `checks.py` from the base branch, not from the PR. A PR must not change the check that judges it.
- Start in observe mode: post the result and block nothing, then examine the false positives before the check becomes required.
- Use a pass threshold and exit codes, and write JUnit XML or a PR comment. `claude plugin eval`, waza, and agent-skill-eval have these.
- Run only the skills that the PR changed.

### The check script of a skill as an assertion

`k8s-podspec-pro` ships `hardening-check.py` and tells the agent to run it, but the evals do not run the script on the result.
`evals/k8s-podspec-pro/coverage.md` lists this as a gap: "the run of the script is not checked".
The `github-actions-workflow-pro` evals already run the scanners on each output.

- In `evals/k8s-podspec-pro/checks.py`, run the check script on each output, and add one assertion that the script reports no finding, or only the findings that the eval expects.
- This is a property test: the skill's output must pass the skill's own check for each prompt, not only for the cases that the assertions name.

Issue: [55](https://github.com/BretFisher/skills/issues/55)

### Executor isolation in the Claude Code adapter

The OpenCode adapter denies the `read` and `edit` tools each path in this repo (`opencode_config` in `runner.py`), but it permits the shell, and a shell command can read the same files.
The Claude Code adapter has no deny rule for the repo: the executor works in a temporary folder, but its `Read` and `Bash` tools can open `evals/<skill>/evals.json` if the executor finds the path.
Thus tool rules are not file isolation on the two adapters.
[eval-opencode.md](eval-opencode.md#context-isolation) says that this is context isolation and not a sandbox.

- Run the executor where the repo is not on the file system: a container, or a different machine. A deny rule for the tools of the Claude Code adapter is a smaller step that closes only the direct path.
- Add a test for each adapter that an executor cannot read the definitions, with a file tool and with a shell command.

Issue: [56](https://github.com/BretFisher/skills/issues/56)

### Small fixes

The review found three small differences between the docs, the defaults, and the code.

- `benchmark.md` shows the mean of the pass rates of the runs. The README shows the share of all assertions that passed, as [AGENTS.md](../AGENTS.md) requires. The two numbers differ when evals have different numbers of assertions. From the scores of each eval in `evals/k8s-podspec-pro/coverage.md`, the Haiku 5.5 result of 98% and 59% in the README is about 98.7% and 58.1% as a mean of rates. This was calculated, not run.
- `make eval-run` and `make eval-grade` use `HARNESS=opencode` and `GRADER_HARNESS=opencode` when you do not set them. A person who has only Claude Code must set both.
- [eval-opencode.md](eval-opencode.md) says in three places that the Claude Code adapter has no live validation. [eval-design.md](eval-design.md#history) records live runs from 2026-10-22.

Issue: [57](https://github.com/BretFisher/skills/issues/57)

### More harness adapters

Adapters for more CLIs are gap 6 in [eval-design.md](eval-design.md#gaps-and-plans), and the work is in progress, so this review opened no issue.
A comparison of the skill creators of each harness, made on the same day, found that only the Anthropic skill-creator runs evals.
The Codex CLI has a skill creator that makes and validates the files but has no eval files, no grader, and no benchmark.
The other harnesses that were examined have no skill creator, or have one with no evals.
Thus a runner that works with each harness does work that the vendors do not supply.

### Trigger tests

The evals force the skill in or out, so they do not test the description.
Trigger tests use the upstream skill-creator, which calls `claude -p` and works only with Claude Code (gap 11 in [eval-design.md](eval-design.md#gaps-and-plans)).
[Issue 18](https://github.com/BretFisher/skills/issues/18) plans trigger tests with negative cases for one skill, so this review opened no new issue.
