"""The browser body: real pages, really clicked and typed in."""
import contextlib
import importlib.util
from pathlib import Path

import pytest

from fullerene.rivals.rule import Rule
from fullerene.screen import Act
from fullerene.senses import see
from fullerene.tasks import KEPT_BACK, OUT_OF_REACH, SCHOOL, TWINS
from fullerene.words import read

pytest.importorskip("playwright")
if importlib.util.find_spec("miniwob") is None:  # only its pages are used, so it is not imported
    pytest.skip("needs the benchmark's pages", allow_module_level=True)
from playwright.sync_api import Error  # noqa: E402

from fullerene.bodies.farm import CRASHES, Farm, Task, pages_root  # noqa: E402


def test_every_page_of_the_benchmark_is_on_exactly_one_list():
    listed = [*SCHOOL, *KEPT_BACK, *TWINS, *OUT_OF_REACH]
    there = {p.stem for p in Path(pages_root(), "miniwob").glob("*.html")}
    assert len(listed) == len(set(listed)) and set(listed) == there


def _find(screen, **wanted):
    return next(i for i, t in enumerate(screen.things)
                if all(getattr(t, k) == v for k, v in wanted.items()))


@pytest.mark.browser
def test_logging_in_by_hand_is_paid():
    with Farm([Task("login-user")], [7]) as farm:
        seen = farm.open()[0]
        user, word = (p.text for p in read(seen.screen.goal).phrases if p.quoted)
        for act in (Act("type", _find(seen.screen, id="username"), user),
                    Act("type", _find(seen.screen, id="password"), word),
                    Act("click", _find(seen.screen, text="Login"))):
            assert seen.paid is None
            seen = farm.step([act], [seen.screen])[0]
        assert seen.paid == 1.0 and seen.finished
        assert seen.screen.steps == 0  # the next job has already begun


@pytest.mark.browser
def test_the_same_seed_draws_the_same_screen():
    looks = []
    for _ in range(2):
        with Farm([Task("click-link"), Task("email-inbox")], [42, 43]) as farm:
            looks.append([s.screen for s in farm.open()])
    assert looks[0] == looks[1]


@pytest.mark.browser
def test_a_job_that_goes_on_too_long_is_ended_and_not_paid():
    with Farm([Task("login-user")], [3], longest=2) as farm:
        seen = farm.open()
        for _ in range(2):
            seen = farm.step([None], [seen[0].screen])
        assert seen[0].paid == -1.0 and not seen[0].finished


@pytest.mark.browser
def test_ticking_a_box_shows_on_the_screen():
    with Farm([Task("click-checkboxes")], [5]) as farm:
        screen = farm.open()[0].screen
        box = _find(screen, role="input_checkbox")
        after = farm.step([Act("click", box)], [screen])[0].screen
        assert after.things[box].on and after.things[box].touched == 1 and after.changed


@pytest.mark.browser
def test_the_hand_written_rule_can_do_simple_jobs():
    with Farm([Task("click-link"), Task("enter-text")], [11, 12]) as farm:
        seen, paid = farm.open(), {0: [], 1: []}
        for _ in range(12):
            picks = [see(s.screen).acts[Rule().choose([see(s.screen)], [0])[0]] for s in seen]
            seen = farm.step(picks, [s.screen for s in seen])
            for k, s in enumerate(seen):
                paid[k] += [] if s.paid is None else [s.paid]
        assert min(min(p) for p in paid.values()) == 1.0


def test_a_date_typed_the_way_a_person_would_is_understood():
    with Farm([Task("enter-date"), Task("enter-time")], [7, 8]) as farm:
        looks = [s.screen for s in farm.open()]
        acts = []
        for look in looks:
            box = next(i for i, t in enumerate(look.things) if t.role in ("input_date", "input_time"))
            typed = [a for a in see(look).acts if a.do == "type" and a.at == box]
            acts.append(next(a for a in typed if "/" in a.text or (":" in a.text
                             and a.text.lower().endswith(("am", "pm")))))
        looks = [s.screen for s in farm.step(acts, looks)]
        held = [next(t.value for t in look.things if t.role.startswith("input_")) for look in looks]
        assert held == [a.text for a in acts]
        press = [Act("click", next(i for i, t in enumerate(s.things) if t.text == "Submit"))
                 for s in looks]
        assert [s.paid for s in farm.step(press, looks)] == [1.0, 1.0]


