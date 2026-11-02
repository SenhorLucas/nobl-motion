# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26", "colour-science>=0.4.6"]
# ///
"""The spectral colour strip under the spectrum panel's x axis.

One sRGB colour per wavelength on the engine's grid (read from
data/trace.json), so the strip says "blue on the left, red on the right"
without a number. Computed, not picked:

1. CIE 1931 2° colour matching functions at the wavelength -> XYZ.
2. XYZ -> linear sRGB (the sRGB matrix; D65 white is R = G = B).
3. Out of gamut (every pure spectral colour is): add white until no channel
   is negative, the smallest move toward the white point, which keeps the hue.
4. Normalise to a peak channel of 1 (the hue at full brightness).
5. Darken towards the ends where the eye barely sees: brightness
   sqrt(min(1, V / TAPER)), V the luminous efficiency (Y) relative to its peak.
   Display scaling, so the strip fades out at 380 and 780 nm as a spectrum
   does instead of ending in bright violet and red.
6. sRGB encode.

    uv run scenes/nobl-film-tutorial/nobl-film-explainer/prepare/spectrum_strip.py

Writes data/spectrum_strip.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import colour
import numpy as np

SCENE = Path(__file__).resolve().parents[1]
TAPER = 0.1  # V below this fraction of its peak starts to darken


def main() -> None:
    wavelengths = np.array(json.loads((SCENE / "data/trace.json").read_text())["wavelengths"])
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    xyz = np.array([cmfs[w] for w in wavelengths])
    m = colour.RGB_COLOURSPACES["sRGB"].matrix_XYZ_to_RGB
    rgb = xyz @ m.T
    rgb = rgb - np.minimum(rgb.min(axis=1, keepdims=True), 0.0)
    rgb = rgb / rgb.max(axis=1, keepdims=True)
    v = xyz[:, 1] / xyz[:, 1].max()
    rgb = rgb * np.sqrt(np.minimum(1.0, v / TAPER))[:, None]
    encoded = colour.cctf_encoding(np.clip(rgb, 0.0, 1.0), function="sRGB")
    out = {
        "about": "Made by prepare/spectrum_strip.py: the display colour of each wavelength, for the strip under "
                 "the spectrum panel. Method in that file's docstring.",
        "wavelengths": wavelengths.tolist(),
        "rgb": np.round(encoded, 5).tolist(),
        "observer": "CIE 1931 2 Degree Standard Observer",
        "taper": TAPER,
    }
    (SCENE / "data/spectrum_strip.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(wavelengths)} wavelengths, {wavelengths[0]:g}-{wavelengths[-1]:g} nm; wrote data/spectrum_strip.json")


if __name__ == "__main__":
    main()
