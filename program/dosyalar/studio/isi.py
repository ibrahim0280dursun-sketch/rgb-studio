"""Sıcaklığa göre ışık: Sicaklik efekti ve ısı uyarısı. Dereceler fan sürecinden gelir (FAN.sicaklik), burada okuyucu açılmaz;
motor her karede ISI.tur() der: süreci açık tutar ve uyarıyı başlatıp bitirir. Ayarı App._isi_yukle yazar.

Bağlı olduğu modüller: ayarlar, efektler, fan, temel
"""

import math

from .ayarlar import DEFAULTS
from .efektler import Effect
from .fan import FAN
from .temel import BLACK, hsv, mix, WHITE

KAYNAKLAR = {"Ekran kartı": "Ekran kartı", "CPU": "İşlemci"}      # fan sürecindeki ad -> görünen ad (alfabetik)
SINIR = {"alt": (20, 95), "ust": (25, 100), "uyari_derece": (40, 100)}      # °C
ARA = 5                 # °C: alt ve üst derece birbirine en çok bu kadar yaklaşır
SOGUMA = 5              # °C: uyarı, seçilen derecenin bu kadar altında biter (sınırda sürekli yanıp sönmesin)
YUMUSAMA = .5           # sn: dereceler ~1 sn'de bir gelir, renk basamak basamak atlamasın
YANIP = .5              # sn: yanık ve sönük kalma süresi (saniyede bir; hızlısı ışığa duyarlı kişilere zararlı olabilir)
UYARI_RENGI = (255, 0, 0)


def temizle(v):
    """Kayıtlı ayar; tanınmayan değerler varsayılana döner, üst derece alttan en az ARA yüksektir."""
    v, out = v if isinstance(v, dict) else {}, dict(DEFAULTS["isi"])
    for k in ("kaynak", "uyari_kaynak"):
        out[k] = next((x for x in KAYNAKLAR if x == v.get(k)), out[k])
    for k, (en_az, en_cok) in SINIR.items():
        if type(v.get(k)) in (int, float) and math.isfinite(v[k]):
            out[k] = max(en_az, min(en_cok, int(v[k])))
    out["ust"] = max(out["ust"], out["alt"] + ARA)
    out["uyari"] = v.get("uyari") is True
    out["haric"] = [z for z in v["haric"] if isinstance(z, str)] if isinstance(v.get("haric"), list) else []
    return out


def oran(derece, alt, ust):
    """Derecenin alt - üst arasındaki yeri (0-1); okunamıyorsa None."""
    return None if derece is None else max(0.0, min(1.0, (derece - alt) / (ust - alt)))


def isi_rengi(k):
    """0 mavi -> 1 kırmızı, mor üzerinden (parlaklık hiç düşmez)."""
    return hsv(2 / 3 + k / 3)


def uyari_surer(acik, derece, sinir):
    """Uyarı açık mı: sınır aşılınca başlar, SOGUMA kadar soğuyunca ya da derece okunamayınca biter."""
    return derece is not None and derece > (sinir - SOGUMA if acik else sinir)


class Isi:
    def __init__(self):
        self.ayar = temizle(None)
        self.uyari = False

    def tur(self, efekt):
        """Motorun her karesinde; efekt: Sıcaklık efekti şu an ışıklarda mı."""
        a = self.ayar
        FAN.tut = efekt or a["uyari"]
        self.uyari = a["uyari"] and uyari_surer(self.uyari, FAN.sicaklik(a["uyari_kaynak"]), a["uyari_derece"])

    def uyari_rengi(self, now):
        """Uyarı sürüyorsa ışıkların o andaki rengi (ayar["haric"] dışındaki bölgelerde), sürmüyorsa None."""
        return (BLACK if now % (2 * YANIP) >= YANIP else UYARI_RENGI) if self.uyari else None


ISI = Isi()


class Sicaklik(Effect):
    name = "Sıcaklık"

    def __init__(self):
        super().__init__()
        self.renk = None

    def oran(self):
        a = ISI.ayar
        return oran(FAN.sicaklik(a["kaynak"]), a["alt"], a["ust"])

    def frame(self, t, dt, p):
        k = self.oran()
        hedef = WHITE if k is None else isi_rengi(k)      # okunamıyorsa beyaz: ışık sönmez, soğuk ya da sıcak da sanılmaz
        self.renk = hedef if self.renk is None else mix(self.renk, hedef, 1 - math.exp(-dt / YUMUSAMA))
        return [self.renk] * self.n
