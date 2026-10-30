"""Acceptance on the tutorial VO (docs/specs/voice-clean.md, Acceptance).

Skipped when the recording is not there. Runs the full chain once (about 10 s).
"""
from pathlib import Path

import numpy as np
import pytest

from voiceclean import audio_io, gaps, loudness, pipeline, splice, transcript, vad

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "scenes/nobl-film-tutorial/analog-process"
VO = SCENE / "audio/vo.wav"
RAW = next((p for p in (SCENE / "data/transcript-raw.json", SCENE / "data/transcript.json") if p.exists()), None)

pytestmark = pytest.mark.skipif(not VO.exists() or RAW is None, reason="tutorial VO not present")


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    opts = pipeline.Options()
    rate = audio_io.probe(VO).rate
    x = audio_io.decode(VO, rate)
    an = pipeline.analyse(x, rate, transcript.load(RAW)["words"], opts)
    out = pipeline.render(an, opts)
    path = tmp_path_factory.mktemp("vc") / "vo-clean.wav"
    audio_io.write_wav(path, out.audio, rate, "PCM_24")
    return an, out, path, opts


def test_loudness(run):
    _, _, path, _ = run
    m = loudness.measure_file(path)         # ffmpeg ebur128, on the delivered 24-bit file
    assert m.integrated == pytest.approx(-16, abs=0.5)
    assert m.true_peak <= -1.5


def test_time_is_removed(run):
    _, out, _, _ = run
    assert out.cmap.cuts and out.cmap.removed_samples > 0


def test_no_cut_touches_speech(run):
    an, out, _, opts = run
    env = vad.envelope(an.iso, an.rate)
    speech = vad.speech_mask(env, an.thresholds)
    half = opts.xfade / 2
    for c in out.cmap.cuts:
        a, b = c.src_in / an.rate - half, c.src_out / an.rate + half    # the crossfade too
        k0, k1 = int(a / env.hop), int(np.ceil(b / env.hop))
        frames = [k for k in range(max(k0 - 2, 0), k1 + 1) if env.start(k) < b and env.end(k) > a]
        assert not speech[frames].any(), f"cut {a:.3f}-{b:.3f} s overlaps speech"


def test_retimed_words_start_on_their_onsets(run):
    """After every pause, the re-timed start is where the energy rises (within 50 ms).

    Speech is judged with the analysis thresholds, moved by the gain applied
    to the output; thresholds measured on the output itself would be skewed
    by the lowered pauses."""
    an, out, _, _ = run
    words = transcript.retime({"words": an.words}, an.words, out.cmap, "", "")["words"]
    env = vad.envelope(out.audio, an.rate)
    high = an.thresholds.high + out.levelled.gain_db
    starts = [words[g.after + 1]["start"] for g in an.gaps if 0 <= g.after < len(words) - 1]
    assert len(starts) >= 10
    k = np.arange(len(env.db))
    for t in starts:
        after = env.db[(k * env.hop >= t) & (k * env.hop <= t + 0.05)]
        before = env.db[(k * env.hop >= t - 0.04) & (k * env.hop + env.frame <= t)]
        assert after.max() >= high, f"no speech within 50 ms of {t:.3f} s"
        assert before.max() < high, f"speech already before {t:.3f} s"


def test_joins_do_not_click(run):
    """No sample step at a crossfade is larger than the signal's own steps near it
    (50 ms around either cut point, inside the pause). A click is orders of magnitude above that."""
    an, out, _, opts = run
    gain, _ = gaps.duck_gain(len(an.iso), an.rate, an.gaps, opts.duck_db)
    src = an.iso * gain
    y, cmap = splice.apply(src, an.rate, an.cuts, opts.xfade)
    w = int(0.05 * an.rate)
    h = int(opts.xfade * an.rate)
    for c in cmap.cuts:
        j = int(cmap.map_sample(c.src_in))
        join = np.abs(np.diff(y[j - h:j + h])).max()
        own = max(np.abs(np.diff(src[c.src_in - w:c.src_in + w])).max(),
                  np.abs(np.diff(src[c.src_out - w:c.src_out + w])).max())
        assert join <= own, f"click at {j / an.rate:.3f} s: step {join:.2e} vs {own:.2e}"
