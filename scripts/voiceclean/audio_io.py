"""Decode media to mono float32 and write WAVs. Decoding is done by ffmpeg."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf


@dataclass(frozen=True)
class Media:
    path: Path
    rate: int                       # sample rate of the first audio stream
    duration: float                 # seconds, of the audio stream
    has_video: bool
    fps: Fraction | None = None     # video frame rate, e.g. 24000/1001
    width: int | None = None
    height: int | None = None
    timecode: str | None = None     # start timecode of the video, if tagged
    audio_offset: float = 0.0       # audio start - video start, seconds
    colour: dict | None = None      # the video's colour tags, for renders


def probe(path: Path) -> Media:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    info = json.loads(out)
    streams = info["streams"]
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    if audio is None:
        raise ValueError(f"{path} has no audio stream")
    video = next((s for s in streams if s["codec_type"] == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    duration = float(audio.get("duration") or info["format"]["duration"])
    if video is None:
        return Media(path, int(audio["sample_rate"]), duration, False)
    tc = (video.get("tags", {}).get("timecode") or info["format"].get("tags", {}).get("timecode")
          or next((s.get("tags", {}).get("timecode") for s in streams if s.get("tags", {}).get("timecode")), None))
    offset = float(audio.get("start_time", 0) or 0) - float(video.get("start_time", 0) or 0)
    colour = {k: video[k] for k in ("color_primaries", "color_transfer", "color_space", "color_range") if k in video}
    return Media(path, int(audio["sample_rate"]), duration, True, Fraction(video["r_frame_rate"]),
                 int(video["width"]), int(video["height"]), tc, offset, colour)


def decode(path: Path, rate: int) -> np.ndarray:
    """The first audio stream, downmixed to mono float32 at `rate`."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", "1", "-ar", str(rate),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def write_wav(path: Path, audio: np.ndarray, rate: int, subtype: str = "FLOAT") -> None:
    """FLOAT for intermediate files; PCM_24 for delivery (clipped to ±1)."""
    if subtype != "FLOAT":
        audio = np.clip(audio, -1.0, 1.0)
    sf.write(str(path), audio.astype(np.float32), rate, subtype=subtype)


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    audio, rate = sf.read(str(path), dtype="float32", always_2d=True)
    return audio.mean(axis=1), rate
