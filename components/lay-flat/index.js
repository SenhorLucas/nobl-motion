// lay-flat: an element lying flat on a surface seen in perspective in a photo
// (a strip on a copy stand's light bed, paper on an enlarger's baseboard).
// The surface is a quad of four measured corners (anchors.json); the element's
// rectangle is mapped onto it with a projective CSS matrix3d, so it shares the
// photo's perspective. `travel` moves it there from another quad (usually its
// own flat box) on one tween: the corners travel and it lies down as it goes.
//
//   import { pointOn, mount as layFlat, travel } from "./components/lay-flat/index.js";
//   layFlat(el, { w, h, quad });                                 // static
//   travel(el, { w, h, from, to, ease }, tl, t0, dur);           // tweened
//
// Quads are [topLeft, topRight, bottomRight, bottomLeft] in px, in the
// element's own untransformed frame (its layout box's top-left is 0,0).

// The projective map from the unit square onto a quad (Heckbert): returns
// [a, b, c, d, e, f, g, h] with x = (a u + b v + c) / (g u + h v + 1), y alike.
function squareToQuad([[x0, y0], [x1, y1], [x2, y2], [x3, y3]]) {
  const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3;
  const dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3;
  const den = dx1 * dy2 - dx2 * dy1;
  const g = (dx3 * dy2 - dx2 * dy3) / den;
  const h = (dx1 * dy3 - dx3 * dy1) / den;
  return [x1 - x0 + g * x1, x3 - x0 + h * x3, x0, y1 - y0 + g * y1, y3 - y0 + h * y3, y0, g, h];
}

// The point at (u, v) of a quad, u along its top edge and v down its left
// edge, both 0..1 inside it; values outside extend the same plane.
export function pointOn(quad, u, v) {
  const [a, b, c, d, e, f, g, h] = squareToQuad(quad);
  const z = g * u + h * v + 1;
  return [(a * u + b * v + c) / z, (d * u + e * v + f) / z];
}

// CSS matrix3d that maps the rectangle 0..w x 0..h onto the quad (origin 0 0).
export function matrix(w, h, quad) {
  const [a, b, c, d, e, f, g, k] = squareToQuad(quad);
  const m = [a / w, d / w, 0, g / w, b / h, e / h, 0, k / h, 0, 0, 1, 0, c, f, 0, 1];
  return `matrix3d(${m.map((v) => +v.toFixed(9)).join(", ")})`;
}

const lerp = (p, q, t) => p.map(([x, y], i) => [x + (q[i][0] - x) * t, y + (q[i][1] - y) * t]);

// The element's own box as a quad: lying flat, untransformed.
export const flat = (w, h) => [[0, 0], [w, 0], [w, h], [0, h]];

// Lay el onto quad now (not on a timeline).
export function mount(el, { w, h, quad }) {
  el.style.transformOrigin = "0 0";
  el.style.transform = matrix(w, h, quad);
}

// Add to tl at t0 a tween of dur seconds that carries el from quad `from` to
// quad `to`. Returns the tween.
export function travel(el, { w, h, from = flat(w, h), to, ease }, tl, t0, dur) {
  el.style.transformOrigin = "0 0";
  const p = { t: 0 };
  const apply = () => { el.style.transform = matrix(w, h, lerp(from, to, p.t)); };
  return tl.fromTo(p, { t: 0 }, { t: 1, duration: dur, ease, immediateRender: false, onUpdate: apply }, t0);
}
