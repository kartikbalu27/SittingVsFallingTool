from pathlib import Path

import pytest

from fall_events.schema import SchemaError, parse_line, read_poses

SAMPLE = Path(__file__).resolve().parent.parent / "examples" / "team_sample_line.jsonl"


def test_team_sample_line_parses():
    (frame,) = read_poses(SAMPLE)
    assert frame.frame_idx == 69 and frame.t == 2.875 and (frame.w, frame.h) == (1280, 720)
    (person,) = frame.persons
    assert person.track_id == 1 and len(person.keypoints) == 17
    assert person.bbox == (670.9, 334.1, 909.5, 532.7)


def test_bad_keypoint_count_is_rejected():
    line = '{"frame_idx":0,"timestamp_s":0,"objects":[{"class":"person","bbox":[0,0,1,1],"confidence":1,"track_id":1}],"poses":[{"person_idx":0,"keypoints":[[0,0,1]]}],"frame_w":10,"frame_h":10}'
    with pytest.raises(SchemaError):
        parse_line(line)


def test_person_without_pose_is_kept_with_no_keypoints():
    line = '{"frame_idx":0,"timestamp_s":0,"objects":[{"class":"person","bbox":[0,0,1,1],"confidence":1,"track_id":1}],"poses":[],"frame_w":10,"frame_h":10}'
    assert parse_line(line).persons[0].keypoints is None


def test_adapter_records_round_trip_through_the_schema():
    import numpy as np

    from fall_events.adapters.yolo_pose import frame_record

    boxes = np.array([[100.0, 50.0, 200.0, 300.0], [400.0, 60.0, 450.0, 120.0]])
    kps = np.random.default_rng(0).uniform(0, 300, (2, 17, 3))
    rec = frame_record(69, 24.0, 1280, 720, boxes, np.array([0.9, 0.4]), np.array([1, 2]), kps)
    assert rec["timestamp_s"] == 2.875 and [o["track_id"] for o in rec["objects"]] == [1, 2]
    import json

    fr = parse_line(json.dumps(rec))
    assert len(fr.persons) == 2 and len(fr.persons[1].keypoints) == 17
    # tracker has no ID yet -> null track id, still valid
    rec = frame_record(0, 24.0, 1280, 720, boxes[:1], np.array([0.9]), None, kps[:1])
    assert parse_line(json.dumps(rec)).persons[0].track_id is None
