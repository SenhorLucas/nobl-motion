# voice-clean

Cleans a recording of Lucas speaking so it is ready to use:
- cuts long pauses and breaths,
- applies partial voice isolation,
- levels to −16 LUFS.

It runs offline, with no AI service and no tokens. The spec, with the
reasoning behind it, is `docs/specs/voice-clean.md`. The code is
`scripts/voice_clean.py` (the command line) and `scripts/voiceclean/` (one
module per step).

## Setup (once)

```bash
uv sync          # Python 3.11 env in .venv: numpy, scipy, DeepFilterNet, torch, faster-whisper
```

The first run downloads DeepFilterNet 3's weights to
`~/Library/Caches/DeepFilterNet`. Every run after that is offline. If there is
no transcript, faster-whisper `small` downloads once to the Hugging Face cache.

## Use

```bash
# a nobl-motion scene: audio/vo.wav + data/transcript.json
uv run scripts/voice_clean.py scenes/<video>/<scene> [--preview]

# any WAV (transcribes it if <name>.transcript.json is missing)
uv run scripts/voice_clean.py take.wav [--transcript t.json] [--out DIR]

# talking-head footage
uv run scripts/voice_clean.py clip.mov [--preset reels] [--render]
```

It prints one line, for example:

`12 cuts, 1.46 s removed (46.72 -> 45.26 s); 23 pauses lowered 24 dB; edges: Whisper +0.18 s, 48 moved (max 0.33 s); -41.9 -> -16.0 LUFS, TP -1.9 dBTP, peaks limited up to 7.3 dB; wrote …`

Options:

| Option | Default | |
| --- | --- | --- |
| `--preset tutorial` / `reels` | `tutorial` | pause targets after a sentence / comma / other word: 0.40 / 0.25 / 0.18 s, or 0.28 / 0.16 / 0.10 s |
| `--sentence`, `--comma`, `--word` | from preset | override one target, in seconds |
| `--mode cut` / `duck` | `cut` | `duck` only lowers the pauses, so the timing doesn't change |
| `--duck` | 24 | dB to lower what is left of each pause |
| `--isolation` | 12 | at most this many dB of non-voice removed (DeepFilterNet 3); 0 = off |
| `--preview` | | also writes isolation off / 12 / 24 dB versions with the same cuts, to choose by ear |
| `--dereverb` | off | WPE, for a room's echo. Run it as `uv run --extra dereverb scripts/voice_clean.py …` |
| `--lufs`, `--tp` | −16, −1.5 | loudness target and true-peak ceiling |
| `--render` | | footage: also writes a cut MP4 |

## What it writes

The input is never overwritten.

**Scene:**
- `audio/vo-clean.wav`
- `data/transcript.json`, re-timed. The original is copied once to
  `data/transcript-raw.json`, and that copy is always the input to later
  runs.
- `data/cuts.json`
- in `data/cues.json`, the copied seconds and `end`, refreshed.

After the first run, point the composition at `vo-clean.wav` and set
`data-duration` to the new `cues.end`; the scene checks that they match.

**WAV:**
- `<name>-clean.wav`
- `<name>-clean.transcript.json`
- `<name>-clean.cuts.json`

**Footage:**
- `<name>-clean.wav`, full length and not cut, to lay under the video
- `<name>-cuts.fcpxml`, which applies the cuts to the source video and that
  WAV, on frame boundaries
- `<name>-clean.cuts.json`
- `<name>-cut.mp4`, with `--render`

To bring the timeline into Resolve: File › Import › Timeline. Lucas reviews
the cuts there, and the grade stays in Resolve. The audio edits are hard
cuts inside lowered pauses; Resolve can add crossfades to all of them at
once. Cuts shorter than 2 frames are dropped, because they would show as
small jumps in the picture.

## How it works (and where it departs from the spec)

1. An 80 Hz high-pass, then DeepFilterNet 3 with an attenuation limit.
   Silences are always found on a copy isolated at 12 dB, so every preview
   gets the same cuts.
2. **Edges.** Whisper's timings run early: by +0.18 s on the tutorial VO, and
   "Then" by 0.62 s. Whisper also stretches words across pauses, so most
   pauses don't appear in the transcript at all. So the tool:
   - estimates Whisper's offset from the clear pauses and shifts every word
     by it;
   - gives each silence (found from an energy envelope with hysteresis) to
     the word boundary within ±80 ms of it;
   - snaps both words' edges to that silence, keeping 15 ms of it next to
     the speech.

   Only gaps the audio confirms are cut or lowered, so speech is never cut
   into. A silence that is more than 80 ms from every boundary is listed as
   `unassigned` in `cuts.json` and left alone.
3. **Cuts.** Each pause is cut from the middle down to its target. Each cut
   point snaps to the quietest sample within ±10 ms, and the two sides are
   joined with a 10 ms equal-power crossfade centred on the cut, so the time
   mapping is exact to the sample. What is left of the pause is lowered by
   24 dB.
4. **Loudness.** One linear gain to −16 LUFS. **Departure from the spec:**
   ffmpeg's linear `loudnorm` can't be used. −16 LUFS under −1.5 dBTP allows
   at most 14.5 dB between peak and loudness, and the tutorial VO has about
   20 dB, so `loudnorm` quietly switches to dynamic mode (a compressor). Here,
   only the peaks that would cross the ceiling go through a lookahead limiter
   at 4× oversampling, with its latency compensated. The summary says how far
   it reduced the highest peak (7.3 dB on the tutorial VO), so listen to
   plosives.
5. **Transcription,** when needed, uses faster-whisper. Lucas chose it on
   30 Oct over the media-use `transcribe.mjs` named in the spec, because it
   is already installed and it made the existing transcripts.

Tests: `uv run pytest`. These are unit tests on synthetic speech plus the
spec's acceptance checks on the tutorial VO:
- loudness,
- no cut touches speech,
- re-timed starts sit on their onsets,
- no clicks.

## Licences

All of these are fine for commercial use:

| Package | Licence |
| --- | --- |
| DeepFilterNet (and its weights) | MIT / Apache-2.0 |
| nara_wpe | MIT |
| faster-whisper, CTranslate2 | MIT |
| soundfile | BSD-3 |
| torch | BSD-3 |
| ffmpeg | LGPL/GPL, used as a separate program |
