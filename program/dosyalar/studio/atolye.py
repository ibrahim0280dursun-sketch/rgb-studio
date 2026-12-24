"""Efekt Atölyesi'nin motoru: katmanlı efektler. Kendi mod kaydındaki tarif (custom_modes[i]["tarif"]) katman listesidir;
her katman bir desen + renkler + ayarlar + alttakilerle karışımdır. Bir modu gösteren bütün LED'ler tek numpy dizisinde
hesaplanır (cihaz cihaz değil): 144 FPS'e bu sayede sığar.

Tarif: {"surum": 1, "katmanlar": [{"desen", "renkler": ["#rrggbb"], "hiz", "boyut", "opaklik", "fark": 0-100,
"yon": DIRECTIONS'tan biri ya da None (cihazın yönü), "karisim", "acik"}]}; ilk katman en alttadır.

Yeni desen: f(k, u, f, b, c, d) yaz, DESENLER'e ekle. k: Yer, u: 0-1 akış sırası, f: evre (sn × hız), b: boyut 0-1, c: renkler
(n×3), d: katmanın yönü. Dönüş: (renk, örtme 0-1); ikisi de bütün LED'ler için tek değer ya da LED başına olabilir.

Bağlı olduğu modüller: efektler, yerlesim
"""

import math
import re
from types import SimpleNamespace

from .efektler import Effect
from .yerlesim import DIRECTIONS

np = None               # numpy yalnızca katmanlı efekt kullanılınca yüklenir (açılışı yavaşlatmasın)
AZAMI_KATMAN = AZAMI_RENK = 6
YATAY = ("Soldan sağa", "Sağdan sola")


def yukle():
    """numpy'yi yükler; kurulu değilse False (katmanlı modlar o zaman listede çıkmaz)."""
    global np
    if np is None:
        try:
            import numpy
        except ImportError:
            return False
        np = numpy
    return True


# ---- hesap yardımcıları ----
def _har(a, b):
    """(a, b)'ye bağlı, her karede aynı kalan 0-1 arası rastgele sayı."""
    s = np.sin(a * 127.1 + b * 311.7) * 43758.5453
    return s - np.floor(s)


def _ara(a, b, k):
    return a + (b - a) * np.asarray(k)[..., None]


def _dongu(c, x):
    """Renkler arasında yumuşak, başa dönen geçiş (x: 1.0 = tam tur)."""
    x = np.asarray(x) % 1 * len(c)
    i = x.astype(int)
    return _ara(c[i % len(c)], c[(i + 1) % len(c)], x - i)


def _cizgi(c, x):
    """x 0'dan 1'e giderken ilk renkten son renge."""
    if len(c) < 2:
        return c[0]
    x = np.clip(x, 0, 1) * (len(c) - 1)
    i = np.minimum(len(c) - 2, x.astype(int))
    return _ara(c[i], c[i + 1], x - i)


def _gurultu(x, y):
    a, b = np.floor(x), np.floor(y)
    p, q = x - a, y - b
    p, q = p * p * (3 - 2 * p), q * q * (3 - 2 * q)
    return (_har(a, b) * (1 - p) + _har(a + 1, b) * p) * (1 - q) + (_har(a, b + 1) * (1 - p) + _har(a + 1, b + 1) * p) * q


def _sirayla(c, n):
    """n'inci adımın rengi. Tek renkte adımlar yanık / sönük gider."""
    n = np.asarray(n).astype(int)
    return (c[0], 1 - n % 2) if len(c) < 2 else (c[n % len(c)], 1)


# ---- desenler ----
def _duz(k, u, f, b, c, d):
    return c[0], 1


def _gecis(k, u, f, b, c, d):
    return _dongu(c, f * .12), 1


def _dalga(k, u, f, b, c, d):
    return _dongu(c, u / (.15 + b * 1.6) - f * .25), 1


