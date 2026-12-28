"""Bir monitörün görüntüsünü canlı H.264'e çevirir: ekran kartı yakalar (DXGI Desktop Duplication), renkleri çevirir (D3D11 video
işlemcisi) ve kodlar (Media Foundation: NVIDIA, AMD ya da Intel kodlayıcısı; yoksa Windows'un yazılım kodlayıcısı). Yalnızca ctypes.
Ayrı süreçte çalışır (KOD; ek_ekran.py açar): sürücü çökerse ya da takılırsa program etkilenmez.
Çıktı (stdout), kare başına: 4 bayt boy, 1 bayt anahtar kare mi, Annex B H.264. Fare imlecini çizmez: sanal ekranda Windows çiziyor.

Bağlı olduğu modüller: ekran_kopya, ses_cikis (_com_call)
"""

import ctypes
import math
import sys
import threading
import time

from .ekran_kopya import _Doku, _Esleme, _kimlik, _Kare, BEKLEME_BITTI, EkranKopya, I, P, U
from .ses_cikis import _com_call as com

KOD = "import sys;sys.path.insert(0,sys.argv[1]);from studio.ekran_yayin import main;main(*map(int,sys.argv[2:]))"
TAKILDI_SN = 3                      # kodlayıcı bu kadar susarsa bırakılır
DURGUN_SN = .25                     # görüntü değişmezken iki kare arası; telefon 15 sn, sunucu 10 sn ses gelmezse bağlantıyı koparır
_NV12, _BGRA = 103, 87
_VERI_BEKLIYOR, _BICIM_DEGISTI = 0xC00D6D72, 0xC00D6D61        # MF_E_TRANSFORM_NEED_MORE_INPUT, _STREAM_CHANGE
_H264, _NV12_TUR = "{34363248-0000-0010-8000-00AA00389B71}", "{3231564E-0000-0010-8000-00AA00389B71}"
_TUR, _ALT_TUR = "{48eba18e-f8c9-4687-bf11-0a74c9f96a8f}", "{f7e34c9a-42e8-4714-b74b-cb29d72c35e5}"
_VIDEO = "{73646976-0000-0010-8000-00AA00389B71}"
_BOYUT, _HIZ, _ORAN = "{1652c33d-d6b2-4012-b834-72030849a37d}", "{c459a2e8-3d2c-4e44-b132-fee5156c7bb0}", "{c6376a1e-8d0a-4027-be45-6d9a0ad39bb6}"
_BASLIK = "{3c036de7-3ad0-4c9e-9216-ee6d6ac21cb3}"             # MF_MT_MPEG_SEQUENCE_HEADER
_RENK = (("{dbfbe4d7-0740-4ee0-8192-850ab0e21935}", 2), ("{5fb0fce9-be5c-4935-a811-ec838f8eed93}", 5),
         ("{3e23d450-2c75-4d25-a00e-b91670d12327}", 1), ("{c21b8ee5-b956-4071-8daf-325edf5cab11}", 2))      # BT.709, 16-235


class _VpBilgi(ctypes.Structure):   # D3D11_VIDEO_PROCESSOR_CONTENT_DESC
    _fields_ = [(a, U) for a in ("bicim", "g_pay", "g_payda", "g_en", "g_boy", "c_pay", "c_payda", "c_en", "c_boy", "kullanim")]


class _VpAkis(ctypes.Structure):    # D3D11_VIDEO_PROCESSOR_STREAM
    _fields_ = [("acik", I), ("cikis", U), ("kare", U), ("gecmis", U), ("gelecek", U), ("gecmisler", P), ("goruntu", P), ("gelecekler", P),
                ("gecmis2", P), ("goruntu2", P), ("gelecek2", P)]


class _Cikti(ctypes.Structure):     # MFT_OUTPUT_DATA_BUFFER
    _fields_ = [("akis", U), ("ornek", P), ("durum", U), ("olaylar", P)]


class _Deger(ctypes.Structure):     # VARIANT
    _fields_ = [("tur", ctypes.c_ushort), ("_bos", ctypes.c_ushort * 3), ("deger", ctypes.c_uint64), ("_son", ctypes.c_uint64)]


def _kod(e):
    return (e.winerror or 0) & 0xFFFFFFFF


def _birak(*nesneler):
    for n in nesneler:
        if n:
            com(n, 2)


def _sor(nesne, kimlik):
    y = P()
    com(nesne, 0, _kimlik(kimlik), ctypes.pointer(y))
    return y


