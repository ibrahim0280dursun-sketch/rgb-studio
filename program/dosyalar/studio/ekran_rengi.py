"""Ekran rengi modu: seçilen ekranı her cihazda gösterir; Animasyondan ışıklara modu: aynı işi duvar kağıdı, GIF / video ya da hazır
animasyonla yapar. Ekran ayrı iş parçacığında, yalnızca mod açıkken ve saniyede en çok 60 kez küçültülerek okunur (ekran_kopya; olmazsa
GDI). Korumalı video siyah okunur: son renkler bilgisayarın sesiyle dalgalanır, koruma aşılmaz.

Bağlı olduğu modüller: efektler, ekran_kopya, oyunlar, ses, temel; fare ve zemin yalnızca okurken (_yakala)
"""

import ctypes
import math
import sys
import threading
import time
from types import SimpleNamespace

from .efektler import Effect
from .ekran_kopya import EkranKopya
from .oyunlar import OYUNLAR
from .ses import AUDIO
from .temel import BLACK, mix, scale

EN, BOY = 64, 36            # okunan küçük resim
SUTUN, SATIR = 24, 9        # renk bölgeleri (sütun: tam boy klavyenin tuş sütunları kadar)
ARALIK = 1 / 60             # sn; iki okuma arası
GDI_BEKLE = 0.04            # ekran_kopya çalışmıyorsa: GDI okuması pahalı (~35 ms), her birinden önce bu kadar beklenir
DUVAR_ARALIK = 0.15         # duvar kağıdını okumak daha pahalı (~45 ms)
DOSYA_FPS = 15              # GIF / videonun saklanan kare hızı (isiklar.js animasyonCoz ile aynı)
EN_COK_SN = 30              # seçilen GIF / videonun ışıklarda dönen en uzun bölümü
SIYAH_SN = 1.5              # bu kadar süre tam siyahsa görüntü korumalı sayılır, sese geçilir


# Kullanıcının seçimi (ayarlar isik_ekran ve animasyon; App ve Kopru yazar). ekran: fare.ekranlar sırası;
# animasyon: OYUNLAR'dan bir ad, "duvar" ya da "dosya"; kareler: dosyanın SATIR x SUTUN r g b kareleri, art arda
SECIM = SimpleNamespace(ekran=0, animasyon="Pacman", kareler=b"")


KOPYA = EkranKopya()


def _yakala(duvar=False):
    """Seçilen ekranın (duvar: pencerelerin arkasındaki duvar kağıdının) EN x BOY küçültülmüş b g r x baytları; okunamazsa None."""
    from . import fare, zemin                           # burada: tuslar'a bağlılar, o da efektlerden sonra yüklenir
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    P, I = ctypes.c_void_p, ctypes.c_int
    for f, sonuc, arg in ((u.GetDC, P, [P]), (u.ReleaseDC, I, [P, P]), (u.SetThreadDpiAwarenessContext, P, [P]),
                          (u.GetWindowRect, I, [P, P]), (u.PrintWindow, I, [P, P, ctypes.c_uint]),
                          (g.CreateCompatibleDC, P, [P]), (g.CreateCompatibleBitmap, P, [P, I, I]), (g.SelectObject, P, [P, P]),
                          (g.SetStretchBltMode, I, [P, I]), (g.StretchBlt, I, [P, I, I, I, I, P, I, I, I, I, ctypes.c_uint]),
                          (g.GetBitmapBits, I, [P, I, P]), (g.DeleteObject, I, [P]), (g.DeleteDC, I, [P])):
        f.restype, f.argtypes = sonuc, arg
    u.SetThreadDpiAwarenessContext(-4)                  # ölçekli ekranda da gerçek pikseller
    ekranlar = fare.ekranlar()
    if not ekranlar:
        return None
    kutu = x, y, sag, alt = ekranlar[SECIM.ekran if SECIM.ekran < len(ekranlar) else 0]      # seçilen ekran çıkarıldıysa ana ekran
    if not duvar:
        veri = KOPYA.oku(kutu, EN, BOY)
        if veri:
            return veri
        time.sleep(GDI_BEKLE)
    w, h, ekran = sag - x, alt - y, u.GetDC(None)
    silinecek = []

    def tuval(en, boy):
        dc, resim = g.CreateCompatibleDC(ekran), g.CreateCompatibleBitmap(ekran, en, boy)
        silinecek.append((dc, resim, g.SelectObject(dc, resim)))
        return dc, resim

    try:
        kaynak = ekran
        if duvar:
            pencere, k = zemin._taban(), (ctypes.c_long * 4)()
            if not pencere or not u.GetWindowRect(pencere, k):
                return None
            kaynak, _ = tuval(k[2] - k[0], k[3] - k[1])
            if not u.PrintWindow(pencere, kaynak, 2):   # PW_RENDERFULLCONTENT: üstünde pencere olsa da çizilen içerik
                return None
            x, y = x - k[0], y - k[1]
        dc, resim = tuval(EN, BOY)
        g.SetStretchBltMode(dc, 4)                      # HALFTONE: atlanan piksel yok, gerçek ortalama
        tampon = ctypes.create_string_buffer(EN * BOY * 4)
        tamam = g.StretchBlt(dc, 0, 0, EN, BOY, kaynak, x, y, w, h, 0x00CC0020)
        return tampon.raw if tamam and g.GetBitmapBits(resim, len(tampon), tampon) == len(tampon) else None
    finally:
        for dc, resim, eski in silinecek:
            g.SelectObject(dc, eski)
            g.DeleteObject(resim)
            g.DeleteDC(dc)
        u.ReleaseDC(None, ekran)