def _nabiz(k, u, f, b, c, d):
    x = f % 1
    return c[int(f) % len(c)], min(1, math.exp(-((x - .1) / .05) ** 2) + .6 * math.exp(-((x - .3) / .07) ** 2))


def _nefes(k, u, f, b, c, d):
    x = f * .35
    return c[int(x) % len(c)], math.sin(math.pi * x) ** 2


def _kayan(k, u, f, b, c, d):
    x = (f * .35 - u) % 1 / (.08 + b * .8)
    return _cizgi(c, x), np.clip(1 - x, 0, 1) ** 1.4


def _tarayici(k, u, f, b, c, d):
    x = f * .3 % 1 * 2
    return _dongu(c, int(f * .6) / len(c)), np.clip(1 - abs(u - min(x, 2 - x)) / (.05 + b * .4), 0, 1)


def _parilti(k, u, f, b, c, d):
    x = f * .9 + _har(k.i, 7) * 9
    n = np.floor(x)
    return c[(_har(n, k.i + 3) * len(c)).astype(int)], np.where(_har(k.i, n) < b, np.sin(np.pi * (x - n)) ** 2, 0)


def _bloklar(k, u, f, b, c, d):
    return _sirayla(c, np.floor(u / (.05 + b * .45) - f * .6))


def _ates(k, u, f, b, c, d):
    s = np.clip(_gurultu((k.x + k.y * .13) * 13, u * 2.4 - f * 1.7) * 1.5 - u * (1.75 - b * 1.4) + .22, 0, 1)
    return _cizgi(c, 1 - s), np.minimum(1, s * 1.8)


def _halka(k, u, f, b, c, d):
    renk = ortme = None
    for y in (0, .5):
        x = f * .45 + y
        n = math.floor(x)
        p, m = x - n, n * 2 + (y > 0)
        r = np.hypot(k.x - _har(m, 1), (k.y - _har(m, 2)) * k.o)
        a = np.clip(1 - abs(r - p * .9) / (.03 + b * .2), 0, 1) * (1 - p)
        if ortme is None:
            renk, ortme = c[m % len(c)], a
        else:
            renk, ortme = np.where((a > ortme)[:, None], c[m % len(c)], renk), np.maximum(a, ortme)
    return renk, ortme


def _girdap(k, u, f, b, c, d):
    return _dongu(c, np.arctan2((k.y - .5) * np.maximum(.5, k.o), k.x - .5) / (2 * np.pi) * (1 + round(b * 3)) - f * .25), 1


def _plazma(k, u, f, b, c, d):
    q = 12 - b * 9
    return _dongu(c, (np.sin(k.x * q + f) + np.sin(k.y * q * .4 - f * .7) + np.sin((k.x + k.y * .3) * q * .7 + f * 1.3)) / 6), 1


def _yagmur(k, u, f, b, c, d):
    q = np.floor(k.capraz(d))
    x = f * (.35 + .35 * _har(q, 1)) + _har(q, 2)
    n, kuyruk = np.floor(x), .25 + b * .9
    a = (x - n) * (1 + kuyruk) - u
    return c[(_har(q, n + 3) * len(c)).astype(int)], np.where((a >= 0) & (a < kuyruk), 1 - a / kuyruk, 0)


def _simsek(k, u, f, b, c, d):
    x = f * .7
    n = math.floor(x)
    if _har(n, 5) >= .15 + b * .7:
        return c[0], 0
    return c[n % len(c)], math.exp(-7 * (x - n)) * np.clip(1.5 - abs(k.x - _har(n, 9)) / .25, 0, 1)


def _dolgu(k, u, f, b, c, d):
    x = f * .35
    n = math.floor(x)
    return _sirayla(c, np.where(u < x - n, n, n - 1))


def _dama(k, u, f, b, c, d):
    e = 1 + round(b * 3)
    return _sirayla(c, np.floor(k.x * 22.5 / e) + np.floor(k.y * 6.25 / e) + math.floor(f * .7))


