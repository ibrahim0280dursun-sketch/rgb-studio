# -*- coding: utf-8 -*-
"""RGB Studio'yu kaldırır (Kaldir.bat çalıştırır; Sistem > Programı kaldır ve Windows Ayarlar > Uygulamalar da bunu açar).

Sorular başta sorulur (sorular), sonra kurulumun TERSİ sırayla:
  0) Açık RGB Studio'yu kapatır (fanlar BIOS'a döner); ekolayzır eklentisini Windows'un ses motorundan çıkarır.
  4) Ayarlar > Uygulamalar kaydını ve kısayolları siler (masaüstü, program klasörü, Başlat menüsü).
     Windows açılışında başlatma kaydını (HKCU Run "RGB Studio") ve yönetici görevini siler.
  3) RGB Studio.exe'leri siler (program klasöründeki başlatıcı ve runtime klasörü).
  2) OpenRGB ve PawnIO: kurulum yüklediyse ve istendiyse winget ile kaldırır.
  1) Python paketleri: kurulum yüklediyse ve istendiyse pip ile kaldırır.
  Sonra (istendiyse) ayarlar ve program klasörü, en son da kurulumun yüklediği Python.
Neyi kurulumun yüklediği kurulum_kaydi.json'da yazar. Kayıtta olmayan (senin önceden kurduğun) şeylere dokunmaz.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

from kurulum import programi_kapat

APP_DIR = os.path.dirname(os.path.abspath(__file__))
# 13.3: program dosyaları "dosyalar" klasöründe, RGB Studio.exe bir üstte
ROOT_DIR = os.path.dirname(APP_DIR) if os.path.basename(APP_DIR).lower() == "dosyalar" else APP_DIR
RECORD = os.path.join(APP_DIR, "kurulum_kaydi.json")
NAME = "RGB Studio"
NAMES = {"OpenRGB.OpenRGB": "OpenRGB", "namazso.PawnIO": "PawnIO sürücüsü"}
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
AUTO = "--evet" in sys.argv          # testler / sessiz kaldırma: her soruya "evet"


def line(text=""):
    print(text, flush=True)


def head(text):
    line()
    line("=" * 64)
    line("  " + text)
    line("=" * 64)


def ask(question, default=True):
    if AUTO:
        return True
    hint = "(E/h)" if default else "(e/H)"
    try:
        ans = input(f"  {question} {hint}: ").strip().lower()
    except EOFError:
        return default
    if not ans:
        return default
    return ans in ("e", "evet", "y", "yes")


def run(cmd, **kw):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW,
                              timeout=kw.pop("timeout", 300), **kw)
    except Exception as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))


def powershell(script):
    return run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script])


def load_record():
    try:
        return json.load(open(RECORD, encoding="utf-8"))
    except Exception:
        return {}


def remove(path):
    try:
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)
        else:
            return False
        line(f"     silindi: {path}")
        return True
    except OSError as e:
        line(f"     silinemedi: {path} ({e})")
        return False


# ---------------------------------------------------------------------------------------------- adımlar
def close_app():
    head("1/6  Açık RGB Studio kapatılıyor")
    programi_kapat()                 # önce düzgünce: fan süreci zorla ölürse fanlar son hızında kalır
    me = os.getpid()
    q = ROOT_DIR.replace("'", "''")
    r = powershell(
        "Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne " + str(me) + " -and ("
        "($_.CommandLine -like '*rgb_studio.py*') -or ($_.ExecutablePath -like '" + q + "*RGB Studio.exe')"
        " -or ($_.ExecutablePath -like '" + q + "*TranslucentTB.exe')) } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $_.ProcessId }")
    pids = [p for p in (r.stdout or "").split() if p.isdigit()]
    line(f"  {len(pids)} takılı işlem zorla kapatıldı." if pids else "  Kapalı.")
    ses_eklentisini_kaldir()
    kamerayi_kaldir()
    ek_ekrani_kaldir()
    oyun_dosyasini_sil()


def ses_eklentisini_kaldir():
    """Ekolayzır kurulduysa ses ayarlarını ilk hâline döndürür. Program silinmeden önce: betik onun klasöründe."""
    try:
        from studio import ses_eklenti
        if not ses_eklenti.kurulu():
            return
        hata = ses_eklenti.calistir("onar")
    except Exception as e:
        hata = str(e)
    line(f"  Ekolayzır eklentisi kaldırılamadı ({hata}). Şu dosyayı çalıştır: "
         + os.path.join(os.environ.get("ProgramFiles", ""), "RGB Studio Ses Onarim", "Sesi onar.bat") if hata
         else "  Ekolayzır eklentisi kaldırıldı; Windows'un ses koruması bilgisayar yeniden başlayınca açılır.")


def kamerayi_kaldir():
    """Telefon kamerası kurulduysa Windows'taki eklentisini siler. Program silinmeden önce: betik onun klasöründe."""
    try:
        from studio import kamera
        if not kamera.kurulu():
            return
        hata = kamera.calistir("kaldir")
    except Exception as e:
        hata = str(e)
    line(f"  Telefon kamerası kaldırılamadı ({hata})." if hata else "  Telefon kamerası kaldırıldı.")


