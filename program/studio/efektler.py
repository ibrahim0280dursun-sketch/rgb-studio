"""Işık efektleri. Her efekt Effect'ten türer: name, setup(n), frame(t, dt, p) -> n adet (r, g, b).
Yeni efekt: sınıfı yaz, EFFECTS listesine ekle. p.c1/p.c2/palette(p): renkler, p.speed: hız.

Bağlı olduğu modüller: temel
"""

import math
import random
import time

try:
    import psutil
except ImportError:
    psutil = None

from .temel import add, BLACK, hsv, mix, scale, WHITE


# ----------------------------------------------------------------------------
# Efektler
# p.c1, p.c2 : renkler (r, g, b)   p.speed : hız çarpanı (1.0 = normal)
# ----------------------------------------------------------------------------
def palette(p):
    """Paletteki işaretli renkler (en az 1). Eski çağrılar için c1/c2'ye düşer."""
    cols = getattr(p, "colors", None)
    return list(cols) if cols else [p.c1, p.c2]


class Effect:
    name = "?"
    colors = 0          # kaç renk kullanır: 0 kendi renkleri, 1, 2, PALET (-1); dosyanın sonunda atanır

    def __init__(self):
        self.n = 0

    def setup(self, n):
        self.n = n

    def frame(self, t, dt, p):
        raise NotImplementedError


class Static(Effect):
    name = "Sabit renk"

    def frame(self, t, dt, p):
        return [p.c1] * self.n


class Breathing(Effect):
    name = "Nefes"

    def frame(self, t, dt, p):
        k = math.sin(math.pi * ((t * p.speed * 0.35) % 1)) ** 2
        return [scale(p.c1, 0.02 + 0.98 * k)] * self.n


class TwoColorBreathing(Effect):
    name = "İki renk nefes"

    def frame(self, t, dt, p):
        x = t * p.speed * 0.35
        k = math.sin(math.pi * (x % 1)) ** 2
        cols = palette(p)
        c = cols[int(x) % len(cols)]
        return [scale(c, 0.02 + 0.98 * k)] * self.n


class RainbowBreathing(Effect):
    name = "Gökkuşağı nefes"

    def frame(self, t, dt, p):
        x = t * p.speed * 0.35
        k = math.sin(math.pi * (x % 1)) ** 2
        return [hsv(int(x) * 0.13, 1, 0.02 + 0.98 * k)] * self.n


class Spectrum(Effect):
    name = "Renk döngüsü"

    def frame(self, t, dt, p):
        return [hsv(t * 0.08 * p.speed)] * self.n


class ColorSteps(Effect):
    name = "Renk adımları"
    COLORS = [(255, 0, 0), (255, 120, 0), (255, 255, 0), (0, 255, 0), (0, 255, 255), (0, 0, 255), (180, 0, 255)]

    def frame(self, t, dt, p):
        return [self.COLORS[int(t * p.speed * 0.8) % len(self.COLORS)]] * self.n


class RainbowWave(Effect):
    name = "Gökkuşağı dalgası"

    def frame(self, t, dt, p):
        n = self.n
        return [hsv(i / n - t * 0.25 * p.speed) for i in range(n)]


class Gradient(Effect):
    name = "İki renk geçiş"

    def frame(self, t, dt, p):
        n = self.n
        cols = palette(p)
        if len(cols) > 2:
            return [pal(cols, i / n + t * 0.1 * p.speed) for i in range(n)]
        return [mix(p.c1, p.c2, (math.sin(2 * math.pi * (i / n + t * 0.15 * p.speed)) + 1) / 2) for i in range(n)]


class HalfSpin(Effect):
    name = "Çift renk dönüşü"

    def frame(self, t, dt, p):
        n = self.n
        off = t * p.speed * 0.5
        cols = palette(p)
        return [cols[min(len(cols) - 1, int(((i / n + off) % 1) * len(cols)))] for i in range(n)]


