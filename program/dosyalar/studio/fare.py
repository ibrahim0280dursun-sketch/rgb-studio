"""Telefondan fare ve klavye (14.2): telefon sayfasının yolladığı olayları Windows'a girdi olarak verir, ekranları sayar,
tam ekran oyunu öne getirir. İzin denetimi köprüdedir (`Kopru.girdi`, ayar `phone_mouse`).

Olaylar: ["g", dx, dy] gezdir | ["t", miktar] tekerlek (120 = bir diş) | ["b", "mouse:left", basıldı mı] | ["k", tuş adı]
| ["c", "sc:1D+sc:2E"] tuş ya da kısayol (ek ekrandaki klavye) | ["y", yazı] | ["e", ekran sırası] imleci o ekranın ortasına götür | ["m", x, y] imleci masaüstünün o noktasına götür (ek ekran)

Bağlı olduğu modüller: tuslar (KEYS, combo_codes, send_key, girdi_turleri)
"""
import ctypes
import sys
import threading
import time

from .tuslar import KEYS, combo_codes, girdi_turleri, send_key

TUSLAR = {"esc": "sc:01", "sil": "sc:0E", "tab": "sc:0F", "enter": "sc:1C", "win": "sc:E05B",
          "yukari": "sc:E048", "asagi": "sc:E050", "sol": "sc:E04B", "sag": "sc:E04D"}
DUGMELER = ("mouse:left", "mouse:right")
BIRAK_SN = 3                  # basılı düğme varken telefon bu kadar susarsa (bağlantı koptu) düğme bırakılır
ADIM_SN, ADIMLAR = .004, 8     # telefondan ~16 ms'de bir, düzensiz gelen hareket bu kadar küçük adıma yayılır (yoksa imleç sıçrar)
KATMAN = 0x80 | 0x20 | 0x08000000       # araç penceresi, tıklamayı geçiren, öne gelmeyen: üst üste binen katmanlar oyun değildir


def _user32():
    from ctypes import wintypes as W
    u = ctypes.WinDLL("user32")            # kendi kopyamız: argtypes başka modüllerin windll.user32'sini etkilemesin
    for ad in ("IsWindow", "IsWindowVisible", "IsIconic", "SetForegroundWindow", "BringWindowToTop"):
        getattr(u, ad).argtypes = [W.HWND]
    u.GetForegroundWindow.restype = W.HWND
    u.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
    u.GetWindowLongW.argtypes = [W.HWND, ctypes.c_int]
    u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.c_void_p]
    u.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
    u.SendInput.argtypes = [W.UINT, ctypes.c_void_p, ctypes.c_int]
    return u


U = _user32() if sys.platform == "win32" else None


def ekranlar():
    """Ekranlar [(sol, üst, sağ, alt)]: önce ana ekran, ötekiler soldan sağa."""
    from ctypes import wintypes as W
    cikti = []
    tur = ctypes.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, ctypes.POINTER(W.RECT), W.LPARAM)

    def ekle(_m, _dc, r, _l):
        cikti.append((r[0].left, r[0].top, r[0].right, r[0].bottom))
        return True
    U.EnumDisplayMonitors(None, None, tur(ekle), 0)
    return sorted(cikti, key=lambda e: (e[:2] != (0, 0), e))         # ana ekranın köşesi her zaman 0, 0


def gizli_mi(h):
    """Başka masaüstünde ya da askıdaki Store uygulaması: Windows "görünür" der ama ekranda değildir."""
    from ctypes import wintypes as W
    g = W.DWORD()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(W.HWND(h), 14, ctypes.byref(g), 4)
    return bool(g.value)


def tam_ekran_mi(h, hepsi=False):
    """Pencere ana ekranı (hepsi: herhangi bir ekranı) tam kaplıyor mu (oyun)? Masaüstü, ekran koruyucu ve üst üste binen katmanlar sayılmaz."""
    from ctypes import wintypes as W
    if not h or not U.IsWindowVisible(h) or U.IsIconic(h) or U.GetWindowLongW(h, -20) & KATMAN:
        return False
    ad = ctypes.create_unicode_buffer(64)
    U.GetClassNameW(h, ad, 64)
    if ad.value in ("Progman", "WorkerW", "WindowsScreenSaverClass"):
        return False
    r = W.RECT()
    U.GetWindowRect(h, ctypes.byref(r))
    return not gizli_mi(h) and (r.left, r.top, r.right, r.bottom) in ekranlar()[:None if hepsi else 1]


def _pencereler():
    """Üst düzey pencereler, en öndeki önce."""
    from ctypes import wintypes as W
    cikti = []
    tur = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    U.EnumWindows(tur(lambda h, _l: cikti.append(h) or True), 0)
    return cikti


def one_getir(h):
    if U.IsIconic(h):
        U.ShowWindow(h, 9)                 # SW_RESTORE
    # Windows arka plandaki programın pencere öne almasını engeller; öndeki pencerenin girdi kuyruğuna bağlanınca izin verir
    ben, on = ctypes.windll.kernel32.GetCurrentThreadId(), U.GetWindowThreadProcessId(U.GetForegroundWindow(), None)
    bagli = on and on != ben and U.AttachThreadInput(ben, on, True)
    try:
        U.BringWindowToTop(h)
        U.SetForegroundWindow(h)
    finally:
        if bagli:
            U.AttachThreadInput(ben, on, False)
    return U.GetForegroundWindow() == h


