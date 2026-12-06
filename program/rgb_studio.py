"""
RGB Studio - ARGB fanlar için kendi efekt motorumuz
====================================================
Donanımla konuşmayı OpenRGB yapar (SDK sunucusu), efektleri bu program üretir.

Gerekenler:
    pip install openrgb-python psutil soundcard numpy   (soundcard+numpy: şarkı modları için)
    OpenRGB açık olmalı ve SDK Server başlatılmış olmalı (varsayılan port 6742)
    Gigabyte Control Center / RGB Fusion ve SteelSeries GG KAPALI olmalı (çakışır)

Birden fazla cihaz (anakart ARGB + SteelSeries klavye/fare) aynı efekti senkron
oynatır. Klavye gibi matris cihazlarda efekt soldan sağa sütunlara yayılır.

Yeni efekt eklemek: Effect sınıfından türet, `name` ver, `frame()` yaz,
EFFECTS listesine ekle. frame() her karede n adet (r, g, b) döndürür.
"""

import colorsys
import json
import math
import os
import random
import sys
import threading
import time
from types import SimpleNamespace

try:
    import tkinter as tk
    from tkinter import ttk, colorchooser, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

try:
    from openrgb import OpenRGBClient
    from openrgb.utils import RGBColor, ZoneType
except ImportError:
    OpenRGBClient = None
    RGBColor = None
    ZoneType = None

try:
    import psutil
except ImportError:
    psutil = None

FPS = 40
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rgb_studio_ayarlar.json")
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


# ----------------------------------------------------------------------------
# Yardımcılar
# ----------------------------------------------------------------------------
def clamp(x):
    return max(0, min(255, int(x)))


def hsv(h, s=1.0, v=1.0):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (r * 255, g * 255, b * 255)


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


def scale(c, k):
    return tuple(x * k for x in c)


def add(c1, c2):
    return tuple(min(255, a + b) for a, b in zip(c1, c2))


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




# ----------------------------------------------------------------------------
# Şarkı modu: bilgisayarda çalan sesi dinleyip analiz eder
# ----------------------------------------------------------------------------
import queue
import warnings
from collections import deque


def com_init():
    """Windows ses sistemi (COM) bu iş parçacığında başlatılmazsa 0x800401f0 hatası gelir."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.ole32.CoInitializeEx(None, 0)   # COINIT_MULTITHREADED
        except Exception:
            pass


def friendly_audio_error(e):
    msg = str(e)
    if "0x800401f0" in msg.lower() or "800401f0" in msg.lower():
        return "Windows ses sistemi hazır değildi, yeniden deneniyor…"
    if "0x88890004" in msg.lower():
        return "Ses cihazı değişti/çıkarıldı, yeniden bağlanıyor…"
    if "yüklü değil" in msg and "|" in msg:
        return "Şarkı modu için ses kütüphanesi bulunamadı. Sistem > Eksik paketleri kur."
    return f"Ses yakalanamadı ({msg}), yeniden deneniyor…"


BLOCK = 512            # her okumada gelen örnek (48 kHz'de ~11 ms)
WINDOW = 2048          # frekans analizi penceresi (bas için yeterli çözünürlük)
ONSET = 1024           # vuruş tespiti için kısa pencere (~21 ms): bas başlar başlamaz yakalar


def patch_audio_libs():
    """soundcard'ın Windows'taki iki bilinen hatasına yama:
    1) bazı Windows 11 + Python 3.11+ sistemlerde 'ole32' yüklenemiyor -> 'ole32.dll' dene
    2) NumPy 2.x'te numpy.fromstring (binary mod) kaldırıldı -> frombuffer kullan"""
    try:
        import cffi
        if not getattr(cffi.FFI, "_rgb_patched", False):
            orig = cffi.FFI.dlopen

            def dlopen(self, name, *a, **k):
                try:
                    return orig(self, name, *a, **k)
                except OSError:
                    if isinstance(name, str) and not name.lower().endswith(".dll"):
                        return orig(self, name + ".dll", *a, **k)
                    raise

            cffi.FFI.dlopen = dlopen
            cffi.FFI._rgb_patched = True
    except Exception:
        pass
    try:
        import numpy as np
        if not getattr(np, "_rgb_patched", False):
            orig_fs = np.fromstring

            def fromstring(string, dtype=float, count=-1, *, sep="", **kw):
                if sep == "":
                    return np.frombuffer(string, dtype=dtype, count=count).copy()
                return orig_fs(string, dtype=dtype, count=count, sep=sep, **kw)

            np.fromstring = fromstring
            np._rgb_patched = True
    except Exception:
        pass


class SoundcardCapture:
    name = "soundcard"

    def __init__(self):
        patch_audio_libs()
        import soundcard as sc
        warnings.filterwarnings("ignore", category=getattr(sc, "SoundcardRuntimeWarning", RuntimeWarning))
        spk = sc.default_speaker()
        mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
        self.rate = 48000
        self._ctx = mic.recorder(samplerate=self.rate, blocksize=BLOCK)
        self._rec = self._ctx.__enter__()

    def read(self, n):
        return self._rec.record(numframes=n)

    def close(self):
        self._ctx.__exit__(None, None, None)


class PyAudioCapture:
    name = "PyAudioWPatch"

    def __init__(self):
        import numpy as np
        import pyaudiowpatch as pyaudio
        self.np = np
        self.pa = pyaudio.PyAudio()
        try:
            wasapi = self.pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            dev = self.pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            if not dev.get("isLoopbackDevice"):
                for lb in self.pa.get_loopback_device_info_generator():
                    if dev["name"] in lb["name"]:
                        dev = lb
                        break
                else:
                    raise RuntimeError("varsayılan hoparlör için loopback bulunamadı")
            self.ch = max(1, int(dev["maxInputChannels"]))
            self.rate = int(dev["defaultSampleRate"])
            self.stream = self.pa.open(format=pyaudio.paFloat32, channels=self.ch, rate=self.rate, input=True,
                                       input_device_index=dev["index"], frames_per_buffer=BLOCK)
        except Exception:
            self.pa.terminate()
            raise

    def read(self, n):
        raw = self.stream.read(n, exception_on_overflow=False)
        return self.np.frombuffer(raw, dtype=self.np.float32).reshape(-1, self.ch)

    def close(self):
        try:
            self.stream.stop_stream()
            self.stream.close()
        finally:
            self.pa.terminate()


CAPTURE_BACKENDS = [SoundcardCapture, PyAudioCapture]


def open_capture(skip=()):
    """Sırayla ses yakalama yollarını dener. Hepsi başarısızsa hepsinin hatasını birlikte bildirir."""
    errors = []
    for cls in CAPTURE_BACKENDS:
        if cls.name in skip:
            continue
        try:
            return cls()
        except ImportError:
            errors.append(f"{cls.name} yüklü değil")
        except Exception as e:
            errors.append(f"{cls.name}: {e}")
    raise RuntimeError(" | ".join(errors) or "ses yakalama yolu yok")


THR_STEPS = [round(1.2 + 0.1 * i, 1) for i in range(14)]     # vuruş eşikleri 1.2 .. 2.5 (hassasiyet)
FOCUS = ("Tümü", "Bas", "Tiz")


class AudioAnalyzer:
    """Tek ve kalıcı bir iş parçacığında çalışır. Şarkı modu kapalıyken dinlemeyi bırakıp bekler."""
    BANDS = 16

    def __init__(self):
        self.lock = threading.Lock()
        self.active = False
        self.started = False
        self.error = None
        self.state = self._empty()
        self.updated = 0.0
        self.beat_time = -10.0
        self.beats = 0
        self.bad = set()
        self.backend = ""
        self.wake = None          # motorun uyandırma olayı (threading.Event)
        # bas ve tiz vuruşları, her hassasiyet eşiği için ayrı sayılır (modlar kendi eşiğini seçer)
        self.ev = {b: {"count": [0] * len(THR_STEPS), "time": [-10.0] * len(THR_STEPS)} for b in ("bass", "treble")}

    def _empty(self):
        return {"level": 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0, "bands": [0.0] * self.BANDS}

    def start(self):
        self.active = True
        if not self.started:
            self.started = True
            threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.active = False

    def snapshot(self, focus="Tümü", sens=1.0, thr=1.5):
        """focus: Tümü / Bas / Tiz.  sens: duyarlılık (ses değerlerini büyütür).  thr: vuruş eşiği (düşük = daha
        çok vuruş yakalar)."""
        now = time.perf_counter()
        default = focus == "Tümü" and abs(thr - 1.5) < 0.05
        with self.lock:
            s = dict(self.state) if now - self.updated < 0.4 else self._empty()
            if default:
                bt, beats = self.beat_time, self.beats
            else:
                k = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
                band = self.ev["treble" if focus == "Tiz" else "bass"]
                bt, beats = band["time"][k], band["count"][k]
        bands = list(s["bands"])
        if focus == "Bas":
            s["level"] = s["bass"]
            bands = [bands[i // 2] for i in range(self.BANDS)]               # alçak yarı tüm şeride yayılır
        elif focus == "Tiz":
            s["level"] = s["treble"]
            bands = [bands[self.BANDS // 2 + i // 2] for i in range(self.BANDS)]
        if sens != 1.0:
            for key in ("level", "bass", "mid", "treble"):
                s[key] = min(1.0, s[key] * sens)
            bands = [min(1.0, b * sens) for b in bands]
        s["bands"] = bands
        s["beat"] = math.exp(-(now - bt) * 7.0)   # vuruştan sonra sönümlenen 1 -> 0
        s["beats"] = beats
        return s

    def _run(self):
        com_init()
        try:
            import numpy as np
        except Exception as e:
            self.error = f"numpy yüklenemedi: {e}"
            self.started = False
            return
        cache = {}

        def analyser(rate):
            if rate not in cache:
                freqs = np.fft.rfftfreq(WINDOW, 1 / rate)
                edges = np.geomspace(40, 12000, self.BANDS + 1)
                band_idx = []
                for i in range(self.BANDS):
                    a = int(np.searchsorted(freqs, edges[i]))
                    b = max(int(np.searchsorted(freqs, edges[i + 1])), a + 1)
                    band_idx.append((a, b))
                masks = {"bass": (freqs >= 30) & (freqs < 150), "mid": (freqs >= 150) & (freqs < 2000),
                         "treble": (freqs >= 2000) & (freqs < 10000)}
                sf = np.fft.rfftfreq(ONSET, 1 / rate)
                cache[rate] = (band_idx, masks, (sf >= 30) & (sf < 160), (sf >= 3000) & (sf < 12000))
            return cache[rate]

        window = np.hanning(WINDOW).astype(np.float32)
        swin = np.hanning(ONSET).astype(np.float32)
        while True:
            if not self.active:
                time.sleep(0.1)
                continue
            cap = None
            try:
                cap = open_capture(self.bad)
                self.backend = cap.name
                band_idx, masks, smask, tmask = analyser(cap.rate)
                self.error = None
                ring = np.zeros(WINDOW, dtype=np.float32)
                peaks = {"level": 1e-6, "bass": 1e-6, "mid": 1e-6, "treble": 1e-6}
                band_peak = np.full(self.BANDS, 1e-6)
                ehist = deque(maxlen=90)                # ~1 sn bas enerjisi geçmişi
                onset = {b: {"hist": deque(maxlen=90), "prev": 0.0, "last": 0.0} for b in ("bass", "treble")}
                prev_e, last_beat = 0.0, 0.0
                while self.active:
                    data = cap.read(BLOCK)
                    if data.ndim > 1:
                        data = data.mean(axis=1)
                    data = np.asarray(data, dtype=np.float32)[:BLOCK]
                    k = len(data)
                    if k == 0:
                        continue
                    ring = np.roll(ring, -k)
                    ring[-k:] = data
                    spec = np.abs(np.fft.rfft(ring * window))
                    raw = {"level": float(np.sqrt(np.mean(data ** 2)))}
                    for name, m in masks.items():
                        raw[name] = float(spec[m].mean())
                    bands = np.array([spec[a:b].mean() for a, b in band_idx])
                    now = time.perf_counter()
                    if raw["level"] < 1e-4:          # sessizlik
                        out = self._empty()
                    else:
                        out = {}
                        for name, v in raw.items():
                            peaks[name] = max(peaks[name] * 0.997, v, 1e-6)
                            out[name] = min(1.0, (v / peaks[name]) ** 0.8)
                        band_peak = np.maximum(np.maximum(band_peak * 0.997, bands), 1e-6)
                        out["bands"] = [float(x) for x in np.clip(bands / band_peak, 0, 1) ** 0.8]
                    # vuruş: son ~21 ms'deki bas enerjisi, son 1 sn ortalamasının belirgin üstüne ani çıkarsa
                    short = np.abs(np.fft.rfft(ring[-ONSET:] * swin))
                    e = float((short[smask] ** 2).sum())
                    avg = (sum(ehist) / len(ehist)) if ehist else e
                    beat = (len(ehist) > 20 and raw["level"] > 1e-3 and e > 1.5 * avg and e > prev_e * 1.05
                            and now - last_beat > 0.16)
                    ehist.append(e)
                    prev_e = e
                    if beat:
                        last_beat = now
                    # bas ve tiz için ani yükselişin gücü (oran); her eşik kovasına ayrı sayılır
                    events = []
                    for band, en in (("bass", e), ("treble", float((short[tmask] ** 2).sum()))):
                        o = onset[band]
                        av = (sum(o["hist"]) / len(o["hist"])) if o["hist"] else en
                        ratio = en / av if av > 1e-12 else 0.0
                        if (len(o["hist"]) > 20 and raw["level"] > 1e-3 and ratio >= THR_STEPS[0]
                                and en > o["prev"] * 1.05 and now - o["last"] > 0.16):
                            o["last"] = now
                            events.append((band, ratio))
                        o["hist"].append(en)
                        o["prev"] = en
                    with self.lock:
                        self.state, self.updated = out, now
                        if beat:
                            self.beat_time, self.beats = now, self.beats + 1
                        for band, ratio in events:
                            b = self.ev[band]
                            for k, th in enumerate(THR_STEPS):
                                if ratio >= th:
                                    b["count"][k] += 1
                                    b["time"][k] = now
                    if (beat or events) and self.wake is not None:
                        self.wake.set()                # motoru hemen uyandır: ışık vuruşla aynı anda
            except Exception as e:
                if cap is not None:                      # okurken bozulan yolu bir sonraki denemede atla
                    self.bad.add(cap.name)
                    if len(self.bad) >= len(CAPTURE_BACKENDS):
                        self.bad.clear()
                self.error = friendly_audio_error(e)
                com_init()
                time.sleep(1.5)
            finally:
                if cap is not None:
                    try:
                        cap.close()
                    except Exception:
                        pass


AUDIO = AudioAnalyzer()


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
ALL_EFFECTS = EFFECTS + MUSIC_EFFECTS


# ----------------------------------------------------------------------------
# Klavye / fare tepkileri (pip install pynput)
# Basılan tuş sadece o anki ışık efekti için kullanılır, hiçbir yere kaydedilmez.
# ----------------------------------------------------------------------------
from collections import deque

# Klavye ve farede aynı sıra: Kapalı – Mod değiştir – Renk değiştir – Tuş ışığı (2 çeşit)
KB_WAVE, KB_KEY = "Tuş ışığı (dalga)", "Tuş ışığı (sadece tuş)"
MS_ALL, MS_KEY = "Tuş ışığı (tüm fare)", "Tuş ışığı (sadece tuş)"
KB_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", KB_WAVE, KB_KEY)
MOUSE_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", MS_ALL, MS_KEY)
OLD_REACTIONS = {"Tuş ışığı": KB_WAVE, "Flaş": MS_ALL}
SPOT_TIME = 0.6           # sadece tuş / tüm fare ışığının sönme süresi (sn)
MOUSE_BUTTON_LEDS = {     # pynput düğmesi -> OpenRGB LED adında aranacak sözcükler
    "left": ("left button", "left", "button 1"),
    "right": ("right button", "right", "button 2"),
    "middle": ("scroll wheel", "wheel", "scroll", "middle", "button 3"),
    "x1": ("button 4", "side", "back"), "x2": ("button 5", "side", "forward"),
}


def mouse_led_for(keys, button):
    """Tıklanan düğmenin farede hangi LED'e denk geldiğini bulur (bulamazsa None)."""
    for word in MOUSE_BUTTON_LEDS.get(str(button or ""), ()):
        for name, idx in sorted(keys.items()):
            if name == word.strip() or word in name + " ":
                return idx
    return None

SPECIAL_KEYS = {
    "space": ["space"], "enter": ["enter", "return"], "shift": ["left shift"], "shift_l": ["left shift"],
    "shift_r": ["right shift"], "ctrl": ["left control", "left ctrl"], "ctrl_l": ["left control", "left ctrl"],
    "ctrl_r": ["right control", "right ctrl"], "alt": ["left alt"], "alt_l": ["left alt"],
    "alt_r": ["right alt"], "alt_gr": ["right alt"], "cmd": ["left windows", "left win"],
    "cmd_l": ["left windows", "left win"], "cmd_r": ["right windows", "right win"],
    "backspace": ["backspace"], "tab": ["tab"], "caps_lock": ["caps lock"], "esc": ["escape", "esc"],
    "up": ["up arrow", "up"], "down": ["down arrow", "down"], "left": ["left arrow", "left"],
    "right": ["right arrow", "right"], "delete": ["delete"], "insert": ["insert"], "home": ["home"],
    "end": ["end"], "page_up": ["page up"], "page_down": ["page down"], "print_screen": ["print screen"],
    "scroll_lock": ["scroll lock"], "pause": ["pause/break", "pause"], "menu": ["menu"],
    "num_lock": ["num lock"],
}
OEM_KEYS = {0xBA: [";"], 0xBB: ["="], 0xBC: [","], 0xBD: ["-"], 0xBE: ["."], 0xBF: ["/"], 0xC0: ["`"],
            0xDB: ["["], 0xDC: ["\\ (ansi)", "\\"], 0xDD: ["]"], 0xDE: ["'"], 0xE2: ["\\ (iso)", "#"]}


def norm_led_name(name):
    n = str(name or "").strip().lower()
    return n[4:].strip() if n.startswith("key:") else n


def key_candidates(key):
    """pynput tuşunu OpenRGB LED adlarına çevirir (fiziksel konuma göre; Türkçe Q klavyede de çalışır)."""
    name = getattr(key, "name", None)
    vk = getattr(key, "vk", None)
    if vk is None:
        vk = getattr(getattr(key, "value", None), "vk", None)
    if name:
        if name in SPECIAL_KEYS:
            return SPECIAL_KEYS[name]
        if len(name) <= 3 and name.startswith("f") and name[1:].isdigit():
            return [name]
    if vk is not None:
        if 0x41 <= vk <= 0x5A:
            return [chr(vk).lower()]
        if 0x30 <= vk <= 0x39:
            return [chr(vk)]
        if 0x60 <= vk <= 0x69:
            return [f"number pad {vk - 0x60}", f"numpad {vk - 0x60}"]
        if vk in OEM_KEYS:
            return OEM_KEYS[vk]
    ch = getattr(key, "char", None)
    if ch and len(ch) == 1:
        return [ch.lower()]
    return []


class InputHooks:
    def __init__(self):
        self.events = deque(maxlen=128)
        self.started = False
        self.error = None

    def start(self):
        if self.started:
            return
        self.started = True
        try:
            from pynput import keyboard, mouse
        except Exception:
            self.error = "Klavye/fare tepkisi için pynput gerekli. Sistem > Eksik paketleri kur."
            self.started = False
            return
        try:
            self.kl = keyboard.Listener(on_press=lambda k: self.events.append(("key", key_candidates(k))))
            def on_click(x, y, button, pressed):     # None döndürmeli: False dönerse pynput dinlemeyi bırakır
                if pressed:
                    self.events.append(("click", getattr(button, "name", None)))

            self.ml = mouse.Listener(on_click=on_click)
            self.kl.daemon = self.ml.daemon = True
            self.kl.start()
            self.ml.start()
            self.error = None
        except Exception as e:
            self.error = f"Klavye/fare dinlenemedi: {e}"
            self.started = False

    def drain(self):
        out = []
        while self.events:
            out.append(self.events.popleft())
        return out


INPUT = InputHooks()


def read_lock_keys():
    """Caps / Num / Scroll Lock açık mı (Windows)."""
    if sys.platform != "win32":
        return {}
    try:
        import ctypes
        gks = ctypes.windll.user32.GetKeyState
        return {"caps": bool(gks(0x14) & 1), "num": bool(gks(0x90) & 1), "scroll": bool(gks(0x91) & 1)}
    except Exception:
        return {}


def rotate_hue(c, deg):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    r, g, b = colorsys.hsv_to_rgb((h + deg / 360) % 1, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


RIPPLE_SPEED = 900.0     # yerleşim birimi / sn (yerleşim alanı 1000 birim genişliğinde)
RIPPLE_WIDTH = 45.0


def ripple_overlay(cols, positions, fx, now, color):
    """Tuşa basılan / tıklanan noktadan yayılan halka. Konumlar yerleşim alanında olduğu için
    dalga klavyeden kasa fanlarına, fareye, her cihaza gerçek mesafesine göre ulaşır."""
    out = list(cols)
    w2 = 2 * RIPPLE_WIDTH ** 2
    for t0, (ox, oy) in fx:
        age = now - t0
        fade = max(0.0, 1 - age / 1.2)
        if fade <= 0:
            continue
        radius = age * RIPPLE_SPEED
        for i, (px, py) in enumerate(positions):
            d = math.hypot(px - ox, py - oy)
            k = math.exp(-((d - radius) ** 2) / w2) * fade * 0.9
            if k > 0.02:
                out[i] = mix(out[i], color, min(1.0, k))
    return out


# ----------------------------------------------------------------------------
# Ayarlar
# ----------------------------------------------------------------------------
SETTINGS_VERSION = 5
DEFAULTS = {
    "version": SETTINGS_VERSION,
    "host": "127.0.0.1", "port": 6742,
    "c1": [139, 92, 246], "c2": [217, 70, 239],
    "speed": 1.0, "brightness": 100,
    "effect": RainbowWave.name,
    "selected": [],        # aktif bölgeler
    "known": [],           # görülmüş bölgeler; yeni gelen (ör. RAM) otomatik aktif olur
    "fans": [],            # fan bağlı bölgeler
    "color_order": {},     # {bölge: "BGR"} renk kanalı sırası düzeltmesi
    "fan_cfg": {},         # {fan adı: {"mode", "pct", "preset"}}
    "palette": [{"rgb": [139, 92, 246], "on": True}, {"rgb": [217, 70, 239], "on": True},
                {"rgb": [0, 200, 255], "on": False}, {"rgb": [255, 120, 0], "on": False}],
    "flow": "Ayrı ayrı",   # efekt akışı
    "direction": "Soldan sağa",
    "layout": {},          # {bölge: {"x","y","w","h","vertical","rev"}} yerleşim alanında
    "zone_cfg": {},        # {bölge: {"bright": 0-100}}
    "fan_names": {},       # {fan adı: kullanıcının verdiği ad}
    "hide_idle_fans": False,
    "icon": "",            # özel ikon dosyası (boşsa yerleşik ikon)
    "intensity": 100,      # yoğunluk: LED'den LED'e geçişin sertliği (%100 = anında)
    "react_colors": [[255, 0, 0], [255, 140, 0], [255, 230, 0], [0, 220, 0], [0, 200, 255], [139, 92, 246]],
    "lock_keys": {"caps": False, "num": False, "scroll": False},
    "lock_color": [0, 255, 140],
    "mode": "",            # aktif mod anahtarı: "b:<hazır mod adı>" ya da "c:<kendi mod no>"
    "custom_modes": [],    # [{"id", "name", "base", "palette", "speed", "intensity"}]
    "favorites": [],       # mod anahtarları
    "layout_presets": [],  # [{"name", "fav", "layout", "flow", "direction"}]
    "hidden_fans": [],
    "orgb_mode": "Tepside küçültülmüş",
    "orgb_watch": True,
    "priority_mode": True,         # ışıkta öncelik bizde: çakışan program varken renkleri sürekli yeniden yaz
    "auto_close_conflicts": False, # çakışan ışık programlarını otomatik kapat
    "theme": "Mor",            # hazır tema adı ya da kullanıcı teması adı
    "user_themes": [],         # [{"name", "colors": {bg, card, surface, line, accent, text}}]
    "sidebar_collapsed": False,
    "hidden_zones": [],        # Cihazlar sayfasında gizlenen bölgeler
    "layout_center": [500.0, 310.0],
}
PREVIEW_LEDS = 36
AUTO_FAN_LEDS = 60          # LED sayısı girilmemiş ARGB girişine otomatik verilen değer
TEST_LEDS = 120             # LED sayısı bulma testinde açılan kapasite
RESCAN_EVERY = 10.0         # saniye; OpenRGB'de yeni bulunan cihazları yakalamak için
ORDERS = tuple(sorted(("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")))
PERIPHERALS = {"KEYBOARD", "MOUSE", "MOUSEMAT", "HEADSET", "HEADSET_STAND", "GAMEPAD", "KEYPAD", "SPEAKER",
               "MICROPHONE", "ACCESSORY"}
FAN_DEVICE_TYPES = {"MOTHERBOARD", "LEDSTRIP", "COOLER", "CASE", "UNKNOWN"}
FAN_HINTS = ("D_LED", "D LED", "DLED", "ARGB", "ADDRESSABLE", "LED_C", "LED C", "FAN")
DEVICE_TR = {"MOTHERBOARD": "Anakart", "DRAM": "RAM", "GPU": "Ekran kartı", "COOLER": "Soğutucu",
             "LEDSTRIP": "LED şerit", "KEYBOARD": "Klavye", "MOUSE": "Fare", "MOUSEMAT": "Mousepad",
             "HEADSET": "Kulaklık", "HEADSET_STAND": "Kulaklık standı", "GAMEPAD": "Oyun kolu",
             "LIGHT": "Lamba", "SPEAKER": "Hoparlör", "STORAGE": "Disk", "CASE": "Kasa",
             "MICROPHONE": "Mikrofon", "ACCESSORY": "Aksesuar", "KEYPAD": "Tuş takımı"}


def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            old = json.load(f)
        if old.get("version") == SETTINGS_VERSION:
            s.update(old)
        else:   # eski sürüm: renk/hız/parlaklık/efekt taşınır, cihaz seçimleri sıfırlanır
            for k in ("c1", "c2", "speed", "brightness", "effect", "host", "port"):
                if k in old:
                    s[k] = old[k]
    except (OSError, ValueError):
        pass
    return s


def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


TR_ALPHA = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_key(text):
    """Türkçe alfabeye göre sıralama anahtarı (ç, ğ, ı, ö, ş, ü doğru yerde)."""
    t = str(text).replace("I", "ı").replace("İ", "i").lower()
    key = []
    for ch in t:
        if ch in TR_ALPHA:
            key.append(20 + TR_ALPHA.index(ch))
        elif ch.isdigit():
            key.append(5 + int(ch) if ch in "0123456789" else 15)
        elif ch.isspace():
            key.append(0)
        else:
            key.append(100 + ord(ch))
    return key


def to_hex(c):
    return "#%02x%02x%02x" % tuple(clamp(x) for x in c)


def type_name(obj):
    t = getattr(obj, "type", None)
    return str(getattr(t, "name", t)).upper()


def reorder(c, order):
    if order == "RGB":
        return c
    return tuple(c["RGB".index(ch)] for ch in order)


def matrix_columns(zone):
    """Matris bölge (klavye) ise: (genişlik, yükseklik, led->sütun, led->satır). Değilse None."""
    mm = getattr(zone, "matrix_map", None)
    if type_name(zone) != "MATRIX" or not mm or not mm[0]:
        return None
    n = len(zone.leds)
    h, w = len(mm), len(mm[0])
    col, row = [0] * n, [0] * n
    seen = False
    for r, line in enumerate(mm):
        for c, v in enumerate(line):
            if v is not None and 0 <= v < n:
                col[v], row[v], seen = c, r, True
    return (w, h, col, row) if seen else None


def scan_devices(client):
    """OpenRGB cihazlarını tarar. Dönüş: (id -> (cihaz, bölge), arayüz bilgi listesi).
    Aynı isimli cihazlar (ör. 2 RAM) konumlarından ayırt edilir, biri diğerini ezmez."""
    zones, info = {}, []
    used, kind_count = {}, {}
    for di, d in enumerate(client.devices):
        dtype = type_name(d)
        modes = [str(getattr(m, "name", "")).lower() for m in (getattr(d, "modes", None) or [])]
        no_direct = bool(modes) and not any(m in ("direct", "custom") for m in modes)
        dev_index = getattr(d, "id", di)
        offset = 0
        loc = str(getattr(getattr(d, "metadata", None), "location", "") or "")
        base = f"{d.name} @{loc}" if loc else d.name
        used[base] = used.get(base, 0) + 1
        dev_key = base if used[base] == 1 else f"{base} #{used[base]}"
        kind_tr = DEVICE_TR.get(dtype, "Cihaz")
        kind_count[kind_tr] = kind_count.get(kind_tr, 0) + 1
        for z in d.zones:
            n = len(z.leds)
            z_start, offset = offset, offset + n
            ztype = type_name(z)
            if hasattr(z, "leds_max"):
                lo, hi = z.leds_min, z.leds_max
            elif ztype not in ("SINGLE", "MATRIX") and dtype in FAN_DEVICE_TYPES:
                lo, hi = 0, 1024          # anakart ARGB (Digital LED) girişleri boyutlandırılabilir
            else:
                lo = hi = n
            if n == 0 and not hi:
                continue
            zid = f"{dev_key}|{z.name}"
            mat = matrix_columns(z)
            zones[zid] = (d, z)
            info.append({
                "zid": zid, "dev": d.name, "zone": z.name, "n": n, "lo": lo or 0, "hi": hi or 0,
                "kind_tr": kind_tr, "kind_no": kind_count[kind_tr], "mat": mat,
                "fan_ok": mat is None and dtype in FAN_DEVICE_TYPES,
                "fan_hint": any(k in z.name.upper() for k in FAN_HINTS),
                "slow": dtype == "DRAM" or no_direct, "dtype": dtype,
                "dev_index": dev_index, "z_start": z_start,
                "group": "Çevre birimleri" if dtype in PERIPHERALS else "Kasa içi",
                "keys": {norm_led_name(getattr(l, "name", "")): k for k, l in enumerate(z.leds)}
                if dtype in ("KEYBOARD", "KEYPAD", "MOUSE") else {},
            })
    # aynı türden birden fazla cihaz varsa numarala (RAM 1, RAM 2)
    totals = {}
    for z in info:
        totals[z["kind_tr"]] = max(totals.get(z["kind_tr"], 0), z["kind_no"])
    for z in info:
        z["title"] = f"{z['kind_tr']} {z['kind_no']}" if totals[z["kind_tr"]] > 1 else z["kind_tr"]
    return zones, info


def signature(info):
    return tuple((z["zid"], z["n"]) for z in info)


# ----------------------------------------------------------------------------
# Temalar: 6 temel renkten bütün arayüz renkleri türetilir
# ----------------------------------------------------------------------------
THEME_KEYS = (("bg", "Arka plan"), ("card", "Kart"), ("surface", "Yüzey"), ("line", "Çizgi"),
              ("accent", "Vurgu"), ("text", "Yazı"))
BUILTIN_THEMES = {   # alfabetik
    "Aydınlık": {"bg": "#eceef4", "card": "#ffffff", "surface": "#e4e7ef", "line": "#c9cfdc",
                 "accent": "#6d4aff", "text": "#1b1f2e"},
    "Karanlık": {"bg": "#0e1014", "card": "#16191f", "surface": "#1f232b", "line": "#2d333d",
                 "accent": "#3b82f6", "text": "#e6e9ef"},
    "Mor": {"bg": "#0d0817", "card": "#170f26", "surface": "#21163a", "line": "#33245a",
            "accent": "#8b5cf6", "text": "#f1ebff"},
}
BG = CARD = CARD2 = LINE = ACC = ACC_H = PINK = GREEN = TXT = MUTED = CANVAS_BG = GRID1 = GRID2 = GRID3 = ""
IS_LIGHT = False


def _hx(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(x)))) for x in c)


def _mixhex(a, b, t):
    a, b = hex_to_rgb(a), hex_to_rgb(b)
    return _hx([x + (y - x) * t for x, y in zip(a, b)])


def luminance(h):
    r, g, b = hex_to_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def apply_theme(colors):
    """Temanın 6 rengini bütün arayüz renklerine çevirir (çağrıldıktan sonra arayüz yeniden kurulur)."""
    global BG, CARD, CARD2, LINE, ACC, ACC_H, PINK, GREEN, TXT, MUTED, CANVAS_BG, BG_RGB, IS_LIGHT, GRID1, GRID2, GRID3
    c = {k: colors.get(k) or BUILTIN_THEMES["Mor"][k] for k, _ in THEME_KEYS}
    IS_LIGHT = luminance(c["bg"]) > 0.55
    BG, CARD, CARD2, LINE, ACC, TXT = c["bg"], c["card"], c["surface"], c["line"], c["accent"], c["text"]
    ACC_H = _mixhex(ACC, "#000000" if IS_LIGHT else "#ffffff", 0.25)
    MUTED = _mixhex(TXT, CARD, 0.42)
    PINK = "#b4239f" if IS_LIGHT else "#e879f9"
    GREEN = "#15803d" if IS_LIGHT else "#86efac"
    # LED önizlemesi her temada koyu zeminde: ışıklar ancak öyle doğru görünür
    CANVAS_BG = "#15161c" if IS_LIGHT else _mixhex(BG, "#000000", 0.45)
    GRID1 = _mixhex(CANVAS_BG, ACC, 0.10)
    GRID2 = _mixhex(CANVAS_BG, ACC, 0.22)
    GRID3 = _mixhex(CANVAS_BG, ACC, 0.45)
    BG_RGB = hex_to_rgb(CANVAS_BG)


FONT = ("Segoe UI", 11)
FONT_B = ("Segoe UI Semibold", 11)
FONT_S = ("Segoe UI Semibold", 9)
FONT_T = ("Segoe UI Semibold", 22)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BG_RGB = (0, 0, 0)
apply_theme(BUILTIN_THEMES["Mor"])


def flat_button(parent, text, cmd, bg=None, hover=None, fg="#ffffff", padx=16, pady=8, **kw):
    bg = bg or ACC
    hover = hover or ACC_H
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                  relief="flat", bd=0, padx=padx, pady=pady, font=FONT_B, cursor="hand2",
                  **{"highlightthickness": 0, **kw})
    b.base_bg, b.hover_bg = bg, hover
    b.bind("<Enter>", lambda e: b.configure(bg=b.hover_bg))
    b.bind("<Leave>", lambda e: b.configure(bg=b.base_bg))
    return b


def card(parent, title):
    outer = tk.Frame(parent, bg=CARD, padx=22, pady=16, highlightthickness=1, highlightbackground=LINE)
    tk.Label(outer, text=title.upper(), bg=CARD, fg=MUTED, font=FONT_S).pack(anchor="w", pady=(0, 12))
    inner = tk.Frame(outer, bg=CARD)
    inner.pack(fill="both", expand=True)
    return outer, inner


class ModernScale(tk.Canvas if tk else object):
    """Tuval tabanlı kaydırıcı: tema renginde ray, vurgu renginde dolu kısım, her temada görünen BEYAZ tutamak."""
    PAD, H = 11, 26

    def __init__(self, parent, var, frm, to, cmd=None, length=240, bg=None, res=1):
        bg = bg or CARD
        super().__init__(parent, width=length, height=self.H, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.var, self.lo, self.hi, self.cmd, self.res = var, frm, to, cmd, res
        self.enabled = True
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        try:
            var.trace_add("write", lambda *a: self.redraw())
        except Exception:
            pass
        self.redraw()

    def set_range(self, frm, to):
        self.lo, self.hi = frm, max(frm, to)
        v = max(self.lo, min(self.hi, self.var.get()))
        if v != self.var.get():
            self.var.set(v)
        self.redraw()

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.configure(cursor="hand2" if on else "arrow")
        self.redraw()

    def _frac(self):
        span = (self.hi - self.lo) or 1
        try:
            return max(0.0, min(1.0, (float(self.var.get()) - self.lo) / span))
        except (TypeError, ValueError):
            return 0.0

    def redraw(self):
        try:
            w = max(int(self.winfo_width()), 60)
        except Exception:
            w = 240
        self.delete("all")
        y, p = self.H / 2, self.PAD
        x = p + (w - 2 * p) * self._frac()
        on_col = ACC if self.enabled else LINE
        self.create_line(p, y, w - p, y, fill=LINE, width=6, capstyle="round")
        self.create_line(p, y, x, y, fill=on_col, width=6, capstyle="round")
        self.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#ffffff" if self.enabled else MUTED,
                         outline=on_col, width=2)

    def _drag(self, e):
        if not self.enabled:
            return
        w = max(int(self.winfo_width()), 60)
        frac = max(0.0, min(1.0, (e.x - self.PAD) / max(1, w - 2 * self.PAD)))
        v = self.lo + frac * (self.hi - self.lo)
        v = round(v / self.res) * self.res
        v = int(v) if float(self.res).is_integer() else round(v, 4)
        if v != self.var.get():
            self.var.set(v)
            self.redraw()
            if self.cmd:
                self.cmd()


def purple_scale(parent, var, frm, to, res, cmd, length=240, bg=None):
    return ModernScale(parent, var, frm, to, cmd, length, bg, res)


class TickCheck(tk.Frame if tk else object):
    """Koyu temada net görünen onay kutusu: işaretliyken mor kutu içinde beyaz ✓."""

    def __init__(self, parent, var, cmd, text="", bg=None):
        bg = bg or CARD
        super().__init__(parent, bg=bg, cursor="hand2")
        self.var, self.cmd = var, cmd
        self.box = tk.Label(self, text="", width=2, font=("Segoe UI Semibold", 10), bd=0, cursor="hand2")
        self.box.pack(side="left", ipady=1)
        widgets = [self, self.box]
        if text:
            lbl = tk.Label(self, text=text, bg=bg, fg=TXT, font=FONT, cursor="hand2", anchor="w", justify="left")
            lbl.pack(side="left", padx=(8, 0))
            widgets.append(lbl)
        for w in widgets:
            w.bind("<Button-1>", self._click)
        self.paint()

    def paint(self):
        on = bool(self.var.get())
        self.box.configure(text="✓" if on else "", bg=ACC if on else LINE, fg="#ffffff")

    def _click(self, e=None):
        self.var.set(not bool(self.var.get()))
        self.paint()
        if self.cmd:
            self.cmd()


def purple_check(parent, var, cmd, text="", bg=None):
    return TickCheck(parent, var, cmd, text, bg)


class ScrollFrame(tk.Frame if tk else object):
    """İçeriği taşarsa kaydırılabilen alan (fare tekerleği ile)."""

    def __init__(self, parent, bg=None):
        bg = bg or BG
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.sb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.sb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.inner.bind("<Configure>", lambda e: self._fit())
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfigure(self._win, width=e.width), self._fit()))
        self.canvas.scroll_owner = self

    def _fit(self):
        """Kaydırma alanı en az görünür alan kadar: içerik kısaysa yukarı/aşağı kaymaz, üstte boşluk kalmaz."""
        try:
            ch = self.canvas.winfo_height()
            ih = self.inner.winfo_reqheight()
            cw = self.canvas.winfo_width()
            self.canvas.configure(scrollregion=(0, 0, cw, max(ih, ch)))
            if ih <= ch:
                self.canvas.yview_moveto(0)
        except Exception:
            pass

    def can_scroll(self):
        try:
            return self.inner.winfo_reqheight() > self.canvas.winfo_height()
        except Exception:
            return True


