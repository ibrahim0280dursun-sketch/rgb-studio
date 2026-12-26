"""Ekran rengi modu: ana ekranın renklerini cihazlara yayar. Ekran ayrı iş parçacığında, yalnızca mod açıkken saniyede 10 kez
küçültülerek okunur (GDI). Korumalı video siyah okunur: son renkler bilgisayarın sesiyle dalgalanır, koruma aşılmaz.

Bağlı olduğu modüller: efektler, ses, temel
"""

import ctypes
import math
import sys
import threading
import time

from .efektler import Effect
from .ses import AUDIO
from .temel import BLACK, mix, scale

EN, BOY = 64, 36            # okunan küçük resim
SUTUN, SATIR = 16, 9        # renk bölgeleri
ARALIK = 0.1                # sn; iki okuma arası
SIYAH_SN = 1.5              # bu kadar süre tam siyahsa görüntü korumalı sayılır, sese geçilir


def _yakala():
    """Ana ekranın EN x BOY küçültülmüş b g r x baytları; okunamazsa (kilit / yönetici izni ekranı) None."""
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    P, I = ctypes.c_void_p, ctypes.c_int
    for f, sonuc, arg in ((u.GetDC, P, [P]), (u.ReleaseDC, I, [P, P]), (u.SetThreadDpiAwarenessContext, P, [P]),
                          (g.CreateCompatibleDC, P, [P]), (g.CreateCompatibleBitmap, P, [P, I, I]), (g.SelectObject, P, [P, P]),
                          (g.SetStretchBltMode, I, [P, I]), (g.StretchBlt, I, [P, I, I, I, I, P, I, I, I, I, ctypes.c_uint]),
                          (g.GetBitmapBits, I, [P, I, P]), (g.DeleteObject, I, [P]), (g.DeleteDC, I, [P])):
        f.restype, f.argtypes = sonuc, arg
    u.SetThreadDpiAwarenessContext(-4)                  # ölçekli ekranda da gerçek pikseller
    ekran = u.GetDC(None)
    dc, resim = g.CreateCompatibleDC(ekran), g.CreateCompatibleBitmap(ekran, EN, BOY)
    eski = g.SelectObject(dc, resim)
    try:
        g.SetStretchBltMode(dc, 3)                      # COLORONCOLOR
        tampon = ctypes.create_string_buffer(EN * BOY * 4)
        tamam = g.StretchBlt(dc, 0, 0, EN, BOY, ekran, 0, 0, u.GetSystemMetrics(0), u.GetSystemMetrics(1), 0x00CC0020)
        return tampon.raw if tamam and g.GetBitmapBits(resim, len(tampon), tampon) == len(tampon) else None
    finally:
        g.SelectObject(dc, eski)
        g.DeleteObject(resim)
        g.DeleteDC(dc)
        u.ReleaseDC(None, ekran)


