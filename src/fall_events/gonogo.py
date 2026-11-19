"""The go / no-go check from docs/THRESHOLDS.md, computed from held-out results (one verdict per Jev cut-off).

Limits: 1 no missed plain-view falls; 2 at most 1 missed partly-hidden fall; 3 no more missed falls than
Jev at P(yes) >= 0.5; 4 every detected fall alerted within d_max after ground (later = a miss, already
enforced by the scoring window); 5 median delay <= 3.0 s; 6 strictly fewer false alerts on deliberate sits
than the pose rule and than Jev at the given cut-off. Against a comparison method with zero sit false
alerts, limit 6 "can't be shown" (inconclusive) unless the tool itself has some (then it fails).
"""

from __future__ import annotations

TOOL, POSE = "Temporal tool", "Pose rule (1 frame)"
MEDIAN_DELAY_MAX = 3.0
HIDDEN_MISS_MAX = 1


def jev(c: float) -> str:
    return f"Jev >= {c} (1 frame)"


def verdicts(results: dict, summ: dict, cutoffs: list[float]) -> dict:
    """results: method -> list[ClipResult]; summ: method -> summary dict."""
    tool_falls = [f for r in results[TOOL] for f in r.falls]
    plain_miss = sum(1 for f in tool_falls if not f["detected"] and f["occluded"] == "none")
    hidden_miss = sum(1 for f in tool_falls if not f["detected"] and f["occluded"] != "none")
    t = summ[TOOL]
    base = [
        ("1", "Missed falls in plain view = 0", plain_miss, plain_miss == 0),
        ("2", f"Missed partly hidden falls <= {HIDDEN_MISS_MAX}", hidden_miss, hidden_miss <= HIDDEN_MISS_MAX),
    ]
    j05 = summ.get(jev(0.5))
    if j05 is not None:
        base.append(("3", "Missed falls <= Jev at 0.5", f"{t['falls_missed']} vs {j05['falls_missed']}",
                     t["falls_missed"] <= j05["falls_missed"]))
    else:
        base.append(("3", "Missed falls <= Jev at 0.5", "no Jev results", None))
    base.append(("4", "Each detected fall alerted within d_max of ground (late = miss)",
                 f"max {t['delay_ground_max']} s", True))
    med = t["delay_ground_median"]
    base.append(("5", f"Median delay <= {MEDIAN_DELAY_MAX} s", med, med is not None and med <= MEDIAN_DELAY_MAX))
    out = {"limits_1_5": base, "per_cutoff": {}}
    for c in cutoffs:
        rows, can_show = [], []
        for name in (POSE, jev(c)):
            if name not in summ:
                rows.append((name, "no results", None))
                continue
            tool_fa, other_fa = t["sit_false_alerts"], summ[name]["sit_false_alerts"]
            if other_fa == 0:
                ok = None if tool_fa == 0 else False
            else:
                ok = tool_fa < other_fa
            rows.append((name, f"tool {tool_fa} vs {other_fa} (of {t['sit_total']} sits)", ok))
        base_ok = all(x[3] for x in base if x[3] is not None) and all(x[3] is not None for x in base)
        l6 = [ok for _, _, ok in rows]
        if not base_ok or any(ok is False for ok in l6):
            verdict = "NO-GO"
        elif any(ok is None for ok in l6):
            verdict = "INCONCLUSIVE"
        else:
            verdict = "GO (not validated)"
        out["per_cutoff"][c] = {"limit_6": rows, "verdict": verdict}
    return out


def to_markdown(v: dict) -> list[str]:
    mark = {True: "met", False: "**NOT met**", None: "can't be shown"}
    lines = ["| # | Limit | Result | |", "|---|---|---|---|"]
    lines += [f"| {n} | {name} | {val} | {mark[ok]} |" for n, name, val, ok in v["limits_1_5"]]
    lines += ["", "| Jev cut-off | Limit 6 vs pose rule | Limit 6 vs Jev | **Verdict** |", "|---|---|---|---|"]
    for c, d in v["per_cutoff"].items():
        (n1, v1, o1), (n2, v2, o2) = d["limit_6"]
        lines.append(f"| {c} | {v1}: {mark[o1]} | {v2}: {mark[o2]} | **{d['verdict']}** |")
    return lines
