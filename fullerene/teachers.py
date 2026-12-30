"""Someone who can do some of the taught tasks, and shows a pupil how when it keeps failing.

These are plain hand-written rules, one for a kind of page. Only school uses them: the brain
never sees a rule, only a job that somebody else did and what came of it, and it learns from
that exactly as it learns from its own. No task that is kept back for the exam has a teacher."""
from __future__ import annotations

import re
from typing import Callable, Dict, List, Optional, Sequence

from fullerene.screen import Act, Screen, Thing

Teacher = Callable[[Screen], Optional[Act]]
Test = Callable[[Thing], bool]
TEXT_BOXES = ("input_text", "input_password", "input_number", "textarea")
_QUOTED = re.compile(r'"([^"]*)"')
_NTH = re.compile(r"(\d+)(?:st|nd|rd|th) ")


def _all(screen: Screen, test: Test) -> List[int]:
    return [i for i, t in enumerate(screen.things) if test(t)]


def _click(screen: Screen, test: Test) -> Optional[Act]:
    """Click the first thing that fits, if there is one."""
    return next((Act("click", i) for i in _all(screen, test)), None)


def _press(screen: Screen, *labels: str) -> Optional[Act]:
    return _click(screen, lambda t: t.text in labels)


def _fill(screen: Screen, boxes: Sequence[int], texts: Sequence[str]) -> Optional[Act]:
    """Type the next text that is not in its box yet."""
    return next((Act("type", b, w) for b, w in zip(boxes, texts)
                 if screen.things[b].value != w), None)


def _boxes(screen: Screen) -> List[int]:
    return _all(screen, lambda t: t.role in TEXT_BOXES)


def login(screen: Screen) -> Optional[Act]:
    return _fill(screen, _boxes(screen), _QUOTED.findall(screen.goal)) or _press(screen, "Login")


def read_table(screen: Screen) -> Optional[Act]:
    cells = [t.text for t in screen.things if t.role == "td"]
    known = dict(zip(cells[::2], cells[1::2]))
    boxes = _boxes(screen)
    wanted = [known.get(screen.things[b].name.rstrip(":"), "") for b in boxes]
    return _fill(screen, boxes, wanted) or _press(screen, "Submit")


def odd_or_even(screen: Screen) -> Optional[Act]:
    for i in _all(screen, lambda t: "display-number" in t.kind):
        right = i + 1 if int(screen.things[i].text) % 2 == 0 else i - 1
        if not screen.things[right].touched:
            return Act("click", right)
    return _press(screen, "Submit")


def tick_and_type(screen: Screen) -> Optional[Act]:
    which, box = (int(n) - 1 for n in _NTH.findall(screen.goal))
    dot = _all(screen, lambda t: t.role == "input_radio")[which]
    if not screen.things[dot].on:
        return Act("click", dot)
    return (_fill(screen, _boxes(screen)[box:box + 1], _QUOTED.findall(screen.goal))
            or _press(screen, "Submit"))


def tick_named(screen: Screen) -> Optional[Act]:
    named = re.sub(r"^Select | and click.*$", "", screen.goal).split(", ")
    return (_click(screen, lambda t: t.role == "input_checkbox" and t.name in named and not t.on)
            or _press(screen, "Submit"))


def posts(screen: Screen) -> Optional[Act]:
    """"Like" or "share" some or all of one person's posts."""
    who = re.search(r"@\w+", screen.goal)
    button = _QUOTED.findall(screen.goal)[0].lower()
    many = re.search(r"on (\d+) post", screen.goal)
    theirs = _all(screen, lambda t: who is not None and t.text == who[0])
    for i in theirs[:int(many[1]) if many else None]:
        at = next((j for j in range(i, len(screen.things))
                   if button in screen.things[j].kind.split()), None)
        if at is not None and not screen.things[at].touched:
            return Act("click", at)
    return _press(screen, "Submit")


