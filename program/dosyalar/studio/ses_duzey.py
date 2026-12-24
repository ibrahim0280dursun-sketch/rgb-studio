"""Ses düzeyleri: ana ses ve çalışan her uygulamanın sesi / sessizi (Windows'un ses karıştırıcısındaki değerler).
Ses sayfası ve telefon kullanır (`Kopru.ses_durum` / `ses_ayar`). Uygulama exe adıyla tanınır: bir programın bütün
süreçleri ve ses çıkışları tek satırdır, ayar hepsine yazılır.

Bağlı olduğu modüller: ayarlar, ekolayzir, ses, ses_cikis
"""
import ctypes
from contextlib import contextmanager

from .ses import com_init
from .ayarlar import tr_key
from .ekolayzir import EQ
from .ses_cikis import _com_call, _com_create

ANA = "ana"                 # ana sesin anahtarı; uygulamalarınki exe adı ("spotify.exe"), sistem sesleri ""
_ETKIN, _BITMIS = 1, 2      # AudioSessionState


def _guid(metin):
    g = (ctypes.c_byte * 16)()
    ctypes.OleDLL("ole32").IIDFromString(ctypes.c_wchar_p(metin), g)
    return ctypes.pointer(g)


def _oku(p, sira, tur):
    d = tur()
    _com_call(p, sira, ctypes.pointer(d))
    return d.value


@contextmanager
def _nesneler():
    """al(p, sıra, *girdi): yeni COM nesnesi veren çağrı; hepsi çıkışta bırakılır. al.kok: ses cihazları listesi."""
    com_init()
    acik = [_com_create("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")]

    def al(p, sira, *girdi):
        r = ctypes.c_void_p()
        _com_call(p, sira, *girdi, ctypes.pointer(r))
        acik.append(r)
        return r
    al.kok = acik[0]
    try:
        yield al
    finally:
        for p in reversed(acik):
            _com_call(p, 2)


def _duzey_nesnesi(al, cihaz):
    """Cihazın IAudioEndpointVolume'u."""
    return al(cihaz, 3, _guid("{5CDF2C82-841E-4546-9722-0CF74078229A}"), ctypes.c_uint(23), ctypes.c_void_p())


def cihaz_duzeyi(dev):
    """Kimliği verilen çıkışın (düzey 0-1, sessiz) değeri."""
    with _nesneler() as al:
        v = _duzey_nesnesi(al, al(al.kok, 5, ctypes.c_wchar_p(dev)))         # GetDevice
        return _oku(v, 9, ctypes.c_float), bool(_oku(v, 15, ctypes.c_int))


def cihaz_kazanci(dev):
    """Çıkışın Windows düzeyinin, o çıkıştan dinlenen sesi kıstığını geri alan çarpan (>= 1)."""
    with _nesneler() as al:
        v = _duzey_nesnesi(al, al(al.kok, 5, ctypes.c_wchar_p(dev)))
        if _oku(v, 19, ctypes.c_uint) & 1:      # ENDPOINT_HARDWARE_SUPPORT_VOLUME (0x2 sessiz, 0x4 ölçer): donanım düzeyi dinlenen sesi kısmaz (ölçüldü: Arctis Nova 4)
            return 1.0
        return 10 ** (-min(0, _oku(v, 8, ctypes.c_float)) / 20)


def cihaz_ayarla(dev, duzey, sessiz):
    with _nesneler() as al:
        v = _duzey_nesnesi(al, al(al.kok, 5, ctypes.c_wchar_p(dev)))
        _com_call(v, 7, ctypes.c_float(duzey), ctypes.c_void_p())
        _com_call(v, 14, ctypes.c_int(sessiz), ctypes.c_void_p())


def _ana(al):
    """Varsayılan çıkışın IAudioEndpointVolume'u; hiç ses çıkışı yoksa None."""
    try:
        cihaz = al(al.kok, 4, ctypes.c_int(0), ctypes.c_int(0))              # GetDefaultAudioEndpoint
    except OSError:
        return None
    return _duzey_nesnesi(al, cihaz)


