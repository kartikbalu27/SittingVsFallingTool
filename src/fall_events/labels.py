"""Reads and checks the human event labels (data/<clip_id>/labels_events.csv).

Rules come from docs/EVENT_DEFINITIONS.md. A fall is *censored* when the clip ends less than
min_tail_s after `ground` (left out of every method's fall count), and *short-tail* when it ends
between min_tail_s and d_max_s after `ground` (scored, with the window cut at the clip's end).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

COLUMNS = ["clip_id", "person", "label", "start_s", "end_s", "onset_s", "ground_s",
           "occluded", "known_failure", "checked", "notes"]
FALLS = {"fall"}
NONFALLS = {"sit", "lie_down", "crouch", "kneel", "bend"}
NEITHER = {"unclear", "fall_recovered"}
OCCLUDED = {"none", "partial", "full"}


@dataclass
class Event:
    clip_id: str
    person: str
    label: str
    start: float | None
    end: float | None
    onset: float | None
    ground: float | None
    occluded: str
    known_failure: bool
    checked: bool
    notes: str

    @property
    def kind(self) -> str:
        return "fall" if self.label in FALLS else "nonfall" if self.label in NONFALLS else "neither"


def _num(v: str) -> float | None:
    return float(v) if v.strip() else None


def read(path: str | Path) -> list[Event]:
    with open(path) as f:
        r = csv.DictReader(f)
        if r.fieldnames != COLUMNS:
            raise ValueError(f"{path}: columns must be {COLUMNS}, got {r.fieldnames}")
        return [Event(d["clip_id"], d["person"], d["label"], _num(d["start_s"]), _num(d["end_s"]),
                      _num(d["onset_s"]), _num(d["ground_s"]), d["occluded"], d["known_failure"] == "y",
                      d["checked"] == "y", d["notes"]) for d in r]


def problems(ev: Event, clip_id: str, duration: float | None) -> list[str]:
    p = []
    if ev.clip_id != clip_id:
        p.append(f"clip_id {ev.clip_id!r} doesn't match the folder {clip_id!r}")
    if ev.label not in FALLS | NONFALLS | NEITHER:
        p.append(f"unknown label {ev.label!r}")
    if ev.occluded not in OCCLUDED:
        p.append(f"occluded must be one of {sorted(OCCLUDED)}")
    if ev.label in FALLS | {"fall_recovered"}:
        if ev.onset is None or ev.ground is None:
            p.append(f"{ev.label} needs onset_s and ground_s")
        elif ev.ground <= ev.onset:
            p.append("ground_s must be after onset_s")
    if ev.label in NONFALLS | {"unclear"}:
        if ev.start is None or ev.end is None:
            p.append(f"{ev.label} needs start_s and end_s")
        elif ev.end <= ev.start:
            p.append("end_s must be after start_s")
    if ev.label == "fall_recovered" and ev.end is None:
        p.append("fall_recovered needs end_s (back on their feet)")
    if duration is not None:
        for name in ("start", "end", "onset", "ground"):
            v = getattr(ev, name)
            if v is not None and not (0 <= v <= duration + 0.05):
                p.append(f"{name}_s {v} is outside the clip (0-{duration})")
    return p


def tail_status(ev: Event, duration: float, d_max: float, min_tail: float) -> str:
    """'full', 'short' (scored, window ends at clip end) or 'censored' (not scored)."""
    tail = duration - ev.ground
    return "censored" if tail < min_tail else "short" if tail < d_max else "full"


def match_window(ev: Event, duration: float, d_max: float, slack: float) -> tuple[float, float]:
    """Alerts in [onset - slack, min(ground + d_max, clip end)] match this fall."""
    return ev.onset - slack, min(ev.ground + d_max, duration)
