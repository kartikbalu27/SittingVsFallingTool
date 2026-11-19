from fall_events.quality import summarise
from fall_events.schema import Frame, Person

KP_OK = [(0.0, 0.0, 0.9)] * 17
KP_NO_HIPS = [(0.0, 0.0, 0.9)] * 11 + [(0.0, 0.0, 0.1)] * 2 + [(0.0, 0.0, 0.9)] * 4


def fr(i, persons):
    return Frame(i, i / 10, 100, 100, persons)


def test_counts_gaps_duplicates_id_changes_and_missing_torso():
    a = Person(1, (10, 10, 30, 60), 0.9, KP_OK)
    dup = Person(5, (12, 12, 30, 58), 0.5, KP_OK)  # inside a -> duplicate of the same person
    frames = [fr(0, [a]), fr(1, []), fr(2, []), fr(3, [a, dup]),
              fr(4, [Person(5, (10, 10, 30, 60), 0.9, KP_NO_HIPS)])]
    q = summarise(frames, kp_min=0.3, det_min=0.3, dup_overlap=0.7, falls=[(0.25, 0.35)], persist_s=0.1)
    assert q["no_person"] == 2 and q["longest_gap_s"] == 0.2
    assert q["multi_box"] == 1 and q["duplicate_boxes"] == 1
    assert q["id_changes"] == 1 and q["track_ids"] == [1, 5]
    assert q["main_no_torso"] == 1
    assert q["fall_window_torso"] == [0.5]  # frames 3 (torso ok) and 4 (no hips) are in [0.25, 0.45]
