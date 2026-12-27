"""Çalışan programlar (yalnızca ctypes): listesi, adı, yolu, kapatma, öncelik; işlemci süresi ve ağ kartının adresi.
Bu arada kapanan ya da okunamayan program hata vermez: ad ve yol "" olur, işlem 0 / False döner.

Bağlı olduğu modüller: yok
"""

import contextlib
import ctypes
import os
import socket
import time
from collections import namedtuple
from ctypes import wintypes as W

Surec = namedtuple("Surec", "pid ad")

_OKU, _BEKLE, _BITIR, _AYARLA = 0x1000, 0x100000, 0x1, 0x200      # OpenProcess hakları
_YUKSEK = 0x80                                                    # HIGH_PRIORITY_CLASS


class _Yazi(ctypes.Structure):           # UNICODE_STRING
    _fields_ = [("boy", W.USHORT), ("yer", W.USHORT), ("metin", ctypes.c_void_p)]


class _Kayit(ctypes.Structure):          # SYSTEM_PROCESS_INFORMATION'ın başı
    _fields_ = [("sonraki", W.ULONG), ("is_parcacigi", W.ULONG), ("_bos", ctypes.c_byte * 48), ("ad", _Yazi), ("oncelik", W.LONG), ("pid", ctypes.c_size_t)]


if os.name == "nt":
    _k = ctypes.WinDLL("kernel32", use_last_error=True)
    _ip = ctypes.WinDLL("iphlpapi")
    _nt = ctypes.WinDLL("ntdll")
    _zaman = ctypes.POINTER(ctypes.c_uint64)
    for _dll, _ad, _sonuc, _girdi in (
            (_nt, "NtQuerySystemInformation", W.DWORD, (ctypes.c_int, ctypes.c_void_p, W.ULONG, ctypes.POINTER(W.ULONG))),
            (_k, "OpenProcess", W.HANDLE, (W.DWORD, W.BOOL, W.DWORD)), (_k, "CloseHandle", W.BOOL, (W.HANDLE,)),
            (_k, "QueryFullProcessImageNameW", W.BOOL, (W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD))),
            (_k, "TerminateProcess", W.BOOL, (W.HANDLE, W.UINT)), (_k, "WaitForSingleObject", W.DWORD, (W.HANDLE, W.DWORD)),
            (_k, "GetPriorityClass", W.DWORD, (W.HANDLE,)), (_k, "SetPriorityClass", W.BOOL, (W.HANDLE, W.DWORD)),
            (_k, "GetSystemTimes", W.BOOL, (_zaman, _zaman, _zaman)),
            (_ip, "GetExtendedTcpTable", W.DWORD, (ctypes.c_void_p, ctypes.POINTER(W.DWORD), W.BOOL, W.DWORD, ctypes.c_int, W.DWORD)),
            (_ip, "SendARP", W.DWORD, (W.DWORD, W.DWORD, ctypes.c_void_p, ctypes.POINTER(W.ULONG)))):
        _f = getattr(_dll, _ad)
        _f.restype, _f.argtypes = _sonuc, _girdi


@contextlib.contextmanager
def _ac(pid, hak):
    """Sürecin tutamacı; açılamazsa None. Tutamaç açıkken pid başka programa verilmez."""
    h = _k.OpenProcess(hak, False, pid)
    try:
        yield h
    finally:
        if h:
            _k.CloseHandle(h)


