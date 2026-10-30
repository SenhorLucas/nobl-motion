"""Cuts for footage: on frame boundaries, so picture and sound stay together.

The audio is not spliced. The full-length clean WAV goes under the video, and
the cuts become edits in a timeline (fcpxml.py) or a quick render (render.py).
Each cut's ends move inwards to the nearest frame boundary, so a cut still
lies inside its pause; a cut shorter than `min_frames` is dropped.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from .cutmap import Cut, CutMap


@dataclass(frozen=True)
class Edit:
    """Kept source range, in frames [first, end) and in seconds."""
    first: int
    end: int
    fps: Fraction

    @property
    def frames(self) -> int:
        return self.end - self.first

    def seconds(self) -> tuple[float, float]:
        return float(self.first / self.fps), float(self.end / self.fps)


def frame_cuts(cuts: list[Cut], rate: int, fps: Fraction, total_samples: int,
               min_frames: int = 2) -> tuple[list[Edit], CutMap]:
    spf = Fraction(rate) / fps      # samples per frame, maybe fractional (29.97)
    total_frames = int(total_samples / spf)
    framed, edits, pos = [], [], 0
    for c in cuts:
        f_in, f_out = math.ceil(c.src_in / spf), math.floor(c.src_out / spf)
        if f_out - f_in < min_frames or f_in <= pos:
            continue
        edits.append(Edit(pos, f_in, fps))
        framed.append(Cut(round(f_in * spf), round(f_out * spf), c.after_word, c.kind, c.gap))
        pos = f_out
    if total_frames > pos:
        edits.append(Edit(pos, total_frames, fps))
    return edits, CutMap(rate, round(total_frames * spf), framed)