class FlowFrame(tk.Frame if tk else object):
    """Düğmeleri yan yana dizer; sığmayanlar alt satıra geçer (pencere daralınca üst üste binmez)."""

    def __init__(self, parent, bg=None, gap=8, equal_height=True):
        bg = bg or CARD
        super().__init__(parent, bg=bg, height=1)
        self.gap = gap
        self.equal_height = equal_height      # True: aynı satırdaki öğeler aynı yükseklikte
        self.flow_width = 0          # DİKKAT: tkinter '_w' adını kendisi kullanır, ona dokunma
        self.bind("<Configure>", self._on_conf)

    _busy = False          # bütün FlowFrame'ler için: yerleşim sırasında iç içe yerleşim başlatılmaz

    def _on_conf(self, e):
        if e.width != self.flow_width:
            self.flow_width = e.width
            self.schedule()          # hemen değil, Tk boşta kalınca (iç içe çağrı / sonsuz döngü olmasın)

    def schedule(self):
        """Yeni eklenen öğelerin boyutu Tk boşta kalınca hesaplanır: yerleşimi o ana ertele."""
        if not getattr(self, "_pending", False):
            self._pending = True
            self.after_idle(self._run_pending)

    def _run_pending(self):
        self._pending = False
        self.relayout()

    def _run_retry(self):
        self._retry = False
        self.relayout()

    def relayout(self):
        if FlowFrame._busy:
            # başka bir yerleşim sürüyor (onun update_idletasks'ı içindeyiz). after_idle KULLANMA: Tk onu aynı
            # update_idletasks içinde hemen tekrar çalıştırır ve arayüz sonsuz döngüde donar. Zamanlayıcı kullan.
            if not getattr(self, "_retry", False):
                self._retry = True
                self.after(15, self._run_retry)
            return
        try:
            if not self.winfo_exists():      # tema değişince eski arayüz silinmiş olabilir
                return
        except Exception:
            return
        FlowFrame._busy = True
        try:
            self._relayout()
        finally:
            FlowFrame._busy = False

    def _relayout(self):
        try:
            self.update_idletasks()          # çocukların gerçek boyutu hesaplansın (yoksa genişlik 1 gelir)
        except Exception:
            pass
        width = self.flow_width or self.winfo_width()
        if width <= 1:                       # henüz ekrana yerleşmedi: kısa aralıkla birkaç kez dene
            self._tries = getattr(self, "_tries", 0) + 1
            if self._tries < 20:
                self.after(50, self.relayout)
            return
        self._tries = 0
        rows, cur, x = [], [], 0
        for w in self.winfo_children():
            ww, hh = w.winfo_reqwidth(), w.winfo_reqheight()
            if x > 0 and x + ww > width:
                rows.append(cur)
                cur, x = [], 0
            cur.append((w, x, ww, hh))
            x += ww + self.gap
        if cur:
            rows.append(cur)
        y = 0
        for row in rows:
            rowh = max(hh for _, _, _, hh in row)
            for w, x, ww, hh in row:
                if self.equal_height:
                    w.place(x=x, y=y, height=rowh)
                else:
                    w.place(x=x, y=y)
            y += rowh + self.gap
        new_h = max(1, y - self.gap if rows else 1)
        if new_h != getattr(self, "_last_h", None):      # aynı yükseklik: tekrar ayarlama (titreme döngüsü olmasın)
            self._last_h = new_h
            self.configure(height=new_h)


def auto_wrap(label, container, margin=20):
    """Etiketin satır genişliğini kapsayıcısına göre ayarlar (taşan yazı alta kayar).
    Kapsayıcı başına TEK bağlantı kurulur; silinmiş etiketler listeden kendiliğinden çıkar. (Eskiden her yeniden
    çizimde yeni bağlantı ekleniyor, silinmiş etiketlere ulaşmaya çalışıp binlerce hata yazıyordu.)"""
    targets = getattr(container, "_wrap_targets", None)
    if targets is None:
        targets = container._wrap_targets = []

        def on_conf(e, c=container):
            alive = []
            for lbl, m in c._wrap_targets:
                try:
                    if lbl.winfo_exists():
                        lbl.configure(wraplength=max(120, e.width - m))
                        alive.append((lbl, m))
                except Exception:
                    pass
            c._wrap_targets[:] = alive

        container.bind("<Configure>", on_conf, add="+")
    targets[:] = [(lbl, m) for lbl, m in targets if lbl is not label]
    targets.append((label, margin))
    try:
        w = container.winfo_width()
        if w > 1:
            label.configure(wraplength=max(120, w - margin))
    except Exception:
        pass


def make_card(parent, title, bg=None):
    bg = bg or CARD
    outer = tk.Frame(parent, bg=bg, padx=20, pady=16, highlightthickness=1, highlightbackground=LINE)
    tk.Label(outer, text=title.upper(), bg=bg, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(0, 10))
    inner = tk.Frame(outer, bg=bg)
    inner.pack(fill="both", expand=True)
    return outer, inner


PRESET_COLORS = ["#ff0000", "#ff4d00", "#ff9900", "#ffd000", "#ffff00", "#aaff00", "#00ff00", "#00ff88",
                 "#00ffd5", "#00ccff", "#0077ff", "#0000ff", "#5500ff", "#8b5cf6", "#aa00ff", "#d946ef",
                 "#ff00cc", "#ff0077", "#ffffff", "#ffd8a8", "#a8d8ff", "#7a7a7a", "#3a2a5a", "#000000"]


def hex_to_tuple(h):
    h = str(h).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class ColorPicker:
    """Koyu temalı renk seçici: doygunluk/parlaklık karesi, ton çubuğu, hazır renkler, HEX ve RGB."""
    SV = 180

    def __init__(self, root, initial=(139, 92, 246), title="Renk seç"):
        self.result = None
        r, g, b = [x / 255 for x in initial]
        self.h, self.s, self.v = colorsys.rgb_to_hsv(r, g, b)
        self.SV = ColorPicker.SV
        self.win = win = tk.Toplevel(root, bg=CARD, padx=22, pady=18)
        win.title(title)
        win.transient(root)
        win.resizable(True, True)
        tk.Label(win, text=title, bg=CARD, fg=TXT, font=("Segoe UI Semibold", 14), anchor="w").pack(fill="x", pady=(0, 12))
        top = tk.Frame(win, bg=CARD)
        top.pack()
        S = self.SV
        self.sv = tk.Canvas(top, width=S, height=S, highlightthickness=0, bg=CARD, cursor="crosshair")
        self.sv.grid(row=0, column=0)
        self.hue = tk.Canvas(top, width=22, height=S, highlightthickness=0, bg=CARD, cursor="hand2")
        self.hue.grid(row=0, column=1, padx=(12, 0))
        right = tk.Frame(top, bg=CARD, width=150, height=S)      # sabit alan: HEX/RGB yazısı boyutu değiştirmez
        right.grid(row=0, column=2, sticky="n", padx=(18, 0))
        right.pack_propagate(False)
        self.right = right
        self.swatch = tk.Label(right, text="", bg="#000000", width=12, height=3, bd=0)
        self.swatch.pack(fill="x")
        tk.Label(right, text="HEX", bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(12, 2))
        self.hexvar = tk.StringVar(value="")
        ent = tk.Entry(right, textvariable=self.hexvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat",
                       font=FONT_B, width=10, justify="center")
        ent.pack(fill="x", ipady=4)
        ent.bind("<Return>", lambda e: self._from_hex())
        ent.bind("<FocusOut>", lambda e: self._from_hex())
        self.rgb_lbl = tk.Label(right, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", width=16)
        self.rgb_lbl.pack(fill="x", pady=(8, 0))
        tk.Label(win, text="HAZIR RENKLER", bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(14, 6))
        grid = tk.Frame(win, bg=CARD)
        grid.pack(anchor="w")
        for i, hx in enumerate(PRESET_COLORS):
            tk.Button(grid, text="", bg=hx, activebackground=hx, width=3, relief="flat", bd=0, cursor="hand2",
                      command=lambda hx=hx: self._set_rgb(hex_to_tuple(hx))).grid(row=i // 12, column=i % 12, padx=2, pady=2, ipady=4)
        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(16, 0))
        flat_button(btns, "Tamam", self._ok).pack(side="right")
        flat_button(btns, "Vazgeç", win.destroy, bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        self._make_images()
        for ev in ("<Button-1>", "<B1-Motion>"):
            self.sv.bind(ev, self._on_sv)
            self.hue.bind(ev, self._on_hue)
        self._refresh()
        self._base = None
        self._resize_job = None
        win.bind("<Configure>", self._on_win_configure)
        win.grab_set()

    def _make_images(self):
        S = self.SV
        self.sv.delete("all")
        self.hue.delete("all")
        self._hue_img = tk.PhotoImage(width=22, height=S)
        rows = []
        for y in range(S):
            rr, gg, bb = colorsys.hsv_to_rgb(y / (S - 1), 1, 1)
            hx = "#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255))
            rows.append("{" + " ".join([hx] * 22) + "}")
        self._hue_img.put(" ".join(rows))
        self.hue.create_image(0, 0, image=self._hue_img, anchor="nw")
        self._sv_img = tk.PhotoImage(width=S, height=S)
        self.sv.create_image(0, 0, image=self._sv_img, anchor="nw")
        self._sv_mark = self.sv.create_oval(0, 0, 0, 0, outline="#ffffff", width=2)
        self._hue_mark = self.hue.create_rectangle(0, 0, 22, 0, outline="#ffffff", width=2)
        self._drawn_h = None

    def _on_win_configure(self, e):
        if e.widget is not self.win:
            return
        if self._base is None:                     # ilk açılış boyutu = %100
            self._base = (max(1, e.width), max(1, e.height))
            return
        if self._resize_job is not None:
            try:
                self.win.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.win.after(120, lambda: self.resize_to(e.width, e.height))

    def resize_to(self, w, h):
        """Pencere boyutu değişince renk alanı oranlı büyür / küçülür; HEX alanı sabit kalır."""
        self._resize_job = None
        try:
            if not self.win.winfo_exists():        # pencere bu arada kapandıysa
                return
        except Exception:
            return
        bw, bh = self._base or (w, h)
        k = min(w / bw, h / bh)
        S = int(max(120, min(520, ColorPicker.SV * k)))
        if S == self.SV:
            return
        self.SV = S
        self.sv.configure(width=S, height=S)
        self.hue.configure(height=S)
        self.right.configure(height=S)
        self._make_images()
        self._refresh()

    def _render_sv(self):
        S = self.SV
        rows = []
        for y in range(S):
            v = 1 - y / (S - 1)
            row = []
            for x in range(0, S, 2):
                rr, gg, bb = colorsys.hsv_to_rgb(self.h, x / (S - 1), v)
                hx = "#%02x%02x%02x" % (int(rr * 255), int(gg * 255), int(bb * 255))
                row.append(hx)
                row.append(hx)
            rows.append("{" + " ".join(row[:S]) + "}")
        self._sv_img.put(" ".join(rows))
        self._drawn_h = self.h

    def _refresh(self):
        S = self.SV
        if self._drawn_h != self.h:
            self._render_sv()
        x, y = self.s * (S - 1), (1 - self.v) * (S - 1)
        self.sv.coords(self._sv_mark, x - 6, y - 6, x + 6, y + 6)
        hy = self.h * (S - 1)
        self.hue.coords(self._hue_mark, 1, hy - 2, 21, hy + 2)
        rgb = self.rgb()
        self.swatch.configure(bg=to_hex(rgb))
        self.hexvar.set(to_hex(rgb).upper())
        self.rgb_lbl.configure(text=f"R {rgb[0]}   G {rgb[1]}   B {rgb[2]}")

    def rgb(self):
        rr, gg, bb = colorsys.hsv_to_rgb(self.h, self.s, self.v)
        return (int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255)))

    def _set_rgb(self, rgb):
        self.h, self.s, self.v = colorsys.rgb_to_hsv(*[c / 255 for c in rgb])
        self._refresh()

    def _on_sv(self, e):
        S = self.SV
        self.s = max(0.0, min(1.0, e.x / (S - 1)))
        self.v = max(0.0, min(1.0, 1 - e.y / (S - 1)))
        self._refresh()

    def _on_hue(self, e):
        self.h = max(0.0, min(0.999, e.y / (self.SV - 1)))
        self._refresh()

    def _from_hex(self):
        try:
            self._set_rgb(hex_to_tuple(self.hexvar.get()))
        except ValueError:
            self._refresh()

    def _ok(self):
        self._from_hex()
        self.result = self.rgb()
        self.win.destroy()


def pick_color(root, initial=(139, 92, 246), title="Renk seç"):
    """Koyu renk seçiciyi açar, seçilen (r, g, b) ya da vazgeçilirse None döner."""
    p = ColorPicker(root, initial, title)
    root.wait_window(p.win)
    return p.result


