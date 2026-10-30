"""Snap word edges to the silences in the audio.

Whisper's word timings are loose in two ways. They run early overall (about
0.15 s on the tutorial VO), and a word often stretches across the pause after
it, so the transcript shows no gap where the audio has one. So:

1. Estimate Whisper's overall offset: the median distance from each clear
   transcript gap to the silence it overlaps. Shift every word by it.
2. Give each silence to the nearest word boundary, if it lies within
   `window` (±80 ms) of it. A silence further from every boundary is a
   closure or a hesitation inside a word and is left alone.
3. At a boundary with silences, the words end and start at the silences'
   outer edges, keeping `guard` of silence on the speech side for word tails
   and attacks. Short sounds between two of those silences (breaths, clicks)
   become part of the gap.

Only a boundary confirmed by a silence becomes a gap (`Gap.verified`); cuts
and ducking happen nowhere else, so speech is never cut into.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Gap:
    after: int          # index (position in the word list) of the word before; -1 = head
    start: float
    end: float

    @property
    def length(self) -> float:
        return self.end - self.start


@dataclass(frozen=True)
class EdgeStats:
    offset: float           # Whisper offset applied to every word, seconds
    moved: int              # edges moved by more than 10 ms beyond the offset
    max_move: float         # largest such move, seconds
    unassigned: list[tuple[float, float]]   # silences >= 0.15 s given to no boundary


def estimate_offset(words: list[dict], silences: list[tuple[float, float]],
                    min_gap: float = 0.10, reach: float = 0.40, limit: float = 0.30) -> float:
    """Median distance from Whisper's boundaries to the silences near them.

    Where the transcript shows gaps, each word end before one is compared
    with the start of the silence it overlaps: the most reliable measure.
    Only if there are fewer than three such gaps (Whisper stretched every
    word across its pause) does it compare word starts with silence ends,
    which breaths before a word make noisier; there, only silences of at
    least 0.15 s count, so a closure inside a word is not taken for a pause.
    """
    ends, starts = [], []
    for a, b in zip(words, words[1:]):
        near = [s for s in silences if s[1] > a["end"] - reach and s[0] < b["start"] + reach]
        if b["start"] - a["end"] >= min_gap:
            if near:
                ends.append(min(near, key=lambda s: abs(s[0] - a["end"]))[0] - a["end"])
            continue
        near = [s for s in near if s[1] - s[0] >= 0.15]
        if near:
            starts.append(min(near, key=lambda s: abs(s[1] - b["start"]))[1] - b["start"])
    d = ends if len(ends) >= 3 else starts
    return float(np.clip(np.median(d), -limit, limit)) if len(d) >= 3 else 0.0


def refine(words: list[dict], silences: list[tuple[float, float]], duration: float, *,
           window: float = 0.08, guard: float = 0.015, min_word: float = 0.05
           ) -> tuple[list[dict], list[Gap], EdgeStats]:
    """Return re-timed copies of `words`, the verified gaps (head, between words, tail) and stats."""
    offset = estimate_offset(words, silences)
    out = [dict(w, start=_clip(w["start"] + offset, duration), end=_clip(w["end"] + offset, duration))
           for w in words]
    n = len(out)
    # boundary k sits between word k-1 and word k; 0 is the head, n the tail
    regions = [(0.0, out[0]["start"] if n else duration)]
    regions += [tuple(sorted((out[k - 1]["end"], out[k]["start"]))) for k in range(1, n)]
    regions += [(out[-1]["end"] if n else 0.0, duration)]

    owned: dict[int, list[tuple[float, float]]] = {}
    unassigned = []
    for s in silences:
        dist = [_distance(s, r) for r in regions]
        k = int(np.argmin(dist))
        if dist[k] > window:
            if s[1] - s[0] >= 0.15:
                unassigned.append(s)
            continue
        overlaps = [j for j, dj in enumerate(dist) if dj == 0]
        if len(overlaps) > 1:      # spans several boundaries: give it to the one it covers most
            k = max(overlaps, key=lambda j: _overlap(s, regions[j]))
        owned.setdefault(k, []).append(s)

    gaps, moved = [], []
    for k, ss in sorted(owned.items()):
        g0, g1 = min(s[0] for s in ss), max(s[1] for s in ss)
        if k == 0:
            g0, g1 = 0.0, (g1 - guard if g1 < duration else duration)
        elif k == n:
            g0, g1 = (g0 + guard if g0 > 0 else 0.0), duration
        else:
            g0, g1 = g0 + guard, g1 - guard
        if g1 - g0 <= 0:
            continue
        if k > 0:
            prev = out[k - 1]
            g0 = max(g0, prev["start"] + min_word)
            moved.append(g0 - prev["end"])
            prev["end"] = g0
        if k < n:
            nxt = out[k]
            g1 = min(g1, nxt["end"] - min_word)
            moved.append(g1 - nxt["start"])
            nxt["start"] = g1
        if g1 > g0:
            gaps.append(Gap(k - 1, g0, g1))

    _monotonic(out, min_word)
    big = [abs(m) for m in moved if abs(m) > 0.010]
    return out, gaps, EdgeStats(offset, len(big), max(big, default=0.0), unassigned)


def _monotonic(words: list[dict], min_word: float) -> None:
    for a, b in zip(words, words[1:]):
        if b["start"] < a["end"]:
            mid = (a["end"] + b["start"]) / 2
            a["end"], b["start"] = mid, mid
    for w in words:
        w["end"] = max(w["end"], w["start"])


def _clip(t: float, duration: float) -> float:
    return min(max(t, 0.0), duration)


def _distance(s: tuple[float, float], r: tuple[float, float]) -> float:
    return max(0.0, r[0] - s[1], s[0] - r[1])


def _overlap(s: tuple[float, float], r: tuple[float, float]) -> float:
    return max(0.0, min(s[1], r[1]) - max(s[0], r[0]))
