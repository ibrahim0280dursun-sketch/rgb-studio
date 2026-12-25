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

from .ayarlar import APP_DIR, APP_VERSION, ROOT_DIR, tr_key
from . import guncelleme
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
    "pystray": "pystray", "PIL": "pillow", "webview": "pywebview",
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


def ekrandan_renk():
    """Damlalık (damlalik.py, ayrı süreç): tıklanan rengi "#rrggbb" verir; vazgeçildi / açılamadı: ""."""
    try:
        r = subprocess.run([windowless_python(), os.path.join(APP_DIR, "studio", "damlalik.py")],
                           capture_output=True, text=True, errors="replace", timeout=120, creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip()


def bilgisayari_uyut():
    """Uykuya geçer (hazırda bekletme değil). Bilgisayar uyanana kadar dönmez."""
    import ctypes
    ctypes.windll.powrprof.SetSuspendState(False, False, False)


def pip_install(pkgs):
    r = subprocess.run([console_python(), "-m", "pip", "install", "--upgrade",
                        "-c", os.path.join(APP_DIR, "paketler.txt"), *pkgs],
                       capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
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


# ---- Windows açılışında başlatma ----
# Görev Yöneticisi > Başlangıç uygulamaları listesinde görünsün diye HKCU\...\Run'a "RGB Studio" kaydı yazılır
# ("RGB Studio.exe --autostart"). Yönetici olarak onay sormadan açılması için RGB Studio.exe bu durumda
# tetikleyicisi olmayan "RGB Studio" zamanlanmış görevini çalıştırır (görev yönetici yetkisiyle açar).
# Kullanıcı Görev Yöneticisi'nden devre dışı bırakırsa Windows Run kaydını çalıştırmaz.
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
RUN_NAME = "RGB Studio"
LAUNCHER_EXE = os.path.join(ROOT_DIR, "RGB Studio.exe")

TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>RGB Studio (Windows açılışında Başlangıç kaydı çalıştırır)</Description></RegistrationInfo>
  <Triggers />
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec><Command>{cmd}</Command><Arguments>{args}</Arguments><WorkingDirectory>{cwd}</WorkingDirectory></Exec></Actions>
</Task>
"""


def _xml(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _run_value():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return winreg.QueryValueEx(k, RUN_NAME)[0]
    except OSError:
        return None


def _task_exists():
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True, creationflags=NO_WINDOW)
    return r.returncode == 0


def autostart_enabled():
    if sys.platform != "win32":
        return False
    return bool(_run_value()) or _old_autostart()


def _task_xml():
    r = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME, "/XML"], capture_output=True, text=True,
                       errors="replace", creationflags=NO_WINDOW)      # hata iletisi konsol kod sayfasında gelir
    return (r.stdout or "") if r.returncode == 0 else ""


def _old_autostart():
    """12.0'dan önceki biçim: oturum açılınca tetiklenen görev (Başlangıç listesinde görünmüyordu)."""
    return "LogonTrigger" in _task_xml()


def _task_moved():
    """Yönetici görevi başka bir yerdeki (ör. 13.3 öncesi klasör düzeni) rgb_studio.py'yi mi açıyor?"""
    x = _task_xml()
    return bool(x) and _xml(MAIN_SCRIPT).lower() not in x.lower()


def gorev_yaz(ad, xml):
    """Zamanlanmış görevi XML'den oluşturur (varsa üstüne yazar)."""
    import tempfile
    fd, yol = tempfile.mkstemp(suffix=".xml")
    os.close(fd)
    try:
        with open(yol, "w", encoding="utf-16") as f:
            f.write(xml)
        return subprocess.run(["schtasks", "/Create", "/TN", ad, "/XML", yol, "/F"],
                              capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
    finally:
        try:
            os.remove(yol)
        except OSError:
            pass


def set_autostart(on):
    """Windows açılışında başlat: Başlangıç uygulamalarında 'RGB Studio' olarak görünür, yönetici olarak ve
    onay sormadan açılır (RGB Studio.exe yoksa Run kaydı doğrudan Python'u çalıştırır)."""
    if sys.platform != "win32":
        return False, "Yalnızca Windows'ta"
    import winreg
    msgs = []
    if on:
        ensure_launcher_exe()
        r = gorev_yaz(TASK_NAME, TASK_XML.format(cmd=_xml(app_launcher()), args=_xml(f'"{MAIN_SCRIPT}" --tray'), cwd=_xml(APP_DIR)))
        task_ok = r.returncode == 0
        msgs.append((r.stdout + r.stderr).strip())
        if os.path.isfile(LAUNCHER_EXE):
            cmd = f'"{LAUNCHER_EXE}" --autostart'
        else:
            cmd = f'"{app_launcher()}" "{MAIN_SCRIPT}" --tray'
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
            try:            # daha önce Görev Yöneticisi'nden kapatıldıysa yeniden etkinleştir
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, RUN_NAME)
            except OSError:
                pass
            return True, "" if task_ok else "Yönetici görevi oluşturulamadı; açılışta onay sorulabilir. " + msgs[-1]
        except OSError as e:
            return False, str(e)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, RUN_NAME)
    except OSError:
        pass
    if _task_exists():
        r = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True, errors="replace",
                           creationflags=NO_WINDOW)
        if r.returncode != 0:
            return False, (r.stdout + r.stderr).strip()
    return True, ""


