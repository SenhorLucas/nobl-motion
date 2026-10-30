import numpy as np
import pytest

from voiceclean import edges, gaps, loudness, splice, transcript, vad
from voiceclean.cutmap import Cut, CutMap

from .synth import RATE, bursts, words

SPANS = [(0.20, 0.60), (0.60, 1.00), (1.80, 2.20), (2.50, 2.90), (3.80, 4.30)]
TEXTS = ["one", "two.", "three", "four,", "five."]
DUR = 4.8


def analyse(x, w):
    env = vad.envelope(x, RATE)
    sil = vad.silences(env, vad.thresholds(env))
    return edges.refine(w, sil, len(x) / RATE)


def test_cutmap_maps_and_round_trips():
    cm = CutMap(1000, 10_000, [Cut(5000, 6000), Cut(2000, 2500)])
    assert cm.output_samples == 8500
    assert cm.map_sample(1000) == 1000
    assert cm.map_sample(2200) == 2000          # inside a cut -> the join
    assert cm.map_sample(3000) == 2500
    assert cm.map_sample(9000) == 7500
    assert sum(b - a for a, b in cm.kept()) == cm.output_samples
    again = CutMap.from_json(cm.to_json("x", ""))
    assert [(c.src_in, c.src_out) for c in again.cuts] == [(2000, 2500), (5000, 6000)]
    with pytest.raises(ValueError):
        CutMap(1000, 10_000, [Cut(100, 300), Cut(200, 400)])


def test_kind_of():
    assert gaps.kind_of("analog.") == "sentence"
    assert gaps.kind_of('done?"') == "sentence"
    assert gaps.kind_of("rare,") == "comma"
    assert gaps.kind_of("negative") == "word"


def test_edges_find_the_real_gaps_despite_early_stretched_timings():
    x = bursts(SPANS, DUR)
    # Whisper-like: 0.15 s early, and each word stretched to the next one's start
    w = words(SPANS, TEXTS, shift=-0.15)
    for a, b in zip(w, w[1:]):
        a["end"] = b["start"]
    out, found, stats = analyse(x, w)
    assert stats.offset == pytest.approx(0.15, abs=0.03)
    for (a, b), wd in zip(SPANS, out):
        assert wd["start"] == pytest.approx(a, abs=0.03)
        assert wd["end"] == pytest.approx(b, abs=0.03)
    inner = [g for g in found if 0 <= g.after < len(out) - 1]
    assert [g.after for g in inner] == [1, 2, 3]        # no gap between the touching words 0 and 1
    for g in found:                                     # gaps never overlap a burst
        assert all(g.end <= a or g.start >= b for a, b in SPANS)


def test_cuts_keep_words_and_join_without_clicks():
    x = bursts(SPANS, DUR)
    out, found, _ = analyse(x, words(SPANS, TEXTS))
    planned = gaps.plan_cuts(out, found, gaps.PRESETS["tutorial"])
    assert {p.kind for p in planned} == {"sentence", "word", "comma"}
    cuts = splice.snap(x, RATE, planned, out)
    y, cm = splice.apply(x, RATE, cuts)
    assert len(y) == cm.output_samples == len(x) - sum(c.length for c in cuts)
    for c in cm.cuts:                                   # no cut touches a word
        assert all(c.src_out / RATE <= a or c.src_in / RATE >= b for a, b in SPANS)
    for k, (a, b) in enumerate(SPANS):                  # every word survives, sample for sample
        i = int(round(cm.map_time(a + 0.01) * RATE))
        src = x[int(round((a + 0.01) * RATE)):int(round((b - 0.01) * RATE))]
        assert np.array_equal(y[i:i + len(src)], src)
    # each gap that was cut is left at its target (sentence 0.40, word 0.18, comma 0.25)
    for p in planned:
        kept = p.gap.length - (p.end - p.start)
        assert kept == pytest.approx(getattr(gaps.PRESETS["tutorial"], p.kind), abs=0.025)
    assert np.abs(np.diff(y)).max() <= np.abs(np.diff(x)).max() + 1e-6


def test_duck_gain_spares_words():
    x = bursts(SPANS, DUR)
    out, found, _ = analyse(x, words(SPANS, TEXTS))
    g, n = gaps.duck_gain(len(x), RATE, found, 24)
    assert n == len(found)
    for a, b in SPANS:
        assert np.all(g[int(a * RATE):int(b * RATE)] == 1)
    assert g.min() == pytest.approx(10 ** (-24 / 20), rel=1e-4)


def test_retime_keeps_indexes_and_fields():
    data = {"about": "x", "duration": 2.0,
            "words": [{"i": 0, "w": "a", "start": 0.1, "end": 0.5, "heard": "ah"},
                      {"i": 1, "w": "b.", "start": 1.5, "end": 1.9}]}
    cm = CutMap(1000, 2000, [Cut(800, 1200)])
    out = transcript.retime(data, data["words"], cm, "clean.wav", "re-timed")
    assert [w["i"] for w in out["words"]] == [0, 1]
    assert out["words"][0]["heard"] == "ah"
    assert out["words"][1]["start"] == pytest.approx(1.1)
    assert out["duration"] == pytest.approx(1.6)
    assert out["audio"] == "clean.wav" and out["about"].endswith("re-timed")


def test_level_hits_target_under_ceiling():
    x = bursts(SPANS, DUR, level=0.02)
    x[int(1.0 * RATE)] += 0.3                           # one spike: high peak-to-loudness ratio
    y, lev = loudness.level(x, RATE, -16, -1.5)
    assert lev.after.integrated == pytest.approx(-16, abs=0.2)
    assert lev.after.true_peak <= -1.5
    assert lev.limited_db > 0
    assert len(y) == len(x)
