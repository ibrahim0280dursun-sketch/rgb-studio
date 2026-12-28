"""Windows'un genel klavye ve fare kancası (WH_KEYBOARD_LL / WH_MOUSE_LL, yalnızca ctypes): hangi pencere açık olursa olsun
basışları görür ve istenirse yutar. Her kanca kendi iş parçacığındadır. Kancanın içinde yalnızca süzgeç çalışır (yavaşlarsa
bütün bilgisayarın girdisi gecikir, Windows da kancayı düşürür); asıl iş kanca döndükten sonra, sırayla yapılır.

Bağlı olduğu modüller: yok
"""

import ctypes
import os
import sys
import threading
from ctypes import wintypes as W
from types import SimpleNamespace

KLAVYE, FARE = 13, 14
IS = 0x0410                                      # kendi iletimiz: süzgeçten geçen basış
FARE_ILETI = {0x201: ("left", True), 0x202: ("left", False), 0x204: ("right", True), 0x205: ("right", False),
              0x207: ("middle", True), 0x208: ("middle", False)}
TUS_ADLARI = {
    0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x11: "ctrl", 0x12: "alt", 0x13: "pause", 0x14: "caps_lock", 0x1B: "esc",
    0x20: "space", 0x21: "page_up", 0x22: "page_down", 0x23: "end", 0x24: "home", 0x25: "left", 0x26: "up", 0x27: "right",
    0x28: "down", 0x2C: "print_screen", 0x2D: "insert", 0x2E: "delete", 0x5B: "cmd", 0x5C: "cmd_r", 0x5D: "menu",
    **{0x70 + i: f"f{i + 1}" for i in range(24)}, 0x90: "num_lock", 0x91: "scroll_lock", 0xA0: "shift", 0xA1: "shift_r",
    0xA2: "ctrl_l", 0xA3: "ctrl_r", 0xA4: "alt_l", 0xA5: "alt_gr", 0xAD: "media_volume_mute", 0xAE: "media_volume_down",
    0xAF: "media_volume_up", 0xB0: "media_next", 0xB1: "media_previous", 0xB2: "media_stop", 0xB3: "media_play_pause"}


class _Tus(ctypes.Structure):                    # KBDLLHOOKSTRUCT
    _fields_ = [("vkCode", W.DWORD), ("scanCode", W.DWORD), ("flags", W.DWORD), ("time", W.DWORD), ("ek", ctypes.c_size_t)]


class _Fare(ctypes.Structure):                   # MSLLHOOKSTRUCT
    _fields_ = [("pt", W.POINT), ("mouseData", W.DWORD), ("flags", W.DWORD), ("time", W.DWORD), ("ek", ctypes.c_size_t)]


if os.name == "nt":
    LRESULT = ctypes.c_ssize_t
    ISLEV = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, W.WPARAM, W.LPARAM)
    _u = ctypes.WinDLL("user32", use_last_error=True)
    for _ad, _sonuc, _girdi in (
            ("SetWindowsHookExW", W.HHOOK, (ctypes.c_int, ISLEV, W.HINSTANCE, W.DWORD)), ("UnhookWindowsHookEx", W.BOOL, (W.HHOOK,)),
            ("CallNextHookEx", LRESULT, (W.HHOOK, ctypes.c_int, W.WPARAM, W.LPARAM)), ("MapVirtualKeyW", W.UINT, (W.UINT, W.UINT)),
            ("GetMessageW", W.BOOL, (ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)),
            ("PostThreadMessageW", W.BOOL, (W.DWORD, W.UINT, W.WPARAM, W.LPARAM))):
        _f = getattr(_u, _ad)
        _f.restype, _f.argtypes = _sonuc, _girdi


def tus(kod):
    """Kancanın verdiği koddan tuş: name (özel tuşlarda), vk, char (ötekilerde). 0x10000 ve üstü: programın yazdığı harf."""
    if kod >= 0x10000:
        return SimpleNamespace(name=None, vk=None, char=chr(kod & 0xFFFF))
    ad = TUS_ADLARI.get(kod)
    harf = 0 if ad else _u.MapVirtualKeyW(kod, 2) & 0xFFFF
    return SimpleNamespace(name=ad, vk=kod, char=chr(harf) if harf else None)


_sira_kilit, _sira_ilk, _acik = threading.Lock(), sys.getswitchinterval(), 0


def _sira(fark):
    """Açık kanca varken Python sırayı 5 değil 1 ms'de bir devreder: uzun bir Python işi fareyi ve klavyeyi bekletmesin."""
    global _acik
    with _sira_kilit:
        _acik += fark
        sys.setswitchinterval(0.001 if _acik else _sira_ilk)


class Kanca(threading.Thread):
    """tur: KLAVYE ya da FARE. suzgec(ileti, veri) kancanın içinde çağrılır, True: basış Windows'a iletilmez, olay da çağrılmaz.
    olay(ileti, kod) hemen ardından çağrılır; kod klavyede tuş (bkz. tus), farede yan düğmenin numarası. Fare hareketi verilmez."""

    def __init__(self, tur, suzgec, olay):
        super().__init__(name="klavye kancası" if tur == KLAVYE else "fare kancası", daemon=True)
        self.tur, self.suzgec, self.olay = tur, suzgec, olay
        self._hazir, self._hata = threading.Event(), None

    def start(self):
        super().start()
        self._hazir.wait(5)
        if self._hata:
            raise self._hata

    def stop(self):
        _u.PostThreadMessageW(self.native_id, 0x0012, 0, 0)      # WM_QUIT

    def _cagri(self, kod, ileti, adres):
        if kod == 0 and ileti != 0x0200:                         # HC_ACTION; fare hareketi beklemeden geçer
            veri = (_Tus if self.tur == KLAVYE else _Fare).from_address(adres)
            if self.suzgec(ileti, veri):
                return 1
            if self.tur == FARE:
                no = veri.mouseData >> 16
            else:
                no = 0x10000 | veri.scanCode if veri.vkCode == 0xE7 else veri.vkCode      # VK_PACKET: tuş değil harf
            _u.PostThreadMessageW(self.native_id, IS, ileti, no)
        return _u.CallNextHookEx(None, kod, ileti, adres)

    def run(self):
        islev = ISLEV(self._cagri)                               # Windows çağırdıkça yaşamalı
        kanca = _u.SetWindowsHookExW(self.tur, islev, None, 0)
        if not kanca:
            self._hata = ctypes.WinError(ctypes.get_last_error())
        else:
            _sira(1)
        self._hazir.set()
        if not kanca:
            return
        try:
            m = W.MSG()
            while _u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
                if m.message == IS:
                    self.olay(m.wParam, m.lParam)
        finally:
            _u.UnhookWindowsHookEx(kanca)
            _sira(-1)
