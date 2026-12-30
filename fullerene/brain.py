"""The brain of Fullerene 1, made of BIB-3's parts.

BIB-3 chooses among a fixed set of actions. A screen offers a different set every moment, so
here the brain weighs whatever acts are open: each one passes through the same cortex, which
says what doing it now would be worth, and the acts compete. Everything that learns is BIB-3's
and is used as it stands:

- the cortex (``bib3.cortex.pc``): errors come down through separate feedback synapses that
  learn to mirror the forward ones, so no error is ever carried back through a forward weight;
- gain control (``bib3.cortex.gain``): a synapse changes by post-synaptic signal times
  pre-synaptic rate, each neuron bringing both to a common size;
- worth learned in sleep (``bib3.striatum``): remembered moments are lived again and judged by
  the self that fell asleep; quick synapses change at once and settled ones slowly follow, and
  waking life hears the settled ones.

What BIB-3 does and this does not: it has no drives of its own, no one-shot memory and no
imagination, and it learns from finished jobs in sleep rather than at every tick."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import List, Optional, Sequence, Tuple

import numpy as np

from fullerene.bib3.cortex.gain import Replay
from fullerene.bib3.cortex.pc import PredictiveCortex
from fullerene.memory import Memory, Moment, aims
from fullerene.senses import GRAIN, ROWS, SCENE, View

LIMIT = 1.0  # no one moment surprises by more than this
SMALL = np.float32
MOST_LAYERS, WIDEST = 16, 4096  # a weights file asking for more is refused


@dataclass(frozen=True)
class BrainConfig:
    hidden: Tuple[int, ...] = (256, 256)
    gamma: float = 0.95  # what a reward one act later is worth now, so short ways win
    rate: float = 0.001
    batch: int = 64  # moments relived at once
    replays: float = 4.0  # moments relived for each one lived
    settling: float = 0.01  # how much of what is quick becomes settled with each batch
    awake: int = 2_000  # moments lived before the brain sleeps; lesion: 0
    slots: int = 200_000  # moments kept
    vivid: int = 3  # memories that come to mind for each one relived; 1: any as likely as any
    sting: float = 0.0  # how much a failed job hurts; at 1 the brain learns to stall instead
    regret: float = 0.0  # how much an act is marked down for being worse than the best one open
    hindsight: bool = True  # an act is worth at least what once came of it; lesion: False


class Brain:
    def __init__(self, seed: int = 0, cfg: BrainConfig = BrainConfig()) -> None:
        self.cfg = cfg
        self.rng = np.random.default_rng(seed)
        self.cortex = PredictiveCortex(SCENE + ROWS, cfg.hidden, 1, self.rng, empty_input=True)
        self._lighten(self.cortex)
        self.settled = self.cortex.still()
        self.replay = Replay(self.cortex, cfg.rate)
        self.memory = Memory(cfg.slots)
        self.awake = 0
        self.lived = 0
        self.slept = 0
        self.surprise = 0.0  # how far off its judgements were in the last sleep

    @staticmethod
    def _lighten(cortex: PredictiveCortex) -> None:
        """Single precision: twice as fast, and the brain does not need more."""
        cortex.weights = [w.astype(SMALL) for w in cortex.weights]
        cortex.biases = [b.astype(SMALL) for b in cortex.biases]
        cortex.core.feedback = [f.astype(SMALL) for f in cortex.core.feedback]
        cortex._top_feedback = cortex._top_feedback.astype(SMALL)

    # --- judging what is open --------------------------------------------------------------
    @staticmethod
    def _sensed(scenes: np.ndarray, rows: np.ndarray, counts: np.ndarray) -> np.ndarray:
        """One row for each act: the scene it is in, then the act itself."""
        out = np.empty((len(rows), SCENE + ROWS), dtype=SMALL)
        out[:, :SCENE] = np.repeat(scenes, counts, axis=0)
        out[:, SCENE:] = rows
        out *= 1.0 / GRAIN
        return out

    def _worths(self, cortex: PredictiveCortex, views: Sequence[View]) -> List[np.ndarray]:
        counts = np.array([len(v.rows) for v in views])
        x = self._sensed(np.stack([v.scene for v in views]),
                         np.concatenate([v.rows for v in views]), counts)
        return np.split(cortex.many(x)[:, 0], np.cumsum(counts)[:-1])

    def worths(self, views: Sequence[View]) -> List[np.ndarray]:
        """What each open act seems worth, for each of several screens."""
        return self._worths(self.settled, views)

    def choose(self, views: Sequence[View], daring: Sequence[float]) -> List[int]:
        """Pick an act on each screen. ``daring`` 0 takes the best one; the higher it is, the
        more often another gets its chance."""
        picks: List[int] = []
        for worth, heat in zip(self.worths(views), daring):
            if heat <= 0.0:
                picks.append(int(worth.argmax()))
                continue
            odds = np.exp((worth - worth.max()).astype(np.float64) / heat)
            picks.append(int(self.rng.choice(len(odds), p=odds / odds.sum())))
        return picks

    # --- learning --------------------------------------------------------------------------
    def live(self, job: List[Moment]) -> None:
        """A finished job is remembered. When enough has been lived, the brain sleeps."""
        self.memory.keep(job)
        self.awake += len(job)
        self.lived += len(job)
        if self.cfg.awake and self.awake >= self.cfg.awake and len(self.memory) >= self.cfg.batch:
            self.sleep()

    def sleep(self) -> None:
        judge = self.cortex.still()
        misses = [self._relive(self.memory.some(self.rng, self.cfg.batch, self.cfg.vivid), judge)
                  for _ in range(int(self.cfg.replays * self.awake / self.cfg.batch))]
        self.surprise = float(np.mean(misses)) if misses else 0.0
        self.awake = 0
        self.slept += 1

    def _relive(self, moments: List[Moment], judge: PredictiveCortex) -> float:
        aim = aims(moments, lambda v: self._worths(self.cortex, v),
                   lambda v: self._worths(judge, v),
                   self.cfg.gamma, self.cfg.hindsight, self.cfg.regret)
        x = self._sensed(np.stack([m.view.scene for m in moments]),
                         np.stack([m.view.rows[m.did] for m in moments]),
                         np.ones(len(moments), dtype=int))
        seen = self.cortex.sweeps(x)
        miss = aim[:, None] - seen.output
        for moment, far in zip(moments, np.abs(miss[:, 0]).tolist()):
            moment.taught = min(far, LIMIT)
        self.replay.learn(seen, np.clip(miss, -LIMIT, LIMIT))
        for settled, quick_ in zip(self.settled.weights + self.settled.biases,
                                   self.cortex.weights + self.cortex.biases):
            settled += self.cfg.settling * (quick_ - settled)
        return float(np.abs(miss).mean())

    # --- keeping it ------------------------------------------------------------------------
    def save(self, path: str) -> None:
        """Write what the brain has learned: its synapses and what is usual for its neurons."""
        out = {"config": np.array(repr(asdict(self.cfg))),
               "life": np.array([self.lived, self.slept, self.cortex.ticks])}
        for name, cortex in (("quick", self.cortex), ("settled", self.settled)):
            for i, (w, b) in enumerate(zip(cortex.weights, cortex.biases)):
                out[f"{name}_w{i}"], out[f"{name}_b{i}"] = w, b
        for i, f in enumerate(self.cortex.feedback):
            out[f"feedback{i}"] = f
        for name, gains in (("heard", self.replay.heard), ("taught", self.replay.taught)):
            for i, g in enumerate(gains):
                out[f"{name}{i}"], out[f"{name}_met{i}"] = g.power, np.array(g.met)
        np.savez_compressed(path, **out)

    @classmethod
    def load(cls, path: str, seed: int = 0) -> "Brain":
        import ast

        with np.load(path, allow_pickle=False) as kept:
            cfg = ast.literal_eval(str(kept["config"]))
            hidden = tuple(int(h) for h in cfg["hidden"])
            if not 1 <= len(hidden) <= MOST_LAYERS or max(hidden) > WIDEST:
                raise ValueError(f"{path} asks for a brain of size {hidden}")
            brain = cls(seed, BrainConfig(**{**cfg, "hidden": hidden}))
            if kept["quick_w0"].shape != brain.cortex.weights[0].shape:
                raise ValueError(f"{path} was made for other senses than these")
            for name, cortex in (("quick", brain.cortex), ("settled", brain.settled)):
                n = len(cortex.weights)
                cortex.weights = [kept[f"{name}_w{i}"] for i in range(n)]
                cortex.biases = [kept[f"{name}_b{i}"] for i in range(n)]
            brain.cortex.core.feedback = [kept[f"feedback{i}"] for i in range(n - 2)]
            brain.cortex._top_feedback = kept[f"feedback{n - 2}"]
            brain.settled.core.feedback = brain.cortex.core.feedback
            for name, gains in (("heard", brain.replay.heard), ("taught", brain.replay.taught)):
                for i, g in enumerate(gains):
                    g.power, g.met = kept[f"{name}{i}"], int(kept[f"{name}_met{i}"])
            brain.lived, brain.slept, brain.cortex.ticks = (int(v) for v in kept["life"])
        return brain