class Yakala(EkranKopya):
    """Ekranın son görüntüsü, ekran kartında NV12 dokusu olarak."""

    def __init__(self, kart_no, cikis_no):
        super().__init__()
        fabrika = P()
        ctypes.OleDLL("dxgi").CreateDXGIFactory1(_kimlik("{770aae78-f26f-4dba-a829-253c83d1b387}"), ctypes.byref(fabrika))
        self._nesneler.append(fabrika)
        kart = self._al(fabrika, 12, U(kart_no))
        cikis = self._al(kart, 7, U(cikis_no))
        self.aygit, self.baglam = P(), P()
        ctypes.OleDLL("d3d11").D3D11CreateDevice(kart, I(0), None, U(0x820), None, U(0), U(7), ctypes.byref(self.aygit), None, ctypes.byref(self.baglam))      # BGRA + video
        self._nesneler += [self.aygit, self.baglam]
        kilit = _sor(self.baglam, "{9b7e4e00-342c-4106-a19f-4f2704f689f0}")      # ID3D11Multithread: kodlayıcı kendi iş parçacığından da kullanır
        ctypes.WINFUNCTYPE(I, P, I)(ctypes.cast(kilit, ctypes.POINTER(ctypes.POINTER(P))).contents[5])(kilit, 1)
        cikis1 = _sor(cikis, "{00cddea8-939b-4b83-a340-a685226666cc}")
        self.kopya = self._al(cikis1, 22, self.aygit)               # DuplicateOutput
        self._nesneler += [kilit, cikis1]

    def boyutla(self, en, boy):
        self.en, self.boy = en, boy
        self.tam = self._doku(_BGRA, 0x28)
        self.vaygit, self.vbaglam = _sor(self.aygit, "{10ec4d5b-975a-4689-b9e4-d0aac30fe333}"), _sor(self.baglam, "{61f21c45-3c0e-4a74-9cea-67100d9ad5e4}")
        self._nesneler += [self.vaygit, self.vbaglam]
        sayac = self._al(self.vaygit, 10, ctypes.pointer(_VpBilgi(0, 60, 1, en, boy, 60, 1, en, boy, 1)))
        self.islemci = self._al(self.vaygit, 4, sayac, U(0))
        self.giris = self._al(self.vaygit, 8, self.tam, sayac, ctypes.pointer((U * 4)(0, 1, 0, 0)))      # FourCC, TEXTURE2D
        self.halka = [(d, self._al(self.vaygit, 9, d, sayac, ctypes.pointer((U * 4)(1, 0, 0, 0)))) for d in (self._doku(_NV12, 0x20) for _ in range(6))]
        self._bos(self.vbaglam, 28, self.islemci, U(0), ctypes.pointer(U(0)))          # giriş: RGB, tam aralık
        self._bos(self.vbaglam, 15, self.islemci, ctypes.pointer(U(0x14)))             # çıkış: BT.709, 16-235
        self._bos(self.vbaglam, 37, self.islemci, U(0), I(0))                          # sürücü görüntüyü "iyileştirmesin"
        self.sira = -1

    def _doku(self, bicim, bag, kullanim=0, islemci=0):
        return self._al(self.aygit, 5, ctypes.pointer(_Doku(self.en, self.boy, 1, 1, bicim, 1, 0, kullanim, bag, islemci, 0)), P())

    @staticmethod
    def _bos(nesne, sira, *arg):
        """Değer döndürmeyen yöntem."""
        ctypes.WINFUNCTYPE(None, P, *map(type, arg))(ctypes.cast(nesne, ctypes.POINTER(ctypes.POINTER(P))).contents[sira])(nesne, *arg)

    def bekle_oku(self, ms):
        """Yeni görüntüyü `tam`a alır; yoksa False. İlk çağrıda boyutu da öğrenir."""
        bilgi, kaynak, doku = _Kare(), P(), P()
        try:
            com(self.kopya, 8, U(ms), ctypes.pointer(bilgi), ctypes.pointer(kaynak))       # AcquireNextFrame
        except OSError as e:
            if _kod(e) == BEKLEME_BITTI:
                return False
            raise
        try:
            if not bilgi.sunum and self.kutu:                       # yalnızca imleç oynadı
                return False
            doku = _sor(kaynak, "{6f15aaf2-d208-4e89-9ab4-489535d34f9c}")
            if not self.kutu:
                t = _Doku()
                self._bos(doku, 10, ctypes.pointer(t))
                self.boyutla(t.en, t.boy)
                self.kutu = t.en, t.boy
            self._bos(self.baglam, 47, self.tam, doku)              # CopyResource
            return True
        finally:
            _birak(doku, kaynak)
            com(self.kopya, 14)                                     # ReleaseFrame

    def nv12(self, yeni):
        if yeni:
            self.sira = (self.sira + 1) % len(self.halka)
            com(self.vbaglam, 53, self.islemci, self.halka[self.sira][1], U(0), U(1), ctypes.pointer(_VpAkis(acik=1, goruntu=self.giris)))
        return self.halka[self.sira][0]


