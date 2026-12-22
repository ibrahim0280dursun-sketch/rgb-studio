"""Telefonun faresi ve klavyesi yönetici izni (UAC) ekranında da çalışsın (14.20). Windows o soruyu ayrı, korumalı bir masaüstünde
sorar; oraya yalnızca SYSTEM hesabının girdisi ulaşır. İzin denetimi köprüdedir (ayar `phone_uac`).

Soru ekrandayken ilk olayda SYSTEM hesabıyla küçük bir yardımcı başlatılır (geçici zamanlanmış görev; hemen silinir), soru kapanınca
yardımcı da biter. Olaylar adlı kanaldan satır satır JSON gider: kanala yalnızca SYSTEM bağlanabilir. Kilit ekranına girdi gitmez.

Yardımcı süreç bu dosyayı da yükler: üstte yalnızca hafif modüller; programın geri kalanı `_calis` içinde alınır.
Bağlı olduğu modüller: fare (Fare); _calis: fan (is_admin), kayit (write_log), sistem (görev)
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time

from .fare import Fare

KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOREV = "RGB Studio izin ekrani"
KIMLER = "D:P(A;;GA;;;SY)"         # kanala bağlanabilenler: yalnızca SYSTEM
BAGLANMA_SN = 15
KOD = "import sys;sys.path.insert(0,sys.argv[1]);from studio.izin_ekrani import yardimci;yardimci(*sys.argv[2:])"
_son = (0, False)


def _masaustu():
    """Girdinin gittiği masaüstünün adı ("Default": normal); açılamıyorsa ""."""
    from ctypes import wintypes as W
    u = ctypes.WinDLL("user32")
    u.OpenInputDesktop.restype = W.HANDLE
    u.GetUserObjectInformationW.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.c_void_p]
    u.CloseDesktop.argtypes = [W.HANDLE]
    h = u.OpenInputDesktop(0, False, 1)
    if not h:
        return ""
    ad = ctypes.create_unicode_buffer(64)
    u.GetUserObjectInformationW(h, 2, ad, ctypes.sizeof(ad), None)
    u.CloseDesktop(h)
    return ad.value


def _surecler():
    import psutil
    return {p.info["name"].lower() for p in psutil.process_iter(["name"]) if p.info["name"]}


def acik():
    """Yönetici izni sorusu korumalı ekranda mı? Kilit / oturum açma ekranı (LogonUI) sayılmaz."""
    global _son
    if sys.platform != "win32" or _masaustu() == "Default":
        _son = (0, False)
        return False
    if time.monotonic() - _son[0] > .5:        # süreç listesi her fare hareketinde okunmasın
        ad = _surecler()
        _son = time.monotonic(), "consent.exe" in ad and "logonui.exe" not in ad
    return _son[1]


# ---- program tarafı ----
def _kanal_ac(ad):
    import _winapi

    class SA(ctypes.Structure):
        _fields_ = [("boy", ctypes.c_ulong), ("sd", ctypes.c_void_p), ("miras", ctypes.c_int)]
    sa = SA(ctypes.sizeof(SA), None, 0)
    cevir = ctypes.WinDLL("advapi32", use_last_error=True).ConvertStringSecurityDescriptorToSecurityDescriptorW
    if not cevir(ctypes.c_wchar_p(KIMLER), 1, ctypes.byref(sa, SA.sd.offset), None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:            # yalnızca yazma, ilk kopya (adı başkası tutmuşsa hata), bekletmeyen; uzaktan bağlanılamaz
        return _winapi.CreateNamedPipe(ad, 2 | 0x80000 | _winapi.FILE_FLAG_OVERLAPPED, 8, 1, 65536, 0, 0, ctypes.addressof(sa))
    finally:
        ctypes.WinDLL("kernel32").LocalFree(ctypes.c_void_p(sa.sd))


def _bekle(islem, sn):
    import _winapi
    if _winapi.WaitForSingleObject(islem.event, int(sn * 1000)) != _winapi.WAIT_OBJECT_0:
        islem.cancel()
        raise TimeoutError("yardımcı yanıt vermedi")
    if islem.GetOverlappedResult(True)[1]:
        raise OSError("yardımcının kanalı kapandı")


def _gorevle_baslat(ad):
    from . import sistem
    oturum = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(oturum))
    arg = subprocess.list2cmdline(["-B", "-c", KOD, KLASOR, ad, str(oturum.value)])
    xml = sistem.TASK_XML.format(cmd=sistem._xml(sistem.app_launcher()), args=sistem._xml(arg), cwd=sistem._xml(KLASOR))
    r = sistem.gorev_yaz(GOREV, xml.replace("<LogonType>InteractiveToken</LogonType>", "<UserId>S-1-5-18</UserId>"))
    if r.returncode == 0:
        r = subprocess.run(["schtasks", "/Run", "/TN", GOREV], capture_output=True, text=True, errors="replace", creationflags=sistem.NO_WINDOW)
    if r.returncode:
        raise OSError((r.stdout + r.stderr).strip())


def _gorevi_sil():
    subprocess.run(["schtasks", "/Delete", "/TN", GOREV, "/F"], capture_output=True, creationflags=0x08000000)


class IzinEkrani:
    def __init__(self):
        self._kanal, self._is = None, None
        self._kilit = threading.Lock()

    def yolla(self, olaylar):
        """Olayları yardımcıya iletir. Yardımcı açılırken (1-2 sn) gelenler düşer: telefon beklemesin."""
        with self._kilit:
            if self._kanal is not None:
                try:
                    import _winapi
                    islem, _ = _winapi.WriteFile(self._kanal, json.dumps(olaylar).encode() + b"\n", overlapped=True)
                    _bekle(islem, 2)
                except OSError:
                    self._kapat()
            elif not (self._is and self._is.is_alive()):
                self._is = threading.Thread(target=self._calis, name="izin_ekrani", daemon=True)
                self._is.start()

    def _kapat(self):
        import _winapi
        h, self._kanal = self._kanal, None
        if h is not None:
            _winapi.CloseHandle(h)             # yardımcı kanal kapanınca biter

    def _calis(self):
        import _winapi
        from .fan import is_admin
        from .kayit import write_log
        h = None
        try:
            if not is_admin():
                raise PermissionError("RGB Studio yönetici olarak çalışmıyor")
            ad = r"\\.\pipe\rgb-studio-" + os.urandom(16).hex()
            h = _kanal_ac(ad)
            baglanti = _winapi.ConnectNamedPipe(h, overlapped=True)
            try:
                _gorevle_baslat(ad)
                _bekle(baglanti, BAGLANMA_SN)
            finally:
                _gorevi_sil()
            with self._kilit:
                self._kanal, h = h, None
            while acik() and self._kanal is not None:
                time.sleep(.5)
        except Exception as e:
            write_log(f"Yönetici izni ekranı: {e!r}")
            time.sleep(3)                      # her fare hareketinde yeniden denenmesin
        finally:
            if h is not None:
                _winapi.CloseHandle(h)
            with self._kilit:
                self._kapat()


# ---- yardımcı süreç (SYSTEM) ----
def yardimci(kanal, oturum):
    """Görev 0. oturumda başlar: kendini kullanıcının oturumunda, korumalı masaüstünde yeniden açar; oradaki kopya olayları uygular."""
    benim = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(benim))
    if benim.value != int(oturum):
        return _oturumda_ac(int(oturum), [sys.executable, "-B", "-c", KOD, KLASOR, kanal, oturum])
    dinle(kanal, Fare())


def dinle(kanal, fare):
    try:
        with open(kanal, "rb") as f:
            for satir in f:
                fare.isle(json.loads(satir))
    finally:
        fare.birak()


def _oturumda_ac(oturum, komut):
    from ctypes import wintypes as W

    class SI(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("r", W.LPWSTR), ("masaustu", W.LPWSTR), ("baslik", W.LPWSTR), ("sayilar", W.DWORD * 8),
                    ("goster", W.WORD), ("cb2", W.WORD), ("r2", ctypes.c_void_p), ("h", W.HANDLE * 3)]

    class PI(ctypes.Structure):
        _fields_ = [("surec", W.HANDLE), ("is_", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]
    a, k = ctypes.WinDLL("advapi32", use_last_error=True), ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = W.HANDLE
    a.OpenProcessToken.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(W.HANDLE)]
    a.DuplicateTokenEx.argtypes = [W.HANDLE, W.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(W.HANDLE)]
    a.SetTokenInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    a.CreateProcessAsUserW.argtypes = [W.HANDLE, W.LPCWSTR, W.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, W.BOOL, W.DWORD,
                                       ctypes.c_void_p, W.LPCWSTR, ctypes.POINTER(SI), ctypes.POINTER(PI)]

    def olmali(sonuc):
        if not sonuc:
            raise ctypes.WinError(ctypes.get_last_error())
    benim, yeni, no = W.HANDLE(), W.HANDLE(), W.DWORD(oturum)
    olmali(a.OpenProcessToken(k.GetCurrentProcess(), 0xF01FF, ctypes.byref(benim)))
    olmali(a.DuplicateTokenEx(benim, 0x2000000, None, 2, 1, ctypes.byref(yeni)))       # MAXIMUM_ALLOWED, birincil belirteç
    olmali(a.SetTokenInformation(yeni, 12, ctypes.byref(no), 4))                       # TokenSessionId
    si, pi = SI(cb=ctypes.sizeof(SI), masaustu="winsta0\\Winlogon"), PI()
    olmali(a.CreateProcessAsUserW(yeni, None, ctypes.create_unicode_buffer(subprocess.list2cmdline(komut)), None, None, False,
                                  0x08000000, None, KLASOR, ctypes.byref(si), ctypes.byref(pi)))
