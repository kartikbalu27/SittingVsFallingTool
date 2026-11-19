"""Supporting tables for the report: results by condition, the Jitkrittum hand-off check, frame-level
accuracy (supplementary) and runtime. All offline, from the same scored results."""

from __future__ import annotations

import csv
import json
import statistics
from pathlib import Path

TOOL = "Temporal tool"


def by_condition(per_clip: list, methods: list[str]) -> list[str]:
    """per_clip: [(manifest_row, {method: ClipResult}, events)]."""
    groups: dict[tuple[str, str], dict] = {}

    def add(kind, cond, method, ok):
        g = groups.setdefault((kind, cond), {m: [0, 0] for m in methods})
        g[method][0] += ok
        g[method][1] += 1

    for m, res, _ in per_clip:
        for method in methods:
            if method not in res:
                continue
            r = res[method]
            for f in r.falls:
                for cond in (f"occlusion: {f['occluded']}", f"source: {m['source']}", f"view: {m['view']}",
                             f"lighting: {m['lighting']}", "tail: short" if f["short_tail"] else "tail: full"):
                    add("falls detected", cond, method, f["detected"])
            for n in r.nonfalls:
                for cond in (f"type: {n['label']}", f"source: {m['source']}", f"view: {m['view']}"):
                    add("non-falls with a false alert", cond, method, n["false_alert"])
    lines = ["| | condition | " + " | ".join(methods) + " |", "|---|---|" + "---|" * len(methods)]
    for (kind, cond), g in sorted(groups.items()):
        lines.append(f"| {kind} | {cond} | " + " | ".join(f"{a}/{b}" for a, b in (g[m] for m in methods)) + " |")
    return lines


def handoff_check(per_clip: list, jev_methods: list[str]) -> list[str]:
    """Jitkrittum et al.: handing a case to a second model helps only where it is more likely to be right.
    For every event the tool got wrong, was single-frame Jev right?"""
    rows = []
    for m, res, _ in per_clip:
        if TOOL not in res:
            continue
        r = res[TOOL]
        for i, f in enumerate(r.falls):
            if not f["detected"]:
                rows.append((m["clip_id"], "missed fall", [res[j].falls[i]["detected"] if j in res else None for j in jev_methods]))
        for i, n in enumerate(r.nonfalls):
            if n["false_alert"]:
                rows.append((m["clip_id"], f"false alert on {n['label']}",
                             [(not res[j].nonfalls[i]["false_alert"]) if j in res else None for j in jev_methods]))
        for a in r.unmatched_alerts:
            rows.append((m["clip_id"], f"unmatched alert {a:.2f} s",
                         [(a not in res[j].unmatched_alerts) if j in res else None for j in jev_methods]))
    if not rows:
        return ["The tool made no mistakes on these clips, so there is nothing a hand-off to Jev could fix."]
    word = {True: "Jev right", False: "Jev also wrong", None: "n/a"}
    lines = ["| clip | tool mistake | " + " | ".join(jev_methods) + " |", "|---|---|" + "---|" * len(jev_methods)]
    lines += [f"| {c} | {k} | " + " | ".join(word[x] for x in v) + " |" for c, k, v in rows]
    for j_i, j in enumerate(jev_methods):
        fixed = sum(1 for _, _, v in rows if v[j_i])
        lines.append(f"\n{j}: right on **{fixed} of {len(rows)}** of the tool's mistakes.")
    return lines


def frame_level(per_clip_frames: list, cutoffs: list[float]) -> list[str]:
    """Supplementary. Truth at each 0.5 s Jev sample: 'fallen' from a fall's `ground` to the clip end; 'not fallen'
    outside every fall's [onset, end]; samples between onset and ground, and in unclear windows, are skipped.
    Tool state = an alert has been raised at or before t (the tool is causal, so it lags)."""
    tallies: dict[str, list[int]] = {}
    for cid, labels, duration, jev_rows, side, tool_alerts in per_clip_frames:
        for t, p in jev_rows:
            truth = None
            skip = False
            for e in labels:
                if e.label == "fall":
                    if e.onset <= t < e.ground:
                        skip = True
                    elif t >= e.ground:
                        truth = True
                elif e.label in ("unclear", "fall_recovered") and e.start is not None and e.start <= t <= (e.end or duration):
                    skip = True
            if skip:
                continue
            truth = bool(truth)
            preds = {f"Jev >= {c}": (p is not None and p >= c) for c in cutoffs}
            near = min(side, key=lambda x: abs(x[0] - t)) if side else (t, False)
            preds["Pose rule (1 frame)"] = near[1]
            preds[TOOL] = any(a <= t + 1e-9 for a in tool_alerts)
            for k, v in preds.items():
                tl = tallies.setdefault(k, [0, 0])
                tl[0] += v == truth
                tl[1] += 1
    order = [TOOL] + [k for k in tallies if k != TOOL]
    return ["| method | frames right / scored | accuracy |", "|---|---|---|"] + [
        f"| {k} | {tallies[k][0]} / {tallies[k][1]} | {100 * tallies[k][0] / tallies[k][1]:.0f}% |" for k in order if k in tallies]


def runtime(data: Path, clip_ids: list[str], event_ms: float) -> list[str]:
    fps, jlat, jcost, model = [], [], 0.0, None
    for cid in clip_ids:
        m = data / cid / "poses.jsonl.meta.json"
        if m.exists():
            d = json.loads(m.read_text())
            if d.get("pose_fps_steady"):
                fps.append(d["pose_fps_steady"])
            model = model or d
        j = data / cid / "jev.csv"
        if j.exists():
            for r in csv.DictReader(open(j)):
                if r["latency_s"]:
                    jlat.append(float(r["latency_s"]))
                if r["cost_usd"]:
                    jcost += float(r["cost_usd"])
    lines = ["| | |", "|---|---|"]
    if model:
        lines.append(f"| Machine | {model.get('machine')}, {model.get('platform')}; pose on `{model.get('device')}` |")
        lines.append(f"| Pose model | {model.get('model')} (sha256 {model.get('model_sha256', '')[:12]}...), tracker "
                     f"{model.get('tracker')}, imgsz {model.get('imgsz')}, conf {model.get('conf')}; ultralytics "
                     f"{model.get('ultralytics')}, torch {model.get('torch')} |")
    if fps:
        lines.append(f"| Pose extraction, steady | median {statistics.median(fps):.1f} frames/s "
                     f"(range {min(fps):.1f}-{max(fps):.1f}) over {len(fps)} clips |")
    lines.append(f"| Temporal rule (event logic) | {event_ms:.3f} ms per frame |")
    if jlat:
        lines.append(f"| Jev per call | median {statistics.median(jlat):.2f} s (max {max(jlat):.2f} s); "
                     f"total cost ${jcost:.4f} for {len(jlat)} calls |")
    return lines
