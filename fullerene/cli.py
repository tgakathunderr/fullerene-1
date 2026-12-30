"""fullerene use --window "part of its title" "Type "Ada" into the name box and press OK"

Without --go it only says what it would do first. With --go it acts, one step at a time,
on that window's own controls. It asks before it presses a button, link or menu item, unless
you name the button with --trust."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from fullerene.brain import Brain
from fullerene.desk import Step, do_job
from fullerene.safety import Limits

WEIGHTS = Path(__file__).resolve().parents[1] / "weights" / "fullerene-1.npz"


def _ask(said: str) -> bool:
    return input(f"{said} [y/N] ").strip().lower() in ("y", "yes")


def _tell(step: Step) -> None:
    mark = "did" if step.done else "would"
    print(f"{mark:>5} {step.said}  (worth {step.worth:+.2f})" + (f"  - {step.why}" if step.why else ""))


def main(argv: Optional[List[str]] = None) -> int:
    ask = argparse.ArgumentParser(prog="fullerene", description=__doc__)
    ask.add_argument("--weights", default=str(WEIGHTS))
    what = ask.add_subparsers(dest="what", required=True)
    use = what.add_parser("use", help="do one job in one window")
    use.add_argument("goal", help="the job, with exact words in double quotes")
    use.add_argument("--window", required=True, help="part of the window's title")
    use.add_argument("--go", action="store_true", help="act, rather than only give advice")
    use.add_argument("--steps", type=int, default=15)
    use.add_argument("--trust", action="append", default=[], metavar="LABEL",
                     help="a button it may press without asking; repeat for more")
    a = ask.parse_args(argv)
    if not Path(a.weights).exists():
        print(f"There is no trained model at {a.weights}.", file=sys.stderr)
        return 2
    from fullerene.bodies.windows import Window

    try:
        body = Window(a.window)
        steps = do_job(Brain.load(a.weights), body, a.goal,
                       Limits(ask=_ask, trusted=tuple(a.trust)), a.go, _tell, a.steps)
    except (LookupError, PermissionError, RuntimeError) as trouble:
        print(trouble, file=sys.stderr)
        return 2
    return 0 if steps and (steps[-1].done or not a.go) else 1


if __name__ == "__main__":
    raise SystemExit(main())
