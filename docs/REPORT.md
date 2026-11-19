# Can time and person tracks tell a sit from a fall? A Week 4 case study

*Week 4, sit-vs-fall event tool (`fall-events` 0.1.0, git tag `heldout-freeze`). Written 2026-11-19.*

> **Result: NO-GO. This tool is not validated, and we recommend against using it for alerts.**
>
> On 16 held-out clips it caught **4 of 7 falls**, and missed 2 in plain view. Single-frame Jev caught **7 of 7**. The tool also raised a false alert on **1 of 4** deliberate sits, the same as Jev at P(yes) ≥ 0.5 and one more than Jev at ≥ 0.7. That fails the agreed limits against both Jev cut-offs.
>
> Most of the failures trace to noisy pose data on clips unlike the tuning clips, not to the idea itself. Fixing them would need a new, unseen test set. The tool was not deployed into any live workflow.

## 1. The question
Week 3 found two failures of single-frame models:
- a deliberate sit read as a fall (`t2_sit`)
- a partly hidden fall that was missed (`t3_slow_hidden`)

Week 4 asked: **can temporal context and person tracks distinguish a deliberate sit from a fall, while still detecting a fall when the person becomes partially occluded?**

The go/no-go question, agreed with the supervisor before testing (`docs/THRESHOLDS.md`), was: does the tool reduce false alerts on deliberate sits, without more missed falls or unacceptable alert delay, on clips it was never tuned on?

## 2. What was built
`fall-events` is a runnable, offline Python package.

**Input:** a video, or per-frame person boxes and keypoints in the team's YOLO JSON format.

**Output:** an event file. Each line holds:
- track ID, plus any stitched tracker IDs
- event start and alert time
- event type
- a rule score (not a probability)
- the evidence: every number the rule used
- the config sha256