class Comet(Effect):
    name = "Kuyruklu yıldız"

    def frame(self, t, dt, p):
        n = self.n
        pos = (t * p.speed * 0.6 % 1) * n
        tail = max(2.0, n * 0.45)
        out = []
        for i in range(n):
            d = (pos - i) % n
            k = max(0.0, 1 - d / tail) ** 2.2
            c = scale(p.c1, k)
            if d < 1:
                c = mix(c, WHITE, 0.35)
            out.append(c)
        return out


class DualComet(Effect):
    name = "Çift kuyruklu yıldız"

    def frame(self, t, dt, p):
        n = self.n
        pos = (t * p.speed * 0.6 % 1) * n
        tail = max(2.0, n * 0.35)
        out = []
        for i in range(n):
            d1 = (pos - i) % n
            d2 = (pos + n / 2 - i) % n
            k1 = max(0.0, 1 - d1 / tail) ** 2
            k2 = max(0.0, 1 - d2 / tail) ** 2
            out.append(add(scale(p.c1, k1), scale(p.c2, k2)))
        return out


class Larson(Effect):
    name = "Tarayıcı (KITT)"

    def frame(self, t, dt, p):
        n = self.n
        x = (t * p.speed * 0.8) % 2
        x = x if x < 1 else 2 - x
        pos = x * (n - 1)
        w = max(1.5, n * 0.12)
        return [scale(p.c1, max(0.0, 1 - abs(i - pos) / w) ** 1.5) for i in range(n)]


