"""Whites -100 step by step, as transfer plots in pairs (linear axes, sRGB-encoded axes).

1. linear light   2. + tone map   3. + Whites -100   4. + Whites -100 + tone map

Everything is Lightroom's own, measured on the float chart SF-none (scene-referred input, mid-grey 0.18):
the tone map is the base export's rendering of the probe; 4 is the Whites -100 export; 3 is that export run
back through the measured base rendering (the scene light Lightroom must have tone-mapped to produce it).

    python whites/plots.py            # -> renders/lightroom-sliders/Whites plot 1-4 linear|srgb.png + sheet (float chart)
    python whites/plots.py raw        # -> Whites raw steps - linear|stops|srgb.png (S5IIX raws, data/whites_s5iix.json)
"""
import sys as _sys, os as _os; _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from settings import DATA, FONT_PATTERN, OUT, token
import json
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from colr.charts import lightness_to_luminance, luminance_to_lightness
from PIL import Image

hexc = lambda c: '#%02x%02x%02x' % tuple(c)
COL, INK, MUTED, FAINT, PAPER = (hexc(token(k)) for k in ('kodachrome-green-deep', 'ink', 'ink-muted', 'ink-faint', 'surface'))
FP = {w: font_manager.FontProperties(fname=FONT_PATTERN % w) for w in (400, 600, 700)}
for w in FP: font_manager.fontManager.addfont(FONT_PATTERN % w)

GREY, XMAX = 0.18, 0.18 * 2 ** 5
e = json.load(open(_os.path.join(DATA, 'whites.json')))['curves']['SF-none']['probe']
stops = np.array(e['in']); x = GREY * 2.0 ** stops                         # scene light of each probe sample
base_L = np.maximum.accumulate(np.array(e['0'])); w_L = np.array(e['-100'])
tone = lightness_to_luminance(base_L)                                       # 2: display light, Lightroom's tone map
both = lightness_to_luminance(w_L)                                          # 4: display light at Whites -100
eff = GREY * 2.0 ** np.interp(w_L, base_L + np.arange(base_L.size) * 1e-6, stops)   # 3: scene light behind 4


def srgb(v):
    """sRGB encoding, extended above 1 with the same power law."""
    v = np.asarray(v, float)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.abs(v) ** (1 / 2.4) - 0.055)


PLOTS = [  # n, title, y data, y is display light?, reference (label, y)
    (1, 'Linear light', x, False, None),
    (2, 'Linear light + tone map', tone, True, ('Linear light', x)),
    (3, 'Linear light + Whites −100', eff, False, ('Linear light', x)),
    (4, 'Linear light + Whites −100 + tone map', both, True, ('Linear light + tone map', tone)),
]


