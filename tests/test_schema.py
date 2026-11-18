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
