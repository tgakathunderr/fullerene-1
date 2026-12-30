"""The same job for an ordinary network: same senses, same size, same memories, same nights,
but trained by backpropagation and Adam (a double DQN). It shows what doing without backprop
costs or saves."""
from __future__ import annotations

from typing import List, Sequence

import numpy as np
import torch
from torch import nn

from fullerene.brain import Brain, BrainConfig
from fullerene.memory import Memory, Moment, aims
from fullerene.senses import GRAIN, ROWS, SCENE, View


class Net(nn.Module):
    """BIB-3's stream: every layer adds to what arrived from below."""

    def __init__(self, inputs: int, hidden: Sequence[int]) -> None:
        super().__init__()
        self.first = nn.Linear(inputs, hidden[0])
        self.more = nn.ModuleList(nn.Linear(a, b) for a, b in zip(hidden, hidden[1:]))
        self.norms = nn.ModuleList(nn.LayerNorm(h, elementwise_affine=False) for h in hidden)
        self.out = nn.Linear(hidden[-1], 1)
        self.gain = 1.0 / len(hidden) ** 0.5

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        leak = nn.functional.leaky_relu
        stream = leak(self.norms[0](self.first(x)), 0.01)
        for layer, norm in zip(self.more, self.norms[1:]):
            stream = stream + self.gain * leak(norm(layer(stream)), 0.01)
        return self.out(stream)[:, 0]


class Backprop:
    USUAL_RATE = 3e-4  # a common choice for Adam; taken unless ``cfg`` asks for another

    def __init__(self, seed: int = 0, cfg: BrainConfig = BrainConfig()) -> None:
        torch.manual_seed(seed)
        self.cfg, self.rng = cfg, np.random.default_rng(seed)
        self.net, self.settled = Net(SCENE + ROWS, cfg.hidden), Net(SCENE + ROWS, cfg.hidden)
        self.settled.load_state_dict(self.net.state_dict())
        rate = self.USUAL_RATE if cfg.rate == BrainConfig.rate else cfg.rate
        self.adam = torch.optim.Adam(self.net.parameters(), lr=rate)
        self.memory = Memory(cfg.slots)
        self.awake = self.lived = self.slept = 0
        self.surprise = 0.0

    def _worths(self, net: Net, views: Sequence[View]) -> List[np.ndarray]:
        counts = np.array([len(v.rows) for v in views])
        x = Brain._sensed(np.stack([v.scene for v in views]),
                          np.concatenate([v.rows for v in views]), counts)
        with torch.no_grad():
            return np.split(net(torch.from_numpy(x)).numpy(), np.cumsum(counts)[:-1])

    def worths(self, views: Sequence[View]) -> List[np.ndarray]:
        return self._worths(self.settled, views)

    choose = Brain.choose
    live = Brain.live

    def sleep(self) -> None:
        judge = Net(SCENE + ROWS, self.cfg.hidden)
        judge.load_state_dict(self.net.state_dict())
        misses = [self._relive(self.memory.some(self.rng, self.cfg.batch, self.cfg.vivid), judge)
                  for _ in range(int(self.cfg.replays * self.awake / self.cfg.batch))]
        self.surprise = float(np.mean(misses)) if misses else 0.0
        self.awake = 0
        self.slept += 1

    def _relive(self, moments: List[Moment], judge: Net) -> float:
        aim = aims(moments, lambda v: self._worths(self.net, v),
                   lambda v: self._worths(judge, v),
                   self.cfg.gamma, self.cfg.hindsight, self.cfg.regret)
        x = Brain._sensed(np.stack([m.view.scene for m in moments]),
                          np.stack([m.view.rows[m.did] for m in moments]),
                          np.ones(len(moments), dtype=int))
        guess = self.net(torch.from_numpy(x))
        loss = nn.functional.smooth_l1_loss(guess, torch.from_numpy(aim))
        self.adam.zero_grad()
        loss.backward()
        self.adam.step()
        with torch.no_grad():
            for held_, quick_ in zip(self.settled.parameters(), self.net.parameters()):
                held_ += self.cfg.settling * (quick_ - held_)
        misses = (torch.from_numpy(aim) - guess).abs().detach().numpy()
        for moment, far in zip(moments, misses.tolist()):
            moment.taught = min(far, 1.0)
        return float(misses.mean())

    def save(self, path: str) -> None:
        torch.save(self.settled.state_dict(), path)
