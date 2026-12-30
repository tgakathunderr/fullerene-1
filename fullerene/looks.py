"""What a thing looks like, in the plain words a person would use: its colour, shape, size."""
from __future__ import annotations

import colorsys
import re
from functools import lru_cache
from typing import Tuple

from fullerene.screen import Thing

_RGB = re.compile(r"rgba?\((\d+), *(\d+), *(\d+)")
_NAMED = {"red", "green", "blue", "yellow", "orange", "purple", "pink", "black", "white", "grey",
          "gray", "cyan", "magenta", "brown", "aqua", "violet", "lime", "olive"}
_SHAPES = {"rect": ("rectangle", "shape", "square"), "circle": ("circle", "shape"),
           "polygon": ("triangle", "shape"), "ellipse": ("ellipse", "shape")}
DARK, PALE = 0.4, 0.75  # how light a colour is, from 0 to 1
_WHEEL = (  # up to this many degrees round: what the dark, the full and the pale colour is called
    (18, ("red",), ("red",), ("pink",)), (42, ("brown",), ("orange",), ("orange",)),
    (70, ("olive",), ("yellow",), ("yellow",)), (165, ("green",), ("green", "lime"), ("green",)),
    (200, ("cyan", "aqua"), ("cyan", "aqua"), ("cyan", "aqua")), (258, ("blue",), ("blue",), ("blue",)),
    (290, ("purple",), ("purple", "violet"), ("violet",)),
    (345, ("purple",), ("magenta",), ("pink", "violet")), (361, ("red",), ("red",), ("pink",)))
SMALL, LARGE = 14.0, 17.0  # pixels: the longer side of a drawn shape


@lru_cache(maxsize=20_000)
def colour_names(colour: str) -> Tuple[str, ...]:
    low = colour.strip().lower()
    if low in _NAMED:
        return ("grey", "gray") if low in ("grey", "gray") else (low,)
    found = _RGB.match(low)
    if found:
        r, g, b = (int(v) / 255.0 for v in found.groups())
    elif re.fullmatch(r"#[0-9a-f]{6}", low):
        r, g, b = (int(low[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    else:
        return ()
    hue, light, strong = colorsys.rgb_to_hls(r, g, b)
    if light > 0.95:
        return ("white",)
    if light < 0.08:
        return ("black",)
    if strong < 0.12:
        return ("grey", "gray")
    turn = hue * 360.0
    return next(names[(light > DARK) + (light > PALE)] for until, *names in _WHEEL if turn < until)


@lru_cache(maxsize=50_000)
def _looks(role: str, text: str, colour: str, tall: float) -> Tuple[str, ...]:
    out = list(colour_names(colour)) + list(_SHAPES.get(role, ()))
    if role == "text" and len(text) == 1:
        out.append("digit" if text.isdigit() else "letter")
    if role in _SHAPES or role == "text":
        out.append("small" if tall < SMALL else "large" if tall > LARGE else "medium")
    return tuple(out)


def looks(t: Thing) -> Tuple[str, ...]:
    return _looks(t.role, t.text, t.colour, round(max(t.w, t.h)))


_STEMS = {w[:5] for w in _NAMED | {"small", "large", "medium", "digit", "letter"}
          | {name for names in _SHAPES.values() for name in names}}
DRAWN = frozenset((*_SHAPES, "text"))
_NOT_PLURAL = frozenset(("is", "as", "us"))


@lru_cache(maxsize=20_000)
def described(words: Tuple[str, ...]) -> Tuple[str, ...]:
    """The words of a job that say what something looks like, cut to their first five letters.
    "Gs" and "9s" stand for the letter G and the digit 9, kept as "=G" and "=9"."""
    named = {"=" + w[0] for w in words if len(w) == 2 and w[1] == "s" and w[0].isalnum()
             and w.lower() not in _NOT_PLURAL}
    return tuple(sorted(({w.lower()[:5] for w in words} & _STEMS) | named))


def fits(t: Thing, wanted: Tuple[str, ...]) -> bool:
    """Whether a thing looks every way the job says."""
    return bool(wanted) and set(wanted) <= {w[:5] for w in looks(t)} | {"=" + t.text}
