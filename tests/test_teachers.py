"""The teachers: they really can do what they show, and they never help with the exam."""
import pytest

from fullerene.bodies.farm import Farm, Task
from fullerene.senses import see
from fullerene.tasks import KEPT_BACK, SCHOOL, SCHOOL_SEEDS, TWINS
from fullerene.teachers import TEACHERS, shown

JOBS = 6  # wanted from each teacher


def test_only_taught_tasks_have_a_teacher():
    assert set(TEACHERS) <= set(SCHOOL)
    assert not set(TEACHERS) & {*KEPT_BACK, *TWINS}


@pytest.mark.browser
@pytest.mark.parametrize("part", range(3))
def test_a_teacher_wins_with_acts_the_pupil_is_offered(part):
    pages = sorted(TEACHERS)[part::3]
    paid = {p: [] for p in pages}
    with Farm([Task(p) for p in pages], [SCHOOL_SEEDS + 99_000 * i for i in range(len(pages))],
              longest=15) as farm:
        seen = farm.open()
        while min(map(len, paid.values())) < JOBS:
            screens = [s.screen for s in seen]
            views = [see(s, 15) for s in screens]
            picks = [shown(p, s, v.acts) for p, s, v in zip(pages, screens, views)]
            seen = farm.step([v.acts[k] if k >= 0 else None for v, k in zip(views, picks)], screens)
            for page, s in zip(pages, seen):
                if s.paid is not None:
                    paid[page].append(s.paid)
    wins = {p: sum(x >= 0.99 for x in xs[:JOBS]) for p, xs in paid.items()}
    assert min(wins.values()) >= JOBS - 1, wins
