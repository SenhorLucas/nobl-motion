"""Synthetic 'speech': tone bursts (words) over a quiet noise floor."""
from __future__ import annotations

import numpy as np

RATE = 48000


def bursts(spans: list[tuple[float, float]], duration: float, rate: int = RATE, level: float = 0.2,
           noise: float = 1e-4, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = (rng.standard_normal(int(duration * rate)) * noise).astype(np.float32)
    for k, (a, b) in enumerate(spans):
        i, j = int(a * rate), int(b * rate)
        t = np.arange(j - i) / rate
        env = np.minimum(1, np.minimum(t, t[::-1]) / 0.005)     # 5 ms attack/release
        x[i:j] += (level * env * np.sin(2 * np.pi * (180 + 40 * k) * t)).astype(np.float32)
    return x


def words(spans: list[tuple[float, float]], texts: list[str], shift: float = 0.0) -> list[dict]:
    return [{"i": k, "w": w, "start": round(a + shift, 3), "end": round(b + shift, 3), "p": 0.9}
            for k, ((a, b), w) in enumerate(zip(spans, texts))]
