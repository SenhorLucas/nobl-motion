# Components

One line per component: `name` — what it is — props — ratios. A component is
made on an element's second appearance (`promote-component`); registry blocks
installed with `npx hyperframes add` are listed here too once a scene uses them.

- `paper-boil` (`components/paper-boil.js`) — the scene's paper: cycles a boil-texture set's sheets every `--boil-every` frames, never moves — `manifest`, `ground` light|dark, `strength`, `seed`, `tier` — all ratios (turns landscape sheets for 9:16).
- `place` (`components/place/`) — an element put down by hand: arrives over `--place-frames` held frames, then holds — `from` (offset/tilt), `frames` — all ratios.
- `paper-slide` (`components/paper-slide/`) — transition: a fresh boiling sheet slides in over the frame and lands on the cut — `manifest`, `ground`, `seed`, `frames`, `steps` — all ratios.
- `lay-flat` (`components/lay-flat/`) — an element lying flat on a surface photographed in perspective (strip on a light bed, paper on a baseboard): projective `matrix3d` onto a measured quad, static or travelling there from flat — `w`, `h`, `quad`/`from`/`to`, `ease`; `pointOn` extends the plane — all ratios.
- `state-swap` (`components/state-swap/`) — one object's states in one box (same-canvas photos, a screen's negative/positive), swapped on twos by visibility; `flip` turns it round like a card — `states`, `card`, `fps` — all ratios.
- `arrive-as` (`components/arrive-as/`) — travel that lands an object exactly where it sits in the next photo (roll → cassette, negative → carrier), from measured poses — `from`, `to`, `ease` — all ratios.
- `film-strip` (`components/film-strip/`) — a generated negative strip on its computed film base, frames developing in left to right; `card` for a single negative or print — `frames`, `start`, `base`, `src`, `portrait` (false: landscape frames upright); card `src`, `width`, `pad`, `ground` — all ratios.
- `develop` (`components/develop/`) — a print coming up out of the paper white (gamma filter, lifted at the end for exact pixels) — `from`, `to`, `ease` — all ratios.
- `compose` (`components/compose/`) — make-room layout: cutouts placed and centred by their measured `bbox`, centre/half regions — `aspect`, `bbox`, `height`, `at` — all ratios.
- `rgb-chip` (`components/rgb-chip/`) — a colour as data: its swatch next to a mini bar chart of its linear R/G/B on `--viz-ground`, named, no numbers; bars are `linear / scale`, so compared chips share `scale` — `swatch`, `linear`, `scale`, `name`, `size` — all ratios.
- `spectrum-panel` (`components/spectrum-panel/`) — light against wavelength on the honest ground: a grid, curves on the shared wavelength grid (point arrays, for morphing), light curves filled with each wavelength's computed colour (the axis, no numbers), labels on the curves (`separate` keeps them apart), bars for amounts standing at a wavelength; `dim` drops an input back — `wavelengths`, `colours`, `width`, `height`, `unit` — all ratios.
