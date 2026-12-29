"""Whites: six still cards (1080x1440), drawn from data/whites.json (made by whites/data.py).

    python whites/cards.py            # -> renders/lightroom-sliders/Whites card a-f.png + a contact sheet
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import DATA, FONT_PATTERN, OUT, token
import json
import numpy as np, cairocffi as cairo, colour
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
from colr.lightroom import display_to_scene

F = FONT_PATTERN; font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440; S, PX, PY = 936, 72, 330
COL = token('kodachrome-green-deep'); rgb = [q / 255 for q in COL]
PAPER, INK, MUTED, WELL, FAINT, CREAM = (token('surface'), token('ink'), token('ink-muted'), token('paper-well'),
                                        token('ink-faint'), token('leader-cream'))
f3 = lambda c: [q / 255 for q in c]
D = json.load(open(_os.path.join(DATA, 'whites.json'))); THUMB = np.load(_os.path.join(DATA, 'whites_thumbs.npz'))
D65 = colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65']
PRO = colour.RGB_COLOURSPACES['ProPhoto RGB']
Y_of = lambda L: colour.Lab_to_XYZ(np.stack([np.asarray(L, float), 0 * np.asarray(L, float), 0 * np.asarray(L, float)], -1), D65)[..., 1]
code8 = lambda L: np.clip(colour.cctf_encoding(Y_of(np.clip(L, 0, 100)), function='sRGB') * 255, 0, 255)
stops = lambda L: np.log2(display_to_scene(Y_of(np.clip(np.asarray(L, float), 0, 99.99))))
DARK, MID, WHITE = 'P-fill-005', 'P-fill-050', 'P-fill-100'


def curve(chart, v):
    """Input L* (the export at 0) and output L* (the export at v) along the chart's probe."""
    e = D['curves'][chart]['ramp' if chart == 'R-ramp' else 'probe']
    return np.array(e['0']), np.array(e[str(v)])


def grey_push(chart, v=100):
    """Change of mid-grey in scene stops (Lightroom's base tone map undone)."""
    x, y = curve(chart, v); s0, s1 = stops(x), stops(y); return float(np.interp(0, s0, s1 - s0))


def clip_at(chart, v=100):
    x, y = curve(chart, v); return float(x[np.argmax(y >= 99.5)])


def frame(title, payoff, value, draw):
    base = np.zeros((H, W, 4), np.uint8); base[..., :3] = PAPER[::-1]; base[..., 3] = 255
    surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    labels, after = draw(base, c)
    tx0, tx1, ty = 72, 1008, 262; mx = (tx0 + tx1) / 2; kx = mx + value / 100 * (tx1 - tx0) / 2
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
    for ch in 'WHITES':
        d.text((x, 214), ch, font=font(600, 26), fill=MUTED, anchor='ls'); x += d.textlength(ch, font=font(600, 26)) + 26 * .18
    d.text((1008, 214), f'+{value}' if value > 0 else f'−{-value}', font=font(600, 34), fill=COL, anchor='rs')
    for txt, xx, anc in [('−100', 72, 'la'), ('0', mx, 'ma'), ('+100', 1008, 'ra')]:
        d.text((xx, ty + 34), txt, font=font(400, 24), fill=MUTED, anchor=anc)
    for txt, (lx, ly), dark in labels:                          # pills
        f = font(600, 28); tw = d.textlength(txt, font=f)
        d.rounded_rectangle((lx - tw / 2 - 15, ly - 21, lx + tw / 2 + 15, ly + 21), radius=21, fill=INK if dark else CREAM)
        d.text((lx, ly), txt, font=f, fill=CREAM if dark else INK, anchor='mm')
    if after: after(im, d)
    d.text((72, PY + S + 98), payoff, font=fit(payoff, 700, 50), fill=COL, anchor='ls')
    return im


def line(c, xs, ys, col, lw=7, shadow=True, dash=None):
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for w_, cc in ([(lw * 2, (*f3(INK), .35))] if shadow else []) + [(lw, col)]:
        c.set_dash(dash or [])
        c.move_to(xs[0], ys[0])
        for x_, y_ in zip(xs[1:], ys[1:]): c.line_to(x_, y_)
        c.set_line_width(w_); c.set_source_rgba(*cc); c.stroke()
    c.set_dash([])


