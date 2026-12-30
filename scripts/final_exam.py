"""School, then the final exam, then learning the kept-back tasks on the job.

    python scripts/final_exam.py --out runs/final-0 --seed 0 --minutes 240
    python scripts/final_exam.py --out runs/rule --learner rule

Everything is written to exam.jsonl, one line for each sitting:
  first_sight   taught tasks and kept-back tasks on screens never drawn before, no learning
  on_the_job    the same after so many moments of living with the kept-back tasks
  fresh         a newborn brain given the same moments of the kept-back tasks, for comparison"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Sequence

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from make_model import pupil  # noqa: E402

from fullerene.bodies.farm import Task  # noqa: E402
from fullerene.brain import BrainConfig  # noqa: E402
from fullerene.rivals.rule import Chance, Rule  # noqa: E402
from fullerene.school import Classroom, exam, teach  # noqa: E402
from fullerene.tasks import (EXAM_SEEDS, JOB_STOPS, KEPT_BACK, KEPT_BACK_FAR, KEPT_BACK_NEAR,  # noqa: E402
                             OUT_OF_REACH, SCHOOL, SCHOOL_SEEDS, TWINS)

JOB_SEEDS = SCHOOL_SEEDS + 900_000_000
SITTING = 10_000_000  # screens set aside for each exam


class Record:
    def __init__(self, out: Path, who: dict) -> None:
        self.file, self.who = (out / "exam.jsonl").open("x", encoding="utf-8"), who  # never twice

    def __call__(self, kind: str, **more: Any) -> None:
        print(json.dumps({"kind": kind, **self.who, **more}), file=self.file, flush=True)
        if "right" in more:
            print(f"{kind:12} {more.get('group', ''):8} lived {more.get('lived', 0):>8} "
                  f"mean {np.mean(list(more['right'].values())):.3f}", flush=True)


def sit(record: Record, kind: str, brain: Any, group: str, names: Sequence[str], jobs: int,
        hands: int, sitting: int, **more: Any) -> None:
    """One exam. Each sitting has its own screens, the same for every pupil."""
    got = exam(brain, [Task(n) for n in names], EXAM_SEEDS + sitting * SITTING, jobs, hands)
    record(kind, group=group, right={n: s.share for n, s in got.items()},
           pay={n: round(s.pay, 4) for n, s in got.items()},
           troubles={n: s.troubles for n, s in got.items() if s.troubles}, **more)


def sleep_on_it(brain: Any) -> None:
    """Everything lived so far is slept on before an exam, so that no pupil is a night behind."""
    if brain.awake and len(brain.memory) >= brain.cfg.batch:
        brain.sleep()


def on_the_job(record: Record, kind: str, brain: Any, a: argparse.Namespace) -> None:
    """The kept-back tasks become its daily work, and it goes on learning. Its old memories
    stay with it, as they would."""
    lived = 0
    for k, stop in enumerate(JOB_STOPS):
        tasks = [Task(n) for n in KEPT_BACK for _ in range(2)]
        with Classroom(tasks, JOB_SEEDS + (a.seed * 8 + k) * SITTING, a.hands) as room:
            lived += teach(brain, room, stop - lived, np.random.default_rng((a.seed, 77, k)),
                           lambda row: None)
        sleep_on_it(brain)
        sit(record, kind, brain, "kept", KEPT_BACK, a.jobs, a.hands, 1 + k, lived=lived)
        if kind == "on_the_job":
            sit(record, kind, brain, "school", SCHOOL, a.jobs // 2, a.hands, 1 + k, lived=lived)


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--out", required=True)
    ask.add_argument("--learner", choices=("brain", "backprop", "rule", "chance"), default="brain")
    ask.add_argument("--seed", type=int, default=0)
    ask.add_argument("--cfg", default="{}")
    ask.add_argument("--moments", type=int, default=1_000_000, help="moments of school")
    ask.add_argument("--minutes", type=float, default=600, help="give up school after this long")
    ask.add_argument("--jobs", type=int, default=50, help="jobs per task in each exam")
    ask.add_argument("--shows", type=int, default=0,
                     help="times a teacher may show each taught task it knows")
    ask.add_argument("--hands", type=int, default=3)
    ask.add_argument("--groups", default="school,kept,twins", help="which exams to sit")
    a = ask.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    changes = json.loads(a.cfg)
    if "hidden" in changes:
        changes["hidden"] = tuple(changes["hidden"])
    record = Record(out, {"learner": a.learner, "seed": a.seed, "cfg": changes, "shows": a.shows,
                          "moments": a.moments, "jobs": a.jobs})
    learns = a.learner in ("brain", "backprop")
    weights = str(out / ("fullerene.npz" if a.learner == "brain" else "backprop.pt"))

    def keep(row: dict) -> None:  # so that a run cut short still leaves a brain behind
        record("school", **row)
        brain.save(weights)

    if learns:
        brain = pupil(a.learner, a.seed, BrainConfig(**changes))
    else:
        brain = Rule() if a.learner == "rule" else Chance(a.seed)
    lived = 0
    if learns:
        began = time.time()
        with Classroom([Task(n) for n in SCHOOL], SCHOOL_SEEDS + a.seed * 10_000_000,
                       a.hands, teachers=a.shows > 0) as room:
            lived = teach(brain, room, a.moments, np.random.default_rng(a.seed), keep,
                          minutes=a.minutes, every=50_000, shows=a.shows)
        sleep_on_it(brain)
        record("schooled", lived=lived, minutes=round((time.time() - began) / 60, 1))
        brain.save(weights)
    groups = {"school": SCHOOL, "kept": KEPT_BACK, "twins": TWINS}
    for group in a.groups.split(","):
        sit(record, "first_sight", brain, group, groups[group], a.jobs, a.hands, 0, lived=lived)
    record("benchmark", tasks={"school": len(SCHOOL), "kept_near": len(KEPT_BACK_NEAR),
                               "kept_far": len(KEPT_BACK_FAR), "twins": len(TWINS),
                               "out_of_reach": len(OUT_OF_REACH)})
    if learns:
        on_the_job(record, "on_the_job", brain, a)
        brain.memory = None  # room for the newborn's own
        on_the_job(record, "fresh", pupil(a.learner, a.seed + 1000, BrainConfig(**changes)), a)


if __name__ == "__main__":
    main()
