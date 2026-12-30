"""The senses: a look at the screen becomes numbers, one row for each thing that could be done.

The brain weighs possible actions side by side, as a primate's brain holds several reaches
ready at once and lets them compete (Cisek 2007). So the screen is not flattened into one long
picture. Every possible act (click this, type that here) gets its own row, saying what the
thing is, where it is, what state it is in, and how it relates to the words of the job. A
second pattern, the scene, is shared by all rows.

These senses are built by hand, the way an eye is built before it sees. They name no task and
hold no answer: what to do about what is sensed is left entirely to the brain."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Dict, List, NamedTuple, Optional, Sequence, Tuple

import numpy as np

from fullerene.figures import (CALLED, asked_for, number, places, read_off, shown_month,
                               suits, wanted_date)
from fullerene.looks import DRAWN, described, fits, looks
from fullerene.screen import Act, Screen, Thing
from fullerene.sources import BOXES, CUE, HEAD, SAME_ROW, Sources, near, shared
from fullerene.words import EDGES, Job, parts, read, sketch

GRAIN = 100.0  # senses are kept as whole hundredths, one byte each
MOST_ACTS = 200  # rows for one screen
SHORT = 8  # words in the longest label looked for word by word in the job

ROLES = ("button", "a", "input_text", "input_password", "input_checkbox", "input_radio",
         "input_date", "input_time", "input_number", "textarea", "select", "option", "span", "div",
         "words", "label", "p", "td", "th", "li", "h2", "h3", "img", "rect", "circle", "polygon",
         "text", "tspan", "path", "presentation", "tab", "menuitem", "other")
_ROLE = {r: i for i, r in enumerate(ROLES)}
LABEL, TAGS, JOB, AROUND, TILES = 64, 24, 128, 32, 48

# Where each group of senses sits in a thing's row.
STATE = 11
PLACE = 9
MENTION = 9 + 2 * CUE
LINKS = 6 + 9
ROW = 5 + CUE
ABOVE = 5
OWN = 9
FIGURES = OWN + 8  # its own number, then that of the nearest one of another kind
THING = len(ROLES) + STATE + PLACE + MENTION + LINKS + ROW + ABOVE + FIGURES + LABEL + TAGS
SOURCE = HEAD + 3 * CUE + ROW
MENTION_AT = len(ROLES) + STATE + PLACE
LINKS_AT = MENTION_AT + MENTION
FIGURES_AT = LINKS_AT + LINKS + ROW + ABOVE
KINDS = 2  # click, type
ROWS = KINDS + THING + SOURCE
SOFAR = 2 * HEAD + 8 + 9 + 3  # what the boxes hold, what has been done, what was done last
MONTH = 4  # how an open calendar stands to the date the job names
SCENE = JOB + AROUND + TILES + 10 + MONTH + SOFAR


class Mention(NamedTuple):
    """How a label stands to the words of the job."""

    at: int  # the job's word where it starts, or -1
    exact: bool
    quoted: bool
    share: float  # of the label's words that the job also has
    size: int  # words in the label


@dataclass(frozen=True)
class View:
    """One look, ready for the brain."""

    scene: np.ndarray  # (SCENE,) int8
    rows: np.ndarray  # (acts, ROWS) int8
    acts: Tuple[Act, ...]


NOWHERE = Mention(-1, False, False, 0.0, 0)


@lru_cache(maxsize=300_000)
def mention(goal: str, label: str) -> Mention:
    job, bare = read(goal), label.strip(EDGES + " ")
    if not bare:
        return NOWHERE
    pieces = parts(label)
    share = sum(p in job.known for p in pieces) / len(pieces) if pieces else 0.0
    words = [w.strip(EDGES) or w for w in label.split()]
    for phrase in job.phrases:
        if phrase.quoted and phrase.text.strip(EDGES).lower() == bare.lower():
            return Mention(phrase.start, phrase.text.strip(EDGES) == bare, True, 1.0, len(words))
    if len(words) > SHORT:
        return Mention(-1, False, False, share, len(words))
    low = tuple(w.lower() for w in words)
    for i in range(len(job.low) - len(low) + 1):
        if job.low[i:i + len(low)] == low:
            return Mention(i, job.words[i:i + len(low)] == tuple(words), False, 1.0, len(words))
    return Mention(-1, False, False, share, len(words))


def _done(t: Thing) -> bool:
    return t.on or t.touched > 0


def _figures(job: Job, things: Sequence[Thing]) -> np.ndarray:
    """What the numbers on the screen say of each other, each among its own kind."""
    out = np.zeros((len(things), FIGURES), dtype=np.float32)
    values = np.array([number(t.text) for t in things])
    has = np.flatnonzero(~np.isnan(values))
    if not len(has):
        return out
    wanted, date = described(job.words), wanted_date(job.text)
    many = sum(fits(t, wanted) for t in things if t.role in DRAWN) if wanted else -1
    kinds: Dict[Tuple[str, str], int] = {}
    kind = np.array([kinds.setdefault((t.role, t.kind), len(kinds)) for t in things])
    for k in set(kind[has].tolist()):
        group = has[kind[has] == k]
        order = np.unique(values[group])
        left = [values[i] for i in group if not _done(things[i])]
        for i in group:
            v = values[i]
            rank = np.searchsorted(order, v) / max(len(order) - 1, 1)
            out[i, :OWN] = (1.0, rank, v == order[0], v == order[-1], float(v % 2 == 0),
                            bool(left) and v == min(left), suits(v, job.text),
                            date is not None and v == date[1],
                            v == many)
    middle = np.array([t.y + t.h / 2 for t in things])
    across = np.array([t.x + t.w / 2 for t in things])
    down = middle[:, None] - middle[has][None, :]
    level = np.abs(down) < SAME_ROW
    far = np.where(level, np.abs(across[:, None] - across[has][None, :]),
                   np.where(down > 0, 1000.0 + down, np.inf))
    far[kind[:, None] == kind[has][None, :]] = np.inf
    nearest = far.argmin(axis=1)
    for i in np.flatnonzero(np.isfinite(far.min(axis=1))):
        out[i, OWN] = level[i, nearest[i]]
        out[i, OWN + 1:] = out[has[nearest[i]], :7]
    return out


def _places(things: Sequence[Thing], screen: Screen) -> np.ndarray:
    out = np.zeros((len(things), PLACE), dtype=np.float32)
    many: Dict[str, int] = {}
    for t in things:
        many[t.role] = many.get(t.role, 0) + 1
    met: Dict[str, int] = {}
    for i, t in enumerate(things):
        nth = met.get(t.role, 0)
        met[t.role] = nth + 1
        out[i] = ((t.x + t.w / 2) / screen.width, (t.y + t.h / 2) / screen.height,
                  t.w / screen.width, t.h / screen.height, i / 40.0, nth / 10.0, nth == 0,
                  nth == many[t.role] - 1, many[t.role] / 20.0)
    return out


def _order(job: Job, things: Sequence[Thing]) -> np.ndarray:
    """Whether the job means this thing by its place in a row, its kind or its looks, and
    whether its label is the word for something else on the screen, or begins or ends with
    words the job quotes, and whether it stands where the job says on a chart."""
    out = np.zeros((len(things), 9), dtype=np.float32)
    out[:, 7:] = read_off(job.text, things)
    quoted = tuple(q.lower() for q in job.quoted)
    asked, wanted = places(job.low), described(job.words)
    seen = {word for t in things if t.role in DRAWN for word in looks(t)}
    many: Dict[str, int] = {}
    for t in things:
        many[t.role] = many.get(t.role, 0) + 1
    met = dict.fromkeys(many, 0)
    for i, t in enumerate(things):
        nth, met[t.role] = met[t.role], met[t.role] + 1
        out[i, :7] = (*asked_for(t, nth, many[t.role], asked),
                  bool(CALLED.get(t.role, set()) & job.known), fits(t, wanted),
                  t.text.lower() in seen, bool(quoted) and t.text.lower().startswith(quoted),
                  bool(quoted) and t.text.lower().endswith(quoted))
    return out


def _links(job: Job, things: Sequence[Thing], said: Sequence[Mention]) -> Tuple[
        np.ndarray, np.ndarray, np.ndarray]:
    """What the job says about the things around each thing: on its line, and above it."""
    n = len(things)
    row, above = np.zeros((n, ROW), np.float32), np.zeros((n, ABOVE), np.float32)
    told = np.array([m.at >= 0 for m in said])
    middle = np.array([t.y + t.h / 2 for t in things])
    order = np.zeros((n, LINKS), np.float32)
    waiting = sorted(said[i].at for i in range(n) if told[i] and not _done(things[i]))
    for i in range(n):
        if told[i]:
            ahead = sum(a < said[i].at for a in waiting)
            order[i, 0] = ahead / 5.0
            order[i, 1] = ahead == 0 and not _done(things[i])
        order[i, 2] = len(waiting) / 5.0
    mates = (np.abs(middle[:, None] - middle[None, :]) < SAME_ROW) & told[None, :]
    np.fill_diagonal(mates, False)
    last, since = -1, {}
    for i, t in enumerate(things):
        found = np.flatnonzero(mates[i])
        if len(found):
            j = int(max(found, key=lambda k: (said[k].quoted, said[k].exact, said[k].size)))
            row[i, :5] = (1.0, said[j].exact, said[j].quoted, len(found) / 4.0, j < i)
            row[i, 5:] = near(job, said[j].at - 1)
        if last >= 0:
            likeness = (t.role, t.kind or t.text)
            above[i] = (1.0, said[last].exact, min(i - last, 20) / 20.0,
                        likeness not in since, said[last].at / 20.0)
            since[likeness] = True
        if told[i] and (said[i].exact or said[i].quoted):
            last, since = i, {}
    return row, above, order


def _things(job: Job, screen: Screen) -> Tuple[np.ndarray, List[Mention], np.ndarray]:
    """One row of senses for each thing on the screen."""
    things = screen.things
    said = [mention(job.text, t.text or t.name) for t in things]
    row, above, order = _links(job, things, said)
    out = np.zeros((len(things), THING), dtype=np.float32)
    places, figures = _places(things, screen), _figures(job, things)
    ordinal = _order(job, things)
    for i, (t, m) in enumerate(zip(things, said)):
        out[i, _ROLE.get(t.role, len(ROLES) - 1)] = 1.0
        at = len(ROLES)
        up = things[t.up] if 0 <= t.up < len(things) else None
        out[i, at:at + STATE] = (
            t.on, t.focus, t.off, t.touched > 0, min(t.touched, 4) / 4.0, bool(t.value),
            bool(t.value) and mention(job.text, t.value).at >= 0, t.hand, t.away,
            up is not None and _done(up), t.last)
        at += STATE
        out[i, at:at + PLACE] = places[i]
        at += PLACE
        out[i, at:at + 9] = (m.at >= 0, m.exact, m.quoted, m.share, max(m.at, 0) / 20.0,
                             min(m.size, 10) / 10.0, min(len(t.text), 40) / 40.0,
                             bool(t.text), m.at >= 0 and m.at + m.size >= len(job.words))
        if m.at >= 0:
            out[i, at + 9:at + 9 + CUE] = near(job, m.at - 1)
            out[i, at + 9 + CUE:at + 9 + 2 * CUE] = near(job, m.at + max(m.size, 1))
        at += MENTION
        seems, tags = looks(t), parts(t.kind)
        order[i, 3:6] = (shared(seems, job.low), sum(s in job.known for s in seems) / 3.0,
                         shared(tags, job.low))
        order[i, 6:] = ordinal[i]
        out[i, at:at + LINKS] = order[i]
        at += LINKS
        out[i, at:at + ROW], at = row[i], at + ROW
        out[i, at:at + ABOVE], at = above[i], at + ABOVE
        out[i, at:at + FIGURES], at = figures[i], at + FIGURES
        out[i, at:at + LABEL] = sketch(parts(t.text or t.name)[:12], LABEL, 23)
        out[i, at + LABEL:] = sketch(tags[:8], TAGS, 37)
    return out, said, row


def _so_far(job: Job, screen: Screen, said: Sequence[Mention], things: np.ndarray,
            sources: Sources) -> np.ndarray:
    """What this job has come to so far. Every act feels it, so that pressing a button can be
    worth more once the boxes hold the right words."""
    out = np.zeros(SOFAR, dtype=np.float32)
    boxes = [i for i, t in enumerate(screen.things) if t.role in BOXES and t.value]
    if boxes:
        held = np.stack([sources.held(i) for i in boxes])
        out[:HEAD], out[HEAD:2 * HEAD] = held.mean(axis=0), held.min(axis=0)
    told, seems, at = MENTION_AT, LINKS_AT + 3, 2 * HEAD
    done = [i for i, t in enumerate(screen.things) if t.role not in BOXES and _done(t)]
    if done:
        named = [i for i in done if said[i].at >= 0]
        out[at:at + 8] = (min(len(done), 5) / 5.0, min(len(named), 5) / 5.0,
                          min(len(done) - len(named), 5) / 5.0,
                          sum(said[i].exact for i in done) / len(done),
                          sum(said[i].quoted for i in done) / len(done),
                          *things[done][:, seems:seems + 3].mean(axis=0))
    last = next((i for i, t in enumerate(screen.things) if t.last), -1)
    if last >= 0:
        out[at + 8:at + 17] = things[last, told:told + 9]
        out[at + 17:] = (screen.things[last].role in BOXES, things[last, seems],
                    things[last, FIGURES_AT])
    return out


def _month(job: Job, things: Sequence[Thing]) -> Tuple[bool, bool, bool, bool]:
    """Whether a calendar is open, and whether it shows the wanted month, a later or an
    earlier one."""
    shown, date = shown_month(things), wanted_date(job.text)
    if shown is None or date is None:
        return shown is not None, False, False, False
    now, want = (shown[1], shown[0]), (date[2], date[0])
    return True, now == want, now > want, now < want


def _named(things: Tuple[Thing, ...]) -> Tuple[Thing, ...]:
    """A box with no name of its own goes by the words nearest to it."""
    bare = [i for i, t in enumerate(things) if t.role in BOXES and not t.name]
    words = [t for t in things if t.text and t.role not in BOXES
             and t.role not in ("button", "a", "option") and not t.hand]
    if not bare or not words:
        return things

    def gap(a: Thing, b: Thing) -> float:
        return (max(a.x - b.x - b.w, b.x - a.x - a.w, 0.0)
                + max(a.y - b.y - b.h, b.y - a.y - a.h, 0.0))
    out = list(things)
    for i in bare:
        out[i] = replace(things[i], name=min(words, key=lambda w: gap(things[i], w)).text)
    return tuple(out)


def _scene(job: Job, screen: Screen, said: Sequence[Mention], longest: int,
           so_far: np.ndarray) -> np.ndarray:
    things = screen.things
    out = np.zeros(SCENE, dtype=np.float32)
    out[:JOB] = sketch(job.low, JOB, 53)
    shown = tuple(sorted({p for t in things[:40] for p in parts(t.text)[:2]}))[:24]
    tiles = tuple(f"{i}:{t.kind}" for i, t in enumerate(things[:20]) if t.kind and not t.text)
    out[JOB:JOB + AROUND] = sketch(shown, AROUND, 61)
    out[JOB + AROUND:JOB + AROUND + TILES] = sketch(tiles, TILES, 67)
    boxes = [t for t in things if t.role in BOXES]
    told = [not _done(t) for t, m in zip(things, said) if m.at >= 0]
    out[-SOFAR:] = so_far
    out[-SOFAR - MONTH:-SOFAR] = _month(job, things)
    out[JOB + AROUND + TILES:-SOFAR - MONTH] = (
        screen.steps / longest, screen.changed, min(len(things), 60) / 60.0,
        min(len(boxes), 4) / 4.0, sum(not b.value for b in boxes) / max(len(boxes), 1),
        min(sum(told), 5) / 5.0, min(len(told) - sum(told), 5) / 5.0,
        min(sum(t.on for t in things), 5) / 5.0, min(len(job.words), 30) / 30.0,
        any(t.focus for t in things))
    return out


def _bytes(x: np.ndarray) -> np.ndarray:
    return np.round(np.clip(x, -1.0, 1.0) * GRAIN).astype(np.int8)


def see(screen: Screen, longest: int = 15) -> Optional[View]:
    """Everything the brain gets to know about this moment; None if there is nothing to act on."""
    if not screen.things:
        return None
    screen = replace(screen, things=_named(screen.things))
    job = read(screen.goal)
    things, said, row = _things(job, screen)
    sources = Sources(job, screen, row)
    acts = [Act("click", i) for i, t in enumerate(screen.things) if not t.off]
    clicks, typed = len(acts), []  # type: int, List[np.ndarray]
    for box, t in enumerate(screen.things):
        if t.role in BOXES and not t.off and not t.fixed:
            more, rows = sources.typing(box)
            acts += more
            typed += rows
    if not acts:
        return None
    out = np.zeros((len(acts), ROWS), dtype=np.float32)
    out[:clicks, 0] = 1.0
    out[clicks:, 1] = 1.0
    out[:, KINDS:KINDS + THING] = things[[a.at for a in acts]]
    if typed:
        out[clicks:, KINDS + THING:] = np.stack(typed)
    keep = min(len(acts), MOST_ACTS)
    scene = _scene(job, screen, said, longest, _so_far(job, screen, said, things, sources))
    return View(_bytes(scene), _bytes(out[:keep]), tuple(acts[:keep]))
