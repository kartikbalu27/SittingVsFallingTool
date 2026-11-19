# Event-level results: heldout clips

Config sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386`. Scoring rules: `docs/EVENT_DEFINITIONS.md`. 

Compared on the 16 clips that have results for every method (2.65 min of video; 0 censored falls not scored).

| | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|
| Falls detected / scored falls | 4 / 7 | 7 / 7 | 7 / 7 | 7 / 7 |
| Missed falls | 3 | 0 | 0 | 0 |
| False alerts / non-fall events | 2 / 8 | 4 / 8 | 1 / 8 | 5 / 8 |
| ... on deliberate sits | 1 / 4 | 1 / 4 | 0 / 4 | 3 / 4 |
| Unmatched false alerts | 0 | 0 | 0 | 2 |
| False alerts per video-hour | 45.3 | 90.6 | 22.7 | 158.6 |
| Delay after ground, median / max (s) | 1.31 / 2.2 | -0.5 / -0.25 | -0.25 / 0.0 | -0.35 / 0.5 |
| Delay after onset, median (s) | 2.5 | 0.75 | 0.75 | 0.96 |

## Go / no-go (docs/THRESHOLDS.md)

| # | Limit | Result | |
|---|---|---|---|
| 1 | Missed falls in plain view = 0 | 2 | **NOT met** |
| 2 | Missed partly hidden falls <= 1 | 1 | met |
| 3 | Missed falls <= Jev at 0.5 | 3 vs 0 | **NOT met** |
| 4 | Each detected fall alerted within d_max of ground (late = miss) | max 2.2 s | met |
| 5 | Median delay <= 3.0 s | 1.31 | met |

| Jev cut-off | Limit 6 vs pose rule | Limit 6 vs Jev | **Verdict** |
|---|---|---|---|
| 0.5 | tool 1 vs 3 (of 4 sits): met | tool 1 vs 1 (of 4 sits): **NOT met** | **NO-GO** |
| 0.7 | tool 1 vs 3 (of 4 sits): met | tool 1 vs 0 (of 4 sits): **NOT met** | **NO-GO** |

## Results by condition

Counts are hits / falls, or false alerts / non-fall events.

| | condition | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|---|
| falls detected | lighting: bright | 1/1 | 1/1 | 1/1 | 1/1 |
| falls detected | lighting: cool_white | 1/2 | 2/2 | 2/2 | 2/2 |
| falls detected | lighting: unknown | 2/4 | 4/4 | 4/4 | 4/4 |
| falls detected | occlusion: none | 4/6 | 6/6 | 6/6 | 6/6 |
| falls detected | occlusion: partial | 0/1 | 1/1 | 1/1 | 1/1 |
| falls detected | source: caucafall | 2/4 | 4/4 | 4/4 | 4/4 |
| falls detected | source: flow | 2/3 | 3/3 | 3/3 | 3/3 |
| falls detected | tail: full | 3/6 | 6/6 | 6/6 | 6/6 |
| falls detected | tail: short | 1/1 | 1/1 | 1/1 | 1/1 |
| falls detected | view: aisle_end | 1/2 | 2/2 | 2/2 | 2/2 |
| falls detected | view: side_wall | 1/1 | 1/1 | 1/1 | 1/1 |
| falls detected | view: upper_corner | 2/4 | 4/4 | 4/4 | 4/4 |
| non-falls with a false alert | source: caucafall | 1/4 | 2/4 | 0/4 | 3/4 |
| non-falls with a false alert | source: flow | 1/4 | 2/4 | 1/4 | 2/4 |
| non-falls with a false alert | type: crouch | 0/1 | 0/1 | 0/1 | 0/1 |
| non-falls with a false alert | type: kneel | 0/2 | 2/2 | 0/2 | 1/2 |
| non-falls with a false alert | type: lie_down | 1/1 | 1/1 | 1/1 | 1/1 |
| non-falls with a false alert | type: sit | 1/4 | 1/4 | 0/4 | 3/4 |
| non-falls with a false alert | view: aisle_end | 0/1 | 0/1 | 0/1 | 0/1 |
| non-falls with a false alert | view: side_wall | 1/3 | 2/3 | 1/3 | 2/3 |
| non-falls with a false alert | view: upper_corner | 1/4 | 2/4 | 0/4 | 3/4 |

## Would handing the tool's mistakes to Jev have helped? (Jitkrittum et al.)

A hand-off only helps where the second model is right when the first is wrong.

| clip | tool mistake | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) |
|---|---|---|---|
| ho3_lie_down | false alert on lie_down | Jev also wrong | Jev also wrong |
| ho5_fall_hidden_rack | missed fall | Jev right | Jev right |
| cf_s3_sitting | false alert on sit | Jev right | Jev right |
| cf_s4_fall_forward | missed fall | Jev right | Jev right |
| cf_s4_fall_backward | missed fall | Jev right | Jev right |

Jev >= 0.5 (1 frame): right on **4 of 5** of the tool's mistakes.

Jev >= 0.7 (1 frame): right on **4 of 5** of the tool's mistakes.

## Runtime (this machine)

| | |
|---|---|
| Machine | arm64, macOS-26.5.1-arm64-arm-64bit-Mach-O; pose on `mps` |
| Pose model | yolo11n-pose.pt (sha256 869e83fcdffd...), tracker bytetrack.yaml, imgsz 640, conf 0.25; ultralytics 8.4.215, torch 2.15.0 |
| Pose extraction, steady | median 60.6 frames/s (range 57.6-73.3) over 16 clips |
| Temporal rule (event logic) | 0.026 ms per frame |
| Jev per call | median 0.12 s (max 0.25 s); total cost $0.0115 for 322 calls |

## Exact configuration

`configs/default.yaml` sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386` (frozen: matches `configs/FROZEN.sha256`)

