# -*- coding: utf-8 -*-
"""RGB Studio kurulumu (Kurulum.bat çalıştırır).

1) Gerekli Python paketlerini kurar.
2) runtime klasörüne "RGB Studio.exe" hazırlar: Python'un kendi pencere açmayan çalıştırıcısının
   kopyası; adı, açıklaması ve simgesi RGB Studio olur. Görev Yöneticisi'nde "Python" yerine
   "RGB Studio" görünür. Hazırlanamazsa program normal Python ile çalışır, hiçbir şey bozulmaz.
   (Önce 2. adım: OpenRGB yoksa winget ile kurulur; PawnIO sürücüsünü gerekirse program sorar.)
3) Program klasörüne "RGB Studio.exe" (csc.exe ile), klasöre, Başlat menüsüne ve masaüstüne "RGB Studio" kısayolu
   koyar, programı açar (Ayarlar > Uygulamalar kaydını program açılınca kendisi yazar: sistem.kaldirma_kaydi). Kurduklarını kurulum_kaydi.json'a yazar; Kaldir.bat (kaldirma.py) bunları ters sırayla kaldırır.
"""
import ctypes
import os
import shutil
import site
import socket
import struct
import subprocess
import sys
import tempfile
import time

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(APP_DIR, "rgb_studio.py")
ICON = os.path.join(APP_DIR, "rgb_studio.ico")
RUNTIME = os.path.join(APP_DIR, "runtime")
EXE_NAME = "RGB Studio.exe"
def _read_version():
    import re
    try:
        src = os.path.join(APP_DIR, "studio", "ayarlar.py")      # sürüm artık burada (eskiden rgb_studio.py)
        m = re.search(r'^APP_VERSION = "([^"]+)"', open(src, encoding="utf-8").read(), re.M)
        return m.group(1) if m else "1.0"
    except OSError:
        return "1.0"


APP_VERSION = _read_version()
PACKAGES = [  # (pip paketi, ne işe yarar)
    ("openrgb-python", "OpenRGB ile konuşma (zorunlu)"),
    ("psutil", "OpenRGB'yi ve diğer programları izleme"),
    ("numpy", "şarkı modları ve katmanlı efektler"),
    ("soundcard", "şarkı modları: bilgisayarın sesini dinleme"),
    ("PyAudioWPatch", "şarkı modları: yedek ses yakalayıcı"),
    ("HardwareMonitor", "fan hızı ve sıcaklıklar"),
    ("pynput", "klavye / fare tepkileri"),
    ("pystray", "saatin yanındaki tepsi simgesi"),
    ("pillow", "tepsi simgesi ve ikonlar"),
    ("pywebview", "yeni arayüz penceresi"),
]
BASE = sys.base_prefix
RECORD = os.path.join(APP_DIR, "kurulum_kaydi.json")   # kaldirma.py neyi kurduğumuzu buradan bilir


def record(key, value):
    """Kurulumun yüklediklerini kaydeder (kaldırırken yalnızca bizim kurduklarımız kaldırılsın diye)."""
    import json
    try:
        data = json.load(open(RECORD, encoding="utf-8"))
    except Exception:
        data = {}
    if isinstance(data.get(key), list):
        data[key] = sorted(set(data[key]) | set(value))
    else:
        data[key] = value
    with open(RECORD, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def programi_kapat(port=46769, sure=12.0):
    """Açık RGB Studio'dan düzgünce kapanmasını ister (tek kopya kapısına "başka sürüm açılıyor" der): fanlar BIOS'a,
    görev çubuğu eski hâline döner. Açık değilse ya da kapandıysa True. port: sistem.INSTANCE_PORT."""
    son = time.time() + sure
    while time.time() < son:
        try:
            c = socket.create_connection(("127.0.0.1", port), 1)
        except OSError:
            return True
        with c:
            try:
                c.settimeout(2)
                c.sendall(b"show:kapat")
                c.recv(16)
            except OSError:
                pass
        time.sleep(0.5)
    return False


def _pip_has(pkg):
    try:
        from importlib import metadata
        metadata.version(pkg)
        return True
    except Exception:
        return False


def line(text=""):
    print(text, flush=True)


def head(text):
    line()
    line("=" * 64)
    line("  " + text)
    line("=" * 64)


# ----------------------------------------------------------------------------- paketler
def install_packages():
    head("1/4  Gerekli paketler kuruluyor")
    failed, new = [], []
    for pkg, why in PACKAGES:
        line(f"  •  {pkg:<16} ({why}) ...")
        had = _pip_has(pkg)
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check",
                            "-c", os.path.join(APP_DIR, "paketler.txt"), pkg],
                           capture_output=True, text=True)
        if r.returncode == 0:
            line("     tamam")
            if not had:
                new.append(pkg)
        else:
            failed.append(pkg)
            line("     KURULAMADI  ->  " + ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:160])
    if new:
        record("packages", new)
    return failed


