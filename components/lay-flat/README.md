# lay-flat

An element lying flat on a surface seen in perspective in a photo: a negative
strip on a copy stand's light bed, a sheet of paper on an enlarger's
baseboard. The surface is a quad of four corners measured in `anchors.json`.
The element's rectangle is mapped onto it with a projective `matrix3d`, so it
shares the photo's perspective.

| export | |
| --- | --- |
| `pointOn(quad, u, v)` | the point at `u` along the quad's top edge and `v` down its left edge (0..1 inside; outside extends the plane) |
| `matrix(w, h, quad)` | the CSS `matrix3d` mapping `0..w × 0..h` onto the quad, origin `0 0` |
| `flat(w, h)` | the element's own box as a quad |
| `mount(el, { w, h, quad })` | lays `el` onto `quad` now |
| `travel(el, { w, h, from, to, ease }, tl, t0, dur)` | adds a tween to `tl` that carries `el` from quad `from` (default: flat) to `to`; it lies down as it travels |

Quads are `[topLeft, topRight, bottomRight, bottomLeft]` in px in the
element's own untransformed frame. Don't let GSAP transform the same element:
wrap it. Text inside a laid element is texture at that size: give it
`data-layout-ignore`.

**Measuring the quad.** Record the surface's four corners in `anchors.json`
as fractions of the image (found with OpenCV: a convex hull, then
`approxPolyDP` to four corners). The quad alone doesn't give the surface's
true proportions: work them out from its two vanishing points, with the
principal point at the image centre, and record the width/depth as `*-aspect`.
Then place things on it with `pointOn` in true proportions.

```js
import { pointOn, mount as layFlat, travel } from "./components/lay-flat/index.js";
travel($("lay"), { w, h, to: bedQuad, ease: tok("--ease-move") }, tl, T.so, dur);
```
