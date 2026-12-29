import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import sys, json, logging; logging.disable(logging.WARNING)
sys.path.insert(0, str(LUCAS_OS / 'scripts'))
import numpy as np, cairocffi as cairo, cv2, colour
from PIL import Image, ImageDraw, ImageFont
from colr import charts
from colr.image import load_image
from slider_lab import load_experiment
F = FONT_PATTERN; font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440; COL = token('kodachrome-blue-deep'); rgb = [q / 255 for q in COL]
PAPER, INK, MUTED, WELL, FAINT, CREAM = (token('surface'), token('ink'), token('ink-muted'), token('paper-well'),
                                        token('ink-faint'), token('leader-cream'))
f3 = lambda c: [q / 255 for q in c]
S, PX, PY = 936, 72, 330
U = _os.path.join(EXPORTS, 'highlights/')
SPECS = {s['name']: s for s in load_experiment('highlights')['specs']}
TD = json.load(open(_os.path.join(DATA, 'tone_data.json')))
code8 = lambda L: np.clip(colour.cctf_encoding(charts.lightness_to_luminance(np.asarray(L, float)), function='sRGB') * 255, 0, 255)

def export_L(name):
    img, meta = load_image(U + name + '.tif'); return charts.export_lightness(img, meta)
def export_row(name, y=.5, width=S):
    L = export_L(name); r = L[int(L.shape[0] * y) - 8:int(L.shape[0] * y) + 8].mean(0)
    return cv2.resize(r.astype(np.float32)[None], (width, 1), interpolation=cv2.INTER_AREA)[0]

