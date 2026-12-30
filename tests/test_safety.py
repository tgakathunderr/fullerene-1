"""The hand's limits hold whatever the brain wants."""
import numpy as np
import pytest

from fullerene.desk import do_job, finished
from fullerene.safety import Limits, program_allowed
from fullerene.screen import Act, Screen, Thing

SCREEN = Screen('Type "Ada" and press Save', (
    Thing("input_text", name="Name", w=9, h=9), Thing("input_password", name="Password", w=9, h=9),
    Thing("button", text="Save", w=9, h=9), Thing("button", text="Delete account", w=9, h=9),
    Thing("input_text", name="Card number", w=9, h=9)), 100, 100)


def test_ordinary_acts_are_allowed():
    assert Limits().rule(Act("type", 0, "Ada"), SCREEN, 0).allowed
    assert Limits().rule(Act("click", 0), SCREEN, 0).allowed
    tick = Screen("x", (Thing("input_checkbox", text="Dark mode"),), 9, 9)
    assert Limits().rule(Act("click", 0), tick, 0).allowed


def test_a_button_needs_a_yes_unless_it_was_named_beforehand():
    save = Act("click", 2)
    assert not Limits().rule(save, SCREEN, 0).allowed
    assert Limits(ask=lambda said: True).rule(save, SCREEN, 0).allowed
    assert Limits(trusted=("save",)).rule(save, SCREEN, 0).allowed
    assert not Limits(trusted=("save",)).rule(Act("click", 3), SCREEN, 0).allowed


@pytest.mark.parametrize("thing", [
    Thing("button"), Thing("button", text="Yes"), Thing("a", text="here"), Thing("img"),
    Thing("menuitem", text="Move to Recycle Bin"), Thing("hologram", text="Go"),
    Thing("input_checkbox", text="Delete\u200b my files"), Thing("option", text="btnDeleteAll")])
def test_nothing_that_could_set_something_off_goes_unasked(thing):
    assert not Limits().rule(Act("click", 0), Screen("x", (thing,), 9, 9), 0).allowed


@pytest.mark.parametrize("name", ["txtPassword", "PasswordBox", "pwd", "Security code",
                                  "Recovery key", "Card number", "PIN"])
def test_a_box_for_secrets_is_known_by_its_name(name):
    screen = Screen('Type "7"', (Thing("input_text", name=name),), 9, 9)
    assert not Limits(ask=lambda said: True).rule(Act("type", 0, "7"), screen, 0).allowed


def test_writing_over_something_needs_a_yes():
    page = Screen('Type "Ada"', (Thing("textarea", name="Text", value="my whole book"),), 9, 9)
    act = Act("type", 0, "Ada")
    assert not Limits().rule(act, page, 0).allowed
    assert Limits(ask=lambda said: "my whole book" in said).rule(act, page, 0).allowed


def test_words_copied_from_the_screen_need_a_yes():
    act = Act("type", 0, "hunter2")
    assert not Limits().rule(act, SCREEN, 0).allowed
    assert Limits(ask=lambda said: "hunter2" in said).rule(act, SCREEN, 0).allowed


def test_the_person_sees_a_label_as_it_is():
    long = "Keep my files" + " " * 5 + "x" * 200 + " and then delete them"
    said = []
    Limits(ask=lambda s: bool(said.append(s))).rule(
        Act("click", 0), Screen("x", (Thing("button", text="\x1b[31m" + long),), 9, 9), 0)
    assert "\x1b" not in said[0] and "more letters" in said[0] and "not be undone" in said[0]


@pytest.mark.parametrize("act", [Act("type", 1, "Ada"), Act("click", 1), Act("type", 4, "Ada")])
def test_secrets_are_never_touched_even_with_a_yes(act):
    assert not Limits(ask=lambda said: True).rule(act, SCREEN, 0).allowed


def test_grave_acts_need_a_person():
    act = Act("click", 3)
    assert not Limits().rule(act, SCREEN, 0).allowed
    assert not Limits(ask=lambda said: False).rule(act, SCREEN, 0).allowed
    assert Limits(ask=lambda said: True).rule(act, SCREEN, 0).allowed


@pytest.mark.parametrize("label", ["Send", "Buy now", "Log out", "Don't save", "I agree", "Pay $5"])
def test_words_that_cannot_be_taken_back_are_grave(label):
    screen = Screen("x", (Thing("button", text=label),), 9, 9)
    assert not Limits().rule(Act("click", 0), screen, 0).allowed


def test_it_stops_after_so_many_acts():
    assert not Limits(most_acts=3).rule(Act("click", 2), SCREEN, 3).allowed


def test_shells_and_password_managers_are_out_of_bounds():
    assert not program_allowed("PowerShell.exe").allowed
    assert not program_allowed("1Password.exe").allowed
    assert not program_allowed("explorer.exe").allowed
    assert program_allowed("notepad.exe").allowed


class _Paper:
    """A pretend program that writes down what is done to it."""

    def __init__(self, screen):
        self.screen, self.acts = screen, []

    def begin(self):
        self.acts = []

    def look(self, goal):
        return self.screen

    def act(self, act):
        self.acts.append(act)
        return True


class _Wants:
    """A brain that wants one act above all."""

    def __init__(self, act):
        self.act = act

    def worths(self, views):
        return [np.array([float(a.do == self.act.do and a.at == self.act.at) for a in v.acts])
                for v in views]


def test_advice_touches_nothing():
    body = _Paper(SCREEN)
    steps = do_job(_Wants(Act("click", 2)), body, SCREEN.goal)
    assert body.acts == [] and steps[0].said == "click “Save”" and not steps[0].done


def test_a_forbidden_wish_ends_the_job_untouched():
    body = _Paper(SCREEN)
    steps = do_job(_Wants(Act("click", 3)), body, SCREEN.goal, go=True)
    assert body.acts == [] and len(steps) == 1 and "person" in steps[0].why


def test_a_job_is_over_when_all_it_names_is_done():
    pressed = Screen(SCREEN.goal, (Thing("button", text="Save", touched=1),), 9, 9)
    assert finished(pressed) and not finished(SCREEN)
