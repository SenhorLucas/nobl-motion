// place: an element put down by hand. It arrives over --place-frames held
// frames (a stepped ease, never a smooth tween) from a small offset and tilt,
// then is dead still. The collage system's only entrance (brand/collage/SYSTEM.md).
//
//   import { mount as place } from "./components/place/index.js";
//   place("#neg", { from: { y: "-6cqh", rotation: 3 } }, tl, T.develop);

function frameCount(root, frames) {
  if (frames) return frames;
  const n = Number(getComputedStyle(root).getPropertyValue("--place-frames").trim());
  if (!n) throw new Error("place: missing token --place-frames in brand/tokens.css");
  return n;
}

// targets: element(s) or selector. Each `from` property lands on its rest
// value (0, or 1 for scales). Returns the tween.
export function mount(targets, { from = { y: "3cqh", rotation: -2 }, frames } = {}, tl, t0 = 0) {
  const root = document.querySelector("[data-composition-id]");
  const fps = Number(root.dataset.fps) || 24;
  const n = frameCount(root, frames);
  const rest = Object.fromEntries(Object.keys(from).map((k) => [k, k.startsWith("scale") ? 1 : 0]));
  return tl.fromTo(targets, { ...from, opacity: 0 }, { ...rest, opacity: 1, duration: n / fps, ease: `steps(${n})` }, t0);
}
