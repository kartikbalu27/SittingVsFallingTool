"""Reads and validates the team's per-frame YOLO output (one JSON object per line).

Format (from the team's Week 2 brief):
  {"frame_idx", "timestamp_s",
   "objects": [{"class", "bbox": [left, top, right, bottom], "confidence", "track_id"}],
   "poses":   [{"person_idx", "keypoints": [[x, y, conf] x 17]}],
   "frame_w", "frame_h"}

`person_idx` is the index of the matching person in `objects` (persons only, in order).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class SchemaError(ValueError):
    pass


@dataclass
class Person:
    track_id: int | None
    bbox: tuple[float, float, float, float]
    confidence: float
    keypoints: list[tuple[float, float, float]] | None  # 17 x (x, y, conf), or None if no pose


@dataclass
class Frame:
    frame_idx: int
    t: float
    w: int
    h: int
    persons: list[Person] = field(default_factory=list)


def parse_line(line: str, lineno: int = 0) -> Frame:
    try:
        d = json.loads(line)
        persons_objs = [o for o in d.get("objects", []) if o.get("class", "person") == "person"]
        poses = {p["person_idx"]: p["keypoints"] for p in d.get("poses", [])}
        persons = []
        for i, o in enumerate(persons_objs):
            kps = poses.get(i)
            if kps is not None and len(kps) != 17:
                raise SchemaError(f"line {lineno}: expected 17 keypoints, got {len(kps)}")
            bbox = tuple(float(v) for v in o["bbox"])
            if len(bbox) != 4:
                raise SchemaError(f"line {lineno}: bbox must have 4 numbers")
            persons.append(Person(
                track_id=o.get("track_id"),
                bbox=bbox,
                confidence=float(o.get("confidence", 1.0)),
                keypoints=[tuple(float(v) for v in k) for k in kps] if kps is not None else None,
            ))
        return Frame(int(d["frame_idx"]), float(d["timestamp_s"]), int(d["frame_w"]), int(d["frame_h"]), persons)
    except SchemaError:
        raise
    except (KeyError, TypeError, ValueError) as e:
        raise SchemaError(f"line {lineno}: {type(e).__name__}: {e}") from e


def read_poses(path: str | Path) -> list[Frame]:
    """Read a poses.jsonl file. Frames must be in time order."""
    frames = []
    with open(path) as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                frames.append(parse_line(line, n))
    for a, b in zip(frames, frames[1:]):
        if b.t <= a.t:
            raise SchemaError(f"frames not in increasing time order at frame_idx {b.frame_idx}")
    return frames
