"""Medya komutları (oynat / duraklat, sonraki, önceki, durdur): Windows'un o anki medya oturumuna doğrudan gönderilir
(GlobalSystemMediaTransportControls), hangi pencerenin önde olduğu fark etmez. Ek paket istemez: WinRT, ctypes ile.

Bağlı olduğu modüller: ses, ses_cikis
"""
import ctypes
import time

from .ses import com_init
from .ses_cikis import _com_call

PLAY = "vk:B3"
_TRY = {"vk:B0": 16, "vk:B1": 17, "vk:B2": 12, PLAY: 20}      # IGlobalSystemMediaTransportControlsSession'daki sıra
PLAYING = 4


def _guid(text):
    g = (ctypes.c_byte * 16)()
    ctypes.OleDLL("ole32").IIDFromString(ctypes.c_wchar_p(text), g)
    return g


def _out(p, index):
    r = ctypes.c_void_p()
    _com_call(p, index, ctypes.pointer(r))
    return r


def _result(op, box):
    """WinRT eşzamansız işlemini bekler (en çok 1 sn), sonucu box'a yazar. Bitmediyse / hata verdiyse False."""
    info, st = ctypes.c_void_p(), ctypes.c_int()
    _com_call(op, 0, ctypes.pointer(_guid("{00000036-0000-0000-C000-000000000046}")), ctypes.pointer(info))     # IAsyncInfo
    try:
        for _ in range(100):
            _com_call(info, 7, ctypes.pointer(st))
            if st.value:
                break
            time.sleep(0.01)
        if st.value == 1:
            _com_call(op, 8, ctypes.pointer(box))
        return st.value == 1
    finally:
        _com_call(info, 2)


def session():
    """Windows'un o anki medya oturumu (işi bitince _com_call(s, 2) ile bırakılır); oturum yoksa None."""
    com_init()
    base = ctypes.OleDLL("combase")
    name = "Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
    hs, fac, op, man = ctypes.c_void_p(), ctypes.c_void_p(), None, ctypes.c_void_p()
    base.WindowsCreateString(ctypes.c_wchar_p(name), len(name), ctypes.byref(hs))
    try:
        base.RoGetActivationFactory(hs, _guid("{2050c4ee-11a0-57de-aed7-c97c70338245}"), ctypes.byref(fac))
        op = _out(fac, 6)                    # RequestAsync
        return (_result(op, man) and man and _out(man, 6)) or None      # GetCurrentSession
    finally:
        base.WindowsDeleteString(hs)
        for p in (man, op, fac):
            if p:
                _com_call(p, 2)


def status(s):
    info, v = _out(s, 9), ctypes.c_int()     # GetPlaybackInfo
    try:
        _com_call(info, 7, ctypes.pointer(v))
        return v.value
    finally:
        _com_call(info, 2)


def _yazi(p, index):
    """HSTRING döndüren özelliği okur."""
    base = ctypes.WinDLL("combase")
    base.WindowsGetStringRawBuffer.restype = ctypes.c_wchar_p
    hs = _out(p, index)
    try:
        return base.WindowsGetStringRawBuffer(hs, None) or ""
    finally:
        base.WindowsDeleteString(hs)


def calan():
    """O an çalan (ya da duraklatılmış) parça: {"ad", "sanatci", "caliyor"}; medya oturumu yoksa None."""
    s = op = None
    bilgi = ctypes.c_void_p()
    try:
        s = session()
        if not s:
            return None
        op = _out(s, 7)                      # TryGetMediaPropertiesAsync
        if not _result(op, bilgi) or not bilgi:
            return None
        return {"ad": _yazi(bilgi, 6), "sanatci": _yazi(bilgi, 9), "caliyor": status(s) == PLAYING}
    except OSError:
        return None                          # uygulama bu arada kapandı
    finally:
        for p in (bilgi, op, s):
            if p:
                _com_call(p, 2)


def send(code, native=False):
    """Komutu gönderir. Dönüş: True = iletildi, False = oturum yok / uygulama kabul etmedi (çağıran eski yola döner).
    native: düğme aynı komutu kendisi de gönderiyor; oynatma kısa sürede zaten değiştiyse ikinci kez basılmaz."""
    if code not in _TRY:
        return False
    s = None
    try:
        s = session()
        if not s:
            return False
        if native and code == PLAY:
            old = status(s) == PLAYING
            for _ in range(8):
                time.sleep(0.05)
                if (status(s) == PLAYING) != old:
                    return True
        ok, op = ctypes.c_bool(), _out(s, _TRY[code])
        try:
            return _result(op, ok) and ok.value
        finally:
            _com_call(op, 2)
    except OSError:
        return False
    finally:
        if s:
            _com_call(s, 2)
