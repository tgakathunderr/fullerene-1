"""One job on a real program: look, choose, check with the limits, act, look again."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, List, Protocol

from fullerene.safety import Limits
from fullerene.screen import Act, Screen
from fullerene.senses import mention, see


class Body(Protocol):
    def begin(self) -> None: ...
    def look(self, goal: str) -> Screen: ...
    def act(self, act: Act) -> bool: ...


@dataclass(frozen=True)
class Step:
    """One thing it did, or meant to do."""

    said: str
    worth: float  # how good it thought this was, from -1 to 1
    done: bool
    why: str = ""  # why it was not done


def describe(act: Act, screen: Screen) -> str:
    t = screen.things[act.at]
    called = t.text or t.name or t.id or t.role
    return f"type “{act.text}” into “{called}”" if act.do == "type" else f"click “{called}”"


def finished(screen: Screen) -> bool:
    """Everything the job names has been done. The brain itself cannot tell when a job is
    over, because in school the page always told it."""
    named = [t for t in screen.things if t.text and mention(screen.goal, t.text).at >= 0
             and t.role in ("button", "a", "option", "tab", "menuitem", "input_checkbox",
                            "input_radio")]
    return bool(named) and all(t.on or t.touched for t in named)


def do_job(brain: Any, body: Body, goal: str, limits: Limits = Limits(), go: bool = False,
           tell: Callable[[Step], None] = lambda step: None, longest: int = 15) -> List[Step]:
    """Work on one job. With ``go`` False it only says what it would do first, and touches
    nothing."""
    body.begin()
    steps: List[Step] = []

    def note(step: Step) -> None:
        steps.append(step)
        tell(step)

    for done in range(longest):
        screen = body.look(goal)
        if done and finished(screen):
            break
        view = see(screen, longest)
        if view is None:
            note(Step("nothing", 0.0, False, "there is nothing on the screen to act on"))
            break
        worth = brain.worths([view])[0]
        pick = int(worth.argmax())
        act, sure = view.acts[pick], float(worth[pick])
        said = describe(act, screen)
        ruling = limits.rule(act, screen, done)
        if not ruling.allowed:
            note(Step(said, sure, False, ruling.why))
            break
        if not go:
            note(Step(said, sure, False, "only giving advice"))
            break
        did = body.act(act)
        note(Step(said, sure, did, "" if did else "it did not respond, or changed meanwhile"))
        if not steps[-1].done:
            break
    return steps
