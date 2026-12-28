"""Oyuna tepki veren ışıklar: CS2'nin resmî Game State Integration verisi. Oyun, cfg klasöründeki dosyada yazan adrese kendi
durumunu gönderir; oyunun belleği, süreci ya da ekranı okunmaz. Ayarlar "oyun_isik" ve "oyun_tepki"; açılınca dosya yazılır ve sunucu
(yalnızca 127.0.0.1) başlar, kapatılınca ikisi de kalkar. Motor her karede OYUN.katman'ı modun üstüne karıştırır.

Bağlı olduğu modüller: duvar (steam_kutuphaneleri)
"""

import hmac
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .duvar import steam_kutuphaneleri

OYUN_PORT = 46772         # sabit: oyun adresi yalnızca açılırken okur
CS2_NO = 730
CS2_DOSYA = "gamestate_integration_rgbstudio.cfg"
OYUN_SUS = 6.0            # sn; oyun 2 sn'de bir haber verir, bu kadar susarsa kapanmıştır
EN_COK_BAYT = 65536
CAN_RENGI = (255, 0, 0)
# olay -> (renk, sönme süresi sn); aynı anda olanlarda sonraki üstte kalır
OYUN_OLAYLARI = {
    "kazandi": ((0, 255, 60), 1.5), "kaybetti": ((150, 0, 255), 1.5), "bomba": ((255, 110, 0), 1.0),
    "oldurme": ((0, 200, 255), 0.6), "olum": ((255, 255, 255), 1.5),
}
OLAY_AYARI = {"kazandi": "raunt", "kaybetti": "raunt"}      # ötekilerin ayarı kendi adıyla
OYUN_TEPKILERI = (("bomba", "Bomba"), ("can", "Can"), ("oldurme", "Öldürme"), ("olum", "Ölüm"), ("raunt", "Raunt"))


def cs2_klasorleri():
    """CS2'nin cfg klasörleri (birden fazla Steam kütüphanesi olabilir)."""
    return [k for y in steam_kutuphaneleri()
            if os.path.isdir(k := os.path.join(y, "steamapps", "common", "Counter-Strike Global Offensive", "game", "csgo", "cfg"))]


def dosyayi_sil():
    """Oyunun klasörüne koyduğumuz dosyayı siler; dönüş: hata metni ya da ""."""
    for k in cs2_klasorleri():
        yol = os.path.join(k, CS2_DOSYA)
        try:
            os.remove(yol)
        except FileNotFoundError:
            pass
        except OSError as e:
            return f"Oyunun klasöründeki dosya silinemedi: {yol} ({e.strerror})"
    return ""


def _al(d, *yol):
    for k in yol:
        d = d.get(k) if isinstance(d, dict) else None
    return d


