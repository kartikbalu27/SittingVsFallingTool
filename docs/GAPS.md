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
