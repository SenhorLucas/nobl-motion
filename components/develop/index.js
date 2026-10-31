// develop: a print coming up in the developer tray. Reflectance comes up as
// R^k with k going 0 -> 1, so density builds out of the paper white the way a
// print does, darkest tones first. At `to` the filter is lifted, so the
// finished print shows its exact pixels (data is not styling).
//
//   import { mount as develop } from "./components/develop/index.js";
//   develop("#sheet .photo", { from: T.develop, to: T.appears, ease: tok("--ease-develop") }, tl);

const NS = "http://www.w3.org/2000/svg";
let count = 0;

// targets: the image(s) to develop. Blank (paper white) from the start of the
// timeline until `from`. Returns the filter element.
export function mount(targets, { from, to, ease }, tl) {
  const id = `develop-${++count}`;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("width", 0);
  svg.setAttribute("height", 0);
  svg.style.position = "absolute";
  svg.innerHTML = `<filter id="${id}" color-interpolation-filters="linearRGB"><feComponentTransfer>
    ${["R", "G", "B"].map((ch) => `<feFunc${ch} type="gamma" amplitude="1" exponent="0" offset="0" />`).join("")}
  </feComponentTransfer></filter>`;
  document.querySelector("[data-composition-id]").append(svg);
  const funcs = svg.querySelectorAll("feComponentTransfer > *");
  tl.fromTo(funcs, { attr: { exponent: 0 } }, { attr: { exponent: 1 }, duration: to - from, ease, immediateRender: false }, from);
  tl.set(targets, { filter: `url(#${id})` }, 0);
  tl.set(targets, { filter: "none" }, to);
  return svg.querySelector("filter");
}