class OyunIsigi:
    def __init__(self):
        self.hata = ""
        self._ayar = {}
        self._sunucu = None
        self._kilit = threading.Lock()           # açma / kapama
        self._veri_kilidi = threading.Lock()     # istekler ayrı iş parçacıklarında gelir
        self._sifirla()

    def _sifirla(self):
        self._son = float("-inf")                # son geçerli verinin anı (perf_counter, motorun saati)
        self._can = self._oldurme = self._bomba = self._kazanan = self._takim = None
        self._olaylar = {}

    # ---- açma / kapama ----
    def uygula(self, ayar, wake):
        """Ayarı uygular: açıksa sunucu ve dosya, kapalıysa ikisi de yok. Dönüş (ve self.hata): hata metni ya da ""."""
        with self._kilit:
            self._ayar = dict(ayar)
            self.hata = self._ac(ayar, wake) if ayar.get("acik") else self._kapat()
        wake.set()
        return self.hata

    def _ac(self, ayar, wake):
        klasorler = cs2_klasorleri()
        if not klasorler:
            return "CS2 bulunamadı. Oyunu kurduktan sonra kapatıp yeniden aç."
        try:
            if self._sunucu is None:
                self._sunucu = _Sunucu(("127.0.0.1", OYUN_PORT), _Istek)
                threading.Thread(target=self._sunucu.serve_forever, daemon=True, name="oyun ışığı").start()
            self._sunucu.oyun, self._sunucu.wake = self, wake
        except OSError as e:
            return f"Oyundan veri alınamıyor, {OYUN_PORT} numaralı port kullanılıyor ({e.strerror})."
        metin = ('"RGB Studio"\n{\n'
                 f' "uri" "http://127.0.0.1:{self._sunucu.server_address[1]}/"\n'
                 ' "timeout" "2.0"\n "buffer" "0.1"\n "throttle" "0.1"\n "heartbeat" "2.0"\n'
                 f' "auth" {{ "token" "{ayar["anahtar"]}" }}\n'
                 ' "data" { "provider" "1" "round" "1" "player_id" "1" "player_state" "1" }\n}\n')
        try:
            with open(os.path.join(klasorler[0], CS2_DOSYA), "w", encoding="utf-8") as f:
                f.write(metin)
        except OSError as e:
            self._kapat()
            return f"Oyunun klasörüne dosya yazılamadı: {klasorler[0]} ({e.strerror})"
        return ""

    def _kapat(self):
        if self._sunucu is not None:
            self._sunucu.shutdown()
            self._sunucu.server_close()
            self._sunucu = None
        with self._veri_kilidi:
            self._sifirla()
        return dosyayi_sil()

    # ---- veri ----
    def isle(self, d, now):
        """Oyunun gönderdiği durum (çözülmüş JSON). Anahtarı ya da biçimi tutmayan veri işlenmez: False."""
        anahtar, gelen = self._ayar.get("anahtar"), _al(d, "auth", "token")
        if not self._ayar.get("acik") or not anahtar or not isinstance(gelen, str) or not hmac.compare_digest(gelen.encode("utf-8", "replace"), anahtar.encode()):
            return False
        ben, can, oldurme = _al(d, "provider", "steamid"), _al(d, "player", "state", "health"), _al(d, "player", "state", "round_kills")
        if _al(d, "provider", "appid") != CS2_NO or not isinstance(ben, str) or \
                any(x is not None and (type(x) is not int or not 0 <= x <= 100) for x in (can, oldurme)):
            return False
        kendim = _al(d, "player", "steamid") == ben          # ölünce izlenen oyuncunun verisi gelir
        bomba, kazanan, takim = _al(d, "round", "bomb"), _al(d, "round", "win_team"), _al(d, "player", "team")
        with self._veri_kilidi:
            yeni = now - self._son > OYUN_SUS                # oyun yeni açıldı: süren durum olay sayılmaz
            if yeni:
                self._sifirla()
            self._son = now
            if kendim:
                if can == 0 and self._can:
                    self._olaylar["olum"] = now
                if oldurme is not None:
                    if self._oldurme is not None and oldurme > self._oldurme:
                        self._olaylar["oldurme"] = now
                    self._oldurme = oldurme
                if takim in ("CT", "T"):
                    self._takim = takim
            self._can = can if kendim else None
            if bomba != self._bomba and bomba in ("planted", "exploded", "defused") and not yeni:
                self._olaylar["bomba"] = now
            if kazanan != self._kazanan and kazanan in ("CT", "T") and self._takim and not yeni:
                self._olaylar["kazandi" if kazanan == self._takim else "kaybetti"] = now
            self._bomba, self._kazanan = bomba, kazanan
        return True

    def katman(self, now):
        """Motor: modun üstüne sırayla karışacak [(renk, oran 0-1, yanmayan bölgeler)]; oyun kapalıysa boş. Ölüyken can kırmızısı yoktur."""
        if now - self._son > OYUN_SUS:
            return []
        ayar, can, cikti = self._ayar, self._can, []
        if can and can < 100 and ayar.get("can"):
            cikti.append((CAN_RENGI, 1 - can / 100, ayar["haric"]["can"]))
        for ad, (renk, sure) in OYUN_OLAYLARI.items():
            yas, tepki = now - self._olaylar.get(ad, float("-inf")), OLAY_AYARI.get(ad, ad)
            if yas < sure and ayar.get(tepki):
                cikti.append((renk, min(1.0, 1 - yas / sure), ayar["haric"][tepki]))
        return cikti


class _Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False          # Windows'ta True, portu başka bir programla paylaştırır


class _Istek(BaseHTTPRequestHandler):
    timeout = 5

    def do_POST(self):
        try:
            boy = int(self.headers.get("Content-Length", ""))
            if not 0 < boy <= EN_COK_BAYT:
                return self._yanit(413)
            d = json.loads(self.rfile.read(boy))
        except (ValueError, RecursionError):
            return self._yanit(400)
        if not self.server.oyun.isle(d, time.perf_counter()):
            return self._yanit(403)
        self.server.wake.set()
        self._yanit(200)

    def _yanit(self, kod):
        self.send_response(kod)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *a):
        pass


def oyun_ayari(s):
    """İki ayarın eksikleri tamamlanmış birleşimi; bütün tepkiler ve cihazlar açık, özellik kapalı gelir."""
    v, t = (x if isinstance(x, dict) else {} for x in (s.get("oyun_isik"), s.get("oyun_tepki")))
    anahtar, haric = v.get("anahtar"), t.get("haric")
    if not isinstance(haric, dict):        # 14.127'ye kadar bütün tepkiler aynı cihazlarda yanardı
        haric = {k: haric for k, _ in OYUN_TEPKILERI}
    return {"acik": v.get("acik") is True, **{k: t.get(k) is not False for k, _ in OYUN_TEPKILERI},
            "haric": {k: [z for z in haric[k] if isinstance(z, str)] if isinstance(haric.get(k), list) else [] for k, _ in OYUN_TEPKILERI},
            "anahtar": anahtar if isinstance(anahtar, str) and anahtar.isalnum() else secrets.token_hex(16)}


OYUN = OyunIsigi()