def fare_yolla(dx, dy, tekerlek=0):
    _KI, MI, B, IN = girdi_turleri()
    i = IN(0, B(mi=MI(dx, dy, tekerlek & 0xFFFFFFFF, 0x800 if tekerlek else 1, 0, 0)))
    U.SendInput(1, ctypes.byref(i), ctypes.sizeof(IN))


def yazi_yolla(yazi):
    """Yazıyı klavye düzeninden bağımsız yazar (KEYEVENTF_UNICODE)."""
    KI, _MI, B, IN = girdi_turleri()
    ham = "".join(c for c in yazi if c.isprintable()).encode("utf-16-le", "ignore")
    kod = [int.from_bytes(ham[i:i + 2], "little") for i in range(0, len(ham), 2)]
    if kod:
        dizi = (IN * (2 * len(kod)))(*(IN(1, B(ki=KI(0, k, 4 | b, 0, 0))) for k in kod for b in (0, 2)))
        U.SendInput(len(dizi), dizi, ctypes.sizeof(IN))


def imlec_goturu(sira):
    e = ekranlar()
    if 0 <= sira < len(e):
        sol, ust, sag, alt = e[sira]
        U.SetCursorPos((sol + sag) // 2, (ust + alt) // 2)


class Fare:
    def __init__(self):
        self._basili, self._sayac, self._oyun = set(), None, None
        self._kilit = threading.Lock()
        self._yol = []                         # imlecin gidecek yolu: [dx, dy, kalan adım]
        self._geziyor = False                  # _gezdir iş parçacığı çalışıyor mu

    def isle(self, olaylar):
        sinir = lambda v, n: max(-n, min(n, int(v)))
        with self._kilit:
            for tur, *d in olaylar[:200]:
                if tur == "g":
                    self._yol.append([sinir(d[0], 5000), sinir(d[1], 5000), ADIMLAR])
                    if not self._geziyor:
                        self._geziyor = True
                        threading.Thread(target=self._gezdir, daemon=True).start()
                    continue
                self._ilerle(hepsi=True)       # tıklama imlecin varacağı yere düşsün
                if tur == "t":
                    fare_yolla(0, 0, sinir(d[0], 5000))
                elif tur == "b" and d[0] in DUGMELER:
                    if d[1]:
                        self.oyunu_hatirla()
                    self._dugme(d[0], bool(d[1]))
                elif tur == "k" and d[0] in TUSLAR:
                    send_key(TUSLAR[d[0]], True)
                    send_key(TUSLAR[d[0]], False)
                elif tur == "c":
                    KEYS.combo(combo_codes(d[0]))
                elif tur == "y":
                    yazi_yolla(str(d[0])[:1000])
                elif tur == "m":
                    U.SetCursorPos(sinir(d[0], 100000), sinir(d[1], 100000))
                elif tur == "e":
                    imlec_goturu(int(d[0]))
            if self._sayac:
                self._sayac.cancel()
                self._sayac = None
            if self._basili:
                self._sayac = threading.Timer(BIRAK_SN, self.birak)
                self._sayac.daemon = True
                self._sayac.start()

    def _ilerle(self, hepsi=False):
        """Yolun sıradaki adımını (ya da kalanın hepsini) atar; kilit altında çağrılır."""
        x = y = 0
        for p in self._yol:
            n = 1 if hepsi else p[2]
            dx, dy = int(p[0] / n), int(p[1] / n)
            p[:] = p[0] - dx, p[1] - dy, n - 1
            x, y = x + dx, y + dy
        self._yol = [p for p in self._yol if p[2]]
        if x or y:
            fare_yolla(x, y)

    def _gezdir(self):
        while True:
            with self._kilit:
                self._ilerle()
                if not self._yol:
                    self._geziyor = False
                    return
            time.sleep(ADIM_SN)

    def oyunu_hatirla(self):
        """Tıklama ya da açılan pencere oyunu küçültebilir: "Oyuna dön" için önceden çağrılır."""
        h = U.GetForegroundWindow() if U else None
        if h and tam_ekran_mi(h):
            self._oyun = h

    def _dugme(self, k, bas):
        send_key(k, bas)
        (self._basili.add if bas else self._basili.discard)(k)

    def birak(self):
        """Basılı kalan düğmeleri bırakır (telefon sustu ya da izin kapandı)."""
        with self._kilit:
            for k in list(self._basili):
                self._dugme(k, False)

    def oyuna_don(self):
        """Ana ekrandaki tam ekran pencereyi öne getirir; yoksa (küçülmüşse) son görülen oyunu. Bulunamazsa False."""
        h = next((p for p in _pencereler() if tam_ekran_mi(p)), None) or self._oyun
        return bool(h and U.IsWindow(h) and one_getir(h))
