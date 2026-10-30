"""A cut MP4 of footage, for a quick look (--render). Grading stays in Resolve.

Picture and sound are trimmed at the same frame boundaries: the video by
frame number, the clean WAV by the matching sample. H.264, with the source's
colour tags passed through unchanged.
"""
from __future__ import annotations

import subprocess
from fractions import Fraction
from pathlib import Path

from .audio_io import Media
from .footage import Edit

FFMPEG_TAGS = {"color_primaries": "-color_primaries", "color_transfer": "-color_trc",
               "color_space": "-colorspace", "color_range": "-color_range"}


def cut_mp4(video: Media, wav: Path, edits: list[Edit], dst: Path) -> None:
    spf = Fraction(video.rate) / video.fps
    a0 = round(video.audio_offset * video.rate)
    parts, labels = [], []
    for k, e in enumerate(edits):
        s0, s1 = round(e.first * spf) - a0, round(e.end * spf) - a0
        parts.append(f"[0:v]trim=start_frame={e.first}:end_frame={e.end},setpts=PTS-STARTPTS[v{k}]")
        parts.append(f"[1:a]atrim=start_sample={max(s0, 0)}:end_sample={max(s1, 0)},asetpts=PTS-STARTPTS[a{k}]")
        labels.append(f"[v{k}][a{k}]")
    graph = ";".join(parts) + f";{''.join(labels)}concat=n={len(edits)}:v=1:a=1[v][a]"
    tags = [x for k, flag in FFMPEG_TAGS.items() if k in (video.colour or {}) for x in (flag, video.colour[k])]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video.path), "-i", str(wav),
                    "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", *tags,
                    "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(dst)], check=True)
