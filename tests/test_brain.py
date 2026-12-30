"""The brain learns from what came of its acts, and by local rules only."""
import ast
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import fullerene
from fullerene.brain import Brain, BrainConfig
from fullerene.memory import Memory, Moment, aims, close
from fullerene.senses import ROWS, SCENE, View
from fullerene.screen import Act

SMALL = BrainConfig(hidden=(32, 32), batch=16, awake=200, replays=16.0, rate=0.003, settling=0.05)


def _view(rng, good):
    """Four acts; the good one is marked by a sense the brain must learn to heed."""
    rows = rng.integers(-100, 100, size=(4, ROWS)).astype(np.int8)
    rows[:, 0] = 0
    rows[good, 0] = 100
    return View(np.zeros(SCENE, dtype=np.int8), rows, tuple(Act("click", i) for i in range(4)))


def _school(brain, rounds, seed=0):
    rng = np.random.default_rng(seed)
    for _ in range(rounds):
        good = int(rng.integers(4))
        view = _view(rng, good)
        did = brain.choose([view], [0.5])[0]
        brain.live(close([Moment(view, did)], 1.0 if did == good else -1.0, brain.cfg.gamma))


def _score(brain, seed=99, times=200):
    rng, right = np.random.default_rng(seed), 0
    for _ in range(times):
        good = int(rng.integers(4))
        right += brain.choose([_view(rng, good)], [0.0])[0] == good
    return right / times


def test_it_learns_which_act_pays():
    brain = Brain(0, SMALL)
    _school(brain, 1200)
    assert _score(brain) > 0.9


def test_without_sleep_it_learns_nothing():
    brain = Brain(0, BrainConfig(hidden=(32, 32), awake=0))
    before = [w.copy() for w in brain.cortex.weights]
    _school(brain, 300)
    assert all(np.array_equal(a, b) for a, b in zip(before, brain.cortex.weights))


def test_what_came_later_reaches_back_through_the_job():
    view = _view(np.random.default_rng(0), 0)
    job = close([Moment(view, 0) for _ in range(3)], 1.0, 0.5)
    assert [m.came for m in job] == [0.25, 0.5, 1.0]
    assert job[0].after is job[1] and job[2].after is None


def _marked(k):
    """A view that can be told apart from others by its first sense."""
    scene = np.zeros(SCENE, dtype=np.int8)
    scene[0] = k
    return View(scene, np.zeros((2, ROWS), dtype=np.int8), ())


def _aims(regret, hindsight=False):
    """Two moments: act 0, then act 1, which pays 1. What each act seems worth is given."""
    job = close([Moment(_marked(0), 0), Moment(_marked(1), 1)], 1.0, 0.5)
    seems = {0: np.array([0.2, 0.6]), 1: np.array([0.4, 0.8])}
    judge = lambda views: [seems[int(v.scene[0])] for v in views]  # noqa: E731
    return aims(job, judge, judge, 0.5, hindsight, regret).tolist()


def test_an_act_is_worth_its_reward_and_the_best_that_can_follow():
    assert _aims(0.0) == pytest.approx([0.5 * 0.8, 1.0])
    assert _aims(0.0, hindsight=True) == pytest.approx([0.5, 1.0])


def test_regret_marks_down_an_act_by_how_much_better_another_seemed():
    assert _aims(0.5) == pytest.approx([0.4 - 0.5 * 0.4, 1.0])  # act 1 seemed 0.4 better
    assert _aims(50.0)[0] == -1.0  # but nothing is worth less than -1


def _dither_gap(regret):
    """Jobs where one act pays and the others only waste a step. How far apart are they judged?"""
    brain, rng = Brain(0, replace(SMALL, regret=regret)), np.random.default_rng(0)
    for _ in range(500):
        good = int(rng.integers(4))
        view, job = _view(rng, good), []
        while len(job) < 6 and (not job or job[-1].did != good):
            job.append(Moment(view, brain.choose([view], [0.3])[0]))
        brain.live(close(job, float(job[-1].did == good), brain.cfg.gamma, 0.0))
    gaps = []
    for _ in range(100):
        good = int(rng.integers(4))
        worth = brain.worths([_view(rng, good)])[0]
        gaps.append(worth[good] - np.delete(worth, good).max())
    return float(np.mean(gaps))


def test_regret_sets_a_wasted_step_well_apart_from_a_useful_one():
    plain, sorry = _dither_gap(0.0), _dither_gap(0.8)
    assert sorry > 2 * max(plain, 0.02)


