# Spec: analog-process, first 16 seconds (flow test)

Status: ready for Claude Code (30 Oct 2026).

## Goal

Build seconds 0 to the start of the `enlarge` beat (about 16.4 s) of
`scenes/nobl-film-tutorial/analog-process`: the beats **load, develop, scan,
turn**. This is a test of flow. Lucas reviews the render before anything else
in the scene is built.

## Why this is being rebuilt

The previous build was a slideshow. Every element was put down, held still
until its beat ended, and then everything was cleared at once. The motion
rules were rewritten on 30 Oct (`brand/collage/SYSTEM.md`, Motion):

- continuity carries the film,
- something new happens on every phrase, but elements may sit when they have
  no reason to move,
- objects travel on `--ease-move`,
- the camera follows the subject or holds, and never drifts,
- text never scales,
- cutouts are shown in full colour, with no screen print.

Follow those rules over anything in the old `index.html`.

## Step 0: git, before any edit

nobl-motion has a lot of uncommitted work from several sessions: the scene, the
`place` and `paper-slide` components, edits to the brand files, the voice-clean
tool, `assets/images/`, the specs and `pyproject.toml`/`uv.lock`. Show Lucas
`git status`, propose commits in logical groups (the repo's `AGENTS.md` Git
rules), and commit only what he approves. Then the rebuild is a clean diff
against the old build.

Watch out: `assets/images/film-scanning/digital-photo-scanning.*` is someone
else's product photo. It must not be committed. Ask Lucas to delete it, or add
it to `.gitignore`.

## Read, in this order

1. `CLAUDE.md`, then `brand/collage/SYSTEM.md` (Motion and Cutouts)
2. `scenes/nobl-film-tutorial/analog-process/spec.md`, **Beats 1–4**: the
   source of truth for *what* happens on each word
3. `data/cues.json` and `data/transcript.json`: the source of truth for *when*
4. `components/COMPONENTS.md` (`paper-boil`, `place`, `paper-slide`) and
   `assets/images/anchors.json`
5. The `hyperframes` skill

## Audio and timing

- The scene plays `audio/vo-clean.wav`, the cleaned and re-timed recording
  (45.26 s). `data/transcript.json` is timed to it.
- Every event lands on a word: `cues.marks.<beat>.<name>` gives the word index.
  The seconds written in `spec.md` come from the raw recording and are about
  0.3 s off. Never type seconds into the scene.
- Check that every event in beats 1–4 has a mark (`load`, `develop`, `scan`,
  `turn`). Add any missing mark to `cues.json` by word index, and list the
  additions in the report.
- The composition ends at `cues.beats[enlarge].start`, read from the JSON,
  with the last frame held. 24 fps.

## Scope

- Rewrite beats 1–4 in `index.html` from the spec. Leave the old beats 5–8 out
  of the file: they are in git after step 0 and get rewritten later anyway.
- Don't touch other scenes. Change `brand/` or `components/` only when the
  spec needs something reusable, and say so in the report.

## Points that are easy to get wrong

**Canon A1 swaps (load, develop).** The back views in
`assets/images/canon-a1-loading/` share one 3840×2560 canvas from the same
tripod position, so the camera body sits at the same pixels in each. Lay all
the states in the same box at the same size and switch them on twos, with
visibility only: no crossfade and no movement. Measure from the images, not by
eye:
- Add a `cassette` anchor (and its width as a fraction of the image) to
  `anchors.json`.
- Scale `portra-160-roll-alone.png` so the travelling roll arrives exactly the
  size and place of the cassette in `canon-a1-back-open-loaded.png`. The swap
  must not jump.
- Do the same for where the roll lies in `canon-a1-back-closed-film.png`, for
  the trip out.

**Roll and label.** They read as one object: label tight under the roll,
touching it, centred, moving with it. No arrow anywhere in beat 1.

**Develop.** The strip is pulled out of the roll, starting from the roll's
position and travelling on `--ease-move`. It is blank first: orange base, frame
lines and sprockets. Then each frame's negative image comes up out of the base
colour (`--ease-develop`), staggered left to right, all of them up by
`finally`. The keeper mark goes on `negative`. Reuse the negative image from
the previous build if it already exists in `data/` or `assets/`, and say which
file you used.

**"Half analog" title.** Build it as two copies of the same text, clipped to
the top and the bottom half. On `peel`, the bottom half curls and travels off
as a strip of paper. The top half stays through `scan` and `turn`. On `fully`
the bottom half travels back and rejoins the top, and "Half" becomes "Fully"
on the same baseline. The highlight lands on "Fully".

**Scan.**
- The copy stand (`film-scanning/dslr-scanning.png`) is put down on `so`.
- The kept frame travels onto its bed. Add a `bed` anchor if it's missing.
- A 2-frame shutter flash on `photo`.
- The computer screen is drawn in HTML/CSS from tokens, not taken from a photo.
- On `invert` the image on the screen swaps from orange negative to positive,
  hard and on twos. That swap is the punch of the beat.
- On `software` a small, muted R/G/B curves panel draws in. It must stay
  visually secondary to the swap.

**Turn.** On `but`, `paper-slide` sweeps the copy stand and the screen away.
The kept negative frame and the top half of the title stay. The negative frame
is the hand-over to the enlarger beat later.

**Continuity check.** At no point should the frame empty out. Each beat starts
with something from the previous beat still on screen, and that object changes
into the next thing.

## Verify

1. `node scripts/stage.mjs scenes/nobl-film-tutorial/analog-process`, then
   `npm run check`.
2. Snapshot every mark of beats 1–4 (`npx hyperframes snapshot --at …`) and
   look at each frame:
   - Is the roll's arrival swap seamless?
   - Do the roll and label read as one?
   - Is the "Half analog" peel legible?
   - Does the invert swap read as the punch?
3. Log each event's timeline time next to its word's start in the transcript.
   All events must land within one frame of their word.
4. Render 16:9 at 1920 with the audio, using the `render` skill (the colour
   check must pass).
5. Stage 9:16 once and snapshot two marks. Report any layout break, but don't
   polish 9:16 in this test.

## Report to Lucas

- The render path.
- One line per mark: what is on screen.
- Anything that deviates from the spec, and why.
- Anything you couldn't decide. Ask; don't guess.

Don't commit without asking, and don't start beats 5–8.