class Kodlayici:
    """Tek Media Foundation kodlayıcısı. ver(doku): bir kare; hazır kareler yaz(veri, anahtar mı) ile gelir."""

    def __init__(self, etkin, yakala, hz, bit, gop, yaz):
        self.mf, self.yaz, self.yakala = ctypes.OleDLL("mfplat"), yaz, yakala
        self.no, self.hz, self.cikan, self.ana_no, self.hata, self.baslik = 0, hz, 0, 0, None, b""
        self.m = P()
        com(etkin, 33, _kimlik("{bf94c121-5b05-4e6f-8000-ba598961414d}"), ctypes.pointer(self.m))      # ActivateObject
        ozellik = P()
        com(self.m, 8, ctypes.pointer(ozellik))
        self.donanim = self._oku32(ozellik, "{f81a699a-649a-497d-8c73-29f8fed6ad7a}")                  # eşzamansız = ekran kartının kodlayıcısı
        if self.donanim:
            com(ozellik, 21, _kimlik("{e5666d6b-3422-4eb6-a421-da7db1f8e207}"), U(1))
            jeton, yonetici = U(), P()
            self.mf.MFCreateDXGIDeviceManager(ctypes.byref(jeton), ctypes.byref(yonetici))
            com(yonetici, 7, yakala.aygit, jeton)
            com(self.m, 23, I(2), yonetici)                          # aygıt başka kartınsa burada düşer
        self._ayarla(bit, gop)
        cikis = self._tur(_H264, bit)
        com(cikis, 21, _kimlik("{ad76a80b-2d5c-4e0b-b375-64e520137036}"), U(100))       # High
        com(self.m, 16, U(0), cikis, U(0))
        com(self.m, 15, U(0), self._tur(_NV12_TUR), U(0))
        self._ayarla(bit, gop)                                       # kimi kodlayıcı ayarı ancak biçimden sonra tutar
        bilgi = (U * 3)()
        com(self.m, 7, U(0), ctypes.pointer(bilgi))
        self.yer = 0 if bilgi[0] & 0x300 else max(bilgi[1], 1 << 20)      # 0: çıkış belleğini kodlayıcı verir
        if not self.donanim:
            self.bellek = yakala._doku(_NV12, 0, 3, 0x20000)
        for ileti in (0x10000000, 0x10000003):                       # BEGIN_STREAMING, START_OF_STREAM
            com(self.m, 23, I(ileti), P())
        if self.donanim:
            self.olay, self.bos = _sor(self.m, "{2cd0bd52-bcd5-4b89-b62c-eadc0c031e7d}"), threading.Semaphore(0)
            threading.Thread(target=self._olaylar, daemon=True).start()

    @staticmethod
    def _oku32(nesne, anahtar):
        d = U()
        try:
            com(nesne, 7, _kimlik(anahtar), ctypes.pointer(d))
        except OSError:
            return 0
        return d.value

    def _tur(self, alt, bit=0):
        t = P()
        self.mf.MFCreateMediaType(ctypes.byref(t))
        com(t, 24, _kimlik(_TUR), _kimlik(_VIDEO))
        com(t, 24, _kimlik(_ALT_TUR), _kimlik(alt))
        for k, v in ((_BOYUT, self.yakala.en << 32 | self.yakala.boy), (_HIZ, self.hz << 32 | 1), (_ORAN, 1 << 32 | 1)):
            com(t, 22, _kimlik(k), ctypes.c_uint64(v))
        for k, v in (("{e2724bb8-e676-4806-b4b2-a8d6efb44ccd}", 2), *_RENK, *([("{20332624-fb0d-4d9e-bd0d-cbf6786c102e}", bit)] if bit else [])):
            com(t, 21, _kimlik(k), U(v))
        return t

    def _ayarla(self, bit, gop):
        c = _sor(self.m, "{901db4c7-31ce-41a2-85dc-8fa0bf41b8da}")   # ICodecAPI
        for ad, tur, deger in (("{1c0608e9-370c-4710-8a58-cb6181c42423}", 19, 0), ("{f7222374-2144-4815-b550-a37f8e12ee52}", 19, bit),      # sabit hız
                               ("{95f31b26-95a4-41aa-9303-246a7fc6eef1}", 19, gop), ("{8d390aac-dc5c-4200-b57f-814d04babab2}", 19, 0),       # anahtar kare aralığı, B karesi yok
                               ("{9c27891a-ed7a-40e1-88e8-b22727a024ee}", 11, 0xFFFF)):                                                     # düşük gecikme
            try:
                com(c, 9, _kimlik(ad), ctypes.pointer(_Deger(tur=tur, deger=deger)))
            except OSError:                                          # her kodlayıcıda hepsi yok
                pass
        _birak(c)

    def _olaylar(self):
        try:
            while True:
                o, tur = P(), U()
                com(self.olay, 3, U(0), ctypes.pointer(o))           # GetEvent: olay gelene kadar bekler
                com(o, 33, ctypes.pointer(tur))
                _birak(o)
                if tur.value == 601:                                 # METransformNeedInput
                    self.bos.release()
                elif tur.value == 602:                               # METransformHaveOutput
                    self._cikar()
        except OSError as e:
            self.hata = e
            self.bos.release()

    def ver(self, doku):
        if self.donanim and (not self.bos.acquire(timeout=TAKILDI_SN) or self.hata):
            raise self.hata or OSError("kodlayıcı yanıt vermiyor")
        ornek, tampon = P(), P()
        self.mf.MFCreateSample(ctypes.byref(ornek))
        try:
            if self.donanim:
                self.mf.MFCreateDXGISurfaceBuffer(_kimlik("{6f15aaf2-d208-4e89-9ab4-489535d34f9c}"), doku, U(0), I(0), ctypes.byref(tampon))
                com(tampon, 6, U(self.yakala.en * self.yakala.boy * 3 // 2))
            else:
                self._bellege(doku, tampon)
            com(ornek, 42, tampon)
            com(ornek, 36, ctypes.c_longlong(self.no * 10_000_000 // self.hz))
            com(ornek, 38, ctypes.c_longlong(10_000_000 // self.hz))
            self.no += 1
            com(self.m, 24, U(0), ornek, U(0))                       # ProcessInput
        finally:
            _birak(tampon, ornek)
        while not self.donanim and self._cikar():
            pass

    def _bellege(self, doku, tampon):
        """Yazılım kodlayıcısı için kareyi belleğe indirir."""
        y, e, hedef = self.yakala, _Esleme(), P()
        y._bos(y.baglam, 47, self.bellek, doku)
        com(y.baglam, 14, self.bellek, U(0), I(1), U(0), ctypes.pointer(e))
        try:
            self.mf.MFCreateMemoryBuffer(U(y.en * y.boy * 3 // 2), ctypes.byref(tampon))
            com(tampon, 3, ctypes.pointer(hedef), P(), P())
            for s in range(y.boy * 3 // 2):
                ctypes.memmove(hedef.value + s * y.en, e.veri + s * e.satir, y.en)
            com(tampon, 4)
            com(tampon, 6, U(y.en * y.boy * 3 // 2))
        finally:
            y._bos(y.baglam, 15, self.bellek, U(0))

    def _cikar(self):
        """Hazır kareyi yazar; kare yoksa False."""
        c, durum = _Cikti(), U()
        if self.yer:
            tampon, ornek = P(), P()
            self.mf.MFCreateSample(ctypes.byref(ornek))
            self.mf.MFCreateMemoryBuffer(U(self.yer), ctypes.byref(tampon))
            com(ornek, 42, tampon)
            _birak(tampon)
            c.ornek = ornek
        tampon = P()
        try:
            com(self.m, 25, U(0), U(1), ctypes.pointer(c), ctypes.pointer(durum))
            com(P(c.ornek), 41, ctypes.pointer(tampon))
            veri, boy = P(), U()
            com(tampon, 3, ctypes.pointer(veri), P(), ctypes.pointer(boy))
            kare = ctypes.string_at(veri, boy.value)
            com(tampon, 4)
        except OSError as e:
            if _kod(e) == _VERI_BEKLIYOR:
                return False
            if _kod(e) != _BICIM_DEGISTI:
                raise
            t = P()
            com(self.m, 14, U(0), U(0), ctypes.pointer(t))
            com(self.m, 16, U(0), t, U(0))
            _birak(t)
            return True
        finally:
            _birak(tampon, P(c.ornek), P(c.olaylar))
        self.cikan += 1
        ana, sps = bak(kare)
        if ana:
            self.ana_no = self.cikan
        self.yaz(kare if sps or not ana else self._baslik() + kare, ana)
        return True

    def _baslik(self):
        """SPS + PPS: telefon yayına anahtar kareden başlar, kodlayıcı her birinin önüne koymayabilir."""
        if not self.baslik:
            t, n, b = P(), U(), (ctypes.c_ubyte * 1024)()
            com(self.m, 18, U(0), ctypes.pointer(t))
            com(t, 15, _kimlik(_BASLIK), b, U(1024), ctypes.pointer(n))
            _birak(t)
            self.baslik = bytes(b[:n.value])
        return self.baslik


def bak(kare):
    """(anahtar kare mi, önünde SPS var mı): Annex B karenin ilk görüntü parçasına kadar bakar."""
    i, sps = -1, False
    while (i := kare.find(b"\0\0\1", i + 1)) >= 0 and i + 3 < len(kare):
        tur = kare[i + 3] & 31
        if tur in (1, 5):
            return tur == 5, sps
        sps |= tur == 7
    return False, sps


def _kodlayicilar():
    """Kodlayıcı adayları: önce ekran kartlarınınkiler, sonra Windows'un yazılımı."""
    giris, cikis = ((ctypes.c_byte * 32)(*_kimlik(_VIDEO), *_kimlik(t)) for t in (_NV12_TUR, _H264))
    kume = _kimlik("{f79eac7d-e545-4387-bdee-d647d7bde42a}")
    for bayrak in (4 | 0x40, 1 | 0x40):                              # donanım; eşzamanlı yazılım
        liste, n = ctypes.POINTER(P)(), U()
        # GUID değer olarak geçer: x64'te adresiyle
        ctypes.OleDLL("mfplat").MFTEnumEx(ctypes.byref(kume), U(bayrak), giris, cikis, ctypes.byref(liste), ctypes.byref(n))
        for i in range(n.value):
            yield P(liste[i])


def bekleme(an, son, canli, hz):
    """Sıradaki kareye kalan süre (sn; 0 ve altı: şimdi kodla). son: son karenin zamanı, canli: durgun hızda beklenmesin."""
    return son + (1 / hz if canli else DURGUN_SN) - an


def surdur(y, k, hz, saat=time.perf_counter):
    """Kareleri kodlayıcıya verir: yeni görüntü gelince hemen (en çok hz), ekran durgunken DURGUN_SN'de bir. Yalnızca hatayla biter."""
    son, degisen, yeni = 0, 0, True
    while True:
        # değişen kareden sonra 3 kare daha: kodlayıcı sonuncuyu içinde tutabilir. Anahtar kareden sonra 1 sn: bulanık gelir, ardındaki kareler netleştirir
        while (kalan := bekleme(an := saat(), son, yeni or k.no < max(degisen + 4, k.ana_no + hz), hz)) > 0:
            yeni |= y.bekle_oku(math.ceil(kalan * 1000))             # yalnızca imleç oynayınca da erken döner
        if yeni:
            degisen = k.no
        son = max(son + 1 / hz, an - .25 / hz)                       # küçük gecikme birikip hızı düşürmesin; geride kalınca kareler art arda gitmez
        k.ver(y.nv12(yeni))
        yeni = False


def main(kart, cikis, hz, bit, gop):
    ctypes.OleDLL("ole32").CoInitializeEx(None, 0)
    ctypes.OleDLL("mfplat").MFStartup(0x20070, 0)
    ctypes.windll.winmm.timeBeginPeriod(1)
    y, boru = Yakala(kart, cikis), sys.stdout.buffer

    def yaz(veri, ana):
        boru.write(len(veri).to_bytes(4, "big") + bytes([ana]) + veri)
        boru.flush()
    while not y.bekle_oku(1000):
        pass
    for aday in _kodlayicilar():
        k = None
        try:
            k = Kodlayici(aday, y, hz, bit, gop, yaz)
            surdur(y, k, hz)
        except OSError as e:
            print(f"kodlayıcı: {e!r}", file=sys.stderr, flush=True)
            if k and k.cikan:                                        # çalışıyordu: ekran değişti ya da kapandı, açan yeniden başlatır
                break
    raise SystemExit(1)
