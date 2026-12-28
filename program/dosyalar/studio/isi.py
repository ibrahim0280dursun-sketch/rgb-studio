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
SINIR = {"alt": (20, 95), "ust": (25, 100), "derece": (40, 100)}      # °C; derece: ısı uyarısınınki
ARA = 5                 # °C: alt ve üst derece birbirine en çok bu kadar yaklaşır
SOGUMA = 5              # °C: uyarı, seçilen derecenin bu kadar altında biter (sınırda sürekli yanıp sönmesin)
YUMUSAMA = .5           # sn: dereceler ~1 sn'de bir gelir, renk basamak basamak atlamasın
YANIP = .5              # sn: yanık ve sönük kalma süresi (saniyede bir; hızlısı ışığa duyarlı kişilere zararlı olabilir)
UYARI_RENGI = (255, 0, 0)


def temizle(v):
    """Kayıtlı ayar; tanınmayan değerler varsayılana döner, üst derece alttan en az ARA yüksektir."""
    v, out = v if isinstance(v, dict) else {}, dict(DEFAULTS["isi"])
    out["kaynak"] = next((x for x in KAYNAKLAR if x == v.get("kaynak")), out["kaynak"])
    for k in ("alt", "ust"):
        out[k] = _derece(k, v.get(k), out[k])
    out["ust"] = max(out["ust"], out["alt"] + ARA)
    out["uyari"] = v.get("uyari") is True
    u = v.get("uyarilar")
    if u is None and v.get("uyari_kaynak") in tuple(KAYNAKLAR):      # 14.127'ye kadar uyarı tek kaynağa bakardı
        u = {**{k: {} for k in KAYNAKLAR}, v["uyari_kaynak"]: {"acik": True, "derece": v.get("uyari_derece"), "haric": v.get("haric")}}
    u = u if isinstance(u, dict) else {}
    out["uyarilar"] = {k: _uyari(u.get(k), ilk) for k, ilk in out["uyarilar"].items()}
    return out


def _derece(k, x, yoksa):
    en_az, en_cok = SINIR[k]
    return max(en_az, min(en_cok, int(x))) if type(x) in (int, float) and math.isfinite(x) else yoksa


def _uyari(u, ilk):
    u = u if isinstance(u, dict) else ilk
    return {"acik": u.get("acik") is True, "derece": _derece("derece", u.get("derece"), ilk["derece"]),
            "haric": [z for z in u["haric"] if isinstance(z, str)] if isinstance(u.get("haric"), list) else []}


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
        self.uyari = ()                    # süren uyarıların kaynakları

    def tur(self, efekt):
        """Motorun her karesinde; efekt: Sıcaklık efekti şu an ışıklarda mı."""
        a = self.ayar
        FAN.tut = efekt or a["uyari"]
        self.uyari = tuple(k for k, u in a["uyarilar"].items()
                           if a["uyari"] and u["acik"] and uyari_surer(k in self.uyari, FAN.sicaklik(k), u["derece"]))

    def uyari_rengi(self, now, bolge):
        """Bölgede uyarı sürüyorsa ışığın o andaki rengi, sürmüyorsa None."""
        if all(bolge in self.ayar["uyarilar"][k]["haric"] for k in self.uyari):
            return None
        return BLACK if now % (2 * YANIP) >= YANIP else UYARI_RENGI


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
