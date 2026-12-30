"""School and exams, in a pretend classroom without a browser."""
from types import SimpleNamespace

import numpy as np
import pytest

import fullerene.school as school
from fullerene.bodies.farm import Task
from fullerene.brain import BrainConfig
from fullerene.school import Look, exam, teach
from fullerene.screen import Act
from fullerene.senses import ROWS, SCENE, View

LONGEST = 5
VIEW = View(np.zeros(SCENE, np.int8), np.zeros((3, ROWS), np.int8),
            tuple(Act("click", i) for i in range(3)))


class Room:
    """On an "easy" page any act is right at once. On a "hard" one nothing ever is."""

    def __init__(self, tasks, *_, **__):
        self.tasks, self.troubles, self.crashes = list(tasks), {}, 0
        self.steps, self.paid = [0] * len(tasks), [None] * len(tasks)
        self.acted = {t.page: 0 for t in tasks}

    def looks(self):
        return [Look(VIEW, p, "") for p in self.paid]

    def act(self, acts):
        for i, (task, act) in enumerate(zip(self.tasks, acts)):
            self.steps[i] += 1
            self.acted[task.page] += act is not None
            won = act is not None and task.page == "easy"
            over = won or self.steps[i] >= LONGEST
            self.paid[i] = (1.0 if won else -1.0) if over else None
            self.steps[i] = 0 if over else self.steps[i]

    __enter__ = lambda self: self  # noqa: E731
    __exit__ = lambda self, *_: None  # noqa: E731


class Pupil:
    def __init__(self):
        self.cfg, self.surprise, self.jobs = BrainConfig(), 0.0, []

    def choose(self, views, daring):
        return [0] * len(views)

    def live(self, job):
        self.jobs.append(job)


@pytest.fixture
def room():
    return Room([Task("easy"), Task("hard")])


def _teach(room, moments, **more):
    pupil, notes = Pupil(), []
    lived = teach(pupil, room, moments, np.random.default_rng(0), notes.append, **more)
    return pupil, notes, lived


def test_every_finished_job_is_remembered_whole(room):
    pupil, _, lived = _teach(room, 300)
    assert lived == sum(len(j) for j in pupil.jobs) >= 300
    assert {len(j) for j in pupil.jobs} == {1, LONGEST}
    assert all(j[-1].after is None for j in pupil.jobs)
    assert {j[-1].felt for j in pupil.jobs} == {0.0, 1.0}  # a failed job is nothing gained


def test_what_is_mastered_is_practised_less(room):
    _teach(room, 2000)
    assert room.acted["easy"] < 0.4 * room.acted["hard"]
    assert room.acted["easy"] > 20  # but it is never dropped


def test_resting_pages_do_not_count_as_failures(room):
    _, notes, _ = _teach(room, 3000, every=1000)
    assert all(n["right"].get("easy", 1.0) == 1.0 and n["right"]["hard"] == 0.0 for n in notes)


def test_remembered_moments_do_not_carry_their_acts(room):
    pupil, _, _ = _teach(room, 100)
    assert all(m.view.acts == () for j in pupil.jobs for m in j)


def test_an_exam_seats_every_task_equally_and_teaches_nothing(monkeypatch):
    monkeypatch.setattr(school, "Classroom", Room)
    pupil = SimpleNamespace(choose=lambda views, daring: [0] * len(views))
    got = exam(pupil, [Task("easy"), Task("hard")], 0, 7)
    assert (got["easy"].right, got["easy"].jobs) == (7, 7) and got["easy"].share == 1.0
    assert (got["hard"].right, got["hard"].jobs, got["hard"].pay) == (0, 7, -1.0)


SHOWN = 2  # the act a teacher would do


class Class(Room):
    """The same room, with someone who can do the "hard" page: only act 2 is right there."""

    def looks(self):
        return [Look(VIEW, p, "", SHOWN if t.page == "hard" else -1)
                for t, p in zip(self.tasks, self.paid)]

    def act(self, acts):
        super().act(acts)
        for i, (task, act) in enumerate(zip(self.tasks, acts)):
            if task.page == "hard" and act is not None and act.at == SHOWN:
                self.paid[i], self.steps[i] = 1.0, 0


def _taught(shows):
    pupil, notes = Pupil(), []
    teach(pupil, Class([Task("easy"), Task("hard")]), 4000, np.random.default_rng(0), notes.append,
          every=500, shows=shows)
    return pupil, notes


def test_a_failing_pupil_is_shown_how_but_only_so_often():
    pupil, notes = _taught(shows=7)
    won = [j for j in pupil.jobs if j[0].did == SHOWN]
    assert len(won) == 7 and all(j[-1].felt == 1.0 for j in won)
    assert notes[-1]["shown"] == notes[-1]["shown_right"] == {"hard": 7}


def test_what_was_shown_does_not_count_as_the_pupils_own_success():
    _, notes = _taught(shows=1000)
    assert all(n["right"]["hard"] == 0.0 for n in notes)


def test_nobody_is_shown_anything_unless_asked():
    pupil, notes = _taught(shows=0)
    assert not notes[-1]["shown"] and all(m.did != SHOWN for j in pupil.jobs for m in j)


@pytest.mark.browser
def test_a_real_classroom_shares_its_pages_among_browsers_and_teachers_show_the_way():
    tasks = [Task("login-user"), Task("click-test"), Task("read-table-2")]
    pupil = Pupil()
    with school.Classroom(tasks, 1_000_000_000, hands=2, teachers=True) as room:
        lived = teach(pupil, room, 200, np.random.default_rng(1), lambda row: None, shows=5)
    assert lived >= 200
    assert any(j[-1].felt == 1.0 and len(j) == 3 for j in pupil.jobs)  # a login, start to end


def test_a_browser_that_fails_says_why():
    with school.Classroom([Task("click-button")], 1_000_000_000) as room:
        room.looks()
        room.act([Act("click", 999)])  # there is no such thing on the page
        with pytest.raises(RuntimeError, match="IndexError"):
            room.looks()


def test_a_browser_that_is_killed_is_noticed():
    with school.Classroom([Task("click-button")], 1_000_000_000) as room:
        room.looks()
        room.helpers[0].kill()
        with pytest.raises(RuntimeError, match="died"):
            room.looks()


def test_a_job_lost_in_a_browser_crash_teaches_nothing():
    class Crashing(Room):
        turn = 0

        def looks(self):
            self.turn += 1
            if self.turn != 3:  # by then the hard page is two acts into its first job
                return super().looks()
            self.steps, self.paid = [0, 0], [None, None]
            return [Look(VIEW, None, "the browser tab crashed", lost=True) for _ in self.tasks]

    pupil, _, lived = _teach(Crashing([Task("easy"), Task("hard")]), 60)
    assert lived == sum(len(j) for j in pupil.jobs)
    assert {len(j) for j in pupil.jobs} == {1, LONGEST}  # none is spliced from two
