"""Builds the event-level results for a split (the tool now; the baselines join in Step 6)."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

from . import config as cfgmod
from . import detector, evaluate
from . import labels as lab
from .schema import read_poses

HELD_OUT_GUARD = {"dev"}  # widened to heldout only after the freeze (Step 7)


def tool_alerts(cid: str, cfg: dict, data: Path) -> tuple[list[float], list, float, int]:
    frames = read_poses(data / cid / "poses.jsonl")
    t0 = time.perf_counter()
    events = detector.run(frames, cfg)
    return [e.alert_time_s for e in events if e.alert], events, time.perf_counter() - t0, len(frames)


def evaluate_split(split: str, config_path: str | None, data: Path, write: bool = True) -> int:
    if split not in HELD_OUT_GUARD:
        raise SystemExit(f"--split {split}: not allowed before the freeze (Step 7)")
    cfg, sha = cfgmod.load(config_path)
    sc = cfg["scoring"]
    manifest = [r for r in csv.DictReader(open(data / "manifest.csv")) if r["split"] == split]
    results, per_clip, secs, nframes = [], [], 0.0, 0
    for m in manifest:
        cid = m["clip_id"]
        alerts, events, s, n = tool_alerts(cid, cfg, data)
        secs, nframes = secs + s, nframes + n
        r = evaluate.score_clip(cid, alerts, lab.read(data / cid / "labels_events.csv"), float(m["duration_s"]), sc)
        results.append(r)
        per_clip.append((m, r, events))
    summ = evaluate.summarise(results)
    lines = [f"# Event-level results: {split} clips", "",
             f"Config sha256 `{sha}`. Tool only (comparisons are added in Step 6). "
             f"These are the clips the rule was tuned on, so they are not a test.", "",
             "| | Temporal tool |", "|---|---|",
             f"| Falls detected / scored falls | {summ['falls_detected']} / {summ['falls_total']} |",
             f"| Missed falls | {summ['falls_missed']} |",
             f"| Censored falls (not scored) | {summ['falls_censored']} |",
             f"| False alerts / non-fall events | {summ['nonfall_false_alerts']} / {summ['nonfall_total']} |",
             f"| ... of which on deliberate sits | {summ['sit_false_alerts']} / {summ['sit_total']} |",
             f"| Unmatched false alerts | {summ['unmatched_false_alerts']} |",
             f"| False alerts per video-hour | {summ['false_alerts_per_hour']} (from {summ['video_minutes']} min of video) |",
             f"| Delay after ground: median / max (s) | {summ['delay_ground_median']} / {summ['delay_ground_max']} |",
             f"| Delay after onset: median (s) | {summ['delay_onset_median']} |",
             f"| Event logic speed | {1000 * secs / max(nframes, 1):.2f} ms per frame |", "",
             "## Per clip", "",
             "| clip | falls | non-falls | unmatched alerts | tool events |", "|---|---|---|---|---|"]
    for m, r, events in per_clip:
        fl = ", ".join(("hit %.2f s%s" % (f["delay_ground"], " (short tail)" if f["short_tail"] else "")) if f["detected"]
                       else "MISS" for f in r.falls) + (f" + {len(r.censored)} censored" if r.censored else "")
        nf = ", ".join(f"{n['label']}: {'FALSE ALERT' if n['false_alert'] else 'ok'}" for n in r.nonfalls)
        ev = "; ".join(f"{e.event_type}{' ALERT %.2f s' % e.alert_time_s if e.alert else ''}" for e in events) or "-"
        lines.append(f"| {m['clip_id']} | {fl or '-'} | {nf or '-'} | {', '.join('%.2f' % a for a in r.unmatched_alerts) or '-'} | {ev} |")
    text = "\n".join(lines) + "\n"
    print(text)
    if write:
        out = data.parent / "reports" / f"{split}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        (data.parent / "reports" / f"{split}_summary.json").write_text(json.dumps({"config_sha256": sha, **summ}, indent=2) + "\n")
        print(f"wrote {out}")
    return 0
