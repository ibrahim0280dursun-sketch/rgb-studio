"""Aynı anda birden fazla ses çıkışı: varsayılan çıkışta çalan sesi (WASAPI loopback) seçilen öteki çıkışlara da yazar.
Hangileri: ayar `audio_ek` (ses_cikis.ek_cikislar). Örnekleme hızı ve kanal sayısı farkını Windows çevirir. Tekil nesne: COKLU.

Bağlı olduğu modüller: kayit, ses, ses_cikis, ses_duzey
"""
import ctypes
import sys
import threading
import time

from .kayit import write_log
from .ses import _guid, com_init, Yakala
from .ses_cikis import _com_call, _com_create, default_speaker_id, ek_cikislar, OUTPUTS
from .ses_duzey import caliyor

BLOK = 480               # bir seferde taşınan kare (48 kHz'de 10 ms)
HEDEF_SN = .04           # çıkışta bekleyen ses, yani gecikme: Python'un takılmaları duyulmasın
SESSIZ_SN = 60           # bu kadar sessizlikten sonra akışlar kapanır: açık ses akışı bilgisayarı uyutmaz
YENIDEN_SN = 5           # açılamayan çıkış bu arayla yeniden denenir


def dengele(veri, dolu, hiz):
    """Çıkışta `dolu` kare beklerken yazılacak parça. İki aygıtın saati aynı hızda yürümez: fark parça başına tek kareyle kapatılır,
    boşalan çıkış önce sessizlikle dolar, çok geride kalan parçayı atlar (None)."""
    import numpy as np
    hedef = int(hiz * HEDEF_SN)
    if dolu == 0:
        return np.concatenate((np.zeros((hedef, veri.shape[1]), veri.dtype), veri))
    if dolu > hedef * 2.5:
        return None
    if dolu > hedef * 1.5:
        return veri[1:]
    return np.concatenate((veri, veri[-1:])) if dolu < hedef * .5 else veri


class Cikis:
    """Tek bir ses çıkışına yazar. Açan iş parçacığında kullanılır ve kapatılır; o iş parçacığında COM açık olmalı."""

    def __init__(self, dev, kaynak):
        self.hiz, self._acik = kaynak.rate, []
        try:
            liste = _com_create("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            self._acik.append(liste)
            cihaz = self._al(liste, 5, ctypes.c_wchar_p(dev))                                                # GetDevice
            self._ses = self._al(cihaz, 3, _guid("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}"), ctypes.c_uint(23), ctypes.c_void_p())
            _com_call(self._ses, 3, ctypes.c_int(0), ctypes.c_uint(0x80000000 | 0x08000000), ctypes.c_longlong(2000000),
                      ctypes.c_longlong(0), ctypes.c_char_p(kaynak.bicim), ctypes.c_void_p())                # Initialize: AUTOCONVERTPCM | SRC_DEFAULT_QUALITY
            self._yaz = self._al(self._ses, 14, _guid("{F294ACFC-3146-4483-A7BF-ADDCA7C260E2}"))             # IAudioRenderClient
            _com_call(self._ses, 10)                                                                         # Start
        except Exception:
            self.kapat()
            raise

    def _al(self, p, sira, *girdi):
        r = ctypes.c_void_p()
        _com_call(p, sira, *girdi, ctypes.pointer(r))
        self._acik.append(r)
        return r

    def yaz(self, veri):
        dolu, yer = ctypes.c_uint(), ctypes.c_void_p()
        _com_call(self._ses, 6, ctypes.pointer(dolu))                                                        # GetCurrentPadding
        veri = dengele(veri, dolu.value, self.hiz)
        if veri is None:
            return
        _com_call(self._yaz, 3, ctypes.c_uint(len(veri)), ctypes.pointer(yer))                               # GetBuffer
        ham = veri.tobytes()
        ctypes.memmove(yer, ham, len(ham))
        _com_call(self._yaz, 4, ctypes.c_uint(len(veri)), ctypes.c_uint(0))                                  # ReleaseBuffer

    def kapat(self):
        while self._acik:                           # son başvuru bırakılınca akış da durur
            _com_call(self._acik.pop(), 2)


class CokluCikis:
    def __init__(self):
        self.get_s, self.on_change = dict, lambda: None
        self.acilmayan = frozenset()                # seçili ama şu an yazılamayan çıkışlar (arayüz için)
        self._basladi, self._hata = False, None

    def start(self, get_s, on_change):
        """get_s: güncel ayar sözlüğü. on_change: bir çıkış açılamadı ya da düzeldi."""
        self.get_s, self.on_change = get_s, on_change
        if sys.platform == "win32" and not self._basladi:
            self._basladi = True
            threading.Thread(target=self._run, daemon=True, name="çoklu çıkış").start()

    def _hedef(self):
        """(varsayılan çıkış, yanında çalacaklar): değişince akışlar baştan açılır."""
        v = OUTPUTS.view
        return (v["cur"], ek_cikislar(self.get_s(), v)) if v else ("", [])

    def _acilmadi(self, l):
        if self.acilmayan != l:
            self.acilmayan = frozenset(l)
            self.on_change()

    def _kaydet(self, e):
        if repr(e) != self._hata:                   # aynı hatayı her denemede yazma
            self._hata = repr(e)
            write_log(f"Ses ikinci çıkışa verilemedi: {e!r}", "çoklu çıkış")

    def _run(self):
        com_init()
        while True:
            try:
                hedef = self._hedef()
                if not hedef[1]:
                    self._acilmadi(frozenset())
                    time.sleep(.5)
                elif caliyor():
                    self._cal(hedef)
                else:
                    time.sleep(.1)
            except Exception as e:                  # varsayılan çıkış çıkarıldı ya da değişiyor
                self._kaydet(e)
                time.sleep(1)

    def _cal(self, hedef):
        kaynak, acik, dene, sesli = Yakala(), {}, 0.0, time.monotonic()
        try:
            simdiki = default_speaker_id()          # OUTPUTS.view 3 sn geride olabilir: ses dinlenen çıkışa geri yazılmasın
            while self._hedef() == hedef and time.monotonic() - sesli < SESSIZ_SN:
                eksik = [d for d in hedef[1] if d not in acik and d != simdiki]
                if eksik and time.monotonic() >= dene:
                    for d in eksik:
                        try:
                            acik[d] = Cikis(d, kaynak)
                        except OSError as e:
                            self._kaydet(e)
                    kaynak.bosalt()                 # açılırken biriken ses gecikme olarak kalmasın
                    dene = time.monotonic() + YENIDEN_SN
                    self._acilmadi({d for d in eksik if d not in acik})
                veri = kaynak.read(BLOK)
                if abs(veri).max() > 1e-5:
                    sesli = time.monotonic()
                for d, c in list(acik.items()):
                    try:
                        c.yaz(veri)
                    except OSError as e:            # aygıt çıkarıldı ya da biçimi değişti
                        self._kaydet(e)
                        acik.pop(d).kapat()
        finally:
            for c in acik.values():
                c.kapat()
            kaynak.close()


COKLU = CokluCikis()
