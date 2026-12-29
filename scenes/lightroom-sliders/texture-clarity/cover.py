import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import CACHE, DATA, EXPORTS, FONT_PATTERN, LUCAS_OS, OUT, token
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FRAMES = _os.path.join(CACHE, 'frames_cover'); os.makedirs(FRAMES, exist_ok=True)
F = FONT_PATTERN
font = lambda w, s: ImageFont.truetype(F % w, s)
W, H, FPS = 1080, 1440, 30
TEX = Image.open(_os.path.join(DATA, 'cover2_tex.png')).convert('RGB').resize((1080, 720), Image.LANCZOS).crop((0, 4, 1080, 716))
CLA = Image.open(_os.path.join(DATA, 'cover2_clar.png')).convert('RGB').resize((1080, 720), Image.LANCZOS).crop((0, 4, 1080, 716))
TOP_Y, BOT_Y, IH = 0, 728, 712

def ease(t): t = min(1, max(0, t)); return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2
def back(t):                                  # ease-out with a small overshoot, for the "vs" pop
    t = min(1, max(0, t)); c = 1.70158; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

# beats: "Texture." 0.0, "Versus." 0.9, "Clarity." 1.6
T_TEX, T_VS, T_CLA, TOTAL = 0.05, 0.9, 1.6, 2.6
BIG = font(700, 190)

def shadow_text(img, xy, txt, f, alpha, anchor):
    if alpha <= 0: return
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((xy[0], xy[1] + 4), txt, font=f, fill=(0, 0, 0, int(128 * alpha)), anchor=anchor)
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    fg = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(fg).text(xy, txt, font=f, fill=(255, 255, 255, int(255 * alpha)), anchor=anchor)
    img.alpha_composite(fg)

def frame(t):
    img = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    a = ease((t - T_TEX) / 0.45); b = ease((t - T_CLA) / 0.45)
    if a > 0: img.paste(TEX, (int(round(-W * (1 - a))), TOP_Y))          # top map slides in from the left
    if b > 0: img.paste(CLA, (int(round(W * (1 - b))), BOT_Y))           # bottom map slides in from the right
    lab_a = ease((t - T_TEX - 0.15) / 0.4)
    if lab_a > 0:
        shadow_text(img, (64, 56), 'LIGHTROOM', font(600, 32), lab_a, 'la')
    ta = ease((t - T_TEX - 0.1) / 0.4); shadow_text(img, (W / 2, 728 - 56 - 40 * (1 - ta)), 'Texture', BIG, ta, 'ms')
    ca = ease((t - T_CLA - 0.1) / 0.4); shadow_text(img, (W / 2, 728 + 56 + 40 * (1 - ca)), 'Clarity', BIG, ca, 'mt')
    s = back((t - T_VS) / 0.3)
    if t >= T_VS:
        fs = max(1, int(52 * s)); f = font(600, fs); d = ImageDraw.Draw(img)
        tw = d.textlength('vs', font=f); h = 72 * s; pw = tw + 64 * s
        d.rounded_rectangle((W / 2 - pw / 2, 720 - h / 2, W / 2 + pw / 2, 720 + h / 2), radius=h / 2, fill=(255, 255, 255))
        d.text((W / 2, 720), 'vs', font=f, fill=(17, 17, 17), anchor='mm')
    return img.convert('RGB')

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        for x in sys.argv[1:]: frame(float(x)).save(_os.path.join(OUT, f'cover_still_{x}.png'))
    else:
        for i in range(int(round(TOTAL * FPS))): frame(i / FPS).save(f'{FRAMES}/f{i:04d}.png', compress_level=1)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', f'{FRAMES}/f%04d.png',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-tune', 'grain', '-pix_fmt', 'yuv420p',
                        '-movflags', '+faststart', _os.path.join(OUT, 'Cover animation.mp4')], check=True)
        print('video done', TOTAL, 's')
