"""Pose data-quality summary: how much of each clip the tool can actually see.

Offline (numpy only). For each clip's poses.jsonl it counts, per frame:
  - no person detected
  - more than one box at once, and how many of those are *duplicates* of one person
    (two boxes overlapping by more than `dup_overlap` of the smaller box)
  - the main person (highest-confidence box) missing torso keypoints (no shoulder or no hip)
    or head keypoints (no nose, eye or ear), at kp_min_conf
  - person boxes with no track ID
and per clip: distinct track IDs, ID changes (the main person's ID differs from the last frame
that had one), the longest run of frames with nobody, and pose speed from the meta file.
For each labelled fall it also reports how much of [onset, ground + persist_s] had torso
keypoints, because that window is what the alert rule depends on.
"""

from __future__ import annotations

import json
from pathlib import Path

from .schema import Frame, Person, read_poses

HEAD = (0, 1, 2, 3, 4)
SHOULDERS, HIPS = (5, 6), (11, 12)


def _overlap_of_smaller(a: Person, b: Person) -> float:
    ax1, ay1, ax2, ay2 = a.bbox
    bx1, by1, bx2, by2 = b.bbox
    iw, ih = max(0.0, min(ax2, bx2) - max(ax1, bx1)), max(0.0, min(ay2, by2) - max(ay1, by1))
    smaller = min((ax2 - ax1) * (ay2 - ay1), (bx2 - bx1) * (by2 - by1))
    return iw * ih / smaller if smaller > 0 else 0.0


def _has(p: Person, idx: tuple[int, ...], kp_min: float) -> bool:
    return p.keypoints is not None and any(p.keypoints[i][2] >= kp_min for i in idx)


def torso_ok(p: Person, kp_min: float) -> bool:
    return _has(p, SHOULDERS, kp_min) and _has(p, HIPS, kp_min)


def summarise(frames: list[Frame], kp_min: float, det_min: float, dup_overlap: float,
              falls: list[tuple[float, float]] = (), persist_s: float = 2.0) -> dict:
    n = len(frames)
    no_person = multi = dup = no_torso = no_head = no_id = 0
    ids, id_changes, last_id = set(), 0, None
    run = longest_gap = 0
    torso_by_t = []
    for f in frames:
        ps = [p for p in f.persons if p.confidence >= det_min]
        if not ps:
            no_person += 1
            run += 1
            longest_gap = max(longest_gap, run)
            torso_by_t.append((f.t, False))
            continue
        run = 0
        if len(ps) > 1:
            multi += 1
            if any(_overlap_of_smaller(a, b) > dup_overlap for i, a in enumerate(ps) for b in ps[i + 1:]):
                dup += 1
        no_id += sum(p.track_id is None for p in ps)
        ids.update(p.track_id for p in ps if p.track_id is not None)
        main = max(ps, key=lambda p: p.confidence)
        if main.track_id is not None:
            if last_id is not None and main.track_id != last_id:
                id_changes += 1
            last_id = main.track_id
        ok = torso_ok(main, kp_min)
        no_torso += not ok
        no_head += not _has(main, HEAD, kp_min)
        torso_by_t.append((f.t, ok))
    dt = (frames[-1].t - frames[0].t) / (n - 1) if n > 1 else 0.0
    fall_cov = []
    for onset, ground in falls:
        win = [ok for t, ok in torso_by_t if onset <= t <= ground + persist_s]
        fall_cov.append(round(sum(win) / len(win), 2) if win else None)
    return {"frames": n, "no_person": no_person, "multi_box": multi, "duplicate_boxes": dup,
            "main_no_torso": no_torso, "main_no_head": no_head, "boxes_no_id": no_id,
            "track_ids": sorted(ids), "id_changes": id_changes,
            "longest_gap_s": round(longest_gap * dt, 2), "fall_window_torso": fall_cov}


def meta_speed(poses_path: Path) -> dict:
    m = Path(str(poses_path) + ".meta.json")
    if not m.exists():
        return {}
    d = json.loads(m.read_text())
    return {"device": d.get("device"), "fps_steady": d.get("pose_fps_steady"),
            "fps_overall": d.get("pose_fps_overall", d.get("pose_fps"))}


def summarise_file(path: Path, **kw) -> dict:
    return summarise(read_poses(path), **kw)
