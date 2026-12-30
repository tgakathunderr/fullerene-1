"""What a screen feels like to the brain."""
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

import fullerene.senses as senses
from fullerene.screen import Act, Screen, Thing
from fullerene.sources import Sources
from fullerene.words import read
from fullerene.senses import KINDS, MOST_ACTS, ROLES, ROWS, SCENE, see
from fullerene.tasks import KEPT_BACK, OUT_OF_REACH, SCHOOL, TWINS

FORM = Screen('Enter the username "ada" and the password "X9" and press login.', (
    Thing("label", text="Username", x=5, y=60, w=60, h=12),
    Thing("input_text", name="Username", id="username", x=70, y=60, w=80, h=20),
    Thing("label", text="Password", x=5, y=90, w=60, h=12),
    Thing("input_password", name="Password", id="password", x=70, y=90, w=80, h=20),
    Thing("button", text="Login", x=5, y=120, w=50, h=20)), 160, 210)


def _row(view, act):
    return view.rows[view.acts.index(act)]


def test_every_act_has_one_row_of_the_right_size():
    view = see(FORM)
    assert view.rows.shape == (len(view.acts), ROWS) and view.scene.shape == (SCENE,)
    assert view.rows.dtype == np.int8


def test_everything_can_be_clicked_and_only_boxes_typed_in():
    acts = see(FORM).acts
    assert {a.at for a in acts if a.do == "click"} == set(range(5))
    assert {a.at for a in acts if a.do == "type"} == {1, 3}


def test_the_right_words_for_a_box_stand_out():
    """The job says 'username "ada"', so ada belongs in the box called Username."""
    view = see(FORM)
    match = KINDS + senses.THING + 16  # how far the box's name is the word just before
    right = _row(view, Act("type", 1, "ada", (3, 4)))
    wrong = _row(view, Act("type", 3, "ada", (3, 4)))
    assert right[match] > wrong[match]


def test_a_greyed_out_thing_cannot_be_acted_on():
    things = (*FORM.things[:4], replace(FORM.things[4], off=True))
    assert all(a.at != 4 for a in see(replace(FORM, things=things)).acts)


def test_what_a_person_cannot_see_does_not_reach_the_brain():
    """Page authors hide names in ids, and some of those give the answer away."""
    renamed = tuple(replace(t, id=f"ada-{i}") for i, t in enumerate(FORM.things))
    before, after = see(FORM), see(replace(FORM, things=renamed))
    assert np.array_equal(before.rows, after.rows) and np.array_equal(before.scene, after.scene)


def test_an_empty_screen_gives_nothing_to_do():
    assert see(replace(FORM, things=())) is None


def test_a_crowded_screen_is_kept_within_bounds():
    many = tuple(Thing("button", text=f"b{i}", x=1, y=i, w=9, h=9) for i in range(500))
    assert len(see(replace(FORM, things=many)).acts) == MOST_ACTS


def test_what_has_been_done_can_be_felt():
    things = (*FORM.things[:4], replace(FORM.things[4], touched=1))
    before, after = see(FORM), see(replace(FORM, things=things))
    assert not np.array_equal(_row(before, Act("click", 4)), _row(after, Act("click", 4)))


def test_a_role_never_met_before_is_still_sensed():
    strange = replace(FORM, things=(Thing("hologram", text="Login", w=5, h=5),))
    assert see(strange).rows[0, KINDS + ROLES.index("other")] == 100


def test_the_senses_and_the_brain_name_no_task():
    """The charter: nothing outside the brain may know which task it is."""
    names = [n for n in (*SCHOOL, *KEPT_BACK, *TWINS, *OUT_OF_REACH)]
    here = Path(senses.__file__).parent
    for file in ("senses.py", "words.py", "looks.py", "brain.py", "memory.py", "screen.py",
                 "bodies/eye.js"):
        said = (here / file).read_text(encoding="utf-8")
        found = [n for n in names if re.search(rf"\b{re.escape(n)}\b", said)]
        assert not found, f"{file} names {found}"


def _filled(name, word):
    """The form with one word in each box."""
    return replace(FORM, things=(FORM.things[0], replace(FORM.things[1], value=name),
                                 FORM.things[2], replace(FORM.things[3], value=word),
                                 FORM.things[4]))


def test_pressing_the_button_feels_different_when_the_boxes_hold_the_wrong_words():
    """What a box holds must reach every act, or the button is worth the same either way."""
    right, wrong = see(_filled("ada", "X9")), see(_filled("the", "and"))
    swapped = see(_filled("X9", "ada"))
    assert not np.array_equal(right.scene, wrong.scene)
    assert not np.array_equal(right.scene, swapped.scene)


def test_ticking_something_the_job_never_named_can_be_felt():
    job = Screen('Select "ada" and press ok.', (
        Thing("input_checkbox", text="ada", x=5, y=60, w=9, h=9),
        Thing("input_checkbox", text="bob", x=5, y=80, w=9, h=9),
        Thing("button", text="ok", x=5, y=120, w=50, h=20)), 160, 210)
    named = replace(job, things=(replace(job.things[0], on=True), *job.things[1:]))
    other = replace(job, things=(job.things[0], replace(job.things[1], on=True), job.things[2]))
    assert not np.array_equal(see(named).scene, see(other).scene)