# ----------------------------------------------------------------------------- OpenRGB
def _winget():
    return shutil.which("winget")


def _openrgb_path():
    try:
        sys.path.insert(0, APP_DIR)
        from studio.sistem import find_openrgb
        return find_openrgb()
    except Exception:
        for c in (os.path.join(os.environ.get("ProgramFiles", ""), "OpenRGB", "OpenRGB.exe"),
                  os.path.join(APP_DIR, "OpenRGB", "OpenRGB.exe")):
            if os.path.isfile(c):
                return c
        return None


def _winget_install(pkg_id, name):
    line(f"  •  {name} kuruluyor (Windows izin sorarsa 'Evet' de) ...")
    r = subprocess.run(["winget", "install", "-e", "--id", pkg_id, "--silent",
                        "--accept-package-agreements", "--accept-source-agreements"])
    ok = r.returncode == 0
    line("     tamam" if ok else f"     KURULAMADI (winget kodu {r.returncode})")
    if ok:
        record("winget", [pkg_id])
    return ok


def install_openrgb():
    """OpenRGB (ışıklar) yoksa kurar. PawnIO sürücüsünü gerekirse program sorup kurar (studio/pawnio.py)."""
    head("2/4  OpenRGB")
    need = []
    path = _openrgb_path()
    line(f"  •  OpenRGB: {path}" if path else "  •  OpenRGB: bulunamadı")
    if not path:
        need.append(("OpenRGB.OpenRGB", "OpenRGB", "https://openrgb.org/releases.html"))
    if not need:
        return []
    if not _winget():
        line("\n  winget bulunamadı, otomatik kurulamıyor. İndirme sayfaları açılıyor; kurup bu pencereye dön.")
        for _, _, url in need:
            os.startfile(url)
        return [n for _, n, _ in need]
    failed = [name for pkg, name, _ in need if not _winget_install(pkg, name)]
    for pkg, name, url in need:
        if name in failed:
            line(f"     {name} için indirme sayfası açılıyor: {url}")
            os.startfile(url)
    return failed


# ----------------------------------------------------------------------------- sürüm bilgisi
def _node(key, value=b"", wtype=1, children=(), vlen=None):
    out = bytearray(6) + key.encode("utf-16-le") + b"\0\0"
    while len(out) % 4:
        out += b"\0"
    out += value
    for c in children:
        while len(out) % 4:
            out += b"\0"
        out += c
    if vlen is None:
        vlen = len(value)
    struct.pack_into("<HHH", out, 0, len(out), vlen, wtype)
    return bytes(out)


def version_resource(desc, version, company="RGB Studio", copyright_="RGB Studio"):
    """VS_VERSIONINFO: Görev Yöneticisi ve UAC penceresi programın adını buradan okur."""
    v = [int(x) for x in (version.split(".") + ["0", "0", "0"])[:4]]
    ms, ls = (v[0] << 16) | v[1], (v[2] << 16) | v[3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x00010000, ms, ls, ms, ls, 0x3F, 0, 0x40004, 1, 0, 0, 0)

    def string(k, val):
        data = val.encode("utf-16-le") + b"\0\0"
        return _node(k, data, 1, vlen=len(val) + 1)

    strings = [string(k, val) for k, val in (
        ("CompanyName", company), ("FileDescription", desc), ("FileVersion", version),
        ("InternalName", "RGB Studio"), ("LegalCopyright", copyright_), ("OriginalFilename", EXE_NAME),
        ("ProductName", desc), ("ProductVersion", version))]
    table = _node("040904B0", b"", 1, strings, vlen=0)
    sfi = _node("StringFileInfo", b"", 1, [table], vlen=0)
    var = _node("Translation", struct.pack("<HH", 0x0409, 1200), 0)
    vfi = _node("VarFileInfo", b"", 1, [var], vlen=0)
    return _node("VS_VERSION_INFO", fixed, 0, [sfi, vfi])


