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
        c = p.c1 if int(x) % 2 == 0 else p.c2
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
        return [mix(p.c1, p.c2, (math.sin(2 * math.pi * (i / n + t * 0.15 * p.speed)) + 1) / 2) for i in range(n)]


class HalfSpin(Effect):
    name = "Çift renk dönüşü"

    def frame(self, t, dt, p):
        n = self.n
        off = t * p.speed * 0.5
        return [p.c1 if ((i / n + off) % 1) < 0.5 else p.c2 for i in range(n)]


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
        return [p.c1 if (i + step) % 3 == 0 else scale(p.c2, 0.08) for i in range(self.n)]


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
        step = int(t * p.speed * n * 0.8) % (2 * n)
        if step < n:
            return [p.c1 if i <= step else p.c2 for i in range(n)]
        step -= n
        return [p.c2 if i <= step else p.c1 for i in range(n)]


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
                self.col[i] = random.choice((p.c1, p.c2))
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
            self.drops.append([random.randrange(n), 0.0, random.choice((p.c1, p.c2))])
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
        cols = (p.c1, p.c2, hsv(t * 0.1))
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
                    out[i] = add(out[i], scale(cols[b[2]], k))
        return out


class Snake(Effect):
    name = "Yılan"

    def frame(self, t, dt, p):
        n = self.n
        head = int(t * p.speed * n * 0.4) % n
        length = max(2, n // 4)
        out = [BLACK] * n
        for j in range(length):
            out[(head - j) % n] = scale(mix(p.c1, p.c2, j / length), 1 - 0.7 * j / length)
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


EFFECTS += [
    Plasma, Disco, Neon, Candle, Sunset, Forest, Cyberpunk, Ice, Galaxy, BlueFire, Bounce, Snake, Fill,
    CenterWave, Radar, PulseTrain, MatrixRain, Christmas, RedWhite, Glitch, RainbowStars, SineWave,
    DualScanner, ColorBlocks, RainbowStrobe, Waterfall, Pastel, ShootingStar,
]




# ----------------------------------------------------------------------------
# Şarkı modu: bilgisayarda çalan sesi dinleyip analiz eder
# ----------------------------------------------------------------------------
import queue
import warnings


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
        return "Şarkı modu için ses kütüphanesi bulunamadı. Ayarlar (⚙) > Eksik paketleri kur."
    return f"Ses yakalanamadı ({msg}), yeniden deneniyor…"


BLOCK = 1024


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

    def _empty(self):
        return {"level": 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0, "bands": [0.0] * self.BANDS}

    def start(self):
        self.active = True
        if not self.started:
            self.started = True
            threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.active = False

    def snapshot(self):
        now = time.perf_counter()
        with self.lock:
            s = dict(self.state) if now - self.updated < 0.4 else self._empty()
            bt, beats = self.beat_time, self.beats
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
        fftcache = {}

        def analyser(rate):
            if rate not in fftcache:
                freqs = np.fft.rfftfreq(BLOCK, 1 / rate)
                edges = np.geomspace(40, 12000, self.BANDS + 1)
                band_idx = []
                for i in range(self.BANDS):
                    a = int(np.searchsorted(freqs, edges[i]))
                    b = max(int(np.searchsorted(freqs, edges[i + 1])), a + 1)
                    band_idx.append((a, b))
                masks = {"bass": (freqs >= 20) & (freqs < 150), "mid": (freqs >= 150) & (freqs < 2000),
                         "treble": (freqs >= 2000) & (freqs < 10000)}
                fftcache[rate] = (band_idx, masks)
            return fftcache[rate]

        window = np.hanning(BLOCK)
        peaks = {"level": 1e-6, "bass": 1e-6, "mid": 1e-6, "treble": 1e-6}
        band_peak = np.full(self.BANDS, 1e-6)
        bass_avg, last_beat = 0.0, 0.0
        while True:
            if not self.active:
                time.sleep(0.1)
                continue
            cap = None
            try:
                cap = open_capture(self.bad)
                self.backend = cap.name
                band_idx, masks = analyser(cap.rate)
                self.error = None
                while self.active:
                    data = cap.read(BLOCK)
                    if data.ndim > 1:
                        data = data.mean(axis=1)
                    data = np.pad(data, (0, max(0, BLOCK - len(data))))[:BLOCK]
                    spec = np.abs(np.fft.rfft(data * window))
                    raw = {"level": float(np.sqrt(np.mean(data ** 2)))}
                    for k, m in masks.items():
                        raw[k] = float(spec[m].mean())
                    bands = np.array([spec[a:b].mean() for a, b in band_idx])
                    now = time.perf_counter()
                    if raw["level"] < 1e-4:          # sessizlik
                        out = self._empty()
                    else:
                        out = {}
                        for k, v in raw.items():
                            peaks[k] = max(peaks[k] * 0.997, v, 1e-6)
                            out[k] = min(1.0, (v / peaks[k]) ** 0.8)
                        band_peak = np.maximum(np.maximum(band_peak * 0.997, bands), 1e-6)
                        out["bands"] = [float(x) for x in np.clip(bands / band_peak, 0, 1) ** 0.8]
                    b = raw["bass"]
                    bass_avg = b if bass_avg == 0 else bass_avg * 0.95 + b * 0.05
                    beat = b > bass_avg * 1.45 and out["bass"] > 0.35 and now - last_beat > 0.2
                    if beat:
                        last_beat = now
                    with self.lock:
                        self.state, self.updated = out, now
                        if beat:
                            self.beat_time, self.beats = now, self.beats + 1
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


class MusicPulse(MusicEffect):
    name = "Ritim nabzı"

    def frame(self, t, dt, p):
        a = AUDIO.snapshot()
        c = p.c1 if a["beats"] % 2 == 0 else p.c2
        return [scale(c, 0.05 + 0.95 * max(a["beat"], a["bass"] * 0.5))] * self.n


class MusicBeatColors(MusicEffect):
    name = "Ritim renkleri"

    def frame(self, t, dt, p):
        a = AUDIO.snapshot()
        return [hsv(a["beats"] * 0.17, 1, 0.05 + 0.95 * max(a["beat"], a["level"] * 0.5))] * self.n


class MusicSpectrum(MusicEffect):
    name = "Spektrum"

    def frame(self, t, dt, p):
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
        k = max(a["beat"], a["bass"] ** 2 * 0.6)
        return [mix(scale(p.c2, 0.15), mix(p.c1, WHITE, 0.4), k)] * self.n


class MusicCenterVU(MusicEffect):
    name = "Merkezden ses"

    def setup(self, n):
        super().setup(n)
        self.lv = 0.0

    def frame(self, t, dt, p):
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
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
        a = AUDIO.snapshot()
        base = scale(p.c1, 0.05 + 0.5 * a["bass"])
        out = []
        for i in range(self.n):
            self.k[i] *= 0.5 ** (dt * 10)
            if random.random() < a["treble"] * 0.15:
                self.k[i] = 1.0
            out.append(mix(base, mix(p.c2, WHITE, 0.5), self.k[i]))
        return out


MUSIC_EFFECTS = [MusicPulse, MusicBeatColors, MusicSpectrum, MusicVU, MusicWave, MusicConfetti,
                 MusicBassFlash, MusicCenterVU, MusicBeatComet, MusicSpectrumFlow, MusicTreble]
ALL_EFFECTS = EFFECTS + MUSIC_EFFECTS


# ----------------------------------------------------------------------------
# Klavye / fare tepkileri (pip install pynput)
# Basılan tuş sadece o anki ışık efekti için kullanılır, hiçbir yere kaydedilmez.
# ----------------------------------------------------------------------------
from collections import deque

KB_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", "Tuş ışığı")      # alfabetik
MOUSE_REACTIONS = ("Flaş", "Kapalı", "Mod değiştir", "Renk değiştir")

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
            self.error = "Klavye/fare tepkisi için pynput gerekli. Ayarlar (⚙) > Eksik paketleri kur."
            self.started = False
            return
        try:
            self.kl = keyboard.Listener(on_press=lambda k: self.events.append(("key", key_candidates(k))))
            def on_click(x, y, button, pressed):     # None döndürmeli: False dönerse pynput dinlemeyi bırakır
                if pressed:
                    self.events.append(("click", None))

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


def rotate_hue(c, deg):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    r, g, b = colorsys.hsv_to_rgb((h + deg / 360) % 1, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def key_overlay(cols, target, fx, now, color):
    """Basılan tuştan yayılan dalga + tuşun kendisi parlar."""
    n = len(cols)
    mat = target.get("mat")
    keys = target.get("keys") or {}
    out = list(cols)
    for t0, cands in fx:
        age = now - t0
        fade = max(0.0, 1 - age / 1.0)
        if fade <= 0:
            continue
        idx = next((keys[c] for c in cands if c in keys), None)
        if mat:
            w, h, col, row = mat
            cc, rr = (col[idx], row[idx]) if idx is not None else ((w - 1) / 2, (h - 1) / 2)
            dist = [math.hypot(col[i] - cc, (row[i] - rr) * 1.2) for i in range(n)]
        else:
            c0 = idx if idx is not None else (n - 1) / 2
            dist = [abs(i - c0) for i in range(n)]
        radius = age * 18
        for i in range(n):
            k = math.exp(-((dist[i] - radius) ** 2) / 2.0) * fade * 0.8
            if i == idx:
                k = max(k, math.exp(-age * 3))
            if k > 0.01:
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
}
PREVIEW_LEDS = 36
AUTO_FAN_LEDS = 60          # LED sayısı girilmemiş ARGB girişine otomatik verilen değer
TEST_LEDS = 120             # LED sayısı bulma testinde açılan kapasite
RESCAN_EVERY = 10.0         # saniye; OpenRGB'de yeni bulunan cihazları yakalamak için
ORDERS = tuple(sorted(("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")))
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
    for d in client.devices:
        dtype = type_name(d)
        loc = str(getattr(getattr(d, "metadata", None), "location", "") or "")
        base = f"{d.name} @{loc}" if loc else d.name
        used[base] = used.get(base, 0) + 1
        dev_key = base if used[base] == 1 else f"{base} #{used[base]}"
        kind_tr = DEVICE_TR.get(dtype, "Cihaz")
        kind_count[kind_tr] = kind_count.get(kind_tr, 0) + 1
        for z in d.zones:
            n = len(z.leds)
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
                "slow": dtype == "DRAM", "dtype": dtype,
                "keys": {norm_led_name(getattr(l, "name", "")): k for k, l in enumerate(z.leds)}
                if dtype in ("KEYBOARD", "KEYPAD") else {},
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
# Tema (mor)
# ----------------------------------------------------------------------------
BG = "#0d0817"
CARD = "#170f26"
CARD2 = "#21163a"
LINE = "#33245a"
ACC = "#8b5cf6"
ACC_H = "#a78bfa"
PINK = "#e879f9"
GREEN = "#86efac"
TXT = "#f1ebff"
MUTED = "#9a89c4"
CANVAS_BG = "#07040d"
FONT = ("Segoe UI", 11)
FONT_B = ("Segoe UI Semibold", 11)
FONT_S = ("Segoe UI Semibold", 9)
FONT_T = ("Segoe UI Semibold", 22)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BG_RGB = hex_to_rgb(CANVAS_BG)


def flat_button(parent, text, cmd, bg=ACC, hover=ACC_H, fg="#ffffff", padx=16, pady=8, **kw):
    b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
                  relief="flat", bd=0, padx=padx, pady=pady, font=FONT_B, cursor="hand2", highlightthickness=0, **kw)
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


