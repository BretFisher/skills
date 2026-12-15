# Agent guide for this repo

This repo holds reusable [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills) for DevOps / platform work.
Read this before creating, editing, or evaluating a skill.

## Layout

```text
plugins/<group>/              # one plugin per group: devops (bretfisher-devops), agent-dev (bretfisher-agent-dev), and utils (bretfisher-utils, everything else)
  plugin.json                 #   Agent Plugins 1.0.0 manifest (Codex reads it); .claude-plugin/ and .cursor-plugin/ hold the same metadata
  skills/<skill-name>/        #   SOURCE — committed; a plugin install copies the whole plugin folder
    SKILL.md                  #     the skill itself: description, working style, checklist, validate, done-when
    references/*.md           #     detail read only when a branch needs it (rules + why, procedures)
    scripts/*                 #     deterministic helpers the skill runs (linted, --help, structured output)
    agents/openai.yaml        #     Codex display name and short description (and invocation policy when SKILL.md sets one)
skills-devops, skills-agent-dev, skills-utils # symlinks to each plugin's skills folder, for browsing only
.claude-plugin/marketplace.json  # marketplaces listing every plugin: Claude Code (also read by Copilot and npx skills),
.agents/plugins/marketplace.json #   Codex,
.cursor-plugin/marketplace.json  #   and Cursor; package.json points Pi at plugins/*/skills
evals/README.md               # what the evals folder holds; points to the eval guides in docs/
evals/<skill-name>/           # EVAL DEFINITIONS — committed; outside the skill so installers never ship them
  evals.json                  #   prompts + assertions — the test contract
  fixtures/                   #   input files some evals hand to the agent
  checks.py                   #   program grader: decides every assertion it can, leaves passed: null for the model
  coverage.md                 #   maps every rule line to the assertion that proves it, or names the gap; records each assertion's kind
  runs/iteration-N/           #   RUN ARTIFACTS — gitignored: transcripts, grading.json, timing.json, benchmark.*
evals/_dashboard/             # gitignored: build-dashboard.py and the dashboard.html it builds from every run
.chainguard/                  # Chainguard Checks: ci.yaml runs `make eval-test` on each pull request with no network; develop.yaml is the Workspaces session environment
.dagger/modules/install-tests/ # Dagger checks that install the skills into each harness (`make test-install`); sdk/ and clients/ are generated
docs/                         # human-facing guides: README.md (index and shared eval terms), eval-design.md (history, decisions, layout, gaps), eval-walkthrough.md (how a run works), lessons-learned.md (what improved the skill and evals)
```

## Where skill evals go — important

Eval files live outside the skill directory. Installers (`git clone`, `npx skills add`, a plugin
marketplace) copy the whole `plugins/<group>/` or `plugins/<group>/skills/<skill-name>/` directory, so a user who installs a skill pulls in
every file under it. The Agent Skills spec names no location for evals, and the skill-creator scripts
take the skill path and the workspace path as explicit arguments, so nothing needs them inside the skill.

There are two different things, and they live in two different places:

- **Eval definitions** — the prompts and assertions that _define_ each test.
  These live at `evals/<skill-name>/evals.json` with their input files in `evals/<skill-name>/fixtures/`
  and **are committed**. They are the contract for the skill: a reviewer reads them to know what behavior
  must hold, and they let anyone re-run the evals later to catch regressions. Every `files` entry in
  `evals.json` is a path from the repo root (`evals/<skill-name>/fixtures/<file>`), not from the skill.

- **Eval run artifacts** — the _output_ of executing those evals (transcripts, gradings,
  timings, `benchmark.json`/`benchmark.md`, viewer logs, canary audits of real repos).
  These go in **`evals/<skill-name>/runs/iteration-N/`**, which is **gitignored**.
  They are regenerated on every run and are machine-specific, so they are not source of truth.

When running the skill-creator eval loop, point the workspace at `evals/<skill-name>/runs/`
instead of the tool's default `<skill-name>-workspace/` sibling, and tell it where `evals.json` is:
its own SKILL.md assumes `evals/evals.json` inside the skill. Every skill-creator script
(`generate_review.py`, `aggregate_benchmark`) takes the workspace path as an explicit argument,
so this is just a matter of passing the right path — e.g.:

```bash
python -m scripts.aggregate_benchmark evals/<skill-name>/runs/iteration-N --skill-name <skill-name>
```

`make eval-benchmark SKILL=<skill-name>` and `make eval-view SKILL=<skill-name>` wrap those two
scripts with the right paths (see the Makefile; `ITER` defaults to the highest iteration present).

