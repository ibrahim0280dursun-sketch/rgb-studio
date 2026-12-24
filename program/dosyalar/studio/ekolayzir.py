"""Ekolayzırın ayarı: bantlar, hazır ayarlar, doğrulama (bant_temizle, eq_temizle) ve ada göre ayar (bul). Sesi Windows'un ses motorundaki eklenti
işler (kaynağı ses-eklentisi/); onu ses_eklenti.py kurar ve ayarı ona yazar.

Bağlı olduğu modüller: ayarlar
"""

from .ayarlar import tr_key

# çift sıradakiler ana bant, aralarındakiler dar ara bant (eklentide suzgec.h, kartın çizgisinde ses.js aynı sırayı bekler)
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
    "Dolgun bas": [11, 5, 5, 4, 10, 3, 3, 1, 3, 3, 10, 3, 3, 2, 5, 7, 7, 3, 10],       # SteelSeries Sonar'ın bütün bantları +12'deki eğrisi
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


def bul(eq, ad):
    """Hazır ya da kendi ayarı ada göre: {"ad", "bant"}; yoksa None."""
    ayarlar = [{"ad": a, "bant": list(b)} for a, b in HAZIR.items()] + eq["benim"]
    return next((k for k in ayarlar if tr_key(k["ad"]) == tr_key(ad)), None)


def eq_temizle(v):
    """Ayardaki `eq`: her zaman yeni ve tam sözlük; bozuk parça atılır."""
    v = v if isinstance(v, dict) else {}
    cihaz = v.get("cihaz") if isinstance(v.get("cihaz"), dict) else {}
    benim, adlar = [], {tuple(tr_key(a)) for a in HAZIR}
    for k in v.get("benim") if isinstance(v.get("benim"), list) else []:
        if not isinstance(k, dict) or not isinstance(k.get("ad"), str):
            continue
        ad, bant = k["ad"].strip(), bant_temizle(k.get("bant"))
        if 1 <= len(ad) <= 30 and (anahtar := tuple(tr_key(ad))) not in adlar and bant is not None:     # büyük / küçük harf aynı ad
            adlar.add(anahtar)
            benim.append({"ad": ad, "bant": bant})
    return {"acik": v.get("acik") is True, "yukselt": v.get("yukselt") is True,
            "cihaz": {i: b for i, x in cihaz.items() if isinstance(i, str) and i and (b := bant_temizle(x)) is not None},
            "benim": benim}
