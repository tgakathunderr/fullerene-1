"""Reading the job and the labels."""
import numpy as np

from fullerene.looks import colour_names, looks
from fullerene.screen import Thing
from fullerene.senses import mention
from fullerene.words import parts, read, sketch

LOGIN = 'Enter the username "leonie" and the password "MLOGs" into the text fields and press login.'


def test_quoted_words_are_found_whole_and_as_written():
    job = read(LOGIN)
    assert job.quoted == {"leonie", "MLOGs"}


def test_a_quoted_phrase_of_several_words_stays_together():
    quoted = [p.text for p in read('Reply with the text "Vitae. Massa.".').phrases if p.quoted]
    assert quoted == ["Vitae. Massa."]


def test_a_time_with_its_half_of_the_day_can_be_typed_together():
    assert "10:37 am" in {p.text for p in read("Enter 10:37 am as the time and press submit.").phrases}


def test_a_label_is_matched_to_where_the_job_says_it():
    found = mention(LOGIN, "Login")
    assert found.at == len(read(LOGIN).words) - 1
    assert not found.exact  # the job writes it in small letters


def test_a_label_the_job_never_says_is_nowhere():
    assert mention(LOGIN, "Cancel").at == -1


def test_a_quoted_label_is_known_to_be_quoted():
    assert mention('Click on the link "Vel.".', "Vel.").quoted


def test_joined_up_names_are_taken_apart():
    assert parts("trashIcon search-text") == ("trash", "icon", "search", "-", "text")


def test_the_same_words_always_look_the_same_and_others_do_not():
    one, again, other = (sketch((w,), 64, 5) for w in ("trash", "trash", "star"))
    assert np.array_equal(one, again) and not np.array_equal(one, other)


def test_colours_get_their_everyday_names():
    assert colour_names("rgb(255, 0, 0)") == ("red",)
    assert "grey" in colour_names("rgb(128, 128, 128)")
    assert colour_names("") == ()


def test_a_drawn_letter_looks_like_a_small_letter():
    seen = looks(Thing("text", text="k", colour="blue", w=8, h=12))
    assert {"blue", "letter", "small"} <= set(seen)
