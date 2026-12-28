"""Windows'un hızlı anahtarları: Bluetooth, rahatsız etme, uçak modu, Wi-Fi (telefondaki tuş ızgarası). Yalnızca ctypes.
Bluetooth ve Wi-Fi: WinRT Radio. Öteki ikisinin resmî API'si yok: Windows'un hızlı ayarlarının kullandığı COM nesneleri.

Bağlı olduğu modüller: medya (WinRT yardımcıları), ses (com_init), ses_cikis (COM yardımcıları)
"""
import ctypes

from .medya import _out, _result, fabrika
from .ses import com_init
from .ses_cikis import _com_call, _com_create

ADLAR = ("bluetooth", "rahatsiz", "ucak", "wifi")
_TUR = {"wifi": 1, "bluetooth": 3}      # RadioKind
_ACIK, _KAPALI = 1, 2                  # RadioState
_NORMAL, _ONCELIKLI = "Microsoft.QuietHoursProfile.Unrestricted", "Microsoft.QuietHoursProfile.PriorityOnly"
SURE_SN = 5                            # Bluetooth'un açılması birkaç saniye sürebilir


def _radyolar(is_):
    """is_(radyo, tür, durum) her alıcı için çağrılır."""
    fac = fabrika("Windows.Devices.Radios.Radio", "{5fb6a12e-67cb-46ae-aae9-65919f86eff4}")
    op, liste, n = None, ctypes.c_void_p(), ctypes.c_uint()
    try:
        op = _out(fac, 6)                    # GetRadiosAsync
        if not _result(op, liste, SURE_SN):
            raise OSError("Windows kablosuz aygıtları bildirmedi")
        _com_call(liste, 7, ctypes.pointer(n))
        for i in range(n.value):
            r, durum, tur = ctypes.c_void_p(), ctypes.c_int(), ctypes.c_int()
            _com_call(liste, 6, ctypes.c_uint(i), ctypes.pointer(r))
            try:
                _com_call(r, 9, ctypes.pointer(durum))
                _com_call(r, 11, ctypes.pointer(tur))
                is_(r, tur.value, durum.value)
            finally:
                _com_call(r, 2)
    finally:
        for p in (liste, op, fac):
            if p:
                _com_call(p, 2)


def _radyo_yaz(tur, acik):
    def yaz(r, t, durum):
        if t != tur:
            return
        op, izin = ctypes.c_void_p(), ctypes.c_int()
        _com_call(r, 6, ctypes.c_int(_ACIK if acik else _KAPALI), ctypes.pointer(op))      # SetStateAsync
        try:
            if not _result(op, izin, SURE_SN) or izin.value != 1:      # RadioAccessStatus.Allowed
                raise OSError("Windows izin vermedi")
        finally:
            _com_call(op, 2)
    _radyolar(yaz)


def _ucak(acik=None):
    """Uçak modu açık mı; acik verilirse önce değiştirir. (IRadioManager: "sistem radyosu" 1 = uçak modu kapalı)"""
    p = _com_create("{581333F6-28DB-41BE-BC7A-FF201F12F3F6}", "{DB3AFBFB-08E6-46C6-AA70-BF9A34C30AB7}")
    try:
        if acik is not None:
            _com_call(p, 6, ctypes.c_int(not acik))
        v = [ctypes.c_int() for _ in range(3)]
        _com_call(p, 5, *map(ctypes.pointer, v))
        return not v[0].value
    finally:
        _com_call(p, 2)


def _sessiz_ayar():
    return _com_create("{f53321fa-34f8-4b7f-b9a3-361877cb94cf}", "{6bff4732-81ec-4ffb-ae67-b6c1bc29631f}")      # IQuietHoursSettings


def _profil(p, sira):
    ham = _out(p, sira)
    try:
        return ctypes.wstring_at(ham) if ham else ""
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ham)


def _rahatsiz(acik=None):
    """Rahatsız etme açık mı (kullanıcının seçimi); acik verilirse önce değiştirir."""
    p = _sessiz_ayar()
    try:
        if acik is not None:
            _com_call(p, 4, ctypes.c_wchar_p(_ONCELIKLI if acik else _NORMAL))
        return _profil(p, 3) != _NORMAL
    finally:
        _com_call(p, 2)


def sessiz_mi():
    """Rahatsız etme şu an sürüyor mu: kullanıcı açtı ya da Windows kendisi (tam ekran, oyun, saat aralığı; seçimde görünmez, sıra 10'da görünür)."""
    p = _sessiz_ayar()
    try:
        return _profil(p, 3) != _NORMAL or _profil(p, 10) not in ("", _NORMAL)
    finally:
        _com_call(p, 2)


def durum():
    """{ad: açık mı}; bu bilgisayarda olmayan (ya da okunamayan) None."""
    com_init()
    d = dict.fromkeys(ADLAR)

    def oku(_, tur, hal):
        for k, t in _TUR.items():
            if t == tur:
                d[k] = d[k] or hal == _ACIK

    try:
        _radyolar(oku)
    except OSError:
        pass
    for k, islev in (("rahatsiz", _rahatsiz), ("ucak", _ucak)):
        try:
            d[k] = islev()
        except OSError:                      # Windows'un bu sürümünde yok
            pass
    return d


def ayarla(ad, acik):
    com_init()
    {"rahatsiz": _rahatsiz, "ucak": _ucak}.get(ad, lambda a: _radyo_yaz(_TUR[ad], a))(bool(acik))
