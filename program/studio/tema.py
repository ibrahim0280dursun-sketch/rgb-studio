"""Temalar: 8 temel renkten bütün arayüz renkleri (BG, CARD, ACC ...) türetilir.
DİKKAT: apply_theme bu renkleri, onları içe aktarmış bütün studio modüllerine de yazar (_temayi_yay).
Böylece her modül renkleri 'from .tema import CARD' ile kullanabilir.

Bağlı olduğu modüller: yok
"""


# ----------------------------------------------------------------------------
# Temalar: 6 temel renkten bütün arayüz renkleri türetilir
# ----------------------------------------------------------------------------
THEME_KEYS = (("bg", "Arka plan"), ("card", "Kart"), ("surface", "Yüzey"), ("line", "Çizgi"),
              ("accent", "Vurgu"), ("text", "Yazı"), ("danger", "Sil / vazgeç"), ("success", "Kaydet / onay"))
BUILTIN_THEMES = {   # alfabetik
    "Aydınlık": {"bg": "#eceef4", "card": "#ffffff", "surface": "#e4e7ef", "line": "#c9cfdc",
                 "accent": "#6d4aff", "text": "#1b1f2e", "danger": "#d63a3a", "success": "#1f9d55"},
    "Karanlık": {"bg": "#0e1014", "card": "#16191f", "surface": "#1f232b", "line": "#2d333d",
                 "accent": "#3b82f6", "text": "#e6e9ef", "danger": "#d9443f", "success": "#22a35a"},
    "Mor": {"bg": "#0d0817", "card": "#170f26", "surface": "#21163a", "line": "#33245a",
            "accent": "#8b5cf6", "text": "#f1ebff", "danger": "#d7434f", "success": "#2fa36b"},
}
BG = CARD = CARD2 = LINE = ACC = ACC_H = DANGER = SUCCESS = PINK = GREEN = TXT = MUTED = CANVAS_BG = GRID1 = GRID2 = GRID3 = ""
IS_LIGHT = False


def _hx(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(x)))) for x in c)


def _mixhex(a, b, t):
    a, b = hex_to_rgb(a), hex_to_rgb(b)
    return _hx([x + (y - x) * t for x, y in zip(a, b)])


def luminance(h):
    r, g, b = hex_to_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def theme_full(colors):
    """Eksik renkleri (ör. eski kullanıcı temalarında 'danger' / 'success') Mor temadan tamamlar."""
    return {k: (colors or {}).get(k) or BUILTIN_THEMES["Mor"][k] for k, _ in THEME_KEYS}


def apply_theme(colors):
    """Temanın 8 rengini bütün arayüz renklerine çevirir (çağrıldıktan sonra arayüz yeniden kurulur)."""
    global BG, CARD, CARD2, LINE, ACC, ACC_H, DANGER, SUCCESS, PINK, GREEN, TXT, MUTED, CANVAS_BG, BG_RGB, IS_LIGHT, GRID1, GRID2, GRID3
    c = theme_full(colors)
    IS_LIGHT = luminance(c["bg"]) > 0.55
    BG, CARD, CARD2, LINE, ACC, TXT = c["bg"], c["card"], c["surface"], c["line"], c["accent"], c["text"]
    DANGER, SUCCESS = c["danger"], c["success"]      # sil / vazgeç / gizle ve kaydet / onayla düğmeleri
    ACC_H = _mixhex(ACC, "#000000" if IS_LIGHT else "#ffffff", 0.25)
    MUTED = _mixhex(TXT, CARD, 0.42)
    PINK = "#b4239f" if IS_LIGHT else "#e879f9"
    GREEN = "#15803d" if IS_LIGHT else "#86efac"
    # LED önizlemesi her temada koyu zeminde: ışıklar ancak öyle doğru görünür
    CANVAS_BG = "#15161c" if IS_LIGHT else _mixhex(BG, "#000000", 0.45)
    GRID1 = _mixhex(CANVAS_BG, ACC, 0.10)
    GRID2 = _mixhex(CANVAS_BG, ACC, 0.22)
    GRID3 = _mixhex(CANVAS_BG, ACC, 0.45)
    BG_RGB = hex_to_rgb(CANVAS_BG)
    _temayi_yay()


_TEMA_ADLARI = ("BG", "CARD", "CARD2", "LINE", "ACC", "ACC_H", "DANGER", "SUCCESS", "PINK", "GREEN", "TXT", "MUTED", "CANVAS_BG",
                "GRID1", "GRID2", "GRID3", "BG_RGB", "IS_LIGHT")


def _temayi_yay():
    """Tema renklerini, onları 'from .tema import ...' ile almış bütün studio modüllerine yazar."""
    import sys
    paket = __name__.rpartition(".")[0]
    g = globals()
    for ad, mod in list(sys.modules.items()):
        if mod is None or mod is sys.modules.get(__name__) or not ad.startswith(paket + "."):
            continue
        for k in _TEMA_ADLARI:
            if k in vars(mod):
                setattr(mod, k, g[k])


FONT = ("Segoe UI", 11)
FONT_B = ("Segoe UI Semibold", 11)
FONT_S = ("Segoe UI Semibold", 9)
FONT_T = ("Segoe UI Semibold", 22)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BG_RGB = (0, 0, 0)
apply_theme(BUILTIN_THEMES["Mor"])
