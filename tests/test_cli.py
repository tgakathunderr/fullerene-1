"""The command line, on a pretend window."""
import builtins

import numpy as np
import pytest

import fullerene.bodies.windows as windows
import fullerene.cli as cli
from fullerene.screen import Act, Screen, Thing

GOAL = 'Type "Ada" and press Save'
SCREEN = Screen(GOAL, (Thing("input_text", name="Name", w=9, h=9),
                       Thing("button", text="Save", w=9, h=9)), 100, 100)


class Window:
    made = []

    def __init__(self, title):
        if title == "nowhere":
            raise LookupError("no window has that in its title")
        self.did = []
        Window.made.append(self)

    def begin(self):
        pass

    def look(self, goal):
        return SCREEN

    def act(self, act):
        self.did.append(act)
        return True


class Wants:
    """A brain that only ever wants to press Save."""

    def worths(self, views):
        return [np.array([a == Act("click", 1) for a in v.acts], np.float32) for v in views]


@pytest.fixture
def run(monkeypatch, tmp_path):
    weights = tmp_path / "w.npz"
    weights.write_bytes(b"")
    monkeypatch.setattr(windows, "Window", Window)
    monkeypatch.setattr(cli.Brain, "load", staticmethod(lambda path: Wants()))
    return lambda *more: cli.main(["--weights", str(weights), "use", GOAL, "--window", "Notes",
                                   "--steps", "1", *more])


def test_without_go_it_only_gives_advice(run, capsys):
    assert run("--trust", "Save") == 0
    assert Window.made[-1].did == [] and "would click" in capsys.readouterr().out


def test_a_person_who_says_no_is_obeyed(run, monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda said: "")
    assert run("--go") == 1 and Window.made[-1].did == []


def test_a_person_who_says_yes_is_obeyed(run, monkeypatch):
    monkeypatch.setattr(builtins, "input", lambda said: "y")
    assert run("--go") == 0 and Window.made[-1].did == [Act("click", 1)]


def test_what_is_missing_is_said_plainly(run, capsys):
    assert cli.main(["--weights", "none.npz", "use", GOAL, "--window", "x"]) == 2
    assert run("--window", "nowhere") == 2
    said = capsys.readouterr().err
    assert "no trained model" in said and "no window" in said
