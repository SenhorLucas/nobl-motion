"""Small colour helpers shared by the renderers."""
import numpy as np


def lin(v):
    """8-bit sRGB code values to linear light."""
    v = np.asarray(v) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def Lstar(v):
    """8-bit sRGB code values to L*."""
    Y = lin(v)
    return np.where(Y > 216 / 24389, 116 * np.cbrt(Y) - 16, Y * 24389 / 27)
