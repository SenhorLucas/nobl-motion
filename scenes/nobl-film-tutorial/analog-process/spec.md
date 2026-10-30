---
id: analog-process
video: nobl-film-tutorial
ratios: [16:9, 9:16, 1:1]   # 16:9 is the tutorial; 9:16 for a reel cut
duration: from VO (46.7s)
sync: vo
vo: scenes/nobl-film-tutorial/analog-process/audio/vo-clean.wav (made from vo.wav by scripts/voice_clean.py)
data: data/cues.json, data/transcript.json
web: false
---

## Purpose
The opening of the Nobl Film tutorial: the analog process followed through
one roll and one frame, to show that most people skip the paper half and
that Nobl Film brings it back with seven papers.

## Build order
Build and review **0–16.9s (load → turn) first**, as a test of flow. Beats 5–8
below are a draft and are built only once Lucas approves the test.

## Timing
Every event lands on a word of `data/transcript.json`. Word indexes are in
`data/cues.json` (`marks.<beat>.<name>`). Never type seconds into the scene.
Times below are from the current recording and are for reading only.

## Motion (from brand/collage/SYSTEM.md, revised 30 Oct)
- Continuity: the roll and then one frame carry the story. Beats hand over by
  turning what is on screen into the next thing, never by clearing the page.
- Something new on every phrase. Elements with no reason to move may sit.
- Objects travel on `--ease-move`; things being put down use the held-frame
  placement.
- Cutouts in full colour: no halftone or screen print.

## Beats

### 1. load (0.0s): "Load the film roll into your camera and now you're shooting *analog*."
Camera: the Canon A1 series in `assets/images/canon-a1-loading/`. All the back
views share one tripod position and canvas (3840×2560): the body sits at the
same pixels in each one. So swapping between the images is a seamless state
change, not a cut. Swap on twos, like stop motion.
- 0.0 "Load": `canon-a1-back-open.png` (empty) is put down, on the yellow
  circle field.
- 0.26 "film roll" (`marks.load.roll`): `portra-160-roll-alone.png` is put
  down beside the camera. If it has a "35mm film" label, the label sits tight
  under the roll, centred and touching it, so the two read as one object; it
  leaves when the roll starts to travel. **No arrow.**
- 0.64 "into" → 1.0 "camera": the roll travels into the cassette chamber. It
  arrives exactly where the cassette sits in `canon-a1-back-open-loaded.png`,
  and on arrival the camera swaps to that image while the travelling roll
  disappears. The travel is the link between the roll and the camera.
- 1.62 "now": the door closes in two swaps:
  `canon-a1-back-semi-open-loaded.png`, then `canon-a1-back-closed.png`. The
  headline "Now you're shooting analog." is put down. Highlight on "analog"
  (2.3s).

### 2. develop (3.54s): "When the roll is done, develop it and you finally have a *negative*."
- 3.54 "When the roll is done": the headline leaves. The door opens in the
  reverse swaps (semi-open, then open-loaded). On "done" (4.14) the roll
  travels out of the chamber to where it lies in
  `canon-a1-back-closed-film.png`, and the camera swaps to that image: closed,
  with the finished roll beside it. The camera then slides away. Its job is
  over.
- 4.58 "develop it": the film is pulled out of the roll as a horizontal strip:
  **blank**, with clear orange base, frame lines and sprockets, but no images.
- 4.58 → 5.58 "finally": the frames develop in, one after another from left to
  right. Each image comes up out of the base colour as a negative.
- 6.68 "negative": a keeper mark goes around the hero frame. That frame is
  the one followed from here on.
- The negative is made from `photos/girl-and-flowers.jpg` (inverted, with an
  orange mask), with nobl-film if it can produce it.

### 3. scan (7.96s): "Most people stay *half* analog, so they take a *digital* photo of the negative and invert it in software."
- 8.74 "half": the title "Half analog" is put down top-left.
- 9.18 "analog" (`marks.scan.peel`): the bottom half of the title's letters
  peels away like a strip of paper and leaves the frame. The top half stays on
  screen through this beat and into the next.
- 10.1 "so": the copy stand (`film-scanning/dslr-scanning.png`) is put down.
  The rest of the strip leaves, and the kept frame travels onto the copy
  stand's bed, arriving by "digital" (10.66).
- 10.88 "photo": a two-frame shutter flash.
- 12.06 "and": a computer screen slides in. It is drawn in the brand style in
  HTML, not photographed. The captured negative appears on it.
- 12.66 "invert" (`marks.scan.invert`): the image on screen swaps from orange
  negative to colour positive. This swap is the punch of the beat.
- 13.2 "software": on the screen, a small curves panel draws in: three
  muted R/G/B curves bending into place. It hints at complexity, but stays
  secondary and low contrast so it doesn't take the punch from the swap.

### 4. turn (14.3s): "But we will go *fully* analog."
- 14.3 "But": the screen and the copy stand are swept away (paper slide). The
  kept negative frame stays, and so does the half title.
- 15.02 "fully": the peeled-off bottom half comes back and rejoins the
  letters, and "Half" becomes "Fully". The title reads "Fully analog", whole
  again. The highlight lands on "Fully".
- Hold until 16.9s. The negative frame is the hand-over to the enlarger.

### 5–8. Draft: build only after the test is approved
- **enlarge (16.94s):** the kept negative frame travels up into the
  enlarger head (`enlarger/Durst_F60_Enlarger-a-RJP.png`). "Clunky",
  "Expensive" and "Rare" are put down as labels on their words (20.7 / 21.3 /
  22.1s) and cleared on "and" (22.7s). On "light" (23.7s) a beam goes from the
  lens to the baseboard and the projected image appears on the baseboard. On
  "paper" (26.3s) a sheet slides in under the beam.
- **print (27.1s):** the sheet slides into a developing tray. The image comes
  up from paper white and is fully up by "appears" (30.4s).
- **character (31.9s):** the print lifts out of the tray. On "negative"
  (35.1s) the negative frame slides in beside it at equal size. Highlight on
  "character" (37.1s).
- **close (38.6s):** the Nobl Film mark (`nobl-film-logo/logo-mark.png`) on
  "Nobl Film" (38.7s). From "simulate" the print multiplies into seven prints
  of the same negative, one per Nobl Film paper, each labelled with its
  paper's name, rendered by nobl-film. The seventh lands on "papers" (44.8s).
  The stripe closes the frame.

## Assets
- Lucas's own (to commit): `assets/images/canon-a1-loading/` (used throughout), `canonet/` (not used: replaced by the A1), `film-roll/`,
  `film-scanning/dslr-scanning.png`, `photos/`, `nobl-film-logo/`. Model
  release for the hero photo: granted.
- `enlarger/Durst_F60_*` comes from Wikimedia Commons. Record its licence and
  author in `assets/images/CREDITS.md` before publishing.
- Don't use or commit `film-scanning/digital-photo-scanning.*`. It is
  Scandinavian Photo's product photo of the JJC kit.
- `canon-a1-loading/P1227896.png` looks like a copy of `canon-a1-side-1.png`
  (same framing). It isn't used.
- Generated in the scene: the negative strip, the computer screen and curves,
  the beam, and the tray.