def migrate_autostart():
    """Eski biçimdeki otomatik başlatmayı yenisine çevirir (açılışta bir kez, arka planda)."""
    try:
        if sys.platform != "win32":
            return
        v = _run_value()
        if (not v and _old_autostart()) or (v and os.path.isfile(LAUNCHER_EXE) and LAUNCHER_EXE not in v) \
                or (v and _task_moved()):
            set_autostart(True)
    except Exception:
        pass


def _launcher_stamp():
    ver = ".".join((APP_VERSION.split(".") + ["0", "0", "0"])[:4])
    return ver, f"{ver}|{windowless_python()}|dosyalar"


def kaldirma_kaydi(anahtar=r"Software\Microsoft\Windows\CurrentVersion\Uninstall\RGB Studio"):
    """Windows Ayarlar > Uygulamalar'da "RGB Studio" (sürümüyle) görünür, Kaldır düğmesi Kaldir.bat'ı açar.
    Her açılışta yazılır: güncellemede sürüm, klasör taşınınca yol yenilenir. kaldirma.py siler."""
    if sys.platform != "win32":
        return
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, anahtar) as k:
            for ad, deger in (("DisplayName", "RGB Studio"), ("DisplayVersion", APP_VERSION), ("Publisher", "RGB Studio"),
                              ("DisplayIcon", os.path.join(APP_DIR, "rgb_studio.ico")), ("InstallLocation", ROOT_DIR),
                              ("UninstallString", f'"{os.path.join(APP_DIR, "Kaldir.bat")}"')):
                winreg.SetValueEx(k, ad, 0, winreg.REG_SZ, deger)
            for ad in ("NoModify", "NoRepair"):
                winreg.SetValueEx(k, ad, 0, winreg.REG_DWORD, 1)
    except OSError:
        pass


def startup_setup():
    """Açılışta arka planda: RGB Studio.exe'yi hazırla, otomatik başlatmayı yeni biçime çevir, Uygulamalar kaydını yaz, 13.3 öncesi
    klasör düzeninden kalanları sil. Dönüş: eski düzen temizlendiyse True (masaüstü kısayolu yenilenmeli)."""
    ensure_launcher_exe()
    migrate_autostart()
    kaldirma_kaydi()
    try:        # eski exe / görev hâlâ üst klasördeki rgb_studio.py'yi açıyorsa o dosya kalır
        with open(os.path.join(APP_DIR, "runtime", "launcher.txt"), encoding="utf-8") as f:
            ready = f.read() == _launcher_stamp()[1] and not _task_moved()
    except OSError:
        ready = False
    return guncelleme.clean_old_layout(stubs=ready)


# ---- RGB Studio.exe: program klasöründe çift tıklanınca programı açan küçük başlatıcı ----
# Windows'ta hazır gelen .NET derleyicisiyle (csc.exe) programın kendisi oluşturur; ek indirme gerekmez.
LAUNCHER_CS = r"""using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Text;

[assembly: AssemblyTitle("RGB Studio")]
[assembly: AssemblyDescription("RGB Studio")]
[assembly: AssemblyProduct("RGB Studio")]
[assembly: AssemblyCompany("RGB Studio")]
[assembly: AssemblyFileVersion("@VER@")]
[assembly: AssemblyVersion("@VER@")]

static class RgbStudioLauncher
{
    const string PY = @"@PY@";

    [STAThread]
    static int Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        if (Array.IndexOf(args, "--autostart") >= 0)
        {
            // Windows açılışı: yönetici görevini çalıştır (onay sormaz). Görev yoksa normal aç.
            try
            {
                ProcessStartInfo t = new ProcessStartInfo("schtasks.exe", "/Run /TN \"RGB Studio\"");
                t.UseShellExecute = false;
                t.CreateNoWindow = true;
                Process p = Process.Start(t);
                p.WaitForExit(20000);
                if (p.HasExited && p.ExitCode == 0) return 0;
            }
            catch (Exception) { }
        }
        string app = Path.Combine(dir, "dosyalar");          // 13.3: program dosyaları alt klasörde
        if (!File.Exists(Path.Combine(app, "rgb_studio.py"))) app = dir;
        string script = Path.Combine(app, "rgb_studio.py");
        string rt = Path.Combine(Path.Combine(app, "runtime"), "RGB Studio.exe");
        StringBuilder sb = new StringBuilder("\"" + script + "\"");
        foreach (string a in args) sb.Append(" \"" + (a == "--autostart" ? "--tray" : a) + "\"");
        string[] cands = { rt, PY, "pythonw.exe", "pyw.exe" };
        foreach (string py in cands)
        {
            if (py.Length == 0 || (Path.IsPathRooted(py) && !File.Exists(py))) continue;
            try
            {
                ProcessStartInfo s = new ProcessStartInfo(py, sb.ToString());
                s.UseShellExecute = false;
                s.WorkingDirectory = app;
                Process.Start(s);
                return 0;
            }
            catch (Exception) { }
        }
        return 1;
    }
}
"""


