import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import sys; sys.argv = ['x', 'summary']
import numpy as np, cairocffi as cairo
from PIL import Image, ImageDraw
import contrast as R
PX, PY, FW, FH = 72, 660, 936, 706                         # figure: wide, sits under the slider
LIN = np.linspace(0, 100, FW)
curves = [np.interp(LIN, R.LIN, R.pfill(X)[0]) for X in (20, 50, 90)]
img = np.repeat(R.code8(LIN)[None], FH, 0) + np.random.default_rng(1).uniform(-.5, .5, (FH, FW))
base = np.zeros((R.H, R.W, 4), np.uint8); base[..., :3] = R.PAPER[::-1]; base[..., 3] = 255
base[PY:PY + FH, PX:PX + FW, :3] = np.clip(np.round(img), 0, 255).astype(np.uint8)[..., None]
surf = cairo.ImageSurface.create_for_data(memoryview(base.reshape(-1)), cairo.FORMAT_ARGB32, R.W, R.H); c = cairo.Context(surf)
gy = lambda L: PY + FH - L / 100 * FH; xs = PX + np.arange(FW) + .5
c.save(); c.rectangle(PX, PY, FW, FH); c.clip(); c.set_line_join(cairo.LINE_JOIN_ROUND)
for cv in curves:                                          # curves in the background: present, not prominent
    c.move_to(xs[0], gy(cv[0]))
    for x_, l_ in zip(xs[1:], cv[1:]): c.line_to(x_, gy(l_))
    c.set_line_width(5); c.set_source_rgba(*R.rgb, .45); c.stroke()
for cv in curves:
    d_ = cv - LIN; i = np.where(np.diff(np.sign(d_)) != 0)[0]; j = i[len(i) // 2]; p = j + d_[j] / (d_[j] - d_[j + 1])
    c.arc(PX + p, float(np.interp(p, np.arange(FW), gy(cv))), 9, 0, 6.2832); c.set_source_rgba(*R.rgb, .55); c.fill()
c.restore()
tx0, tx1, ty = 72, 1008, 548; mx = (tx0 + tx1) / 2; kx = tx1                  # the slider, hero-sized, at +100
c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(18)
c.set_source_rgb(*R.f3(R.WELL)); c.move_to(tx0, ty); c.line_to(tx1, ty); c.stroke()
c.set_source_rgb(*R.rgb); c.move_to(mx, ty); c.line_to(kx - 20, ty); c.stroke()
c.set_line_width(4); c.set_source_rgb(*R.f3(R.FAINT)); c.move_to(mx, ty - 34); c.line_to(mx, ty + 34); c.stroke()
c.arc(kx - 20, ty, 42, 0, 6.2832); c.set_source_rgb(*R.f3(R.PAPER)); c.fill_preserve(); c.set_line_width(10); c.set_source_rgb(*R.rgb); c.stroke()
for i, col in enumerate([(244, 67, 54), (255, 217, 102), (28, 161, 104), (41, 134, 204)]):   # Kodachrome stripe badge
    c.rectangle(72 + i * 40, 104, 40, 10); c.set_source_rgb(*R.f3(col)); c.fill()
surf.flush()
im = Image.fromarray(base[..., [2, 1, 0]].copy()); d = ImageDraw.Draw(im)
d.text((66, 250), 'Lightroom contrast', font=R.font(700, 104), fill=R.INK, anchor='ls')
d.text((66, 372), 'has a secret.', font=R.font(700, 104), fill=R.INK, anchor='ls')
x = 72
for ch in 'CONTRAST':
    d.text((x, 478), ch, font=R.font(600, 36), fill=R.MUTED, anchor='ls'); x += d.textlength(ch, font=R.font(600, 36)) + 36 * .18
d.text((1008, 478), '+100', font=R.font(700, 52), fill=R.COL, anchor='rs')
im.save(_os.path.join(OUT, 'Contrast cover.png')); im.resize((540, 720)).save(_os.path.join(OUT, 'cover_small.png'))
