"""What a thing looks like, in the words a person would use."""
import pytest

from fullerene.looks import colour_names, described, fits
from fullerene.screen import Thing
from fullerene.words import read

BOXES = {"red": (255, 0, 0), "blue": (0, 0, 255), "olive": (128, 128, 0), "lime": (0, 255, 0),
         "black": (0, 0, 0), "white": (255, 255, 255), "grey": (128, 128, 128),
         "purple": (128, 0, 128), "orange": (255, 165, 0), "yellow": (255, 255, 0),
         "cyan": (0, 255, 255), "pink": (255, 192, 203), "magenta": (255, 0, 255)}


def _wants(goal):
    return described(read(goal).words)


@pytest.mark.parametrize("name", BOXES)
def test_every_colour_goes_by_its_own_name_and_no_other(name):
    wanted = _wants(f"Click on the {name} colored box.")
    hits = [n for n, rgb in BOXES.items() if fits(Thing("div", colour=f"rgb{rgb}", w=40, h=40), wanted)]
    assert hits == [name]


def test_an_ordinary_green_is_green_and_brown_is_not_orange():
    assert "green" in colour_names("rgb(0, 128, 0)") and "green" in colour_names("rgb(0, 255, 0)")
    assert colour_names("rgb(139, 69, 19)") == ("brown",)


def test_large_and_small():
    large, small = Thing("rect", colour="red", w=20, h=20), Thing("rect", colour="red", w=10, h=10)
    assert fits(large, _wants("How many large items are there?"))
    assert not fits(small, _wants("How many large items are there?"))
    assert fits(small, _wants("How many small red items are there?"))


def test_letters_and_digits_can_be_named_in_the_plural():
    wanted = _wants("How many Gs are there?")
    assert fits(Thing("text", text="G", w=9, h=9), wanted)
    assert not fits(Thing("text", text="g", w=9, h=9), wanted)
    assert fits(Thing("text", text="9", w=9, h=9), _wants("How many 9s are there?"))
    assert not _wants("What is shown as a button to us")
