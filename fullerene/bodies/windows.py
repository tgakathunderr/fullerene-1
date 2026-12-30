"""One Windows program as a body, through the accessibility interface screen readers use.

It sees and touches a single window, chosen by the person. It works through the program's own
controls (invoke, set value, toggle, select), so it does not take over the mouse or keyboard
and acts on nothing outside that window. What a button then sets off is up to the program, which
is why ``safety`` asks a person first."""
from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional, Tuple

from fullerene.safety import program_allowed
from fullerene.screen import Act, Screen, Thing

SETTLE = 0.25  # seconds a program gets to react
DEEP, MOST = 14, 120  # how far into the window it looks, and how much it keeps
LONG = 240  # letters kept of one label or box

ROLES: Dict[str, str] = {
    "ButtonControl": "button", "SplitButtonControl": "button", "HyperlinkControl": "a",
    "EditControl": "input_text", "DocumentControl": "textarea", "CheckBoxControl": "input_checkbox",
    "RadioButtonControl": "input_radio", "ComboBoxControl": "select", "ListItemControl": "option",
    "TextControl": "span", "TabItemControl": "tab", "MenuItemControl": "menuitem",
    "TreeItemControl": "li", "DataItemControl": "td", "HeaderItemControl": "th",
    "ImageControl": "img", "SpinnerControl": "input_number"}
FRAME = {"TitleBarControl", "ScrollBarControl", "ThumbControl"}  # not part of the job


