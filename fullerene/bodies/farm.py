"""Many small web pages side by side in one browser tab, all stepped at once.

Each page is one MiniWoB++ task in its own frame. A single call into the browser acts on
every page, lets them settle, scores the finished ones, starts them again and reports what is
on every screen, so one core gives hundreds of steps a second."""
from __future__ import annotations

import functools
import importlib.util
import os
import sys
import threading
from dataclasses import dataclass, replace
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from playwright.sync_api import Error, sync_playwright

from fullerene.screen import Act, Screen, thing

EYE = Path(__file__).with_name("eye.js")
FURNITURE = ("reward-display", "sync-task-cover", "click-canvas", "query")  # the benchmark's own
WIDE, HIGH = 160, 210  # size of a task's screen; the job is written in the top 50 pixels
PATIENCE_MS = 60_000
CRASHES = 3  # tabs lost in a row, with no job's length lived in between, before giving up
RENEW = 200  # jobs after which a page is loaded afresh; some pages never let go of old screens

FARM = """<!DOCTYPE html><html><body style="margin:0"><script src="/__eye__.js"></script><script>
const frames = [];
const IGNORE = %s;
const FOREVER = 2000000000;  // the benchmark's clock is switched off: steps are counted instead
const pause = (ms) => new Promise((go) => setTimeout(go, ms));

// An icon takes up no room until its picture has arrived, so nobody looks before then.
const LATE = 5000;  // milliseconds after which a missing picture is given up on
// Every page has a user of its own, but the browser has only one keyboard focus. When another
// page takes it, this one must not hear that its user has left, or it would shut its menus.
let using = null, quiet = false;
function ownUser(win) {
  const doc = win.document;
  for (const kind of ['focus', 'focusin', 'blur', 'focusout']) {
    win.addEventListener(kind, (e) => {
      const taken = quiet || (using !== null && using !== win);
      if (kind === 'blur' && taken && e.target.nodeType === 1) doc.__left = e.target;
      if (kind === 'focus' && !taken) doc.__left = null;
      if (taken) e.stopImmediatePropagation();
    }, true);
  }
}
function use(win, act) {
  const left = win.document.__left;
  if (left && left.isConnected) {  // back to where this page's user was, without a word
    quiet = true;
    left.focus({ preventScroll: true, focusVisible: false });
    quiet = false;
  }
  win.document.__left = null;
  using = win;
  try { act(); } finally { using = null; }
}

function fetchDrawn(f) {  // pictures that only the page's styles name
  const doc = f.contentWindow.document;
  f.drawn = [];
  for (const sheet of doc.styleSheets) {
    for (const rule of sheet.cssRules) {
      for (const [, at] of rule.cssText.matchAll(/url\\(["']?([^"')]+)["']?\\)/g)) {
        const picture = new f.contentWindow.Image();
        picture.src = new URL(at, sheet.href || doc.baseURI).href;
        f.drawn.push(picture);
      }
    }
  }
}
function pictures() {
  const waiting = frames.flatMap((f) => [...f.contentWindow.document.images, ...f.drawn].filter((i) => !i.complete));
  if (!waiting.length) return null;
  const all = Promise.all(waiting.map((i) => new Promise((go) => {
    i.addEventListener('load', go); i.addEventListener('error', go);
  })));
  return Promise.race([all, pause(LATE)]);
}

// A box that was typed in keeps those words, whatever the page writes into it, until a form it
// belongs to is reset. Without this a text area once typed in shows an old text for ever.
function blank(doc) {
  const form = doc.createElement('form'), boxes = [...doc.querySelectorAll('input, textarea, select')];
  form.id = '__blank__';
  doc.body.append(form);
  const was = boxes.map((b) => b.getAttribute('form'));
  boxes.forEach((b) => b.setAttribute('form', form.id));
  form.reset();
  boxes.forEach((b, i) => was[i] === null ? b.removeAttribute('form') : b.setAttribute('form', was[i]));
  form.remove();
}

function begin(k, seed) {
  const f = frames[k], win = f.contentWindow, doc = win.document;
  const leave = () => {
    if (doc.activeElement && doc.activeElement !== doc.body) doc.activeElement.blur();
  };
  use(win, () => {  // a page that opens with a dialog takes the keyboard as it starts
    leave();
    blank(doc);
    win.eval('core.EPISODE_MAX_TIME = ' + FOREVER + '; WOB_DATA_MODE = ' + JSON.stringify(f.mode)
      + '; Math.seedrandom(' + JSON.stringify('' + seed) + '); core.startEpisodeReal();');
    leave();
  });
  doc.__life = (doc.__life || 0) + 1;
  f.begun++;
}

async function load(f) {  // also how a page is loaded afresh: all it had piled up goes with it
  const ready = new Promise((go) => { f.onload = go; });
  using = f;  // no page in particular, so that none of them hears of the coming and going
  f.src = f.home;
  if (!f.isConnected) document.body.appendChild(f);
  await ready;
  using = null;
  f.begun = 0;
  f.contentWindow.addEventListener('error', (e) => { f.trouble = '' + e.message; });
  f.contentWindow.alert = () => {};
  if (f.contentWindow.jQuery) f.contentWindow.jQuery.fx.off = true;
  fetchDrawn(f);
  ownUser(f.contentWindow);
}

async function open(tasks, seeds) {
  for (const t of tasks) {
    const f = document.createElement('iframe');
    f.width = %d; f.height = %d; f.style.border = '0';
    f.mode = t.mode;
    f.trouble = '';
    f.home = '/miniwob/' + t.page + '.html';
    await load(f);
    frames.push(f);
  }
  await pictures();
  frames.forEach((_, k) => begin(k, seeds[k]));
  await pause(30);
  await pictures();
  return frames.map((_, k) => report(k, null));
}

function report(k, over) {
  const f = frames[k], win = f.contentWindow;
  const seen = eye.look(win.document, IGNORE);
  const trouble = f.trouble;
  f.trouble = '';
  const said = win.eval('core.getUtterance()');  // a few pages wrap the words in a record
  return { goal: typeof said === 'string' ? said : '' + said.utterance, items: seen.items, cut: seen.cut, over, trouble };
}

async function step(acts, seeds, quit, settle, renew) {
  acts.forEach((a, k) => {
    if (!a) return;
    const win = frames[k].contentWindow;
    try { use(win, () => eye.act(win.document, a)); } catch (e) { frames[k].trouble = '' + e; }
  });
  await pause(settle);
  const over = frames.map((f, k) => {
    const [done, paid] = f.contentWindow.eval('[WOB_DONE_GLOBAL, WOB_RAW_REWARD_GLOBAL]');
    return done || quit[k] ? { done, paid: done ? paid : -1 } : null;
  });
  let fresh = false;
  for (const [k, f] of frames.entries()) {
    if (!over[k] || f.begun < renew) continue;
    await load(f);
    fresh = true;
  }
  if (fresh) await pictures();
  over.forEach((o, k) => { if (o) begin(k, seeds[k]); });
  if (over.some((o) => o)) await pause(settle);
  await pictures();
  return frames.map((_, k) => report(k, over[k]));
}
</script></body></html>"""


