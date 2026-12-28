"""Ek ekran: telefon bağlanınca Windows'ta sanal bir monitör açar, görüntüsünü H.264 olarak telefona verir.
Monitörü dosyalar/ek_ekran/'daki imzalı sürücü (Virtual Display Driver) gösterir; ekran_yayin.py (ayrı süreç) yakalar ve ekran kartında kodlar.
Tasarım ve bağlantının biçimi: docs/superpowers/specs/2026-12-26-ek-ekran-design.md

Bağlı olduğu modüller: ayarlar (APP_DIR), ekran_kopya, ekran_yayin (KOD), fan (is_admin), fare (U), kayit, ses_eklenti (betik_calistir)
"""

import contextlib
import ctypes
import os
import platform
import subprocess
import sys
import threading
import time

from .ayarlar import APP_DIR
from .ekran_kopya import EkranKopya
from .ekran_yayin import KOD
from .fan import is_admin
from .fare import U
from .kayit import write_log
from .ses_eklenti import betik_calistir

NO_WINDOW = 0x08000000
KAYNAK = os.path.join(APP_DIR, "ek_ekran")
KLASOR = os.path.join(os.environ.get("ProgramFiles", ""), "RGB Studio Ekran")      # ek_ekran.ps1 ile aynı; yalnızca yönetici yazar
AYGIT = os.path.join(KLASOR, "aygit.txt")
SURUCU_ADI = "Virtual Display Driver"
ESKI = os.path.join(APP_DIR, "runtime", "ffmpeg.exe")            # eskiden görüntüyü bu kodluyordu
KISA_KENAR = 720                 # telefonun küçük ekranında yazılar okunsun
SINIR = 20                       # bu kadar kare onaysızsa (~1/3 sn) telefon yetişene kadar beklenir, yayın yeni anahtar kareyle sürer
# anahtar kare ötekilerin ~10 katıdır, her gelişi Wi-Fi'de takılma demek: 10 sn'de bir. Küçültmek yazıları bulandırıyor.
# 600 kareden uzun aralığı AMD kodlayıcısı kabul etmeyebilir. Kare sayısıyla ölçülür, durgun ekranda uzar: TCP kare yitirmez, yeni yayın da
# anahtar kareyle başlar, yani telefon aradakini beklemez
ANAHTAR_SN = 10


def kurulu():
    return os.path.isfile(AYGIT)


def engel():
    """Bu bilgisayarda neden kurulamaz; engel yoksa ""."""
    if sys.getwindowsversion().build < 19041 or platform.machine() != "AMD64":
        return "Ek ekran 64 bit Windows 10 (2004) ya da daha yenisini ister."
    return ""


def calistir(adim):
    """"kur" / "kaldir". Dönüş: hata metni ya da ""."""
    return betik_calistir(os.path.join(KAYNAK, "ek_ekran.ps1"), adim)


def boyut(en, boy):
    """Telefonun ekranına göre monitörün boyu: yatay, kısa kenar KISA_KENAR, 8'in katı."""
    en, boy = max(en, boy), min(en, boy)
    if not 200 <= boy <= 8000 or en > boy * 4:
        raise ValueError("Ekran boyu geçersiz")
    return round(en * KISA_KENAR / boy / 8) * 8, KISA_KENAR


class _Aygit(ctypes.Structure):          # DISPLAY_DEVICEW
    _fields_ = [("cb", ctypes.c_ulong), ("ad", ctypes.c_wchar * 32), ("acik", ctypes.c_wchar * 128), ("bayrak", ctypes.c_ulong),
                ("kimlik", ctypes.c_wchar * 128), ("anahtar", ctypes.c_wchar * 128)]


class _Mod(ctypes.Structure):            # DEVMODEW
    _fields_ = [("ad", ctypes.c_wchar * 32), ("s1", ctypes.c_ushort), ("s2", ctypes.c_ushort), ("boy_bayt", ctypes.c_ushort),
                ("ek", ctypes.c_ushort), ("alanlar", ctypes.c_ulong), ("yer", ctypes.c_long * 2), ("yon", ctypes.c_ulong),
                ("sabit", ctypes.c_ulong), ("k", ctypes.c_short * 5), ("form", ctypes.c_wchar * 32), ("lp", ctypes.c_ushort),
                ("bit", ctypes.c_ulong), ("en", ctypes.c_ulong), ("boy", ctypes.c_ulong), ("bayrak", ctypes.c_ulong),
                ("hz", ctypes.c_ulong), ("son", ctypes.c_ulong * 8)]


class _Ekran(ctypes.Structure):          # MONITORINFOEXW
    _fields_ = [("cb", ctypes.c_ulong), ("yer", ctypes.c_long * 4), ("is_alani", ctypes.c_long * 4), ("bayrak", ctypes.c_ulong),
                ("ad", ctypes.c_wchar * 32)]


