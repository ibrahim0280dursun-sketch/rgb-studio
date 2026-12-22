"""Uygulama ikonu (gömülü ICON_B64), tepsi ikonu ve masaüstü kısayolu.

Bağlı olduğu modüller: ayarlar, kayit, sistem
"""

import base64
import io
import os
import subprocess
import sys
import threading
import time

from .ayarlar import APP_DIR
from .kayit import gunluk
from .sistem import app_launcher, ensure_launcher_exe, MAIN_SCRIPT, NO_WINDOW


# ----------------------------------------------------------------------------
# Uygulama ikonu ve masaüstü kısayolu
# ----------------------------------------------------------------------------

ICON_B64 = (
    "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"
    "CC"
)
ICON_ICO = os.path.join(APP_DIR, "rgb_studio.ico")
APP_ID = "RGBStudio.App"


def set_app_id():
    """Görev çubuğunda Python simgesi yerine RGB Studio ikonu görünsün."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def load_icon_image(custom=""):
    """Tepsi için PIL resmi: özel ikon > rgb_studio.ico > gömülü ikon."""
    from PIL import Image
    for path in (custom, ICON_ICO):
        if path and os.path.isfile(path):
            try:
                return Image.open(path).convert("RGBA")
            except Exception:
                pass
    return Image.open(io.BytesIO(base64.b64decode(ICON_B64))).convert("RGBA")


def icon_for_shortcut(custom=""):
    """Kısayol için .ico yolu (gerekirse PNG'den üretir)."""
    if custom.lower().endswith(".ico") and os.path.isfile(custom):
        return custom
    target = os.path.join(APP_DIR, "rgb_studio_custom.ico") if custom else ICON_ICO
    if custom or not os.path.isfile(ICON_ICO):
        try:
            img = load_icon_image(custom)
            img.save(target, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        except Exception:
            return ""
    return target


def create_shortcut(icon=""):
    """Masaüstüne 'RGB Studio' kısayolu (tıklayınca konsolsuz açılır)."""
    q = lambda p: str(p).replace("'", "''")
    script = MAIN_SCRIPT
    exe = ensure_launcher_exe()           # ana klasördeki RGB Studio.exe (varsa kısayol ona gider)
    ps = ("$d=[Environment]::GetFolderPath('Desktop');"
          "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'RGB Studio.lnk'));" +
          (f"$s.TargetPath='{q(exe)}';$s.Arguments='';" if exe else
           f"$s.TargetPath='{q(app_launcher())}';$s.Arguments='\"{q(script)}\"';") +
          f"$s.WorkingDirectory='{q(APP_DIR)}';$s.IconLocation='{q(icon or ICON_ICO)}';$s.Save()")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                       capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def tepsiyi_goster(icon, suruyor, ara=2.0):
    """Tepsi simgesini gösterir ve gerçekten eklenene kadar dener (pystray'in kurulum iş parçacığında çalışır).
    Windows açılırken görev çubuğu meşgulse Shell_NotifyIcon başarısız olur; pystray bunu yok sayar, program da gizli
    açıldığı için hiç başlamamış gibi görünürdü (14.0)."""
    from pystray._util import win32
    son = [True]

    def sonuc(r, _f, _a):
        son[0] = bool(r)
        return r
    win32.Shell_NotifyIcon.errcheck = sonuc

    def dene():
        n = 0
        while not son[0] and suruyor():
            n += 1
            time.sleep(ara)
            icon._show()
            if not son[0]:               # önceki deneme zaman aşımına uğrayıp yine de eklemişse ikinci ekleme reddedilir
                icon._update_title()
        if n:
            gunluk(f"tepsi simgesi {n} denemeden sonra eklendi" if son[0] else "tepsi simgesi eklenemedi")

    def cubuk_yenilendi(_w, _l):         # Gezgin yeniden başladı
        icon._show()
        threading.Thread(target=dene, daemon=True).start()
    icon._message_handlers[win32.WM_TASKBARCREATED] = cubuk_yenilendi
    icon._message_handlers[0x0011] = lambda _w, _l: 1       # WM_QUERYENDSESSION: pystray'in 0 yanıtı Windows'un kapanmasını durduruyordu
    icon.visible = True
    dene()
