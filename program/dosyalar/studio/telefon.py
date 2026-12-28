"""Telefon kumandası: yerel ağdaki telefonun tarayıcısından ışıkları yöneten küçük HTTP sunucusu.

Statik telefon sayfasını (arayuz/telefon) sunar ve beyaz listedeki `POST /api/<ad>` çağrılarını Kopru benzeri
bir nesneye iletir. Telefon, 6 haneli kodla bir kez eşleşir; ayarlarda yalnızca anahtarın SHA-256 özeti durur.
Yalnızca özel ağ adreslerinden gelen istekler kabul edilir.

Ev dışından (13.23, `uzak_ac`): yalnızca bu bilgisayara açık ikinci bir kapı, uzak.Tunel onu internete bağlar. Evde yapılan her şey
orada da yapılır; bilgisayarın adı da anahtar ister, eşleşme 6 haneli kodla değil yalnızca QR'daki uzun kodla olur (`kod_uret(uzak=True)`).

Bağlı olduğu modüller: aktarim, ayarlar (APP_DIR), duvar (DosyaIstegi), kayit (write_log), surec (mac), uzak (Tunel), yazitipi (eklenenler)
"""

import base64
import gzip
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from http.server import ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import aktarim
from .ayarlar import APP_DIR
from .duvar import DosyaIstegi
from .kayit import write_log
from .surec import mac
from .tuslar import klavye_yazilari
from .uzak import Tunel
from .yazitipi import eklenenler

# shortcut: ev ağında şifresiz HTTP (dışarısı tünelin HTTPS'i); ağdaki başka cihazlara güvenilmezse TLS
PORT = 46771
IZINLI = frozenset({"tel_yokla", "durum", "guc", "isiklar", "mod_uygula", "isik_tusu", "palet", "kaydirici", "renk_gecis",
                    "sema_yukle", "fan", "fan_ayar", "sec", "bilgisayar", "girdi", "ekranlar", "oyuna_don",
                    "sema_degistir", "ekran_durum", "uygulamalar", "uygulama_simge", "ekranda_ac", "ekranda_kapat", "ekran_ekle", "ekran_sil",
                    "tel_kip_ac", "tel_kip_kaydet", "kip_sil", "ses_durum", "ses_ayar", "ses_cihaz", "tel_birlikte", "ses_giris", "medya", "calan", "sozler", "hava", "zamanla", "tel_eq", "deste", "deste_kaydet", "deste_semalar", "deste_sema_kaydet", "deste_sema_sil",
                    "tel_tuslar", "tel_kisayol", "tel_makro", "tel_anahtarlar", "tel_anahtar", "tel_programlar",
                    "tel_pano_al", "tel_pano_yolla", "tel_indir", "ekran_parlaklik", "ekran_parlaklik_ayar"})
DEGISTIREN = {"guc", "mod_uygula", "isik_tusu", "palet", "kaydirici", "renk_gecis", "sema_yukle", "sema_degistir", "fan_ayar", "sec", "bilgisayar",
              "zamanla", "tel_kip_ac", "tel_kip_kaydet", "kip_sil"}      # sonrasında PC sayfası yenilenir
