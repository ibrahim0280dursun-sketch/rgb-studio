"""Bilgisayar başında yokken ışıkları kısar / söndürür (Sistem > Özellikler: "yokluk"; ayarlar yokluk_dk, yokluk_isik).
Yalnızca `isik` çarpanını verir: motor onu karenin kopyasına uygular (motor._frame_settings), kayıtlı parlaklık, mod ve güç değişmez.

"Başında": klavye / fare (GetLastInputInfo), oyun kolu, telefondan girdi ya da ışık komutu (`basinda`), film (ekranı açık tutan ve
ses çalan program) ve öndeki tam ekran pencere (oyun, film, sunum). Kilit tepsi penceresinden gelir (`kilit`): süre beklenmez;
kilitliyken yalnızca telefon "başında" sayılır.

Bağlı olduğu modüller: fare, kayit, ozellikler, ses_duzey
"""
import ctypes
import threading
import time
from ctypes import wintypes as W

from . import ozellikler, ses_duzey
from .fare import U, tam_ekran_mi
from .kayit import bir_kez

SURELER = (1, 5, 10, 15, 30, 60)      # dk
KISIK_ISIK = .2                       # "Kısılsın": o anki ışığın bu kadarı
FILM_SN = 5                           # film / tam ekran denetiminin aralığı (ses oturumlarını okumak ~6 ms)
KOL_SN = 5                            # yeni takılan oyun kolu bu aralıkla aranır (boş yuvaları sormak yavaştır)
KOL_PAY = .15                         # çubuk bu kadar oynamadıysa titreme / kayma sayılır


def bos_sn():
    """Son klavye / fare girdisinden beri geçen süre (sn)."""
    v = (W.DWORD * 2)(8)                                        # LASTINPUTINFO: boyut, an
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(v))
    fark = (ctypes.windll.kernel32.GetTickCount() - v[1]) & 0xFFFFFFFF      # sayaç 49 günde bir başa döner
    return fark / 1000 if fark < 1 << 31 else 0.0               # girdinin anı sayaçtan ileride olabilir


def film_ya_da_oyun():
    """Tam ekran pencere önde mi ya da film oynuyor mu. Yalnızca ekranı açık tutmak yetmez: bunu sürekli isteyen araçlar var."""
    if tam_ekran_mi(U.GetForegroundWindow(), hepsi=True):
        return True
    v = W.ULONG()
    ctypes.windll.powrprof.CallNtPowerInformation(16, None, 0, ctypes.byref(v), 4)      # SystemExecutionState
    return bool(v.value & 2) and ses_duzey.program_caliyor()                            # ES_DISPLAY_REQUIRED


def _xinput(i):
    v = (ctypes.c_ubyte * 16)()
    if ctypes.windll.xinput1_4.XInputGetState(i, ctypes.byref(v)):
        return None
    return bytes(v[4:6]), [v[6] / 255, v[7] / 255, *(x / 65535 for x in (ctypes.c_short * 4).from_buffer(v, 8))]


def _winmm(i):
    """XInput olmayan kollar (PlayStation vb.)."""
    v = (W.DWORD * 13)(52, 0xFF)                                # JOYINFOEX, JOY_RETURNALL
    if ctypes.windll.winmm.joyGetPosEx(i, ctypes.byref(v)):
        return None
    return (v[8], v[10]), [x / 65535 for x in v[2:8]]           # düğmeler ve yön tuşu, eksenler


def _aygit_sayisi():
    n = W.UINT()
    ctypes.windll.user32.GetRawInputDeviceList(None, ctypes.byref(n), 8 + ctypes.sizeof(ctypes.c_void_p))
    return n.value


class Kollar:
    def __init__(self):
        self._son, self._ara = {}, 0.0      # (okuyan, sıra) -> son sayılan durum
        self._aygit = None

    def oynadi(self, simdi):
        """Son çağrıdan beri bir kolun düğmesine basıldı ya da çubuğu oynatıldı mı."""
        yuvalar = list(self._son)
        if simdi >= self._ara:
            self._ara = simdi + KOL_SN
            once, self._aygit = self._aygit, _aygit_sayisi()
            if once not in (None, self._aygit):
                ctypes.windll.winmm.joyConfigChanged(0)      # winmm listesini yenilesin; bütün programlara duyurulur, boşuna çağrılmaz
            yuvalar = [(_xinput, i) for i in range(4)] + [(_winmm, i) for i in range(16)]
        oynadi = False
        for oku, i in yuvalar:
            v, eski = oku(i), self._son.get((oku, i))
            if v is None:
                self._son.pop((oku, i), None)
            elif eski is None or v[0] != eski[0] or any(abs(a - b) > KOL_PAY for a, b in zip(v[1], eski[1])):
                self._son[oku, i] = v
                oynadi = oynadi or eski is not None
        return oynadi


class Yokluk:
    def __init__(self, app):
        self._app = app
        self.yok = False
        self._son = time.monotonic()        # son "başında" anı
        self._kilit_an = None               # Windows kilitliyse kilitlendiği an
        self._film_an = 0.0
        self._kollar = Kollar()
        self._uyan = threading.Event()

    @property
    def isik(self):
        """Işığın çarpanı: 1 dokunma, 0 sönük."""
        return 1.0 if not self.yok else KISIK_ISIK if self._app.s.get("yokluk_isik") == "kis" else 0.0

    def basinda(self):
        """Telefondan fare / klavye ya da ışık komutu geldi (Windows kilitliyken GetLastInputInfo bunu görmez)."""
        self._son = time.monotonic()
        self._uyan.set()

    def kilit(self, kilitli):
        """Windows kilitlendi / açıldı (tepsi.py)."""
        self._son = time.monotonic()
        self._kilit_an = self._son if kilitli else None
        self._uyan.set()

    def _hesapla(self):
        simdi, s = time.monotonic(), self._app.s
        if not ozellikler.acik(s, "yokluk"):
            self._son = simdi
            return False
        sure = 60 * (s.get("yokluk_dk") if s.get("yokluk_dk") in SURELER else 10)
        if self._kilit_an is not None:
            return self._son <= self._kilit_an or simdi - self._son >= sure
        if self._kollar.oynadi(simdi):
            self._son = simdi
        self._son = max(self._son, simdi - bos_sn())
        bos = simdi - self._son
        if bos >= FILM_SN and simdi >= self._film_an or bos >= sure and not self.yok:
            self._film_an = simdi + FILM_SN
            if film_ya_da_oyun():
                self._son = simdi           # film bitince süre baştan başlar
        return simdi - self._son >= sure

    def adim(self):
        try:
            yok = self._hesapla()
        except Exception as e:              # okunamadıysa ışıklar açık kalsın
            bir_kez(("yokluk", type(e).__name__), "bilgisayar başında yokken")
            yok = False
        if yok != self.yok:
            self.yok = yok
            self._app.wake.set()

    def izle(self):
        while self._app.running:
            self.adim()
            self._uyan.wait(.1 if self.yok else 1)      # yokken sık: dönünce ışık hemen gelsin
            self._uyan.clear()
