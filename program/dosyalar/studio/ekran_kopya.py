"""Ekranı düşük gecikmeyle okur: ekran kartı görüntüyü kendi içinde küçültür (DXGI Desktop Duplication + mip), yalnızca küçük resim
belleğe iner. Yeni görüntü gelince hemen döner. GDI'da tek okuma ~35 ms sürüyordu. ctypes; numpy yalnızca okurken yüklenir.

Bağlı olduğu modüller: ses_cikis (_com_call; yalnızca okurken)
"""

import ctypes
import time
from ctypes import wintypes

BEKLE_MS = 100                      # görüntü değişmiyorsa en çok bu kadar beklenir, sonra son resim döner
YENIDEN_SN = 2.0                    # kurulamadıysa (UAC ekranı, desteklemeyen kart) bu süre denenmez; o sırada GDI okur
BEKLEME_BITTI = 0x887A0027          # DXGI_ERROR_WAIT_TIMEOUT
P, U, I = ctypes.c_void_p, ctypes.c_uint, ctypes.c_int


class _Cikis(ctypes.Structure):     # DXGI_OUTPUT_DESC
    _fields_ = [("ad", ctypes.c_wchar * 32), ("yer", wintypes.RECT), ("bagli", I), ("donus", I), ("monitor", P)]


class _Kare(ctypes.Structure):      # DXGI_OUTDUPL_FRAME_INFO
    _fields_ = [("sunum", ctypes.c_longlong), ("fare", ctypes.c_longlong), ("biriken", U), ("birlesti", I), ("korumali", I),
                ("fare_x", I), ("fare_y", I), ("fare_gorunur", I), ("ust_boy", U), ("sekil_boy", U)]


class _Doku(ctypes.Structure):      # D3D11_TEXTURE2D_DESC
    _fields_ = [(ad, U) for ad in ("en", "boy", "mip", "dizi", "bicim", "ornek", "kalite", "kullanim", "bag", "islemci", "diger")]


class _Esleme(ctypes.Structure):    # D3D11_MAPPED_SUBRESOURCE
    _fields_ = [("veri", P), ("satir", U), ("derinlik", U)]


def _kimlik(yazi):
    k = (ctypes.c_byte * 16)()
    ctypes.OleDLL("ole32").IIDFromString(ctypes.c_wchar_p(yazi), k)
    return k


