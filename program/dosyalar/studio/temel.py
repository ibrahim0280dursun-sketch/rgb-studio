"""Renk yardımcıları: clamp, kirp, isikla, hsv, hue_rotate, mix, scale, add ve sabit renkler (BLACK, WHITE).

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


# Aşağıdakiler saniyede yüz binlerce kez çağrılır (LED x kare): döngü ve iç işlev yerine üç bileşen açık yazılır
def kirp(cols):
    """Renk listesini 0-255 tam sayılara çevirir."""
    return [(0 if r < 0 else 255 if r > 255 else int(r), 0 if g < 0 else 255 if g > 255 else int(g),
             0 if b < 0 else 255 if b > 255 else int(b)) for r, g, b in cols]


def isikla(cols, k):
    """Renkleri k ile çarpıp 0-255 tam sayılara çevirir: kirp([scale(c, k) for c in cols]) ile aynı sonuç, tek geçişte."""
    return [(0 if (r := x * k) < 0 else 255 if r > 255 else int(r), 0 if (g := y * k) < 0 else 255 if g > 255 else int(g),
             0 if (b := z * k) < 0 else 255 if b > 255 else int(b)) for x, y, z in cols]


def hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, 0.0 if s < 0.0 else 1.0 if s > 1.0 else s, 0.0 if v < 0.0 else 1.0 if v > 1.0 else v)
    return (r * 255, g * 255, b * 255)


def hue_rotate(c, d):
    """Rengin tonunu d kadar (1.0 = tam tur) döndürür; doygunluk ve parlaklık aynı kalır (beyaz / siyah değişmez)."""
    h, s, v = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, x / 255)) for x in c])
    return hsv(h + d, s, v)


def mix(c1, c2, t):
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    (r, g, b), (r2, g2, b2) = c1, c2
    return (r + (r2 - r) * t, g + (g2 - g) * t, b + (b2 - b) * t)


def scale(c, k):
    r, g, b = c
    return (r * k, g * k, b * k)


def add(c1, c2):
    (r, g, b), (r2, g2, b2) = c1, c2
    return (min(255, r + r2), min(255, g + g2), min(255, b + b2))
