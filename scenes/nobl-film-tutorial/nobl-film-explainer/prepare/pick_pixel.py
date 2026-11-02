# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=1.26", "pillow>=10"]
# ///
"""Pick the explainer's green pixel from adobe-color.jpg, deterministically.

Rules (spec.md, "The pixel"): inside the middle 30 % of width and height,
every value is a 5x5 patch mean, so noise doesn't decide. A candidate is
green by a clear margin, mid-tone, and flat (the patch doesn't straddle a
grass blade's edge, so its mean is a colour that is really there). One
candidate is drawn with a fixed seed. Values are the sRGB code values the
Nobl Film sRGB LUT would see, in [0, 1].

    uv run scenes/nobl-film-tutorial/nobl-film-explainer/prepare/pick_pixel.py [--seed 7] [--crop out.png]

Writes data/pixel.json; with --crop, also a marked crop for review.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SCENE = Path(__file__).resolve().parents[1]
REPO = SCENE.parents[2]
SOURCE = REPO / "assets/images/explainer/adobe-color.jpg"
#: The same photo through Portra 400 x Supra Endura, for checking the trace's final colour.
OUTPUT = REPO / "assets/images/explainer/portra400-supra_endura.jpg"

CRITERIA = {
    "box": 0.30,           # middle fraction of width and height
    "patch": 5,            # patch side, pixels; all values are patch means
    "green_margin": 0.10,  # G - max(R, B), code values
    "g_range": [0.30, 0.80],    # mid-tone: G inside this
    "channel_range": [0.04, 0.92],  # nothing near black or clipped
    "max_patch_std": 0.02,  # flatness: largest per-channel std in the patch
}


def box_mean(a: np.ndarray, k: int) -> np.ndarray:
    """Mean over k x k windows; output[i, j] is centred on input[i + k//2, j + k//2]."""
    c = np.pad(a, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def pick(seed: int) -> dict:
    img = np.asarray(Image.open(SOURCE).convert("RGB"), dtype=np.float64) / 255.0
    h, w, _ = img.shape
    c = CRITERIA
    x0, x1 = round(w * (0.5 - c["box"] / 2)), round(w * (0.5 + c["box"] / 2))
    y0, y1 = round(h * (0.5 - c["box"] / 2)), round(h * (0.5 + c["box"] / 2))
    k, r = c["patch"], c["patch"] // 2

    region = img[y0:y1, x0:x1]
    mean = box_mean(region, k)
    std = np.sqrt(np.maximum(box_mean(region**2, k) - mean**2, 0)).max(-1)
    R, G, B = mean[..., 0], mean[..., 1], mean[..., 2]
    ok = (
        (G - np.maximum(R, B) >= c["green_margin"])
        & (G >= c["g_range"][0]) & (G <= c["g_range"][1])
        & (mean.min(-1) >= c["channel_range"][0]) & (mean.max(-1) <= c["channel_range"][1])
        & (std <= c["max_patch_std"])
    )
    ys, xs = np.nonzero(ok)  # row-major, so the order is fixed
    if len(ys) == 0:
        raise SystemExit("no candidates; loosen CRITERIA")
    i = int(np.random.default_rng(seed).integers(len(ys)))
    my, mx = ys[i], xs[i]
    rgb = mean[my, mx]
    out = np.asarray(Image.open(OUTPUT).convert("RGB"), dtype=np.float64) / 255.0
    if out.shape != img.shape:
        raise SystemExit(f"{OUTPUT.name} is {out.shape[1]}x{out.shape[0]}, {SOURCE.name} is {w}x{h}")
    y, x = y0 + my, x0 + mx  # patch corner
    out_rgb = out[y:y + k, x:x + k].reshape(-1, 3).mean(0)
    return {
        "about": "The explainer's worked-example pixel, picked by prepare/pick_pixel.py. "
                 "rgb is the 5x5 patch mean of sRGB code values in [0, 1] (what the sRGB LUT sees). "
                 "x, y are the patch centre in the source's pixel grid. output_rgb is the same patch in output_source.",
        "source": str(SOURCE.relative_to(REPO)),
        "size": [w, h],
        "x": int(x0 + mx + r),
        "y": int(y0 + my + r),
        "rgb": [round(float(v), 6) for v in rgb],
        "rgb_8bit": [round(float(v) * 255, 2) for v in rgb],
        "patch_std": round(float(std[my, mx]), 5),
        "output_source": str(OUTPUT.relative_to(REPO)),
        "output_rgb": [round(float(v), 6) for v in out_rgb],
        "seed": seed,
        "candidates": int(len(ys)),
        "criteria": CRITERIA,
    }


def crop(p: dict, out: Path) -> None:
    img = Image.open(REPO / p["source"]).convert("RGB")
    x, y = p["x"], p["y"]
    # Context: whole frame with the box and a marker.
    full = img.copy()
    d = ImageDraw.Draw(full)
    w, h = full.size
    b = CRITERIA["box"]
    d.rectangle([w * (0.5 - b / 2), h * (0.5 - b / 2), w * (0.5 + b / 2), h * (0.5 + b / 2)], outline=(255, 255, 255), width=3)
    d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=(255, 0, 255), width=6)
    full = full.resize((w // 2, h // 2), Image.LANCZOS)
    # Detail: 160 px around the pixel, 4x nearest, patch outlined.
    s = 80
    det = img.crop((x - s, y - s, x + s, y + s)).resize((4 * 2 * s,) * 2, Image.NEAREST)
    d = ImageDraw.Draw(det)
    r = CRITERIA["patch"] // 2
    a, z = 4 * (s - r), 4 * (s + r + 1)
    d.rectangle([a - 2, a - 2, z + 1, z + 1], outline=(255, 0, 255), width=3)
    swatch = Image.new("RGB", (160, det.height), tuple(round(v * 255) for v in p["rgb"]))
    sheet = Image.new("RGB", (full.width + det.width + swatch.width + 40, max(full.height, det.height)), (24, 24, 24))
    sheet.paste(full, (0, 0))
    sheet.paste(det, (full.width + 20, 0))
    sheet.paste(swatch, (full.width + det.width + 40, 0))
    sheet.save(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--crop", type=Path, help="also write a marked review image here")
    a = ap.parse_args()
    p = pick(a.seed)
    out = SCENE / "data/pixel.json"
    out.write_text(json.dumps(p, indent=1) + "\n")
    print(f"({p['x']}, {p['y']}) rgb8 {p['rgb_8bit']} std {p['patch_std']} from {p['candidates']} candidates, seed {p['seed']}; wrote {out.relative_to(REPO)}")
    if a.crop:
        crop(p, a.crop)
        print(f"crop: {a.crop}")


if __name__ == "__main__":
    main()
