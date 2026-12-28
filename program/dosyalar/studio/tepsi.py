"""Saatin yanındaki tepsi simgesi ve sağ tık menüsü (Shell_NotifyIcon, yalnızca ctypes). Kendi iş parçacığında görünmez bir
pencere açar; menü her sağ tıkta yeniden kurulur. Görev çubuğu meşgulse (Windows açılırken) ya da Gezgin yeniden başlayınca
simge eklenene kadar denenir.

Bağlı olduğu modüller: ikon (ICON_B64, ICON_ICO), kayit (gunluk)
"""

import base64
import ctypes
import os
import threading
from ctypes import wintypes as W

from .ikon import ICON_B64, ICON_ICO
from .kayit import gunluk

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM) if os.name == "nt" else None
TIKLAMA, KAPAT = 0x8001, 0x8002      # WM_APP + 1, + 2
EKLE, DEGISTIR, SIL = 0, 1, 2        # NIM_ADD, NIM_MODIFY, NIM_DELETE


class _Sinif(ctypes.Structure):      # WNDCLASSW
    _fields_ = [("style", W.UINT), ("islev", WNDPROC or ctypes.c_void_p), ("ek", ctypes.c_int), ("pencere_ek", ctypes.c_int), ("modul", W.HINSTANCE),
                ("ikon", W.HICON), ("imlec", W.HANDLE), ("zemin", W.HBRUSH), ("menu", W.LPCWSTR), ("ad", W.LPCWSTR)]


class _Simge(ctypes.Structure):      # NOTIFYICONDATAW
    _fields_ = [("cbSize", W.DWORD), ("hwnd", W.HWND), ("no", W.UINT), ("uFlags", W.UINT), ("ileti", W.UINT), ("ikon", W.HICON),
                ("ipucu", W.WCHAR * 128), ("durum", W.DWORD), ("maske", W.DWORD), ("yazi", W.WCHAR * 256), ("surum", W.UINT),
                ("baslik", W.WCHAR * 64), ("bilgi", W.DWORD), ("kimlik", ctypes.c_byte * 16), ("buyuk_ikon", W.HICON)]


