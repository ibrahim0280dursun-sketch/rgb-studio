"""Ekolayzır: ayar doğrulama (bant_temizle, eq_temizle), 10 bandın toplam eğrisi (egri_db) ve süzgeç (Suzgec).

Bağlı olduğu modüller: yok
numpy yalnızca fonksiyonların içinde alınır: modülü yüklemek ucuz kalır.
"""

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
HIZ, Q = 48000, 1.41
KATSAYI, FFT, IZGARA = 4096, 8192, 16384


# ----------------------------------------------------------------------------
# Ayar doğrulama (dosyadan ve köprüden gelen değerler)
# ----------------------------------------------------------------------------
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
    kimlik = lambda x: x if isinstance(x, str) and x else None
    cihaz = v.get("cihaz") if isinstance(v.get("cihaz"), dict) else {}
    benim, adlar = [], set(HAZIR)
    for k in v.get("benim") if isinstance(v.get("benim"), list) else []:
        if not isinstance(k, dict) or not isinstance(k.get("ad"), str):
            continue
        ad, bant = k["ad"].strip(), bant_temizle(k.get("bant"))
        if 1 <= len(ad) <= 30 and ad not in adlar and bant is not None:
            adlar.add(ad)
            benim.append({"ad": ad, "bant": bant})
    return {"acik": v.get("acik") is True, "bos": kimlik(v.get("bos")), "hedef": kimlik(v.get("hedef")),
            "cihaz": {i: b for i, x in cihaz.items() if kimlik(i) and (b := bant_temizle(x)) is not None},
            "benim": benim}


# ----------------------------------------------------------------------------
# Süzgeç: RBJ peaking bantları tek bir en küçük fazlı FIR'da birleşir
# ----------------------------------------------------------------------------
def _yanit(bant, f):
    """Bantların f (Hz) noktalarındaki toplam karmaşık yanıtı."""
    import numpy as np
    z = np.exp(-2j * np.pi * np.asarray(f, float) / HIZ)
    h = np.ones_like(z)
    for f0, db in zip(BANTLAR, bant):
        a, w = 10 ** (db / 40), 2 * np.pi * f0 / HIZ
        alfa, c = np.sin(w) / (2 * Q), -2 * np.cos(w)
        h *= (1 + alfa * a + c * z + (1 - alfa * a) * z * z) / (1 + alfa / a + c * z + (1 - alfa / a) * z * z)
    return h


def egri_db(bant, f):
    import numpy as np
    return 20 * np.log10(np.abs(_yanit(bant, f)))


class Suzgec:
    """(n, 2) float32 blokları süzer (overlap-save); eklediği gecikme yok."""

    def __init__(self, bant):
        import numpy as np
        self.gecmis = np.zeros((KATSAYI - 1, 2), "float32")
        self.ayarla(bant)
        self.h = self.yeni

    def ayarla(self, bant):
        import numpy as np
        h = _yanit(bant, np.fft.rfftfreq(IZGARA, 1 / HIZ))
        h /= max(1.0, np.abs(h).max())          # ön kısma: eğrinin tepesi 0 dB'de kalır, patlamaz
        self.yeni = np.fft.rfft(np.fft.irfft(h, IZGARA)[:KATSAYI], FFT)[:, None]      # tek atama: başka iş parçacığından güvenli

    def isle(self, blok):
        import numpy as np
        adim = FFT - KATSAYI + 1
        if len(blok) > adim:
            return np.concatenate([self.isle(blok[i:i + adim]) for i in range(0, len(blok), adim)])
        x = np.concatenate((self.gecmis, blok))
        self.gecmis = x[len(blok):]
        X = np.fft.rfft(x, FFT, axis=0)
        suz = lambda h: np.fft.irfft(X * h, FFT, axis=0)[KATSAYI - 1:len(x)]
        yeni = self.yeni
        y = suz(yeni)
        if yeni is not self.h:                  # ayar değişti: bir blokta eskiden yeniye geç, tık çıkmasın
            oran = np.linspace(0, 1, len(blok))[:, None]
            y = suz(self.h) * (1 - oran) + y * oran
            self.h = yeni
        return np.clip(y, -1, 1).astype("float32")
