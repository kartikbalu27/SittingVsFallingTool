"""Step 5 tuning on DEV clips only: how sensitive are the dev results to each detector setting?

    python scripts/tune_dev.py            # writes reports/tuning_dev.md

1. one-at-a-time: vary each setting around configs/default.yaml, others fixed
2. grid over the five settings with the thinnest dev margins; counts how many combinations keep
   every scored dev fall and raise no false alert, and where the default sits in that region
Every setting tried is listed. Refuses to read anything but dev clips.
"""

import copy
import csv
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fall_events import config, detector, evaluate, labels  # noqa: E402
from fall_events.schema import read_poses  # noqa: E402

cfg0, sha = config.load()
man = [r for r in csv.DictReader(open(ROOT / "data" / "manifest.csv")) if r["split"] == "dev"]
CLIPS = [(m["clip_id"], read_poses(ROOT / "data" / m["clip_id"] / "poses.jsonl"),
          labels.read(ROOT / "data" / m["clip_id"] / "labels_events.csv"), float(m["duration_s"])) for m in man]


def score(cfg):
    rs = []
    for cid, frames, lab, dur in CLIPS:
        alerts = [e.alert_time_s for e in detector.run(frames, cfg) if e.alert]
        rs.append(evaluate.score_clip(cid, alerts, lab, dur, cfg["scoring"]))
    return evaluate.summarise(rs)


def with_(**kw):
    c = copy.deepcopy(cfg0)
    c["detector"].update(kw)
    return c


def fmt(s):
    fa = s["nonfall_false_alerts"] + s["unmatched_false_alerts"]
    return (f"{s['falls_detected']}/{s['falls_total']} | {fa} | {s['sit_false_alerts']}/{s['sit_total']} | "
            f"{s['delay_ground_median']} / {s['delay_ground_max']}")


SWEEP = {
    "v_fast": [1.5, 1.75, 2.0, 2.25, 2.5, 3.0],
    "v_very_fast": [3.0, 3.5, 4.0, 4.5, 5.0, 6.0],
    "drop_min": [0.5, 0.75, 1.0, 1.25, 1.5],
    "drop_deep": [1.5, 2.0, 2.5, 3.0, 3.5],
    "down_min_torso_deg": [45, 50, 60, 70, 80],
    "persist_s": [1.0, 1.5, 2.0, 2.5, 3.0],
    "down_share": [0.6, 0.7, 0.8, 0.9, 1.0],
    "recover_frac": [0.3, 0.4, 0.5, 0.6, 0.7],
    "speed_lag_s": [0.15, 0.25, 0.35, 0.5],
}
base = score(cfg0)
out = ["# Tuning on dev clips (Step 5)", "",
       f"Base config sha256 `{sha}`. Dev clips only ({len(CLIPS)}). Scored falls, false alerts (non-fall + unmatched), "
       "false alerts on sits, and delay after ground (median / max, s). Bold = the default value.", "",
       f"**Default:** {fmt(base)}", "", "## 1. One setting at a time", ""]
for k, vals in SWEEP.items():
    out += [f"**{k}** (default {cfg0['detector'][k]})", "", "| value | falls | false alerts | sit false alerts | delay med / max |",
            "|---|---|---|---|---|"]
    for v in vals:
        s = score(with_(**{k: v}))
        tag = f"**{v}**" if v == cfg0["detector"][k] else str(v)
        out.append(f"| {tag} | " + fmt(s) + " |")
    out.append("")

GRID = {"v_fast": [1.5, 2.0, 2.5], "v_very_fast": [3.5, 4.0, 4.5, 5.0], "drop_deep": [2.0, 2.5, 3.0],
        "persist_s": [1.5, 2.0, 2.5], "down_min_torso_deg": [50, 60, 70]}
keys = list(GRID)
ok, total = [], 0
for combo in itertools.product(*GRID.values()):
    total += 1
    s = score(with_(**dict(zip(keys, combo))))
    if s["falls_missed"] == 0 and s["nonfall_false_alerts"] + s["unmatched_false_alerts"] == 0:
        ok.append((combo, s["delay_ground_median"], s["delay_ground_max"]))
out += ["## 2. Grid over the five thinnest-margin settings", "",
        f"{total} combinations of " + ", ".join(f"`{k}` {v}" for k, v in GRID.items()) + ".", "",
        f"**{len(ok)} of {total}** keep every scored dev fall with no false alert.", ""]
for k_i, k in enumerate(keys):
    counts = {v: sum(1 for c, *_ in ok if c[k_i] == v) for v in GRID[k]}
    out.append(f"- `{k}`: passing combinations per value: " + ", ".join(
        f"{'**' + str(v) + '**' if v == cfg0['detector'][k] else v}: {n}" for v, n in counts.items()))
out += ["", "Selection rule (fixed before running this sweep): keep the default values, which were read off the dev "
        "measurements, if they pass and sit inside the passing region rather than at its edge; otherwise move to the "
        "passing value nearest the middle of the region. Any change is recorded here and in the config.", ""]
CHANGES = [
    ("2026-11-19", "down_min_torso_deg 60 -> 50",
     "first sweep (default 60): 45, 50 and 60 passed, 70 missed a fall, so 60 was the top edge of the passing "
     "range; moved to the middle value, 50. In the grid, 60 had 32 passing combinations and 50 had 24."),
]
out += ["## Changes made by the selection rule", "", "| date | change | why |", "|---|---|---|"]
out += [f"| {d} | {c} | {w} |" for d, c, w in CHANGES]
out += ["", "All other defaults sit inside their passing ranges and were kept. The narrowest range is `v_fast`: "
        "only 1.75-2.25 keeps every dev fall with no false alert (1.5 adds a false alert; 2.5 misses the slow "
        "backward fall in `cf_s1_fall_backward`). That is the setting most likely to fail on held-out clips.", ""]
(ROOT / "reports" / "tuning_dev.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
