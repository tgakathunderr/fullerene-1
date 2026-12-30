"""The rivals get the same screens and the same jobs, or the comparison would mean nothing."""
import numpy as np
import pytest

from fullerene.memory import Moment, close
from fullerene.rivals.rule import Chance, Rule
from fullerene.screen import Act, Screen, Thing
from fullerene.senses import ROWS, SCENE, View, see

SCREEN = Screen('Press "OK"', (Thing("button", text="No", w=9, h=9),
                               Thing("button", text="OK", w=9, h=9)), 100, 100)


def test_the_hand_written_rule_presses_what_the_job_names():
    view = see(SCREEN)
    assert view.acts[Rule().choose([view], [0.0])[0]] == Act("click", 1)


def test_chance_favours_nothing():
    view, chance = see(SCREEN), Chance(0)
    assert {chance.choose([view], [0.0])[0] for _ in range(50)} == set(range(len(view.acts)))


def test_the_backprop_rival_learns_from_the_same_jobs(tmp_path):
    pytest.importorskip("torch")
    from fullerene.brain import BrainConfig
    from fullerene.rivals.backprop import Backprop

    rng = np.random.default_rng(0)
    rows = rng.integers(-80, 80, (4, ROWS)).astype(np.int8)
    view = View(np.zeros(SCENE, np.int8), rows, tuple(Act("click", i) for i in range(4)))
    pupil = Backprop(0, BrainConfig(hidden=(32,), awake=200))
    for k in range(1600):
        pupil.live(close([Moment(view, k % 4)], 1.0 if k % 4 == 2 else -1.0, 0.95, 0.0))
    assert pupil.choose([view], [0.0]) == [2]
    pupil.save(str(tmp_path / "rival.pt"))
    assert (tmp_path / "rival.pt").stat().st_size > 0