class Window:
    def __init__(self, title: str) -> None:
        if os.name != "nt":
            raise RuntimeError("this body only works on Windows")
        import uiautomation as auto

        self.auto = auto
        found = [w for w in auto.GetRootControl().GetChildren() if title.lower() in w.Name.lower()]
        if not found:
            raise LookupError(f"no open window has “{title}” in its title")
        if len(found) > 1:
            names = ", ".join(f"“{w.Name[:50]}”" for w in found[:5])
            raise LookupError(f"several windows match “{title}”: {names}. Say more of the title.")
        self.window = found[0]
        self.handle = self.window.NativeWindowHandle
        ruling = program_allowed(self.program())
        if not ruling.allowed:
            raise PermissionError(ruling.why)
        self.controls: List[Any] = []
        self.seen: Tuple[Thing, ...] = ()
        self.touched: Dict[Tuple[int, ...], int] = {}
        self.latest: Optional[Tuple[int, ...]] = None
        self.steps = 0
        self.before: Optional[Tuple[Thing, ...]] = None

    def program(self) -> str:
        """The file name of the program that owns the window."""
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        handle = kernel.OpenProcess(0x1000, False, self.window.ProcessId)
        if not handle:
            raise PermissionError("cannot tell which program owns that window, so it is left alone")
        try:
            size, name = wintypes.DWORD(1024), ctypes.create_unicode_buffer(1024)
            if not kernel.QueryFullProcessImageNameW(
                    wintypes.HANDLE(handle), 0, name, ctypes.byref(size)):
                raise PermissionError("cannot tell which program owns that window")
            return os.path.basename(name.value)
        finally:
            kernel.CloseHandle(wintypes.HANDLE(handle))

    def begin(self) -> None:
        """A new job starts: nothing has been touched yet."""
        self.touched, self.latest, self.steps, self.before = {}, None, 0, None

    def look(self, goal: str) -> Screen:
        try:
            frame, things = self._everything()
        except OSError:  # something in it went away just then: look once more
            time.sleep(SETTLE)
            try:
                frame, things = self._everything()
            except OSError as gone:
                raise LookupError("the window has closed or stopped answering") from gone
        now = self.seen = tuple(things)
        screen = Screen(goal, now, max(frame.width(), 1), max(frame.height(), 1), self.steps,
                        self.before is None or now != self.before)
        self.before = now
        return screen

    def _everything(self) -> Tuple[Any, List[Thing]]:
        import ctypes

        from comtypes import COMError

        things: List[Thing] = []
        self.controls = []
        try:
            frame = self.window.BoundingRectangle
            self._walk(self.window, -1, 0, frame, things)
        except COMError as trouble:
            raise OSError(str(trouble)) from trouble
        if not things and not ctypes.windll.user32.IsWindow(self.handle):
            raise OSError("no such window any more")
        return frame, things

    def _walk(self, control: Any, up: int, depth: int, frame: Any, out: List[Thing]) -> None:
        label = ""
        for child in control.GetChildren():
            if (len(out) >= MOST or child.ControlTypeName in FRAME or child.IsOffscreen
                    or child.ProcessId != self.window.ProcessId):
                continue
            here = up
            role = ROLES.get(child.ControlTypeName)
            if role and not (role == "span" and not child.Name.strip()):
                out.append(self._thing(child, role, label, up, frame))
                self.controls.append(child)
                here = len(out) - 1
                label = child.Name if role == "span" else ""
            if depth < DEEP and role not in ("button", "a", "input_checkbox", "input_radio"):
                self._walk(child, here, depth + 1, frame, out)

    @staticmethod
    def _called(c: Any, role: str) -> str:
        """A control's label. A button with none goes by its hint, or by the words inside it."""
        name = c.Name.strip()
        if not name and role in ("button", "a", "menuitem"):
            inside = " ".join(k.Name.strip() for k in c.GetChildren())
            name = (c.HelpText or "").strip() or inside.strip()
        return name[:LONG]

    def _thing(self, c: Any, role: str, label: str, up: int, frame: Any) -> Thing:
        r, value, on, fixed = c.BoundingRectangle, "", False, False
        if c.IsPassword:
            role = "input_password"  # its contents are never read
        kinds = self.auto.PatternId
        if role in ("input_text", "select", "input_number", "textarea"):
            pattern = c.GetPattern(kinds.ValuePattern)
            value = (pattern.Value or "")[:LONG] if pattern else ""
            fixed = not pattern or bool(pattern.IsReadOnly)
        toggle = c.GetPattern(kinds.TogglePattern) if role in ("input_checkbox", "button") else None
        choice = c.GetPattern(kinds.SelectionItemPattern) if role in (
            "input_radio", "option", "tab", "li") else None
        on = bool(toggle and toggle.ToggleState == 1) or bool(choice and choice.IsSelected)
        box = role in ("input_text", "input_password", "select", "input_number", "textarea")
        name, key = self._called(c, role), tuple(c.GetRuntimeId())
        return Thing(role, text="" if box else name, name=(name or label) if box else "",
                     value=value, id=c.AutomationId or "", kind=c.ClassName or "",
                     x=r.left - frame.left, y=r.top - frame.top, w=r.width(), h=r.height(),
                     on=on, focus=bool(c.HasKeyboardFocus), off=not c.IsEnabled, fixed=fixed,
                     touched=self.touched.get(key, 0), last=key == self.latest, up=up)

    def act(self, act: Act) -> bool:
        """Do one thing. The caller has already asked ``safety``, and a person may have taken
        a while to say yes, so nothing is done if the control is no longer what it was."""
        c, kinds, then = self.controls[act.at], self.auto.PatternId, self.seen[act.at]
        now = self._thing(c, ROLES.get(c.ControlTypeName, "other"), then.name, then.up,
                          self.window.BoundingRectangle)
        if (now.role, now.text, now.name, now.id, now.value, now.off) != (
                then.role, then.text, then.name, then.id, then.value, then.off):
            return False
        key = tuple(c.GetRuntimeId())
        self.touched[key] = self.touched.get(key, 0) + 1
        self.latest = key
        self.steps += 1
        done = self._type(c, act.text) if act.do == "type" else self._click(c, kinds)
        time.sleep(SETTLE)
        return done

    def _type(self, c: Any, text: str) -> bool:
        pattern = c.GetPattern(self.auto.PatternId.ValuePattern)
        if not pattern or pattern.IsReadOnly:
            return False
        return bool(pattern.SetValue(text, waitTime=0))

    @staticmethod
    def _click(c: Any, kinds: Any) -> bool:
        for kind, do in ((kinds.InvokePattern, "Invoke"), (kinds.TogglePattern, "Toggle"),
                         (kinds.SelectionItemPattern, "Select")):
            pattern = c.GetPattern(kind)
            if pattern:
                return bool(getattr(pattern, do)(waitTime=0))
        pattern = c.GetPattern(kinds.ExpandCollapsePattern)
        if pattern:
            opened = pattern.ExpandCollapseState == 1
            return bool((pattern.Collapse if opened else pattern.Expand)(waitTime=0))
        return False
