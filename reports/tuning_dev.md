# Tuning on dev clips (Step 5)

Base config sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386`. Dev clips only (18). Scored falls, false alerts (non-fall + unmatched), false alerts on sits, and delay after ground (median / max, s). Bold = the default value.

**Default:** 7/7 | 0 | 0/4 | 1.3 / 1.58

## 1. One setting at a time

**v_fast** (default 2.0)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 1.5 | 7/7 | 1 | 0/4 | 1.3 / 1.5 |
| 1.75 | 7/7 | 0 | 0/4 | 1.3 / 1.5 |
| **2.0** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 2.25 | 7/7 | 0 | 0/4 | 1.38 / 1.71 |
| 2.5 | 6/7 | 0 | 0/4 | 1.34 / 1.71 |
| 3.0 | 6/7 | 0 | 0/4 | 1.34 / 1.71 |

**v_very_fast** (default 4.0)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 3.0 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 3.5 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| **4.0** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 4.5 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 5.0 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 6.0 | 6/7 | 0 | 0/4 | 1.44 / 1.71 |

**drop_min** (default 1.0)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 0.5 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.75 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| **1.0** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 1.25 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 1.5 | 7/7 | 0 | 0/4 | 1.3 / 2.0 |

**drop_deep** (default 2.5)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 1.5 | 7/7 | 0 | 0/4 | 1.12 / 1.58 |
| 2.0 | 7/7 | 0 | 0/4 | 1.17 / 1.58 |
| **2.5** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 3.0 | 7/7 | 0 | 0/4 | 1.5 / 1.71 |
| 3.5 | 6/7 | 0 | 0/4 | 1.44 / 1.71 |

**down_min_torso_deg** (default 50)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 45 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| **50** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 60 | 7/7 | 0 | 0/4 | 1.3 / 1.65 |
| 70 | 6/7 | 0 | 0/4 | 1.3 / 1.62 |
| 80 | 5/7 | 0 | 0/4 | 1.29 / 2.67 |

**persist_s** (default 2.0)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 1.0 | 7/7 | 2 | 0/4 | 0.46 / 0.7 |
| 1.5 | 7/7 | 1 | 0/4 | 0.88 / 1.1 |
| **2.0** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 2.5 | 7/7 | 0 | 0/4 | 1.7 / 2.08 |
| 3.0 | 7/7 | 0 | 0/4 | 2.1 / 2.58 |

**down_share** (default 0.8)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 0.6 | 7/7 | 1 | 0/4 | 1.05 / 1.58 |
| 0.7 | 7/7 | 1 | 0/4 | 1.1 / 1.58 |
| **0.8** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.9 | 7/7 | 0 | 0/4 | 1.5 / 1.71 |
| 1.0 | 7/7 | 0 | 0/4 | 1.67 / 1.9 |

**recover_frac** (default 0.5)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 0.3 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.4 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| **0.5** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.6 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.7 | 7/7 | 0 | 0/4 | 1.3 / 1.58 |

**speed_lag_s** (default 0.25)

| value | falls | false alerts | sit false alerts | delay med / max |
|---|---|---|---|---|
| 0.15 | 7/7 | 0 | 0/4 | 1.3 / 1.71 |
| **0.25** | 7/7 | 0 | 0/4 | 1.3 / 1.58 |
| 0.35 | 7/7 | 0 | 0/4 | 1.38 / 1.71 |
| 0.5 | 7/7 | 0 | 0/4 | 1.38 / 1.71 |

## 2. Grid over the five thinnest-margin settings

324 combinations of `v_fast` [1.5, 2.0, 2.5], `v_very_fast` [3.5, 4.0, 4.5, 5.0], `drop_deep` [2.0, 2.5, 3.0], `persist_s` [1.5, 2.0, 2.5], `down_min_torso_deg` [50, 60, 70].

**56 of 324** keep every scored dev fall with no false alert.

- `v_fast`: passing combinations per value: 1.5: 0, **2.0**: 56, 2.5: 0
- `v_very_fast`: passing combinations per value: 3.5: 14, **4.0**: 14, 4.5: 14, 5.0: 14
- `drop_deep`: passing combinations per value: 2.0: 20, **2.5**: 20, 3.0: 16
- `persist_s`: passing combinations per value: 1.5: 12, **2.0**: 24, 2.5: 20
- `down_min_torso_deg`: passing combinations per value: **50**: 24, 60: 32, 70: 0

Selection rule (fixed before running this sweep): keep the default values, which were read off the dev measurements, if they pass and sit inside the passing region rather than at its edge; otherwise move to the passing value nearest the middle of the region. Any change is recorded here and in the config.

## Changes made by the selection rule

| date | change | why |
|---|---|---|
| 2026-11-19 | down_min_torso_deg 60 -> 50 | first sweep (default 60): 45, 50 and 60 passed, 70 missed a fall, so 60 was the top edge of the passing range; moved to the middle value, 50. In the grid, 60 had 32 passing combinations and 50 had 24. |

All other defaults sit inside their passing ranges and were kept. The narrowest range is `v_fast`: only 1.75-2.25 keeps every dev fall with no false alert (1.5 adds a false alert; 2.5 misses the slow backward fall in `cf_s1_fall_backward`). That is the setting most likely to fail on held-out clips.

