"""Yazı tipleri (Tema sayfası): Windows'ta kurulu olanlar ve kullanıcının dosyadan ekledikleri.
Eklenen dosya arayuz/fontlar/ içine kopyalanır; sayfa oradan yükler (pywebview'in sunucusu arayuz/ klasörünü verir).
Güncelleme bu klasöre dokunmaz (guncelleme._copy_code yalnızca üstüne yazar).

Bağlı olduğu modüller: ayarlar (APP_DIR, tr_key), tema (FONT_RE, DEFAULT_FONT)
"""

import os
import shutil
from collections import Counter
from urllib.parse import quote

from .ayarlar import APP_DIR, tr_key
from .tema import DEFAULT_FONT, FONT_RE

KLASOR = os.path.join(APP_DIR, "arayuz", "fontlar")
IMZA = {".ttf": (b"\x00\x01\x00\x00", b"true"), ".otf": (b"OTTO",), ".woff": (b"wOFF",), ".woff2": (b"wOF2",)}


def yollar():
    """Eklenenler: {ad: dosyanın yolu}"""
    try:
        adlar = os.listdir(KLASOR)
    except OSError:
        return {}
    return {os.path.splitext(d)[0]: os.path.join(KLASOR, d) for d in adlar if os.path.splitext(d)[1].lower() in IMZA}


def eklenenler():
    """{ad: sayfanın yükleyeceği adres}"""
    return {ad: "fontlar/" + quote(os.path.basename(yol)) for ad, yol in yollar().items()}


def degisken(yol):
    """Dosyada bütün kalınlıklar var mı ("fvar" tablosu). shortcut: sıkıştırılmış .woff / .woff2 okunmaz, tek kalınlıklı sayılır."""
    try:
        with open(yol, "rb") as f:
            n = int.from_bytes(f.read(12)[4:6], "big")
            tablo = f.read(16 * n)
    except OSError:
        return False
    return os.path.splitext(yol)[1].lower() in (".ttf", ".otf") and b"fvar" in {tablo[i:i + 4] for i in range(0, len(tablo), 16)}


def dosyalar(adlar=None):
    """Eklenen yazı tiplerinin sayfaya (gorunum.js: fontlariYukle) gidecek listesi: [[ad, adres, değişken mi]]; adlar: yalnızca bunlar."""
    yol = yollar()
    return [[ad, adres, degisken(yol[ad])] for ad, adres in eklenenler().items() if adlar is None or ad in adlar]


def ekle(yol):
    """Dosyayı programa kopyalar, yazı tipinin adını (dosya adı) döndürür; uygun değilse ValueError."""
    ad, uz = os.path.splitext(os.path.basename(yol))
    uz = uz.lower()
    with open(yol, "rb") as f:
        bas = f.read(4)
    if uz not in IMZA or bas not in IMZA[uz]:
        raise ValueError("bu dosya bir .ttf, .otf, .woff ya da .woff2 yazı tipi değil.")
    ad = "".join(ch for ch in ad if FONT_RE.fullmatch(ch)).strip()[:60] or "Yazı tipi"
    os.makedirs(KLASOR, exist_ok=True)
    for u in IMZA:                                  # aynı adın eski kopyası başka uzantıyla kalmasın
        eski = os.path.join(KLASOR, ad + u)
        if u != uz and os.path.exists(eski):
            os.remove(eski)
    hedef = os.path.join(KLASOR, ad + uz)
    if os.path.normcase(os.path.abspath(yol)) != os.path.normcase(hedef):
        shutil.copyfile(yol, hedef)
    return ad


def _yuzler(aileler=("",)):
    """Windows'taki yazı tipleri (GDI): {(aile, kalınlık)}. "": bütün aileler, her birinden tek yüz; aile adı verilirse onun bütün yüzleri."""
    try:
        import ctypes
        from ctypes import wintypes as w
        gdi, user = ctypes.WinDLL("gdi32"), ctypes.WinDLL("user32")
    except (ImportError, AttributeError, OSError):
        return set()

    class LOGFONT(ctypes.Structure):
        _fields_ = [("olcu", w.LONG * 5), ("bayrak", w.BYTE * 8), ("ad", w.WCHAR * 32)]

    yuz = set()
    GERI = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.POINTER(LOGFONT), ctypes.c_void_p, w.DWORD, w.LPARAM)

    def geri(lf, _tm, _tur, _l):
        yuz.add((lf.contents.ad, lf.contents.olcu[4]))      # lfWeight
        return 1

    user.GetDC.argtypes, user.GetDC.restype = [w.HWND], w.HDC
    user.ReleaseDC.argtypes = [w.HWND, w.HDC]
    gdi.EnumFontFamiliesExW.argtypes = [w.HDC, ctypes.POINTER(LOGFONT), GERI, w.LPARAM, w.DWORD]
    ara = LOGFONT()
    ara.bayrak[3] = 1                               # DEFAULT_CHARSET: hepsi
    dc = user.GetDC(None)
    try:
        for ara.ad in aileler:
            gdi.EnumFontFamiliesExW(dc, ctypes.byref(ara), GERI(geri), 0, 0)
    finally:
        user.ReleaseDC(None, dc)
    return yuz


def kurulu():
    """Windows'ta kurulu yazı tipi aileleri."""
    return {a for a, _ in _yuzler() if FONT_RE.fullmatch(a)}     # "@" ile başlayan dikey türler de elenir


def tek_kalinlik():
    """Kalınlık ayarının işe yaramadığı yazı tipleri: tek kalınlığı olanlar (sayfa bunlarda ayarı gizler)."""
    ekli = {ad: d for ad, _, d in dosyalar()}
    say = Counter(a for a, _ in _yuzler(kurulu()))
    return sorted({a for a, n in say.items() if n == 1 and a not in ekli} | {a for a, d in ekli.items() if not d})


def liste():
    return sorted(kurulu() | set(eklenenler()) | {DEFAULT_FONT}, key=tr_key)
