"""Efekt vitrini: Işıklar > Efektler'deki kartların önizlemesi. Efektin kendi kodu kısa bir döngü olarak bir kez hesaplanır, sayfa
onu oynatır; ışıklara ve sese dokunmaz. Yeni efektin adı GRUPLAR'da bir gruba yazılır.

Bağlı olduğu modüller: atolye, ekran_rengi, temel, yerlesim
"""

import base64
import json
import math
from types import SimpleNamespace

from .atolye import KatmanliEfekt
from .ekran_rengi import EkranRengi, SATIR, SUTUN
from .temel import hsv, mix
from .yerlesim import linear_u

GRUPLAR = (
    ("EKRAN TAKİBİ", ("Animasyondan ışıklara", "Ekran rengi")),
    ("BİLGİSAYAR", ("Günün saati", "İşlemci yükü", "Sıcaklık")),
    ("OYUNLAR", ("Pacman", "Pong", "Tetris", "Tuğla kırma", "Uzay savaşı", "Yılan oyunu")),
    ("SAKİN", ("Gökkuşağı dalgası", "Gökkuşağı nefes", "İki renk geçiş", "İki renk nefes", "İpek", "Merkezden dalga", "Nefes",
               "Nefes dalgası", "Palet dalgası", "Palet döngüsü", "Pastel döngü", "Renk döngüsü", "Sabit renk", "Sinüs dalgası")),
    ("DOĞA", ("Ateş", "Ateş böcekleri", "Buz", "Fırtına", "Galaksi", "Gün batımı", "Kar yağışı", "Kayan yıldız", "Kiraz çiçeği",
              "Kutup ışıkları", "Lav", "Mavi alev", "Meteor", "Mum ışığı", "Okyanus", "Orman", "Su halkası", "Şelale", "Yıldırım",
              "Yıldız parıltısı", "Yıldız tozu")),
    ("ENERJİK", ("Çarpışan yıldızlar", "Çift kuyruklu yıldız", "Çift renk dönüşü", "Disko", "Dolum", "Flaş", "Gökkuşağı flaşı",
                 "Gökkuşağı kuyruklu yıldız", "Gökkuşağı takibi", "Havai fişek", "Işıltılı zemin", "Kesişen dalgalar",
                 "Kırmızı beyaz dalga", "Konfeti", "Kuyruklu yıldız", "Perde", "Plazma", "Renk adımları", "Renk blokları", "Renk mozaiği",
                 "Renk silme", "Renkli yıldızlar", "Tiyatro takibi", "Yığılan ışıklar", "Yılan", "Yılbaşı", "Zıplayan toplar")),
    ("NEON", ("Çift tarayıcı", "Elektrik arkı", "Glitch", "Kalp atışı", "Matrix yağmuru", "Nabız dalgası", "Neon tabela", "Polis",
              "Radar", "Siberpunk", "Tarayıcı (KITT)")),
)

ONIZ_LED, ONIZ_FPS, SURE = 20, 20, 5                    # önizlemedeki LED sayısı, kare/sn, döngünün süresi (sn)
KARE, ISINMA, GECIS = ONIZ_FPS * SURE, ONIZ_FPS * 2, 10      # ısınma: kar, yığılan ışıklar gibi boş başlayan efektler dolsun
ADIM = 3              # kare başına hesap: her karede zar atan efektler (kayan yıldız) motordakine yakın sıklıkta görünsün
_onbellek = {}


def _ses(t, odak):
    """Müzik kartlarının örnek ritmi (120 vuruş/dk): AudioAnalyzer.snapshot ile aynı alanlar."""
    vurus = t * 2 + (.5 if odak == "Tiz" else 0)
    guc = math.exp(-(vurus % 1) * 3.5)
    bas, tiz = .2 + .75 * guc, .25 + .5 * math.exp(-(t * 4 % 1) * 3)
    duzey = {"Bas": bas, "Tiz": tiz}.get(odak, .3 + .5 * guc)
    bantlar = [min(1, (bas * (1 - i / 16) + tiz * i / 16) * (.65 + .35 * math.sin(t * 2.7 + i * 1.9))) for i in range(16)]
    return {"level": duzey, "bass": bas, "mid": .4, "treble": tiz, "bands": bantlar, "beat": guc, "beats": int(vurus)}


def _film(t):
    """Ekran rengi kartının örnek filmi: 1,7 sn'de bir değişen sahnede kayan renkler."""
    sahne = int(t / 1.7) * .29
    satir = [hsv(sahne + .16 * math.sin(x / SUTUN * 4 + t * 1.3), .85, .35 + .65 * math.sin(x * .45 - t * 1.6) ** 2) for x in range(SUTUN)]
    return SimpleNamespace(izgara=satir * SATIR, siyah=False)


def _kareler(cls, p):
    e, simdi = cls(), [0.0]
    if cls.hedefli:
        for katman in p.tarif.katmanlar if cls is KatmanliEfekt else ():      # önizleme bütün cihazları temsil eder: yalnızca bir cihaza ait katman da görünür
            katman.kapsam = ()
        hedef = [{"id": "", "n": ONIZ_LED, "pos": [(i, 0) for i in range(ONIZ_LED)], "cevre": None, "serit": True, "yon": "Soldan sağa",
                  "akis": lambda yon: linear_u(ONIZ_LED, yon)}]

        def kare(t, dt):
            if issubclass(cls, EkranRengi):
                e.kaynak = _film(t if cls is EkranRengi else t + 9)
                return EkranRengi.kare(e, hedef, dt, p)[""]
            e.duzey = _ses(t, p.focus)["level"]
            return e.kare(hedef, dt, p)[""]
    else:
        e.setup(ONIZ_LED)
        e.audio = lambda _: _ses(simdi[0], p.focus)
        e.oran = lambda: .5 - .5 * math.cos(2 * math.pi * simdi[0] / SURE)      # Sıcaklık kartı: örnek ısınma ve soğuma

        def kare(t, dt):
            simdi[0] = t
            return e.frame(t, dt, p)
    dt = 1 / ONIZ_FPS / ADIM
    k = [list(kare(i * dt, dt)) for i in range((ISINMA + KARE + GECIS) * ADIM)][ISINMA * ADIM::ADIM]
    for i in range(GECIS):                    # döngünün sonu başına karışır: dikiş görünmez
        k[i] = [mix(a, b, i / GECIS) for a, b in zip(k[KARE + i], k[i])]
    return k[:KARE]


def onizleme(cls, p):
    """KARE adet karenin LED renkleri, art arda r g b bayt olarak (base64). Aynı ayarla ikinci kez hesaplanmaz."""
    anahtar = cls.name + json.dumps(vars(p), default=lambda x: x.tolist() if hasattr(x, "tolist") else repr(x) if callable(x) else
                                    sorted(x) if isinstance(x, frozenset) else vars(x), sort_keys=True)
    sonuc = _onbellek.get(anahtar)            # sayfa iki isteği aynı anda gönderebilir: öteki bu sırada önbelleği boşaltırsa sonuç kaybolmasın
    if sonuc is None:
        if len(_onbellek) > 400:              # palet ve hız değiştikçe birikmesin
            _onbellek.clear()
        for _ in range(10):                   # rastgele aralıklı efekt bu döngüye hiç denk gelmediyse baştan dene
            kareler = [bytes(max(0, min(255, int(v))) for renk in kare for v in renk) for kare in _kareler(cls, p)]
            if len(set(kareler)) > 1:
                break
        sonuc = _onbellek[anahtar] = base64.b64encode(b"".join(kareler)).decode()
    return sonuc
