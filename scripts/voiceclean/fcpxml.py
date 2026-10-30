"""An FCPXML 1.9 timeline of the kept ranges, for import into DaVinci Resolve.

One spine clip per kept range of the source video, picture only, each with
the same range of the clean WAV connected under it (lane -1). Times are exact
rationals: frame multiples for the picture, sample multiples for the sound.
The source's start timecode is kept, so Resolve relinks to the camera file.
The audio edits are hard cuts inside lowered pauses; Resolve can add
crossfades to all of them at once.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from .audio_io import Media
from .footage import Edit

AUDIO_RATES = {32000: "32k", 44100: "44.1k", 48000: "48k", 88200: "88.2k", 96000: "96k"}


def _t(x: Fraction) -> str:
    x = Fraction(x)
    return f"{x.numerator}s" if x.denominator == 1 else f"{x.numerator}/{x.denominator}s"


def timecode_seconds(tc: str | None, fps: Fraction) -> Fraction:
    """HH:MM:SS:FF (or ;FF, drop-frame) -> seconds since midnight, exact."""
    if not tc:
        return Fraction(0)
    drop = ";" in tc
    h, m, s, f = (int(p) for p in tc.replace(";", ":").split(":"))
    nominal = round(fps)
    frames = ((h * 60 + m) * 60 + s) * nominal + f
    if drop:                                   # 29.97/59.94 DF: skip 2 (or 4) numbers each minute but every 10th
        skip = 2 * nominal // 30
        minutes = h * 60 + m
        frames -= skip * (minutes - minutes // 10)
    return Fraction(frames) / fps


def write(path: Path, video: Media, wav: Path, wav_samples: int, edits: list[Edit], title: str,
          audio_offset: float = 0.0) -> None:
    """`audio_offset`: where the WAV's first sample sits in the video's source time, seconds."""
    fps = video.fps
    fd = 1 / fps
    tc0 = timecode_seconds(video.timecode, fps)
    rate = video.rate
    a0 = Fraction(round(audio_offset * rate), rate)

    root = ET.Element("fcpxml", version="1.9")
    res = ET.SubElement(root, "resources")
    ET.SubElement(res, "format", id="r1", frameDuration=_t(fd), width=str(video.width), height=str(video.height))
    vdur = Fraction(round(video.duration * fps)) / fps
    v = ET.SubElement(res, "asset", id="r2", name=video.path.stem, start=_t(tc0), duration=_t(vdur),
                      hasVideo="1", hasAudio="1", format="r1", audioSources="1", audioRate=str(rate))
    ET.SubElement(v, "media-rep", kind="original-media", src=video.path.resolve().as_uri())
    a = ET.SubElement(res, "asset", id="r3", name=wav.stem, start="0s", duration=_t(Fraction(wav_samples, rate)),
                      hasAudio="1", audioSources="1", audioChannels="1", audioRate=str(rate))
    ET.SubElement(a, "media-rep", kind="original-media", src=wav.resolve().as_uri())

    total = sum(e.frames for e in edits)
    lib = ET.SubElement(root, "library")
    event = ET.SubElement(lib, "event", name="voice-clean")
    project = ET.SubElement(event, "project", name=title)
    seq = ET.SubElement(project, "sequence", format="r1", duration=_t(Fraction(total) / fps), tcStart="0s",
                        tcFormat="DF" if video.timecode and ";" in video.timecode else "NDF",
                        audioLayout="mono", audioRate=AUDIO_RATES.get(rate, "48k"))
    spine = ET.SubElement(seq, "spine")
    offset = 0
    for e in edits:
        start = tc0 + Fraction(e.first) / fps
        dur = Fraction(e.frames) / fps
        clip = ET.SubElement(spine, "asset-clip", ref="r2", name=video.path.stem, offset=_t(Fraction(offset) / fps),
                             start=_t(start), duration=_t(dur), format="r1", srcEnable="video")
        # connected clips are placed in the parent's source time
        wav_start = Fraction(e.first) / fps - a0
        ET.SubElement(clip, "asset-clip", ref="r3", name=wav.stem, lane="-1", offset=_t(start),
                      start=_t(max(wav_start, Fraction(0))), duration=_t(dur))
        offset += e.frames

    ET.indent(root)
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'
                    + ET.tostring(root, encoding="unicode") + "\n")
