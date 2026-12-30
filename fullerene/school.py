"""School: many screens at once, one brain, learning from nothing but whether the job worked."""
from __future__ import annotations

import logging
import multiprocessing as mp
import time
import traceback
from contextlib import suppress
from dataclasses import dataclass, replace
from multiprocessing.connection import Connection
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Protocol, Sequence

import numpy as np

from fullerene.bodies.farm import Farm, Seen, Task
from fullerene.memory import Moment, close
from fullerene.screen import Act
from fullerene.senses import View, see
from fullerene.teachers import shown

RIGHT = 0.99  # a job counts as done only when it is wholly right
APART = 100_000  # screens set aside for each seat
PATIENCE = 240.0  # seconds a browser may take before it is given up as stuck


class Sat(NamedTuple):
    """How one task went in an exam."""

    right: int  # jobs wholly right
    jobs: int
    pay: float  # the benchmark's own mean reward
    troubles: int  # errors the page itself reported

    @property
    def share(self) -> float:
        return self.right / self.jobs


class Chooser(Protocol):
    def choose(self, views: Sequence[View], daring: Sequence[float]) -> List[int]: ...


@dataclass(frozen=True)
class Look:
    """One screen as the pupil gets it: what it can do, and the end of the last job if any."""

    view: Optional[View]
    paid: Optional[float]
    trouble: str
    show: int = -1  # the act a teacher would do now, if there is one who knows
    lost: bool = False  # the browser failed, and the job that was open is gone


def _look(task: Task, seen: Seen, longest: int, teachers: bool) -> Look:
    view = see(seen.screen, longest)
    show = shown(task.page, seen.screen, view.acts) if teachers and view is not None else -1
    return Look(view, seen.paid, seen.trouble, show, seen.lost)


def _tend(pipe: Connection, tasks: List[Task], seeds: List[int], longest: int,
          teachers: bool) -> None:
    """One browser with its share of the pages, in a process of its own. If it fails, the
    classroom is told why."""
    try:
        _serve(pipe, tasks, seeds, longest, teachers)
    except Exception:
        with suppress(OSError):  # the classroom may be gone already
            pipe.send(traceback.format_exc())


def _serve(pipe: Connection, tasks: List[Task], seeds: List[int], longest: int,
           teachers: bool) -> None:
    with Farm(tasks, seeds, longest) as farm:
        seen = farm.open()
        while True:
            pipe.send([_look(t, s, longest, teachers) for t, s in zip(tasks, seen)])
            acts = pipe.recv()
            if acts is None:
                return
            seen = farm.step(acts, [s.screen for s in seen])


class Classroom:
    """Pages shared out among several browsers, all stepped together."""

    def __init__(self, tasks: Sequence[Task], seed: int, hands: int = 1,
                 longest: int = 15, teachers: bool = False) -> None:
        self.tasks = list(tasks)
        self.troubles: Dict[str, int] = {}  # errors the pages themselves reported
        self.crashes = 0  # browser tabs that died and were replaced
        self.shares = [list(range(k, len(self.tasks), hands)) for k in range(hands)]
        ctx = mp.get_context("spawn")
        self.pipes: List[Connection] = []
        self.helpers = []
        for share in self.shares:
            ours, theirs = ctx.Pipe()
            helper = ctx.Process(target=_tend, daemon=True, args=(
                theirs, [self.tasks[i] for i in share], [seed + i * APART for i in share], longest,
                teachers))
            helper.start()
            theirs.close()
            self.pipes.append(ours)
            self.helpers.append(helper)

    def looks(self) -> List[Look]:
        out: List[Any] = [None] * len(self.tasks)
        for pipe, share in zip(self.pipes, self.shares):
            if not pipe.poll(PATIENCE):
                raise TimeoutError("a browser has stopped answering")
            heard = self._heard(pipe)
            if any(look.lost for look in heard):
                self.crashes += 1
                logging.getLogger(__name__).warning("a browser tab crashed and was replaced")
            for i, look in zip(share, heard):
                out[i] = look
                if look.trouble and not look.lost:
                    name = self.tasks[i].page
                    self.troubles[name] = self.troubles.get(name, 0) + 1
        return out

    @staticmethod
    def _heard(pipe: Connection) -> List[Look]:
        try:
            told = pipe.recv()
        except EOFError as gone:
            raise RuntimeError("a browser's process died without a word") from gone
        if isinstance(told, str):
            raise RuntimeError(f"a browser failed:\n{told}")
        return told

    def act(self, acts: Sequence[Optional[Act]]) -> None:
        for pipe, share in zip(self.pipes, self.shares):
            pipe.send([acts[i] for i in share])

    def close(self) -> None:
        for pipe in self.pipes:
            try:
                pipe.send(None)
            except (BrokenPipeError, OSError):
                pass  # that browser is already gone
        for helper in self.helpers:
            helper.join(timeout=10)
            if helper.is_alive():
                helper.terminate()

    def __enter__(self) -> "Classroom":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


def _pick(brain: Chooser, looks: Sequence[Look], daring: Sequence[float],
          plans: Sequence[str] = ()) -> List[Optional[int]]:
    """What to do on every page: the pupil's own choice, unless the page rests or a teacher
    has the turn. A teacher who gets lost hands the page back."""
    plans = plans or [PRACTISE] * len(looks)
    picks: List[Optional[int]] = [l.show if p == SHOW and l.show >= 0 else None
                                  for l, p in zip(looks, plans)]
    open_ = [i for i, l in enumerate(looks)
             if l.view is not None and plans[i] != REST and picks[i] is None]
    if open_:
        chosen = brain.choose([looks[i].view for i in open_], [daring[i] for i in open_])
        for i, p in zip(open_, chosen):
            picks[i] = p
    return picks


