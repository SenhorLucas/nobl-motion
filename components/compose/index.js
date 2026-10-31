// compose: where things go, by the make-room rule (brand/collage/SYSTEM.md,
// Motion): a lone subject sits centred; two split the frame into halves, each
// centred on its half. Cutouts are placed by what can be seen, their measured
// `bbox` in assets/images/anchors.json, never by the image file's canvas.
//
//   import { fitCutout, regions, boxAt } from "./components/compose/index.js";
//   const r = regions(W, H);                       // { centre, left, right }
//   const fit = fitCutout(el, { aspect, bbox, height: 74 * unit, at: r.centre });
//   gsap.set(el, { transformOrigin: fit.origin }); // scale about what is seen

// Size and place a cutout so its visible box (bbox [x0, y0, x1, y1] as
// fractions of the image) is `height` px tall with its centre at `at`.
// aspect: the image's width / height. Sets el's height, left and top (its
// width follows from CSS aspect-ratio). Returns the box and the visible
// centre as a transform origin.
export function fitCutout(el, { aspect, bbox: [x0, y0, x1, y1], height, at: [x, y] }) {
  const h = height / (y1 - y0);
  const w = h * aspect;
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const left = x - cx * w, top = y - cy * h;
  Object.assign(el.style, { height: `${h}px`, left: `${left}px`, top: `${top}px` });
  return { w, h, left, top, centre: [x, y], origin: `${cx * 100}% ${cy * 100}%` };
}

// The centres of the frame and of its halves, between `top` and `bottom`
// (default: the whole height).
export function regions(W, H, { top = 0, bottom = H } = {}) {
  const y = (top + bottom) / 2;
  return { centre: [W / 2, y], left: [W / 4, y], right: [(3 * W) / 4, y] };
}

// The left/top that centre a w x h box on a point.
export const boxAt = ([x, y], w, h) => ({ left: x - w / 2, top: y - h / 2 });