def _ekran_adi():
    """Sanal ekranın Windows'taki adı (\\\\.\\DISPLAYn); masaüstünde değilse ""."""
    i = 0
    while True:
        a = _Aygit(cb=ctypes.sizeof(_Aygit))
        if not U.EnumDisplayDevicesW(None, i, ctypes.byref(a), 0):
            return ""
        if a.bayrak & 1 and a.acik == SURUCU_ADI:
            return a.ad
        i += 1


def yer():
    """Sanal ekranın masaüstündeki yeri (sol, üst, sağ, alt); açık değilse None."""
    from ctypes import wintypes as W
    ad, cikti = _ekran_adi(), []
    if not ad:
        return None

    def bak(m, _dc, _r, _l):
        e = _Ekran(cb=ctypes.sizeof(_Ekran))
        if U.GetMonitorInfoW(W.HMONITOR(m), ctypes.byref(e)) and e.ad == ad:
            cikti.append(tuple(e.yer))
        return True
    tur = ctypes.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, ctypes.c_void_p, W.LPARAM)
    U.EnumDisplayMonitors(None, None, tur(bak), 0)
    return cikti[0] if cikti else None


def _aygit(eylem):
    """Sürücüyü açar / kapatır ("enable" / "disable"); yönetici ister."""
    with open(AYGIT, encoding="utf-8-sig") as f:
        kimlik = f.read().strip()
    c = subprocess.run(["pnputil", f"/{eylem}-device", kimlik], capture_output=True, stdin=subprocess.DEVNULL, timeout=30, creationflags=NO_WINDOW)
    if c.returncode:
        write_log(f"pnputil {eylem}: {c.returncode} {c.stdout!r}", "ek ekran")
    return c.returncode == 0


def ekrani_ac(en, boy):
    """Sanal monitörü bu boyda açar; hata metni ya da ""."""
    if not is_admin():
        return "Ek ekran için bilgisayardaki RGB Studio yönetici olarak açık olmalı"
    with open(os.path.join(KLASOR, "vdd_settings.xml"), "w", encoding="utf-8") as f:      # sürücü açılırken okur
        f.write(f"<?xml version='1.0' encoding='utf-8'?>\n<vdd_settings><monitors><count>1</count></monitors><gpu><friendlyname>default"
                f"</friendlyname></gpu><resolutions><resolution><width>{en}</width><height>{boy}</height><refresh_rate>60</refresh_rate>"
                "</resolution></resolutions></vdd_settings>")
    if yer():                                          # önceki yayından açık kalmış: yeni boyu okusun
        _aygit("disable")
    if not _aygit("enable"):
        return "Ek ekran açılamadı. Bilgisayarda Telefon > Ek ekran kartından kaldırıp yeniden kur."
    son = time.monotonic() + 12
    while not yer():
        if time.monotonic() > son:
            return "Windows ek ekranı açmadı"
        time.sleep(.1)
    m = _Mod(boy_bayt=ctypes.sizeof(_Mod))
    ad = _ekran_adi()
    if U.EnumDisplaySettingsW(ad, -1, ctypes.byref(m)) and (m.en, m.boy) != (en, boy):
        m.en, m.boy, m.hz, m.alanlar = en, boy, 60, 0x80000 | 0x100000 | 0x400000
        sonuc = U.ChangeDisplaySettingsExW(ad, ctypes.byref(m), None, 1, None)
        if sonuc:                                      # görüntü yine gelir, yalnızca oranı farklı olur
            write_log(f"Ek ekranın boyu ayarlanamadı: {sonuc}", "ek ekran")
    return ""


def ekrani_kapat():
    try:
        _aygit("disable")
    except (OSError, subprocess.TimeoutExpired) as e:
        write_log(f"Ek ekran kapatılamadı: {e!r}", "ek ekran")


def kareleri_oku(oku):
    """ekran_yayin'in çıktısından (oku(n) -> n bayt) sırayla (Annex B kare, anahtar kare mi); yarım kare verilmez."""
    while len(bas := oku(5)) == 5:
        n = int.from_bytes(bas[:4], "big")
        veri = oku(n)
        if len(veri) < n:
            return
        yield veri, bool(bas[4])


def _komut(kart, cikis, uzak=False):
    hz, bit = (30, 4_000_000) if uzak else (60, 12_000_000)      # ev dışında evin yükleme hızı dar
    return [sys.executable, "-B", "-c", KOD, APP_DIR, *map(str, (kart, cikis, hz, bit, hz * ANAHTAR_SN))]


