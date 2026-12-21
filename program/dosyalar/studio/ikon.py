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
