# Event labels and alert policy

*Week 4, sit-vs-fall event tool. **FIXED 2026-11-18**, before any tuning. It is based on the paper notes in `PAPER_NOTES.md` (OmniFall for the labels, Jitkrittum et al. for the hand-off). Any later change is dated and explained in the change log at the end.*

## The question
Can a person's movement over time, followed by a person track, tell a **deliberate sit** from an **accidental fall**, and still catch a fall when the person becomes **partly hidden**?

## Labels (what a person writes down for each clip)
Following OmniFall, labels separate the **transition** (falling, sitting down) from the **state** that follows (fallen, sitting). Each labelled event is one row in `data/<clip_id>/labels_events.csv`.

| Label | Counts as | Meaning | Time marks |
|---|---|---|---|
| `fall` | fall | An **uncontrolled** descent from standing or walking to the ground: a slip, trip or collapse. Ending on hands and knees after a trip still counts. What matters is **control**, not where the person ends up (OmniFall). | `onset_s`: first frame where the motion visibly diverges from the activity before it.<br>`ground_s`: when the momentum stops and the person is on the ground (the start of the **fallen** state). |
| `fall_recovered` | neither | A fall where the person gets straight back up, spending less than P on the ground, so there is no sustained fallen state (OmniFall: a fall with no fallen segment). | `onset_s`, `ground_s`, `end_s` (back on their feet) |
| `sit` | non-fall | A **controlled** lowering to sit (floor, crate, against a shelf), then staying seated. | `start_s`: lowering begins.<br>`end_s`: the person stands up again, or the clip ends. |
| `lie_down` | non-fall | A controlled lowering all the way to lying, such as resting on the floor. | as for `sit` |
| `crouch`, `kneel`, `bend` | non-fall | A controlled lowering with the feet or knees taking the weight, such as picking something up or tying a shoe. | as for `sit` |
| `unclear` | neither | The labeller can't tell whether it was a fall, for example because the descent is fully hidden or too dark. | `start_s`, `end_s` |

**Sustained fallen state:** a person who has fallen and stays on the ground. The fallen state starts at `ground_s`, and becomes **sustained** once it has lasted at least the persistence window P (2.0 s by default, set in `configs/default.yaml`). The tool alerts on a fall only once the fallen state is sustained. That wait is how it tells "went down fast and stayed down" apart from a stumble the person recovers from.

**Labelling rules for the hard cases:**
- **Partly hidden falls.** OmniFall gives no rule for these, so this one is ours.
  - Label it `fall` if the labeller can see the uncontrolled descent **begin** **and** can see the person is down afterwards, for example the head or shoulders at floor height, or a body part on the floor.
  - If the descent itself is hidden, or the person can't be seen at all once down, label it `unclear`.
  - Set `occluded` to say how much was hidden.
- **Sitting, then lying down.** Two events (`sit`, then `lie_down`) only if a pause between them can be seen. Otherwise it is one `lie_down`, as in OmniFall.
- **Slow collapse vs. lying down on purpose.** If the labeller can't tell whether a slow descent was controlled, it is `unclear`.
- **One person per row.** In a clip with more than one person, each row describes one person (`person`, for example "man in grey shirt").

**Other columns:**
- `occluded`: `none`, `partial` or `full`, describing the person at `ground_s` (or at the end of the lowering, for non-falls).
- `known_failure`: `y` for the two Week 3 cases this tool was designed around: the `t2_sit` sit, and the `t3_slow_hidden` partly hidden fall. They are reported on their own row and never used to claim a win.
- `checked`: `y` once a person has checked the row against the video.

Labels come from people, never from Jev, Gemma or the tool. Every row is checked by scrubbing the video.

## What counts as detected, missed or a false alert
These rules apply to the tool and to both comparison methods (single-frame Jev and the single-frame pose rule), and the matching is done in code.

