# Event-level results: dev clips

Config sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386`. Tool only (comparisons are added in Step 6). These are the clips the rule was tuned on, so they are not a test.

| | Temporal tool |
|---|---|
| Falls detected / scored falls | 7 / 7 |
| Missed falls | 0 |
| Censored falls (not scored) | 3 |
| False alerts / non-fall events | 0 / 11 |
| ... of which on deliberate sits | 0 / 4 |
| Unmatched false alerts | 0 |
| False alerts per video-hour | 0.0 (from 2.66 min of video) |
| Delay after ground: median / max (s) | 1.3 / 1.58 |
| Delay after onset: median (s) | 2.38 |
| Event logic speed | 0.02 ms per frame |

## Per clip

| clip | falls | non-falls | unmatched alerts | tool events |
|---|---|---|---|---|
| w2_fall | hit 1.29 s | - | - | fall ALERT 4.79 s |
| t1_bend_slip |  + 1 censored | crouch: ok, bend: ok | - | recovered; recovered; fall ALERT 9.33 s |
| t2_sit | - | sit: ok | - | - |
| t3_slow_hidden | hit 1.58 s | - | - | fall ALERT 6.83 s |
| h1_dark_overhead |  + 1 censored | crouch: ok | - | recovered; fall ALERT 8.83 s |
| d1_crate_sit | - | sit: ok | - | - |
| d2_lie_down | - | lie_down: ok | - | - |
| d3_kneel_shoe | - | kneel: ok | - | sit_or_crouch |
| d4_fall_forward | hit 0.79 s | - | - | fall ALERT 4.04 s |
| d5_fall_behind_boxes | hit 1.38 s | - | - | fall ALERT 4.38 s |
| cf_s1_fall_forward | hit 0.85 s (short tail) | - | - | fall ALERT 7.85 s |
| cf_s1_fall_backward | hit 1.50 s (short tail) | - | - | fall ALERT 5.00 s |
| cf_s1_sitting | - | sit: ok | - | - |
| cf_s1_kneeling | - | kneel: ok | - | recovered; sit_or_crouch |
| cf_s2_fall_forward | hit 1.30 s (short tail) | - | - | fall ALERT 2.80 s |
| cf_s2_fall_backward |  + 1 censored | - | - | sit_or_crouch |
| cf_s2_sitting | - | sit: ok | - | sit_or_crouch |
| cf_s2_kneeling | - | kneel: ok | - | sit_or_crouch |
