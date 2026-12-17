"""Telefon kumandasına ev dışından ulaşma (13.23): Cloudflare'in hesapsız "quick tunnel"ı, modemde port açmadan.

`cloudflared` (resmi, sürümü ve özeti sabit) ilk açılışta `runtime/`a iner ve yalnızca bu bilgisayardan erişilen kapıyı
(telefon.Telefon'un uzak sunucusu) https://<rastgele>.trycloudflare.com adresine bağlar. Adres her açılışta değişir:
telefon onu ntfy.sh'ta, adı gizli bir konuya bırakılan imzalı nottan öğrenir ("adres|zaman|HMAC"; içinde eşleşme anahtarı
yoktur). Telefon notu doğrulamadan anahtarını göndermez (android/…/MainActivity.java `uzakSor`).

Bağlı olduğu modüller: ayarlar (APP_DIR), kayit (write_log)
"""

import hashlib
import hmac
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

from .ayarlar import APP_DIR
from .kayit import write_log

# shortcut: sürüm elle yükseltilir (Cloudflare bir yıldan eski sürümü desteklemez); SURUM ile OZET birlikte değişir
SURUM = "2026.12.1"
OZET = "a2d069c637a199e208a83fc38247ae7cccd128d90d2335ed74f31224cb83db3b"
INDIR = f"https://github.com/cloudflare/cloudflared/releases/download/{SURUM}/cloudflared-windows-amd64.exe"
EXE = os.path.join(APP_DIR, "runtime", "cloudflared.exe")
NOT_SERVISI = "https://ntfy.sh/"
NOT_YENILE = 5 * 3600         # ntfy notu 12 saat saklar
_ADRES = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")


def yeni_not():
    """Telefonla paylaşılan konu adı ve imza anahtarı (ayar `phone_note`)."""
    return {"konu": "rgbs-" + secrets.token_hex(16), "anahtar": secrets.token_hex(32)}


def imzala(adres, zaman, anahtar):
    govde = f"{adres}|{int(zaman)}"
    return f"{govde}|{hmac.new(anahtar.encode(), govde.encode(), hashlib.sha256).hexdigest()}"


def _ozet(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        while blok := f.read(1 << 20):
            h.update(blok)
    return h.hexdigest()


def hazirla():
    """cloudflared'ı yoksa indirir; özeti tutmayan dosya hiç çalıştırılmaz."""
    if os.path.isfile(EXE) and _ozet(EXE) == OZET:
        return EXE
    os.makedirs(os.path.dirname(EXE), exist_ok=True)
    parca = EXE + ".parca"
    with urllib.request.urlopen(INDIR, timeout=30) as y, open(parca, "wb") as f:
        while blok := y.read(1 << 20):
            f.write(blok)
    if _ozet(parca) != OZET:
        os.remove(parca)
        raise ValueError("indirilen cloudflared doğrulanamadı")
    os.replace(parca, EXE)
    return EXE


def artik_kapat():
    """Programın aniden kapanmasından kalan cloudflared (yalnızca bizimki)."""
    import psutil
    for p in psutil.process_iter(["name"]):
        try:
            if p.info["name"] == "cloudflared.exe" and os.path.normcase(p.exe()) == os.path.normcase(EXE):
                p.kill()
                p.wait(3)
        except psutil.Error:
            pass


class Tunel:
    """Tüneli açık tutar: süreç düşerse ya da adres yanıt vermezse yenisini kurar, adresi nota yazar."""

    def __init__(self, port, notu):
        self.port, self.notu = port, notu
        self.adres = ""                 # çalıştığı doğrulanmış adres; "" = henüz hazır değil
        self.durum = "Hazırlanıyor…"
        self._dur = threading.Event()
        self._surec = None
        threading.Thread(target=self._run, name="tunel", daemon=True).start()

    def kapat(self):
        self._dur.set()
        self.adres = ""
        if self._surec:
            self._surec.kill()

    def _run(self):
        bekle = 5
        while not self._dur.is_set():
            try:
                if not os.path.isfile(EXE):
                    self.durum = "Cloudflare programı indiriliyor (56 MB)…"
                exe = hazirla()
                artik_kapat()
                if self._bir(exe):
                    bekle = 5
            except Exception as e:
                write_log(f"Uzaktan bağlantı: {e!r}")
            self.adres = ""
            if not self._dur.is_set():
                self.durum = "Bağlantı kurulamadı, yeniden deneniyor…"
            self._dur.wait(bekle)
            bekle = min(300, bekle * 2)

    def _bir(self, exe):
        """Bir tünelin ömrü; adresi en az bir kez çalıştıysa True."""
        self.durum = "Bağlanıyor…"
        s = self._surec = subprocess.Popen([exe, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{self.port}"],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                           errors="replace", creationflags=0x08000000 if sys.platform == "win32" else 0)
        bulundu, geldi, son = [], threading.Event(), []

        def oku():                      # boru dolup süreci durdurmasın diye sonuna kadar okunur
            for satir in s.stderr:
                son[:] = [*son[-4:], satir.strip()]
                m = _ADRES.search(satir)
                if m and not bulundu:
                    bulundu.append(m[0])
                if "Registered tunnel connection" in satir:
                    geldi.set()
            geldi.set()
        threading.Thread(target=oku, daemon=True).start()
        oldu, kotu, notta = False, 0, 0.0
        try:
            if self._dur.is_set():      # kapat, süreç açılırken geldi
                return False
            geldi.wait(60)
            if not bulundu:
                raise OSError("tünel adresi alınamadı: " + " / ".join(son))
            adres = bulundu[0]
            self._dur.wait(8)           # ad DNS'e düşmeden sorulursa "yok" yanıtı dakikalarca önbellekte kalıyor
            while s.poll() is None and not self._dur.is_set():
                if self._ulasiliyor(adres):
                    kotu = 0
                    if not oldu or time.time() - notta > NOT_YENILE:
                        if self._yaz(adres):
                            notta = time.time()
                        oldu, self.adres, self.durum = True, adres, "Hazır"
                elif self._internet():  # internet yokken yenisini kurmak boşuna: cloudflared kendisi yeniden bağlanır
                    kotu += 1
                    if kotu > (3 if oldu else 30):
                        break
                self._dur.wait(20 if oldu else 4)
            return oldu
        finally:
            s.kill()

    @staticmethod
    def _ulasiliyor(adres):
        """Tünel bizim sunucuya varıyor mu? Anahtarsız /adres 401 döner."""
        try:
            urllib.request.urlopen(urllib.request.Request(adres + "/adres", headers={"User-Agent": "Mozilla/5.0"}), timeout=10).close()
        except urllib.error.HTTPError as e:
            return e.code == 401
        except OSError:
            pass
        return False

    @staticmethod
    def _internet():
        try:
            urllib.request.urlopen(NOT_SERVISI + "v1/health", timeout=10).close()
            return True
        except OSError:
            return False

    def _yaz(self, adres):
        try:
            veri = imzala(adres, time.time(), self.notu["anahtar"]).encode()
            urllib.request.urlopen(urllib.request.Request(NOT_SERVISI + self.notu["konu"], data=veri, method="POST",
                                                          headers={"Firebase": "no"}), timeout=15).close()
            return True
        except OSError as e:
            write_log(f"Uzaktan bağlantı adresi bırakılamadı: {e!r}")
            return False
