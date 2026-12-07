"""RGB Studio.exe program klasörünün izinlerini alır (12.18: geçici klasörden taşınan exe yalnızca yöneticiye açıktı)."""
import os, shutil, subprocess, sys, tempfile
_TEST = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_TEST), "program", "dosyalar"))
import rgb_studio as r

if sys.platform != "win32" or not r._csc():
    print("EXE İZİN TESTİ ATLANDI (Windows + csc.exe gerekli)"); sys.exit(0)
d = os.path.join(tempfile.gettempdir(), "rgb_studio_exe_izin_test")
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
try:
    r.APP_DIR = d
    r.LAUNCHER_EXE = os.path.join(d, "RGB Studio.exe")
    exe = r.ensure_launcher_exe(force=True)
    assert exe and os.path.isfile(exe), "exe derlenmedi"
    yan = os.path.join(d, "yan.txt"); open(yan, "w").close()
    acl = lambda p: subprocess.run(["icacls", p], capture_output=True, text=True).stdout.replace(p, "").split()
    assert acl(exe) == acl(yan), f"exe izinleri klasörden farklı:\n{acl(exe)}\n{acl(yan)}"
    assert not os.path.exists(os.path.join(d, "RGB Studio yeni.exe")), "ara dosya kaldı"
    open(exe, "rb").close()
finally:
    shutil.rmtree(d, ignore_errors=True)
print("EXE İZİN TESTİ OK")