def order(screen: Screen) -> Optional[Act]:
    """Add dishes by name, or some that carry a mark such as "vegan"."""
    dishes = _all(screen, lambda t: t.kind == "item-name")
    ends = dishes[1:] + [len(screen.things)]
    some = re.match(r"Order (\d+) items? that (?:is|are) (.+?)\.?$", screen.goal)
    named = screen.goal.split(": ")[-1].split(", ")
    due = int(some[1]) if some else len(named)
    for start, end in zip(dishes, ends):
        dish = screen.things[start:end]
        fits = any(t.name == some[2] for t in dish) if some else dish[0].text in named
        if fits and due > 0:
            due -= 1
            plus = next(start + k for k, t in enumerate(dish) if t.text == "+")
            if not screen.things[plus].touched:
                return Act("click", plus)
    return _click(screen, lambda t: t.role == "button" and t.text.startswith("Order"))


def _names(screen: Screen) -> List[str]:
    """Who sent the mail and who it is for, going by the words around the names."""
    goal = screen.goal
    senders = {t.text for t in screen.things if "email-sender" in t.kind}
    names = [w for w in re.findall(r"[A-Z][a-z]+(?:-[A-Z][a-z]+)?", goal)]
    told = re.search(r"(?:from|by|that) ([A-Z]\w+)|([A-Z]\w+)'s|email ([A-Z]\w+) sent", goal)
    if told and next(g for g in told.groups() if g) in names:
        sender = next(g for g in told.groups() if g)
    else:
        sender = next((n for n in names if n in senders), "")
    others = [n for n in names[::-1] if n != sender and n not in _COMMON]
    return [sender, others[0] if others else ""]


_COMMON = frozenset(("Find", "Forward", "Send", "Please", "Can", "Could", "Copy", "Ask", "The", "I",
                     "Give", "Locate", "Automatically", "Look", "Navigate", "Open", "Search",
                     "Email", "Emails", "Retrieve", "Share", "Take", "In", "My", "You", "Pass"))


def mail(screen: Screen) -> Optional[Act]:
    """Delete, star, answer or pass on one mail."""
    goal, (sender, other) = screen.goal, _names(screen)
    said = _QUOTED.findall(goal)
    for way, words in (("reply", said[:1]), ("forward", [other])):
        send = _click(screen, lambda t: t.id == f"send-{way}")
        if send is not None:
            box = _all(screen, lambda t: t.id == "reply-text" if way == "reply"
                       else t.kind == "forward-sender")
            return _fill(screen, box, words) or send
    mark = "trash" if "delete" in goal else "star" if "important" in goal else None
    if mark is None:
        way = _press(screen, "Reply" if said else "Forward")
        if way is not None:
            return way
    at = next(iter(_all(screen, lambda t: t.text == sender and "email-sender" in t.kind)), None)
    if at is None or mark is None:
        return None if at is None else Act("click", at)
    return next((Act("click", j) for j in range(at, len(screen.things))
                 if mark in screen.things[j].kind.split()), None)


def copy(screen: Screen) -> Optional[Act]:
    """Type a text area's text, or the last word of it, into the box below."""
    areas = _all(screen, lambda t: t.role == "textarea")
    nth = _NTH.search(screen.goal)
    text = screen.things[areas[int(nth[1]) - 1 if nth else 0]].value
    if "last word" in screen.goal:
        text = text.split()[-1].strip(".,")
    box = _all(screen, lambda t: t.role == "input_text")
    return _fill(screen, box, [text]) or _press(screen, "Submit")


def shades(screen: Screen) -> Optional[Act]:
    want = ("red", "green", "blue").index(screen.goal.split("shades of ")[1].split()[0])

    def fits(t: Thing) -> bool:
        light = [int(n) for n in re.findall(r"\d+", t.colour)[:3]]
        return (t.role == "span" and not t.touched and len(light) == 3
                and light[want] == max(light))
    return _click(screen, fits) or _press(screen, "Submit")


