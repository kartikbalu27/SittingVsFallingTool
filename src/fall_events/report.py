"""Event-level results for a split: the temporal tool vs. the single-frame pose rule and single-frame Jev,
on identical clips, scored by the same rules (evaluate.py)."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path

from . import analysis, baselines, detector, evaluate, freeze, gonogo
from . import config as cfgmod
from . import labels as lab
from .schema import read_poses


def method_alerts(cid: str, cfg: dict, data: Path) -> tuple[dict, list, dict]:
    frames = read_poses(data / cid / "poses.jsonl")
    extra = {"side": baselines.pose_sideways(frames, cfg), "jev_rows": []}
    t0 = time.perf_counter()
    events = detector.run(frames, cfg)
    secs = time.perf_counter() - t0
    out = {"Temporal tool": [e.alert_time_s for e in events if e.alert],
           "Pose rule (1 frame)": baselines.pose_rule_alerts(frames, cfg)}
    jp = data / cid / "jev.csv"
    if jp.exists():
        rows = baselines.read_jev(jp)
        extra["jev_rows"] = rows
        for c in cfg["baselines"]["jev_cutoffs"]:
            out[f"Jev >= {c} (1 frame)"] = baselines.jev_alerts(rows, c)
    return out, events, {"secs": secs, "frames": len(frames), **extra}


def _fmt_summary(name: str, s: dict) -> list[str]:
    return [s["falls_detected"], s["falls_total"], s["falls_missed"], s["nonfall_false_alerts"], s["nonfall_total"],
            s["sit_false_alerts"], s["sit_total"], s["unmatched_false_alerts"], s["false_alerts_per_hour"],
            s["delay_ground_median"], s["delay_ground_max"], s["delay_onset_median"]]


def evaluate_split(split: str, config_path: str | None, data: Path, write: bool = True) -> int:
    cfg, sha = cfgmod.load(config_path)
    freeze.check(split, sha)
    sc = cfg["scoring"]
    manifest = [r for r in csv.DictReader(open(data / "manifest.csv")) if r["split"] == split]
    per_clip, timing, frame_inputs = [], {"secs": 0.0, "frames": 0}, []
    for m in manifest:
        cid = m["clip_id"]
        alerts, events, t = method_alerts(cid, cfg, data)
        timing["secs"] += t["secs"]
        timing["frames"] += t["frames"]
        labels = lab.read(data / cid / "labels_events.csv")
        res = {name: evaluate.score_clip(cid, a, labels, float(m["duration_s"]), sc) for name, a in alerts.items()}
        per_clip.append((m, res, events))
        frame_inputs.append((cid, labels, float(m["duration_s"]), t["jev_rows"], t["side"], alerts["Temporal tool"]))
    methods = list(per_clip[0][1].keys()) if per_clip else []
    all_methods = sorted({k for _, r, _ in per_clip for k in r}, key=lambda k: (k != "Temporal tool", k))
    common = [m["clip_id"] for m, r, _ in per_clip if all(k in r for k in all_methods)]
    missing = [m["clip_id"] for m, r, _ in per_clip if m["clip_id"] not in common]
    summ = {k: evaluate.summarise([r[k] for m, r, _ in per_clip if m["clip_id"] in common]) for k in all_methods}

    rows = [("Falls detected / scored falls", lambda s: f"{s['falls_detected']} / {s['falls_total']}"),
            ("Missed falls", lambda s: s["falls_missed"]),
            ("False alerts / non-fall events", lambda s: f"{s['nonfall_false_alerts']} / {s['nonfall_total']}"),
            ("... on deliberate sits", lambda s: f"{s['sit_false_alerts']} / {s['sit_total']}"),
            ("Unmatched false alerts", lambda s: s["unmatched_false_alerts"]),
            ("False alerts per video-hour", lambda s: s["false_alerts_per_hour"]),
            ("Delay after ground, median / max (s)", lambda s: f"{s['delay_ground_median']} / {s['delay_ground_max']}"),
            ("Delay after onset, median (s)", lambda s: s["delay_onset_median"])]
    s0 = summ[all_methods[0]] if all_methods else {}
    lines = [f"# Event-level results: {split} clips", "",
             f"Config sha256 `{sha}`. Scoring rules: `docs/EVENT_DEFINITIONS.md`. "
             + ("**These are the clips the rule was tuned on, so they are not a test.**" if split == "dev" else ""), "",
             f"Compared on the {len(common)} clips that have results for every method "
             f"({s0.get('video_minutes')} min of video; {s0.get('falls_censored')} censored falls not scored)."
             + (f" Left out for lack of Jev answers: {', '.join(missing)}." if missing else ""), "",
             "| | " + " | ".join(all_methods) + " |", "|---|" + "---|" * len(all_methods)]
    for label, f in rows:
        lines.append(f"| {label} | " + " | ".join(str(f(summ[k])) for k in all_methods) + " |")
    event_ms = 1000 * timing["secs"] / max(timing["frames"], 1)
    common_clip = [pc for pc in per_clip if pc[0]["clip_id"] in common]
    results_by_method = {k: [r[k] for m, r, _ in common_clip] for k in all_methods}
    cut = cfg["baselines"]["jev_cutoffs"]
    v = gonogo.verdicts(results_by_method, summ, cut)
    gtitle = "## Go / no-go (docs/THRESHOLDS.md)" if split == "heldout" else \
        "## Go / no-go limits applied to dev (for information only: the decision uses held-out clips)"
    lines += ["", gtitle, ""] + gonogo.to_markdown(v)
    lines += ["", "## Results by condition", "", "Counts are hits / falls, or false alerts / non-fall events.", ""] + \
        analysis.by_condition(common_clip, all_methods)
    jms = [k for k in all_methods if k.startswith("Jev")]
    lines += ["", "## Would handing the tool's mistakes to Jev have helped? (Jitkrittum et al.)", "",
              "A hand-off only helps where the second model is right when the first is wrong.", ""] + \
        analysis.handoff_check(common_clip, jms)
    lines += ["", "## Runtime (this machine)", ""] + analysis.runtime(data, [m["clip_id"] for m, _, _ in per_clip], event_ms)
    lines += ["", "## Exact configuration", "", f"`configs/default.yaml` sha256 `{sha}`"
              + (f" (frozen: {'matches' if freeze.frozen_sha() == sha else 'DOES NOT MATCH'} `configs/FROZEN.sha256`)" if freeze.frozen_sha() else " (not yet frozen)"),
              "", "```yaml", (data.parent / "configs" / "default.yaml").read_text().strip(), "```"]
    lines += ["",
              "## The two Week 3 failure cases (reported separately; not used to claim a win)", "",
              "| clip | event | " + " | ".join(all_methods) + " |", "|---|---|" + "---|" * len(all_methods)]
    for m, res, _ in per_clip:
        for name in [k for k in all_methods if k in res][:1]:
            r = res[name]
            for kind, items in (("fall", r.falls), ("non-fall", r.nonfalls)):
                for i, it in enumerate(items):
                    if not it["known_failure"]:
                        continue
                    cells = []
                    for k in all_methods:
                        if k not in res:
                            cells.append("n/a")
                            continue
                        it2 = (res[k].falls if kind == "fall" else res[k].nonfalls)[i]
                        cells.append((("hit %.2f s" % it2["delay_ground"]) if it2["detected"] else "MISS") if kind == "fall"
                                     else ("FALSE ALERT" if it2["false_alert"] else "no alert"))
                    lines.append(f"| {m['clip_id']} | {it.get('label', 'fall')} | " + " | ".join(cells) + " |")
    lines += ["", "## Per clip", "", "Falls: `hit <delay after ground>` or `MISS`; non-falls: `FA` = false alert. "
              "`+u` = unmatched false alerts.", "",
              "| clip | events | " + " | ".join(all_methods) + " |", "|---|---|" + "---|" * len(all_methods)]
    for m, res, events in per_clip:
        any_r = next(iter(res.values()))
        evs = [("fall" + (" (short tail)" if f["short_tail"] else "")) for f in any_r.falls] + \
              [f"fall (censored)" for _ in any_r.censored] + [n["label"] for n in any_r.nonfalls]
        cells = []
        for k in all_methods:
            if k not in res:
                cells.append("n/a")
                continue
            r = res[k]
            parts = [("hit %.2f" % f["delay_ground"]) if f["detected"] else "MISS" for f in r.falls]
            parts += ["FA" if n["false_alert"] else "ok" for n in r.nonfalls]
            u = len(r.unmatched_alerts)
            cells.append(", ".join(parts) + (f" +{u}u" if u else "") if parts or u else "-")
        lines.append(f"| {m['clip_id']} | {', '.join(evs) or 'none'} | " + " | ".join(cells) + " |")
    lines += ["", "## Appendix: frame-level accuracy (supplementary)", "",
              "At each 0.5 s Jev sample: truth is 'fallen' from a fall's `ground` onward; samples between onset and "
              "ground are skipped. The tool counts as 'fallen' once it has alerted, so its causal wait costs it here; "
              "this is why event-level results are the main measure.", ""] + \
        analysis.frame_level([fi for fi in frame_inputs if fi[0] in common], cut)
    text = "\n".join(lines) + "\n"
    print(text)
    if write:
        out = data.parent / "reports" / f"{split}.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        (data.parent / "reports" / f"{split}_summary.json").write_text(
            json.dumps({"config_sha256": sha, "frozen_sha256": freeze.frozen_sha(), "clips": common, "left_out": missing,
                        "methods": summ, "go_no_go": {str(c): d["verdict"] for c, d in v["per_cutoff"].items()}},
                       indent=2) + "\n")
        print(f"wrote {out}")
    return 0
