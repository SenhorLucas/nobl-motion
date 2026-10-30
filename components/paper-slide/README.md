# paper-slide

A transition: a fresh, boiling sheet slides in from the right in
`--slide-steps` held positions over `--slide-frames` frames and covers the
frame at `t0`. The scene swaps beats at `t0`; the sheet lifts away then.
`mount(container, props, tl, t0)` (container: the root) returns the sheet.
Link `components/paper-slide/style.css`.

| prop | default | |
| --- | --- | --- |
| `manifest` | (required) | boil-texture set, as for `paper-boil` |
| `ground` / `seed` | `"light"` / `2` | passed to `paper-boil` |
| `frames` / `steps` | `--slide-frames` / `--slide-steps` | |

`paperSlide(root, { manifest: paper }, tl, T.enlarge);`
