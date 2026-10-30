"""What to do with each gap: how long it may stay, and how far it is lowered.

A gap's target depends on the word before it: a sentence end (. ? !) gets
the longest pause, a comma (or ; :) a shorter one, any other word the
shortest. A longer gap is shortened to its target by cutting out its middle,
so the word tail before and the attack after are kept. The head and tail of
the recording are lowered but never cut.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .edges import Gap

CLOSERS = "\"'»”’)]"


@dataclass(frozen=True)
class Targets:
    sentence: float
    comma: float
    word: float


PRESETS = {
    "tutorial": Targets(sentence=0.40, comma=0.25, word=0.18),
    "reels": Targets(sentence=0.28, comma=0.16, word=0.10),
}


@dataclass(frozen=True)
class PlannedCut:
    start: float        # seconds, source
    end: float
    gap: Gap
    kind: str


def kind_of(word: str) -> str:
    w = word.rstrip(CLOSERS)
    if w.endswith((".", "?", "!", "…")):
        return "sentence"
    if w.endswith((",", ";", ":", "—", "–")):
        return "comma"
    return "word"


def plan_cuts(words: list[dict], gaps: list[Gap], targets: Targets, min_cut: float = 0.03) -> list[PlannedCut]:
    out = []
    for g in gaps:
        if g.after < 0 or g.after + 1 >= len(words):
            continue        # head or tail
        kind = kind_of(words[g.after]["w"])
        target = getattr(targets, kind)
        if g.length - target < min_cut:
            continue
        out.append(PlannedCut(g.start + target / 2, g.end - target / 2, g, kind))
    return out


def duck_gain(n: int, rate: int, gaps: list[Gap], duck_db: float, min_gap: float = 0.08,
              ramp: float = 0.02) -> tuple[np.ndarray, int]:
    """Per-sample gain: 1 on speech, -duck_db inside each gap of at least `min_gap`.
    Raised-cosine ramps sit inside the gap, so no word is touched."""
    gain = np.ones(n, np.float32)
    low = 10 ** (-duck_db / 20)
    count = 0
    for g in gaps:
        if g.length < min_gap or duck_db <= 0:
            continue
        a, b = int(round(g.start * rate)), min(int(round(g.end * rate)), n)
        r = min(int(round(ramp * rate)), (b - a) // 2)
        if r <= 0:
            continue
        down = low + (1 - low) * 0.5 * (1 + np.cos(np.linspace(0, np.pi, r, endpoint=False)))
        head, tail = a == 0, b == n         # the recording's own edges need no ramp
        gain[a:b] = low
        if not head:
            gain[a:a + r] = down
        if not tail:
            gain[b - r:b] = down[::-1]
        count += 1
    return gain, count