class EkEkran:
    """Tek telefonluk yayın (`yayin` = adı); kesen(): o telefonun bağlantısını kapatır. Ekran yalnızca yayın sürerken açıktır."""

    def __init__(self):
        self._kilit = threading.Lock()
        self.yayin, self._kesen, self._surec = "", None, None
        self._bekleyen, self._uzak = 0, False
        self._yer = None                               # (an, kutu)

    def baslat(self):
        """Program yayın sırasında çöktüyse açık kalan ekranı kapatır; artık kullanılmayan FFmpeg'i (110 MB) siler."""
        with contextlib.suppress(OSError):
            os.remove(ESKI)
        if kurulu() and is_admin() and not self.yayin and yer():
            threading.Thread(target=ekrani_kapat, daemon=True).start()

    def ac(self, ad, kesen, en, boy, uzak=False):
        """Yayını `ad` telefonuna verir ve ekranı açar; hata metni ya da "". Sonunda `kapat(kesen)` çağrılmalı."""
        if not kurulu():
            return "Bilgisayarda ek ekran kurulu değil: Telefon > Ek ekran"
        en, boy = boyut(en, boy)
        if self.yayin == ad:                           # aynı telefon yeniden bağlandı: eski bağlantısı düşer
            self.durdur()
        with self._kilit:
            if self._kesen:
                return f'Şu an "{self.yayin}" ek ekran olarak kullanılıyor'
            self.yayin, self._kesen, self._bekleyen, self._uzak = ad, kesen, 0, uzak
        try:
            hata = ekrani_ac(en, boy)
        except (OSError, subprocess.TimeoutExpired) as e:
            write_log(f"Ek ekran: {e!r}", "ek ekran")
            hata = "Ek ekran açılamadı"
        self._yer = None
        if hata:
            self.kapat(kesen)
        return hata

    def kapat(self, kesen):
        """Ekranı kapatır, sonra yeri boşaltır: yeni bağlantı kapanmayı bekler."""
        if self._kesen is not kesen:
            return
        surec = self._surec
        if surec:
            surec.kill()
        ekrani_kapat()
        with self._kilit:
            self.yayin, self._kesen, self._surec, self._yer = "", None, None, None

    def kutu(self):
        """`yer()`; her parmak hareketinde bütün monitörler sayılmasın diye 1 sn saklanır."""
        an, sakli = time.monotonic(), self._yer
        if not sakli or not sakli[1] or an - sakli[0] > 1:
            sakli = self._yer = an, yer()
        return sakli[1]

    def kes(self):
        kesen = self._kesen
        if kesen:
            kesen()

    def durdur(self):
        """Yayını keser ve ekran kapanana kadar bekler (program kapanırken monitör açık kalmasın)."""
        self.kes()
        son = time.monotonic() + 15
        while self._kesen and time.monotonic() < son:
            time.sleep(.05)

    def onay(self):
        self._bekleyen -= 1

    def kareler(self, surer):
        """Yayın sürdükçe (surer()) kareler. Yakalama düşerse (izin ekranı, çözünürlük değişimi) ya da telefon geride kalırsa yeniden başlar."""
        kisa = 0
        while surer():
            basla, geride = time.monotonic(), False
            with contextlib.closing(self._yakala()) as yakalanan:
                for kare, _ana in yakalanan:
                    if not surer():
                        return
                    if geride := self._bekleyen > SINIR:
                        break
                    self._bekleyen += 1
                    yield kare
            if geride:                                 # sıradaki anahtar kareyi beklemek 10 sn sürebilir; yeni yakalama ~0,3 sn'de onunla başlar
                while surer() and self._bekleyen > 2:
                    time.sleep(.01)
                continue
            if not surer():
                return
            kisa = kisa + 1 if time.monotonic() - basla < 3 else 0
            if kisa > 20:
                raise OSError("Görüntü alınamıyor")
            time.sleep(.5)

    def _yakala(self):
        kutu = yer()
        if not kutu:
            return
        bul = EkranKopya()
        try:
            bul._cikis(kutu)
        except OSError:
            return
        finally:
            bul.kapat()
        s = self._surec = subprocess.Popen(_komut(*bul.no, self._uzak), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                           stderr=subprocess.PIPE, creationflags=NO_WINDOW)
        son = []
        hatalar = threading.Thread(target=lambda: son.extend(s.stderr.read().decode("utf-8", "replace").splitlines()[-4:]), daemon=True)
        hatalar.start()
        try:
            yield from kareleri_oku(s.stdout.read)
        finally:
            s.kill()
            s.wait()
            hatalar.join(2)
            s.stdout.close()
            if son:
                write_log("Ek ekran görüntüsü: " + " / ".join(son), "ek ekran")
