"""Şarkı modları: MusicEffect'ten türer, self.audio(p) ile ses verisini alır. MUSIC_EFFECTS ve ALL_EFFECTS burada.

Bağlı olduğu modüller: efektler, ses, temel
"""

import math
import random

from .temel import add, BLACK, hsv, mix, scale, WHITE
from .efektler import Effect, EFFECTS, palette, PALET
from .ses import AUDIO


class MusicEffect(Effect):
    needs_audio = True

    def audio(self, p):
        """Moda özel odak (Tümü/Bas/Tiz), duyarlılık ve vuruş hassasiyetiyle ses verisi."""
        return AUDIO.snapshot(getattr(p, "focus", "Tümü"), getattr(p, "sens", 1.0), getattr(p, "thr", 1.5))


class MusicPulse(MusicEffect):
    name = "Ritim nabzı"

    def frame(self, t, dt, p):
        a = self.audio(p)
        cols = palette(p)
        c = cols[a["beats"] % len(cols)]
        return [scale(c, 0.05 + 0.95 * max(a["beat"], a["bass"] * 0.5))] * self.n


class MusicBeatColors(MusicEffect):
    name = "Ritim renkleri"

    def frame(self, t, dt, p):
        a = self.audio(p)
        return [hsv(a["beats"] * 0.17, 1, 0.05 + 0.95 * max(a["beat"], a["level"] * 0.5))] * self.n


class MusicSpectrum(MusicEffect):
    name = "Spektrum"

    def frame(self, t, dt, p):
        a = self.audio(p)
        bands, n = a["bands"], self.n
        out = []
        for i in range(n):
            b = min(len(bands) - 1, int(i * len(bands) / n))
            out.append(hsv(0.8 * b / len(bands), 1, 0.03 + 0.97 * bands[b]))
        return out


class MusicVU(MusicEffect):
    name = "Ses seviyesi"

    def setup(self, n):
        super().setup(n)
        self.lv = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        self.lv = max(a["level"], self.lv - dt * 1.5)
        n = self.n
        lit = self.lv * n
        return [hsv(0.33 * (1 - i / max(1, n - 1)), 1, max(0.03, min(1.0, lit - i))) for i in range(n)]


class MusicWave(MusicEffect):
    name = "Bas dalgası"

    def setup(self, n):
        super().setup(n)
        self.off = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        self.off += dt * p.speed * (0.15 + a["bass"] * 1.6)
        v = 0.2 + 0.8 * max(a["level"], a["beat"] * 0.8)
        n = self.n
        return [hsv(i / n - self.off, 1, v) for i in range(n)]


