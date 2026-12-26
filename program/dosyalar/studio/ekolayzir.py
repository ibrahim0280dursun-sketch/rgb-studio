"""Ekolayzırın ayarı: bantlar, hazır ayarlar, doğrulama (bant_temizle, eq_temizle), ada göre ayar (bul) ve kaydırıcılardan süzgece çeviri (filtre). Sesi Windows'un ses motorundaki eklenti
işler (kaynağı ses-eklentisi/); onu ses_eklenti.py kurar ve ayarı ona yazar.

Bağlı olduğu modüller: ayarlar
"""

from functools import lru_cache
import math

from .ayarlar import tr_key

# çift sıradakiler ana bant, aralarındakiler dar ara bant (eklentide suzgec.h, kartta ses.js aynı sırayı bekler)
BANTLAR = (31, 44, 62, 88, 125, 177, 250, 354, 500, 707, 1000, 1414, 2000, 2828, 4000, 5657, 8000, 11314, 16000)


def _arala(ana):
    """10 ana bant -> 19: ara bantlar 0 (14.29 ve öncesinin ayarı aynı sesi verir)."""
    b = [0] * len(BANTLAR)
    b[::2] = ana
    return b


DUZ = [0] * len(BANTLAR)
HAZIR = {       # başlangıç değerleri (dB), kulakla düzeltilecek
    "Düz": DUZ,
    "Bas": _arala((6, 5, 4, 2, 0, 0, 0, 0, 0, 0)),
    "Dolgun bas": [7, 8, 6, 7, 8, 4, 1, 0, 1, 4, 7, 4, 2, 2, 3, 7, 5, 2, 4],       # SteelSeries Sonar'ın bütün bantları +12'deki eğrisinin biçimi
    "Film": _arala((4, 3, 1, 0, 1, 2, 2, 2, 1, 1)),
    "Gece": _arala((-6, -5, -3, -1, 1, 2, 2, 1, -1, -2)),
    "Oyun": _arala((-4, -3, -2, 0, 1, 3, 5, 5, 3, 1)),
    "Vokal": _arala((-3, -2, -1, 1, 3, 4, 3, 2, 0, -1)),
}


def bant_temizle(v):
    """19 (eski ayarda 10) sonlu sayı -> -12..12 arası 19 tam sayı; değilse None."""
    if not isinstance(v, (list, tuple)) or len(v) not in (10, len(BANTLAR)):
        return None
    # karşılaştırma NaN ve sonsuzu eler, dev tam sayıda taşmaz
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and -float("inf") < x < float("inf") for x in v):
        return None
    b = [round(max(-12, min(12, x))) for x in v]
    return b if len(b) == len(BANTLAR) else _arala(b)



def _egri(db, f):
    """Bu kazançlardaki süzgeçlerin f Hz'de birlikte verdiği dB (suzgec.h ile aynı).
    shortcut: 48 kHz varsayılır; başka hızda yalnızca en tiz bantlar biraz oynar, gerekirse hesap eklentiye taşınır."""
    top, w = 0, math.tan(math.pi * f / 48000)
    for b, (orta, d) in enumerate(zip(BANTLAR, db)):
        if d:
            r, a, q = w / math.tan(math.pi * orta / 48000), 10 ** (d / 40), 2 if b % 2 else 1.41
            u = (1 - r * r) ** 2
            top += 10 * math.log10((u + (a * r / q) ** 2) / (u + (r / (a * q)) ** 2))
    return top


@lru_cache(64)
def filtre(bant):
    """Kaydırıcılar (demet) -> süzgeç kazançları. Komşu süzgeçler birbirini de yükseltir: toplamları her bantta tam kaydırıcı kadar olsun.
    Komşuları tam ters uçlarda (+12 / -12) olan bant ±24 sınırı yüzünden eksik kalabilir."""
    g = [0.0] * len(BANTLAR)
    for _ in range(20):
        g = [max(-24, min(24, x + .6 * (h - _egri(g, f)))) for x, h, f in zip(g, bant, BANTLAR)]
    return tuple(g)


def _eski_guc(bant, yukselt):
    """14.49 ve öncesinde bantlar üst üste biniyordu: o sesin yüksekliği, kaydırıcıların gösterdiğinden bu kadar (dB) fazlaydı."""
    tepe = 0 if yukselt else max(0, *(_egri(bant, 20 * 1000 ** (i / 99)) for i in range(100)))        # "Sesi yükselt" kapalıyken düşülen
    return guc_temizle(sum(_egri(bant, f) - h for f, h in zip(BANTLAR, bant)) / len(BANTLAR) - tepe)


def guc_temizle(v):
    """Ses gücü: -12..12 dB tam sayı; sayı değilse None."""
    return round(max(-12, min(12, v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def bul(eq, ad):
    """Hazır ya da kendi ayarı ada göre: {"ad", "bant"}; yoksa None."""
    ayarlar = [{"ad": a, "bant": list(b)} for a, b in HAZIR.items()] + eq["benim"]
    return next((k for k in ayarlar if tr_key(k["ad"]) == tr_key(ad)), None)


def eq_temizle(v):
    """Ayardaki `eq`: her zaman yeni ve tam sözlük; bozuk parça atılır."""
    v = v if isinstance(v, dict) else {}
    cihaz = v.get("cihaz") if isinstance(v.get("cihaz"), dict) else {}
    cihaz = {i: b for i, x in cihaz.items() if isinstance(i, str) and i and (b := bant_temizle(x)) is not None}
    guc = v.get("guc")
    if isinstance(guc, dict):
        guc = {i: g for i, x in guc.items() if isinstance(i, str) and i and (g := guc_temizle(x)) is not None}
    else:                                           # 14.49 ve öncesinin ayarı
        guc = {i: _eski_guc(b, v.get("yukselt") is True) for i, b in cihaz.items()}
    benim, adlar = [], {tuple(tr_key(a)) for a in HAZIR}
    for k in v.get("benim") if isinstance(v.get("benim"), list) else []:
        if not isinstance(k, dict) or not isinstance(k.get("ad"), str):
            continue
        ad, bant = k["ad"].strip(), bant_temizle(k.get("bant"))
        if 1 <= len(ad) <= 30 and (anahtar := tuple(tr_key(ad))) not in adlar and bant is not None:     # büyük / küçük harf aynı ad
            adlar.add(anahtar)
            benim.append({"ad": ad, "bant": bant})
    return {"acik": v.get("acik") is True, "cihaz": cihaz, "guc": guc, "benim": benim}