class Tepsi:
    """menu(): öğe listesi: (yazı, eylem), alt menü için (yazı, [öğeler]), çizgi için None; ilk öğe sol tıkta da çalışır.
    sec(eylem) tepsinin iş parçacığında çağrılır, kilit(kilitli mi) Windows kilitlenince / açılınca. ara: simge eklenemezse kaç sn sonra yeniden denenir."""

    def __init__(self, ad, menu, sec, ara=2.0, kilit=lambda kilitli: None):
        self.ad, self.menu, self.sec, self.ara, self.kilit = ad, menu, sec, ara, kilit
        self.hwnd, self.deneme, self._hata, self._ikon = None, 0, None, None
        self._u, self._s = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32")
        self._tanimla()
        hazir = threading.Event()
        self._is = threading.Thread(target=self._calis, args=(hazir,), name="tepsi", daemon=True)
        self._is.start()
        hazir.wait(5)
        if not self.hwnd:
            raise self._hata or OSError("tepsi penceresi açılamadı")

    def notify(self, yazi, baslik):
        self._bildir(DEGISTIR, 0x10, yazi=yazi[:255], baslik=baslik[:63])       # NIF_INFO

    def stop(self):
        """Simgeyi kaldırır; kaldırılmasını kısa süre bekler (program hemen ardından kapanabilir)."""
        self._u.PostMessageW(self.hwnd, KAPAT, 0, 0)
        if threading.current_thread() is not self._is:
            self._is.join(2)

    def _tanimla(self):
        u = self._u
        for ad, sonuc, girdi in (
                ("DefWindowProcW", LRESULT, (W.HWND, W.UINT, W.WPARAM, W.LPARAM)), ("RegisterClassW", W.ATOM, (ctypes.POINTER(_Sinif),)),
                ("CreateWindowExW", W.HWND, (W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, *[ctypes.c_int] * 4, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID)),
                ("PostMessageW", W.BOOL, (W.HWND, W.UINT, W.WPARAM, W.LPARAM)), ("DestroyWindow", W.BOOL, (W.HWND,)),
                ("GetMessageW", W.BOOL, (ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)), ("DispatchMessageW", LRESULT, (ctypes.POINTER(W.MSG),)),
                ("SetTimer", ctypes.c_size_t, (W.HWND, ctypes.c_size_t, W.UINT, W.LPVOID)), ("KillTimer", W.BOOL, (W.HWND, ctypes.c_size_t)),
                ("LoadImageW", W.HANDLE, (W.HINSTANCE, W.LPCWSTR, W.UINT, ctypes.c_int, ctypes.c_int, W.UINT)), ("DestroyIcon", W.BOOL, (W.HICON,)),
                ("CreateIconFromResourceEx", W.HICON, (ctypes.c_char_p, W.DWORD, W.BOOL, W.DWORD, ctypes.c_int, ctypes.c_int, W.UINT)),
                ("CreatePopupMenu", W.HMENU, ()), ("DestroyMenu", W.BOOL, (W.HMENU,)), ("SetMenuDefaultItem", W.BOOL, (W.HMENU, W.UINT, W.UINT)),
                ("AppendMenuW", W.BOOL, (W.HMENU, W.UINT, ctypes.c_size_t, W.LPCWSTR)), ("SetForegroundWindow", W.BOOL, (W.HWND,)),
                ("TrackPopupMenuEx", ctypes.c_int, (W.HMENU, W.UINT, ctypes.c_int, ctypes.c_int, W.HWND, W.LPVOID)),
                ("ChangeWindowMessageFilterEx", W.BOOL, (W.HWND, W.UINT, W.DWORD, W.LPVOID)), ("RegisterWindowMessageW", W.UINT, (W.LPCWSTR,))):
            f = getattr(u, ad)
            f.restype, f.argtypes = sonuc, girdi
        self._s.Shell_NotifyIconW.argtypes = [W.DWORD, ctypes.POINTER(_Simge)]

    def _calis(self, hazir):
        try:
            modul = ctypes.WinDLL("kernel32").GetModuleHandleW
            modul.restype = W.HMODULE
            self._islev = WNDPROC(self._ileti)              # Windows çağırdıkça yaşamalı
            sinif = _Sinif(islev=self._islev, modul=modul(None), ad=f"{self.ad} tepsi {id(self)}")
            self._cubuk = self._u.RegisterWindowMessageW("TaskbarCreated")
            if not self._u.RegisterClassW(ctypes.byref(sinif)):
                raise ctypes.WinError(ctypes.get_last_error())
            # üst düzey pencere: "TaskbarCreated" yalnızca öylelerine gelir; yönetici olarak çalışırken ayrıca izin ister
            hwnd = self._u.CreateWindowExW(0, sinif.ad, None, 0x80000000, 0, 0, 0, 0, None, None, sinif.modul, None)
            if not hwnd:
                raise ctypes.WinError(ctypes.get_last_error())
            self._u.ChangeWindowMessageFilterEx(hwnd, self._cubuk, 1, None)
            self._oturum = ctypes.WinDLL("wtsapi32", use_last_error=True)
            self._oturum.WTSRegisterSessionNotification.argtypes = [W.HWND, W.DWORD]
            self._oturum.WTSUnRegisterSessionNotification.argtypes = [W.HWND]
            if not self._oturum.WTSRegisterSessionNotification(hwnd, 0):
                gunluk(f"kilit bildirimi alınamıyor: {ctypes.get_last_error()}")
            self.hwnd = hwnd
        except Exception as e:
            self._hata = e
            return
        finally:
            hazir.set()
        self._ekle()
        m = W.MSG()
        while self._u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            self._u.DispatchMessageW(ctypes.byref(m))

    def _ileti(self, hwnd, ileti, w, l):
        try:
            if ileti == TIKLAMA:
                if l == 0x0202:                             # sol tuş bırakıldı
                    self.sec(self.menu()[0][1])
                elif l == 0x0205:                           # sağ tuş bırakıldı
                    self._menu_ac()
            elif ileti in (self._cubuk, 0x007E, 0x0113):    # Gezgin yeniden başladı, çözünürlük değişti, yeniden deneme zamanı
                self._ekle()
            elif ileti == 0x02B1 and w in (7, 8):           # WM_WTSSESSION_CHANGE: kilitlendi, kilit açıldı
                self.kilit(w == 7)
            elif ileti == KAPAT:
                self._bildir(SIL, 0)
                self._oturum.WTSUnRegisterSessionNotification(hwnd)
                self._u.DestroyWindow(hwnd)
            elif ileti == 0x0002:                           # WM_DESTROY
                self._u.PostQuitMessage(0)
            elif ileti != 0x0010:                           # WM_CLOSE yok sayılır: simge gidip program açık kalmasın
                return self._u.DefWindowProcW(hwnd, ileti, w, l)
        except Exception as e:
            gunluk(f"tepsi: {e!r}")
        return 0

    def _bildir(self, is_, alanlar, **deger):
        return self._s.Shell_NotifyIconW(is_, ctypes.byref(_Simge(cbSize=ctypes.sizeof(_Simge), hwnd=self.hwnd, no=1, uFlags=alanlar, **deger)))

    def _ikon_yukle(self):
        en, boy = self._u.GetSystemMetrics(49), self._u.GetSystemMetrics(50)     # küçük simge boyu
        ikon = self._u.LoadImageW(None, ICON_ICO, 1, en, boy, 0x10)
        if not ikon:
            png = base64.b64decode(ICON_B64)
            ikon = self._u.CreateIconFromResourceEx(png, len(png), True, 0x30000, en, boy, 0)
        return ikon

    def _ekle(self):
        eski, self._ikon = self._ikon, self._ikon_yukle()
        self._bildir(SIL, 0)          # önceki deneme zaman aşımına uğrayıp yine de eklemiş olabilir
        if self._bildir(EKLE, 7, ileti=TIKLAMA, ikon=self._ikon, ipucu=self.ad):        # ileti, simge, ipucu
            self._u.KillTimer(self.hwnd, 1)
            if self.deneme:
                gunluk(f"tepsi simgesi {self.deneme} denemeden sonra eklendi")
            self.deneme = 0
        else:
            self.deneme += 1
            self._u.SetTimer(self.hwnd, 1, int(self.ara * 1000), None)
        if eski:
            self._u.DestroyIcon(eski)

    def _menu_kur(self, ogeler, eylemler):
        h = self._u.CreatePopupMenu()
        for o in ogeler:
            if o is None:
                self._u.AppendMenuW(h, 0x800, 0, None)
                continue
            yazi, is_ = o[0].replace("&", "&&"), o[1]       # tek & Windows'ta kısayol harfi sayılır
            if isinstance(is_, list):
                self._u.AppendMenuW(h, 0x10, self._menu_kur(is_, eylemler), yazi)
            else:
                eylemler.append(is_)
                self._u.AppendMenuW(h, 0, len(eylemler), yazi)
        return h

    def _menu_ac(self):
        eylemler, yer = [], W.POINT()
        h = self._menu_kur(self.menu(), eylemler)
        try:
            self._u.SetMenuDefaultItem(h, 1, 0)
            self._u.SetForegroundWindow(self.hwnd)          # yoksa başka yere tıklayınca menü kapanmaz
            self._u.GetCursorPos(ctypes.byref(yer))
            no = self._u.TrackPopupMenuEx(h, 0x0128, yer.x, yer.y, self.hwnd, None)      # sağa ve alta yaslı; seçileni döndürür
        finally:
            self._u.DestroyMenu(h)
        if no > 0:
            self.sec(eylemler[no - 1])