| Part | What it does |
|---|---|
| Pose adapter (`fall-events poses`) | YOLO11n-pose and ByteTrack on every frame, writing the team's format. It's only needed when the team's own YOLO output isn't available (it wasn't this week, gap 21). |
| Track cleaning | Merges duplicate boxes, and stitches broken track IDs back together. Tracks broke during 2 of 7 dev falls, and in 5 of 16 held-out clips (`reports/pose_quality_heldout.md`). |
| Temporal rule (`fall-events detect`) | **Causal**: a decision at time *t* uses only frames up to *t* (a unit test checks this on every dev clip). A *candidate* starts when the head drops fast. It becomes an *alert* only if the person stays down for 2 s. "Down" means a horizontal torso, or a very deep drop at any angle (for people lying toward a high camera). A person who drops fast and vanishes behind something also alerts. Slow lowerings never start a candidate. |
| Comparisons | A single-frame pose rule (box at least as wide as tall, or torso at least 60° from vertical), and single-frame Jev (`jev-1.14.0`, one frame every 0.5 s, alerts at P(yes) ≥ 0.5 and ≥ 0.7). All are scored by the same event rules. |
| Commands | `run` (a new clip, one command), `reproduce` (every metric, offline), `evaluate`, `jev`, `quality`, `check-labels`. |

Event labels follow OmniFall's split between the *fall* (an uncontrolled descent) and the *fallen* state. Delay is measured from `ground`, when the momentum stops (`docs/EVENT_DEFINITIONS.md`, `docs/PAPER_NOTES.md`).

## 3. Data and splits
Clips are split **by clip, scene and person, never by frame**.

| Split | Clips | Falls scored | Non-falls | What it was for |
|---|---|---|---|---|
| Dev | 18: 10 generated (5 from Weeks 2–3 and 5 new) + 8 real (CAUCAFall Subjects 1–2) | 7 (+3 censored) | 11 (4 sits) | Choosing the rule and its settings |
| Held-out | 16: 8 generated with a new scene, camera and person + 8 real (CAUCAFall Subjects 3–4) | 7 | 8 (4 sits) | The single scored check, run after the freeze |
| Demo | 2 generated (a third scene) | (not scored) | | Showing one command works on new clips |

- Generated clips are from Google Flow. Real clips are from [CAUCAFall](https://data.mendeley.com/datasets/7w7fccy7ky/5) (CC BY 4.0), staged in a home room.
- Every label was drafted from 0.25 s contact sheets and checked by a person. Labels were written before any model output was seen.
- Censored falls are those with less than 2.5 s of video after `ground`.

## 4. Results

### Held-out: the decision
All four methods ran on the same 16 clips (2.65 min of video).

| | **Temporal tool** | Jev ≥ 0.5 | Jev ≥ 0.7 | Pose rule |
|---|---|---|---|---|
| Falls detected / total | **4 / 7** | 7 / 7 | 7 / 7 | 7 / 7 |
| Missed falls | **3** | 0 | 0 | 0 |
| False alerts / non-fall events | 2 / 8 | 4 / 8 | 1 / 8 | 5 / 8 |
| ... on deliberate sits | 1 / 4 | 1 / 4 | 0 / 4 | 3 / 4 |
| Unmatched false alerts | 0 | 0 | 0 | 2 |
| False alerts per video-hour* | 45 | 91 | 23 | 159 |
| Delay after ground, median / max | 1.31 s / 2.20 s | −0.50 / −0.25 s | −0.25 / 0.00 s | −0.35 / 0.50 s |

\*From 2.65 minutes of video, so one alert is about 23 per hour. A negative delay means the alert came while the person was still falling.

**Go / no-go against the agreed limits** (`docs/THRESHOLDS.md`):

| Limit | Result |
|---|---|
| 1. No missed falls in plain view | **Not met** (2 missed) |
| 2. At most 1 missed partly hidden fall | Met (1 missed, out of only 1) |
| 3. No more missed falls than Jev at 0.5 | **Not met** (3 vs 0) |
| 4. Every alert within 4 s of ground | Met (max 2.2 s) |
| 5. Median delay at most 3 s | Met (1.31 s) |
| 6. Fewer sit false alerts than the pose rule and Jev, with Jev at 0.5 | **Not met**: 1 vs 3 (pose rule, met), 1 vs 1 (Jev at 0.5, not met) |
| 6. Fewer sit false alerts than the pose rule and Jev, with Jev at 0.7 | **Not met**: 1 vs 3 (pose rule, met), 1 vs 0 (Jev at 0.7, not met) |
| **Verdict** | **NO-GO at both Jev cut-offs** |

### Dev: shown to explain the gap, not as evidence
The rule was tuned on these clips.

| | Temporal tool | Jev ≥ 0.5 | Jev ≥ 0.7 | Pose rule |
|---|---|---|---|---|
| Falls detected | 7 / 7 | 7 / 7 | 7 / 7 | 5 / 7 |
| False alerts / non-falls | 0 / 11 | 5 / 11 | 1 / 11 | 5 / 11 |
| ... on sits | 0 / 4 | 1 / 4 | 0 / 4 | 1 / 4 |
| Delay after ground, median | 1.30 s | −0.50 s | −0.50 s | −1.00 s |

On dev the tool looked clearly better. It caught every fall with no false alerts, and it didn't fire on the `t2_sit` false alarm from Week 3.

**The drop from dev to held-out is the main finding.** The rule fitted 18 clips and did not carry over to new people and camera angles. OmniFall reports the same pattern at a much larger scale: near-perfect results on familiar data, and sharp drops on data from elsewhere.

**Week 3's two known failure cases** are reported separately and not used to claim a win:
- `t2_sit`: the tool had no false alert.
- `t3_slow_hidden`: the tool caught the fall, 1.58 s after the person reached the ground.

Both are dev clips.

### Results by condition (held-out)
| | Tool | Jev ≥ 0.5 | Jev ≥ 0.7 | Pose rule |
|---|---|---|---|---|
| Falls, generated clips | 2 / 3 | 3 / 3 | 3 / 3 | 3 / 3 |
| Falls, real clips (CAUCAFall) | 2 / 4 | 4 / 4 | 4 / 4 | 4 / 4 |
| Falls, plain view | 4 / 6 | 6 / 6 | 6 / 6 | 6 / 6 |
| Falls, partly hidden | 0 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| False alerts: sits | 1 / 4 | 1 / 4 | 0 / 4 | 3 / 4 |
| False alerts: kneels | 0 / 2 | 2 / 2 | 0 / 2 | 1 / 2 |
| False alerts: crouch | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 |
| False alerts: lie-down | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |

The held-out set contains only **one** partly hidden fall (gap 38), so it says almost nothing about the occlusion half of the question. The full table, by camera view and lighting, is in `reports/heldout.md`.

### Frame-level accuracy (supplementary)
These figures come from 308 held-out samples taken every 0.5 s:

| Method | Accuracy |
|---|---|
| Jev ≥ 0.7 | 95% |
| Jev ≥ 0.5 | 89% |
| Pose rule | 77% |
| Tool | 75% |

The tool is penalised here by design: it only counts as "fallen" once it has alerted, which is about 1.3 s after the person reaches the ground. That is why the event-level results above are the main measure.

## 5. Failure cases (held-out)
These were diagnosed from the frozen tool's own evidence after the single held-out run. Nothing was changed or rerun.

| Clip | Outcome | Cause |
|---|---|---|
| `cf_s4_fall_forward` | Missed | The fall was seen as a very fast drop (8.5 torso lengths/s, about 2× the threshold), but the candidate closed as "recovered". The measured head height jumped while the person lay toward the camera, because no person was detected in 26% of frames. One jump looked like getting back up. |
| `cf_s4_fall_backward` | Missed | The same: a fast drop (8.9), then "recovered". 28% of frames had no head keypoints, so the head height switched to the top of the box, which jumped. |
| `ho5_fall_hidden_rack` | Missed (the only hidden fall) | Just short of the "deep" margins: drop about 2.4–2.6 against 2.5, and a peak of 4.2 against 4.0. She also moves on hands and knees afterwards. |
| `cf_s3_sitting` | False alert | Detection dropped out behind the chair (21% of frames). When she reappeared lower, it looked like a fast drop (6.4), and her bent-over posture at the desk read as horizontal. |
| `ho3_lie_down` | False alert | Lying down on purpose looked faster from a steep, high camera (2.7, against 1.5 for the dev lie-down). Every method raised a false alert here. OmniFall notes the same confusion between "fallen" and lying down on purpose. |

**Four of the five failures come from noisy pose data**: lost detections, missing head keypoints, and a head-height measurement that jumps between sources. The dev clips, especially the generated ones, had clean enough pose data that this never showed. One failure, the lie-down, is a genuine "looks like a fall" case. Gaps 31, 33, 34 and 39 have more detail.

**Possible fixes** for a next version:
- smooth the head height, and don't switch between head keypoints and the box top within a track
- ignore speed measured across detection gaps
- require "recovered" to hold for longer than one frame
- add a long-lie check

Each would need a **new** held-out set, because these clips have now been seen.

## 6. Would handing the tool's mistakes to Jev help? (Jitkrittum et al.)
A hand-off helps only where the second model is right when the first is wrong.

- **Jev was right on 4 of the tool's 5 held-out mistakes.** The exception was the lie-down, where Jev was also wrong.
- **But the tool's output doesn't flag those cases as uncertain.** The misses closed as "recovered", not as low-score alerts, so a confidence-based hand-off would never send them to Jev.
- **Jev at 0.7 on its own beats the tool** on misses and on sit false alerts.

So a cascade where the tool goes first and Jev second isn't supported by these results. If anything, the results point the other way: Jev first, with temporal checks added only for the lie-down kind of false alert. That would need its own test.

## 7. Demos (two new clips, run once, unedited)
Both were run on 2026-11-19 with the frozen config (sha256 `bc2e432f4a22…`). Their outputs are in `demos/`, unedited, with `run_log.txt` as the terminal output.

| Clip | What happens | Tool output |
|---|---|---|
| `demo_fall` | A man trips on a rug and falls | **Fall alert at 3.92 s** (path "horizontal", peak speed 4.28, score 0.71) |
| `demo_sit` | A man sits down cross-legged on the floor | **No alert.** A candidate opened and closed as `sit_or_crouch`. Its peak speed was 2.02, just above the 2.0 start threshold: a correct result, by a thin margin. |

The demos aren't scored and don't change the verdict.

## 8. Runtime (Apple M2, macOS, this machine)
| Stage | Speed |
|---|---|
| Pose extraction (YOLO11n-pose, 640 px, MPS GPU) | median 59–61 frames/s steady (range 55–73), about 2.5× faster than a 24 fps camera |
| Temporal rule (event logic) | about 0.02 ms per frame |
| Jev (for comparison) | median 0.12 s per call, one frame every 0.5 s. About $0.0115 for each set of 321–322 calls |

## 9. Reproducing every number
```bash
pip install -e ".[dev]"          # the core needs only numpy and PyYAML
fall-events reproduce            # rebuilds reports/dev.md and reports/heldout.md offline
```
- Rerunning gives identical metrics; only the measured milliseconds per frame vary.
- Rebuilding from the videos needs the `[yolo]` and `[jev]` extras, plus the clips. The clips are not in git; see the README.
- **Exact configuration:** `configs/default.yaml`, sha256 `bc2e432f4a22b534c30adc910eda78fb7eb7d4d201c27274ddbcdb1135f04386`, frozen at git tag `heldout-freeze`. The full YAML is printed at the end of `reports/heldout.md`.
- **Tuning record:** `reports/tuning_dev.md`, covering every setting tried, on dev clips only.

## 10. Limits of this study
- **Small sample:** 7 held-out falls and 8 non-falls. One event moves a rate by 12–14 points. Even a perfect score on 7 falls would be consistent with a real miss rate of up to about 40%.
- **Data:**
  - Generated clips and staged real clips, not warehouse footage or real accidents.
  - Our own pose model, not the team's YOLO output (gap 21).
  - Labels from one drafter and one checker, with no agreement figure (gap 29).
- **Occlusion:** only one partly hidden fall in held-out (gap 38). The occlusion question is still open.
- **Long lies:** clips are 5–13 s, so long lies can't be tested (gap 23).
- **CAUCAFall frames were sent to TypeSafe for the Jev comparison** before the team approved this use (gap 26).
- The full list is in `docs/GAPS.md`, gaps 21–39.

## 11. Recommendation
- **Do not use this tool for alerts.** It failed the agreed held-out limits against both Jev cut-offs.
- **Single-frame Jev at P(yes) ≥ 0.7 was the strongest method on held-out clips.** It caught 7 of 7 falls, with 1 false alert in 8 non-falls, and that alert was the deliberate lie-down. It is not validated either, on this sample.
- **The temporal idea is still worth a second, cleaner test** if the team wants to pursue it, using:
  - the team's real YOLO output
  - a fixed version of the head-height measurement (section 5)
  - a larger new held-out set with several hidden falls, deliberate lie-downs and a variety of camera angles, labelled before testing

**References:**
- [1] OmniFall: From Staged Through Synthetic to Wild, arXiv 2505.19889.
- [2] Jitkrittum et al., When Does Confidence-Based Cascade Deferral Suffice?, NeurIPS 2023, arXiv 2307.02764.
- Notes on both: `docs/PAPER_NOTES.md`.
