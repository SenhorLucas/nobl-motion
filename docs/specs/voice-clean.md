# Spec: voice-clean

Status: implemented 30 Oct 2026. Usage and the departures from this spec are in
`docs/voice-clean.md`. Still open: choosing the isolation strength by ear, and
importing a real clip's FCPXML into Resolve.

## Purpose

One command that takes a recording of Lucas speaking and makes it ready to
use. It works on a narration WAV for nobl-motion and on talking-head footage
for YouTube and reels. It:

1. removes breaths and shortens long pauses (cuts, so the animation is shorter
   and tighter),
2. removes some of the room with partial voice isolation (not full strength,
   which muffles the voice),
3. levels to a loudness target (replaces Lucas's DaVinci automation +
   compressor workflow).

It runs offline: no AI service and no tokens. Claude only reads the one-line
summary it prints.

It replaces `scripts/vo_clean.py`, a first draft that only lowers gaps and
levels the result.

## Inputs

- A WAV, or a video file (MOV/MP4) whose audio is used.
- Word timings: an existing `transcript.json` (format of
  `scenes/*/data/transcript.json`), or the tool transcribes the input itself.
  Before adding a new engine, check `.claude/skills/media-use` (it has
  `transcribe.mjs`) and reuse it if it gives word-level timestamps; otherwise
  use faster-whisper locally.
- Scene shortcut: `voice-clean scenes/<video>/<scene>` reads `audio/vo.wav` and
  `data/transcript.json`.

## Pipeline (in this order)

1. **High-pass** at 80 Hz.
2. **Partial voice isolation.** Start with DeepFilterNet 3 (open source,
   pip `deepfilternet`), whose attenuation limit (`--atten-lim`, in dB) caps
   how much it removes. That cap is what "not full strength" means here.
   Default about 12 dB, adjustable. Alternative: ffmpeg's `arnndn`
   (RNNoise) with `mix` below 1. If the problem is the room's echo rather
   than its noise, dereverberation (WPE, `nara_wpe`) is the right tool;
   offer it as an option, off by default. Confirm the licences before
   adopting any of these.
3. **Refine word edges.** Whisper's word boundaries can be off by tens of
   milliseconds (in the tutorial VO, "Then" starts about 0.35 s early). Snap
   each word's start and end to the speech onset and offset in the audio's
   energy envelope, within ±80 ms. Words are never cut into.
4. **Pauses and breaths** (mode `cut`, the default):
   - A gap is the time between two words. Gaps longer than their target are
     shortened to the target:
     - after a sentence end (`.`, `?`, `!`): 0.40 s
     - after a comma: 0.25 s
     - otherwise: 0.18 s
     All three are adjustable.
   - Cut from the middle of the gap, so word tails and attacks are kept. Snap
     each cut point to the quietest sample within ±10 ms and join with a 10 ms
     equal-power crossfade, so there are no clicks.
   - What stays of each gap is lowered by 24 dB (adjustable), which removes a
     breath that survives the shortening.
   - Mode `duck`: no cuts, only the lowering. This is the current
     `vo_clean.py` behaviour, for when timing must not change.
5. **Loudness**: ffmpeg `loudnorm`, two-pass, linear: -16 LUFS integrated,
   -1.5 dBTP true peak (adjustable). Linear mode keeps the voice's dynamics;
   it is not a compressor.

## Outputs

The original is never overwritten. Next to the input, or in `--out`:

- **Narration (WAV in, cuts applied):**
  - the cleaned WAV, 24-bit, at the source sample rate
  - a `transcript.json` with every word re-timed through the cuts. It uses the
    cut map, so no second transcription is needed. Word indices stay the
    same, so `cues.json` stays valid.
  - `cuts.json`: every cut (source in/out, time removed), for review.
  - Scene shortcut: write `audio/vo-clean.wav` and
    `data/transcript.json`, and keep the original transcript as
    `data/transcript-raw.json`. The scene then plays `vo-clean.wav`.
- **Footage (video in):** cutting the audio alone would put it out of sync,
  so the video is cut with it, as jump cuts:
  - a full-length cleaned WAV, the same length as the source (isolated and
    levelled, not cut), to lay under the video in DaVinci
  - an **FCPXML** timeline that applies the cuts to both the source video and
    that WAV, for import into DaVinci Resolve. Lucas reviews and adjusts the
    cuts there, and the grade stays in Resolve.
  - optional `--render`: a cut MP4 from ffmpeg, for a quick look.
- A one-line summary: cuts made, seconds removed, loudness before and after.
- `--preview`: renders the cleaned file at three isolation strengths (off,
  default, strong), so Lucas can choose by ear.

## Where it lives

`nobl-motion/scripts/voice_clean.py` for now, with the dependencies in the
repo's Python environment. It is DSP logic, so if it ends up used for footage
outside nobl-motion, it moves to a tool repo (`lucas-os` rule: scripts
orchestrate, tool repos hold the logic).

## Acceptance

On `scenes/nobl-film-tutorial/analog-process/audio/vo.wav` (46.7 s, recorded at
about -41 LUFS):
- Loudness is -16 ± 0.5 LUFS and the true peak is at or below -1.5 dBTP
  (measured with ffmpeg `ebur128`).
- No cut overlaps a word after edge refinement. Test: no cut region contains
  energy above the speech threshold.
- The re-timed transcript matches the audio: at each word's new start, the
  energy rises within 50 ms.
- No clicks: there is no sample jump at the crossfades above what the signal
  itself has.
- Time removed is reported; expect a few seconds.
- Lucas listens to `--preview` and chooses the isolation strength.

For footage: on a 1–2 minute clip of Lucas, the FCPXML imports into DaVinci
Resolve with video and audio in sync at every cut.

## Open decisions (Lucas)

1. Default isolation strength: chosen by ear from `--preview`. Still open; the
   default is 12 dB until then.
2. Pause targets. Decided 30 Oct: two presets, `tutorial` 0.40 / 0.25 /
   0.18 s (the default) and `reels` 0.28 / 0.16 / 0.10 s. Each value can be
   overridden by flag.
3. Footage. Decided 30 Oct: an FCPXML into Resolve, plus `--render` for a
   quick look.
