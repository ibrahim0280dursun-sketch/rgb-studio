"""Sistem otomasyonu: eksik paketler, OpenRGB'yi bulma/başlatma/durdurma, çakışan ışık programları,
Windows açılışında başlatma, yönetici olarak yeniden açma ve tek kopya kilidi (claim_single_instance).

Bağlı olduğu modüller: ayarlar, kayit
"""

import importlib.util
import os
import socket
import subprocess
import sys
import threading
import time

from .ayarlar import APP_DIR, APP_VERSION, tr_key
from .kayit import _force_exit_later


# ----------------------------------------------------------------------------
# Sistem otomasyonu: OpenRGB'yi başlat, Windows açılışı, eksik paketler, tek kopya
# ----------------------------------------------------------------------------

TASK_NAME = "RGB Studio"
INSTANCE_PORT = 46769
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0                  # CREATE_NO_WINDOW
DETACHED = (0x00000008 | 0x00000200) if sys.platform == "win32" else 0    # DETACHED_PROCESS | NEW_PROCESS_GROUP
PACKAGES = {   # import adı -> pip paketi
    "openrgb": "openrgb-python", "psutil": "psutil", "numpy": "numpy", "soundcard": "soundcard",
    "pyaudiowpatch": "PyAudioWPatch", "HardwareMonitor": "HardwareMonitor", "pynput": "pynput",
    "pystray": "pystray", "PIL": "pillow",
}


def missing_packages():
    out = []
    for mod, pkg in PACKAGES.items():
        if mod == "pyaudiowpatch" and sys.platform != "win32":
            continue
        try:
            if importlib.util.find_spec(mod) is None:
                out.append(pkg)
        except Exception:
            out.append(pkg)
    return out


# ---- "RGB Studio.exe": Kurulum.bat'ın runtime klasörüne hazırladığı, Görev Yöneticisi'nde
#      "RGB Studio" adıyla görünen Python çalıştırıcısı ----
MAIN_SCRIPT = os.path.join(APP_DIR, "rgb_studio.py")
RUNTIME_DIR = os.path.join(APP_DIR, "runtime")
RUNTIME_EXE = os.path.join(RUNTIME_DIR, "RGB Studio.exe")


def running_as_app_exe():
    return os.path.basename(sys.executable).lower() == "rgb studio.exe"


def base_python_dir():
    """Asıl Python kurulumunun klasörü (runtime\\base_python.txt'de yazılı)."""
    try:
        with open(os.path.join(RUNTIME_DIR, "base_python.txt"), encoding="utf-8") as f:
            d = f.read().strip()
        if os.path.isdir(d):
            return d
    except OSError:
        pass
    return sys.base_prefix


def app_launcher():
    """Programı açmak için kullanılacak .exe: varsa RGB Studio.exe, yoksa pencere açmayan pythonw."""
    if os.path.isfile(RUNTIME_EXE):
        return RUNTIME_EXE
    return windowless_python()


def console_python():
    if running_as_app_exe():                  # pip gibi araçlar asıl Python ile çalışsın
        cand = os.path.join(base_python_dir(), "python.exe")
        if os.path.isfile(cand):
            return cand
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        cand = exe[:-len("pythonw.exe")] + "python.exe"
        if os.path.isfile(cand):
            return cand
    return exe


def windowless_python():
    if running_as_app_exe():
        cand = os.path.join(base_python_dir(), "pythonw.exe")
        if os.path.isfile(cand):
            return cand
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        cand = exe[:-len("python.exe")] + "pythonw.exe"
        if os.path.isfile(cand):
            return cand
    return exe


def pip_install(pkgs):
    r = subprocess.run([console_python(), "-m", "pip", "install", "--upgrade", *pkgs],
                       capture_output=True, text=True, creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr)[-1500:]


def relaunch(extra=()):
    subprocess.Popen([app_launcher(), MAIN_SCRIPT, *extra], cwd=APP_DIR,
                     creationflags=DETACHED, close_fds=True)


def server_up(host, port, timeout=0.4):
    try:
        socket.create_connection((host, int(port)), timeout).close()
        return True
    except OSError:
        return False


def openrgb_processes():
    try:
        import psutil
        return [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == "openrgb.exe"]
    except Exception:
        return []


