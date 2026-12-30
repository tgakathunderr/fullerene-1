"""Lasting memory of moments lived: what could be done, what was done, and what came of it."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence

import numpy as np

from fullerene.senses import View


@dataclass(slots=True)
class Moment:
    """One moment of a job. ``came`` is filled in when the job ends."""

    view: View
    did: int  # which of the acts was done
    felt: float = 0.0  # the reward that followed at once
    after: Optional["Moment"] = None  # the next moment of the same job, unless it ended here
    came: float = float("nan")  # everything that followed, later rewards counting for less
    taught: float = 1.0  # how surprising it was when last relived; new moments count as surprising


class Memory:
    """A ring of moments, the oldest giving way first."""

    def __init__(self, slots: int) -> None:
        self.slots = slots
        self.kept: List[Moment] = []
        self.count = 0

    def __len__(self) -> int:
        return len(self.kept)

    def keep(self, job: List[Moment]) -> None:
        """A finished job goes into memory whole."""
        for moment in job:
            if len(self.kept) < self.slots:
                self.kept.append(moment)
            else:
                self.kept[self.count % self.slots] = moment
            self.count += 1

    def some(self, rng: np.random.Generator, many: int, vivid: int = 1) -> List[Moment]:
        """Moments to live again. For each, ``vivid`` come to mind and the most surprising is
        taken, as replay favours what still has something to teach (Mattar & Daw 2018)."""
        minds = rng.integers(len(self.kept), size=(many, vivid)).tolist()
        return [max((self.kept[i] for i in mind), key=lambda m: m.taught) for mind in minds]


def close(job: List[Moment], paid: float, gamma: float, sting: float = 1.0) -> List[Moment]:
    """The job is over: join its moments up and tell each what came of it. ``sting`` is how
    much of a failure is felt as pain; at 0 a failed job is only nothing gained."""
    paid = paid if paid >= 0.0 else paid * sting
    came = paid
    for k in range(len(job) - 1, -1, -1):
        last = k == len(job) - 1
        job[k].felt = paid if last else 0.0
        job[k].after = None if last else job[k + 1]
        job[k].came = came
        came *= gamma
    return job


Judge = Callable[[Sequence[View]], List[np.ndarray]]  # what each open act seems worth
LEAST = -1.0  # nothing is worth less than this


def aims(moments: Sequence[Moment], quick: Judge, held: Judge, gamma: float, hindsight: bool,
         regret: float) -> np.ndarray:
    """What each act should have seemed worth, now that it is known what followed.

    The best act that can follow is picked by ``quick`` and valued by ``held``, so one lucky
    misjudgement does not feed on itself (van Hasselt et al. 2016). With ``hindsight`` an act is
    worth at least what once came of it. ``regret`` then marks an act down by that share of how much
    better another act seemed, so that wasting a step stands out from getting on with the job
    (Bellemare et al. 2016)."""
    aim = np.array([m.felt for m in moments], dtype=np.float32)
    going = [k for k, m in enumerate(moments) if m.after is not None]
    sequels = [moments[k].after.view for k in going]
    seemed = held([*sequels, *(m.view for m in moments if regret)]) if going or regret else []
    if going:
        aim[going] += gamma * np.array(
            [h[q.argmax()] for q, h in zip(quick(sequels), seemed)], dtype=np.float32)
    if hindsight:
        aim = np.maximum(aim, np.array([m.came for m in moments], dtype=np.float32))
    if regret:
        better = [h.max() - h[m.did] for m, h in zip(moments, seemed[len(going):])]
        aim = np.maximum(aim - regret * np.array(better, dtype=np.float32), LEAST)
    return aim