def _oturumlar(al):
    """Bütün etkin çıkışlardaki ses oturumları: (exe adı, ses çalıyor mu, ISimpleAudioVolume)."""
    import psutil
    cihazlar = al(al.kok, 3, ctypes.c_int(0), ctypes.c_int(1))               # EnumAudioEndpoints: çıkış, etkin
    for i in range(_oku(cihazlar, 3, ctypes.c_uint)):
        try:
            cihaz = al(cihazlar, 4, ctypes.c_uint(i))
            yonetici = al(cihaz, 3, _guid("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}"), ctypes.c_uint(23), ctypes.c_void_p())
            liste = al(yonetici, 5)
            adet = _oku(liste, 3, ctypes.c_int)
        except OSError:                                                      # cihaz bu arada çıkarıldı
            continue
        for j in range(adet):
            try:
                o = al(liste, 4, ctypes.c_int(j))
                durum = _oku(o, 3, ctypes.c_int)
                if durum == _BITMIS:
                    continue
                pid = _oku(al(o, 0, _guid("{bfb7ff88-7239-4fc9-8fa2-07c950be9c6d}")), 14, ctypes.c_uint)
                if pid and pid == EQ.pid:                                    # ekolayzırın kendi çalması: uygulama değil
                    continue
                exe = psutil.Process(pid).name().lower() if pid else ""
                yield exe, durum == _ETKIN, al(o, 0, _guid("{87CE5498-68D6-44E5-9215-6DA47EF883D8}"))
            except (OSError, psutil.Error):                                  # program bu arada kapandı
                continue


def grupla(oturumlar):
    """[(exe, etkin, düzey 0-1, sessiz)] -> satırlar. Düzey: çalan oturumunki, yoksa ilkininki."""
    prog = {}
    for exe, etkin, duzey, sessiz in oturumlar:
        prog.setdefault(exe, []).append((not etkin, duzey, sessiz))
    satirlar = []
    for exe, l in prog.items():
        _, duzey, sessiz = min(l, key=lambda x: x[0])
        ad = exe.removesuffix(".exe")
        satirlar.append({"k": exe, "ad": ad[:1].upper() + ad[1:] if exe else "Sistem sesleri", "duzey": round(duzey * 100), "sessiz": sessiz})
    return sorted(satirlar, key=lambda x: (not x["k"], tr_key(x["ad"])))


def durum():
    """{"ana": {"duzey", "sessiz"} ya da None, "uygulamalar": [{"k", "ad", "duzey", "sessiz"}]}"""
    with _nesneler() as al:
        ana = _ana(al)
        return {"ana": ana and {"duzey": round(_oku(ana, 9, ctypes.c_float) * 100), "sessiz": bool(_oku(ana, 15, ctypes.c_int))},
                "uygulamalar": grupla([(exe, etkin, _oku(v, 4, ctypes.c_float), bool(_oku(v, 6, ctypes.c_int)))
                                       for exe, etkin, v in _oturumlar(al)])}


def ayarla(k, duzey=None, sessiz=None):
    """k: ANA ya da uygulamanın anahtarı. duzey: 0-100; None verilen değişmez. Değişen bir şey olduysa True."""
    duzey = None if duzey is None else max(0, min(100, int(duzey))) / 100
    with _nesneler() as al:
        if k == ANA:
            hedefler, d_sira, s_sira = [v for v in [_ana(al)] if v], 7, 14
        else:
            hedefler, d_sira, s_sira = [v for exe, _, v in _oturumlar(al) if exe == k], 3, 5
        for v in hedefler:
            if duzey is not None:
                _com_call(v, d_sira, ctypes.c_float(duzey), ctypes.c_void_p())
            if sessiz is not None:
                _com_call(v, s_sira, ctypes.c_int(bool(sessiz)), ctypes.c_void_p())
        return bool(hedefler)
