#!/usr/bin/env python3
"""Make a voice recording ready to use: shorter pauses, less room, levelled.

    uv run scripts/voice_clean.py scenes/<video>/<scene> [--preview]
    uv run scripts/voice_clean.py take.wav [--transcript take.transcript.json] [--out DIR]
    uv run scripts/voice_clean.py clip.mov [--preset reels] [--render]

1. 80 Hz high-pass, then partial voice isolation (DeepFilterNet 3, removing
   at most --isolation dB; --dereverb adds WPE for an echoey room).
2. Word edges are snapped to the silences in the audio (Whisper's timings are
   early and stretch across pauses).
3. Each pause longer than its target is cut from the middle down to the
   target (sentence / comma / other word: --preset tutorial 0.40/0.25/0.18 s,
   reels 0.28/0.16/0.10 s), with quiet-point snapping and 10 ms equal-power
   crossfades. What stays of each pause is lowered by --duck dB. --mode duck
   lowers without cutting, for when timing must not change.
4. Linear gain to --lufs LUFS, with only the peaks above --tp dBTP limited.

Never overwrites the input.

Narration (WAV in): the clean WAV (24-bit, source rate), the transcript
re-timed through the cuts (word indexes unchanged) and cuts.json. Scene
shortcut: reads audio/vo.wav and data/transcript.json, writes
audio/vo-clean.wav, data/transcript.json (the original is kept as
data/transcript-raw.json and is always the input) and data/cuts.json, and
refreshes the seconds copied into data/cues.json.

Footage (video in): a full-length clean WAV (not cut) to lay under the video,
<name>-cuts.fcpxml (the cuts on frame boundaries, applied to the video and
that WAV, for DaVinci Resolve: File > Import > Timeline) and cuts.json;
--render also writes <name>-cut.mp4 for a quick look.

Without a transcript, faster-whisper makes one first (<name>.transcript.json).
Offline: no AI service and no tokens.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from voiceclean import audio_io, fcpxml, footage, gaps, pipeline, render, transcript

ROOT = Path(__file__).resolve().parent.parent
CUTS_ABOUT = ("Pauses cut by voice_clean.py, in source seconds. 'after_word' is the index of the word before the "
              "cut. 'unassigned' are silences inside words, left alone; check them if a pause sounds too long.")


def label(p: Path) -> str:
    p = p.resolve()
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


def plan_paths(a: argparse.Namespace) -> dict:
    """Where to read and write, for a scene folder or a plain file."""
    src = a.input
    if src.is_dir():
        audio, data = src / "audio", src / "data"
        raw = data / "transcript-raw.json"
        return {"src": audio / "vo.wav",
                "transcript_in": raw if raw.exists() else data / "transcript.json",
                "keep_raw": raw, "wav": audio / "vo-clean.wav", "transcript_out": data / "transcript.json",
                "cuts": data / "cuts.json", "cues": data / "cues.json", "preview": audio / "vo-clean-iso-{}.wav"}
    out = a.out or src.parent
    stem = src.stem
    return {"src": src,
            "transcript_in": a.transcript or out / f"{stem}.transcript.json", "keep_raw": None,
            "wav": out / f"{stem}-clean.wav", "transcript_out": out / f"{stem}-clean.transcript.json",
            "cuts": out / f"{stem}-clean.cuts.json", "cues": None, "preview": out / f"{stem}-clean-iso-{{}}.wav",
            "fcpxml": out / f"{stem}-cuts.fcpxml", "mp4": out / f"{stem}-cut.mp4"}


def refresh_cues(path: Path, words: list[dict], duration: float) -> None:
    cues = json.loads(path.read_text())
    by_i = {w["i"]: w for w in words}
    for b in cues.get("beats", []):
        if "word" in b and "start" in b:
            b["start"] = by_i[b["word"]]["start"]
        if "stress" in b and "stress_at" in b:
            b["stress_at"] = by_i[b["stress"]]["start"]
    if "end" in cues:
        cues["end"] = duration
    path.write_text(json.dumps(cues, indent=1, ensure_ascii=False) + "\n")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", type=Path, help="scene folder, WAV, or video (MOV/MP4)")
    p.add_argument("--transcript", type=Path, help="word timings (transcript.json format)")
    p.add_argument("--out", type=Path, help="output folder (default: next to the input)")
    p.add_argument("--preset", choices=sorted(gaps.PRESETS), default="tutorial", help="pause targets")
    p.add_argument("--sentence", type=float, help="pause after . ? ! (seconds; overrides the preset)")
    p.add_argument("--comma", type=float, help="pause after , ; : (seconds)")
    p.add_argument("--word", type=float, help="pause after any other word (seconds)")
    p.add_argument("--mode", choices=["cut", "duck"], default="cut", help="cut pauses, or only lower them")
    p.add_argument("--duck", type=float, default=24, help="dB to lower what stays of each pause (default 24)")
    p.add_argument("--isolation", type=float, default=12, help="dB of non-voice to remove at most; 0 = off")
    p.add_argument("--dereverb", action="store_true", help="WPE dereverberation (run with: uv run --extra dereverb)")
    p.add_argument("--lufs", type=float, default=-16, help="integrated loudness target (default -16)")
    p.add_argument("--tp", type=float, default=-1.5, help="true-peak ceiling, dBTP (default -1.5)")
    p.add_argument("--preview", action="store_true", help="also write isolation off / 12 / 24 dB versions")
    p.add_argument("--render", action="store_true", help="footage: also write a cut MP4 for a quick look")
    p.add_argument("--whisper-model", default="small", help="faster-whisper model when transcribing")
    return p.parse_args()


def loudness_part(lev) -> str:
    return (f"{lev.before.integrated:.1f} -> {lev.after.integrated:.1f} LUFS, TP {lev.after.true_peak:.1f} dBTP"
            + (f", peaks limited up to {lev.limited_db:.1f} dB" if lev.limited_db > 0 else ""))


def main() -> None:
    a = parse_args()
    if not a.input.exists():
        sys.exit(f"not found: {a.input}")
    paths = plan_paths(a)
    media = audio_io.probe(paths["src"])
    if media.has_video and a.input.is_dir():
        sys.exit("a scene's audio/vo.wav must be audio only")
    for k in ("wav", "transcript_out", "cuts", "fcpxml", "mp4"):
        if k in paths and paths[k].resolve() == paths["src"].resolve():
            sys.exit(f"refusing to overwrite the input: {paths[k]}")
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)

    t = paths["transcript_in"]
    if t.exists():
        data = transcript.load(t)
    else:
        print(f"no transcript at {t}: transcribing with faster-whisper {a.whisper_model}", file=sys.stderr)
        data = transcript.transcribe(paths["src"], label(paths["src"]), a.whisper_model)
        transcript.save(t, data)

    preset = gaps.PRESETS[a.preset]
    targets = gaps.Targets(a.sentence if a.sentence is not None else preset.sentence,
                           a.comma if a.comma is not None else preset.comma,
                           a.word if a.word is not None else preset.word)
    opts = pipeline.Options(targets=targets, mode=a.mode, duck_db=a.duck, isolation=a.isolation,
                            dereverb=a.dereverb, lufs=a.lufs, tp=a.tp)

    x = audio_io.decode(paths["src"], media.rate)
    an = pipeline.analyse(x, media.rate, data["words"], opts)
    cut_audio = not media.has_video       # footage: the WAV stays full length, the timeline cuts
    out = pipeline.render(an, opts, cut=cut_audio)
    audio_io.write_wav(paths["wav"], out.audio, media.rate, "PCM_24")

    r = media.rate
    if media.has_video:
        edits, cmap = footage.frame_cuts(an.cuts, r, media.fps, len(x))
        title = f"{media.path.stem} (voice-clean)"
        fcpxml.write(paths["fcpxml"], media, paths["wav"], len(out.audio), edits, title, media.audio_offset)
        written = [paths["wav"].name, paths["fcpxml"].name]
        if a.render:
            render.cut_mp4(media, paths["wav"], edits, paths["mp4"])
            written.append(paths["mp4"].name)
    else:
        cmap = out.cmap
        if paths["keep_raw"] is not None and not paths["keep_raw"].exists():
            shutil.copy2(paths["transcript_in"], paths["keep_raw"])
        raw_note = f" The raw timings are in {paths['keep_raw'].name}." if paths["keep_raw"] else ""
        retimed = transcript.retime(
            data, an.words, cmap, label(paths["wav"]),
            f"Edges snapped to the audio and re-timed through {paths['cuts'].name} by voice_clean.py.{raw_note}")
        transcript.save(paths["transcript_out"], retimed)
        if paths["cues"] is not None and paths["cues"].exists():
            refresh_cues(paths["cues"], retimed["words"], retimed["duration"])
        written = [label(paths["wav"])]

    cuts = cmap.to_json(label(paths["src"]), CUTS_ABOUT)
    if media.has_video:
        cuts["fps"] = str(media.fps)
        cuts["about"] += " Footage: cuts are on frame boundaries; the clean WAV is not cut."
    cuts["whisper_offset"] = round(an.stats.offset, 3)
    cuts["unassigned"] = [[round(s, 3), round(e, 3)] for s, e in an.stats.unassigned]
    transcript.save(paths["cuts"], cuts)

    if a.preview:
        for strength in (0, opts.isolation, 24):
            rr = out if strength == opts.isolation else pipeline.render(an, replace(opts, isolation=strength),
                                                                         cut=cut_audio)
            dst = Path(str(paths["preview"]).format("off" if strength == 0 else f"{strength:g}"))
            audio_io.write_wav(dst, rr.audio, r, "PCM_24")
            written.append(dst.name)

    parts = [f"{len(cmap.cuts)} cuts{' on frame boundaries' if media.has_video else ''}, "
             f"{cmap.removed_samples / r:.2f} s removed "
             f"({cmap.source_samples / r:.2f} -> {cmap.output_samples / r:.2f} s)",
             f"{out.ducked} pauses lowered {a.duck:g} dB",
             f"edges: Whisper {an.stats.offset:+.2f} s, {an.stats.moved} moved (max {an.stats.max_move:.2f} s)",
             loudness_part(out.levelled)]
    if an.stats.unassigned:
        parts.append(f"{len(an.stats.unassigned)} pauses inside words left alone")
    parts.append("wrote " + ", ".join(written))
    print("; ".join(parts))


if __name__ == "__main__":
    main()
