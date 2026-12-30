"""What might be typed into a box, and how each possibility feels.

Words come from the job or from the screen, never from nowhere: there is no language model
here to make them up. The one exception is a box made for numbers, which is offered the digits."""
from __future__ import annotations

from typing import List, NamedTuple, Sequence, Set, Tuple

import numpy as np

from fullerene.figures import (Place, agrees, aloud, asked_for, places, reckon, spelled,
                               told_apart)
from fullerene.screen import Act, Screen, Thing
from fullerene.words import EDGES, Job, Phrase, parts, sketch

FROM_SCREEN = 40  # texts on the screen that might be copied into one box
SAME_ROW = 6.0  # pixels between the middles of two things on one line
CUE = 16  # numbers that carry one neighbouring word
HEAD = 21
AS_IT_IS, RECKONED, SPELLED, DIGIT = range(4)
BOXES = frozenset(("input_text", "input_password", "input_date", "input_time", "input_number",
                   "input_search", "input_email", "input_tel", "input_url", "textarea"))


class Found(NamedTuple):
    """Something on the screen that could be typed."""

    source: int  # which thing it was found on
    text: str
    nth: int  # its place among others like it
    last: bool
    how: int
    asked: bool  # the job asks for that place


def near(job: Job, at: int) -> np.ndarray:
    """The job's word at a place, as a pattern; nothing if it is off either end."""
    return sketch(job.low[at:at + 1] if at >= 0 else (), CUE, 11)


def shared(pieces: Sequence[str], known: Sequence[str]) -> float:
    """Share of some words that appear among others, going by their first five letters."""
    if not pieces:
        return 0.0
    stems = {k[:5] for k in known}
    return sum(p[:5] in stems for p in pieces) / len(pieces)


def forms(phrase: Phrase) -> List[Tuple[str, int]]:
    """Ways to type some words of the job: as written, and if quoted also all large or small."""
    if not phrase.quoted:
        return [(phrase.text, 0)]
    turned = [(phrase.text.upper(), 1), (phrase.text.lower(), 2)]
    return [(phrase.text, 0)] + [(text, k) for text, k in turned if text != phrase.text]


def _single_words(i: int, whole: str, asked: Sequence[Place]) -> List[Found]:
    words = whole.split()
    word = Thing("word")
    meant = [p for p in asked if "word" in p.of]
    return [Found(i, w.strip(EDGES) or w, k, k + 1 == len(words), AS_IT_IS,
                  asked_for(word, k, len(words), meant)[0]) for k, w in enumerate(words)]


def on_screen(job: Job, things: Sequence[Thing], box: int) -> List[Found]:
    """Words on the screen that might be typed: whole labels, whole boxes, the single words of
    a paragraph, the answers to sums, and words spelled out one letter to a label."""
    asked = places(job.low)
    out = [Found(i, text, 0, False, SPELLED, False) for i, text in spelled(things)]
    if things[box].role == "input_number":
        out += [Found(box, str(n), n, False, DIGIT, False) for n in range(10)]
    many = {t.role: 0 for t in things}
    for t in things:
        many[t.role] += 1
    met = dict.fromkeys(many, 0)
    for i, t in enumerate(things):
        nth = met[t.role]
        met[t.role] += 1
        if i == box or t.role in ("button", "label", "option", "select"):
            continue
        whole = t.value if t.role == "textarea" else t.text
        if not whole or t.role in BOXES - {"textarea"}:
            continue
        answer = reckon(whole)
        if answer is not None:
            out.append(Found(i, answer, nth, False, RECKONED, False))
        out.append(Found(i, whole, nth, i + 1 == len(things), AS_IT_IS,
                         asked_for(t, nth, many[t.role], asked)[1]))
        if t.role in ("p", "textarea") and len(whole.split()) > 3:
            out += _single_words(i, whole, asked)
    return out if len(out) <= FROM_SCREEN else out[:FROM_SCREEN - 5] + out[-5:]