def frame(title, payoff, slider, draw):
    base = np.zeros((H, W, 4), np.uint8); base[..., :3] = PAPER[::-1]; base[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    labels = draw(base, c)                                  # paints the panel, returns text labels to add
    tx0, tx1, ty = 72, 1008, 262; mx = (tx0 + tx1) / 2; kx = mx + slider / 100 * (tx1 - tx0) / 2
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(10)
    c.set_source_rgb(*f3(WELL)); c.move_to(tx0, ty); c.line_to(tx1, ty); c.stroke()
    c.set_source_rgb(*rgb); c.move_to(mx, ty); c.line_to(kx, ty); c.stroke()
    c.set_line_width(3); c.set_source_rgb(*f3(FAINT)); c.move_to(mx, ty - 22); c.line_to(mx, ty + 22); c.stroke()
    c.arc(kx, ty, 26, 0, 6.2832); c.set_source_rgb(*f3(PAPER)); c.fill_preserve(); c.set_line_width(6); c.set_source_rgb(*rgb); c.stroke()
    surf.flush()
    im = Image.fromarray(base[..., [2, 1, 0]].copy()); d = ImageDraw.Draw(im)
    def fit(txt, w, size):
        while d.textlength(txt, font=font(w, size)) > S: size -= 2
        return font(w, size)
    d.text((72, 120), title, font=fit(title, 700, 62), fill=INK, anchor='ls')
    x = 72
    for ch in 'HIGHLIGHTS':
        d.text((x, 214), ch, font=font(600, 26), fill=MUTED, anchor='ls'); x += d.textlength(ch, font=font(600, 26)) + 26 * .18
    d.text((1008, 214), f'+{slider}' if slider > 0 else (f'−{-slider}' if slider < 0 else '0'), font=font(600, 34), fill=COL, anchor='rs')
    for txt, xx, anc in [('−100', 72, 'la'), ('0', mx, 'ma'), ('+100', 1008, 'ra')]:
        d.text((xx, ty + 34), txt, font=font(400, 24), fill=MUTED, anchor=anc)
    for txt, (lx, ly), dark in labels:                         # pills
        f = font(600, 30); tw = d.textlength(txt, font=f)
        d.rounded_rectangle((lx - tw / 2 - 16, ly - 22, lx + tw / 2 + 16, ly + 22), radius=22, fill=INK if dark else CREAM)
        d.text((lx, ly), txt, font=f, fill=CREAM if dark else INK, anchor='mm')
    d.text((72, PY + S + 98), payoff, font=fit(payoff, 700, 50), fill=COL, anchor='ls')
    return im

def line(c, xs, ys, col, lw=7, shadow=True):
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    for w_, cc in ([(lw * 2, (*f3(INK), .35))] if shadow else []) + [(lw, col)]:
        c.move_to(xs[0], ys[0])
        for x_, y_ in zip(xs[1:], ys[1:]): c.line_to(x_, y_)
        c.set_line_width(w_); c.set_source_rgba(*cc); c.stroke()

# a. a tone curve: the ramp at -100, curve of output against input, 45-degree original
def beat_a(base, c):
    Lin = np.r_[np.array(TD['ramp_in']), 100]; Lout = np.r_[np.array(TD['ramp highlights -100']), 100]
    x = np.linspace(0, 100, S); out = np.interp(x, Lin, Lout)
    base[PY:PY + S, PX:PX + S, :3] = np.round(code8(out)).astype(np.uint8)[None, :, None]
    gy = lambda L: PY + S - L / 100 * S; xs = PX + np.arange(S) + .5
    c.save(); c.rectangle(PX, PY, S, S); c.clip()
    line(c, xs, gy(x), (*f3(CREAM), .9), lw=4, shadow=False)
    line(c, xs, gy(out), (*rgb, 1)); c.restore()
    return [('Before', (PX + S * .80, gy(80) - 50), False), ('After', (PX + S * .80, gy(np.interp(80, x, out)) + 52), True)]

# b. it adapts: the same L*50 crushed when it's the bright half, untouched when it's the dark half
def beat_b(base, c):
    half = (S - 16) // 2; labels = []
    for i, (name, side) in enumerate([('E-05-50', 'right'), ('E-50-95', 'left')]):
        y0 = PY + i * (half + 16)
        before, after = export_row(name), export_row(f'{name} - highlights -100')
        base[y0:y0 + half, PX:PX + S, :3] = np.round(code8(after)).astype(np.uint8)[None, :, None]
        gy = lambda L: y0 + half - 30 - L / 100 * (half - 60); xs = PX + np.arange(S) + .5
        c.save(); c.rectangle(PX, y0, S, half); c.clip()
        line(c, xs, gy(before), (*f3(FAINT), 1), lw=4, shadow=False); line(c, xs, gy(after), (*rgb, 1)); c.restore()
        xc = PX + (S * .75 if side == 'right' else S * .25); v = after[int(S * (.75 if side == 'right' else .25))]
        labels.append((f'L*50 → {v:.0f}', (xc, y0 + 50), v > 45))
    return labels

# c. edge detection: five steps at -100, each tilts towards its neighbours
def beat_c(base, c):
    before, after = export_row('S5-steps'), export_row('S5-steps - highlights -100')
    base[PY:PY + S, PX:PX + S, :3] = np.round(code8(after)).astype(np.uint8)[None, :, None]
    gy = lambda L: PY + S - 40 - L / 100 * (S - 80); xs = PX + np.arange(S) + .5
    c.save(); c.rectangle(PX, PY, S, S); c.clip()
    line(c, xs, gy(before), (*f3(FAINT), 1), lw=4, shadow=False); line(c, xs, gy(after), (*rgb, 1)); c.restore()
    return [('Before', (PX + S * .9, gy(95) - 48), False)]

# d. saturation: the same colours at L*80 before and at -100
def beat_d(base, c):
    spec = SPECS['CF-colour']
    def labs(name): img, meta = load_image(U + name + '.tif'); return charts.measure_colours(spec, charts.export_lab(img, meta))
    b, a = labs('CF-colour'), labs('CF-colour - highlights -100')
    ids = [f'c-4-0.5-{h:g}' for h in (0, 60, 120, 180, 240, 300)]
    D65 = colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65']
    to8 = lambda lab: np.clip(colour.XYZ_to_sRGB(colour.Lab_to_XYZ(np.array(lab), D65)), 0, 1) * 255
    gap = 16; pw = (S - gap * 5) / 6; ph = (S - 120 - 24) / 2; r2 = PY + 60 + ph + 24 + 60
    for j, i in enumerate(ids):
        x0 = PX + j * (pw + gap)
        for k, (src, y0) in enumerate([(b, PY + 60), (a, r2)]):
            col = to8(src[i]); c.rectangle(x0, y0, pw, ph); c.set_source_rgb(*(col / 255)); c.fill()
    return [('Highlights 0', (PX + 102, PY + 28), True), ('Highlights −100', (PX + 122, r2 - 32), True)]

beats = [('a', 'Highlights looks like a tone curve…', '…that pulls the bright tones down.', beat_a),
         ('b', 'But the curve follows your photo…', '…whatever is brightest gets hit hardest.', beat_b),
         ('c', 'It adds edge contrast…', '…so each area stands out from its neighbours.', beat_c),
         ('d', 'And it brings colour back…', '…to tones that were almost white.', beat_d)]
ims = []
for k, t, p_, fn in beats:
    im = frame(t, p_, -100, fn); im.save(_os.path.join(OUT, f'Highlights story {k}.png')); ims.append(im)
sheet = Image.new('RGB', (4320, 1440), 'white')
for i, im in enumerate(ims): sheet.paste(im, (i * 1080, 0))
sheet.resize((2160, 720)).save(_os.path.join(OUT, 'hl_story_sheet.png'))