def _cubuk(k, u, f, b, c, d):
    h = _gurultu(np.floor(k.capraz(d) / 2) * 3.7, np.float64(f * 2.2)) * (.4 + b * 1.1)
    return _cizgi(c, u), np.clip((h - u) * 6 + .5, 0, 1)


DESENLER = {"duz": _duz, "gecis": _gecis, "dalga": _dalga, "nabiz": _nabiz, "kayan": _kayan, "tarayici": _tarayici,
            "parilti": _parilti, "bloklar": _bloklar, "ates": _ates, "nefes": _nefes, "halka": _halka, "girdap": _girdap,
            "plazma": _plazma, "yagmur": _yagmur, "simsek": _simsek, "dolgu": _dolgu, "dama": _dama, "cubuk": _cubuk}


# ---- karışımlar: z alttaki ışık, s bu katmanın rengi, a örtme × opaklık, o opaklık ----
def _renklendir(z, s, a, o):
    return z + (s * (z.max(-1, keepdims=True) / np.maximum(1, s.max(-1, keepdims=True))) - z) * a


KARISIMLAR = {
    "ustune": lambda z, s, a, o: z + (s - z) * a,
    "ekle": lambda z, s, a, o: np.minimum(255, z + s * a),
    "ekran": lambda z, s, a, o: 255 - (255 - z) * (1 - s / 255 * a),
    "enparlak": lambda z, s, a, o: np.maximum(z, s * a),
    "enkoyu": lambda z, s, a, o: z + (np.minimum(z, s) - z) * a,
    "carp": lambda z, s, a, o: z * (1 - o + s / 255 * a),
    "kaplama": lambda z, s, a, o: z + (np.where(z < 128, 2 * z * s / 255, 255 - 2 * (255 - z) * (255 - s) / 255) - z) * a,
    "renklendir": _renklendir,
    "cikar": lambda z, s, a, o: np.maximum(0, z - s * a),
    "fark": lambda z, s, a, o: z + (abs(z - s) - z) * a,
    "maske": lambda z, s, a, o: z * (1 - o + s.max(-1, keepdims=True) / 255 * a),
    "del": lambda z, s, a, o: z * (1 - s.max(-1, keepdims=True) / 255 * a),
}


def hazirla(tarif):
    """Tarifi motorun kullanacağı katman listesine çevirir. Bozuk alan varsayılanını alır, tanınmayan katman atlanır:
    ayar dosyası ya da paylaşılan tarif ne olursa olsun motor durmaz. yukle() True dönmüş olmalı."""
    def yuzde(k, ad, varsayilan):
        try:
            return max(0, min(100, int(k.get(ad, varsayilan)))) / 100
        except (TypeError, ValueError, OverflowError):
            return varsayilan / 100

    ham = tarif.get("katmanlar") if isinstance(tarif, dict) else None
    ham = [k for k in (ham if isinstance(ham, list) else []) if isinstance(k, dict) and str(k.get("desen")) in DESENLER]
    out = []
    for k in (ham or [{"desen": "duz"}])[:AZAMI_KATMAN]:
        renkler = k.get("renkler") if isinstance(k.get("renkler"), list) else []
        renkler = [x for x in renkler if isinstance(x, str) and re.fullmatch("#[0-9a-fA-F]{6}", x)][:AZAMI_RENK] or ["#8B5CF6"]
        out.append(SimpleNamespace(
            desen=DESENLER[k["desen"]], renkler=np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in renkler], float),
            hiz=yuzde(k, "hiz", 50) * 2, boyut=yuzde(k, "boyut", 50), opaklik=yuzde(k, "opaklik", 100),
            fark=yuzde(k, "fark", 0) * 4, yon=k.get("yon") if k.get("yon") in DIRECTIONS else None,
            karisim=KARISIMLAR.get(str(k.get("karisim")), KARISIMLAR["ustune"]), acik=k.get("acik") is not False))
    return out


