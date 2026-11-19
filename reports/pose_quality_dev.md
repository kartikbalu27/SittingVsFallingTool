# Pose data quality (dev)

Pose model and tracker from each clip's `poses.jsonl.meta.json`. Config sha256 `873a545d66d1`: keypoint min conf 0.3, box min conf 0.3, duplicate overlap 0.7.

- **no person**: frames with no person box. **2+ boxes**: frames with more than one box; **duplicates**: of those, two boxes on one person.
- **no torso / no head**: the main box lacks a shoulder or a hip / any head point.
- **ID changes**: the main person's track ID changed (a broken track). Every dev clip has one person.
- **fall-window torso**: share of frames from onset to ground + P with torso keypoints, per labelled fall.

| clip | frames | no person | 2+ boxes | duplicates | no torso | no head | IDs | ID changes | longest gap s | fall-window torso | pose fps (steady) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| w2_fall | 240 | 0 | 18 (8%) | 0 | 0 | 0 | 2 | 0 | 0.0 | 100% | 54.68 |
| t1_bend_slip | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 58.71 |
| t2_sit | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 55.99 |
| t3_slow_hidden | 240 | 2 (1%) | 11 (5%) | 11 (5%) | 0 | 0 | 2 | 1 | 0.08 | 100% | 58.91 |
| h1_dark_overhead | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 59.99 |
| d1_crate_sit | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 61.77 |
| d2_lie_down | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 60.55 |
| d3_kneel_shoe | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 57.95 |
| d4_fall_forward | 240 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 58.4 |
| d5_fall_behind_boxes | 240 | 4 (2%) | 3 (1%) | 3 (1%) | 0 | 0 | 3 | 2 | 0.12 | 95% | 59.59 |
| cf_s1_fall_forward | 190 | 8 (4%) | 0 | 0 | 0 | 7 (4%) | 1 | 0 | 0.2 | 87% | 57.2 |
| cf_s1_fall_backward | 125 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | 100% | 65.91 |
| cf_s1_sitting | 187 | 37 (20%) | 0 | 0 | 0 | 0 | 4 | 5 | 1.1 | - | 64.54 |
| cf_s1_kneeling | 219 | 33 (15%) | 0 | 0 | 0 | 3 (1%) | 1 | 0 | 1.05 | - | 57.71 |
| cf_s2_fall_forward | 106 | 3 (3%) | 0 | 0 | 0 | 5 (5%) | 1 | 0 | 0.1 | 95% | 57.38 |
| cf_s2_fall_backward | 119 | 6 (5%) | 0 | 0 | 0 | 0 | 1 | 0 | 0.3 | 91% | 59.01 |
| cf_s2_sitting | 112 | 1 (1%) | 0 | 0 | 0 | 0 | 1 | 0 | 0.05 | - | 62.53 |
| cf_s2_kneeling | 130 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0.0 | - | 61.67 |