def surecler(ad=None):
    """Çalışan programlar: [Surec(pid, "Oyun.exe")]. ad verilirse yalnızca o addakiler (büyük / küçük harf ayrılmaz)."""
    n, b = W.ULONG(0), None
    while (sonuc := _nt.NtQuerySystemInformation(5, b, len(b) if b else 0, ctypes.byref(n))) == 0xC0000004:      # yer yetmedi
        b = ctypes.create_string_buffer(n.value + (1 << 16))      # arada yeni program açılabilir
    if sonuc:
        return []
    cikti, yer = [], 0
    while True:                                                   # hepsi tek çağrıda okundu (~5 ms)
        k = _Kayit.from_buffer(b, yer)
        a = ctypes.wstring_at(k.ad.metin, k.ad.boy // 2) if k.ad.metin else ""
        if ad is None or a.lower() == ad.lower():
            cikti.append(Surec(k.pid, a))
        if not k.sonraki:
            return cikti
        yer += k.sonraki


def yol(pid):
    """Programın tam yolu."""
    with _ac(pid, _OKU) as h:
        b, n = ctypes.create_unicode_buffer(32768), W.DWORD(32768)
        return b.value if h and _k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)) else ""


def exe_adi(pid):
    """Programın küçük harfle adı ("oyun.exe")."""
    return os.path.basename(yol(pid)).lower() or next((s.ad.lower() for s in surecler() if s.pid == pid), "")      # korumalı süreç yolunu vermez


def kapat(pidler, sure=5.0, once=None):
    """Programları kapatır ve kapanmalarını en çok `sure` sn bekler; kapatılan sayısı. once(): zorlamadan önce kibarca kapatma denemesi
    (o da `sure` kadar beklenir). Tutamaçlar baştan açılır: arada kapanan programın pid'ini alan başka bir program kapatılmaz."""
    with contextlib.ExitStack() as yigin:
        acik = [h for h in (yigin.enter_context(_ac(p, _BEKLE | _BITIR)) for p in pidler if p) if h]

        def bekle():
            son = time.monotonic() + sure
            return [h for h in acik if _k.WaitForSingleObject(h, max(0, int((son - time.monotonic()) * 1000)))]
        kalan = acik
        if once and acik:
            once()
            kalan = bekle()
        olmayan = sum(not _k.TerminateProcess(h, 15) and bool(_k.WaitForSingleObject(h, 0)) for h in kalan)
        bekle()
        return len(acik) - olmayan


def one_al(pidler):
    """Windows önceliğini "Yüksek" yapar."""
    for p in pidler:
        with _ac(p, _OKU | _AYARLA) as h:
            if h and _k.GetPriorityClass(h) != _YUKSEK:
                _k.SetPriorityClass(h, _YUKSEK)


def dinleyen(port):
    """Bu TCP kapısını (IPv4) dinleyen süreçlerin pid'leri."""
    n, b = W.DWORD(0), None
    while (sonuc := _ip.GetExtendedTcpTable(b, ctypes.byref(n), False, socket.AF_INET, 3, 0)) == 122:      # yer yetmedi; 3: dinleyenler, pid'iyle
        b = ctypes.create_string_buffer(n.value)
    if sonuc or b is None:
        return set()
    t = (W.DWORD * (len(b) // 4)).from_buffer(b)                  # satır sayısı, sonra satırlar: durum, adres, kapı, uzak adres, uzak kapı, pid
    return {t[i + 5] for i in range(1, 1 + t[0] * 6, 6) if socket.ntohs(t[i + 2] & 0xFFFF) == port}


def islemci_suresi():
    """(boş, toplam) işlemci süresi: iki okumanın farkından yük çıkar."""
    bos, cekirdek, kullanici = ctypes.c_uint64(), ctypes.c_uint64(), ctypes.c_uint64()
    _k.GetSystemTimes(ctypes.byref(bos), ctypes.byref(cekirdek), ctypes.byref(kullanici))
    return bos.value, cekirdek.value + kullanici.value            # çekirdek süresi boş süreyi de içerir


def mac(ip):
    """Bu bilgisayardaki bir IP'nin ağ kartının adresi ("AA:BB:CC:DD:EE:FF")."""
    b, n = (ctypes.c_ubyte * 8)(), W.ULONG(8)
    hedef = int.from_bytes(socket.inet_aton(ip), "little")
    if _ip.SendARP(hedef, 0, b, ctypes.byref(n)) or n.value != 6:
        return ""
    return ":".join(f"{x:02X}" for x in b[:6])