gx = lambda L: PX + np.asarray(L) / 100 * S
gy = lambda L: PY + S - np.asarray(L) / 100 * S


def curve_panel(base, c, chart, v, ghost=None):
    """Panel painted with a 0-100 ramp as Whites renders it on this photo, the curve on top."""
    x, y = curve(chart, v)
    xi = np.linspace(0, 100, S); out = np.interp(xi, np.r_[0, x, 100], np.r_[0, y, 100])
    base[PY:PY + S, PX:PX + S, :3] = np.round(code8(out)).astype(np.uint8)[None, :, None]
    c.save(); c.rectangle(PX, PY, S, S); c.clip()
    line(c, gx(xi), gy(xi), (*f3(CREAM), .9), lw=4, shadow=False)
    if ghost is not None:
        gxv, gyv = curve(ghost, v); go = np.interp(xi, np.r_[0, gxv, 100], np.r_[0, gyv, 100])
        line(c, gx(xi), gy(go), (*f3(FAINT), 1), lw=5, shadow=False, dash=[2, 14])
    line(c, gx(xi), gy(out), (*rgb, 1)); c.restore()
    return xi, out


def thumbs(chart, v, x0, y0, w):
    """Before and after thumbnails of the test photo, stacked, with an ink border."""
    def paste(im, d):
        for k, (key, tag) in enumerate([(f'{chart}|0', 'Before'), (f'{chart}|{v}', 'After')]):
            t = Image.fromarray(THUMB[key]); h = round(w * t.height / t.width); t = t.resize((w, h), Image.LANCZOS)
            yy = y0 + k * (h + 54)
            d.rectangle((x0 - 4, yy - 4, x0 + w + 3, yy + h + 3), fill=INK); im.paste(t, (x0, yy))
            d.text((x0, yy + h + 36), tag, font=font(600, 26), fill=INK, anchor='ls')
    return paste


# a. dark photo: +100 pushes everything above about L*61 to white
def card_a(base, c):
    curve_panel(base, c, DARK, 100); cl = clip_at(DARK)
    c.set_source_rgba(*f3(INK), .55); c.set_line_width(3); c.set_dash([10, 10])
    c.move_to(gx(cl), PY + 70); c.line_to(gx(cl), PY + S); c.stroke(); c.set_dash([])
    return [(f'White from L*{cl:.0f}', (gx(cl), PY + 44), True), ('Before', (gx(30), gy(30) + 48), False)], \
        thumbs(DARK, 100, int(PX + S * .60), int(PY + S * .44), 330)


# b. photo full of clipped white: +100 holds back, dark photo's curve ghosted
def card_b(base, c):
    curve_panel(base, c, WHITE, 100, ghost=DARK); cl = clip_at(WHITE)
    c.set_source_rgba(*f3(INK), .55); c.set_line_width(3); c.set_dash([10, 10])
    c.move_to(gx(cl), PY + 70); c.line_to(gx(cl), PY + S); c.stroke(); c.set_dash([])
    return [(f'White from L*{cl:.0f}', (gx(cl), PY + 44), True), ('Dark photo', (gx(38), gy(76)), False)], \
        thumbs(WHITE, 100, int(PX + S * .60), int(PY + S * .44), 330)


# c. -100: one fixed curve, the same on a dark photo, a mid one and one full of white
def card_c(base, c):
    xi, out = curve_panel(base, c, DARK, -100)
    i = int(np.argmin(abs(xi - 90))); drop = out[i] - 90
    def paste(im, d):
        y0 = int(PY + S * .50); w = 250
        for k, (ch, tag) in enumerate([(DARK, 'Dark'), (MID, 'Mid'), (WHITE, 'Full of white')]):
            x, y = curve(ch, -100); dd = float(np.interp(90, x, y) - 90)
            d.text((PX + S - 40, y0 + k * 64), f'{tag}: L*90 → {90 + dd:.0f}', font=font(600, 32), fill=INK, anchor='rs')
    return [(f'L*90 → {90 + drop:.0f}', (gx(78), gy(out[i]) - 64), True), ('Before', (gx(52), gy(52) - 46), False)], paste


