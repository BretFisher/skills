# Analysis for the full form

Do these steps in order after the timeline is built. Each step fills one section of the full form in
[template.md](template.md).

## 1. State the problem

Write the observed failure in one sentence with a number and a duration: "The checkout API returned
HTTP 500 for 11% of requests for 42 minutes." Every later step explains this sentence, so a vague one
gives vague causes.

## 2. Sweep six areas for contributing factors

Look at the evidence once per area before you follow any chain, because the first plausible cause
hides the others and most incidents have more than one.

| Area                      | What to look for in the evidence                                                          |
| ------------------------- | ----------------------------------------------------------------------------------------- |
| Change                    | A deploy, feature flag, migration, or dependency update, and the review or test it passed |
| Capacity and platform     | Limits, quotas, autoscaling, node or zone health, network                                 |
| Configuration and secrets | Drift between environments, an expired certificate or secret, data volume or shape        |
| Detection                 | A missing metric, a threshold, alert routing, an alert that people had learned to ignore  |
| Response and recovery     | The runbook, the rollback path, access during the incident, handoff, escalation           |
| Dependencies and traffic  | An upstream or downstream service, a vendor, a traffic change                             |

Give each factor a status from the evidence: `Confirmed`, `Suspected`, or `Ruled out`. An area with no
factor reads "none found in `<sources>`", so the reader knows it was checked.

## 3. Name the trigger

The trigger is the event that started the failure, for example a deploy or a certificate expiry. Keep
it separate from the root causes, which are the gaps that let the trigger cause harm. A trigger is
`Confirmed` when evidence places it before the impact start and shows the mechanism.

## 4. Follow a cause chain from each strong factor

Take the one to three `Confirmed` factors that explain most of the problem statement. Include a
Detection factor when time to detect was long.

For each one, ask why it happened, answer from the evidence, and ask why again. Stop when the answer is
a gap that a team can fix: a missing test, a missing alert, a step that the runbook lacks. Each answer
names its evidence. A step with no evidence ends the chain there as `Suspected`, with an action to get
the evidence, because one guessed step makes everything after it a guess.

A chain can end in a different root cause than another chain. Report each of them.

## 5. Type the detection gap

When a person noticed the incident before an alert did, or the alert came late, name the gap as one
type. The type decides the `Detect` action.

| Type     | Meaning                                          | Action that closes it                    |
| -------- | ------------------------------------------------ | ---------------------------------------- |
| Coverage | No rule watched this signal                      | Add the rule: service, metric, threshold |
| Late     | A rule fired long after impact start             | Change its threshold or window           |
| Noise    | A rule fired and was ignored because it is noisy | Fix or remove the noisy rule             |

## 6. Record what limited the damage

List what worked as designed, such as a fast rollback or a clear runbook. Then list what helped by
chance, such as low traffic at that hour or the right engineer being online. Each chance item is a
candidate for a `Mitigate` action, because the next incident will not have it.
