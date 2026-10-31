// state-swap: one object in several states, photographed from the same tripod
// position on the same canvas (a camera's door open, half open, closed), or
// drawn in the same box (a screen's negative and positive). All states share
// one box; a swap is a state change, not a cut: visibility only, on twos, no
// fade and no movement. `flip` turns the object round like a card.
//
//   import { mount as stateSwap, twos } from "./components/state-swap/index.js";
//   const cam = stateSwap({ open: "#cam-open", closed: "#cam-closed", front: "#cam-front" }, { card: "#cam" }, tl);
//   cam.at("closed", twos(t));            // one swap, exactly at t
//   cam.sequence(["semi", "closed"], t);  // on twos from t, two frames apart
//   cam.flip("front", t);                 // half width, other side, full width

const fpsOf = () => Number(document.querySelector("[data-composition-id]").dataset.fps) || 24;

// t moved to the nearest even frame: the beat stop motion is animated on.
export function twos(t, fps = fpsOf()) {
  return (Math.round((t * fps) / 2) * 2) / fps;
}

// states: { name: selector or element }. card: the element that holds them
// all (needed for flip; scaled about its own transform origin). Returns
// { at, sequence, flip }, each returning the time its last swap lands.
export function mount(states, { card, fps = fpsOf() } = {}, tl) {
  const all = Object.values(states);
  const frame = 1 / fps;
  const need = (name) => {
    if (!(name in states)) throw new Error(`state-swap: no state "${name}"`);
    return states[name];
  };
  const at = (name, t) => {
    tl.set(all, { opacity: 0 }, t);
    tl.set(need(name), { opacity: 1 }, t);
    return t;
  };
  const sequence = (names, t) => {
    const t0 = twos(t, fps);
    names.forEach((n, k) => at(n, t0 + 2 * k * frame));
    return t0 + 2 * (names.length - 1) * frame;
  };
  // Never edge-on, which would be an empty frame: half width, then the other
  // side at half width, then full, two frames each.
  const flip = (name, t) => {
    if (!card) throw new Error("state-swap: flip needs a card");
    const t0 = twos(t, fps);
    tl.set(card, { scaleX: 0.5 }, t0);
    at(name, t0 + 2 * frame);
    tl.set(card, { scaleX: 1 }, t0 + 4 * frame);
    return t0 + 4 * frame;
  };
  return { at, sequence, flip };
}
