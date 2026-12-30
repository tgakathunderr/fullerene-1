"""A feel for numbers, order and dates."""
import math

import pytest

from fullerene.figures import (agrees, aloud, asked_for, number, places, read_off, reckon,
                               shown_month, spelled, suits, told_apart, wanted_date)
from fullerene.screen import Thing
from fullerene.words import read


@pytest.mark.parametrize("label,shows", [
    ("$1,250.50", 1250.5), ("14h 27m", 867), ("45m", 45), ("2h", 120), ("Book for $684", 684),
    ("-3", -3), ("7%", 7)])
def test_a_label_shows_one_number(label, shows):
    assert number(label) == shows


@pytest.mark.parametrize("label", ["Submit", "", "3 of 9", "h m"])
def test_a_label_with_no_one_number_shows_none(label):
    assert math.isnan(number(label))


@pytest.mark.parametrize("sum_,answer", [
    ("7 + 8 =", "15"), ("7 x 8 = ", "56"), ("3 - 9 =", "-6"), ("9 + x = 32", "23"),
    ("x - 4 = 10", "14"), ("5 - x = 12", "-7"), ("2 x x = 8", "4"), ("Submit", None),
    ("x + x = 4", None), ("5 / 0 =", None), ("3 + 4 = 7", None)])
def test_easy_sums(sum_, answer):
    assert reckon(sum_) == answer


def test_the_place_the_job_asks_for():
    asked = places(read("Check the 2nd radio button and the last textbox.").low)
    assert asked_for(Thing("input_radio"), 1, 3, asked) == (True, True)
    assert asked_for(Thing("input_text"), 1, 3, asked) == (True, False)
    assert asked_for(Thing("input_text"), 2, 3, asked) == (True, True)
    assert asked_for(Thing("input_radio"), 0, 3, asked) == (False, False)


def test_what_the_screen_says_of_a_guess():
    told = told_apart("The number is higher than 4 .")
    assert agrees(5, told) and not agrees(4, told) and agrees(0, ())


def test_letters_side_by_side_make_a_word():
    row = [Thing("span", text=c, x=10 * i, y=5, w=9, h=20) for i, c in enumerate("Xcxa")]
    assert spelled([*row, Thing("button", text="Ok", x=5, y=60, w=9, h=9)]) == [(0, "Xcxa")]
    assert spelled([row[0], Thing("span", text="b", x=90, y=5, w=9, h=20)]) == []


def test_dates_and_calendars():
    assert wanted_date("Select 12/07/2016 as the date and hit submit.") == (12, 7, 2016)
    assert wanted_date("Press submit.") is None
    assert shown_month([Thing("a", text="Prev"), Thing("span", text="November"),
                        Thing("span", text="2016")]) == (11, 2016)
    assert shown_month([Thing("span", text="November")]) is None


def test_a_place_on_a_chart_is_read_off_its_two_scales():
    across = [Thing("div", text=str(n), x=50 + 30 * n, y=100, w=6, h=6) for n in (-1, 0, 1)]
    down = [Thing("div", text=str(n), x=42, y=100 - 30 * n, w=6, h=6) for n in (-1, 0, 1)]
    dots = [Thing("circle", x=51 + 30 * a, y=101 - 30 * b, w=6, h=6)
            for a in (-1, 0, 1) for b in (-1, 0, 1)]
    fits = read_off("Click on (1,-1).", [*across, *down, *dots])
    assert [i for i, f in enumerate(fits[6:]) if f.all()] == [6]  # the dot at 1 across, -1 up
    assert not read_off("Click on the 1st dot.", [*across, *down, *dots]).any()


@pytest.mark.parametrize("goal,good,bad", [
    ("Generate a number less than 6, then press submit.", (0, 5), (6, 9)),
    ("Generate a number greater than 3, then press submit.", (4, 10), (0, 3)),
    ("Generate an odd number, then press submit.", (1, 7), (0, 4)),
    ("Generate an even number, then press submit.", (0, 4), (1, 7))])
def test_a_number_can_be_what_the_job_asks_for(goal, good, bad):
    assert all(suits(n, goal) for n in good) and not any(suits(n, goal) for n in bad)


def test_a_job_that_asks_nothing_of_a_number_suits_none():
    assert not suits(4, "Click on the 4th box.") and not suits(4, "Mark it as odd or even.")


def test_the_screen_is_read_line_by_line_whatever_order_things_are_listed_in():
    things = [Thing("words", text="The number is higher than", x=2, y=10, w=90, h=9),
              Thing("words", text=".", x=101, y=10, w=2, h=9),
              Thing("words", text="Try again", x=2, y=30, w=40, h=9),
              Thing("span", text="4", x=94, y=11, w=6, h=9)]
    assert aloud(things) == "The number is higher than 4 . Try again"
    assert told_apart(aloud(things)) == ((True, 4),)