def plot(n, title, y, display, ref, enc):
    f = srgb if enc else (lambda v: np.asarray(v, float))
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100, facecolor=PAPER); ax = fig.add_axes([.13, .12, .8, .7])
    ymax = 1.0 if display else XMAX
    ax.set_xlim(0, f(XMAX)); ax.set_ylim(0, f(ymax) * 1.02)
    for v, lab in [(GREY, 'mid-grey 0.18'), (1.0, '1.0')]:                  # guides
        ax.axvline(f(v), color=FAINT, lw=1.5, zorder=0)
        ax.text(f(v), f(ymax) * 1.025, lab, fontproperties=FP[400], fontsize=17, color=MUTED, ha='center', va='bottom')
        if v <= ymax: ax.axhline(f(v), color=FAINT, lw=1.5, zorder=0)
    if ref:
        m = (ref[1] <= ymax * 1.001)
        ax.plot(f(x[m]), f(ref[1][m]), color=MUTED, lw=2.5, ls=(0, (2, 3)), zorder=2, label=ref[0])
    ax.plot(f(x), f(y), color=COL, lw=4, zorder=3, solid_capstyle='round', label=title)
    if ref:
        lg = ax.legend(loc='lower right' if display else 'upper left', prop=FP[600], fontsize=18, frameon=True,
                       facecolor=PAPER, edgecolor='none', handlelength=2.4, borderpad=.8)
        for t in lg.get_texts(): t.set_fontsize(18); t.set_color(INK)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=17)
    for lab in ax.get_xticklabels() + ax.get_yticklabels(): lab.set_fontproperties(FP[400]); lab.set_fontsize(17)
    enc_txt = 'sRGB-encoded' if enc else 'linear'
    ax.set_xlabel(f'Scene light ({enc_txt})', fontproperties=FP[600], fontsize=21, color=INK, labelpad=12)
    ax.set_ylabel(f'{"Display" if display else "Scene"} light ({enc_txt})', fontproperties=FP[600], fontsize=21, color=INK, labelpad=12)
    fig.text(.13, .93, f'{n}. {title}', fontproperties=FP[700], fontsize=34, color=INK)
    fig.text(.13, .885, f'{"sRGB-encoded" if enc else "Linear"} axes · measured in Lightroom, 32-bit float chart, up to +5 stops',
             fontproperties=FP[400], fontsize=18, color=MUTED)
    path = _os.path.join(OUT, f'Whites plot {n} {"srgb" if enc else "linear"}.png')
    fig.savefig(path, facecolor=PAPER); plt.close(fig); return path


def plot_near_white():
    """5. Display L* before -> after Whites -100, near white: 16-bit chart, float chart, Lucas's raw (all measured)."""
    D = json.load(open(_os.path.join(DATA, 'whites.json')))['curves']
    P = json.load(open(_os.path.join(DATA, 'whites_photos.json')))['blown']
    r = D['R-ramp']['ramp']; series = [('16-bit chart (ramp)', np.array(r['0']), np.array(r['-100']), INK, '-')]
    series.append(('32-bit float chart', base_L, w_L, MUTED, (0, (2, 3))))
    pb = np.array(P['bins']) + .25; pv = np.array([np.nan if q is None else q for q in P['-100']]); ok = ~np.isnan(pv)
    series.append(('Your blown raw', pb[ok], pv[ok], COL, '-'))
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100, facecolor=PAPER); ax = fig.add_axes([.13, .12, .8, .7])
    ax.plot([85, 100], [85, 100], color=FAINT, lw=2, zorder=0)
    for lab, xi, yi, c, ls in series:
        m = xi >= 85; ax.plot(xi[m], yi[m], color=c, lw=4 if c == COL else 3, ls=ls, label=lab, zorder=3)
    ax.set_xlim(85, 100.2); ax.set_ylim(75, 100.2); ax.axvline(100, color=FAINT, lw=1.5); ax.axhline(100, color=FAINT, lw=1.5)
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    for s_ in ('left', 'bottom'): ax.spines[s_].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=17)
    for lab in ax.get_xticklabels() + ax.get_yticklabels(): lab.set_fontproperties(FP[400]); lab.set_fontsize(17)
    ax.set_xlabel('Display L* at Whites 0', fontproperties=FP[600], fontsize=21, color=INK, labelpad=12)
    ax.set_ylabel('Display L* at Whites −100', fontproperties=FP[600], fontsize=21, color=INK, labelpad=12)
    lg = ax.legend(loc='upper left', prop=FP[600], frameon=True, facecolor=PAPER, edgecolor='none', handlelength=2.4, borderpad=.8)
    for t in lg.get_texts(): t.set_fontsize(18); t.set_color(INK)
    fig.text(.13, .93, '5. Whites −100 near white', fontproperties=FP[700], fontsize=34, color=INK)
    fig.text(.13, .885, 'Display L*, measured · the float chart stops short of white (+6 stops = L*99.9)',
             fontproperties=FP[400], fontsize=18, color=MUTED)
    path = _os.path.join(OUT, 'Whites plot 5 near white.png'); fig.savefig(path, facecolor=PAPER); plt.close(fig); return path


