import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import sys, os, subprocess, logging; logging.disable(logging.WARNING)
import numpy as np, cairocffi as cairo, tifffile
from PIL import Image, ImageDraw, ImageFont
from common import Lstar
from scipy.interpolate import PchipInterpolator
import json
MODE = sys.argv[1]                                    # middle | high | low | summary
F = FONT_PATTERN; font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440; COL = token('kodachrome-red-deep'); rgb = [q / 255 for q in COL]          # kodachrome-red-deep
PAPER, INK, MUTED, WELL, FAINT, CREAM = (token('surface'), token('ink'), token('ink-muted'), token('paper-well'),
                                        token('ink-faint'), token('leader-cream'))
f3 = lambda c: [q / 255 for q in c]
S = 936; PX, PY = 72, 330; BAND = 190                 # square image; ramp band at the bottom (patch modes)
L0, L1 = 0, 100                                       # both axes: L*0-100, same scale -> 45 degrees at zero
LIN = np.linspace(L0, L1, S)
TD = json.load(open(_os.path.join(DATA, 'tone_data.json'))); RX = np.r_[np.array(TD['ramp_in']), 100]
U = _os.path.join(EXPORTS, 'tone/')
def code8(L):
    L = np.asarray(L, float); Y = np.where(L > 8, ((L + 16) / 116) ** 3, L * 27 / 24389)
    return np.clip(np.where(Y <= .0031308, 12.92 * Y, 1.055 * np.maximum(Y, 0) ** (1 / 2.4) - .055) * 255, 0, 255)
