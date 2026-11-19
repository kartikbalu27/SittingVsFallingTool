from fall_events.baselines import jev_alerts


def test_jev_alerts_once_per_run_of_yes_and_rearms_after_no():
    rows = [(0.0, 0.1), (0.5, 0.8), (1.0, 0.9), (1.5, 0.2), (2.0, 0.75), (2.5, None), (3.0, 0.6)]
    assert jev_alerts(rows, 0.5) == [0.5, 2.0]
    assert jev_alerts(rows, 0.7) == [0.5, 2.0]
    assert jev_alerts(rows, 0.95) == []
