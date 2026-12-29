import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import sys, os, subprocess, math
import numpy as np, cairocffi as cairo, cv2
from PIL import Image, ImageDraw, ImageFont
from common import Lstar

import json
CFG = json.load(open(sys.argv[1] if _os.path.exists(sys.argv[1]) else _os.path.join(DATA, sys.argv[1])))
FRAMES = _os.path.join(CACHE, CFG['frames']); os.makedirs(FRAMES, exist_ok=True)
F = FONT_PATTERN
font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440
COL = tuple(CFG['colour'])
O = np.load(_os.path.join(CACHE, 'mond_o.npy'))        # original chart, 4096 x 4096, 8-bit float
D = np.load(_os.path.join(CACHE, CFG['data'])) - O                           # export minus original, at the measured value
PX, PY, PW, PH = 72, 470, 936, 800
cx0, cy0, CW, CH, ROW = 2432, 2112, 1200, 1026, 2648    # zoomed-out crop and graph row
EX, EY = CFG['target']
REACH = CFG['reach']
K0, K1 = PW / CW, CFG['zoom']                                   # screen px per chart px, out / in
C0 = (cx0 + CW / 2, cy0 + CH / 2); C1 = (EX, EY)
rng = np.random.default_rng(1); DITHER = rng.uniform(-0.5, 0.5, (PH, PW)).astype(np.float32)
row_o, row_d = O[ROW, cx0:cx0 + CW], D[ROW, cx0:cx0 + CW]
def gy(L): return PY + 60 + (82 - L) / (82 - 22) * (PH - 60 - 200)

FPS = 30
def ease(t): return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2   # ease-in-out cubic
SL = [tuple(k) for k in CFG['keys']]
P = SL[-1][0]
T_ZOOM0, T_ZOOM1 = P, P + 1.6
T_PASS2 = T_ZOOM1
T_OUT0 = T_PASS2 + P
T_OUT1 = T_OUT0 + 1.6
TOTAL = T_OUT1
def slider(t):
    if T_ZOOM0 <= t < T_PASS2: return 0
    if t >= T_PASS2: t -= T_PASS2
    for (t0, v0), (t1, v1) in zip(SL, SL[1:]):
        if t0 <= t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0) if t1 > t0 else 0)
    return 0
def zoom(t):                                            # 0 = out, 1 = in
    if t <= T_ZOOM0: return 0.0
    if t < T_ZOOM1: return ease((t - T_ZOOM0) / (T_ZOOM1 - T_ZOOM0))
    if t <= T_OUT0: return 1.0
    return 1 - ease(min(1, (t - T_OUT0) / (T_OUT1 - T_OUT0)))   # zoom back out for a seamless loop

def view(z):
    k = math.exp(math.log(K0) + z * (math.log(K1) - math.log(K0)))
    # move the centre so the target edge glides steadily into place as the scale grows
    a = (1 / K0 - 1 / k) / (1 / K0 - 1 / K1)
    return k, C0[0] + a * (C1[0] - C0[0]), C0[1] + a * (C1[1] - C0[1])

