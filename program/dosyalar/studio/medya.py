"""Medya komutları (oynat / duraklat, sonraki, önceki, durdur): Windows'un o anki medya oturumuna doğrudan gönderilir
(GlobalSystemMediaTransportControls), hangi pencerenin önde olduğu fark etmez. Ek paket istemez: WinRT, ctypes ile.

Bağlı olduğu modüller: ses, ses_cikis
"""
import base64
import ctypes
import functools
import io
import re
import time

from .ses import com_init
from .ses_cikis import _com_call

PLAY = "vk:B3"
_TRY = {"vk:B0": 16, "vk:B1": 17, "vk:B2": 12, PLAY: 20}      # IGlobalSystemMediaTransportControlsSession'daki sıra
PLAYING = 4
KAPAK_SINIR = 8 << 20                  # bayt; daha büyük şarkı resmi okunmaz
_TARAYICI = re.compile(r"chrome|edge|firefox|opera|brave|vivaldi|yandex|^[0-9A-F]{16}$", re.I)      # medya oturumunun uygulama kimliği; Firefox'unki 16 haneli özettir
_YT_MUZIK = re.compile(r"(?:^|[-|] )youtube music\b", re.I)
_YT_VIDEO = re.compile(r" - youtube(?! music)\b", re.I)
_son_kaynak = {}                       # tarayıcı -> (parça, albümü var mı, kaynak)


def _guid(text):
    g = (ctypes.c_byte * 16)()
    ctypes.OleDLL("ole32").IIDFromString(ctypes.c_wchar_p(text), g)
    return g


def _out(p, index):
    r = ctypes.c_void_p()
    _com_call(p, index, ctypes.pointer(r))
    return r


def _result(op, box, sn=1):
    """WinRT eşzamansız işlemini bekler (en çok sn saniye), sonucu box'a yazar. Bitmediyse / hata verdiyse False."""
    info, st = ctypes.c_void_p(), ctypes.c_int()
    _com_call(op, 0, ctypes.pointer(_guid("{00000036-0000-0000-C000-000000000046}")), ctypes.pointer(info))     # IAsyncInfo
    try:
        son = time.monotonic() + sn          # tur sayılmaz: 1 ms'lik uyku Windows'ta daha uzun sürebilir
        while True:
            _com_call(info, 7, ctypes.pointer(st))
            if st.value or time.monotonic() >= son:
                break
            time.sleep(0.001)
        if st.value == 1:
            _com_call(op, 8, ctypes.pointer(box))
        return st.value == 1
    finally:
        _com_call(info, 2)


def fabrika(ad, iid):
    """WinRT sınıfının statik arayüzü (işi bitince _com_call(p, 2) ile bırakılır)."""
    base, hs, fac = ctypes.OleDLL("combase"), ctypes.c_void_p(), ctypes.c_void_p()
    base.WindowsCreateString(ctypes.c_wchar_p(ad), len(ad), ctypes.byref(hs))
    try:
        base.RoGetActivationFactory(hs, _guid(iid), ctypes.byref(fac))
        return fac
    finally:
        base.WindowsDeleteString(hs)


def session():
    """Windows'un o anki medya oturumu (işi bitince _com_call(s, 2) ile bırakılır); oturum yoksa None."""
    com_init()
    fac = fabrika("Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager", "{2050c4ee-11a0-57de-aed7-c97c70338245}")
    op, man = None, ctypes.c_void_p()
    try:
        op = _out(fac, 6)                    # RequestAsync
        return (_result(op, man) and man and _out(man, 6)) or None      # GetCurrentSession
    finally:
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


def _kapak_oku(bilgi):
    """Şarkı resminin dosyası (bayt); uygulama resim vermediyse ya da okunamadıysa b""."""
    ref = op = None
    akis, dosya = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        ref = _out(bilgi, 15)                # Thumbnail: IRandomAccessStreamReference
        if not ref:
            return b""
        op = _out(ref, 6)                    # OpenReadAsync
        if not _result(op, akis) or not akis:
            return b""
        ctypes.OleDLL("shcore").CreateStreamOverRandomAccessStream(akis, _guid("{0000000C-0000-0000-C000-000000000046}"), ctypes.byref(dosya))     # IStream
        ham, parca, n = b"", ctypes.create_string_buffer(65536), ctypes.c_ulong()
        while len(ham) <= KAPAK_SINIR:
            _com_call(dosya, 3, ctypes.cast(parca, ctypes.c_void_p), ctypes.c_ulong(65536), ctypes.pointer(n))      # Read
            if not n.value:
                return ham
            ham += parca.raw[:n.value]
        return b""
    except OSError:
        return b""                           # parça bu arada değişti: sonraki yoklamada gelir
    finally:
        for p in (dosya, akis, op, ref):
            if p:
                _com_call(p, 2)