def pfill(X):
    L = Lstar(np.asarray(Image.open(U + f'P-fill-{X:03d} - contrast +100.jpg').convert('RGB'))[..., 1].astype(np.float32))
    h = L.shape[0]; p = np.median(L[int(h * .02):int(h * .13)], 0); p = np.convolve(p, np.ones(9) / 9, 'same'); p[:5], p[-5:] = p[5], p[-6]
    c = np.interp(LIN, np.linspace(15, 92, p.size), p)                        # measured L*15-92
    r = np.interp(LIN, RX, np.r_[np.array(TD['ramp contrast +100']), 100])     # full-ramp shape for the unmeasured ends
    lo, hi = LIN < 15, LIN > 92
    c[lo] = r[lo] * np.interp(15, LIN, c) / np.interp(15, LIN, r)                  # toe scaled to meet the data, black fixed
    c[hi] = 100 - (100 - r[hi]) * (100 - np.interp(92, LIN, c)) / (100 - np.interp(92, LIN, r))   # shoulder, white fixed
    curve = np.convolve(np.r_[np.zeros(15), c, np.full(15, 100.)], np.ones(31) / 31, 'valid')
    return curve, float(np.median(L[int(h * .5):, :L.shape[1] // 4]))
def h7(v): return np.interp(LIN, RX, np.r_[np.array(TD[f'ramp contrast {v}']), 100])     # full ramp L*0-100, measured
FPS = 30
def pivot(curve):
    d = curve - LIN; i = np.where(np.diff(np.sign(d)) != 0)[0]; j = i[len(i) // 2]
    return j + d[j] / (d[j] - d[j + 1])
def ease(t): return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2
def key(K, t):
    for (t0, v0), (t1, v1) in zip(K, K[1:]):
        if t0 <= t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return K[-1][1]
if MODE == 'middle':
    C = {0: LIN, 50: h7('+50'), 100: h7('+100'), -50: h7('-50'), -100: h7('-100')}
    P0 = LIN[0] + pivot(C[100]) / (S - 1) * (L1 - L0)
    mf = lambda x: np.interp(x, [0, P0, 100], [0, 50, 100]); mi = lambda x: np.interp(x, [0, 50, 100], [0, P0, 100])
    C = {k: mf(np.interp(mi(LIN), LIN, v)) for k, v in C.items()}
    SK = [(0, 0), (.2, 0), (1.4, 100), (1.8, 100), (3.0, 0), (3.2, 0), (4.4, -100), (4.8, -100), (6.0, 0), (6.2, 0)]
    FK = None; CAP = ('Contrast is a simple S-curve…', 'But…'); NAME = 'Contrast 1 - middle'
elif MODE in ('high', 'low'):
    X = 80 if MODE == 'high' else 20; P100 = pfill(X)
    SK = [(0, 0), (.2, 0), (1.4, 100), (2.0, 100), (3.2, 0), (3.4, 0)]
    FK = [(0, X), (3.4, X)]
    CAP = ('On bright images…', '…the pivot moves up.') if MODE == 'high' else ('On dark images…', '…the pivot moves down.')
    NAME = f'Contrast {2 if MODE == "high" else 3} - {MODE}'
else:
    FILLS = [20, 35, 50, 65, 80]; MF = {X: pfill(X) for X in FILLS}
    SK = [(0, 0), (.2, 0), (1.4, 100), (5.27, 100), (6.47, 0), (6.67, 0)]
    FK = [(0, 80), (1.8, 80), (3.13, 20), (3.53, 20), (4.87, 80), (6.67, 80)]
    CAP = ('Wherever your image sits…', '…the pivot follows.'); NAME = 'Contrast 4 - summary'
TOTAL = SK[-1][0]
FRAMES = _os.path.join(CACHE, f'frames_{MODE}'); os.makedirs(FRAMES, exist_ok=True)
def at(X):
    if MODE in ('high', 'low'): return P100
    X = np.clip(X, FILLS[0], FILLS[-1]); i = min(np.searchsorted(FILLS, X, 'right') - 1, len(FILLS) - 2)
    a = (X - FILLS[i]) / (FILLS[i + 1] - FILLS[i]); (p0, f0), (p1, f1) = MF[FILLS[i]], MF[FILLS[i + 1]]
    return (1 - a) * p0 + a * p1, (1 - a) * f0 + a * f1
if MODE == 'middle': PIV = pivot(C[100])
rng = np.random.default_rng(1); DITHER = rng.uniform(-.5, .5, (S, S)).astype(np.float32)
gx = lambda L: PX + (L - L0) / (L1 - L0) * S
gy = lambda L: PY + S - (L - L0) / (L1 - L0) * S
def frame(t):
    v = key(SK, t); s = v / 100
    if MODE == 'middle':
        a, b = (0, 50) if abs(v) <= 50 else (50, 100); sg = 1 if v >= 0 else -1
        w = (abs(v) - a) / 50; curve = (1 - w) * C[sg * a] + w * C[sg * b]; piv = PIV
        img = np.repeat(code8(curve)[None], S, 0)
    else:
        X = key(FK, t); p100, f100 = at(X); piv = pivot(p100)
        curve = LIN + s * (p100 - LIN); fillL = X + s * (f100 - X)
        img = np.empty((S, S), np.float32); img[:S - BAND] = code8(fillL); img[S - BAND:] = code8(curve)[None]
    base = np.zeros((H, W, 4), np.uint8); base[..., :3] = PAPER[::-1]; base[..., 3] = 255
    base[PY:PY + S, PX:PX + S, :3] = np.clip(np.round(img + DITHER), 0, 255).astype(np.uint8)[..., None]
    surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    tx0, tx1, ty = 72, 1008, 262; mx = (tx0 + tx1) / 2; kx = mx + s * (tx1 - tx0) / 2
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(10)
    c.set_source_rgb(*f3(WELL)); c.move_to(tx0, ty); c.line_to(tx1, ty); c.stroke()
    c.set_source_rgb(*rgb); c.move_to(mx, ty); c.line_to(kx, ty); c.stroke()
    c.set_line_width(3); c.set_source_rgb(*f3(FAINT)); c.move_to(mx, ty - 22); c.line_to(mx, ty + 22); c.stroke()
    c.arc(kx, ty, 26, 0, 6.2832); c.set_source_rgb(*f3(PAPER)); c.fill_preserve(); c.set_line_width(6); c.set_source_rgb(*rgb); c.stroke()
    c.save(); c.rectangle(PX, PY, S, S); c.clip(); c.set_line_join(cairo.LINE_JOIN_ROUND)
    xs = PX + np.arange(S) + .5; ys = gy(curve)
    for lw, col in [(14, (*f3(INK), .35)), (7, (*rgb, 1))]:
        c.move_to(xs[0], ys[0])
        for xx, yy in zip(xs[1:], ys[1:]): c.line_to(xx, yy)
        c.set_line_width(lw); c.set_source_rgba(*col); c.stroke()
    px = PX + piv + .5; py = float(np.interp(piv, np.arange(S), ys))
    for lw, col in [(9, (*f3(INK), .35)), (4, (*f3(CREAM), 1))]:                  # pivot: always marked
        c.set_line_width(lw); c.set_source_rgba(*col); c.move_to(px, py + 16); c.line_to(px, PY + S - 18); c.stroke()
    c.arc(px, py, 14, 0, 6.2832); c.set_source_rgb(*f3(CREAM)); c.fill_preserve(); c.set_line_width(5); c.set_source_rgb(*rgb); c.stroke()
    c.restore(); surf.flush()
    im = Image.fromarray(base[..., [2, 1, 0]].copy()); d = ImageDraw.Draw(im)
    def fit(txt, w, size, maxw=S):
        while d.textlength(txt, font=font(w, size)) > maxw: size -= 2
        return font(w, size)
    d.text((72, 120), CAP[0], font=fit(CAP[0], 700, 76), fill=INK, anchor='ls')
    xx_ = 72
    for ch in 'CONTRAST':                                                       # film-leader eyebrow, tracked
        d.text((xx_, 214), ch, font=font(600, 26), fill=MUTED, anchor='ls'); xx_ += d.textlength(ch, font=font(600, 26)) + 26 * .18
    vv = round(v); d.text((1008, 214), (f'−{abs(vv)}' if vv < 0 else (f'+{vv}' if vv > 0 else '0')), font=font(600, 34), fill=COL, anchor='rs')
    for txt, xx, anc in [('−100', 72, 'la'), ('0', mx, 'ma'), ('+100', 1008, 'ra')]:
        d.text((xx, ty + 34), txt, font=font(400, 24), fill=MUTED, anchor=anc)
    lab = 'Pivot'; f = font(600, 34); tw = d.textlength(lab, font=f)
    lx = px - tw / 2 - 40; ly = py - 52                                        # pill up and to the left of the dot
    lx = min(max(lx, PX + tw / 2 + 30), PX + S - tw / 2 - 30); ly = min(max(ly, PY + 50), PY + S - 50)
    d.rounded_rectangle((lx - tw / 2 - 18, ly - 24, lx + tw / 2 + 18, ly + 24), radius=24, fill=INK)
    d.text((lx, ly), lab, font=f, fill=CREAM, anchor='mm')
    d.text((72, PY + S + 98), CAP[1], font=fit(CAP[1], 700, 68), fill=COL, anchor='ls')
    return im
if __name__ == '__main__':
    if len(sys.argv) > 2:
        for t in sys.argv[2:]: frame(float(t)).save(_os.path.join(OUT, f'c5_{MODE}_{t}.png'))
    else:
        for i in range(int(round(TOTAL * FPS))): frame(i / FPS).save(f'{FRAMES}/f{i:04d}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{FRAMES}/f%04d.png', '-c:v', 'libx264',
                        '-preset', 'veryfast', '-crf', '14', '-tune', 'grain', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                        _os.path.join(OUT, f'{NAME}.mp4')], check=True)
        print(NAME, TOTAL)