def test_a_read_only_box_cannot_be_typed_in():
    """A person cannot type into these calendars, so neither may the brain."""
    with Farm([Task("choose-date")], [7]) as farm:
        look = farm.open()[0].screen
        box = next(i for i, t in enumerate(look.things) if t.role == "input_text")
        assert look.things[box].fixed
        look = farm.step([Act("type", box, "12/07/2016")], [look])[0].screen
        assert look.things[box].value == ""


def test_a_page_shows_the_same_screens_however_long_its_jobs_take():
    """Otherwise a quick pupil and a slow one would not sit the same exam."""
    def goals(longest):
        with Farm([Task("click-link"), Task("enter-text")], [5, 900], longest=longest) as farm:
            looks, said = farm.open(), [[], []]
            for _ in range(12):
                looks = farm.step([None, None], [s.screen for s in looks])
                for k, s in enumerate(looks):
                    if s.paid is not None:
                        said[k].append(s.screen.goal)
            return [g[:3] for g in said]
    assert goals(1) == goals(3)


def test_text_is_copied_to_the_last_letter():
    """This page ends its text with a space and pays only for an exact copy."""
    with Farm([Task("copy-paste-2")], [3]) as farm:
        look = farm.open()[0].screen
        nth = int(next(w for w in look.goal.split() if w[0].isdigit())[0])
        areas = [t for t in look.things if t.role == "textarea"]
        box = next(i for i, t in enumerate(look.things) if t.role == "input_text")
        act = next(a for a in see(look).acts if a.at == box and a.text == areas[nth - 1].value)
        look = farm.step([act], [look])[0].screen
        press = next(i for i, t in enumerate(look.things) if t.text == "Submit")
        assert farm.step([Act("click", press)], [look])[0].paid == 1.0


def test_the_last_word_of_a_long_text_can_be_typed():
    """The eye used to cut long texts short, which lost the very word this page asks for."""
    with Farm([Task("scroll-text")], [10_000_300]) as farm:
        look = farm.open()[0].screen
        area = next(t for t in look.things if t.role == "textarea")
        last = area.value.split()[-1].strip(".,")
        box = next(i for i, t in enumerate(look.things) if t.role == "input_text")
        act = next(a for a in see(look).acts if a.at == box and a.text == last)
        look = farm.step([act], [look])[0].screen
        press = next(i for i, t in enumerate(look.things) if t.text == "Submit")
        assert farm.step([Act("click", press)], [look])[0].paid == 1.0


def test_a_page_keeps_its_menu_open_while_other_pages_are_used():
    """Every page has its own user, so typing on one must not close a list on another."""
    pages = [Task("use-autocomplete-nodelay"), Task("enter-text"), Task("login-user")]
    with Farm(pages, [10_000_160, 7, 8]) as farm:
        screens = [s.screen for s in farm.open()]
        start = screens[0].goal.split('"')[1]
        acts = [next(a for a in see(screens[0]).acts if a.do == "type" and a.text == start)]
        acts += [next(a for a in see(s).acts if a.do == "type") for s in screens[1:]]
        after = farm.step(acts, screens)[0].screen
        assert any("ui-menu-item" in t.kind for t in after.things)


def test_a_menu_stays_open_when_another_page_starts_with_a_dialog():
    pages = [Task("use-autocomplete-nodelay"), Task("click-dialog")]
    with Farm(pages, [10_000_160, 7]) as farm:
        screens = [s.screen for s in farm.open()]
        start = screens[0].goal.split('"')[1]
        typed = next(a for a in see(screens[0]).acts if a.do == "type" and a.text == start)
        after = [s.screen for s in farm.step([typed, None], screens)]
        farm.page.evaluate("begin(1, 99)")
        again = farm.step([None, None], after)[0].screen
        assert any("ui-menu-item" in t.kind for t in again.things)


@pytest.mark.parametrize("page,at", [("scroll-text", 0), ("focus-text-2", 1)])
def test_words_typed_in_one_job_are_gone_in_the_next(page, at):
    first, fresh = 1_700_000_300, 1_700_000_301
    with Farm([Task(page)], [first], longest=1) as farm:
        screen = farm.open()[0].screen
        box = [i for i, t in enumerate(screen.things) if t.role in ("textarea", "input_text")][at]
        after = farm.step([Act("type", box, "left over")], [screen])[0].screen
    with Farm([Task(page)], [fresh]) as farm:
        assert [t.value for t in after.things] == [t.value for t in farm.open()[0].screen.things]


