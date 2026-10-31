# arrive-as

An object that travels into a photo and lands exactly the size, place and
angle of where it sits in the next photo (a roll into the camera's cassette
chamber, a negative into the enlarger's carrier). On arrival the scene swaps
to that photo (`state-swap`) and hides the traveller: no jump. Both poses are
measured features in `assets/images/anchors.json`, never eyed.

| export | |
| --- | --- |
| `featurePose(box, [fx, fy], fwidth, rotation)` | a feature's pose in px, from fractions of an image laid in `box` |
| `pose(from, to)` | the `{ x, y, rotation, scale }` that carries an element at `from` to `to` |
| `mount(targets, { from, to, ease }, tl, t0, t1)` | the travel, `from` defaulting to rest |

```js
const into = pose(featurePose(a1, beside.roll, beside["roll-width"]), featurePose(a1, inside.cassette, inside["cassette-width"]));
arrive("#roll", { to: into, ease }, tl, T.into, T.camera); cam.at("loaded", T.camera);
```
