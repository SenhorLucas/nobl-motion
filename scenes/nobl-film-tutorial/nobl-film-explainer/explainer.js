// What both acts of the explainer share: the layout (one skeleton, three
// ratios), the timing (every time from the VO's words) and the builders for
// what appears in both acts. Data comes in from the acts' JSON imports;
// nothing here types a number that is data.
//
// The skeleton (revised after animatic v1, 2 Nov): two columns, the object on
// the left, the spectrum panel on the right (9:16: top / bottom). A lone
// subject sits centred (SYSTEM.md, make room).
//
// Geometry is in L, the layout unit: 1/160 of the action-safe box along the
// columns' axis (10.8 px at a 1920 long edge in every ratio). Type stays in
// cqmin (tokens), never below 2.6cqmin.

import { mount as rgbChip } from "../../../components/rgb-chip/index.js";
import { mount as spectrumPanel } from "../../../components/spectrum-panel/index.js";

// Sizes, in L.
export const SIZE = {
  object: 60, gap: 4, chart: 96, // the columns: 60 + 4 + 96 = 160
  objectV: 76, chartV: 80,       // 9:16 rows: 76 + 4 + 80 = 160
  panelH: 64,                    // the panel's height in landscape (3:2; it keeps this shape at 1:1)
  centreW: 128, centreH: 80,     // the panel alone, centred (act A): larger
  chip: 26,                      // an rgb-chip's width
  negative: 80,                  // the negative on its own, centred
  enlarger: 72,                  // the enlarger's visible height
  dyeBar: 30,                    // a dye bar's width, nm
  item: 3,                       // gap between things in one column
};

export function layout(W, H) {
  const unit = Math.min(W, H) / 100;
  const portrait = W / H < 0.8;
  const sx = 0.05 * W, sy = 0.05 * H, sw = 0.9 * W, sh = 0.9 * H;
  const L = (portrait ? sh : sw) / 160;
  const safe = { x: sx, y: sy, w: sw, h: sh };
  let object, chart, panel;
  if (portrait) {
    object = { x: sx, y: sy, w: sw, h: SIZE.objectV * L };
    chart = { x: sx, y: sy + (SIZE.objectV + SIZE.gap) * L, w: sw, h: SIZE.chartV * L };
    panel = { ...chart };
  } else {
    object = { x: sx, y: sy, w: SIZE.object * L, h: sh };
    chart = { x: sx + (SIZE.object + SIZE.gap) * L, y: sy, w: SIZE.chart * L, h: sh };
    const ph = SIZE.panelH * L;
    panel = { x: chart.x, y: sy + (sh - ph) / 2, w: chart.w, h: ph };
  }

  // The hero photo (3:2), and the print at the end: 16:9 grid columns 2-8,
  // centred vertically; 9:16 full width, a little above the middle.
  const cols = portrait ? 4 : 12, rows = portrait ? 8 : 6;
  const gx = sw / cols, gy = sh / rows;
  let hero;
  if (portrait) {
    const w = sw, h = w / 1.5;
    hero = { x: sx, y: sy + 3 * gy - h / 2, w, h };
  } else {
    const w = 7 * gx, h = w / 1.5;
    hero = { x: sx + gx, y: sy + sh / 2 - h / 2, w, h };
  }
  // The panel alone in the middle of the frame (act A, once the pixel has
  // become its spectrum).
  const cw = portrait ? sw : SIZE.centreW * L, ch = portrait ? Math.min(sh, sw) : SIZE.centreH * L;
  const panelCentre = { x: sx + (sw - cw) / 2, y: sy + (sh - ch) / 2, w: cw, h: ch };
  return { W, H, unit, L, portrait, safe, grid: { gx, gy }, slots: { object, chart, centre: safe }, panel, panelCentre, hero };
}

// Arrange items ({ w, h }) along a slot's long axis, centred in it, with a
// gap. Returns [{ x, y }] top-left corners, in order.
export function arrange(slot, items, { gap }) {
  const down = slot.h >= slot.w;
  const total = items.reduce((s, it) => s + (down ? it.h : it.w), 0) + gap * (items.length - 1);
  let pos = down ? slot.y + (slot.h - total) / 2 : slot.x + (slot.w - total) / 2;
  return items.map((it) => {
    const at = down ? { x: slot.x + (slot.w - it.w) / 2, y: pos } : { x: pos, y: slot.y + (slot.h - it.h) / 2 };
    pos += (down ? it.h : it.w) + gap;
    return at;
  });
}

