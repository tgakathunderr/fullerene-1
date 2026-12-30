"""A sensible rule written by hand, and pure chance.

The senses already say which labels the job names, so a rule that simply does what is named,
in order, must be beaten before anything learned can be called a skill."""
from __future__ import annotations

from typing import List, Sequence

import numpy as np

from fullerene.senses import KINDS, MENTION, PLACE, ROLES, STATE, THING, View

_STATE = KINDS + len(ROLES)
_MENTION = _STATE + STATE + PLACE
_LINKS = _MENTION + MENTION
_SOURCE = KINDS + THING
FILLED, TOUCHED = _STATE + 5, _STATE + 3
SAID, EXACT, QUOTED = _MENTION, _MENTION + 1, _MENTION + 2
NEXT = _LINKS + 1  # the first thing the job names that has not been done yet
BUTTON = KINDS + ROLES.index("button")
TYPED_QUOTED, BESIDE, TURNED_UP, TURNED_LOW, USED = (
    _SOURCE + 4, _SOURCE + 10, _SOURCE + 2, _SOURCE + 3, _SOURCE + 12)


class Rule:
    """Fill empty boxes with the words the job gives for them, then click what it names, in
    the order it names them, and then whatever has not been tried."""

    def choose(self, views: Sequence[View], daring: Sequence[float]) -> List[int]:
        return [int(self._score(v.rows.astype(np.float32) / 100.0).argmax()) for v in views]

    @staticmethod
    def _score(r: np.ndarray) -> np.ndarray:
        typing, clicking = r[:, 1], r[:, 0]
        fits = r[:, BESIDE] * 2 + r[:, TYPED_QUOTED] - 3 * (
            r[:, TURNED_UP] + r[:, TURNED_LOW] + r[:, USED])
        fill = typing * (np.where(fits > 0.5, 20 + fits, -5) - 40 * r[:, FILLED])
        named = 10 * r[:, NEXT] + 2 * r[:, QUOTED] + r[:, EXACT] + r[:, SAID]
        fresh = 1 - 2 * r[:, TOUCHED]
        last_resort = 0.5 * r[:, BUTTON]
        return np.where(typing > 0, fill, clicking * (named * (1 - r[:, TOUCHED]) + fresh
                                                     + last_resort))


class Chance:
    """Any open act, all as likely."""

    def __init__(self, seed: int = 0) -> None:
        self.rng = np.random.default_rng(seed)

    def choose(self, views: Sequence[View], daring: Sequence[float]) -> List[int]:
        return [int(self.rng.integers(len(v.rows))) for v in views]
