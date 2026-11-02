---
video: nobl-film-explainer
status: draft v3 (2 Nov 2026), for approval before any build
ratios: [16:9, 9:16, 1:1]
duration: from VO (last word ends 35.96 s + 0.5 s of silence ≈ 36.5 s)
sync: vo
vo: scenes/nobl-film-tutorial/nobl-film-explainer/audio/vo.wav   # raw take from lucas-os/work/vos/; the film uses the voice-clean output
fps: 24
pair: Kodak Portra 400 (kp4) × Kodak Supra Endura (kse)
images: assets/images/explainer/ (copied from lucas-os/work/motion-images/), assets/images/enlarger/
web: true
---

# Nobl Film explainer: how the simulation works

Read with `script.md` (Lucas's VO, 11 beats). Nothing needs photographing:
the two photos exist, the enlarger images exist, and the paper and the
negative strip are drawn.
Brief for Claude Code in `repos/nobl-motion`. Follows `CLAUDE.md`, `brand/`
and `brand/collage/SYSTEM.md`; where this file is more specific, it wins for
this video only.

## Goal

The viewer follows **one green pixel** through the chain and understands,
qualitatively, that Nobl Film computes colour from light and dye: pixel →
spectrum → negative dyes → lamp through the negative → paper dyes → final
colour.

## Qualitative only: no numbers on screen

The viewer sees shapes and proportions, never values.

- **No numerals anywhere**: no RGB values, no wavelengths, no tick labels,
  no versions ("NOBL FILM", not "NOBL FILM v5.0"), no counts.
- **An RGB value** is shown as a **mini bar chart**: three bars (`--viz-r`,
  `--viz-g`, `--viz-b`) with heights proportional to the pixel's linear R, G
  and B, on a `--viz-ground` chip, next to a swatch of the colour itself. No
  axis, no labels beyond the chip's name.
- **A spectrum** is a curve over 380-780 nm on the spectrum panel. The x axis
  shows **no numbers**; the computed spectral colour strip under it tells the
  viewer "blue on the left, red on the right". Unlabelled minor ticks are
  allowed if they help the panel read as a chart; try it without first.
- **Dye amounts** are band fills, never values.
- The data behind all this is exact (below). Only the presentation is
  qualitative; scaling for display is fine, inventing shapes is not.

## The device: one pixel, one spectrum panel

1. **One worked example.** One green pixel from `adobe-color.jpg` is traced
   through the real engine. Every curve, bar and band is that pixel's value
   at that stage. The film opens on the photo and closes on the print, so the
   pixel comes from somewhere and goes back somewhere.
2. **One panel that keeps transforming.** A single spectrum panel stays in
   the same place for the whole film. Its curve never cuts: it morphs from
   the scene light, to what each negative layer absorbs, to the lamp, to the
   lamp filtered by the negative, to what each paper layer absorbs.

Fixed skeleton: **object on one side, the panel in the middle, a layer stack
on the other side.** 16:9: left / centre / right. 9:16: top / middle /
bottom. Only what fills the slots changes.

## Output

- HyperFrames, authored 1920×1080, 24 fps; staged at 9:16 and 1:1 with
  `scripts/stage.mjs`. Delivery 1920 long edge, Rec.709, via the `render`
  skill.
- **Two compositions**, about 25 s each: `a-negative/` (beats 1-5) and
  `b-print/` (beats 6-11). The join at beat 6 is a paper slide whose incoming
  sheet is act B's first frames, so the join is a plain cut. Join with
  `ffmpeg -f concat -c copy`, re-check the ffprobe tags, then mux the VO
  (`-c:v copy -c:a aac -b:a 256k`). Both acts read the shared
  `data/transcript.json`.

## Look

The collage system, no new element types except the mini bar chart (a data
figure, so it follows the Honest Ground rule).

- **Ground:** paper (`--paper`), `paper-boil` on `paper-construction-31`.
- **Spectrum panel:** blue block field with a `--viz-ground` panel inside.
  Grid `--viz-grid`. Curves for the three layers in `--viz-b`, `--viz-g`,
  `--viz-r` (channel labels, allowed); the light curves (scene, lamp,
  filtered) in `--viz-ink`.
- **Spectral colour strip** under the x axis: computed colour per
  wavelength, thin (`--stripe` height).
- **Layer stacks** (negative and paper): three bands like an emulsion
  cross-section, each filled with its computed dye colour to its computed
  amount. Labelled on the band, no legend.
- **Cutout:** only the enlarger (from `assets/images/enlarger/`), halftoned
  per SYSTEM.md.
- **Drawn objects:** the negative strip (`collage.negativeStrip()`, as in the
  analog-process sample) and the paper sheet (a flat `--surface` sheet with a
  white edge, the paper shadow and one corner lifted, drawn in the scene; if
  it turns out to be needed twice, it becomes a component).
- The two photos and the computed negative are never halftoned.
- **Type:** Outfit. One headline in beat 1; otherwise labels at
  `--t-label`. Nothing under 2.6cqmin.
- **Stripe:** once, on the last frame.

## Data

All exact, all generated; presentation scales them, never invents them.

### Images

- `adobe-color.jpg`: the photo with a normal camera look (Lightroom, Adobe
  Color). This is the **input**, exactly the kind of image the Nobl Film
  sRGB LUT expects (`lucas-os/scripts/docs/lut-usage.md`).
- `portra400-supra_endura.jpg`: the same photo as Kodak Portra 400 × Kodak
  Supra Endura. The **output** shown at the end.
- Both are in `lucas-os/work/motion-images/` on Lucas's Mac. Copy them into
  `assets/images/explainer/` (git-tracked; Lucas OK'd this) and commit them
  with the scene. Generated renders and resized versions go in the scene's
  `assets/`.
- Enlarger: `assets/images/enlarger/` already holds images of it. Pick the
  one where the lamp opening is fully visible (the sunburst anchors there),
  cut it out and halftone it at prepare time. If none shows the opening,
  stop and tell Lucas. (They're not in the GitHub copy yet, so they may be
  uncommitted on the Mac: check `git status` and commit them with the scene.) Check both have the same pixel
  dimensions and are aligned; if not, stop and tell Lucas.
- Resize for the composition into `assets/hero_input.webp` and
  `assets/hero_output.webp` with `colr` (no PIL in scripts).
- `assets/hero_negative.webp`: `adobe-color.jpg` through the chain with **no
  positive** and `--no-balance-to-base` (orange mask kept), using the same
  input handling as the sRGB product. Never an invert + tint. With
  `--no-balance-to-base` the white reference is the bare lamp, so this already
  is the negative as seen on a light pad. If it reads too dark or too light on
  screen, adjust with one exposure scalar applied in linear light (stored in
  `data/negative.json`), never a curve or a colour change.

### The pixel

`data/pixel.json`, picked deterministically:

1. Take the central box of `adobe-color.jpg`: the middle 30 % of width and
   height.
2. Candidates: pixels where G is the largest channel by a clear margin and
   the colour is mid-tone (not clipped, not near black). Average each
   candidate over a 5×5 patch so noise doesn't decide.
3. Pick one with a fixed seed (`seed: 7`, stored in the JSON). Store x, y,
   the patch-averaged input RGB and the seed.
4. Send Lucas a crop around the pixel with a marker before going on. He can
   veto it; then re-pick with another seed.

### The trace: new tool in `repos/nobl-film`

`nobl-film pixel <rgb> --trace` already runs a pixel through every stage, but
`Trace.save` drops the spectral stages, and the scene spectrum, lamp and
filtered light are not stored. So, a small tool (ask Lucas before starting,
as a separate task in `repos/nobl-film`):

`tools/trace_export.py`, next to `tools/trace_plot.py` (same split: the chain
records, tools read). One pixel and one pair in, one JSON out:

| Key | What |
| --- | --- |
| `wavelengths` | the engine grid (`grid.WAVELENGTHS`) |
| `pixel.rgb_linear` | the pixel as the chain sees it (after the sRGB product's input handling) |
| `scene_spectrum` | reconstructed radiance (`reconstruct.rgb_to_radiance`) |
| `neg.sensitivity[3]` | linear relative sensitivity per layer (10^log, each normalised to its max) |
| `neg.absorbed[3]` | `scene_spectrum × sensitivity` per layer |
| `neg.amounts[3]` | dye formed per layer (trace `negative.amounts`) |
| `neg.dye_rgb[3]` | display colour of each dye at a representative amount, for the band fill |
| `neg.transmittance` | the developed negative (spectral stage) |
| `lamp` | enlarger light: lamp × heat glass × dichroics (`Enlarger.illuminant()`) |
| `filtered` | `lamp × neg.transmittance` |
| `paper.sensitivity[3]`, `paper.absorbed[3]`, `paper.amounts[3]`, `paper.dye_rgb[3]` | the same for the paper, on `filtered` |
| `output.rgb_linear`, `output.rgb_display` | the final colour |
| `meta` | stocks, display names, engine git hash, the chain config used |

The chain config must be the one the **shipped v5.0 sRGB `kp4 × kse` LUT**
was built with (`lucas-os/scripts/nf_build.py`, `PRODUCTS`), including how
that product removes the input's built-in contrast. Tests:

- `output.rgb_display` equals the shipped sRGB `.cube` applied to the input
  pixel, within 1/255.
- Compare it with the same pixel in `portra400-supra_endura.jpg`. If they
  differ by more than about 3/255 per channel (the JPEG may come from the
  Lightroom profile or carry other edits), **stop and ask Lucas** which one
  the final swatch should match. Don't fudge either.

**As built (2 Nov 2026).** `data/trace.json` is written by
`lucas-os/scripts/motion_trace.py`: it removes the Adobe Standard curve as
the decontrast LUT does, runs `tools/trace_export.py`, and records both
checks in `meta.checks`. Re-run it whenever the pixel, the photo or the
engine changes.

- The shipped-LUT check passes (under 1/255).
- The JPEG differs (about 16/255 at the pixel): it is the Lightroom profile
  render from the raw, not the sRGB LUT on `adobe-color.jpg`. **Decided
  (Lucas):** keep both photos as they are; `adobe-color.jpg` was adjusted so
  the sRGB LUT lands close to the JPEG, and that is good enough. The output
  chip comes from the trace.
- `scene_spectrum` and `lamp` include the lens' UV/IR cut (the light the
  emulsion receives), so the products shown are exact.
- **Decided (Lucas):** absorbed light is drawn from `absorbed_vs_grey`, not
  `absorbed`. Each layer's curve is scaled so it sums to its exposure relative
  to scene mid-grey. Peak-normalised sensitivities would tell the wrong story
  on the paper, whose layers differ about 75× in sensitivity (the blue layer
  gets the most light; peak-normalised, the red one looks like it does).
  Sensitivity curves are still drawn peak-normalised.

### Other

- `data/transcript.json`: the **re-timed transcript written by voice-clean**
  (step 0), not a fresh Whisper run on the raw take: voice-clean cuts
  breaths and pauses, so only its transcript matches the cleaned audio.
- `data/cues.json`: one
  entry per beat, `{ "id", "word": <index>, "text" }`, on the bold words in
  `script.md`.
- Display scaling for every curve lives in the scene (normalise each to the
  panel height); the JSON keeps physical values.

## Motion

- Eases from tokens: enter `--ease-enter`, move `--ease-move`, exit
  `--ease-exit`; measured pace. Objects are **placed** over 2-3 held frames
  (`steps()`).
- **The curve morph** is the one continuous motion: point-to-point
  interpolation on the shared wavelength grid over `--dur-move`,
  `--ease-move`. Products (absorbed, filtered) are shown as multiplications:
  both inputs on the panel, the product grows out of them, the inputs drop to
  `--viz-grid-strong`.
- **Dye bands fill** over `--dur-develop`, `--ease-develop` (the develop
  signature, applied to dye).
- **Bar charts grow** from zero to their heights over `--dur-enter`.
- The camera holds still. Three moves only: push into the pixel (beat 2),
  paper slide (beat 6), pull back to the print (beat 11). No crossfades; text
  never scales. Label holds: `--hold-base` + `--hold-per-word` × words.

## Revision after animatic v1 (Lucas, 2 Nov 2026)

These win over "Look", "The device" and "Beats" below where they differ.

- **Two columns, not three.** Object on the left, the chart on the right
  (9:16: top / bottom). A lone subject is centred. No layer stacks.
- **The chart:** no blue field around it, no colour strip under it. A light
  curve (LIGHT, LAMP, LIGHT ON THE PAPER) is filled underneath with each
  wavelength's computed colour. Layer curves carry no labels.
- **Dye amounts are bars on the chart**, one per layer, standing where that
  layer absorbed most, height = amount / full density, in the dye's computed
  colour, no labels. They come in after the absorbed light, which drops back.
- **No yellow circle** behind the hero; **no name** on the chips.
- **No "the negative" photo or label** at the end of act A.
- **Act B:** "Having the negative": the negative alone, centred. "...simulate
  the print": the enlarger replaces it, centred, no chart. "...has a lamp":
  light fans **down** from the lens. "...emits a spectrum": the chart comes in
  on the right, the enlarger moves left; LAMP. "...filtered by the negative
  dyes": the negative's dye bars on the chart, then LIGHT ON THE PAPER (lamp ×
  negative), the lamp drops back. "...reaches the paper": a sheet lies on the
  baseboard (`components/lay-flat`). "...paper technical data": KODAK SUPRA
  ENDURA, leader to the sheet; the paper's curves. "...how much dye": as the
  negative, absorbed light then dye bars. "...and that defines": the sheet
  comes off the board and lies flat. "...the final color": it is the print,
  the output chip on the pixel, the eyebrow, then the stripe.
- The input/output chips side by side and the red arrow are gone.
- **Act A (animatic v2 notes):** on "spectrum" the pixel *becomes* the
  spectrum: the chip leaves and the chart is alone, centred and larger. On
  "film" the film's data is plotted on it; no strip, no stock name.
- **Dye bars** are scaled within their set (the most dye reaches the top) and
  coloured at a dye peak density of 1.0 (`trace_export.py --dye-density`), so
  they read saturated on the chart.
- **"converts it into a full light spectrum" (motion review):** the chip *is*
  the chart at a small scale. From "converts" to "spectrum" the camera zooms
  into it: the photo grows and leaves frame left, the chip comes to the middle
  at full size and its ground becomes the plotting area; the swatch fades, the
  bars widen to the full width and red and blue swap (blue on the short-wave
  side). On "spectrum" the bars' silhouette morphs into the light curve.

## Beats

Times are provisional (about 2.2 words a second); each beat starts on its
cue word once the VO is transcribed.

### Act A: the negative (`a-negative`)

**1. "program"** (0.0-5.0 s)
- `hero_input` large, columns 2-8, rows 1-5, white border, paper shadow;
  yellow circle field behind it. Eyebrow `NOBL FILM` columns 9-12. Headline
  optional; if used, Lucas writes it.
- First frame already shows the photo (reel-safe).

**2. "RGB"** (5.0-7.5 s)
- A leader line from the pixel (`pixel.json`) to a chip: the swatch of the
  pixel's colour and its mini bar chart (G clearly tallest).
- Push into the pixel: the photo pushes until the chip is the anchor, then
  the photo clears and the chip settles in the left slot.

**3. "spectrum"** (7.5-10.5 s)
- The spectrum panel and its colour strip are placed in the centre slot.
- Match cut: the chip's colour runs into the panel as the `scene_spectrum`
  curve, drawn left to right. Label on the curve: `LIGHT`. (A green pixel
  peaks in the middle of the strip: the viewer sees the green.)

**4. "film"** (10.5-13.5 s)
- Left slot: the chip moves up; a drawn negative strip is placed below it
  (`collage.negativeStrip()`, frames filled with crops of `hero_negative`, so
  the strip is this photo's negative, orange mask and all), label box `KODAK PORTRA 400` (from `meta`).
- The three `neg.sensitivity` curves draw on the panel, labelled on the
  curves: "blue layer", "green layer", "red layer".

**5. "dye"** (13.5-20.0 s)
- The `neg.absorbed` products grow, one per layer; inputs drop back. The
  green layer's product is clearly the biggest.
- Right slot: the negative layer stack. Each band fills to its amount in its
  dye colour as its product finishes. Labels: "yellow dye", "magenta dye",
  "cyan dye". (Green light → mostly magenta dye; the viewer sees it.)
- End of beat: `hero_negative` is placed small above the stack with a leader
  to it, label "the negative". Hold.
- Hand-off: paper slide into act B.

### Act B: the print (`b-print`)

**6. "printing"** (20.0-22.5 s)
- Same skeleton. The negative stack from beat 5 sits in the left slot, same
  bands, same fills, so it reads as the same negative. Panel empty.
- Enlarger cutout placed at the top edge above the
  stack. Label box `ENLARGER`.

**7. "lamp"** (22.5-25.5 s)
- Red sunburst at the lamp's anchor (the one sunburst in the film).
- The `lamp` curve draws on the panel. Label `LAMP`.

**8. "filtered"** (25.5-31.0 s)
- `neg.transmittance` draws as a second curve, label "through the
  negative"; then `filtered` grows out of the two; inputs drop back. Label
  `LIGHT ON THE PAPER`.
- On "reach the paper": the drawn paper sheet placed in the right
  slot, a red arrow from the negative stack to it.

**9. "paper"** (31.0-34.0 s)
- Label box `KODAK SUPRA ENDURA` (from `meta`) on the paper sheet.
- The three `paper.sensitivity` curves draw on the panel, labelled.

**10. "layers"** (34.0-40.0 s)
- `paper.absorbed` products grow; inputs drop back.
- The paper layer stack replaces the paper sheet in the right slot; bands
  fill to `paper.amounts` in `paper.dye_rgb`.

**11. "color"** (from "defines", 34.9 s, to the end; output chip on "defines", the print lands on "color")
- An output chip (swatch + mini bar chart from `output.rgb_linear`) placed
  next to the paper stack. The input chip from beat 2 sits beside it, so
  before and after read side by side, both as bars.
- Pull back: panel and stacks clear; the output chip holds while
  `hero_output` **develops in** around it at the pixel's position until the
  print fills the hero slot. The chip's leader still points at the pixel.
- Last frame: the print, eyebrow `NOBL FILM`, the Kodachrome stripe rule
  along the bottom, placed on "final". The film ends 0.5 s after the last word (Lucas, motion review: everything is complete on "final", "color" lets the colours be seen).

## 9:16 and 1:1

- 9:16: slots stack top / middle / bottom. The panel spans the action-safe
  width.
- 1:1: the 16:9 layout, slots narrower; the panel keeps its aspect ratio.

## Banned for this video

On top of the HyperFrames defaults list (`references/spec.md`):

- **Any number on screen**, including tick labels and versions.
- Datasheet images, code, terminals, screenshots of tools.
- Any curve, colour, bar or fill not computed from `trace_export.py` output.
- Fake negatives or prints (inverts, tints, CSS filters).
- Crossfades, blur, glow, vignettes, Three.js, scaling text, push-ins inside
  a beat, jitter.
- Legends; more than one sunburst or arrow on screen.
- On-screen text repeating the VO sentence by sentence. Labels name things;
  the voice explains.

## Performance

- Images pre-sized to their largest on-screen size at 1920 plus 10 %; WebP
  for photos, PNG only for cutouts with alpha; halftone baked at prepare
  time.
- Curves as SVG paths on the engine grid; morph by interpolating point
  arrays, never with a plugin that resamples.
- Draft renders at 960 px. If one act takes more than about 10 min at 1920
  on Lucas's Mac, stop and profile.

## Components

The layer stack (negative, paper), the spectrum panel (both acts) and the
RGB chip (input, output) each appear twice in this spec. Build each once as a
component from the start: `components/layer-stack/`,
`components/spectrum-panel/`, `components/rgb-chip/`, each with a line in
`COMPONENTS.md`.

## Build plan (with stops)

0. **VO:** Lucas recorded VO v1 into `lucas-os/work/vos/`. If the folder
   holds more than one take, ask him which one.
   - Copy it to `scenes/nobl-film-tutorial/nobl-film-explainer/audio/vo.wav` (convert to WAV
     if needed; keep the original next to it if it was another format).
   - Run the **voice-clean** tool on `scenes/nobl-film-tutorial/nobl-film-explainer` (spec:
     `docs/specs/voice-clean.md`; check its `--help` for the exact command
     and outputs). It transcribes, cuts breaths and long pauses, applies the
     partial voice isolation and levels to -16 LUFS, and writes the cleaned
     audio and a re-timed transcript.
   - Everything after this step uses the cleaned audio and the re-timed
     transcript: cues, the animatic, the final mux. The raw take is never
     used again.
   - **STOP:** send Lucas the cleaned audio and its length. He listens
     before any animation is timed to it. Commit the raw and cleaned audio
     with the scene.
1. **Pixel:** pick it as above. **STOP:** Lucas OKs the crop.
2. **nobl-film:** `tools/trace_export.py` + tests. **STOP:** a matplotlib
   contact sheet of every array (internal, numbers allowed here) for Lucas to
   check against his understanding of the chain.
3. **Assets:** copy the photos, negative render, resized photos, enlarger
   cutout, transcript, cues.
4. **Animatic:** both acts with every beat as a still on its cue frame, no
   motion. Snapshots at every cue + a 960 px draft with the VO. **STOP:**
   Lucas approves layout and timing.
5. **Motion, act A.** Draft. **STOP:** Lucas approves the morph, bars and dye
   fills before act B reuses them.
6. **Motion, act B.** Draft. **STOP.**
7. **Delivery:** colour check, 1920 renders at three ratios, join, VO mux,
   tag check. Report file names and paths.

Time box: more than about 1.5 hours on one beat → stop, show it, propose a
simpler version.

## QA (frames to check)

| Cue | Must show |
| --- | --- |
| frame 0 | The photo, readable on a phone |
| "RGB" | Chip on the chosen pixel; bars proportional to `pixel.rgb_linear`; no numbers |
| "spectrum" | Panel, colour strip, `LIGHT` curve peaking in the green; no axis numbers |
| end of beat 5 | Three negative bands, magenta the fullest; the negative photo |
| "lamp" | Sunburst at the lamp, `LAMP` curve, negative stack unchanged from beat 5 |
| "filtered" | Filtered curve equals `lamp × neg.transmittance` (spot check in the scene's data, not on screen) |
| end of beat 10 | Three paper bands from `paper.amounts` |
| "color" | Input and output chips side by side; output swatch matches `hero_output` at the pixel |
| last frame | The print, eyebrow, stripe |
| every frame | No numerals anywhere (grep the composition's text nodes for digits) |

Check every QA frame at 9:16 and 1:1 too: title-safe, nothing under 2.6cqmin.

## Decisions to record (journal)

- Qualitative presentation: no numbers on screen; RGB as mini bar charts;
  spectra without axis values. A candidate rule for `brand/signatures.md` if
  it holds for other explainers.
- Paper ground throughout; Rare Stripe exception used.
- Transitions: push into the pixel, paper slide, pull back with develop-in;
  the curve morph as the continuous thread.
