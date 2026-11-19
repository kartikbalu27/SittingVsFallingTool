"""Event-level scoring, the same for every method (tool, pose rule, Jev).

A method's output for a clip is just its list of alert times. Rules (docs/EVENT_DEFINITIONS.md):
  * a fall is detected by the first alert in [onset - onset_slack_s, min(ground + d_max_s, clip end)];
    no alert there is a miss (an alert after the window is also listed as late)
  * falls with less than min_tail_s of video after `ground` are censored (not scored)
  * a non-fall event draws a false alert if any alert lands in [start, end + nonfall_tail_s]
  * alerts in an `unclear`/`fall_recovered` window are neither credited nor charged
  * any other alert is an unmatched false alert
  * delay = alert - ground (main) and alert - onset
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from .labels import Event as Label


@dataclass
class ClipResult:
    clip_id: str
    duration: float
    falls: list = field(default_factory=list)       # dicts per scored fall
    censored: list = field(default_factory=list)
    nonfalls: list = field(default_factory=list)    # dicts per non-fall event
    unmatched_alerts: list = field(default_factory=list)
    ignored_alerts: list = field(default_factory=list)
    known_failure: list = field(default_factory=list)


def score_clip(clip_id: str, alerts: list[float], labels: list[Label], duration: float, sc: dict) -> ClipResult:
    alerts = sorted(alerts)
    used: set[int] = set()
    r = ClipResult(clip_id, duration)
    for ev in labels:
        if ev.label != "fall":
            continue
        tail = duration - ev.ground
        item = {"clip": clip_id, "onset": ev.onset, "ground": ev.ground, "occluded": ev.occluded,
                "known_failure": ev.known_failure, "short_tail": tail < sc["d_max_s"]}
        if tail < sc["min_tail_s"]:
            r.censored.append({**item, "tail_s": round(tail, 2)})
            # alerts near a censored fall are not charged as false alerts
            used.update(i for i, a in enumerate(alerts) if ev.onset - sc["onset_slack_s"] <= a <= duration)
            continue
        lo, hi = ev.onset - sc["onset_slack_s"], min(ev.ground + sc["d_max_s"], duration)
        hits = [i for i, a in enumerate(alerts) if lo <= a <= hi]
        late = [a for a in alerts if a > hi]
        if hits:
            a = alerts[hits[0]]
            used.update(hits)
            item.update(detected=True, alert=a, delay_ground=round(a - ev.ground, 3), delay_onset=round(a - ev.onset, 3))
        else:
            item.update(detected=False, alert=None, late_alert=late[0] if late else None)
            if late:
                used.add(alerts.index(late[0]))
        r.falls.append(item)
    for ev in labels:
        if ev.label in ("unclear", "fall_recovered"):
            lo = ev.start if ev.start is not None else ev.onset
            hi = ev.end if ev.end is not None else duration
            ign = [i for i, a in enumerate(alerts) if lo <= a <= hi and i not in used]
            used.update(ign)
            r.ignored_alerts += [alerts[i] for i in ign]
    for ev in labels:
        if ev.kind != "nonfall":
            continue
        hi = ev.end + sc["nonfall_tail_s"]
        hits = [i for i, a in enumerate(alerts) if ev.start <= a <= hi and i not in used]
        used.update(hits)
        r.nonfalls.append({"clip": clip_id, "label": ev.label, "start": ev.start, "occluded": ev.occluded,
                           "known_failure": ev.known_failure, "false_alert": bool(hits),
                           "alert": alerts[hits[0]] if hits else None})
    r.unmatched_alerts = [a for i, a in enumerate(alerts) if i not in used]
    return r


def summarise(results: list[ClipResult]) -> dict:
    falls = [f for r in results for f in r.falls]
    nonfalls = [n for r in results for n in r.nonfalls]
    det = [f for f in falls if f["detected"]]
    fa_nonfall = [n for n in nonfalls if n["false_alert"]]
    unmatched = sum(len(r.unmatched_alerts) for r in results)
    hours = sum(r.duration for r in results) / 3600
    dg = [f["delay_ground"] for f in det]
    do = [f["delay_onset"] for f in det]
    return {
        "falls_detected": len(det), "falls_total": len(falls), "falls_missed": len(falls) - len(det),
        "falls_censored": sum(len(r.censored) for r in results),
        "nonfall_false_alerts": len(fa_nonfall), "nonfall_total": len(nonfalls),
        "unmatched_false_alerts": unmatched,
        "false_alerts_per_hour": round((len(fa_nonfall) + unmatched) / hours, 1) if hours else None,
        "video_minutes": round(hours * 60, 2),
        "delay_ground_median": round(statistics.median(dg), 2) if dg else None,
        "delay_ground_max": round(max(dg), 2) if dg else None,
        "delay_onset_median": round(statistics.median(do), 2) if do else None,
        "sit_false_alerts": sum(1 for n in nonfalls if n["label"] == "sit" and n["false_alert"]),
        "sit_total": sum(1 for n in nonfalls if n["label"] == "sit"),
    }