def panel(s, k, cx, cy):
    img = O + s * D if s else O
    M = np.float32([[k, 0, PW / 2 - k * cx], [0, k, PH / 2 - k * cy]])
    if k < 1:                                           # downscale: area-average first, then place
        f = 1 / k
        x0, y0 = cx - PW / 2 / k, cy - PH / 2 / k
        ix, iy = int(math.floor(x0)), int(math.floor(y0))
        sub = img[iy:iy + int(PH / k) + 3, ix:ix + int(PW / k) + 3]
        sw, sh = sub.shape[1] / f, sub.shape[0] / f
        small = cv2.resize(sub, (max(1, round(sw)), max(1, round(sh))), interpolation=cv2.INTER_AREA)
        sx, sy = small.shape[1] / sub.shape[1], small.shape[0] / sub.shape[0]
        M = np.float32([[k / sx, 0, (ix - x0) * k], [0, k / sy, (iy - y0) * k]])
        out = cv2.warpAffine(small, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    else:
        out = cv2.warpAffine(img, M, (PW, PH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return np.clip(np.round(out + DITHER), 0, 255).astype(np.uint8)

def frame(t):
    v = slider(t); s = v / CFG['measured']; z = zoom(t)
    k, cx, cy = view(z)
    graph_a = 1 - min(1, max(0, (t - T_ZOOM0) / 0.6)) if t >= T_ZOOM0 else 1
    if t >= T_OUT1 - 0.6: graph_a = min(1, (t - (T_OUT1 - 0.6)) / 0.6)   # line fades back in
    base = np.full((H, W, 4), 255, np.uint8); base[PY:PY + PH, PX:PX + PW, :3] = panel(s, k, cx, cy)[..., None]
    surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    rgb = [q / 255 for q in COL]
    # slider
    tx0, tx1, ty = 72, 1008, 330; mx = (tx0 + tx1) / 2; kx = mx + (v / 100) * (tx1 - tx0) / 2
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(10)
    c.set_source_rgb(0.87, 0.87, 0.87); c.move_to(tx0, ty); c.line_to(tx1, ty); c.stroke()
    c.set_source_rgb(*rgb); c.move_to(mx, ty); c.line_to(kx, ty); c.stroke()
    c.set_line_width(3); c.set_source_rgb(0.6, 0.6, 0.6); c.move_to(mx, ty - 22); c.line_to(mx, ty + 22); c.stroke()
    c.arc(kx, ty, 26, 0, 6.2832); c.set_source_rgb(1, 1, 1); c.fill_preserve()
    c.set_line_width(6); c.set_source_rgb(*rgb); c.stroke()
    sx = lambda xsrc: PX + PW / 2 + (xsrc - cx) * k
    if graph_a > 0:
        ry = PY + PH / 2 + (ROW - cy) * k
        for x_, dx in [(PX, 1), (PX + PW, -1)]:
            c.move_to(x_, ry - 14); c.line_to(x_ + dx * 20, ry); c.line_to(x_, ry + 14); c.close_path()
            c.set_source_rgba(1, 1, 1, graph_a); c.fill()
        xs = sx(cx0 + np.arange(CW) + 0.5)
        L = Lstar(row_o + s * row_d)
        c.save(); c.rectangle(PX, PY, PW, PH); c.clip()
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for lw, col in [(14, (0, 0, 0, 0.35 * graph_a)), (7, (*rgb, graph_a))]:
            c.move_to(xs[0], gy(L[0]))
            for xx, ll in zip(xs[1:], L[1:]): c.line_to(xx, gy(ll))
            c.set_line_width(lw); c.set_source_rgba(*col); c.stroke()
        c.restore()
    # reach bracket, centred on the target edge
    bx0, bx1, by = sx(EX - (REACH or 0) / 2), sx(EX + (REACH or 0) / 2), PY + PH - 70
    th = min(22, (bx1 - bx0) / 4)
    for lw, col in ([(9, (0, 0, 0, 0.35)), (4, (1, 1, 1, 1))] if REACH else []):
        c.set_line_width(lw); c.set_source_rgba(*col)
        c.move_to(bx0, by); c.line_to(bx1, by)
        c.move_to(bx0, by - th); c.line_to(bx0, by + th); c.move_to(bx1, by - th); c.line_to(bx1, by + th); c.stroke()
    surf.flush()
    img = Image.fromarray(base[..., [2, 1, 0]].copy()); d = ImageDraw.Draw(img)
    d.text((72, 200), CFG['title'], font=font(700, 88), fill=(17, 17, 17), anchor='ls')
    vv = round(v); d.text((1008, 200), (f'−{abs(vv)}' if vv < 0 else (f'+{vv}' if vv > 0 else '0')), font=font(600, 72), fill=COL, anchor='rs')
    for txt, xx, anc in [('−100', 72, 'la'), ('0', mx, 'ma'), ('+100', 1008, 'ra')]:
        d.text((xx, ty + 44), txt, font=font(400, 28), fill=(85, 85, 85), anchor=anc)
    if REACH:
        lab = CFG['reach_label']; f = font(600, 34); tw = d.textlength(lab, font=f); lx = (bx0 + bx1) / 2
        lx = min(max(lx, PX + tw / 2 + 30), PX + PW - tw / 2 - 30)   # keep the label inside the image
        d.rounded_rectangle((lx - tw / 2 - 18, by - 84, lx + tw / 2 + 18, by - 36), radius=24, fill=(17, 17, 17))
        d.text((lx, by - 60), lab, font=f, fill=(255, 255, 255), anchor='mm')
    for i, line in enumerate(CFG['caption']):
        d.text((72, PY + PH + 40 + 52 * i), line, font=font(600, 40), fill=(17, 17, 17))
    return img

if __name__ == '__main__':
    if len(sys.argv) > 2:
        for t in sys.argv[2:]: frame(float(t)).save(_os.path.join(OUT, f"{CFG['frames']}_still_{t}.png"))
    else:
        for i in range(int(round(TOTAL * FPS))): frame(i / FPS).save(f'{FRAMES}/f{i:04d}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(2 * FPS), '-i', f'{FRAMES}/f%04d.png', '-r', str(FPS),
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-tune', 'grain', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', _os.path.join(OUT, CFG['out'])], check=True)
        print('video done', TOTAL, 's')
