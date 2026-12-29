import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import sys, os, subprocess, math
import numpy as np, cairocffi as cairo, cv2
from PIL import Image, ImageDraw, ImageFont
from common import Lstar

FRAMES = _os.path.join(CACHE, 'frames_cpos2'); os.makedirs(FRAMES, exist_ok=True)
F = FONT_PATTERN
font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440
COL = (40, 86, 200)
O = np.load(_os.path.join(CACHE, 'mond_o.npy'))
D = np.load(_os.path.join(CACHE, 'mond_cpos.npy')) - O          # Clarity +100 minus original
PX, PY, PW, PH = 72, 470, 936, 800
cx0, cy0, CW, CH, ROW = 2432, 2112, 1200, 1026, 2648
K0 = PW / CW; WIDE = (K0, cx0 + CW / 2, cy0 + CH / 2)
# stops: (edge x, side, reach px) measured on ROW, 90% of the halo faded
STOPS = [(2861, 1, 215), (3231, 1, 142), (3538, 1, 90)]
def stop_view(ex, side, r): return (2.2, ex + side * r / 2, ROW)   # same zoom at every stop, so reaches compare
VIEWS = [stop_view(*s) for s in STOPS]
rng = np.random.default_rng(1); DITHER = rng.uniform(-0.5, 0.5, (PH, PW)).astype(np.float32)
row_o, row_d = O[ROW, cx0:cx0 + CW], D[ROW, cx0:cx0 + CW]
def gy(L): return PY + 60 + (82 - L) / (82 - 22) * (PH - 60 - 200)
FPS = 30
def ease(t): t = min(1, max(0, t)); return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2

# ---- timeline: list of segments (start, end, kind, data)
segs = []; t = 0.0
def add(dur, kind, **kw):
    global t; segs.append((t, t + dur, kind, kw)); t += dur
add(0.4, 'hold', view=WIDE, v=0, line=1)
add(1.8, 'slide', view=WIDE, a=0, b=100, line=1)
add(0.8, 'hold', view=WIDE, v=100, line=1)
add(1.8, 'slide', view=WIDE, a=100, b=0, line=1)
prev = WIDE
for i, (st, vw) in enumerate(zip(STOPS, VIEWS)):
    add(1.4, 'move', a=prev, b=vw, v=0, line=('out' if i == 0 else 0))
    add(1.2, 'slide', view=vw, a=0, b=100, line=0, stop=i)
    add(0.8, 'hold', view=vw, v=100, line=0, stop=i)
    add(1.0, 'slide', view=vw, a=100, b=0, line=0, stop=i)
    prev = vw
add(1.6, 'move', a=prev, b=WIDE, v=0, line='in')
TOTAL = t

def state(tt):
    for t0, t1, kind, kw in segs:
        if t0 <= tt < t1 or (kind == segs[-1][2] and tt >= t1 and (t0, t1) == segs[-1][:2]):
            u = (tt - t0) / (t1 - t0)
            stop = kw.get('stop')
            if kind == 'hold': view, v = kw['view'], kw['v']
            elif kind == 'slide': view, v = kw['view'], kw['a'] + (kw['b'] - kw['a']) * ease(u)
            else:
                a, b = kw['a'], kw['b']; e = ease(u)
                k = math.exp(math.log(a[0]) + e * (math.log(b[0]) - math.log(a[0])))
                g = (1 / a[0] - 1 / k) / (1 / a[0] - 1 / b[0]) if a[0] != b[0] else e   # keep the move steady on screen
                view = (k, a[1] + g * (b[1] - a[1]), a[2] + g * (b[2] - a[2])); v = kw['v']
            ln = kw['line']
            if ln == 'out': ln = 1 - min(1, u / 0.45)
            elif ln == 'in': ln = max(0, (u - 0.55) / 0.45)
            return view, v, ln, stop
    return WIDE, 0, 1, None