def film(screen: Screen) -> Optional[Act]:
    """Fill in a search form whose boxes stand in any order and go by several names."""
    told = re.search(r"for (.+?) movies directed by (.+?) from year (\d+)", screen.goal)
    if told is None:
        return None
    kinds = ((r"genre", told[1]), (r"direct", told[2]), (r"year|date", told[3]))
    boxes = _boxes(screen)
    names = [t.text for t in screen.things
             if t.role not in TEXT_BOXES and any(re.search(k, t.text, re.I) for k, _ in kinds)]
    if len(names) != len(boxes):
        names = [screen.things[b].name for b in boxes]
    texts = [next((w for k, w in kinds if re.search(k, n, re.I)), "") for n in names]
    return _fill(screen, boxes, texts) or Act("click", len(screen.things) - 1)


def coordinate(screen: Screen) -> Optional[Act]:
    where = re.search(r"\(.+?\)", screen.goal)
    return _click(screen, lambda t: where is not None and t.id == where[0])


def guess(screen: Screen) -> Optional[Act]:
    """Walk up or down from the last guess, going by the latest hint."""
    box = _boxes(screen)[0]
    hint = re.search(r"(higher|lower) than\D*(\d)", " ".join(t.text for t in screen.things))
    n = 4 if hint is None else int(hint[2]) + (1 if hint[1] == "higher" else -1)
    return _fill(screen, [box], [str(n)]) or _press(screen, "Submit")


def _flight_result(screen: Screen) -> Optional[Act]:
    prices = _all(screen, lambda t: "flight-price" in t.kind)
    if not prices:
        return None
    if "cheapest" in screen.goal:
        cost = [int(re.sub(r"\D", "", screen.things[i].text)) for i in prices]
    else:
        spans = [screen.things[i].text for i in _all(screen, lambda t: "time-duration" in t.kind)]
        cost = [60 * int(h) + int(m) for h, m in (re.findall(r"\d+", s) for s in spans)]
    return Act("click", prices[cost.index(min(cost))])


def flight(screen: Screen) -> Optional[Act]:
    told = re.search(r"from: (.*?) to: (.*?) on (\d+)/(\d+)/\d+", screen.goal)
    chosen = _flight_result(screen)
    if chosen is not None or told is None:
        return chosen
    pick = _click(screen, lambda t: "ui-menu-item" in t.kind)
    if pick is not None:
        return pick
    for box, place in (("flight-from", told[1]), ("flight-to", told[2])):
        at = _all(screen, lambda t: t.id == box)[0]
        if place not in screen.things[at].value:
            return Act("type", at, place)
    month = _all(screen, lambda t: "ui-datepicker-month" in t.kind)
    if month:
        right = screen.things[month[0]].text == ("October", "November", "December")[int(told[3]) - 10]
        return _click(screen, lambda t: t.role == "a" and t.text == (
            str(int(told[4])) if right else "Prev"))
    if not screen.things[_all(screen, lambda t: t.id == "datepicker")[0]].value:
        return _click(screen, lambda t: t.id == "datepicker")
    return _press(screen, "Search")


TEACHERS: Dict[str, Teacher] = {
    "book-flight-nodelay": flight, "click-checkboxes": tick_named, "click-shades": shades,
    "copy-paste-2": copy, "email-inbox": mail, "email-inbox-delete": mail,
    "email-inbox-forward": mail, "email-inbox-forward-nl": mail, "email-inbox-reply": mail,
    "email-inbox-star-reply": mail, "form-sequence-2": tick_and_type, "grid-coordinate": coordinate,
    "guess-number": guess, "login-user": login, "multi-layouts": film, "odd-or-even": odd_or_even,
    "order-food": order, "read-table-2": read_table, "scroll-text": copy,
    "social-media-all": posts, "social-media-some": posts,
}


def shown(page: str, screen: Screen, acts: Sequence[Act]) -> int:
    """Which of the open acts this page's teacher would do; -1 if there is none, or it is lost."""
    teacher = TEACHERS.get(page)
    if teacher is None:
        return -1
    try:
        want = teacher(screen)
    except (IndexError, ValueError, StopIteration):  # a page unlike those the rule was made for
        return -1
    if want is None:
        return -1
    return next((k for k, a in enumerate(acts)
                 if (a.do, a.at, a.text) == (want.do, want.at, want.text)), -1)