class Yer:
    """Bir modu gösteren hedeflerin bütün LED'leri: sıra no (i), 0-1 konum (x, y), boy / en oranı (o). Akış sırası (u) ve yöne
    dik sıra (capraz) istenen yön için bir kez hesaplanır; hedefler değişince Yer yeniden kurulur."""

    def __init__(self, hedefler):
        self.hedefler, self._u, self._capraz = hedefler, {}, {}
        x, y, o, self.serit = [], [], [], []
        for tg in hedefler:
            n, pos = tg["n"], tg["pos"]
            serit = tg["cevre"] is None and tg["serit"]
            self.serit += [serit] * n
            if serit:                              # tek sıra LED: konumu değil sırası önemli
                x += [i / (n - 1) if n > 1 else .5 for i in range(n)]
                y += [.5] * n
                o += [.28] * n
                continue
            if tg["cevre"] is None and tg["circles"] and not tg["custom"]:      # her fan kendi başına
                kutular = []
                for px, py in pos:
                    cx, cy, r = min(tg["circles"], key=lambda q: math.hypot(px - q[0], py - q[1]))
                    kutular.append((cx - r, cy - r, cx + r, cy + r))
            else:
                kutular = [tg["cevre"] or cevre(pos)] * n
            for (px, py), (x0, y0, x1, y1) in zip(pos, kutular):
                w, h = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
                x.append((px - x0) / w)
                y.append((py - y0) / h)
                o.append(min(1.5, h / w))
        self.x, self.y, self.o, self.serit = np.array(x), np.array(y), np.array(o), np.array(self.serit)
        self.i = np.arange(len(x), dtype=float)

    def u(self, yon):
        if yon not in self._u:
            self._u[yon] = np.array([v for tg in self.hedefler for v in tg["akis"](yon or tg["yon"])], float)
        return self._u[yon]

    def capraz(self, yon):
        if yon not in self._capraz:
            yatay = np.array([(yon or tg["yon"]) in YATAY for tg in self.hedefler for _ in range(tg["n"])])
            self._capraz[yon] = np.where(self.serit, 0, np.where(yatay, self.y * 6, self.x * 22))
        return self._capraz[yon]


def cevre(noktalar):
    """Noktaları saran kutu: (x0, y0, x1, y1)."""
    xs, ys = [p[0] for p in noktalar], [p[1] for p in noktalar]
    return min(xs), min(ys), max(xs), max(ys)


class KatmanliEfekt(Effect):
    name = "Atölye"         # kendi modunun "base" değeri; hazır modlar listesinde (EFFECTS) yer almaz

    def __init__(self):
        super().__init__()
        self.evre, self.yer = [], None

    def kare(self, hedefler, dt, p):
        """Hedeflerin hepsinin bu karedeki renkleri: {bölge: [[r, g, b], ...]}."""
        if self.yer is None or len(self.yer.hedefler) != len(hedefler) or \
                any(a is not b for a, b in zip(self.yer.hedefler, hedefler)):
            self.yer = Yer(hedefler)
        k, katmanlar = self.yer, p.tarif
        self.evre = (self.evre + [0.0] * len(katmanlar))[:len(katmanlar)]
        z, ilk = np.zeros((len(k.i), 3)), True
        for j, L in enumerate(katmanlar):
            self.evre[j] += dt * L.hiz * p.speed
            if not L.acik:
                continue
            s, a = L.desen(k, k.u(L.yon), self.evre[j] + L.fark, L.boyut, L.renkler, L.yon)
            # görünen en alt katmanın altında bir şey yoktur: karışımı ne olursa olsun üstüne çizilir
            z = (KARISIMLAR["ustune"] if ilk else L.karisim)(z, s, np.asarray(a)[..., None] * L.opaklik, L.opaklik)
            ilk = False
        out, i = {}, 0
        z = z.tolist()
        for tg in hedefler:
            out[tg["id"]] = z[i:i + tg["n"]]
            i += tg["n"]
        return out