class EkranKopya:
    """Tek iş parçacığından kullanılır. oku(kutu, en, boy): b g r x baytları; okunamıyorsa None."""

    def __init__(self):
        self.kutu, self.resim, self._bekle = None, None, 0.0
        self._nesneler = []         # bırakılacak COM nesneleri, kurulma sırasıyla

    def _al(self, nesne, sira, *arg):
        """Son bağımsız değişkeni yeni bir COM nesnesi olan yöntemi çağırır; nesne kapat()'ta bırakılır."""
        from .ses_cikis import _com_call
        yeni = P()
        _com_call(nesne, sira, *arg, ctypes.pointer(yeni))
        self._nesneler.append(yeni)
        return yeni

    def kapat(self):
        from .ses_cikis import _com_call
        while self._nesneler:
            _com_call(self._nesneler.pop(), 2)
        self.kutu = self.resim = None

    def _cikis(self, kutu):
        """Kutudaki (sol, üst, sağ, alt) ekranın kartı ve çıkışı."""
        fabrika = P()
        ctypes.OleDLL("dxgi").CreateDXGIFactory1(_kimlik("{770aae78-f26f-4dba-a829-253c83d1b387}"), ctypes.byref(fabrika))
        self._nesneler.append(fabrika)
        for k in range(16):
            kart = self._al(fabrika, 12, U(k))                      # EnumAdapters1; kart kalmayınca OSError
            for c in range(16):
                try:
                    cikis = self._al(kart, 7, U(c))                 # EnumOutputs
                except OSError:
                    break
                bilgi = _Cikis()
                self._com(cikis, 7, ctypes.pointer(bilgi))          # GetDesc
                y = bilgi.yer
                if (y.left, y.top, y.right, y.bottom) == tuple(kutu):
                    if bilgi.donus > 1:                             # shortcut: çevrilmiş ekranı GDI okur, dik monitörde de gecikme istenirse çevir
                        raise OSError("çevrilmiş ekran")
                    self.no = k, c                              # ekran_yayin ekranı bu sıralarla seçer (ek_ekran.py)
                    return kart, cikis
        raise OSError("ekran bulunamadı")

    @staticmethod
    def _com(*arg):
        from .ses_cikis import _com_call
        return _com_call(*arg)

    def _kur(self, kutu):
        kart, cikis = self._cikis(kutu)
        self.aygit, self.baglam = P(), P()
        ctypes.OleDLL("d3d11").D3D11CreateDevice(kart, I(0), None, U(0x20), None, U(0), U(7), ctypes.byref(self.aygit), None, ctypes.byref(self.baglam))
        self._nesneler += [self.aygit, self.baglam]
        cikis1 = self._al(cikis, 0, _kimlik("{00cddea8-939b-4b83-a340-a685226666cc}"))      # IDXGIOutput1
        self.kopya = self._al(cikis1, 22, self.aygit)               # DuplicateOutput
        en, boy = kutu[2] - kutu[0], kutu[3] - kutu[1]
        self.mip = 0
        while en >> self.mip > 80:
            self.mip += 1
        self.en, self.boy = en >> self.mip, max(1, boy >> self.mip)
        self.tam = self._al(self.aygit, 5, ctypes.pointer(_Doku(en, boy, self.mip + 1, 1, 87, 1, 0, 0, 0x28, 0, 1)), P())      # GPU: mip üretilebilir
        self.kucuk = self._al(self.aygit, 5, ctypes.pointer(_Doku(self.en, self.boy, 1, 1, 87, 1, 0, 3, 0, 0x20000, 0)), P())    # bellekten okunur
        self.gorunum = self._al(self.aygit, 7, self.tam, P())       # CreateShaderResourceView
        self.kutu = kutu

    def _kare(self, en, boy):
        """Yeni görüntü varsa self.resim'i yeniler."""
        import numpy as np
        bilgi, kaynak, doku = _Kare(), P(), P()
        try:
            self._com(self.kopya, 8, U(BEKLE_MS), ctypes.pointer(bilgi), ctypes.pointer(kaynak))      # AcquireNextFrame
        except OSError as e:
            if e.winerror is not None and e.winerror & 0xffffffff == BEKLEME_BITTI:
                return
            raise
        try:
            if not bilgi.sunum and self.resim:                      # yalnızca imleç oynadı
                return
            self._com(kaynak, 0, _kimlik("{6f15aaf2-d208-4e89-9ab4-489535d34f9c}"), ctypes.pointer(doku))      # ID3D11Texture2D
            self._kopyala(self.tam, doku, 0)
        finally:
            for nesne in (doku, kaynak):
                if nesne:
                    self._com(nesne, 2)
            self._com(self.kopya, 14)                               # ReleaseFrame
        ctypes.WINFUNCTYPE(None, P, P)(self._yontem(54))(self.baglam, self.gorunum)      # GenerateMips
        self._kopyala(self.kucuk, self.tam, self.mip)
        e = _Esleme()
        self._com(self.baglam, 14, self.kucuk, U(0), I(1), U(0), ctypes.pointer(e))      # Map: ekran kartının bitirmesini bekler
        try:
            veri = ctypes.string_at(e.veri, e.satir * self.boy)
        finally:
            ctypes.WINFUNCTYPE(None, P, P, U)(self._yontem(15))(self.baglam, self.kucuk, 0)
        pikseller = np.frombuffer(veri, np.uint32).reshape(self.boy, e.satir // 4)
        self.resim = pikseller[np.arange(boy) * self.boy // boy][:, np.arange(en) * self.en // en].tobytes()

    def _yontem(self, sira):
        return ctypes.cast(self.baglam, ctypes.POINTER(ctypes.POINTER(P))).contents[sira]

    def _kopyala(self, hedef, kaynak, mip):
        ctypes.WINFUNCTYPE(None, P, P, U, U, U, U, P, U, P)(self._yontem(46))(self.baglam, hedef, 0, 0, 0, 0, kaynak, mip, None)      # CopySubresourceRegion

    def oku(self, kutu, en, boy):
        for _ in range(2):                  # tam ekran oyuna geçiş, çözünürlük değişimi: bağlantı düşer, hemen yeniden kurulur
            if time.perf_counter() < self._bekle:
                return None
            try:
                if self.kutu != kutu:
                    self.kapat()
                    self._kur(kutu)
                self._kare(en, boy)
                return self.resim
            except (OSError, AttributeError):       # AttributeError: d3d11 / dxgi işlevi yok
                kuruluydu = self.kutu is not None
                self.kapat()
                if not kuruluydu:
                    self._bekle = time.perf_counter() + YENIDEN_SN
        return None