def _csc():
    win = os.environ.get("WINDIR", r"C:\Windows")
    for fw in ("Framework64", "Framework"):
        p = os.path.join(win, "Microsoft.NET", fw, "v4.0.30319", "csc.exe")
        if os.path.isfile(p):
            return p
    return None


def ensure_launcher_exe(force=False):
    """Ana klasöre (dosyalar/ klasörünün yanına) 'RGB Studio.exe' koyar (yoksa ya da sürüm / Python değiştiyse yeniden derler).
    Dönüş: exe yolu ya da None."""
    if sys.platform != "win32":
        return None
    py = windowless_python()
    ver, stamp = _launcher_stamp()
    stamp_file = os.path.join(APP_DIR, "runtime", "launcher.txt")
    try:
        if not force and os.path.isfile(LAUNCHER_EXE) and open(stamp_file, encoding="utf-8").read() == stamp:
            return LAUNCHER_EXE
    except OSError:
        pass
    csc = _csc()
    if not csc:
        return LAUNCHER_EXE if os.path.isfile(LAUNCHER_EXE) else None
    import tempfile
    tmp = tempfile.mkdtemp(prefix="rgb_studio_exe_")
    try:
        src = os.path.join(tmp, "RgbStudio.cs")
        with open(src, "w", encoding="utf-8") as f:
            f.write(LAUNCHER_CS.replace("@VER@", ver).replace("@PY@", py.replace('"', '""')))
        # Program klasöründe derlenir: geçici klasör yalnızca sahibine açıktır, oradan taşınan exe o izni
        # taşır ve yönetici olmayan çift tıklama "Windows belirtilen aygıta erişemedi" der (12.18).
        out = os.path.join(os.path.dirname(LAUNCHER_EXE), "RGB Studio yeni.exe")
        cmd = [csc, "/nologo", "/target:winexe", "/optimize+", f"/out:{out}"]
        # csc.exe (.NET 4) PNG sıkıştırmalı ikonu okuyamaz: BMP biçimli rgb_studio_exe.ico kullanılır (12.5).
        # O da olmazsa ikonsuz derlenir; exe yine çalışır.
        tries = [cmd + [f"/win32icon:{ico}", src] for ico in (os.path.join(APP_DIR, "rgb_studio_exe.ico"),
                                                               os.path.join(APP_DIR, "rgb_studio.ico"))
                 if os.path.isfile(ico)] + [cmd + [src]]
        errors = []
        for c in tries:
            r = subprocess.run(c, capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW, timeout=60)
            if r.returncode == 0 and os.path.isfile(out):
                break
            errors.append(((r.stdout or "") + (r.stderr or "")).strip()[-600:])
        else:
            try:
                from .kayit import write_log
                write_log("RGB Studio.exe derlenemedi:\n" + "\n---\n".join(errors), "RGB Studio.exe")
            except Exception:
                pass
            return LAUNCHER_EXE if os.path.isfile(LAUNCHER_EXE) else None
        try:
            os.replace(out, LAUNCHER_EXE)
        except OSError:          # eski exe o an çalışıyor olabilir
            return LAUNCHER_EXE if os.path.isfile(LAUNCHER_EXE) else None
        os.makedirs(os.path.dirname(stamp_file), exist_ok=True)
        with open(stamp_file, "w", encoding="utf-8") as f:
            f.write(stamp)
        return LAUNCHER_EXE
    except Exception:
        return LAUNCHER_EXE if os.path.isfile(LAUNCHER_EXE) else None
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            os.remove(out)          # derleme yarıda kaldıysa
        except (OSError, NameError):
            pass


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