class MusicConfetti(MusicEffect):
    name = "Ritim konfeti"

    def setup(self, n):
        super().setup(n)
        self.buf = [BLACK] * n
        self.seen = None

    def frame(self, t, dt, p):
        a = self.audio(p)
        decay = 0.5 ** (dt * 5)
        self.buf = [scale(c, decay) for c in self.buf]
        if self.seen is not None and a["beats"] != self.seen:
            for _ in range(max(1, self.n // 4)):
                self.buf[random.randrange(self.n)] = hsv(random.random())
        self.seen = a["beats"]
        if random.random() < a["treble"] * 0.5:
            self.buf[random.randrange(self.n)] = mix(hsv(random.random()), WHITE, 0.5)
        return list(self.buf)



class MusicBassFlash(MusicEffect):
    name = "Bas flaşı"

    def frame(self, t, dt, p):
        a = self.audio(p)
        k = max(a["beat"], a["bass"] ** 2 * 0.6)
        return [mix(scale(p.c2, 0.15), mix(p.c1, WHITE, 0.4), k)] * self.n


class MusicCenterVU(MusicEffect):
    name = "Merkezden ses"

    def setup(self, n):
        super().setup(n)
        self.lv = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        self.lv = max(a["level"], self.lv - dt * 1.5)
        n = self.n
        c = (n - 1) / 2
        half = max(1.0, n / 2)
        out = []
        for i in range(n):
            d = abs(i - c) / half
            k = max(0.0, min(1.0, (self.lv - d) * half))
            out.append(hsv(0.33 * (1 - d), 1, max(0.03, k)))
        return out


class MusicBeatComet(MusicEffect):
    name = "Ritim kuyruklu yıldız"

    def setup(self, n):
        super().setup(n)
        self.pos = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        n = self.n
        self.pos = (self.pos + dt * p.speed * n * (0.2 + 1.8 * a["bass"])) % n
        col = hsv(a["beats"] * 0.17)
        tail = max(2.0, n * 0.4)
        return [scale(col, max(0.0, 1 - ((self.pos - i) % n) / tail) ** 2 * (0.3 + 0.7 * max(a["level"], a["beat"])))
                for i in range(n)]


class MusicSpectrumFlow(MusicEffect):
    name = "Spektrum akışı"

    def setup(self, n):
        super().setup(n)
        self.buf = [BLACK] * n
        self.acc = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        bands = a["bands"]
        dom = max(range(len(bands)), key=lambda i: bands[i])
        new = hsv(0.8 * dom / len(bands), 1, a["level"])
        self.acc += dt * 30 * p.speed
        while self.acc >= 1:
            self.acc -= 1
            self.buf = [new] + self.buf[:-1]
        return list(self.buf)


class MusicTreble(MusicEffect):
    name = "Tiz parıltısı"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n

    def frame(self, t, dt, p):
        a = self.audio(p)
        base = scale(p.c1, 0.05 + 0.5 * a["bass"])
        out = []
        for i in range(self.n):
            self.k[i] *= 0.5 ** (dt * 10)
            if random.random() < a["treble"] * 0.15:
                self.k[i] = 1.0
            out.append(mix(base, mix(p.c2, WHITE, 0.5), self.k[i]))
        return out


def audio_on(a):
    """Şarkı çalıyor mu (ses seviyesinden bağımsız 'tam parlak' modlar için)."""
    return a["level"] > 0.02 or a["beat"] > 0.05


def dominant_hue(a):
    bands = a["bands"]
    i = max(range(len(bands)), key=lambda k: bands[k])
    return 0.8 * i / len(bands)


class MusicCometSpectrum(MusicEffect):
    """Ritim kuyruklu yıldız + spektrum akışı: baş, o anki baskın frekansın renginde ve TAM parlak;
    kuyruk geçmiş renkleri taşır. Hız basla artar, ses seviyesi parlaklığı düşürmez."""
    name = "Ritim yıldızı spektrumu"

    def setup(self, n):
        super().setup(n)
        self.buf = [BLACK] * n
        self.pos = 0.0

    def frame(self, t, dt, p):
        a = self.audio(p)
        n = self.n
        self.buf = [scale(c, 0.5 ** (dt * 3.5)) for c in self.buf]
        step = dt * p.speed * n * (0.25 + 2.2 * max(a["bass"], a["beat"]))
        if audio_on(a):
            col = hsv(dominant_hue(a))
            start = self.pos
            self.pos = (self.pos + step) % n
            k = int(min(n, step + 1))
            for j in range(k):                      # hızlıyken aradaki LED'leri de doldur
                self.buf[int(start + j * step / max(1, k)) % n] = col
            self.buf[int(self.pos) % n] = mix(col, WHITE, 0.25 * a["beat"])
        return list(self.buf)


class MusicBars(MusicEffect):
    name = "Frekans çubukları"

    def frame(self, t, dt, p):
        a = self.audio(p)
        bands, n = a["bands"], self.n
        out = []
        for i in range(n):
            b = min(len(bands) - 1, int(i * len(bands) / n))
            out.append(hsv(0.8 * b / len(bands)) if bands[b] > 0.35 else scale(hsv(0.8 * b / len(bands)), 0.04))
        return out


class MusicBeatRing(MusicEffect):
    name = "Vuruş halkası"

    def setup(self, n):
        super().setup(n)
        self.rings = []
        self.seen = None

    def frame(self, t, dt, p):
        a = self.audio(p)
        n = self.n
        if self.seen is not None and a["beats"] != self.seen:
            cols = palette(p)
            self.rings.append([0.0, cols[a["beats"] % len(cols)]])
        self.seen = a["beats"]
        c = (n - 1) / 2
        out = [BLACK] * n
        alive = []
        for r in self.rings:
            r[0] += dt * p.speed * n * 0.9
            if r[0] < n / 2 + 2:
                alive.append(r)
            for i in range(n):
                k = max(0.0, 1 - abs(abs(i - c) - r[0]) / 1.6)
                if k > 0:
                    out[i] = add(out[i], scale(r[1], k))
        self.rings = alive[-6:]
        return out


class MusicScanner(MusicEffect):
    name = "Ritim tarayıcı"

    def setup(self, n):
        super().setup(n)
        self.pos, self.dir, self.seen = 0.0, 1, None

    def frame(self, t, dt, p):
        a = self.audio(p)
        n = self.n
        if self.seen is not None and a["beats"] != self.seen:
            self.dir = -self.dir
        self.seen = a["beats"]
        self.pos += self.dir * dt * p.speed * n * (0.4 + 1.6 * a["bass"])
        if self.pos < 0 or self.pos > n - 1:
            self.dir = -self.dir
            self.pos = max(0.0, min(n - 1.0, self.pos))
        col = palette(p)[a["beats"] % len(palette(p))]
        w = max(1.5, n * 0.12)
        return [scale(col, max(0.0, 1 - abs(i - self.pos) / w) ** 1.5) for i in range(n)]


class MusicDisco(MusicEffect):
    name = "Disko ritmi"

    def setup(self, n):
        super().setup(n)
        self.cols = [hsv(random.random()) for _ in range(n)]
        self.seen = None

    def frame(self, t, dt, p):
        a = self.audio(p)
        if self.seen is not None and a["beats"] != self.seen:
            self.cols = [hsv(random.random()) for _ in range(self.n)]
        self.seen = a["beats"]
        k = 0.25 + 0.75 * a["beat"] if audio_on(a) else 0.05
        return [scale(c, k) for c in self.cols]


class MusicHeart(MusicEffect):
    name = "Bas kalp atışı"

    def frame(self, t, dt, p):
        a = self.audio(p)
        x = 1 - a["beat"]                       # vuruştan sonra geçen süre gibi
        k = math.exp(-((x - 0.05) / 0.05) ** 2) + 0.6 * math.exp(-((x - 0.3) / 0.07) ** 2)
        cols = palette(p)
        return [scale(cols[a["beats"] % len(cols)], 0.04 + 0.96 * min(1.0, k))] * self.n


class MusicTrebleRain(MusicEffect):
    name = "Tiz yağmuru"

    def setup(self, n):
        super().setup(n)
        self.b = [BLACK] * n
        self.drops = []

    def frame(self, t, dt, p):
        a = self.audio(p)
        n = self.n
        self.b = [scale(c, 0.5 ** (dt * 6)) for c in self.b]
        if random.random() < a["treble"] * 0.6:
            self.drops.append([0.0, hsv(0.5 + 0.3 * random.random())])
        alive = []
        for d in self.drops:
            d[0] += dt * p.speed * n * 0.8
            if d[0] < n:
                self.b[int(d[0])] = d[1]
                alive.append(d)
        self.drops = alive[-12:]
        return list(self.b)


class MusicMirror(MusicEffect):
    name = "Ayna spektrum"

    def frame(self, t, dt, p):
        a = self.audio(p)
        bands, n = a["bands"], self.n
        c = (n - 1) / 2
        out = []
        for i in range(n):
            d = abs(i - c) / max(1.0, c)
            b = min(len(bands) - 1, int(d * (len(bands) - 1) + 0.5))
            on = bands[b] > 0.3
            out.append(hsv(0.8 * b / len(bands), 1, 1 if on else 0.05))
        return out


MUSIC_EFFECTS = [MusicPulse, MusicBeatColors, MusicSpectrum, MusicVU, MusicWave, MusicConfetti,
                 MusicBassFlash, MusicCenterVU, MusicBeatComet, MusicSpectrumFlow, MusicTreble,
                 MusicCometSpectrum, MusicBars, MusicBeatRing, MusicScanner, MusicDisco, MusicHeart,
                 MusicTrebleRain, MusicMirror]

for _c in (MusicBassFlash, MusicTreble):
    _c.colors = 2
for _c in (MusicPulse, MusicBeatRing, MusicScanner, MusicHeart):
    _c.colors = PALET
ALL_EFFECTS = EFFECTS + MUSIC_EFFECTS
