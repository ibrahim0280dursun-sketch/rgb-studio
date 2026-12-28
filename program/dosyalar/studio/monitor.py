"""Monitörlerin parlaklığı: Windows'un DDC/CI işlevleri (dxva2.dll, yalnızca ctypes). Cihazlar sayfası, telefon ve modlar kullanır.

DDC yavaştır (okuma da yazma da ~60 ms, yanıt vermeyen monitörde daha çok): `ayarla` yalnızca isteği bırakır, arkadaki iş parçacığı yazar. Yazarken gelen
yeni değer eskisinin yerine geçer, aradakiler hiç yazılmaz. İş bitince iş parçacığı da biter; `durum` sorulmadıkça monitör okunmaz.

Monitörün anahtarı Windows'un aygıt yolundan gelir ("SAM707A#5&2ac4aabb&0&UID20740"): takıldığı giriş değişmedikçe aynı kalır.

Bağlı olduğu modüller: ek_ekran (U, _Aygit, _Ekran), kayit
"""
import ctypes
import sys
import threading
import time
from contextlib import contextmanager

from .ek_ekran import U, _Aygit, _Ekran
from .kayit import gunluk

TAZE_SN = 5            # okunan değer bu kadar saklanır (monitörün kendi düğmesiyle değişmiş olabilir)
ARA_SN = .05           # iki yazma turu arasında: monitöre soluk payı
YERLESME_SN = 2        # yazdıktan sonra bu kadar süre okunmaz: monitör eski değeri söyleyebilir
YOK_SN = 30            # desteklemeyen monitöre bu kadar süre yeniden sorulmaz
YOK = -1               # tutamacı alınamayan ekran: her DDC çağrısı başarısız olur
DENEME = 3             # yazılamayan değer kaç kez denenir


class _Fiziksel(ctypes.Structure):       # PHYSICAL_MONITOR
    _pack_ = 1
    _layout_ = "ms"
    _fields_ = [("h", ctypes.c_void_p), ("ad", ctypes.c_wchar * 128)]


def _dxva2():
    d, h, dw = ctypes.WinDLL("dxva2"), ctypes.c_void_p, ctypes.c_ulong
    d.GetNumberOfPhysicalMonitorsFromHMONITOR.argtypes = [h, ctypes.POINTER(dw)]
    d.GetPhysicalMonitorsFromHMONITOR.argtypes = [h, dw, ctypes.c_void_p]
    d.GetMonitorBrightness.argtypes = [h] + [ctypes.POINTER(dw)] * 3
    d.SetMonitorBrightness.argtypes = [h, dw]
    d.DestroyPhysicalMonitor.argtypes = [h]
    return d


D = _dxva2() if sys.platform == "win32" else None


@contextmanager
def _monitorler():
    """[(anahtar, kutu, tutamaç)]: `fare.ekranlar` sırasıyla (önce ana ekran). Tutamaçlar çıkışta bırakılır."""
    from ctypes import wintypes as W
    kollar, cikti = [], []
    tur = ctypes.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, ctypes.c_void_p, W.LPARAM)
    U.EnumDisplayMonitors(None, None, tur(lambda m, _dc, _r, _l: kollar.append(m) or True), 0)
    try:
        for m in kollar:
            e, n = _Ekran(cb=ctypes.sizeof(_Ekran)), ctypes.c_ulong()
            if not U.GetMonitorInfoW(W.HMONITOR(m), ctypes.byref(e)):
                continue                 # bu arada çıkarıldı
            yollar, i, a = [], 0, _Aygit(cb=ctypes.sizeof(_Aygit))
            while U.EnumDisplayDevicesW(e.ad, i, ctypes.byref(a), 1):          # 1: EDD_GET_DEVICE_INTERFACE_NAME
                if a.bayrak & 1:
                    yollar.append("#".join(a.kimlik.split("#")[1:3]))
                i += 1
            D.GetNumberOfPhysicalMonitorsFromHMONITOR(m, ctypes.byref(n))
            dizi = (_Fiziksel * n.value)()
            var = n.value and D.GetPhysicalMonitorsFromHMONITOR(m, n.value, dizi)
            for j, h in enumerate([f.h or 0 for f in dizi] if var else [YOK]):      # 0 geçerli bir tutamaçtır
                cikti.append((j < len(yollar) and yollar[j] or f"{e.ad}/{j}", tuple(e.yer), h))
        yield sorted(cikti, key=lambda x: (x[1][:2] != (0, 0), x[1]))
    finally:
        for _, _, h in cikti:
            if h != YOK:
                D.DestroyPhysicalMonitor(h)


def _oku(h):
    """(en az, şimdiki, en çok) ya da None: DDC/CI yok, kapalı ya da yanıt gelmedi."""
    a, s, c = ctypes.c_ulong(), ctypes.c_ulong(), ctypes.c_ulong()
    for _ in range(2):                   # DDC arada bir yanıtı kaçırır
        if D.GetMonitorBrightness(h, ctypes.byref(a), ctypes.byref(s), ctypes.byref(c)):
            return (a.value, s.value, c.value) if c.value > a.value else None
    return None


