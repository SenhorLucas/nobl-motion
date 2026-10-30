"""Energy envelope and the silences in it.

The envelope is the RMS of 10 ms frames every 5 ms, in dB. Two thresholds
are set between the noise floor (a low percentile of the frames) and the
speech level (a high percentile): a frame at or above `high` is speech, and
speech extends through neighbouring frames down to `low` (hysteresis), which
keeps soft onsets and word tails. Everything else is silence; silences shorter
than `min_silence` are part of the speech around them (closures in a word).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

FRAME = 0.010
HOP = 0.005


@dataclass(frozen=True)
class Envelope:
    db: np.ndarray      # one value per frame
    hop: float          # seconds between frames
    frame: float        # frame length, seconds

    def start(self, k: int) -> float:
        return k * self.hop

    def end(self, k: int) -> float:
        return k * self.hop + self.frame

    def index(self, t: float) -> int:
        """The first frame that starts at or after t."""
        return int(np.ceil(t / self.hop - 1e-9))


@dataclass(frozen=True)
class Thresholds:
    floor: float
    speech: float
    high: float
    low: float


def envelope(x: np.ndarray, rate: int, frame: float = FRAME, hop: float = HOP) -> Envelope:
    n, h = int(round(frame * rate)), int(round(hop * rate))
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    starts = np.arange(0, max(len(x) - n, 0) + 1, h)
    rms = np.sqrt((c[starts + n] - c[starts]) / n)
    return Envelope(20 * np.log10(rms + 1e-10), h / rate, n / rate)


def thresholds(env: Envelope, high_at: float = 0.40, low_at: float = 0.20) -> Thresholds:
    """`high_at`/`low_at` place the thresholds between floor (0) and speech (1)."""
    floor = float(np.percentile(env.db, 10))
    speech = float(np.percentile(env.db, 90))
    span = speech - floor
    return Thresholds(floor, speech, floor + high_at * span, floor + low_at * span)


def speech_mask(env: Envelope, thr: Thresholds) -> np.ndarray:
    """True on speech frames: runs above `low` that reach `high` somewhere."""
    above = env.db >= thr.low
    mask = np.zeros_like(above)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], above.astype(np.int8), [0]])))
    for a, b in zip(edges[::2], edges[1::2]):
        if (env.db[a:b] >= thr.high).any():
            mask[a:b] = True
    return mask


def silences(env: Envelope, thr: Thresholds, min_silence: float = 0.06) -> list[tuple[float, float]]:
    """Silent intervals in seconds. A silence spans the quiet frames' windows,
    so it holds no speech energy at any point."""
    quiet = ~speech_mask(env, thr)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet.astype(np.int8), [0]])))
    out = []
    for a, b in zip(edges[::2], edges[1::2]):     # quiet frames a .. b-1
        t0, t1 = env.start(a), env.end(b - 1)
        if t1 - t0 >= min_silence:
            out.append((t0, t1))
    return out
