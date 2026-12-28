"""Kurulum ve kaldırma: yalnızca bize ait klasör silinir, açık program düzgünce kapatılır, sorular başta, Uygulamalar kaydı."""
import os, shutil, socket, subprocess, sys, tempfile, threading, time
_PROG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar")
sys.path.insert(0, _PROG)
import kaldirma as k, kurulum
k.line = k.head = lambda *a: None
td = tempfile.mkdtemp(prefix="rgb_kurulum_test_")


def kok(*yollar, kok_adi="RGB Studio", app="dosyalar"):
    """Sahte kurulum; yollar: kökün (.. ile üstünün) yanındaki başka dosyalar. Dönüş: (en üst, kök, dosyalar)."""
    ust = tempfile.mkdtemp(dir=td); k.ROOT_DIR = os.path.join(ust, kok_adi); k.APP_DIR = os.path.join(k.ROOT_DIR, app) if app else k.ROOT_DIR
    os.makedirs(k.APP_DIR); open(os.path.join(k.ROOT_DIR, "RGB Studio.exe"), "w").close()
    for y in yollar:
        p = os.path.normpath(os.path.join(k.ROOT_DIR, y))
        os.makedirs(p) if "." not in os.path.basename(p)[1:] else open(p, "w").close()
    return ust, k.ROOT_DIR, k.APP_DIR


# --- silinecek klasör
u, r, a = kok(); assert k.install_root() == r
u, r, a = kok("../foto.jpg"); assert k.install_root() == r                                   # yanındaki dosyalar bizi ilgilendirmez
u, r, a = kok("foto.jpg"); assert k.install_root() == a                                      # zip'in içi İndirilenler'e çıkarılmış
u, r, a = kok("foto.jpg", "../testler", "../README.md", kok_adi="program"); assert k.install_root() == a
u, r, a = kok("../testler", "../README.md", "../CLAUDE.md", kok_adi="program"); assert k.install_root() == u      # kaynak zip'i
u, r, a = kok("../testler", "../README.md", "../ödev.docx", kok_adi="program"); assert k.install_root() == r
u, r, a = kok(kok_adi="program"); assert k.install_root() == r
u, r, a = kok("../testler", "../README.md", "../.git", kok_adi="program"); assert k.install_root() is None        # geliştirme klasörü
u, r, a = kok(".git"); assert k.install_root() is None
u, r, a = kok(app=""); assert k.install_root() is None                                       # "dosyalar" adı değişmiş

# --- sorular başta; vazgeçince ve "h" deyince dokunulmaz
cevap = []
k.input = lambda s: (sorulan.append(s), cevap.pop(0))[1]
rec = {"winget": ["OpenRGB.OpenRGB", "namazso.PawnIO", "baska.program"], "packages": ["numpy"], "python": "Python.Python.3.15"}
u, r, a = kok()
sorulan, cevap = [], ["h"]; assert k.sorular(rec) is None and len(sorulan) == 1
sorulan, cevap = [], ["", "h", "e", "h", "", ""]
assert k.sorular(rec) == {"winget": ["namazso.PawnIO"], "paket": [], "klasor": r, "python": None} and r in sorulan[4]      # Python sorusunda Enter: kalır
sorulan, cevap = [], ["e", "h"]; assert k.sorular({}) == {"winget": [], "paket": [], "klasor": None, "python": None} and not cevap
assert k.final_cleanup({"klasor": None, "python": None}) is None

# --- kalan dosyaları silen komut: yolda % ve boşluk varken de doğru klasör gider, komşusu kalır
if sys.platform == "win32":
    u, r, a = kok("../komsu", kok_adi="%TEMP% 100% RGB Şğ")
    cmd = k.cleanup_script([], r); subprocess.run(["cmd", "/c", cmd], cwd=tempfile.gettempdir(), creationflags=0x08000000, capture_output=True, timeout=60)
    assert os.listdir(u) == ["komsu"] and os.path.isdir(tempfile.gettempdir()) and not os.path.exists(cmd), os.listdir(u)

# --- açık programa "kapan" denir ve kapanması beklenir
s = socket.create_server(("127.0.0.1", 0)); port = s.getsockname()[1]; gelen = []
def program():
    for _ in range(2):
        c, _a = s.accept(); gelen.append(c.recv(32)); c.sendall(b"replace"); c.close()
    s.close()
threading.Thread(target=program, daemon=True).start()
assert kurulum.programi_kapat(port, 10) is True and gelen == [b"show:kapat"] * 2
assert kurulum.programi_kapat(port) is True                                                  # açık değil
s = socket.create_server(("127.0.0.1", 0)); assert kurulum.programi_kapat(s.getsockname()[1], 0.3) is False; s.close()      # cevap vermiyor
from studio import sistem
assert kurulum.programi_kapat.__defaults__[0] == sistem.INSTANCE_PORT