def _yaz(h, deger):
    return bool(D.SetMonitorBrightness(h, deger))


class Monitorler:
    def __init__(self):
        self._hat = threading.Lock()     # DDC'yi aynı anda tek iş kullanır (yavaş)
        self._hal = threading.Lock()     # aşağıdaki alanlar; altında hiç DDC çağrısı yapılmaz
        self._liste = None               # [(anahtar, kutu)]; None: henüz okunmadı
        self._deger = {}                 # anahtar -> %, None: ayarlanamıyor
        self._bekleyen = {}              # anahtar -> yazılacak %
        self._aralik, self._yazildi, self._yok = {}, {}, {}      # yalnızca _hat altında: (en az, en çok); son yazma anı; son "desteklemiyor" yanıtı
        self._an = -1e9                  # son okuma
        self._calisiyor = False

    def durum(self):
        """[{"k": anahtar, "kutu": (sol, üst, sağ, alt), "v": % ya da None}]. Yalnızca ilk çağrı monitörü bekler; sonrakiler eldekini verir, eskidiyse arkada tazeletir."""
        if self._liste is None:
            self.oku()
        elif time.monotonic() - self._an >= TAZE_SN:
            self._baslat()
        with self._hal:
            return [{"k": k, "kutu": kutu, "v": self._bekleyen.get(k, self._deger.get(k))} for k, kutu in self._liste]

    def ayarla(self, degerler):
        """{anahtar: %}; beklemeden döner. Ayarlanamadığı bilinen monitör atlanır."""
        with self._hal:
            for k, v in degerler.items():
                if self._deger.get(k, 0) is not None:
                    self._bekleyen[k] = max(0, min(100, int(v)))
        self._baslat()

    def _baslat(self):
        with self._hal:
            if self._calisiyor:
                return
            self._calisiyor = True
        threading.Thread(target=self._calis, name="monitor", daemon=True).start()

    def _calis(self):
        kalan = {}                       # anahtar -> kaç kez yazılamadı
        while True:
            with self._hal:
                istek = dict(self._bekleyen)
                if not istek and time.monotonic() - self._an < TAZE_SN:
                    self._calisiyor = False
                    return
            if istek:
                self._gonder(istek, kalan)
                time.sleep(ARA_SN)
            else:
                self.oku()

    def _gonder(self, istek, kalan):
        tamam = set()
        try:
            with self._hat, _monitorler() as liste:
                for k, _, h in liste:
                    if k not in istek:
                        continue
                    if k not in self._aralik:
                        o = _oku(h)
                        if not o:
                            continue
                        self._aralik[k] = o[0], o[2]
                    en_az, en_cok = self._aralik[k]
                    if _yaz(h, en_az + round((en_cok - en_az) * istek[k] / 100)):
                        tamam.add(k)
                        self._yazildi[k] = time.monotonic()
        except OSError as e:
            gunluk(f"Ekran parlaklığı: {e}")
        with self._hal:
            for k, v in istek.items():
                if k in tamam:
                    kalan.pop(k, None)
                    if k in self._deger:
                        self._deger[k] = v
                    if self._bekleyen.get(k) == v:       # bu arada yenisi istenmediyse
                        del self._bekleyen[k]
                    continue
                kalan[k] = kalan.get(k, 0) + 1
                if kalan[k] >= DENEME:                   # vazgeç; gerçek durumu yeniden oku
                    del kalan[k], self._bekleyen[k]
                    self._aralik.pop(k, None)
                    self._an = -1e9
                    gunluk(f"Ekran parlaklığı yazılamadı: {k}")

    def oku(self):
        """Monitörleri şimdi okur (bekletir). Yeni yazılan ya da yazılmayı bekleyen değer okunmaz: doğrusu eldekidir."""
        liste, okunan, simdi = [], {}, time.monotonic()
        try:
            with self._hat, _monitorler() as monitorler:
                for k, kutu, h in monitorler:
                    liste.append((k, kutu))
                    if k in self._bekleyen or simdi - self._yazildi.get(k, -1e9) < YERLESME_SN or simdi - self._yok.get(k, -1e9) < YOK_SN:
                        continue
                    o = _oku(h)
                    if o:
                        self._aralik[k] = o[0], o[2]
                        okunan[k] = round((o[1] - o[0]) * 100 / (o[2] - o[0]))
                    elif k not in self._aralik:          # bir kez yanıt verdiyse geçicidir: eldeki değer kalır
                        self._yok[k], okunan[k] = simdi, None
        except OSError as e:
            gunluk(f"Ekran parlaklığı: {e}")
        with self._hal:
            self._deger = {k: okunan.get(k, self._deger.get(k)) for k, _ in liste}
            self._liste, self._an = liste, time.monotonic()


MONITOR = Monitorler()
