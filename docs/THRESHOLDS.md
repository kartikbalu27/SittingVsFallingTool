# Go / no-go limits (agreed)

*Week 4, sit-vs-fall event tool. Proposed 2026-11-17, agreed 2026-11-19, before any held-out clip was evaluated. Fixed from here on.*

**Status:** AGREED with the supervisor on 2026-11-19, with the limit 6 change below. The checks are computed in code (`src/fall_events/gonogo.py`).

## The question these limits answer
Does the tool reduce false alerts on deliberate sitting, compared with single-frame Jev and a single-frame pose rule, **without** increasing missed falls or causing unacceptable alert delay, on clips it was never tuned on?

Terms such as "missed", "false alert", "delay" and "partly hidden" are defined in `EVENT_DEFINITIONS.md`. All checks are computed in code from the held-out results.

## Limits
| # | Limit | Value | Why |
|---|---|---|---|
| 1 | Missed falls in plain view (held-out) | **0** | A fall in plain view is the easy case, so missing one is not acceptable. |
| 2 | Missed partly hidden falls (held-out) | **at most 1** | This is the hard case the tool is meant to improve. With only 2–3 held-out hidden falls, a zero limit would turn on a single clip. |
| 3 | Missed falls compared with single-frame Jev (held-out) | **no more than Jev**, with Jev scored at P(yes) ≥ 0.5 | The tool must not trade misses for fewer false alerts. |
| 4 | Alert delay for each detected fall | **at most 4.0 s after `ground`**. A later alert counts as a miss | The tool has to wait about 2 s to tell "sat and stayed" from "fell and stayed". For a worker on the floor, the risk is lying there for minutes, not seconds. |
| 5 | Median alert delay | **at most 3.0 s after `ground`** | Most alerts should come close to the minimum wait. |
| 6 | False alerts on deliberate sits (held-out) | **strictly fewer than** the pose rule **and** single-frame Jev. Tested twice: once with Jev at P(yes) ≥ 0.5 and once at ≥ 0.7, giving a verdict for each | This is the improvement being tested. The team hasn't set a Jev threshold, so both are reported. |

## Decision
- **Go:** limits 1–6 are all met. Even then, the tool is **not validated**. A "go" means only that it is worth testing further, on the team's real YOLO output and real footage.
- **No-go:** any limit is not met. The failure is documented, and the report recommends **against** using the tool for alerts.
- **Inconclusive** (decided per Jev cut-off):
  - Limits 1–5 are met, and the tool raises no sit false alerts, but at least one comparison method also raised **zero**. You can't do strictly better than zero, so the improvement can't be shown against that method.
  - It is reported as inconclusive, and the report recommends against using the tool for alerts.
  - If the tool itself raises a sit false alert that a zero-alert method didn't, that is a **no-go**.
- **Either way,** the tool is not deployed into any live safety workflow as part of this study.

## Small-sample warning (stated up front)
- There are about 6 held-out falls and about 8 held-out non-fall events. One event moves a rate by 12–17 points.
- Even with zero misses in 6 falls, the true miss rate could plausibly be as high as about 50% (rule of three: 3/6).
- These limits decide whether the tool is worth pursuing. They can't establish that it is safe.

## Agreement (filled in before the held-out run)
| | |
|---|---|
| Agreed by | Supervisor (relayed by the intern) |
| Date | 2026-11-19 |
| Changes from the proposal | **Limit 6** is tested against Jev at both 0.5 and 0.7, with a verdict for each, because the team has no established Jev threshold (supervisor). **Inconclusive** is applied to each comparison method separately: "can't show" against a method with zero sit false alerts, instead of only when neither method has any. This was clarified by the tool's author before the freeze, from dev results only (Jev at 0.7 had 0 dev sit false alerts), and flagged to the intern for the supervisor to confirm. |
| Frozen config sha256 (`configs/default.yaml`) | `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386` (also in `configs/FROZEN.sha256`) |
| Frozen tool version / git tag | `fall-events 0.1.0`, git tag `heldout-freeze` (2026-11-19) |
