// spectrum-panel: one chart of light against wavelength that stays put while
// what it shows changes (nobl-film-explainer). The honest ground
// (--viz-ground), a grid, and on it:
//
// - curves on the shared wavelength grid, one point per sample, so any two
//   can be morphed point to point. A light curve can be filled with each
//   wavelength's own colour (`spectral`): that fill is the axis, blue on the
//   left, red on the right, no numbers.
// - bars: an amount per layer, standing at a wavelength, in a computed colour
//   (dye formed, drawn where that dye absorbs). No labels.
//
//   import { mount as spectrumPanel } from "./components/spectrum-panel/index.js";
//   const panel = spectrumPanel(el, { wavelengths, colours, width, height, unit });
//   panel.curve("light", trace.scene_spectrum, { colour: "--viz-ink", label: "LIGHT", spectral: true });
//   panel.bars("dyes", [{ at: 550, value: 0.37, colour: [r, g, b] }, ...], { width: 30 });
//   panel.dim("light", tl, t, dur);   // an input drops back to --viz-grid-strong, label and fill gone
//   panel.reveal("light", tl, t, dur, ease);   // drawn in left to right
//   panel.morph("prod-1", panel.curves["sens-1"].points, tl, t, dur, ease);   // grows out of another shape
//   panel.grow("dyes", tl, t, dur, ease);      // bars rise from the floor
//
// Each curve is scaled to the plot by its own maximum unless `max` is given
// (pass one max to a set that must compare). Values stay physical in the
// data; only this scaling is display. colours: { wavelengths, rgb } (display
// sRGB 0..1 per wavelength, computed: data/spectrum_strip.json).

const NS = "http://www.w3.org/2000/svg";
let count = 0;

