"""Ekolayzırın Windows'taki parçası: ses motoruna takılan eklenti (kaynağı ses-eklentisi/, derlenmişi dosyalar/ses_eklentisi/).
Sesi eklenti işler, RGB Studio kapalıyken de. Bu modül onu kurar, çıkışlara takar, kaldırır (`calistir`: ses_eklentisi.ps1,
yönetici izniyle), ayarını yazar (`yaz`), durumunu okur (`durum`) ve sesi bozarsa çıkarır (`izle`).

Bağlı olduğu modüller: ekolayzir, fan, kayit, ozellikler, sistem
"""

from collections import deque
import ctypes
import filecmp
import os
import re
import struct
import subprocess
import tempfile
import threading
import time
import uuid

from . import ozellikler
from .ekolayzir import DUZ, filtre
from .fan import is_admin
from .kayit import gunluk, write_log
from .sistem import NO_WINDOW

KAYNAK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ses_eklentisi")
DLL = os.path.join(os.environ.get("ProgramFiles", ""), "RGB Studio Ses", "eklenti.dll")
VERI = os.path.join(os.environ.get("ProgramData", ""), "RGB Studio Ses")
KOK = None                  # testler: HKLM\SOFTWARE yerine HKCU'daki bu anahtar; dosyalara ve ses hizmetine dokunulmaz
CLSID = "{b6c1f0a2-5d3e-4c77-9a41-7e2d8f3b1c60}"
FX = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d}"
IMZA, EN_COK = 0x31455352, 16       # eklenti.h: AYAR_IMZA, Ayar.cikislar
COKME, COKME_ARASI = 4, 60          # ses motoru bu kadar sn içinde bu kadar kez yeni süreçle açıldıysa çöküyordur
_is, _yazma = threading.Lock(), threading.Lock()


def _anahtar(yol):
    import winreg
    return winreg.OpenKey(winreg.HKEY_CURRENT_USER if KOK else winreg.HKEY_LOCAL_MACHINE, (KOK or "SOFTWARE") + "\\" + yol,
                          0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY)


def _var(yol):
    try:
        _anahtar(yol).Close()
        return True
    except OSError:
        return False


def _guid(dev):
    """Ses çıkışı kimliğinin ("{0.0.0.00000000}.{…}") sonundaki GUID."""
    return dev.rsplit(".", 1)[-1]


def kurulu():
    return _var("RGB Studio Ses")


def takili(dev):
    import winreg
    try:
        with _anahtar(rf"Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render\{_guid(dev)}\FxProperties") as k:
            for no in (7, 15):
                try:
                    v = winreg.QueryValueEx(k, f"{FX},{no}")[0]
                except OSError:
                    continue
                if CLSID in [str(x).lower() for x in (v if isinstance(v, list) else [v])]:
                    return True
    except OSError:
        pass
    return False


def sayaclar():
    """Eklentinin durum dosyasındaki sayılar; okunamazsa None."""
    try:
        with open(os.path.join(VERI, "durum.bin"), "rb") as f:
            v = struct.unpack("<14i", f.read(56))
    except (OSError, struct.error):
        return None
    return {"surec": v[0], "son": v[9], "kapali": bool(v[11])}


def isliyor():
    """Eklentiden son 5 saniyede ses geçti mi."""
    d = sayaclar()
    return bool(d and d["surec"]) and (ctypes.windll.kernel32.GetTickCount() - d["son"]) & 0xFFFFFFFF < 5000


def durum(dev):
    """"yok" / "bekliyor" (bilgisayar yeniden başlamalı) / "kapandi" (ses motorunu çökertti) / "takisiz" (bu çıkışta değil) /
    "eski" (programla gelen eklenti daha yeni) / "takili"."""
    if not kurulu():
        return "yok"
    if _var(r"RGB Studio Ses\Bekliyor"):
        return "bekliyor"
    if (sayaclar() or {}).get("kapali"):
        return "kapandi"
    if not dev or not takili(dev):
        return "takisiz"
    try:
        return "takili" if filecmp.cmp(os.path.join(KAYNAK, "eklenti.dll"), DLL) else "eski"
    except OSError:
        return "takili" if KOK else "eski"          # dosya silinmiş: yenileme geri koyar


def yaz(s, once=None):
    """Bütün çıkışların ekolayzır ayarını (s["eq"]) eklentinin okuduğu dosyaya yazar (kurallar: ses-eklentisi/eklenti.h). once: sığmazsa kalması
    gereken çıkış. Dönüş: hata metni ya da ""; eklenti kurulu değilse bir şey yapmaz."""
    with _yazma:                # hazırlık da içeride: çakışan iki yazımdan eski olan sona kalmasın
        eq, kayit, ara, guc, suz = s["eq"], [], [], [], []
        cihaz, acik = {**eq["cihaz"], **{d: DUZ for d in eq["guc"] if d not in eq["cihaz"]}}, eq["acik"] and ozellikler.acik(s, "ses")
        for dev in sorted(cihaz, key=lambda d: d != once):
            g = eq["guc"].get(dev, 0)
            try:            # bantların kendisi ve ara bantlar yalnızca yenilenmemiş eklenti için: ona ses eskisi gibi gelsin
                kayit.append(uuid.UUID(_guid(dev)).bytes_le + struct.pack("<10f2i", *cihaz[dev][::2], g >= 0, acik))
            except ValueError:                      # ses çıkışı kimliği değil
                continue
            ara.append(struct.pack("<9f", *cihaz[dev][1::2]))
            guc.append(struct.pack("<f", g))
            suz.append(struct.pack("<19f", *filtre(tuple(cihaz[dev]))))
        kayit = kayit[:EN_COK]
        dizi = lambda v, boy: b"".join(v[:EN_COK]).ljust(EN_COK * boy, b"\0")
        try:
            with open(os.path.join(VERI, "ayar.bin"), "r+b", buffering=0) as f:
                sira = (struct.unpack("<4xI", f.read(8))[0] | 1) & 0xFFFFFFFF       # tek: yazılıyor
                for yer, veri in ((4, struct.pack("<I", sira)), (0, struct.pack("<I", IMZA)), (8, struct.pack("<2i", len(kayit), 1) + dizi(kayit, 64) + dizi(ara, 36) + struct.pack("<i", 1) + dizi(guc, 4) + dizi(suz, 76)),
                                  (4, struct.pack("<I", (sira + 1) & 0xFFFFFFFF))):
                    f.seek(yer)
                    f.write(veri)
        except FileNotFoundError:
            return "Ekolayzırın ayar dosyası silinmiş, eklentiyi kaldırıp yeniden kur" if kurulu() and not KOK else ""
        except (OSError, struct.error) as e:
            return f"Ekolayzır ayarı yazılamadı: {e}"
    return ""


