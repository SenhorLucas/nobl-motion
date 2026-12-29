"""Measure the Whites exports once and keep what the cards need in data/whites.json (charts)
and data/whites_photos.json (photos).

Reads the tone-sliders batch (lucas-os slider lab, experiment `tone-sliders`) from LR_EXPORTS/tone-sliders-batch.
Files are named after the setting Lightroom embedded in them: "<chart>.tif" (all sliders 0) and
"<chart> - whites +100.tif".

    python whites/data.py            # the charts -> data/whites.json
    python whites/data.py photos     # the photos (raw exports) -> data/whites_photos.json + previews
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import DATA, EXPORTS, LUCAS_OS, OUT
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


def path(chart, v):
    return _os.path.join(SRC, f'{chart}.tif' if v == 0 else f'{chart} - whites {v:+d}.tif')


def read(chart, v):
    img, meta = load_image(path(chart, v))
    return charts.export_xyz(img, meta)


def lab_of(xyz):
    return colour.XYZ_to_Lab(xyz, colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65'])


# Real photos (raw files exported at a few Whites settings): LR_EXPORTS/raw exports. Their curves go in
# data/whites_photos.json; previews of the photos stay out of git, in renders/.cache/whites-photos/.
PHOTO_SRC = _os.path.join(EXPORTS, 'raw exports')
PHOTOS = {'dark': 'DSCF4376.RAF', 'bright': 'P1120426.RW2', 'blown': 'P1192863.RW2'}

if sys.argv[1:] == ['photos']:
    from colr.image import develop_settings
    import glob
    prev_dir = _os.path.join(OUT, '.cache', 'whites-photos'); _os.makedirs(prev_dir, exist_ok=True)
    found = {}
    for f in glob.glob(_os.path.join(PHOTO_SRC, '*.tif')):
        dv = develop_settings(f); label = {v: k for k, v in PHOTOS.items()}.get(dv.get('RawFileName'))
        others = [k for k in ('Exposure2012', 'Contrast2012', 'Highlights2012', 'Shadows2012', 'Blacks2012', 'Texture',
                              'Clarity2012', 'Dehaze', 'Vibrance', 'Saturation') if float(dv.get(k, 0)) != 0]
        if label and not others: found[(label, int(float(dv.get('Whites2012', 0))))] = f
    res = {}
    for label in PHOTOS:
        vals = sorted(v for (l, v) in found if l == label)
        L = {}
        for v in vals:
            img, meta = load_image(found[(label, v)]); h, w = img.shape[:2]
            small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA); del img
            xyz = charts.export_xyz(small, meta); L[v] = charts.luminance_to_lightness(xyz[..., 1]).ravel()
            rgb = np.clip(colour.XYZ_to_sRGB(xyz), 0, 1); pw = 920
            prev = cv2.resize(rgb.astype(np.float32), (pw, round(rgb.shape[0] * pw / rgb.shape[1])), interpolation=cv2.INTER_AREA)
            from PIL import Image
            Image.fromarray((prev * 255).round().astype(np.uint8)).save(_os.path.join(prev_dir, f'{label} {v:+d}.jpg'), quality=92)
        bins = np.arange(0, 100.5, .5); idx = np.digitize(L[0], bins); entry = {'raw': PHOTOS[label], 'bins': bins[:-1].tolist()}
        for v in vals:
            entry[str(v)] = [round(float(np.median(L[v][idx == i])), 3) if (idx == i).sum() > 30 else None for i in range(1, len(bins))]
            entry[f'share_white {v}'] = round(float((L[v] > 99.5).mean()), 4)
        entry['p99'] = round(float(np.percentile(L[0], 99)), 2)
        res[label] = entry; print(label, vals, flush=True)
    json.dump(res, open(_os.path.join(DATA, 'whites_photos.json'), 'w'))
    print('-> data/whites_photos.json, previews in', prev_dir); sys.exit()

out = {'source': 'lucas-os work/tmp/tone-sliders-batch (2026-12-29)', 'curves': {}, 'colour': {}}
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
    out['curves'][chart] = entry
    print(chart, 'done', flush=True)

for chart in ['CD-colour', 'CF-colour']:
    spec = SPECS[chart]
    out['colour'][chart] = {str(v): {k: [round(float(x), 3) for x in lab] for k, lab in
                                     charts.measure_colours(spec, lab_of(read(chart, v))).items()}
                            for v in VALUES}
    print(chart, 'done', flush=True)

json.dump(out, open(_os.path.join(DATA, 'whites.json'), 'w'))
print('-> data/whites.json')
