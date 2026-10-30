"""voice-clean: make a voice recording ready to use (docs/specs/voice-clean.md).

One module per concern; scripts/voice_clean.py is the command line.

    audio_io    decode any input to mono float32, write WAVs, probe media
    isolate     high-pass, partial voice isolation (DeepFilterNet 3), WPE
    vad         energy envelope and the silences in it
    edges       snap word edges to the silences
    gaps        classify the gaps between words, plan cuts, duck gain
    splice      apply cuts with quiet-point snapping and crossfades
    cutmap      source -> output time mapping (cuts.json)
    loudness    measure and level to a loudness target
    transcript  load, save, transcribe and re-time word timings
    pipeline    the whole chain
"""
