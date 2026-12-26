"""Oyun efektleri: Pacman, Tetris, Yılan oyunu, Tuğla kırma, Uzay savaşı, Pong. Kendi kendilerine oynarlar. Her cihaz kendi oyununu oynar; klavyede tuşların satır ve sütunları, ötekilerde LED sırası kullanılır.

Bağlı olduğu modüller: efektler, temel
"""

import math
import random
from types import SimpleNamespace

from .efektler import Effect
from .temel import BLACK, hsv, mix, scale, WHITE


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


def _alan(tg, yatay=False):
    """Oyun alanı: (genişlik, yükseklik, her LED'in (satır, sütun) hücresi). Tek sıra LED tek sütundur; yatay: tek satır."""
    if tg.get("mat"):
        w, h, sutun, satir = tg["mat"]
        return w, h, list(zip(satir, sutun))
    n = tg["n"]
    if yatay:
        return n, 1, [(0, i) for i in range(n)]
    hucre = [None] * n
    for r, i in enumerate(sorted(range(n), key=lambda i: tg["pos"][i][::-1])):       # yukarıdan aşağı
        hucre[i] = (r, 0)
    return 1, n, hucre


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
        w, h, hucre = _alan(tg)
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


class Tahta(Oyun):
    """Hücrelerde oynanan oyun: yeni(o) turu baştan kurar, adim(o, sn, hiz) yanan hücreleri verir: {(satır, sütun): renk}."""
    yatay, PARLA = False, .5                             # PARLA: tur bitince tahtanın parlaması, sn

    def kur(self, tg):
        w, h, hucre = _alan(tg, self.yatay)
        o = SimpleNamespace(tg=tg, w=w, h=h, hucre=hucre, var=set(hucre), bitti=0.0, son={})
        if hucre:
            self.yeni(o)
        return o

    def ciz(self, o, dt, p):
        if not o.hucre:
            return []
        if o.bitti > 0:                                  # son görüntü beyaza parlayıp söner, sonra yeni tur
            o.bitti = max(0.0, o.bitti - dt)
            k = o.bitti / self.PARLA
            if not o.bitti:
                self.yeni(o)
            return [scale(mix(o.son[h], WHITE, k), k) if h in o.son else BLACK for h in o.hucre]
        o.son = self.adim(o, dt, p)
        return [o.son.get(h, BLACK) for h in o.hucre]