| Outcome | Rule |
|---|---|
| **Detected fall** | The method raised an alert between `onset_s − 0.5 s` and `ground_s + D_max`, where D_max is the agreed delay limit (proposed: 4.0 s). Only the first alert counts. Later alerts on the same fall are listed, but are neither credited nor penalised. |
| **Missed fall** | No alert in that window. An alert after the window counts as a miss and is also listed as **late**. |
| **False alert on a non-fall event** | An alert between a non-fall event's `start_s` and 3.0 s after its `end_s`. A non-fall event counts once, however many alerts it draws. |
| **Unmatched false alert** | An alert that matches neither a fall nor a non-fall event, for example during ordinary walking. |
| **Alert inside an `unclear` or `fall_recovered` window** | Neither credited nor penalised. It is listed separately. |
| **Short-tail fall** | The clip ends less than D_max after `ground_s`, but at least **2.5 s** after it (`min_tail_s`: the 2 s persistence wait plus a margin). The fall **is scored**, but its window ends at the clip's end instead of `ground_s + D_max`. No alert by the end counts as a miss, for every method. This is harsher on slower methods, which includes our tool. Such falls are marked in the results. |
| **Censored fall** | Less than 2.5 s of video after `ground_s`. Too short for any method to show it waited, so the fall is left out of both "detected" and "total falls" for **every** method. It is listed separately. This affects some Week 2–3 clips and CAUCAFall clips (gaps 22, 28). |

**Metrics reported:**
- falls detected / total falls
- missed falls, each one listed
- false alerts / total non-fall events
- false alerts per video-hour, which counts every false alert, including unmatched ones
- detection delay (median and maximum), measured as `alert − ground_s` (main) and `alert − onset_s`
  - Neither paper defines a live-alert delay. OmniFall's evaluation is offline and uses segment F1, so this delay measure is our own.
  - It is measured from `ground_s`, the start of OmniFall's fallen state, because an alert can't fairly be expected before the person is down.

Each of these is reported by condition: plain view vs. partly hidden, sit vs. crouch, kneel and lie down, lighting, camera angle, and Flow vs. CAUCAFall. Frame-level accuracy is reported only as an appendix.

## Causality
- **The tool is causal.** Its decision at time *t* uses only frames at or before *t*. No future frames are used anywhere in alerting.
- **Alert time** is the timestamp of the first frame at which the alert rule is satisfied, so every reported delay is one the tool could achieve live.
- **`event_start` in the output** may point back to when the descent began, because looking back at past frames is allowed.
- **A unit test enforces this:** running the tool on the clip cut off at any time *t* must give exactly the same alerts up to *t* as running it on the whole clip.
- **Comparison methods are scored causally too:**
  - Jev alerts at the first sampled frame (one every 0.5 s) that crosses its cut-off.
  - The pose rule alerts at the first frame where it fires.

## Alert policy (what the tool does)
Measurements are in **torso lengths** (shoulder to hip while upright), which still work when the legs are hidden. Head speed is how fast the head moves down the image. A **candidate** starts when the head drops at least `v_fast` per second; only past frames are used.

| Tool event type | Alert? | When |
|---|---|---|
| `fall` (path `horizontal`) | **yes** | A candidate, then for at least `down_share` of the frames seen in the last P: torso at least `down_min_torso_deg` from vertical, and head at least `drop_min` below where it started. |
| `fall` (path `deep`) | **yes** | A very fast candidate (peak at least `v_very_fast`), then the head at least `drop_deep` below where it started for `down_share` of the last P, at any torso angle. This covers people lying toward or away from a high camera, whose torso still looks vertical in the image. |
| `fall_occluded` | **yes**, with a lower score | A very fast candidate, then the track disappears within `lost_after_drop_s` and isn't seen again for P. |
| `recovered` | no, logged | The head came back up (above `recover_frac` of its deepest drop), as in a crouch or bend followed by standing. |
| `sit_or_crouch` | no, logged | A candidate that never met an alert condition, with the torso mostly upright, as in a quick sit or kneel. |
| `unclear_down` | no, logged for review | A candidate that never met an alert condition, ending mostly horizontal. |
| `unclear` | no, logged | A candidate on a person never seen upright, so no standing reference exists. |