# d. in light (Lightroom's tone map undone): an exposure push that depends on the photo
def card_d(base, c):
    lo, hi, ylo, yhi = -4, 4.6, -1.5, 4.2
    sx = lambda s: PX + (np.asarray(s) - lo) / (hi - lo) * S
    sy = lambda d: PY + S - (np.asarray(d) - ylo) / (yhi - ylo) * S
    base[PY:PY + S, PX:PX + S, :3] = np.array(token('paper-raised')[::-1], np.uint8)[None, None, :]   # BGRA
    c.set_line_width(2); c.set_source_rgba(*f3(FAINT), 1)
    for k in range(-1, 4):
        c.move_to(PX, sy(k)); c.line_to(PX + S, sy(k)); c.stroke()
    c.set_line_width(3); c.set_source_rgba(*f3(INK), .6)
    c.move_to(PX, sy(0)); c.line_to(PX + S, sy(0)); c.stroke()
    c.set_dash([10, 10]); c.move_to(sx(0), PY); c.line_to(sx(0), PY + S - 52); c.stroke(); c.set_dash([])
    series = {}
    for ch, v, col, dash in [(DARK, 100, (*rgb, 1), None), (WHITE, 100, (*rgb, 1), [18, 14]), (DARK, -100, (*f3(INK), 1), None)]:
        x, y = curve(ch, v); s0, s1 = stops(x), stops(y)
        ok = (y < 99.5) & (x > .5) & (s0 > lo) & (s0 < hi)
        line(c, sx(s0[ok]), sy((s1 - s0)[ok]), col, lw=7, shadow=False, dash=dash)
        series[(ch, v)] = (s0, s1 - s0)
    at = lambda key, s: float(np.interp(s, *series[key]))
    def paste(im, d):
        for k, lab in enumerate(['−4', '−2', 'mid-grey', '+2', '+4']):
            s = [-4, -2, 0, 2, 4][k]; d.text((sx(s) + (8 if k == 0 else 0), PY + S - 16), lab, font=font(400, 24), fill=MUTED, anchor='ls' if k == 0 else 'ms')
        for k in range(0, 4):
            d.text((PX + 12, sy(k) - 8), (f'+{k} stop' + ('s' if k > 1 else '')) if k else '0', font=font(400, 24), fill=MUTED, anchor='ls')
    return [(f'Dark photo: +{at((DARK, 100), 0):.1f} stops', (sx(-1.4), sy(at((DARK, 100), 0)) - 30), True),
            (f'Full of white: +{at((WHITE, 100), 0):.1f}', (sx(1.6), sy(at((WHITE, 100), 1.2)) - 70), False),
            (f'Whites −100: {at((DARK, -100), 3):.1f} at +3'.replace('-', '−'), (sx(2.85), sy(0.42)), False)], paste


# colour: neutral curve from the grey patches of the same image, applied to each ProPhoto channel
def colour_rows(v, level, hues=(0, 60, 120, 180, 240, 300)):
    b, a = D['colour']['CD-colour']['0'], D['colour']['CD-colour'][str(v)]
    pts = sorted({(b[k][0], a[k][0]) for k in b if k.startswith('grey') or k == 'background'})
    xs = np.r_[0, [p[0] for p in pts], 100]; ys = np.maximum.accumulate(np.r_[0, [p[1] for p in pts], 100])
    keep = np.r_[True, np.diff(xs) > .3]; fL = PchipInterpolator(xs[keep], ys[keep])
    def f(y):                                       # the neutral curve on linear values (white = 1)
        Lc = np.where(y > 216 / 24389, 116 * np.cbrt(y) - 16, y * 24389 / 27)
        return Y_of(fL(np.clip(Lc, 0, 100)))
    def plain(lab):                                 # hue-preserving RGB curve (Adobe DNG SDK RGB tone method)
        r = np.clip(colour.XYZ_to_RGB(colour.Lab_to_XYZ(np.array(lab), D65), PRO, illuminant=D65), 1e-7, None)
        i = np.argsort(r); lo, mi, hi = r[i]; flo, fhi = f(lo), f(hi)
        o = np.empty(3); o[i[0]], o[i[2]] = flo, fhi; o[i[1]] = flo + (fhi - flo) * (mi - lo) / (hi - lo) if hi > lo else f(mi)
        return colour.XYZ_to_Lab(colour.RGB_to_XYZ(o, PRO, illuminant=D65), D65)
    ids = [f'c-{level}-0.9-{h}' for h in hues]
    C = lambda lab: float(np.hypot(lab[1], lab[2]))
    rows = {'Before': [b[i] for i in ids], 'Lightroom': [a[i] for i in ids], 'A plain curve': [plain(b[i]) for i in ids]}
    ratios = {k: np.median([C(l) / C(b[i]) for l, i in zip(v_, ids)]) for k, v_ in rows.items()}
    return rows, ratios