def test_old_memories_give_way():
    memory, view = Memory(3), _view(np.random.default_rng(0), 0)
    memory.keep([Moment(view, i) for i in range(5)])
    assert sorted(m.did for m in memory.kept) == [2, 3, 4]


def test_vivid_dreams_favour_what_still_surprises():
    memory, view = Memory(100), _view(np.random.default_rng(0), 0)
    memory.keep([Moment(view, 0, taught=0.0) for _ in range(90)]
                + [Moment(view, 1, taught=1.0) for _ in range(10)])
    rng = np.random.default_rng(1)
    plain = np.mean([m.did for m in memory.some(rng, 2000, 1)])
    vivid = np.mean([m.did for m in memory.some(rng, 2000, 3)])
    assert plain < 0.13 and vivid > 0.2


def test_a_saved_brain_judges_and_goes_on_learning_exactly_the_same(tmp_path):
    brain = Brain(0, SMALL)
    _school(brain, 400)
    brain.save(str(tmp_path / "brain.npz"))
    back = Brain.load(str(tmp_path / "brain.npz"))
    view = _view(np.random.default_rng(5), 1)
    assert np.array_equal(brain.worths([view])[0], back.worths([view])[0])
    assert [g.met for g in brain.replay.heard] == [g.met for g in back.replay.heard]


def test_weights_made_for_other_senses_or_far_too_large_are_refused(tmp_path):
    path = str(tmp_path / "b.npz")
    Brain(0, SMALL).save(path)
    with np.load(path) as kept:
        parts = dict(kept)
    for change in ({"quick_w0": np.zeros((32, 7), np.float32)},
                   {"config": np.array(str(parts["config"]).replace("(32, 32)", "(9999999,)"))}):
        np.savez(path, **{**parts, **change})
        with pytest.raises(ValueError):
            Brain.load(path)


def test_the_cortex_is_single_precision_all_the_way():
    brain = Brain(0, SMALL)
    _school(brain, 400)
    assert brain.slept and {w.dtype for w in brain.cortex.weights} == {np.dtype(np.float32)}


def test_credit_never_reads_the_forward_weights_above_a_layer():
    """No backprop: with activity held fixed, changing the weights above a layer must not
    change that layer's credit."""
    brain = Brain(0, SMALL)
    _school(brain, 400)
    x = np.random.default_rng(1).normal(size=(5, SCENE + ROWS)).astype(np.float32)
    seen = brain.cortex.sweeps(x)
    signal = np.ones((5, 1), dtype=np.float32)
    before = brain.cortex.credits(seen, signal)
    weights = brain.cortex.weights
    brain.cortex.weights = [weights[0], *(3.0 * w + 1.0 for w in weights[1:])]
    after = brain.cortex.credits(seen, signal)
    assert all(np.array_equal(a, b) for a, b in zip(before, after))


BANNED = {"torch", "tensorflow", "jax", "autograd", "keras", "sklearn"}


def test_the_package_uses_no_learning_library():
    for file in Path(fullerene.__file__).parent.rglob("*.py"):
        if "rivals" in file.parts:
            continue  # the rivals are backprop on purpose
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            assert not {n.split(".")[0] for n in names} & BANNED, file
            assert not (isinstance(node, ast.Attribute) and node.attr == "backward"), file


@pytest.mark.parametrize("name", ["cortex/pc.py", "cortex/gain.py", "hippocampus.py"])
def test_the_bib3_parts_are_the_real_ones(name):
    """Only the import lines may differ from BIB-3 itself, when it is here to compare."""
    ours = Path(fullerene.__file__).parent / "bib3" / name
    theirs = Path(fullerene.__file__).parents[2] / "BIB-3" / "bib3" / name
    if not theirs.exists():
        pytest.skip("BIB-3 is not beside this folder")
    same = theirs.read_text(encoding="utf-8").replace("from bib3", "from fullerene.bib3")
    assert ours.read_text(encoding="utf-8") == same


def test_a_failed_job_is_nothing_gained_rather_than_pain():
    view = _view(np.random.default_rng(0), 0)
    job = close([Moment(view, 0) for _ in range(3)], -1.0, 0.5, sting=0.0)
    assert [m.came for m in job] == [0.0, 0.0, 0.0] and job[-1].felt == 0.0
    hurt = close([Moment(view, 0) for _ in range(3)], -1.0, 0.5, sting=1.0)
    assert [m.came for m in hurt] == [-0.25, -0.5, -1.0]
    part = close([Moment(view, 0)], 0.4, 0.5, sting=0.0)
    assert part[0].felt == 0.4
