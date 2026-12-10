# Bret Fisher Agent Dev Skills

Skills for building and improving your own agent skills, from Bret Fisher. The skill-tune-up skill reviews one skill you already have, with its evals, and reports a short ranked list of small changes: steps to make deterministic, evals to make cheaper, and evals that test no real use.

This folder is the `bretfisher-agent-dev` plugin from the [bretfisher/skills](https://github.com/BretFisher/skills) marketplace.
The repository also has the `bretfisher-devops` and `bretfisher-utils` plugins.

## Skills

| Skill                                            | What it does                               |
| ------------------------------------------------ | ------------------------------------------ |
| [`skill-tune-up`](skills/skill-tune-up/SKILL.md) | Find small fixes for a skill and its evals |

## Install

In Claude Code:

```text
/plugin marketplace add bretfisher/skills
/plugin install bretfisher-agent-dev@bretfisher
```

In any agent, with [`npx skills`](https://github.com/vercel-labs/skills):

```bash
npx skills add bretfisher/skills -g
```

The [repository README](https://github.com/BretFisher/skills#install) has the install steps for Claude Desktop, Codex, Cursor, GitHub Copilot, Pi, and other agents.

## License

MIT. See [LICENSE](https://github.com/BretFisher/skills/blob/main/LICENSE).
