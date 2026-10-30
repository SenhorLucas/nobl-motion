"""Word timings: the scenes/*/data/transcript.json format.

    {"about": ..., "audio": ..., "duration": ..., "words": [{"i", "w", "start", "end", "p", ...}]}

Words keep their index `i` and any extra fields ("heard", "note") through
every step, so cues.json (which names words by index) stays valid.
"""
from __future__ import annotations

import json
from pathlib import Path

from .cutmap import CutMap


def load(path: Path) -> dict:
    data = json.loads(Path(path).read_text())
    if isinstance(data, list):
        data = {"words": data}
    for k, w in enumerate(data["words"]):
        w.setdefault("i", k)
        w.setdefault("w", w.get("text", w.get("word", "")).strip())
    return data


def save(path: Path, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def retime(data: dict, words: list[dict], cmap: CutMap | None, audio: str, note: str) -> dict:
    """A copy of `data` with `words` (already edge-refined) mapped through the cuts."""
    out = {k: v for k, v in data.items() if k != "words"}
    out["about"] = (data.get("about", "") + " " + note).strip()
    out["audio"] = audio
    rate = cmap.rate if cmap else None
    out["duration"] = round(cmap.output_samples / rate, 3) if cmap else data.get("duration")
    m = cmap.map_time if cmap else (lambda t: t)
    out["words"] = [dict(w, start=round(m(w["start"]), 3), end=round(m(w["end"]), 3)) for w in words]
    return out


def transcribe(path: Path, audio_label: str, model: str = "small") -> dict:
    """Word timings with faster-whisper, run locally."""
    from faster_whisper import WhisperModel
    segments, info = WhisperModel(model, device="cpu", compute_type="int8").transcribe(
        str(path), word_timestamps=True, vad_filter=False)
    words = []
    for seg in segments:
        for w in seg.words:
            words.append({"i": len(words), "w": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2),
                          "p": round(w.probability, 3)})
    return {"about": f"Word timings from Whisper {model} (faster-whisper, word_timestamps), "
                     f"made by voice_clean.py. Check the words; Whisper mishears names.",
            "audio": audio_label, "duration": round(info.duration, 2), "words": words}
