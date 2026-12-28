"""Seçilen ekranların masaüstünü düz renge boyar (modlar: kipler.py). Yalnızca ctypes.
Duvar kağıdı ayarına dokunulmaz: masaüstü simgelerinin altına, Wallpaper Engine'in de çizdiği kabuk penceresine (WorkerW) düz renkli
pencere konur. Kapanınca ya da program sonlanınca duvar kağıdı olduğu gibi görünür.

Bağlı olduğu modüller: fare, kayit
"""

import ctypes
import sys
import threading
from ctypes import wintypes as W

from . import fare
from .kayit import write_log

SINIF = "RGBStudioZemin"
_TUR = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
_YORDAM = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


class _Sinif(ctypes.Structure):
    _fields_ = [("style", W.UINT), ("yordam", _YORDAM), ("sinif_ek", ctypes.c_int), ("pencere_ek", ctypes.c_int), ("ornek", W.HINSTANCE),
                ("ikon", W.HICON), ("imlec", W.HANDLE), ("firca", W.HBRUSH), ("menu", W.LPCWSTR), ("ad", W.LPCWSTR)]


def _kur():
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")      # kendi kopyamız: imzalar başka modülünkilerle karışmaz
    for ad, sonuc, *girdi in (
            ("FindWindowW", W.HWND, W.LPCWSTR, W.LPCWSTR), ("FindWindowExW", W.HWND, W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR),
            ("GetWindow", W.HWND, W.HWND, W.UINT), ("IsWindow", W.BOOL, W.HWND), ("DestroyWindow", W.BOOL, W.HWND),
            ("EnumWindows", W.BOOL, _TUR, W.LPARAM), ("GetWindowRect", W.BOOL, W.HWND, ctypes.POINTER(W.RECT)),
            ("SendMessageTimeoutW", ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM, W.UINT, W.UINT, ctypes.c_void_p),
            ("DefWindowProcW", ctypes.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM), ("RegisterClassW", W.ATOM, ctypes.POINTER(_Sinif)),
            ("CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
             W.HWND, W.HMENU, W.HINSTANCE, ctypes.c_void_p),
            ("SetWindowPos", W.BOOL, W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT),
            ("SetLayeredWindowAttributes", W.BOOL, W.HWND, W.COLORREF, W.BYTE, W.DWORD),
            ("SetThreadDpiAwarenessContext", ctypes.c_void_p, ctypes.c_void_p),
            ("SystemParametersInfoW", W.BOOL, W.UINT, W.UINT, ctypes.c_void_p, W.UINT)):
        f = getattr(u, ad)
        f.restype, f.argtypes = sonuc, girdi
    g.CreateSolidBrush.restype, g.CreateSolidBrush.argtypes = W.HBRUSH, [W.COLORREF]
    return u, g


U, G = _kur() if sys.platform == "win32" else (None, None)
_siniflar = {}                             # renk -> (sınıf adı, sınıf): yordam Python'da çöpe gitmesin


def _sinif(renk):
    if renk not in _siniflar:
        r, g, b = (int(renk[i:i + 2], 16) for i in (1, 3, 5))
        s = _Sinif(yordam=_YORDAM(lambda *a: U.DefWindowProcW(*a)), firca=G.CreateSolidBrush(r | g << 8 | b << 16), ad=SINIF + renk[1:])
        if not U.RegisterClassW(ctypes.byref(s)):
            raise ctypes.WinError(ctypes.get_last_error())
        _siniflar[renk] = s.ad, s
    return _siniflar[renk][0]