def icon_resources(ico_path, first_id=9100):
    """.ico dosyasını RT_ICON parçaları ve RT_GROUP_ICON dizinine çevirir."""
    data = open(ico_path, "rb").read()
    _, typ, count = struct.unpack_from("<HHH", data, 0)
    if typ != 1 or not count:
        raise ValueError("geçersiz .ico")
    icons, group = [], bytearray(struct.pack("<HHH", 0, 1, count))
    for i in range(count):
        w, h, cc, res, planes, bits, size, off = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
        icons.append((first_id + i, data[off:off + size]))
        group += struct.pack("<BBBBHHIH", w, h, cc, res, planes, bits, size, first_id + i)
    return icons, bytes(group)


def patch_exe(path):
    """Kopyalanan çalıştırıcının adını/açıklamasını ve simgesini RGB Studio yapar (Windows API ile)."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.LoadLibraryExW.restype = ctypes.c_void_p
    k32.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint32]
    k32.FreeLibrary.argtypes = [ctypes.c_void_p]
    k32.BeginUpdateResourceW.restype = ctypes.c_void_p
    k32.BeginUpdateResourceW.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
    k32.UpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint16,
                                    ctypes.c_void_p, ctypes.c_uint32]
    k32.EndUpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_int]
    NAMEPROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
    LANGPROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint16,
                                  ctypes.c_void_p)
    k32.EnumResourceNamesW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, NAMEPROC, ctypes.c_void_p]
    k32.EnumResourceLanguagesW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, LANGPROC,
                                           ctypes.c_void_p]
    RT_ICON, RT_GROUP_ICON, RT_VERSION = 3, 14, 16

    # 1) mevcut sürüm bilgisi ve simge gruplarını bul (sonra silinecek)
    existing = []
    mod = k32.LoadLibraryExW(path, None, 0x2)          # LOAD_LIBRARY_AS_DATAFILE
    if not mod:
        raise OSError("çalıştırıcı okunamadı")
    try:
        for rtype in (RT_VERSION, RT_GROUP_ICON):
            names = []

            def on_name(h, t, name, lp, names=names):
                n = name or 0
                names.append(int(n) if n < 0x10000 else ctypes.wstring_at(n))
                return 1

            k32.EnumResourceNamesW(mod, rtype, NAMEPROC(on_name), None)
            for n in names:
                langs = []

                def on_lang(h, t, nm, lang, lp, langs=langs):
                    langs.append(lang)
                    return 1

                buf = None if isinstance(n, int) else ctypes.create_unicode_buffer(n)
                key = n if buf is None else ctypes.addressof(buf)
                k32.EnumResourceLanguagesW(mod, rtype, key, LANGPROC(on_lang), None)
                existing += [(rtype, n, lg) for lg in langs]
    finally:
        k32.FreeLibrary(mod)

    # 2) değiştir
    h = k32.BeginUpdateResourceW(path, 0)
    if not h:
        raise OSError(f"kaynak güncellenemedi ({ctypes.get_last_error()})")
    keep = []
    ok = True
    try:
        for rtype, n, lg in existing:
            buf = None if isinstance(n, int) else ctypes.create_unicode_buffer(n)
            keep.append(buf)
            ok &= bool(k32.UpdateResourceW(h, rtype, n if buf is None else ctypes.addressof(buf), lg, None, 0))
        ver = version_resource("RGB Studio", APP_VERSION + ".0")
        vbuf = ctypes.create_string_buffer(ver, len(ver))
        ok &= bool(k32.UpdateResourceW(h, RT_VERSION, 1, 0x0409, vbuf, len(ver)))
        icons, group = icon_resources(ICON)
        bufs = []
        for iid, blob in icons:
            b = ctypes.create_string_buffer(blob, len(blob))
            bufs.append(b)
            ok &= bool(k32.UpdateResourceW(h, RT_ICON, iid, 0x0409, b, len(blob)))
        gbuf = ctypes.create_string_buffer(group, len(group))
        ok &= bool(k32.UpdateResourceW(h, RT_GROUP_ICON, 1, 0x0409, gbuf, len(group)))
    except Exception:
        k32.EndUpdateResourceW(h, 1)        # vazgeç: dosyaya hiç dokunulmaz
        raise
    if not ok:
        k32.EndUpdateResourceW(h, 1)
        raise OSError("kaynak yazılamadı")
    if not k32.EndUpdateResourceW(h, 0):
        raise OSError(f"kaynak kaydedilemedi ({ctypes.get_last_error()})")


# ----------------------------------------------------------------------------- RGB Studio.exe
SITECUSTOMIZE = r'''# RGB Studio.exe başlangıç ayarı (kurulum.py yazdı)
import os
import sys

BASE = {base!r}


def _rgb_studio_boot():
    # Tk'nin kütüphanesi asıl Python klasöründe: yerini göster
    tcl = os.path.join(BASE, "tcl")
    if os.path.isdir(tcl):
        for d in sorted(os.listdir(tcl)):
            p = os.path.join(tcl, d)
            if d.startswith("tcl") and d[3:4].isdigit() and os.path.isfile(os.path.join(p, "init.tcl")):
                os.environ.setdefault("TCL_LIBRARY", p)
            if d.startswith("tk") and d[2:3].isdigit() and os.path.isfile(os.path.join(p, "tk.tcl")):
                os.environ.setdefault("TK_LIBRARY", p)
    # RGB Studio.exe'ye doğrudan çift tıklandıysa (dosya verilmediyse) programı aç
    argv = getattr(sys, "orig_argv", None)
    if argv is not None and len(argv) <= 1 and os.environ.get("RGBSTUDIO_BOOT") != "1":
        script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sys.executable))), "rgb_studio.py")
        if os.path.isfile(script):
            import subprocess
            subprocess.Popen([sys.executable, script], cwd=os.path.dirname(script),
                             env=dict(os.environ, RGBSTUDIO_BOOT="1"))
            os._exit(0)


_rgb_studio_boot()
'''


def _check(exe, code, timeout=90):
    """exe ile küçük bir Python kodu çalıştırır; çıktısı dosyaya yazılır (pencere açmayan exe'de konsol yok)."""
    fd, out = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    full = f"import sys\ntry:\n" + "".join("    " + ln + "\n" for ln in code.splitlines()) + \
           f"    r = 'OK'\nexcept BaseException as e:\n    r = 'HATA: ' + repr(e)\nopen({out!r}, 'w', encoding='utf-8').write(r)\n"
    try:
        subprocess.run([exe, "-c", full], timeout=timeout, cwd=APP_DIR)
        res = open(out, encoding="utf-8").read().strip()
    except Exception as e:
        res = f"HATA: {e}"
    finally:
        try:
            os.remove(out)
        except OSError:
            pass
    return res


def build_runtime():
    head("3/4  RGB Studio.exe hazırlanıyor")
    ver = f"{sys.version_info.major}{sys.version_info.minor}"
    src = os.path.join(BASE, "pythonw.exe")
    dll = os.path.join(BASE, f"python{ver}.dll")
    if not (os.path.isfile(src) and os.path.isfile(dll)):
        line("  Python klasöründe pythonw.exe / python DLL bulunamadı; normal Python ile açılacak.")
        return None
    shutil.rmtree(RUNTIME, ignore_errors=True)
    os.makedirs(RUNTIME)
    exe = os.path.join(RUNTIME, EXE_NAME)
    shutil.copy2(src, exe)
    for name in (f"python{ver}.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        p = os.path.join(BASE, name)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(RUNTIME, name))
    # ._pth: kütüphanelerin yeri (asıl Python klasörü + kullanıcı paketleri)
    paths = [os.path.join(BASE, f"python{ver}.zip"), os.path.join(BASE, "DLLs"), os.path.join(BASE, "Lib"), BASE,
             os.path.join(BASE, "Lib", "site-packages")]
    try:
        paths.append(site.getusersitepackages())
    except Exception:
        pass
    paths.append(RUNTIME)
    pth = "\n".join(paths) + "\nimport site\n"
    for name in ("RGB Studio._pth", f"python{ver}._pth"):
        with open(os.path.join(RUNTIME, name), "w", encoding="utf-8") as f:
            f.write(pth)
    with open(os.path.join(RUNTIME, "sitecustomize.py"), "w", encoding="utf-8") as f:
        f.write(SITECUSTOMIZE.format(base=BASE))
    with open(os.path.join(RUNTIME, "base_python.txt"), "w", encoding="utf-8") as f:
        f.write(BASE)

    # 1) değiştirilmemiş haliyle çalışıyor mu?
    test = "import tkinter\ntkinter.Tcl().eval('info patchlevel')\nimport psutil, openrgb"
    res = _check(exe, test)
    if res != "OK":
        line(f"  Çalıştırıcı denemesi başarısız ({res}); normal Python ile açılacak.")
        shutil.rmtree(RUNTIME, ignore_errors=True)
        return None
    # fan için gereken .NET köprüsü: asıl Python'da çalışıyorsa exe'de de çalışmalı
    hw = "from HardwareMonitor.Hardware import Computer"
    if _check(sys.executable, hw) == "OK" and _check(exe, hw) != "OK":
        line("  Fan modülü RGB Studio.exe ile yüklenemedi; normal Python ile açılacak.")
        shutil.rmtree(RUNTIME, ignore_errors=True)
        return None
    # 2) ad, açıklama ve simge
    backup = exe + ".yedek"
    shutil.copy2(exe, backup)
    try:
        patch_exe(exe)
        if _check(exe, "pass") != "OK":
            raise OSError("değiştirilen exe çalışmadı")
        line("  RGB Studio.exe hazır (Görev Yöneticisi'nde 'RGB Studio' adıyla görünecek).")
    except Exception as e:
        shutil.copy2(backup, exe)
        line(f"  Ad/simge eklenemedi ({e}); exe yine çalışır ama Görev Yöneticisi'nde 'Python' görünebilir.")
    finally:
        try:
            os.remove(backup)
        except OSError:
            pass
    return exe


# ----------------------------------------------------------------------------- kısayollar
def simgeleri_tazele():
    """Windows simgeleri dosya yoluna göre saklar; logo değişince kısayol eski logoyla çizilmesin (SHCNE_ASSOCCHANGED)."""
    import ctypes
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)


def make_shortcut(lnk, target, args, yer=""):
    """Kısayol oluşturur. yer "Desktop" / "Programs" (Başlat menüsü): lnk yalnızca dosya adıdır, klasör PowerShell içinde bulunur
    (eskiden yol Python'a okunup geri veriliyordu; "Masaüstü" / OneDrive gibi Türkçe karakterli yollar
    konsol kod sayfasında bozulup kısayol konamıyordu)."""
    q = lambda p: str(p).replace("'", "''")
    where = (f"(Join-Path ([Environment]::GetFolderPath('{yer}')) '{q(lnk)}')" if yer else f"'{q(lnk)}'")
    ps = ("$ErrorActionPreference='Stop';$s=(New-Object -ComObject WScript.Shell).CreateShortcut(" + where + ");"
          f"$s.TargetPath='{q(target)}';$s.Arguments='{q(args)}';$s.WorkingDirectory='{q(APP_DIR)}';"
          f"$s.IconLocation='{q(ICON)}';$s.Description='RGB Studio';$s.Save()")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                           capture_output=True, text=True, errors="replace", timeout=60)
    except Exception as e:
        line(f"     ({e})")
        return False
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip().splitlines()
        line("     (" + (err[0][:160] if err else f"kod {r.returncode}") + ")")
        return False
    simgeleri_tazele()
    return True