def find_openrgb(saved=""):
    """OpenRGB.exe'yi bilinen yerlerde ve kullanıcı klasörlerinde (3 seviye) arar."""
    env = os.environ.get
    fixed = [saved,
             os.path.join(env("ProgramFiles", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("ProgramFiles(x86)", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("LOCALAPPDATA", ""), "Programs", "OpenRGB", "OpenRGB.exe"),
             os.path.join(env("LOCALAPPDATA", ""), "OpenRGB", "OpenRGB.exe"),
             os.path.join(APP_DIR, "OpenRGB", "OpenRGB.exe"), os.path.join(APP_DIR, "OpenRGB.exe")]
    for c in fixed:
        if c and os.path.isfile(c):
            return c
    home = os.path.expanduser("~")
    roots = [APP_DIR, os.path.join(home, "Desktop"), os.path.join(home, "Downloads"), os.path.join(home, "Documents"),
             os.path.join(home, "OneDrive", "Desktop"), os.path.join(home, "OneDrive", "Masaüstü"),
             os.path.join(home, "Masaüstü"), "C:\\"]
    for root in roots:
        if not os.path.isdir(root):
            continue
        base = root.rstrip("\\/").count(os.sep)
        depth = 2 if root == "C:\\" else 3
        for cur, dirs, files in os.walk(root):
            if cur.rstrip("\\/").count(os.sep) - base >= depth:
                dirs[:] = []
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "$recycle.bin", "programdata", "appdata",
                                                           "node_modules", ".git", "system volume information")]
            for f in files:
                if f.lower() == "openrgb.exe":
                    return os.path.join(cur, f)
    return None


ORGB_MODES = ("Görünmez (sadece sunucu)", "Tepside küçültülmüş")      # alfabetik

# Işıkları kendisi yöneten, aynı cihazlara yazıp çakışan programlar (işlem adları küçük harfle)
CONFLICT_APPS = (
    ("ASUS Armoury Crate / Aura", ("armourycrate.exe", "armourycrate.service.exe", "armourycrate.usersessionhelper.exe",
                                   "aurawallpaperservice.exe", "lightingservice.exe")),
    ("Corsair iCUE", ("icue.exe", "corsair.service.exe")),
    ("Gigabyte Control Center", ("gcc.exe", "controlcenter.exe", "gigabytecontrolcenter.exe")),
    ("Gigabyte RGB Fusion", ("rgbfusion.exe", "rgb_fusion.exe", "rgb_ fusion.exe", "rgbfusion2.exe", "check_kill.exe")),
    ("Logitech G HUB", ("lghub.exe", "lghub_agent.exe", "lghub_system_tray.exe")),
    ("MSI Mystic Light", ("ledkeeper2.exe", "mysticlight.exe", "mystic_light_service.exe")),
    ("NZXT CAM", ("nzxt cam.exe",)),
    ("Razer Synapse", ("razer synapse 3.exe", "razer synapse service.exe", "razerappengine.exe")),
    ("SignalRGB", ("signalrgb.exe", "signalrgblauncher.exe")),
    ("SteelSeries GG", ("steelseriesgg.exe", "steelseriesggclient.exe", "steelseriesengine.exe",
                        "steelseriesprism.exe")),
)


def find_conflicts():
    """Açık olan çakışan ışık programları: [{"app", "procs": [(pid, ad)]}] (alfabetik)."""
    try:
        import psutil
    except Exception:
        return []
    found = {}
    lookup = {exe: app for app, exes in CONFLICT_APPS for exe in exes}
    for p in psutil.process_iter(["name"]):
        name = (p.info.get("name") or "").lower()
        app = lookup.get(name)
        if app:
            found.setdefault(app, []).append((p.pid, p.info.get("name") or name))
    return [{"app": a, "procs": sorted(found[a], key=lambda x: x[1].lower())} for a in sorted(found, key=tr_key)]


def close_processes(pids, timeout=4.0):
    """Verilen işlemleri kapatır (önce nazikçe, kapanmazsa zorla). Kapatılan sayısını döndürür."""
    try:
        import psutil
    except Exception:
        return 0
    procs = []
    for pid in pids:
        try:
            pr = psutil.Process(pid)
            pr.terminate()
            procs.append(pr)
        except Exception:
            pass
    gone, alive = psutil.wait_procs(procs, timeout=timeout) if procs else ([], [])
    for pr in alive:
        try:
            pr.kill()
        except Exception:
            pass
    return len(procs)


def raise_priority(pids=None):
    """Bu programın (ve verilen işlemlerin, ör. OpenRGB) Windows önceliğini 'Yüksek' yapar: başka ışık
    programları ve oyunlar işlemciyi doldurduğunda bile ışık kareleri zamanında gider."""
    if sys.platform != "win32":
        return False
    try:
        import psutil
        for p in [psutil.Process()] + [psutil.Process(x) for x in (pids or [])]:
            try:
                if p.nice() != psutil.HIGH_PRIORITY_CLASS:
                    p.nice(psutil.HIGH_PRIORITY_CLASS)
            except Exception:
                pass
        return True
    except Exception:
        return False