def ek_ekrani_kaldir():
    """Ek ekran kurulduysa Windows'tan sürücüsünü kaldırır. Program silinmeden önce: betik onun klasöründe."""
    try:
        from studio import ek_ekran
        if not os.path.isfile(ek_ekran.AYGIT):
            return
        hata = ek_ekran.calistir("kaldir")
    except Exception as e:
        hata = str(e)
    line(f"  Ek ekran sürücüsü kaldırılamadı ({hata})." if hata else "  Ek ekran sürücüsü kaldırıldı.")


def oyun_dosyasini_sil():
    """Oyun ışıkları açıksa CS2'nin klasöründeki dosyamızı siler."""
    try:
        from studio import oyun_isik
        hata = oyun_isik.dosyayi_sil()
    except Exception as e:
        hata = str(e)
    if hata:
        line(f"  {hata}")


def remove_shortcuts_and_autostart():
    head("2/6  Kısayollar ve Windows açılışında başlatma")
    r = powershell("[Environment]::GetFolderPath('Desktop'); [Environment]::GetFolderPath('Programs');"
                   "[Environment]::GetFolderPath('Startup')")
    dirs = [d for d in (r.stdout or "").splitlines() if d.strip()]
    found = False
    for d in [APP_DIR] + dirs:
        found |= remove(os.path.join(d.strip(), NAME + ".lnk"))
    if not found:
        line("  Kısayol bulunamadı.")
    r = run(["reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run", "/v", NAME, "/f"])
    line("  Başlangıç kaydı silindi." if r.returncode == 0 else "  Başlangıç kaydı yok.")
    run(["reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall" + "\\" + NAME, "/f"])      # Ayarlar > Uygulamalar
    run(["reg", "delete", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
         "/v", NAME, "/f"])
    r = run(["schtasks", "/Delete", "/TN", NAME, "/F"])
    if r.returncode == 0:
        line("  Yönetici görevi silindi.")
    elif run(["schtasks", "/Query", "/TN", NAME]).returncode == 0:
        line("  Yönetici görevi silinemedi: Kaldir.bat'ı yönetici olarak çalıştır.")
    else:
        line("  Yönetici görevi yok.")
    # Telefon kumandasının güvenlik duvarı kuralı (kural yoksa hata sayılmaz)
    if run(["netsh", "advfirewall", "firewall", "delete", "rule", "name=RGB Studio Telefon"]).returncode == 0:
        line("  Telefon kumandasının güvenlik duvarı kuralı silindi.")


def remove_exes():
    head("3/6  RGB Studio.exe")
    found = False
    for p in (os.path.join(ROOT_DIR, NAME + ".exe"), os.path.join(APP_DIR, "runtime"),
              os.path.join(APP_DIR, "rgb_studio_custom.ico")):
        found |= remove(p)
    if not found:
        line("  Silinecek exe yok.")


def remove_programs(ids):
    head("4/6  OpenRGB ve PawnIO")
    if not ids:
        line("  Dokunulmadı.")
    for pkg in reversed(ids):          # ters sıra: önce PawnIO, sonra OpenRGB
        line(f"  •  {NAMES[pkg]} kaldırılıyor (Windows izin sorarsa 'Evet' de) ...")
        r = subprocess.run(["winget", "uninstall", "-e", "--id", pkg, "--silent", "--accept-source-agreements"])
        line("     tamam" if r.returncode == 0 else f"     kaldırılamadı (winget kodu {r.returncode})")


def remove_packages(pkgs):
    head("5/6  Python paketleri")
    if not pkgs:
        line("  Dokunulmadı.")
        return
    r = run([sys.executable, "-m", "pip", "uninstall", "-y", *reversed(pkgs)])
    line("  Paketler kaldırıldı." if r.returncode == 0 else "  Bazı paketler kaldırılamadı: " +
         ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:160])


# Silinecek klasörde bunlardan başka bir şey varsa klasör kullanıcınındır: yalnızca içindeki "dosyalar" silinir
KOK_BIZIM = {"dosyalar", "rgb studio.exe", "kurulum.bat", "rgb_studio.py", "rgb studio.lnk", "__pycache__", "desktop.ini"}
DEPO_BIZIM = {"program", "testler", "docs", "android", "ses-eklentisi", "kurucu", "notlar", ".github", ".claude", ".gitignore", "readme.md", "changelog.md", "claude.md", "license",
              "proje notlari.md", "desktop.ini"}


def install_root():
    """Silinecek klasör; None: hiçbiri. En üstteki yalnızca bize ait klasör seçilir: zip'in içi İndirilenler gibi bir yere
    çıkarıldıysa oradaki başka dosyalara dokunulmaz. GitHub'dan indirilen kaynak zip'inde (rgb-studio-main) bütün klasör
    silinir (12.6); .git varsa geliştirme klasörüdür, silinmez."""
    if ROOT_DIR == APP_DIR:                       # klasörün adı değişmiş: neyin bizim olduğu bilinmiyor
        return None
    icinde = lambda d: {x.lower() for x in os.listdir(d)}
    ust = os.path.dirname(ROOT_DIR)
    if ".git" in icinde(ROOT_DIR) | icinde(ust):
        return None
    if not icinde(ROOT_DIR) <= KOK_BIZIM:
        return APP_DIR
    if os.path.basename(ROOT_DIR).lower() == "program" and len(icinde(ust)) > 1 and icinde(ust) <= DEPO_BIZIM:
        return ust
    return ROOT_DIR