def purple_scale(parent, var, frm, to, res, cmd, length=240, bg=CARD):
    return tk.Scale(parent, variable=var, from_=frm, to=to, resolution=res, orient="horizontal", showvalue=0,
                    command=lambda v: cmd(), bg=bg, fg=TXT, troughcolor=LINE, activebackground=ACC_H,
                    highlightthickness=0, bd=0, sliderrelief="flat", sliderlength=22, width=12, length=length)


def purple_check(parent, var, cmd, text="", bg=CARD):
    return tk.Checkbutton(parent, text=text, variable=var, command=cmd, bg=bg, fg=TXT, selectcolor=CARD2,
                          activebackground=bg, activeforeground=TXT, font=FONT, bd=0, highlightthickness=0,
                          cursor="hand2")


# ----------------------------------------------------------------------------
# Fan hızı: LibreHardwareMonitor (pip install HardwareMonitor) üzerinden
# Yönetici yetkisi ve PawnIO sürücüsü gerekir. Kendi iş parçacığında çalışır.
# ----------------------------------------------------------------------------
FAN_MODES = ("BIOS", "Sabit", "Sıcaklığa göre")           # alfabetik
FAN_PRESETS = {                                          # CPU °C -> fan %
    "Dengeli":    [(40, 30), (60, 45), (70, 65), (80, 90), (85, 100)],
    "Performans": [(40, 45), (60, 65), (70, 85), (78, 100)],
    "Sessiz":     [(40, 25), (60, 35), (70, 50), (80, 80), (85, 100)],
}
PANIC_TEMP = 85.0            # bu sıcaklıkta kontrol edilen tüm fanlar %100
FAN_MIN = {"pump": 50, "cpu": 30, "case": 20}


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
    script = os.path.abspath(sys.argv[0])
    exe = sys.executable
    if exe.lower().endswith("python.exe") and os.path.isfile(exe[:-10] + "pythonw.exe"):
        exe = exe[:-10] + "pythonw.exe"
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


def fan_kind(name):
    u = name.upper()
    if "PUMP" in u or "POMPA" in u or "OPT" in u:
        return "pump"
    if "CPU" in u:
        return "cpu"
    return "case"


def fan_target(cfg, kind, cpu_temp):
    """Bir fanın hedef yüzdesi. None = BIOS'a bırak."""
    mode = cfg.get("mode", "BIOS")
    if mode == "BIOS":
        return None
    if mode == "Sabit":
        pct = float(cfg.get("pct", 60))
    else:
        pct = curve_value(FAN_PRESETS.get(cfg.get("preset", "Dengeli"), FAN_PRESETS["Dengeli"]), cpu_temp)
    if cpu_temp is not None and cpu_temp >= PANIC_TEMP:
        pct = 100.0
    return max(float(FAN_MIN[kind]), min(100.0, pct))


class FanManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.cfg = {}            # fan adı -> {"mode", "pct", "preset"}
        self.fans = []           # [{"name", "rpm", "pct", "can_control", "kind", "target"}]
        self.temps = {}          # {"CPU": 55.0, ...}
        self.error = None
        self.running = False
        self.thread = None

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

    def stop(self, wait=2.0):
        self.running = False
        if self.thread is not None:
            self.thread.join(wait)

    def set_cfg(self, name, **kw):
        with self.lock:
            self.cfg.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"}).update(kw)

    def snapshot(self):
        with self.lock:
            return [dict(f) for f in self.fans], dict(self.temps), self.error

    @staticmethod
    def _walk(hw):
        hw.Update()
        yield hw
        for sub in hw.SubHardware:
            yield from FanManager._walk(sub)

    def _read(self, computer):
        fans, controls, cpu_temps, board_temps = {}, {}, [], []
        for top in computer.Hardware:
            for hw in self._walk(top):
                htype = str(getattr(hw, "HardwareType", "")).upper()
                for sn in hw.Sensors:
                    stype = str(sn.SensorType).split(".")[-1].upper()
                    val = sn.Value
                    val = None if val is None else float(val)
                    key = (str(hw.Identifier), int(sn.Index))
                    if stype == "FAN":
                        fans[key] = (sn.Name, val)
                    elif stype == "CONTROL":
                        controls[key] = (sn.Name, val, sn.Control)
                    elif stype == "TEMPERATURE" and val is not None and 0 < val < 125:
                        if "CPU" in htype:
                            n = sn.Name.upper()
                            pri = 0 if ("TCTL" in n or "PACKAGE" in n or "TDIE" in n) else 1
                            cpu_temps.append((pri, val))
                        elif "MOTHERBOARD" in htype or "SUPERIO" in htype:
                            board_temps.append(val)
        cpu = None
        if cpu_temps:
            best = min(p for p, _ in cpu_temps)
            cpu = max(v for p, v in cpu_temps if p == best)
        temps = {}
        if cpu is not None:
            temps["CPU"] = cpu
        if board_temps:
            temps["Anakart"] = max(board_temps)
        rows, seen = [], {}
        for key in sorted(set(fans) | set(controls)):
            fname, rpm = fans.get(key, (None, None))
            cname, pct, ctrl = controls.get(key, (None, None, None))
            name = fname or cname or f"Fan {key[1] + 1}"
            seen[name] = seen.get(name, 0) + 1
            if seen[name] > 1:
                name = f"{name} ({seen[name]})"
            rows.append({"name": name, "rpm": rpm, "pct": pct, "ctrl": ctrl,
                         "can_control": ctrl is not None, "kind": fan_kind(name)})
        rows.sort(key=lambda r: tr_key(r["name"]))
        return rows, temps, cpu

    def _run(self):
        if not is_admin():
            self.error = "admin"
            self.running = False
            return
        try:
            from HardwareMonitor.Hardware import Computer
        except Exception:
            self.error = "Fan kontrolü için komut satırında: pip install HardwareMonitor"
            self.running = False
            return
        computer, touched, applied = None, {}, {}
        try:
            computer = Computer()
            computer.IsMotherboardEnabled = True
            computer.IsCpuEnabled = True
            computer.IsControllerEnabled = True
            computer.Open()
            while self.running:
                rows, temps, cpu = self._read(computer)
                with self.lock:
                    cfg = {k: dict(v) for k, v in self.cfg.items()}
                for r in rows:
                    target = fan_target(cfg.get(r["name"], {}), r["kind"], cpu) if r["can_control"] else None
                    r["target"] = target
                    ctrl = r.pop("ctrl")
                    if ctrl is None:
                        continue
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
                if not any(r["rpm"] or r["can_control"] for r in rows):
                    self.error = "Anakartın fan çipi okunamadı. PawnIO kurulu mu, Gigabyte Control Center kapalı mı?"
                else:
                    self.error = None
                with self.lock:
                    self.fans, self.temps = rows, temps
                for _ in range(10):
                    if not self.running:
                        break
                    time.sleep(0.1)
        except Exception as e:
            self.error = f"Fan kontrolü başlatılamadı: {e}"
        finally:
            for ctrl in touched.values():      # kapanırken kontrolü BIOS'a geri ver
                try:
                    ctrl.SetDefault()
                except Exception:
                    pass
            if computer is not None:
                try:
                    computer.Close()
                except Exception:
                    pass
            self.running = False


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


def console_python():
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        cand = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.isfile(cand):
            return cand
    return exe


def windowless_python():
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
    subprocess.Popen([windowless_python(), os.path.abspath(sys.argv[0]), *extra], cwd=APP_DIR,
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


def launch_openrgb(exe, port):
    """OpenRGB'yi tepsiye küçültülmüş ve SDK sunucusu açık başlatır. Bizim program yönetici olduğu için o da yönetici olur."""
    args = [exe, "--startminimized", "--server"]
    if int(port) != 6742:
        args += ["--server-port", str(port)]
    subprocess.Popen(args, cwd=os.path.dirname(exe), creationflags=DETACHED, close_fds=True)


def autostart_enabled():
    if sys.platform != "win32":
        return False
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, creationflags=NO_WINDOW)
    return r.returncode == 0


def set_autostart(on):
    """Windows açılışında yönetici olarak başlat (Görev Zamanlayıcı ile, her açılışta onay sormaz)."""
    if on:
        cmd = f'"{windowless_python()}" "{os.path.abspath(sys.argv[0])}" --tray'
        r = subprocess.run(["schtasks", "/Create", "/TN", TASK_NAME, "/TR", cmd, "/SC", "ONLOGON",
                            "/RL", "HIGHEST", "/F"], capture_output=True, text=True, creationflags=NO_WINDOW)
    else:
        r = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True,
                           creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def claim_single_instance(on_show, wait=0.0):
    """İkinci kopya açılırsa ilk kopyayı öne getirir ve kendini kapatır.
    wait: yeniden başlatmada eski kopyanın kapanmasını bu kadar saniye bekle."""
    deadline = time.time() + wait
    while True:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            srv.bind(("127.0.0.1", INSTANCE_PORT))
            break
        except OSError:
            srv.close()
            if time.time() < deadline:
                time.sleep(0.25)
                continue
            try:
                c = socket.create_connection(("127.0.0.1", INSTANCE_PORT), 1)
                c.sendall(b"show")
                c.close()
            except OSError:
                pass
            return False
    srv.listen(2)

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
                conn.recv(16)
                conn.close()
                on_show()
            except OSError:
                return

    threading.Thread(target=serve, daemon=True).start()
    return True