def bolgeler(veri):
    """Okunan resim -> SATIR x SUTUN bölgenin (r, g, b) ortalamaları, soldan sağa ve yukarıdan aşağı. Tam siyahsa None."""
    import numpy as np
    resim = np.frombuffer(veri, np.uint8).reshape(BOY, EN, 4)[:, :, 2::-1]      # b g r x -> r g b
    parlak = resim.max(axis=2)
    if np.count_nonzero(parlak > 2) < EN * BOY * .02:       # imleç ya da oynatıcı düğmesi görüntü sayılmaz
        return None
    dolu = parlak > 6
    satir, sutun = dolu.any(axis=1), dolu.any(axis=0)
    ust, alt = (int(k[:BOY // 4].argmax()) for k in (satir, satir[::-1]))       # film şeridi (yanda / üstte siyah) kırpılır; hepsi siyahsa 0
    sol, sag = (int(k[:EN // 4].argmax()) for k in (sutun, sutun[::-1]))
    resim = resim[ust:BOY - alt, sol:EN - sag]
    ys = np.arange(SATIR + 1) * resim.shape[0] // SATIR     # bölge sınırları
    xs = np.arange(SUTUN + 1) * resim.shape[1] // SUTUN
    toplam = np.add.reduceat(np.add.reduceat(resim, ys[:-1], axis=0, dtype=np.int64), xs[:-1], axis=1)
    alan = np.diff(ys)[:, None] * np.diff(xs)
    return [tuple(renk) for renk in (toplam / alan[:, :, None]).reshape(-1, 3).tolist()]


class EkranOkuyucu:
    """Tek ve kalıcı iş parçacığı; mod kapalıyken bekler. izgara: son görülen renkler, siyah: görüntü SIYAH_SN'dir yok."""

    def __init__(self, yakala, aralik, birak=lambda: None):
        self.yakala, self.aralik, self.birak = yakala, aralik, birak      # birak: mod kapanınca okuma kaynağını bırakır
        self.izgara, self.siyah, self.active = None, False, threading.Event()
        self._basladi, self._goruldu, self.error = False, 0.0, None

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
        try:
            import numpy        # noqa: F401  (ilk yükleme ~110 ms: yalnızca mod açılınca ve burada)
        except Exception as e:
            self.error, self._basladi = f"numpy yüklenemedi: {e}", False
            return
        self.error = None
        while True:
            if not self.active.is_set():
                self.birak()
                self.active.wait()
            t = time.perf_counter()
            self.isle(self.yakala(), t)
            time.sleep(max(0.002, self.aralik - (time.perf_counter() - t)))


EKRAN = EkranOkuyucu(lambda: _yakala(), ARALIK, KOPYA.kapat)
DUVAR = EkranOkuyucu(lambda: _yakala(True), DUVAR_ARALIK)


class EkranRengi(Effect):
    """Her cihaz ekranın tamamını gösterir; motor kare() çağırır (hedefli). Renk olduğu gibi gelir: hız ve yoğunluk ayarı geciktirmez."""
    name = "Ekran rengi"
    hedefli = True
    yumusat = 60            # 1/sn; iki okuma arasındaki basamağı yumuşatır (~17 ms)
    butun = False           # True: görüntü tek tek cihazlara değil, bütün sahneye yayılır

    def __init__(self):
        super().__init__()
        self.kaynak, self.yer, self.renkler, self.sure, self.duzey = EKRAN, None, {}, 0.0, 0.0
        self._son = None, []

    def _yerlestir(self, hedefler):
        """Her LED'in _genis listesindeki yeri. Cihazın genişliği (yüksekliği) yoksa LED o satırın (sütunun) ortalamasını alır."""
        yer = {}
        for grup in [hedefler] if self.butun else [[tg] for tg in hedefler]:
            noktalar = [q for tg in grup for q in tg["pos"]] or [(0, 0)]
            x0, y0 = (min(k) for k in zip(*noktalar))
            w, h = (max(k) - a for k, a in zip(zip(*noktalar), (x0, y0)))
            for tg in grup:
                yer[tg["id"]] = [(min(SATIR - 1, int((y - y0) / h * SATIR)) if h > 1e-6 else SATIR) * (SUTUN + 1) +
                                 (min(SUTUN - 1, int((x - x0) / w * SUTUN)) if w > 1e-6 else SUTUN) for x, y in tg["pos"]]
        self.yer = hedefler, yer, self.butun

    def _genis(self, izgara):
        """Izgara + her satırın sonunda satır ortalaması + en altta sütun ortalamaları ve genel ortalama."""
        if self._son[0] is not izgara:                  # ekran motordan seyrek okunur: aynı resim yeniden hesaplanmaz
            ort = lambda dizi: tuple(sum(k) / len(dizi) for k in zip(*dizi))
            satirlar = [izgara[i:i + SUTUN] for i in range(0, len(izgara), SUTUN)]
            satirlar = [s + [ort(s)] for s in satirlar]
            self._son = izgara, [c for s in satirlar for c in s] + [ort(k) for k in zip(*satirlar)]
        return self._son[1]

    def _ses(self):
        """Görüntü yokken parlaklık (0-1): sesin düzeyi; ses dinlenmiyorsa sabit ve kısık."""
        return AUDIO.snapshot()["level"] if AUDIO.active and not AUDIO.error else .3

    def kare(self, hedefler, dt, p):
        if self.yer is None or self.yer[2] is not self.butun or len(self.yer[0]) != len(hedefler) or any(a is not b for a, b in zip(self.yer[0], hedefler)):
            self._yerlestir(hedefler)
        izgara, siyah = self.kaynak.izgara, self.kaynak.siyah
        if izgara is None:                              # mod siyah ekranla açıldı: paletin renkleri
            izgara = [mix(p.c1, p.c2, i % SUTUN / (SUTUN - 1)) if siyah else BLACK for i in range(SATIR * SUTUN)]
        self.sure += dt
        if siyah:
            self.duzey = max(self._ses(), self.duzey - dt * 1.2)
            dalga = [.06 + .94 * self.duzey * (.7 + .3 * math.sin(self.sure * 2 - x * .6)) for x in range(SUTUN)]
            izgara = [scale(c, dalga[i % SUTUN]) for i, c in enumerate(izgara)]
        genis = self._genis(izgara)
        oran, out = 1 - math.exp(-dt * self.yumusat), {}
        for tg in hedefler:
            hedef = [genis[i] for i in self.yer[1][tg["id"]]]
            eski = self.renkler.get(tg["id"])
            out[tg["id"]] = [mix(a, b, oran) for a, b in zip(eski, hedef)] if eski and len(eski) == len(hedef) else hedef
        self.renkler = out
        return out

    def frame(self, t, dt, p):
        return self.kare([{"id": "", "n": self.n, "pos": [(i, 0) for i in range(self.n)]}], dt, p)[""]


class AnimasyonIsik(EkranRengi):
    """Seçilen animasyon (SECIM.animasyon) ışıklarda oynar: hazır animasyon bütün sahneye yayılır, duvar kağıdı ve dosya her cihazda tamdır."""
    name = "Animasyondan ışıklara"
    yumusat = 20            # ~50 ms: dosya saniyede 15, duvar kağıdı ~7 kare
    BOS = [BLACK] * (SATIR * SUTUN)
    TUVAL = {"id": "", "n": SATIR * SUTUN, "pos": [(x, y) for y in range(SATIR) for x in range(SUTUN)],
             "mat": (SUTUN, SATIR, list(range(SUTUN)) * SATIR, [y for y in range(SATIR) for _ in range(SUTUN)])}

    def __init__(self):
        super().__init__()
        self.oyun, self.an, self._kare_no = None, 0.0, None

    def _dosya(self, dt, p):
        kareler, boy = SECIM.kareler, SATIR * SUTUN * 3
        if not kareler:
            return self.BOS
        self.an += dt * p.speed
        no = id(kareler), int(self.an * DOSYA_FPS) % (len(kareler) // boy)
        if self._kare_no != no:
            k = kareler[no[1] * boy:(no[1] + 1) * boy]
            self._kare_no, self._resim = no, list(zip(k[::3], k[1::3], k[2::3]))
        return self._resim

    def kare(self, hedefler, dt, p):
        secim = SECIM.animasyon
        self.butun = secim in OYUNLAR
        if self.butun:
            if type(self.oyun) is not OYUNLAR[secim]:
                self.oyun = OYUNLAR[secim]()
            izgara = self.oyun.kare([self.TUVAL], dt, p)[""]
        else:
            izgara = self._dosya(dt, p) if secim == "dosya" else DUVAR.izgara or self.BOS
        self.kaynak = SimpleNamespace(izgara=izgara, siyah=False)
        return super().kare(hedefler, dt, p)
