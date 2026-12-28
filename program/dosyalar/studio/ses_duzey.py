"""Ses düzeyleri: ana ses ve çalışan her uygulamanın sesi / sessizi (Windows'un ses karıştırıcısındaki değerler).
Ses sayfası ve telefon kullanır (`Kopru.ses_durum` / `ses_ayar`). Uygulama exe adıyla tanınır: bir programın bütün
süreçleri ve ses çıkışları tek satırdır, ayar hepsine yazılır.

Bağlı olduğu modüller: ayarlar, ses, ses_cikis, surec
"""
import ctypes
import time
from contextlib import contextmanager

from .ses import _guid, com_init
from .ayarlar import tr_key
from .ses_cikis import _com_call, _com_create
from .surec import exe_adi

ANA = "ana"                 # ana sesin anahtarı; uygulamalarınki exe adı ("spotify.exe"), sistem sesleri ""
TUTMAYAN = ("spotify.exe",)      # karıştırıcıdaki düzeyi duyulan sesi değiştirmeyenler: listede çıkmaz
BIZ = "rgb studio.exe"      # tek sesimiz öteki çıkışlara yazdığımızdır (coklu_cikis.py)
_ETKIN, _BITMIS = 1, 2      # AudioSessionState
AD_SN = 30                  # Windows kapanan programın pid'ini başkasına verebilir: saklanan ad bundan uzun yaşamaz
UYG_SN = 3                  # uygulama listesi bu kadar saklanır; ana ses her seferinde okunur
_uyg = None                 # (okunduğu an, _yazma, satırlar)
_yazma = 0                  # `ayarla` sayısı: artınca saklanan liste eskimiştir
_adlar = {}                 # pid -> (exe adı, okunduğu an); yalnızca son okumada görülenler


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


def _ana(al):
    """Varsayılan çıkışın IAudioEndpointVolume'u; hiç ses çıkışı yoksa None."""
    try:
        cihaz = al(al.kok, 4, ctypes.c_int(0), ctypes.c_int(0))              # GetDefaultAudioEndpoint
    except OSError:
        return None
    return al(cihaz, 3, _guid("{5CDF2C82-841E-4546-9722-0CF74078229A}"), ctypes.c_uint(23), ctypes.c_void_p())


def caliyor():
    """Varsayılan çıkıştan şu an ses çıkıyor mu (IAudioMeterInformation)."""
    with _nesneler() as al:
        try:
            cihaz = al(al.kok, 4, ctypes.c_int(0), ctypes.c_int(0))
        except OSError:
            return False
        return _oku(al(cihaz, 3, _guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}"), ctypes.c_uint(23), ctypes.c_void_p()), 3, ctypes.c_float) > .001


def _oturumlar(al, exe_adi=exe_adi):
    """Bütün etkin çıkışlardaki ses oturumları: (exe adı, ses çalıyor mu, ISimpleAudioVolume)."""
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
                exe = exe_adi(pid) if pid else ""
                if pid and not exe:                                          # program bu arada kapandı
                    continue
                yield exe, durum == _ETKIN, al(o, 0, _guid("{87CE5498-68D6-44E5-9215-6DA47EF883D8}"))
            except OSError:                                                  # program bu arada kapandı
                continue


def program_caliyor():
    """Bizden ve sistem seslerinden başka bir program ses çalıyor mu (sessiz sahnede de sürer)."""
    with _nesneler() as al:
        return any(etkin and exe not in ("", BIZ) for exe, etkin, _ in _oturumlar(al))


def grupla(oturumlar):
    """[(exe, etkin, düzey 0-1, sessiz)] -> satırlar. Düzey: çalan oturumunki, yoksa ilkininki."""
    prog = {}
    for exe, etkin, duzey, sessiz in oturumlar:
        prog.setdefault(exe, []).append((not etkin, duzey, sessiz))
    satirlar = []
    for exe, l in prog.items():
        _, duzey, sessiz = min(l, key=lambda x: x[0])
        ad = "Birlikte çalan çıkışlar" if exe == BIZ else exe.removesuffix(".exe")
        satirlar.append({"k": exe, "ad": ad[:1].upper() + ad[1:] if exe else "Sistem sesleri", "duzey": round(duzey * 100), "sessiz": sessiz})
    return sorted(satirlar, key=lambda x: (not x["k"], tr_key(x["ad"])))


def durum():
    """{"ana": {"duzey", "sessiz"} ya da None, "uygulamalar": [{"k", "ad", "duzey", "sessiz"}]}"""
    with _nesneler() as al:
        ana = _ana(al)
        return {"ana": ana and {"duzey": round(_oku(ana, 9, ctypes.c_float) * 100), "sessiz": bool(_oku(ana, 15, ctypes.c_int))},
                "uygulamalar": _uygulamalar(al)}


def _uygulamalar(al):
    """Uygulamaların satırları (`grupla`); en çok UYG_SN eski, `ayarla`dan sonra taze."""
    global _uyg, _adlar
    simdi, yazma, gorulen = time.monotonic(), _yazma, {}
    eski = _uyg
    if eski and eski[1] == yazma and simdi - eski[0] < UYG_SN:
        return eski[2]

    def ad(pid):
        exe, an = _adlar.get(pid, ("", 0))
        if not exe or simdi - an > AD_SN:
            exe, an = exe_adi(pid), simdi
        gorulen[pid] = exe, an
        return exe
    satirlar = grupla([(exe, etkin, _oku(v, 4, ctypes.c_float), bool(_oku(v, 6, ctypes.c_int)))
                       for exe, etkin, v in _oturumlar(al, ad) if exe not in TUTMAYAN])
    _adlar, _uyg = gorulen, (simdi, yazma, satirlar)      # yazma okumadan önce alındı: arada `ayarla` çalıştıysa bu liste kullanılmaz
    return satirlar


def ayarla(k, duzey=None, sessiz=None):
    """k: ANA ya da uygulamanın anahtarı. duzey: 0-100; None verilen değişmez. Değişen bir şey olduysa True."""
    global _yazma
    duzey = None if duzey is None else max(0, min(100, int(duzey))) / 100
    with _nesneler() as al:
        if k == ANA:
            hedefler, d_sira, s_sira = [v for v in [_ana(al)] if v], 7, 14
        else:
            hedefler, d_sira, s_sira = [v for exe, _, v in _oturumlar(al) if exe == k], 3, 5
        try:
            for v in hedefler:
                if duzey is not None:
                    _com_call(v, d_sira, ctypes.c_float(duzey), ctypes.c_void_p())
                if sessiz is not None:
                    _com_call(v, s_sira, ctypes.c_int(bool(sessiz)), ctypes.c_void_p())
        finally:
            _yazma += 1
        return bool(hedefler)
