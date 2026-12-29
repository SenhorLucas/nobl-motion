"""Build the cached arrays the Texture/Clarity renderers read, from data/ and your Lightroom exports.

    python scenes/lightroom-sliders/prepare.py

Needs the mondrian exports in <LR_EXPORTS>/clarity-2/ (F-mondrian_texture+100.tif, F-mondrian_clarity+100.tif,
F-mondrian_clarity-100.tif). Writes to the renders cache (gitignored).
"""
import os

import cv2
import numpy as np
import tifffile

from settings import CACHE, DATA, EXPORTS

g8 = lambda a: a[..., 1].astype(np.float32) / 257       # green channel of a 16-bit export, on a 0-255 scale
O = cv2.imread(os.path.join(DATA, 'mondrian_original_g16.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 257
np.save(os.path.join(CACHE, 'mond_o.npy'), O)
np.save(os.path.join(CACHE, 'orig936.npy'), cv2.resize(O, (936, 936), interpolation=cv2.INTER_AREA))
for key, name in [('tex', 'texture+100'), ('cpos', 'clarity+100'), ('cneg', 'clarity-100')]:
    np.save(os.path.join(CACHE, f'mond_{key}.npy'), g8(tifffile.imread(os.path.join(EXPORTS, 'clarity-2', f'F-mondrian_{name}.tif'))))
maps = np.load(os.path.join(DATA, 'wrap_maps.npz'))
for key in maps.files:
    np.save(os.path.join(CACHE, f'map_{key}.npy'), maps[key].astype(np.float32))
print('cache ready:', CACHE)
