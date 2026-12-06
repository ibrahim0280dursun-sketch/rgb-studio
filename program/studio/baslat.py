"""Programın başlatılması: main (yönetici yetkisi, tek kopya, Tk), eski kopyaları kapatma.

Bağlı olduğu modüller: fan, ikon, kayit, sistem, uygulama
"""

import os
import sys
import time

try:
    import tkinter as tk
    from tkinter import ttk, colorchooser, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .fan import is_admin
from .kayit import APP_HOLDER, enable_crash_diagnostics
from .sistem import claim_single_instance, restart_as_admin
from .ikon import set_app_id
from .uygulama import App


def kill_other_instances():
    """Bu bilgisayarda açık olan diğer RGB Studio kopyalarını kapatır."""
    try:
        import psutil
        me = os.getpid()
        procs = []
        for pr in psutil.process_iter(["pid", "name", "cmdline"]):
            name = (pr.info.get("name") or "").lower()
            args = [str(x).lower() for x in (pr.info.get("cmdline") or [])]
            is_us = name.startswith(("python", "py.exe", "py")) and any(
                os.path.basename(x).startswith("rgb_studio") and x.endswith((".py", ".pyw")) for x in args)
            if pr.info["pid"] != me and is_us:
                try:
                    pr.terminate()
                    procs.append(pr)
                except Exception:
                    pass
        gone, alive = psutil.wait_procs(procs, timeout=5)
        for pr in alive:
            try:
                pr.kill()
            except Exception:
                pass
        return True
    except Exception:
        return False


def replace_old_version():
    """Devri bilmeyen eski bir sürüm (ör. v8) tepside açıksa sorup kapatır."""
    r = tk.Tk()
    r.withdraw()
    ok = messagebox.askyesno("RGB Studio", "RGB Studio'nun eski bir sürümü arka planda açık (saatin yanındaki mor "
                                           "simge).\n\nOnu kapatıp yeni sürümü açayım mı?")
    r.destroy()
    if not ok:
        return False
    return kill_other_instances()


def main():
    # 1) yönetici değilsek bir kez onay isteyip yönetici olarak yeniden aç
    if sys.platform == "win32" and not is_admin() and "--elevated" not in sys.argv:
        try:
            if restart_as_admin([a for a in sys.argv[1:] if a not in ("--elevated", "--restarted")]):
                return
        except Exception:
            pass          # onay verilmezse normal yetkiyle devam (fan kontrolü ve RAM çalışmayabilir)
    # 2) tek kopya: aynı sürüm açıksa onu öne getir; farklı sürüm açıksa o kapanır, bu açılır
    holder = APP_HOLDER
    post = lambda msg: holder["app"].uiq.put(("tray", msg)) if "app" in holder else None

    def alive():
        app = holder.get("app")
        return app is None or time.time() - getattr(app, "ui_beat", time.time()) < 20
    wait = 8.0 if ("--elevated" in sys.argv or "--restarted" in sys.argv) else 0.0
    got = claim_single_instance(lambda: post("show"), wait, on_replace=lambda: post("quit"), alive=alive)
    if got == "stuck":                       # eski kopya takılı kalmış (ör. arayüzü çökmüş): kapat, yerine geç
        kill_other_instances()
        got = claim_single_instance(lambda: post("show"), 10.0, on_replace=lambda: post("quit"), alive=alive)
    if got == "old" and replace_old_version():
        got = claim_single_instance(lambda: post("show"), 10.0, on_replace=lambda: post("quit"), alive=alive)
    if got is not True:
        return
    set_app_id()
    enable_crash_diagnostics(lambda: getattr(holder.get("app"), "ui_beat", None))
    root = tk.Tk()
    holder["app"] = App(root)
    root.mainloop()
