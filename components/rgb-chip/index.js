// rgb-chip: one colour as data. A swatch of the colour itself next to a mini
// bar chart of its linear R, G and B, on the honest ground (--viz-ground), with
// the chip's name under it. No axis, no numbers: the bars' heights carry the
// value (qualitative presentation, nobl-film-explainer spec).
//
//   import { mount as rgbChip } from "./components/rgb-chip/index.js";
//   const chip = rgbChip(el, { swatch: trace.output.rgb_display, linear: trace.output.rgb_linear,
//                              scale: 0.17, name: "Print", size: 20 * L });
//   chip.bars  // the three bar elements, for growing them later (scaleY from 0)
//
// swatch: display-encoded sRGB 0..1, shown exactly (data is not styling).
// linear: the same colour in linear light; a bar's height is linear / scale,
// so chips meant to be compared share one `scale`. size: the chip's width in
// px; the swatch and the chart are each about 40 % of it.

export function mount(el, { swatch, linear, scale, name, size }) {
  if (!(scale > 0)) throw new Error("rgb-chip: scale must be positive (share it between chips that are compared)");
  const host = typeof el === "string" ? document.getElementById(el) : el;
  host.classList.add("rgb-chip");
  host.style.setProperty("--chip", `${size}px`);
  const rgb = swatch.map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255));
  host.innerHTML = `<div class="rgb-chip-body">
    <div class="rgb-chip-swatch" style="background: rgb(${rgb.join(", ")})"></div>
    <div class="rgb-chip-chart">${["r", "g", "b"].map((c) => `<i class="bar ${c}"></i>`).join("")}</div>
  </div>${name ? '<span class="rgb-chip-name"></span>' : ""}`;
  if (name) host.querySelector(".rgb-chip-name").textContent = name;
  const bars = [...host.querySelectorAll(".bar")];
  bars.forEach((b, k) => { b.style.height = `${Math.min(1, linear[k] / scale) * 100}%`; });
  return { el: host, bars, swatch: host.querySelector(".rgb-chip-swatch") };
}
