"""Programın başlatılması: main (yönetici yetkisi, tek kopya, sonra _run: App + pencere), eski kopyaları kapatma.
Program penceresi HTML'dir; tkinter burada yalnızca pencere açılamadan önceki soru / hata kutuları için.

Bağlı olduğu modüller: fan, ikon, kayit, pencere, sistem, uygulama
"""

import os
import sys
import time

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # sadece efekt testleri için
    tk = None

from . import guncelleme
from .fan import is_admin
from .kayit import APP_HOLDER, enable_crash_diagnostics, write_log
from .sistem import claim_single_instance, missing_packages, pip_install, relaunch, restart_as_admin
from .ikon import set_app_id
from .uygulama import App
from . import pencere


def _kutu(tur, yazi):
    """messagebox sorusu / bildirimi (tur: messagebox.askyesno, showerror...)."""
    r = tk.Tk()
    r.withdraw()
    try:
        return tur("RGB Studio", yazi, parent=r)
    finally:
        r.destroy()


def _paket_kur():
    """pywebview yoksa (13.0 öncesi kurulum, güncelleme zip'i paket kurmaz) sorup kurar. True: pencere açılabilir."""
    if "pywebview" not in missing_packages():
        return True
    if _kutu(messagebox.askyesno, "Program penceresi için gereken pywebview paketi eksik.\n\nŞimdi kurulsun mu? İnternet "
                                  "gerekir, bir iki dakika sürebilir; bitince program kendiliğinden açılır."):
        ok, cikti = pip_install(["pywebview"])
        if ok:
            relaunch(["--restarted"])
        else:
            write_log(cikti, "paket kurulumu")
            _kutu(messagebox.showerror, "Paket kurulamadı. İnternet bağlantını denetleyip programı yeniden aç ya da "
                                        "Kurulum.bat dosyasını çalıştır.\n\n" + cikti[-400:])
    return False


def _run(holder):
    """Programı ve penceresini açar; pencere kapanana kadar döner."""
    if not _paket_kur():
        return
    app = holder["app"] = App()
    try:
        app._start_background()
        pencere.run(app)
    except Exception as e:
        import traceback
        write_log(traceback.format_exc(), "arayüz")
        app._quit()                    # ayarı yazar, motoru / fanı / tepsiyi durdurur
        _kutu(messagebox.showerror, f"Program penceresi açılamadı: {e}\n\nBilgisayarda Microsoft Edge WebView2 Runtime kurulu "
                                    "olmalı (microsoft.com'dan ücretsiz indirilir). Ayrıntı loglar klasöründe.")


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
    if not _kutu(messagebox.askyesno, "RGB Studio'nun eski bir sürümü arka planda açık (saatin yanındaki mor simge).\n\n"
                                      "Onu kapatıp yeni sürümü açayım mı?"):
        return False
    return kill_other_instances()


def main():
    guncelleme.migrate_old_layout()          # 13.3 öncesi düzenden kalan ayarlar / loglar / runtime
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
    _run(holder)