def _acts(looks: Sequence[Look], picks: Sequence[Optional[int]]) -> List[Optional[Act]]:
    return [None if p is None or l.view is None else l.view.acts[p]
            for l, p in zip(looks, picks)]


def daring_levels(many: int, low: float = 0.01, high: float = 0.3) -> np.ndarray:
    """Each page keeps its own level, from careful to bold, so no schedule is needed."""
    return np.geomspace(low, high, many)


PRACTISE, REST, SHOW = "practise", "rest", "show"


class Practice:
    """What each page does next. The better a task goes, the more often its page rests; the
    worse it goes, the more often somebody shows how it is done, if anybody can."""

    MOST_REST = 0.85  # how often the page of a mastered task rests; it is never dropped
    MOST_SHOW = 0.2  # how often a task that never goes right is shown
    PACE = 0.1  # how much the latest job says about how a task goes

    def __init__(self, names: Sequence[str], rng: np.random.Generator, shows: int) -> None:
        self.names, self.rng, self.shows = names, rng, shows
        self.goes = dict.fromkeys(names, 0.0)
        self.score: Dict[str, List[float]] = {n: [] for n in names}  # since last told
        self.shown: Dict[str, int] = {}  # jobs a teacher began so far
        self.shown_right: Dict[str, int] = {}  # and those that came right

    def heard(self, seat: int, right: bool, plan: str) -> None:
        """A job has ended. Only the pupil's own work says how well it does."""
        name = self.names[seat]
        if plan == SHOW:
            self.shown_right[name] = self.shown_right.get(name, 0) + right
            return
        self.score[name].append(float(right))
        self.goes[name] += self.PACE * (right - self.goes[name])

    def tell(self) -> Dict[str, float]:
        """Share of its own jobs done right since the last time this was asked."""
        told = {n: round(float(np.mean(s)), 3) for n, s in self.score.items() if s}
        self.score = {n: [] for n in self.names}
        return told

    def plan(self, seat: int, look: Look) -> str:
        name = self.names[seat]
        if self.rng.random() < self.MOST_REST * self.goes[name]:
            return REST
        due = look.show >= 0 and self.shown.get(name, 0) < self.shows
        if due and self.rng.random() < self.MOST_SHOW * (1.0 - self.goes[name]):
            self.shown[name] = self.shown.get(name, 0) + 1
            return SHOW
        return PRACTISE


def teach(brain: Any, room: Classroom, moments: int, rng: np.random.Generator,
          note: Callable[[Dict[str, Any]], None], every: int = 20_000,
          minutes: float = float("inf"), shows: int = 0) -> int:
    """Live ``moments`` moments of school. ``note`` hears how it goes from time to time. Each
    task that has a teacher may be shown up to ``shows`` times."""
    names = [t.page for t in room.tasks]
    levels = daring_levels(len(names))
    daring = rng.permutation(levels)
    jobs: List[List[Moment]] = [[] for _ in names]
    practice, plans = Practice(names, rng, shows), [PRACTISE] * len(names)
    lived, told, began = 0, 0, time.time()
    looks = room.looks()
    while lived < moments and time.time() - began < 60 * minutes:
        picks = _pick(brain, looks, daring, plans)
        for i, (look, pick) in enumerate(zip(looks, picks)):
            if pick is not None:
                jobs[i].append(Moment(replace(look.view, acts=()), pick))
        room.act(_acts(looks, picks))
        looks = room.looks()
        for i, look in enumerate(looks):
            if look.lost:  # nothing can be learned from a job whose end nobody saw
                jobs[i], plans[i] = [], PRACTISE
            if look.paid is None:
                continue
            if jobs[i]:  # a page that rested has nothing to tell
                practice.heard(i, look.paid >= RIGHT, plans[i])
                lived += len(jobs[i])
                brain.live(close(jobs[i], look.paid, brain.cfg.gamma, brain.cfg.sting))
            jobs[i] = []
            daring[i] = rng.choice(levels)
            plans[i] = practice.plan(i, look)
        if lived - told >= every:
            told = lived
            note({"lived": lived, "minutes": round((time.time() - began) / 60, 2),
                  "surprise": round(brain.surprise, 4),
                  "troubles": dict(room.troubles), "crashes": room.crashes,
                  "shown": dict(practice.shown),
                  "shown_right": dict(practice.shown_right), "right": practice.tell()})
    return lived


def exam(brain: Chooser, tasks: Sequence[Task], seed: int, jobs: int, hands: int = 1,
         longest: int = 15, copies: int = 1) -> Dict[str, Sat]:
    """Every task ``jobs`` times on fresh screens, always taking the best act and learning
    nothing."""
    seats = [t for t in tasks for _ in range(copies)]
    paid: Dict[str, List[float]] = {t.page: [] for t in tasks}
    # Each seat sits its own fixed number of jobs, so quick failures are not counted more often.
    due = [jobs // copies + (c < jobs % copies) for _ in tasks for c in range(copies)]
    calm = [0.0] * len(seats)
    with Classroom(seats, seed, hands, longest) as room:
        looks = room.looks()
        while any(due):
            room.act(_acts(looks, _pick(brain, looks, calm)))
            looks = room.looks()
            for i, look in enumerate(looks):
                if look.paid is not None and due[i]:
                    due[i] -= 1
                    paid[seats[i].page].append(look.paid)
    return {n: Sat(sum(p >= RIGHT for p in ps), len(ps), float(np.mean(ps)),
                   room.troubles.get(n, 0)) for n, ps in paid.items()}
