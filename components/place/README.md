# place

An element put down by hand: it arrives over `--place-frames` held frames from
a small offset and tilt, with a stepped ease, then holds dead still.
`mount(targets, props, tl, t0)` adds that tween to `tl` at `t0` and returns it.

| prop | default | |
| --- | --- | --- |
| `from` | `{ y: "3cqh", rotation: -2 }` | start offset; each key lands on 0 (scales on 1) |
| `frames` | `--place-frames` | held frames to arrive over |

```js
import { mount as place } from "./components/place/index.js";
place("#neg", { from: { y: "-6cqh", rotation: 3 } }, tl, T.develop);
```
