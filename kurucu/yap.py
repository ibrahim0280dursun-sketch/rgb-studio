"""Tek dosyalık kurucuyu derler: python kurucu/yap.py <dağıtım zip'i> <sürüm> <çıkacak exe>  (surum.yml çalıştırır, yalnızca Windows)."""
import os
import subprocess
import sys
import tempfile

BURASI = os.path.dirname(os.path.abspath(__file__))
IKON = os.path.join(os.path.dirname(BURASI), "program", "dosyalar", "rgb_studio_exe.ico")


def yap(zip_yolu, surum, cikti):
    csc = os.path.join(os.environ["WINDIR"], r"Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    with tempfile.TemporaryDirectory() as d:
        kaynak = os.path.join(d, "Kurucu.cs")
        with open(os.path.join(BURASI, "Kurucu.cs"), encoding="utf-8") as f, open(kaynak, "w", encoding="utf-8-sig") as g:
            g.write(f.read().replace("@VER@", surum))
        subprocess.run([csc, "/nologo", "/target:winexe", "/optimize+", f"/out:{os.path.abspath(cikti)}", f"/win32icon:{IKON}",
                        f"/resource:{os.path.abspath(zip_yolu)},paket.zip", "/r:System.IO.Compression.dll", "/r:System.Windows.Forms.dll",
                        kaynak], check=True)


if __name__ == "__main__":
    yap(*sys.argv[1:4])
