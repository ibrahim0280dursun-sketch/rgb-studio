"""Renk uyumu (Tema sayfası): masaüstündeki Wallpaper Engine duvar kağıdının rengini bulur ve temanın vurgu renklerine
okunur parlaklıkta çevirir. Yalnızca hesap yapar, dosyaya yazmaz; ne zaman uygulanacağı: Kopru._renk_uygula.

Bağlı olduğu modüller: duvar_studio (ekran, kutuphane, proje), tema
"""

import colorsys
import json
import os

from PIL import Image

from .duvar_studio.ekran import ana_sira  # noqa: F401  (Kopru buradan alır)
from .duvar_studio.kutuphane import _icindeki, _proje, RESIM
from .duvar_studio.proje import BAS
from .tema import COLOR_RE, hex_to_rgb

RENKLI = .1                # en büyük - en küçük kanal: bunun altı siyah / gri, yani renk belirtilmemiş sayılır
TONLAR, ESIK = 24, .0002   # önizleme: ton kovası sayısı ve en az renklilik (cizim.js palet ile aynı kural)


def acik_duvar(ayar, ana):
    """Ana ekrandaki duvar kağıdının klasörü ya da "". ayar: proje.we_ayari; ana: ana ekranın Windows'taki sırası."""
    secili = ayar.get("selectedwallpapers") if isinstance(ayar, dict) else None
    if not isinstance(secili, dict):
        return ""
    d = secili.get("Monitor0" if ayar.get("layout") else f"Monitor{ana}") or secili.get("Monitor0")
    dosya = d.get("file") if isinstance(d, dict) else None
    return os.path.dirname(dosya) if isinstance(dosya, str) else ""


def _hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in rgb)


def _renkli(h):
    return isinstance(h, str) and COLOR_RE.fullmatch(h) and max(hex_to_rgb(h[:7])) - min(hex_to_rgb(h[:7])) >= RENKLI * 255


def _yazili(p):
    """project.json'daki schemecolor ("r g b", 0..1). Bazı dosyalarda sayının sonunda fazladan nokta var."""
    try:
        r, g, b = (float(x.rstrip(".")) for x in p["general"]["properties"]["schemecolor"]["value"].split())
        return _hex((r, g, b))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _tasarim(klasor):
    """Duvar kağıdı sayfasında yapılmışsa kaydedilen iki renk."""
    try:
        with open(os.path.join(klasor, "tasarim.js"), encoding="utf-8") as f:
            v = json.loads(f.read().strip().removeprefix(BAS.strip()).rstrip(";"))["arkaRenk"]
        return v if isinstance(v, list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _resim(yol):
    """Önizleme resminin en baskın bir ya da iki tonu; renksizse []."""
    try:
        with Image.open(yol) as im:
            b = im.convert("RGB").resize((64, 36)).tobytes()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return []
    kova = [0.0] * TONLAR
    for i in range(0, len(b), 3):
        c = (max(b[i:i + 3]) - min(b[i:i + 3])) / 255
        if c >= .05:
            kova[int(colorsys.rgb_to_hls(*(x / 255 for x in b[i:i + 3]))[0] * TONLAR) % TONLAR] += c * c
    if sum(kova) < len(b) / 3 * ESIK:
        return []
    bir = kova.index(max(kova))
    uzak = [v if min(abs(i - bir), TONLAR - abs(i - bir)) >= 3 else 0 for i, v in enumerate(kova)]
    iki = uzak.index(max(uzak))
    return [_hex(colorsys.hls_to_rgb((i + .5) / TONLAR, .5, 1)) for i in ([bir, iki] if uzak[iki] > kova[bir] * .12 else [bir])]


def duvar_rengi(klasor):
    """Duvar kağıdının (birinci, ikinci ya da None) rengi; belirgin rengi yoksa None."""
    if not klasor:
        return None
    p = _proje(klasor)
    onizleme = _icindeki(klasor, p.get("preview"))
    for bul in (lambda: [_yazili(p)], lambda: _tasarim(klasor), lambda: _resim(onizleme) if onizleme.lower().endswith(RESIM) else []):
        renkler = [h for h in bul() if _renkli(h)]
        if renkler:
            return renkler[0], renkler[1] if len(renkler) > 1 else None
    return None


def _isik(rgb):
    return sum(k * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), rgb))


def _okunur(renk, zemin, ikinci=False):
    """Rengin tonu kalır; parlaklığı hem zeminde hem üstündeki beyaz yazıyla en az 3:1 karşıtlık verecek yere çekilir
    (ikisi birden olmuyorsa zemin kazanır). ikinci: beyaz yazı taşımayan ikinci vurgu, zeminden daha uzak."""
    z = _isik([x / 255 for x in hex_to_rgb(zemin[:7])])
    alt, ust = 3 * (z + .05) - .05, (z + .05) / 3 - .05       # zeminden açık olacaksa en az, koyu olacaksa en çok
    if alt < .30:                                             # .30: beyazla 3:1 sınırı
        hedef = .5 if ikinci else (alt + .30) / 2
    elif ust > 0:
        hedef = min(ust, .30) * (.5 if ikinci else .8)        # koyu yazı da üstünde okunsun
    else:
        hedef = min(1, alt * 1.05)
    ton, a, b = colorsys.rgb_to_hls(*(x / 255 for x in hex_to_rgb(renk[:7])))[0], 0.0, 1.0
    for _ in range(20):
        m = (a + b) / 2
        a, b = (m, b) if _isik(colorsys.hls_to_rgb(ton, m, .75)) < hedef else (a, m)
    return _hex(colorsys.hls_to_rgb(ton, a, .75))


def uyarla(tema, renkler):
    """Tema (theme_full) + duvar_rengi -> vurguları değişmiş yeni tema; şeffaflıklar temadaki gibi kalır."""
    if not renkler:
        return tema
    bir = _okunur(renkler[0], tema["bg"])
    return {**tema, "accent": bir + tema["accent"][7:], "heading": bir + tema["heading"][7:],
            "accent2": _okunur(renkler[1] or renkler[0], tema["bg"], True) + tema["accent2"][7:]}
