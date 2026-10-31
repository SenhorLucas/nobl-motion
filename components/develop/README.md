# develop

A print coming up in the developer tray: reflectance comes up as R^k, k going
0 → 1, so density builds out of the paper white the way a real print does. At
`to` the filter is lifted, so the finished print shows its exact pixels. The
proposed develop-in signature (`brand/signatures.md`). A negative on a strip
comes up out of its base colour instead (`film-strip`'s `developIn`).

`mount(targets, { from, to, ease }, tl)`: blank from 0 until `from`, fully up
at `to`. Returns the SVG filter it made.

```js
import { mount as develop } from "./components/develop/index.js";
develop("#sheet .photo", { from: mark("print", "develop"), to: stress("print"), ease: tok("--ease-develop") }, tl);
```