# ---- Raw files: Lumix S5IIX chart, 11 exposures, Adobe Standard at Whites 0 and -100 (data/whites_s5iix.json) ----
GREEN_CLIP, LAST_CLIP = 2.80, 4.06        # stops above the metered grey where the sensor's green, then red, channel saturates


def raw_curves():
    R = json.load(open(_os.path.join(DATA, 'whites_s5iix.json'))); P = np.array([q[:4] for q in R['points']], float)
    xs, L0, L1, nc = P.T
    bins = np.round(np.arange(-6, 6.01, 0.1), 2); c0, c1 = [], []
    for b in bins:
        m = abs(xs - b) < 0.1
        c0.append(np.median(L0[m]) if m.sum() >= 2 else np.nan); c1.append(np.median(L1[m]) if m.sum() >= 2 else np.nan)
    c0, c1 = np.array(c0), np.array(c1); ok = ~np.isnan(c0) & ~np.isnan(c1)
    st = bins[ok]; k = np.array([1, 2, 3, 2, 1]) / 9                    # light smoothing over half a stop
    def smooth(c):
        pad = np.r_[[c[0]] * 2, c, [c[-1]] * 2]; return np.maximum.accumulate(np.minimum(np.convolve(pad, k, 'valid'), 100))
    c0, c1 = smooth(c0[ok]), smooth(c1[ok])
    inv = c0 < 99.9                                                     # where the tone map can be undone
    eff = np.interp(c1, c0[inv] + np.arange(inv.sum()) * 1e-6, st[inv], left=np.nan, right=np.nan)
    eff[c1 >= c0[inv].max()] = np.nan
    return dict(points=(xs, L0, L1, nc), stops=st, tone=lightness_to_luminance(c0), both=lightness_to_luminance(c1), eff=eff)


