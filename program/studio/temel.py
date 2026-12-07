"""Renk yardımcıları: clamp, hsv, hue_rotate, mix, scale, add ve sabit renkler (BLACK, WHITE).

Bağlı olduğu modüller: yok
"""

import colorsys


BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


# ----------------------------------------------------------------------------
# Yardımcılar
# ----------------------------------------------------------------------------
def clamp(x):
    return max(0, min(255, int(x)))


def hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (r * 255, g * 255, b * 255)


def hue_rotate(c, d):
    """Rengin tonunu d kadar (1.0 = tam tur) döndürür; doygunluk ve parlaklık aynı kalır (beyaz / siyah değişmez)."""
    h, s, v = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, x / 255)) for x in c])
    return hsv(h + d, s, v)


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


def scale(c, k):
    return tuple(x * k for x in c)


def add(c1, c2):
    return tuple(min(255, a + b) for a, b in zip(c1, c2))