def launch_openrgb(exe, port, hidden=False):
    """OpenRGB'yi SDK sunucusu açık başlatır. hidden=True: penceresiz, tepsi simgesiz (sadece sunucu).
    Bizim program yönetici olduğu için o da yönetici olur."""
    args = [exe, "--server"] if hidden else [exe, "--startminimized", "--server"]
    if int(port) != 6742:
        args += ["--server-port", str(port)]
    subprocess.Popen(args, cwd=os.path.dirname(exe), creationflags=DETACHED | (NO_WINDOW if hidden else 0),
                     close_fds=True)


def stop_openrgb():
    procs = openrgb_processes()
    for pr in procs:
        try:
            pr.terminate()
        except Exception:
            pass
    try:
        import psutil
        psutil.wait_procs(procs, timeout=6)
    except Exception:
        time.sleep(2)
    return procs


def autostart_enabled():
    if sys.platform != "win32":
        return False
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, creationflags=NO_WINDOW)
    return r.returncode == 0


def set_autostart(on):
    """Windows açılışında yönetici olarak başlat (Görev Zamanlayıcı ile, her açılışta onay sormaz)."""
    if on:
        cmd = f'"{app_launcher()}" "{MAIN_SCRIPT}" --tray'
        r = subprocess.run(["schtasks", "/Create", "/TN", TASK_NAME, "/TR", cmd, "/SC", "ONLOGON",
                            "/RL", "HIGHEST", "/F"], capture_output=True, text=True, creationflags=NO_WINDOW)
    else:
        r = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True,
                           creationflags=NO_WINDOW)
    return r.returncode == 0, (r.stdout + r.stderr).strip()




def claim_single_instance(on_show, wait=0.0, on_replace=None, alive=None):
    """Tek kopya kilidi. Dönüş: True (bu kopya çalışsın), False (aynı sürüm zaten açık, o öne geldi),
    "old" (eski, devri bilmeyen bir sürüm açık).
    Açık olan kopya FARKLI sürümse kendini kapatır ve bu kopya onun yerine geçer."""
    deadline = time.time() + wait
    replace_since = None
    while True:
        # 1) açık bir kopya var mı? (bağlanabiliyorsak var)
        try:
            c = socket.create_connection(("127.0.0.1", INSTANCE_PORT), 1)
        except OSError:
            c = None
        if c is not None:
            try:
                c.settimeout(2)
                c.sendall(f"show:{APP_VERSION}".encode())
                reply = c.recv(16)
            except OSError:
                reply = b""
            finally:
                c.close()
            if reply == b"replace":            # eski kopya kapanıyor, yerini almak için bekle
                replace_since = replace_since or time.time()
                if time.time() - replace_since > 8:
                    return "stuck"             # "kapanıyorum" dedi ama kapanmıyor: arayüzü çökmüş, takılı kalmış
                deadline = time.time() + 12
                time.sleep(0.3)
                continue
            if reply == b"same":
                return False
            if time.time() < deadline:         # (yeniden başlatma) eski kopya hâlâ kapanıyor olabilir
                time.sleep(0.25)
                continue
            return "old"
        # 2) kimse dinlemiyor: kapıyı al (kapanmış eski kopyanın bekleyen bağlantıları engel olmasın)
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("127.0.0.1", INSTANCE_PORT))
            break
        except OSError:
            srv.close()
            if time.time() < deadline:
                time.sleep(0.25)
                continue
            return True                        # kilit alınamadı ama kimse de açık değil: yine de çalış
    srv.listen(2)

    def serve():
        while True:
            try:
                conn, _ = srv.accept()
                msg = conn.recv(32).decode("utf-8", "ignore")
                other = msg[5:] if msg.startswith("show:") else ""
                stuck = alive is not None and not alive()      # aynı sürüm ama arayüzü donmuş / çökmüş
                replace = bool(other and (other != APP_VERSION or stuck) and on_replace is not None)
                conn.sendall(b"replace" if replace else b"same")
                try:                     # önce karşı taraf kapatsın: kapı boşta beklemede kalmasın
                    conn.settimeout(2)
                    conn.recv(1)
                except OSError:
                    pass
                conn.close()
                (on_replace if replace else on_show)()
                if replace:                      # arayüz kapanamazsa bile birkaç saniye içinde mutlaka kapan
                    threading.Thread(target=_force_exit_later, args=(6.0,), daemon=True).start()
            except OSError:
                return

    threading.Thread(target=serve, daemon=True).start()
    return True


def restart_as_admin(extra=()):
    """Programı yönetici olarak yeniden açar (UAC onayı bir kez sorulur). Başarılıysa True."""
    import ctypes
    script = MAIN_SCRIPT
    exe = app_launcher()
    args = " ".join([f'"{script}"', "--elevated", *[f'"{a}"' for a in extra]])
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, args, os.path.dirname(script), 1)
    return int(rc) > 32
