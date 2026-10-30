import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from voiceclean import fcpxml, footage
from voiceclean.audio_io import Media
from voiceclean.cutmap import Cut

FPS = Fraction(24000, 1001)
RATE = 48000


def test_timecode_seconds():
    assert fcpxml.timecode_seconds("01:00:00:00", FPS) == Fraction(18018, 5)       # 86400 frames
    assert fcpxml.timecode_seconds("00:00:01:00", Fraction(25)) == 1
    # 29.97 drop-frame: an hour of timecode is 107892 frames
    assert fcpxml.timecode_seconds("01:00:00;00", Fraction(30000, 1001)) == Fraction(107892 * 1001, 30000)
    assert fcpxml.timecode_seconds(None, FPS) == 0


def test_frame_cuts_stay_inside_their_pauses_and_drop_slivers():
    spf = Fraction(RATE) / FPS                   # 2002 samples a frame
    cuts = [Cut(int(10.3 * spf), int(14.6 * spf)), Cut(int(20.2 * spf), int(21.9 * spf))]
    edits, cmap = footage.frame_cuts(cuts, RATE, FPS, int(100 * spf))
    assert [(e.first, e.end) for e in edits] == [(0, 11), (14, 100)]     # the 1.7-frame cut is dropped
    c = cmap.cuts[0]
    assert cuts[0].src_in <= c.src_in and c.src_out <= cuts[0].src_out
    assert sum(e.frames for e in edits) * spf == cmap.output_samples


def test_fcpxml_lines_up_picture_and_sound(tmp_path: Path):
    video = Media(tmp_path / "clip.mov", RATE, 10.0, True, FPS, 1920, 1080, "01:00:00:00")
    edits = [footage.Edit(0, 50, FPS), footage.Edit(60, 200, FPS)]
    out = tmp_path / "t.fcpxml"
    fcpxml.write(out, video, tmp_path / "clip-clean.wav", RATE * 10, edits, "t")
    spine = ET.parse(out).getroot().find(".//spine")
    clips = spine.findall("asset-clip")
    assert len(clips) == 2
    t = lambda s: Fraction(s[:-1])
    tc0 = Fraction(18018, 5)
    for clip, e in zip(clips, edits):
        sound = clip.find("asset-clip")
        assert clip.get("srcEnable") == "video" and sound.get("lane") == "-1"
        assert t(clip.get("start")) == tc0 + Fraction(e.first) / FPS
        assert t(sound.get("offset")) == t(clip.get("start"))         # anchored at the clip's first frame
        assert t(sound.get("start")) == Fraction(e.first) / FPS       # the same moment in the WAV
        assert t(sound.get("duration")) == t(clip.get("duration"))
    assert t(clips[1].get("offset")) == Fraction(50) / FPS
