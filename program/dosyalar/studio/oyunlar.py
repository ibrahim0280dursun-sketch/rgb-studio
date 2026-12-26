"""Oyun efektleri: Pacman ve Tetris. Her cihaz kendi oyununu oynar; klavyede tuşların satır ve sütunları, ötekilerde LED sırası kullanılır.

Bağlı olduğu modüller: efektler, temel
"""

import math
import random
from types import SimpleNamespace

from .efektler import Effect
from .temel import BLACK, mix, scale, WHITE


class Oyun(Effect):
    """kur(tg): cihazın yeni oyunu; ciz(oyun, dt, p): n adet renk."""
    hedefli = True

    def __init__(self):
        super().__init__()
        self.oyunlar = {}

    def kare(self, hedefler, dt, p):
        self.oyunlar = {tg["id"]: eski if (eski := self.oyunlar.get(tg["id"])) and eski.tg is tg else self.kur(tg) for tg in hedefler}
        return {k: self.ciz(o, dt, p) for k, o in self.oyunlar.items()}

    def frame(self, t, dt, p):
        tg = self.oyunlar[""].tg if "" in self.oyunlar else {"id": "", "n": self.n, "pos": [(i, 0) for i in range(self.n)]}
        return self.kare([tg], dt, p)[""]


class Pacman(Oyun):
    """Pacman satırları yılan gibi dolaşıp yemleri yer, hayaletler kovalar; sondaki büyük yemi yiyince geri dönüp onları yer."""
    name = "Pacman"
    HAYALET = ((255, 0, 0), (255, 90, 160), (0, 220, 255), (255, 110, 0))

    def kur(self, tg):
        yol = list(range(tg["n"]))
        if tg.get("mat"):
            _, _, sutun, satir = tg["mat"]
            yol.sort(key=lambda i: (satir[i], -sutun[i] if satir[i] % 2 else sutun[i]))
        return SimpleNamespace(tg=tg, yol=yol, x=0.0)

    def ciz(self, o, dt, p):
        n = len(o.yol)
        o.x = (o.x + dt * p.speed * max(6, n / 8)) % (2 * n + 2)
        serit, donus = [BLACK] * n, o.x - n             # donus > 0: büyük yem yendi, geri geliyor
        pac = o.x - 1 if donus < 0 else n - 1 - donus

        def koy(yer, renk):                             # iki LED arasındayken ikisi de kısmen yanar
            a = math.floor(yer)
            for i, k in ((a, 1 - yer + a), (a + 1, yer - a)):
                if 0 <= i < n:
                    serit[i] = mix(serit[i], renk, k)

        if donus < 0:
            for i in range(max(0, math.ceil(pac)), n):
                if i % 2 == 0:
                    serit[i] = (45, 32, 22)
            serit[-1] = scale((255, 190, 150), .55 + .45 * math.sin(o.x * 1.5))
        for j, renk in enumerate(self.HAYALET):
            if donus < 0:
                koy(pac - 3 - 2 * j, renk)
            elif donus < 6 + 4 * j:                     # hayalet yarı hızda kaçar, Pacman ona 6 + 4j adımda yetişir
                koy(n - 4 - 2 * j - donus / 2, (30, 30, 255))
        koy(pac, scale((255, 210, 0), .75 + .25 * math.sin(o.x * 3)))
        out = [BLACK] * n
        for i, renk in zip(o.yol, serit):
            out[i] = renk
        return out


def _cevir(sekil):
    """Parçanın farklı dört duruşu: (satır, sütun) hücreleri, sol üstten başlar."""
    durus = []
    for _ in range(4):
        sekil = [(c, -r) for r, c in sekil]
        a, b = min(r for r, _ in sekil), min(c for _, c in sekil)
        sekil = sorted((r - a, c - b) for r, c in sekil)
        if sekil not in durus:
            durus.append(sekil)
    return durus