class TheaterChase(Effect):
    name = "Tiyatro takibi"

    def frame(self, t, dt, p):
        step = int(t * p.speed * 8)
        cols = palette(p)
        on = cols[(step // 3) % len(cols)]
        return [on if (i + step) % 3 == 0 else scale(p.c2, 0.08) for i in range(self.n)]


class RainbowChase(Effect):
    name = "Gökkuşağı takibi"

    def frame(self, t, dt, p):
        n = self.n
        step = int(t * p.speed * 8)
        return [hsv(i / n + t * 0.1) if (i + step) % 3 == 0 else BLACK for i in range(n)]


class ColorWipe(Effect):
    name = "Renk silme"

    def frame(self, t, dt, p):
        n = self.n
        cols = palette(p)
        k = len(cols)
        step = int(t * p.speed * n * 0.8) % (k * n)
        seg, pos = divmod(step, n)
        new, old = cols[(seg + 1) % k], cols[seg % k]
        return [new if i <= pos else old for i in range(n)]


class Police(Effect):
    name = "Polis"

    def frame(self, t, dt, p):
        n = self.n
        f = int(t * p.speed * 10) % 10
        red_on = f in (0, 2)
        blue_on = f in (5, 7)
        half = n // 2 or 1
        return [((255, 0, 0) if red_on else BLACK) if i < half else ((0, 0, 255) if blue_on else BLACK) for i in range(n)]


class Strobe(Effect):
    name = "Flaş"

    def frame(self, t, dt, p):
        return [p.c1 if (t * p.speed * 6) % 1 < 0.15 else BLACK] * self.n


class Heartbeat(Effect):
    name = "Kalp atışı"

    def frame(self, t, dt, p):
        x = (t * p.speed * 1.2) % 1
        k = math.exp(-((x - 0.10) / 0.04) ** 2) + 0.6 * math.exp(-((x - 0.28) / 0.05) ** 2)
        return [scale(p.c1, 0.03 + 0.97 * min(1.0, k))] * self.n


class Twinkle(Effect):
    name = "Yıldız parıltısı"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n
        self.col = [BLACK] * n

    def frame(self, t, dt, p):
        decay = 0.5 ** (dt * p.speed * 3)
        out = []
        for i in range(self.n):
            self.k[i] *= decay
            if self.k[i] < 0.05 and random.random() < 0.03 * p.speed:
                self.k[i] = 1.0
                self.col[i] = random.choice(palette(p))
            out.append(scale(self.col[i], self.k[i]))
        return out


class Confetti(Effect):
    name = "Konfeti"

    def setup(self, n):
        super().setup(n)
        self.buf = [BLACK] * n

    def frame(self, t, dt, p):
        decay = 0.5 ** (dt * p.speed * 4)
        self.buf = [scale(c, decay) for c in self.buf]
        if random.random() < 0.6 * p.speed:
            self.buf[random.randrange(self.n)] = hsv(random.random())
        return list(self.buf)


class Sparkle(Effect):
    name = "Işıltılı zemin"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n

    def frame(self, t, dt, p):
        decay = 0.5 ** (dt * 12)
        out = []
        for i in range(self.n):
            self.k[i] *= decay
            if random.random() < 0.015 * p.speed:
                self.k[i] = 1.0
            out.append(mix(scale(p.c1, 0.4), WHITE, self.k[i]))
        return out


class Meteor(Effect):
    name = "Meteor"

    def setup(self, n):
        super().setup(n)
        self.b = [0.0] * n

    def frame(self, t, dt, p):
        n = self.n
        for i in range(n):
            if random.random() > 0.4:
                self.b[i] *= 0.82
        head = int((t * p.speed * 0.7 % 1) * n)
        for j in range(max(1, n // 12)):
            self.b[(head - j) % n] = 1.0
        return [mix(scale(p.c1, b), WHITE, 0.4) if b > 0.98 else scale(p.c1, b) for b in self.b]


class Fire(Effect):
    name = "Ateş"

    def setup(self, n):
        super().setup(n)
        self.heat = [0.0] * n

    @staticmethod
    def heat_color(h):
        h = max(0.0, min(1.0, h))
        if h < 0.33:
            return (h / 0.33 * 255, 0, 0)
        if h < 0.66:
            return (255, (h - 0.33) / 0.33 * 200, 0)
        return (255, 200 + (h - 0.66) / 0.34 * 55, (h - 0.66) / 0.34 * 120)

    def frame(self, t, dt, p):
        n, h = self.n, self.heat
        cool = 0.55 / max(4, n) * 10 * p.speed
        for i in range(n):
            h[i] = max(0.0, h[i] - random.random() * cool * 0.3)
        for i in range(n - 1, 1, -1):
            h[i] = (h[i - 1] + h[i - 2] * 2) / 3
        if random.random() < 0.6:
            j = random.randrange(min(3, n))
            h[j] = min(1.0, h[j] + 0.4 + random.random() * 0.4)
        return [self.heat_color(x) for x in h]


class Lava(Effect):
    name = "Lav"

    def frame(self, t, dt, p):
        n = self.n
        s = t * p.speed
        out = []
        for i in range(n):
            x = i / n * 2 * math.pi
            v = (math.sin(x + s * 0.7) + math.sin(2 * x - s * 0.5) + math.sin(3 * x + s * 0.3)) / 6 + 0.5
            out.append(hsv(0.0 + v * 0.11, 1, 0.35 + 0.65 * v))
        return out


class Ocean(Effect):
    name = "Okyanus"

    def frame(self, t, dt, p):
        n = self.n
        s = t * p.speed
        out = []
        for i in range(n):
            x = i / n * 2 * math.pi
            v = (math.sin(x + s) + math.sin(2 * x - s * 0.6)) / 4 + 0.5
            out.append(mix((0, 20, 120), (0, 210, 255), v))
        return out


class Aurora(Effect):
    name = "Kutup ışıkları"

    def frame(self, t, dt, p):
        n = self.n
        s = t * p.speed * 0.5
        out = []
        for i in range(n):
            x = i / n * 2 * math.pi
            hue = 0.33 + 0.25 * (math.sin(x + s) + 1) / 2 + 0.2 * (math.sin(2 * x - s * 1.3) + 1) / 2
            v = 0.25 + 0.75 * ((math.sin(3 * x + s * 0.8) + 1) / 2)
            out.append(hsv(hue, 0.9, v))
        return out


class Lightning(Effect):
    name = "Yıldırım"

    def setup(self, n):
        super().setup(n)
        self.k = 0.0
        self.next = 0.0
        self.burst = 0

    def frame(self, t, dt, p):
        self.k *= 0.5 ** (dt * 25)
        if t >= self.next:
            self.k = 1.0
            if self.burst > 0:
                self.burst -= 1
                self.next = t + random.uniform(0.05, 0.15)
            else:
                self.burst = random.randint(1, 3)
                self.next = t + random.uniform(1.0, 4.0) / p.speed
        base = scale(p.c2, 0.05)
        return [mix(base, mix(p.c1, WHITE, 0.6), self.k)] * self.n


class Ripple(Effect):
    name = "Su halkası"

    def setup(self, n):
        super().setup(n)
        self.drops = []

    def frame(self, t, dt, p):
        n = self.n
        if random.random() < 0.025 * p.speed or not self.drops:
            self.drops.append([random.randrange(n), 0.0, random.choice(palette(p))])
        out = [BLACK] * n
        alive = []
        for d in self.drops:
            d[1] += dt * p.speed * n * 0.5
            fade = max(0.0, 1 - d[1] / (n * 0.6))
            if fade > 0:
                alive.append(d)
            for i in range(n):
                dist = min(abs(i - d[0]), n - abs(i - d[0]))
                k = max(0.0, 1 - abs(dist - d[1]) / 1.5) * fade
                if k > 0:
                    out[i] = add(out[i], scale(d[2], k))
        self.drops = alive[-6:]
        return out


class CPULoad(Effect):
    name = "İşlemci yükü"

    def setup(self, n):
        super().setup(n)
        self.load = 0.0
        self.shown = 0.0
        self.last = -1.0

    def frame(self, t, dt, p):
        if psutil is None:
            return [p.c1] * self.n
        if t - self.last > 0.5:
            self.load = psutil.cpu_percent(interval=None) / 100.0
            self.last = t
        self.shown += (self.load - self.shown) * min(1.0, dt * 3)
        hue = 0.33 * (1 - self.shown)  # yeşil -> kırmızı
        pulse = 0.75 + 0.25 * math.sin(t * (1 + self.shown * 8))
        return [hsv(hue, 1, pulse)] * self.n


class ClockColor(Effect):
    name = "Günün saati"

    def frame(self, t, dt, p):
        lt = time.localtime()
        day = (lt.tm_hour * 3600 + lt.tm_min * 60 + lt.tm_sec) / 86400
        n = self.n
        return [hsv(day + 0.04 * math.sin(2 * math.pi * (i / n) + t * p.speed)) for i in range(n)]


EFFECTS = [
    Static, Breathing, TwoColorBreathing, RainbowBreathing, Spectrum, ColorSteps,
    RainbowWave, Gradient, HalfSpin, Comet, DualComet, Larson, TheaterChase,
    RainbowChase, ColorWipe, Police, Strobe, Heartbeat, Twinkle, Confetti,
    Sparkle, Meteor, Fire, Lava, Ocean, Aurora, Lightning, Ripple, CPULoad, ClockColor,
]


# ----------------------------------------------------------------------------
# Ek ışık modları
# ----------------------------------------------------------------------------
def pal(stops, x):
    """Renk durakları arasında döngüsel geçiş (x: 0..1)."""
    x = x % 1.0
    pos = x * len(stops)
    k = int(pos)
    return mix(stops[k % len(stops)], stops[(k + 1) % len(stops)], pos - k)


class Plasma(Effect):
    name = "Plazma"

    def frame(self, t, dt, p):
        n, s = self.n, t * p.speed
        return [hsv(0.5 * math.sin(i / n * 9.42 + s) * 0.5 + 0.25 * math.sin(i / n * 18.85 - s * 1.3) + s * 0.05)
                for i in range(n)]


class Disco(Effect):
    name = "Disko"

    def setup(self, n):
        super().setup(n)
        self.cols = [hsv(random.random()) for _ in range(n)]
        self.next = 0.0

    def frame(self, t, dt, p):
        if t >= self.next:
            self.cols = [hsv(random.random()) for _ in range(self.n)]
            self.next = t + 0.5 / max(0.1, p.speed)
        return list(self.cols)


class Neon(Effect):
    name = "Neon tabela"

    def setup(self, n):
        super().setup(n)
        self.off_until = 0.0

    def frame(self, t, dt, p):
        if t > self.off_until and random.random() < 0.012 * p.speed:
            self.off_until = t + random.uniform(0.04, 0.25)
        k = (0.85 + 0.15 * random.random()) if t >= self.off_until else 0.06
        return [scale(p.c1, k)] * self.n


class Candle(Effect):
    name = "Mum ışığı"

    def setup(self, n):
        super().setup(n)
        self.v = [0.7] * n

    def frame(self, t, dt, p):
        out = []
        for i in range(self.n):
            self.v[i] += (random.uniform(0.4, 1.0) - self.v[i]) * min(1.0, dt * 8 * p.speed)
            out.append(scale((255, 105, 18), self.v[i]))
        return out


class Sunset(Effect):
    name = "Gün batımı"
    STOPS = [(255, 90, 0), (255, 0, 90), (120, 0, 190)]

    def frame(self, t, dt, p):
        n = self.n
        return [pal(self.STOPS, i / n + t * 0.03 * p.speed) for i in range(n)]


class Forest(Effect):
    name = "Orman"
    STOPS = [(0, 90, 0), (40, 200, 30), (140, 255, 40), (0, 130, 60)]

    def frame(self, t, dt, p):
        n, s = self.n, t * p.speed
        return [scale(pal(self.STOPS, i / n * 1.5 + s * 0.04), 0.55 + 0.45 * (math.sin(i * 1.7 + s * 2) + 1) / 2)
                for i in range(n)]


class Cyberpunk(Effect):
    name = "Siberpunk"
    STOPS = [(255, 0, 140), (120, 0, 255), (0, 230, 255)]

    def frame(self, t, dt, p):
        n = self.n
        out = [pal(self.STOPS, i / n * 2 + t * 0.12 * p.speed) for i in range(n)]
        if random.random() < 0.03 * p.speed:
            j = random.randrange(n)
            for k in range(j, min(n, j + max(1, n // 10))):
                out[k] = WHITE
        return out


class Ice(Effect):
    name = "Buz"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n

    def frame(self, t, dt, p):
        decay = 0.5 ** (dt * 6)
        out = []
        for i in range(self.n):
            self.k[i] *= decay
            if random.random() < 0.02 * p.speed:
                self.k[i] = 1.0
            base = scale(mix((60, 160, 255), (180, 235, 255), (math.sin(i * 0.9 + t * p.speed) + 1) / 2), 0.45)
            out.append(mix(base, WHITE, self.k[i]))
        return out


class Galaxy(Effect):
    name = "Galaksi"
    STOPS = [(25, 0, 70), (70, 0, 140), (10, 15, 90)]

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n
        self.c = [WHITE] * n

    def frame(self, t, dt, p):
        decay = 0.5 ** (dt * 3 * p.speed)
        out = []
        for i in range(self.n):
            self.k[i] *= decay
            if random.random() < 0.01 * p.speed:
                self.k[i], self.c[i] = 1.0, random.choice((WHITE, (255, 120, 230), (150, 200, 255)))
            out.append(mix(pal(self.STOPS, i / self.n + t * 0.02 * p.speed), self.c[i], self.k[i]))
        return out


class BlueFire(Fire):
    name = "Mavi alev"

    @staticmethod
    def heat_color(h):
        h = max(0.0, min(1.0, h))
        if h < 0.33:
            return (0, 0, h / 0.33 * 255)
        if h < 0.66:
            return (0, (h - 0.33) / 0.33 * 170, 255)
        return ((h - 0.66) / 0.34 * 200, 170 + (h - 0.66) / 0.34 * 85, 255)


class Bounce(Effect):
    name = "Zıplayan toplar"

    def setup(self, n):
        super().setup(n)
        self.balls = [[random.random(), random.uniform(0.5, 2.0), i] for i in range(3)]

    def frame(self, t, dt, p):
        n = self.n
        out = [BLACK] * n
        g = 2.5 * p.speed
        cols = palette(p) + [hsv(t * 0.1)]
        for b in self.balls:
            b[1] -= g * dt
            b[0] += b[1] * dt
            if b[0] <= 0:
                b[0], b[1] = 0.0, abs(b[1]) * 0.88
                if b[1] < 0.6 * math.sqrt(p.speed):
                    b[1] = random.uniform(1.6, 2.2) * math.sqrt(p.speed)
            b[0] = min(1.0, b[0])
            pos = b[0] * (n - 1)
            for i in range(n):
                k = max(0.0, 1 - abs(i - pos) / 1.5)
                if k:
                    out[i] = add(out[i], scale(cols[b[2] % len(cols)], k))
        return out


class Snake(Effect):
    name = "Yılan"

    def frame(self, t, dt, p):
        n = self.n
        head = int(t * p.speed * n * 0.4) % n
        length = max(2, n // 4)
        out = [BLACK] * n
        for j in range(length):
            cols = palette(p)
            col = pal(cols, j / length * (len(cols) - 1) / len(cols)) if len(cols) > 2 else mix(p.c1, p.c2, j / length)
            out[(head - j) % n] = scale(col, 1 - 0.7 * j / length)
        return out


class Fill(Effect):
    name = "Dolum"

    def frame(self, t, dt, p):
        n = self.n
        ph = (t * p.speed * 0.4) % 2
        level = (ph if ph < 1 else 2 - ph) * n
        return [mix(scale(p.c2, 0.05), p.c1, max(0.0, min(1.0, level - i))) for i in range(n)]


class CenterWave(Effect):
    name = "Merkezden dalga"

    def frame(self, t, dt, p):
        n = self.n
        c = (n - 1) / 2
        out = []
        for i in range(n):
            d = abs(i - c) / max(1.0, n / 2)
            v = (math.sin(2 * math.pi * (d * 2 - t * p.speed * 0.8)) + 1) / 2
            out.append(hsv(t * 0.05 + d * 0.3, 1, 0.08 + 0.92 * v * v))
        return out


class Radar(Effect):
    name = "Radar"

    def frame(self, t, dt, p):
        n = self.n
        pos = (t * p.speed * 0.5 % 1) * n
        return [add(scale(p.c1, math.exp(-((pos - i) % n) / max(1.0, n * 0.15))), scale(p.c1, 0.03)) for i in range(n)]


class PulseTrain(Effect):
    name = "Nabız dalgası"

    def frame(self, t, dt, p):
        n = self.n
        gap = max(2.0, n / 3)
        out = []
        for i in range(n):
            x = ((i - t * p.speed * n * 0.3) / gap) % 1
            k = max(0.0, 1 - abs(x - 0.5) * 4) ** 2
            out.append(mix(scale(p.c2, 0.1), p.c1, k))
        return out


class MatrixRain(Effect):
    name = "Matrix yağmuru"

    def setup(self, n):
        super().setup(n)
        self.b = [0.0] * n
        self.drops = []

    def frame(self, t, dt, p):
        n = self.n
        self.b = [x * (0.5 ** (dt * 4)) for x in self.b]
        if random.random() < 0.08 * p.speed or not self.drops:
            self.drops.append([0.0, random.uniform(0.6, 1.4)])
        alive = []
        for d in self.drops:
            d[0] += dt * p.speed * n * 0.5 * d[1]
            if d[0] < n:
                self.b[int(d[0])] = 1.0
                alive.append(d)
        self.drops = alive[-8:]
        return [scale(mix((0, 255, 60), (210, 255, 210), x ** 6), x) for x in self.b]


class Christmas(Effect):
    name = "Yılbaşı"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n

    def frame(self, t, dt, p):
        step = int(t * p.speed * 2)
        out = []
        for i in range(self.n):
            self.k[i] *= 0.5 ** (dt * 6)
            if random.random() < 0.01 * p.speed:
                self.k[i] = 1.0
            base = (220, 0, 0) if (i + step) % 2 == 0 else (0, 170, 0)
            out.append(mix(base, WHITE, self.k[i]))
        return out


class RedWhite(Effect):
    name = "Kırmızı beyaz dalga"

    def frame(self, t, dt, p):
        n = self.n
        return [mix((230, 0, 0), WHITE, ((math.sin(2 * math.pi * (i / n * 2 - t * 0.5 * p.speed)) + 1) / 2) ** 3)
                for i in range(n)]


class Glitch(Effect):
    name = "Glitch"

    def setup(self, n):
        super().setup(n)
        self.segs = []

    def frame(self, t, dt, p):
        n = self.n
        if random.random() < 0.06 * p.speed:
            a = random.randrange(n)
            self.segs.append((a, min(n, a + random.randint(1, max(1, n // 4))),
                              random.choice((WHITE, hsv(random.random()), p.c2)), t + random.uniform(0.04, 0.2)))
        self.segs = [s for s in self.segs if s[3] > t]
        out = [p.c1] * n
        for a, b, c, _ in self.segs:
            for i in range(a, b):
                out[i] = c
        return out


class RainbowStars(Effect):
    name = "Renkli yıldızlar"

    def setup(self, n):
        super().setup(n)
        self.ph = [random.random() for _ in range(n)]
        self.f = [random.uniform(0.2, 0.6) for _ in range(n)]

    def frame(self, t, dt, p):
        out = []
        for i in range(self.n):
            x = t * p.speed * self.f[i] + self.ph[i]
            k = max(0.0, math.sin(2 * math.pi * x)) ** 4
            out.append(hsv((self.ph[i] + math.floor(x)) * 0.37, 1, k))
        return out


class SineWave(Effect):
    name = "Sinüs dalgası"

    def frame(self, t, dt, p):
        n = self.n
        return [scale(p.c1, 0.05 + 0.95 * ((math.sin(2 * math.pi * (i / n * 2 - t * p.speed * 0.6)) + 1) / 2) ** 2)
                for i in range(n)]


class DualScanner(Effect):
    name = "Çift tarayıcı"

    def frame(self, t, dt, p):
        n = self.n
        x = (t * p.speed * 0.8) % 2
        x = x if x < 1 else 2 - x
        a, b = x * (n - 1), (1 - x) * (n - 1)
        w = max(1.5, n * 0.1)
        return [add(scale(p.c1, max(0.0, 1 - abs(i - a) / w) ** 1.5), scale(p.c2, max(0.0, 1 - abs(i - b) / w) ** 1.5))
                for i in range(n)]


class ColorBlocks(Effect):
    name = "Renk blokları"

    def frame(self, t, dt, p):
        n = self.n
        step = int(t * p.speed * 1.5)
        return [hsv((int(i * 4 / n) / 4) + step * 0.125) for i in range(n)]


class RainbowStrobe(Effect):
    name = "Gökkuşağı flaşı"

    def frame(self, t, dt, p):
        x = t * p.speed * 6
        return [hsv(int(x) * 0.11) if x % 1 < 0.15 else BLACK] * self.n


class Waterfall(Effect):
    name = "Şelale"
    STOPS = [(0, 40, 120), (0, 150, 255), (200, 240, 255), (0, 90, 200)]

    def frame(self, t, dt, p):
        n = self.n
        return [pal(self.STOPS, i / n * 1.5 - t * 0.4 * p.speed) for i in range(n)]


class Pastel(Effect):
    name = "Pastel döngü"

    def frame(self, t, dt, p):
        n = self.n
        return [hsv(t * 0.06 * p.speed + i / n * 0.2, 0.4, 1) for i in range(n)]


class ShootingStar(Effect):
    name = "Kayan yıldız"

    def setup(self, n):
        super().setup(n)
        self.star = None

    def frame(self, t, dt, p):
        n = self.n
        if self.star is None and random.random() < 0.02 * p.speed:
            self.star = [0.0, random.uniform(0.8, 1.6)]
        out = [scale(p.c2, 0.06)] * n
        if self.star is not None:
            self.star[0] += dt * p.speed * n * self.star[1]
            pos = self.star[0]
            tail = max(2.0, n * 0.3)
            out = [add(out[i], scale(mix(WHITE, p.c1, (pos - i) / tail), max(0.0, 1 - (pos - i) / tail) ** 2))
                   if 0 <= pos - i <= tail else out[i] for i in range(n)]
            if pos - tail > n:
                self.star = None
        return out


class PaletteCycle(Effect):
    name = "Palet döngüsü"

    def frame(self, t, dt, p):
        return [pal(palette(p), t * 0.15 * p.speed)] * self.n


class PaletteWave(Effect):
    name = "Palet dalgası"

    def frame(self, t, dt, p):
        n, cols = self.n, palette(p)
        return [pal(cols, i / n - t * 0.2 * p.speed) for i in range(n)]


EFFECTS += [PaletteCycle, PaletteWave,
    Plasma, Disco, Neon, Candle, Sunset, Forest, Cyberpunk, Ice, Galaxy, BlueFire, Bounce, Snake, Fill,
    CenterWave, Radar, PulseTrain, MatrixRain, Christmas, RedWhite, Glitch, RainbowStars, SineWave,
    DualScanner, ColorBlocks, RainbowStrobe, Waterfall, Pastel, ShootingStar,
]



class RainbowComet(Effect):
    name = "Gökkuşağı kuyruklu yıldız"

    def frame(self, t, dt, p):
        n = self.n
        pos = (t * p.speed * 0.6 % 1) * n
        tail = max(2.0, n * 0.5)
        return [hsv(t * 0.1 + ((pos - i) % n) / n * 0.5, 1, max(0.0, 1 - ((pos - i) % n) / tail) ** 1.8)
                for i in range(n)]


class BreathWave(Effect):
    name = "Nefes dalgası"

    def frame(self, t, dt, p):
        n, cols = self.n, palette(p)
        return [scale(pal(cols, i / n * 0.5 + t * 0.05 * p.speed),
                      0.05 + 0.95 * math.sin(math.pi * ((t * p.speed * 0.3 - i / n) % 1)) ** 2) for i in range(n)]


class StarDust(Effect):
    name = "Yıldız tozu"

    def setup(self, n):
        super().setup(n)
        self.k = [0.0] * n
        self.c = [WHITE] * n

    def frame(self, t, dt, p):
        out = []
        for i in range(self.n):
            self.k[i] *= 0.5 ** (dt * 1.5 * p.speed)
            if self.k[i] < 0.1 and random.random() < 0.02 * p.speed:
                self.k[i], self.c[i] = 1.0, random.choice(palette(p))
            out.append(scale(self.c[i], self.k[i] ** 1.5))
        return out


EFFECTS += [RainbowComet, BreathWave, StarDust]


# Modun kaç renk kullandığı (12.10, Modlar listesindeki işaret): 1 / 2 = p.c1 / p.c2, PALET = paletteki bütün
# işaretli renkler. Listede olmayan modlar kendi renklerini kullanır ('Renk değiştir' onları değiştirmez).
PALET = -1
_COLOR_COUNT = {
    1: (Static, Breathing, Comet, Larson, Strobe, Heartbeat, Sparkle, Meteor, CPULoad, Neon, Radar, SineWave),
    2: (DualComet, Lightning, Fill, PulseTrain, Glitch, DualScanner, ShootingStar),
    PALET: (TwoColorBreathing, Gradient, HalfSpin, TheaterChase, ColorWipe, Twinkle, Ripple, Bounce, Snake,
            PaletteCycle, PaletteWave, BreathWave, StarDust),
}
for _n, _classes in _COLOR_COUNT.items():
    for _c in _classes:
        _c.colors = _n


def color_badge(cls):
    """Modlar listesinde adın yanına yazılan renk işareti: '● 1 renk', '●● 2 renk', '●●● palet' ya da ''."""
    n = getattr(cls, "colors", 0)
    if n == 1:
        return "●  1 renk"
    if n == 2:
        return "●●  2 renk"
    if n == PALET:
        return "●●●  palet"
    return ""