def launcher_exe():
    """Program klasörüne çift tıklanınca açan 'RGB Studio.exe' (programın kendisi de açılışta yapar)."""
    try:
        sys.path.insert(0, APP_DIR)
        from studio.sistem import ensure_launcher_exe
        exe = ensure_launcher_exe(force=True)
    except Exception as e:
        line(f"  RGB Studio.exe (program klasörü) hazırlanamadı: {e}")
        return None
    line("  Ana klasöre 'RGB Studio.exe' kondu (çift tıklayınca program açılır)." if exe else
         "  Ana klasöre 'RGB Studio.exe' konamadı (ayrıntı loglar klasöründe); kısayol kullanılacak.")
    return exe


def shortcuts(exe):
    head("4/4  Kısayollar")
    launcher = launcher_exe()
    if launcher:
        target, args = launcher, ""
    else:
        target, args = exe or os.path.join(BASE, "pythonw.exe"), f'"{SCRIPT}"'
    ok = make_shortcut(os.path.join(APP_DIR, "RGB Studio.lnk"), target, args)
    line("  Klasöre 'RGB Studio' kısayolu " + ("kondu." if ok else "KONAMADI."))
    ok = make_shortcut("RGB Studio.lnk", target, args, yer="Programs")
    line("  Başlat menüsüne kısayol " + ("kondu." if ok else "KONAMADI."))
    try:
        ans = input("  Masaüstüne de kısayol koyayım mı? (E/h): ").strip().lower()
    except EOFError:
        ans = "e"
    if ans in ("", "e", "evet", "y"):
        ok = make_shortcut("RGB Studio.lnk", target, args, yer="Desktop")
        line("  Masaüstüne kısayol " + ("kondu." if ok else "KONAMADI."))
    return exe or os.path.join(BASE, "pythonw.exe")