@functools.lru_cache(4)
def kapak_adresi(ham, boy=320):
    """Şarkı resmi telefona gidecek boyda "data:image/jpeg;base64,…"; resim değilse ""."""
    from PIL import Image
    try:
        with Image.open(io.BytesIO(ham)) as r:
            r = r.convert("RGB")
        r.thumbnail((boy, boy))
        b = io.BytesIO()
        r.save(b, "JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    except Exception:                        # bozuk / tanınmayan resim: PIL her tür hata verebilir
        return ""


@functools.lru_cache(4)
def kapak_rengi(ham):
    """Şarkı resminin belirgin rengi "#rrggbb", üstünde beyaz yazı okunacak kadar koyu (karşıtlık en az 4.5); resim değilse ""."""
    from PIL import Image
    try:
        with Image.open(io.BytesIO(ham)) as r:
            r = r.convert("RGB").resize((48, 48)).quantize(8)
        palet = r.getpalette()
        # canlı ve çok yer kaplayan kazanır: doygunluk x parlaklık = (en büyük - en küçük) kanal; renksiz resimde en çok olan
        _, _, renk = max((n * (max(c) - min(c)), n, c) for n, c in ((n, palet[i * 3:i * 3 + 3]) for n, i in r.getcolors()))
    except Exception:                        # bozuk / tanınmayan resim: PIL her tür hata verebilir
        return ""
    isik = lambda c: sum(k * ((x / 255 + .055) / 1.055) ** 2.4 for k, x in zip((.2126, .7152, .0722), c))
    while isik(renk) > .18:
        renk = [x * .95 for x in renk]
    return "#%02x%02x%02x" % tuple(int(x) for x in renk)


def _basliklar():
    """Görünen pencerelerin başlıkları."""
    from ctypes import wintypes as W
    u, l, yazi = ctypes.WinDLL("user32"), [], ctypes.create_unicode_buffer(400)      # kendi kopyamız: imzalar başka modülünkilerle karışmaz
    tur = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    u.EnumWindows.argtypes, u.IsWindowVisible.argtypes, u.InternalGetWindowText.argtypes = [tur, W.LPARAM], [W.HWND], [W.HWND, W.LPWSTR, ctypes.c_int]

    def bak(h, _p):
        if u.IsWindowVisible(h) and u.InternalGetWindowText(h, yazi, 400):      # pencereye ileti yollamaz: donmuş program bekletmez
            l.append(yazi.value)
        return True

    u.EnumWindows(tur(bak), 0)
    return l


def kaynak_bul(uygulama, parca, album, basliklar):
    """Parçanın çaldığı yer: "spotify" | "ytmusic" | "youtube" | "" (başka). parca: (ad, sanatçı); basliklar(): pencere başlıkları.
    Windows tarayıcıda siteyi bildirmez. YouTube başlığa videonun adını yazar, albüm bildirmez; YouTube Music'in başlığı hep "YouTube Music"tir.
    shortcut: sekme arkadayken başlık görünmez, o tarayıcının son bilinen kaynağı sürer; aynı tarayıcıda başka siteye geçilince yanılabilir."""
    if "spotify" in uygulama.lower():
        return "spotify"
    if not _TARAYICI.search(uygulama):
        return ""
    b, ad = basliklar(), parca[0].lower()
    eski, eski_album, son = _son_kaynak.get(uygulama, (None, None, ""))
    if ad and not album and any(ad in x.lower() and _YT_VIDEO.search(x) for x in b):
        k = "youtube"
    elif eski == parca and son:
        k = son
    elif any(_YT_MUZIK.search(x) for x in b):
        k = "ytmusic"
    else:
        k = son if eski_album == album else ""
    _son_kaynak[uygulama] = parca, album, k
    return k


def _zaman(s, caliyor):
    """Parçanın süresi ve şu anki yeri (sn); uygulama bildirmiyorsa ikisi de 0."""
    z = None
    try:
        z = _out(s, 8)                       # GetTimelineProperties
        bas, son, konum, an = (ctypes.c_int64() for _ in range(4))
        for sira, v in ((6, bas), (7, son), (10, konum), (11, an)):
            _com_call(z, sira, ctypes.pointer(v))
        return zaman_hesapla(bas.value, son.value, konum.value, an.value, caliyor, time.time())
    except OSError:
        return {"sure": 0, "konum": 0}
    finally:
        if z:
            _com_call(z, 2)


def zaman_hesapla(bas, son, konum, an, caliyor, simdi):
    """Windows'un değerlerinden (100 ns; `an`: konumun bildirildiği an, 1601'den beri) saniye. Uygulamalar konumu seyrek bildirir:
    çalıyorsa o andan beri geçen süre eklenir. shortcut: 1x hız varsayılır, hızlandırılmış video kayarsa PlaybackRate okunur."""
    sure, yer = (son - bas) / 1e7, (konum - bas) / 1e7
    if sure <= 0:
        return {"sure": 0, "konum": 0}
    if caliyor and an > 0:
        yer += max(0, simdi + 11644473600 - an / 1e7)
    return {"sure": round(sure, 1), "konum": round(max(0, min(sure, yer)), 1)}


def calan():
    """O an çalan (ya da duraklatılmış) parça: {"ad", "sanatci", "caliyor", "kaynak", "kapak", "renk", "sure", "konum"}; medya oturumu yoksa None."""
    s = op = None
    bilgi = ctypes.c_void_p()
    try:
        s = session()
        if not s:
            return None
        op = _out(s, 7)                      # TryGetMediaPropertiesAsync
        if not _result(op, bilgi) or not bilgi:
            return None
        caliyor = status(s) == PLAYING
        ad, sanatci, ham = _yazi(bilgi, 6), _yazi(bilgi, 9), _kapak_oku(bilgi)      # resim her yoklamada okunur: uygulama onu addan sonra değiştirir
        return {"ad": ad, "sanatci": sanatci, "caliyor": caliyor, **_zaman(s, caliyor), "kapak": kapak_adresi(ham), "renk": kapak_rengi(ham),
                "kaynak": kaynak_bul(_yazi(s, 6), (ad, sanatci), bool(_yazi(bilgi, 10)), _basliklar)}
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
