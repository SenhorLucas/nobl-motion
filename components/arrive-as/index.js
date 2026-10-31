// arrive-as: an object that travels into a photo lands exactly the size, place
// and angle of where it sits in the next photo (the roll in the camera's
// cassette chamber, a negative in the enlarger's carrier), so the swap to that
// photo on arrival doesn't jump. Both poses are measured, never eyed: they
// are features in assets/images/anchors.json.
//
//   import { pose, featurePose, mount as arrive } from "./components/arrive-as/index.js";
//   const into = pose(featurePose(box, beside.roll, beside["roll-width"], beside["roll-rotation"]),
//                     featurePose(box, inside.cassette, inside["cassette-width"], inside["cassette-rotation"]));
//   arrive("#roll", { to: into, ease }, tl, t0, t1);   // then swap state at t1

// A pose in px: { at: [x, y] centre, width, rotation (deg) }.
// featurePose: a feature measured as fractions of an image laid in `box`
// ({ x, y, w, h } in px): its centre, its width as a fraction of the image's.
export function featurePose(box, [fx, fy], fwidth, rotation = 0) {
  return { at: [box.x + fx * box.w, box.y + fy * box.h], width: fwidth * box.w, rotation };
}

// The transform that carries an element resting at pose `from` to pose `to`
// (scale about the element's centre, its default transform origin).
export function pose(from, to) {
  return {
    x: to.at[0] - from.at[0],
    y: to.at[1] - from.at[1],
    rotation: (to.rotation ?? 0) - (from.rotation ?? 0),
    scale: to.width / from.width,
  };
}

const REST = { x: 0, y: 0, rotation: 0, scale: 1 };

// Adds the travel to tl over [t0, t1]: from `from` (default: at rest) to `to`.
// Swap the destination photo in at t1 (state-swap) and hide the traveller.
export function mount(targets, { from = REST, to, ease }, tl, t0, t1) {
  return tl.fromTo(targets, { ...from }, { ...to, duration: t1 - t0, ease, immediateRender: false }, t0);
}