def panel(s, k, cx, cy):
    img = O + s * D if s else O
    if k < 1:
        f = 1 / k; x0, y0 = cx - PW / 2 / k, cy - PH / 2 / k
        ix, iy = int(math.floor(x0)), int(math.floor(y0))
        sub = img[iy:iy + int(PH / k) + 3, ix:ix + int(PW / k) + 3]
        small = cv2.resize(sub, (max(1, round(sub.shape[1] / f)), max(1, round(sub.shape[0] / f))), interpolation=cv2.INTER_AREA)
        sx, sy = small.shape[1] / sub.shape[1], small.shape[0] / sub.shape[0]
        M = np.float32([[k / sx, 0, (ix - x0) * k], [0, k / sy, (iy - y0) * k]])
        out = cv2.warpAffine(small, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    else:
        M = np.float32([[k, 0, PW / 2 - k * cx], [0, k, PH / 2 - k * cy]])
        out = cv2.warpAffine(img, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return np.clip(np.round(out + DITHER), 0, 255).astype(np.uint8)

def frame(tt):
    (k, cx, cy), v, line_a, stop = state(tt); s = v / 100
    base = np.full((H, W, 4), 255, np.uint8); base[PY:PY + PH, PX:PX + PW, :3] = panel(s, k, cx, cy)[..., None]
    surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    rgb = [q / 255 for q in COL]
    tx0, tx1, ty = 72, 1008, 330; mx = (tx0 + tx1) / 2; kx = mx + s * (tx1 - tx0) / 2
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(10)
    c.set_source_rgb(0.87, 0.87, 0.87); c.move_to(tx0, ty); c.line_to(tx1, ty); c.stroke()
    c.set_source_rgb(*rgb); c.move_to(mx, ty); c.line_to(kx, ty); c.stroke()
    c.set_line_width(3); c.set_source_rgb(0.6, 0.6, 0.6); c.move_to(mx, ty - 22); c.line_to(mx, ty + 22); c.stroke()
    c.arc(kx, ty, 26, 0, 6.2832); c.set_source_rgb(1, 1, 1); c.fill_preserve()
    c.set_line_width(6); c.set_source_rgb(*rgb); c.stroke()
    sxf = lambda xs: PX + PW / 2 + (xs - cx) * k
    if line_a > 0:
        ry = PY + PH / 2 + (ROW - cy) * k
        for x_, dx in [(PX, 1), (PX + PW, -1)]:
            c.move_to(x_, ry - 14); c.line_to(x_ + dx * 20, ry); c.line_to(x_, ry + 14); c.close_path()
            c.set_source_rgba(1, 1, 1, line_a); c.fill()
        xs = sxf(cx0 + np.arange(CW) + 0.5); L = Lstar(row_o + s * row_d)
        c.save(); c.rectangle(PX, PY, PW, PH); c.clip(); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for lw, col in [(14, (0, 0, 0, 0.35 * line_a)), (7, (*rgb, line_a))]:
            c.move_to(xs[0], gy(L[0]))
            for xx, ll in zip(xs[1:], L[1:]): c.line_to(xx, gy(ll))
            c.set_line_width(lw); c.set_source_rgba(*col); c.stroke()
        c.restore()
    lab = None
    if stop is not None and s > 0:
        ex, side, r = STOPS[stop]; a = min(1, s / 0.6)
        bx0, bx1 = sorted([sxf(ex), sxf(ex + side * r * min(1, s / 0.8))]); by = PY + PH / 2 + (ROW - cy) * k   # on the measured row
        for lw, col in [(9, (0, 0, 0, 0.35 * a)), (4, (1, 1, 1, a))]:
            c.set_line_width(lw); c.set_source_rgba(*col)
            c.move_to(bx0, by); c.line_to(bx1, by)
            c.move_to(bx0, by - 22); c.line_to(bx0, by + 22); c.move_to(bx1, by - 22); c.line_to(bx1, by + 22); c.stroke()
        lab = (f'Reach: {r} px', (sxf(ex) + sxf(ex + side * r)) / 2, by, a)
    surf.flush()
    img = Image.fromarray(base[..., [2, 1, 0]].copy()); d = ImageDraw.Draw(img, 'RGBA')
    d.text((72, 200), 'Positive Clarity', font=font(700, 88), fill=(17, 17, 17), anchor='ls')
    vv = round(v); d.text((1008, 200), (f'+{vv}' if vv > 0 else '0'), font=font(600, 72), fill=COL, anchor='rs')
    for txt, xx, anc in [('−100', 72, 'la'), ('0', mx, 'ma'), ('+100', 1008, 'ra')]:
        d.text((xx, ty + 44), txt, font=font(400, 28), fill=(85, 85, 85), anchor=anc)
    if lab:
        txt, lx, by, a = lab; f = font(600, 34); tw = d.textlength(txt, font=f)
        lx = min(max(lx, PX + tw / 2 + 30), PX + PW - tw / 2 - 30); al = int(255 * a)
        d.rounded_rectangle((lx - tw / 2 - 18, by - 84, lx + tw / 2 + 18, by - 36), radius=24, fill=(17, 17, 17, al))
        d.text((lx, by - 60), txt, font=f, fill=(255, 255, 255, al), anchor='mm')
    d.text((72, PY + PH + 40), 'Positive Clarity’s reach depends on', font=font(600, 40), fill=(17, 17, 17))
    d.text((72, PY + PH + 92), 'the shapes around each edge.', font=font(600, 40), fill=(17, 17, 17))
    return img

if __name__ == '__main__':
    if len(sys.argv) > 1:
        for x in sys.argv[1:]: frame(float(x)).save(_os.path.join(OUT, f'cp2still_{x}.png'))
    else:
        for i in range(int(round(TOTAL * FPS))): frame(i / FPS).save(f'{FRAMES}/f{i:04d}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(2 * FPS), '-i', f'{FRAMES}/f%04d.png', '-r', str(FPS),
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-tune', 'grain', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', _os.path.join(OUT, 'Positive Clarity slider.mp4')], check=True)
        print('video done', round(TOTAL, 2), 's')
