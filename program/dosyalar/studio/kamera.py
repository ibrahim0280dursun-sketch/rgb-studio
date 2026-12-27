"""Telefon kamerası: Windows'ta "RGB Studio Kamera"yı açar ve telefondan gelen kareleri ona yazar.
Kamerayı Windows'un kamera hizmeti gösterir; yüklediği DLL'in kaynağı kamera-eklentisi/, derlenmişi dosyalar/kamera_eklentisi/.
Kareler yalnızca paylaşılan bellekten geçer, diske yazılmaz.

Bağlı olduğu modüller: kayit, ses_cikis (_com_call), ses_eklenti (betik_calistir, engel)
"""

import contextlib
import ctypes
import filecmp
import functools
import io
import os
import sys
import threading

from .kayit import write_log
from .ses_cikis import _com_call
from .ses_eklenti import betik_calistir, engel as _engel

CLSID = "{5E0B7C4E-93B1-4B0E-8C1D-6F6A2D7E4A11}"      # kamera-eklentisi/kamera.h ile aynı: CLSID, ADI, EN, BOY ve bellek düzeni
ADI = "Global\\RGBStudioKamera"
EN, BOY, BAS, KARE = 1280, 720, 64, 1280 * 720 * 3 // 2
YENIDEN = 5                                            # kamera açılamazsa bu kadar saniye sonra yeniden denenir
KAYNAK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kamera_eklentisi")
DLL = os.path.join(os.environ.get("ProgramFiles", ""), "RGB Studio Kamera", "kamera.dll")


@functools.cache
def _tablo():
    """JPEG tam aralıklı (0-255), video 16-235 / 16-240 bekler: Y, Cb, Cr için PIL tablosu."""
    return [round(16 + x * 219 / 255) for x in range(256)] + 2 * [round(128 + (x - 128) * 224 / 255) for x in range(256)]


def kurulu():
    """Dosya da Windows kaydı da yerinde mi: yarım kalan kurulum kurulu sayılmaz, kart yeniden kurdurur."""
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Classes\CLSID\{CLSID}\InprocServer32"))
    except OSError:
        return False
    return os.path.isfile(DLL)


def eski():
    """Programla gelen eklenti kurulandan farklı mı."""
    try:
        return kurulu() and not filecmp.cmp(os.path.join(KAYNAK, "kamera.dll"), DLL, shallow=False)
    except OSError:
        return False


def engel():
    """Bu bilgisayarda kamera neden kurulamaz; engel yoksa ""."""
    if sys.getwindowsversion().build < 22000:
        return "Telefon kamerası Windows 11 ister."
    return "Windows'ta Akıllı Uygulama Denetimi açık: imzasız kamera eklentisini yüklemez." if _engel() else ""


@contextlib.contextmanager
def _sanal():
    """Windows'taki kamera kaydı (IMFVirtualCamera). Kalıcıdır, _sil'e kadar listede durur: "Çok uygulamalı kamera" ayarını
    Windows kaydın üstünde tutar, kayıt silinince ayar da gider."""
    ole, mf, cam = ctypes.windll.ole32, ctypes.OleDLL("mfplat"), ctypes.c_void_p()
    com = ole.CoInitializeEx(None, 0)                  # < 0: iş parçacığında COM başka kipte zaten açık, öyle kullanılır
    try:
        mf.MFStartup(0x20070, 0)
        try:
            ctypes.OleDLL("mfsensorgroup").MFCreateVirtualCamera(      # yazılım kamerası, kalıcı, yalnızca bu kullanıcı
                0, 1, 0, ctypes.c_wchar_p("RGB Studio Kamera"), ctypes.c_wchar_p(CLSID), None, 0, ctypes.byref(cam))
            yield cam
        finally:
            if cam:
                for no in (43, 2):                     # Shutdown, Release
                    try:
                        _com_call(cam, no)
                    except OSError:
                        pass
            mf.MFShutdown()
    finally:
        if com >= 0:
            ole.CoUninitialize()


