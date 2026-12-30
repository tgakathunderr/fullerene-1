"""What is on a screen, in one plain form that every body shares.

A web page and a Windows program both become a list of things: each has a role, some words,
a place and a state. The brain never learns which kind of body it is looking through."""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Any, Dict, Mapping, Tuple


@dataclass(frozen=True, slots=True)
class Thing:
    """One thing on the screen."""

    role: str
    text: str = ""
    name: str = ""  # what a person would call it: its label, or the words beside it
    value: str = ""  # what has been typed or chosen in it
    id: str = ""
    kind: str = ""  # its style names, on a web page
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    on: bool = False  # ticked, chosen or open
    focus: bool = False
    off: bool = False  # greyed out
    fixed: bool = False  # a box that cannot be typed in
    touched: int = 0  # times this body has acted on it since the job began
    last: bool = False  # the one this body acted on most recently
    up: int = -1  # the thing it sits inside, if that is also listed
    colour: str = ""
    hand: bool = False  # the pointer turns into a hand over it
    away: bool = False  # out of view until scrolled to


@dataclass(frozen=True, slots=True)
class Screen:
    """One look at the screen, with the job to be done."""

    goal: str
    things: Tuple[Thing, ...]
    width: float
    height: float
    steps: int = 0  # actions taken since the job began
    changed: bool = True  # whether the last action changed anything


@dataclass(frozen=True, slots=True)
class Act:
    """One thing the body can do."""

    do: str  # "click" or "type"
    at: int  # which thing on the screen
    text: str = ""  # what to type
    span: Tuple[int, int] = (-1, -1)  # where those words stand in the goal, by word


_KNOWN = frozenset(f.name for f in fields(Thing))


def thing(record: Mapping[str, Any]) -> Thing:
    """A thing from what a body reported, leaving out anything unknown."""
    kept: Dict[str, Any] = {k: v for k, v in record.items() if k in _KNOWN}
    return Thing(**kept)
