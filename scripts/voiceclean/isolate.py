"""High-pass, partial voice isolation and optional dereverberation.

Isolation is DeepFilterNet 3 (MIT/Apache-2.0) with its attenuation limit: it
removes at most `atten_db` dB of what it judges not to be voice, which is what
keeps it from muffling the voice at full strength. The model runs at 48 kHz.
Its weights are downloaded once, on first use, to ~/Library/Caches/DeepFilterNet.

Dereverberation is WPE (nara_wpe, MIT), for a room's echo rather than its
noise. It is an optional extra: `uv run --extra dereverb scripts/voice_clean.py ... --dereverb`.
"""
from __future__ import annotations

import warnings
from functools import lru_cache
from math import gcd

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

DF_RATE = 48000


def highpass(x: np.ndarray, rate: int, freq: float = 80.0) -> np.ndarray:
    sos = butter(2, freq, "highpass", fs=rate, output="sos")
    return sosfilt(sos, x).astype(np.float32)


def _resample(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst:
        return x
    g = gcd(src, dst)
    return resample_poly(x, dst // g, src // g).astype(np.float32)


@lru_cache(maxsize=1)
def _model():
    with warnings.catch_warnings():     # df imports a torchaudio path that moved in 2.1
        warnings.simplefilter("ignore", UserWarning)
        from df.enhance import enhance, init_df
    model, state, _ = init_df(log_level="ERROR", log_file=None)
    return model, state, enhance


def isolate(x: np.ndarray, rate: int, atten_db: float) -> np.ndarray:
    """Remove up to `atten_db` dB of non-voice. 0 returns the input."""
    if atten_db <= 0:
        return x
    import torch
    model, state, enhance = _model()
    y = _resample(x, rate, DF_RATE)
    with torch.no_grad():
        y = enhance(model, state, torch.from_numpy(np.ascontiguousarray(y))[None], atten_lim_db=atten_db)
    y = _resample(y.numpy()[0].astype(np.float32), DF_RATE, rate)
    return _fit(y, len(x))


def dereverb(x: np.ndarray, rate: int, taps: int = 10, delay: int = 3, iterations: int = 3) -> np.ndarray:
    try:
        from nara_wpe.utils import istft, stft
        from nara_wpe.wpe import wpe
    except ImportError as e:
        raise SystemExit("--dereverb needs nara_wpe: uv run --extra dereverb scripts/voice_clean.py ...") from e
    size, shift = 512, 128
    spec = stft(x[None], size=size, shift=shift)                  # (1, T, F)
    out = wpe(spec.transpose(2, 0, 1), taps=taps, delay=delay, iterations=iterations).transpose(1, 2, 0)
    return _fit(istft(out, size=size, shift=shift)[0].astype(np.float32), len(x))


def _fit(y: np.ndarray, n: int) -> np.ndarray:
    return y[:n] if len(y) >= n else np.pad(y, (0, n - len(y)))
