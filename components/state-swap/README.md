# state-swap

One object in several states that share one box: photos from the same tripod
position on the same canvas (a camera's door open, half open, closed), or a
drawn screen's negative and positive. A swap is a state change, not a cut:
visibility only, on twos, no fade, no movement. Stack the states with
`inset: 0` in one box; hide all but the first before the timeline.

`mount(states, { card, fps }, tl)` → `{ at(name, t), sequence(names, t), flip(name, t) }`;
each returns the time its last swap lands. `twos(t)` rounds to an even frame.

| prop | default | |
| --- | --- | --- |
| `states` | — | `{ name: selector }` |
| `card` | — | the box holding them; needed by `flip` (half width, other side, full width, on twos) |
| `fps` | root's `data-fps` | |

```js
const cam = stateSwap({ open: "#cam-open", closed: "#cam-closed", front: "#cam-front" }, { card: "#cam" }, tl);
cam.sequence(["semi", "closed"], T.close); cam.flip("front", T.now);
```