// Time: every time is a word's start in the cleaned VO (data/transcript.json);
// an act starts at `offset` seconds into it, and its timeline runs from 0.
export function timing({ transcript, cues, offset = 0 }) {
  const word = (i) => transcript.words[i].start;
  const beat = Object.fromEntries(cues.beats.map((b) => [b.id, b]));
  const mark = (id, name) => {
    const i = cues.marks[id]?.[name];
    if (i === undefined) throw new Error(`explainer: no mark ${id}.${name} in cues.json`);
    return i;
  };
  return {
    word, beat, mark,
    T: (id) => word(beat[id].word) - offset,      // a beat's first word
    cue: (id) => word(beat[id].stress) - offset,  // a beat's bold word
    M: (id, name) => word(mark(id, name)) - offset,
  };
}

// The two chips share one bar scale, so before and after compare. No names
// on them (Lucas, 2 Nov): the swatch and the bars say what they are.
export function chipScale(trace) {
  return Math.max(...trace.pixel.rgb_linear, ...trace.output.rgb_linear);
}

export function chipIn(el, trace, L) {
  return rgbChip(el, { swatch: trace.meta.input.source_rgb, linear: trace.pixel.rgb_linear,
    scale: chipScale(trace), size: SIZE.chip * L });
}

export function chipOut(el, trace, L) {
  return rgbChip(el, { swatch: trace.output.rgb_display, linear: trace.output.rgb_linear,
    scale: chipScale(trace), size: SIZE.chip * L });
}

// The spectrum panel at its place (lay.panel, or `at`), empty but for the grid.
export function panel(el, lay, { trace, colours, at = lay.panel }) {
  const p = at;
  return spectrumPanel(el, { wavelengths: trace.wavelengths, colours, width: p.w, height: p.h, unit: lay.L });
}

// Curves of one layer set, keyed `${prefix}-${k}` in the engine's layer
// order, in the channel colours, unlabelled. Products of a set share one max.
const CHANNEL = ["--viz-r", "--viz-g", "--viz-b"];
export function layerCurves(sp, prefix, sets, { fill = false, shared = false } = {}) {
  const max = shared ? Math.max(...sets.flat()) : undefined;
  return sets.map((values, k) => sp.curve(`${prefix}-${k}`, values, { colour: CHANNEL[k], fill, max }));
}

// The dye each layer formed, as a bar standing where that layer absorbed
// most (its dye absorbs the same band), in the dye's computed colour. Heights
// compare within the set: the most dye reaches the top (Lucas, 2 Nov: taller).
// side: trace.neg or trace.paper.
export function dyeBars(sp, key, side, wavelengths) {
  const peak = (values) => wavelengths[values.reduce((b, v, i) => (v > values[b] ? i : b), 0)];
  const most = Math.max(...side.amounts);
  return sp.bars(key, side.amounts.map((a, k) => ({
    at: peak(side.absorbed_vs_grey[k]),
    value: a / most,
    colour: side.dye_rgb[k],
  })), { width: SIZE.dyeBar });
}

// Size a cutout so its visible box is `height` px tall; returns the image's
// w/h, its visible w/h, and the visible box's offset inside the image.
export function cutoutSize(anchor, aspect, height) {
  const [x0, y0, x1, y1] = anchor.bbox;
  const h = height / (y1 - y0), w = h * aspect;
  return { w, h, vis: { w: (x1 - x0) * w, h: height }, off: { x: x0 * w, y: y0 * h } };
}

// Where a pixel of the photo lands on screen: inside a .photo-frame put at
// `at`, whose image is `img` (w x h) behind a border of `pad`.
export const pixelAt = (pixel, at, img, pad) =>
  [at.x + pad + (pixel.x / pixel.size[0]) * img.w, at.y + pad + (pixel.y / pixel.size[1]) * img.h];

// Positions are transforms from a 0,0 box (motion animates x/y, never left/top).
export const put = (target, { x, y }, tl, t) => (tl ? tl.set(target, { x, y }, t) : gsap.set(target, { x, y }));