def _taban():
    """Duvar kağıdının çizildiği kabuk penceresi; yoksa kabuğa açtırılır (Wallpaper Engine'in de yaptığı ileti)."""
    program = U.FindWindowW("Progman", None)
    for _ in range(2):
        w = U.FindWindowExW(program, None, "WorkerW", None)              # Windows 11 24H2 ve sonrası
        if w:
            return w
        bulunan = []

        def bak(h, _p):                    # öncesi: simgelerin penceresinden sonra gelen WorkerW
            if U.FindWindowExW(h, None, "SHELLDLL_DefView", None):
                bulunan.append(U.FindWindowExW(None, h, "WorkerW", None))
            return True

        U.EnumWindows(_TUR(bak), 0)
        if bulunan and bulunan[0]:
            return bulunan[0]
        U.SendMessageTimeoutW(program, 0x052C, 0xD, 1, 0, 1000, None)
    return None


class Zemin:
    def __init__(self):
        self._renkler, self._is, self._kilit, self._uyan = [], None, threading.Lock(), threading.Event()

    def goster(self, renkler):
        """Ekran sırasıyla "#rrggbb", "#rrggbbaa" (arkasından duvar kağıdı görünür) ya da None (olduğu gibi); [] hepsini kaldırır. Sıra: fare.ekranlar()."""
        with self._kilit:
            self._renkler = list(renkler)
            self._uyan.set()
            if any(renkler) and not self._is:
                self._is = threading.Thread(target=self._calis, name="zemin", daemon=True)
                self._is.start()

    def _calis(self):
        U.SetThreadDpiAwarenessContext(-4)                               # gerçek piksel
        acik, ileti, hatali = {}, W.MSG(), False                         # (ekran, renk) -> pencere
        while True:
            with self._kilit:
                self._uyan.clear()
                renkler = self._renkler
                if not any(renkler):
                    self._is = None
                    break
            try:
                self._esitle(acik, renkler)
            except Exception as e:
                if not hatali:
                    write_log(f"Masaüstü rengi: {e!r}")
                hatali = True
            # saniyede bir: Explorer yeniden başlarsa, ekran değişirse ya da duvar kağıdı üste çıkarsa düzelir
            for _ in range(20):
                while U.PeekMessageW(ctypes.byref(ileti), None, 0, 0, 1):
                    U.DispatchMessageW(ctypes.byref(ileti))
                if self._uyan.wait(.05):
                    break
        for h in acik.values():
            U.DestroyWindow(h)
        t = _taban()
        if acik and t and not U.GetWindow(t, 5):     # Wallpaper Engine yok: Windows'un duvar kağıdı yeniden çizilsin
            yol = ctypes.create_unicode_buffer(520)
            U.SystemParametersInfoW(0x73, 520, yol, 0)
            U.SystemParametersInfoW(0x14, 0, yol, 0)

    @staticmethod
    def _esitle(acik, renkler):
        taban = _taban()
        if not taban:
            raise OSError("masaüstü penceresi bulunamadı")
        istenen = {(e, r) for e, r in zip(fare.ekranlar(), renkler) if r}
        for k in [k for k, h in acik.items() if k not in istenen or not U.IsWindow(h)]:
            U.DestroyWindow(acik.pop(k))
        kose = W.RECT()
        U.GetWindowRect(taban, ctypes.byref(kose))
        for (e, renk) in istenen - set(acik):
            # WS_EX_LAYERED şart: 24H2'den beri kabuk penceresinin kendi yüzeyi yok, katmansız alt pencere hiç görünmez
            h = U.CreateWindowExW(0x08000000 | 0x80000 | 0x20, _sinif(renk[:7]), None, 0x50000000, e[0] - kose.left, e[1] - kose.top,       # WS_CHILD | WS_VISIBLE
                                  e[2] - e[0], e[3] - e[1], taban, None, None, None)
            if not h:
                raise ctypes.WinError(ctypes.get_last_error())
            U.SetLayeredWindowAttributes(h, 0, int(renk[7:] or "ff", 16), 2)
            U.SetWindowPos(h, None, 0, 0, 0, 0, 0x13)                    # en üste; yer, boy, odak değişmez
            acik[e, renk] = h
        if U.GetWindow(taban, 5) not in acik.values():
            for h in acik.values():
                U.SetWindowPos(h, None, 0, 0, 0, 0, 0x13)
