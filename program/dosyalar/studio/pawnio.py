"""PawnIO sürücüsü: RAM ışıkları, bazı anakart ışıkları ve anakartın fan çipi için gerekir. Kurulum.bat kurmaz; program ilk
açılışta, RAM değişince (Kopru.pawnio_sor) ya da Özellikler / Fan sayfasındaki düğmeyle, onay alarak kurar.

Bağlı olduğu modüller: kayit, sistem
"""

import json
import os
import shutil
import subprocess

from .kayit import gunluk
from .sistem import NO_WINDOW

PAKET, SAYFA = "namazso.PawnIO", "https://pawnio.eu/"
YENIDEN_BITSIN, YENIDEN_BASLASIN = 0x8A150109, 0x8A15010A      # winget: kuruldu ama / kurmadan önce yeniden başlatma gerekli


def kurulu():
    """PawnIO sürücüsü Windows'a hizmet olarak kaydolur."""
    try:
        import winreg
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\PawnIO"))
        return True
    except (ImportError, OSError):
        return os.path.isdir(os.path.join(os.environ.get("ProgramFiles", ""), "PawnIO"))


def _calistir(komut, sure):
    try:
        return subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=sure,
                              stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(komut, 1, "", str(e))


def ram_modeli():
    """Takılı RAM'ler (üretici + parça no), sıralı; okunamadıysa None. Işıklı olup olmadıkları buradan anlaşılmaz."""
    c = _calistir(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                   "@(Get-CimInstance Win32_PhysicalMemory | % { ($_.Manufacturer+' '+$_.PartNumber).Trim() }) | ConvertTo-Json -Compress"], 15)
    try:
        v = json.loads(c.stdout) if c.returncode == 0 else None
    except ValueError:
        return None
    v = [v] if isinstance(v, str) else v
    return sorted(map(str, v)) or None if isinstance(v, list) else None


def kur():
    """winget ile kurar. Dönüş: {"kuruldu", "yeniden" (bilgisayar yeniden başlamalı), "hata"}."""
    if not shutil.which("winget"):
        return {"kuruldu": False, "yeniden": False, "hata": "Windows'un kurulum aracı (winget) bulunamadı. PawnIO'yu kendi sayfasından indirip kurabilirsin."}
    c = _calistir(["winget", "install", "-e", "--id", PAKET, "--silent", "--accept-package-agreements",
                   "--accept-source-agreements", "--disable-interactivity"], 600)
    kod = c.returncode & 0xFFFFFFFF
    if kurulu():
        try:
            from kurulum import record      # Kaldir.bat yalnızca bizim kurduğumuzu kaldırmayı önerir
            record("winget", [PAKET])
        except OSError as e:                # kurulum yine başarılı; yalnızca Kaldir.bat önermez
            gunluk(f"PawnIO kurulum kaydı yazılamadı: {e}")
        return {"kuruldu": True, "yeniden": kod == YENIDEN_BITSIN, "hata": ""}
    return {"kuruldu": False, "yeniden": False, "hata": "Önce bilgisayarı yeniden başlat, sonra tekrar dene." if kod == YENIDEN_BASLASIN
            else f"PawnIO kurulamadı (winget kodu {kod:#x}). İnternet bağlantını denetle ya da kendi sayfasından indirip kur."}
