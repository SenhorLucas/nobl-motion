// paper-slide: a fresh sheet of paper slides in from the right and covers the
// frame, landing at t0: the cut. At t0 the scene swaps what is under it and
// the sheet is lifted away, so the new beat starts on clean paper. The sheet
// boils like the ground (components/paper-boil.js); it moves in
// --slide-steps held positions over --slide-frames frames, never smoothly.
//
//   import { mount as paperSlide } from "./components/paper-slide/index.js";
//   paperSlide(root, { manifest: paper }, tl, T.enlarge);

import { paperBoil } from "../paper-boil.js";

function token(css, name) {
  const v = Number(css.getPropertyValue(name).trim());
  if (!v) throw new Error(`paper-slide: missing token ${name} in brand/tokens.css`);
  return v;
}

// container: the composition root (the sheet covers all of it). Returns the sheet.
export function mount(container, { manifest, ground = "light", seed = 2, frames, steps } = {}, tl, t0 = 0) {
  const root = container.closest("[data-composition-id]");
  const fps = Number(root.dataset.fps) || 24;
  const css = getComputedStyle(root);
  const n = frames ?? token(css, "--slide-frames");
  const k = steps ?? token(css, "--slide-steps");

  const sheet = document.createElement("div");
  sheet.className = "paper-slide";
  container.append(sheet);
  paperBoil(sheet, { manifest, ground, seed });

  tl.fromTo(sheet, { x: "105%" }, { x: "0%", duration: n / fps, ease: `steps(${k})` }, t0 - n / fps);
  tl.set(sheet, { x: "105%" }, t0);
  return sheet;
}