export function mount(el, { wavelengths, colours, width, height, unit }) {
  const host = typeof el === "string" ? document.getElementById(el) : el;
  host.classList.add("spectrum-panel");
  Object.assign(host.style, { width: `${width}px`, height: `${height}px` });
  const inner = 3 * unit; // margin around the plot
  const pw = width - 2 * inner, ph = height - 2 * inner;
  const head = 0.16; // top share of the plot kept free for labels
  const id = `sp-${++count}`;

  host.innerHTML = `<svg class="sp-plot" width="${pw}" height="${ph}" viewBox="0 0 ${pw} ${ph}" style="left:${inner}px;top:${inner}px"></svg>`;
  const svg = host.querySelector(".sp-plot");
  const w0 = wavelengths[0], w1 = wavelengths[wavelengths.length - 1];
  const x = (w) => ((w - w0) / (w1 - w0)) * pw;

  // The spectral fill: each wavelength's colour, as computed.
  const defs = document.createElementNS(NS, "defs");
  defs.innerHTML = `<linearGradient id="${id}-spectrum" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="${pw}" y2="0">${
    colours.rgb.map((c, k) => `<stop offset="${x(colours.wavelengths[k]) / pw}" stop-color="rgb(${c.map((v) => Math.round(v * 255)).join(",")})" />`).join("")
  }</linearGradient>`;
  svg.append(defs);

  // Grid: verticals every 50 nm, four horizontals. No values on either.
  const grid = document.createElementNS(NS, "g");
  grid.setAttribute("class", "sp-grid");
  for (let w = Math.ceil(w0 / 50) * 50; w <= w1; w += 50) line(grid, x(w), 0, x(w), ph);
  for (let k = 0; k <= 4; k++) line(grid, 0, (ph * k) / 4, pw, (ph * k) / 4);
  svg.append(grid);

  const top = head * ph;
  const points = (values, max = Math.max(...values)) =>
    values.map((v, k) => [x(wavelengths[k]), ph - (Math.max(0, v) / max) * (ph - top)]);
  const d = (pts, closed) => {
    const path = pts.map(([px, py], k) => `${k ? "L" : "M"}${px.toFixed(2)},${py.toFixed(2)}`).join("");
    return closed ? `${path}L${pts[pts.length - 1][0].toFixed(2)},${ph}L${pts[0][0].toFixed(2)},${ph}Z` : path;
  };

  const curves = {};
  const barGroups = [];
  function curve(key, values, { colour, label, max, fill = false, spectral = false, labelAt } = {}) {
    if (curves[key]) throw new Error(`spectrum-panel: curve ${key} exists`);
    const pts = points(values, max);
    let area = null;
    if (fill || spectral) {
      // The area under the curve, its own element so it can go while the line stays.
      area = document.createElementNS(NS, "path");
      area.setAttribute("class", spectral ? "sp-area sp-spectral" : "sp-area");
      area.setAttribute("d", d(pts, true));
      if (spectral) area.style.fill = `url(#${id}-spectrum)`; // inline: the stylesheet's fill would win over an attribute
      else area.style.setProperty("--c", `var(${colour})`);
      svg.append(area);
    }
    const path = document.createElementNS(NS, "path");
    path.setAttribute("class", "sp-curve");
    path.setAttribute("d", d(pts, false));
    path.style.setProperty("--c", `var(${colour})`);
    svg.append(path);
    barGroups.forEach((g) => svg.append(g)); // keep bars on top
    let tag = null;
    if (label) {
      // On the mark, at the curve's peak (or at a given wavelength), just above it.
      const k = labelAt === undefined ? pts.reduce((b, p, i) => (p[1] < pts[b][1] ? i : b), 0) : wavelengths.indexOf(labelAt);
      tag = document.createElement("span");
      tag.className = "sp-label";
      tag.textContent = label;
      tag.style.setProperty("--c", `var(${colour})`);
      host.append(tag);
      const lw = tag.offsetWidth, lh = tag.offsetHeight;
      const lx = Math.min(Math.max(inner + pts[k][0] - lw / 2, inner), inner + pw - lw);
      const ly = Math.max(inner + pts[k][1] - lh - 0.6 * unit, 0);
      Object.assign(tag.style, { left: `${lx}px`, top: `${ly}px` });
    }
    curves[key] = { path, area, label: tag, points: pts, els: [area, path, tag].filter(Boolean) };
    if (tag) Object.assign(curves[key], { lx: parseFloat(tag.style.left), ly: parseFloat(tag.style.top), lw: tag.offsetWidth, lh: tag.offsetHeight });
    return curves[key];
  }

  // Bars standing on the plot's floor: value 0..1 of the plot's height (below
  // the label band), centred on a wavelength, `width` nm wide. They paint
  // above every curve, whenever they are made.
  function bars(key, items, { width: nm = 30 } = {}) {
    if (curves[key]) throw new Error(`spectrum-panel: ${key} exists`);
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "sp-bars");
    const bw = (nm / (w1 - w0)) * pw;
    const rects = items.map(({ at, value, colour }) => {
      const h = Math.min(1, Math.max(0, value)) * (ph - top);
      const r = document.createElementNS(NS, "rect");
      Object.entries({ x: x(at) - bw / 2, y: ph - h, width: bw, height: h }).forEach(([k, v]) => r.setAttribute(k, v));
      r.setAttribute("fill", `rgb(${colour.map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255)).join(",")})`);
      g.append(r);
      return r;
    });
    svg.append(g);
    barGroups.push(g);
    curves[key] = { group: g, rects, els: [g] };
    return curves[key];
  }

  // Labels of curves shown together must not overlap: push them apart
  // sideways, in order, keeping each as near its peak as the others allow.
  function separate(list) {
    const ls = list.filter((k) => k.label).sort((a, b) => a.lx - b.lx);
    const g = 1.2 * unit, lo = inner, hi = inner + pw;
    const hits = (a, b) => a.ly < b.ly + b.lh && b.ly < a.ly + a.lh;
    for (let i = 1; i < ls.length; i++) {
      for (let j = 0; j < i; j++) if (hits(ls[i], ls[j])) ls[i].lx = Math.max(ls[i].lx, ls[j].lx + ls[j].lw + g);
    }
    const over = ls.length ? ls[ls.length - 1].lx + ls[ls.length - 1].lw - hi : 0;
    if (over > 0) ls.forEach((k) => { k.lx -= over; });
    for (let i = ls.length - 2; i >= 0; i--) {
      for (let j = i + 1; j < ls.length; j++) if (hits(ls[i], ls[j])) ls[i].lx = Math.min(ls[i].lx, ls[j].lx - ls[i].lw - g);
    }
    ls.forEach((k) => { k.lx = Math.max(lo, k.lx); k.label.style.left = `${k.lx}px`; });
  }

  // An input once its product is shown: the line to --viz-grid-strong, its
  // fill and label gone, over `dur` (0: a cut). With a timeline, at t; without, now.
  function dim(key, tl, t, dur = 0) {
    const c = curves[key];
    if (!c) throw new Error(`spectrum-panel: no curve ${key}`);
    const strong = getComputedStyle(host).getPropertyValue("--viz-grid-strong").trim();
    const gone = c.path ? [c.area, c.label].filter(Boolean) : c.els;
    if (!tl) {
      if (c.path) c.path.style.stroke = strong;
      gone.forEach((e) => { e.style.opacity = 0; });
      return;
    }
    if (c.path) tl.to(c.path, { stroke: strong, duration: dur, immediateRender: false }, t);
    if (gone.length) tl.to(gone, { opacity: 0, duration: dur, immediateRender: false }, t);
  }

  // ---------- Motion (all on the caller's timeline) ----------
  const shapes = (c) => [c.path, c.area].filter(Boolean);
  const setShape = (c, pts) => {
    c.path.setAttribute("d", d(pts, false));
    if (c.area) c.area.setAttribute("d", d(pts, true));
  };
  const lerp = (a, b, k) => a.map(([x0, y0], i) => [x0 + (b[i][0] - x0) * k, y0 + (b[i][1] - y0) * k]);

  // Draw a curve in left to right (its fill with it), then put its label down.
  // Returns when it is done.
  function reveal(key, tl, t, dur, ease) {
    const c = curves[key];
    const cp = document.createElementNS(NS, "clipPath");
    cp.id = `${id}-clip-${key}`;
    const r = document.createElementNS(NS, "rect");
    Object.entries({ x: -unit, y: -ph, width: 0, height: 3 * ph }).forEach(([k, v]) => r.setAttribute(k, v));
    cp.append(r);
    defs.append(cp);
    shapes(c).forEach((e) => e.setAttribute("clip-path", `url(#${cp.id})`));
    tl.set(shapes(c), { opacity: 1 }, t);
    tl.fromTo(r, { attr: { width: 0 } }, { attr: { width: pw + 2 * unit }, duration: dur, ease, immediateRender: false }, t);
    if (c.label) tl.set(c.label, { opacity: 1 }, t + dur);
    return t + dur;
  }

  // A curve grows out of another shape (point arrays, from points() or
  // another curve's .points) into its own, point to point on the shared grid.
  function morph(key, from, tl, t, dur, ease) {
    const c = curves[key];
    const p = { k: 0 };
    tl.set(shapes(c), { opacity: 1 }, t);
    tl.fromTo(p, { k: 0 }, { k: 1, duration: dur, ease, immediateRender: false, onUpdate: () => setShape(c, lerp(from, c.points, p.k)) }, t);
    if (c.label) tl.set(c.label, { opacity: 1 }, t + dur);
    return t + dur;
  }

  // Bars rise from the floor.
  function grow(key, tl, t, dur, ease) {
    const c = curves[key];
    tl.set(c.group, { opacity: 1 }, t);
    tl.fromTo(c.rects, { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, transformOrigin: "50% 100%", duration: dur, ease, immediateRender: false }, t);
    return t + dur;
  }

  return { el: host, svg, curve, bars, curves, dim, reveal, morph, grow, separate, points, d, x, plot: { x: inner, y: inner, w: pw, h: ph } };
}

function line(g, x1, y1, x2, y2) {
  const l = document.createElementNS(NS, "line");
  Object.entries({ x1, y1, x2, y2 }).forEach(([k, v]) => l.setAttribute(k, v));
  g.append(l);
}
