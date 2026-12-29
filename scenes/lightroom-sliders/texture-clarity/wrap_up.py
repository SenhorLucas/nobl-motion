import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FRAMES = _os.path.join(CACHE, 'frames_wrap'); os.makedirs(FRAMES, exist_ok=True)
F = FONT_PATTERN
font = lambda w, s: ImageFont.truetype(F % w, s)
W, H = 1080, 1440
ORANGE, BLUE, INK, GREY = (224, 102, 43), (40, 86, 200), (17, 17, 17), (85, 85, 85)
PX, PY, PS = 72, 360, 936                       # square panel
vis = lambda d: np.clip(128 + d / 8 * 127, 0, 255)   # grey = no change, +-8 L* = white/black
ORIG = np.load(_os.path.join(CACHE, 'orig936.npy'))
TEX = vis(np.load(_os.path.join(CACHE, 'map_tex.npy')))
CLA = vis(np.load(_os.path.join(CACHE, 'map_cpos.npy')))
HALF = (PS - 12) // 2                           # split view: two bands with a 12 px white gap
r0 = (PS - HALF) // 2
rng = np.random.default_rng(3); DITHER = rng.uniform(-0.5, 0.5, (PS, PS))
FPS = 30

def ease(t): t = min(1, max(0, t)); return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
def ramp(t, a, b): return ease((t - a) / (b - a))
# timeline (s)
T = dict(tex=(0.3, 1.1), cla=(2.0, 2.8), split=(3.7, 4.7), back=(5.8, 6.6))   # original transition lengths, shorter holds
TOTAL = 6.6

def headline(d, words, alpha):
    """words: list of lines, each a list of (text, colour)"""
    if alpha <= 0: return
    f = font(700, 76); y = 120
    for line in words:
        x = 72
        for txt, col in line:
            d.text((x, y), txt, font=f, fill=(*col, int(255 * alpha)))
            x += d.textlength(txt, font=f)
        y += 88

TEX_LINES = [[('Texture', ORANGE), (' works on', INK)], [('small details.', INK)]]
CLA_LINES = [[('Clarity', BLUE), (' works on', INK)], [('the whole photo.', INK)]]

def frame(t):
    a_tex = ramp(t, *T['tex']); a_cla = ramp(t, *T['cla']); a_split = ramp(t, *T['split']); a_back = ramp(t, *T['back'])
    # panel: original -> texture map -> clarity map -> split -> original
    p = ORIG * (1 - a_tex) + TEX * a_tex
    p = p * (1 - a_cla) + CLA * a_cla
    if a_split > 0:                              # top band wipes in from above
        sp = p.copy(); wipe = int(round(HALF * a_split))
        top = np.full((PS, PS), 255.0); top[:HALF] = TEX[r0:r0 + HALF]; top[HALF + 12:] = CLA[r0:r0 + PS - HALF - 12]
        sp[:wipe] = top[HALF - wipe:HALF] if wipe else sp[:0]
        if a_split >= 1: sp = top
        else:
            g = int(round(12 * a_split)); sp[wipe:wipe + g] = 255
        p = sp
    if a_back > 0: p = p * (1 - a_back) + ORIG * a_back
    pan = np.clip(np.round(p + DITHER), 0, 255).astype(np.uint8)
    img = Image.new('RGB', (W, H), 'white'); img.paste(Image.fromarray(pan).convert('RGB'), (PX, PY))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # headlines
    def half(w, first):                       # out in the first 45% of a transition, in after it
        a, b = T[w]; m = a + 0.45 * (b - a)
        return ramp(t, a, m) if first else ramp(t, m, b)
    headline(d, TEX_LINES, a_tex * (1 - half('cla', True)))
    headline(d, CLA_LINES, half('cla', False) * (1 - half('split', True)))
    if a_split > 0:
        al = half('split', False) * (1 - a_back)
    if a_split > 0 and al > 0:
        f = font(700, 76); d.text((72, 120), 'Texture', font=f, fill=(*ORANGE, int(255 * al)))
        x = 72 + d.textlength('Texture', font=f); d.text((x, 120), ' vs ', font=f, fill=(*INK, int(255 * al)))
        x += d.textlength(' vs ', font=f); d.text((x, 120), 'Clarity', font=f, fill=(*BLUE, int(255 * al)))
        lab = font(600, 40); la = int(255 * min(1, max(0, (t - T['split'][1]) / 0.4)) * (1 - a_back))
        for txt, y in ([] if la == 0 else
                        [('Texture: small details', PY + 24), ('Clarity: the whole photo', PY + HALF + 12 + 24)]):
            tw = d.textlength(txt, font=lab)
            d.rounded_rectangle((PX + 24, y, PX + 24 + tw + 36, y + 60), radius=30, fill=(255, 255, 255, la))
            d.text((PX + 42, y + 30), txt, font=lab, fill=(*INK, la), anchor='lm')
    # legend, visible whenever a change map is on screen
    lg = max(a_tex, a_cla) * (1 - a_back)
    if lg > 0:
        al = int(255 * lg); x = 72; y = PY + PS + 34; f = font(400, 30)
        for sw, txt in [((128, 128, 128), 'No change'), ((255, 255, 255), 'Brighter'), ((0, 0, 0), 'Darker')]:
            d.rectangle((x, y, x + 30, y + 30), fill=(*sw, al), outline=(*INK, al), width=2)
            d.text((x + 44, y + 15), txt, font=f, fill=(*GREY, al), anchor='lm'); x += 44 + d.textlength(txt, font=f) + 40
    img = Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')
    return img

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        for x in sys.argv[1:]: frame(float(x)).save(_os.path.join(OUT, f'wrap_still_{x}.png'))
    else:
        for i in range(int(round(TOTAL * FPS))): frame(i / FPS).save(f'{FRAMES}/f{i:04d}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{FRAMES}/f%04d.png',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-tune', 'grain', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', _os.path.join(OUT, 'Texture vs Clarity wrap-up.mp4')], check=True)
        print('video done', TOTAL, 's')
