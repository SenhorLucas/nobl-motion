"""Level to an integrated loudness target under a true-peak ceiling.

The gain is linear (one number for the whole file), so the voice keeps its
dynamics. Speech often has more than the 14.5 dB between peak and loudness
that -16 LUFS / -1.5 dBTP allow: the tutorial VO has about 20. Then
ffmpeg's loudnorm silently gives up linear mode and compresses everything.
Instead, only the peaks that would cross the ceiling go through a
lookahead limiter, run at 4x oversampling so it catches true peaks. The
summary says how hard it worked. Measurement is ffmpeg's ebur128 (BS.1770).
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import audio_io


@dataclass(frozen=True)
class Loudness:
    integrated: float   # LUFS
    true_peak: float    # dBTP
    lra: float          # LU


@dataclass(frozen=True)
class Levelled:
    before: Loudness
    after: Loudness
    gain_db: float
    limited_db: float   # how far the limiter pulled the highest peak down (0 = untouched)


def measure_file(path: Path) -> Loudness:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    summary = err[err.rindex("Summary:"):]

    def grab(label: str) -> float:
        return float(re.search(rf"{label}:\s+(-?[\d.]+|-inf)", summary).group(1))
    return Loudness(grab("I"), grab("Peak"), grab("LRA"))


def measure(audio: np.ndarray, rate: int) -> Loudness:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.wav"
        audio_io.write_wav(p, audio, rate)
        return measure_file(p)


def _limit(audio: np.ndarray, rate: int, ceiling_db: float) -> np.ndarray:
    """Lookahead limiter at 4x the rate; latency compensated, so timing is unchanged."""
    limit = 10 ** (ceiling_db / 20)
    chain = (f"aresample={rate * 4}:resampler=soxr,"
             f"alimiter=limit={limit:.6f}:attack=1:release=60:level=false:latency=true,"
             f"aresample={rate}:resampler=soxr")
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "in.wav", Path(d) / "out.wav"
        audio_io.write_wav(src, audio, rate)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", chain, "-c:a", "pcm_f32le", str(dst)],
                       check=True)
        y, _ = audio_io.read_wav(dst)
    return y[:len(audio)] if len(y) >= len(audio) else np.pad(y, (0, len(audio) - len(y)))


def level(audio: np.ndarray, rate: int, lufs: float = -16.0, tp: float = -1.5,
          margin: float = 0.4, tolerance: float = 0.1) -> tuple[np.ndarray, Levelled]:
    before = measure(audio, rate)
    gain = lufs - before.integrated
    for _ in range(4):
        y = audio * np.float32(10 ** (gain / 20))
        peak = before.true_peak + gain
        limited = max(0.0, peak - (tp - margin))
        if limited > 0:
            y = _limit(y, rate, tp - margin)
        after = measure(y, rate)
        if abs(after.integrated - lufs) <= tolerance:
            break
        gain += lufs - after.integrated     # the limiter costs a little loudness: make it up
    return y, Levelled(before, after, gain, limited)
