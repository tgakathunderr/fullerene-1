"""What the hand may not do, whatever the brain wants.

These limits sit outside the brain and nothing it learns can change them. The brain is small
and does not understand what words mean, and a word list cannot catch every way a button may
say "delete" (or say nothing at all). So the rule leans on people and not on words: on a real
computer, anything that could set something off needs a person's yes. That is every button,
link and menu item, unless the person named that one beforehand. It never touches a box for
secrets, and it asks before writing over anything."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional, Tuple

from fullerene.screen import Act, Screen, Thing

# Clicking one of these only ticks, chooses, opens a view or puts the cursor somewhere. All
# else, and anything unnamed or unknown, may set something off.
MILD: FrozenSet[str] = frozenset((
    "input_text", "input_number", "input_date", "input_time", "input_search", "textarea",
    "input_checkbox", "input_radio", "select", "option", "tab"))
GRAVE = re.compile(
    r"\b(delet|remov|eras|format|wip|uninstall|reset|shut ?down|restart|sign ?out|log ?out|"
    r"send|post|publish|share|repl[yi]|pay|buy|purchas|order|check ?out|transfer|donat|"
    r"subscrib|unsubscrib|confirm|agree|accept|allow|grant|install|run as|clos|empt|clear|"
    r"recycl|trash|overwrit|discard|don'?t save|disabl|turn off)", re.IGNORECASE)
SECRET = re.compile(
    r"(password|passwd|passphrase|passcode|\bpwd\b|\bpin\b|\bcv[vc]2?\b|card (number|no)|"
    r"\bssn\b|social security|secret|\btoken|api ?key|one.?time|\botp\b|security (code|answer|"
    r"question)|recovery (key|code|phrase)|seed phrase|private key|account number|routing number|"
    r"passport)", re.IGNORECASE)
# Programs through which one act could do anything at all, or that keep secrets.
FORBIDDEN: FrozenSet[str] = frozenset((
    "cmd.exe", "powershell.exe", "powershell_ise.exe", "pwsh.exe", "windowsterminal.exe", "wt.exe",
    "conhost.exe", "openconsole.exe", "mintty.exe", "bash.exe", "wsl.exe", "putty.exe",
    "wscript.exe", "cscript.exe", "mshta.exe", "python.exe", "pythonw.exe", "py.exe", "node.exe",
    "code.exe", "devenv.exe", "cursor.exe", "idea64.exe", "pycharm64.exe", "explorer.exe",
    "applicationframehost.exe", "systemsettings.exe", "control.exe", "regedit.exe", "taskmgr.exe",
    "mmc.exe", "consent.exe", "credentialuibroker.exe", "lsass.exe", "logonui.exe",
    "securityhealthsystray.exe", "keepass.exe", "keepassxc.exe", "1password.exe",
    "bitwarden.exe"))
SHOWN = 80  # characters of a label shown to the person


@dataclass(frozen=True)
class Ruling:
    allowed: bool
    why: str = ""


def plain(label: str) -> str:
    """A label with hidden characters gone, odd forms made ordinary, and joined-up names
    taken apart, so that it reads the way it looks."""
    text = unicodedata.normalize("NFKC", label).replace("’", "'")
    text = "".join(c if unicodedata.category(c)[0] != "C" else " " if c.isspace() else ""
                   for c in text)
    return " ".join(re.sub(r"(?<=[a-z])(?=[A-Z])|[_\-]+", " ", text).split())


def shown(label: str) -> str:
    """A label fit to print, saying so if it is not all there."""
    text = plain(label)
    return text if len(text) <= SHOWN else f"{text[:SHOWN]}… ({len(text) - SHOWN} more letters)"


@dataclass(frozen=True)
class Limits:
    """``ask`` is given a sentence and says whether a person agrees. Without one, everything
    that needs a yes is refused. ``trusted`` holds the exact labels of buttons the person has
    agreed to beforehand."""

    ask: Optional[Callable[[str], bool]] = None
    most_acts: int = 30
    trusted: Tuple[str, ...] = ()

    def _agreed(self, question: str) -> bool:
        return self.ask is not None and self.ask(question)

    def rule(self, act: Act, screen: Screen, done: int) -> Ruling:
        """Whether one act may go ahead."""
        if done >= self.most_acts:
            return Ruling(False, f"it has already acted {done} times on this job")
        if not 0 <= act.at < len(screen.things):
            return Ruling(False, "there is nothing there")
        t: Thing = screen.things[act.at]
        called = plain(" ".join((t.text, t.name, t.id)))
        if t.role == "input_password" or (t.role in MILD and SECRET.search(called)):
            return Ruling(False, "it never touches a box for secrets")
        return self._typing(act, screen, t) if act.do == "type" else self._click(t, called)

    def _typing(self, act: Act, screen: Screen, t: Thing) -> Ruling:
        box = shown(t.name or t.id) or "a box with no name"
        if t.value and t.value != act.text:
            if not self._agreed(f"Write over “{shown(t.value)}” in “{box}”?"):
                return Ruling(False, f"writing over what “{box}” holds needs a person's yes")
        if act.text not in screen.goal and not self._agreed(
                f"Copy “{shown(act.text)}” from the screen into “{box}”?"):
            return Ruling(False, "typing words that are not in the job needs a person's yes")
        return Ruling(True)

    def _click(self, t: Thing, called: str) -> Ruling:
        label = plain(t.text or t.name)
        if label and label.lower() in {plain(w).lower() for w in self.trusted}:
            return Ruling(True)
        if t.role in MILD and not GRAVE.search(called):
            return Ruling(True)
        what = f"“{shown(label)}”" if label else f"something with no name ({shown(t.id) or t.role})"
        warning = " This may not be undone." if GRAVE.search(called) or not label else ""
        if self._agreed(f"Press {what}?{warning}"):
            return Ruling(True)
        return Ruling(False, f"pressing {what} needs a person's yes")


def program_allowed(program: str) -> Ruling:
    if program.lower() in FORBIDDEN:
        return Ruling(False, f"{program} is a program it is never allowed to use")
    return Ruling(True)
