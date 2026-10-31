// film-strip: a developed negative strip, generated (brand/collage/SYSTEM.md,
// desk textures): film base in the stock's computed colour, sprockets, frame
// lines and edge numbers (collage's negativeStrip), and the negative image in
// every frame, which develops in out of the base colour. Plus `card`: one
// image on its ground with a border, a single negative on film base or a
// print on white paper.
//
//   import { mount as filmStrip, developIn, card } from "./components/film-strip/index.js";
//   const { frames, images } = filmStrip(c, "strip", { frames: 5, start: 12, base, src });
//   developIn(tl, images, { from: T.pulled, to: T.finally, ease: tok("--ease-develop") });
//   card(el, { src, width, pad: 0.06, ground: base });

// c: the scene's collage (collage.setup). el: id or element with class
// "strip" (style.css). base: CSS colour of the unexposed base, computed data
// from nobl-film, never a token. src: the negative; portrait images lie
// sideways on the strip. The images start hidden (opacity 0).
export function mount(c, el, { frames = 5, start = 12, base, src, portrait = true }) {
  const host = typeof el === "string" ? document.getElementById(el) : el;
  host.style.setProperty("--frames", frames);
  if (base) host.style.background = base;
  const list = c.negativeStrip(host, { frames, start, src: null });
  const images = list.map((f) => {
    if (base) f.style.background = base;
    const im = Object.assign(document.createElement("img"), { className: portrait ? "neg" : "neg landscape", alt: "", src });
    f.insertBefore(im, f.querySelector("span"));
    return im;
  });
  return { frames: list, images };
}

// The frames come up out of the base colour one after another, left to right:
// each takes half the span, the last is up at `to`.
export function developIn(tl, images, { from, to, ease }) {
  const dur = (to - from) / 2;
  const step = images.length > 1 ? (to - from - dur) / (images.length - 1) : 0;
  return images.map((im, k) =>
    tl.fromTo(im, { opacity: 0 }, { opacity: 1, duration: dur, ease, immediateRender: false }, from + k * step));
}

// One image (2:3 portrait) on its ground, with a border of `pad` of the card's
// width: a card is (1.5 - pad) times as tall as it is wide at any size.
// el gets class "film-card" (negative) or "print-paper" (print) in the HTML.
export function card(el, { src, width, pad = 0.06, ground }) {
  el.append(Object.assign(document.createElement("img"), { className: "photo", alt: "", src }));
  Object.assign(el.style, { width: `${width}px`, padding: `${pad * width}px` });
  if (ground) el.style.background = ground;
  return el;
}

export const cardHeight = (width, pad = 0.06) => width * (1.5 - pad);
