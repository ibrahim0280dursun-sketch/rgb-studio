"""Bağlı ekranlar: gerçek piksel boyutu, Windows'taki konumu ve piksel yoğunluğu. Hiçbir ölçü sabit değildir."""

import ctypes
import math
from ctypes import wintypes


class _Bilgi(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


def _yogunluk(aygit, w, h):
    """Piksel / mm; ekran gerçek boyutunu bildirmiyorsa 0. Köşegenle ölçülür: dönük ekranda en ve boy yer değiştirebilir."""
    gdi = ctypes.WinDLL("gdi32")
    gdi.CreateDCW.restype = wintypes.HDC
    gdi.CreateDCW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_void_p]
    gdi.GetDeviceCaps.argtypes = [wintypes.HDC, ctypes.c_int]
    gdi.DeleteDC.argtypes = [wintypes.HDC]
    dc = gdi.CreateDCW(aygit, aygit, None, None)
    if not dc:
        return 0
    mm = math.hypot(gdi.GetDeviceCaps(dc, 4), gdi.GetDeviceCaps(dc, 6))      # HORZSIZE, VERTSIZE
    gdi.DeleteDC(dc)
    return round(math.hypot(w, h) / mm, 4) if mm else 0


def _hepsi():
    """Ekranlar Windows'un saydığı sırada."""
    user = ctypes.WinDLL("user32")
    cikti = []
    tur = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    user.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, tur, wintypes.LPARAM]
    user.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_Bilgi)]
    user.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    user.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p

    def ekle(hmon, _dc, _rc, _p):
        b = _Bilgi(cbSize=ctypes.sizeof(_Bilgi))
        if user.GetMonitorInfoW(hmon, ctypes.byref(b)):
            r = b.rcMonitor
            w, h = r.right - r.left, r.bottom - r.top
            cikti.append({"x": r.left, "y": r.top, "w": w, "h": h, "yogunluk": _yogunluk(b.szDevice, w, h),
                          "birincil": bool(b.dwFlags & 1)})
        return True

    eski = user.SetThreadDpiAwarenessContext(-4)         # ölçekleme (%125 vb.) açıkken de gerçek piksel
    try:
        user.EnumDisplayMonitors(None, None, tur(ekle), 0)
    finally:
        if eski:
            user.SetThreadDpiAwarenessContext(eski)
    return cikti


def ekranlar():
    """[{x, y, w, h, yogunluk, birincil}]; birincil ekran ilk sırada."""
    return sorted(_hepsi(), key=lambda e: (not e["birincil"], e["x"], e["y"]))


def ana_sira():
    """Ana ekranın Windows sırası (Wallpaper Engine'in "MonitorN"i)."""
    return next((i for i, e in enumerate(_hepsi()) if e["birincil"]), 0)