def ask_text(root, title, prompt, initial=""):
    """Koyu temalı tek satırlık metin sorusu. Vazgeçilirse None."""
    res = {"v": None}
    win = tk.Toplevel(root, bg=CARD, padx=24, pady=20)
    win.title(title)
    win.transient(root)
    win.resizable(False, False)
    tk.Label(win, text=prompt, bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left").pack(fill="x")
    var = tk.StringVar(value=initial)
    ent = tk.Entry(win, textvariable=var, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT, width=36)
    ent.pack(fill="x", pady=10, ipady=6)
    ent.focus_set()

    def ok(e=None):
        res["v"] = str(var.get() or "").strip() or None
        win.destroy()

    ent.bind("<Return>", ok)
    btns = tk.Frame(win, bg=CARD)
    btns.pack(fill="x")
    flat_button(btns, "Kaydet", ok).pack(side="right")
    flat_button(btns, "Vazgeç", win.destroy, bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
    win.grab_set()
    root.wait_window(win)
    return res["v"]


class PaletteEditor(tk.Frame if tk else object):
    """Renk paleti düzenleyici: tikle seç, renge tıkla değiştir, ✕ sil, ＋ ekle, ⠿ tutamağından
    sürükleyerek sırayı değiştir. items = [{"rgb": (r,g,b), "on": bool}] listesi yerinde değiştirilir."""

    def __init__(self, parent, root, items, on_change=None, bg=None, max_items=16, tick=True,
                 add_text="＋  Renk ekle", title="Rengi değiştir"):
        bg = bg or CARD
        super().__init__(parent, bg=bg)
        self.root_win, self.items, self.on_change, self.max_items = root, items, on_change, max_items
        self.tick, self.add_text, self.title = tick, add_text, title
        self.flow = FlowFrame(self, bg=bg, equal_height=True)
        self.flow.pack(fill="x")
        self.tiles = []
        self._drag_from = None
        self.render()

    def set_items(self, items):
        self.items = items
        self.render()

    def _changed(self, rerender=True):
        if not any(p["on"] for p in self.items) and self.items:
            self.items[0]["on"] = True
            rerender = True
        if self.on_change:
            self.on_change()
        if rerender:
            self.render()

    def render(self):
        for w in self.flow.winfo_children():
            w.destroy()
        self.tiles = []
        for i, p in enumerate(self.items):
            tile = tk.Frame(self.flow, bg=CARD2, padx=6, pady=6, highlightthickness=2, highlightbackground=CARD2)
            handle = tk.Label(tile, text="⠿", bg=CARD2, fg=MUTED, font=("Segoe UI Semibold", 12), cursor="fleur")
            handle.pack(side="left", padx=(0, 4))
            handle.bind("<Button-1>", lambda e, i=i: self._drag_start(i))
            handle.bind("<B1-Motion>", self._drag_move)
            handle.bind("<ButtonRelease-1>", self._drag_end)
            if self.tick:
                var = tk.BooleanVar(value=p["on"])
                TickCheck(tile, var, lambda i=i, v=var: self._toggle(i, v.get()), bg=CARD2).pack(side="left")
            hx = to_hex(p["rgb"])
            tk.Button(tile, text="", bg=hx, activebackground=hx, width=4, relief="flat", bd=0, cursor="hand2",
                      command=lambda i=i: self._pick(i)).pack(side="left", padx=6, ipady=6)
            if len(self.items) > 1:
                tk.Button(tile, text="✕", bg=CARD2, fg=MUTED, activebackground=CARD2, activeforeground=PINK,
                          relief="flat", bd=0, cursor="hand2", font=FONT_S,
                          command=lambda i=i: self.remove(i)).pack(side="left", padx=(2, 0))
            self.tiles.append(tile)
        if len(self.items) < self.max_items:
            flat_button(self.flow, self.add_text, self._add, bg=CARD2, hover=LINE, fg=TXT, padx=14, pady=6,
                        highlightthickness=2, highlightbackground=CARD2)
        self.flow.schedule()

    # --- düzenleme ---
    def _toggle(self, i, on):
        if i < len(self.items):
            self.items[i]["on"] = bool(on)
            self._changed(rerender=False)

    def _pick(self, i):
        res = pick_color(self.root_win, self.items[i]["rgb"], self.title)
        if res:
            self.items[i]["rgb"] = tuple(res)
            self._changed()

    def _add(self):
        res = pick_color(self.root_win, (139, 92, 246), "Yeni renk")
        if res:
            self.items.append({"rgb": tuple(res), "on": True})
            self._changed()

    def remove(self, i):
        if len(self.items) > 1 and i < len(self.items):
            del self.items[i]
            self._changed()

    def move(self, src, dst):
        """src sıradaki rengi dst sırasına taşır."""
        n = len(self.items)
        if not (0 <= src < n) or src == dst:
            return
        dst = max(0, min(n - 1, dst))
        item = self.items.pop(src)
        self.items.insert(dst, item)
        self._changed()

    # --- sürükle bırak ---
    def _tile_at(self, x_root, y_root):
        try:
            w = self.winfo_containing(x_root, y_root)
        except Exception:
            w = None
        while w is not None:
            if w in self.tiles:
                return self.tiles.index(w)
            w = getattr(w, "master", None)
        return None

    def _drag_start(self, i):
        self._drag_from = i
        self._mark(None)

    def _mark(self, idx):
        for k, t in enumerate(self.tiles):
            col = ACC if k == idx else (ACC_H if k == self._drag_from else CARD2)
            try:
                t.configure(highlightbackground=col)
            except Exception:
                pass

    def _drag_move(self, e):
        if self._drag_from is not None:
            self._mark(self._tile_at(e.x_root, e.y_root))

    def _drag_end(self, e):
        src, self._drag_from = self._drag_from, None
        dst = self._tile_at(e.x_root, e.y_root)
        self._mark(None)
        if src is not None and dst is not None and dst != src:
            self.move(src, dst)


# ----------------------------------------------------------------------------
# Fan hızı: LibreHardwareMonitor (pip install HardwareMonitor) üzerinden
# Yönetici yetkisi ve PawnIO sürücüsü gerekir. Kendi iş parçacığında çalışır.
# ----------------------------------------------------------------------------
FAN_MODES = ("BIOS", "Özel eğri", "Sabit", "Sıcaklığa göre")           # alfabetik
CUSTOM_CURVE = [[30, 600], [50, 900], [65, 1300], [75, 1700], [85, 2200]]   # °C -> RPM (varsayılan)
FAN_RPM_GUESS = 2000.0      # RPM ölçülemezse yüzdeye çevirmek için tahmini en yüksek devir
FAN_PRESETS = {                                          # °C -> fan %
    "Dengeli":    [(40, 30), (60, 45), (70, 65), (80, 90), (85, 100)],
    "Performans": [(40, 45), (60, 65), (70, 85), (78, 100)],
    "Sessiz":     [(40, 25), (60, 35), (70, 50), (80, 80), (85, 100)],
}
PANIC_TEMP = 85.0            # bu sıcaklıkta ilgili fanlar %100
FAN_MIN = {"pump": 50, "cpu": 30, "case": 20, "gpu": 30}


def is_admin():
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def restart_as_admin(extra=()):
    """Programı yönetici olarak yeniden açar (UAC onayı bir kez sorulur). Başarılıysa True."""
    import ctypes
    script = MAIN_SCRIPT
    exe = app_launcher()
    args = " ".join([f'"{script}"', "--elevated", *[f'"{a}"' for a in extra]])
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, args, os.path.dirname(script), 1)
    return int(rc) > 32


def curve_value(points, temp):
    if temp is None:
        return points[-1][1]                  # sıcaklık okunamıyorsa güvenli taraf
    if temp <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if temp <= t1:
            return v0 + (v1 - v0) * (temp - t0) / (t1 - t0)
    return points[-1][1]


def fan_kind(name, htype=""):
    u = name.upper()
    if "GPU" in str(htype).upper() or "GPU" in u:
        return "gpu"
    if "PUMP" in u or "POMPA" in u or "OPT" in u:
        return "pump"
    if "CPU" in u:
        return "cpu"
    return "case"


def temp_icon(name):
    """Sıcaklık kaynağının simgesi."""
    if name.startswith("💾"):
        return ""
    return {"CPU": "🖥", "Ekran kartı": "🎮", "Anakart": "🧩"}.get(name, "🌡")


def fan_target(cfg, kind, temps, rpm=None, state=None):
    """Bir fanın hedef yüzdesi. None = BIOS'a bırak. Ekran kartı fanları ekran kartı sıcaklığına bakar.
    'Özel eğri': kullanıcının seçtiği sıcaklık kaynağına göre hedef RPM; fanın ölçülen devriyle
    karşılaştırılıp yüzde adım adım ayarlanır (kapalı döngü). state: fan başına {"pct", "rpm_target"}."""
    mode = cfg.get("mode", "BIOS")
    if mode == "BIOS":
        return None
    temp = temps.get("Ekran kartı") if kind == "gpu" else temps.get("CPU")
    if mode == "Özel eğri":
        src = cfg.get("source")
        stemp = temps.get(src) if src else temp
        pts = sorted((float(t), float(v)) for t, v in (cfg.get("points") or CUSTOM_CURVE))
        target_rpm = curve_value(pts, stemp) if pts else 0.0
        st = state if state is not None else {}
        st["rpm_target"] = target_rpm
        if rpm:                                   # kapalı döngü: ölçülen devre göre yüzdeyi düzelt
            pct = float(st.get("pct", target_rpm / FAN_RPM_GUESS * 100))
            pct += max(-8.0, min(8.0, (target_rpm - rpm) * 0.02))
        else:
            pct = target_rpm / FAN_RPM_GUESS * 100
        if (stemp is not None and stemp >= PANIC_TEMP) or (temp is not None and temp >= PANIC_TEMP):
            pct = 100.0
        pct = max(float(FAN_MIN[kind]), min(100.0, pct))
        st["pct"] = pct
        return pct
    if mode == "Sabit":
        pct = float(cfg.get("pct", 60))
    else:
        pct = curve_value(FAN_PRESETS.get(cfg.get("preset", "Dengeli"), FAN_PRESETS["Dengeli"]), temp)
    if temp is not None and temp >= PANIC_TEMP:
        pct = 100.0
    return max(float(FAN_MIN[kind]), min(100.0, pct))


def _hw_walk(hw):
    hw.Update()
    yield hw
    for sub in hw.SubHardware:
        yield from _hw_walk(sub)


def read_hardware(computer):
    """Fanlar (RPM + kontrol), CPU/ekran kartı/anakart sıcaklıkları."""
    fans, controls, cpu_t, gpu_t, board_t = {}, {}, [], [], []
    disks = {}                                   # disk adı -> sıcaklıklar
    htypes = {}
    for top in computer.Hardware:
        for hw in _hw_walk(top):
            htype = str(getattr(hw, "HardwareType", "")).upper()
            hid = str(hw.Identifier)
            htypes[hid] = htype
            for sn in hw.Sensors:
                stype = str(sn.SensorType).split(".")[-1].upper()
                val = sn.Value
                val = None if val is None else float(val)
                key = (hid, int(sn.Index))
                if stype == "FAN":
                    fans[key] = (sn.Name, val)
                elif stype == "CONTROL":
                    controls[key] = (sn.Name, val, sn.Control)
                elif stype == "TEMPERATURE" and val is not None and 0 < val < 125:
                    n = sn.Name.upper()
                    if "STORAGE" in htype or "HDD" in htype or "SSD" in htype:
                        dname = str(getattr(hw, "Name", "") or "Disk")
                        disks.setdefault(dname, []).append((0 if n in ("TEMPERATURE", "COMPOSITE TEMPERATURE") else 1, val))
                    elif "GPU" in htype:
                        gpu_t.append((0 if "CORE" in n else 1, val))
                    elif "CPU" in htype:
                        cpu_t.append((0 if ("TCTL" in n or "PACKAGE" in n or "TDIE" in n) else 1, val))
                    elif "MOTHERBOARD" in htype or "SUPERIO" in htype:
                        board_t.append(val)

    def best(lst):
        if not lst:
            return None
        p = min(x for x, _ in lst)
        return max(v for x, v in lst if x == p)

    temps = {}
    for k, v in (("CPU", best(cpu_t)), ("Ekran kartı", best(gpu_t)), ("Anakart", max(board_t) if board_t else None)):
        if v is not None:
            temps[k] = v
    for dname, lst in disks.items():             # HDD / SSD / M.2 NVMe
        v = best(lst)
        if v is not None:
            temps["💾 " + dname] = v
    rows, seen = [], {}
    for key in sorted(set(fans) | set(controls)):
        fname, rpm = fans.get(key, (None, None))
        cname, pct, ctrl = controls.get(key, (None, None, None))
        name = fname or cname or f"Fan {key[1] + 1}"
        if "GPU" in htypes.get(key[0], "") and "GPU" not in name.upper():
            name = f"GPU {name}"
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        rows.append({"name": name, "rpm": rpm, "pct": pct, "ctrl": ctrl, "can_control": ctrl is not None,
                     "kind": fan_kind(name, htypes.get(key[0], ""))})
    rows.sort(key=lambda r: tr_key(r["name"]))
    return rows, temps


def fan_worker(conn):
    """AYRI SÜREÇTE çalışır: LibreHardwareMonitor ana programı (ve ışıkları) kilitlemesin.
    Kapanırken (ya da ana program beklenmedik şekilde kapanırsa) bütün fanları BIOS'a geri verir."""
    def send(msg):
        conn.send(msg)

    if not is_admin():
        send({"error": "admin"})
        return
    try:
        from HardwareMonitor.Hardware import Computer
    except Exception:
        send({"error": "Fan kontrolü için HardwareMonitor paketi gerekli. Sistem > Eksik paketleri kur."})
        return
    computer, touched, applied, cfg, states = None, {}, {}, {}, {}
    try:
        computer = Computer()
        computer.IsMotherboardEnabled = True
        computer.IsCpuEnabled = True
        computer.IsControllerEnabled = True
        computer.IsGpuEnabled = True
        computer.IsStorageEnabled = True
        computer.Open()
        while True:
            while conn.poll():
                msg = conn.recv()
                if msg == "stop":
                    return
                if isinstance(msg, dict):
                    cfg = msg
            rows, temps = read_hardware(computer)
            out = []
            for r in rows:
                ctrl = r.pop("ctrl")
                fc = cfg.get(r["name"], {})
                st = states.setdefault(r["name"], {})
                if fc.get("mode") != "Özel eğri":
                    st.clear()
                target = fan_target(fc, r["kind"], temps, r["rpm"], st) if ctrl is not None else None
                r["target"] = target
                r["rpm_target"] = st.get("rpm_target")
                if ctrl is not None:
                    try:
                        if target is None:
                            if applied.get(r["name"]) is not None:
                                ctrl.SetDefault()
                                applied[r["name"]] = None
                        elif applied.get(r["name"]) is None or abs(applied[r["name"]] - target) >= 1:
                            ctrl.SetSoftware(float(target))
                            applied[r["name"]] = target
                            touched[r["name"]] = ctrl
                    except Exception as e:
                        r["error"] = str(e)
                out.append(r)
            err = None
            if not any(r["rpm"] or r["can_control"] for r in out):
                err = "Anakartın fan çipi okunamadı. PawnIO kurulu mu, Gigabyte Control Center kapalı mı?"
            send({"fans": out, "temps": temps, "error": err})
            for _ in range(10):
                if conn.poll():
                    break
                time.sleep(0.1)
    except (EOFError, BrokenPipeError, OSError):
        pass                                    # ana program kapandı
    except Exception as e:
        try:
            send({"error": f"Fan kontrolü başlatılamadı: {e}"})
        except Exception:
            pass
    finally:
        for ctrl in touched.values():           # kontrolü BIOS'a geri ver
            try:
                ctrl.SetDefault()
            except Exception:
                pass
        if computer is not None:
            try:
                computer.Close()
            except Exception:
                pass


class FanManager:
    """Ana programdaki temsilci: ayrı süreçle boru (pipe) üzerinden konuşur."""

    def __init__(self):
        self.lock = threading.Lock()
        self.cfg = {}
        self.fans = []
        self.temps = {}
        self.error = None
        self.proc = None
        self.conn = None
        self.running = False

    def start(self):
        if self.proc is not None and self.proc.is_alive():
            return
        import multiprocessing as mp
        ctx = mp.get_context("spawn") if sys.platform == "win32" else mp.get_context()
        parent, child = ctx.Pipe()
        self.proc = ctx.Process(target=fan_worker, args=(child,), daemon=True)
        self.proc.start()
        self.conn, self.running = parent, True
        self._push()
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while self.running:
            try:
                msg = self.conn.recv()
            except (EOFError, OSError):
                break
            with self.lock:
                if "fans" in msg:
                    self.fans, self.temps = msg["fans"], msg["temps"]
                self.error = msg.get("error")
        self.running = False

    def _push(self):
        if self.conn is not None:
            try:
                with self.lock:
                    cfg = {k: dict(v) for k, v in self.cfg.items()}
                self.conn.send(cfg)
            except Exception:
                pass

    def set_cfg(self, name, **kw):
        with self.lock:
            self.cfg.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"}).update(kw)
        self._push()

    def snapshot(self):
        with self.lock:
            return [dict(f) for f in self.fans], dict(self.temps), self.error

    def stop(self, wait=3.0):
        self.running = False
        if self.conn is not None:
            try:
                self.conn.send("stop")
            except Exception:
                pass
        if self.proc is not None:
            self.proc.join(wait)
            if self.proc.is_alive():
                self.proc.terminate()


FAN = FanManager()


# ----------------------------------------------------------------------------
# Sistem otomasyonu: OpenRGB'yi başlat, Windows açılışı, eksik paketler, tek kopya
# ----------------------------------------------------------------------------
import importlib.util
import socket
import subprocess

APP_DIR = os.path.dirname(os.path.abspath(__file__))
TASK_NAME = "RGB Studio"
INSTANCE_PORT = 46769
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0                  # CREATE_NO_WINDOW
DETACHED = (0x00000008 | 0x00000200) if sys.platform == "win32" else 0    # DETACHED_PROCESS | NEW_PROCESS_GROUP
PACKAGES = {   # import adı -> pip paketi
    "openrgb": "openrgb-python", "psutil": "psutil", "numpy": "numpy", "soundcard": "soundcard",
    "pyaudiowpatch": "PyAudioWPatch", "HardwareMonitor": "HardwareMonitor", "pynput": "pynput",
    "pystray": "pystray", "PIL": "pillow",
}


def missing_packages():
    out = []
    for mod, pkg in PACKAGES.items():
        if mod == "pyaudiowpatch" and sys.platform != "win32":
            continue
        try:
            if importlib.util.find_spec(mod) is None:
                out.append(pkg)
        except Exception:
            out.append(pkg)
    return out


# ---- "RGB Studio.exe": Kurulum.bat'ın runtime klasörüne hazırladığı, Görev Yöneticisi'nde
#      "RGB Studio" adıyla görünen Python çalıştırıcısı ----
MAIN_SCRIPT = os.path.abspath(__file__)
RUNTIME_DIR = os.path.join(APP_DIR, "runtime")
RUNTIME_EXE = os.path.join(RUNTIME_DIR, "RGB Studio.exe")


def running_as_app_exe():
    return os.path.basename(sys.executable).lower() == "rgb studio.exe"


def base_python_dir():
    """Asıl Python kurulumunun klasörü (runtime\\base_python.txt'de yazılı)."""
    try:
        with open(os.path.join(RUNTIME_DIR, "base_python.txt"), encoding="utf-8") as f:
            d = f.read().strip()
        if os.path.isdir(d):
            return d
    except OSError:
        pass
    return sys.base_prefix


def app_launcher():
    """Programı açmak için kullanılacak .exe: varsa RGB Studio.exe, yoksa pencere açmayan pythonw."""
    if os.path.isfile(RUNTIME_EXE):
        return RUNTIME_EXE
    return windowless_python()


def console_python():
    if running_as_app_exe():                  # pip gibi araçlar asıl Python ile çalışsın
        cand = os.path.join(base_python_dir(), "python.exe")
        if os.path.isfile(cand):
            return cand
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        cand = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.isfile(cand):
            return cand
    return exe


def windowless_python():
    if running_as_app_exe():
        cand = os.path.join(base_python_dir(), "pythonw.exe")
        if os.path.isfile(cand):
            return cand
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        cand = exe[:-len("python.exe")] + "pythonw.exe"
        if os.path.isfile(cand):
            return cand
    return exe


def pip_install(pkgs):
    r = subprocess.run([console_python(), "-m", "pip", "install", "--upgrade", *pkgs],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr)[-1500:]


def relaunch(extra=()):
    subprocess.Popen([app_launcher(), MAIN_SCRIPT, *extra], cwd=APP_DIR,
                     creationflags=DETACHED, close_fds=True)


def server_up(host, port, timeout=0.4):
    try:
        socket.create_connection((host, int(port)), timeout).close()
        return True
    except OSError:
        return False


def openrgb_processes():
    try:
        import psutil
        return [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == "openrgb.exe"]
    except Exception:
        return []


def find_openrgb(saved=""):
    """OpenRGB.exe'yi bilinen yerlerde ve kullanıcı klasörlerinde (3 seviye) arar."""
    env = os.environ.get
    fixed = [saved,
             os.path.join(env("ProgramFiles", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("ProgramFiles(x86)", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("LOCALAPPDATA", ""), "Programs", "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("LOCALAPPDATA", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(APP_DIR, "OpenRGB", "OpenRGB.exe"), os.path.join(APP_DIR, "OpenRGB.exe")]
    for c in fixed:
        if c and os.path.isfile(c):
            return c
    home = os.path.expanduser("~")
    roots = [APP_DIR, os.path.join(home, "Desktop"), os.path.join(home, "Downloads"), os.path.join(home, "Documents"),
             os.path.join(home, "OneDrive", "Desktop"), os.path.join(home, "OneDrive", "Masaüstü"),
             os.path.join(home, "Masaüstü"), "C:\\"]
    for root in roots:
        if not os.path.isdir(root):
            continue
        base = root.rstrip("\\/").count(os.sep)
        depth = 2 if root == "C:\\" else 3
        for cur, dirs, files in os.walk(root):
            if cur.rstrip("\\/").count(os.sep) - base >= depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "$recycle.bin", "programdata", "appdata",
                                                           "node_modules", ".git", "system volume information")]
            for f in files:
                if f.lower() == "openrgb.exe":
                    return os.path.join(cur, f)
    return None


ORGB_MODES = ("Görünmez (sadece sunucu)", "Tepside küçültülmüş")      # alfabetik

# Işıkları kendisi yöneten, aynı cihazlara yazıp çakışan programlar (işlem adları küçük harfle)
CONFLICT_APPS = (
    ("ASUS Armoury Crate / Aura", ("armourycrate.exe", "armourycrate.service.exe", "armourycrate.usersessionhelper.exe",
                                   "aurawallpaperservice.exe", "lightingservice.exe")),
    ("Corsair iCUE", ("icue.exe", "corsair.service.exe")),
    ("Gigabyte Control Center", ("gcc.exe", "controlcenter.exe", "gigabytecontrolcenter.exe")),
    ("Gigabyte RGB Fusion", ("rgbfusion.exe", "rgb_fusion.exe", "rgb_ fusion.exe", "rgbfusion2.exe", "check_kill.exe")),
    ("Logitech G HUB", ("lghub.exe", "lghub_agent.exe", "lghub_system_tray.exe")),
    ("MSI Mystic Light", ("ledkeeper2.exe", "mysticlight.exe", "mystic_light_service.exe")),
    ("NZXT CAM", ("nzxt cam.exe",)),
    ("Razer Synapse", ("razer synapse 3.exe", "razer synapse service.exe", "razerappengine.exe")),
    ("SignalRGB", ("signalrgb.exe", "signalrgblauncher.exe")),
    ("SteelSeries GG", ("steelseriesgg.exe", "steelseriesggclient.exe", "steelseriesengine.exe",
                        "steelseriesprism.exe")),
)


def find_conflicts():
    """Açık olan çakışan ışık programları: [{"app", "procs": [(pid, ad)]}] (alfabetik)."""
    try:
        import psutil
    except Exception:
        return []
    found = {}
    lookup = {exe: app for app, exes in CONFLICT_APPS for exe in exes}
    for p in psutil.process_iter(["name"]):
        name = (p.info.get("name") or "").lower()
        app = lookup.get(name)
        if app:
            found.setdefault(app, []).append((p.pid, p.info.get("name") or name))
    return [{"app": a, "procs": sorted(found[a], key=lambda x: x[1].lower())} for a in sorted(found, key=tr_key)]


def close_processes(pids, timeout=4.0):
    """Verilen işlemleri kapatır (önce nazikçe, kapanmazsa zorla). Kapatılan sayısını döndürür."""
    try:
        import psutil
    except Exception:
        return 0
    procs = []
    for pid in pids:
        try:
            pr = psutil.Process(pid)
            pr.terminate()
            procs.append(pr)
        except Exception:
            pass
    gone, alive = psutil.wait_procs(procs, timeout=timeout) if procs else ([], [])
    for pr in alive:
        try:
            pr.kill()
        except Exception:
            pass
    return len(procs)


def raise_priority(pids=None):
    """Bu programın (ve verilen işlemlerin, ör. OpenRGB) Windows önceliğini 'Yüksek' yapar: başka ışık
    programları ve oyunlar işlemciyi doldurduğunda bile ışık kareleri zamanında gider."""
    if sys.platform != "win32":
        return False
    try:
        import psutil
        for p in [psutil.Process()] + [psutil.Process(x) for x in (pids or [])]:
            try:
                if p.nice() != psutil.HIGH_PRIORITY_CLASS:
                    p.nice(psutil.HIGH_PRIORITY_CLASS)
            except Exception:
                pass
        return True
    except Exception:
        return False


def launch_openrgb(exe, port, hidden=False):
    """OpenRGB'yi SDK sunucusu açık başlatır. hidden=True: penceresiz, tepsi simgesiz (sadece sunucu).
    Bizim program yönetici olduğu için o da yönetici olur."""
    args = [exe, "--server"] if hidden else [exe, "--startminimized", "--server"]
    if int(port) != 6742:
        args += ["--server-port", str(port)]
    subprocess.Popen(args, cwd=os.path.dirname(exe), creationflags=DETACHED | (NO_WINDOW if hidden else 0),
                     close_fds=True)


def stop_openrgb():
    procs = openrgb_processes()
    for pr in procs:
        try:
            pr.terminate()
        except Exception:
            pass
    try:
        import psutil
        psutil.wait_procs(procs, timeout=6)
    except Exception:
        time.sleep(2)
    return procs


def autostart_enabled():
    if sys.platform != "win32":
        return False
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, creationflags=NO_WINDOW)
    return r.returncode == 0


def set_autostart(on):
    """Windows açılışında yönetici olarak başlat (Görev Zamanlayıcı ile, her açılışta onay sormaz)."""
    if on:
        cmd = f'"{app_launcher()}" "{MAIN_SCRIPT}" --tray'
        r = subprocess.run(["schtasks", "/Create", "/TN", TASK_NAME, "/TR", cmd, "/SC", "ONLOGON",
                            "/RL", "HIGHEST", "/F"], capture_output=True, text=True, creationflags=NO_WINDOW)
    else:
        r = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True,
                           creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


APP_VERSION = "11.11"


def claim_single_instance(on_show, wait=0.0, on_replace=None, alive=None):
    """Tek kopya kilidi. Dönüş: True (bu kopya çalışsın), False (aynı sürüm zaten açık, o öne geldi),
    "old" (eski, devri bilmeyen bir sürüm açık).
    Açık olan kopya FARKLI sürümse kendini kapatır ve bu kopya onun yerine geçer."""
    deadline = time.time() + wait
    replace_since = None
    while True:
        # 1) açık bir kopya var mı? (bağlanabiliyorsak var)
        try:
            c = socket.create_connection(("127.0.0.1", INSTANCE_PORT), 1)
        except OSError:
            c = None
        if c is not None:
            try:
                c.settimeout(2)
                c.sendall(f"show:{APP_VERSION}".encode())
                reply = c.recv(16)
            except OSError:
                reply = b""
            finally:
                c.close()
            if reply == b"replace":            # eski kopya kapanıyor, yerini almak için bekle
                replace_since = replace_since or time.time()
                if time.time() - replace_since > 8:
                    return "stuck"             # "kapanıyorum" dedi ama kapanmıyor: arayüzü çökmüş, takılı kalmış
                deadline = time.time() + 12
                time.sleep(0.3)
                continue
            if reply == b"same":
                return False
            if time.time() < deadline:         # (yeniden başlatma) eski kopya hâlâ kapanıyor olabilir
                time.sleep(0.25)
                continue
            return "old"
        # 2) kimse dinlemiyor: kapıyı al (kapanmış eski kopyanın bekleyen bağlantıları engel olmasın)
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("127.0.0.1", INSTANCE_PORT))
            break
        except OSError:
            srv.close()
            if time.time() < deadline:
                time.sleep(0.25)
                continue
            return True                        # kilit alınamadı ama kimse de açık değil: yine de çalış
    srv.listen(2)

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
                msg = conn.recv(32).decode("utf-8", "ignore")
                other = msg[5:] if msg.startswith("show:") else ""
                stuck = alive is not None and not alive()      # aynı sürüm ama arayüzü donmuş / çökmüş
                replace = bool(other and (other != APP_VERSION or stuck) and on_replace is not None)
                conn.sendall(b"replace" if replace else b"same")
                try:                     # önce karşı taraf kapatsın: kapı boşta beklemede kalmasın
                    conn.settimeout(2)
                    conn.recv(1)
                except OSError:
                    pass
                conn.close()
                (on_replace if replace else on_show)()
                if replace:                      # arayüz kapanamazsa bile birkaç saniye içinde mutlaka kapan
                    threading.Thread(target=_force_exit_later, args=(6.0,), daemon=True).start()
            except OSError:
                return

    threading.Thread(target=serve, daemon=True).start()
    return True


# ----------------------------------------------------------------------------
# Uygulama ikonu ve masaüstü kısayolu
# ----------------------------------------------------------------------------
import base64
import io

ICON_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAbgUlEQVR42s2beZBfV5XfP+fet/y2XtWStbS12JYt70bGxh5sZIgB"
    "QzyAg+VJ2CmogQpDgJkwJEwlEBimoBKcgWEmBQkpY5YBHJvB4KWMwWMM2GDZ4AVJNpYsodbaavX2W95278kf79eb1FrMTBXzqm7/"
    "ul+/37v3nHvW7zlXOPVLNrHJAjzIgw5Q/mVdv9P65FSe2cxmcxu3ufk3h9lcHegLK/8iKK+Y7MmDX2vNv7eZzfY2bvMnY8RJGPAx"
    "A//NA6zg+lpfo/c6hFd51UtFdDlKXVGR3xPhCgiiCAnIAVGe8KI/jI2566nJb4x3WWE5avNOkQHlF1dwfa2np/EeQd5nxJ4JguJR"
    "9bNLeGFLPuV9fWFsEINgAHCa7xfkS1aKz2+duu3IiZiw6Cxd8XFnN256qYj9opHgfK8FHucAFbozvSDq9Zifiy1HXjAD5iZQ8IAY"
    "jDUS4rXYo+rf/2zzW989HhMWmWVTAA8W63s2v8Ng/7eIBE6LoiRazO+2w7qQcNVFnhWYVaYZRsjvKB2qCs5gAxGD9/l/frZ526c3"
    "sSl4kAeL+U/aY8X+bre+541vtxLfohTi8V4g0BPMKug8ImcInRva/RRVyk1yCIrgZ8fc86ByvHcdb75jlyRgFO8V7wNTeeVAeE7x"
    "eHb3g5vYFOxmt1+ElaWInNVz0xUG+YmWixLmxP0FiLbOW+/ML75LdEm4QWcn16P+q2K6S5NFdl2OUhY5FdVwVsLA++yNv2nefsd8"
    "dZj3lo/JMFvjat0/YUyw3mvhQOzJxX2+eCvoDGFzuzbDRYNicQgOKw5LuREOwWPLIQaPwQNe5+2nyry3SZcFcgxjjrNWLxhUmShI"
    "znu+9b1DM/+wAKVYfMUtq294nzWVNzvNCkGCk+28zhLtu3s4s7MeixJgsCiQU2iLVCdpdcdhP80e1/YHfZOmb0pGk0TbFJqAFFhR"
    "AitYAyIepJSRkk59of5CFO+sieoC4ZFs272b2Wy3slVnWTg8vLlSGS+eEbHDWvLenBIDdEaXtbvDEGIBR0ebtHSKRDsUFAhChMET"
    "sNIqbww7BNZwZxazIweDJ1OHAhZDxcbUwzrVoIoQkHsovKDeomrQrlzJMepyPJEVQNuB1/Xb29/ZDxg7YxSW+g3XWxP+sSf3clLR"
    "nxF7P6vTFqWCoSJCRyc44PcxpeMoBQ2psMz0scb2Mmx6uDoK+eppib/uinOfvronKN7ip3qn6VU1dVkaVagGIRhIfMZk2qKZdYiC"
    "gnpksWLwqqV10sWcppxACtQFElWccSNHsu2PbGKTtWtZa3az2y+JN/ypYDdqafXNyQ2en939AKWCRemw2+3hsD+iy4I6S2VA1phl"
    "nBEMstTEDIohAH1v74Ss7/FJ89ZvftkdmSiqTzx27nAs+mgRSX8kDFRCljdieqMK1TDQMMoZmUxkKu3QEwuRDfEKXnWBsZRTCBVE"
    "jKg6OZJt/9puLpeZb+uZjTc8KgQvVvLjGL+jrP0s8RABiR5hxB3ggnApn+u/lovCpRzWjK82t/N0eoiKKEYyvBb8xeBhzogSEOuN"
    "qvEoR7zlv7Z7yC1oBB0VLljjePs1TfobBY+PWP7s28JT+5SVvXVqwQC5CymcQdUeZRiPyw4VjKj6vdJKznyOe1MD6Bo2VUBXgqPU"
    "fT3K//p5Rs+D+tKSU+rtuN/HfneA02y/v3PgBq581TU/q9/3tr9cMzQ0/h97L2I4qGsgQozBq+GpNMJaxao3ANYoW4uABIgDxQqs"
    "GvT64T8cZ9XL//Xd9Ru/8tmrLwmS77wH1gzGeqjV5EhyCDEpgfWIFN01+jnDvCC2mB+TeFR0SAfiZbOBUE/vOb2BDz4sIpVj2afz"
    "nN3MzisWg8Ez4ffS1iZDZilvr2/k+sY6yYqmys7Jqnvu0JmRhMH+oinPZOMYEZSCZ/KAHvGsCsvIdEsacWunhrMggZA4uPLcnI3n"
    "ZZJPqpfJnb3FgV1r+/u8GW/WZddYyGQnIXMdKlGMMcG8sEhPFlKLQFB496XJ7NnDAYCRUFVV53Z5ceJFWUi87iXRFuvMGlabFThv"
    "BFsQ7clXs2vnaiIP1jLuMhJVCq/kgFPhf0z08o1mlcAoe70lsEooSuCUQmG8JYJawqlnzmF62zkQQQGZ95w7XKF33PDcgSYTnVH6"
    "a0uxRDjnUSzqFcXMi0eOVQcxRlno6vS4IgMemd15IcQwrQdItMVas44z7Rp6TMSePOWR9hGIQ6VmvQlinuoc4ifJITKECfVMqDCJ"
    "0AG2FyFPppapomDSCeMuYCIPycTwkx0RT+8IoWGVKPKmqjzyfMRI09Co56xZHnLWcIPcFUwlhwmiDBs4RIoybsB3167HGeUVcNyY"
    "e+6zJF6wQCwhbT3MtI6zTFawzqylSkgMBEa5dWqEZ/NpWRvWZGc+xfdau5nCk6GkqhSzzjMALYiiXnzYoJ2NUXSmsZmjUY2JNeTj"
    "dza4/kWJnLHcya7DlkdGQioVpRDAFwwHIa1Onb2jTVrRBL3VAdJEccWMkzIL1GLhlS1kgC6Sz82KfjcBiYhQTTng9tAvA7wmfhXg"
    "mHBHCCREKcjV8d3mPtqa0CYH8TSzKQob4E2A0zJeFDEkRYdzhi/nZRs/yGRzD5PN37L/0KPsO/wwzfYoKTVu+VmDaqWgVlcGej1B"
    "CEEIksDwuozV6w133lXh4OEO1TgiiuskCtoNnVXNAotw9HUSCZjJ4MrILBTDHreblcFyvr7ki2ysXeDyorAPtH/Kd5rfxyO01eNF"
    "8WIoXE7TpZy1/vUcmtjByOjTBGEVr4rBkKvBBg3CoEJPfRUDvWewbtUrmGrtZdvzt7Fr/11UopRYIrwWtAuhJmX89+/+uMPLriu0"
    "UkXe8qjwlj8yHDzUZPWyCFtEeO8RJyfOGY9vAxbqjqCEEtLWCSZ13H+p92YuO/vi3cU2/5HKBfGTr6m+gkurL/ITvk0HxzSOsXyK"
    "LKpx1ZUf5arLPsRFG27qJj3dbEEMXgxhWEfVU/iULG+SZpPUKkt4yQUf4ppLb0bsGsamM6aSgE4hTEwJL35Zrq+5MXX1xhf/2vv/"
    "9H9ffEXG5/4ObSWeZqdFGPrZ/GGOFr+oDTDHM4Hz75Ui5DnsD7DWrpbLaxvhAMvCzfZN+a5irbOeC+JzpakZHRwT+TRhYxnXXv1J"
    "Vq+8gsnmPoaXXcLpK15MUrTBBN2phSiozQYwIgYRi/M5STbB0v5zue4lf0slPoupdk47MzRT4fxLnTiHKYrPvMbar1/jnOGqa5Qz"
    "TzeMjSd4CsQsxAwWN4En8AJ+njQIhkSb5JpQo1+atCGjaraYjbZpe6017M0PSZucadeGuME1V36Uvp5hknQKIxYR4ZL1r8eI7SJC"
    "IBisCRfJ7kqdNcby/P6fMTY1SlpEtFOh1RH27jFYKxIE2zcYs/MMa4V200ijpxT9TpJgzJwN84t6g6MZoLrI8N3nlbZOEklElT5u"
    "nfoehTio4k0oujvdxx3NHwBC07W4/JJ3M9B7OmnWxBiLiCHL25y+7GLWLb+MIu9gxOK8wwRxdyFzhsqroxb3s/X5e/nBo58lzXKK"
    "LKDdFhC449sRu5+3QOghUOeEW74cEldCqlVDO0nmgbZ+cdqONYLH9weeglRb1KSHfjPEjzuPMz7aZGNlg5lwU9zf/ikHdZzpbILl"
    "wxtZveoKknQaY+wxefvF61/Hr/f+FF+06Q176A/7cHhSKXMK1FOL+3h6573c/9jfEAZVUMiLHEkMQeTZv8/wkQ/WeOVrM9M/qDz2"
    "WMDTT1p6BqHeCJk4klFUckTMvNBYFnWHwRyRJWKj86M/9RgsBQmenJr04zBUpcL2fISnsp1kmuAkJ/UpxFVefNE7upFYKT3SxVGN"
    "GJIi4bTBs/mT89+vF0ardE1jDXFQpXPEmZEwZFucY+Metu68j/u3fI6wKx3eO/CGooAkgaCSM3ZE+Pa3I6KaElWUoOZJp4Rar2V8"
    "TCl8SmAj1PsumqSLAmzBSSEuhIIMEKrSDxJSYIhNRKgGp46OduhoAkHEgbFtDC+rUK8O4nxO7hJQjxNDVQ1XTxvWL98sqkZSn6He"
    "U9eE03LL2b7O/9n3AHdtuZl6UAPpLlwC1OekWYaTFBuH2IrQ0+MJa4pESp4JGiuVXoMxQuFywsiXQLbMoFbHsiA4usCgCwyFICI4"
    "TQmIsFRINfHGGHJXGBEh0ZxEMwqBTjrOvY98hr6eFaxbeQVnDV/FaQNnEwQRWd7h6qbR1Xkk4/Wpscar7N31FcHE1D3FJt0VXNQ2"
    "mfbnXl6vw9wXD9JyHcQX5C7Fa0EYRixprGagfxmHky0kmcOmgq8qpKIe0TRVkVAkrBhcUYB1XThRQM1RCpAfGwnqbDo5ByCV9rGE"
    "qfqDtVxauck07BAH9Ameaf6QlIIcT06BihBFNaY6o2x59v/x5I67WDG4gdWnX8Xrhq5muOjTjECG3hR8a/Cm6k+AxuAN/Pq5109+"
    "Ou5E/VPa0YsGL5K3rL6Rz2z/HMO96xjsW8vKofNZsWQDQ33rAOX2x99Jkh8gVAMZrL8hldNf3pH2wYinvlblt08Lqh61Dqyg/liE"
    "+YQqMJsDdPG2goReu0KvG/xzueTVPQ9KL61dd664LrK95qHxL+G6rPPq8TisCQhsjKqyb+zX7Dj4GG+67AwYWCrqHc0HeXHPK9yu"
    "cMimo19MLpXU1J0UGmBlKp/iXy1/OSPLVjA0sJ56ZWA2NnAuRTBUw0EmdYSkWdEL3t2Rq95UGzuP996zfd3tm1a9aN/pv3000j2P"
    "IWIdYmypAuJBzfFC4UkgXpQRgiH1Lc7rfTWDYQ9uIJlsLA2aHWdYV72CX05/l0P5c3M+Q2S2gGTEoEHMafEAw9VVFN5JYTLMs5XL"
    "d72zeZ5E2pHpYKnvipsgFOoYDHo5f+AlHCEhz1vdmKR0gZGpEAY18tTT16+sf11OTpT3ZOeNZe77aa3qufitnp2/ALEKpkv8rBc4"
    "Ti6gemyUpAsejMUb2P73lddZwIcekTJBdlqqjtOC3GV4dah2M3KxBLU+glnQQshMqja1DZPaRi65CvMLzIKqI8tSXADBTIQgdNNb"
    "QVVwChqo4C0dRpffF737A04D6hoQVFXK58oimS4SAmYpixvBhWR7vDoiqbKtfR8v7/sTKtVIC4/WjTHbm09ypNiHMRG5T4nCOv3V"
    "YXqqy+jvWUV/fSV9jRXUa8vIigpSOBBBQJw4dTgWEg9GlbY1tI2WUntU8d1pQVo0MaEwfRh2PGC57PWqCRUNRKUAefLvhcB0Df8s"
    "4XpiCWBRJMjj8QRSZSzfzV2Hb+byvhukZvtle7qTR6fuRAlwWtZkX3vFX3Da4DkYsRgTlC5VHW0tGGl7VhSGtAuqHE14SZynIiHb"
    "pYmLqsQe0qJd2iIBI5a0mGI6G4WaRaqeR2+xOKey9nIv6ZTwq2+GjPzcE8UeLQRd0CtyIhVYNAYsWSAYjBh2p09w8PBeImmQaoaI"
    "4iVAsXSyNq1kHGsjOukkInM1PCPCM7GwLjMM+ZCWZlhZmKc7PI2gzlh2hI9t+RC9Q+dw2fobGeo/k7zokLk2cdhgoj3CdDFKJQhw"
    "gSMHHr414PHblKIppIcMYh3qDd4J3susACxmBcyipa75CCoeQ4gjw0mOR0jIEalQEFJg8RLiMezY/4vSe4iUUiBlHmARUpQfNzwH"
    "3RRLwn4iEy0Q+zohBzv7+cjTn+D56Z1s23kv33zgA9z/2P9ksrWfatxHZOvsOvJzMtNGI3ChkocgDSUtoFDBecUlHmMN6s2cGhyn"
    "jG8B+iqrq+r4QIkKa9fe6ry6vVLQwlBBTD8qIQ7FaUed5uJEEQMTzRHOWvUSanEfXovZcoVXRyPq44l9/8jnt/wXPMpA1F9Gewht"
    "8eytxXxt6qfc85uvMRAPYGyIV8ee0V/y7L4HaGdHqFX6eHjPl8mrTaRnrkjoDeIViraQHFLyIw4bxxgNwUm3gjRbM5BuieQL027X"
    "2CwDvJMPiEhFuwXqhWph8LTL1hBzGh6Ps8sowiuFcADnDoA4Wtk4gmf9qpeS521EDF4dcdjg4MRvuOfhv6RdtHjg0EP8ePJxauuv"
    "ZWfF8OuK41nbYWjJBtqtA+wb21rG8XjCsEKuCb8df4ztYz8giSeRmiC9Hl6ViV7iRKcMxajgnZDt8fiOJ4griLfgZbZ+qPMYgGZf"
    "mHZ7xoJjVWBBq0L3nkWo4LRJ7o9gKy+jtvRdxfLh+t7Do5zWnviDSmf8ZuJ4gCd23c/Zw3/A6UsvppNOEAZVOukE9/zir0iKJpWw"
    "gVGlEvfTiSo0fY5BqKigLuPK89/JroNbSIsWxtgS3AiEOO7BxRkSAwNK9OmM5RsHDzhcMDY1PuT+KqL4oVK0HCYom1m8Zx40fjJI"
    "bEG+TIkFzvvbUEfJcIx7U38LK0+v73ng/vZnN5xVbCM8l6jnlb6UnYh7H/880+2DVKIeBOG+Lf+d0YkdREEV343v++sriG2E0RIj"
    "VoHcJfT3rOTK895GVrQQA2oUtR4fFVAXvEJ4k9Nwo3efb//NrR9M/+x27XWE73XqWh5tKxIHpdj7GVqYxTVOgAfoMXs/97sDqogG"
    "OBITxlVG9ri1GzdWPtlu+57AOjQ8w3gbE4YVxjv7uePnn+SPXvopfvHMt3hm74PU4zI7tBLg1dHXWDGbr8/4AiOWJJ3mojOv57mD"
    "D7Hj0MNUar34yENFoKZgBbtBRZ3ad4Xvep+z3hhn4TQVnzhEBYkDNCmxTFSPSYUXlYATYYIzqiGyBO9GcPlWxFiZmjJ9qtYYYymK"
    "XUhYxQURUW2IQ6193PLg+3l89/eJq/04HGrAi0eMoa+xEq9+nivUrtMtAOHVGz9Co28ZRZyjDTM7qFuK7RZjhVbYqickVWuF4nHF"
    "7Qbpt2Ua7ZltufmdMMH5iHDZxJQjNBBiWmMfxaW7CUJUREiSx8jcFiTqg6iCVmqEPUtpSYGGEQQhGhjUCt54bBTT11iB1xyVbh5g"
    "LFFQox4PkuTTbB99AK0L9IVIfwgDIdRCZIkle6hC8lCExag1osUOof3vDWJBagHkUuY/qv88lSFmO3kKRJZT5FuZPPBmwvobRKXA"
    "sR+JYggsYqtolqp6r8YEhsCiPoQiRbzD+ZRq2E+jOoTBEtoK3juyos2B1jPsHn+cbYd/xGH3W6J6HSOiKl7ViDH1ECIHCu3PVUnv"
    "sCKhJ7/d43c6zLIQClOm+npqzZnBiR5beM+jpAgxxixH3T6y1neQynokqqPGQhCAgL3kWmHdBWKP7CL/1d346UMQh2iRggZkKHc8"
    "9QnisFEmJq5Nu5hgOh8lNylhvUalMoT0W8ybzxA5t1/MU6NkD+0qjZtTKDzFr0J0ZwYjDtNvERtAIqXrU+naOjlhp+EJJGAOH5pL"
    "jWeYUEMlBTcKrgEMl8rkUo023SSnX7tp9IpVPP7gnguvnFi/sbf1nU+pT6cEjUBzChwHOYxme1FRTBRgAsH29BHGBo0UYrRy82Vy"
    "wUUXPrOK+oGHrhx5afu8gaD9148ihYG2gdEMDmVQMUgYQWKQfIYB83sKZfHGzJPbgJkXzHyWjRFojpEekBBNd6HZCLgWpq+H8JJN"
    "LDGMfvji9OFaJ58yK1cRXXANRCHS24f09WIG+girDSpr12n1jDM0rPVghwaQwQY6UEGjgPCaldiLVrAhr+94W3bOFuPSIrpqLcHp"
    "A6qTiu4v0B1JiVhUIsgNkpXEz7g9OSFt84qjfrIQjbsJ9HGUYT5IXj5jEOlFdQptP48WLczyYQktbBvlvKu+Hn/cOLCxIvUB0UoM"
    "tSrYCviM+D03Er7hFSKBwd3/U9q3fLvE6UKPthNkaVVCPP8QPvvaf+C51xrnMEQQR6I7mjCadFvlK1BYKLpNU1riBXLCvuS5DitT"
    "woPtFDQ51d7t0r+6smpse0FiSA5QbL+XYvfThH1oqKiNUHVCPvJEaSTjEJzT6MZr6X/H65Kv9jc++28atbuDN7yS2ltvKJGLKELq"
    "Ifkvx/GdlJBQA1StrVPsmaC47TnY2wIjSLVahrs5iJ/T/ZN2EqO5lyCZSYakxcGsEax8i8Es74ZJcryeYFnQr1uiQgRVsAHaGaPY"
    "/o+Y/jUifUvENyek9dDXyPc+hYQBWAeiUnvPDciyQY5khduhuvqIMmQH+8h+9BMhy8AX6OEWxbZx7NqGYI0UP9tL62334p4ZQ/qq"
    "SFxFnEAxE+nJvBapE7FABPzhMDWfmmKkCGCThQcLlCcQuUjLCPoUmiTL0FK9K+cLakgjxk8fZup/vRMztBqNetE4Rnr60aRATIS6"
    "DB2fQiH4QRRsMl00Mm+2xU+1ERyaZeAd+Q9HmPzeb5BOht81AWKQZb0gAaSKFoocI/IndH3eYKxXto3wSAc+ZubcoOE+VN/2Qhv1"
    "hZIJUigahFBfgVTa6NQo6AEkrMJkHWo9aF8PGgZ0bv0u4eUXUosC34Uspf2VO9DRSVAHk1Mw3YZmBzp5accHa1CNS11PPeS6wNqf"
    "2uUVLBjuL//+vp3tEzyDS/uakTwnIku6anBqUjDTgyllv78aCzYo5dKlUHTA5eUrjYG4gjpPcNHZxP/2D5E4Ir39HvKHf4lYC0kK"
    "znd7uWxpN6Kw/Dv3SKHgukCvztd5OdXjKoXChkPplp2AkfmHJJaGl37cmuBjnrwQJNAXcgpE5lSsxB9MFyJn9owA6igbeBTtdGZd"
    "EQRItV6+xNqSUcbMvbRsC52X1cms3s/AbnoSA65oYQgDr/mth7LH3z7TMr+grbKPi/viyG5DzGnlrGJOdLxlLlWShUyeL5ldycAI"
    "WIMG5SeBLT/L6icUDpxHnC8lwPvZdHYOxln4clnQPq8na5T2JcflgkPplue7X/Lz2qg2m0memPDIu0WlBOdV9bi5xGwhQcousvmF"
    "hW53SjkUcb6ExLMcSXKkkyHtFFoJtBKklZb3OjkkBZKVNkXc3HtwlDrvu4WeRddy3LUWRq0F/6el6G82XbGcf2Rmq8KmoO0efqZm"
    "T0sM4avBubmazKkZRDlJs/osIOE84lzJGOfL+H5GzI9jyF9IW/QczKOFJQq9Zn97KPvVJ0p1v9sd58zQbl8y4ZGHqnaoEOy1XUtT"
    "LHKGhd/pxJieMPs+1db3U5nQgVhDYB35F0bzX/2H7pkofwqHLUoDsTS6ZDPIFwxmmcexkBEv9LyknvR8mfzOZwfnAOKurAUGi8e3"
    "EP3z0fRXf9f1asfE+sc5GLFVYbNtux89XY1WfAPvLcIGwdaEmRNNKgsO8LzAIYsM/klDRDBGMAZ84tGvgn/r4eyJe8sN3bpoonMS"
    "Fs+drhqsXjhsnNksyisVLlTRIaGsI/yeTw4DmqkyJsg2hB+B3nY4e/LZf+LR2fnPbDbzXzLMFdV2tbXEOKl1QyL5/ZBemkxnwiRK"
    "8rGDPNk6avNmOiT/WS5TWtCTRYi/1+sFr/H/A6r122X05pBWAAAAAElFTkSuQmCC"
)
ICON_ICO = os.path.join(APP_DIR, "rgb_studio.ico")
APP_ID = "RGBStudio.App"


