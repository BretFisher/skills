# Review templates

Copy one form. Keep every heading, in this order, so reviews stay comparable across incidents. A
section with no evidence reads `Unknown` plus the source that would fill it. A team template in the
repo replaces these forms.

## Short form

For an incident with no customer impact, or one of the team's two lowest severity levels.

```markdown
# <Short incident title>: post-incident review

**Status:** Draft for review by <incident owner role> · **Severity:** <team level, or Unknown> ·
**Incident date:** YYYY-MM-DD · **Form:** short

## Summary

Two or three sentences for a reader who was not there: what users saw, for how long, and what fixed it.

## Impact

Who was affected and how, with each number, its window, and its source. Mark estimates as estimates.

## Timeline (UTC)

| Time (UTC) | Event | Source |
| ---------- | ----- | ------ |

- Time to detect: <duration> (<impact start> to <first detection>)
- Time to mitigate: <duration> (<impact start> to <mitigation>)
- Time to recover: <duration> (<impact start> to <verified recovery>)

## Cause

Root cause: <cause> (Confirmed), or "Root cause: not yet confirmed" with each hypothesis and the
evidence for and against it.

## Actions

| #   | Action | Type | Owner | Tracking | Verify by |
| --- | ------ | ---- | ----- | -------- | --------- |

## Open questions

Each `Unknown` above, numbered, with the person or source that can answer it.
```

## Full form

For every other incident, and for any incident with data loss or a security question. It has the
short form's sections plus the ones marked `(full)`.

```markdown
# <Short incident title>: post-incident review

**Status:** Draft for review by <incident owner role> · **Severity:** <team level, or Unknown> ·
**Incident date:** YYYY-MM-DD · **Form:** full

## Summary

## Impact

## Detection (full)

What noticed the incident first (which alert, or a person) and how long after impact start. When a
person noticed before an alert did, name the detection gap type: coverage, late, or noise.

## Timeline (UTC)

## Trigger (full)

The event that started the failure, with its status and its source.

## Contributing factors (full)

| Area | Factor | Status | Evidence |
| ---- | ------ | ------ | -------- |

## Cause chains (full)

One chain per confirmed factor you followed. Each answer has its evidence.

## Cause

The root cause at the end of each chain, with its status, or "Root cause: not yet confirmed" with
each hypothesis and the evidence for and against it.

## Resolution (full)

The action that mitigated the incident, the role that ran it, the time, and how recovery was verified
on the same signal that showed the impact.

## What limited the damage (full)

What worked as designed, and what helped by chance and cannot be relied on next time.

## Actions

## Open questions

## Sources (full)

Each source you read, and each source you could not reach.
```