# --- Ayarlar > Uygulamalar kaydı (deneme anahtarına)
if sys.platform == "win32":
    import winreg
    A = r"Software\RGB Studio Test"
    sistem.kaldirma_kaydi(A)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, A) as h:
        oku = lambda ad: winreg.QueryValueEx(h, ad)[0]
        assert oku("DisplayName") == k.NAME and oku("DisplayVersion") == sistem.APP_VERSION and oku("NoModify") == 1
        assert os.path.isfile(oku("UninstallString").strip('"')) and os.path.isfile(oku("DisplayIcon"))
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, A)
# --- kısayol konunca Windows'un sakladığı eski simge de tazelenir (yoksa kısayol eski logoyla çizilir)
from unittest import mock
from studio import ikon
for modul, koy in ((kurulum, lambda: kurulum.make_shortcut("x.lnk", "x.exe", "")), (ikon, lambda: ikon.create_shortcut()[0])):
    for kod in (0, 1):
        with mock.patch.object(modul.subprocess, "run", return_value=subprocess.CompletedProcess([], kod, "", "")), \
             mock.patch.object(ikon, "ensure_launcher_exe", return_value="x.exe"), mock.patch.object(modul, "simgeleri_tazele") as t:
            assert koy() is (kod == 0) and t.called is (kod == 0)
# --- ekolayzır eklentisi: kuruluysa kaldırılır; olmazsa onarma dosyasının yeri yazılır, kaldırma sürer
from studio import ses_eklenti
for var, hata, beklenen in ((False, "", ""), (True, "", "kaldırıldı"), (True, "izin yok", "Sesi onar.bat")):
    cagri, yazi = [], []
    with mock.patch.object(ses_eklenti, "kurulu", lambda: var), mock.patch.object(ses_eklenti, "calistir", lambda a: cagri.append(a) or hata), \
         mock.patch.object(k, "line", lambda s="": yazi.append(s)):
        k.ses_eklentisini_kaldir()
    assert cagri == ["onar"] * var and len(yazi) == var and beklenen in "".join(yazi), (var, hata)
from studio import kamera
for var, hata, beklenen in ((False, "", ""), (True, "", "kaldırıldı"), (True, "izin yok", "izin yok")):
    cagri, yazi = [], []
    with mock.patch.object(kamera, "kurulu", lambda: var), mock.patch.object(kamera, "calistir", lambda a: cagri.append(a) or hata), \
         mock.patch.object(k, "line", lambda s="": yazi.append(s)):
        k.kamerayi_kaldir()
    assert cagri == ["kaldir"] * var and len(yazi) == var and beklenen in "".join(yazi), (var, hata)
# DLL kullanımdayken (yüklüyken) kaldırma ve yeniden kurma da biter; yarım kurulum kurulu sayılmaz (14.89: kayıt silinip dosya kalıyordu)
import ctypes, uuid, winreg
_kd = tempfile.mkdtemp(dir=td); _hedef = os.path.join(_kd, "RGB Studio Kamera", "kamera.dll"); _anahtar = rf"Software\RGBStudioDeneme{uuid.uuid4().hex}"
_ps = open(os.path.join(kamera.KAYNAK, "kamera_eklentisi.ps1"), encoding="utf-8-sig").read()
for _a, _b in ((r"HKLM:\SOFTWARE\Classes\CLSID", "HKCU:\\" + _anahtar), ("if (-not ([Security", "if ($false -and -not ([Security"), ("$env:ProgramFiles", _kd), ('"FrameServer", "FrameServerMonitor"', '"RGBYokHizmet"')):
    assert _a in _ps, _a; _ps = _ps.replace(_a, _b)      # gerçek kayda, klasöre ve kamera hizmetine dokunulmaz
open(os.path.join(_kd, "b.ps1"), "w", encoding="utf-8-sig").write(_ps); shutil.copy(os.path.join(kamera.KAYNAK, "kamera.dll"), _kd)
def _kam_adim(adim):
    _s = os.path.join(_kd, "sonuc.txt")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(_kd, "b.ps1"), "-Adim", adim, "-Sonuc", _s],
                   creationflags=0x08000000, capture_output=True, timeout=60)
    return open(_s, encoding="utf-8").read()
def _kam_kayit():
    try: winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{_anahtar}\{kamera.CLSID}\InprocServer32")); return True
    except OSError: return False
_k32 = ctypes.WinDLL("kernel32"); _k32.LoadLibraryW.restype = ctypes.c_void_p; _k32.LoadLibraryW.argtypes = [ctypes.c_wchar_p]; _k32.FreeLibrary.argtypes = [ctypes.c_void_p]
_yuklu = []
try:
    assert (_kam_adim("kur"), os.path.isfile(_hedef), _kam_kayit()) == ("tamam", True, True)
    for _adim, _var in (("kur", True), ("kaldir", False), ("kur", True)):
        if os.path.isfile(_hedef): _yuklu.append(_k32.LoadLibraryW(_hedef)); assert _yuklu[-1]
        _oldu = _kam_adim(_adim), os.path.isfile(_hedef), _kam_kayit(); assert _oldu == ("tamam", _var, _var), (_adim, _oldu)
