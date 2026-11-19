# List of Gaps: Week 4

*Week 4, sit-vs-fall event tool. Started 2026-11-17. Gaps 1–20 are in the Week 3 list (`Week 3/Deliverables/List of Gaps.md`). This list continues from 21.*

21. **We have no per-frame YOLO output from the team, so all pose data is our own.**
    - Every `poses.jsonl` this week comes from our own Ultralytics pose model and tracker, run on generated and public clips.
    - The team's model, tracker settings and frame handling may differ, which would change track breaks, missing keypoints and box sizes.
    - The tool reads the team's JSON format, so it can be run on their real output without code changes. That test hasn't been done.
22. **Some Week 2–3 clips put the fall too late to score the alert delay fully.**
    - In `t1_bend_slip` and `h1_dark_overhead`, the person is on the ground at about 8.0 s of a 10 s clip. That leaves 2 s, less than the proposed 4 s delay window.
    - Under the scoring rules these falls are **censored**: they are left out of the detection count for every method, and listed separately.
    - So the development set has fewer usable falls than clips. The new Flow clips are written to put the action in the first 3–4 s.
23. **Long lies aren't tested.**
    - OmniFall separates "fallen" from "fall" mainly to catch long lies: someone on the ground for minutes, which raises mortality.
    - An alert for "down for a long time, however they got there" would also catch falls whose descent was hidden.
    - Our clips are 8–10 s long, so they can't test it. The tool leaves this alert out.
24. **No rule from the literature for labelling partly hidden falls.**
    - OmniFall's annotators settled hidden cases by discussion, and the paper gives no written rule.
    - Our rule is our own: label it a fall if the start of the descent is visible and the person is visibly down afterwards, otherwise `unclear`.
    - A different rule would change which hidden falls count, and so the miss rate on them.
25. **The real footage (CAUCAFall) isn't a warehouse.**
    - It's one simulated home room, filmed by one infrared corner camera, with ten young adults. They're acting the falls while wearing knee and elbow pads.
    - It gives real human motion, unlike Veo, but not real warehouse conditions or real accidents.
    - It has sitting and kneeling, but no lying down on purpose and no crouching. Which of its clips are occluded isn't listed.
26. **CAUCAFall's terms need a second look.**
    - The dataset page says CC BY 4.0. The hosting site's footer also reserves rights for "text and data mining, AI training and similar technologies".
    - We only run models on it, and train nothing. But sending its frames to TypeSafe (Jev) is an outside use the team should approve.
27. **The CAUCAFall videos don't match the paper's description.**
    - The paper says 1080×960 at 23 fps. The downloaded `.avi` files are **720×480 at 20 fps** (ffprobe, all 16 chosen clips).
    - We use what the files say, so pose timestamps are at 20 fps. The paper's figures may describe the PNG frames, or an earlier version.
    - The person is also smaller in the frame than in the Flow clips, which may mean more missed keypoints.
28. **Many CAUCAFall clips are short, so some falls may be censored.**
    - The camera only records while it detects motion, and the chosen clips run **5.3–13.1 s**. Four dev clips are under 6.5 s.
    - If a clip ends less than 4 s after the person reaches the ground, the fall is censored under our scoring rules, for every method. So CAUCAFall may give fewer scorable falls than planned.
    - This will be checked during labelling: dev clips now, held-out clips after the freeze.
    - **Confirmed on the dev labels (2026-11-19):** all 4 CAUCAFall dev falls are censored, with 1.45–3.8 s of video after `ground`. So are 2 of the Week 3 falls (`t1_bend_slip` and `h1_dark_overhead`, with about 2 s left).
    - That leaves only 4 of the 10 dev falls scorable under the 4 s rule, and all 4 are Flow clips.
    - **Fix (decided 2026-11-19, before tuning):** falls with at least 2.5 s after `ground` are now scored, with the window cut at the clip's end (see the change log in `EVENT_DEFINITIONS.md`). That gives 7 scorable dev falls.
    - Censored falls with less than 2.5 s left are `t1_bend_slip`, `h1_dark_overhead` and `cf_s2_fall_backward`.
    - The rule is harsher on slower methods, which includes our tool.
29. **The dev labels had one drafter and one checker, and most rows got a quick check.**
    - I drafted all 21 dev label rows from 0.25 s contact sheets. One person checked them, and none changed.
    - The 6 rows I flagged as uncertain were checked closely. The other 14 were checked quickly.
    - Nobody labelled the clips independently, so there's no agreement figure. Event times are probably accurate to about ±0.25 s, which matters for the delay numbers.
30. **The tracker breaks the track at the moment of the fall.**
    - In `t3_slow_hidden`, ByteTrack started a new track ID (5) at 3.62 s, just as he trips (labelled onset 3.75 s). For 0.6 s two overlapping boxes sat on the one man (IDs 1 and 5), and then only ID 5 was left.
    - A rule that followed one track ID would see a person vanish and a new person appear already low, and miss the fall.
    - The tool therefore merges duplicate boxes (`dup_overlap`) and stitches broken tracks (`stitch_gap_s`, `stitch_dist_h`).
    - How often this happens across clips is in `reports/pose_quality_dev.md`. The team's own tracker may break in different places (gap 21).
    - **Across all 18 dev clips:** the track breaks during the fall in 2 of the 7 scored falls.
      - `t3_slow_hidden`: IDs 1 → 5.
      - `d5_fall_behind_boxes`: IDs 1 → 2 → 5, all within 0.4 s, as he goes behind the boxes.
      - Without stitching, both falls would look like a new person appearing already on the floor.