ISIK = {"guc", "mod_uygula", "isik_tusu", "palet", "kaydirici", "renk_gecis", "sema_yukle", "sema_degistir", "sec", "tel_kip_ac"}      # ışığı değiştiren başındadır (yokluk.py)
KOD_SURE = 120
KOD_DENEME = 5
UZAK_KOD_SURE = 600            # ev dışı: telefon önce uygulamayı indirebilir; kod uzun olduğu için tahmin edilemez
GOVDE_SINIR = 65536
KARE_SINIR = 2 << 20            # kameradan gelen tek JPEG kare
SAYFA_DIR = os.path.join(APP_DIR, "arayuz", "telefon")
_AGLAR = [ipaddress.ip_network(a) for a in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")]


def ozel_ag(ip):
    """Adres özel ağdan (ya da bu bilgisayardan) mı?"""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(a in n for n in _AGLAR)


def yerel_ip():
    """Bu bilgisayarın yerel ağdaki adresi (bulunamazsa 127.0.0.1)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.connect(("10.255.255.255", 1))               # paket gönderilmez, yalnızca yol seçilir
            return u.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def mac_adresi():
    """Yerel ağa bağlı ağ kartının adresi ("AA:BB:CC:DD:EE:FF"): telefon uygulaması bilgisayarı bununla uyandırır."""
    return mac(yerel_ip())


def adresler():
    """Telefonun yazabileceği adresler: bu bilgisayarın özel ağ IP'leri. Bilgisayar adı (pc.local) bilerek yok:
    adı çözmek telefonun tarayıcısına kalıyor, çoğunda "site bulunamadı" hatası veriyordu (13.21)."""
    try:
        ipler = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        ipler = []
    ipler = {i for i in (*ipler, yerel_ip()) if ozel_ag(i) and not i.startswith("127.")}
    return sorted(ipler, key=ipaddress.ip_address)


def guvenlik_duvari(ac):
    """Windows güvenlik duvarında yalnızca aynı yerel ağdan gelene TCP + UDP kuralı ekler (ac) ya da siler.
    Ev ağı Windows'ta "Genel" işaretli olabildiği için kural ağ türüne değil gönderenin adresine bakar.
    Kural eklenemediyse False döner (silme hatası sayılmaz: kural yoksa zaten başarısız olur)."""
    if sys.platform != "win32":
        return True
    tamam = True
    ad = "name=RGB Studio Telefon"
    komutlar = [["netsh", "advfirewall", "firewall", "delete", "rule", ad]]      # önce sil: çift kural olmasın
    if ac:
        komutlar += [["netsh", "advfirewall", "firewall", "add", "rule", ad, "dir=in", "action=allow",
                      "profile=any", "remoteip=localsubnet", f"protocol={p}", f"localport={PORT}"] for p in ("TCP", "UDP")]
    for k in komutlar:
        try:
            c = subprocess.run(k, capture_output=True, timeout=15, creationflags=subprocess.CREATE_NO_WINDOW)
            if c.returncode and "add" in k:
                tamam = False
                write_log(f"Güvenlik duvarı kuralı eklenemedi ({c.returncode}): {c.stdout!r} {c.stderr!r}")
        except Exception as e:
            tamam = False
            write_log(f"Güvenlik duvarı: {e!r}")
    return tamam


def _ozet(anahtar):
    return hashlib.sha256(anahtar.encode()).hexdigest()


def _imza(ham):
    return hashlib.sha256(ham).hexdigest()[:16]


def _cerceve(oku, sinir):
    """Sıradaki WebSocket çerçevesi (ilk bayt, veri); kopma, maskesiz ya da sınırı aşan çerçevede None."""
    bas = oku(2)
    if len(bas) < 2 or not bas[1] & 0x80:
        return None
    n = bas[1] & 0x7F
    if n > 125:
        n = int.from_bytes(oku(2 if n == 126 else 8), "big")
    if n > sinir:
        return None
    maske, veri = oku(4), oku(n)
    if len(maske) < 4 or len(veri) < n:
        return None
    return bas[0], (int.from_bytes(veri, "big") ^ int.from_bytes((maske * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")


class _Akis:
    """WebSocket'in ikili iletileri düz bayt akışı gibi (read / write): tünel kamera ve ek ekranın ham bağlantısını geçirmez."""

    def __init__(self, oku, yaz):
        self._oku, self._yaz, self._kalan = oku, yaz, b""

    def read(self, n):
        while len(self._kalan) < n:
            c = _cerceve(self._oku, KARE_SINIR)
            if c is None or c[0] & 15 == 8:            # koptu ya da kapanış
                break
            if c[0] & 15 < 3:                          # ping / pong akıştan sayılmaz
                self._kalan += c[1]
        ham, self._kalan = self._kalan[:n], self._kalan[n:]
        return ham

    def write(self, ham):
        n = len(ham)
        self._yaz((bytes([0x82, n]) if n < 126 else b"\x82\x7e" + n.to_bytes(2, "big") if n < 65536 else b"\x82\x7f" + n.to_bytes(8, "big")) + ham)


class _Istek(DosyaIstegi):
    timeout = 10   # yavaş ya da boşta bekleyen istemci iş parçacığını sonsuza dek tutmasın
    disable_nagle_algorithm = True      # başlık ve gövde ayrı yazılır: açık kalan bağlantıda gövde onay beklemesin

    def setup(self):
        super().setup()
        # evde bağlantı açık kalır: her istek yeniden bağlanmaz. Tünelde kalmaz: cloudflared tek bağlantıyı ziyaretçiler arasında paylaşır
        self.protocol_version = "HTTP/1.0" if self.server.uzak else "HTTP/1.1"

    def parse_request(self):
        tamam = super().parse_request()
        if tamam and (self.headers.get("Transfer-Encoding") or self.command != "POST" and self.headers.get("Content-Length")):
            self.close_connection = True               # gövdesi okunmayacak: artığı sonraki istek sanılmasın
        return tamam

    def _yanit(self, kod, veri=None, ham=None, tur="application/json; charset=utf-8", etag="", imza=""):
        if ham is None:
            ham = json.dumps(veri, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        if len(ham) > 1024 and "charset" in tur and "gzip" in self.headers.get("Accept-Encoding", ""):      # yalnızca yazı: APK ve resim zaten sıkışık
            ham = gzip.compress(ham, 6)
            self.send_header("Content-Encoding", "gzip")
        if kod not in (204, 304):                      # bunların gövdesi olmaz
            self.send_header("Content-Length", str(len(ham)))
        if kod >= 400:
            self.send_header("Connection", "close")    # gövde okunmadan reddedilmiş olabilir
        if imza:
            self.send_header("X-Imza", imza)
        if etag:
            self.send_header("ETag", f'"{etag}"')
            self.send_header("Cache-Control", "private, no-cache")      # telefon saklar ama her açılışta sorar; Cloudflare saklamaz
        elif self.server.uzak:
            self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(ham)

    def _ag_tamam(self):
        if not self.server.telefon.acik:               # kumanda kapatıldı: açık kalan bağlantı da hizmet almaz
            self.close_connection = True
            return False
        if ozel_ag(self.client_address[0]):
            return True
        self._yanit(403, {"hata": "Bu ağdan erişilemez"})
        return False

    def _anahtarli(self):
        if self.server.telefon._anahtar_gecerli(self.headers.get("X-Anahtar", "")):
            return True
        self._yanit(401, {"hata": "Anahtar gerekli"})
        return False

    def do_GET(self):
        if not self._ag_tamam():
            return
        yol = unquote(urlsplit(self.path).path)
        ad = yol.lstrip("/") or "index.html"
        dosya = ""
        if yol == "/adres":                          # telefon uygulaması: bilgisayarı tanır, kapalıyken MAC ile uyandırır
            if self.server.uzak and not self._anahtarli():
                return
            return self._yanit(200, {"ad": socket.gethostname(), "mac": mac_adresi()})
        kanal = {"/girdi": self._girdi_kanali, "/kamera": self._kamera_kanali, "/ekran": self._ekran_kanali}.get(yol)
        if kanal and self.headers.get("Sec-WebSocket-Key"):
            return kanal()
        if yol.startswith("/indir/"):
            return self._dosya_ver(yol[7:])
        if yol.startswith("/duvar/"):                # temanın duvar kağıdı: adresi yalnızca eşleşmiş telefon bilir (duvar.ANAHTAR)
            return super().do_GET()
        if yol in ("/ortak.css", "/stil.css", "/cizim.css", "/hareket.css", "/hareket.js", "/gorunum.js", "/gercek-hava.js") or quote(ad) in eklenenler().values():      # sonuncusu: fontlar/<dosya>
            dosya = os.path.join(APP_DIR, "arayuz", ad)
        elif ad in os.listdir(SAYFA_DIR):            # klasör düz: saldırganın yazdığı yol dosya sistemine verilmez (UNC / sürücü)
            dosya = os.path.join(SAYFA_DIR, ad)
        if not dosya or not os.path.isfile(dosya):
            return self._yanit(404, {"hata": "Bulunamadı"})
        tur = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
               ".png": "image/png", ".apk": "application/vnd.android.package-archive"}.get(
            os.path.splitext(dosya)[1], "application/octet-stream")
        with open(dosya, "rb") as f:
            ham = f.read()
        if ad == "index.html":                       # tema sayfanın içinde gider: ilk karede, eşleşmeden önce de PC teması
            g = {k: v for k, v in self.server.telefon.kopru._gorunum(telefondan=True).items() if k != "duvar"}
            ham = ham.replace(b"/*GORUNUM*/null", json.dumps(g).replace("<", "\\u003c").encode())
        etag = _imza(ham)
        ayni = etag in self.headers.get("If-None-Match", "")      # içerir: Cloudflare başına W/ ekleyebilir
        self._yanit(304 if ayni else 200, ham=b"" if ayni else ham, tur=tur, etag=etag)

    def _ileti(self):
        """WebSocket'ten sıradaki metin iletisi; kapanış, kopma ya da beklenmeyen çerçevede None."""
        c = _cerceve(self.rfile.read, GOVDE_SINIR)
        return json.loads(c[1]) if c and c[0] == 0x81 else None      # tek parça metin: sayfamız başka türlü yollamaz

    def _kanal_ac(self, **basliklar):
        """Açık kalan kanalın yanıt başlıkları; dönüş: okunacak ve yazılacak akış. Evdeki uygulama düz POST, tünel WebSocket kullanır."""
        anahtar = self.headers.get("Sec-WebSocket-Key")
        if anahtar:
            self.protocol_version = "HTTP/1.1"         # tünel kapısında 1.0'dır (setup), WebSocket 1.1 ister
            self.send_response(101)
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            ozet = hashlib.sha1((anahtar + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
            self.send_header("Sec-WebSocket-Accept", base64.b64encode(ozet).decode())
        else:
            self.send_response(200)
        for ad, deger in basliklar.items():
            self.send_header(ad.replace("_", "-"), deger)
        self.end_headers()
        return (_Akis(self.rfile.read, self.wfile.write),) * 2 if anahtar else (self.rfile, self.wfile)

    def _girdi_kanali(self):
        """Fare / klavye olayları açık kalan tek bağlantıdan (WebSocket) akar: her hareket yeni bağlantı ve yanıt beklemez.
        İlk ileti anahtar, sonrakiler `Kopru.girdi` olay listesi; yalnızca hata yanıtlanır."""
        self.close_connection = True                   # kanal bitince bağlantı da biter
        self._kanal_ac()
        tel = self.server.telefon
        try:
            anahtar = str(self._ileti())
            self.connection.settimeout(60)             # dokunulmayınca kapanır, telefon gerekince yeniden açar
            while tel._anahtar_gecerli(anahtar):
                olaylar = self._ileti()
                if olaylar is None or not tel.acik or not tel._anahtar_gecerli(anahtar):      # beklerken kapatıldı / unutuldu
                    return
                try:
                    tel.kopru.girdi(olaylar)
                except Exception as e:
                    if not isinstance(e, PermissionError) or e.errno:
                        write_log(f"Telefon girdi: {e!r}")
                    ham = json.dumps({"hata": str(e)[:100]}, ensure_ascii=False).encode()[:65535]
                    self.wfile.write(b"\x81" + (bytes([len(ham)]) if len(ham) < 126 else b"\x7e" + len(ham).to_bytes(2, "big")) + ham)
        except (OSError, ValueError, RecursionError):
            pass                                       # koptu, sustu ya da bozuk ileti

    def _kamera_kanali(self):
        """Telefonun kamerası (android/…/Kamera.java): kareler açık kalan tek bağlantıdan akar. Kare: 4 bayt boy, 1 bayt dönüş
        (x 90 derece, saat yönünde), JPEG. Her kareye 1 bayt onay gider; telefon evde onaysız yenisini, ev dışında 4'ten
        fazlasını yollamaz: yavaş ağda gecikme birikmez.
        Onay kare çözülmeden gider: burada çözülürken sonraki yola çıkar."""
        self.close_connection = True
        if not self._anahtarli():
            return
        tel, anahtar = self.server.telefon, self.headers["X-Anahtar"]
        kamera = tel.kopru._kamera

        def kes():                                     # başka iş parçacığından; Windows bekleyen okumayı hemen uyandırmaz: yayın burada bırakılır
            kamera.birak(kes)
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        if hata := kamera.al(tel.anahtarin_adi(anahtar), kes):
            return self._yanit(409, {"hata": hata})
        try:
            giris, cikis = self._kanal_ac()
            while tel.acik and tel._anahtar_gecerli(anahtar):
                bas = giris.read(5)
                boy = int.from_bytes(bas[:4], "big")
                if len(bas) < 5 or not 0 < boy <= KARE_SINIR:
                    return
                ham = giris.read(boy)
                if len(ham) < boy:
                    return
                cikis.write(b"\1")
                kamera.kare(kes, ham, bas[4])
        except (OSError, ValueError, SyntaxError) as e:      # koptu ya da bozuk kare (PIL)
            if not isinstance(e, (ConnectionError, TimeoutError)):
                write_log(f"Telefon kamerası: {e!r}")
        finally:
            kamera.birak(kes)

    def _ekran_kanali(self):
        """Telefon ek ekran (android/…/EkEkran.java): bilgisayardan 4 bayt boy, 1 bayt tür (0 video karesi, 1 hata yazısı), veri;
        telefondan 2 bayt boy ve dokunma olayları (JSON), boy 0 ise bir kare alındı (ek_ekran.EkEkran.onay)."""
        self.close_connection = True
        if not self._anahtarli():
            return
        tel, anahtar, ekran = self.server.telefon, self.headers["X-Anahtar"], self.server.telefon.kopru._ek_ekran
        try:
            en, boy = (int(parse_qs(urlsplit(self.path).query)[k][0]) for k in ("en", "boy"))
        except (KeyError, ValueError):
            return self._yanit(400, {"hata": "Ekran boyu gerekli"})
        bitti, yaz = threading.Event(), threading.Lock()

        def kes():
            bitti.set()
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        def yolla(tur, ham):
            with yaz:
                cikis.write(len(ham).to_bytes(4, "big") + bytes([tur]) + ham)

        def dokunma():
            try:
                son_hata = ""
                while len(bas := giris.read(2)) == 2:
                    n = int.from_bytes(bas, "big")
                    if not n:
                        ekran.onay()
                        continue
                    ham = giris.read(n)
                    if len(ham) < n or not tel.acik or not tel._anahtar_gecerli(anahtar):
                        break
                    try:
                        tel.kopru._ek_ekran_girdi(json.loads(ham))
                    except Exception as e:
                        if str(e) != son_hata:         # aynı yazı her parmak hareketinde gitmesin
                            son_hata = str(e)
                            yolla(1, son_hata[:200].encode())
            except (OSError, ValueError):
                pass                                   # koptu
            kes()
        try:
            hata = ekran.ac(tel.anahtarin_adi(anahtar), kes, en, boy, self.server.uzak)
        except ValueError as e:
            return self._yanit(400, {"hata": str(e)})
        if hata:
            return self._yanit(409, {"hata": hata})
        try:
            giris, cikis = self._kanal_ac(X_Tuslar=json.dumps(klavye_yazilari()))      # uygulamadaki klavye; 2.10 ve öncesi okumaz
            threading.Thread(target=dokunma, daemon=True).start()
            for kare in ekran.kareler(lambda: not bitti.is_set() and tel.acik and tel._anahtar_gecerli(anahtar)):
                yolla(0, kare)
        except (OSError, ValueError) as e:
            if not isinstance(e, (ConnectionError, TimeoutError)) and not bitti.is_set():
                write_log(f"Ek ekran: {e!r}")
                try:
                    yolla(1, str(e)[:200].encode())
                except OSError:
                    pass
        finally:
            kes()
            ekran.kapat(kes)

    def _dosya_al(self):
        """Telefondan dosya: gövde dosyanın kendisidir, belleğe alınmadan parça parça diske akar. Ad `X-Dosya-Adi`nda (encodeURIComponent)."""
        self.close_connection = True                   # reddedilen gövde okunmadan kalabilir
        tel, anahtar = self.server.telefon, self.headers.get("X-Anahtar", "")
        boy = self.headers.get("Content-Length") or ""
        boy = int(boy) if boy.isascii() and boy.isdigit() and len(boy) < 16 else -1

        def ret(kod, hata):                            # biraz okunur: okunmadan kapanınca Windows bağlantıyı sıfırlar, yanıt kaybolabilir
            try:
                self.connection.settimeout(1)          # aktarım yarıda kesildiyse gövdenin kalanı hiç gelmeyebilir
                self.rfile.read(min(max(boy, 0), 1 << 20))
            except OSError:
                pass
            self.connection.settimeout(self.timeout)
            self._yanit(kod, {"hata": hata})

        def izin():
            tel.kopru._aktarim_izni()
            if not tel.acik or not tel._anahtar_gecerli(anahtar):
                raise PermissionError("Eşleşme geçersiz")
        if not tel._anahtar_gecerli(anahtar):
            return ret(401, "Anahtar gerekli")
        sinir = aktarim.UZAK_SINIR if self.server.uzak else aktarim.SINIR
        try:
            izin()
            if boy < 0:
                return ret(400, "Dosyanın boyu bilinmiyor")
            if boy > sinir:
                return ret(413, "Dosya çok büyük")
            if not aktarim.yer_var(boy):
                return ret(507, "Bilgisayarda yer yok")
            self.connection.settimeout(30)             # mobil ağ kısa süre susabilir
            ad = aktarim.yaz(unquote(self.headers.get("X-Dosya-Adi", "")), boy, self.rfile.read1, izin)
        except PermissionError as e:
            if e.errno:                                # klasöre yazılamadı: iznin kapalı olması değil
                write_log(f"Telefondan dosya: {e!r}")
            return ret(500, "Dosya yazılamadı") if e.errno else ret(403, str(e))
        except (ConnectionError, TimeoutError):
            return                                     # telefon vazgeçti ya da koptu
        except OSError as e:
            write_log(f"Telefondan dosya: {e!r}")
            return ret(500, "Dosya yazılamadı")
        tel.kopru._dosya_geldi(ad)
        self._yanit(200, {"ad": ad})

    def _dosya_ver(self, bilet):
        """Bilgisayarda seçilen dosya, süreli adresinden (aktarim.Aktarim.bilet). Aynı adres iki kez istenir: uygulama indirmeyi tarayıcıya devreder."""
        tel, basladi = self.server.telefon, False

        def izin():
            tel.kopru._aktarim_izni()
            if not tel.acik or telefon not in tel.telefonlar():
                raise PermissionError("Eşleşme geçersiz")
        yol, telefon = tel.kopru._aktarim.biletin(bilet)
        if not yol or telefon not in tel.telefonlar():
            return self._yanit(404, {"hata": "İndirme adresinin süresi doldu"})
        try:
            izin()
            with open(yol, "rb") as f:
                boy = os.fstat(f.fileno()).st_size
                if boy > (aktarim.UZAK_SINIR if self.server.uzak else aktarim.SINIR):
                    return self._yanit(413, {"hata": "Dosya çok büyük"})
                self.close_connection = basladi = True           # yarıda kesilirse artanı yanıt sanılmasın
                self.send_response(200)
                for ad, deger in (("Content-Type", "application/octet-stream"), ("Content-Length", str(boy)), ("Cache-Control", "no-store"), ("Connection", "close"),
                                  ("X-Content-Type-Options", "nosniff"), ("Content-Disposition", "attachment; filename*=UTF-8''" + quote(os.path.basename(yol), safe=""))):
                    self.send_header(ad, deger)
                self.end_headers()
                while boy and (ham := f.read(min(aktarim.PARCA, boy))):
                    izin()
                    self.wfile.write(ham)
                    boy -= len(ham)
        except PermissionError as e:
            if not basladi:                            # başlık gitmediyse
                self._yanit(403, {"hata": "Dosya açılamadı" if e.errno else str(e)})
        except (ConnectionError, TimeoutError):
            pass                                       # telefon vazgeçti
        except OSError as e:
            write_log(f"Telefona dosya: {e!r}")
            if not basladi:
                self._yanit(404, {"hata": "Dosya açılamadı"})

    def _govde(self):
        """(ham gövde, sınır aşıldı mı). Aşırı gövde okunmaz, en çok 1 MB boşa okunur."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0:
                raise ValueError
            if n > GOVDE_SINIR:
                self.rfile.read(min(n, 1 << 20))
                return b"", True
            return self.rfile.read(n), False
        except OSError:                                # zaman aşımı: eksik gövde
            raise ValueError("gövde okunamadı")

    def do_POST(self):
        if not self._ag_tamam():
            return
        tel = self.server.telefon
        yol = urlsplit(self.path).path
        if yol == "/kamera" and not self.server.uzak:      # tünelden: do_GET, WebSocket
            return self._kamera_kanali()
        if yol == "/ekran" and not self.server.uzak:
            return self._ekran_kanali()
        if yol == "/dosya":
            return self._dosya_al()
        try:
            self.govde = self._govde()                 # reddedilecek olsa da önce okunur: okunmadan kapanınca Windows bağlantıyı sıfırlar, yanıt kaybolabilir
        except ValueError:
            return self._yanit(400, {"hata": "Gövde okunamadı"})
        if yol == "/esles":
            return tel._esles(self)
        if not yol.startswith("/api/"):
            return self._yanit(404, {"hata": "Bulunamadı"})
        ad = yol[5:]
        if not self._anahtarli():
            return
        if ad not in IZINLI:
            return self._yanit(403, {"hata": "İzin yok"})
        try:
            ham, buyuk = self.govde
            if buyuk:
                return self._yanit(413, {"hata": "Gövde çok büyük"})
            args = json.loads(ham or b"[]")
            if not isinstance(args, list):
                raise ValueError
        except (ValueError, RecursionError):
            return self._yanit(400, {"hata": "Gövde JSON liste olmalı"})
        try:
            tel.arayan.ad = tel.anahtarin_adi(self.headers.get("X-Anahtar", ""))
            sonuc = getattr(tel.kopru, ad)(*args)
            ham = json.dumps(sonuc, ensure_ascii=False).encode("utf-8")
        except Exception as e:
            if not isinstance(e, PermissionError) or e.errno:      # "izin verilmedi" yanıtı hata değil: her parmak hareketinde yazılmasın
                write_log(f"Telefon /api/{ad}: {e!r}")
            return self._yanit(500, {"hata": str(e)})
        imza = _imza(ham)                              # telefon elindeki yanıtın imzasını yollar: aynıysa gövde gitmez
        if self.headers.get("X-Imza") == imza:
            self._yanit(204, ham=b"")
        else:
            self._yanit(200, ham=ham, imza=imza)
        if ad in DEGISTIREN:
            tel.degisti()
        if ad in ISIK:
            tel.basinda()


class _Sunucu(ThreadingHTTPServer):
    allow_reuse_address = False   # Windows'ta SO_REUSEADDR ikinci bağlanmaya izin verir; port doluysa hata istiyoruz
    uzak = False                  # internete açılan kapı mı (Telefon.uzak_ac)


class Telefon:
    def __init__(self, kopru, s, kaydet, degisti=lambda: None, host="0.0.0.0", port=PORT, basinda=lambda: None):
        self.kopru, self.s, self.kaydet, self.degisti, self.basinda = kopru, s, kaydet, degisti, basinda
        self.host, self.port = host, port
        self.acik = False
        self._sunucu = None
        self._kilit = threading.Lock()
        self.arayan = threading.local()        # .ad: o anki isteği yollayan telefon (ızgara telefona göre değişir)
        self._kod, self._kod_bitis, self._kod_deneme, self._kod_uzak = None, 0, 0, False
        self._udp = None
        self._uzak = self.tunel = None

    def baslat(self, deneme=10):
        """Sunucuyu açar; hata metni ya da None döner. Port 0: sistem boş numara seçer (testler)."""
        istenen = self.port
        try:
            self._sunucu = _Sunucu((self.host, self.port), _Istek)
            self.port = self._sunucu.server_address[1]
            self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._udp.bind((self.host, self.port))
        except OSError as e:
            sunucu, self._sunucu = self._sunucu, None
            if sunucu:
                sunucu.server_close()
            self.port = istenen
            if istenen == 0 and deneme > 1:      # sistemin verdiği TCP numarası UDP'de dolu olabilir: başka numara
                return self.baslat(deneme - 1)
            write_log(f"Telefon sunucusu açılamadı: {e!r}")
            return f"{istenen} numaralı port kullanımda"
        self._sunucu.telefon = self
        self.acik = True
        threading.Thread(target=self._sunucu.serve_forever, daemon=True).start()
        threading.Thread(target=self._bul, args=(self._udp,), daemon=True).start()
        return None

    def uzak_ac(self, notu):
        """Ev dışından erişim: 127.0.0.1'de ayrı kapı + onu internete bağlayan tünel."""
        if self.tunel:
            return
        self._uzak = _Sunucu(("127.0.0.1", 0), _Istek)
        self._uzak.telefon, self._uzak.uzak = self, True
        threading.Thread(target=self._uzak.serve_forever, daemon=True).start()
        self.tunel = Tunel(self._uzak.server_address[1], notu)

    def uzak_kapat(self):
        tunel, self.tunel = self.tunel, None
        sunucu, self._uzak = self._uzak, None
        if tunel:
            tunel.kapat()
        if sunucu:
            sunucu.shutdown()
            sunucu.server_close()

    def _bul(self, udp):
        """Telefon "rgbstudio?" diye seslenirse bilgisayarın adını yanıtlar (adres yazmadan bulma)."""
        while True:
            try:
                veri, kaynak = udp.recvfrom(64)
            except OSError:
                return                                  # durdur soketi kapattı
            if veri == b"rgbstudio?" and ozel_ag(kaynak[0]):
                try:
                    udp.sendto(b"rgbstudio!" + socket.gethostname().encode(), kaynak)
                except OSError:
                    pass

    def durdur(self):
        self.uzak_kapat()
        sunucu, self._sunucu, self.acik = self._sunucu, None, False
        udp, self._udp = self._udp, None
        with self._kilit:
            self._kod = None                           # kapatıp açınca eski kod geçerli kalmasın
        if udp:
            udp.close()
        if sunucu:
            sunucu.shutdown()
            sunucu.server_close()

    def kod_uret(self, uzak=False):
        """Tek kullanımlık eşleşme kodu. uzak: yalnızca ev dışı kapısında geçer; internete açık olduğu için elle yazılan 6 hane değil, QR'daki 96 bit."""
        with self._kilit:
            self._kod = secrets.token_urlsafe(12) if uzak else f"{secrets.randbelow(10**6):06d}"
            self._kod_bitis, self._kod_deneme, self._kod_uzak = time.time() + (UZAK_KOD_SURE if uzak else KOD_SURE), 0, uzak
            return self._kod

    def telefonlar(self):
        return [t["ad"] for t in self.s.get("phone_tokens", [])]

    def unut(self, ad):
        with self._kilit:
            self.s["phone_tokens"] = [t for t in self.s.get("phone_tokens", []) if t["ad"] != ad]
            self.kaydet()

    def izgara_yaz(self, ad, deste):
        """Telefonun kendi ızgarası; None: ortak ızgaraya döner. Kaydetmek çağırana kalır."""
        with self._kilit:
            self.s["phone_tokens"] = [{**{k: v for k, v in t.items() if k != "deste"}, **({"deste": deste} if deste else {})} if t["ad"] == ad else t
                                      for t in self.s.get("phone_tokens", [])]

    def ad_degistir(self, eski, yeni):
        """Telefonun adını değiştirir; hata metni ya da None."""
        yeni = str(yeni or "").strip()[:40]
        with self._kilit:
            if not yeni or yeni == eski:
                return None
            if yeni in self.telefonlar():
                return f'"{yeni}" adında bir telefon zaten var'
            self.s["phone_tokens"] = [{**t, "ad": yeni} if t["ad"] == eski else t for t in self.s.get("phone_tokens", [])]
            self.kaydet()

    def anahtarin_adi(self, anahtar):
        """Anahtarın telefonu; geçersizse ""."""
        ozet = _ozet(anahtar)
        return next((t["ad"] for t in self.s.get("phone_tokens", []) if hmac.compare_digest(ozet, t["ozet"])), "")

    def _anahtar_gecerli(self, anahtar):
        return bool(self.anahtarin_adi(anahtar))

    def _esles(self, istek):
        try:
            ham, buyuk = istek.govde
            veri = {} if buyuk else json.loads(ham or b"{}")
            kod, ad = str(veri.get("kod", "")), str(veri.get("ad", ""))
        except (ValueError, RecursionError, AttributeError):
            return istek._yanit(400, {"hata": "Gövde JSON olmalı"})
        with self._kilit:
            gecerli = self._kod is not None and time.time() < self._kod_bitis and self._kod_uzak == istek.server.uzak      # her kapının kodu ayrı
            if gecerli and hmac.compare_digest(kod.encode(), self._kod.encode()):
                self._kod = None                       # tek kullanımlık
            else:
                if gecerli and not self._kod_uzak:     # uzun kodda sayılmaz: internetteki biri yanlış deneyip iptal ettiremesin
                    self._kod_deneme += 1
                    if self._kod_deneme >= KOD_DENEME:
                        self._kod = None
                return istek._yanit(403, {"hata": "Kod yanlış ya da süresi dolmuş"})
        ad = ad.strip()[:40] or "Telefon"
        anahtar = secrets.token_urlsafe(32)
        with self._kilit:                              # ad seçimi, ekleme ve kayıt unut ile bölünmesin
            var = set(self.telefonlar())
            yeni, n = ad, 1
            while yeni in var:
                n += 1
                yeni = f"{ad} {n}"
            self.s["phone_tokens"] = [*self.s.get("phone_tokens", []), {"ad": yeni, "ozet": _ozet(anahtar)}]   # DEFAULTS listesi değişmesin
            self.kaydet()
        # ev dışında uygulama bilgisayarı ağda bulmadı: adını buradan öğrenir
        istek._yanit(200, {"anahtar": anahtar, **({"ad": socket.gethostname(), "mac": mac_adresi()} if istek.server.uzak else {})})
