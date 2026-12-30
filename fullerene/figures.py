"""A feel for numbers: what a label counts, easy sums, places in a row, and the calendar.

People bring these to a screen without being taught by it, and so does this brain. They say
what is so ("this is the smallest price", "that is the 2nd box") and never what to do."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import List, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from fullerene.screen import Thing
from fullerene.words import read

NAN = float("nan")
_ONE_NUMBER = re.compile(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?")
_LASTING = re.compile(r"^(?:(\d+)\s*h(?:rs?|ours?)?)?\s*(?:(\d+)\s*m(?:in\w*)?)?$", re.I)
_SUM = re.compile(r"^(-?\d+|x)\s*([-+*/x×])\s*(-?\d+|x)\s*=\s*(-?\d+)?\s*\??$", re.I)
_PLACE = re.compile(r"^(\d+)(?:st|nd|rd|th)$")
_SAID_PLACES = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
_THAN = re.compile(r"\b(higher|greater|more|larger|above|lower|less|smaller|below)\s+than\s+(-?\d+)",
                   re.I)
_UP = {"higher", "greater", "more", "larger", "above"}
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september",
          "october", "november", "december")
CALLED = {"input_text": {"textbox", "field", "input", "box"}, "input_password": {"field", "box"},
          "textarea": {"area", "textarea"}, "input_radio": {"radio"}, "tab": {"tab"},
          "input_checkbox": {"checkbox", "checkboxes"}, "button": {"button"}, "a": {"link", "result"},
          "option": {"option", "item"}, "menuitem": {"item", "menu"}, "p": {"paragraph"},
          "img": {"image", "picture"}}
LETTERS = 2  # a run of labels no longer than this, side by side, reads as one word
BESIDE = 8.0  # pixels between two letters of one word


@lru_cache(maxsize=100_000)
def number(text: str) -> float:
    """The one number a label shows, a length of time in minutes, or nan."""
    bare = text.strip()
    try:
        return float(bare.lstrip("$").rstrip("%").replace(",", ""))
    except ValueError:
        pass
    lasting = _LASTING.match(bare) if bare else None
    if lasting:
        return 60.0 * int(lasting[1] or 0) + int(lasting[2] or 0)
    found = _ONE_NUMBER.findall(bare)
    return float(found[0].replace(",", "")) if len(found) == 1 and len(bare) < 40 else NAN


def _work(a: float, sign: str, b: float) -> float:
    if sign == "/":
        return a / b if b else NAN
    return a + b if sign == "+" else a - b if sign == "-" else a * b


@lru_cache(maxsize=20_000)
def reckon(text: str) -> Optional[str]:
    """The answer to an easy sum: ``7 + 8 =`` is 15, and ``9 + x = 32`` makes x 23."""
    found = _SUM.match(text.strip())
    if not found:
        return None
    left, sign, right, total = found[1].lower(), found[2].lower(), found[3].lower(), found[4]
    if "x" not in (left, right):
        answer = _work(float(left), sign, float(right)) if total is None else NAN
    elif total is None or left == right:
        return None
    else:  # a straight line through what the sum would be at x = 0 and at x = 1
        at = [_work(*((v if left == "x" else float(left)), sign,
                      (v if right == "x" else float(right)))) for v in (0.0, 1.0)]
        slope = at[1] - at[0]
        answer = (float(total) - at[0]) / slope if slope and slope == slope else NAN
    return str(int(answer)) if answer == answer and answer == int(answer) else None


class Place(NamedTuple):
    nth: int  # counted from 1; -1 is the last
    of: Tuple[str, ...]  # the words that follow, which say what is being counted


@lru_cache(maxsize=50_000)
def places(low: Tuple[str, ...]) -> Tuple[Place, ...]:
    """Every "2nd radio button" and "last word" in the job."""
    out: List[Place] = []
    for i, word in enumerate(low):
        found = _PLACE.match(word)
        nth = int(found[1]) if found else -1 if word == "last" else _SAID_PLACES.get(word, 0)
        if nth:
            out.append(Place(nth, low[i + 1:i + 4]))
    return tuple(out)


def asked_for(t: Thing, nth: int, many: int, asked: Sequence[Place]) -> Tuple[bool, bool]:
    """Whether the job asks for this place in a row, and whether it means this kind of thing."""
    hits = [p for p in asked if p.nth == nth + 1 or (p.nth == -1 and nth + 1 == many)]
    names = CALLED.get(t.role, set())
    return bool(hits), any(names & set(p.of) for p in hits)


@lru_cache(maxsize=20_000)
def told_apart(words: str) -> Tuple[Tuple[bool, int], ...]:
    """What the screen says of a number being looked for: (it is higher, than this)."""
    return tuple((way.lower() in _UP, int(n)) for way, n in _THAN.findall(words))


_PAIR = re.compile(r"\((-?\d+), ?(-?\d+)\)")
_WHOLE = re.compile(r"-?\d+")
IN_LINE = 4.0  # pixels by which the numbers of one scale may be out of line


def aloud(things: Sequence[Thing]) -> str:
    """The words on the screen in the order a person reads them: line by line, left to right."""
    lines: List[Tuple[float, List[Thing]]] = []
    for t in sorted((t for t in things if t.text), key=lambda t: t.y + t.h / 2):
        middle = t.y + t.h / 2
        if lines and middle - lines[-1][0] < IN_LINE:
            lines[-1][1].append(t)
        else:
            lines.append((middle, [t]))
    return " ".join(t.text for _, line in lines for t in sorted(line, key=lambda t: t.x))


def agrees(n: float, told: Sequence[Tuple[bool, int]]) -> bool:
    return all(n > than if up else n < than for up, than in told)


def suits(n: float, goal: str) -> bool:
    """Whether a number is of the kind the job asks for: more or less than another, or odd or
    even. No number suits a job that asks for no such thing."""
    told = told_apart(goal)
    odd, even = (word in read(goal).low for word in ("odd", "even"))
    if not told and odd == even:
        return False
    return agrees(n, told) and (odd == even or n % 2 == odd)


def read_off(goal: str, things: Sequence[Thing]) -> np.ndarray:
    """For each thing, whether it stands at the first number the job names on a scale across the
    screen, and at the second on a scale up the screen, the way a point is read off a chart."""
    out = np.zeros((len(things), 2), dtype=np.float32)
    pair = _PAIR.search(goal)
    if pair is None:
        return out
    marks = [(t, number(t.text)) for t in things if _WHOLE.fullmatch(t.text)]
    for way, wanted in enumerate((int(pair[1]), int(pair[2]))):
        along = [t.x + t.w / 2 if way == 0 else t.y + t.h / 2 for t in things]
        scale = _scale([(t.x + t.w / 2, t.y + t.h / 2, v) for t, v in marks], way)
        if scale:
            for i, place in enumerate(along):
                out[i, way] = min(scale, key=lambda m: abs(m[0] - place))[1] == wanted
    return out


def _scale(marks: Sequence[Tuple[float, float, float]], way: int) -> List[Tuple[float, float]]:
    """The longest line of numbers across (0) or up (1) the screen: where each one stands."""
    lines = [[(m[way], m[2]) for m in marks if abs(m[1 - way] - one[1 - way]) < IN_LINE]
             for one in marks]
    longest = max(lines, key=len, default=[])
    return longest if len(longest) > 2 else []


def spelled(things: Sequence[Thing]) -> List[Tuple[int, str]]:
    """Words written one letter to a label, put back together."""
    out: List[Tuple[int, str]] = []
    start = 0
    for i in range(1, len(things) + 1):
        a, b = things[i - 1], things[i] if i < len(things) else None
        joined = b is not None and a.role == b.role and all(
            0 < len(t.text) <= LETTERS for t in (a, b)) and abs(b.x - a.x - a.w) < BESIDE and (
            abs(a.y + a.h / 2 - b.y - b.h / 2) < a.h / 2)
        if not joined:
            if i - start > 1:
                out.append((start, "".join(t.text for t in things[start:i])))
            start = i
    return out


@lru_cache(maxsize=50_000)
def wanted_date(goal: str) -> Optional[Tuple[int, int, int]]:
    """The month, day and year the job names, if it names one date."""
    found = _DATE.findall(goal)
    return tuple(int(v) for v in found[0]) if len(found) == 1 else None  # type: ignore[return-value]


def shown_month(things: Sequence[Thing]) -> Optional[Tuple[int, int]]:
    """The month and year an open calendar shows."""
    for a, b in zip(things, things[1:]):
        if a.text.lower() in MONTHS and re.fullmatch(r"\d{4}", b.text):
            return MONTHS.index(a.text.lower()) + 1, int(b.text)
    return None
