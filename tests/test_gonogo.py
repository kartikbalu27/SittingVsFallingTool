import pytest

from fall_events import freeze, gonogo
from fall_events.evaluate import ClipResult


def summ(missed=0, sit_fa=0, med=1.0):
    return {"falls_missed": missed, "sit_false_alerts": sit_fa, "sit_total": 4, "delay_ground_median": med,
            "delay_ground_max": med}


def res(occluded_missed=()):
    r = ClipResult("c", 10.0)
    r.falls = [{"detected": occ not in occluded_missed, "occluded": occ} for occ in ("none", "partial")]
    return {gonogo.TOOL: [r]}


def test_go_when_tool_beats_both():
    v = gonogo.verdicts(res(), {gonogo.TOOL: summ(), gonogo.POSE: summ(sit_fa=2), gonogo.jev(0.5): summ(sit_fa=1),
                                gonogo.jev(0.7): summ(sit_fa=1)}, [0.5, 0.7])
    assert v["per_cutoff"][0.5]["verdict"].startswith("GO") and v["per_cutoff"][0.7]["verdict"].startswith("GO")


def test_inconclusive_when_a_comparison_has_zero_sit_false_alerts():
    v = gonogo.verdicts(res(), {gonogo.TOOL: summ(), gonogo.POSE: summ(sit_fa=2), gonogo.jev(0.5): summ(sit_fa=1),
                                gonogo.jev(0.7): summ(sit_fa=0)}, [0.5, 0.7])
    assert v["per_cutoff"][0.5]["verdict"].startswith("GO") and v["per_cutoff"][0.7]["verdict"] == "INCONCLUSIVE"


def test_no_go_on_a_missed_plain_view_fall_or_slow_median():
    s = {gonogo.TOOL: summ(missed=1), gonogo.POSE: summ(sit_fa=2), gonogo.jev(0.5): summ(missed=1, sit_fa=1)}
    assert gonogo.verdicts(res(occluded_missed=("none",)), s, [0.5])["per_cutoff"][0.5]["verdict"] == "NO-GO"
    s = {gonogo.TOOL: summ(med=3.5), gonogo.POSE: summ(sit_fa=2), gonogo.jev(0.5): summ(sit_fa=1)}
    assert gonogo.verdicts(res(), s, [0.5])["per_cutoff"][0.5]["verdict"] == "NO-GO"


def test_no_go_when_tool_has_more_sit_false_alerts_than_a_zero_method():
    s = {gonogo.TOOL: summ(sit_fa=1), gonogo.POSE: summ(sit_fa=2), gonogo.jev(0.7): summ(sit_fa=0)}
    assert gonogo.verdicts(res(), s, [0.7])["per_cutoff"][0.7]["verdict"] == "NO-GO"


def test_freeze_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze, "FROZEN", tmp_path / "FROZEN.sha256")
    freeze.check("dev", "abc")
    with pytest.raises(SystemExit):
        freeze.check("heldout", "abc")
    (tmp_path / "FROZEN.sha256").write_text("abc\n")
    freeze.check("heldout", "abc")
    with pytest.raises(SystemExit):
        freeze.check("heldout", "changed")
