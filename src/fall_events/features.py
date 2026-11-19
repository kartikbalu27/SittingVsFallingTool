"""Per-observation body measurements. All in image pixels (y grows downward); the detector
normalises them by the person's body scale. Every value is None when its keypoints are missing.

  head_y   mean y of the visible head points (nose, eyes, ears); falls back to the box top
  sh, hip  mid-points of the visible shoulders / hips
  torso_len  shoulder-mid to hip-mid distance
  torso_deg  angle of the shoulder->hip line from vertical (0 = upright, 90 = horizontal)
  torso_rise (hip_y - shoulder_y): positive when the shoulders are above the hips
  aspect   box width / height
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .schema import Person

HEAD, SHOULDERS, HIPS = (0, 1, 2, 3, 4), (5, 6), (11, 12)


@dataclass
class Obs:
    t: float
    box: tuple[float, float, float, float]
    conf: float
    raw_id: int | None
    head_y: float
    head_src: str            # "kp" or "box"
    sh: tuple[float, float] | None
    hip: tuple[float, float] | None
    torso_len: float | None
    torso_deg: float | None
    torso_rise: float | None
    aspect: float

    @property
    def h(self) -> float:
        return self.box[3] - self.box[1]


def _mid(p: Person, idx, kp_min) -> tuple[float, float] | None:
    pts = [p.keypoints[i] for i in idx if p.keypoints and p.keypoints[i][2] >= kp_min]
    if not pts:
        return None
    return sum(x for x, _, _ in pts) / len(pts), sum(y for _, y, _ in pts) / len(pts)


def observe(t: float, p: Person, kp_min: float) -> Obs:
    x1, y1, x2, y2 = p.bbox
    head = _mid(p, HEAD, kp_min)
    sh, hip = _mid(p, SHOULDERS, kp_min), _mid(p, HIPS, kp_min)
    tl = td = tr = None
    if sh and hip:
        dx, dy = hip[0] - sh[0], hip[1] - sh[1]
        tl = math.hypot(dx, dy)
        td = math.degrees(math.atan2(abs(dx), abs(dy))) if tl > 0 else None
        tr = dy
    return Obs(t, (x1, y1, x2, y2), p.confidence, p.track_id,
               head[1] if head else y1, "kp" if head else "box", sh, hip, tl, td, tr,
               (x2 - x1) / (y2 - y1) if y2 > y1 else 0.0)
