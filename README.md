# Bret's DevOps and \*Ops Skills

[![skills.sh](https://skills.sh/b/bretfisher/skills)](https://skills.sh/bretfisher/skills)

A bunch of skills for daily work in DevOps, grouped into plugins under `./plugins/<group>/skills/`.
The [`skills-devops`](skills-devops), [`skills-agent-dev`](skills-agent-dev), and [`skills-utils`](skills-utils) symlinks at the repo root point to those folders.

## Install

Skills come in three plugins, so you can install only the group you want: `bretfisher-devops`, `bretfisher-agent-dev`, and `bretfisher-utils`.

### Any agent, with `npx skills`

[`npx skills`](https://github.com/vercel-labs/skills) works with Claude Code, Codex, Cursor, OpenCode, Amp, and many other agents.
It asks which skills and which agents to install for. `gh skill install bretfisher/skills` also works.

Globally, for all your projects:

```bash
npx skills add bretfisher/skills -g
```

Per project, committed so your team gets the skills too (run it from the project root):

```bash
npx skills add bretfisher/skills
```

To see the skills first, or to install only some of them:

```bash
npx skills add bretfisher/skills --list
```

```bash
npx skills add bretfisher/skills --skill docker-pro --skill github-actions-workflow-pro -g
```

To get new versions later (`check` only reports them):

```bash
npx skills check
```

```bash
npx skills update -g
```

`npx skills list -g` shows the skills grouped by plugin.

### As a plugin, per harness

A plugin install gets the whole group and updates with the marketplace.

**Claude Code:**

```text
/plugin marketplace add bretfisher/skills
/plugin install bretfisher-devops@bretfisher
/plugin install bretfisher-agent-dev@bretfisher
/plugin install bretfisher-utils@bretfisher
```

To get every new commit automatically, open `/plugin`, go to **Marketplaces**, select `bretfisher`, and choose **Enable auto-update**.
If you installed the old `bretfisher-skills` plugin, run the `bretfisher-devops` install line once: updating the marketplace removes the old plugin.

**Claude Desktop and claude.ai:** open **Customize** > **Plugins**, add the marketplace `bretfisher/skills`, then install `bretfisher-devops`, `bretfisher-agent-dev`, and `bretfisher-utils`.

**Codex:**

```bash
codex plugin marketplace add bretfisher/skills
codex plugin add bretfisher-devops@bretfisher
codex plugin add bretfisher-agent-dev@bretfisher
codex plugin add bretfisher-utils@bretfisher
```

To update later, run `codex plugin marketplace upgrade bretfisher`.

**Cursor:** a team admin opens **Dashboard** > **Plugins & MCPs** > **Add Marketplace** > **Import from Repo** and enters `bretfisher/skills`.
For one user, `npx skills add bretfisher/skills -g -a cursor` installs the same skills.

**GitHub Copilot CLI:**

```bash
copilot plugin marketplace add bretfisher/skills
copilot plugin install bretfisher-devops@bretfisher
copilot plugin install bretfisher-agent-dev@bretfisher
copilot plugin install bretfisher-utils@bretfisher
```

To update later, run `copilot plugin marketplace update bretfisher`, then `copilot plugin update --all`.

**VS Code (Copilot agent mode):** set `chat.plugins.enabled` to `true`, add `bretfisher/skills` to `chat.plugins.marketplaces`, then install the plugins from **Chat: Open Customizations**.

**OpenCode, Amp, Gemini CLI, Hermes, Goose, Kiro, Windsurf, and others:** use `npx skills add bretfisher/skills`. It knows the skills folder of each agent.

**Pi:** `pi install git:github.com/BretFisher/skills` loads every skill.

## Skills

| Skill                                                                                       | Plugin                 | Purpose                                                                                                                                                                                                                                                                                                           |
| ------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`docker-pro`](plugins/devops/skills/docker-pro/SKILL.md)                                   | `bretfisher-devops`    | Use it when you create or change a Dockerfile, `.dockerignore`, Bake file, or Compose file. It applies modern Docker and BuildKit features and security best practices from a Docker Captain.                                                                                                                     |
| [`github-actions-workflow-pro`](plugins/devops/skills/github-actions-workflow-pro/SKILL.md) | `bretfisher-devops`    | Use it when you create, edit, audit, or speed up a GitHub Actions workflow. It applies opinionated security and speed defaults.                                                                                                                                                                                   |
| [`gha-audit`](plugins/devops/skills/gha-audit/SKILL.md)                                     | `bretfisher-devops`    | Type `/gha-audit [file]` when you want a workflow audit now. It runs the audit path of [`github-actions-workflow-pro`](plugins/devops/skills/github-actions-workflow-pro/SKILL.md): scanners first, then a report and a proposed diff.                                                                            |
| [`k8s-catch-up`](plugins/devops/skills/k8s-catch-up/SKILL.md)                               | `bretfisher-devops`    | Use it when you write Kubernetes manifests or Helm templates, run `kubectl`, or ask what a recent Kubernetes version can do. It teaches the agent the features that reached beta or GA after its training data ended (now v1.35 to v1.37).                                                                        |
| [`k8s-podspec-pro`](plugins/devops/skills/k8s-podspec-pro/SKILL.md)                         | `bretfisher-devops`    | Use it when you write or review a Kubernetes workload (Deployment, StatefulSet, DaemonSet, Job, CronJob, Pod), or a Helm chart or Kustomize base that renders one. It applies the hardened pod spec recommendations from [BretFisher/podspec](https://github.com/BretFisher/podspec) and checks it with a script. |
| [`super-linting`](plugins/devops/skills/super-linting/SKILL.md)                             | `bretfisher-devops`    | Use it when you add, choose, or standardize linters for local development. It picks the right linter for each file type and adds them to a `make lint` target, so code is linted before each commit.                                                                                                              |
| [`screencapture-mac`](plugins/utils/skills/screencapture-mac/SKILL.md)                      | `bretfisher-utils`     | Use it when the agent must see a native macOS app or a desktop window. It captures the screen, a window, or a region. Web pages go to a browser automation tool.                                                                                                                                                  |
| [`skill-tune-up`](plugins/agent-dev/skills/skill-tune-up/SKILL.md)                          | `bretfisher-agent-dev` | Use it when you want to improve a skill you already have. It reviews the skill and its evals, then reports a short ranked list of small changes: steps to make deterministic, evals to make cheaper, and evals that test no real use.                                                                             |

## Does the skill help?

My goal is to prove that each skill helps and does not hurt.
In general, newer and larger models do better without a skill than older and smaller models.
But as of October 2026, each skill improved the result on every model tested.

To measure this, each eval prompt runs twice on the same model: once with the skill and once without.
The score is the share of checks that passed. The gain is the difference, in percentage points.
[How the evals work](docs/eval-design.md): history, design decisions, file layout, and known gaps.

### [`github-actions-workflow-pro`](plugins/devops/skills/github-actions-workflow-pro/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 4.5   | 47%           | 81%        | +34  |
| Haiku 5.5   | 60%           | 98%        | +38  |
| Sonnet 5    | 59%           | 92%        | +33  |
| Sonnet 5.5  | 64%           | 95%        | +31  |
| Opus 5.5    | 62%           | 97%        | +35  |
| GPT-6.1 Sol | 53%           | 86%        | +33  |

Details: [`evals/github-actions-workflow-pro/coverage.md`](evals/github-actions-workflow-pro/coverage.md).

### [`k8s-catch-up`](plugins/devops/skills/k8s-catch-up/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 4.5   | 21%           | 100%       | +79  |
| Haiku 5.5   | 80%           | 100%       | +20  |
| Sonnet 5    | 74%           | 100%       | +26  |
| Sonnet 5.5  | 89%           | 96%        | +7   |
| Opus 5.5    | 91%           | 96%        | +5   |
| GPT-6.1 Sol | 90%           | 98%        | +8   |

Newer models know more, so the gain is smaller. Without the skill, a newer model still gets the stage of a feature (beta or GA, and in which version) and recent deprecations wrong.

Details: [`evals/k8s-catch-up/coverage.md`](evals/k8s-catch-up/coverage.md).

### [`docker-pro`](plugins/devops/skills/docker-pro/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 5.5   | 68%           | 96%        | +28  |
| Sonnet 5.5  | 56%           | 100%       | +44  |
| Opus 5.5    | 72%           | 100%       | +28  |
| GPT-6.1 Sol | 36%           | 100%       | +64  |

Details: [`evals/docker-pro/coverage.md`](evals/docker-pro/coverage.md).

### [`k8s-podspec-pro`](plugins/devops/skills/k8s-podspec-pro/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 5.5   | 59%           | 98%        | +39  |
| Sonnet 5.5  | 58%           | 98%        | +40  |
| GPT-6.1 Sol | 43%           | 100%       | +57  |

Details: [`evals/k8s-podspec-pro/coverage.md`](evals/k8s-podspec-pro/coverage.md).

### [`super-linting`](plugins/devops/skills/super-linting/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 5.5   | 41%           | 100%       | +59  |
| Sonnet 5.5  | 29%           | 100%       | +71  |
| Opus 5.5    | 35%           | 100%       | +65  |
| GPT-6.1 Sol | 6%            | 94%        | +88  |

Details: [`evals/super-linting/coverage.md`](evals/super-linting/coverage.md).

### [`gha-audit`](plugins/devops/skills/gha-audit/SKILL.md)

| Model       | Without skill | With skill | Gain |
| ----------- | ------------- | ---------- | ---- |
| Haiku 5.5   | 71%           | 100%       | +29  |
| Sonnet 5.5  | 71%           | 100%       | +29  |
| Opus 5.5    | 43%           | 100%       | +57  |
| GPT-6.1 Sol | 71%           | 100%       | +29  |

Details: [`evals/gha-audit/coverage.md`](evals/gha-audit/coverage.md).

[`screencapture-mac`](plugins/utils/skills/screencapture-mac/SKILL.md) and [`skill-tune-up`](plugins/agent-dev/skills/skill-tune-up/SKILL.md) have no evals yet.

## Makefile

`make help` lists everything, including the eval targets for agents. Tools are checked, never installed; a missing one prints its `brew install` formula.

| Target                                       | What it does                                                                                                                                    |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `make lint [CHECK=…]`                        | Pre-commit gate: every linter in Dagger, the same checks CI runs ([docs](docs/lint.md))                                                         |
| `make fmt`                                   | `prettier --write` on Markdown, JSON, and `.github` YAML                                                                                        |
| `make k8s-features [SINCE=… RELEASES=…]`     | Print the Kubernetes features that reached beta or GA in a window                                                                               |
| `make k8s-verify [STRICT=1]`                 | Check every k8s-catch-up feature file against its upstream sources                                                                              |
| `make k8s-check`                             | Exit 1 when a Kubernetes release newer than the skill exists                                                                                    |
| `make podspec-check`                         | Exit 1 when k8s-podspec-pro's copy of `pod.yaml` differs from the podspec repo                                                                  |
| `make super-linter-check`                    | Exit 1 when super-linter's linter table differs from the super-linting skill's snapshot                                                         |
| `make run-stats [RUNS=3] [REPO=…]`           | Rank a repo's workflows and jobs by duration over recent runs                                                                                   |
| `make eval-pull REMOTE_HOST=… REMOTE_REPO=…` | Copy eval runs from another clone over SSH, verify each file, delete the remote copy ([docs](docs/eval-design.md#copy-runs-from-another-clone)) |
| `make eval-secrets`                          | Scan every eval run for secrets, including the nested git repos; read-only                                                                      |
| `make eval-export`                           | Pack a copy of the evals to share: personal identifiers replaced, secret scan clean ([docs](docs/eval-design.md#share-runs))                    |

See [AGENTS.md](./AGENTS.md) for the repo conventions (also symlinked as `CLAUDE.md`). Open work is tracked in
[GitHub Issues](https://github.com/BretFisher/skills/issues), one label per skill.
