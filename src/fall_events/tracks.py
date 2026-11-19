"""Causal track cleaning: turns raw per-frame detections into stable "logical" person tracks.

Per frame, using only this frame and the past:
  1. drop boxes below det_min_conf
  2. merge duplicates: two boxes overlapping by more than dup_overlap of the smaller box are one
     person; keep the one already linked to a logical track (else the higher-confidence one)
  3. link each remaining raw track ID to a logical track. A raw ID seen before keeps its logical
     track. A new raw ID (or a box with no ID) is *stitched* onto a logical track that was last
     seen within stitch_gap_s, close by (centre distance <= stitch_dist_h x the track's recent
     standing height, i.e. its tallest box in the last ref_window_s), and isn't already taken
     this frame. Otherwise it starts a new logical track.
A logical track not seen in a frame simply has no observation for it (the detector decides
what a gap means). Every stitch is recorded so the evidence can show which raw IDs were joined.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .schema import Frame, Person


@dataclass
class Logical:
    lid: int
    raw_ids: list = field(default_factory=list)
    last_t: float = 0.0
    last_center: tuple[float, float] = (0.0, 0.0)
    heights: list = field(default_factory=list)   # (t, box height) over the last ref_window_s
    stitches: list = field(default_factory=list)  # (t, raw_id joined)

    def ref_h(self) -> float:
        return max((h for _, h in self.heights), default=0.0)


def _overlap_of_smaller(a: Person, b: Person) -> float:
    ax1, ay1, ax2, ay2 = a.bbox
    bx1, by1, bx2, by2 = b.bbox
    iw, ih = max(0.0, min(ax2, bx2) - max(ax1, bx1)), max(0.0, min(ay2, by2) - max(ay1, by1))
    smaller = min((ax2 - ax1) * (ay2 - ay1), (bx2 - bx1) * (by2 - by1))
    return iw * ih / smaller if smaller > 0 else 0.0


def _center(p: Person) -> tuple[float, float]:
    x1, y1, x2, y2 = p.bbox
    return (x1 + x2) / 2, (y1 + y2) / 2


class Tracker:
    def __init__(self, cfg: dict):
        d = cfg["detector"]
        self.det_min = d["det_min_conf"]
        self.dup = d["dup_overlap"]
        self.gap = d["stitch_gap_s"]
        self.dist = d["stitch_dist_h"]
        self.ref_window = d["ref_window_s"]
        self.logical: dict[int, Logical] = {}
        self.raw_to_lid: dict = {}
        self._next = 1

    def _linked(self, p: Person) -> bool:
        return p.track_id is not None and p.track_id in self.raw_to_lid

    def step(self, frame: Frame) -> dict[int, Person]:
        """Returns {logical_id: person} for this frame."""
        ps = [p for p in frame.persons if p.confidence >= self.det_min]
        # duplicates: prefer an already-linked box, then higher confidence
        ps.sort(key=lambda p: (self._linked(p), p.confidence), reverse=True)
        kept: list[Person] = []
        for p in ps:
            if all(_overlap_of_smaller(p, k) <= self.dup for k in kept):
                kept.append(p)
        out: dict[int, Person] = {}
        new = []
        for p in kept:
            if self._linked(p) and self.raw_to_lid[p.track_id] not in out:
                out[self.raw_to_lid[p.track_id]] = p
            else:
                new.append(p)
        for p in new:
            cx, cy = _center(p)
            best, best_d = None, None
            for lg in self.logical.values():
                if lg.lid in out or frame.t - lg.last_t > self.gap:
                    continue
                ref = max(lg.ref_h(), p.bbox[3] - p.bbox[1])
                d = ((cx - lg.last_center[0]) ** 2 + (cy - lg.last_center[1]) ** 2) ** 0.5
                if d <= self.dist * ref and (best_d is None or d < best_d):
                    best, best_d = lg, d
            if best is None:
                best = Logical(self._next)
                self.logical[best.lid] = best
                self._next += 1
            elif p.track_id is not None and p.track_id not in best.raw_ids:
                best.stitches.append((frame.t, p.track_id))
            if p.track_id is not None:
                self.raw_to_lid[p.track_id] = best.lid
                if p.track_id not in best.raw_ids:
                    best.raw_ids.append(p.track_id)
            out[best.lid] = p
        for lid, p in out.items():
            lg = self.logical[lid]
            lg.last_t, lg.last_center = frame.t, _center(p)
            lg.heights = [(t, h) for t, h in lg.heights if frame.t - t <= self.ref_window]
            lg.heights.append((frame.t, p.bbox[3] - p.bbox[1]))
        return out