def plot_raw_steps(mode):
    C = raw_curves(); st = C['stops']; xs, L0, L1, nc = C['points']
    lin = lambda s: GREY * 2.0 ** np.asarray(s, float)
    if mode == 'linear':
        fx = lin; fd = lambda Y: Y; fs = lin; xlab, dlab, slab, xlim = 'Scene light (linear, metered grey = 0.18)', 'Display light (linear)', 'Scene light (linear)', (0, lin(5))
    elif mode == 'stops':
        fx = lambda s: np.asarray(s, float); fd = lambda Y: luminance_to_lightness(Y); fs = fx
        xlab, dlab, slab, xlim = 'Scene stops above the metered grey', 'Display L*', 'Scene stops', (-6, 6)
    else:
        fx = lambda s: srgb(lin(s)); fd = srgb; fs = fx; xlab, dlab, slab, xlim = 'Scene light (sRGB-encoded)', 'Display light (sRGB-encoded)', 'Scene light (sRGB-encoded)', (0, float(srgb(lin(5))))
    steps = [(1, 'Linear light', st, False, None), (2, 'Linear light + tone map', C['tone'], True, ('Linear light', st, False)),
             (3, 'Linear light + Whites −100', C['eff'], False, ('Linear light', st, False)),
             (4, 'Linear light + Whites −100 + tone map', C['both'], True, ('Linear light + tone map', C['tone'], True))]
    fig, axes = plt.subplots(2, 2, figsize=(21.6, 21.6), dpi=100, facecolor=PAPER); fig.subplots_adjust(left=.07, right=.97, top=.86, bottom=.06, wspace=.2, hspace=.28)
    WARN = hexc(token('kodachrome-red-deep'))
    for ax, (n, title, y, display, ref) in zip(axes.ravel(), steps):
        f = fd if display else fs
        if mode == 'stops' and display: ymax = 100
        elif display: ymax = float(fd(1.0))
        else: ymax = xlim[1]
        if display:                                                     # the measured patches
            Ls = L0 if n == 2 else L1
            for sel, col, lab in [(nc == 0, FAINT, 'patch, no channel clipped'), ((nc > 0) & (nc < 3), WARN, 'patch, some channels clipped'), (nc == 3, INK, 'patch, all channels clipped')]:
                ax.scatter(fx(xs[sel]), fd(lightness_to_luminance(Ls[sel])), s=22, color=col, zorder=2, label=lab, edgecolors='none')
        if ref:
            if ref[2]: ry = fd(ref[1])                                      # a display curve
            elif display: ry = fd(np.minimum(lin(ref[1]), 1.0))             # linear light shown as it is, clipped at white
            else: ry = fs(ref[1])
            ax.plot(fx(st), ry, color=MUTED, lw=2.5, ls=(0, (2, 3)), zorder=3, label=ref[0] + (' (no tone map)' if display and not ref[2] else ''))
        yy = y                                                          # fs takes stops, fd takes display light
        ax.plot(fx(st), f(yy), color=COL, lw=4, zorder=4, label=title)
        for v, lab in [(0, 'metered grey'), (GREEN_CLIP, 'green clips'), (LAST_CLIP, 'all clip')]:
            ax.axvline(fx(v), color=FAINT if v == 0 else MUTED, lw=1.5, ls='-' if v == 0 else (0, (6, 4)), zorder=1)
            ax.text(fx(v), (ymax if not (mode == 'stops' and not display) else 6) * 1.01 if mode != 'stops' or display else 6.1, lab,
                    fontproperties=FP[400], fontsize=16, color=MUTED, ha='center', va='bottom')
        ax.set_xlim(*xlim)
        if mode == 'stops' and not display: ax.set_ylim(-6, 6)
        else: ax.set_ylim(0, ymax * 1.02)
        for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
        for s_ in ('left', 'bottom'): ax.spines[s_].set_color(MUTED)
        ax.tick_params(colors=MUTED, labelsize=16)
        for lab in ax.get_xticklabels() + ax.get_yticklabels(): lab.set_fontproperties(FP[400]); lab.set_fontsize(16)
        ax.set_xlabel(xlab, fontproperties=FP[600], fontsize=19, color=INK, labelpad=10)
        ax.set_ylabel(dlab if display else slab, fontproperties=FP[600], fontsize=19, color=INK, labelpad=10)
        ax.set_title(f'{n}. {title}', fontproperties=FP[700], fontsize=26, color=INK, loc='left', pad=34)
        lg = ax.legend(loc='lower right' if (display or mode == 'stops') else 'upper left', prop=FP[600], frameon=True, facecolor=PAPER, edgecolor='none', borderpad=.7)
        for t in lg.get_texts(): t.set_fontsize(15); t.set_color(INK)
    names = {'linear': 'linear axes', 'stops': 'scene in stops, display in L*', 'srgb': 'sRGB-encoded axes'}
    fig.text(.07, .962, f'Whites −100 on raws, step by step · {names[mode]}', fontproperties=FP[700], fontsize=36, color=INK)
    fig.text(.07, .94, 'Lumix S5IIX, Adobe Standard, ColorChecker SG greys across 11 exposures · step 3 is step 4 undone through step 2, '
             'so it ends where step 2 reaches white', fontproperties=FP[400], fontsize=18, color=MUTED)
    path = _os.path.join(OUT, f'Whites raw steps - {mode}.png'); fig.savefig(path, facecolor=PAPER); plt.close(fig); return path


if __name__ == '__main__' and _sys.argv[1:] == ['raw']:
    for m in ('linear', 'stops', 'srgb'): print(plot_raw_steps(m))
    _sys.exit()

if __name__ == '__main__':
    print(plot_near_white())
    paths = [plot(*p, enc=enc) for p in PLOTS for enc in (False, True)]
    ims = [Image.open(p).convert('RGB') for p in paths]; w, h = ims[0].size
    sheet = Image.new('RGB', (2 * w, 4 * h), PAPER)
    for i, im in enumerate(ims): sheet.paste(im, ((i % 2) * w, (i // 2) * h))
    sheet.resize((w, 2 * h)).save(_os.path.join(OUT, 'whites_plots_sheet.png')); print('\n'.join(paths))