@dataclass(frozen=True)
class Task:
    page: str
    mode: str = "default"  # some pages keep separate wordings for teaching and testing


@dataclass(frozen=True)
class Seen:
    """What came back from one page. ``paid`` is set when a job has just ended, and then
    ``screen`` is already the first look at the next one."""

    screen: Screen
    paid: Optional[float]
    finished: bool  # the page itself ended the job, rather than the steps running out
    cut: int
    trouble: str
    lost: bool = False  # the browser failed: the job that was open here is gone, and says nothing


def pages_root() -> Path:
    found = importlib.util.find_spec("miniwob")
    if found is None or found.origin is None:
        raise RuntimeError("the benchmark pages are missing: pip install --no-deps miniwob")
    return Path(found.origin).parent / "html"


class _Pages(ThreadingHTTPServer):
    def handle_error(self, request: Any, client_address: Any) -> None:
        """A browser that closes halfway through a page is no fault of ours."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_: Any) -> None:
        return

    def do_GET(self) -> None:
        own = {"/__eye__.js": ("text/javascript", EYE.read_text(encoding="utf-8")),
               "/__farm__.html": ("text/html", FARM % (list(FURNITURE), WIDE, HIGH))}
        if self.path not in own:
            super().do_GET()
            return
        kind, body = own[self.path]
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Farm:
    """``seeds`` holds the first screen's number for each page; its later jobs count up from
    there, so what a page shows does not depend on how the others, or it, got on before."""

    def __init__(self, tasks: Sequence[Task], seeds: Sequence[int], longest: int = 15,
                 settle: int = 0, show: bool = False, renew: int = RENEW) -> None:
        self.tasks, self.longest, self.settle, self.renew = list(tasks), longest, settle, renew
        self.seeds = list(seeds)
        self.steps = [0] * len(self.tasks)
        self.before: List[Any] = [None] * len(self.tasks)
        self.crashes, self.calm = 0, 0  # tabs lost in a row, and steps since the last one
        self.server = _Pages(
            ("127.0.0.1", 0), functools.partial(_Quiet, directory=str(pages_root())))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.play = sync_playwright().start()
        channel = os.environ.get("FULLERENE_BROWSER") or ("msedge" if os.name == "nt" else None)
        self.browser = self.play.chromium.launch(headless=not show, channel=channel)
        # Pages outside the window work as usual but are never painted, which is most of the cost.
        view = {"width": 1600, "height": 1300} if show else {"width": WIDE, "height": 1}
        self.view = view
        self._tab()

    def _tab(self) -> None:
        self.page = self.browser.new_page(viewport=self.view)
        self.page.set_default_timeout(PATIENCE_MS)
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/__farm__.html")

    def open(self) -> List[Seen]:
        raw = self.page.evaluate("([t, s]) => open(t, s)",
                                 [[{"page": t.page, "mode": t.mode} for t in self.tasks],
                                  self.seeds])
        return [self._seen(k, r) for k, r in enumerate(raw)]

    def step(self, acts: Sequence[Optional[Act]], looks: Sequence[Screen]) -> List[Seen]:
        self.steps = [n + 1 for n in self.steps]
        orders = [None if a is None else {"do": a.do, "at": a.at, "text": a.text,
                                          "role": s.things[a.at].role}
                  for a, s in zip(acts, looks)]
        quit_ = [n >= self.longest for n in self.steps]
        try:
            raw = self.page.evaluate("([a, s, q, w, r]) => step(a, s, q, w, r)", [
                orders, [s + 1 for s in self.seeds], quit_, self.settle, self.renew])
        except Error as fault:
            self.crashes = self.crashes + 1 if self.calm <= self.longest else 1
            if "crashed" not in str(fault) or self.crashes >= CRASHES:
                raise
            self.calm = 0
            return self._again()
        self.calm += 1
        self.seeds = [s + (r["over"] is not None) for s, r in zip(self.seeds, raw)]
        return [self._seen(k, r) for k, r in enumerate(raw)]

    def _again(self) -> List[Seen]:
        """The tab has crashed: a new one, and the jobs that were open begin again on the same
        screens, so that every pupil still sits the same exam."""
        self.page.close()
        self._tab()
        self.steps, self.before = [0] * len(self.tasks), [None] * len(self.tasks)
        return [replace(s, trouble="the browser tab crashed", lost=True) for s in self.open()]

    def _seen(self, k: int, raw: Dict[str, Any]) -> Seen:
        over = raw["over"]
        if over:
            self.steps[k], self.before[k] = 0, None
        now = [{**i, "touched": 0, "last": False} for i in raw["items"]]
        screen = Screen(raw["goal"], tuple(thing(i) for i in raw["items"]), WIDE, HIGH,
                        self.steps[k], self.before[k] is None or now != self.before[k])
        self.before[k] = now
        return Seen(screen, None if over is None else float(over["paid"]),
                    bool(over and over["done"]), raw["cut"], raw["trouble"])

    def close(self) -> None:
        self.browser.close()
        self.play.stop()
        self.server.shutdown()
        self.server.server_close()

    def __enter__(self) -> "Farm":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
