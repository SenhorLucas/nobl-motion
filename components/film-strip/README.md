# film-strip

A generated negative strip: film base in the stock's computed colour (data
from nobl-film, never a token), sprockets, frame lines, edge numbers
(collage's `negativeStrip`), and the negative in every frame, developing in
out of the base colour left to right. Also `card`: one image on its ground with
a border (a negative on film base, `.film-card`; a print on white, `.print-paper`).
Link `components/film-strip/style.css`.

| export | |
| --- | --- |
| `mount(c, el, { frames=5, start=12, base, src, portrait=true })` | builds the strip in `el` (class `strip`; `--fh`/`--fw` size it); returns `{ frames, images }`, images hidden |
| `developIn(tl, images, { from, to, ease })` | staggered, all up at `to` |
| `card(el, { src, width, pad=0.06, ground })`, `cardHeight(width, pad)` | a card is (1.5 − pad) × its width tall |

```js
const { images } = filmStrip(c, "strip", { base, src: dir + shots.negative.file });
developIn(tl, images, { from: T.pulled, to: T.finally, ease: tok("--ease-develop") });
```
