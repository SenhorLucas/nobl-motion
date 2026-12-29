# Lightroom sliders

Reels and slides showing what Lightroom's sliders really do, drawn from measurements of synthetic test
charts. **These are Python (cairo + Pillow + ffmpeg) renderers, not HyperFrames compositions**: they were
made before the series moved into nobl-motion. Each draws a 1080×1440 (3:4) frame from measured data.

- **Deck** (every finished still, with the numbers in the notes): https://claude.ai/artifact/82RDq22RSMKxgck6uuNdVE
- **Findings** (the facts): lucas-os `context/research/` (`README.md` is the index).
- **Charts and measurement**: lucas-os `scripts/slider_lab.py` (guide: `scripts/docs/slider-lab.md`).

## Run

Use the lucas-os scripts venv (it has colr, colour-science, tifffile, cairocffi, opencv) and ffmpeg.

```bash
cd repos/nobl-motion/scenes/lightroom-sliders
python prepare.py                                   # once: rebuilds the cached arrays from your exports
python texture-clarity/texture.py                   # -> renders/lightroom-sliders/Texture slider.mp4
python texture-clarity/clarity_negative.py cfg_cneg.json
python texture-clarity/clarity_positive.py
python texture-clarity/wrap_up.py
python texture-clarity/cover.py
python contrast/contrast.py middle|high|low|summary  # Contrast 1-4
python contrast/contrast_cover.py
python highlights/story.py                          # Highlights story a-d (stills)
python whites/data.py                               # once: the Whites chart exports -> data/whites.json
python whites/data.py photos                        # once: the Whites photos -> data/whites_photos.json + previews
python whites/cards.py                              # Whites cards a-f (stills)
python whites/plots.py                              # Whites -100 step by step: 4 transfer plots, linear and sRGB axes
python whites/plots.py raw                          # the same four steps on S5IIX raws (data/whites_s5iix.json), 3 axis versions
```

Pass times in seconds after a video renderer's arguments to get stills instead of the video
(`python texture-clarity/texture.py 2.0 8.8`). Output goes to `renders/lightroom-sliders/` (gitignored);
`.cache/` there holds frames and arrays.

Paths default to nobl-motion living at `lucas-os/repos/nobl-motion`. Override with `LUCAS_OS`,
`LR_EXPORTS` (default `lucas-os/work/tmp`) and `LR_OUT`; see `settings.py`.

## Inputs

| Renderer | Reads |
| --- | --- |
| texture-clarity/* | `data/mondrian_original_g16.png`, `data/wrap_maps.npz`, `data/cover2_*.png`, and `clarity-2/F-mondrian_{texture+100,clarity+100,clarity-100}.tif` exports (via `prepare.py`) |
| contrast/* | `data/tone_data.json`, `tone/H7-ramp-5-95contrast ±50/±100.tif`, `tone/P-fill-0XX - contrast +100.jpg` exports |
| highlights/story.py | lucas-os slider lab (experiment `highlights`), `data/tone_data.json`, `highlights/*` exports |
| whites/data.py | lucas-os slider lab (experiment `tone-sliders`), `tone-sliders-batch/*` and `raw exports/*` exports |
| whites/plots.py | `data/whites.json` (the float chart SF-none); `raw` mode: `data/whites_s5iix.json` (S5IIX chart greys, 11 exposures, measured from the raws and Adobe Standard exports) |
| whites/cards.py | `data/whites.json`, `data/whites_photos.json` and photo previews in `renders/lightroom-sliders/.cache/whites-photos/` (all from `whites/data.py`; `python whites/data.py photos` reads `raw exports/`) |

`data/tone_data.json` holds the ramp, step and context-chart extracts from the 18 Dec tone exports;
`data/tonemap_g.npy` the measured tone map.

## Look

- Contrast and Highlights: brand colours read from `brand/tokens.css` in `settings.token()`, white
  background (`--surface`, chosen for Instagram), Outfit from `assets/fonts`. Accent per slider:
  Contrast `--kodachrome-red-deep`, Highlights `--kodachrome-blue-deep`, Whites `--kodachrome-green-deep`.
- Texture and Clarity were posted before the series moved to the brand palette; their renderers keep
  those original colours on purpose, so re-renders match what was posted.
- Moves: cubic ease-in-out, about 1.2 s, short holds, loops end where they start. Small slider label
  ("CONTRAST" eyebrow), headline on top, payoff line at the bottom in the accent colour.
