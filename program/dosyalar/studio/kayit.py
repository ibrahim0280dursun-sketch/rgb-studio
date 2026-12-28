"""Hata kayıtları (loglar/), çökme ve donma kaydı (enable_crash_diagnostics) ve kapanış (shutdown_process).

Bağlı olduğu modüller: ayarlar, fan
"""

import os
import sys
import threading
import time
import traceback

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import APP_DIR, APP_VERSION
from .fan import FAN


_CRASH_FILE = {}


def enable_crash_diagnostics(get_beat):
    """Program log yazamadan kapanırsa ya da donarsa bile iz kalsın:
    - faulthandler: Tk / Python iç çökmesinde bütün iş parçacıklarının yığınını dosyaya yazar
    - donma bekçisi: arayüz 10 sn cevap vermezse ana iş parçacığının o anki yerini yazar
    - iş parçacığı hataları (motor vb.) da kaydedilir"""
    try:
        import faulthandler
        os.makedirs(LOG_DIR, exist_ok=True)
        for old in os.listdir(LOG_DIR):            # önceki çalıştırmalardan kalan boş çökme dosyaları
            if old.startswith("cokme_"):
                p_ = os.path.join(LOG_DIR, old)
                try:
                    with open(p_, encoding="utf-8", errors="ignore") as fh:
                        if len(fh.read().strip().splitlines()) <= 1:
                            fh.close()
                            os.remove(p_)
                except OSError:
                    pass
        path = os.path.join(LOG_DIR, time.strftime("cokme_%Y-%m-%d_%H-%M-%S.log"))
        f = open(path, "w", encoding="utf-8")
        f.write(f"RGB Studio {APP_VERSION} - bu dosya sadece program aniden kapanırsa dolar\n")
        f.flush()
        faulthandler.enable(file=f, all_threads=True)
        _CRASH_FILE.update(path=path, file=f, size=f.tell())
    except Exception:
        pass

    def thread_hook(args):
        try:
            write_log("".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
                      f"iş parçacığı: {getattr(args.thread, 'name', '?')}")
        except Exception:
            pass
    threading.excepthook = thread_hook

    def watch():
        main_id = threading.main_thread().ident
        reported = False
        while True:
            time.sleep(2.0)
            beat = get_beat()
            if beat is None:
                continue
            stuck = time.time() - beat
            if stuck > 10 and not reported:
                reported = True
                frame = sys._current_frames().get(main_id)
                stack = "".join(traceback.format_stack(frame)) if frame else "(yığın alınamadı)"
                try:
                    write_log(f"Arayüz {stuck:.0f} sn'dir cevap vermiyor. Ana iş parçacığı şu anda burada:\n{stack}",
                              "donma")
                except Exception:
                    pass
            elif stuck < 3:
                reported = False
    threading.Thread(target=watch, daemon=True, name="donma-bekcisi").start()


def shutdown_process():
    """Program hangi yoldan biterse bitsin: fanları BIOS'a ver, tepsi simgesini kaldır, işlemi sonlandır.
    (Önceden arayüz çökünce tepsi simgesi işlemi açık tutuyor, yeni sürüm açılamıyordu.)"""
    try:
        FAN.stop(wait=2.0)
    except BaseException:
        pass
    try:                                   # düzgün kapandı: boş kalan çökme dosyasını sil
        import faulthandler
        faulthandler.disable()
        f = _CRASH_FILE.get("file")
        if f is not None:
            f.close()
            if os.path.getsize(_CRASH_FILE["path"]) <= _CRASH_FILE.get("size", 0):
                os.remove(_CRASH_FILE["path"])
    except BaseException:
        pass
    app = APP_HOLDER.get("app")
    if app is not None and getattr(app, "tray", None) is not None:
        try:
            app.tray.stop()
        except BaseException:
            pass


def _force_exit_later(delay):
    time.sleep(delay)
    shutdown_process()
    os._exit(0)


APP_HOLDER = {}

LOG_DIR = os.path.join(APP_DIR, "loglar")
_LOG_FILE = {}


_YAZ_KILIT = threading.Lock()


def write_log(text, where=""):
    """Hataları 'loglar' klasörüne yazar. Her çalıştırmanın ilk hatası yeni bir dosya açar:
    loglar/hata_2026-12-05_22-16-35.log  (aynı çalıştırmadaki sonraki hatalar aynı dosyaya eklenir)."""
    with _YAZ_KILIT:            # Windows'ta "a" önce sona gider, sonra yazar: aynı anda yazan iki iş parçacığı birbirini eziyordu
        os.makedirs(LOG_DIR, exist_ok=True)
        path = _LOG_FILE.get("path")
        if not path:
            path = os.path.join(LOG_DIR, time.strftime("hata_%Y-%m-%d_%H-%M-%S.log"))
            _LOG_FILE["path"] = path
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')}  sürüm {APP_VERSION}"
                    f"{'  (' + where + ')' if where else ''} =====\n{text}\n")
    return path


_GORULEN, _GORULEN_KILIT = set(), threading.Lock()


def bir_kez(anahtar, where):
    """except içinden çağrılır: yakalanan hatayı aynı anahtar için yalnızca ilk görüşte günlüğe yazar (motor her karede çağırabilir).
    Günlük yazılamazsa hata vermez: çağıran döngü durmamalı."""
    if anahtar in _GORULEN:
        return
    with _GORULEN_KILIT:
        if anahtar in _GORULEN:
            return
        _GORULEN.add(anahtar)
    try:
        write_log(traceback.format_exc(), where)
    except Exception:
        pass


def gunluk(yazi):
    """Programın ne zaman, neden açılıp kapandığı: loglar/calisma.log (son 200 satır)."""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        yol = os.path.join(LOG_DIR, "calisma.log")
        eski = []
        if os.path.isfile(yol):
            with open(yol, encoding="utf-8", errors="replace") as f:
                eski = f.readlines()[-199:]
        with open(yol, "w", encoding="utf-8") as f:
            f.writelines([*eski, f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {APP_VERSION}  {yazi}\n"])
    except OSError:
        pass


def report_crash(exc_text):
    try:
        path = write_log(exc_text)
    except OSError:
        path = "(yazılamadı)"
    try:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("RGB Studio", "Program bir hatayla karşılaştı.\n\nAyrıntılar şu dosyaya yazıldı:\n"
                             f"{path}\n\nBu dosyayı programı sana veren kişiye gönderirsen düzeltilebilir.\n\n{exc_text[-600:]}")
        r.destroy()
    except Exception:
        pass
