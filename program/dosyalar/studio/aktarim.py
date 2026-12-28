"""Telefon ile bilgisayar arasında pano ve dosya: panonun yazısı, telefondan gelen dosyayı yazma, bilgisayarda seçilen dosyayı verme.
İzin ve eşleşme denetimi çağıranlardadır (telefon._Istek `/dosya` ve `/indir/`, KopruTelefon._aktarim_izni).

Bağlı olduğu modüller: yok (Windows'un panosu ctypes ile)
"""

import ctypes
import os
import re
import secrets
import shutil
import threading
import time
import unicodedata
import uuid

SINIR = 2 * 10 ** 9                # evde bir dosya
UZAK_SINIR = 90 * 10 ** 6        # tünelde; Cloudflare'in belgesi 100 MB der (28.12.2026'da ölçüldü: hesapsız tünelde 120 MB da geçti, güvenilmez)
PANO_SINIR = 30000               # karakter; isteğin gövdesi telefon.GOVDE_SINIR'ı aşmasın
PARCA = 1 << 18
BILET_SN = 120                   # indirme bu sürede başlatılmalı; başlayan indirme sürer
_YASAK_AD = re.compile(r"(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(COM|LPT)[0-9¹²³])\s*(\.|$)", re.I)


def temiz_ad(ad):
    """Telefonun yolladığı ad: klasörsüz, Windows'ta güvenle açılabilen bir dosya adı."""
    ad = re.split(r"[\\/]", unicodedata.normalize("NFC", ad))[-1]
    ad = "".join(h for h in ad if unicodedata.category(h)[0] != "C")      # yazı yönünü çeviren karakter uzantıyı saklar (foto‹›gpj.exe)
    kok, uzanti = os.path.splitext(re.sub(r'[<>:"|?*]', "_", ad).strip(" ."))
    ad = (kok[:60].rstrip(" .") + uzanti[:10]).rstrip(" .")
    return "_" + ad if _YASAK_AD.match(ad) else ad or "dosya"


def klasor():
    """İndirilenler (kullanıcı taşımış olabilir) içindeki RGB Studio."""
    yol, kim = ctypes.c_wchar_p(), (ctypes.c_byte * 16)(*uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le)      # FOLDERID_Downloads
    kabuk = ctypes.WinDLL("shell32")
    try:
        ana = yol.value if kabuk.SHGetKnownFolderPath(kim, 0, None, ctypes.byref(yol)) == 0 else os.path.join(os.path.expanduser("~"), "Downloads")
    finally:
        ctypes.WinDLL("ole32").CoTaskMemFree(yol)
    return os.path.join(ana, "RGB Studio")


def yer_var(boy):
    os.makedirs(klasor(), exist_ok=True)
    return shutil.disk_usage(klasor()).free > boy + (100 << 20)      # disk tamamen dolmasın


def yaz(ad, boy, oku, izin):
    """oku(n)'dan gelen boy baytı klasöre yazar; dönüş: verilen ad. Yarım kalırsa dosya silinir. izin(): her parçada, vazgeçirecekse hata verir."""
    kl, ad = klasor(), temiz_ad(ad)
    os.makedirs(kl, exist_ok=True)
    gecici = os.path.join(kl, secrets.token_hex(8) + ".parca")
    try:
        with open(gecici, "xb") as f:
            while boy:
                ham = oku(min(PARCA, boy))
                if not ham:
                    raise ConnectionError("Dosya yarım kaldı")
                izin()
                f.write(ham)
                boy -= len(ham)
        kok, uzanti = os.path.splitext(ad)
        n = 1
        while True:
            try:
                os.rename(gecici, os.path.join(kl, ad))      # Windows'ta var olanın üstüne yazmaz, hata verir
                return ad
            except FileExistsError:
                n += 1
                ad = f"{kok} ({n}){uzanti}"
    finally:
        if os.path.exists(gecici):
            os.remove(gecici)


