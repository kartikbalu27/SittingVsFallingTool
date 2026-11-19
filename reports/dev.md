# Event-level results: dev clips

Config sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386`. Scoring rules: `docs/EVENT_DEFINITIONS.md`. **These are the clips the rule was tuned on, so they are not a test.**

Compared on the 18 clips that have results for every method (2.66 min of video; 3 censored falls not scored).

| | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|
| Falls detected / scored falls | 7 / 7 | 7 / 7 | 7 / 7 | 5 / 7 |
| Missed falls | 0 | 0 | 0 | 2 |
| False alerts / non-fall events | 0 / 11 | 5 / 11 | 1 / 11 | 5 / 11 |
| ... on deliberate sits | 0 / 4 | 1 / 4 | 0 / 4 | 1 / 4 |
| Unmatched false alerts | 0 | 0 | 0 | 0 |
| False alerts per video-hour | 0.0 | 112.7 | 22.5 | 112.7 |
| Delay after ground, median / max (s) | 1.3 / 1.58 | -0.5 / -0.25 | -0.5 / 1.25 | -1.0 / 0.0 |
| Delay after onset, median (s) | 2.38 | 0.5 | 0.75 | 0.21 |

Temporal tool event logic: 0.020 ms per frame on this machine (pose extraction speed is in each `poses.jsonl.meta.json`).

## The two Week 3 failure cases (reported separately; not used to claim a win)

| clip | event | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|---|
| t2_sit | sit | no alert | FALSE ALERT | no alert | FALSE ALERT |
| t3_slow_hidden | fall | hit 1.58 s | hit -0.25 s | hit 1.25 s | hit -1.79 s |

## Per clip

Falls: `hit <delay after ground>` or `MISS`; non-falls: `FA` = false alert. `+u` = unmatched false alerts.

| clip | events | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|---|
| w2_fall | fall | hit 1.29 | hit -0.50 | hit -0.50 | hit -0.33 |
| t1_bend_slip | fall (censored), crouch, bend | ok, ok | ok, ok | ok, ok | FA, ok |
| t2_sit | sit | ok | FA | ok | FA |
| t3_slow_hidden | fall | hit 1.58 | hit -0.25 | hit 1.25 | hit -1.79 |
| h1_dark_overhead | fall (censored), crouch | ok | ok | ok | FA |
| d1_crate_sit | sit | ok | ok | ok | ok |
| d2_lie_down | lie_down | ok | FA | FA | FA |
| d3_kneel_shoe | kneel | ok | FA | ok | ok |
| d4_fall_forward | fall | hit 0.79 | hit -0.75 | hit -0.75 | hit -1.04 |
| d5_fall_behind_boxes | fall | hit 1.38 | hit -0.50 | hit 0.00 | hit -1.00 |
| cf_s1_fall_forward | fall (short tail) | hit 0.85 | hit -0.50 | hit -0.50 | MISS |
| cf_s1_fall_backward | fall (short tail) | hit 1.50 | hit -0.50 | hit -0.50 | hit 0.00 |
| cf_s1_sitting | sit | ok | ok | ok | ok |
| cf_s1_kneeling | kneel | ok | FA | ok | FA |
| cf_s2_fall_forward | fall (short tail) | hit 1.30 | hit -0.50 | hit -0.50 | MISS |
| cf_s2_fall_backward | fall (censored) | - | - | - | - |
| cf_s2_sitting | sit | ok | ok | ok | ok |
| cf_s2_kneeling | kneel | ok | FA | ok | ok |