def test_the_last_thing_done_is_remembered():
    def last(k):
        return see(replace(FORM, things=tuple(
            replace(t, touched=1, last=i == k) for i, t in enumerate(FORM.things))))
    assert not np.array_equal(last(0).scene, last(4).scene)


def _figures(view, act):
    at = KINDS + senses.FIGURES_AT
    return _row(view, act)[at:at + senses.FIGURES] / 100.0


def test_a_button_feels_the_number_beside_it():
    """Two tickets: the second lasts longest, and its button must be able to feel that."""
    screen = Screen("Buy the ticket with the longest duration.", (
        Thing("div", text="2h 5m", kind="time", x=5, y=60, w=60, h=12),
        Thing("button", text="Book for $90", kind="buy", x=5, y=75, w=60, h=12),
        Thing("div", text="9h 1m", kind="time", x=5, y=100, w=60, h=12),
        Thing("button", text="Book for $40", kind="buy", x=5, y=115, w=60, h=12)), 160, 210)
    view = see(screen)
    first, second = _figures(view, Act("click", 1)), _figures(view, Act("click", 3))
    longest = senses.OWN + 1 + 3
    assert second[longest] == 1.0 and first[longest] == 0.0
    assert second[2] == 1.0 and first[3] == 1.0  # and its own price is the lowest


def test_a_count_can_be_checked_against_a_label():
    screen = Screen("How many small circles are there?", (
        Thing("circle", colour="red", x=5, y=60, w=8, h=8),
        Thing("circle", colour="blue", x=25, y=60, w=8, h=8),
        Thing("circle", colour="blue", x=45, y=60, w=30, h=30),
        Thing("button", text="3", x=5, y=120, w=9, h=9),
        Thing("button", text="2", x=25, y=120, w=9, h=9)), 160, 210)
    view = see(screen)
    assert _figures(view, Act("click", 4))[8] == 1.0 and _figures(view, Act("click", 3))[8] == 0.0


def test_a_box_that_cannot_be_typed_in_offers_no_typing():
    things = (Thing("input_text", name="Date", x=5, y=60, w=50, h=9, fixed=True),)
    assert {a.do for a in see(replace(FORM, things=things)).acts} == {"click"}


def test_a_nameless_box_goes_by_the_nearest_words():
    things = (Thing("input_text", x=5, y=60, w=50, h=10), Thing("div", text="Username", x=5, y=70, w=50, h=9),
              Thing("input_text", x=5, y=100, w=50, h=10), Thing("div", text="Password", x=5, y=110, w=50, h=9))
    view, match = see(replace(FORM, things=things)), KINDS + senses.THING + 16
    assert _row(view, Act("type", 0, "ada", (3, 4)))[match] > 0
    assert _row(view, Act("type", 2, "ada", (3, 4)))[match] == 0


def test_an_open_calendar_says_which_way_the_date_lies():
    def scene(month):
        return see(Screen("Select 11/07/2016 as the date and hit submit.", (
            Thing("span", text=month), Thing("span", text="2016"), Thing("a", text="7")),
            160, 210)).scene[-senses.SOFAR - senses.MONTH:-senses.SOFAR] / 100.0
    assert scene("November").tolist() == [1, 1, 0, 0]
    assert scene("December").tolist() == [1, 0, 1, 0] and scene("May").tolist() == [1, 0, 0, 1]


def test_a_label_can_begin_or_end_the_way_the_job_says():
    screen = Screen('Enter an item that starts with "My" and ends with "nmar".', (
        Thing("div", text="Myanmar", w=9, h=9), Thing("div", text="Mynda", w=9, h=9),
        Thing("div", text="Oman", w=9, h=9)), 160, 210)
    view, at = see(screen), KINDS + senses.LINKS_AT + senses.LINKS - 4
    felt = [(_row(view, Act("click", i))[at:at + 2] > 0).tolist() for i in range(3)]
    assert felt == [[True, True], [True, False], [False, False]]


def test_blank_tiles_are_told_apart_by_what_stands_on_them():
    def board(*marks):
        return see(Screen("Win the game.", tuple(
            Thing("span", kind=m, x=40 * i, y=60, w=30, h=30) for i, m in enumerate(marks)),
            160, 210)).scene
    assert not np.array_equal(board("mark-x", "", ""), board("", "mark-x", ""))
    assert not np.array_equal(board("mark-x", "", ""), board("mark-o", "", ""))


@pytest.mark.parametrize("nth,text", [("4th", "in"), ("5th", "purus")])
def test_a_box_that_holds_the_word_asked_for_feels_so_even_if_that_word_stands_elsewhere_too(nth, text):
    goal = f'Find the {nth} word in the paragraph, type that into the textbox and press "Submit".'
    things = (Thing("p", text="Sit purus, augue in purus blandit", x=2, y=40, w=150, h=30),
              Thing("input_text", value=text, x=2, y=80, w=100, h=20),
              Thing("button", text="Submit", x=2, y=110, w=40, h=20))
    screen = Screen(goal, things, 160, 210)
    felt = Sources(read(goal), screen, np.zeros((3, 2), np.float32)).held(1)
    assert felt[1] == 1.0 and felt[16] == 1.0  # from the screen, and the place the job asks for
