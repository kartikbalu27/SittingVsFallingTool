# Pose data quality (heldout)

Pose model and tracker from each clip's `poses.jsonl.meta.json`. Config sha256 `bc2e432f4a22`: keypoint min conf 0.3, box min conf 0.3, duplicate overlap 0.7.

- **no person**: frames with no person box. **2+ boxes**: frames with more than one box; **duplicates**: of those, two boxes on one person.
- **no torso / no head**: the main box lacks a shoulder or a hip / any head point.
- **ID changes**: the main person's track ID changed (a broken track). Every dev clip has one person.
- **fall-window torso**: share of frames from onset to ground + P with torso keypoints, per labelled fall.

| clip | frames | no person | 2+ boxes | duplicates | no torso | no head | IDs | ID changes | longest gap s | fall-window torso | pose fps (steady) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ho1_sit_floor | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 59.32 |
| ho2_sit_crate | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 59.8 |
| ho3_lie_down | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 62.21 |
| ho4_fall_plain | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 60.75 |
| ho5_fall_hidden_rack | 240 | 2 (1%) | 1 (0%) | 1 (0%) | 0 | 0 | 2 | 2 | 0.08 | 100% | 64.96 |
| ho6_fall_hidden_cart | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 61.42 |
| ho7_crouch | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 57.57 |
| ho8_walk | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 58.63 |
| cf_s3_fall_forward | 153 | 64 (42%) | 0 | 0 | 2 (1%) | 5 (3%) | 3 | 2 | 1.05 | 20% | 65.91 |
| cf_s3_fall_backward | 166 | 72 (43%) | 0 | 0 | 1 (1%) | 0 | 2 | 1 | 1.15 | 61% | 73.32 |
| cf_s3_sitting | 261 | 54 (21%) | 1 (0%) | 0 | 0 | 3 (1%) | 3 | 2 | 0.7 | - | 60.53 |
| cf_s3_kneeling | 213 | 27 (13%) | 4 (2%) | 0 | 2 (1%) | 1 (0%) | 4 | 2 | 0.25 | - | 62.67 |
| cf_s4_fall_forward | 168 | 43 (26%) | 0 | 0 | 0 | 10 (6%) | 1 | 0 | 0.75 | 88% | 63.85 |
| cf_s4_fall_backward | 192 | 14 (7%) | 3 (2%) | 0 | 2 (1%) | 54 (28%) | 2 | 0 | 0.3 | 77% | 58.35 |
| cf_s4_sitting | 199 | 9 (5%) | 0 | 0 | 0 | 0 | 1 | 0 | 0.45 | - | 59.61 |
| cf_s4_kneeling | 222 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 60.38 |
