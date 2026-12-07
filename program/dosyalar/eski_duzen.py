"""eski_duzen: 13.3 öncesi klasör düzeninden (her şey RGB Studio.exe'nin yanında) gelenler için yönlendirme.

Dağıtım zip'inde ana klasöre "rgb_studio.py" adıyla konur (.github/workflows/surum.yml): eski sürümün güncelleyicisi,
eski RGB Studio.exe, kısayol ve otomatik başlatma görevi hâlâ o dosyayı açar. Burası ayarları / logları / runtime'ı
dosyalar/ içine alır ve asıl programı (dosyalar/rgb_studio.py) açar. Program açılınca exe'yi ve görevi yeniler,
sonra bu dosyayı siler (guncelleme.clean_old_layout).
"""
import os
import subprocess
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
YENI = os.path.join(KOK, "dosyalar")

if __name__ == "__main__" and os.path.isfile(os.path.join(YENI, "rgb_studio.py")):
    try:
        sys.path.insert(0, YENI)
        from studio.guncelleme import migrate_old_layout
        migrate_old_layout(KOK, YENI)
    except Exception:
        pass                     # taşınamadıysa program varsayılan ayarlarla yine açılır, sonraki açılışta yeniden dener
    exe = os.path.join(YENI, "runtime", "RGB Studio.exe")
    subprocess.Popen([exe if os.path.isfile(exe) else sys.executable, os.path.join(YENI, "rgb_studio.py"), *sys.argv[1:]],
                     cwd=YENI, creationflags=0x00000008 | 0x00000200, close_fds=True)   # DETACHED | NEW_PROCESS_GROUP