def betik_calistir(betik, adim, ek=(), yonetici=True):
    """Yanındaki dosyalarla çalışan PowerShell betiğini (-Adim, -Sonuc) yönetici izniyle çalıştırır (yönetici değilsek Windows sorar),
    bitene kadar bekler. Dönüş: hata metni ya da ""."""
    klasor = tempfile.mkdtemp(prefix="rgb_betik_")
    sonuc = os.path.join(klasor, "sonuc.txt")
    open(sonuc, "w").close()        # baştan biz açarız: yöneticinin açtığı dosyayı yönetici olmayan RGB Studio okuyamaz
    arg = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", betik, "-Adim", adim, "-Sonuc", sonuc, *ek]
    dogrudan = not yonetici or is_admin()
    if dogrudan:
        komut = ["powershell", *arg]
    else:
        satir = re.sub("(['‘’‚‛])", r"\1\1", subprocess.list2cmdline(arg))      # PowerShell kıvrık kesme işaretini de tırnak sayar
        komut = ["powershell", "-NoProfile", "-Command", f"Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '{satir}'"]
    try:
        subprocess.run(komut, capture_output=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=300)
        with open(sonuc, encoding="utf-8") as f:
            hata = f.read().strip()
        if not hata:                # betik hiç çalışmadı
            hata = "İşlem başlatılamadı" if dogrudan else "Yönetici izni verilmedi"
        hata = "" if hata == "tamam" else hata
    except (OSError, subprocess.TimeoutExpired) as e:
        hata = f"İşlem tamamlanamadı: {e}"
    finally:
        for sil, yol in ((os.remove, sonuc), (os.rmdir, klasor)):
            try:
                sil(yol)
            except OSError:
                pass
    gunluk(f"{os.path.basename(betik)}: {adim}: {hata or 'tamam'}")
    return hata


def calistir(adim, cikislar=()):
    """ses_eklentisi.ps1'i çalıştırır. Dönüş: hata metni ya da ""."""
    with _is:
        return betik_calistir(os.path.join(KAYNAK, "ses_eklentisi.ps1"), adim,
                              [*(["-Cikis", ",".join(map(_guid, cikislar))] if cikislar else []), *(["-Kok", KOK] if KOK else [])], yonetici=not KOK)


def engel():
    """Bu bilgisayarda eklenti neden kurulamaz; engel yoksa ""."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\CI\Policy") as k:
            if winreg.QueryValueEx(k, "VerifiedAndReputablePolicyState")[0] == 1:
                return "Windows'ta Akıllı Uygulama Denetimi açık: imzasız eklentiyi yüklemez, ekolayzır bu bilgisayarda çalışmaz."
    except OSError:
        pass
    return ""


class Bekci:
    """Eklenti kendini kapattıysa ya da ses motoru art arda çöküyorsa eklentiyi bütün çıkışlardan çıkarır."""

    def __init__(self):
        self.surecler, self.denendi = deque(), False

    def bak(self, simdi):
        """Dönüş: eklenti şimdi çıkarıldı mı."""
        if not kurulu() or _var(r"RGB Studio Ses\Bekliyor"):
            return False
        d = sayaclar()
        if not d:
            return False
        if not self.surecler or self.surecler[-1][1] != d["surec"]:
            self.surecler.append((simdi, d["surec"]))
        while len(self.surecler) > 1 and simdi - self.surecler[0][0] > COKME_ARASI:
            self.surecler.popleft()
        if not d["kapali"]:
            if len(self.surecler) <= COKME:
                self.denendi = False
                return False
        elif not _takilan_var():
            return False
        if self.denendi or not is_admin():          # yönetici değilsek Windows durup dururken izin sormasın; eklenti sesi zaten olduğu gibi geçirir
            return False
        self.denendi = True
        self.surecler.clear()
        hata = calistir("cikar")
        write_log("Ses motoru art arda çöktü, ekolayzır eklentisi çıkarıldı" + (f" ({hata})" if hata else ""), "ekolayzır")
        return True


def _takilan_var():
    import winreg
    try:
        with _anahtar(r"Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render") as k:
            return any(takili(winreg.EnumKey(k, i)) for i in range(winreg.QueryInfoKey(k)[0]))
    except OSError:
        return False


def izle(calisiyor, bildir):
    """Bekçinin iş parçacığı. calisiyor(): program açık mı; bildir(): eklenti çıkarılınca çağrılır."""
    bekci, son = Bekci(), ""
    while calisiyor():
        try:
            if bekci.bak(time.monotonic()):
                bildir()
        except Exception as e:
            if repr(e) != son:                      # aynı hata üç saniyede bir yazılmasın
                son = repr(e)
                write_log(son, "ekolayzır")
        time.sleep(3)
