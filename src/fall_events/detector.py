"""The causal temporal fall rule. Reads frames in time order; every decision at time t uses only
frames at or before t (tests/test_detector.py checks this by running on cut-off clips).

Per logical person track (from tracks.Tracker):
  * body scale  = median torso length over upright frames in the last ref_window_s
                  (falls back to box height / 3 until the torso has been seen upright)
  * head speed  = how fast the head moves down, in torso lengths per second, over ~speed_lag_s
  * candidate   = the head drops at least v_fast. Its start height is the head height just before.
                  Its peak speed is the fastest drop in the next drop_window_s.
  * alert       = within candidate_expire_s, a window of the last persist_s seconds in which at
                  least down_share of the observed frames are "down":
       path "horizontal": peak >= v_fast,      torso >= down_min_torso_deg and drop >= drop_min
       path "deep":       peak >= v_very_fast, drop >= drop_deep (any torso angle)
       path "occluded":   peak >= v_very_fast, track lost within lost_after_drop_s of the start and
                          not seen again for persist_s  -> event type fall_occluded
  * no alert    = the head comes back up (drop < recover_frac x deepest drop) -> "recovered",
                  or the candidate expires -> "sit_or_crouch" (torso mostly upright) or
                  "unclear_down" (mostly horizontal but slow or shallow)
  * a track never seen upright can't alert; its candidates close as "unclear".
After an alert, the track can't alert again until the head is back near its pre-fall height.

The score is a rule score in [0, 1] (speed and how consistently down), not a probability.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from . import __version__
from .features import Obs, observe
from .schema import Frame
from .tracks import Tracker

HISTORY_S = 8.0


@dataclass
class Candidate:
    t0: float
    start: float
    head_pre: float
    scale: float
    scale_src: str
    peak_v: float
    max_drop: float = 0.0
    frames: list = field(default_factory=list)   # (t, drop, torso_deg or None)
    last_obs_t: float = 0.0


@dataclass
class TrackState:
    lid: int
    obs: list = field(default_factory=list)
    scale: float | None = None
    scale_src: str = "none"
    seen_upright: bool = False
    cand: Candidate | None = None
    alerted_head: float | None = None
    alerted_scale: float | None = None


@dataclass
class Event:
    track_id: int
    raw_track_ids: list
    event_type: str
    event_start_s: float
    alert_time_s: float | None
    alert: bool
    score: float
    evidence: dict

    def row(self, config_sha: str) -> dict:
        return {"track_id": self.track_id, "raw_track_ids": self.raw_track_ids, "event_type": self.event_type,
                "event_start_s": round(self.event_start_s, 3),
                "alert_time_s": None if self.alert_time_s is None else round(self.alert_time_s, 3),
                "alert": self.alert, "score": self.score, "evidence": self.evidence,
                "config_sha256": config_sha, "tool_version": __version__}


class Detector:
    def __init__(self, cfg: dict):
        self.c = cfg["detector"]
        self.tracker = Tracker(cfg)
        self.states: dict[int, TrackState] = {}
        self.events: list[Event] = []
        self._dt = None  # typical frame interval, learned from the stream
        self._last_t = None

    # ---------- public ----------
    def step(self, frame: Frame) -> list[Event]:
        """Process one frame; returns the events finalised at this frame (alerts and non-alerts)."""
        n0 = len(self.events)
        if self._last_t is not None and frame.t > self._last_t:
            dt = frame.t - self._last_t
            self._dt = dt if self._dt is None else min(self._dt, dt)
        self._last_t = frame.t
        seen = self.tracker.step(frame)
        for lid, person in seen.items():
            st = self.states.setdefault(lid, TrackState(lid))
            self._update(st, observe(frame.t, person, self.c["kp_min_conf"]))
        for lid, st in self.states.items():
            if lid not in seen:
                self._lost(st, frame.t)
        return self.events[n0:]

    def finish(self, t_end: float) -> list[Event]:
        """End of stream: close open candidates without alerting (nothing after t_end is known)."""
        n0 = len(self.events)
        for st in self.states.values():
            if st.cand:
                self._close(st, t_end, "open_at_end")
        return self.events[n0:]

    # ---------- per track ----------
    def _update(self, st: TrackState, o: Obs) -> None:
        c = self.c
        st.obs = [x for x in st.obs if o.t - x.t <= HISTORY_S] + [o]
        upright = [x.torso_len for x in st.obs if o.t - x.t <= c["ref_window_s"] and x.torso_deg is not None
                   and x.torso_deg <= c["upright_max_torso_deg"] and x.torso_len]
        if upright:
            st.scale, st.scale_src, st.seen_upright = statistics.median(upright), "torso", True
        elif st.scale is None:
            st.scale, st.scale_src = o.h / 3, "box"
        v = self._speed(st, o)

        if st.alerted_head is not None:  # re-arm only once the head is back up
            if (o.head_y - st.alerted_head) / st.alerted_scale < c["drop_min"] * 0.5:
                st.alerted_head = st.alerted_scale = None

        if st.cand is None and st.alerted_head is None and v is not None and v >= c["v_fast"]:
            ref = [x for x in st.obs if o.t - 0.75 <= x.t <= o.t - c["speed_lag_s"]]
            ref = ref or [x for x in st.obs[:-1]] or [o]
            st.cand = Candidate(t0=o.t, start=ref[-1].t, head_pre=statistics.median(x.head_y for x in ref),
                                scale=st.scale, scale_src=st.scale_src, peak_v=v)
        cand = st.cand
        if cand is None:
            return
        if v is not None and o.t <= cand.t0 + c["drop_window_s"]:
            cand.peak_v = max(cand.peak_v, v)
        drop = (o.head_y - cand.head_pre) / cand.scale
        cand.max_drop = max(cand.max_drop, drop)
        cand.frames.append((o.t, drop, o.torso_deg))
        cand.last_obs_t = o.t
        if cand.max_drop >= c["drop_min"] and drop < c["recover_frac"] * cand.max_drop:
            self._close(st, o.t, "recovered")
            return
        if self._try_alert(st, o.t):
            return
        if o.t > cand.t0 + c["candidate_expire_s"]:
            self._close(st, o.t, "expired")

    def _lost(self, st: TrackState, t: float) -> None:
        cand, c = st.cand, self.c
        if cand is None:
            return
        gone_for = t - cand.last_obs_t
        if (cand.peak_v >= c["v_very_fast"] and cand.last_obs_t - cand.t0 <= c["lost_after_drop_s"]
                and gone_for >= c["persist_s"] and st.seen_upright):
            self._alert(st, t, "fall_occluded", "occluded",
                        {"gone_for_s": round(gone_for, 2), "last_seen_s": round(cand.last_obs_t, 3)}, share=0.0)
        elif t > cand.t0 + c["candidate_expire_s"]:
            self._close(st, t, "expired")

    def _speed(self, st: TrackState, o: Obs) -> float | None:
        lag = self.c["speed_lag_s"]
        prev = [x for x in st.obs[:-1] if 0.8 * lag <= o.t - x.t <= 2.4 * lag]
        if not prev or not st.scale:
            return None
        x = prev[-1]
        return (o.head_y - x.head_y) / st.scale / (o.t - x.t)

    def _try_alert(self, st: TrackState, t: float) -> bool:
        cand, c = st.cand, self.c
        P = c["persist_s"]
        if t - cand.t0 < P - 1e-9:
            return False
        win = [f for f in cand.frames if f[0] >= t - P - 1e-9]
        expected = P / self._dt if self._dt else len(win)
        observed = len(win) / expected if expected else 0.0
        if observed < c["min_observed_share"] or not win:
            return False
        horiz = sum(1 for _, d, td in win if td is not None and td >= c["down_min_torso_deg"] and d >= c["drop_min"])
        deep = sum(1 for _, d, _ in win if d >= c["drop_deep"])
        no_torso = sum(1 for _, _, td in win if td is None)
        info = {"observed_share": round(min(observed, 1.0), 2), "frames_no_torso": no_torso}
        if cand.peak_v >= c["v_fast"] and horiz / len(win) >= c["down_share"]:
            if st.seen_upright:
                self._alert(st, t, "fall", "horizontal", info, share=horiz / len(win))
            else:
                self._close(st, t, "never_upright")
            return True
        if cand.peak_v >= c["v_very_fast"] and deep / len(win) >= c["down_share"]:
            if st.seen_upright:
                self._alert(st, t, "fall", "deep", info, share=deep / len(win))
            else:
                self._close(st, t, "never_upright")
            return True
        return False

    # ---------- results ----------
    def _evidence(self, st: TrackState, extra: dict) -> dict:
        cand = st.cand
        lg = self.tracker.logical[st.lid]
        torsos = [td for _, _, td in cand.frames if td is not None]
        return {"peak_head_speed": round(cand.peak_v, 2), "max_drop": round(cand.max_drop, 2),
                "candidate_start_s": round(cand.t0, 3), "body_scale_px": round(cand.scale, 1),
                "scale_source": cand.scale_src,
                "median_torso_deg_after": round(statistics.median(torsos), 1) if torsos else None,
                "frames_after_start": len(cand.frames),
                "stitched": [[round(t, 3), rid] for t, rid in lg.stitches], **extra}

    def _alert(self, st: TrackState, t: float, etype: str, path: str, extra: dict, share: float) -> None:
        cand, c = st.cand, self.c
        speed = min(1.0, cand.peak_v / (2 * c["v_very_fast"]))
        score = round(0.5 * speed + 0.5 * share, 2) if etype == "fall" else round(0.5 * speed, 2)
        ev = self._evidence(st, {"path": path, "down_share": round(share, 2), **extra})
        self.events.append(Event(st.lid, list(self.tracker.logical[st.lid].raw_ids), etype, cand.start, t, True,
                                 score, ev))
        st.alerted_head, st.alerted_scale = cand.head_pre, cand.scale
        st.cand = None

    def _close(self, st: TrackState, t: float, reason: str) -> None:
        cand, c = st.cand, self.c
        torsos = [td for _, _, td in cand.frames if td is not None]
        horizontal = bool(torsos) and statistics.median(torsos) >= c["down_min_torso_deg"]
        if reason == "recovered":
            etype = "recovered"
        elif reason == "never_upright" or not st.seen_upright:
            etype = "unclear"
        elif cand.max_drop < c["drop_min"]:
            etype = "recovered"
        else:
            etype = "unclear_down" if horizontal else "sit_or_crouch"
        ev = self._evidence(st, {"closed": reason, "closed_at_s": round(t, 3)})
        self.events.append(Event(st.lid, list(self.tracker.logical[st.lid].raw_ids), etype, cand.start, None, False,
                                 0.0, ev))
        st.cand = None


def run(frames: list[Frame], cfg: dict) -> list[Event]:
    det = Detector(cfg)
    for f in frames:
        det.step(f)
    if frames:
        det.finish(frames[-1].t)
    return det.events
