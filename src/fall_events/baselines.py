"""The two single-frame comparison methods, turned into alert times the same way the tool's are scored.

* Pose rule (stands in for the team's "body went from upright to sideways" trigger): a person box is
  "sideways" when its width/height >= pose_rule_aspect or its torso is >= pose_rule_torso_deg from
  vertical. It alerts on the first sideways frame of a raw track, and re-arms only after the track has
  been not-sideways for REARM_S (so one lying period is one alert, which is generous to the rule).
* Single-frame Jev: alerts at the first 0.5 s sample with P(yes) >= cutoff, re-arming after a sample
  below the cutoff. Failed calls count as "no alert" at that sample.
Both are causal: an alert at time t uses only that frame (and the re-arm state from earlier frames).
"""

from __future__ import annotations

import csv
from pathlib import Path

from .features import observe
from .schema import Frame

REARM_S = 1.0


def pose_rule_alerts(frames: list[Frame], cfg: dict) -> list[float]:
    d, b = cfg["detector"], cfg["baselines"]
    armed: dict = {}
    calm_since: dict = {}
    out = []
    for f in frames:
        for p in f.persons:
            if p.confidence < d["det_min_conf"]:
                continue
            o = observe(f.t, p, d["kp_min_conf"])
            side = o.aspect >= b["pose_rule_aspect"] or (o.torso_deg is not None and o.torso_deg >= b["pose_rule_torso_deg"])
            key = p.track_id if p.track_id is not None else ("noid", round(o.box[0], -2))
            if side:
                if armed.get(key, True):
                    out.append(f.t)
                    armed[key] = False
                calm_since.pop(key, None)
            else:
                calm_since.setdefault(key, f.t)
                if f.t - calm_since[key] >= REARM_S:
                    armed[key] = True
    return sorted(out)


def read_jev(path: Path) -> list[tuple[float, float | None]]:
    rows = []
    for r in csv.DictReader(open(path)):
        rows.append((float(r["time_s"]), float(r["p_yes"]) if r["p_yes"] not in ("", None) else None))
    return rows


def jev_alerts(rows: list[tuple[float, float | None]], cutoff: float) -> list[float]:
    out, armed = [], True
    for t, p in rows:
        if p is None:
            continue
        if p >= cutoff:
            if armed:
                out.append(t)
                armed = False
        else:
            armed = True
    return out


def pose_sideways(frames: list[Frame], cfg: dict) -> list[tuple[float, bool]]:
    """Per frame: is any person box 'sideways' (the pose rule's single-frame state)? For the frame-level appendix."""
    d, b = cfg["detector"], cfg["baselines"]
    out = []
    for f in frames:
        side = False
        for p in f.persons:
            if p.confidence < d["det_min_conf"]:
                continue
            o = observe(f.t, p, d["kp_min_conf"])
            side = side or o.aspect >= b["pose_rule_aspect"] or (o.torso_deg is not None and o.torso_deg >= b["pose_rule_torso_deg"])
        out.append((f.t, side))
    return out