class Sources:
    """Everything that could be typed on one screen, and what each possibility feels like."""

    def __init__(self, job: Job, screen: Screen, beside: np.ndarray) -> None:
        self.job, self.things, self.beside = job, screen.things, beside
        self.size = HEAD + 3 * CUE + beside.shape[1]
        self.middles = np.array([t.y + t.h / 2 for t in self.things])
        self.told = told_apart(aloud([t for t in self.things if t.role != "button"]))

    def _held_elsewhere(self, box: int) -> Set[str]:
        return {t.value for i, t in enumerate(self.things) if i != box and t.value}

    def _from_job(self, phrase: Phrase, text: str, turned: int, box: Thing,
                  used: bool) -> np.ndarray:
        job, out = self.job, np.zeros(self.size, dtype=np.float32)
        label = parts(box.name)
        ahead = job.low[max(phrase.start - 3, 0):phrase.start]
        after = job.low[phrase.end:phrase.end + 2]
        out[:17] = (1.0, 0.0, turned == 1, turned == 2, phrase.quoted,
                    any(c.isdigit() for c in text), text[:1].isupper(),
                    (phrase.end - phrase.start) / 3.0, phrase.start / 20.0,
                    min(len(text), 20) / 20.0, shared(label, ahead), shared(label, after), used,
                    box.value == text, phrase.end >= len(job.words), phrase.start == 0,
                    shared(label, job.low[max(phrase.start - 1, 0):phrase.start]))
        out[HEAD:HEAD + CUE] = near(job, phrase.start - 1)
        out[HEAD + CUE:HEAD + 2 * CUE] = near(job, phrase.start - 2)
        out[HEAD + 2 * CUE:HEAD + 3 * CUE] = near(job, phrase.end)
        return out

    def _from_screen(self, found: Found, box: Thing, used: bool) -> np.ndarray:
        out = np.zeros(self.size, dtype=np.float32)
        source, text, nth, last, how, asked = found
        t = self.things[source]
        label = parts(box.name)
        mates = [p for k in np.flatnonzero(np.abs(self.middles - self.middles[source]) < SAME_ROW)
                 if k != source for p in parts(self.things[k].text)] if label else []
        out[:HEAD] = (0.0, 1.0, 0.0, 0.0, bool(t.value), any(c.isdigit() for c in text),
                      text[:1].isupper(), min(len(text.split()), 6) / 6.0, source / 20.0,
                      min(len(text), 40) / 40.0, shared(label, mates), nth / 20.0, used,
                      box.value == text, last, nth == 0, asked, how == RECKONED, how == SPELLED,
                      how == DIGIT, how == DIGIT and agrees(int(text), self.told))
        out[HEAD:HEAD + CUE] = sketch(parts(t.kind)[:4] + (t.role,), CUE, 41)
        out[HEAD + 3 * CUE:] = self.beside[source]
        return out

    def typing(self, box: int) -> Tuple[List[Act], List[np.ndarray]]:
        """Every act of typing into one box, with its senses."""
        acts: List[Act] = []
        rows: List[np.ndarray] = []
        target, held = self.things[box], self._held_elsewhere(box)
        for phrase in self.job.phrases:
            for text, turned in forms(phrase):
                acts.append(Act("type", box, text, (phrase.start, phrase.end)))
                rows.append(self._from_job(phrase, text, turned, target, text in held))
        for found in on_screen(self.job, self.things, box):
            acts.append(Act("type", box, found.text))
            rows.append(self._from_screen(found, target, found.text in held))
        return acts, rows

    def held(self, box: int) -> np.ndarray:
        """What a box holds, sensed the same way as if it were about to be typed there. Where the
        same words stand in several places, the place the job asks for counts first."""
        target = self.things[box]
        used = target.value in self._held_elsewhere(box)
        there = [f for f in on_screen(self.job, self.things, box) if f.text == target.value]
        for found in there:
            if found.asked:
                return self._from_screen(found, target, used)[:HEAD]
        for phrase in self.job.phrases:
            for text, turned in forms(phrase):
                if text == target.value:
                    return self._from_job(phrase, text, turned, target, used)[:HEAD]
        if there:
            return self._from_screen(there[0], target, used)[:HEAD]
        return np.zeros(HEAD, dtype=np.float32)
