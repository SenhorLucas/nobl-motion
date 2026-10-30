"""The whole chain: high-pass, isolation, edges, gaps, cuts, loudness.

`analyse` decides everything that depends on where the words are. It looks
at a copy isolated at ANALYSIS_ISOLATION, whatever strength the output uses,
so the cuts are the same in every --preview version. `render` then makes the
audio at one isolation strength.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import edges, gaps, isolate, loudness, splice, vad
from .cutmap import Cut, CutMap

ANALYSIS_ISOLATION = 12.0


@dataclass(frozen=True)
class Options:
    targets: gaps.Targets = field(default_factory=lambda: gaps.PRESETS["tutorial"])
    mode: str = "cut"           # cut | duck
    duck_db: float = 24.0
    isolation: float = 12.0     # dB DeepFilterNet may remove; 0 = off
    dereverb: bool = False
    lufs: float = -16.0
    tp: float = -1.5
    xfade: float = 0.010


@dataclass
class Analysis:
    rate: int
    base: np.ndarray            # high-passed (and dereverbed) source
    iso: np.ndarray             # base, isolated at ANALYSIS_ISOLATION
    thresholds: vad.Thresholds
    silences: list[tuple[float, float]]
    words: list[dict]           # edge-refined, source time
    gaps: list[edges.Gap]
    stats: edges.EdgeStats
    cuts: list[Cut]             # snapped, in samples; empty in duck mode


@dataclass
class Rendered:
    audio: np.ndarray
    cmap: CutMap
    levelled: loudness.Levelled
    ducked: int


def analyse(x: np.ndarray, rate: int, words: list[dict], opts: Options) -> Analysis:
    base = isolate.highpass(x, rate)
    if opts.dereverb:
        base = isolate.dereverb(base, rate)
    iso = isolate.isolate(base, rate, ANALYSIS_ISOLATION)
    env = vad.envelope(iso, rate)
    thr = vad.thresholds(env)
    sil = vad.silences(env, thr)
    refined, found, stats = edges.refine(words, sil, len(x) / rate)
    cuts: list[Cut] = []
    if opts.mode == "cut":
        planned = gaps.plan_cuts(refined, found, opts.targets)
        gain, _ = gaps.duck_gain(len(iso), rate, found, opts.duck_db)
        cuts = splice.snap(iso * gain, rate, planned, refined, opts.xfade)
    return Analysis(rate, base, iso, thr, sil, refined, found, stats, cuts)


def render(an: Analysis, opts: Options, isolation: float | None = None, cut: bool = True) -> Rendered:
    strength = opts.isolation if isolation is None else isolation
    y = an.iso if strength == ANALYSIS_ISOLATION else isolate.isolate(an.base, an.rate, strength)
    gain, ducked = gaps.duck_gain(len(y), an.rate, an.gaps, opts.duck_db)
    y = y * gain
    if cut and an.cuts:
        y, cmap = splice.apply(y, an.rate, an.cuts, opts.xfade)
    else:
        cmap = CutMap(an.rate, len(y), [])
    y, lev = loudness.level(y, an.rate, opts.lufs, opts.tp)
    return Rendered(y, cmap, lev, ducked)
