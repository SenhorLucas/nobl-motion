---
name: new-scene
description: Scaffold a new scene in scenes/<video>/<scene>/ from a spec - checks the brand, the component index and existing scenes first so nothing is duplicated. Use when Lucas asks for a new scene, animation, shot or graphic.
---

# new-scene

## 1. Get the spec

The scene lives in `scenes/<video>/<scene>/`. If `spec.md` doesn't exist,
write it with Lucas from this template (v1; let it evolve). Every field below
was added because a build got it wrong when left to decide alone: fill them,
or list the gap under "Left to the builder".

```markdown
---
id: <scene>
video: <video>
ratios: [16:9, 9:16, 1:1]
duration: 20s            # or "from VO"
sync: free               # free | vo
vo: path/to/vo.wav       # if sync: vo
data: data/foo.json      # if technical
web: false               # true if it also needs a website version
---

## Purpose
One sentence.

## Titles
For each title: text · size (`--t-hero` | `--t-headline`) · position in each
beat · how it changes (cut in two, word swapped) and on which word.

## Beats
### 1. <beat> (<first word>): "<the VO line>"
- Frame at the end of the beat: every element and its place
  (centre | left half | right half | corner | off). Default: make room
  (SYSTEM.md, Motion).
- Arrives / moves / leaves, each on a word, and how: put down, travel,
  exit off frame (which side), paper slide.
- View: which photo of each object, and which side faces us
  (front for shooting, back for loading).
- Accent on a word: sunburst, highlight, leader, keeper, and its anchor.
- On a surface: anything lying on a photographed surface, and which
  surface (an anchor quad).
- Physical truth: what the real object or process looks like, so it isn't
  simplified (the whole strip lies on the scanner, not one frame).
- Hand-over: what carries into the next beat.

## Left to the builder
Every choice this spec leaves open. The build report says what was chosen
for each one; nothing is decided silently.

## Notes
Signatures to include, references, constraints.
```

## 2. Read, cheapest first

`CLAUDE.md` → `brand/tokens.css` + `brand/motion.md` + `brand/signatures.md`
→ `components/COMPONENTS.md`. Then the `hyperframes` skill.

## 3. Check for duplicates. This step is not optional.

For each visual element in the beats (an axis, a film strip, a light beam, a
gamut plot…):

1. Is it in `COMPONENTS.md`? Use the component.
2. `grep -ril "<element keywords>" scenes/ --include=index.html`. If another
   scene already has it inline, **stop**: tell Lucas which scene, and propose
   `promote-component` before writing this one. Don't write a second copy.
3. Named visuals (grain, chart, transition) not found locally:
   `npx hyperframes catalog --query <x> --json` before building by hand.

## 4. Scaffold

- Copy the head, root and timeline pattern of `brand/reference/brand-card/index.html`:
  tokens.css link, `container-type: size` root at 1920×1080, one paused
  root timeline on `window.__timelines`, registered last.
- Paths are written from the repo root (the scene is staged as the root
  `index.html`): `brand/tokens.css`, `assets/...`.
- Technical data: JSON in `data/`, imported in a module script with
  `import data from "./scenes/<video>/<scene>/data/x.json" with { type: "json" };`.
- `sync: vo`: transcribe with the `media-use` skill (Whisper) into
  `data/transcript.json`; place beats at word timestamps from it.
- Only tokens: no hex, px font sizes, easings or durations in the scene.
- **Measure, don't eye.** Before any layout, every cutout gets a `bbox` and
  its named features (lens, bed quad, cassette…) in
  `assets/images/anchors.json`. Placement and travel read those
  (`components/compose`, `arrive-as`, `lay-flat`).

## 5. Verify

`node scripts/stage.mjs scenes/<video>/<scene>`, `npm run check`, then
`npx hyperframes snapshot --at <beats>` and look at the frames. Stage 9x16
and 1x1 and snapshot again before calling it done.

`sync: vo`: the scene logs each event with its word (see
`scenes/nobl-film-tutorial/analog-process`, `log()`), and
`node scripts/events.mjs` checks the staged scene: every event must land
within one frame of its word, unless the log marks it deliberate.
