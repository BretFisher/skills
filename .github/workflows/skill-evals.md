---
name: Skill evals
description: Run the evals of each skill that a pull request changes, and write the result to the job summary.
on:
  pull_request:
    paths:
      - "plugins/*/skills/**"
permissions:
  contents: read
engine:
  id: claude
  model: claude-haiku-5-5
checkout:
  fetch-depth: 0
  fetch: ["main"]
network:
  allowed: [defaults]
tools:
  github: false
  bash: ["python3 scripts/ci-evals.py:*", "cat skill-evals.md"]
  timeout: 2400
# The run reports on the pull request only: no failure issue and no no-op tracker issue.
# The agent has no safe output to scan, so threat detection is off.
safe-outputs:
  create-issue: false
  report-missing-tool: false
  report-missing-data: false
  report-incomplete: false
  report-failure-as-issue: false
  noop:
    report-as-issue: false
  threat-detection: false
timeout-minutes: 45
# The API proxy counts the model calls of every eval run, not only the calls of the workflow agent.
max-turns: 2000
max-turn-cache-misses: 50
# The daily guardrail stops the agent when an earlier run left no usage record, for example a run that
# failed before the agent started. `max-ai-credits` still limits each run (default 1000).
max-daily-ai-credits: -1
post-steps:
  - name: Write the eval result to the job summary
    if: always()
    run: cat skill-evals.md >> "$GITHUB_STEP_SUMMARY" || echo "The evals wrote no result." >> "$GITHUB_STEP_SUMMARY"
---

# Skill evals

Run the skill evals for this pull request.

1. Run this command one time, with a timeout of 40 minutes: `python3 scripts/ci-evals.py --base origin/main`.
   It can run for 30 minutes and print nothing. Wait for it to finish, and do not start it a second time.
2. Run `cat skill-evals.md`.
3. Reply with at most five lines: for each skill, say if the change in this pull request helped, hurt, or stayed inside the noise of one run, and name the assertions that changed.

Change no file. If the command fails, reply with the last lines of its output and stop.