Slow lowerings (sitting or lying down on purpose) never start a candidate, so they produce no event at all. All the numbers live in `configs/default.yaml`, and their tuning is in `reports/tuning_dev.md`.

Every event row carries:
- track ID, plus any stitched track IDs
- `event_start` and `alert_time`
- type and score
- evidence: the measured numbers and which keypoints were available

All the numbers in this policy live in `configs/default.yaml`, and its sha256 is written into every output.

**How the comparison methods are turned into alerts:**
- **Single-frame Jev:**
  - Main line: alert at the first sampled frame where P(yes) ≥ 0.5, which is Jev's own answer.
  - Second line: alert where P(yes) ≥ 0.7, the team's alarm cut-off.
  - Both lines are shown because, on `t2_sit`, Jev's wrong "yes" answers were only 0.64 and 0.55 confident.
- **Single-frame pose rule:** alert at the first frame where the body looks sideways, meaning box width/height ≥ 1.0 or torso ≥ 60° from vertical. This stands in for the team's "upright to sideways" trigger.

**What the tool does *not* do** (following Jitkrittum et al.; see `PAPER_NOTES.md` §3):
- **It doesn't hand unsure cases to Jev or Gemma.** A hand-off only helps where the second model is more likely to be right than the first. In Week 3, Gemma matched Jev on all 80 frames.
  - The report checks this directly: for each miss or false alert by the tool, was Jev right?
  - A hand-off is proposed only if that check shows Jev would have fixed some of them.
- **`unclear` and `unclear_down` events go to human review, not to another model.** Truly ambiguous cases are the "label noise" case in the paper, where a second model does no better than the first.
- **The tool's score is a rule score, not a calibrated probability.** It must not be used as a confidence for handing off or as an alarm cut-off.
- **No learned model or learned hand-off rule.** Those need thousands of labelled examples (the paper used 5,000–10,000), and we have about 30 events.
- **No long-lie alert.** An alert for "on the ground for a long time, however they got there" is what OmniFall's separate fallen state is meant for. Our 8–10 s clips can't test it, so it is left out and listed as a gap.

## Splits
- **Clips are split by clip and scene, and CAUCAFall by person. Frames are never split.**
- **Development (tuning) clips:** the five Week 2–3 clips, five new Flow clips, and about 6 CAUCAFall clips from about 2 people.
- **Held-out clips:** 8 Flow clips with a new warehouse look, camera angle and person, plus about 6 CAUCAFall clips of different people. They are not opened by the tool's author until the configuration is frozen.
- **Demo clips:** 2 Flow clips, run once and left unedited. They aren't counted in any metric.
- **Following OmniFall's cross-view and cross-domain design**, results are reported separately for:
  - new view and scene (held-out Flow)
  - new people (held-out CAUCAFall)
  - generated vs. real footage

  A drop on held-out clips is expected, especially in telling a fall from lying down on purpose.

## Change log
| Date | Change | Why |
|---|---|---|
| 2026-11-17 | First draft | Step 1 |
| 2026-11-18 | Fixed. Added `fall_recovered`, the hidden-fall rule, the sit-then-lie rule, the delay reasoning, and what the tool does not do | Paper notes (`PAPER_NOTES.md`) |
| 2026-11-19 | Alert-policy table rewritten to describe the rule as built in Step 5: torso-length units, the `horizontal`, `deep` and `occluded` paths, and the `recovered` event type. Labels and scoring rules are **unchanged** | The draft table predated the dev measurements. Those showed the torso looks vertical when someone lies toward a high camera, and that head height drifts as people walk toward the camera |
| 2026-11-19 | Added the **short-tail fall** rule: a fall with at least 2.5 s (but less than D_max) of video after `ground` is scored with a window cut at the clip's end. Only falls with less than 2.5 s left are censored. Decided before any tuning, from the label timings alone, with no model or tool output seen | All 4 CAUCAFall dev falls and 2 Week 3 falls ended less than 4 s after `ground`, so only 4 generated falls would have been scored (gap 28) |