def cleanup_script(steps, folder):
    """Kapanınca çalışacak komut dosyası. Klasör, bu pencere (ve onu açan Kaldir.bat) kapanana kadar kullanımda
    olduğu için silinemiyordu (12.5): Temp'e geçilir ve klasör silinene kadar 60 sn boyunca tekrar denenir."""
    lines = ["@echo off", "chcp 65001 >nul", 'cd /d "%TEMP%"', "timeout /t 2 /nobreak >nul"]
    lines += steps
    if folder:
        folder = folder.replace("%", "%%")          # komut dosyasında % değişken sayılır
        lines += ["set /a n=0",
                  ":tekrar",
                  f'if exist "{folder}" rmdir /s /q "{folder}" >nul 2>&1',
                  f'if exist "{folder}" if %n% lss 30 ( set /a n+=1 & timeout /t 2 /nobreak >nul & goto tekrar )',
                  f'if exist "{folder}" ( echo. & echo  Klasor tam silinemedi: "{folder}" & echo  Elle silebilirsin. '
                  "& pause & goto son )"]
    lines += ["echo.", "echo  RGB Studio kaldirildi.", "timeout /t 4 >nul", ":son", 'del "%~f0"']
    cmd = os.path.join(tempfile.gettempdir(), "rgb_studio_kaldir.cmd")
    with open(cmd, "w", encoding="utf-8") as f:          # chcp 65001 sonrası satırlar UTF-8 okunur
        f.write("\r\n".join(lines) + "\r\n")
    return cmd


def sorular(rec):
    """Bütün sorular başta: sonrası kendi başına biter. None: vazgeçildi."""
    if not ask("RGB Studio kaldırılsın mı?"):
        return None
    ids = [i for i in rec.get("winget", []) if i in NAMES]
    c = {"winget": [i for i in ids if ask(f"{NAMES[i]} da kaldırılsın mı? (başka bir program da kullanıyorsa 'h' de)")],
         "paket": [], "klasor": None, "python": None}
    pkgs = list(rec.get("packages", []))
    if pkgs:
        line("  Kurulumun yüklediği Python paketleri: " + ", ".join(pkgs))
        if ask("Bunlar da kaldırılsın mı? (başka Python programların kullanıyorsa 'h' de)"):
            c["paket"] = pkgs
    kok = install_root()
    if kok is None:
        line(f"  Program klasörü silinmeyecek, istersen elle sil: {ROOT_DIR}")
    elif ask(f"Ayarların, loglar ve program klasörü de silinsin mi? (geri alınamaz)\n     {kok}\n "):
        c["klasor"] = kok
    py = rec.get("python")
    if py and ask(f"Kurulum Python'u da yüklemişti ({py}). O da kaldırılsın mı? "
                  "(başka Python programın varsa 'h' de)", default=False):
        c["python"] = py
    return c


def final_cleanup(c):
    """Program klasörü ve Python bu betik çalışırken silinemez: kapanınca çalışacak bir komut dosyası bırakılır."""
    head("6/6  Ayarlar, program klasörü ve Python")
    steps = [f"winget uninstall -e --id {c['python']} --silent --accept-source-agreements"] if c["python"] else []
    if c["klasor"]:
        line(f"  Silinecek: {c['klasor']}")
    if not steps and not c["klasor"]:
        line("  Program klasörü yerinde bırakıldı.")
        return None
    return cleanup_script(steps, c["klasor"])


def main():
    os.system("")
    head("RGB Studio kaldırılıyor")
    if sys.platform != "win32":
        line("  Bu araç yalnızca Windows'ta çalışır.")
        return 1
    c = sorular(load_record())
    if c is None:
        line("  Vazgeçildi, hiçbir şey değişmedi.")
        return 0
    close_app()
    remove_shortcuts_and_autostart()
    remove_exes()
    remove_programs(c["winget"])
    remove_packages(c["paket"])
    cmd = final_cleanup(c)
    head("Bitti")
    line("  Fanlar BIOS ayarına döndü. Işıklar OpenRGB kaldırıldıysa cihazın kendi moduna döner.")
    if cmd:
        line("  Bu pencereyi kapatınca (Enter) kalan dosyalar silinecek.")
        # klasörün dışından (Temp) başlat: kendi çalışma klasörü silinecek klasörü kilitlemesin
        subprocess.Popen(["cmd", "/c", cmd], cwd=tempfile.gettempdir(), creationflags=0x00000010)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        line(f"\n  Kaldırmada beklenmeyen hata: {e}")
        code = 1
    if not AUTO:
        try:
            input("\n  Kapatmak için Enter'a bas...")
        except EOFError:
            pass
    sys.exit(code)
