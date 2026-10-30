"""Where the cuts are, and how a source time maps to an output time.

A cut removes source samples [src_in, src_out). The crossfade that joins the
two sides is centred on the cut points, so it shortens nothing extra: output
length = source length - sum(src_out - src_in), to the sample.
"""
from __future__ import annotations

import bisect
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cut:
    src_in: int                 # first removed sample
    src_out: int                # first kept sample after the cut
    after_word: int | None = None
    kind: str | None = None     # sentence | comma | word
    gap: float | None = None    # length of the gap it was cut from, seconds

    @property
    def length(self) -> int:
        return self.src_out - self.src_in


@dataclass
class CutMap:
    rate: int
    source_samples: int
    cuts: list[Cut] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cuts = sorted(self.cuts, key=lambda c: c.src_in)
        for a, b in zip(self.cuts, self.cuts[1:]):
            if b.src_in < a.src_out:
                raise ValueError(f"cuts overlap: {a} and {b}")
        self._ins = [c.src_in for c in self.cuts]
        self._removed = [0]
        for c in self.cuts:
            self._removed.append(self._removed[-1] + c.length)

    @property
    def removed_samples(self) -> int:
        return self._removed[-1]

    @property
    def output_samples(self) -> int:
        return self.source_samples - self.removed_samples

    def map_sample(self, s: float) -> float:
        """Source sample position -> output position. Inside a cut -> the join."""
        k = bisect.bisect_right(self._ins, s) - 1
        if k < 0:
            return s
        c = self.cuts[k]
        return c.src_in - self._removed[k] if s < c.src_out else s - self._removed[k + 1]

    def map_time(self, t: float) -> float:
        return self.map_sample(t * self.rate) / self.rate

    def kept(self) -> list[tuple[int, int]]:
        """Kept source ranges [start, end) in samples."""
        out, pos = [], 0
        for c in self.cuts:
            out.append((pos, c.src_in))
            pos = c.src_out
        out.append((pos, self.source_samples))
        return [(a, b) for a, b in out if b > a]

    def to_json(self, source: str, about: str) -> dict:
        r = self.rate
        return {
            "about": about,
            "source": source,
            "rate": r,
            "source_duration": round(self.source_samples / r, 6),
            "output_duration": round(self.output_samples / r, 6),
            "removed": round(self.removed_samples / r, 6),
            "cuts": [{"in": round(c.src_in / r, 6), "out": round(c.src_out / r, 6),
                      "removed": round(c.length / r, 6), "after_word": c.after_word, "kind": c.kind,
                      "gap": None if c.gap is None else round(c.gap, 3)} for c in self.cuts],
        }

    @classmethod
    def from_json(cls, data: dict) -> CutMap:
        r = data["rate"]
        cuts = [Cut(round(c["in"] * r), round(c["out"] * r), c.get("after_word"), c.get("kind"), c.get("gap"))
                for c in data["cuts"]]
        return cls(r, round(data["source_duration"] * r), cuts)