def _live(names, acts_for, turns, **more):
    """What ``turns`` turns show, with the acts that ``acts_for`` picks on every screen."""
    told = []
    with Farm([Task(n) for n in names], [k * 1000 for k in range(len(names))], longest=3,
              **more) as farm:
        seen = farm.open()
        for turn in range(turns):
            seen = farm.step([acts_for(turn, s.screen) for s in seen], [s.screen for s in seen])
            told.append(seen)
    return told


@pytest.mark.browser
def test_a_page_loaded_afresh_shows_what_the_old_one_would_have():
    # Pages that leave nothing hidden behind; the others only come back cleaner than they were.
    names = ["click-link", "login-user", "email-inbox", "choose-list"]

    def nth(turn, screen):
        acts = see(screen, 3).acts
        return acts[turn % len(acts)]

    kept = _live(names, nth, 24, renew=10**9)
    fresh = _live(names, nth, 24, renew=2)
    assert fresh == kept


@pytest.mark.browser
def test_a_page_is_loaded_afresh_only_after_its_share_of_jobs():
    with Farm([Task("click-test"), Task("click-link")], [1, 2], longest=1, renew=3) as farm:
        seen = farm.open()
        mark = "() => frames.map((f) => !!f.contentWindow.__old)"
        farm.page.evaluate("() => frames.forEach((f) => { f.contentWindow.__old = true; })")
        old = []
        for _ in range(3):
            seen = farm.step([None, None], [s.screen for s in seen])
            old.append(farm.page.evaluate(mark))
        assert old == [[True, True], [True, True], [False, False]]


@pytest.mark.browser
def test_a_menu_stays_open_while_another_page_is_loaded_afresh():
    names = [Task("choose-date-easy"), Task("click-dialog")]
    with Farm(names, [5, 6], longest=2, renew=1) as farm:
        seen = farm.open()
        box = _find(seen[0].screen, role="input_text")
        farm.steps[1] = 1  # the second page's job runs out on the very turn the first opens its menu
        seen = farm.step([Act("click", box), None], [s.screen for s in seen])
        assert seen[1].paid is not None and seen[0].paid is None
        assert any(t.text == "Prev" for t in seen[0].screen.things)
        assert seen[0].screen.things[_find(seen[0].screen, role="input_text")].focus


def _crash(farm):
    with contextlib.suppress(Error):
        farm.page.goto("chrome://crash", timeout=5000)


@pytest.mark.browser
def test_a_crashed_tab_costs_only_the_jobs_that_were_open():
    with Farm([Task("click-test"), Task("login-user")], [1, 50], longest=9) as farm:
        seen = farm.open()
        first = [s.screen for s in seen]
        seen = farm.step([None, None], [s.screen for s in seen])
        _crash(farm)
        lost = farm.step([None, None], [s.screen for s in seen])
        assert all(s.lost and s.paid is None and "crashed" in s.trouble for s in lost)
        assert [s.screen.steps for s in lost] == [0, 0]
        assert [s.screen for s in lost] == first  # the same jobs, from the beginning
        assert farm.seeds == [1, 50]
        button = _find(lost[0].screen, role="button")
        after = farm.step([Act("click", button), None], [s.screen for s in lost])
        assert after[0].paid == 1.0 and not after[0].lost


@pytest.mark.browser
def test_any_other_fault_of_the_browser_is_not_hidden():
    with Farm([Task("click-test")], [1]) as farm:
        seen = farm.open()
        farm.page.evaluate("() => { frames.length = 0; frames.push(null); }")
        with pytest.raises(Error):
            farm.step([None], [s.screen for s in seen])


@pytest.mark.browser
def test_a_tab_that_crashes_again_and_again_ends_the_run():
    with Farm([Task("click-test")], [1], longest=9) as farm:
        seen = farm.open()
        for _ in range(CRASHES - 1):
            _crash(farm)
            seen = farm.step([None], [s.screen for s in seen])
            assert seen[0].lost
        _crash(farm)
        with pytest.raises(Error, match="crashed"):
            farm.step([None], [s.screen for s in seen])