class YilanOyunu(Tahta):
    """Yılan en kısa yoldan yeme gider, yedikçe uzar; kenardan çıkan öbür taraftan girer. Yeterince uzayınca ya da sıkışınca baştan başlar."""
    name = "Yılan oyunu"
    yatay = True

    def yeni(self, o):
        bas = random.choice(o.hucre)
        o.govde, o.yem, o.sayac, o.nefes = [bas], None, 0.0, 0.0

    def _yol(self, o):
        """Yeme giden en kısa yolun ilk hücresi; yol yoksa boş bir komşu, o da yoksa None."""
        def komsu(h):
            return [((h[0] + a) % o.h, (h[1] + b) % o.w) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))]
        dolu = set(o.govde)
        ilk = {h: h for h in komsu(o.govde[0]) if h not in dolu}
        sira = list(ilk)
        for h in sira:                                   # sıra gezilirken uzar: genişlik öncelikli arama
            if h == o.yem:
                return ilk[h]
            for k in komsu(h):
                if k not in dolu and k not in ilk:
                    ilk[k] = ilk[h]
                    sira.append(k)
        return sira[0] if sira else None

    def adim(self, o, dt, p):
        o.nefes += dt
        o.sayac += dt * p.speed * max(7, max(o.w, o.h) / 3)
        while o.sayac >= 1 and not o.bitti:
            o.sayac -= 1
            if o.yem is None:
                bos = sorted(o.var - set(o.govde))       # yalnızca LED'i olan yere
                o.yem = random.choice(bos) if bos else None
            git = self._yol(o)
            if git is None or len(o.govde) > max(3, min(30, len(o.var) // 3)):
                o.bitti = self.PARLA
                break
            o.govde.insert(0, git)
            if git == o.yem:
                o.yem = None
            else:
                o.govde.pop()
        n = len(o.govde)
        out = {h: scale((0, 220, 60), 1 - .75 * i / n) for i, h in enumerate(o.govde)}
        out[o.govde[0]] = (190, 255, 60)
        if o.yem:
            out[o.yem] = scale((255, 30, 0), .65 + .35 * math.sin(o.nefes * 8))
        return out


class TuglaKirma(Tahta):
    """Top tuğlaları tek tek kırar, alttaki çubuk onu karşılar; tuğlalar bitince yenileri gelir."""
    name = "Tuğla kırma"

    def yeni(self, o):
        o.sira = max(1, o.h // 3)                        # tuğla satırı sayısı
        o.tugla = {(r, c): hsv(.83 * r / o.sira if o.w > 1 else .83 * r / o.h * 3, 1, .85) for r, c in o.var if r < o.sira}
        o.y, o.x, o.vx, o.vy = o.h - 2.0, (o.w - 1) / 2, 0.0, -1.0
        o.cubuk = o.x
        self._nisan(o)

    @staticmethod
    def _nisan(o):
        """Top çubuktan rastgele bir tuğlaya doğru çıkar; çok yatık gidemez."""
        r, c = random.choice(sorted(o.tugla)) if o.tugla else (0, 0)
        o.vx = max(-2.0, min(2.0, (c - o.x) / max(1.0, o.y - r)))

    def adim(self, o, dt, p):
        yol = dt * p.speed * max(6, o.h * .8)
        while yol > 0 and not o.bitti:
            a = min(yol, .4)                             # küçük adım: top tuğlanın içinden atlamasın
            yol -= a
            o.y += o.vy * a
            o.x += o.vx * a
            if not 0 <= o.x <= o.w - 1:
                o.x, o.vx = max(0.0, min(o.w - 1.0, o.x)), -o.vx
            if o.tugla.pop((round(o.y), round(o.x)), None):
                o.vy = 1.0
                if not o.tugla:
                    o.bitti = self.PARLA
            elif o.y <= 0:
                o.y, o.vy = 0.0, 1.0
            elif o.y >= o.h - 2 and o.vy > 0:
                o.y, o.vy = max(0.0, o.h - 2.0), -1.0
                self._nisan(o)
            o.cubuk += (o.x - o.cubuk) * min(1.0, a * 1.5)
        out = dict(o.tugla)
        en = max(1, o.w // 6)
        sol = max(0, min(o.w - en, round(o.cubuk - (en - 1) / 2)))
        out.update({(o.h - 1, sol + i): (60, 140, 255) for i in range(en)})
        out[round(o.y), round(o.x)] = WHITE
        return out


class UzaySavasi(Tahta):
    """Uzaylılar sağa sola yürüyüp aşağı iner, alttaki gemi onları vurur; hepsi bitince ya da biri aşağı varınca yeni dalga gelir."""
    name = "Uzay savaşı"
    RENK = ((255, 0, 170), (0, 220, 255), (90, 255, 0))

    def yeni(self, o):
        en = max(1, o.w * 2 // 3)
        satir = max(1, o.h // 3)
        o.uzayli = {(r, c): self.RENK[(r if o.w > 1 else r // 2) % 3] for r in range(satir) for c in range(en) if (r + c) % 2 == 0}
        o.yon, o.sayac, o.gemi, o.mermi, o.patlama = 1, 0.0, o.w / 2, None, {}

    def adim(self, o, dt, p):
        o.patlama = {h: k - dt * 4 for h, k in o.patlama.items() if k > dt * 4}
        o.sayac += dt * p.speed * 2.5
        if o.sayac >= 1:
            o.sayac = 0.0
            if any(not 0 <= c + o.yon < o.w for _, c in o.uzayli):      # kenara vardı: bir satır iner, geri döner
                o.yon = -o.yon
                o.uzayli = {(r + 1, c): k for (r, c), k in o.uzayli.items()}
            else:
                o.uzayli = {(r, c + o.yon): k for (r, c), k in o.uzayli.items()}
        hedef = max(o.uzayli, key=lambda h: (h[0], -abs(h[1] - o.gemi)))[1] + o.yon      # en alttakilerin yakını; yürüyeceği yere
        fark = max(0, min(o.w - 1, hedef)) - o.gemi
        yol = dt * p.speed * 14
        o.gemi += max(-yol, min(yol, fark))
        if o.mermi is None and abs(fark) < .6:
            o.mermi = [o.h - 2.0, round(o.gemi)]
        yol = dt * p.speed * max(12, o.h)
        while o.mermi and yol > 0:
            h = round(o.mermi[0]), o.mermi[1]
            if o.uzayli.pop(h, None):
                o.patlama[h], o.mermi = 1.0, None
            elif h[0] <= 0:
                o.mermi = None
            else:
                o.mermi[0] -= min(yol, .5)
                yol -= .5
        if not o.uzayli or max(r for r, _ in o.uzayli) >= o.h - 1:
            o.bitti = self.PARLA
        out = dict(o.uzayli)
        if o.mermi:
            out[round(o.mermi[0]), o.mermi[1]] = (255, 240, 120)
        out.update({h: mix((255, 60, 0), WHITE, k) if k > .5 else scale((255, 60, 0), k * 2) for h, k in o.patlama.items()})
        out[o.h - 1, round(o.gemi)] = WHITE
        return out


class Pong(Tahta):
    """İki çubuk topu birbirine atar (paletin ilk iki rengi), her vuruşta top hızlanır; kaçıran taraf sayıyı verir."""
    name = "Pong"
    colors = 2
    yatay = True

    def yeni(self, o):
        o.x, o.y, o.vx, o.vy = (o.w - 1) / 2, (o.h - 1) / 2, random.choice((-1.0, 1.0)), random.uniform(-.4, .4)
        o.hiz, o.cubuk, o.kacti = 1.0, [o.y, o.y], False

    def adim(self, o, dt, p):
        boy, son = max(1, round(o.h / 3)), o.w - 1
        yol = dt * p.speed * o.hiz * max(9, o.w * .6)
        while yol > 0 and not o.bitti:
            a = min(yol, .5)
            yol -= a
            o.x += o.vx * a
            o.y += o.vy * a if o.h > 1 else 0
            if not 0 <= o.y <= o.h - 1:
                o.y, o.vy = max(0.0, min(o.h - 1.0, o.y)), -o.vy
            if not 1 <= o.x <= son - 1 and (o.x < 1) == (o.vx < 0):
                if o.kacti or o.w < 4:
                    o.bitti = self.PARLA
                    break
                o.vx, o.vy, o.hiz = -o.vx, random.uniform(-.4, .4), min(2.0, o.hiz * 1.06)
                o.kacti = random.random() < .1           # sıradaki vuruş kaçacak
            k = o.vx > 0
            if not o.kacti:
                o.cubuk[k] += (o.y - o.cubuk[k]) * min(1.0, a * .5)
        out = {}
        for k, renk in enumerate((p.c1, p.c2)):
            ust = max(0, min(o.h - boy, round(o.cubuk[k] - (boy - 1) / 2)))
            out.update({(ust + i, son * k): renk for i in range(boy)})
        out[round(o.y), round(o.x)] = WHITE
        return out


OYUNLAR = {e.name: e for e in (Pacman, Tetris, YilanOyunu, TuglaKirma, UzaySavasi, Pong)}
