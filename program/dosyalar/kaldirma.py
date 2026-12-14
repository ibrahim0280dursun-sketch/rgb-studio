# -*- coding: utf-8 -*-
"""RGB Studio'yu kaldırır (Kaldir.bat çalıştırır; Sistem > Programı kaldır da bunu açar).

Kurulumun TERSİ sırayla:
  0) Açık RGB Studio'yu kapatır (fanlar BIOS'a döner).
  4) Kısayolları siler (masaüstü, program klasörü, Başlat menüsü).
     Windows açılışında başlatma kaydını (HKCU Run "RGB Studio") ve yönetici görevini siler.
  3) RGB Studio.exe'leri siler (program klasöründeki başlatıcı ve runtime klasörü).
  2) OpenRGB ve PawnIO: kurulum yüklediyse sorar ve winget ile kaldırır.
  1) Python paketleri: kurulum yüklediyse sorar ve pip ile kaldırır.
  Sonra (sorarak) ayarlar ve program klasörü, en son da kurulumun yüklediği Python.
Neyi kurulumun yüklediği kurulum_kaydi.json'da yazar. Kayıtta olmayan (senin önceden kurduğun) şeylere dokunmaz.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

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
    me = os.getpid()
    q = ROOT_DIR.replace("'", "''")
    r = powershell(
        "Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne " + str(me) + " -and ("
        "($_.CommandLine -like '*rgb_studio.py*') -or ($_.ExecutablePath -like '" + q + "*RGB Studio.exe')"
        " -or ($_.ExecutablePath -like '" + q + "*TranslucentTB.exe')) } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; $_.ProcessId }")
    pids = [p for p in (r.stdout or "").split() if p.isdigit()]
    line(f"  {len(pids)} işlem kapatıldı." if pids else "  Açık RGB Studio yok.")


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


def remove_programs(rec):
    head("4/6  OpenRGB ve PawnIO")
    ids = [i for i in rec.get("winget", []) if i in NAMES]
    if not ids:
        line("  Kurulum bunları yüklememiş (ya da kayıt yok); dokunulmadı.")
        line("  İstersen Ayarlar > Uygulamalar'dan elle kaldırabilirsin.")
        return
    for pkg in reversed(ids):          # ters sıra: önce PawnIO, sonra OpenRGB
        if not ask(f"{NAMES[pkg]} kaldırılsın mı? (başka bir program da kullanıyorsa 'h' de)"):
            continue
        line(f"  •  {NAMES[pkg]} kaldırılıyor (Windows izin sorarsa 'Evet' de) ...")
        r = subprocess.run(["winget", "uninstall", "-e", "--id", pkg, "--silent", "--accept-source-agreements"])
        line("     tamam" if r.returncode == 0 else f"     kaldırılamadı (winget kodu {r.returncode})")


def remove_packages(rec):
    head("5/6  Python paketleri")
    pkgs = list(rec.get("packages", []))
    if not pkgs:
        line("  Kurulum yeni paket yüklememiş (ya da kayıt yok); dokunulmadı.")
        return
    line("  Kurulumun yüklediği paketler: " + ", ".join(pkgs))
    if not ask("Bunlar kaldırılsın mı? (başka Python programların kullanıyorsa 'h' de)"):
        return
    r = run([sys.executable, "-m", "pip", "uninstall", "-y", *reversed(pkgs)])
    line("  Paketler kaldırıldı." if r.returncode == 0 else "  Bazı paketler kaldırılamadı: " +
         ((r.stderr or r.stdout).strip().splitlines() or ["?"])[-1][:160])


def install_root():
    """Silinecek en üst klasör. Program GitHub'dan indirilen zip'ten açıldıysa (rgb-studio-main gibi) program
    klasörünün yanında testler / .github / README.md vb. de durur: o zaman bütün klasör silinir (12.6)."""
    parent = os.path.dirname(ROOT_DIR)
    if os.path.basename(ROOT_DIR).lower() != "program":
        return ROOT_DIR
    markers = ("testler", ".github", "docs", "dagitim", "README.md", "CHANGELOG.md", "CLAUDE.md")
    if sum(os.path.exists(os.path.join(parent, m)) for m in markers) >= 2:
        return parent
    return ROOT_DIR


def cleanup_script(steps, folder):
    """Kapanınca çalışacak komut dosyası. Klasör, bu pencere (ve onu açan Kaldir.bat) kapanana kadar kullanımda
    olduğu için silinemiyordu (12.5): Temp'e geçilir ve klasör silinene kadar 60 sn boyunca tekrar denenir."""
    lines = ["@echo off", "chcp 65001 >nul", 'cd /d "%TEMP%"', "timeout /t 2 /nobreak >nul"]
    lines += steps
    if folder:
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


def final_cleanup(rec):
    """Program klasörü ve Python bu betik çalışırken silinemez: kapanınca çalışacak bir komut dosyası bırakılır."""
    head("6/6  Ayarlar, program klasörü ve Python")
    steps, folder = [], None
    root = install_root()
    what = "program klasörü" if root == ROOT_DIR else f"indirdiğin klasörün tamamı ({os.path.basename(root)})"
    if ask(f"Ayarların, loglar ve {what} de silinsin mi? (geri alınamaz)"):
        folder = root
        line(f"  Silinecek: {root}")
    py = rec.get("python")
    if py and ask(f"Kurulum Python'u da yüklemişti ({py}). O da kaldırılsın mı? "
                  "(başka Python programın varsa 'h' de)", default=False):
        steps.append(f"winget uninstall -e --id {py} --silent --accept-source-agreements")
    if not steps and not folder:
        line("  Program klasörü yerinde bırakıldı.")
        return None
    return cleanup_script(steps, folder)


def main():
    os.system("")
    head("RGB Studio kaldırılıyor")
    if sys.platform != "win32":
        line("  Bu araç yalnızca Windows'ta çalışır.")
        return 1
    if not AUTO and not ask("RGB Studio ve kurulumun yüklediği her şey kaldırılsın mı?"):
        line("  Vazgeçildi.")
        return 0
    rec = load_record()
    close_app()
    remove_shortcuts_and_autostart()
    remove_exes()
    remove_programs(rec)
    remove_packages(rec)
    cmd = final_cleanup(rec)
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