Sonnet is the first-run model while a rule or an eval is being built: `eval-executor-sonnet-high` and `eval-grader-sonnet-high`. It costs a fraction of Opus per run and returns sooner, and the first runs of a new rule mostly find bugs in the fixture, the assertion, or `checks.py` rather than anything about the model, so paying Opus prices to discover a bad regex is waste. Move to Opus once the eval is stable and the question is how the strongest model behaves; drop to Haiku for the cheaper-model pass.

Executors and graders are spawned through the agent definitions in `.claude/agents/` (`eval-executor-<model>-<effort>`, `eval-grader-<model>-<effort>`), never through the bare Agent tool with a `model` argument: the Agent tool has no effort parameter, a subagent otherwise inherits the session's `effortLevel`, and a results cell without a known effort cannot be compared with the next one. Add a definition for a new model or effort before running it; `coverage.md` names the definition each iteration ran.

For CLI evals, use `make eval-plan`, `make eval-run`, and `make eval-grade` with
explicit model IDs because the repo-owned runner checks model selection and
captures native evidence. Read [OpenCode eval support](docs/eval-opencode.md)
before an OpenCode run or a cross-harness comparison; it lists isolation and
reporting limits. Treat `.agents/skills/skill-creator/` as read-only because it is
installed from an upstream resource. Put compatibility code in `evals/harness/`
and use the repo-owned reporting adapters because upstream updates must not replace
our validation. Ask before editing an installed skill or maintaining a separate fork.

Eval-harness notes, learned the hard way: graders never embed a `timing` object in `grading.json` (it breaks `aggregate_benchmark`; timing belongs in the sibling `timing.json`) and never use `set -x` near a token-bearing command; executors commit the pristine input files as the work repo's first commit before editing, so `git show HEAD:` still holds the original for the grader. Use the eval identity, explicitly unsigned commits, and disabled hooks in every fixture and scanner repo so no eval commit needs personal keys or signing tools. `evals/eval.gitconfig` supplies the fixture defaults; scanner commits need the same command-level safeguards. When a rate limit kills graders mid-run, validate every surviving `grading.json` (expectation count, field names, no `timing`) and relaunch only the missing runs; do not regrade the survivors.

