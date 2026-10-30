"""Apply cuts to audio without clicks.

Each cut point is moved to the quietest spot within ±10 ms (|x| smoothed
over 1 ms), and the two sides are joined with an equal-power (sin/cos)
crossfade centred on the cut points. Centring the crossfade means it removes
nothing beyond the cut itself, so the CutMap is exact to the sample.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .cutmap import Cut, CutMap
from .gaps import PlannedCut


def quietest(x: np.ndarray, rate: int, at: int, radius: float = 0.010, smooth: float = 0.001) -> int:
    r, s = int(round(radius * rate)), max(1, int(round(smooth * rate)))
    lo, hi = max(at - r - s, 0), min(at + r + s + 1, len(x))
    level = np.convolve(np.abs(x[lo:hi]), np.ones(s) / s, mode="same")
    a, b = max(at - r, 0), min(at + r + 1, len(x))
    return a + int(np.argmin(level[a - lo:b - lo]))


def snap(x: np.ndarray, rate: int, planned: Sequence[PlannedCut], words: list[dict],
         xfade: float = 0.010) -> list[Cut]:
    """Planned cuts in seconds -> cuts in samples, snapped to quiet points,
    keeping half a crossfade clear of each cut's neighbours."""
    half = int(round(xfade * rate)) // 2
    cuts = []
    for p in planned:
        a = quietest(x, rate, int(round(p.start * rate)))
        b = quietest(x, rate, int(round(p.end * rate)))
        lo, hi = int(np.ceil(p.gap.start * rate)) + half, int(np.floor(p.gap.end * rate)) - half
        a, b = min(max(a, lo), hi), min(max(b, lo), hi)
        if b - a < 2 * half:
            continue
        cuts.append(Cut(a, b, words[p.gap.after]["i"], p.kind, p.gap.length))
    return cuts


def apply(x: np.ndarray, rate: int, cuts: Sequence[Cut], xfade: float = 0.010) -> tuple[np.ndarray, CutMap]:
    cmap = CutMap(rate, len(x), list(cuts))
    half = int(round(xfade * rate)) // 2
    n = 2 * half
    theta = (np.arange(n) + 0.5) / n * (np.pi / 2)
    fade_out, fade_in = np.cos(theta).astype(np.float32), np.sin(theta).astype(np.float32)
    parts, pos = [], 0
    for c in cmap.cuts:
        if c.src_in - half < pos or c.src_out + half > len(x):
            raise ValueError(f"cut {c} leaves no room for its crossfade")
        parts.append(x[pos:c.src_in - half])
        parts.append(x[c.src_in - half:c.src_in + half] * fade_out + x[c.src_out - half:c.src_out + half] * fade_in)
        pos = c.src_out + half
    parts.append(x[pos:])
    y = np.concatenate(parts).astype(np.float32)
    assert len(y) == cmap.output_samples
    return y, cmap