def _sil():
    """Kamerayı Windows'un listesinden siler."""
    try:
        with _sanal() as cam:
            _com_call(cam, 38)                         # IMFVirtualCamera.Remove
    except OSError as e:
        write_log(f"Kamera listeden silinemedi: {e}", "kamera")


def calistir(adim):
    """"kur" / "kaldir". Dönüş: hata metni ya da ""."""
    if adim == "kaldir":
        _sil()                                         # DLL gitmeden önce: Windows kamerayı onunla tanır
    return betik_calistir(os.path.join(KAYNAK, "kamera_eklentisi.ps1"), adim)


def nv12(jpeg, donus, hedef):
    """JPEG kareyi `donus` x 90 derece (saat yönünde) çevirip 1280 x 720'ye sığdırır, NV12 olarak hedefe (KARE baytlık dizi) yazar."""
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(jpeg), formats=("JPEG",))
    if max(im.size) > 1920:
        raise ValueError("Kare çok büyük")
    im.draft("YCbCr", im.size)                         # renk çevrimi yapılmasın
    if im.mode != "YCbCr":
        im = im.convert("YCbCr")
    yan = donus % 2                                    # önce küçült, sonra çevir: dik telefonda çevrilecek nokta üçte bire iner
    en, boy = im.size[::-1] if yan else im.size
    oran = min(EN / en, BOY / boy)
    en, boy = max(1, round(en * oran)), max(1, round(boy * oran))
    if im.size != (yeni := (boy, en) if yan else (en, boy)):
        im = im.resize(yeni, Image.Resampling.BILINEAR)
    if donus % 4:
        im = im.transpose((Image.Transpose.ROTATE_270, Image.Transpose.ROTATE_180, Image.Transpose.ROTATE_90)[donus % 4 - 1])
    im = im.point(_tablo())
    if im.size != (EN, BOY):
        kucuk, im = im, Image.new("YCbCr", (EN, BOY), (16, 128, 128))
        im.paste(kucuk, ((EN - en) // 2, (BOY - boy) // 2))
    a = np.asarray(im)
    hedef[:EN * BOY].reshape(BOY, EN)[:] = a[..., 0]
    hedef[EN * BOY:].reshape(BOY // 2, EN // 2, 2)[:] = a[::2, ::2, 1:]


def kapali_resmi():
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (EN, BOY), (18, 14, 28))
    try:
        font = ImageFont.truetype("segoeui.ttf", 56)
    except OSError:
        font = ImageFont.load_default(56)
    ImageDraw.Draw(im).text((EN // 2, BOY // 2), "Kamera kapalı", (200, 196, 214), font, anchor="mm")
    o = io.BytesIO()
    im.save(o, "JPEG", quality=90)
    return o.getvalue()


class _Bellek:
    """DLL'in açtığı paylaşılan bellek; o açana kadar (kamerayı bir uygulama kullanana kadar) yoktur."""

    def __init__(self, adi=ADI):
        k = self._k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenFileMappingW.restype = k.MapViewOfFile.restype = k.OpenEventW.restype = ctypes.c_void_p
        self._h = k.OpenFileMappingW(6, False, adi)    # FILE_MAP_READ | FILE_MAP_WRITE
        if not self._h:
            raise FileNotFoundError(adi)
        self._p = k.MapViewOfFile(ctypes.c_void_p(self._h), 6, 0, 0, BAS + 3 * KARE)
        self._olay = k.OpenEventW(2, False, adi + "Olay")      # EVENT_MODIFY_STATE
        if not self._p:
            self.kapat()
            raise OSError("Kamera belleği açılamadı")
        self.sira, self._istek = ctypes.c_long.from_address(self._p), ctypes.c_long.from_address(self._p + 4)

    def izleniyor(self):
        return (self._k.GetTickCount() - self._istek.value) & 0xFFFFFFFF < 2000

    def yaz(self, jpeg, donus=0):
        import numpy as np
        n = (self.sira.value & 0x3FFFFFFF) + 1
        nv12(jpeg, donus, np.frombuffer((ctypes.c_ubyte * KARE).from_address(self._p + BAS + n % 3 * KARE), np.uint8))
        self.sira.value = n                            # kare bütünüyle yazıldıktan sonra
        if self._olay:
            self._k.SetEvent(ctypes.c_void_p(self._olay))

    def kapat(self):
        if self._p:
            self._k.UnmapViewOfFile(ctypes.c_void_p(self._p))
        for h in (self._h, self._olay):
            if h:
                self._k.CloseHandle(ctypes.c_void_p(h))
        self._p = self._h = self._olay = None


class Kamera:
    """Windows'taki kamerayı açık tutar. Yayın: tek telefon (`yayin` = adı); kesen(): o telefonun bağlantısını kapatır."""
    acik = False

    def __init__(self, bellek=_Bellek):
        self._bellek_ac, self._bellek = bellek, None
        self._kilit = threading.Lock()
        self._dur, self._is = threading.Event(), None
        self.yayin, self._kesen, self.hata = "", None, ""
        self._kapali = None                            # "Kamera kapalı" resmi; yazıldıysa _kapandi
        self._kapandi = False

    def baslat(self):
        if self._is and self._is.is_alive() or not kurulu():
            return
        self._dur.clear()
        self.hata = ""
        self._is = threading.Thread(target=self._calis, daemon=True, name="kamera")
        self._is.start()

    def durdur(self):
        self.kes()
        self._dur.set()
        if self._is:
            self._is.join(10)

    def _calis(self):
        while not self._dur.is_set():
            try:
                with _sanal() as cam:
                    _com_call(cam, 36, ctypes.c_void_p())      # IMFVirtualCamera.Start
                    self.hata, self.acik = "", True
                    while not self._dur.wait(0.3):
                        self._bak()
            except Exception as e:                     # güncellemeden hemen sonra Windows geçici olarak açmayabilir: yeniden denenir
                hata = f"Kamera açılamadı: {e}"
                if hata != self.hata:
                    write_log(hata, "kamera")
                self.hata = hata
                self._dur.wait(YENIDEN)
            finally:
                self.acik = False
        with self._kilit:
            if self._bellek:
                try:
                    if self.yayin or not self._kapandi:        # kamera listede kalır: telefonun son karesi donup kalmasın
                        self._bellek.yaz(self._kapali or kapali_resmi())
                finally:
                    self._bellek.kapat()
                    self._bellek = None

    def _bak(self):
        """Belleği bulur; yayın yokken "Kamera kapalı" resmini yazar."""
        with self._kilit:
            if not self._bellek:
                try:
                    self._bellek, self._kapandi = self._bellek_ac(), False
                except OSError:
                    return
            if not self.yayin and not self._kapandi:
                self._kapali = self._kapali or kapali_resmi()
                self._bellek.yaz(self._kapali)
                self._kapandi = True

    def al(self, ad, kesen):
        """Yayını `ad` telefonuna verir; hata metni ya da "". Aynı telefon yeniden bağlanınca eski bağlantısı düşer."""
        with self._kilit:
            if not self.acik:
                return self.hata or "Bilgisayarda telefon kamerası kurulu değil: Telefon > Telefon kamerası"
            if self.yayin and self.yayin != ad:
                return f'Şu an "{self.yayin}" kamera olarak kullanılıyor'
            eski, self.yayin, self._kesen = self._kesen, ad, kesen
        if eski:
            eski()
        return ""

    def birak(self, kesen):
        with self._kilit:
            if self._kesen is kesen:
                self.yayin, self._kesen, self._kapandi = "", None, False

    def kes(self):
        """Yayını bilgisayardan durdurur."""
        kesen = self._kesen
        if kesen:
            kesen()

    def kare(self, kesen, jpeg, donus):
        with self._kilit:
            if self._kesen is kesen and self._bellek and self._bellek.izleniyor():      # kamerayı kullanan yoksa boşuna çözülmez
                self._bellek.yaz(jpeg, donus)
