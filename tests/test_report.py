"""The score tables: nothing incomplete or mixed may get into them."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import report  # noqa: E402

from fullerene.tasks import JOB_STOPS, KEPT_BACK, OUT_OF_REACH, SCHOOL, TWINS  # noqa: E402

EVERY = {"school": SCHOOL, "kept": KEPT_BACK, "twins": TWINS}


def _sat(learner="brain", seed=0, share=1.0, groups=EVERY, shows=0):
    return [{"kind": "first_sight", "learner": learner, "seed": seed, "cfg": {}, "shows": shows, "jobs": 50,
             "group": g, "lived": 0, "right": dict.fromkeys(EVERY[g], share)} for g in groups]


def _schooled(seed, lived=1234567, moments=1200000, learner="brain"):
    return {"kind": "schooled", "learner": learner, "seed": seed, "cfg": {}, "lived": lived,
            "moments": moments, "jobs": 50}


def _later(seed, learner="brain", stops=JOB_STOPS):
    return [{"kind": k, "learner": learner, "seed": seed, "cfg": {}, "group": g, "jobs": 50,
             "lived": s + 12 + seed, "right": {"click-option": 0.5}} for s in stops
            for k, g in (("on_the_job", "kept"), ("on_the_job", "school"), ("fresh", "kept"))]


def _whole(seed, learner="brain"):
    return _sat(learner, seed) + [_schooled(seed, learner=learner)] + _later(seed, learner)


def test_tasks_out_of_reach_count_as_failures():
    right = report.first_sight(_sat())["brain"][0]
    share, many = report.whole_benchmark(right)
    assert many == len(SCHOOL) + len(KEPT_BACK) + len(TWINS) + len(OUT_OF_REACH)
    assert share == pytest.approx(1 - len(OUT_OF_REACH) / many)


def test_an_exam_sat_twice_is_refused():
    with pytest.raises(ValueError, match="twice"):
        report.first_sight(_sat() + _sat())


def test_a_pupil_who_missed_an_exam_gets_no_whole_score():
    right = report.first_sight(_sat(groups=("school",)))["brain"][0]
    with pytest.raises(ValueError, match="every exam"):
        report.whole_benchmark(right)


def test_pupils_who_were_shown_and_those_who_were_not_are_kept_apart():
    assert set(report.first_sight(_sat() + _sat(shows=100))) == {"brain", "brain, shown 100 times"}


def test_whole_and_equal_runs_are_accepted():
    report.check([r for s in (0, 1) for who in ("brain", "backprop") for r in _whole(s, who)])


def test_the_tables_give_the_mean_over_seeds(tmp_path, capsys, monkeypatch):
    rows = _sat(share=0.4) + _sat(seed=1, share=0.6)
    rows += [_schooled(0), _schooled(1), *_later(0), *_later(1)]
    file = tmp_path / "exam.jsonl"
    file.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["report.py", str(file)])
    report.main()
    said = capsys.readouterr().out
    assert "| taught (66) | 50.0 ± 14.1 |" in said and "1,234,567 moments" in said
    assert "| brain, newborn | kept | 4000 | 50.0 ± 0.0 |" in said


@pytest.mark.parametrize("rows,why", [
    ([_schooled(0, lived=10)], "cut short"),
    ([_schooled(0), _schooled(1, moments=9)], "same school"),
    ([*_whole(0), *_whole(1)[:-1]], "on the job"),
    (_sat() + [_schooled(0)] + _later(0, stops=JOB_STOPS[:1]), "on the job"),  # all cut alike
    ([_schooled(0), *_later(0)], "every exam"),
    ([*_whole(0), *_whole(1), *_whole(0, "backprop")], "same seeds")])
def test_unequal_or_unfinished_runs_are_refused(rows, why):
    with pytest.raises(ValueError, match=why):
        report.check(rows)
