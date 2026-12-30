"""A real Windows program, read and worked through its own controls."""
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

import pytest

from fullerene.screen import Act

pytestmark = [pytest.mark.browser,
              pytest.mark.skipif(os.name != "nt", reason="needs Windows")]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))


def test_it_reads_and_works_a_real_window():
    pytest.importorskip("uiautomation")
    from practice import practice_window

    with practice_window("Fullerene practice test") as (body, log):
        assert body.program() == "fullerene_practice.exe"
        screen = body.look("fill it in")
        at = {t.text or t.name: i for i, t in enumerate(screen.things) if t.role != "span"}
        assert {"Username", "City", "Newsletter", "Large", "Submit"} <= set(at)
        assert body.act(Act("type", at["Username"], "ada"))
        assert body.act(Act("click", at["Newsletter"]))
        assert body.act(Act("click", at["Large"]))
        after = body.look("fill it in").things
        assert after[at["Username"]].value == "ada" and after[at["Newsletter"]].on
        assert after[at["Large"]].on and after[at["Large"]].touched == 1
        assert body.act(Act("click", at["Submit"]))
        body.look("fill it in")
        assert "Submit user=ada city= news=True dark=False small=False large=True" in log.read_text()


def test_a_control_that_changed_after_the_look_is_left_alone():
    """A person may take a while to say yes, and the button may be another one by then."""
    pytest.importorskip("uiautomation")
    from practice import practice_window

    with practice_window("Fullerene practice change") as (body, log):
        things = body.look("press it").things
        at = next(i for i, t in enumerate(things) if t.text == "Submit")
        body.seen = tuple(replace(t, text="Next") if i == at else t for i, t in enumerate(things))
        assert not body.act(Act("click", at)) and not log.exists()


def test_a_window_that_is_not_there_is_not_guessed_at():
    pytest.importorskip("uiautomation")
    from fullerene.bodies.windows import Window

    with pytest.raises(LookupError):
        Window("no such window 8c1f")


def test_a_window_that_closes_halfway_is_reported_plainly():
    from practice import practice_window

    with practice_window("Fullerene practice closing", 60) as (body, _):
        body.look("Click Submit.")
        body.window.GetPattern(body.auto.PatternId.WindowPattern).Close()
        time.sleep(1.0)
        with pytest.raises(LookupError, match="closed or stopped answering"):
            body.look("Click Submit.")