31. **The pose model loses people who are sitting or kneeling in the real footage.**
    - In `cf_s1_sitting`, nobody is detected in 20% of frames. The track ID changes 5 times (1 → 2 → 9 → 10), with gaps of up to 1.1 s, as the chair and desk hide her.
    - In `cf_s1_kneeling`, nobody is detected in 15% of frames, with gaps of up to 1.05 s, while she kneels bent over.
    - This is the main false-alert risk for the `fall_occluded` path ("drops, then disappears"). A deliberate sit or kneel followed by a lost detection could look like a hidden fall.
    - The rule must see a **fast** drop before the person is lost. These two clips are the test of that.
32. **A false "person" at the frame edge.**
    - In `w2_fall`, a thin box along the left edge (40 px wide, confidence 0.26–0.31) flickers on and off from 3.2 s, with its own track ID.
    - It never moves, so it can't trigger a fall. But it shows that the tool must judge each track separately, and ignore boxes below `det_min_conf`.
33. **The rule was tuned on 7 falls and 11 non-falls, and one setting has very little room.**
    - On dev it catches 7 of 7 scored falls with 0 false alerts on 11 non-falls. That's on the clips it was tuned on, so it is not evidence.
    - The start-speed setting `v_fast` passes only between 1.75 and 2.25 torso lengths per second. At 1.5 a false alert appears; at 2.5 the slow backward fall in `cf_s1_fall_backward` is missed (peak 2.31).
    - The kneels come close to the "very fast" path: peaks of 3.3–3.4 against 4.0, and `d3` reaches a drop of 2.04 against 2.5.
    - Held-out sits, kneels or falls a little faster or slower than these could flip a result. See `reports/tuning_dev.md`.
34. **Speeds and angles are measured in the image, so they depend on the camera.**
    - Head speed is in torso lengths per second *as seen by the camera*. A fall toward or away from a high camera looks slower and shallower than the same fall seen side-on.
    - Torso angle depends on viewing direction: someone lying toward the camera looks upright.
    - The `deep` path covers the second case on dev, but a new camera height or angle may need re-tuning. That's why the held-out clips use new angles, and why results are reported by view.
35. **Slow falls are not detected by design.**
    - A fall slower than `v_fast` (2 torso lengths per second, as seen) never starts a candidate, for example a slow collapse or sliding down a wall.
    - Those falls are missed, and nothing is logged for them. OmniFall's separate "fallen" state, which would cover this, isn't used (gap 23).
36. **Jev's question changed from Weeks 2–3.**
    - This week Jev is asked "Has the person fallen and is the person now on the ground?" instead of "Has the man fallen and is he now on the ground?", because several Week 4 clips show women.
    - Every clip, including the 5 old ones, is re-asked with the new wording, so the Week 4 comparison is internally consistent.
    - Jev's Week 4 answers on the old clips may differ slightly from Weeks 2–3, and aren't directly comparable with them.
37. **The single-frame comparisons had to be turned into events, and that choice affects their scores.**
    - **Pose rule:** alerts on the first "sideways" frame of a track, and re-arms only after 1 s not sideways. That's generous: a flickering box gives one alert, not dozens.
    - **Jev:** alerts on the first 0.5 s sample at or above the cut-off, and re-arms after a sample below it.
    - The team's real trigger rule and alarm logic weren't provided, so these are stand-ins.
38. **The held-out set has only one partly hidden fall.**
    - `ho6_fall_hidden_cart` was meant to show a fall hidden behind a cart. The generated woman lands beside the cart, mostly in view, so it is labelled `occluded: none`. That leaves `ho5_fall_hidden_rack` as the only partly hidden held-out fall.
    - Limit 2 ("at most 1 missed partly hidden fall") therefore can't fail on held-out. The held-out set says almost nothing about the occlusion half of the Week 4 question.
    - Also, `ho3_lie_down` came out filmed from high and steep, not side-on as the prompt asked.
    - Labels and occlusion were decided from the clips before any model or tool output was seen.
39. **The held-out failures came mostly from noisy pose data, which the dev clips didn't show.**
    - **Result:** the held-out check is a NO-GO against both Jev cut-offs. The tool caught 4 of 7 falls and raised a false alert on 1 of 4 sits, against 7/7 and 0/4 for Jev at 0.7.
    - **Diagnosis:** read from the frozen tool's own output after the single held-out run; nothing was changed or rerun.
      - `cf_s4_fall_forward` and `cf_s4_fall_backward`: both falls were seen as very fast drops (peaks 8.5 and 8.9). But the head's measured height jumped when detections dropped out (26% of frames) or head keypoints went missing (28%, so the box top was used instead). That tripped the "recovered" rule.
      - `ho5_fall_hidden_rack`: just short of the "deep" margins (drop about 2.4–2.6 against 2.5, peak speed 4.2 against 4.0).
      - `cf_s3_sitting`: a dropped detection behind the chair (21% of frames) produced a fake very fast drop (6.4) when she was found again.
      - `ho3_lie_down`: a deliberate lie-down looked faster from a steep, high camera (2.7 against 1.5 on dev).
    - **Fixes:** possible ones are smoothing the head height, not letting it switch between head keypoints and the box top, ignoring speed across detection gaps, and needing the "recovered" state for longer than one frame. Any of them would need a **new** held-out set to test, because these clips have now been seen.