def swatches(base, c, rows):
    to01 = lambda lab: np.clip(colour.XYZ_to_sRGB(colour.Lab_to_XYZ(np.array(lab), D65)), 0, 1)
    n = len(rows); gap = 16; lab_h = 56; ph = (S - n * lab_h - (n - 1) * 24) / n; pw = (S - gap * 5) / 6
    labels = []
    for r, (name, labs) in enumerate(rows.items()):
        y0 = PY + r * (ph + lab_h + 24) + lab_h
        for j, lab in enumerate(labs):
            c.rectangle(PX + j * (pw + gap), y0, pw, ph); c.set_source_rgb(*to01(lab)); c.fill()
        labels.append((name, y0 - 14))
    def paste(im, d):
        for name, yy in labels:
            d.text((PX, yy), name, font=font(600, 32), fill=COL if name == 'Lightroom' else INK, anchor='ls')
    return paste


def card_e(base, c):
    rows, ratios = colour_rows(100, 35)
    paste = swatches(base, c, rows)
    def after(im, d):
        paste(im, d)
        d.text((PX + S, PY + 42), f'saturation ×{ratios["Lightroom"]:.1f} (plain curve ×{ratios["A plain curve"]:.1f})',
               font=font(400, 28), fill=MUTED, anchor='rs')
    return [], after


def card_f(base, c):
    rows, ratios = colour_rows(-100, 80)
    paste = swatches(base, c, rows)
    def after(im, d):
        paste(im, d)
        d.text((PX + S, PY + 42), f'saturation ×{ratios["Lightroom"]:.2f} (plain curve ×{ratios["A plain curve"]:.2f})',
               font=font(400, 28), fill=MUTED, anchor='rs')
    return [], after


CARDS = [('a', 'On a dark photo, Whites +100…', '…sends everything above L*61 to white.', 100, card_a),
         ('b', 'On a photo full of white…', f'…it holds back: only above L*{clip_at(WHITE):.0f}.', 100, card_b),
         ('c', 'Pulling Whites down is one curve…', '…the same on every photo.', -100, card_c),
         ('d', 'In stops of light, Whites +100 lifts mid-grey…',
          f'…{grey_push(DARK):.1f} stops on a dark photo, {grey_push(WHITE):.1f} on a white one.', 100, card_d),
         ('e', 'Pushing Whites makes colours richer…', '…just as a plain curve would.', 100, card_e),
         ('f', 'Pulling Whites keeps near-white colour…', '…richer than a plain curve would.', -100, card_f)]

if __name__ == '__main__':
    ims = []
    for k, t, p_, v, fn in CARDS:
        im = frame(t, p_, v, fn); im.save(_os.path.join(OUT, f'Whites card {k}.png')); ims.append(im); print('card', k)
    sheet = Image.new('RGB', (W * 3, H * 2), 'white')
    for i, im in enumerate(ims): sheet.paste(im, ((i % 3) * W, (i // 3) * H))
    sheet.resize((W * 3 // 2, H)).save(_os.path.join(OUT, 'whites_cards_sheet.png'))