def main():
    os.system("")          # konsolda renk/Unicode düzgün çalışsın
    head(f"RGB Studio {APP_VERSION} kurulumu")
    line(f"  Python {sys.version.split()[0]}  ({BASE})")
    if sys.platform != "win32":
        line("  Bu program sadece Windows'ta çalışır.")
        return 1
    if struct.calcsize("P") != 8:
        line("  32 bit Python kurulu. Lütfen python.org'dan 64 bit Python kurup tekrar dene.")
        return 1
    if sys.version_info < (3, 10):
        line("  Python 3.10 veya daha yeni bir sürüm gerekli. python.org'dan güncel Python'u kur.")
        return 1
    if "--python" in sys.argv[1:]:            # Kurulum.bat Python'u kendisi kurduysa
        i = sys.argv.index("--python")
        if i + 1 < len(sys.argv):
            record("python", sys.argv[i + 1])
    if not programi_kapat():
        line("\n  RGB Studio açık ve kapanmadı. Saatin yanındaki simgesine sağ tıkla > Çıkış, sonra Kurulum.bat'ı tekrar çalıştır.")
        return 1
    failed = install_packages()
    if "openrgb-python" in failed:
        line("\n  openrgb-python kurulamadı; internet bağlantısını kontrol edip Kurulum.bat'ı tekrar çalıştır.")
        return 1
    missing = install_openrgb()
    exe = build_runtime()
    target = shortcuts(exe)
    head("Kurulum bitti")
    if failed:
        line("  Kurulamayan paketler: " + ", ".join(failed))
        line("  Program yine açılır; sadece o paketlerin özellikleri çalışmaz (rehberde ayrıntı var).")
    if missing:
        line("  Elle kurman gerekenler: " + ", ".join(missing) + " (indirme sayfaları açıldı).")
        line("  Kurduktan sonra programı açman yeterli; Kurulum.bat'ı tekrar çalıştırmana gerek yok.")
    line("  Bundan sonra programı 'RGB Studio' kısayolu ile aç.")
    line("  Kaldırmak istersen: Windows Ayarlar > Uygulamalar > RGB Studio (ya da programda Sistem > Programı kaldır).")
    line("  İlk açılışta Windows yönetici izni sorar: 'Evet' de (fanlar ve RAM ışıkları için gerekli).")
    try:
        input("\n  Programı şimdi açmak için Enter'a bas...")
    except EOFError:
        pass
    subprocess.Popen([target, SCRIPT], cwd=APP_DIR)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        line(f"\n  Kurulumda beklenmeyen hata: {e}")
        code = 1
    if code:
        try:
            input("\n  Kapatmak için Enter'a bas...")
        except EOFError:
            pass
    sys.exit(code)