```yaml
# fall-events configuration. Every number the event logic and scoring use lives here.
# The sha256 of this file is written into every output. Detector values are tuned on dev clips
# only (Step 5, see reports/tuning_dev.md); the file is then frozen (Step 7).
# Body measurements are in units of the person's *torso length* (shoulder-mid to hip-mid while
# upright), which survives leg occlusion; speeds are torso lengths per second.

scoring:                    # from docs/EVENT_DEFINITIONS.md and docs/THRESHOLDS.md
  d_max_s: 4.0              # alert must come within this long after `ground`, else it is a miss
  min_tail_s: 2.5           # falls with less video than this after `ground` are censored; between this and d_max the window ends at clip end
  onset_slack_s: 0.5        # an alert up to this long before `onset` still matches the fall
  nonfall_tail_s: 3.0       # an alert up to this long after a non-fall event ends is charged to it

detector:
  # --- cleaning (tracks.py) ---
  det_min_conf: 0.3         # person boxes below this confidence are ignored
  kp_min_conf: 0.3          # keypoints below this confidence count as missing
  dup_overlap: 0.7          # two boxes overlapping by more than this share of the smaller one = one person
  stitch_gap_s: 2.0         # a new raw track starting within this long of a lost one ...
  stitch_dist_h: 0.75       # ... and within this many standing heights of where it was lost, is the same person
  ref_window_s: 3.0         # body scale and standing height come from the last this-many seconds
  # --- measurements (detector.py) ---
  upright_max_torso_deg: 30 # torso within this angle of vertical = upright (used for the body scale)
  speed_lag_s: 0.25         # head speed = change in head height over about this long
  # --- the rule ---
  v_fast: 2.0               # a fall candidate starts when the head drops at least this fast (torso lengths/s)
  drop_window_s: 1.0        # the candidate's peak speed is taken over this long from its start
  persist_s: 2.0            # P: must stay down for (down_share of) this long before alerting
  down_share: 0.8           # share of observed frames in the last P that must be "down"
  min_observed_share: 0.3   # below this share of frames seen, the track counts as lost for the window
  # path "horizontal": peak speed >= v_fast, then torso >= down_min_torso_deg and head >= drop_min below its start
  down_min_torso_deg: 50    # tuned 2026-11-19: was 60, the top edge of the passing range 45-60 (reports/tuning_dev.md)
  drop_min: 1.0
  # path "deep": peak speed >= v_very_fast, then head >= drop_deep below its start (any torso angle;
  # covers people lying toward or away from a high camera, whose torso still looks vertical)
  v_very_fast: 4.0
  drop_deep: 2.5
  # path "occluded": peak speed >= v_very_fast, then the track disappears within lost_after_drop_s
  # and stays gone for P
  lost_after_drop_s: 1.0
  recover_frac: 0.5         # the head coming back above this share of its deepest drop = recovered (no alert)
  candidate_expire_s: 4.5   # a candidate with no alert by this long after it started is closed

baselines:
  pose_rule_aspect: 1.0     # single-frame pose rule: box width/height at or above this ...
  pose_rule_torso_deg: 60   # ... or torso at least this far from vertical -> "sideways"
  jev_cutoffs: [0.5, 0.7]   # single-frame Jev alerts at P(yes) >= each of these
```

## The two Week 3 failure cases (reported separately; not used to claim a win)

| clip | event | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|---|

## Per clip

Falls: `hit <delay after ground>` or `MISS`; non-falls: `FA` = false alert. `+u` = unmatched false alerts.

| clip | events | Temporal tool | Jev >= 0.5 (1 frame) | Jev >= 0.7 (1 frame) | Pose rule (1 frame) |
|---|---|---|---|---|---|
| ho1_sit_floor | sit | ok | FA | ok | FA |
| ho2_sit_crate | sit | ok | ok | ok | ok |
| ho3_lie_down | lie_down | FA | FA | FA | FA |
| ho4_fall_plain | fall | hit 1.04 | hit -0.50 | hit -0.50 | hit -0.50 |
| ho5_fall_hidden_rack | fall | MISS | hit -0.25 | hit -0.25 | hit -0.04 |
| ho6_fall_hidden_cart | fall | hit 1.17 | hit -0.25 | hit -0.25 | hit 0.12 |
| ho7_crouch | crouch | ok | ok | ok | ok |
| ho8_walk | none | - | - | - | - |
| cf_s3_fall_forward | fall (short tail) | hit 2.20 | hit -0.50 | hit -0.50 | hit -0.90 |
| cf_s3_fall_backward | fall | hit 1.45 | hit -0.25 | hit -0.25 | hit -0.35 |
| cf_s3_sitting | sit | FA | ok | ok | FA |
| cf_s3_kneeling | kneel | ok | FA | ok | FA |
| cf_s4_fall_forward | fall | MISS | hit -0.50 | hit 0.00 | hit 0.50 +1u |
| cf_s4_fall_backward | fall | MISS | hit -1.00 | hit -1.00 | hit -0.45 +1u |
| cf_s4_sitting | sit | ok | ok | ok | FA |
| cf_s4_kneeling | kneel | ok | FA | ok | ok |

## Appendix: frame-level accuracy (supplementary)

At each 0.5 s Jev sample: truth is 'fallen' from a fall's `ground` onward; samples between onset and ground are skipped. The tool counts as 'fallen' once it has alerted, so its causal wait costs it here; this is why event-level results are the main measure.

| method | frames right / scored | accuracy |
|---|---|---|
| Temporal tool | 230 / 308 | 75% |
| Jev >= 0.5 | 274 / 308 | 89% |
| Jev >= 0.7 | 294 / 308 | 95% |
| Pose rule (1 frame) | 237 / 308 | 77% |