class Aktarim:
    """Bilgisayarda seçilip telefona verilen dosyalar ve indirme adresleri. Yalnızca bellekte."""

    def __init__(self):
        self._verilen = {}            # kimlik -> yol
        self._biletler = {}           # bilet -> (kimlik, telefonun adı, bitiş)
        self._kilit = threading.Lock()

    def ver(self, yol):
        if not os.path.isfile(yol):
            raise ValueError("Dosya bulunamadı")
        if os.path.getsize(yol) > SINIR:
            raise ValueError("Dosya çok büyük: en çok 2 GB")
        with self._kilit:
            if yol not in self._verilen.values():
                self._verilen[secrets.token_hex(8)] = yol

    def birak(self, kimlik):
        with self._kilit:
            self._verilen.pop(kimlik, None)

    def liste(self):
        with self._kilit:
            verilen = list(self._verilen.items())
        return [{"id": k, "ad": os.path.basename(y), "boy": os.path.getsize(y)} for k, y in verilen if os.path.isfile(y)]

    def bilet(self, kimlik, telefon):
        """Telefonun tarayıcısı anahtar başlığı yollayamaz: süreli, tahmin edilemez indirme adresi."""
        with self._kilit:
            if not isinstance(kimlik, str) or kimlik not in self._verilen:
                raise ValueError("Dosya artık verilmiyor")
            simdi, bilet = time.time(), secrets.token_urlsafe(24)
            self._biletler = {b: v for b, v in self._biletler.items() if v[2] > simdi}
            self._biletler[bilet] = kimlik, telefon, simdi + BILET_SN
        return "/indir/" + bilet

    def biletin(self, bilet):
        """(dosyanın yolu, telefonun adı); geçersizse (None, "")."""
        with self._kilit:
            kimlik, telefon, bitis = self._biletler.get(bilet, ("", "", 0))
            return (self._verilen.get(kimlik), telefon) if bitis > time.time() else (None, "")


# ---- Windows panosu ----
def _pano(is_):
    """Panoyu açar, is_(user32, kernel32)'yi çağırır, kapatır. Kendi penceresiyle açılır: sahipsiz panoya yazı konamaz."""
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")      # ayrı kopya: başkasının argtypes ayarıyla karışmasın
    ptr = ctypes.c_void_p
    for f, donus, alan in ((u.CreateWindowExW, ptr, (ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, *(ctypes.c_int,) * 4, ptr, ptr, ptr, ptr)),
                           (u.DestroyWindow, ctypes.c_int, (ptr,)), (u.OpenClipboard, ctypes.c_int, (ptr,)),
                           (u.GetClipboardData, ptr, (ctypes.c_uint,)), (u.SetClipboardData, ptr, (ctypes.c_uint, ptr)),
                           (k.GlobalAlloc, ptr, (ctypes.c_uint, ctypes.c_size_t)), (k.GlobalFree, ptr, (ptr,)),
                           (k.GlobalLock, ptr, (ptr,)), (k.GlobalUnlock, ctypes.c_int, (ptr,)), (k.GlobalSize, ctypes.c_size_t, (ptr,))):
        f.restype, f.argtypes = donus, alan
    pencere = u.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, ptr(-3), None, None, None)      # HWND_MESSAGE: görünmez
    try:
        for _ in range(20):                    # başka program açık tutuyor olabilir
            if u.OpenClipboard(pencere):
                break
            time.sleep(.02)
        else:
            raise OSError("Pano başka bir programda açık, yeniden dene")
        try:
            return is_(u, k)
        finally:
            u.CloseClipboard()
    finally:
        u.DestroyWindow(pencere)


def pano_oku():
    """Panodaki yazı; yazı yoksa ""."""
    def oku(u, k):
        h = u.GetClipboardData(13)             # CF_UNICODETEXT
        p = h and k.GlobalLock(h)
        if not p:
            return ""
        try:
            return ctypes.string_at(p, k.GlobalSize(h) & ~1).decode("utf-16-le", "replace").split("\0", 1)[0]
        finally:
            k.GlobalUnlock(h)
    return _pano(oku).replace("\r\n", "\n")


def pano_yaz(yazi):
    ham = re.sub(r"\r?\n", "\r\n", yazi).encode("utf-16-le", "replace") + b"\0\0"

    def koy(u, k):
        h = k.GlobalAlloc(2, len(ham))         # GMEM_MOVEABLE
        if not h:
            raise OSError("Pano için bellek ayrılamadı")
        ctypes.memmove(k.GlobalLock(h), ham, len(ham))
        k.GlobalUnlock(h)
        u.EmptyClipboard()
        if not u.SetClipboardData(13, h):      # olursa bellek Windows'undur
            k.GlobalFree(h)
            raise OSError("Panoya yazılamadı")
    _pano(koy)