def bolgeler(veri):
    """Okunan resim -> SATIR x SUTUN bölgenin (r, g, b) ortalamaları, soldan sağa ve yukarıdan aşağı. Tam siyahsa None."""
    satirlar = [[veri[i:i + 3] for i in range(y * EN * 4, (y + 1) * EN * 4, 4)] for y in range(BOY)]
    dolu = lambda dizi: any(max(p) > 6 for p in dizi)
    if sum(max(p) > 2 for s in satirlar for p in s) < EN * BOY * .02:       # imleç ya da oynatıcı düğmesi görüntü sayılmaz
        return None
    ust = next((y for y in range(BOY // 4) if dolu(satirlar[y])), 0)         # film şeridi (yanda / üstte siyah) kırpılır
    alt = next((y for y in range(BOY // 4) if dolu(satirlar[-1 - y])), 0)
    sol = next((x for x in range(EN // 4) if dolu(s[x] for s in satirlar)), 0)
    sag = next((x for x in range(EN // 4) if dolu(s[-1 - x] for s in satirlar)), 0)
    w, h, out = EN - sol - sag, BOY - ust - alt, []
    for y in range(SATIR):
        for x in range(SUTUN):
            p = [q for s in satirlar[ust + y * h // SATIR:ust + (y + 1) * h // SATIR]
                 for q in s[sol + x * w // SUTUN:sol + (x + 1) * w // SUTUN]]
            b, g, r = (sum(k) / len(p) for k in zip(*p))
            gri = (r + g + b) / 3                       # ortalama alınca solan renk biraz canlanır
            out.append(tuple(max(0.0, min(255.0, gri + (k - gri) * 1.4)) for k in (r, g, b)))
    return out


class EkranOkuyucu:
    """Tek ve kalıcı iş parçacığı; mod kapalıyken bekler. izgara: son görülen renkler, siyah: görüntü SIYAH_SN'dir yok."""

    def __init__(self):
        self.izgara, self.siyah, self.active = None, False, threading.Event()
        self._basladi, self._goruldu = False, 0.0

    def start(self):
        if self.active.is_set() or sys.platform != "win32":
            return
        self.siyah, self._goruldu = False, time.perf_counter()
        self.active.set()
        if not self._basladi:
            self._basladi = True
            threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.active.clear()

    def isle(self, veri, simdi):
        if veri is None:                    # kilit ekranı: son renkler kalır
            self._goruldu = simdi
            return
        yeni = bolgeler(veri)
        if yeni:
            self.izgara, self.siyah, self._goruldu = yeni, False, simdi
        elif simdi - self._goruldu >= SIYAH_SN:
            self.siyah = True

    def _run(self):
        while True:
            self.active.wait()
            t = time.perf_counter()
            self.isle(_yakala(), t)
            time.sleep(max(0.02, ARALIK - (time.perf_counter() - t)))


EKRAN = EkranOkuyucu()


class EkranRengi(Effect):
    """LED'lerin yerine göre renk verir; motor kare() çağırır (hedefli). p.speed: rengin ne kadar çabuk değiştiği."""
    name = "Ekran rengi"
    hedefli = True

    def __init__(self):
        super().__init__()
        self.kaynak, self.yer, self.renkler, self.sure, self.duzey = EKRAN, None, {}, 0.0, 0.0

    def _yerlestir(self, hedefler):
        """Her LED'in bölgesi: cihazların birlikte kapladığı alan ekranın tamamına yayılır. Tek LED'li cihazda None (genel renk)."""
        noktalar = [q for tg in hedefler if tg["n"] > 1 for q in tg["pos"]] or [(0, 0)]
        x0, y0 = (min(k) for k in zip(*noktalar))
        w, h = (max(1e-6, max(k) - a) for k, a in zip(zip(*noktalar), (x0, y0)))
        self.yer = hedefler, [[None] if tg["n"] == 1 else
                              [min(SATIR - 1, int((y - y0) / h * SATIR)) * SUTUN + min(SUTUN - 1, int((x - x0) / w * SUTUN))
                               for x, y in tg["pos"]] for tg in hedefler]

    def _ses(self):
        """Görüntü yokken parlaklık (0-1): sesin düzeyi; ses dinlenmiyorsa sabit ve kısık."""
        return AUDIO.snapshot()["level"] if AUDIO.active and not AUDIO.error else .3

    def kare(self, hedefler, dt, p):
        if self.yer is None or len(self.yer[0]) != len(hedefler) or any(a is not b for a, b in zip(self.yer[0], hedefler)):
            self._yerlestir(hedefler)
        izgara, siyah = self.kaynak.izgara, self.kaynak.siyah
        if izgara is None:                              # mod siyah ekranla açıldı: paletin renkleri
            izgara = [mix(p.c1, p.c2, i % SUTUN / (SUTUN - 1)) if siyah else BLACK for i in range(SATIR * SUTUN)]
        self.sure += dt
        if siyah:
            self.duzey = max(self._ses(), self.duzey - dt * 1.2)
            dalga = [.06 + .94 * self.duzey * (.7 + .3 * math.sin(self.sure * 2 - x * .6)) for x in range(SUTUN)]
            izgara = [scale(c, dalga[i % SUTUN]) for i, c in enumerate(izgara)]
        genel = tuple(sum(k) / len(izgara) for k in zip(*izgara))
        oran, out = 1 - math.exp(-dt * 8 * max(.2, p.speed)), {}
        for tg, yer in zip(hedefler, self.yer[1]):
            hedef = [genel if i is None else izgara[i] for i in yer]
            eski = self.renkler.get(tg["id"])
            out[tg["id"]] = [mix(a, b, oran) for a, b in zip(eski, hedef)] if eski and len(eski) == len(hedef) else hedef
        self.renkler = out
        return out

    def frame(self, t, dt, p):
        return self.kare([{"id": "", "n": self.n, "pos": [(i, 0) for i in range(self.n)]}], dt, p)[""]
