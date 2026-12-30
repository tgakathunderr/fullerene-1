"""Teach one pupil and see how it does on trial screens of the taught tasks.

    python scripts/make_model.py --out runs/a --minutes 60 --seed 0

The kept-back tasks are not touched here: they are for the final exam alone."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fullerene.bodies.farm import Task  # noqa: E402
from fullerene.brain import Brain, BrainConfig  # noqa: E402
from fullerene.school import Classroom, exam, teach  # noqa: E402
from fullerene.tasks import SCHOOL, SCHOOL_SEEDS, TRIAL_SEEDS  # noqa: E402


def pupil(kind: str, seed: int, cfg: BrainConfig) -> Any:
    if kind == "brain":
        return Brain(seed, cfg)
    from fullerene.rivals.backprop import Backprop

    return Backprop(seed, cfg)  # its step size is cfg.rate too, with a default of its own


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--out", required=True)
    ask.add_argument("--learner", choices=("brain", "backprop"), default="brain")
    ask.add_argument("--seed", type=int, default=0)
    ask.add_argument("--cfg", default="{}", help="changes to BrainConfig, as json")
    ask.add_argument("--minutes", type=float, default=60)
    ask.add_argument("--moments", type=int, default=10**9)
    ask.add_argument("--rounds", type=int, default=4, help="trial exams along the way")
    ask.add_argument("--jobs", type=int, default=20, help="jobs per task in each trial exam")
    ask.add_argument("--shows", type=int, default=0,
                     help="times a teacher may show each taught task it knows")
    ask.add_argument("--hands", type=int, default=3, help="browsers side by side")
    ask.add_argument("--copies", type=int, default=1, help="pages for each task")
    ask.add_argument("--tasks", default="", help="only these, separated by commas")
    a = ask.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    changes = json.loads(a.cfg)
    if "hidden" in changes:
        changes["hidden"] = tuple(changes["hidden"])
    brain = pupil(a.learner, a.seed, BrainConfig(**changes))
    names = [n for n in a.tasks.split(",") if n] or list(SCHOOL)
    log = (out / "log.jsonl").open("a", encoding="utf-8")

    def note(row: Dict[str, Any]) -> None:
        print(json.dumps(row), file=log, flush=True)
        rights = list(row["right"].values())
        print(f"{row['kind']:7} lived {row['lived']:>8} mean {np.mean(rights):.3f} "
              f"solved(>=0.9) {sum(r >= 0.9 for r in rights)}/{len(rights)}", flush=True)

    note_base = {"learner": a.learner, "seed": a.seed, "cfg": changes, "shows": a.shows}
    lived, began = 0, time.time()
    for k in range(a.rounds):
        first = SCHOOL_SEEDS + (a.seed * 8 + k) * 20_000_000  # new screens every round
        with Classroom([Task(n) for n in names for _ in range(a.copies)], first, a.hands,
                       teachers=a.shows > 0) as room:
            before = lived
            lived += teach(brain, room, a.moments // a.rounds, np.random.default_rng((a.seed, k)),
                           lambda r: note({"kind": "school", **note_base, **r,
                                           "lived": before + r["lived"]}),
                           minutes=a.minutes / a.rounds,
                           shows=a.shows * (k + 1) // a.rounds - a.shows * k // a.rounds)
        brain.save(str(out / ("brain.npz" if a.learner == "brain" else "backprop.pt")))
        sat = exam(brain, [Task(n) for n in names], TRIAL_SEEDS, a.jobs, a.hands)
        note({"kind": "trial", **note_base, "lived": lived,
              "minutes": round((time.time() - began) / 60, 1),
              "right": {n: s.share for n, s in sat.items()},
              "pay": {n: round(s.pay, 3) for n, s in sat.items()},
              "troubles": {n: s.troubles for n, s in sat.items() if s.troubles}})


if __name__ == "__main__":
    main()
