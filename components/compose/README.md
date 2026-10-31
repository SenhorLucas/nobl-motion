# compose

Where things go, by the make-room rule (`brand/collage/SYSTEM.md`, Motion): a
lone subject sits centred; when a second arrives, the first moves aside and the
two split the frame into halves, each centred on its half; when one leaves,
what remains goes back to the centre. Cutouts are placed by what can be seen:
their measured `bbox` in `assets/images/anchors.json`, never the image file's
canvas, which has empty margins.

| export | |
| --- | --- |
| `fitCutout(el, { aspect, bbox, height, at })` | visible box `height` px tall, centred on `at`; sets height/left/top; returns `{ w, h, left, top, centre, origin }` (origin: scale about what is seen) |
| `regions(W, H, { top, bottom })` | `{ centre, left, right }` points, vertically between top and bottom |
| `boxAt([x, y], w, h)` | `{ left, top }` centring a box on a point |

```js
const fit = fitCutout($("stand"), { aspect: 3024 / 4032, bbox: a.bbox, height: 74 * unit, at: regions(W, H).centre });
```