def set_app_id():
    """Görev çubuğunda Python simgesi yerine RGB Studio ikonu görünsün."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def load_icon_image(custom=""):
    """Tepsi için PIL resmi: özel ikon > rgb_studio.ico > gömülü ikon."""
    from PIL import Image
    for path in (custom, ICON_ICO):
        if path and os.path.isfile(path):
            try:
                return Image.open(path).convert("RGBA")
            except Exception:
                pass
    return Image.open(io.BytesIO(base64.b64decode(ICON_B64))).convert("RGBA")


def apply_window_icon(root, custom=""):
    try:
        if sys.platform == "win32":
            ico = custom if custom.lower().endswith(".ico") and os.path.isfile(custom) else ICON_ICO
            if not custom.lower().endswith(".png") and os.path.isfile(ico):
                root.iconbitmap(default=ico)
                return
        img = tk.PhotoImage(file=custom) if custom.lower().endswith(".png") and os.path.isfile(custom) \
            else tk.PhotoImage(data=ICON_B64)
        root.iconphoto(True, img)
        root._icon_ref = img
    except Exception:
        pass


def icon_for_shortcut(custom=""):
    """Kısayol için .ico yolu (gerekirse PNG'den üretir)."""
    if custom.lower().endswith(".ico") and os.path.isfile(custom):
        return custom
    target = os.path.join(APP_DIR, "rgb_studio_custom.ico") if custom else ICON_ICO
    if custom or not os.path.isfile(ICON_ICO):
        try:
            img = load_icon_image(custom)
            img.save(target, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        except Exception:
            return ""
    return target


def create_shortcut(icon=""):
    """Masaüstüne 'RGB Studio' kısayolu (tıklayınca konsolsuz açılır)."""
    q = lambda p: str(p).replace("'", "''")
    script = MAIN_SCRIPT
    ps = ("$d=[Environment]::GetFolderPath('Desktop');"
          "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'RGB Studio.lnk'));"
          f"$s.TargetPath='{q(app_launcher())}';$s.Arguments='\"{q(script)}\"';"
          f"$s.WorkingDirectory='{q(APP_DIR)}';$s.IconLocation='{q(icon or ICON_ICO)}';$s.Save()")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


# ----------------------------------------------------------------------------
# Yerleşim (sahne): cihazların masadaki/kasadaki yeri, efekt akış yönü
# ----------------------------------------------------------------------------
import struct

FPS = 50
FLOWS = ("Ayrı ayrı", "Birleşik")                                  # alfabetik
DIRECTIONS = ("Aşağıdan yukarı", "Dıştan merkeze", "Merkezden dışa", "Sağdan sola", "Soldan sağa",
              "Yukarıdan aşağı")                                   # alfabetik
SCENE_W, SCENE_H = 1000.0, 620.0
VIRTUAL = 120               # birleşik akışta tüm cihazlar bu uzunlukta tek bir şerit gibi hesaplanır


def default_layout(info, existing, fans):
    """Yerleşimi olmayan bölgeler için başlangıç yeri: kasa içi üstte, klavye altta, fare sağında."""
    out = {}
    fan_x, case_i, per_x = 40.0, 0, 860.0
    def is_fan(z):   # motor ilk taradığında fan işaretleri henüz gelmemiş olabilir: girişin adına da bak
        return z["zid"] in fans or (z["fan_ok"] and z["fan_hint"] and z["n"] > 1)

    taken_fan = sum(1 for z in info if z["zid"] in existing and is_fan(z))
    fan_x += taken_fan * 90
    for z in info:
        zid = z["zid"]
        if zid in existing:
            continue
        if is_fan(z):
            out[zid] = {"x": fan_x, "y": 40.0, "w": 60.0, "h": 300.0, "vertical": True, "rev": False}
            fan_x += 90
        elif z["group"] == "Kasa içi":
            col, row = divmod(case_i, 4)
            out[zid] = {"x": 330.0 + col * 250, "y": 40.0 + row * 80, "w": 220.0, "h": 50.0,
                        "vertical": False, "rev": False}
            case_i += 1
        elif z["mat"]:
            out[zid] = {"x": 250.0, "y": 420.0, "w": 460.0, "h": 150.0, "vertical": False, "rev": False}
        elif z["dtype"] == "MOUSE":
            out[zid] = {"x": 740.0, "y": 450.0, "w": 80.0, "h": 110.0, "vertical": True, "rev": False}
        else:
            out[zid] = {"x": per_x, "y": 420.0, "w": 110.0, "h": 60.0, "vertical": False, "rev": False}
            per_x = min(SCENE_W - 120, per_x + 20)
    return out


def box4(box):
    return (box["x"], box["y"], box["w"], box["h"])


def linear_u(n, direction):
    """Tek sıra LED'lerde akış sırası: soldan sağa = LED sırası, merkezden dışa = ortadan (n/2) iki yana."""
    if n <= 1:
        return [0.0] * n
    c = (n - 1) / 2
    out = []
    for i in range(n):
        t = i / (n - 1)
        if direction in ("Sağdan sola", "Aşağıdan yukarı"):
            u = 1 - t
        elif direction == "Merkezden dışa":
            u = abs(i - c) / c
        elif direction == "Dıştan merkeze":
            u = 1 - abs(i - c) / c
        else:
            u = t
        out.append(u)
    return out


def fan_layout(n, box, fan):
    """ARGB fan halkaları. Dönüş: (LED konumları, her LED'in fan içi sırası ve fan LED sayısı,
    halka türü bilgisi [0=iç, 1=dış], çizim için fan çemberleri)."""
    count = max(1, min(n, int(fan.get("count", 3))))
    x, y, w, h = box4(box)
    vertical = h >= w
    cell = (h if vertical else w) / count
    R = max(4.0, min(cell, w if vertical else h) * 0.42)
    per = [n // count] * count
    per[-1] += n - sum(per)
    ring = fan.get("ring", FAN_RINGS[0])
    inner_ratio = float(fan.get("inner", 0.4))
    start = math.radians(float(fan.get("start", -90)))
    sign = 1 if fan.get("cw", True) else -1
    pos, seq, radial, circles = [], [], [], []
    for f in range(count):
        cx = x + w / 2 if vertical else x + cell * (f + 0.5)
        cy = y + cell * (f + 0.5) if vertical else y + h / 2
        k = per[f]
        if ring == "İç + dış" and k > 1:
            if fan.get("inner_leds"):          # kullanıcı fan başına iç halka LED sayısını seçtiyse
                ki = max(1, min(k - 1, int(fan["inner_leds"])))
            else:
                ki = max(1, min(k - 1, int(round(k * inner_ratio))))
            # her LED hangi halkada: sıralı = önce ilk halkanın hepsi, sonra öteki;
            # ardışık = 1. LED ilk halkada, 2. öteki halkada, 3. ilk halkada ... (biri bitince kalanlar ötekine)
            first_inner = fan.get("first", "İç") != "Dış"
            cnt = {0: ki, 1: k - ki}
            a_, b_ = (0, 1) if first_inner else (1, 0)
            rings = []
            if fan.get("order", "Sıralı") == "Ardışık":
                left = dict(cnt)
                turn = a_
                for _ in range(k):
                    if left[turn] == 0:
                        turn = 1 - turn
                    rings.append(turn)
                    left[turn] -= 1
                    turn = 1 - turn
            else:
                rings = [a_] * cnt[a_] + [b_] * cnt[b_]
            seen_ring = {0: 0, 1: 0}
            for j, rg in enumerate(rings):
                q, n_r = seen_ring[rg], cnt[rg]
                seen_ring[rg] += 1
                rad = R * 0.5 if rg == 0 else R
                a = start + sign * 2 * math.pi * q / max(1, n_r)
                pos.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
                seq.append((j, k))
                radial.append(0.0 if rg == 0 else 1.0)
            circles.append((cx, cy, R))
            continue
        elif ring == "İç çerçeve":
            groups = [(k, R * 0.55, 0.0)]
        else:
            groups = [(k, R, 1.0)]
        j = 0
        for cnt, rad, ru in groups:
            for q in range(cnt):
                if k == 1:                    # tek LED (ör. LED_C2): fanın tam ortasında
                    pos.append((cx, cy))
                    seq.append((j, k))
                    radial.append(ru)
                    j += 1
                    continue
                a = start + sign * 2 * math.pi * q / max(1, cnt)
                pos.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
                seq.append((j, k))
                radial.append(ru)
                j += 1
        circles.append((cx, cy, R))
    if box.get("rev"):
        pos.reverse()
        seq.reverse()
        radial.reverse()
    return pos, seq, radial, circles


def custom_positions(n, box):
    """LED yerleşimi penceresinde elle yerleştirilen LED'ler (kutuya göre 0..1). Yoksa None."""
    cp = box.get("custom_pos")
    if not cp or len(cp) != n:
        return None
    x, y, w, h = box4(box)
    return [(x + max(0.0, min(1.0, fx)) * w, y + max(0.0, min(1.0, fy)) * h) for fx, fy in cp]


def mouse_template(n):
    """Fare şablonu: 1 üstte, sağda sıra, 1 altta, solda sıra (saat yönünde, üstten başlar)."""
    if n <= 0:
        return []
    if n < 4:
        return [((i + 0.5) / n, 0.5) for i in range(n)]
    side = (n - 2) // 2
    right, left = side, n - 2 - side
    out = [(0.5, 0.08)]
    out += [(0.9, 0.25 + 0.5 * (i + 0.5) / right) for i in range(right)]
    out += [(0.5, 0.92)]
    out += [(0.1, 0.75 - 0.5 * (i + 0.5) / left) for i in range(left)]
    return out


def ring_template(n):
    return [(0.5 + 0.4 * math.cos(-math.pi / 2 + 2 * math.pi * i / n),
             0.5 + 0.4 * math.sin(-math.pi / 2 + 2 * math.pi * i / n)) for i in range(n)]


def led_positions(n, mat, box):
    """Bölgedeki her LED'in yerleşim alanındaki konumu."""
    custom = custom_positions(n, box)
    if custom is not None:
        return custom
    x, y, w, h = box4(box)
    rev = box.get("rev", False)
    if mat:
        W, H, col, row = mat
        out = []
        for i in range(n):
            c = (W - 1 - col[i]) if rev else col[i]
            if box.get("vertical"):      # döndürülmüş klavye: sütunlar yukarıdan aşağı, satırlar sağdan sola
                out.append((x + (H - 1 - row[i] + 0.5) / H * w, y + (c + 0.5) / W * h))
            else:
                out.append((x + (c + 0.5) / W * w, y + (row[i] + 0.5) / H * h))
        return out
    if n <= 1:
        return [(x + w / 2, y + h / 2)] * n
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        if rev:
            t = 1 - t
        out.append((x + w / 2, y + t * h) if box.get("vertical") else (x + t * w, y + h / 2))
    return out


CENTER_DIRS = ("Merkezden dışa", "Dıştan merkeze")
FAN_RINGS = ("Dış çerçeve", "İç + dış", "İç çerçeve")
RING_ORDERS = ("Ardışık", "Sıralı")   # İç + dış: halkalar sırayla mı (önce biri, sonra öteki) yoksa LED LED dönüşümlü mü
RING_FIRST = ("Dış", "İç")


def projector(points, direction, center=None):
    """Konumu 0..1 aralığında bir 'akış sırası'na çevirir (seçilen başlangıç ve yöne göre).
    center verilirse merkezden/merkeze yönleri o noktayı merkez alır (yerleşim alanının merkezi)."""
    if not points:
        return lambda px, py: 0.0
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sw, sh = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
    cx, cy = center if center else ((x0 + x1) / 2, (y0 + y1) / 2)
    # merkeze en yakın LED = başlangıç (0), en uzak = son (1): ışık tam merkezdeki LED'den doğar
    ds = [math.hypot(px - cx, py - cy) for px, py in points]
    dmin = min(ds)
    md = max(1e-6, max(ds) - dmin)
    return {
        "Soldan sağa": lambda px, py: (px - x0) / sw,
        "Sağdan sola": lambda px, py: (x1 - px) / sw,
        "Yukarıdan aşağı": lambda px, py: (py - y0) / sh,
        "Aşağıdan yukarı": lambda px, py: (y1 - py) / sh,
        "Merkezden dışa": lambda px, py: max(0.0, math.hypot(px - cx, py - cy) - dmin) / md,
        "Dıştan merkeze": lambda px, py: 1 - max(0.0, math.hypot(px - cx, py - cy) - dmin) / md,
    }.get(direction, lambda px, py: (px - x0) / sw)


# ----------------------------------------------------------------------------
# Cihaz kanalları: her cihaz OpenRGB'ye KENDİ bağlantısıyla, en son kareyi gönderir.
# Gönderdikten sonra OpenRGB'nin işlediğini teyit eder (ping) -> kuyruk birikmez, gecikme olmaz.
# Yavaş bir cihaz (RAM, bazı ekran kartları) diğerlerini bekletmez.
# ----------------------------------------------------------------------------
PKT_COUNT, PKT_NAME, PKT_UPDATELEDS = 0, 50, 1050


def _recv_exact(sock, n):
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("OpenRGB bağlantıyı kapattı")
        buf += chunk
    return bytes(buf)


def _send_pkt(sock, dev, pkt, data=b""):
    sock.sendall(b"ORGB" + struct.pack("<III", dev, pkt, len(data)) + data)


def _ping(sock):
    """OpenRGB önceki paketleri işleyene kadar bekler."""
    _send_pkt(sock, 0, PKT_COUNT)
    while True:
        hdr = _recv_exact(sock, 16)
        if hdr[:4] != b"ORGB":
            raise ConnectionError("OpenRGB'den beklenmeyen cevap")
        _, pkt, size = struct.unpack("<III", hdr[4:])
        if size:
            _recv_exact(sock, size)
        if pkt == PKT_COUNT:
            return


def pack_leds(colors):
    body = bytearray(struct.pack("<H", len(colors)))
    for r, g, b in colors:
        body += bytes((r, g, b, 0))
    return struct.pack("<I", len(body) + 4) + bytes(body)


class Lane(threading.Thread):
    def __init__(self, host, port, dev_index, min_interval=0.0):
        super().__init__(daemon=True)
        self.host, self.port, self.dev = host, int(port), dev_index
        self.min_interval = min_interval
        self.slot = None
        self.ev = threading.Event()
        self.alive = True
        self.error = None
        self.sent = 0

    def push(self, colors):
        self.slot = colors
        self.ev.set()

    def stop(self):
        self.alive = False
        self.ev.set()

    def run(self):
        sock = None
        last = 0.0
        try:
            sock = socket.create_connection((self.host, self.port), 3)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(5)
            _send_pkt(sock, 0, PKT_NAME, f"RGB Studio kanal {self.dev}".encode() + b"\0")
            while self.alive:
                if not self.ev.wait(1.0):
                    continue
                self.ev.clear()
                wait = self.min_interval - (time.perf_counter() - last)
                if wait > 0:
                    time.sleep(wait)
                colors = self.slot
                if colors is None or not self.alive:
                    continue
                _send_pkt(sock, self.dev, PKT_UPDATELEDS, pack_leds(colors))
                last = time.perf_counter()
                _ping(sock)
                self.sent += 1
        except Exception as e:
            if self.alive:
                self.error = e
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass


def rgb_of(c):
    return (int(getattr(c, "red", getattr(c, "r", 0))), int(getattr(c, "green", getattr(c, "g", 0))),
            int(getattr(c, "blue", getattr(c, "b", 0))))


# ----------------------------------------------------------------------------
# Uygulama
# OpenRGB ile motor iş parçacığı ve cihaz kanalları konuşur; arayüz sadece çizer.
# Arayüz motora self.cmds ile komut yollar, motor arayüze self.uiq ile haber verir.
# ----------------------------------------------------------------------------
SLIDER_INFO = {
    "speed": "Hız: efektin ne kadar hızlı aktığı ya da değiştiği. %1 çok yavaş, %100 en hızlı.",
    "bright": "Parlaklık: bütün cihazların genel ışık gücü. %0'da ışıklar söner; cihaz başına parlaklığı "
              "Cihazlar sayfasından ayrıca ayarlayabilirsin.",
    "intensity": "Yoğunluk: ışığın bir LED'den diğerine geçişi. %100'de ışık LED'den LED'e keskin atlar; "
                 "düşürdükçe yeni LED yumuşakça yanar, geride kalan LED yavaşça söner (iz bırakır). "
                 "Ölçek eşit aralıklıdır: her %10 benzer bir fark yaratır.",
}


def intensity_tau(pct):
    """Yoğunluk %'sini geçiş süresine çevirir. Logaritmik: her %10 adım gözle benzer bir fark yaratır
    (eski doğrusal hesapta %80'in üstü neredeyse aynı görünüyordu). %100 = anında, %1 ≈ 1.8 sn iz."""
    pct = max(1.0, min(100.0, float(pct)))
    return 0.0 if pct >= 99.5 else 0.012 * 150 ** ((100 - pct) / 99)


def speed_from_pct(pct):
    return 0.1 + 2.9 * (max(1, min(100, pct)) - 1) / 99


def pct_from_speed(speed):
    return int(round(1 + (max(0.1, min(3.0, speed)) - 0.1) / 2.9 * 99))


def dot_radius(pos, box):
    """LED noktasının yarıçapı (yerleşim birimi): komşu LED'e değmez ve cihaz kutusunun dışına taşmaz."""
    if not pos:
        return 2.0
    x, y, w, h = box
    pts = pos if len(pos) <= 400 else pos[::max(1, len(pos) // 400)]
    uniq = list(dict.fromkeys((round(px, 2), round(py, 2)) for px, py in pts))
    nn = float("inf")
    for i, (ax, ay) in enumerate(uniq):
        for bx, by in uniq[i + 1:]:
            d = math.hypot(ax - bx, ay - by)
            if d < nn:
                nn = d
    edge = min(min(px - x, x + w - px, py - y, y + h - py) for px, py in uniq)
    r = min(nn * 0.42, max(1.0, edge) * 0.9, 22.0)
    return max(1.0, r)


class SceneView:
    """Cihazları yerleşimdeki yerlerinde, LED'leri canlı renkleriyle çizer. editable=True ise sürüklenebilir."""

    def __init__(self, app, parent, editable=False):
        self.app, self.editable = app, editable
        self.canvas = tk.Canvas(parent, bg=CANVAS_BG, highlightthickness=0, height=280)
        self.canvas.pack(fill="both", expand=True)
        self.key = None
        self.dots, self.last, self.scene, self.tags = {}, {}, [], {}
        self.sel = None
        self.drag = None
        self.geo = (1.0, 0.0, 0.0)
        self.canvas.bind("<Configure>", lambda e: self.invalidate())
        if editable:
            self.canvas.bind("<ButtonPress-1>", self._press)
            self.canvas.bind("<B1-Motion>", self._motion)
            self.canvas.bind("<ButtonRelease-1>", self._release)

    def invalidate(self):
        self.key = None

    def draw(self, scene, preview):
        cv = self.canvas
        W, H = max(cv.winfo_width(), 200), max(cv.winfo_height(), 150)
        groups = tuple((g["id"], g["name"], tuple(g["members"])) for g in getattr(self.app, "layout_groups", []))
        key = (W, H, frozenset(getattr(self.app, "layout_multi", ())) if self.editable else None, groups,
               getattr(self.app, "layout_center", None),
               tuple((t["id"], t["label"], tuple(round(v, 1) for v in t["box4"]),
                      tuple(round(c, 1) for p in t["pos"][:2] + t["pos"][-1:] for c in p)) for t in scene))
        if key != self.key:
            self._rebuild(scene, W, H)
            self.key = key
        for tid, dots in self.dots.items():
            cols = preview.get(tid)
            if not cols:
                continue
            for dot, c in zip(dots, cols):
                hx = to_hex(c)
                if self.last.get(dot) != hx:
                    cv.itemconfigure(dot, fill=hx)
                    self.last[dot] = hx

    def _rebuild(self, scene, W, H):
        cv = self.canvas
        cv.delete("all")
        self.dots, self.last, self.tags, self.scene = {}, {}, {}, list(scene)
        s = min((W - 30) / SCENE_W, (H - 30) / SCENE_H)
        ox, oy = (W - SCENE_W * s) / 2, (H - SCENE_H * s) / 2
        self.geo = (s, ox, oy)
        lab_font = ("Segoe UI Semibold", max(7, min(15, int(round(10 * s)))))   # yazı da pencereyle büyür
        if self.editable:
            self._draw_grid(s, ox, oy)
        for idx, t in enumerate(scene):
            x, y, w, h = t["box4"]
            tag = f"t{idx}"
            self.tags[tag] = t["id"]
            X, Y = ox + x * s, oy + y * s
            sel = self.editable and t["id"] in getattr(self.app, "layout_multi", ())
            cv.create_rectangle(X, Y, X + w * s, Y + h * s, outline=ACC if sel else LINE, width=2 if sel else 1,
                                fill=CARD if self.editable else "", tags=(tag,))
            cv.create_text(X + 2, Y - 4, text=t["label"], anchor="sw", fill=ACC_H if sel else MUTED, font=lab_font,
                           tags=(tag,))
            for cx, cy, R in t.get("circles") or []:          # ARGB fan halkası çerçeveleri
                CX, CY = ox + cx * s, oy + cy * s
                cv.create_oval(CX - R * s * 1.12, CY - R * s * 1.12, CX + R * s * 1.12, CY + R * s * 1.12,
                               outline=LINE, width=2, tags=(tag,))
                cv.create_oval(CX - R * s * 0.22, CY - R * s * 0.22, CX + R * s * 0.22, CY + R * s * 0.22,
                               fill=CARD2, outline="", tags=(tag,))
            r = max(1.5, dot_radius(t["pos"], t["box4"]) * s)     # pencere büyüdükçe noktalar da büyür
            dots = []
            for px, py in t["pos"]:
                X2, Y2 = ox + px * s, oy + py * s
                dots.append(cv.create_oval(X2 - r, Y2 - r, X2 + r, Y2 + r, fill="#000", outline="", tags=(tag,)))
            self.dots[t["id"]] = dots
            if self.editable:                 # seçim kutucuğu (sol üst) ve LED yerleşimi simgesi (sağ üst)
                c0 = self._chk_rect(X, Y)
                cv.create_rectangle(*c0, fill=ACC if sel else CARD2, outline=ACC_H if sel else LINE, tags=(tag,))
                if sel:
                    cv.create_text((c0[0] + c0[2]) / 2, (c0[1] + c0[3]) / 2, text="✓", fill="#ffffff",
                                   font=("Segoe UI Semibold", 9), tags=(tag,))
                if True:
                    g0 = self._gear_rect(X, Y, w * s)
                    cv.create_rectangle(*g0, fill=CARD2, outline=LINE, tags=(tag,))
                    cv.create_text((g0[0] + g0[2]) / 2, (g0[1] + g0[3]) / 2, text="⚙", fill=TXT,
                                   font=("Segoe UI Symbol", 9), tags=(tag,))
        if self.editable:
            self._draw_groups(s, ox, oy)
            self._draw_center(s, ox, oy)      # eksenler ve merkez cihazların ÖNÜNDE çizilir

    CHK = 15

    def _chk_rect(self, X, Y):
        return (X + 4, Y + 4, X + 4 + self.CHK, Y + 4 + self.CHK)

    def _gear_rect(self, X, Y, Wpx):
        return (X + Wpx - 4 - self.CHK, Y + 4, X + Wpx - 4, Y + 4 + self.CHK)

    def _draw_groups(self, s, ox, oy):
        """Grupları kesik çizgili çerçeveyle gösterir."""
        cv = self.canvas
        by_id = {t["id"]: t for t in self.scene}
        for g in getattr(self.app, "layout_groups", []):
            boxes = [by_id[m]["box4"] for m in g["members"] if m in by_id]
            if not boxes:
                continue
            x0 = min(b[0] for b in boxes) - 10
            y0 = min(b[1] for b in boxes) - 10
            x1 = max(b[0] + b[2] for b in boxes) + 10
            y1 = max(b[1] + b[3] for b in boxes) + 10
            cv.create_rectangle(ox + x0 * s, oy + y0 * s, ox + x1 * s, oy + y1 * s, outline=PINK, dash=(5, 4),
                                width=1)
            cv.create_text(ox + x0 * s + 4, oy + y1 * s + 3, text="▣ " + g["name"], anchor="nw", fill=PINK,
                           font=FONT_S)

    def _draw_grid(self, s, ox, oy):
        """Grafik kâğıdı gibi arka plan: her 50 birimde ince, her 250 birimde belirgin çizgi; merkez işaretli."""
        cv = self.canvas
        W, H = SCENE_W * s, SCENE_H * s
        cv.create_rectangle(ox, oy, ox + W, oy + H, fill=_mixhex(CANVAS_BG, "#000000", 0.2), outline=LINE)
        for k in range(0, int(SCENE_W) + 1, 50):
            x = ox + k * s
            cv.create_line(x, oy, x, oy + H, fill=GRID1 if k % 250 else GRID2)
        for k in range(0, int(SCENE_H) + 1, 50):
            y = oy + k * s
            cv.create_line(ox, y, ox + W, y, fill=GRID1 if k % 250 else GRID2)

    def _draw_center(self, s, ox, oy):
        cv = self.canvas
        W, H = SCENE_W * s, SCENE_H * s
        mx, my = getattr(self.app, "layout_center", (SCENE_W / 2, SCENE_H / 2))
        cx, cy = ox + mx * s, oy + my * s
        cv.create_line(cx, oy, cx, oy + H, fill=GRID3, dash=(6, 4), tags=("center",))
        cv.create_line(ox, cy, ox + W, cy, fill=GRID3, dash=(6, 4), tags=("center",))
        cv.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, outline=ACC_H, width=2, fill=CANVAS_BG, tags=("center",))
        cv.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=ACC_H, outline="", tags=("center",))
        cv.create_text(cx + 12, cy - 12, text="MERKEZ", anchor="sw", fill=ACC_H, font=FONT_S, tags=("center",))

    def _hit(self, ex, ey):
        s, ox, oy = self.geo
        sx, sy = (ex - ox) / s, (ey - oy) / s
        for idx in range(len(self.scene) - 1, -1, -1):
            x, y, w, h = self.scene[idx]["box4"]
            if x - 8 <= sx <= x + w + 8 and y - 8 <= sy <= y + h + 8:
                return idx
        return None

    def _press(self, e):
        s, ox, oy = self.geo
        mx, my = getattr(self.app, "layout_center", (SCENE_W / 2, SCENE_H / 2))
        if math.hypot(e.x - (ox + mx * s), e.y - (oy + my * s)) <= 12:      # merkez işaretini tut
            self.drag = [e.x, e.y, "center", 0.0, 0.0]
            return
        idx = self._hit(e.x, e.y)
        ctrl = bool(getattr(e, "state", 0) & 0x0004)
        multi = getattr(self.app, "layout_multi", set())
        if idx is None:
            self.drag = None
            if not ctrl:
                self.app._layout_select(set())
            self.key = None
            return
        zid = self.scene[idx]["id"]
        x, y, w, h = self.scene[idx]["box4"]
        X, Y = ox + x * s, oy + y * s
        c0, g0 = self._chk_rect(X, Y), self._gear_rect(X, Y, w * s)
        if c0[0] - 2 <= e.x <= c0[2] + 2 and c0[1] - 2 <= e.y <= c0[3] + 2:     # seçim kutucuğu
            self.drag = None
            self.app._layout_toggle(zid)
            return
        if g0[0] - 2 <= e.x <= g0[2] + 2 and g0[1] - 2 <= e.y <= g0[3] + 2:
            self.drag = None
            self.app._layout_select({zid})
            self.app._led_editor(zid)
            return
        if ctrl:                                     # Ctrl + tıklama: seçime ekle / çıkar
            self.drag = None
            self.app._layout_toggle(zid)
            return
        if zid in multi and len(multi) > 1:          # seçili gruptan birini tuttu: hepsi birlikte taşınır
            ids = [z for z in multi if any(t["id"] == z for t in self.scene)]
        else:
            ids = [zid]
            self.app._layout_select({zid})
        self.app.layout_sel = zid
        self.drag = [e.x, e.y, ids, 0.0, 0.0]
        self.key = None

    def _motion(self, e):
        if not self.drag:
            return
        dx, dy = e.x - self.drag[0], e.y - self.drag[1]
        self.drag[0], self.drag[1] = e.x, e.y
        self.drag[3] += dx
        self.drag[4] += dy
        if self.drag[2] == "center":
            self.canvas.move("center", dx, dy)
            return
        rev = {v: k for k, v in self.tags.items()}
        for zid in self.drag[2]:
            if zid in rev:
                self.canvas.move(rev[zid], dx, dy)

    def _release(self, e):
        if self.drag and self.drag[2] == "center":
            s, ox, oy = self.geo
            self.app._move_center((e.x - ox) / s, (e.y - oy) / s)
            self.drag = None
            return
        if self.drag and (abs(self.drag[3]) > 0 or abs(self.drag[4]) > 0):
            s = self.geo[0]
            self.app._move_boxes(self.drag[2], self.drag[3] / s, self.drag[4] / s)
        self.drag = None


class App:
    PAGES = (("preview", "💡  Önizleme"), ("settings", "🎨  Ayarlar"), ("devices", "🖥  Cihazlar"),
             ("layout", "🧭  Yerleşim"), ("fan", "🌀  Fan"), ("server", "🛰  Sunucu"), ("system", "⚙  Sistem"))

    def __init__(self, root):
        self.root = root
        self.s = load_settings()
        root.title("RGB Studio")
        root.configure(bg=BG)
        root.geometry("1400x900")
        root.minsize(980, 660)
        try:
            root.state("zoomed")
        except Exception:
            pass
        apply_window_icon(root, self.s.get("icon", ""))
        self.user_themes = [dict(t) for t in (self.s.get("user_themes") or [])]
        apply_theme(self._theme_colors(self.s.get("theme", "Mor")))
        root.configure(bg=BG)

        self.lock = threading.Lock()
        self.cmds = queue.Queue()
        self.uiq = queue.Queue()
        self.wake = threading.Event()          # mod/renk değişince ve bas vurunca motoru hemen uyandırır
        AUDIO.wake = self.wake
        self.running = True
        self._quitting = False

        # ---- motorla paylaşılan ayarlar (lock ile) ----
        self.sel = set(self.s.get("selected") or [])
        self.fans = set(self.s.get("fans") or [])
        self.color_order = dict(self.s.get("color_order") or {})
        self.zone_cfg = {k: dict(v) for k, v in (self.s.get("zone_cfg") or {}).items()}
        self.layout = {k: dict(v) for k, v in (self.s.get("layout") or {}).items()}
        self.layout_ver = 0
        lc = self.s.get("layout_center") or [SCENE_W / 2, SCENE_H / 2]
        self.layout_center = (float(lc[0]), float(lc[1]))      # Birleşik akışta merkez (sürüklenebilir)
        self.layout_groups = [dict(g) for g in (self.s.get("layout_groups") or [])]   # [{id, name, members, dir}]
        self.layout_multi = set()          # yerleşimde seçili cihazlar (Ctrl ile çoklu)
        self.led_probe = None              # (bölge, LED no): LED yerleşimi penceresinde yanıp gösterilen LED
        self.flow = self.s.get("flow") if self.s.get("flow") in FLOWS else FLOWS[0]
        self.direction = self.s.get("direction") if self.s.get("direction") in DIRECTIONS else "Soldan sağa"
        self.palette = [{"rgb": tuple(p["rgb"]), "on": bool(p.get("on", True))} for p in (self.s.get("palette") or [])]
        if not self.palette:
            self.palette = [{"rgb": tuple(self.s["c1"]), "on": True}, {"rgb": tuple(self.s["c2"]), "on": True}]
        self.params = SimpleNamespace(c1=self.palette[0]["rgb"], c2=self.palette[0]["rgb"], colors=[],
                                      speed=float(self.s["speed"]))
        self.brightness = self.s["brightness"] / 100
        by_name = {e.name: e for e in ALL_EFFECTS}
        self.effect_cls = by_name.get(self.s["effect"], RainbowWave)
        self.custom_modes = [dict(m) for m in (self.s.get("custom_modes") or [])]
        self.favorites = list(self.s.get("favorites") or [])
        self.mode_key = self.s.get("mode") or ("b:" + self.effect_cls.name)
        if self._mode_cls(self.mode_key) is None:
            self.mode_key = "b:" + self.effect_cls.name
        self.effect_cls = self._mode_cls(self.mode_key)
        au = self._mode_audio(self.mode_key)
        self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
        self.intensity = max(1, min(100, int(self.s.get("intensity", 100)))) / 100
        self.react_colors = [tuple(c) for c in (self.s.get("react_colors") or [])] or [(255, 0, 0), (0, 200, 255)]
        self.react_idx = 0
        self.lock_keys = dict(self.s.get("lock_keys") or {})
        self.lock_color = tuple(self.s.get("lock_color") or (0, 255, 140))
        self.dev_count = 0
        self.connected = False
        self.connected_at = 0.0
        self.orgb_user_stopped = False
        self.orgb_state = {"up": False, "procs": 0, "pid": None}
        self.conflicts = []            # açık olan çakışan ışık programları
        self._conf_key = None
        self._last_fans = []
        self.power = True
        kb = OLD_REACTIONS.get(self.s.get("react_kb"), self.s.get("react_kb"))
        ms = OLD_REACTIONS.get(self.s.get("react_ms"), self.s.get("react_ms"))
        self.react_kb = kb if kb in KB_REACTIONS else "Kapalı"
        self.react_ms = ms if ms in MOUSE_REACTIONS else "Kapalı"
        self.test = None
        self.tray = None
        self.zone_info = []
        self.preview = {}
        self.scene_ui = []
        self.instances = {}
        self.page = None
        self.layout_sel = None
        self._tickn = 0
        self._strip_last = {}
        self.fan_names = ()
        self.fan_rows = {}
        self._sync_palette(save=False)

        root.report_callback_exception = self._on_ui_error
        self._build_ui()
        threading.Thread(target=self._engine, daemon=True).start()
        root.after(60, self._tick)
        root.protocol("WM_DELETE_WINDOW", self._on_window_close)
        self._start_tray()
        if "--tray" in sys.argv and self.tray is not None:
            root.withdraw()
        threading.Thread(target=self._launcher, daemon=True).start()
        threading.Thread(target=self._conflict_watch, daemon=True).start()
        root.after(1500, self._check_deps)

    def _on_ui_error(self, exc, val, tb):
        """Arayüzdeki bir hata programı asla kapatmaz: kaydedilir, durum satırında gösterilir.
        Aynı hata art arda gelirse kaydı şişirmez: 30 sn'de bir, kaç kez tekrarlandığıyla yazılır."""
        try:
            import traceback
            try:
                text = "".join(traceback.format_exception(exc, val, tb, limit=30))
            except BaseException:             # ör. RecursionError: iz bile yazılamıyorsa kısa bilgi yaz
                text = f"{getattr(exc, '__name__', exc)}: {val}"
            seen = self.__dict__.setdefault("_err_seen", {})
            sig = text[-400:]
            now = time.time()
            last, count = seen.get(sig, (0.0, 0))
            if now - last < 30:
                seen[sig] = (last, count + 1)
                return
            if count:
                text += f"\n(bu hata önceki kayıttan sonra {count} kez daha tekrarlandı)"
            seen[sig] = (now, 0)
            try:
                path = write_log(text, "arayüz")
            except OSError:
                path = None
            try:
                self._set_status("Bir hata oldu, 'loglar' klasörüne kaydedildi" if path else "Bir hata oldu", "bad")
            except BaseException:
                pass
        except BaseException:
            pass

    # ================= Arayüz iskeleti =================
    def _build_ui(self):
        root = self.root
        root.configure(bg=BG)
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.configure("Vertical.TScrollbar", background=CARD2, troughcolor=BG, bordercolor=BG, arrowcolor=MUTED,
                     lightcolor=CARD2, darkcolor=CARD2)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        # kenar menü (☰ ile daralıp genişler)
        narrow = bool(self.s.get("sidebar_collapsed"))
        side = tk.Frame(root, bg=CARD, width=76 if narrow else 230)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        flat_button(side, "☰", self._toggle_sidebar, bg=CARD, hover=CARD2, fg=TXT, padx=12, pady=6).pack(
            anchor="center" if narrow else "w", padx=12, pady=(12, 0))
        try:
            self._side_icon = tk.PhotoImage(data=ICON_B64)
            tk.Label(side, image=self._side_icon, bg=CARD).pack(pady=(10 if narrow else 6, 6))
        except Exception:
            pass
        if not narrow:
            tk.Label(side, text="RGB Studio", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 16)).pack()
            tk.Label(side, text=f"sürüm {APP_VERSION}", bg=CARD, fg=MUTED, font=FONT_S).pack(pady=(0, 18))
        self.nav = {}
        for key, text in self.PAGES:
            label = text.split("  ", 1)[0] if narrow else text
            b = flat_button(side, label, lambda k=key: self._show_page(k), bg=CARD, hover=CARD2, fg=TXT,
                            padx=10 if narrow else 18, pady=10, anchor="center" if narrow else "w")
            b.pack(fill="x", padx=12 if not narrow else 8, pady=2)
            self.nav[key] = b
        self.power_btn = flat_button(side, "⏻" if narrow else "⏻  Işıklar açık", self._toggle_power, padx=10, pady=10)
        self.power_btn.pack(side="bottom", fill="x", padx=12 if not narrow else 8, pady=16)
        if not self.power:
            self.power_btn.base_bg = CARD2
            self.power_btn.configure(bg=CARD2, text="⏻" if narrow else "⏻  Işıklar kapalı")

        # sağ taraf
        main = tk.Frame(root, bg=BG)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)
        head = tk.Frame(main, bg=BG)
        head.grid(row=0, column=0, sticky="ew", padx=26, pady=(20, 0))
        head.columnconfigure(0, weight=1)
        self.page_title = tk.Label(head, text="", bg=BG, fg=TXT, font=FONT_T, anchor="w")
        self.page_title.grid(row=0, column=0, sticky="w")
        self.mode_badge = tk.Label(head, text="", bg=BG, fg=ACC_H, font=FONT_B, anchor="w")
        self.mode_badge.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.status = tk.Label(head, text="●  OpenRGB bekleniyor…", bg=CARD2, fg=MUTED, font=FONT, padx=14, pady=7)
        self.status.grid(row=0, column=1, rowspan=2, sticky="e")
        self.strip = tk.Canvas(main, height=4, bg=BG, highlightthickness=0)
        self.strip.grid(row=1, column=0, sticky="ew", padx=26, pady=(14, 0))
        self.strip_items = [self.strip.create_rectangle(0, 0, 0, 4, fill=ACC, outline="") for _ in range(60)]
        self.strip.bind("<Configure>", lambda e: self._layout_strip(e.width))
        box = tk.Frame(main, bg=BG)
        box.grid(row=2, column=0, sticky="nsew", padx=26, pady=18)
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.pages = {}
        for key, _ in self.PAGES:
            f = tk.Frame(box, bg=BG)
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = f
        self._build_preview_page(self.pages["preview"])
        self._build_settings_page(self.pages["settings"])
        self._build_devices_page(self.pages["devices"])
        self._build_layout_page(self.pages["layout"])
        self._build_fan_page(self.pages["fan"])
        self._build_server_page(self.pages["server"])
        self._build_system_page(self.pages["system"])
        root.bind_all("<MouseWheel>", self._on_wheel)
        self._show_page("preview")

    def _rebuild_ui(self):
        """Tema ya da menü değişince bütün arayüzü yeni renklerle yeniden kurar (motor çalışmaya devam eder)."""
        page = self.page or "preview"
        for w in list(self.root.winfo_children()):
            try:
                w.destroy()
            except Exception:
                pass
        self._strip_last, self.fan_names, self._fan_err_shown = {}, (), None
        self.fan_rows = {}
        self._build_ui()
        self._show_page(page)

    def _toggle_sidebar(self):
        self.s["sidebar_collapsed"] = not self.s.get("sidebar_collapsed")
        self.root.after(10, self._rebuild_ui)

    # ---- temalar ----
    def _theme_colors(self, name):
        if name in BUILTIN_THEMES:
            return BUILTIN_THEMES[name]
        t = next((t for t in self.user_themes if t["name"] == name), None)
        return t["colors"] if t else BUILTIN_THEMES["Mor"]

    def _apply_theme_name(self, name):
        apply_theme(self._theme_colors(name))
        self.s["theme"] = name
        save_settings(self.s)
        self.root.after(10, self._rebuild_ui)     # tıklanan düğme kendi komutu içinde silinmesin

    def _show_page(self, key):
        self.page = key
        self.pages[key].tkraise()
        for k, b in self.nav.items():
            b.base_bg = ACC if k == key else CARD
            b.configure(bg=b.base_bg)
        self.page_title.configure(text=dict(self.PAGES)[key].split("  ", 1)[-1])
        if key == "fan":
            FAN.start()
        elif key == "system":
            self._render_system()
        elif key == "server":
            self._update_server_page()
        self.preview_view.invalidate()
        self.layout_view.invalidate()

    def _on_wheel(self, e):
        w = e.widget
        while w is not None:
            if isinstance(w, ScrollFrame):
                if w.can_scroll():
                    w.canvas.yview_scroll(int(-e.delta / 120), "units")
                return
            if isinstance(w, tk.Listbox):
                return
            w = getattr(w, "master", None)

    def _layout_strip(self, width):
        k = len(self.strip_items)
        for i, it in enumerate(self.strip_items):
            self.strip.coords(it, width * i / k, 0, width * (i + 1) / k + 1, 4)

    def _set_status(self, text, state):
        self.status.configure(text="●  " + text, fg={"ok": GREEN, "wait": MUTED, "bad": PINK}[state])

    # ================= Önizleme sayfası =================
    def _build_preview_page(self, pg):
        pg.columnconfigure(1, weight=1)
        pg.rowconfigure(0, weight=1)
        mc, mi = make_card(pg, "Modlar")
        mc.grid(row=0, column=0, sticky="ns")
        mi.rowconfigure(0, weight=1)
        self.listbox = tk.Listbox(mi, width=28, bg=CARD, fg=TXT, font=FONT, bd=0, highlightthickness=0,
                                  selectbackground=ACC, selectforeground="#ffffff", activestyle="none",
                                  exportselection=False)
        sb = ttk.Scrollbar(mi, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.grid(row=0, column=0, sticky="ns")
        sb.grid(row=0, column=1, sticky="ns")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self._on_effect())
        tools = FlowFrame(mi)
        tools.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.fav_btn = flat_button(tools, "☆  Favori", self._toggle_favorite, bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        flat_button(tools, "＋  Yeni mod olarak kaydet", self._save_as_new_mode, bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        self.edit_btn = flat_button(tools, "✎  Düzenle", self._edit_mode, bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        self.del_btn = flat_button(tools, "🗑  Sil", self._delete_mode, bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        self.list_map = []
        self._sel_index = None
        self._fill_mode_list()

        pc, pi = make_card(pg, "Önizleme")
        pc.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        self.preview_view = SceneView(self, pi, editable=False)
        self.hint = tk.Label(pi, text="", bg=CARD, fg=PINK, font=FONT, anchor="w", justify="left")
        self.hint.pack(fill="x", pady=(8, 0))
        auto_wrap(self.hint, pi)

    # ---- mod anahtarları: "b:<hazır mod>" / "c:<kendi mod no>" ----
    def _custom(self, key):
        if key and key.startswith("c:"):
            return next((m for m in self.custom_modes if m["id"] == key[2:]), None)
        return None

    @staticmethod
    def _split_builtin(key):
        """'b:Ad|Bas' -> ('Ad', 'Bas');  'b:Ad' -> ('Ad', '')"""
        body = key[2:]
        name, _, var = body.partition("|")
        return name, var

    def _mode_cls(self, key):
        by_name = {e.name: e for e in ALL_EFFECTS}
        if key and key.startswith("b:"):
            name, var = self._split_builtin(key)
            cls = by_name.get(name)
            if var and (var not in FOCUS or not getattr(cls, "needs_audio", False)):
                return None
            return cls
        m = self._custom(key)
        return by_name.get(m["base"]) if m else None

    def _mode_name(self, key):
        m = self._custom(key)
        if m:
            return m["name"]
        if not key:
            return ""
        name, var = self._split_builtin(key)
        return f"{name} ({var.lower()})" if var else name

    def _mode_audio(self, key):
        """Şarkı modu ses ayarları: odak (Tümü/Bas/Tiz), duyarlılık, vuruş eşiği."""
        m = self._custom(key)
        if m:
            return {"focus": m.get("focus", "Tümü") if m.get("focus") in FOCUS else "Tümü",
                    "sens": float(m.get("sens", 1.0)), "thr": float(m.get("thr", 1.5))}
        var = self._split_builtin(key)[1] if key and key.startswith("b:") else ""
        return {"focus": var or "Tümü", "sens": 1.0, "thr": 1.5}

    def _mode_sections(self):
        fav = [k for k in self.favorites if self._mode_cls(k) is not None]
        light = ["b:" + e.name for e in sorted(EFFECTS, key=lambda e: tr_key(e.name))]
        mine = ["c:" + m["id"] for m in sorted(self.custom_modes, key=lambda m: tr_key(m["name"]))]
        music = ["b:" + e.name + suf for e in sorted(MUSIC_EFFECTS, key=lambda e: tr_key(e.name))
                 for suf in ("", "|Bas", "|Tiz")]          # her şarkı modunun bas ve tiz sürümü
        secs = []
        if fav:
            secs.append(("★  FAVORİLER", fav))
        secs.append(("IŞIK MODLARI", light))
        if mine:
            secs.append(("✦  MODLARIM", mine))
        secs.append(("♪  ŞARKI MODLARI", music))
        return secs

    def _fill_mode_list(self):
        """Listeyi yeniden doldurur; kaydırma konumu ve tıklanan satır yerinde kalır."""
        lb = self.listbox
        try:
            top = lb.yview()[0]
        except Exception:
            top = 0.0
        clicked = self._sel_index
        lb.delete(0, "end")
        self.list_map = []
        favs = set(self.favorites)
        for title, keys in self._mode_sections():
            if self.list_map:
                lb.insert("end", "")
                self.list_map.append(None)
            lb.insert("end", title)
            lb.itemconfigure("end", fg=MUTED, selectbackground=CARD, selectforeground=MUTED)
            self.list_map.append(None)
            for k in keys:
                active = k == self.mode_key
                text = ("  ▶  " if active else "      ") + self._mode_name(k) + ("   ★" if k in favs else "")
                lb.insert("end", text)
                if active:
                    lb.itemconfigure("end", fg=ACC_H)
                self.list_map.append(k)
        if clicked is None or clicked >= len(self.list_map) or self.list_map[clicked] != self.mode_key:
            clicked = self.list_map.index(self.mode_key) if self.mode_key in self.list_map else None
            if clicked is not None and self._sel_index is None:
                top = None                                  # ilk açılış: aktif mod görünsün
        self._sel_index = clicked
        lb.selection_clear(0, "end")
        if clicked is not None:
            lb.selection_set(clicked)
        if top is None and clicked is not None:
            lb.see(clicked)
        elif top is not None:
            lb.yview_moveto(top)
        self._update_mode_ui()

    def _update_mode_ui(self):
        cls = self._mode_cls(self.mode_key)
        mine = self._custom(self.mode_key) is not None
        icon = "♪" if getattr(cls, "needs_audio", False) else ("✦" if mine else "●")
        extra = f"   (temel: {cls.name})" if mine and cls else ""
        self.mode_badge.configure(text=f"{icon}  Aktif mod:  {self._mode_name(self.mode_key)}{extra}")
        fav = self.mode_key in self.favorites
        self.fav_btn.configure(text="★  Favoriden çıkar" if fav else "☆  Favori")
        for b in (self.edit_btn, self.del_btn):
            b.base_bg = CARD2 if mine else CARD
            b.configure(bg=b.base_bg, fg=TXT if mine else MUTED)
        self.fav_btn.master.schedule()

    def _on_effect(self):
        sel = self.listbox.curselection()
        if not sel or self.list_map[sel[0]] is None:
            self.listbox.selection_clear(0, "end")
            if self._sel_index is not None:
                self.listbox.selection_set(self._sel_index)
            return
        self._sel_index = sel[0]
        self._apply_mode(self.list_map[sel[0]])

    def _apply_mode(self, key):
        cls = self._mode_cls(key)
        if cls is None:
            return
        self.mode_key = key
        self.s["mode"] = key
        self.s["effect"] = cls.name
        m = self._custom(key)
        if m:                                   # kendi modun: kendi renkleri, hızı, parlaklığı ve yoğunluğu
            self.palette = [{"rgb": tuple(c["rgb"]), "on": bool(c.get("on", True))} for c in m["palette"]] or self.palette
            self._sync_palette()
            self._render_palette()
            self.speed_var.set(pct_from_speed(m.get("speed", 1.0)))
            self.intensity_var.set(int(m.get("intensity", 100)))
            if "brightness" in m:
                self.bright_var.set(int(m["brightness"]))
            self._on_sliders()
        au = self._mode_audio(key)
        with self.lock:
            self.effect_cls = cls
            self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
            self.instances = {}
        self._fill_mode_list()
        self.wake.set()

    def _next_mode(self):
        cur = self._mode_cls(self.mode_key)
        group = getattr(cur, "needs_audio", False)
        order = [k for _, keys in self._mode_sections()[1 if self.favorites else 0:] for k in keys]
        keys = [k for k in order if getattr(self._mode_cls(k), "needs_audio", False) == group]
        if not keys:
            return
        nxt = keys[(keys.index(self.mode_key) + 1) % len(keys)] if self.mode_key in keys else keys[0]
        self._sel_index = None
        self._apply_mode(nxt)

    def _toggle_favorite(self):
        if self.mode_key in self.favorites:
            self.favorites.remove(self.mode_key)
        else:
            self.favorites.append(self.mode_key)
        self.s["favorites"] = list(self.favorites)
        self._sel_index = None
        self._fill_mode_list()

    def _current_settings(self):
        return {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette],
                "speed": round(self.params.speed, 3), "intensity": int(round(self.intensity * 100)),
                "brightness": int(round(self.brightness * 100))}

    def _unique_mode_name(self, name, skip_id=None):
        names = {m["name"] for m in self.custom_modes if m["id"] != skip_id} | {e.name for e in ALL_EFFECTS}
        base, k = name, 2
        while name in names:
            name, k = f"{base} {k}", k + 1
        return name

    def _save_as_new_mode(self):
        """Seçili moddan yola çıkan yeni mod: kendi düzenleyicisinde renk, hız, parlaklık, yoğunluk (ve şarkı
        modunda bas/tiz, duyarlılık, hassasiyet) ayarlanıp kaydedilir."""
        cls = self._mode_cls(self.mode_key)
        if cls is None:
            return
        data = self._current_settings()
        data.update(self._mode_audio(self.mode_key))
        self._mode_editor(None, cls.name, f"{self._mode_name(self.mode_key)} (benim)", data)

    def _edit_mode(self):
        m = self._custom(self.mode_key)
        if not m:
            messagebox.showinfo("RGB Studio", "Hazır modlar değiştirilemez. Bu modu düzenlemek için önce "
                                              "'Yeni mod olarak kaydet' ile kendi modunu oluştur.")
            return
        data = {k: m[k] for k in ("palette", "speed", "intensity", "brightness", "focus", "sens", "thr") if k in m}
        data.setdefault("brightness", int(round(self.brightness * 100)))
        self._mode_editor(m, m["base"], m["name"], data)

    def _mode_editor(self, m, base, name, data):
        """Modun KENDİ ayarları: Ayarlar sayfasındaki değerlerden bağımsızdır."""
        cls = {e.name: e for e in ALL_EFFECTS}.get(base)
        music = bool(getattr(cls, "needs_audio", False))
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Modu düzenle" if m else "Yeni mod")
        win.transient(self.root)
        win.minsize(520, 0)
        tk.Label(win, text=("♪  " if music else "●  ") + f"Temel mod: {base}", bg=CARD, fg=MUTED, font=FONT,
                 anchor="w").pack(fill="x")
        tk.Label(win, text="Modun adı", bg=CARD, fg=TXT, font=FONT, anchor="w").pack(fill="x", pady=(10, 0))
        nvar = tk.StringVar(value=name)
        tk.Entry(win, textvariable=nvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT,
                 width=40).pack(fill="x", pady=(4, 12), ipady=6)

        tk.Label(win, text="RENK PALETİ  (⠿ ile sürükleyerek sırala)", bg=CARD, fg=MUTED, font=FONT_S,
                 anchor="w").pack(fill="x", pady=(0, 6))
        items = [{"rgb": tuple(c["rgb"]), "on": bool(c.get("on", True))} for c in data.get("palette") or []] or \
            [{"rgb": (139, 92, 246), "on": True}]
        pe = PaletteEditor(win, win, items)
        pe.pack(fill="x", pady=(0, 12))

        grid = tk.Frame(win, bg=CARD)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        info = tk.Label(win, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left", wraplength=480)
        vars_ = {}

        def row(r, key, label, val, lo, hi, fmt, text):
            v = tk.IntVar(value=int(val))
            vars_[key] = v
            tk.Label(grid, text=label, bg=CARD, fg=MUTED, font=FONT, width=11, anchor="w").grid(row=r, column=0,
                                                                                               sticky="w", pady=6)
            lbl = tk.Label(grid, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=7, anchor="e")

            def changed():
                lbl.configure(text=fmt(v.get()))
                info.configure(text=text)

            sc = ModernScale(grid, v, lo, hi, changed, length=260)
            sc.grid(row=r, column=1, sticky="ew", padx=10)
            sc.bind("<Enter>", lambda e: info.configure(text=text), add="+")
            lbl.grid(row=r, column=2, sticky="e")
            lbl.configure(text=fmt(v.get()))
            return sc

        pct = lambda x: f"%{x}"
        row(0, "speed", "Hız", pct_from_speed(data.get("speed", 1.0)), 1, 100, pct, SLIDER_INFO["speed"])
        row(1, "brightness", "Parlaklık", data.get("brightness", 100), 0, 100, pct, SLIDER_INFO["bright"])
        row(2, "intensity", "Yoğunluk", data.get("intensity", 100), 1, 100, pct, SLIDER_INFO["intensity"])
        focus = {"v": data.get("focus", "Tümü") if data.get("focus") in FOCUS else "Tümü"}
        if music:
            row(3, "sens", "Duyarlılık", int(round(float(data.get("sens", 1.0)) * 100)), 25, 300, pct,
                "Duyarlılık: sesin ışığa ne kadar güçlü yansıdığı. Sessiz çalan şarkıda artır, ışıklar hep tavanda "
                "kalıyorsa azalt. %100 = normal.")
            thr = float(data.get("thr", 1.5))
            k = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
            row(4, "thr", "Hassasiyet", len(THR_STEPS) - k, 1, len(THR_STEPS),
                lambda x: f"{x}/{len(THR_STEPS)}",
                "Hassasiyet: vuruşun ne kadar kolay yakalandığı. Yüksek değer küçük vuruşları da yakalar (daha çok "
                "yanıp söner), düşük değer yalnızca belirgin vuruşlarda tepki verir.")
            ff = tk.Frame(win, bg=CARD)
            ff.pack(fill="x", pady=(10, 0))
            tk.Label(ff, text="Tepki veren ses", bg=CARD, fg=MUTED, font=FONT, width=11, anchor="w").pack(side="left")
            fbtns = {}

            def set_focus(f):
                focus["v"] = f
                info.configure(text="Tümü: bütün ses.  Bas: davul ve bas (vuruşlar).  Tiz: zil, vokal ve "
                                    "yüksek sesler.")
                for k2, b in fbtns.items():
                    b.base_bg = ACC if k2 == f else CARD2
                    b.configure(bg=b.base_bg, fg="#ffffff" if k2 == f else TXT)

            for f in FOCUS:
                fbtns[f] = flat_button(ff, f, lambda f=f: set_focus(f), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
                fbtns[f].pack(side="left", padx=(8, 0))
            set_focus(focus["v"])
        info.pack(fill="x", pady=(10, 0))
        info.configure(text="Bu ayarlar sadece bu moda aittir; Ayarlar sayfasındaki değerleri değiştirmez.")

        def save():
            nm = str(nvar.get() or "").strip()
            if not nm:
                return
            out = {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in pe.items],
                   "speed": round(speed_from_pct(vars_["speed"].get()), 3),
                   "brightness": int(vars_["brightness"].get()), "intensity": int(vars_["intensity"].get())}
            if music:
                out.update({"focus": focus["v"], "sens": round(vars_["sens"].get() / 100, 2),
                            "thr": THR_STEPS[len(THR_STEPS) - int(vars_["thr"].get())]})
            win.destroy()
            if m:
                self._update_custom_mode(m["id"], nm, out)
            else:
                self._add_custom_mode(nm, base, out)

        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(16, 0))
        flat_button(btns, "Kaydet", save).pack(side="right")
        flat_button(btns, "Vazgeç", win.destroy, bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        win.grab_set()
        return win

    def _add_custom_mode(self, name, base, data=None):
        m = {"id": f"{int(time.time() * 1000):x}", "name": self._unique_mode_name(name), "base": base}
        m.update(data if isinstance(data, dict) else self._current_settings())
        self.custom_modes.append(m)
        self.s["custom_modes"] = self.custom_modes
        self._sel_index = None
        self._apply_mode("c:" + m["id"])
        return m

    def _update_custom_mode(self, mid, name, data):
        """data: modun yeni ayarları (dict), True = şu anki ayarlar, False/None = sadece ad."""
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        if name:
            m["name"] = self._unique_mode_name(name, skip_id=mid)
        if isinstance(data, dict):
            m.update(data)
        elif data:
            m.update(self._current_settings())
        self.s["custom_modes"] = self.custom_modes
        if self.mode_key == "c:" + mid and isinstance(data, dict):
            self._apply_mode(self.mode_key)          # aktif mod düzenlendiyse hemen uygula
        else:
            self._fill_mode_list()

    def _delete_mode(self):
        m = self._custom(self.mode_key)
        if not m:
            messagebox.showinfo("RGB Studio", "Sadece kendi oluşturduğun modlar silinebilir.")
            return
        if not messagebox.askyesno("RGB Studio", f"'{m['name']}' modu silinsin mi?"):
            return
        self._remove_custom_mode(m["id"])

    def _remove_custom_mode(self, mid):
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        self.custom_modes.remove(m)
        key = "c:" + mid
        if key in self.favorites:
            self.favorites.remove(key)
        self.s["custom_modes"], self.s["favorites"] = self.custom_modes, list(self.favorites)
        self._sel_index = None
        self._apply_mode("b:" + m["base"] if self.mode_key == key else self.mode_key)

    # ================= Ayarlar sayfası =================
    def _build_settings_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Renk paleti")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        lbl = tk.Label(ci, text="Tikli renkler efektlerde kullanılır. Renge tıklayarak değiştir, ✕ ile sil, "
                                "istediğin kadar renk ekle. Sırayı değiştirmek için rengi ⠿ tutamağından tutup "
                                "başka bir rengin üstüne sürükle.", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                       justify="left")
        lbl.pack(fill="x", pady=(0, 10))
        auto_wrap(lbl, ci)
        self.pal_editor = PaletteEditor(ci, self.root, self.palette, on_change=self._sync_palette)
        self.pal_editor.pack(fill="x")
        self.palette_flow = self.pal_editor.flow

        c, ci = make_card(inner, "Hız, parlaklık ve yoğunluk")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        ci.columnconfigure(1, weight=1)
        self.speed_var = tk.IntVar(value=pct_from_speed(self.params.speed))
        self.bright_var = tk.IntVar(value=int(round(self.brightness * 100)))
        self.intensity_var = tk.IntVar(value=int(round(self.intensity * 100)))
        self.speed_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.bright_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        self.intensity_lbl = tk.Label(ci, text="", bg=CARD, fg=ACC_H, font=FONT_B, width=6, anchor="e")
        for r, (key, name, var, lo, lbl2) in enumerate((("speed", "Hız", self.speed_var, 1, self.speed_lbl),
                                                        ("bright", "Parlaklık", self.bright_var, 0, self.bright_lbl),
                                                        ("intensity", "Yoğunluk", self.intensity_var, 1,
                                                         self.intensity_lbl))):
            tk.Label(ci, text=name, bg=CARD, fg=MUTED, font=FONT, width=10, anchor="w").grid(row=r, column=0, sticky="w", pady=8)
            sc = purple_scale(ci, var, lo, 100, 1, lambda k=key: self._on_sliders(src=k), length=200)
            sc.grid(row=r, column=1, sticky="ew", padx=10)
            sc.bind("<Enter>", lambda e, k=key: self._slider_info(k), add="+")
            lbl2.grid(row=r, column=2, sticky="e")
        self.slider_info_lbl = tk.Label(ci, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.slider_info_lbl.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        auto_wrap(self.slider_info_lbl, ci)
        self._slider_info("speed")
        self._on_sliders(apply=False)

        c, ci = make_card(inner, "Klavye ve fare tepkileri")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        self.react_btns = {}
        for key, label, options in (("kb", "Klavyede tuşa basınca", KB_REACTIONS), ("ms", "Fareyle tıklayınca", MOUSE_REACTIONS)):
            tk.Label(ci, text=label, bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
            fr = FlowFrame(ci)
            fr.pack(fill="x", pady=(6, 12))
            self.react_btns[key] = {}
            for o in options:
                self.react_btns[key][o] = flat_button(fr, o, lambda k=key, o=o: self._set_reaction(k, o), bg=CARD2,
                                                      hover=LINE, fg=TXT, padx=12, pady=5)
        tk.Label(ci, text="Tepki renkleri ('Renk değiştir' sırayla bunlara geçer; tuş dalgası da bu renkte olur)",
                 bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left").pack(fill="x")
        self.react_items = [{"rgb": tuple(c), "on": True} for c in self.react_colors]
        self.react_editor = PaletteEditor(ci, self.root, self.react_items, on_change=self._react_changed, tick=False,
                                          add_text="＋  Renk", title="Tepki rengi")
        self.react_editor.pack(fill="x", pady=(6, 12))
        self.react_flow = self.react_editor.flow
        info = tk.Label(ci, text="Tuş ışığı (dalga): basılan tuştan bir ışık dalgası çıkar ve Yerleşim sayfasındaki "
                                 "gerçek mesafelere göre kasa fanlarına, fareye, bütün cihazlara yayılır.  "
                                 "Tuş ışığı (sadece tuş): yalnızca basılan tuş / tıklanan fare düğmesi yanıp söner.  "
                                 "Tuş ışığı (tüm fare): tıklayınca farenin bütün ışıkları yanıp söner.",
                        bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        info.pack(fill="x")
        auto_wrap(info, ci)
        self.react_hint = tk.Label(ci, text="", bg=CARD, fg=PINK, font=FONT, anchor="w")
        self.react_hint.pack(fill="x", pady=(6, 0))
        self._paint_reactions()

        c, ci = make_card(inner, "Kilit tuşları (klavye)")
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        tk.Label(ci, text="Açıkken o tuş seçtiğin renkte yanık kalsın:", bg=CARD, fg=MUTED, font=FONT,
                 anchor="w").pack(fill="x", pady=(0, 6))
        lf = FlowFrame(ci)
        lf.pack(fill="x")
        self.lock_vars = {}
        for key, text in (("caps", "Caps Lock"), ("num", "Num Lock"), ("scroll", "Scroll Lock")):
            v = tk.BooleanVar(value=bool(self.lock_keys.get(key)))
            self.lock_vars[key] = v
            kt = tk.Frame(lf, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
            purple_check(kt, v, lambda k=key: self._set_lock(k), text, bg=CARD2).pack(side="left")
        tile = tk.Frame(lf, bg=CARD2, padx=12, pady=6, highlightthickness=2, highlightbackground=CARD2)
        tk.Label(tile, text="Renk", bg=CARD2, fg=TXT, font=FONT).pack(side="left", padx=(0, 8))
        self.lock_btn = tk.Button(tile, text="", bg=to_hex(self.lock_color), activebackground=to_hex(self.lock_color),
                                  width=4, relief="flat", bd=0, cursor="hand2", command=self._pick_lock_color)
        self.lock_btn.pack(side="left", ipady=6)

    # ---- palet ----
    def _render_palette(self):
        self.pal_editor.set_items(self.palette)

    def _palette_move(self, src, dst):
        self.pal_editor.set_items(self.palette)
        self.pal_editor.move(src, dst)

    def _sync_palette(self, save=True):
        if not self.palette:
            self.palette = [{"rgb": (139, 92, 246), "on": True}]
        if not any(p["on"] for p in self.palette):
            self.palette[0]["on"] = True
        on = [tuple(p["rgb"]) for p in self.palette if p["on"]]
        with self.lock:
            self.params.colors = list(on)
            self.params.c1 = on[0]
            self.params.c2 = on[1] if len(on) > 1 else on[0]
        if save:
            self.s["palette"] = [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette]
        self.wake.set()

    def _palette_toggle(self, i, on):
        if i >= len(self.palette):
            return
        self.palette[i]["on"] = on
        forced = not any(p["on"] for p in self.palette)
        self._sync_palette()
        if forced:
            self._render_palette()

    def _palette_pick(self, i):
        res = pick_color(self.root, self.palette[i]["rgb"], "Rengi değiştir")
        if res:
            self.palette[i]["rgb"] = tuple(res)
            self._sync_palette()
            self._render_palette()

    def _palette_add(self):
        res = pick_color(self.root, (139, 92, 246), "Yeni renk")
        if res:
            self.palette.append({"rgb": tuple(res), "on": True})
            self._sync_palette()
            self._render_palette()

    def _palette_remove(self, i):
        if len(self.palette) > 1 and i < len(self.palette):
            del self.palette[i]
            self._sync_palette()
            self._render_palette()

    # ---- tepki renkleri ve kilit tuşları ----
    def _render_react_colors(self):
        self.react_items[:] = [{"rgb": tuple(c), "on": True} for c in self.react_colors]
        self.react_editor.set_items(self.react_items)

    def _react_changed(self):
        """Düzenleyicide (ekle / sil / değiştir / sürükle) değişince tepki renklerini güncelle."""
        with self.lock:
            self.react_colors = [tuple(p["rgb"]) for p in self.react_items]
        self.s["react_colors"] = [list(c) for c in self.react_colors]

    def _react_move(self, src, dst):
        self.react_editor.move(src, dst)

    def _save_react_colors(self):
        with self.lock:
            self.react_colors = [tuple(c) for c in self.react_colors]
        self.s["react_colors"] = [list(c) for c in self.react_colors]
        self._render_react_colors()

    def _react_pick(self, i):
        res = pick_color(self.root, self.react_colors[i], "Tepki rengi")
        if res:
            self.react_colors[i] = tuple(res)
            self._save_react_colors()

    def _react_add(self):
        res = pick_color(self.root, (255, 255, 255), "Yeni tepki rengi")
        if res:
            self.react_colors.append(tuple(res))
            self._save_react_colors()

    def _react_remove(self, i):
        if len(self.react_colors) > 1 and i < len(self.react_colors):
            del self.react_colors[i]
            self._save_react_colors()

    def _set_lock(self, key):
        with self.lock:
            self.lock_keys[key] = bool(self.lock_vars[key].get())
        self.s["lock_keys"] = dict(self.lock_keys)
        self.wake.set()

    def _pick_lock_color(self):
        res = pick_color(self.root, self.lock_color, "Kilit tuşu rengi")
        if res:
            with self.lock:
                self.lock_color = tuple(res)
            self.s["lock_color"] = list(res)
            self.lock_btn.configure(bg=to_hex(res), activebackground=to_hex(res))

    # ---- hız / parlaklık / yoğunluk / akış / tepkiler ----
    def _slider_info(self, key):
        self.slider_info_lbl.configure(text=SLIDER_INFO[key])

    def _on_sliders(self, apply=True, src=None):
        if src:
            self._slider_info(src)
        sp, br, it = int(self.speed_var.get()), int(self.bright_var.get()), int(self.intensity_var.get())
        self.speed_lbl.configure(text=f"%{sp}")
        self.bright_lbl.configure(text=f"%{br}")
        self.intensity_lbl.configure(text=f"%{it}")
        if apply:
            with self.lock:
                self.params.speed = speed_from_pct(sp)
                self.brightness = br / 100
                self.intensity = max(1, it) / 100
            self.s["intensity"] = it
            self.wake.set()

    def _set_flow(self, f):
        with self.lock:
            self.flow = f
            self.instances = {}
        self.s["flow"] = f
        self._paint_flow()
        self.wake.set()

    def _group_of(self, zid):
        return next((g for g in self.layout_groups if zid in g["members"]), None)

    def _effective_dir(self, zid):
        g = self._group_of(zid)
        d = (g.get("dir") if g else (self.layout.get(zid) or {}).get("dir"))
        return d if d in DIRECTIONS else self.direction

    def _set_direction(self, d):
        sel = [z for z in self.layout_multi if z in self.layout]
        with self.lock:
            if sel:                      # seçili cihazlar (ya da grupları) kendi yönünü alır
                for zid in sel:
                    g = self._group_of(zid)
                    if g:
                        g["dir"] = d
                    else:
                        self.layout[zid]["dir"] = d
                self.layout_ver += 1
            else:
                self.direction = d
            self.instances = {}
        if sel:
            self.s["layout"], self.s["layout_groups"] = self.layout, self.layout_groups
            self._render_groups()
        else:
            self.s["direction"] = d
        self._paint_flow()
        self.wake.set()

    def _clear_dir_override(self):
        with self.lock:
            for zid in self.layout_multi:
                g = self._group_of(zid)
                if g:
                    g.pop("dir", None)
                if zid in self.layout:
                    self.layout[zid].pop("dir", None)
            self.layout_ver += 1
            self.instances = {}
        self.s["layout"], self.s["layout_groups"] = self.layout, self.layout_groups
        self._render_groups()
        self._paint_flow()
        self.wake.set()

    def _paint_flow(self):
        for f, b in self.flow_btns.items():
            b.base_bg = ACC if f == self.flow else CARD2
            b.configure(bg=b.base_bg)
        sel = [z for z in self.layout_multi if z in self.layout]
        dirs = {self._effective_dir(z) for z in sel} if sel else {self.direction}
        cur = next(iter(dirs)) if len(dirs) == 1 else None
        for d, b in self.dir_btns.items():
            b.base_bg = ACC if d == cur else CARD2
            b.configure(bg=b.base_bg)
        if hasattr(self, "dir_title"):
            if sel:
                txt = f"Başlangıç ve yön  —  seçili {len(sel)} cihaz" + ("" if cur else "  (farklı yönler)")
                if self.flow == "Birleşik":
                    txt += "\nBirleşik akışta bütün cihazlar tek şerittir; cihaz yönleri 'Ayrı ayrı'da geçerli."
            else:
                txt = "Başlangıç ve yön  —  bütün cihazlar"
            self.dir_title.configure(text=txt, fg=ACC_H if sel else MUTED)
            overridden = any((self.layout.get(z) or {}).get("dir") or (self._group_of(z) or {}).get("dir")
                             for z in sel)
            if overridden:
                self.dir_reset_btn.pack(anchor="w", pady=(0, 10), before=self.flow_info_lbl)
            else:
                self.dir_reset_btn.pack_forget()

    def _set_reaction(self, key, option):
        with self.lock:
            if key == "kb":
                self.react_kb = option
            else:
                self.react_ms = option
        self.s["react_kb" if key == "kb" else "react_ms"] = option
        self._paint_reactions()

    def _paint_reactions(self):
        current = {"kb": self.react_kb, "ms": self.react_ms}
        for key, btns in self.react_btns.items():
            for o, b in btns.items():
                b.base_bg = ACC if o == current[key] else CARD2
                b.configure(bg=b.base_bg)

    def _toggle_power(self):
        with self.lock:
            self.power = not self.power
            on = self.power
        self.power_btn.base_bg = ACC if on else CARD2
        narrow = bool(self.s.get("sidebar_collapsed"))
        self.power_btn.configure(text="⏻" if narrow else ("⏻  Işıklar açık" if on else "⏻  Işıklar kapalı"),
                                 bg=self.power_btn.base_bg)
        self.wake.set()

    # ================= Cihazlar sayfası =================
    def _build_devices_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        self.dev_inner = sf.inner
        self.dev_inner.columnconfigure(0, weight=1)
        self._render_devices()

    def _render_devices(self):
        for w in self.dev_inner.winfo_children():
            w.destroy()
        if not self.zone_info:
            tk.Label(self.dev_inner, text="Cihaz yok. OpenRGB açılıyor olabilir; birkaç saniye bekle.",
                     bg=BG, fg=MUTED, font=FONT).grid(row=0, column=0, sticky="w", pady=8)
            return
        hidden = set(self.s.get("hidden_zones") or [])
        shown = [z for z in self.zone_info if z["zid"] not in hidden]
        hid = sorted([z for z in self.zone_info if z["zid"] in hidden],
                     key=lambda z: (tr_key(z["title"]), tr_key(z["zone"])))
        r = 0
        for group in sorted({z["group"] for z in shown}, key=tr_key):
            zones = sorted([z for z in shown if z["group"] == group],
                           key=lambda z: (tr_key(z["title"]), tr_key(z["zone"])))
            head = tk.Frame(self.dev_inner, bg=BG)
            head.grid(row=r, column=0, sticky="ew", pady=(10 if r else 0, 6))
            head.columnconfigure(0, weight=1)
            tk.Label(head, text=group.upper(), bg=BG, fg=MUTED, font=FONT_S, anchor="w").grid(row=0, column=0, sticky="w")
            ids = [z["zid"] for z in zones]
            flat_button(head, "Tümünü seç", lambda ids=ids: self._select_many(ids, True), bg=CARD2, hover=LINE,
                        fg=TXT, padx=10, pady=3).grid(row=0, column=1, padx=4)
            flat_button(head, "Hiçbiri", lambda ids=ids: self._select_many(ids, False), bg=CARD2, hover=LINE,
                        fg=TXT, padx=10, pady=3).grid(row=0, column=2)
            r += 1
            for z in zones:
                self._device_row(r, z)
                r += 1
        # gizlenen cihazlar: Fan sayfasındaki gibi açılır / kapanır panel
        open_ = getattr(self, "dev_hidden_open", False)
        flat_button(self.dev_inner, f"{'▾' if open_ else '▸'}  Gizli cihazlar ({len(hid)})",
                    self._toggle_dev_hidden, bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=6,
                    anchor="w").grid(row=r, column=0, sticky="ew", pady=(12, 0))
        r += 1
        if open_:
            if not hid:
                tk.Label(self.dev_inner, text="Gizli cihaz yok.", bg=BG, fg=MUTED, font=FONT,
                         anchor="w").grid(row=r, column=0, sticky="w", pady=(6, 0))
            for z in hid:
                self._device_row(r, z, hidden=True)
                r += 1

    def _toggle_dev_hidden(self):
        self.dev_hidden_open = not getattr(self, "dev_hidden_open", False)
        self._render_devices()

    def _hide_zone(self, zid, hide):
        """Cihazı listeden gizler / geri getirir. Sadece görünüm: ışığı açık/kapalı durumu değişmez."""
        lst = [x for x in (self.s.get("hidden_zones") or []) if x != zid]
        if hide:
            lst.append(zid)
        self.s["hidden_zones"] = lst
        self._render_devices()

    def _device_row(self, r, z, hidden=False):
        zid = z["zid"]
        row = tk.Frame(self.dev_inner, bg=CARD2, padx=14, pady=8 if hidden else 9)
        row.grid(row=r, column=0, sticky="ew", pady=3)
        if hidden:                         # gizliler: sade satır + Göster (Fan sayfasıyla aynı)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=f"{z['title']}  ›  {z['zone']}", bg=CARD2, fg=MUTED, font=FONT_B,
                     anchor="w").grid(row=0, column=0, sticky="w")
            tk.Label(row, text=f"{z['n']} LED", bg=CARD2, fg=MUTED, font=FONT, anchor="e").grid(
                row=0, column=1, sticky="e", padx=10)
            flat_button(row, "👁  Göster", lambda: self._hide_zone(zid, False), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=2)
            return
        row.columnconfigure(2, weight=1)
        var = tk.BooleanVar(value=zid in self.sel)
        purple_check(row, var, lambda: self._toggle_zone(zid, var.get()), bg=CARD2).grid(row=0, column=0, rowspan=2)
        title = ("🌀  " if zid in self.fans else "") + z["title"]
        tk.Label(row, text=title, bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=1, sticky="w", padx=(6, 12))
        sub = tk.Label(row, text=f"{z['dev']}  ›  {z['zone']}", bg=CARD2, fg=MUTED, font=FONT, anchor="w", justify="left")
        sub.grid(row=1, column=1, columnspan=2, sticky="w", padx=(6, 12))
        row.bind("<Configure>", lambda e, l=sub: l.configure(wraplength=max(150, e.width - 330)), add="+")
        zc = self.zone_cfg.get(zid, {})
        nled = f"{z['n']} LED" if z["n"] else "LED yok"
        if zc.get("vleds") and zc["vleds"] != z["n"] and not (z["hi"] > z["lo"]):
            nled += f" (görünen {zc['vleds']})"
        parts = [nled, f"Renk: {self.color_order.get(zid, 'RGB')}"]
        if (zc.get("fan") or {}).get("on"):
            parts.append(f"{zc['fan'].get('count', 3)} fan halkası")
        b = zc.get("bright", 100)
        if b != 100:
            parts.append(f"Parlaklık %{b}")
        tk.Label(row, text="  ·  ".join(parts), bg=CARD2, fg=ACC_H if zid in self.fans else MUTED, font=FONT,
                 anchor="e").grid(row=0, column=3, rowspan=2, sticky="e", padx=12)
        flat_button(row, "Ayarla", lambda z=z: self._zone_dialog(z), bg=LINE, hover=ACC, fg=TXT, padx=14,
                    pady=4).grid(row=0, column=4, rowspan=2)
        flat_button(row, "Gizle", lambda: self._hide_zone(zid, True), bg=CARD2, hover=LINE, fg=MUTED, padx=10,
                    pady=4).grid(row=0, column=5, rowspan=2, padx=(6, 0))

    def _toggle_zone(self, zid, on):
        with self.lock:
            (self.sel.add if on else self.sel.discard)(zid)
        self.wake.set()

    def _select_many(self, ids, on):
        with self.lock:
            for zid in ids:
                (self.sel.add if on else self.sel.discard)(zid)
        self._render_devices()
        self.wake.set()

    def _on_devices(self, info):
        known = set(self.s.get("known") or [])
        with self.lock:
            for z in info:
                zid = z["zid"]
                if zid not in known:                 # yeni cihaz (RAM, ekran kartı vb.) -> otomatik aktif
                    self.sel.add(zid)
                    if z["fan_ok"] and z["fan_hint"]:
                        self.fans.add(zid)
                    known.add(zid)
            ok_ids = {z["zid"] for z in info if z["fan_ok"]}
            all_ids = {z["zid"] for z in info}
            self.fans = {f for f in self.fans if f in ok_ids or f not in all_ids}
            self.zone_info = info
        self.s["known"] = sorted(known)
        self._render_devices()

    def _zone_dialog(self, z):
        zid = z["zid"]
        orig_n = z["n"]
        resizable = z["hi"] > z["lo"]
        start_leds = orig_n or AUTO_FAN_LEDS
        if resizable and orig_n < TEST_LEDS:
            self.cmds.put(("resize", zid, min(TEST_LEDS, z["hi"])))
        with self.lock:
            self.test = {"zid": zid, "leds": start_leds}
            orig_cfg = json.loads(json.dumps(self.zone_cfg.get(zid, {})))
        self.wake.set()

        win = tk.Toplevel(self.root, bg=CARD)
        win.title("Bölge ayarı")
        win.transient(self.root)
        win.geometry("660x720")
        win.minsize(520, 420)
        win.rowconfigure(0, weight=1)
        win.columnconfigure(0, weight=1)
        sf = ScrollFrame(win, bg=CARD)
        sf.grid(row=0, column=0, sticky="nsew", padx=(24, 8), pady=(18, 0))
        body = sf.inner

        def head(text):
            tk.Label(body, text=text, bg=CARD, fg=MUTED, font=FONT_S, anchor="w").pack(fill="x", pady=(14, 4))

        def note(text):
            lbl = tk.Label(body, text=text, bg=CARD, fg=TXT, font=FONT, justify="left", anchor="w")
            lbl.pack(fill="x", pady=(0, 6))
            auto_wrap(lbl, body, 30)

        tk.Label(body, text=f"{z['title']}  ›  {z['zone']}", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 14),
                 anchor="w").pack(fill="x")
        tk.Label(body, text=z["dev"], bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")

        fan_var = tk.BooleanVar(value=zid in self.fans)
        if z["fan_ok"]:
            purple_check(body, fan_var, None, "Bu girişe fan bağlı").pack(anchor="w", pady=(12, 4))
        rev_var = tk.BooleanVar(value=self.layout.get(zid, {}).get("rev", False))
        purple_check(body, rev_var, None, "Işık yönünü ters çevir").pack(anchor="w", pady=(4, 0))

        head("RENK SIRASI")
        note("Şu an bu bölge KIRMIZI yanıyor olmalı. Mavi/yeşil görüyorsan kırmızı yanana kadar seç.")
        order_row = FlowFrame(body)
        order_row.pack(fill="x")
        orig_order = self.color_order.get(zid, "RGB")
        buttons = {}

        def set_order(o):
            with self.lock:
                if o == "RGB":
                    self.color_order.pop(zid, None)
                else:
                    self.color_order[zid] = o
            for k, b in buttons.items():
                b.base_bg = ACC if k == o else CARD2
                b.configure(bg=b.base_bg)
            self.wake.set()

        for o in ORDERS:
            buttons[o] = flat_button(order_row, o, lambda o=o: set_order(o), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=6)
        set_order(orig_order)

        def slider(var, lo, hi, on_change, fmt="{}"):
            row = tk.Frame(body, bg=CARD)
            row.pack(fill="x")
            row.columnconfigure(0, weight=1)
            lbl = tk.Label(row, text=fmt.format(var.get()), bg=CARD, fg=ACC_H, font=FONT_B, width=12)

            def changed():
                lbl.configure(text=fmt.format(var.get()))
                on_change()

            sc = purple_scale(row, var, lo, hi, 1, changed, length=300)
            sc.grid(row=0, column=0, sticky="ew")
            lbl.grid(row=0, column=1, padx=8)
            sc.value_lbl = lbl
            return sc

        head("BU BÖLGENİN PARLAKLIĞI")
        bvar = tk.IntVar(value=self.zone_cfg.get(zid, {}).get("bright", 100))
        slider(bvar, 0, 100, lambda: None, "%{}")

        # ---- LED sayısı ----
        leds = tk.IntVar(value=start_leds)
        vleds = tk.IntVar(value=int(self.zone_cfg.get(zid, {}).get("vleds") or orig_n or 1))
        if resizable:
            head("LED SAYISI")
            note("Kaydırıcıyı son fanın son LED'i de kırmızı yanana kadar çek. Fazlası zarar vermez.")

            def on_leds():
                with self.lock:
                    if self.test:
                        self.test["leds"] = int(leds.get())
                self.wake.set()

            slider(leds, 1, min(TEST_LEDS, z["hi"]), lambda: (on_leds(), fan_refresh()))
        elif not z["mat"]:
            head("LED SAYISI (GÖRÜNEN)")
            note(f"Bu bölgenin LED sayısı donanımda sabit ({orig_n}). Buradaki sayı, efektin kaç LED üzerinden "
                 "hesaplanacağını ve önizlemede kaç nokta görüneceğini belirler. Tek renkli 12V girişlerde "
                 "(LED_C) fan halkası çizmek için kullanışlıdır.")
            slider(vleds, 1, 120, lambda: (self._zone_live(zid, vleds=int(vleds.get())), fan_refresh()))

        # ---- ARGB fan halkası ----
        fan_cfg = dict(self.zone_cfg.get(zid, {}).get("fan") or {})
        fan_cfg.setdefault("on", False)
        fan_cfg.setdefault("count", 3)
        fan_cfg.setdefault("ring", FAN_RINGS[0])
        fan_cfg.setdefault("inner", 0.4)
        fan_cfg.setdefault("start", -90)
        fan_cfg.setdefault("cw", True)
        fan_cfg.setdefault("order", "Sıralı")
        fan_cfg.setdefault("first", "İç")
        fan_ui = {}

        def total_leds():
            if resizable:
                return max(1, int(leds.get()))
            return max(1, int(vleds.get()) if not z["mat"] else orig_n)

        def fan_refresh():
            """Halka türüne göre iç halka ayarını aç/kapat; aralığı fan başına LED sayısına göre güncelle."""
            sc = fan_ui.get("inner_sc")
            if sc is None:
                return
            per = max(2, total_leds() // max(1, int(fan_ui["cnt"].get())))
            both = fan_cfg.get("ring") == "İç + dış"
            sc.set_range(1, per - 1)
            sc.set_enabled(both)
            v = int(fan_ui["inner"].get())
            sc.value_lbl.configure(text=f"{v} / {per} LED" if both else "—", fg=ACC_H if both else MUTED)
            fan_ui["inner_lbl"].configure(fg=MUTED if both else LINE)
            for key in ("order", "first"):
                fan_ui[key + "_lbl"].configure(fg=MUTED if both else LINE)
                for val, b in fan_ui[key + "_btns"].items():
                    sel = fan_cfg.get(key) == val
                    b.base_bg = (ACC if sel else CARD2) if both else CARD
                    b.configure(bg=b.base_bg, state="normal" if both else "disabled",
                                fg="#ffffff" if (sel and both) else (TXT if both else LINE))

        if z["fan_ok"] and not z["mat"]:
            head("ARGB FAN ŞEKLİ")
            note("Açıkken bu girişin LED'leri düz şerit yerine fan halkaları olarak yerleşir (Önizleme ve "
                 "Yerleşim'de yuvarlak görünür). Efektler halkaların gerçek konumuna göre akar.")
            on_var = tk.BooleanVar(value=fan_cfg["on"])
            cnt = tk.IntVar(value=int(fan_cfg["count"]))
            per0 = max(2, total_leds() // max(1, int(fan_cfg["count"])))
            inner = tk.IntVar(value=int(fan_cfg.get("inner_leds") or
                                        max(1, min(per0 - 1, round(per0 * float(fan_cfg["inner"]))))))
            ang = tk.IntVar(value=int(float(fan_cfg["start"]) + 90) % 360)
            fan_ui.update(cnt=cnt, inner=inner)

            def push():
                per = max(2, total_leds() // max(1, int(cnt.get())))
                k = max(1, min(per - 1, int(inner.get())))
                fan_cfg.update({"on": bool(on_var.get()), "count": int(cnt.get()), "inner_leds": k,
                                "order": fan_cfg.get("order", "Sıralı"), "first": fan_cfg.get("first", "İç"),
                                "inner": round(k / per, 3), "start": int(ang.get()) - 90})
                self._zone_live(zid, fan=dict(fan_cfg))
                fan_refresh()

            purple_check(body, on_var, push, "ARGB fan halkası olarak göster").pack(anchor="w", pady=(2, 8))
            tk.Label(body, text="Fan sayısı", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
            slider(cnt, 1, 8, push)
            tk.Label(body, text="LED'lerin konumu", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x", pady=(8, 2))
            ring_row = FlowFrame(body)
            ring_row.pack(fill="x")
            ring_btns = {}

            def set_ring(r):
                fan_cfg["ring"] = r
                for k, b in ring_btns.items():
                    b.base_bg = ACC if k == r else CARD2
                    b.configure(bg=b.base_bg)
                push()

            for r in sorted(FAN_RINGS, key=tr_key):
                ring_btns[r] = flat_button(ring_row, r, lambda r=r: set_ring(r), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
            fan_ui["inner_lbl"] = tk.Label(body, text="İç halkadaki LED sayısı (fan başına, sadece 'İç + dış' "
                                                      "seçiliyken)", bg=CARD, fg=MUTED, font=FONT, anchor="w")
            fan_ui["inner_lbl"].pack(fill="x", pady=(8, 2))
            fan_ui["inner_sc"] = slider(inner, 1, max(1, per0 - 1), push, "{}")

            def choice_row(key, title, values, hint):
                fan_ui[key + "_lbl"] = tk.Label(body, text=title, bg=CARD, fg=MUTED, font=FONT, anchor="w")
                fan_ui[key + "_lbl"].pack(fill="x", pady=(8, 2))
                row_ = FlowFrame(body)
                row_.pack(fill="x")
                fan_ui[key + "_btns"] = {}

                def pick(v, key=key):
                    fan_cfg[key] = v
                    push()

                for v in values:
                    fan_ui[key + "_btns"][v] = flat_button(row_, v + hint.get(v, ""), lambda v=v: pick(v), bg=CARD2,
                                                           hover=LINE, fg=TXT, padx=12, pady=5)

            choice_row("order", "İç ve dış halkadaki LED sırası (sadece 'İç + dış' seçiliyken)", ("Sıralı", "Ardışık"),
                       {"Sıralı": "  (önce bir halka, sonra öteki)", "Ardışık": "  (1-3-5 bir halka, 2-4-6 öteki)"})
            choice_row("first", "İlk LED hangi halkada", ("İç", "Dış"), {"İç": " halka", "Dış": " halka"})
            tk.Label(body, text="İlk LED'in yeri (0° = üst, saat yönünde)", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").pack(fill="x", pady=(8, 2))
            slider(ang, 0, 359, push, "{}°")
            tk.Label(body, text="LED sırası", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x", pady=(8, 2))
            dir_row = FlowFrame(body)
            dir_row.pack(fill="x")
            cw_btns = {}

            def set_cw(v):
                fan_cfg["cw"] = v
                for k, b in cw_btns.items():
                    b.base_bg = ACC if k == v else CARD2
                    b.configure(bg=b.base_bg)
                push()

            for v, text in ((True, "Saat yönünde"), (False, "Saat yönünün tersine")):
                cw_btns[v] = flat_button(dir_row, text, lambda v=v: set_cw(v), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
            for k, b in ring_btns.items():
                b.base_bg = ACC if k == fan_cfg["ring"] else CARD2
                b.configure(bg=b.base_bg)
            for k, b in cw_btns.items():
                b.base_bg = ACC if k == fan_cfg["cw"] else CARD2
                b.configure(bg=b.base_bg)
            fan_refresh()

        def commit():
            """Ayarları kaydeder (pencere açık kalır); Vazgeç artık bu noktaya döner."""
            nonlocal orig_cfg, orig_order, orig_n
            with self.lock:
                if z["fan_ok"]:
                    (self.fans.add if fan_var.get() else self.fans.discard)(zid)
                cfg = self.zone_cfg.setdefault(zid, {})
                cfg["bright"] = int(bvar.get())
                if not resizable and not z["mat"]:
                    cfg["vleds"] = int(vleds.get())
                if zid in self.layout:
                    self.layout[zid]["rev"] = bool(rev_var.get())
                self.layout_ver += 1
                orig_cfg = json.loads(json.dumps(self.zone_cfg.get(zid, {})))
                orig_order = self.color_order.get(zid, "RGB")
            if resizable:
                orig_n = int(leds.get())
            self.s["zone_cfg"] = self.zone_cfg
            save_settings(self.s)
            self.wake.set()

        def apply_now():
            commit()
            try:
                applied.configure(text="✓ Uygulandı")
                win.after(1800, lambda: applied.winfo_exists() and applied.configure(text=""))
            except Exception:
                pass

        def close(save):
            if save:
                commit()
            with self.lock:
                self.test = None
                if save:
                    if z["fan_ok"]:
                        (self.fans.add if fan_var.get() else self.fans.discard)(zid)
                    cfg = self.zone_cfg.setdefault(zid, {})
                    cfg["bright"] = int(bvar.get())
                    if not resizable and not z["mat"]:
                        cfg["vleds"] = int(vleds.get())
                    if zid in self.layout:
                        self.layout[zid]["rev"] = bool(rev_var.get())
                else:
                    if orig_cfg:
                        self.zone_cfg[zid] = orig_cfg
                    else:
                        self.zone_cfg.pop(zid, None)
                self.layout_ver += 1
            if not save:
                set_order(orig_order)
            self.s["zone_cfg"] = self.zone_cfg
            if resizable:
                target = int(leds.get()) if save else orig_n
                self.cmds.put(("resize", zid, max(target, z["lo"])))
            win.destroy()
            self._render_devices()
            self.wake.set()

        btns = tk.Frame(win, bg=CARD)
        btns.grid(row=1, column=0, sticky="ew", padx=24, pady=16)
        flat_button(btns, "Kaydet", lambda: close(True)).pack(side="right")
        flat_button(btns, "Uygula", apply_now, bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        flat_button(btns, "Vazgeç", lambda: close(False), bg=CARD2, hover=LINE, fg=TXT).pack(side="right")
        applied = tk.Label(btns, text="", bg=CARD, fg=GREEN, font=FONT_B)
        applied.pack(side="left")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        win.grab_set()

    def _zone_live(self, zid, **kw):
        """Bölge ayarını pencere açıkken canlı uygula (önizlemede hemen görünsün)."""
        with self.lock:
            self.zone_cfg.setdefault(zid, {}).update(kw)
            self.layout_ver += 1
        self.wake.set()

    # ================= Yerleşim sayfası =================
    def _build_layout_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        c, ci = make_card(pg, "Cihazları gerçek yerlerine göre sürükle")
        c.grid(row=0, column=0, sticky="nsew")
        self.layout_view = SceneView(self, ci, editable=True)

        side = tk.Frame(pg, bg=BG, width=360)
        side.grid(row=0, column=1, sticky="ns", padx=(16, 0))
        side.grid_propagate(False)
        side.rowconfigure(0, weight=1)
        side.columnconfigure(0, weight=1)
        side.rowconfigure(1, weight=1)
        side.rowconfigure(0, weight=0)
        self.lay_tabbar = FlowFrame(side, bg=BG)
        self.lay_tabbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.lay_tab_btns = {}
        for key, text in (("ayar", "Ayarlar"), ("grup", "Gruplar"), ("sema", "Şemalar")):
            self.lay_tab_btns[key] = flat_button(self.lay_tabbar, text, lambda k=key: self._lay_tab(k), bg=CARD2,
                                                 hover=LINE, fg=TXT, padx=14, pady=6)
        self.lay_tabs = {}
        for key in ("ayar", "grup", "sema"):
            sfx = ScrollFrame(side)
            sfx.grid(row=1, column=0, sticky="nsew")
            sfx.inner.columnconfigure(0, weight=1)
            self.lay_tabs[key] = sfx
        inner = self.lay_tabs["ayar"].inner

        fc, fi = make_card(inner, "Efekt akışı")
        fc.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        self.flow_btns = {}
        ff = FlowFrame(fi)
        ff.pack(fill="x", pady=(0, 10))
        for f in FLOWS:
            self.flow_btns[f] = flat_button(ff, f, lambda f=f: self._set_flow(f), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
        self.dir_title = tk.Label(fi, text="Başlangıç ve yön", bg=CARD, fg=MUTED, font=FONT, anchor="w",
                                  justify="left")
        self.dir_title.pack(fill="x")
        auto_wrap(self.dir_title, fi)
        self.dir_btns = {}
        df = FlowFrame(fi)
        df.pack(fill="x", pady=(6, 10))
        for d in DIRECTIONS:
            self.dir_btns[d] = flat_button(df, d, lambda d=d: self._set_direction(d), bg=CARD2, hover=LINE, fg=TXT,
                                           padx=10, pady=5)
        self.dir_reset_btn = flat_button(fi, "⟲  Seçililer genel yöne dönsün", self._clear_dir_override, bg=CARD2,
                                         hover=LINE, fg=TXT, padx=10, pady=5)
        info = tk.Label(fi, text="Ayrı ayrı: her cihaz efekti kendi içinde, seçtiğin yönde oynatır (tek sıra LED'lerde "
                                 "merkez = LED sayısının yarısı). Cihaz seçiliyken başlangıç ve yön sadece seçili "
                                 "cihazlara (ya da gruplarına) uygulanır.\nBirleşik: bütün cihazlar tek şerit gibidir; "
                                 "merkez, ızgaradaki MERKEZ noktasıdır (fareyle tutup istediğin yere sürükleyebilirsin; "
                                 "ışık merkeze en yakın LED'den başlar).", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.flow_info_lbl = info
        info.pack(fill="x")
        auto_wrap(info, fi)
        self._paint_flow()

        tc, ti = make_card(inner, "Seçili cihazlar")
        tc.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        self.layout_sel_lbl = tk.Label(ti, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.layout_sel_lbl.pack(fill="x")
        auto_wrap(self.layout_sel_lbl, ti)
        tf = FlowFrame(ti)
        tf.pack(fill="x", pady=(8, 0))
        for text, act in (("↕  Döndür", "rotate"), ("⇄  Ters çevir", "reverse"), ("＋  Büyüt", "grow"),
                          ("－  Küçült", "shrink"), ("⟲  Varsayılan yerleşim", "reset")):
            flat_button(tf, text, lambda a=act: self._layout_tool(a), bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        gf = FlowFrame(ti)
        gf.pack(fill="x", pady=(8, 0))
        flat_button(gf, "▣  Grupla", self._group_selected, padx=12, pady=5)
        flat_button(gf, "Gruptan çıkar", self._ungroup_selected, bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        flat_button(gf, "⚙  LED yerleşimi", lambda: self._led_editor(self.layout_sel), bg=CARD2, hover=LINE, fg=TXT,
                    padx=10, pady=5)
        flat_button(gf, "Seçimi temizle", lambda: self._layout_select(set()), bg=CARD2, hover=LINE, fg=TXT, padx=10,
                    pady=5)
        hint = tk.Label(ti, text="Ctrl basılıyken tıklayarak ya da kutunun köşesindeki seçim kutucuğuyla birden fazla "
                                 "cihaz seç. Seçilileri birlikte sürükleyebilir, döndürebilir, gruplayabilirsin. "
                                 "Kutudaki ⚙ simgesi LED'lerin yerini ayarlama penceresini açar.",
                        bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        hint.pack(fill="x", pady=(10, 0))
        auto_wrap(hint, ti)

        gi = self.lay_tabs["grup"].inner
        gc, self.group_box = make_card(gi, "Gruplar")
        gc.grid(row=0, column=0, sticky="ew")

        pc, pi = make_card(self.lay_tabs["sema"].inner, "Kayıtlı şemalar")
        pc.grid(row=0, column=0, sticky="ew")
        flat_button(pi, "＋  Şu anki yerleşimi kaydet", self._save_preset, padx=12, pady=6).pack(anchor="w", pady=(0, 10))
        self.preset_box = tk.Frame(pi, bg=CARD)
        self.preset_box.pack(fill="x")
        self.layout_presets = [dict(p) for p in (self.s.get("layout_presets") or [])]
        self._render_presets()
        self._render_groups()
        self._lay_tab(getattr(self, "lay_tab", "ayar"))
        self._layout_select(set(self.layout_multi))

    # ---- sağ panel sekmeleri ----
    def _lay_tab(self, key):
        self.lay_tab = key
        # sekmeler aynı hücrede üst üste durur; sadece öne alınır (gizle/göster yapılmaz: Windows'ta
        # içinde pencere taşıyan tuvallerin sık sık gizlenip gösterilmesi Tk'yi çökertebiliyor)
        self.lay_tabs[key].tkraise()
        counts = {"grup": len(self.layout_groups), "sema": len(getattr(self, "layout_presets", []))}
        for k, b in self.lay_tab_btns.items():
            base = {"ayar": "Ayarlar", "grup": "Gruplar", "sema": "Şemalar"}[k]
            b.base_bg = ACC if k == key else CARD2
            b.configure(text=f"{base} ({counts[k]})" if k in counts else base, bg=b.base_bg,
                        fg="#ffffff" if k == key else TXT)
        self.lay_tabbar.schedule()

    # ---- gruplar ----
    def _save_groups(self):
        with self.lock:
            # boş kalan grupları at, olmayan cihazları temizle
            self.layout_groups = [g for g in self.layout_groups if g["members"]]
            self.layout_ver += 1
            self.instances = {}
        self.s["layout_groups"] = self.layout_groups
        self._render_groups()
        self._paint_flow()
        self.layout_view.invalidate()
        self.wake.set()

    def _group_selected(self):
        ids = sorted(z for z in self.layout_multi if z in self.layout)
        if len(ids) < 2:
            messagebox.showinfo("RGB Studio", "Gruplamak için en az iki cihaz seç (Ctrl + tıklama ya da kutudaki "
                                              "seçim kutucuğu).")
            return
        used = {g["name"] for g in self.layout_groups}
        k = 1
        while f"Grup {k}" in used:
            k += 1
        # ad sormadan hemen oluştur (adı Gruplar sekmesinden değiştirilebilir)
        self.root.after(1, lambda: self._make_group(f"Grup {k}", ids))

    def _make_group(self, name, ids):
        dirs = {self._effective_dir(z) for z in ids}
        with self.lock:
            for g in self.layout_groups:                       # bir cihaz tek bir grupta olur
                g["members"] = [m for m in g["members"] if m not in ids]
            g = {"id": f"g{int(time.time() * 1000):x}", "name": name, "members": list(ids)}
            if len(dirs) == 1 and next(iter(dirs)) != self.direction:
                g["dir"] = next(iter(dirs))
            self.layout_groups.append(g)
        self._save_groups()
        self._lay_tab(self.lay_tab)
        return g

    def _ungroup_selected(self):
        with self.lock:
            for g in self.layout_groups:
                g["members"] = [m for m in g["members"] if m not in self.layout_multi]
        self._save_groups()
        self._lay_tab(self.lay_tab)

    def _delete_group(self, gid):
        with self.lock:
            self.layout_groups = [g for g in self.layout_groups if g["id"] != gid]
        self._save_groups()
        self._lay_tab(self.lay_tab)

    def _rename_group(self, gid):
        g = next((g for g in self.layout_groups if g["id"] == gid), None)
        if not g:
            return
        name = ask_text(self.root, "Grubun adı", "Yeni ad:", g["name"])
        if name:
            g["name"] = name
            self._save_groups()

    def _select_group(self, gid):
        g = next((g for g in self.layout_groups if g["id"] == gid), None)
        if g:
            self._layout_select(set(g["members"]))
            self._lay_tab("ayar")

    def _render_groups(self):
        box = getattr(self, "group_box", None)
        if box is None:
            return
        for w in box.winfo_children():
            w.destroy()
        if not self.layout_groups:
            lbl = tk.Label(box, text="Henüz grup yok. Yerleşimde birden fazla cihaz seçip 'Grupla'ya bas. Gruptaki "
                                     "cihazlarda efekt tek şerit gibi, grubun başlangıç ve yönüyle akar.",
                           bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
            lbl.pack(fill="x")
            auto_wrap(lbl, box)
            return
        for g in sorted(self.layout_groups, key=lambda g: tr_key(g["name"])):
            row = tk.Frame(box, bg=CARD2, padx=12, pady=10)
            row.pack(fill="x", pady=4)
            tk.Label(row, text="▣  " + g["name"], bg=CARD2, fg=TXT, font=FONT_B, anchor="w").pack(fill="x")
            members = sorted((self._zone_title(m) for m in g["members"]), key=tr_key)
            d = g.get("dir") if g.get("dir") in DIRECTIONS else f"genel ({self.direction.lower()})"
            info = tk.Label(row, text="\n".join("•  " + m for m in members) + f"\nYön: {d}", bg=CARD2, fg=MUTED,
                            font=FONT, anchor="w", justify="left")
            info.pack(fill="x", pady=(4, 6))
            auto_wrap(info, row)
            bf = FlowFrame(row, bg=CARD2)
            bf.pack(fill="x")
            flat_button(bf, "Seç", lambda i=g["id"]: self._select_group(i), padx=12, pady=4)
            flat_button(bf, "Ad değiştir", lambda i=g["id"]: self._rename_group(i), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=4)
            flat_button(bf, "Dağıt", lambda i=g["id"]: self._delete_group(i), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=4)

    # ---- LED yerleşimi (cihazın LED'lerini elle konumlandırma) ----
    def _set_custom_pos(self, zid, frac):
        with self.lock:
            b = self.layout.get(zid)
            if b is None:
                return
            if frac:
                b["custom_pos"] = [[round(fx, 4), round(fy, 4)] for fx, fy in frac]
            else:
                b.pop("custom_pos", None)
            self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.wake.set()

    def _led_editor(self, zid):
        if not zid or zid not in self.layout:
            messagebox.showinfo("RGB Studio", "Önce yerleşimde bir cihaz seç.")
            return
        tg = next((t for t in self.scene_ui if t["id"] == zid), None)
        if tg is None:
            return
        n = len(tg["pos"])
        fan_circles = list(tg.get("circles") or [])
        z = next((z for z in self.zone_info if z["zid"] == zid), {})
        names = {i: k for k, i in (z.get("keys") or {}).items()}
        box = self.layout[zid]
        orig = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
        bx, by, bw, bh = box4(box)
        frac = [((px - bx) / bw if bw else 0.5, (py - by) / bh if bh else 0.5) for px, py in tg["pos"]]
        frac = [[max(0.0, min(1.0, fx)), max(0.0, min(1.0, fy))] for fx, fy in frac]

        win = tk.Toplevel(self.root, bg=CARD, padx=20, pady=16)
        win.title("LED yerleşimi")
        win.transient(self.root)
        tk.Label(win, text="LED yerleşimi  ·  " + self._zone_title(zid), bg=CARD, fg=TXT,
                 font=("Segoe UI Semibold", 14), anchor="w").pack(fill="x")
        note = tk.Label(win, text="Noktaları cihazdaki gerçek yerlerine sürükle. Bir LED'e tıklayınca cihazda o LED "
                                  "beyaz yanar (hangisi olduğunu görürsün), diğerleri söner.", bg=CARD, fg=MUTED,
                        font=FONT, anchor="w", justify="left", wraplength=640)
        note.pack(fill="x", pady=(4, 10))
        body = tk.Frame(win, bg=CARD)
        body.pack(fill="both", expand=True)
        S = 420
        k_ = S / max(bw, bh)
        cw, ch = max(160, bw * k_), max(160, bh * k_)
        cv = tk.Canvas(body, width=cw + 40, height=ch + 40, bg=CANVAS_BG, highlightthickness=0)
        cv.grid(row=0, column=0, sticky="n")
        side = tk.Frame(body, bg=CARD)
        side.grid(row=0, column=1, sticky="ns", padx=(16, 0))
        lb = tk.Listbox(side, width=26, height=14, bg=CARD2, fg=TXT, font=FONT, bd=0, highlightthickness=0,
                        selectbackground=ACC, selectforeground="#ffffff", activestyle="none", exportselection=False)
        lb.pack(fill="y", expand=True)
        for i in range(n):
            lb.insert("end", f"{i + 1:>2}  ·  {names.get(i, 'LED ' + str(i + 1))}")
        st = {"sel": None, "drag": None}
        X0, Y0 = 20, 20

        def to_canvas(fx, fy):
            return X0 + fx * cw, Y0 + fy * ch

        def draw():
            cv.delete("all")
            cv.create_rectangle(X0, Y0, X0 + cw, Y0 + ch, outline=LINE, width=2, fill=_mixhex(CANVAS_BG, CARD, 0.5))
            for fcx, fcy, fR in fan_circles:            # fan çerçeveleri (yol gösterici)
                ax, ay = to_canvas((fcx - bx) / bw, (fcy - by) / bh)
                rx, ry = fR * 1.12 / bw * cw, fR * 1.12 / bh * ch
                cv.create_oval(ax - rx, ay - ry, ax + rx, ay + ry, outline=LINE, width=2)
                rx2, ry2 = fR * 0.5 / bw * cw, fR * 0.5 / bh * ch
                cv.create_oval(ax - rx2, ay - ry2, ax + rx2, ay + ry2, outline=LINE, dash=(3, 3))
            mx, my = X0 + cw / 2, Y0 + ch / 2          # kutunun ortası: "merkezden dışa" buradan başlar
            cv.create_line(mx, Y0, mx, Y0 + ch, fill=GRID3, dash=(4, 4))
            cv.create_line(X0, my, X0 + cw, my, fill=GRID3, dash=(4, 4))
            cv.create_oval(mx - 5, my - 5, mx + 5, my + 5, outline=ACC_H, width=2)
            r = max(9, min(16, 0.4 * min(cw, ch) / max(2, math.sqrt(n))))
            for i, (fx, fy) in enumerate(frac):
                x, y = to_canvas(fx, fy)
                on = i == st["sel"]
                cv.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff" if on else ACC, outline=ACC_H, width=2,
                               tags=("led", f"l{i}"))
                cv.create_text(x, y, text=str(i + 1), fill="#000000" if on else "#ffffff", font=FONT_S,
                               tags=("led", f"l{i}"))

        def select(i):
            st["sel"] = i
            with self.lock:
                self.led_probe = (zid, i) if i is not None else None
            self.wake.set()
            lb.selection_clear(0, "end")
            if i is not None:
                lb.selection_set(i)
                lb.see(i)
            draw()

        def nearest(ex, ey):
            best, bd = None, 1e9
            for i, (fx, fy) in enumerate(frac):
                x, y = to_canvas(fx, fy)
                d = math.hypot(ex - x, ey - y)
                if d < bd:
                    best, bd = i, d
            return best if bd <= 22 else None

        def press(e):
            i = nearest(e.x, e.y)
            if i is not None:
                select(i)
                st["drag"] = i

        def motion(e):
            i = st["drag"]
            if i is None:
                return
            frac[i] = [max(0.0, min(1.0, (e.x - X0) / cw)), max(0.0, min(1.0, (e.y - Y0) / ch))]
            draw()

        def release(e):
            if st["drag"] is not None:
                st["drag"] = None
                self._set_custom_pos(zid, frac)          # canlı uygula

        cv.bind("<Button-1>", press)
        cv.bind("<B1-Motion>", motion)
        cv.bind("<ButtonRelease-1>", release)
        lb.bind("<<ListboxSelect>>", lambda e: select(lb.curselection()[0]) if lb.curselection() else None)

        def template(kind):
            if kind == "line":
                self._set_custom_pos(zid, None)
                plain = dict(box, custom_pos=None)
                fcfg = (self.zone_cfg.get(zid) or {}).get("fan") or {}
                if fan_circles and fcfg.get("on"):      # fan: ayardaki halka düzenine dön
                    pos = fan_layout(n, plain, fcfg)[0]
                else:
                    pos = led_positions(n, z.get("mat"), plain)
                new = [((px - bx) / bw, (py - by) / bh) for px, py in pos]
            elif kind == "mouse":
                new = mouse_template(n)
            else:
                new = ring_template(n)
            frac[:] = [[fx, fy] for fx, fy in new]
            if kind != "line":
                self._set_custom_pos(zid, frac)
            draw()

        tf = FlowFrame(win)
        tf.pack(fill="x", pady=(12, 0))
        tk.Label(tf, text="Şablon:", bg=CARD, fg=MUTED, font=FONT)
        flat_button(tf, "Fan ayarına göre (varsayılan)" if fan_circles else "Tek sıra (varsayılan)",
                    lambda: template("line"), bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)
        flat_button(tf, "Fare: üst · sağ · alt · sol", lambda: template("mouse"), bg=CARD2, hover=LINE, fg=TXT,
                    padx=10, pady=5)
        flat_button(tf, "Halka", lambda: template("ring"), bg=CARD2, hover=LINE, fg=TXT, padx=10, pady=5)

        def close(save):
            nonlocal orig
            with self.lock:
                self.led_probe = None
            if save is None:                       # Uygula: kaydet, pencere açık kalsın
                orig = json.loads(json.dumps(self.layout[zid].get("custom_pos"))) \
                    if self.layout[zid].get("custom_pos") else None
                save_settings(self.s)
                return
            if not save:
                self._set_custom_pos(zid, orig)
            else:
                save_settings(self.s)
            self.wake.set()
            win.destroy()

        bf = tk.Frame(win, bg=CARD)
        bf.pack(fill="x", pady=(14, 0))
        flat_button(bf, "Kaydet", lambda: close(True)).pack(side="right")
        flat_button(bf, "Uygula", lambda: close(None), bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        flat_button(bf, "Vazgeç", lambda: close(False), bg=CARD2, hover=LINE, fg=TXT).pack(side="right")
        win.protocol("WM_DELETE_WINDOW", lambda: close(False))
        draw()
        win.grab_set()
        self._led_win = {"win": win, "frac": frac, "select": select, "template": template, "close": close,
                         "press": press, "motion": motion, "release": release, "to_canvas": to_canvas}
        return win

    # ---- kayıtlı şemalar ----
    def _render_presets(self):
        for w in self.preset_box.winfo_children():
            w.destroy()
        items = sorted(self.layout_presets, key=lambda p: (not p.get("fav"), tr_key(p["name"])))
        if not items:
            tk.Label(self.preset_box, text="Henüz kayıtlı şema yok.", bg=CARD, fg=MUTED, font=FONT,
                     anchor="w").pack(fill="x")
        for p in items:
            name = p["name"]
            row = tk.Frame(self.preset_box, bg=CARD2, padx=10, pady=8)
            row.pack(fill="x", pady=3)
            row.columnconfigure(1, weight=1)
            star = tk.Label(row, text="★" if p.get("fav") else "☆", bg=CARD2, fg=ACC_H if p.get("fav") else MUTED,
                            font=FONT_B, cursor="hand2")
            star.grid(row=0, column=0, padx=(0, 8))
            star.bind("<Button-1>", lambda e, n=name: self._fav_preset(n))
            tk.Label(row, text=name, bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=1, sticky="w")
            bf = FlowFrame(row, bg=CARD2)
            bf.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
            flat_button(bf, "Yükle", lambda n=name: self._load_preset(n), bg=ACC, padx=10, pady=3)
            flat_button(bf, "Ad değiştir", lambda n=name: self._rename_preset(n), bg=LINE, hover=ACC, fg=TXT, padx=10, pady=3)
            flat_button(bf, "Sil", lambda n=name: self._delete_preset(n), bg=LINE, hover=ACC, fg=TXT, padx=10, pady=3)

    def _save_presets(self):
        self.s["layout_presets"] = self.layout_presets
        self._render_presets()
        if hasattr(self, "lay_tab_btns"):
            self._lay_tab(self.lay_tab)

    def _save_preset(self):
        name = ask_text(self.root, "Şemayı kaydet", "Şu anki yerleşim, akış ve yön bu adla kaydedilecek:",
                        f"Şema {len(self.layout_presets) + 1}")
        if name:
            self._store_preset(name)

    def _store_preset(self, name):
        with self.lock:
            data = {"name": name, "layout": json.loads(json.dumps(self.layout)), "flow": self.flow,
                    "direction": self.direction, "center": list(self.layout_center),
                    "groups": json.loads(json.dumps(self.layout_groups))}
        old = next((p for p in self.layout_presets if p["name"] == name), None)
        if old:
            old.update(data)
        else:
            data["fav"] = False
            self.layout_presets.append(data)
        self._save_presets()

    def _load_preset(self, name):
        p = next((p for p in self.layout_presets if p["name"] == name), None)
        if not p:
            return
        with self.lock:
            self.layout = json.loads(json.dumps(p.get("layout") or {}))
            if p.get("flow") in FLOWS:
                self.flow = p["flow"]
            if p.get("direction") in DIRECTIONS:
                self.direction = p["direction"]
            if p.get("center"):
                self.layout_center = (float(p["center"][0]), float(p["center"][1]))
            if "groups" in p:
                self.layout_groups = json.loads(json.dumps(p.get("groups") or []))
            self.layout_ver += 1
            self.instances = {}
        self.s.update({"layout": self.layout, "flow": self.flow, "direction": self.direction,
                       "layout_center": list(self.layout_center), "layout_groups": self.layout_groups})
        self._render_groups()
        self._paint_flow()
        self.layout_view.invalidate()
        self._set_status(f"'{name}' şeması yüklendi", "ok")
        self.wake.set()

    def _rename_preset(self, name):
        new = ask_text(self.root, "Şemanın adı", "Yeni ad:", name)
        if new and new != name:
            if any(p["name"] == new for p in self.layout_presets):
                messagebox.showerror("RGB Studio", "Bu adla bir şema zaten var.")
                return
            for p in self.layout_presets:
                if p["name"] == name:
                    p["name"] = new
            self._save_presets()

    def _delete_preset(self, name):
        if messagebox.askyesno("RGB Studio", f"'{name}' şeması silinsin mi?"):
            self.layout_presets = [p for p in self.layout_presets if p["name"] != name]
            self._save_presets()

    def _fav_preset(self, name):
        for p in self.layout_presets:
            if p["name"] == name:
                p["fav"] = not p.get("fav")
        self._save_presets()

    def _zone_title(self, zid):
        z = next((z for z in self.zone_info if z["zid"] == zid), None)
        return f"{z['title']}  ›  {z['zone']}" if z else zid

    def _layout_selected(self, zid):
        self._layout_select({zid} if zid else set())

    def _layout_select(self, ids):
        """Yerleşimde seçili cihazlar (Ctrl ya da seçim kutucuğu ile birden fazla)."""
        self.layout_multi = set(ids)
        self.layout_sel = next(iter(sorted(self.layout_multi)), None) if len(self.layout_multi) == 1 else \
            (self.layout_sel if self.layout_sel in self.layout_multi else next(iter(sorted(self.layout_multi)), None))
        n = len(self.layout_multi)
        if n == 0:
            txt, col = "Düzenlemek için bir cihaza tıkla.", MUTED
        elif n == 1:
            txt, col = "Seçili: " + self._zone_title(self.layout_sel), ACC_H
        else:
            names = sorted((self._zone_title(z) for z in self.layout_multi), key=tr_key)
            txt, col = f"{n} cihaz seçili:\n" + "\n".join("•  " + x for x in names), ACC_H
        if hasattr(self, "layout_sel_lbl"):
            self.layout_sel_lbl.configure(text=txt, fg=col)
            self._paint_flow()
        if hasattr(self, "layout_view"):
            self.layout_view.invalidate()

    def _layout_toggle(self, zid):
        sel = set(self.layout_multi)
        sel.symmetric_difference_update({zid})
        self._layout_select(sel)

    def _move_box(self, zid, dx, dy):
        self._move_boxes([zid], dx, dy)

    def _move_boxes(self, ids, dx, dy):
        with self.lock:
            boxes = [self.layout[z] for z in ids if z in self.layout]
            if boxes:            # hep birlikte taşınır; alan dışına taşan olmasın diye ortak sınır
                dx = max(dx, max(-b["x"] for b in boxes))
                dx = min(dx, min(SCENE_W - b["w"] - b["x"] for b in boxes))
                dy = max(dy, max(-b["y"] for b in boxes))
                dy = min(dy, min(SCENE_H - b["h"] - b["y"] for b in boxes))
                for b in boxes:
                    b["x"] += dx
                    b["y"] += dy
                self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.wake.set()

    def _layout_tool(self, action):
        with self.lock:
            if action == "reset":
                self.layout = {}
            else:
                boxes = [self.layout[z] for z in sorted(self.layout_multi) if z in self.layout]
                if not boxes:
                    return
                for b in boxes:
                    cp = b.get("custom_pos")
                    if action == "rotate":
                        b["vertical"] = not b.get("vertical", False)
                        b["rot"] = not b.get("rot", False)
                        cx, cy = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2      # kendi merkezi etrafında döner
                        b["w"], b["h"] = b["h"], b["w"]
                        b["x"], b["y"] = cx - b["w"] / 2, cy - b["h"] / 2
                        if cp:                       # elle yerleştirilen LED'ler de 90° döner
                            b["custom_pos"] = [[1 - fy, fx] for fx, fy in cp]
                    elif action == "reverse":
                        b["rev"] = not b.get("rev", False)
                        if cp:                       # elle yerleştirilenler yatayda aynalanır
                            b["custom_pos"] = [[1 - fx, fy] for fx, fy in cp]
                    elif action in ("grow", "shrink"):
                        k = 1.2 if action == "grow" else 1 / 1.2
                        b["w"] = max(30.0, min(SCENE_W, b["w"] * k))
                        b["h"] = max(30.0, min(SCENE_H, b["h"] * k))
                    b["x"] = max(0.0, min(SCENE_W - b["w"], b["x"]))
                    b["y"] = max(0.0, min(SCENE_H - b["h"], b["y"]))
            self.layout_ver += 1
        self.s["layout"] = self.layout
        self.layout_view.invalidate()
        self.preview_view.invalidate()
        self.wake.set()
        # motor yeni konumları hesaplayınca çizimi hemen yenile (önizleme ışıkları kutuyla birlikte döner)
        self.root.after(80, self.layout_view.invalidate)
        self.root.after(80, self.preview_view.invalidate)

    def _move_center(self, x, y):
        with self.lock:
            self.layout_center = (max(0.0, min(SCENE_W, x)), max(0.0, min(SCENE_H, y)))
            self.layout_ver += 1
            self.instances = {}
        self.s["layout_center"] = list(self.layout_center)
        self.layout_view.invalidate()
        self.wake.set()

    # ================= Fan sayfası =================
    def _build_fan_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)
        c, ci = make_card(inner, "Sıcaklıklar")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.temp_lbl = tk.Label(ci, text="Okunuyor…", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 15), anchor="w",
                                 justify="left")
        self.temp_lbl.pack(fill="x")
        auto_wrap(self.temp_lbl, ci)
        c, ci = make_card(inner, "Bilgi")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        info = tk.Label(ci, text=(
            "BIOS: fanı anakart yönetir.  Sabit: seçtiğin yüzdede döner.  Sıcaklığa göre: işlemci fanları CPU'ya, "
            "ekran kartı fanları ekran kartı sıcaklığına göre hızlanır.  Özel eğri: her sıcaklık için istediğin "
            "RPM'i sen girersin, hangi parçanın sıcaklığına bakılacağını da fan başına seçersin; program fanın "
            "ölçülen devrini hedefe doğru adım adım ayarlar."
            f"\nGüvenlik: {int(PANIC_TEMP)}°C'de ilgili fanlar "
            "%100 olur; kasa fanı %20, CPU ve ekran kartı fanı %30, pompa %50 altına inmez. Program kapanınca fanlar "
            "BIOS'a geri döner.\n\nHub'a bağlı fanlar (Asiahorse vb.): hub fanları SATA'dan besler; anakart sadece "
            "hub'ın 4 pinli PWM kablosunun takılı olduğu SYS_FAN girişini görür. O kablo takılıysa o girişte hub'daki "
            "fanlardan birinin RPM'i görünür ve verdiğin hız bütün hub fanlarına uygulanır. Kablo takılı değilse "
            "RPM 0 görünür; donanım bu bilgiyi anakarta göndermediği için hiçbir program okuyamaz."),
            bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        info.pack(fill="x")
        auto_wrap(info, ci)
        c, ci = make_card(inner, "Fanlar")
        c.grid(row=2, column=0, sticky="ew")
        self.fan_msg = tk.Frame(ci, bg=CARD)
        self.fan_msg.pack(fill="x")
        self.fan_list = tk.Frame(ci, bg=CARD)
        self.fan_list.pack(fill="x")
        self.fan_list.columnconfigure(0, weight=1)
        # gizlenen fanlar: açılıp kapanan panel
        self.hidden_open = False
        self.hidden_btn = flat_button(ci, "▸  Gizli fanlar (0)", self._toggle_hidden_panel, bg=CARD2, hover=LINE,
                                      fg=TXT, padx=12, pady=6, anchor="w")
        self.hidden_btn.pack(fill="x", pady=(12, 0))
        self.hidden_list = tk.Frame(ci, bg=CARD)
        self.hidden_list.columnconfigure(0, weight=1)
        self._fan_err_shown = None

    def _toggle_hidden_panel(self):
        self.hidden_open = not self.hidden_open
        if self.hidden_open:
            self.hidden_list.pack(fill="x", pady=(6, 0))
        else:
            self.hidden_list.pack_forget()
        self._paint_hidden_btn()

    def _paint_hidden_btn(self):
        k = len([n for n in self.s.get("hidden_fans", []) if any(f["name"] == n for f in self._last_fans)])
        self.hidden_btn.configure(text=f"{'▾' if self.hidden_open else '▸'}  Gizli fanlar ({k})")

    def _hide_fan(self, name, hide):
        hidden = self.s.setdefault("hidden_fans", [])
        if hide and name not in hidden:
            hidden.append(name)
        elif not hide and name in hidden:
            hidden.remove(name)
        self.fan_names = ()
        self._update_fan_page()

    def _fan_message(self, err):
        if err == self._fan_err_shown:
            return
        self._fan_err_shown = err
        for w in self.fan_msg.winfo_children():
            w.destroy()
        if not err:
            return
        if err == "admin":
            tk.Label(self.fan_msg, text="Fan hızını değiştirmek için program yönetici olarak çalışmalı.", bg=CARD,
                     fg=PINK, font=FONT).pack(anchor="w", pady=(0, 8))
            flat_button(self.fan_msg, "Yönetici olarak yeniden başlat", self._restart_admin).pack(anchor="w", pady=(0, 12))
        else:
            lbl = tk.Label(self.fan_msg, text=err, bg=CARD, fg=PINK, font=FONT, anchor="w", justify="left")
            lbl.pack(fill="x", pady=(0, 12))
            auto_wrap(lbl, self.fan_msg)

    def _fan_title(self, name):
        return self.s.setdefault("fan_names", {}).get(name, name)

    def _build_fan_rows(self, fans):
        for box in (self.fan_list, self.hidden_list):
            for w in box.winfo_children():
                w.destroy()
        self.fan_rows = {}
        self._last_fans = list(fans)
        saved = self.s.setdefault("fan_cfg", {})
        hidden = set(self.s.get("hidden_fans", []))
        order = sorted(fans, key=lambda f: tr_key(self._fan_title(f["name"])))
        for r, f in enumerate([f for f in order if f["name"] in hidden]):     # gizliler: sade satır + Göster
            name = f["name"]
            FAN.set_cfg(name, **saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"}))
            row = tk.Frame(self.hidden_list, bg=CARD2, padx=14, pady=8)
            row.grid(row=r, column=0, sticky="ew", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=self._fan_title(name), bg=CARD2, fg=MUTED, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            rpm = tk.Label(row, text="", bg=CARD2, fg=MUTED, font=FONT, anchor="e")
            rpm.grid(row=0, column=1, sticky="e", padx=10)
            flat_button(row, "👁  Göster", lambda n=name: self._hide_fan(n, False), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=2)
            self.fan_rows[name] = {"rpm": rpm, "mode_btns": {}, "extra": None, "cfg": saved[name]}
        self._paint_hidden_btn()
        shown = [f for f in order if f["name"] not in hidden]
        if not shown and fans:
            tk.Label(self.fan_list, text="Bütün fanlar gizli. Aşağıdaki panelden geri gösterebilirsin.", bg=CARD,
                     fg=MUTED, font=FONT, anchor="w").grid(row=0, column=0, sticky="w")
        for r, f in enumerate(shown):
            name = f["name"]
            cfg = saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
            FAN.set_cfg(name, **cfg)
            row = tk.Frame(self.fan_list, bg=CARD2, padx=14, pady=10)
            row.grid(row=r, column=0, sticky="ew", pady=4)
            row.columnconfigure(0, weight=1)
            top = tk.Frame(row, bg=CARD2)
            top.grid(row=0, column=0, sticky="ew")
            top.columnconfigure(0, weight=1)
            title = self._fan_title(name) + ("" if self._fan_title(name) == name else f"   ({name})")
            tk.Label(top, text=title, bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            rpm = tk.Label(top, text="", bg=CARD2, fg=ACC_H, font=FONT, anchor="e")
            rpm.grid(row=0, column=1, sticky="e", padx=10)
            flat_button(top, "✎  Adlandır", lambda n=name: self._rename_fan(n), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=2)
            flat_button(top, "Gizle", lambda n=name: self._hide_fan(n, True), bg=LINE, hover=ACC, fg=TXT,
                        padx=10, pady=3).grid(row=0, column=3, padx=(6, 0))
            modes = FlowFrame(row, bg=CARD2)
            modes.grid(row=1, column=0, sticky="ew", pady=(8, 0))
            extra = tk.Frame(row, bg=CARD2)
            extra.grid(row=2, column=0, sticky="ew", pady=(6, 0))
            rr = {"rpm": rpm, "mode_btns": {}, "extra": extra, "cfg": cfg}
            self.fan_rows[name] = rr
            if not f["can_control"]:
                tk.Label(modes, text="Bu fan sadece okunabiliyor", bg=CARD2, fg=MUTED, font=FONT)
                modes.schedule()
                continue
            for m in FAN_MODES:
                rr["mode_btns"][m] = flat_button(modes, m, lambda n=name, m=m: self._set_fan_mode(n, m), bg=LINE,
                                                 hover=ACC, fg=TXT, padx=12, pady=4)
            self._paint_fan_row(name)

    def _paint_fan_row(self, name):
        r = self.fan_rows[name]
        cfg = r["cfg"]
        for m, b in r["mode_btns"].items():
            b.base_bg = ACC if m == cfg["mode"] else LINE
            b.configure(bg=b.base_bg)
        for w in r["extra"].winfo_children():
            w.destroy()
        if cfg["mode"] == "Sabit":
            r["extra"].columnconfigure(0, weight=1)
            var = tk.IntVar(value=int(cfg["pct"]))
            lbl = tk.Label(r["extra"], text=f"%{int(cfg['pct'])}", bg=CARD2, fg=ACC_H, font=FONT_B, width=5)

            def on_pct(n=name, v=var, l=lbl):
                self._set_fan(n, pct=int(v.get()))
                l.configure(text=f"%{int(v.get())}")

            purple_scale(r["extra"], var, 0, 100, 1, on_pct, length=200, bg=CARD2).grid(row=0, column=0, sticky="ew")
            lbl.grid(row=0, column=1, padx=8)
        elif cfg["mode"] == "Sıcaklığa göre":
            pf = FlowFrame(r["extra"], bg=CARD2)
            pf.pack(fill="x")
            for p in sorted(FAN_PRESETS, key=tr_key):
                flat_button(pf, p, lambda n=name, p=p: (self._set_fan(n, preset=p), self._paint_fan_row(n)),
                            bg=ACC if p == cfg["preset"] else LINE, hover=ACC_H, fg=TXT, padx=12, pady=4)
            pf.schedule()
        elif cfg["mode"] == "Özel eğri":
            self._paint_custom_curve(name, r["extra"], cfg)

    def _paint_custom_curve(self, name, box, cfg):
        """Özel eğri: sıcaklık kaynağı + (°C -> RPM) noktaları + küçük grafik."""
        kind = next((f.get("kind") for f in self._last_fans if f["name"] == name), "case")
        if not cfg.get("source"):
            cfg["source"] = "Ekran kartı" if kind == "gpu" else "CPU"
        if not cfg.get("points"):
            cfg["points"] = [list(p) for p in CUSTOM_CURVE]
        temps = getattr(self, "_last_temps", {}) or {}
        sources = sorted(set(temps) | {"CPU", "Ekran kartı", "Anakart"} | {cfg["source"]}, key=tr_key)
        tk.Label(box, text="Sıcaklık kaynağı", bg=CARD2, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        sf = FlowFrame(box, bg=CARD2)
        sf.pack(fill="x", pady=(4, 8))
        for src in sources:
            label = (temp_icon(src) + "  " if temp_icon(src) else "") + src
            if src in temps:
                label += f"  {temps[src]:.0f}°C"
            flat_button(sf, label, lambda src=src: (self._set_fan(name, source=src), self._paint_fan_row(name)),
                        bg=ACC if src == cfg["source"] else LINE, hover=ACC_H, fg=TXT, padx=10, pady=4)
        sf.schedule()
        body = tk.Frame(box, bg=CARD2)
        body.pack(fill="x")
        pts_box = tk.Frame(body, bg=CARD2)
        pts_box.grid(row=0, column=0, sticky="nw")
        graph = tk.Canvas(body, width=280, height=130, bg=CANVAS_BG, highlightthickness=0)
        graph.grid(row=0, column=1, sticky="nw", padx=(18, 0))
        tk.Label(pts_box, text="Sıcaklık (°C)    Fan hızı (RPM)", bg=CARD2, fg=MUTED, font=FONT_S,
                 anchor="w").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 4))
        pts = sorted([list(map(int, p)) for p in cfg["points"]], key=lambda p: p[0])

        def store():
            clean = sorted({int(t): int(v) for t, v in pts}.items())
            self._set_fan(name, points=[list(p) for p in clean])
            draw()

        def commit(i, tv, rv):
            try:
                t = max(0, min(110, int(float(str(tv.get()).replace(",", ".")))))
                v = max(0, min(6000, int(float(str(rv.get()).replace(",", ".")))))
            except ValueError:
                tv.set(str(pts[i][0]))
                rv.set(str(pts[i][1]))
                return
            pts[i] = [t, v]
            store()

        for i, (t, v) in enumerate(pts):
            tv, rv = tk.StringVar(value=str(t)), tk.StringVar(value=str(v))
            for col, var in ((0, tv), (1, rv)):
                e = tk.Entry(pts_box, textvariable=var, width=7, bg=CARD, fg=TXT, insertbackground=TXT,
                             relief="flat", font=FONT, justify="center")
                e.grid(row=i + 1, column=col, padx=(0, 8), pady=2, ipady=3)
                e.bind("<Return>", lambda ev, i=i, tv=tv, rv=rv: commit(i, tv, rv))
                e.bind("<FocusOut>", lambda ev, i=i, tv=tv, rv=rv: commit(i, tv, rv))
            tk.Label(pts_box, text="°C → RPM", bg=CARD2, fg=MUTED, font=FONT_S).grid(row=i + 1, column=2)
            if len(pts) > 2:
                flat_button(pts_box, "✕", lambda i=i: (pts.pop(i), store(), self._paint_fan_row(name)), bg=CARD2,
                            hover=LINE, fg=MUTED, padx=6, pady=1).grid(row=i + 1, column=3, padx=(6, 0))

        def add_point():
            t = min(110, (pts[-1][0] + 5) if pts else 40)
            v = pts[-1][1] if pts else 1000
            pts.append([t, v])
            store()
            self._paint_fan_row(name)

        if len(pts) < 10:
            flat_button(pts_box, "＋  Nokta ekle", add_point, bg=LINE, hover=ACC, fg=TXT, padx=10, pady=3).grid(
                row=len(pts) + 1, column=0, columnspan=4, sticky="w", pady=(6, 0))

        def draw():
            graph.delete("all")
            W, H, P = 280, 130, 26
            data = sorted({int(t): int(v) for t, v in pts}.items())
            tmin, tmax = 20, 100
            vmax = max(1000, max((v for _, v in data), default=1000) * 1.1)
            X = lambda t: P + (W - P - 8) * (max(tmin, min(tmax, t)) - tmin) / (tmax - tmin)
            Y = lambda v: H - 16 - (H - 26) * v / vmax
            for t in range(tmin, tmax + 1, 20):
                graph.create_line(X(t), 8, X(t), H - 16, fill=GRID1)
                graph.create_text(X(t), H - 4, text=f"{t}°", fill=MUTED, font=FONT_S, anchor="s")
            graph.create_text(4, 8, text=f"{int(vmax)}", fill=MUTED, font=FONT_S, anchor="nw")
            if data:
                line = [(X(tmin), Y(data[0][1]))] + [(X(t), Y(v)) for t, v in data] + [(X(tmax), Y(data[-1][1]))]
                graph.create_line(*[c for p in line for c in p], fill=ACC, width=2)
                for t, v in data:
                    graph.create_oval(X(t) - 3, Y(v) - 3, X(t) + 3, Y(v) + 3, fill="#ffffff", outline=ACC)
            cur = temps.get(cfg.get("source"))
            if cur is not None:
                graph.create_line(X(cur), 8, X(cur), H - 16, fill=PINK, dash=(4, 3))

        draw()

    def _set_fan_mode(self, name, mode):
        self._set_fan(name, mode=mode)
        self._paint_fan_row(name)

    def _set_fan(self, name, **kw):
        self.fan_rows[name]["cfg"].update(kw)
        FAN.set_cfg(name, **kw)

    def _rename_fan(self, name):
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Fanı adlandır")
        win.transient(self.root)
        tk.Label(win, text=f"{name} için yeni ad (ör. Asiahorse hub, Ön fanlar):", bg=CARD, fg=TXT, font=FONT).pack(anchor="w")
        var = tk.StringVar(value=self._fan_title(name))
        ent = tk.Entry(win, textvariable=var, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT, width=34)
        ent.pack(fill="x", pady=10, ipady=6)

        def save():
            new = str(var.get() or "").strip()
            names = self.s.setdefault("fan_names", {})
            if new and new != name:
                names[name] = new
            else:
                names.pop(name, None)
            self.fan_names = ()
            win.destroy()

        flat_button(win, "Kaydet", save).pack(anchor="e")
        win.grab_set()

    def _update_fan_page(self):
        fans, temps, err = FAN.snapshot()
        self._fan_message(err)
        key = tuple((f["name"], f["can_control"]) for f in fans) + \
            (tuple(sorted(self.s.get("hidden_fans", []))), tuple(sorted(self.s.get("fan_names", {}).items())))
        if key != self.fan_names:
            self.fan_names = key
            self._build_fan_rows(fans)
        for f in fans:
            r = self.fan_rows.get(f["name"])
            if r is None:
                continue
            txt = "– RPM" if f["rpm"] is None else f"{int(f['rpm'])} RPM"
            if f.get("rpm_target") is not None and f.get("target") is not None:
                txt += f"  →  hedef {int(f['rpm_target'])} RPM  ·  %{int(f['target'])}"
            elif f.get("target") is not None:
                txt += f"  ·  %{int(f['target'])}"
            r["rpm"].configure(text=txt)
        if temps:
            self._last_temps = dict(temps)
            main = {k: v for k, v in temps.items() if not k.startswith("💾")}
            disks = {k: v for k, v in temps.items() if k.startswith("💾")}
            hot = any(v >= PANIC_TEMP for v in main.values())
            lines = [f"{temp_icon(k)}  {k}   {v:.0f}°C" for k, v in sorted(main.items(), key=lambda kv: tr_key(kv[0]))]
            lines += [f"{k}   {v:.0f}°C" for k, v in sorted(disks.items(), key=lambda kv: tr_key(kv[0]))]
            self.temp_lbl.configure(text="\n".join(lines), fg=PINK if hot else TXT)

    def _restart_admin(self):
        try:
            ok = restart_as_admin()
        except Exception:
            ok = False
        if not ok:
            messagebox.showerror("RGB Studio", "Yönetici olarak başlatılamadı (onay verilmedi).")
            return
        self._quit()

    # ================= Sunucu (OpenRGB) sayfası =================
    def _build_server_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        inner = sf.inner
        inner.columnconfigure(0, weight=1)

        c, ci = make_card(inner, "Durum")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        self.srv_state = tk.Label(ci, text="Kontrol ediliyor…", bg=CARD, fg=MUTED, font=("Segoe UI Semibold", 17),
                                  anchor="w")
        self.srv_state.pack(fill="x")
        self.srv_detail = tk.Label(ci, text="", bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        self.srv_detail.pack(fill="x", pady=(4, 10))
        auto_wrap(self.srv_detail, ci)
        bf = FlowFrame(ci)
        bf.pack(fill="x")
        flat_button(bf, "▶  Başlat", self._start_openrgb_user, padx=14, pady=6)
        flat_button(bf, "■  Durdur", self._stop_openrgb_user, bg=CARD2, hover=LINE, fg=TXT, padx=14, pady=6)
        flat_button(bf, "⟲  Yeniden başlat", self._restart_openrgb, bg=CARD2, hover=LINE, fg=TXT, padx=14, pady=6)

        c, ci = make_card(inner, "Işık önceliği ve çakışan programlar")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self.prio_var = tk.BooleanVar(value=self.s.get("priority_mode", True))
        purple_check(ci, self.prio_var, self._set_priority_mode,
                     "Işıkta öncelik RGB Studio'da olsun (başka program renk yazarsa hemen geri al)").pack(anchor="w")
        self.autoclose_var = tk.BooleanVar(value=self.s.get("auto_close_conflicts", False))
        purple_check(ci, self.autoclose_var,
                     lambda: self.s.__setitem__("auto_close_conflicts", bool(self.autoclose_var.get())),
                     "Çakışan ışık programlarını otomatik kapat (açılır açılmaz)").pack(anchor="w", pady=(6, 0))
        lbl = tk.Label(ci, text="RGB Fusion, SteelSeries GG gibi programlar da aynı cihazlara renk yazar; ikisi "
                                "birden yazınca ışıklar 'sapıtır'. Öncelik açıkken RGB Studio yüksek öncelikle çalışır, "
                                "cihazları düzenli olarak yeniden kendi moduna alır ve renkleri saniyede 10 kez tekrar "
                                "yazar. Hiç titreme olmaması için en kesin çözüm diğer programı kapatmaktır.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(8, 10))
        auto_wrap(lbl, ci)
        self.conf_box = tk.Frame(ci, bg=CARD)
        self.conf_box.pack(fill="x")
        self._conf_key = None

        c, ci = make_card(inner, "Başlatma")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        tk.Label(ci, text="OpenRGB nasıl çalışsın", bg=CARD, fg=MUTED, font=FONT, anchor="w").pack(fill="x")
        mf = FlowFrame(ci)
        mf.pack(fill="x", pady=(6, 10))
        self.orgb_mode_btns = {}
        for m in ORGB_MODES:
            self.orgb_mode_btns[m] = flat_button(mf, m, lambda m=m: self._set_orgb_mode(m), bg=CARD2, hover=LINE,
                                                 fg=TXT, padx=12, pady=5)
        self._paint_orgb_mode()
        self.orgb_watch_var = tk.BooleanVar(value=self.s.get("orgb_watch", True))
        purple_check(ci, self.orgb_watch_var, lambda: self.s.__setitem__("orgb_watch", bool(self.orgb_watch_var.get())),
                     "Kapanırsa, cevap vermezse ya da hiç cihaz bulamazsa otomatik yeniden başlat").pack(anchor="w")
        lbl = tk.Label(ci, text="Görünmez modda OpenRGB'nin penceresi ve tepsi simgesi olmaz; her şeyi buradan "
                                "yönetirsin. Mod değişikliği OpenRGB yeniden başlatılınca geçerli olur.",
                       bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x", pady=(8, 0))
        auto_wrap(lbl, ci)

        c, ci = make_card(inner, "OpenRGB konumu")
        c.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        self.srv_path = tk.Label(ci, text="", bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        self.srv_path.pack(fill="x")
        auto_wrap(self.srv_path, ci)
        flat_button(ci, "Konumu değiştir", self._locate_openrgb, bg=CARD2, hover=LINE, fg=TXT, padx=12,
                    pady=5).pack(anchor="w", pady=(8, 0))

        c, ci = make_card(inner, "OpenRGB'nin bulduğu cihazlar")
        c.grid(row=4, column=0, sticky="ew", pady=(0, 16))
        self.srv_devs = tk.Label(ci, text="", bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        self.srv_devs.pack(fill="x")
        auto_wrap(self.srv_devs, ci)

        c, ci = make_card(inner, "OpenRGB neden ayrı bir program")
        c.grid(row=5, column=0, sticky="ew")
        lbl = tk.Label(ci, text=(
            "OpenRGB açık kaynak ama C++ ile yazılmış büyük bir program; donanıma (USB, SMBus) yönetici sürücüleriyle "
            "erişiyor. Onu bu Python uygulamasının içine derleyip gömmek pratik değil ve her OpenRGB güncellemesinde "
            "bozulur. Bunun yerine RGB Studio onu arka planda kendisi yönetiyor: bulur, başlatır, izler, gerekirse "
            "yeniden başlatır ve istersen tamamen görünmez çalıştırır. Kullanıcı olarak OpenRGB ile hiç uğraşmazsın."),
            bg=CARD, fg=MUTED, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)

    def _set_priority_mode(self):
        self.s["priority_mode"] = bool(self.prio_var.get())
        self.wake.set()

    def _set_orgb_mode(self, m):
        self.s["orgb_mode"] = m
        self._paint_orgb_mode()
        if server_up(self.s["host"], self.s["port"]) and messagebox.askyesno(
                "RGB Studio", "Yeni başlatma şekli için OpenRGB şimdi yeniden başlatılsın mı?"):
            self._restart_openrgb()

    def _paint_orgb_mode(self):
        cur = self.s.get("orgb_mode", ORGB_MODES[1])
        for m, b in self.orgb_mode_btns.items():
            b.base_bg = ACC if m == cur else CARD2
            b.configure(bg=b.base_bg)

    def _update_server_page(self):
        st = self.orgb_state
        if self.orgb_user_stopped and not st.get("up"):
            text, col = "■  Durduruldu", MUTED
        elif st.get("up") and self.connected:
            text, col = f"●  Çalışıyor  ·  {self.dev_count} cihaz", GREEN
        elif st.get("up"):
            text, col = "●  Sunucu açık, bağlanılıyor…", ACC_H
        elif st.get("procs"):
            text, col = "●  OpenRGB açık ama sunucusu cevap vermiyor", PINK
        else:
            text, col = "●  Kapalı", PINK
        self.srv_state.configure(text=text, fg=col)
        watch = "açık" if self.s.get("orgb_watch", True) else "kapalı"
        self.srv_detail.configure(text=f"Adres {self.s['host']}:{self.s['port']}   ·   İşlem: "
                                       f"{st.get('pid') or '–'}   ·   Otomatik izleme: {watch}   ·   "
                                       f"Başlatma: {self.s.get('orgb_mode', ORGB_MODES[1])}")
        self.srv_path.configure(text=self.s.get("openrgb_path") or "Henüz bulunamadı. 'Konumu değiştir' ile OpenRGB.exe'yi seç.")
        devs = {}
        for z in self.zone_info:
            devs.setdefault(z["dev"], []).append(z["zone"])
        self.srv_devs.configure(text="\n".join(f"•  {d}   ({len(zs)} bölge)" for d, zs in
                                               sorted(devs.items(), key=lambda kv: tr_key(kv[0])))
                                or "Cihaz yok.")
        self._render_conflicts()

    # ================= Sistem sayfası =================
    def _build_system_page(self, pg):
        pg.rowconfigure(0, weight=1)
        pg.columnconfigure(0, weight=1)
        sf = ScrollFrame(pg)
        sf.grid(row=0, column=0, sticky="nsew")
        self.sys_inner = sf.inner
        self.sys_inner.columnconfigure(0, weight=1)

    def _render_system(self):
        inner = self.sys_inner
        for w in inner.winfo_children():
            w.destroy()

        c, ci = make_card(inner, "Tema")
        c.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        tabs = FlowFrame(ci)
        tabs.pack(fill="x", pady=(0, 10))
        tab = getattr(self, "theme_tab", "builtin")
        for key, text in (("builtin", "Hazır temalar"), ("mine", f"Temalarım ({len(self.user_themes)})")):
            flat_button(tabs, text, lambda k=key: self._set_theme_tab(k), bg=ACC if tab == key else CARD2,
                        hover=LINE, fg="#ffffff" if tab == key else TXT, padx=14, pady=6)
        flat_button(tabs, "＋  Yeni tema oluştur", lambda: self._theme_editor(None), bg=CARD2, hover=LINE, fg=TXT,
                    padx=14, pady=6)
        grid = FlowFrame(ci, gap=10)
        grid.pack(fill="x")
        items = [(n, BUILTIN_THEMES[n], False) for n in sorted(BUILTIN_THEMES, key=tr_key)] if tab == "builtin" else \
            [(t["name"], t["colors"], True) for t in sorted(self.user_themes, key=lambda t: tr_key(t["name"]))]
        if not items:
            tk.Label(grid, text="Henüz kendi temanı oluşturmadın. '＋ Yeni tema oluştur' ile başla.", bg=CARD, fg=MUTED,
                     font=FONT)
        current = self.s.get("theme", "Mor")
        for name, cols, mine in items:
            self._theme_tile(grid, name, cols, mine, name == current)
        grid.schedule()
        tabs.schedule()

        c, ci = make_card(inner, "Başlangıç")
        c.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        auto_var = tk.BooleanVar(value=autostart_enabled())

        def toggle_auto():
            ok, msg = set_autostart(auto_var.get())
            if not ok:
                messagebox.showerror("RGB Studio", f"Ayarlanamadı:\n{msg}")
            auto_var.set(autostart_enabled())

        purple_check(ci, auto_var, toggle_auto, "Windows açılınca otomatik başlat (yönetici olarak, onay sormadan)").pack(anchor="w")
        tray_var = tk.BooleanVar(value=self.s.get("keep_in_tray", True))
        purple_check(ci, tray_var, lambda: self.s.__setitem__("keep_in_tray", tray_var.get()),
                     "Pencereyi kapatınca arka planda (sistem tepsisinde) çalışsın").pack(anchor="w", pady=(6, 0))
        if self.tray is None:
            tk.Label(ci, text="Sistem tepsisi için pystray ve pillow paketleri gerekli.", bg=CARD, fg=PINK,
                     font=FONT).pack(anchor="w", pady=(4, 0))

        c, ci = make_card(inner, "İkon ve kısayol")
        c.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        lbl = tk.Label(ci, text=("Özel ikon: " + self.s["icon"]) if self.s.get("icon") else "Yerleşik RGB Studio ikonu",
                       bg=CARD, fg=TXT, font=FONT, anchor="w", justify="left")
        lbl.pack(fill="x")
        auto_wrap(lbl, ci)
        fr = FlowFrame(ci)
        fr.pack(fill="x", pady=(8, 0))
        flat_button(fr, "İkonu değiştir", self._change_icon, bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
        flat_button(fr, "Varsayılan ikon", lambda: self._set_icon(""), bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)
        flat_button(fr, "Masaüstüne kısayol oluştur", self._make_shortcut, bg=CARD2, hover=LINE, fg=TXT, padx=12, pady=5)

        c, ci = make_card(inner, "Paketler")
        c.grid(row=3, column=0, sticky="ew")
        missing = missing_packages()
        if missing:
            lbl = tk.Label(ci, text="Eksik: " + ", ".join(missing), bg=CARD, fg=PINK, font=FONT, anchor="w",
                           justify="left")
            lbl.pack(fill="x")
            auto_wrap(lbl, ci)
            flat_button(ci, "Eksik paketleri kur", lambda: self._install_deps(missing), padx=12, pady=5).pack(anchor="w", pady=(8, 0))
        else:
            tk.Label(ci, text="Hepsi kurulu ✓", bg=CARD, fg=GREEN, font=FONT).pack(anchor="w")

    def _set_theme_tab(self, key):
        self.theme_tab = key
        self._render_system()

    def _theme_tile(self, parent, name, cols, mine, current):
        tile = tk.Frame(parent, bg=cols["card"], padx=12, pady=10, highlightthickness=2,
                        highlightbackground=cols["accent"] if current else cols["line"])
        tk.Label(tile, text=name, bg=cols["card"], fg=cols["text"], font=FONT_B, anchor="w").pack(fill="x")
        sw = tk.Frame(tile, bg=cols["card"])
        sw.pack(fill="x", pady=8)
        for k, _ in THEME_KEYS:
            tk.Label(sw, text="", bg=cols[k], width=3, height=1, bd=0, highlightthickness=1,
                     highlightbackground=cols["line"]).pack(side="left", padx=1)
        bf = tk.Frame(tile, bg=cols["card"])
        bf.pack(fill="x")
        if current:
            tk.Label(bf, text="✓ Kullanılıyor", bg=cols["card"], fg=cols["accent"], font=FONT_S).pack(side="left")
        else:
            flat_button(bf, "Uygula", lambda n=name: self._apply_theme_name(n), bg=cols["accent"],
                        hover=cols["accent"], padx=10, pady=3).pack(side="left")
        if mine:
            flat_button(bf, "✎", lambda n=name: self._theme_editor(n), bg=cols["surface"], hover=cols["line"],
                        fg=cols["text"], padx=8, pady=3).pack(side="left", padx=(6, 0))
            flat_button(bf, "🗑", lambda n=name: self._delete_theme(n), bg=cols["surface"], hover=cols["line"],
                        fg=cols["text"], padx=8, pady=3).pack(side="left", padx=(6, 0))
        return tile

    def _theme_editor(self, name):
        """6 renkli palet ile tema oluştur / düzenle (canlı önizlemeli)."""
        old = next((t for t in self.user_themes if t["name"] == name), None)
        cols = dict(old["colors"] if old else self._theme_colors(self.s.get("theme", "Mor")))
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("Tema oluştur" if not old else "Temayı düzenle")
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text="Temanın adı", bg=CARD, fg=TXT, font=FONT, anchor="w").pack(fill="x")
        nvar = tk.StringVar(value=name or f"Temam {len(self.user_themes) + 1}")
        tk.Entry(win, textvariable=nvar, bg=CARD2, fg=TXT, insertbackground=TXT, relief="flat", font=FONT,
                 width=32).pack(fill="x", pady=(4, 12), ipady=5)
        body = tk.Frame(win, bg=CARD)
        body.pack(fill="x")
        rows = tk.Frame(body, bg=CARD)
        rows.grid(row=0, column=0, sticky="n")
        prev = tk.Frame(body, bg=CARD)
        prev.grid(row=0, column=1, sticky="n", padx=(20, 0))
        btns = {}

        def draw_preview():
            for w in prev.winfo_children():
                w.destroy()
            outer = tk.Frame(prev, bg=cols["bg"], padx=12, pady=12)
            outer.pack()
            tk.Label(outer, text="Önizleme", bg=cols["bg"], fg=cols["text"], font=FONT_B).pack(anchor="w")
            card_ = tk.Frame(outer, bg=cols["card"], padx=12, pady=10, highlightthickness=1,
                             highlightbackground=cols["line"])
            card_.pack(fill="x", pady=(8, 0))
            tk.Label(card_, text="KART BAŞLIĞI", bg=cols["card"], fg=_mixhex(cols["text"], cols["card"], 0.42),
                     font=FONT_S).pack(anchor="w")
            tk.Label(card_, text="Örnek yazı", bg=cols["card"], fg=cols["text"], font=FONT).pack(anchor="w", pady=4)
            row_ = tk.Frame(card_, bg=cols["surface"], padx=8, pady=6)
            row_.pack(fill="x")
            tk.Label(row_, text="Cihaz satırı", bg=cols["surface"], fg=cols["text"], font=FONT).pack(side="left")
            tk.Label(row_, text=" Düğme ", bg=cols["accent"], fg="#ffffff", font=FONT_S).pack(side="right")

        def pick(k):
            res = pick_color(self.root, hex_to_rgb(cols[k]), dict(THEME_KEYS)[k])
            if res:
                cols[k] = to_hex(res)
                btns[k].configure(bg=cols[k], activebackground=cols[k])
                draw_preview()

        for i, (k, label) in enumerate(THEME_KEYS):
            tk.Label(rows, text=label, bg=CARD, fg=TXT, font=FONT, width=10, anchor="w").grid(row=i, column=0, pady=4)
            btns[k] = tk.Button(rows, text="", bg=cols[k], activebackground=cols[k], width=8, relief="flat", bd=0,
                                cursor="hand2", command=lambda k=k: pick(k))
            btns[k].grid(row=i, column=1, pady=4, ipady=4)
        draw_preview()

        def save(apply_now):
            nm = str(nvar.get() or "").strip()
            if not nm:
                return
            if nm in BUILTIN_THEMES or any(t["name"] == nm and t is not old for t in self.user_themes):
                messagebox.showerror("RGB Studio", "Bu adla bir tema zaten var, başka bir ad seç.")
                return
            self._save_user_theme(name, nm, cols)
            win.destroy()
            if apply_now:
                self._apply_theme_name(nm)
            else:
                self._render_system()

        bf = tk.Frame(win, bg=CARD)
        bf.pack(fill="x", pady=(16, 0))
        flat_button(bf, "Kaydet ve uygula", lambda: save(True)).pack(side="right")
        flat_button(bf, "Kaydet", lambda: save(False), bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        flat_button(bf, "Vazgeç", win.destroy, bg=CARD2, hover=LINE, fg=TXT).pack(side="right")
        win.grab_set()

    def _save_user_theme(self, old_name, name, cols):
        t = next((t for t in self.user_themes if t["name"] == old_name), None)
        if t:
            t.update({"name": name, "colors": dict(cols)})
            if self.s.get("theme") == old_name:
                self.s["theme"] = name
        else:
            self.user_themes.append({"name": name, "colors": dict(cols)})
        self.s["user_themes"] = self.user_themes
        self.theme_tab = "mine"

    def _delete_theme(self, name):
        if not messagebox.askyesno("RGB Studio", f"'{name}' teması silinsin mi?"):
            return
        self._remove_user_theme(name)

    def _remove_user_theme(self, name):
        self.user_themes = [t for t in self.user_themes if t["name"] != name]
        self.s["user_themes"] = self.user_themes
        if self.s.get("theme") == name:
            self._apply_theme_name("Mor")
        else:
            self._render_system()

    def _change_icon(self):
        path = filedialog.askopenfilename(title="İkon seç", filetypes=[("Resim / ikon", "*.png *.ico"), ("Hepsi", "*.*")])
        if path:
            self._set_icon(os.path.normpath(path))

    def _set_icon(self, path):
        self.s["icon"] = path
        save_settings(self.s)
        apply_window_icon(self.root, path)
        if self.tray is not None:
            try:
                self.tray.icon = load_icon_image(path)
            except Exception:
                pass
        self._render_system()

    def _make_shortcut(self):
        ok, msg = create_shortcut(icon_for_shortcut(self.s.get("icon", "")))
        if ok:
            messagebox.showinfo("RGB Studio", "Masaüstüne 'RGB Studio' kısayolu oluşturuldu.")
        else:
            messagebox.showerror("RGB Studio", f"Kısayol oluşturulamadı:\n{msg}")

    # ================= Motor =================
    def _instance(self, key, cls, m):
        inst = self.instances.get(key)
        if inst is None or type(inst) is not cls or inst.n != m:
            inst = cls()
            inst.setup(m)
            self.instances[key] = inst
        return inst

    def _build_targets(self, client, zones, info, sel, fans, orders, test, flow, direction, layout, zone_cfg):
        """Aktif bölgeler + her LED'in yerleşimdeki konumu ve akış sırası. Sadece ayar değişince çalışır."""
        targets = []
        with self.lock:
            groups = {g["id"]: dict(g) for g in self.layout_groups}
        groups_of = {m: g["id"] for g in groups.values() for m in g["members"]}
        if client is not None:
            missing = [z for z in info if z["zid"] not in layout]
            if missing:
                new = default_layout(info, layout, fans)
                layout.update(new)
                with self.lock:
                    for k, v in new.items():
                        self.layout.setdefault(k, dict(v))
            for inf in info:
                zid = inf["zid"]
                testing = test is not None and test["zid"] == zid
                if zid not in zones or ((zid not in sel) and not testing):
                    continue
                d, z = zones[zid]
                n_phys = len(z.leds)
                if n_phys == 0:
                    continue
                cfg = zone_cfg.get(zid, {})
                vleds = int(cfg.get("vleds") or 0)
                resizable = inf["hi"] > inf["lo"]
                nr = vleds if (vleds > 0 and not resizable and not inf["mat"] and not testing) else n_phys
                box = layout.get(zid) or {"x": 100.0, "y": 100.0, "w": 200.0, "h": 50.0}
                fan = cfg.get("fan") if inf["fan_ok"] else None
                fan_on = bool(fan and fan.get("on")) and not inf["mat"]
                seq = radial = circles = None
                if fan_on:
                    pos, seq, radial, circles = fan_layout(nr, box, fan)
                    cpos = custom_positions(nr, box)
                    if cpos is not None:              # fan LED'leri elle yerleştirildi
                        pos = cpos
                else:
                    pos = led_positions(nr, inf["mat"], box)
                if nr == n_phys:
                    pmap = None
                elif n_phys == 1:
                    pmap = [0]
                else:
                    pmap = [min(nr - 1, int(i * nr / n_phys)) for i in range(n_phys)]
                notes = []
                if box.get("rot"):
                    notes.append("döndürülmüş")
                if box.get("rev"):
                    notes.append("ters çevrilmiş")
                if custom_positions(nr, box) is not None:
                    notes.append("özel LED yerleşimi")
                if box.get("dir") in DIRECTIONS and not groups_of.get(zid):
                    notes.append("yön: " + box["dir"].lower())
                label = f"{inf['title']}  ›  {inf['zone']}" + ("  ·  " + ", ".join(notes) if notes else "")
                shape = box4(box)
                if fan_on and circles:     # fan şekli: kutu, fanları saran kare / dikdörtgen olur
                    m_ = max(R for _, _, R in circles) * 1.2
                    shape = (min(cx - m_ for cx, _, _ in circles), min(cy - m_ for _, cy, _ in circles),
                             max(cx + m_ for cx, _, _ in circles) - min(cx - m_ for cx, _, _ in circles),
                             max(cy + m_ for _, cy, _ in circles) - min(cy - m_ for _, cy, _ in circles))
                    if custom_positions(nr, box) is not None:   # elle taşınan LED'ler kutunun dışında kalmasın
                        pad = 6.0
                        x0 = min([shape[0]] + [p_[0] - pad for p_ in pos])
                        y0 = min([shape[1]] + [p_[1] - pad for p_ in pos])
                        x1 = max([shape[0] + shape[2]] + [p_[0] + pad for p_ in pos])
                        y1 = max([shape[1] + shape[3]] + [p_[1] + pad for p_ in pos])
                        shape = (x0, y0, x1 - x0, y1 - y0)
                gid = groups_of.get(zid)
                if gid:
                    notes.append(f"grup: {groups[gid]['name']}")
                    label = f"{inf['title']}  ›  {inf['zone']}  ·  " + ", ".join(notes)
                tdir = (groups[gid].get("dir") if gid else box.get("dir")) or direction
                targets.append({
                    "dir": tdir if tdir in DIRECTIONS else direction, "gid": gid,
                    "custom": custom_positions(nr, box) is not None,
                    "id": zid, "zone": z, "dev": d, "dev_index": inf["dev_index"], "z_start": inf["z_start"],
                    "n": nr, "n_phys": n_phys, "pmap": pmap, "mat": inf["mat"],
                    "kind": "fan" if (inf["fan_ok"] and zid in fans) else ("matrix" if inf["mat"] else "linear"),
                    "slow": inf["slow"], "order": orders.get(zid, "RGB"), "test": testing, "dtype": inf["dtype"],
                    "keys": inf.get("keys", {}), "label": label,
                    "pos": pos, "seq": seq, "radial": radial, "circles": circles or [], "fan_on": fan_on,
                    "box4": shape, "rev": box.get("rev", False), "mul": cfg.get("bright", 100) / 100})
        if not targets:
            box = {"x": 100.0, "y": 270.0, "w": 800.0, "h": 80.0}
            targets = [{"id": "_onizleme", "zone": None, "dev": None, "dev_index": None, "z_start": 0,
                        "n": PREVIEW_LEDS, "n_phys": PREVIEW_LEDS, "pmap": None, "mat": None, "kind": "fan",
                        "slow": False, "order": "RGB", "test": False, "dtype": "", "keys": {},
                        "label": "Önizleme (OpenRGB bağlı değil)", "pos": led_positions(PREVIEW_LEDS, None, box),
                        "seq": None, "radial": None, "circles": [], "fan_on": False, "box4": box4(box),
                        "rev": False, "mul": 1.0, "dir": direction, "gid": None, "custom": False}]
        if flow == "Birleşik":
            # bütün cihazlar tek şerit: merkez, yerleşim alanının (ızgaradaki) merkez noktası
            u = projector([pt for tg in targets for pt in tg["pos"]], direction, center=tuple(self.layout_center))
            for tg in targets:
                tg["m"] = VIRTUAL
                tg["uidx"] = [int(round(u(px, py) * (VIRTUAL - 1))) for px, py in tg["pos"]]
            return targets
        # gruplar: gruptaki cihazlar tek şerit gibi, grubun yönüyle ve grubun ortasına göre akar
        for gid in {tg["gid"] for tg in targets if tg.get("gid")}:
            members = [tg for tg in targets if tg.get("gid") == gid]
            pts = [pt for tg in members for pt in tg["pos"]]
            gdir = members[0]["dir"]
            xs, ys = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
            u = projector(pts, gdir, center=((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
            for tg in members:
                tg["m"] = VIRTUAL
                tg["uidx"] = [int(round(u(px, py) * (VIRTUAL - 1))) for px, py in tg["pos"]]
        for tg in targets:
            if tg.get("gid"):
                continue
            n = tg["n"]
            direction = tg["dir"]
            center = direction in CENTER_DIRS
            if n == 1:
                tg["m"], tg["uidx"] = 12, [0]
                continue
            if tg.get("custom"):                    # elle yerleştirilen LED'ler: gerçek konuma göre
                # merkez = cihaz kutusunun ortası (LED'lerin dağılımına göre değil); sıra her LED'e ayrı
                bx, by, bw, bh = tg["box4"]
                u = projector(tg["pos"], direction, center=(bx + bw / 2, by + bh / 2))
                us = [u(px, py) for px, py in tg["pos"]]
                m = max(2, n)
            elif tg["mat"]:
                W, H = tg["mat"][0], tg["mat"][1]
                m = W if direction in ("Soldan sağa", "Sağdan sola") else \
                    H if direction in ("Yukarıdan aşağı", "Aşağıdan yukarı") else math.ceil(max(W, H) / 2) + 1
                u = projector(tg["pos"], direction)
                us = [u(px, py) for px, py in tg["pos"]]
            elif tg["fan_on"]:
                radial = tg["radial"]
                if center and 0.0 in radial and 1.0 in radial:          # iç + dış çerçeve: içten dışa
                    us = [r if direction == "Merkezden dışa" else 1 - r for r in radial]
                    m = 6
                else:
                    # başlangıç ve yön, fanları saran karenin ortasına göre hesaplanır
                    bx, by, bw, bh = tg["box4"]
                    mid = (bx + bw / 2, by + bh / 2)
                    ds = [math.hypot(px - mid[0], py - mid[1]) for px, py in tg["pos"]]
                    if center and max(ds) - min(ds) < 1e-3 * max(1.0, max(ds)):
                        # tek fan, tek halka: bütün LED'ler ortaya eşit uzaklıkta -> halkanın sırasına göre
                        us = []
                        for j, k in tg["seq"]:
                            c = (k - 1) / 2
                            dd = abs(j - c) / c if c > 0 else 0.0
                            us.append(dd if direction == "Merkezden dışa" else 1 - dd)
                        m = max(2, math.ceil(max(k for _, k in tg["seq"]) / 2) + 1)
                    else:
                        u = projector(tg["pos"], direction, center=mid)
                        us = [u(px, py) for px, py in tg["pos"]]
                        m = max(2, min(n, 48))
            else:                                                       # tek sıra LED: n/2 merkez
                us = linear_u(n, direction)
                if tg["rev"]:
                    us = us[::-1]
                m = math.ceil(n / 2) + (n % 2 == 0) if center else n
            tg["m"] = max(2, m)
            tg["uidx"] = [min(tg["m"] - 1, int(round(x * (tg["m"] - 1)))) for x in us]
        return targets

    def _render(self, tg, cls, t, dt, p, flow, vframe, gframes=None):
        if flow == "Birleşik":
            return [vframe[k] for k in tg["uidx"]]
        if tg.get("gid") and gframes and tg["gid"] in gframes:
            return [gframes[tg["gid"]][k] for k in tg["uidx"]]
        if tg["n"] == 1:   # 12V girişler (LED_C1/C2): efekti 12 LED'lik bir fanmış gibi hesapla, ilk LED'i al
            return [self._instance(tg["id"], cls, 12).frame(t, dt, p)[0]]
        cols = self._instance(tg["id"], cls, tg["m"]).frame(t, dt, p)
        return [cols[k] for k in tg["uidx"]]

    def _engine(self):
        start = last = time.perf_counter()
        client, zones, info, sig = None, {}, [], ()
        next_try, next_scan = 0.0, 0.0
        moded, auto_sized = set(), set()
        lanes, dev_bufs, pushed, push_time = {}, {}, {}, {}
        next_reassert = 0.0
        key_fx, click_fx, last_switch = [], [], 0.0
        spot_fx = []              # [(zaman, hedef id, LED no ya da None = bütün cihaz)]
        targets, tkey = [], None
        trails = {}                       # yoğunluk: her LED'in bir önceki gösterilen rengi
        locks, next_lock = {}, 0.0        # Caps/Num/Scroll Lock durumu
        host, port = self.s["host"], int(self.s["port"])

        if OpenRGBClient is None:
            self.uiq.put(("status", ("openrgb-python yüklü değil: Sistem > Eksik paketleri kur", "bad")))

        def stop_lanes():
            for ln in lanes.values():
                ln.stop()
            lanes.clear()
            dev_bufs.clear()
            pushed.clear()

        def drop(msg):
            nonlocal client, next_try, tkey
            stop_lanes()
            try:
                client.disconnect()
            except Exception:
                pass
            client, next_try, tkey = None, time.perf_counter() + 2.0, None
            self.connected = False
            self.uiq.put(("status", (msg, "bad")))

        def rescan(force=False):
            nonlocal zones, info, sig, tkey
            zones, info = scan_devices(client)
            for z in info:
                if (z["fan_ok"] and z["fan_hint"] and z["n"] == 0 and z["hi"] > z["lo"]
                        and z["zid"] not in auto_sized):
                    auto_sized.add(z["zid"])
                    zones[z["zid"]][1].resize(min(AUTO_FAN_LEDS, z["hi"]))
                    time.sleep(0.3)
                    client.update()
                    zones, info = scan_devices(client)
            new_sig = signature(info)
            if force or new_sig != sig:
                sig, tkey = new_sig, None
                moded.clear()
                stop_lanes()
                self.uiq.put(("devices", info))
                self.uiq.put(("status", (f"Bağlı  ·  {len(client.devices)} cihaz", "ok")))
            self.dev_count = len(client.devices)

        while self.running:
            now = time.perf_counter()
            dt, last, t = min(0.1, now - last), now, now - start

            # --- bağlantı ---
            if client is None and OpenRGBClient is not None and now >= next_try:
                try:
                    client = OpenRGBClient(host, port, "RGB Studio")
                    self.connected, self.connected_at = True, time.perf_counter()
                    rescan(force=True)
                    next_scan = now + RESCAN_EVERY
                except Exception:
                    client, next_try = None, now + 3.0
                    self.connected = False
                    self.uiq.put(("status", ("OpenRGB bekleniyor…", "wait")))

            # --- komutlar ---
            while True:
                try:
                    cmd = self.cmds.get_nowait()
                except queue.Empty:
                    break
                if cmd[0] == "resize" and client is not None and cmd[1] in zones:
                    try:
                        z = zones[cmd[1]][1]
                        if len(z.leds) != cmd[2]:
                            z.resize(cmd[2])
                            time.sleep(0.3)
                            client.update()
                            rescan()
                    except Exception as e:
                        self.uiq.put(("error", f"LED sayısı değiştirilemedi:\n{e}"))

            if client is not None and now >= next_scan:
                next_scan = now + RESCAN_EVERY
                try:
                    client.update()
                    rescan()
                except Exception:
                    drop("Bağlantı koptu, yeniden bağlanıyor…")
            if any(ln.error for ln in lanes.values()):
                drop("Bağlantı koptu, yeniden bağlanıyor…")

            # --- ayarların kopyası ---
            with self.lock:
                cls = self.effect_cls
                p = SimpleNamespace(**vars(self.params))
                bright = self.brightness if self.power else 0.0
                sel, fans = set(self.sel), set(self.fans)
                orders = dict(self.color_order)
                test = dict(self.test) if self.test else None
                react_kb, react_ms = self.react_kb, self.react_ms
                flow, direction, lver = self.flow, self.direction, self.layout_ver
                zone_cfg = {k: dict(v) for k, v in self.zone_cfg.items()}
                layout = {k: dict(v) for k, v in self.layout.items()}
                intensity = self.intensity
                react_cols = list(self.react_colors)
                lock_cfg, lock_col = dict(self.lock_keys), tuple(self.lock_color)

            if getattr(cls, "needs_audio", False):
                AUDIO.start()
            else:
                AUDIO.stop()

            key = (sig, client is not None, frozenset(sel), frozenset(fans), lver, flow, direction,
                   tuple(sorted(orders.items())), json.dumps(zone_cfg, sort_keys=True),
                   test["zid"] if test else None, len(layout))
            if key != tkey:
                targets = self._build_targets(client, zones, info, sel, fans, orders, test, flow, direction,
                                              layout, zone_cfg)
                tkey = key
                with self.lock:
                    self.scene_ui = [{"id": tg["id"], "label": tg["label"], "box4": tg["box4"], "pos": tg["pos"],
                                      "circles": tg["circles"]} for tg in targets]
                trails = {k: v for k, v in trails.items() if any(tg["id"] == k for tg in targets)}

            # --- klavye / fare tepkileri ---
            if react_kb != "Kapalı" or react_ms != "Kapalı":
                INPUT.start()
            for kind, data in (INPUT.drain() if INPUT.started else []):
                mode = react_kb if kind == "key" else react_ms
                if mode == "Mod değiştir" and now - last_switch > 0.4:
                    last_switch = now
                    self.uiq.put(("next_mode", None))
                elif mode == "Renk değiştir" and now - last_switch > 0.08 and react_cols:
                    # tepki renk listesinden sıradakine geç (paletteki işaretli renk sayısı kadar renk kullanılır)
                    last_switch = now
                    with self.lock:
                        self.react_idx += 1
                        k = max(1, len(self.params.colors))
                        on = [tuple(react_cols[(self.react_idx + j) % len(react_cols)]) for j in range(k)]
                        self.params.colors, self.params.c1 = on, on[0]
                        self.params.c2 = on[1] if len(on) > 1 else on[0]
                        p = SimpleNamespace(**vars(self.params))
                elif mode == KB_KEY and kind == "key":
                    for tg in targets:
                        if tg["dtype"] in ("KEYBOARD", "KEYPAD"):
                            idx = next((tg["keys"][c] for c in data if c in tg["keys"]), None)
                            if idx is not None:
                                spot_fx.append((now, tg["id"], idx))
                                break
                elif mode in (MS_ALL, MS_KEY) and kind == "click":
                    mice = [tg for tg in targets if tg["dtype"] == "MOUSE"]
                    if mode == MS_ALL:
                        spot_fx.extend((now, tg["id"], None) for tg in mice)
                    else:
                        hit = next(((tg, i) for tg in mice for i in [mouse_led_for(tg["keys"], data)]
                                    if i is not None), None)
                        if hit:
                            spot_fx.append((now, hit[0]["id"], hit[1]))
                        elif mice:        # LED adları düğmeyi söylemiyorsa: tek LED'li bölgeyi / ilk bölgeyi yak
                            small = min(mice, key=lambda tg: tg["n"])
                            spot_fx.append((now, small["id"], None))
                elif mode == KB_WAVE and kind == "key":
                    origin = None
                    for tg in targets:
                        if tg["dtype"] in ("KEYBOARD", "KEYPAD"):
                            idx = next((tg["keys"][c] for c in data if c in tg["keys"]), None)
                            if idx is not None:
                                origin = tg["pos"][idx]
                                break
                            x, y, w, h = tg["box4"]
                            origin = origin or (x + w / 2, y + h / 2)
                    if origin:
                        key_fx.append((now, origin))
            spot_fx[:] = [f for f in spot_fx if now - f[0] < SPOT_TIME][-48:]
            key_fx[:] = [f for f in key_fx if now - f[0] < 1.2][-24:]
            click_fx[:] = [f for f in click_fx if now - f[0] < 1.2][-8:]
            fx = key_fx + click_fx

            # --- kareyi hesapla ---
            vframe = None
            if flow == "Birleşik":
                try:
                    vframe = self._instance("_sahne", cls, VIRTUAL).frame(t, dt, p)
                except Exception:
                    vframe = [BLACK] * VIRTUAL
            gframes = {}
            if flow != "Birleşik":
                for gid in {tg.get("gid") for tg in targets if tg.get("gid")}:
                    try:
                        gframes[gid] = self._instance("_grup:" + gid, cls, VIRTUAL).frame(t, dt, p)
                    except Exception:
                        gframes[gid] = [BLACK] * VIRTUAL
            with self.lock:
                probe = self.led_probe
            with self.lock:
                ri = self.react_idx
            ripple_col = tuple(react_cols[ri % len(react_cols)]) if react_cols else mix(p.c2, WHITE, 0.3)
            # Caps / Num / Scroll Lock durumu (sadece açıldıysa, 5 kez/sn)
            if any(lock_cfg.values()) and now >= next_lock:
                next_lock = now + 0.2
                locks = read_lock_keys()
            # yoğunluk: %100 = anında geçiş; azaldıkça LED önce kısmen yanar, eski LED yavaşça söner
            tau = intensity_tau(intensity * 100)
            a_dn = 1.0 - math.exp(-dt / tau) if tau > 1e-3 else 1.0
            a_up = 1.0 - math.exp(-dt / (tau * 0.35)) if tau > 1e-3 else 1.0
            preview = {}
            for tg in targets:
                n = tg["n"]
                if tg["test"]:
                    k = max(0, min(n, int(test["leds"])))
                    cols = [(255, 0, 0)] * k + [BLACK] * (n - k)
                else:
                    try:
                        raw = self._render(tg, cls, t, dt, p, flow, vframe, gframes)
                    except Exception:
                        raw = [BLACK] * n
                    b = bright * tg["mul"]
                    cols = [(r * b, g * b, bl * b) for r, g, bl in raw]
                    if a_dn < 1.0:
                        prev = trails.get(tg["id"])
                        if prev is None or len(prev) != n:
                            prev = cols
                        else:
                            prev = [tuple(o + (c - o) * (a_up if c > o else a_dn) for o, c in zip(pc, nc))
                                    for pc, nc in zip(prev, cols)]
                        trails[tg["id"]] = prev
                        cols = prev
                    if bright > 0 and fx:
                        cols = ripple_overlay(cols, tg["pos"], fx, now, ripple_col)
                    if bright > 0 and spot_fx:
                        for t0, tid, idx in spot_fx:
                            if tid != tg["id"]:
                                continue
                            k = max(0.0, 1 - (now - t0) / SPOT_TIME) ** 1.5
                            cols = list(cols)
                            for j in (range(n) if idx is None else (idx,)):
                                if j < n:
                                    cols[j] = mix(cols[j], ripple_col, k)
                    if bright > 0 and tg["dtype"] in ("KEYBOARD", "KEYPAD") and locks:
                        cols = list(cols)
                        for name, on in locks.items():
                            idx = tg["keys"].get(name + " lock")
                            if on and lock_cfg.get(name) and idx is not None and idx < n:
                                cols[idx] = lock_col
                    if probe and probe[0] == tg["id"]:       # LED yerleşimi: seçilen LED'i göster
                        cols = [(18, 18, 18)] * n
                        if 0 <= probe[1] < n:
                            cols[probe[1]] = (255, 255, 255)
                    cols = [(clamp(r), clamp(g), clamp(bl)) for r, g, bl in cols]
                preview[tg["id"]] = cols
                if tg["zone"] is not None and client is not None:
                    di = tg["dev_index"]
                    if di not in dev_bufs:
                        dev_bufs[di] = [rgb_of(c) for c in (getattr(tg["dev"], "colors", None) or [])] or \
                            [BLACK] * len(getattr(tg["dev"], "leds", []) or [0] * (tg["z_start"] + n))
                    buf = dev_bufs[di]
                    np_ = tg["n_phys"]
                    if len(buf) < tg["z_start"] + np_:
                        buf.extend([BLACK] * (tg["z_start"] + np_ - len(buf)))
                    phys = cols if tg["pmap"] is None else [cols[k] for k in tg["pmap"]]
                    order = tg["order"]
                    buf[tg["z_start"]:tg["z_start"] + np_] = [reorder(c, order) for c in phys]
            with self.lock:
                self.preview = preview

            # --- cihazlara gönder: her cihaz kendi kanalından, en son kare ---
            if client is not None:
                slow_devs = {tg["dev_index"] for tg in targets if tg["slow"]}
                for tg in targets:
                    di = tg["dev_index"]
                    if tg["dev"] is not None and di not in moded:
                        try:
                            tg["dev"].set_custom_mode()
                        except Exception:
                            try:
                                tg["dev"].set_mode("direct")
                            except Exception:
                                pass
                        moded.add(di)
                # öncelik: başka bir ışık programı açıkken cihazları sık sık yeniden bizim moda alır ve
                # değişmeyen kareyi de 10 kez/sn tekrar yazar -> diğer programın yazdığı renk hemen ezilir
                fight = bool(self.conflicts) and self.s.get("priority_mode", True)
                if fight and now >= next_reassert:
                    next_reassert = now + 3.0
                    moded.clear()
                repush = 0.1 if fight else 2.0
                for di, buf in dev_bufs.items():
                    tb = tuple(buf)
                    if tb == pushed.get(di) and now - push_time.get(di, 0.0) < repush:
                        continue
                    ln = lanes.get(di)
                    if ln is None:
                        ln = Lane(host, port, di, 0.05 if di in slow_devs else 0.0)
                        ln.start()
                        lanes[di] = ln
                    ln.push(list(buf))
                    pushed[di], push_time[di] = tb, now

            # --- bekle: kare süresi dolana kadar ya da bir değişiklik/vuruş olana kadar ---
            remaining = 1.0 / FPS - (time.perf_counter() - now)
            if remaining > 0:
                self.wake.wait(remaining)
            self.wake.clear()

        AUDIO.stop()
        stop_lanes()
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass

    # ================= Ekran yenileme =================
    def _tick(self):
        self.ui_beat = time.time()            # arayüz yaşıyor (tek kopya kilidi bunu kontrol eder)
        while True:
            try:
                kind, data = self.uiq.get_nowait()
            except queue.Empty:
                break
            if kind == "status":
                self._set_status(*data)
            elif kind == "devices":
                self._on_devices(data)
            elif kind == "error":
                messagebox.showerror("RGB Studio", data)
            elif kind == "next_mode":
                self._next_mode()
            elif kind == "colors":
                self._render_palette()
            elif kind == "tray":
                self._tray_action(data)
            elif kind == "openrgb_restart?":
                self._ask_restart_openrgb()
            elif kind == "openrgb_locate?":
                self._locate_openrgb()
            elif kind == "deps_done":
                self._deps_done(*data)

        self._tickn += 1
        try:
            visible = str(self.root.state()) not in ("withdrawn", "iconic")
        except Exception:
            visible = True
        if visible:
            if self.page in ("preview", "layout"):
                with self.lock:
                    scene, preview = list(self.scene_ui), dict(self.preview)
                (self.preview_view if self.page == "preview" else self.layout_view).draw(scene, preview)
            if self._tickn % 3 == 0:
                with self.lock:
                    first = next(iter(self.preview.values()), [])
                k = len(self.strip_items)
                for i, it in enumerate(self.strip_items):
                    c = first[int(i * len(first) / k)] if first else mix(hex_to_rgb(ACC), hex_to_rgb(PINK), i / k)
                    hx = to_hex(c)
                    if self._strip_last.get(i) != hx:
                        self.strip.itemconfigure(it, fill=hx)
                        self._strip_last[i] = hx
            if self.page == "fan" and self._tickn % 25 == 1:
                self._update_fan_page()
            if self.page == "server" and self._tickn % 12 == 1:
                self._update_server_page()
            if self._tickn % 10 == 0:
                cls = self.effect_cls
                self.react_hint.configure(text=INPUT.error or "")
                if getattr(cls, "needs_audio", False):
                    self.hint.configure(text=AUDIO.error or f"♪  Bilgisayarda çalan sesi dinliyor"
                                        f"{' (' + AUDIO.backend + ')' if AUDIO.backend else ''}. Bir şarkı aç.",
                                        fg=PINK if AUDIO.error else ACC_H)
                else:
                    self.hint.configure(text="")
        if self.running:
            self.root.after(40, self._tick)


    # ================= Tepsi, OpenRGB başlatıcı, paketler =================
    def _start_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except Exception:
            return
        try:
            img = load_icon_image(self.s.get("icon", ""))

            def post(action):
                return lambda icon, item: self.uiq.put(("tray", action))

            menu = pystray.Menu(pystray.MenuItem("RGB Studio'yu göster", post("show"), default=True),
                                pystray.MenuItem("Işıkları aç / kapat", post("power")),
                                pystray.MenuItem("Çıkış", post("quit")))
            self.tray = pystray.Icon("RGB Studio", img, "RGB Studio", menu)
            self.tray.run_detached()
        except Exception:
            self.tray = None

    def _tray_action(self, action):
        if action == "show":
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        elif action == "power":
            self._toggle_power()
        elif action == "quit":
            self._quit()

    def _on_window_close(self):
        if self.tray is not None and self.s.get("keep_in_tray", True):
            self.root.withdraw()
            if not self.s.get("tray_told"):
                self.s["tray_told"] = True
                try:
                    self.tray.notify("Arka planda çalışmaya devam ediyor. Saatin yanındaki mor simgeden açabilirsin.",
                                     "RGB Studio")
                except Exception:
                    pass
        else:
            self._quit()

    def _launcher(self):
        """OpenRGB bekçisi: kapanırsa, cevap vermezse ya da hiç cihaz bulamazsa kendiliğinden (yeniden) başlatır."""
        if sys.platform != "win32":
            return
        asked_locate, last_search = False, 0.0
        down_since = zero_since = None
        last_restart = 0.0
        while self.running:
            try:
                host, port = self.s["host"], int(self.s["port"])
                up = server_up(host, port)
                procs = openrgb_processes()
                now = time.time()
                self.orgb_state = {"up": up, "procs": len(procs), "pid": procs[0].pid if procs else None}
                if self.s.get("orgb_watch", True) and not self.orgb_user_stopped:
                    if not up:
                        zero_since = None
                        if not procs:
                            exe = self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None
                            if not exe and now - last_search > 60:
                                last_search = now
                                exe = find_openrgb(self.s.get("openrgb_path", ""))
                            if exe:
                                self.s["openrgb_path"] = exe
                                self._start_openrgb(exe)
                                last_restart, down_since = now, now
                                time.sleep(8)
                                continue
                            if not asked_locate:
                                asked_locate = True
                                self.uiq.put(("openrgb_locate?", None))
                        else:
                            down_since = down_since or now
                            if now - down_since > 25 and now - last_restart > 120:
                                last_restart, down_since = now, None
                                self.uiq.put(("status", ("OpenRGB sunucusu cevap vermiyor, yeniden başlatılıyor…", "wait")))
                                self._restart_openrgb(wait=True)
                                time.sleep(8)
                                continue
                    else:
                        down_since = None
                        if self.connected and self.dev_count == 0:
                            zero_since = zero_since or now
                            if now - zero_since > 40 and now - last_restart > 300:
                                last_restart, zero_since = now, None
                                self.uiq.put(("status", ("OpenRGB hiç cihaz bulamadı, yeniden başlatılıyor…", "wait")))
                                self._restart_openrgb(wait=True)
                                time.sleep(8)
                                continue
                        else:
                            zero_since = None
            except Exception:
                pass
            for _ in range(6):
                if not self.running:
                    return
                time.sleep(0.5)

    def _conflict_watch(self):
        """Çakışan ışık programlarını izler; istenirse kapatır; önceliği yükseltir."""
        while self.running:
            try:
                conf = find_conflicts()
                self.conflicts = conf
                if self.s.get("priority_mode", True):
                    raise_priority([p.pid for p in openrgb_processes()])
                if conf and self.s.get("auto_close_conflicts"):
                    n = close_processes([pid for c in conf for pid, _ in c["procs"]])
                    if n:
                        self.uiq.put(("status", (f"Çakışan ışık programı kapatıldı: "
                                                 f"{', '.join(c['app'] for c in conf)}", "ok")))
                        self.conflicts = find_conflicts()
            except Exception:
                pass
            for _ in range(8):
                if not self.running:
                    return
                time.sleep(0.5)

    def _close_conflict(self, app=None):
        targets = [c for c in self.conflicts if app is None or c["app"] == app]
        if not targets:
            return
        names = ", ".join(c["app"] for c in targets)
        extra = ""
        if any(c["app"] == "SteelSeries GG" for c in targets):
            extra = "\n\nNot: SteelSeries GG kapanınca Sonar ses ayarları ve GG'deki makrolar da kapanır."
        if not messagebox.askyesno("RGB Studio", f"{names} kapatılsın mı?{extra}"):
            return
        pids = [pid for c in targets for pid, _ in c["procs"]]

        def work():
            close_processes(pids)
            self.conflicts = find_conflicts()
            self.uiq.put(("status", (f"Kapatıldı: {names}", "ok")))
        threading.Thread(target=work, daemon=True).start()

    def _render_conflicts(self):
        key = tuple((c["app"], tuple(n for _, n in c["procs"])) for c in self.conflicts)
        if key == self._conf_key:
            return
        self._conf_key = key
        box = self.conf_box
        for w in box.winfo_children():
            w.destroy()
        if not self.conflicts:
            tk.Label(box, text="✓  Işıkları etkileyen başka bir program açık değil.", bg=CARD, fg=GREEN, font=FONT,
                     anchor="w").pack(fill="x")
            return
        tk.Label(box, text="Bu programlar da ışıklara yazıyor; açık kaldıkça renkler arada değişebilir:", bg=CARD,
                 fg=PINK, font=FONT, anchor="w").pack(fill="x", pady=(0, 6))
        for c in self.conflicts:
            row = tk.Frame(box, bg=CARD2, padx=14, pady=8)
            row.pack(fill="x", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=c["app"], bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            procs = ", ".join(sorted({n for _, n in c["procs"]}, key=str.lower))
            tk.Label(row, text=procs, bg=CARD2, fg=MUTED, font=FONT, anchor="w").grid(row=1, column=0, sticky="w")
            flat_button(row, "Kapat", lambda a=c["app"]: self._close_conflict(a), padx=14, pady=4).grid(
                row=0, column=1, rowspan=2)
        if len(self.conflicts) > 1:
            flat_button(box, "Hepsini kapat", lambda: self._close_conflict(None), padx=14, pady=5).pack(
                anchor="w", pady=(8, 0))

    def _start_openrgb(self, exe):
        try:
            launch_openrgb(exe, self.s["port"], hidden=self.s.get("orgb_mode") == ORGB_MODES[0])
            self.uiq.put(("status", ("OpenRGB başlatılıyor…", "wait")))
        except Exception as e:
            self.uiq.put(("error", f"OpenRGB başlatılamadı:\n{e}"))

    def _restart_openrgb(self, wait=False):
        self.orgb_user_stopped = False

        def work():
            procs = openrgb_processes()
            exe = None
            for pr in procs:
                try:
                    exe = exe or pr.exe()
                except Exception:
                    pass
            exe = exe or (self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None) \
                or find_openrgb(self.s.get("openrgb_path", ""))
            stop_openrgb()
            if exe:
                self.s["openrgb_path"] = exe
                self._start_openrgb(exe)
            else:
                self.uiq.put(("openrgb_locate?", None))
        if wait:
            work()
        else:
            threading.Thread(target=work, daemon=True).start()

    def _stop_openrgb_user(self):
        self.orgb_user_stopped = True                  # bekçi kendiliğinden açmasın
        threading.Thread(target=stop_openrgb, daemon=True).start()
        self._set_status("OpenRGB durduruldu", "wait")

    def _start_openrgb_user(self):
        self.orgb_user_stopped = False
        if server_up(self.s["host"], self.s["port"]):
            return
        exe = self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else find_openrgb("")
        if exe:
            self.s["openrgb_path"] = exe
            threading.Thread(target=self._start_openrgb, args=(exe,), daemon=True).start()
        else:
            self._locate_openrgb()

    def _ask_restart_openrgb(self):
        if messagebox.askyesno("RGB Studio", "OpenRGB açık ama SDK sunucusu kapalı.\n\n"
                                             "Kapatıp sunucusu açık şekilde yeniden başlatayım mı?"):
            self._restart_openrgb()

    def _locate_openrgb(self):
        messagebox.showinfo("RGB Studio", "OpenRGB.exe bulunamadı. Açılan pencereden OpenRGB.exe dosyasını seç,\n"
                                          "konumu kaydedilir ve bir daha sorulmaz.")
        path = filedialog.askopenfilename(title="OpenRGB.exe dosyasını seç",
                                          filetypes=[("OpenRGB", "OpenRGB.exe"), ("Programlar", "*.exe")])
        if path:
            self.s["openrgb_path"] = os.path.normpath(path)
            save_settings(self.s)
            if server_up(self.s["host"], self.s["port"]):
                return
            if openrgb_processes():
                self._restart_openrgb()
            else:
                self._start_openrgb(self.s["openrgb_path"])

    def _check_deps(self):
        missing = missing_packages()
        if not missing or self.s.get("deps_declined") == missing:
            return
        if messagebox.askyesno("RGB Studio", "Bazı özellikler için şu paketler eksik:\n\n  " + "\n  ".join(missing) +
                               "\n\nŞimdi otomatik kurayım mı? (internet gerekir, 1-2 dakika sürebilir)"):
            self._install_deps(missing)
        else:
            self.s["deps_declined"] = missing

    def _install_deps(self, pkgs):
        self._set_status("Paketler kuruluyor…", "wait")
        threading.Thread(target=lambda: self.uiq.put(("deps_done", pip_install(pkgs))), daemon=True).start()

    def _deps_done(self, ok, output):
        if ok:
            if messagebox.askyesno("RGB Studio", "Paketler kuruldu. Program yeniden başlatılsın mı?"):
                relaunch(["--restarted"])
                self._quit()
        else:
            messagebox.showerror("RGB Studio", "Kurulum başarısız oldu:\n\n" + output)

    def _quit(self):
        if self._quitting:
            return
        self._quitting = True
        self.running = False
        self.wake.set()
        with self.lock:
            self.s.update({
                "speed": round(self.params.speed, 3), "brightness": round(self.brightness * 100),
                "effect": self.effect_cls.name, "mode": self.mode_key, "selected": sorted(self.sel),
                "fans": sorted(self.fans), "custom_modes": self.custom_modes, "favorites": list(self.favorites),
                "intensity": int(round(self.intensity * 100)), "react_colors": [list(c) for c in self.react_colors],
                "lock_keys": dict(self.lock_keys), "lock_color": list(self.lock_color),
                "layout_presets": self.layout_presets,
                "color_order": self.color_order, "react_kb": self.react_kb, "react_ms": self.react_ms,
                "palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette],
                "flow": self.flow, "direction": self.direction, "layout": self.layout, "zone_cfg": self.zone_cfg,
                "c1": list(self.params.c1), "c2": list(self.params.c2),
            })
        save_settings(self.s)
        FAN.stop(wait=3.0)
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.after(150, self.root.destroy)


def kill_other_instances():
    """Bu bilgisayarda açık olan diğer RGB Studio kopyalarını kapatır."""
    try:
        import psutil
        me = os.getpid()
        procs = []
        for pr in psutil.process_iter(["pid", "name", "cmdline"]):
            name = (pr.info.get("name") or "").lower()
            args = [str(x).lower() for x in (pr.info.get("cmdline") or [])]
            is_us = name.startswith(("python", "py.exe", "py")) and any(
                os.path.basename(x).startswith("rgb_studio") and x.endswith((".py", ".pyw")) for x in args)
            if pr.info["pid"] != me and is_us:
                try:
                    pr.terminate()
                    procs.append(pr)
                except Exception:
                    pass
        gone, alive = psutil.wait_procs(procs, timeout=5)
        for pr in alive:
            try:
                pr.kill()
            except Exception:
                pass
        return True
    except Exception:
        return False


def replace_old_version():
    """Devri bilmeyen eski bir sürüm (ör. v8) tepside açıksa sorup kapatır."""
    r = tk.Tk()
    r.withdraw()
    ok = messagebox.askyesno("RGB Studio", "RGB Studio'nun eski bir sürümü arka planda açık (saatin yanındaki mor "
                                           "simge).\n\nOnu kapatıp yeni sürümü açayım mı?")
    r.destroy()
    if not ok:
        return False
    return kill_other_instances()


_CRASH_FILE = {}


def enable_crash_diagnostics(get_beat):
    """Program log yazamadan kapanırsa ya da donarsa bile iz kalsın:
    - faulthandler: Tk / Python iç çökmesinde bütün iş parçacıklarının yığınını dosyaya yazar
    - donma bekçisi: arayüz 10 sn cevap vermezse ana iş parçacığının o anki yerini yazar
    - iş parçacığı hataları (motor vb.) da kaydedilir"""
    try:
        import faulthandler
        os.makedirs(LOG_DIR, exist_ok=True)
        for old in os.listdir(LOG_DIR):            # önceki çalıştırmalardan kalan boş çökme dosyaları
            if old.startswith("cokme_"):
                p_ = os.path.join(LOG_DIR, old)
                try:
                    with open(p_, encoding="utf-8", errors="ignore") as fh:
                        if len(fh.read().strip().splitlines()) <= 1:
                            fh.close()
                            os.remove(p_)
                except OSError:
                    pass
        path = os.path.join(LOG_DIR, time.strftime("cokme_%Y-%m-%d_%H-%M-%S.log"))
        f = open(path, "w", encoding="utf-8")
        f.write(f"RGB Studio {APP_VERSION} - bu dosya sadece program aniden kapanırsa dolar\n")
        f.flush()
        faulthandler.enable(file=f, all_threads=True)
        _CRASH_FILE.update(path=path, file=f, size=f.tell())
    except Exception:
        pass

    def thread_hook(args):
        try:
            import traceback
            write_log("".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
                      f"iş parçacığı: {getattr(args.thread, 'name', '?')}")
        except Exception:
            pass
    threading.excepthook = thread_hook

    def watch():
        import traceback
        main_id = threading.main_thread().ident
        reported = False
        while True:
            time.sleep(2.0)
            beat = get_beat()
            if beat is None:
                continue
            stuck = time.time() - beat
            if stuck > 10 and not reported:
                reported = True
                frame = sys._current_frames().get(main_id)
                stack = "".join(traceback.format_stack(frame)) if frame else "(yığın alınamadı)"
                try:
                    write_log(f"Arayüz {stuck:.0f} sn'dir cevap vermiyor. Ana iş parçacığı şu anda burada:\n{stack}",
                              "donma")
                except Exception:
                    pass
            elif stuck < 3:
                reported = False
    threading.Thread(target=watch, daemon=True, name="donma-bekcisi").start()


def shutdown_process():
    """Program hangi yoldan biterse bitsin: fanları BIOS'a ver, tepsi simgesini kaldır, işlemi sonlandır.
    (Önceden arayüz çökünce tepsi simgesi işlemi açık tutuyor, yeni sürüm açılamıyordu.)"""
    try:
        FAN.stop(wait=2.0)
    except BaseException:
        pass
    try:                                   # düzgün kapandı: boş kalan çökme dosyasını sil
        import faulthandler
        faulthandler.disable()
        f = _CRASH_FILE.get("file")
        if f is not None:
            f.close()
            if os.path.getsize(_CRASH_FILE["path"]) <= _CRASH_FILE.get("size", 0):
                os.remove(_CRASH_FILE["path"])
    except BaseException:
        pass
    app = APP_HOLDER.get("app")
    if app is not None and getattr(app, "tray", None) is not None:
        try:
            app.tray.stop()
        except BaseException:
            pass


def _force_exit_later(delay):
    time.sleep(delay)
    shutdown_process()
    os._exit(0)


APP_HOLDER = {}


def main():
    # 1) yönetici değilsek bir kez onay isteyip yönetici olarak yeniden aç
    if sys.platform == "win32" and not is_admin() and "--elevated" not in sys.argv:
        try:
            if restart_as_admin([a for a in sys.argv[1:] if a not in ("--elevated", "--restarted")]):
                return
        except Exception:
            pass          # onay verilmezse normal yetkiyle devam (fan kontrolü ve RAM çalışmayabilir)
    # 2) tek kopya: aynı sürüm açıksa onu öne getir; farklı sürüm açıksa o kapanır, bu açılır
    holder = APP_HOLDER
    post = lambda msg: holder["app"].uiq.put(("tray", msg)) if "app" in holder else None

    def alive():
        app = holder.get("app")
        return app is None or time.time() - getattr(app, "ui_beat", time.time()) < 20
    wait = 8.0 if ("--elevated" in sys.argv or "--restarted" in sys.argv) else 0.0
    got = claim_single_instance(lambda: post("show"), wait, on_replace=lambda: post("quit"), alive=alive)
    if got == "stuck":                       # eski kopya takılı kalmış (ör. arayüzü çökmüş): kapat, yerine geç
        kill_other_instances()
        got = claim_single_instance(lambda: post("show"), 10.0, on_replace=lambda: post("quit"), alive=alive)
    if got == "old" and replace_old_version():
        got = claim_single_instance(lambda: post("show"), 10.0, on_replace=lambda: post("quit"), alive=alive)
    if got is not True:
        return
    set_app_id()
    enable_crash_diagnostics(lambda: getattr(holder.get("app"), "ui_beat", None))
    root = tk.Tk()
    holder["app"] = App(root)
    root.mainloop()


LOG_DIR = os.path.join(APP_DIR, "loglar")
_LOG_FILE = {}


def write_log(text, where=""):
    """Hataları 'loglar' klasörüne yazar. Her çalıştırmanın ilk hatası yeni bir dosya açar:
    loglar/hata_2026-12-05_22-16-35.log  (aynı çalıştırmadaki sonraki hatalar aynı dosyaya eklenir)."""
    os.makedirs(LOG_DIR, exist_ok=True)
    path = _LOG_FILE.get("path")
    if not path:
        path = os.path.join(LOG_DIR, time.strftime("hata_%Y-%m-%d_%H-%M-%S.log"))
        _LOG_FILE["path"] = path
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')}  sürüm {APP_VERSION}"
                f"{'  (' + where + ')' if where else ''} =====\n{text}\n")
    return path


def report_crash(exc_text):
    try:
        path = write_log(exc_text)
    except OSError:
        path = "(yazılamadı)"
    try:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("RGB Studio", "Program bir hatayla karşılaştı.\n\nAyrıntılar şu dosyaya yazıldı:\n"
                             f"{path}\n\nBu dosyayı programı sana veren kişiye gönderirsen düzeltilebilir.\n\n{exc_text[-600:]}")
        r.destroy()
    except Exception:
        pass


if __name__ == "__main__":
    import traceback
    try:
        main()
    except Exception:
        report_crash(traceback.format_exc())
    finally:
        shutdown_process()
        os._exit(0)          # arka planda kalan iş parçacıkları (tepsi vb.) işlemi açık tutmasın