# ----------------------------------------------------------------------------
# Uygulama
# OpenRGB ile SADECE motor iş parçacığı konuşur (bağlantı bozulmasın diye).
# Arayüz motora self.cmds kuyruğuyla komut yollar, motor arayüze self.uiq ile haber verir.
# ----------------------------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        self.s = load_settings()
        root.title("RGB Studio")
        root.configure(bg=BG)
        root.geometry("1500x980")
        root.minsize(1200, 820)
        try:
            root.state("zoomed")      # Windows'ta tam ekran başlat
        except tk.TclError:
            pass

        self.lock = threading.Lock()
        self.cmds = queue.Queue()
        self.uiq = queue.Queue()
        self.running = True

        # motorla paylaşılan ayarlar (lock ile)
        self.sel = set(self.s.get("selected") or [])
        self.fans = set(self.s.get("fans") or [])
        self.color_order = dict(self.s.get("color_order") or {})
        self.params = SimpleNamespace(c1=tuple(self.s["c1"]), c2=tuple(self.s["c2"]), speed=float(self.s["speed"]))
        self.brightness = self.s["brightness"] / 100
        by_name = {e.name: e for e in ALL_EFFECTS}
        self.effect_cls = by_name.get(self.s["effect"], RainbowWave)
        self.power = True
        self.react_kb = self.s.get("react_kb", "Kapalı")
        self.react_ms = self.s.get("react_ms", "Kapalı")
        self.tray = None
        self._quitting = False
        self.test = None           # {"zid", "leds"}: ayar penceresindeki kırmızı test
        self.zone_info = []
        self.preview = {}
        self.preview_layout = ()
        self.preview_mats = {}
        self._layout_key = None
        self.instances = {}
        self.dots = {}

        self._build_ui()
        threading.Thread(target=self._engine, daemon=True).start()
        root.after(60, self._tick)
        root.protocol("WM_DELETE_WINDOW", self._on_window_close)
        self._start_tray()
        if "--tray" in sys.argv and self.tray is not None:
            root.withdraw()
        threading.Thread(target=self._launcher, daemon=True).start()
        root.after(1200, self._check_deps)

    # ================= Arayüz =================
    def _build_ui(self):
        head = tk.Frame(self.root, bg=BG)
        head.pack(fill="x", padx=28, pady=(20, 0))
        tk.Label(head, text="RGB Studio", bg=BG, fg=TXT, font=FONT_T).pack(side="left")
        # sayfa sekmeleri
        self.tab_btns = {}
        for key, text in (("light", "💡  Işık"), ("fan", "🌀  Fan")):
            b = flat_button(head, text, lambda k=key: self._show_page(k), bg=CARD2, hover=LINE, fg=TXT, padx=20)
            b.pack(side="left", padx=(24 if key == "light" else 6, 0))
            self.tab_btns[key] = b
        self.mode_badge = tk.Label(head, text="", bg=CARD2, fg=TXT, font=FONT_B, padx=16, pady=7)
        self.mode_badge.pack(side="left", padx=(24, 0))
        flat_button(head, "⚙", self._settings_dialog, bg=CARD2, hover=LINE, fg=TXT, padx=14).pack(side="right", padx=(10, 0))
        self.power_btn = flat_button(head, "⏻  Açık", self._toggle_power)
        self.power_btn.pack(side="right")
        self.status = tk.Label(head, text="●  OpenRGB bekleniyor…", bg=CARD2, fg=MUTED, font=FONT, padx=14, pady=7)
        self.status.pack(side="right", padx=12)

        self.strip = tk.Canvas(self.root, height=4, bg=BG, highlightthickness=0)
        self.strip.pack(fill="x", padx=28, pady=(16, 0))
        self.strip_items = [self.strip.create_rectangle(0, 0, 0, 4, fill=ACC, outline="") for _ in range(120)]
        self.strip.bind("<Configure>", lambda e: self._layout_strip())

        self.pages = {"light": tk.Frame(self.root, bg=BG), "fan": tk.Frame(self.root, bg=BG)}
        main = self.pages["light"]

        # Sol: modlar
        left, li = card(main, "Modlar")
        left.pack(side="left", fill="y")
        self.listbox = tk.Listbox(li, width=26, bg=CARD, fg=TXT, font=FONT, bd=0, highlightthickness=0,
                                  selectbackground=ACC, selectforeground="#ffffff", activestyle="none",
                                  exportselection=False)
        self.list_map = []
        for title, group in (("IŞIK MODLARI", sorted(EFFECTS, key=lambda e: tr_key(e.name))),
                             ("♪  ŞARKI MODLARI", sorted(MUSIC_EFFECTS, key=lambda e: tr_key(e.name)))):
            if self.list_map:
                self.listbox.insert("end", "")
                self.list_map.append(None)
            self.listbox.insert("end", title)
            self.listbox.itemconfigure("end", fg=MUTED, selectbackground=CARD, selectforeground=MUTED)
            self.list_map.append(None)
            for e in group:
                self.listbox.insert("end", "      " + e.name)
                self.list_map.append(e)
        self._sel_index = self.list_map.index(self.effect_cls)
        self._mark_active()
        self.listbox.selection_set(self._sel_index)
        self.listbox.see(self._sel_index)
        self.listbox.bind("<<ListboxSelect>>", lambda e: self._on_effect())
        self.listbox.pack(fill="both", expand=True)

        right = tk.Frame(main, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(20, 0))

        # Önizleme
        pv, pi = card(right, "Önizleme")
        pv.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(pi, height=300, bg=CANVAS_BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: setattr(self, "_layout_key", None))
        self.hint = tk.Label(pi, text="", bg=CARD, fg=PINK, font=FONT, anchor="w")
        self.hint.pack(fill="x", pady=(8, 0))

        # Ayarlar: tek satır
        cv, cbox = card(right, "Ayarlar")
        cv.pack(fill="x", pady=(20, 0))
        ci = tk.Frame(cbox, bg=CARD)
        ci.pack(fill="x")
        self.c1_btn = flat_button(ci, "Renk 1", lambda: self._pick(1), width=9)
        self.c1_btn.pack(side="left")
        self.c2_btn = flat_button(ci, "Renk 2", lambda: self._pick(2), width=9)
        self.c2_btn.pack(side="left", padx=(10, 32))
        self._paint_color_buttons()
        tk.Label(ci, text="Hız", bg=CARD, fg=MUTED, font=FONT).pack(side="left")
        self.speed_var = tk.DoubleVar(value=self.params.speed)
        purple_scale(ci, self.speed_var, 0.1, 3.0, 0.05, self._on_sliders).pack(side="left", padx=(10, 32))
        tk.Label(ci, text="Parlaklık", bg=CARD, fg=MUTED, font=FONT).pack(side="left")
        self.bright_var = tk.DoubleVar(value=self.brightness * 100)
        purple_scale(ci, self.bright_var, 0, 100, 1, self._on_sliders).pack(side="left", padx=10)

        # klavye / fare tepkileri
        self.react_btns = {}
        for key, label, options in (("kb", "Klavye tuşa basınca", KB_REACTIONS), ("ms", "Fare tıklayınca", MOUSE_REACTIONS)):
            row = tk.Frame(cbox, bg=CARD)
            row.pack(fill="x", pady=(14, 0))
            tk.Label(row, text=label, bg=CARD, fg=MUTED, font=FONT, width=18, anchor="w").pack(side="left")
            self.react_btns[key] = {}
            for o in options:
                b = flat_button(row, o, lambda k=key, o=o: self._set_reaction(k, o), bg=CARD2, hover=LINE, fg=TXT,
                                padx=12, pady=5)
                b.pack(side="left", padx=(0, 6))
                self.react_btns[key][o] = b
        self.react_hint = tk.Label(cbox, text="", bg=CARD, fg=PINK, font=FONT, anchor="w")
        self.react_hint.pack(fill="x", pady=(8, 0))
        self._paint_reactions()

        # Cihazlar: kaydırılabilir liste
        dv, di = card(right, "Cihazlar")
        dv.pack(fill="both", pady=(20, 0))
        self.dev_canvas = tk.Canvas(di, bg=CARD, highlightthickness=0, height=280)
        self.dev_canvas.pack(side="left", fill="both", expand=True)
        self.dev_frame = tk.Frame(self.dev_canvas, bg=CARD)
        self._dev_win = self.dev_canvas.create_window(0, 0, window=self.dev_frame, anchor="nw")
        self.dev_frame.bind("<Configure>", lambda e: self.dev_canvas.configure(scrollregion=self.dev_canvas.bbox("all")))
        self.dev_canvas.bind("<Configure>", lambda e: self.dev_canvas.itemconfigure(self._dev_win, width=e.width))
        self.dev_canvas.bind_all("<MouseWheel>", self._on_wheel)
        self._render_devices()
        self._build_fan_page(self.pages["fan"])
        self._show_page("light")

    def _show_page(self, key):
        for k, page in self.pages.items():
            page.pack_forget()
            b = self.tab_btns[k]
            b.base_bg = ACC if k == key else CARD2
            b.configure(bg=b.base_bg)
        self.pages[key].pack(fill="both", expand=True, padx=28, pady=20)
        self.page = key
        if key == "light":
            self.mode_badge.pack(side="left", padx=(24, 0))
        else:
            self.mode_badge.pack_forget()
            FAN.start()

    # ================= Fan sayfası =================
    def _build_fan_page(self, page):
        self.fan_rows = {}
        self.fan_names = ()
        top = tk.Frame(page, bg=BG)
        top.pack(fill="x")
        tc, ti = card(top, "Sıcaklıklar")
        tc.pack(side="left", fill="y")
        self.temp_lbl = tk.Label(ti, text="–", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 18), justify="left")
        self.temp_lbl.pack(anchor="w")
        ic, ii = card(top, "Bilgi")
        ic.pack(side="left", fill="both", expand=True, padx=(20, 0))
        tk.Label(ii, text=("BIOS: fanı anakart yönetir (program dokunmaz).   Sabit: seçtiğin yüzdede döner.\n"
                           f"Sıcaklığa göre: CPU sıcaklığına göre hızlanır.   Güvenlik: CPU {int(PANIC_TEMP)}°C olursa tüm fanlar %100.\n"
                           "Program kapanınca bütün fanlar BIOS kontrolüne geri döner. Gigabyte Control Center kapalı olmalı."),
                 bg=CARD, fg=MUTED, font=FONT, justify="left").pack(anchor="w")

        fc, fi = card(page, "Fanlar")
        fc.pack(fill="both", expand=True, pady=(20, 0))
        self.fan_msg = tk.Frame(fi, bg=CARD)
        self.fan_msg.pack(fill="x")
        self.fan_list = tk.Frame(fi, bg=CARD)
        self.fan_list.pack(fill="both", expand=True)
        self._fan_err_shown = None

    def _fan_message(self, err):
        if err == self._fan_err_shown:
            return
        self._fan_err_shown = err
        for w in self.fan_msg.winfo_children():
            w.destroy()
        if not err:
            return
        if err == "admin":
            tk.Label(self.fan_msg, text="Fan hızını değiştirmek için program yönetici olarak çalışmalı.",
                     bg=CARD, fg=PINK, font=FONT).pack(side="left", pady=(0, 12))
            flat_button(self.fan_msg, "Yönetici olarak yeniden başlat", self._restart_admin).pack(side="left", padx=12, pady=(0, 12))
        else:
            tk.Label(self.fan_msg, text=err, bg=CARD, fg=PINK, font=FONT, wraplength=900,
                     justify="left").pack(side="left", pady=(0, 12))

    def _restart_admin(self):
        try:
            ok = restart_as_admin()
        except Exception as e:
            ok, err = False, e
        if not ok:
            messagebox.showerror("RGB Studio", "Yönetici olarak başlatılamadı (onay verilmedi).")
            return
        self._quit()

    def _build_fan_rows(self, fans):
        for w in self.fan_list.winfo_children():
            w.destroy()
        self.fan_rows = {}
        saved = self.s.setdefault("fan_cfg", {})
        for f in fans:
            name = f["name"]
            cfg = saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
            FAN.set_cfg(name, **cfg)
            row = tk.Frame(self.fan_list, bg=CARD2, padx=14, pady=10)
            row.pack(fill="x", pady=4)
            tk.Label(row, text=name, bg=CARD2, fg=TXT, font=FONT_B, width=20, anchor="w").pack(side="left")
            rpm = tk.Label(row, text="", bg=CARD2, fg=ACC_H, font=FONT, width=16, anchor="w")
            rpm.pack(side="left")
            mode_box = tk.Frame(row, bg=CARD2)
            mode_box.pack(side="left", padx=(10, 20))
            extra = tk.Frame(row, bg=CARD2)
            extra.pack(side="left", fill="x", expand=True)
            r = {"rpm": rpm, "mode_btns": {}, "extra": extra, "cfg": cfg, "can": f["can_control"]}
            self.fan_rows[name] = r
            if not f["can_control"]:
                tk.Label(mode_box, text="Bu fan sadece okunabiliyor", bg=CARD2, fg=MUTED, font=FONT).pack(side="left")
                continue
            for m in FAN_MODES:
                b = flat_button(mode_box, m, lambda n=name, m=m: self._set_fan_mode(n, m), bg=LINE, hover=ACC,
                                fg=TXT, padx=12, pady=4)
                b.pack(side="left", padx=(0, 4))
                r["mode_btns"][m] = b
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
            var = tk.IntVar(value=int(cfg["pct"]))
            lbl = tk.Label(r["extra"], text=f"%{int(cfg['pct'])}", bg=CARD2, fg=ACC_H, font=FONT_B, width=5)

            def on_pct(n=name, v=var, l=lbl):
                self._set_fan(n, pct=int(v.get()))
                l.configure(text=f"%{int(v.get())}")

            purple_scale(r["extra"], var, 0, 100, 1, on_pct, length=260, bg=CARD2).pack(side="left")
            lbl.pack(side="left", padx=8)
        elif cfg["mode"] == "Sıcaklığa göre":
            for p in sorted(FAN_PRESETS, key=tr_key):
                b = flat_button(r["extra"], p, lambda n=name, p=p: (self._set_fan(n, preset=p), self._paint_fan_row(n)),
                                bg=ACC if p == cfg["preset"] else LINE, hover=ACC_H, fg=TXT, padx=12, pady=4)
                b.pack(side="left", padx=(0, 4))

    def _set_fan_mode(self, name, mode):
        self._set_fan(name, mode=mode)
        self._paint_fan_row(name)

    def _set_fan(self, name, **kw):
        self.fan_rows[name]["cfg"].update(kw)
        FAN.set_cfg(name, **kw)

    def _update_fan_page(self):
        fans, temps, err = FAN.snapshot()
        self._fan_message(err)
        names = tuple((f["name"], f["can_control"]) for f in fans)
        if names != self.fan_names:
            self.fan_names = names
            self._build_fan_rows(fans)
        for f in fans:
            r = self.fan_rows.get(f["name"])
            if r is None:
                continue
            rpm = "– RPM" if f["rpm"] is None else f"{int(f['rpm'])} RPM"
            if f.get("target") is not None:
                rpm += f"  ·  %{int(f['target'])}"
            r["rpm"].configure(text=rpm)
        if temps:
            self.temp_lbl.configure(text="    ".join(f"{k}  {v:.0f}°C" for k, v in sorted(temps.items(), key=lambda kv: tr_key(kv[0]))),
                                    fg=PINK if temps.get("CPU", 0) >= PANIC_TEMP else TXT)

    def _on_wheel(self, e):
        w = e.widget
        while w is not None:
            if w is self.dev_canvas:
                self.dev_canvas.yview_scroll(int(-e.delta / 120), "units")
                return
            w = getattr(w, "master", None)

    def _layout_strip(self):
        w = self.strip.winfo_width()
        k = len(self.strip_items)
        for i, it in enumerate(self.strip_items):
            self.strip.coords(it, w * i / k, 0, w * (i + 1) / k + 1, 4)

    def _paint_color_buttons(self):
        for btn, c in ((self.c1_btn, self.params.c1), (self.c2_btn, self.params.c2)):
            fg = "#000000" if sum(c) > 380 else "#ffffff"
            btn.base_bg = btn.hover_bg = to_hex(c)
            btn.configure(bg=to_hex(c), fg=fg, activebackground=to_hex(c), activeforeground=fg)

    def _set_status(self, text, state):
        color = {"ok": GREEN, "wait": MUTED, "bad": PINK}[state]
        self.status.configure(text="●  " + text, fg=color)

    # ---------------- Cihaz listesi ----------------
    def _render_devices(self):
        for w in self.dev_frame.winfo_children():
            w.destroy()
        if not self.zone_info:
            tk.Label(self.dev_frame, text="Cihaz yok. OpenRGB açık olmalı ve SDK Server başlatılmış olmalı.",
                     bg=CARD, fg=MUTED, font=FONT).pack(anchor="w", pady=8)
            return
        for z in sorted(self.zone_info, key=lambda z: (tr_key(z["title"]), tr_key(z["zone"]))):
            zid = z["zid"]
            row = tk.Frame(self.dev_frame, bg=CARD2, padx=12, pady=8)
            row.pack(fill="x", pady=4)
            var = tk.BooleanVar(value=zid in self.sel)
            purple_check(row, var, lambda zid=zid, v=var: self._toggle_zone(zid, v.get()), bg=CARD2).pack(side="left")
            title = ("🌀  " if zid in self.fans else "") + z["title"]
            tk.Label(row, text=title, bg=CARD2, fg=TXT, font=FONT_B, width=14, anchor="w").pack(side="left", padx=(6, 0))
            tk.Label(row, text=f"{z['dev']}  ›  {z['zone']}", bg=CARD2, fg=MUTED, font=FONT).pack(side="left", padx=(12, 0))
            flat_button(row, "Ayarla", lambda z=z: self._zone_dialog(z), bg=LINE, hover=ACC, fg=TXT,
                        padx=14, pady=4).pack(side="right")
            parts = [f"{z['n']} LED" if z["n"] else "LED yok"]
            parts.append(f"Renk sırası: {self.color_order.get(zid, 'RGB')}")
            tk.Label(row, text="  ·  ".join(parts), bg=CARD2, fg=ACC_H if zid in self.fans else MUTED,
                     font=FONT).pack(side="right", padx=14)

    def _toggle_zone(self, zid, on):
        with self.lock:
            if on:
                self.sel.add(zid)
            else:
                self.sel.discard(zid)

    def _on_devices(self, info):
        known = set(self.s.get("known") or [])
        with self.lock:
            for z in info:
                zid = z["zid"]
                if zid not in known:                 # yeni cihaz (RAM vb.) -> otomatik aktif
                    self.sel.add(zid)
                    if z["fan_ok"] and z["fan_hint"]:
                        self.fans.add(zid)
                    known.add(zid)
            ok_ids = {z["zid"] for z in info if z["fan_ok"]}
            all_ids = {z["zid"] for z in info}
            self.fans = {f for f in self.fans if f in ok_ids or f not in all_ids}   # klavye vb. asla fan olmaz
            self.zone_info = info
        self.s["known"] = sorted(known)
        self._render_devices()

    # ---------------- Bölge ayarı: renk sırası + LED sayısı ----------------
    def _zone_dialog(self, z):
        zid = z["zid"]
        orig_n = z["n"]
        resizable = z["hi"] > z["lo"]
        start_leds = orig_n or AUTO_FAN_LEDS
        if resizable and orig_n < TEST_LEDS:
            self.cmds.put(("resize", zid, min(TEST_LEDS, z["hi"])))   # test için yer aç
        with self.lock:
            self.test = {"zid": zid, "leds": start_leds}

        win = tk.Toplevel(self.root, bg=CARD, padx=28, pady=22)
        win.title("Bölge ayarı")
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text=f"{z['title']}  ›  {z['zone']}", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 14)).pack(anchor="w")
        tk.Label(win, text=z["dev"], bg=CARD, fg=MUTED, font=FONT).pack(anchor="w", pady=(0, 14))

        fan_var = tk.BooleanVar(value=zid in self.fans)
        if z["fan_ok"]:
            purple_check(win, fan_var, lambda: None, "Bu girişe fan bağlı").pack(anchor="w", pady=(0, 14))

        # 1) renk sırası
        tk.Label(win, text="1.  RENK SIRASI", bg=CARD, fg=MUTED, font=FONT_S).pack(anchor="w")
        tk.Label(win, text="Şu an bu bölge KIRMIZI yanıyor olmalı.\nMavi ya da yeşil görüyorsan, kırmızı yanana kadar aşağıdan seç.",
                 bg=CARD, fg=TXT, font=FONT, justify="left").pack(anchor="w", pady=(4, 8))
        order_row = tk.Frame(win, bg=CARD)
        order_row.pack(anchor="w", pady=(0, 18))
        order = tk.StringVar(value=self.color_order.get(zid, "RGB"))
        buttons = {}

        def set_order(o):
            order.set(o)
            with self.lock:
                if o == "RGB":
                    self.color_order.pop(zid, None)
                else:
                    self.color_order[zid] = o
            for k, b in buttons.items():
                b.base_bg = ACC if k == o else CARD2
                b.configure(bg=b.base_bg)

        for o in ORDERS:
            b = flat_button(order_row, o, lambda o=o: set_order(o), bg=CARD2, hover=LINE, padx=12, pady=6)
            b.pack(side="left", padx=(0, 6))
            buttons[o] = b
        set_order(order.get())

        # 2) LED sayısı
        leds = tk.IntVar(value=start_leds)
        if resizable:
            tk.Label(win, text="2.  LED SAYISI", bg=CARD, fg=MUTED, font=FONT_S).pack(anchor="w")
            tk.Label(win, text="Kaydırıcıyı, son fanın son LED'i de kırmızı yanana kadar sağa çek.\nFazlası zarar vermez, sadece efektler biraz uzar.",
                     bg=CARD, fg=TXT, font=FONT, justify="left").pack(anchor="w", pady=(4, 8))
            lrow = tk.Frame(win, bg=CARD)
            lrow.pack(anchor="w", fill="x")
            val = tk.Label(lrow, text=str(start_leds), bg=CARD, fg=ACC_H, font=("Segoe UI Semibold", 14), width=4)

            def on_leds():
                val.configure(text=str(leds.get()))
                with self.lock:
                    if self.test:
                        self.test["leds"] = int(leds.get())

            purple_scale(lrow, leds, 1, min(TEST_LEDS, z["hi"]), 1, on_leds, length=420).pack(side="left")
            val.pack(side="left", padx=10)

        def close(save):
            with self.lock:
                self.test = None
                if save and z["fan_ok"]:
                    if fan_var.get():
                        self.fans.add(zid)
                    else:
                        self.fans.discard(zid)
            if resizable:
                target = int(leds.get()) if save else orig_n
                self.cmds.put(("resize", zid, max(target, z["lo"])))
            win.destroy()
            self._render_devices()

        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(22, 0))
        flat_button(btns, "Kaydet", lambda: close(True)).pack(side="right")
        orig_order = self.color_order.get(zid, "RGB")

        def cancel():
            set_order(orig_order)
            close(False)

        flat_button(btns, "Vazgeç", cancel, bg=CARD2, hover=LINE, fg=TXT).pack(side="right", padx=8)
        win.protocol("WM_DELETE_WINDOW", cancel)
        win.grab_set()

    # ---------------- Olaylar ----------------
    def _mark_active(self):
        """Seçili modu listede ▶ ile, üstte de rozet olarak göster."""
        for i, e in enumerate(self.list_map):
            if e is None:
                continue
            text = ("  ▶  " if i == self._sel_index else "      ") + e.name
            if self.listbox.get(i) != text:
                self.listbox.delete(i)
                self.listbox.insert(i, text)
                self.listbox.itemconfigure(i, fg=ACC_H if i == self._sel_index else TXT)
        e = self.list_map[self._sel_index]
        icon = "♪" if getattr(e, "needs_audio", False) else "●"
        self.mode_badge.configure(text=f"{icon}  Aktif mod:  {e.name}")

    def _on_effect(self):
        sel = self.listbox.curselection()
        if not sel or self.list_map[sel[0]] is None:      # başlık satırı seçilemez
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(self._sel_index)
            return
        self._sel_index = sel[0]
        self._mark_active()
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(self._sel_index)
        with self.lock:
            self.effect_cls = self.list_map[sel[0]]
            self.instances = {}

    def _on_sliders(self):
        with self.lock:
            self.params.speed = float(self.speed_var.get())
            self.brightness = float(self.bright_var.get()) / 100

    def _pick(self, which):
        cur = self.params.c1 if which == 1 else self.params.c2
        res = colorchooser.askcolor(color=to_hex(cur), title=f"Renk {which}")
        if res and res[0]:
            c = tuple(int(x) for x in res[0])
            with self.lock:
                if which == 1:
                    self.params.c1 = c
                else:
                    self.params.c2 = c
            self._paint_color_buttons()

    def _toggle_power(self):
        with self.lock:
            self.power = not self.power
            on = self.power
        self.power_btn.base_bg = ACC if on else CARD2
        self.power_btn.configure(text="⏻  Açık" if on else "⏻  Kapalı", bg=self.power_btn.base_bg)

    # ================= Motor =================
    def _instance(self, key, cls, m):
        inst = self.instances.get(key)
        if inst is None or type(inst) is not cls or inst.n != m:
            inst = cls()
            inst.setup(m)
            self.instances[key] = inst
        return inst

    def _render(self, target, cls, t, dt, p):
        n = target["n"]
        if n <= 0:
            return []
        if target["kind"] == "matrix":
            w, h, col, row = target["mat"]
            cols = self._instance(target["id"], cls, w).frame(t, dt, p)
            return [cols[col[i]] for i in range(n)]
        if n == 1:   # 12V girişler (LED_C1/C2) tek renk: efekti 12 LED'lik bir fanmış gibi hesapla, ilk LED'i al
            return [self._instance(target["id"], cls, 12).frame(t, dt, p)[0]]
        return self._instance(target["id"], cls, n).frame(t, dt, p)

    def _engine(self):
        period = 1 / FPS
        start = last = time.perf_counter()
        client, zones, info_by_id, sig = None, {}, {}, ()
        next_try, next_scan = 0.0, 0.0
        moded, last_sent, last_time, auto_sized = set(), {}, {}, set()
        key_fx, click_fx, last_switch = [], [], 0.0

        if OpenRGBClient is None:
            self.uiq.put(("status", ("openrgb-python yüklü değil: pip install openrgb-python", "bad")))

        def drop(msg):
            nonlocal client, next_try
            try:
                client.disconnect()
            except Exception:
                pass
            client, next_try = None, time.perf_counter() + 2.0
            self.uiq.put(("status", (msg, "bad")))

        def rescan(force=False):
            """Cihaz listesini yeniden oku; değiştiyse arayüze bildir. LED'i olmayan fan girişlerini otomatik boyutlandır."""
            nonlocal zones, info_by_id, sig
            zones, info = scan_devices(client)
            for z in info:
                if (z["fan_ok"] and z["fan_hint"] and z["n"] == 0 and z["hi"] > z["lo"]
                        and z["zid"] not in auto_sized):
                    auto_sized.add(z["zid"])
                    zones[z["zid"]][1].resize(min(AUTO_FAN_LEDS, z["hi"]))
                    time.sleep(0.3)
                    client.update()
                    zones, info = scan_devices(client)
            info_by_id = {z["zid"]: z for z in info}
            new_sig = signature(info)
            if force or new_sig != sig:
                sig = new_sig
                moded.clear()
                last_sent.clear()
                self.uiq.put(("devices", info))
                self.uiq.put(("status", (f"Bağlı  ·  {len(client.devices)} cihaz", "ok")))

        while self.running:
            now = time.perf_counter()
            dt, last, t = min(0.1, now - last), now, now - start

            # --- bağlantı (koparsa kendiliğinden yeniden bağlanır) ---
            if client is None and OpenRGBClient is not None and now >= next_try:
                try:
                    client = OpenRGBClient(self.s["host"], int(self.s["port"]), "RGB Studio")
                    rescan(force=True)
                    next_scan = now + RESCAN_EVERY
                except Exception:
                    client, next_try = None, now + 3.0
                    self.uiq.put(("status", ("OpenRGB bekleniyor…", "wait")))

            # --- arayüzden gelen komutlar ---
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

            # --- otomatik tarama: OpenRGB'de yeni cihaz bulunduysa yakala ---
            if client is not None and now >= next_scan:
                next_scan = now + RESCAN_EVERY
                try:
                    client.update()
                    rescan()
                except Exception:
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

            # --- klavye / fare tepkileri ---
            if react_kb != "Kapalı" or react_ms != "Kapalı":
                INPUT.start()
            for kind, data in (INPUT.drain() if INPUT.started else []):
                mode = react_kb if kind == "key" else react_ms
                if mode == "Mod değiştir" and now - last_switch > 0.4:
                    last_switch = now
                    self.uiq.put(("next_mode", None))
                elif mode == "Renk değiştir" and now - last_switch > 0.08:
                    last_switch = now
                    with self.lock:
                        self.params.c1 = rotate_hue(self.params.c1, 30)
                        self.params.c2 = rotate_hue(self.params.c2, 30)
                        p = SimpleNamespace(**vars(self.params))
                    self.uiq.put(("colors", None))
                elif mode == "Tuş ışığı" and kind == "key":
                    key_fx.append((now, data))
                elif mode == "Flaş" and kind == "click":
                    click_fx.append(now)
            key_fx[:] = [f for f in key_fx if now - f[0] < 1.0][-24:]
            click_fx[:] = [c for c in click_fx if now - c < 0.5][-8:]

            targets = []
            if client is not None:
                for zid, (d, z) in zones.items():
                    inf = info_by_id.get(zid)
                    testing = test is not None and test["zid"] == zid
                    if (zid not in sel and not testing) or inf is None or len(z.leds) == 0:
                        continue
                    is_fan = inf["fan_ok"] and zid in fans
                    targets.append({"id": zid, "zone": z, "dev": d, "n": len(z.leds), "mat": inf["mat"],
                                    "kind": "fan" if is_fan else ("matrix" if inf["mat"] else "linear"),
                                    "slow": inf["slow"], "order": orders.get(zid, "RGB"), "test": testing,
                                    "dtype": inf.get("dtype", ""), "keys": inf.get("keys", {}),
                                    "label": f"{inf['title']}  ›  {inf['zone']}"})
            if not targets:
                targets = [{"id": "_onizleme", "zone": None, "n": PREVIEW_LEDS, "mat": None, "kind": "fan",
                            "slow": False, "order": "RGB", "test": False, "label": "Önizleme (OpenRGB bağlı değil)"}]

            if getattr(cls, "needs_audio", False):
                AUDIO.start()
            else:
                AUDIO.stop()

            # --- kareyi hesapla ---
            preview, sends = {}, []
            for tg in targets:
                n = tg["n"]
                if tg["test"]:
                    k = max(0, min(n, int(test["leds"])))
                    cols = [(255, 0, 0)] * k + [BLACK] * (n - k)
                else:
                    try:
                        raw = self._render(tg, cls, t, dt, p)
                    except Exception:
                        raw = [BLACK] * n
                    cols = [(clamp(r * bright), clamp(g * bright), clamp(b * bright)) for r, g, b in raw]
                    if bright > 0 and key_fx and tg.get("dtype") in ("KEYBOARD", "KEYPAD"):
                        cols = key_overlay(cols, tg, key_fx, now, mix(p.c2, WHITE, 0.3))
                    if bright > 0 and click_fx and tg.get("dtype") == "MOUSE":
                        k = max(math.exp(-(now - c) * 8) for c in click_fx)
                        cols = [mix(c, mix(p.c2, WHITE, 0.3), k) for c in cols]
                    cols = [(clamp(r), clamp(g), clamp(b)) for r, g, b in cols]
                preview[tg["id"]] = cols
                if tg["zone"] is not None:
                    sends.append((tg, [reorder(c, tg["order"]) for c in cols]))
            layout = tuple((tg["id"], tg["kind"], tg["n"], tg["label"]) for tg in targets)
            mats = {tg["id"]: tg["mat"] for tg in targets}
            with self.lock:
                self.preview, self.preview_layout, self.preview_mats = preview, layout, mats

            # --- cihazlara gönder: değişmeyeni gönderme, RAM'i yavaşlat ---
            if client is not None:
                try:
                    for tg, cols in sends:
                        if id(tg["dev"]) not in moded:
                            try:
                                tg["dev"].set_custom_mode()
                            except Exception:
                                try:
                                    tg["dev"].set_mode("direct")
                                except Exception:
                                    pass
                            moded.add(id(tg["dev"]))
                        zid = tg["id"]
                        since = now - last_time.get(zid, 0.0)
                        if cols == last_sent.get(zid) and since < 2.0:
                            continue
                        if tg["slow"] and since < 0.1:
                            continue
                        tg["zone"].set_colors([RGBColor(*c) for c in cols], fast=True)
                        last_sent[zid], last_time[zid] = cols, now
                except Exception:
                    drop("Bağlantı koptu, yeniden bağlanıyor…")

            time.sleep(max(0.0, period - (time.perf_counter() - now)))

        AUDIO.stop()
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass

    # ================= Ekran yenileme =================
    def _tick(self):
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
                self._paint_color_buttons()
            elif kind == "tray":
                self._tray_action(data)
            elif kind == "openrgb_restart?":
                self._ask_restart_openrgb()
            elif kind == "openrgb_locate?":
                self._locate_openrgb()
            elif kind == "deps_done":
                self._deps_done(*data)

        with self.lock:
            preview, layout, mats = dict(self.preview), self.preview_layout, dict(self.preview_mats)
            cls = self.effect_cls
        if layout != self._layout_key:
            self._build_layout(layout, mats)
            self._layout_key = layout
        for zid, items in self.dots.items():
            for (dot, glow), c in zip(items, preview.get(zid, [])):
                self.canvas.itemconfigure(dot, fill=to_hex(c))
                if glow is not None:
                    self.canvas.itemconfigure(glow, fill=to_hex(mix(BG_RGB, c, 0.3)))

        first = next(iter(preview.values()), [])
        k = len(self.strip_items)
        for i, it in enumerate(self.strip_items):
            c = first[int(i * len(first) / k)] if first else mix(hex_to_rgb(ACC), hex_to_rgb(PINK), i / k)
            self.strip.itemconfigure(it, fill=to_hex(c))

        self.react_hint.configure(text=INPUT.error or "")
        if getattr(cls, "needs_audio", False):
            self.hint.configure(text=AUDIO.error or "♪  Bilgisayarda çalan sesi dinliyor. Bir şarkı aç.",
                                fg=PINK if AUDIO.error else ACC_H)
        else:
            self.hint.configure(text="")

        self._fan_tick = getattr(self, "_fan_tick", 0) + 1
        if getattr(self, "page", "light") == "fan" and self._fan_tick % 10 == 0:
            self._update_fan_page()

        if self.running:
            self.root.after(33, self._tick)

    def _build_layout(self, layout, mats):
        cv = self.canvas
        cv.delete("all")
        self.dots = {}
        W, H = max(cv.winfo_width(), 300), max(cv.winfo_height(), 160)
        weight = {"fan": 1.0, "matrix": 1.6, "linear": 0.6}
        total = sum(weight[kind] for _, kind, _, _ in layout) or 1
        y = 0.0
        for zid, kind, n, label in layout:
            row_h = H * weight[kind] / total
            cv.create_text(14, y + 12, text=label, anchor="w", fill=MUTED, font=FONT_S)
            top, bottom = y + 24, y + row_h - 8
            items = []
            if kind == "fan":
                # fanlar: parlayan yuvarlak LED'ler, satıra sığdırılır
                per_row = max(1, min(n, int((W - 28) // 14)))
                lines = math.ceil(n / per_row)
                step_x = (W - 28) / per_row
                step_y = (bottom - top) / lines
                r = max(2.5, min(step_x, step_y) * 0.32)
                pos = [(14 + step_x * (i % per_row + 0.5), top + step_y * (i // per_row + 0.5)) for i in range(n)]
                g = r * 2.2
                glows = [cv.create_oval(x - g, yy - g, x + g, yy + g, fill=CANVAS_BG, outline="") for x, yy in pos]
                for (x, yy), glow in zip(pos, glows):
                    items.append((cv.create_oval(x - r, yy - r, x + r, yy + r, fill="#000", outline=""), glow))
            elif kind == "matrix" and mats.get(zid):
                w, h, col, row = mats[zid]
                cw, ch = (W - 28) / w, (bottom - top) / h
                for i in range(n):
                    x0, y0 = 14 + col[i] * cw, top + row[i] * ch
                    items.append((cv.create_rectangle(x0 + 2, y0 + 2, x0 + cw - 2, y0 + ch - 2, fill="#000", outline=""), None))
            else:
                cw = (W - 28) / max(1, n)
                for i in range(n):
                    x0 = 14 + i * cw
                    items.append((cv.create_rectangle(x0 + 1, top, x0 + max(2, cw - 1), bottom, fill="#000", outline=""), None))
            self.dots[zid] = items
            y += row_h

    # ================= Klavye / fare tepkileri =================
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

    def _next_mode(self):
        cur = self.list_map[self._sel_index]
        group = getattr(cur, "needs_audio", False)
        idx = [i for i, e in enumerate(self.list_map) if e is not None and getattr(e, "needs_audio", False) == group]
        if not idx:
            return
        nxt = idx[(idx.index(self._sel_index) + 1) % len(idx)] if self._sel_index in idx else idx[0]
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(nxt)
        self.listbox.see(nxt)
        self._on_effect()

    # ================= Sistem tepsisi =================
    def _start_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw
        except Exception:
            return
        try:
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse((4, 4, 60, 60), fill=(139, 92, 246, 255))
            d.ellipse((18, 18, 46, 46), fill=(217, 70, 239, 255))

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

    # ================= OpenRGB'yi otomatik başlat =================
    def _launcher(self):
        if sys.platform != "win32":
            return
        host, port = self.s["host"], int(self.s["port"])
        if server_up(host, port):
            return
        if openrgb_processes():                       # açılıyor olabilir, biraz bekle
            for _ in range(24):
                if server_up(host, port):
                    return
                time.sleep(0.5)
            self.uiq.put(("openrgb_restart?", None))
            return
        exe = find_openrgb(self.s.get("openrgb_path", ""))
        if not exe:
            self.uiq.put(("openrgb_locate?", None))
            return
        self.s["openrgb_path"] = exe
        self._start_openrgb(exe)

    def _start_openrgb(self, exe):
        try:
            launch_openrgb(exe, self.s["port"])
            self.uiq.put(("status", ("OpenRGB başlatılıyor…", "wait")))
        except Exception as e:
            self.uiq.put(("error", f"OpenRGB başlatılamadı:\n{e}"))

    def _restart_openrgb(self):
        def work():
            procs = openrgb_processes()
            exe = None
            for pr in procs:
                try:
                    exe = exe or pr.exe()
                except Exception:
                    pass
            exe = exe or find_openrgb(self.s.get("openrgb_path", ""))
            for pr in procs:
                try:
                    pr.terminate()
                except Exception:
                    pass
            try:
                import psutil
                psutil.wait_procs(procs, timeout=6)
            except Exception:
                time.sleep(3)
            if exe:
                self.s["openrgb_path"] = exe
                self._start_openrgb(exe)
            else:
                self.uiq.put(("openrgb_locate?", None))
        threading.Thread(target=work, daemon=True).start()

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

    # ================= Eksik paketler =================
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

    # ================= Ayarlar penceresi =================
    def _settings_dialog(self):
        win = tk.Toplevel(self.root, bg=CARD, padx=28, pady=22)
        win.title("Ayarlar")
        win.transient(self.root)
        win.resizable(False, False)
        tk.Label(win, text="Ayarlar", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 15)).pack(anchor="w", pady=(0, 14))

        def section(text):
            tk.Label(win, text=text, bg=CARD, fg=MUTED, font=FONT_S).pack(anchor="w", pady=(14, 6))

        section("BAŞLANGIÇ")
        auto_var = tk.BooleanVar(value=autostart_enabled())

        def toggle_auto():
            ok, msg = set_autostart(auto_var.get())
            if not ok:
                messagebox.showerror("RGB Studio", f"Ayarlanamadı:\n{msg}", parent=win)
            auto_var.set(autostart_enabled())

        purple_check(win, auto_var, toggle_auto, "Windows açılınca otomatik başlat (yönetici olarak, onay sormadan)").pack(anchor="w")
        tray_var = tk.BooleanVar(value=self.s.get("keep_in_tray", True))
        purple_check(win, tray_var, lambda: self.s.__setitem__("keep_in_tray", tray_var.get()),
                     "Pencereyi kapatınca arka planda (sistem tepsisinde) çalışsın").pack(anchor="w", pady=(6, 0))
        if self.tray is None:
            tk.Label(win, text="Sistem tepsisi için pystray ve pillow paketleri gerekli.", bg=CARD, fg=PINK,
                     font=FONT).pack(anchor="w", pady=(4, 0))

        section("OPENRGB")
        path = self.s.get("openrgb_path") or "henüz bulunamadı"
        tk.Label(win, text=path, bg=CARD, fg=TXT, font=FONT, wraplength=560, justify="left").pack(anchor="w")
        row = tk.Frame(win, bg=CARD)
        row.pack(anchor="w", pady=(8, 0))
        flat_button(row, "Konumu değiştir", lambda: (win.destroy(), self._locate_openrgb()), bg=CARD2, hover=LINE,
                    fg=TXT, padx=12, pady=5).pack(side="left")
        flat_button(row, "Sunucuyla yeniden başlat", lambda: (win.destroy(), self._restart_openrgb()), bg=CARD2,
                    hover=LINE, fg=TXT, padx=12, pady=5).pack(side="left", padx=8)

        section("PAKETLER")
        missing = missing_packages()
        if missing:
            tk.Label(win, text="Eksik: " + ", ".join(missing), bg=CARD, fg=PINK, font=FONT, wraplength=560,
                     justify="left").pack(anchor="w")
            flat_button(win, "Eksik paketleri kur", lambda: (win.destroy(), self._install_deps(missing)),
                        padx=12, pady=5).pack(anchor="w", pady=(8, 0))
        else:
            tk.Label(win, text="Hepsi kurulu ✓", bg=CARD, fg=GREEN, font=FONT).pack(anchor="w")

        flat_button(win, "Kapat", win.destroy, bg=CARD2, hover=LINE, fg=TXT).pack(anchor="e", pady=(22, 0))

    def _quit(self):
        if self._quitting:
            return
        self._quitting = True
        self.running = False
        with self.lock:
            self.s.update({
                "c1": list(self.params.c1), "c2": list(self.params.c2),
                "speed": round(self.params.speed, 2), "brightness": round(self.brightness * 100),
                "effect": self.effect_cls.name, "selected": sorted(self.sel), "fans": sorted(self.fans),
                "color_order": self.color_order, "react_kb": self.react_kb, "react_ms": self.react_ms,
            })
        save_settings(self.s)
        FAN.stop(wait=2.0)
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.after(150, self.root.destroy)


def main():
    # 1) yönetici değilsek bir kez onay isteyip yönetici olarak yeniden aç
    if sys.platform == "win32" and not is_admin() and "--elevated" not in sys.argv:
        try:
            if restart_as_admin([a for a in sys.argv[1:] if a not in ("--elevated", "--restarted")]):
                return
        except Exception:
            pass          # onay verilmezse normal yetkiyle devam (fan kontrolü ve RAM çalışmayabilir)
    # 2) tek kopya: zaten açıksa onu öne getir
    holder = {}
    wait = 8.0 if ("--elevated" in sys.argv or "--restarted" in sys.argv) else 0.0
    if not claim_single_instance(lambda: holder["app"].uiq.put(("tray", "show")) if "app" in holder else None, wait):
        return
    root = tk.Tk()
    holder["app"] = App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
