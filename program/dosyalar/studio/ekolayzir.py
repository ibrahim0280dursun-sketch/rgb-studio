"""Ekolayzırın ayarı: bantlar, hazır ayarlar ve doğrulama (bant_temizle, eq_temizle). Sesi Windows'un ses motorundaki eklenti
işler (kaynağı ses-eklentisi/); onu ses_eklenti.py kurar ve ayarı ona yazar.

Bağlı olduğu modüller: ayarlar
"""

from .ayarlar import tr_key

BANTLAR = (31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
DUZ = [0] * 10
HAZIR = {       # başlangıç değerleri (dB), kulakla düzeltilecek
    "Düz": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    "Bas": (6, 5, 4, 2, 0, 0, 0, 0, 0, 0),
    "Film": (4, 3, 1, 0, 1, 2, 2, 2, 1, 1),
    "Gece": (-6, -5, -3, -1, 1, 2, 2, 1, -1, -2),
    "Oyun": (-4, -3, -2, 0, 1, 3, 5, 5, 3, 1),
    "Vokal": (-3, -2, -1, 1, 3, 4, 3, 2, 0, -1),
}


def bant_temizle(v):
    """10 sonlu sayı -> -12..12 tam sayı listesi; değilse None."""
    if not isinstance(v, (list, tuple)) or len(v) != len(BANTLAR):
        return None
    # karşılaştırma NaN ve sonsuzu eler, dev tam sayıda taşmaz
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and -float("inf") < x < float("inf") for x in v):
        return None
    return [round(max(-12, min(12, x))) for x in v]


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
