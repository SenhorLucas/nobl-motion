"""Measure the Whites exports once and keep what the cards need in data/whites.json (+ thumbnails).

Reads the tone-sliders batch (lucas-os slider lab, experiment `tone-sliders`) from LR_EXPORTS/tone-sliders-batch.
Files are named after the setting Lightroom embedded in them: "<chart>.tif" (all sliders 0) and
"<chart> - whites +100.tif".

    python whites/data.py
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import DATA, EXPORTS, LUCAS_OS
import sys, json, logging; logging.disable(logging.WARNING)
sys.path.insert(0, str(LUCAS_OS / 'scripts'))
import numpy as np, cv2, colour
from colr import charts
from colr.image import load_image
from slider_lab import load_experiment

SRC = _os.path.join(EXPORTS, 'tone-sliders-batch')
SPECS = {s['name']: s for s in load_experiment('tone-sliders')['specs']}
VALUES = [0, -100, -50, 50, 100]
CURVE_CHARTS = ['R-ramp', 'P-fill-005', 'P-fill-050', 'P-fill-100', 'SD-none', 'SD-sky100', 'SF-none']
THUMBS = ['P-fill-005', 'P-fill-050', 'P-fill-100', 'SD-none', 'SD-sky100']


def path(chart, v):
    return _os.path.join(SRC, f'{chart}.tif' if v == 0 else f'{chart} - whites {v:+d}.tif')


def read(chart, v):
    img, meta = load_image(path(chart, v))
    return charts.export_xyz(img, meta)


def lab_of(xyz):
    return colour.XYZ_to_Lab(xyz, colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65'])


out = {'source': 'lucas-os work/tmp/tone-sliders-batch (2026-12-29)', 'curves': {}, 'colour': {}}
thumbs = {}
for chart in CURVE_CHARTS:
    spec = SPECS[chart]; entry = {}
    for v in VALUES:
        xyz = read(chart, v); L = charts.luminance_to_lightness(xyz[..., 1])
        reg = charts.measure_regions(spec, L)
        for rid, r in reg.items():
            e = entry.setdefault(rid, {'kind': r['kind']})
            if r['kind'] == 'flat':
                e['in'] = r['L_in']; e[str(v)] = r['L_out']
            else:
                n = 201; idx = np.linspace(0, r['L_out'].size - 1, n).round().astype(int)
                e['in'] = [round(float(x), 3) for x in r['L_in'][idx]]; e['units'] = r['units']
                e[str(v)] = [round(float(x), 3) for x in r['L_out'][idx]]
        if chart in THUMBS and v in (0, 100):
            rgb = np.clip(colour.XYZ_to_sRGB(xyz), 0, 1)
            h, w = rgb.shape[:2]; tw = 480
            thumbs[f'{chart}|{v}'] = (cv2.resize(rgb.astype(np.float32), (tw, round(h * tw / w)),
                                                interpolation=cv2.INTER_AREA) * 255).round().astype(np.uint8)
    out['curves'][chart] = entry
    print(chart, 'done', flush=True)

for chart in ['CD-colour', 'CF-colour']:
    spec = SPECS[chart]
    out['colour'][chart] = {str(v): {k: [round(float(x), 3) for x in lab] for k, lab in
                                     charts.measure_colours(spec, lab_of(read(chart, v))).items()}
                            for v in VALUES}
    print(chart, 'done', flush=True)

json.dump(out, open(_os.path.join(DATA, 'whites.json'), 'w'))
np.savez_compressed(_os.path.join(DATA, 'whites_thumbs.npz'), **thumbs)
print('-> data/whites.json, data/whites_thumbs.npz')
