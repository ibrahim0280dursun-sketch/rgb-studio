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
# Düğme davranışı (temayla birlikte saklanır, tema düzenleyiciden ayarlanır): (anahtar, ad, en az, en çok, varsayılan)
THEME_OPTS = (("anim_ms", "Animasyon süresi (ms, 0 = kapalı)", 0, 400, 140),
              ("hover", "Üzerine gelince açılma (%)", 0, 60, 18),
              ("press", "Tıklayınca koyulaşma (%)", 0, 60, 22),
              ("outline", "Düğme çerçevesi (px)", 0, 6, 3))
ANIM_MS, HOVER_PCT, PRESS_PCT, OUTLINE_PX = 140, 18, 22, 3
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
    """Eksik renkleri (ör. eski kullanıcı temalarında 'danger' / 'success') Mor temadan, eksik düğme ayarlarını
    varsayılanlardan tamamlar."""
    out = {k: (colors or {}).get(k) or BUILTIN_THEMES["Mor"][k] for k, _ in THEME_KEYS}
    for k, _, lo, hi, d in THEME_OPTS:
        try:
            out[k] = int(max(lo, min(hi, float((colors or {}).get(k, d)))))
        except (TypeError, ValueError):
            out[k] = d
    return out


THEME_CODE_PREFIX = "RGBSTUDIO-TEMA:"


def theme_to_code(name, colors):
    """Temayı paylaşılabilir tek satırlık koda çevirir (dosyaya da aynı JSON yazılır)."""
    import base64
    import json
    data = json.dumps({"rgb_studio_tema": 1, "name": str(name), "colors": theme_full(colors)},
                      ensure_ascii=False, separators=(",", ":"))
    return THEME_CODE_PREFIX + base64.urlsafe_b64encode(data.encode("utf-8")).decode("ascii")


def theme_from_text(text):
    """Paylaşım kodundan ya da tema dosyasının JSON'undan (ad, renkler) döndürür; geçersizse ValueError."""
    import base64
    import json
    import re
    t = str(text or "").strip()
    try:
        if t.startswith(THEME_CODE_PREFIX):
            raw = t[len(THEME_CODE_PREFIX):].strip()
            t = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8")
        d = json.loads(t)
    except Exception:
        raise ValueError("Bu bir RGB Studio teması değil.")
    cols = d.get("colors") if isinstance(d, dict) else None
    if not isinstance(cols, dict):
        raise ValueError("Bu bir RGB Studio teması değil.")
    for k, _ in THEME_KEYS:
        if k in cols and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(cols[k])):
            raise ValueError(f"Temadaki '{k}' rengi geçersiz.")
    if not any(k in cols for k, _ in THEME_KEYS):
        raise ValueError("Temada hiç renk yok.")
    name = str(d.get("name") or "Paylaşılan tema").strip()[:40] or "Paylaşılan tema"
    return name, theme_full(cols)


def apply_theme(colors):
    """Temanın 8 rengini bütün arayüz renklerine çevirir (çağrıldıktan sonra arayüz yeniden kurulur)."""
    global BG, CARD, CARD2, LINE, ACC, ACC_H, DANGER, SUCCESS, PINK, GREEN, TXT, MUTED, CANVAS_BG, BG_RGB, IS_LIGHT, GRID1, GRID2, GRID3
    global ANIM_MS, HOVER_PCT, PRESS_PCT, OUTLINE_PX
    c = theme_full(colors)
    ANIM_MS, HOVER_PCT, PRESS_PCT, OUTLINE_PX = c["anim_ms"], c["hover"], c["press"], c["outline"]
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
                "GRID1", "GRID2", "GRID3", "BG_RGB", "IS_LIGHT", "ANIM_MS", "HOVER_PCT", "PRESS_PCT", "OUTLINE_PX")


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
