"""Detector tests on made-up tracks (exact, controllable motion) plus a causality check on real dev poses."""

import csv
import math
from pathlib import Path

import pytest

from fall_events import config, detector
from fall_events.schema import Frame, Person, read_poses

CFG, _ = config.load()
FPS = 20
T = 60.0  # torso length in pixels


def person(head_y, torso_deg=0.0, x=300.0, tid=1, hide_hips=False):
    """A simple 17-point skeleton: head at head_y, torso of length T tilted torso_deg from vertical."""
    a = math.radians(torso_deg)
    sh = (x, head_y + 0.4 * T)
    hip = (sh[0] + T * math.sin(a), sh[1] + T * math.cos(a))
    leg = (hip[0] + 1.5 * T * math.sin(a), hip[1] + 1.5 * T * math.cos(a))
    kps = [(x, head_y, 0.9)] * 5 + [(sh[0] - 10, sh[1], 0.9), (sh[0] + 10, sh[1], 0.9)] + \
          [(sh[0], sh[1] + 20, 0.9)] * 4 + \
          [(hip[0] - 8, hip[1], 0.1 if hide_hips else 0.9), (hip[0] + 8, hip[1], 0.1 if hide_hips else 0.9)] + \
          [(leg[0], (hip[1] + leg[1]) / 2, 0.9)] * 2 + [(leg[0], leg[1], 0.9)] * 2
    xs, ys = [k[0] for k in kps], [k[1] for k in kps]
    return Person(tid, (min(xs) - 15, min(ys) - 15, max(xs) + 15, max(ys) + 5), 0.9, kps)


def clip(motion, seconds=8.0):
    """motion(t) -> Person or None (not detected)."""
    frames = []
    for i in range(int(seconds * FPS)):
        t = i / FPS
        p = motion(t)
        frames.append(Frame(i, t, 1280, 720, [p] if p else []))
    return frames


def ramp(t, t0, t1, a, b):
    if t <= t0:
        return a
    if t >= t1:
        return b
    return a + (b - a) * (t - t0) / (t1 - t0)


def alerts(frames, cfg=CFG):
    return [e for e in detector.run(frames, cfg) if e.alert]


def fall(t, **kw):
    return person(ramp(t, 2.0, 2.5, 100, 100 + 3 * T), ramp(t, 2.0, 2.5, 0, 85), **kw)


def test_fast_fall_alerts_after_persistence():
    (a,) = alerts(clip(fall))
    assert a.event_type == "fall" and a.evidence["path"] in ("horizontal", "deep")
    assert 2.0 + CFG["detector"]["persist_s"] <= a.alert_time_s <= 5.0
    assert a.event_start_s < 2.3


def test_slow_sit_does_not_alert():
    sit = lambda t: person(ramp(t, 2.0, 3.5, 100, 100 + 1.3 * T), ramp(t, 2.0, 3.5, 0, 20))
    assert alerts(clip(sit)) == []


def test_fast_crouch_then_standing_up_does_not_alert():
    def crouch(t):
        h = ramp(t, 2.0, 2.5, 100, 100 + 2.5 * T) if t < 3.5 else ramp(t, 3.5, 4.0, 100 + 2.5 * T, 100)
        return person(h, 10)
    evs = detector.run(clip(crouch), CFG)
    assert not [e for e in evs if e.alert]
    assert any(e.event_type == "recovered" for e in evs)


def test_missing_hip_keypoints_still_alert_on_a_very_fast_deep_drop():
    def f(t):
        return person(ramp(t, 2.0, 2.4, 100, 100 + 3.5 * T), 0, hide_hips=t >= 2.0)
    (a,) = alerts(clip(f))
    assert a.evidence["path"] == "deep" and a.evidence["frames_no_torso"] > 0


def test_short_track_gap_while_down_still_alerts():
    (a,) = alerts(clip(lambda t: None if 3.0 <= t < 3.8 else fall(t)))
    assert a.event_type == "fall"


def test_id_switch_mid_fall_is_stitched_into_one_alert():
    (a,) = alerts(clip(lambda t: fall(t, tid=1 if t < 2.3 else 7)))
    assert a.raw_track_ids == [1, 7] and a.evidence["stitched"]


def test_fast_drop_then_vanishing_is_an_occluded_fall():
    f = lambda t: None if t >= 2.4 else person(ramp(t, 2.0, 2.4, 100, 100 + 2.5 * T), 0)
    (a,) = alerts(clip(f))
    assert a.event_type == "fall_occluded" and a.alert_time_s >= 2.4 + CFG["detector"]["persist_s"] - 0.1


def test_person_never_seen_upright_cannot_alert():
    # enters already crouched (torso 40 deg) and drops fast to the floor
    f = lambda t: person(ramp(t, 2.0, 2.5, 200, 200 + 2 * T), ramp(t, 2.0, 2.5, 40, 85))
    evs = detector.run(clip(f), CFG)
    assert not [e for e in evs if e.alert] and any(e.event_type == "unclear" for e in evs)


def _alert_set(frames):
    return [(e.track_id, e.alert_time_s) for e in alerts(frames)]


def _prefix_check(frames):
    full = _alert_set(frames)
    for cut in range(10, len(frames) + 1, 10):
        t_cut = frames[cut - 1].t
        part = _alert_set(frames[:cut])
        assert part == [a for a in full if a[1] <= t_cut + 1e-9], f"alerts differ when cut at {t_cut:.2f} s"


def test_causality_synthetic():
    _prefix_check(clip(fall))


DATA = Path(__file__).resolve().parent.parent / "data"
DEV = [r["clip_id"] for r in csv.DictReader(open(DATA / "manifest.csv")) if r["split"] == "dev"] \
    if (DATA / "manifest.csv").exists() else []


@pytest.mark.parametrize("cid", DEV)
def test_causality_on_dev_clip(cid):
    """Running on the clip cut off at any point gives exactly the same alerts up to that point."""
    p = DATA / cid / "poses.jsonl"
    if not p.exists():
        pytest.skip("no poses.jsonl")
    _prefix_check(read_poses(p))
