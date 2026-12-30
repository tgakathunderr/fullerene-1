"""Words: how the brain reads the job and the labels on a screen.

There is no language model here. A job is split into words; each word is known by a hash of
its letters, by where it stands, and by whether the screen shows it too."""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from functools import lru_cache
from typing import FrozenSet, List, Tuple

import numpy as np

EDGES = "\"'`.,:;!?()[]<>"
_WORD = re.compile(r"\S+")
_PART = re.compile(r"[^\W_]+|[@#$%&+*/<>=x-]", re.UNICODE)
_CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
_QUOTED = re.compile(r"\"([^\"]+)\"")
LONGEST_RUN = 3  # words in the longest unquoted phrase that might be typed


@dataclass(frozen=True, slots=True)
class Phrase:
    """Some words of the job that might be meant literally."""

    text: str
    start: int  # first word, counted from the front
    end: int  # one past the last word
    quoted: bool


@dataclass(frozen=True)
class Job:
    """The job, read once."""

    text: str
    words: Tuple[str, ...]  # as written, without the punctuation around them
    low: Tuple[str, ...]  # the same in small letters
    phrases: Tuple[Phrase, ...]
    quoted: FrozenSet[str]
    known: FrozenSet[str]  # every word and part of a word in the job, in small letters


@lru_cache(maxsize=200_000)
def parts(text: str) -> Tuple[str, ...]:
    """A label's words in small letters, with joined-up names taken apart."""
    return tuple(p.lower() for p in _PART.findall(_CAMEL.sub(" ", text)))


def _telling(word: str, first: bool) -> bool:
    """Looks like a name, a number or a code rather than plain prose."""
    return any(c.isdigit() for c in word) or (not first and any(c.isupper() for c in word))


@lru_cache(maxsize=50_000)
def read(goal: str) -> Job:
    spans = [(m.start(), m.end()) for m in _WORD.finditer(goal)]
    raw = [goal[a:b] for a, b in spans]
    words = tuple(w.strip(EDGES) or w for w in raw)
    begins = [i == 0 or raw[i - 1][-1] in ".!?" for i in range(len(raw))]
    phrases: List[Phrase] = []
    for m in _QUOTED.finditer(goal):
        inside = [i for i, (a, b) in enumerate(spans) if a < m.end() and b > m.start()]
        phrases.append(Phrase(m.group(1), inside[0], inside[-1] + 1, True))
    taken = {p.text for p in phrases}
    for i, w in enumerate(words):
        if w not in taken:
            phrases.append(Phrase(w, i, i + 1, False))
            taken.add(w)
    for size in range(2, LONGEST_RUN + 1):
        for i in range(len(words) - size + 1):
            run = goal[spans[i][0]:spans[i + size - 1][1]].strip(EDGES)
            ended = any(raw[j][-1] in ".!?\"" for j in range(i, i + size - 1))
            if run in taken or ended or "\"" in run:
                continue
            if _telling(words[i], begins[i]) and (
                    size == 2 or _telling(words[i + size - 1], False)):
                phrases.append(Phrase(run, i, i + size, False))
                taken.add(run)
    known = frozenset(p for w in words for p in (w.lower(), *parts(w)))
    return Job(goal, words, tuple(w.lower() for w in words), tuple(phrases),
               frozenset(p.text for p in phrases if p.quoted), known)


@lru_cache(maxsize=200_000)
def _place(word: str, size: int, salt: int) -> Tuple[int, float]:
    code = zlib.crc32(f"{salt}:{word}".encode("utf-8"))
    return code % size, 1.0 if (code >> 16) & 1 else -1.0


@lru_cache(maxsize=100_000)
def sketch(words: Tuple[str, ...], size: int, salt: int) -> np.ndarray:
    """A few words as a pattern of ``size`` numbers. The same words always look the same,
    and different ones almost always look different. Do not write into it."""
    out = np.zeros(size, dtype=np.float32)
    for word in words:
        for k in range(2):  # two marks each, so two words seldom look alike
            at, sign = _place(word, size, salt + k)
            out[at] += sign
    return np.clip(out, -1.0, 1.0)