Runs stay in the clone that made them because `runs/` is gitignored, so deleting a clone or worktree deletes its runs. Before you remove a clone or worktree that holds runs, move them into the main clone, or copy them with `make eval-pull` ([eval-design.md](docs/eval-design.md#copy-runs-from-another-clone)), which verifies each file before it deletes the remote copy. Pass hosts and remote paths as make variables and keep them out of committed files, because they describe a maintainer's machines, not the repo.
Share runs only as the tarball from `make eval-export`, never as a copy of `runs/`, because runs can hold tokens, the account email, and home paths; put machine names in the gitignored `evals/.export-redact`, not in a committed file ([Share runs](docs/eval-design.md#share-runs)).

If you want to publish a quality scorecard, copy a single curated `benchmark.md` into
`evals/<skill-name>/` and commit just that — do not commit anything under `runs/`.

After each completed full-suite model run, update that skill's eval table in
`README.md` so readers can see the measured benefit. Publish only after every task,
configuration, and repeat has final grades and report validation passes; use the
share of all assertions passed. A README row holds only the model name, the two
scores, and the gain; keep run notes out of the README so readers see the benefit
at a glance. Record effort or variant, harness, repeat count, iteration, and
comparison limits in the skill's `coverage.md`, which the README links. Keep
smoke runs and partial suites in coverage notes until full-suite validation is complete.

## Publishing a skill

A skill ships in the plugin whose `skills/` folder holds it: `plugins/devops/skills/` for DevOps and platform work, `plugins/agent-dev/skills/` for building and improving agent skills, `plugins/utils/skills/` for anything else.
Every harness loads a plugin's whole `skills/` folder, so the folder decides which skills a plugin ships.
When you add, rename, or remove a skill, also update the README skills table, the skills table in `plugins/<group>/README.md`, the plugin's `skills` list in `.claude-plugin/marketplace.json`, the plugin's group in `skills.sh.json`, and give the skill an `agents/openai.yaml`.
That `skills` list repeats the folder because `npx skills list` groups a skill under its plugin only when the marketplace entry lists the skill's path; Claude Code adds the list to its folder scan and loads each skill once.
`skills.sh.json` groups the repo page on skills.sh by plugin; skills.sh reads it on the next `npx skills` install with telemetry on.
Give every SKILL.md `license: MIT`, and add `compatibility` when the skill needs a specific OS or tool.
Leave `version` out of every manifest so each commit counts as an update.
Keep a plugin's name, description, and keywords the same in its three manifests and three marketplace entries, because each harness reads only its own file.
The logo lives at `assets/logo.png`; copy it to `plugins/<group>/assets/logo.png` whenever it changes, because an installer copies only the plugin folder.
Never rename a plugin without adding the old name to `renames` in `.claude-plugin/marketplace.json`, because installed users reference the plugin by name.
`make lint` runs `scripts/check-plugins.py` (the `plugins` check), which fails when those files disagree, and `claude plugin validate .` when the `claude` CLI is installed.
Harness priority, highest first: `npx skills`, Claude Code and Claude Desktop, Codex, Cursor, GitHub Copilot, OpenCode, Pi, then Amp, Hermes, and the rest.
Before you change the layout, a manifest, or skill frontmatter, check the current docs of each harness in that order for fields and commands we do not use yet, because each harness reads its own file and a missed field fails silently.
The `npx skills` docs ship in its npm package (`docs/creating-skills.md`, `docs/commands.md`); skills.sh documents `skills.sh.json` at <https://skills.sh/docs/customize>.
Each plugin folder has its own README of 40 words or more, because the Anthropic plugin directory blocks a submission without one.
Keep frontmatter that only some harnesses read (`disable-model-invocation`, `paths`) to skills that need it, because claude.ai skill upload accepts only `name`, `description`, `license`, `compatibility`, `metadata`, and `allowed-tools`.
A skill ships every fact it needs and tells the agent to fetch no URL, because skill scanners flag skills that send agents to the web.
Vendored upstream data carries a `Last checked` date, and a `make` target compares it with upstream: `make podspec-check` for k8s-podspec-pro, `make super-linter-check` for super-linting (then run `scripts/check-super-linter.py --update`, update both references, and set their date).
Before pushing a change to the repo layout, plugin entries, or skill names, run `make test-install`; it installs the skills into each harness in containers and upgrades from `origin/main` ([docs/install-tests.md](docs/install-tests.md)).

## Before committing

Run `make lint` (and `make fmt` first if prettier complains).
It runs every linter as a check in the Dagger module `.dagger/modules/lint`, the same checks Dagger Cloud runs on each push and pull request, so it needs Docker and the Dagger CLI.
To add or change a linter, edit that module and follow [docs/lint.md](docs/lint.md), because Dagger cannot generate its type file yet.
Tools are never installed by the Makefile; a missing one prints its `brew install` formula.

## Writing skills

When advice on skill structure conflicts, prefer Matt Pocock's `writing-for-agents` rules, then
Anthropic's skill-creator and docs, then other sources. The rules below are the ones we have settled on.

- **Pushy description, third person.** The description says what the skill does, then lists the
  situations that should activate it, one per branch, ending with "even if they don't say 'X'"; add a
  non-trigger only when another skill competes for the same prompts. Models under-trigger on keywords
  and trigger on tasks, and every extra sentence is read on every turn.
- **Positive rules with a why.** Say what to do, not what to avoid, and end every rule with its reason.
  A prohibition drags the banned behaviour into context, and the reason tells the model when the rule
  applies and when the situation is different.
- **Inline what every branch needs; disclose the rest.** SKILL.md stays under about 100 lines of body;
  a section only some tasks read moves to `references/<topic>.md`, pointed to from the sentence where
  that branch is decided. Every inline line is paid for on every call.
- **Link the skill's own files; backtick everything else.** Files the skill ships are markdown links;
  paths in the user's repo, scripts the skill runs, and rule-id citations are backticks; no `@file`
  imports. A link shows the model what it may open, and an import would inline the file and defeat
  progressive disclosure.
- **A skill names only its own files and other skills.** Never point at a path in this repo
  (`PLAN.md`, `docs/`, `evals/`), and never mention this repo's plans or backlog. An installer copies
  `plugins/<group>/skills/<skill-name>/` (or the whole plugin) and nothing else, so any such path is missing on the user's machine, and our
  roadmap is not their context. A path in the _user's_ repo is fine: that is what the skill acts on.
- **Prefer tools over prompts.** When a deterministic tool already checks a rule, the skill runs the
  tool and cites its rule id instead of restating the rule. A tool call is cheaper and more predictable
  than a paragraph the model applies by reading.
- **Deterministic checks before model judgment.** Every eval assertion a regex, a CLI tool, or a program
  can decide is graded by `evals/<skill-name>/checks.py`, which writes `grading.json` with `passed: null`
  and the needed excerpts on the rest; a model grades only those, from the excerpts. The goal is the
  lowest token and time total per run, and a program's verdict never flips between runs. Write each
  assertion as the literal a program tests, split one that mixes a check with a judgment, and record the
  kind (`program`, `split`, `model`) in `coverage.md`; the walkthrough is
  [docs/eval-walkthrough.md](docs/eval-walkthrough.md).
- **Eval-driven development.** Start on the strongest model: for each failure, write the assertion that
  fails, then the rule, until green; then run on a cheaper model and refactor the rules that fail there.
  Assertions that pass without the skill on every model mark rules to delete; record them in
  `coverage.md`. Eval definitions are the regression contract; the transcript is the design tool.
