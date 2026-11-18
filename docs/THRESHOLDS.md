# Go / no-go limits (proposed, not yet agreed)

*Week 4, sit-vs-fall event tool. Proposed 2026-11-17. These must be agreed before the held-out clips are evaluated, and are then fixed.*

**Status:** PROPOSED. Waiting for agreement.

## The question these limits answer
Does the tool reduce false alerts on deliberate sitting, compared with single-frame Jev and a single-frame pose rule, **without** increasing missed falls or causing unacceptable alert delay, on clips it was never tuned on?

Terms such as "missed", "false alert", "delay" and "partly hidden" are defined in `EVENT_DEFINITIONS.md`. All checks are computed in code from the held-out results.

## Proposed limits
| # | Limit | Proposed value | Why |
|---|---|---|---|
| 1 | Missed falls in plain view (held-out) | **0** | A fall in plain view is the easy case, so missing one is not acceptable. |
| 2 | Missed partly hidden falls (held-out) | **at most 1** | This is the hard case the tool is meant to improve. With only 2–3 held-out hidden falls, a zero limit would turn on a single clip. |
| 3 | Missed falls compared with single-frame Jev (held-out) | **no more than Jev**, with Jev scored at P(yes) ≥ 0.5 | The tool must not trade misses for fewer false alerts. |
| 4 | Alert delay for each detected fall | **at most 4.0 s after `ground`**. A later alert counts as a miss | The tool has to wait about 2 s to tell "sat and stayed" from "fell and stayed". For a worker on the floor, the risk is lying there for minutes, not seconds. |
| 5 | Median alert delay | **at most 3.0 s after `ground`** | Most alerts should come close to the minimum wait. |
| 6 | False alerts on deliberate sits (held-out) | **strictly fewer than both** single-frame Jev and the pose rule | This is the improvement being tested. |

## Decision
- **Go:** limits 1–6 are all met. Even then, the tool is **not validated**. A "go" means only that it is worth testing further, on the team's real YOLO output and real footage.
- **No-go:** any limit is not met. The failure is documented, and the report recommends **against** using the tool for alerts.
- **Inconclusive:** neither comparison method raises a false alert on any held-out sit, so limit 6 can't be shown. This is reported as inconclusive, and the report recommends against using the tool for alerts.
- **Either way,** the tool is not deployed into any live safety workflow as part of this study.

## Small-sample warning (stated up front)
- There are about 6 held-out falls and about 8 held-out non-fall events. One event moves a rate by 12–17 points.
- Even with zero misses in 6 falls, the true miss rate could plausibly be as high as about 50% (rule of three: 3/6).
- These limits decide whether the tool is worth pursuing. They can't establish that it is safe.

## Agreement (filled in before the held-out run)
| | |
|---|---|
| Agreed by | |
| Date | |
| Changes from the proposal | |
| Frozen config sha256 (`configs/default.yaml`) | *(filled in at Step 7)* |
| Frozen tool version / git tag | `heldout-freeze` *(Step 7)* |