finally:
    for _h in _yuklu: _k32.FreeLibrary(_h)
    _son = _kam_adim("kaldir")
    try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER, _anahtar)
    except OSError: pass
assert _son == "tamam" and not os.path.exists(os.path.dirname(_hedef))      # kilit kalkınca eski kopyalar da silinir
with mock.patch.object(kamera, "DLL", __file__):
    for _c, _var in (("{00021401-0000-0000-C000-000000000046}", True), ("{%s}" % uuid.uuid4(), False)):      # ilki her Windows'ta kayıtlı
        with mock.patch.object(kamera, "CLSID", _c): assert kamera.kurulu() is _var
from studio import ek_ekran
for var, hata, beklenen in ((False, "", ""), (True, "", "kaldırıldı"), (True, "izin yok", "izin yok")):
    cagri, yazi = [], []
    with mock.patch.object(ek_ekran, "AYGIT", __file__ if var else ""), mock.patch.object(ek_ekran, "calistir", lambda a: cagri.append(a) or hata), \
         mock.patch.object(k, "line", lambda s="": yazi.append(s)):
        k.ek_ekrani_kaldir()
    assert cagri == ["kaldir"] * var and len(yazi) == var and beklenen in "".join(yazi), (var, hata)
with mock.patch.object(k, "programi_kapat"), mock.patch.object(k, "powershell", return_value=subprocess.CompletedProcess([], 0, "", "")), \
     mock.patch.object(k, "ses_eklentisini_kaldir") as g, mock.patch.object(k, "kamerayi_kaldir") as g2, mock.patch.object(k, "ek_ekrani_kaldir") as g3, \
     mock.patch.object(k, "oyun_dosyasini_sil") as g4:
    k.close_app(); assert g.called and g2.called and g3.called and g4.called
# --- RGB Studio.exe denemesi yalnızca kurduğumuz paketleri ister (14.77'de kalkan paket kalmıştı: temiz kurulum exe'yi siliyordu)
import kurulum as ku
assert set(ku.EXE_DENEMESI.rpartition("import ")[2].split(", ")) <= {"numpy", "webview"} and {"numpy", "pywebview"} <= {p for p, _ in ku.PACKAGES}
assert ku._check(sys.executable, ku.EXE_DENEMESI) == "OK"
# --- RGB Studio.exe program klasörünün izinlerini alır (12.18: geçici klasörden taşınan exe yalnızca yöneticiye açıktı)
import rgb_studio as r
if sys.platform == "win32" and r._csc():
    d = os.path.join(tempfile.gettempdir(), "rgb_studio_exe_izin_test")        # mkdtemp değil: onun izinleri kısıtlıdır, hatayı gizler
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
# --- tek dosyalık kurucu: içindeki zip klasöre açılır (Türkçe ad ve yol), var olan ayar ve yabancı dosya kalır, zip dışına yazılmaz
if sys.platform == "win32" and r._csc():
    import zipfile
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kurucu"))
    import yap
    def kurucu(ad, dosyalar):
        z, exe = os.path.join(td, ad + ".zip"), os.path.join(td, ad + ".exe")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for y, m in dosyalar.items(): f.writestr("RGB Studio/" + y, m)
        yap.yap(z, "14.5", exe); return exe
    hedef = os.path.join(td, "Programlar Şğı", "RGB Studio"); os.makedirs(os.path.join(hedef, "dosyalar"))
    for y, m in (("dosyalar/ayar.json", "benim"), ("dosyalar/a.py", "eski ve daha uzun")): open(os.path.join(hedef, y), "w").write(m)
    exe = kurucu("iyi", {"Kurulum.bat": "@rem", "dosyalar/": "", "dosyalar/a.py": "yeni", "dosyalar/REHBERİ.txt": "ş"})
    assert subprocess.run([exe, "--cikar", hedef], timeout=60).returncode == 0
    oku = lambda y: open(os.path.join(hedef, y), encoding="utf-8").read()
    assert (oku("dosyalar/a.py"), oku("dosyalar/ayar.json"), oku("dosyalar/REHBERİ.txt"), oku("Kurulum.bat")) == ("yeni", "benim", "ş", "@rem")
    assert subprocess.run([kurucu("kotu", {"../../disari.txt": "x"}), "--cikar", hedef], timeout=60).returncode == 1
    assert not os.path.exists(os.path.join(td, "disari.txt")) and not os.path.exists(os.path.join(td, "Programlar Şğı", "disari.txt"))
shutil.rmtree(td, ignore_errors=True)
# kurulan her paketin sürümü paketler.txt'te sabit
kilit = open(os.path.join(os.path.dirname(kurulum.__file__), "paketler.txt"), encoding="ascii").read().lower()
assert all(f"\n{p.lower()}==" in kilit for p, _ in kurulum.PACKAGES)
print("KURULUM TESTİ OK")