class Tetris(Oyun):
    """Parçalar yukarıdan düşer, en iyi yere oturur; dolan satır parlayıp silinir. Tek sıra LED'de parçalar üst üste yığılır."""
    name = "Tetris"
    PARCALAR = tuple((renk, _cevir(sekil)) for renk, sekil in (
        ((0, 220, 255), [(0, 0), (0, 1), (0, 2), (0, 3)]), ((255, 200, 0), [(0, 0), (0, 1), (1, 0), (1, 1)]),
        ((170, 0, 255), [(0, 0), (0, 1), (0, 2), (1, 1)]), ((0, 230, 40), [(0, 1), (0, 2), (1, 0), (1, 1)]),
        ((255, 0, 0), [(0, 0), (0, 1), (1, 1), (1, 2)]), ((0, 50, 255), [(0, 0), (1, 0), (1, 1), (1, 2)]),
        ((255, 100, 0), [(0, 2), (1, 0), (1, 1), (1, 2)])))
    PARLA = .35                                          # sn; silinen satırın parlaması

    def kur(self, tg):
        n = tg["n"]
        if tg.get("mat"):
            w, h, sutun, satir = tg["mat"]
            hucre = list(zip(satir, sutun))
        else:
            w, h, hucre = 1, n, [None] * n
            for r, i in enumerate(sorted(range(n), key=lambda i: tg["pos"][i][::-1])):       # yukarıdan aşağı
                hucre[i] = (r, 0)
        return SimpleNamespace(tg=tg, w=w, h=h, hucre=hucre, dolu={}, parca=None, y=0.0, sil=(), kalan=0.0)

    def _sec(self, o):
        """Sıradaki parça ve oturacağı yer: (renk, hücreler, satır, sütun); sığmıyorsa satır taşar."""
        renk, durus = random.choice(self.PARCALAR)
        if o.w < 4:                                      # dar alan: her zaman sığan düz parçalar
            durus = [[(r, 0) for r in range(random.randint(1, max(1, min(3, o.h // 3))))]]
        en_iyi = None
        for d in durus:
            for c in range(o.w - max(c for _, c in d)):
                r = -4
                while all(a + r + 1 < o.h and (a + r + 1, b + c) not in o.dolu for a, b in d):
                    r += 1
                yeni = {(a + r, b + c) for a, b in d}
                delik = sum((a + 1, b) not in yeni and (a + 1, b) not in o.dolu and a + 1 < o.h for a, b in yeni)
                puan = (min(a for a, _ in yeni) < 0, delik * 2 - sum(a for a, _ in yeni) / len(yeni) + random.random() * .5)
                if en_iyi is None or puan < en_iyi[0]:
                    en_iyi = puan, (renk, d, r, c)
        return en_iyi[1]

    def ciz(self, o, dt, p):
        if o.kalan > 0:
            o.kalan -= dt
            if o.kalan <= 0:
                for s in o.sil:                          # yukarıdan aşağı: üstteki satırlar bir iner
                    o.dolu = {(r + (r < s), c): k for (r, c), k in o.dolu.items() if r != s}
                o.sil = ()
        elif o.parca is None:
            o.parca, o.y = self._sec(o), -2.0
        else:
            renk, d, satir, sutun = o.parca
            o.y += dt * p.speed * max(7, o.h * .9)
            if o.y >= satir:
                o.dolu.update({(a + satir, b + sutun): renk for a, b in d if a + satir >= 0})
                o.parca = None
                dolu = tuple(r for r in range(o.h) if all((r, c) in o.dolu for c in range(o.w)))
                if any(a + satir < 0 for a, _ in d) or o.w == 1 and len(dolu) == o.h:      # tepeye vardı: hepsi silinir
                    o.sil, o.kalan = tuple(range(o.h)), self.PARLA
                elif dolu and o.w > 1:
                    o.sil, o.kalan = dolu, self.PARLA
        dusen = {}
        if o.parca:
            renk, d, satir, sutun = o.parca
            y = min(satir, math.floor(o.y))
            dusen = {(a + y, b + sutun): renk for a, b in d}
        out = []
        for h in o.hucre:
            c = dusen.get(h) or scale(o.dolu.get(h, BLACK), .7)
            out.append(mix(c, WHITE, max(0.0, o.kalan / self.PARLA)) if h[0] in o.sil and h in o.dolu else c)
        return out


OYUNLAR = {e.name: e for e in (Pacman, Tetris)}
