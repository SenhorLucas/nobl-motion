"""Paths and brand values for the Lightroom-sliders renderers. Everything else imports from here.

Defaults assume nobl-motion sits at lucas-os/repos/nobl-motion. Override with environment variables:
LUCAS_OS (the lucas-os checkout), LR_EXPORTS (folder with the Lightroom export folders: tone,
highlights, clarity-2), LR_OUT (where renders go).
"""
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
LUCAS_OS = Path(os.environ.get('LUCAS_OS', REPO.parents[1]))
EXPORTS = os.environ.get('LR_EXPORTS', str(LUCAS_OS / 'work' / 'tmp'))
OUT = os.environ.get('LR_OUT', str(REPO / 'renders' / 'lightroom-sliders'))
CACHE = os.path.join(OUT, '.cache')
DATA = str(HERE / 'data')
os.makedirs(CACHE, exist_ok=True)

# ---- brand: colours read from brand/tokens.css, never typed here ----
_TOKENS = dict(re.findall(r'--([\w-]+):\s*(#[0-9A-Fa-f]{6})', (REPO / 'brand' / 'tokens.css').read_text()))


def token(name: str) -> tuple[int, int, int]:
    h = _TOKENS[name].lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---- fonts: static Outfit instances made once from the repo's variable font ----
def _font_pattern() -> str:
    pattern = os.path.join(CACHE, 'Outfit-%d.ttf')
    for w in (400, 600, 700):
        if not os.path.exists(pattern % w):
            from fontTools.ttLib import TTFont
            from fontTools.varLib.instancer import instantiateVariableFont
            inst = instantiateVariableFont(TTFont(REPO / 'assets' / 'fonts' / 'Outfit-Variable.ttf'), {'wght': w})
            inst.save(pattern % w)
    return pattern


FONT_PATTERN = _font_pattern()
