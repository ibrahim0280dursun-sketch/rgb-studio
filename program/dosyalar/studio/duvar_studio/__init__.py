"""Duvar Kağıdı sayfasının Python tarafı: Wallpaper Engine için çok ekranlı duvar kağıdı editörü (sayfa: arayuz/duvar/).
Kopru.duvar olarak sayfaya açılır: editor.js py("kaydet", ...) -> pywebview.api.duvar.kaydet(...).

Dosyalar: ekran.py (bağlı ekranlar), kutuphane.py (WE kütüphanesi, scene.pkg görseli), proje.py (kaydet / aç / uygula).
Bağlı olduğu modüller: duvar (Steam klasörleri), ayarlar (APP_DIR), surec (Wallpaper Engine açık mı), yazitipi
"""

import base64
import io
import mimetypes
import os
import re
import shutil
import tempfile
import threading
import uuid
from functools import cached_property
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

from .. import yazitipi
from . import ekran, kutuphane, proje

for _uz, _tur in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".css", "text/css"), (".svg", "image/svg+xml")):
    mimetypes.add_type(_tur, _uz)           # Windows kayıt defterinde yanlış olabilir; o zaman sayfanın kodu çalışmaz


def _dosya_yolu(dosyalar, adres):
    """/<kimlik> -> dosya; /<kimlik>/<yol> -> kimliğin klasöründeki dosya (dışına çıkan: "")."""
    kimlik, _, alt = unquote(urlsplit(adres).path)[1:].partition("/")
    kok = dosyalar.get(kimlik, "")
    if not alt or not kok:
        return kok
    kok = os.path.realpath(kok)
    yol = os.path.realpath(os.path.join(kok, alt))
    return yol if yol.startswith(kok + os.sep) else ""


def _dosya_sunucusu(dosyalar, yazilacak):
    """Sayfa file:// açamaz: yalnızca `dosyalar`daki dosyaları, yalnızca bu bilgisayara verir (videolar için Range destekli).
    POST: çevrilen videoyu `yazilacak`taki yere bir kez yazar. Adresler tahmin edilemeyen kimliklerdir."""
    class Istek(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):              # sayfa başka bir yerel porttan açılır: videoyu okuyabilsin
            self.send_header("Access-Control-Allow-Origin", "*")
            super().end_headers()

        def do_POST(self):
            yol = yazilacak.pop(self.path[1:], None)
            kalan = int(self.headers.get("Content-Length") or 0)
            if not yol or not kalan:
                return self.send_error(404)
            try:
                with open(yol, "wb") as f:
                    while kalan and (parca := self.rfile.read(min(kalan, 1 << 20))):
                        f.write(parca)
                        kalan -= len(parca)
            except OSError:                 # ör. disk dolu
                return self.send_error(507)
            if kalan:
                return self.send_error(400)
            dosyalar[self.path[1:]] = yol
            self.send_response(204)
            self.end_headers()

        def do_GET(self):
            try:
                f = open(_dosya_yolu(dosyalar, self.path), "rb")
            except (OSError, ValueError):
                return self.send_error(404)
            with f:
                boyut = os.fstat(f.fileno()).st_size
                m = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
                bas = int(m[1]) if m else 0
                son = min(int(m[2]), boyut - 1) if m and m[2] else boyut - 1
                if bas > son:
                    return self.send_error(416)
                self.send_response(206 if m else 200)
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(son - bas + 1))
                if m:
                    self.send_header("Content-Range", f"bytes {bas}-{son}/{boyut}")
                self.end_headers()
                f.seek(bas)
                kalan = son - bas + 1
                try:
                    while kalan > 0 and (parca := f.read(min(kalan, 1 << 16))):
                        self.wfile.write(parca)
                        kalan -= len(parca)
                except OSError:
                    pass                    # tarayıcı yarıda bıraktı

    s = ThreadingHTTPServer(("127.0.0.1", 0), Istek)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}/"


class Duvar:
    """Sayfadaki JS'in çağırdığı yöntemler (alt çizgisizler sayfaya açıktır). Sayfa dosya yolu vermez, yalnızca kimlik verir.
    Beklenen hatalar {"hata": metin} olarak döner."""

    def __init__(self, kopru):
        self._kopru, self._kirli = kopru, False
        self._klasorler = {}                # açık tasarımın {ekran sayısı: klasör}ü: ekran takılınca kaydedilen, ötekinin üstüne yazmaz
        self._dosyalar, self._yazilacak, self._liste = {}, {}, {}

    @cached_property                        # sayfa hiç açılmazsa ne klasör ne sunucu kurulur
    def _gecici(self):                      # shortcut: program çökerse klasör %TEMP%'te kalır; yer kaplarsa açılışta eskileri sil
        return tempfile.TemporaryDirectory(prefix="rgb-duvar-", ignore_cleanup_errors=True)

    @cached_property
    def _adres(self):
        return _dosya_sunucusu(self._dosyalar, self._yazilacak)

    def _kapat(self):
        """Program kapanırken (os._exit ile çıktığı için geçici klasör kendiliğinden silinmez)."""
        if "_gecici" in self.__dict__:
            self._gecici.cleanup()

    def _ver(self, yol):
        kimlik = uuid.uuid4().hex
        self._dosyalar[kimlik] = yol
        return kimlik

    def _arka(self, yol, ad):
        uz = os.path.splitext(yol)[1].lower()
        if uz not in proje.RESIM + proje.VIDEO + proje.CEVRILEN:
            raise ValueError("Bu dosya türü desteklenmiyor. Fotoğraf ya da MP4, MOV, WebM video seç.")
        kimlik = self._ver(yol)
        return {"kimlik": kimlik, "adres": self._adres + kimlik, "ad": ad, "boyut": os.path.getsize(yol),
                "hareketli": uz in proje.RESIM and proje.hareketli_mi(yol),
                "tur": "cevir" if uz in proje.CEVRILEN else "video" if uz in proje.VIDEO else "resim"}

    def _ek(self, yol):
        """Tasarıma eklenen resim. Kopyası alınır: asıl dosya silinse de, kayıttan sonra geri alınsa da kaybolmaz."""
        uz = os.path.splitext(yol)[1].lower()
        if uz not in proje.RESIM:
            raise ValueError("Bu dosya türü desteklenmiyor. PNG, JPG, WebP ya da GIF seç.")
        hedef = os.path.join(self._gecici.name, uuid.uuid4().hex + uz)
        shutil.copyfile(yol, hedef)
        kimlik = self._ver(hedef)
        return {"kimlik": kimlik, "adres": self._adres + kimlik}

    def _web(self, klasor, sayfa, ayar):
        kimlik = self._ver(klasor)
        return {"kimlik": kimlik, "adres": f"{self._adres}{kimlik}/{quote(sayfa)}", "tur": "web", "sayfa": sayfa, "tanim": ayar}

    def cevrilen_yeri(self):
        """Sayfanın çevirdiği WebM'i göndereceği (POST) ve sonra okuyacağı adres."""
        kimlik = uuid.uuid4().hex
        self._yazilacak[kimlik] = os.path.join(self._gecici.name, kimlik + ".webm")
        return {"kimlik": kimlik, "adres": self._adres + kimlik, "tur": "video"}

    def ekranlar(self):
        return ekran.ekranlar()

    def fontlar(self):
        """Yazı tipi seçimi: Tema sayfasında eklenenler üstte, sonra bilgisayarda kurulu olanlar."""
        ekli = yazitipi.dosyalar()
        ust = [ad for ad, *_ in ekli]
        return {"adlar": ust + [ad for ad in yazitipi.liste() if ad not in ust], "dosyalar": ekli}

    def degisti(self, kirli):
        self._kirli = bool(kirli)

    def yeni(self):
        self._klasorler = {}

    def oto_duzen(self, acik=None):
        """Ekran takılıp çıkarılınca uygun tasarıma geçilsin mi (Kopru._duzen_bak); acik verilirse ayarlanır."""
        s = self._kopru._app.s
        if acik is not None:
            s["duvar_oto"] = bool(acik)
            self._kopru._kaydet()
        return bool(s["duvar_oto"])

    def _sec(self, ad, uzantilar):
        return self._kopru._dosya(turler=(f"{ad} ({';'.join('*' + u for u in uzantilar)})",))

    def resim_sec(self):
        s = self._sec("Resim", proje.RESIM)
        try:
            return self._ek(s) if s else None
        except (ValueError, OSError) as e:
            return {"hata": str(e)}

    def dosya_sec(self):
        s = self._sec("Fotoğraf ve video", proje.RESIM + proje.VIDEO + proje.CEVRILEN)
        try:
            return self._arka(s, os.path.splitext(os.path.basename(s))[0]) if s else None
        except ValueError as e:
            return {"hata": str(e)}

    def kutuphane(self):
        self._liste = {uuid.uuid4().hex: d for d in kutuphane.liste()}
        cikti = []
        for k, d in self._liste.items():
            sayi, arka = proje.ozet(d["klasor"]) if d["tur"] == "bizim" else (0, "")
            cikti.append({"kimlik": k, "ad": d["ad"], "tur": d["tur"], "ekran": sayi,
                          "onizleme": self._adres + self._ver(d["onizleme"]) if d["onizleme"] else "",
                          "kare": {"adres": self._adres + self._ver(arka), "video": arka.lower().endswith(proje.VIDEO)} if arka and not d["onizleme"] else None})
        return cikti

    @staticmethod
    def _resim(kare):
        """Sayfanın veri adresi (data:image/jpeg;base64,…) -> açık dosya; boşsa ya da bozuksa None."""
        try:
            return io.BytesIO(base64.b64decode(kare.partition(",")[2])) if kare else None
        except ValueError:
            return None

    def onizleme(self, kimlik, kare):
        """Listede önizlemesi çıkmayan (eskiden kaydedilmiş, videolu) tasarımın önizlemesi; sayfa çeker."""
        d, resim = self._liste[kimlik], self._resim(kare)
        try:
            if d["tur"] == "bizim" and resim:
                proje.onizleme_ekle(d["klasor"], resim)
        except OSError:
            pass                            # klasöre yazılamıyor: sonraki açılışta yeniden denenir

    def sil(self, kimlik):
        """Yalnızca burada yapılmış olanı Geri Dönüşüm Kutusu'na atar; masaüstünde ya da düzenleyicide açık olana dokunmaz."""
        d = self._liste[kimlik]
        if d["tur"] != "bizim":
            return {"hata": "Yalnızca RGB Studio ile yaptığın duvar kağıtları silinebilir."}
        if d["klasor"] in self._klasorler.values():
            return {"hata": "Bu duvar kağıdı şu an düzenleyicide açık. Önce Yeni'ye bas ya da başka birini aç, sonra sil."}
        if proje.masaustunde_mi(d["klasor"]):
            return {"hata": "Bu duvar kağıdı şu an masaüstünde. Önce başka birini uygula, sonra sil."}
        try:
            proje.cope_at(d["klasor"])
        except OSError as e:
            return {"hata": str(e)}

    def ac(self, kimlik):
        """Bizimki: tasarımıyla açılır ve üstüne kaydedilir. İndirilen: arka planı alınır (web ise kendisi çalışır), yeni proje olur."""
        d, eksik = self._liste[kimlik], False
        try:
            if d["tur"] == "bizim":
                t, yol = proje.oku(d["klasor"])
                a, klasor = t["arka"], d["klasor"]
                for r in proje.resimler(t):
                    try:
                        r.update(self._ek(os.path.join(klasor, os.path.basename(r["dosya"]))))
                    except (KeyError, OSError, ValueError):
                        eksik = True
                t["ogeler"] = [o for o in t["ogeler"] if o.get("tur") != "resim" or o.get("adres")]
                if not (t.get("on") or {}).get("adres"):
                    t["on"] = None
                arka = self._web(yol, a["sayfa"], a.get("tanim") or {}) if a["tur"] == "web" else self._arka(yol, d["ad"])
            elif d["tur"] == "scene":
                hedef = os.path.join(self._gecici.name, uuid.uuid4().hex)
                arka = self._arka(kutuphane.sahne_gorseli(os.path.join(d["klasor"], "scene.pkg"), hedef), d["ad"])
                t = klasor = None
            elif d["tur"] == "video" and d["dosya"]:
                arka, t, klasor = self._arka(d["dosya"], d["ad"]), None, None
            elif d["tur"] == "web":
                sayfa, ayar = kutuphane.web_sayfasi(d["klasor"])
                hedef = os.path.join(self._gecici.name, uuid.uuid4().hex)
                proje.web_hazirla(d["klasor"], sayfa, hedef)
                shutil.copyfile(os.path.join(proje.ARAYUZ, "kopru.js"), os.path.join(hedef, "ds-kopru.js"))
                arka, t, klasor = self._web(hedef, sayfa, ayar), None, None
            else:
                raise ValueError("Bu duvar kağıdının dosyası bulunamadı.")
        except (ValueError, OSError) as e:
            return {"hata": str(e)}
        self._klasorler = {len(t["ekranlar"]): klasor} if klasor else {}
        return {"arka": arka, "tasarim": t, "eksik": eksik}

    def kaydet(self, tasarim, kimlik, uygula, kare=""):
        if not kutuphane.we_klasoru():
            return {"hata": "Wallpaper Engine bulunamadı. Steam'de kurulu olmalı."}
        sayi = len(tasarim["ekranlar"])
        ayri = bool(self._klasorler) and sayi not in self._klasorler
        try:
            klasor = self._klasorler[sayi] = proje.kaydet(tasarim, self._dosyalar[kimlik], self._klasorler.get(sayi), ekler=self._dosyalar, kare=self._resim(kare), fontlar=yazitipi.yollar())
            self._dosyalar[kimlik] = proje.oku(klasor)[1]               # sonraki kayıtta büyük video yeniden kopyalanmasın
        except (ValueError, OSError) as e:
            return {"hata": f"Kaydedilemedi: {e}"}
        self.degisti(False)
        if not uygula:
            return {"mesaj": f"{sayi} ekranlı düzen ayrıca kaydedildi, önceki de duruyor." if ayri else "Kaydedildi. Wallpaper Engine kütüphanende görünür."}
        if not proje.acik_mi():
            return {"uyari": "Kaydedildi, ama Wallpaper Engine açık değil. Onu açıp yeniden dene."}
        if len(self.ekranlar()) > 1 and proje.duzen() != 1:
            return {"uyari": "Kaydedildi. Bütün ekranlara yayılması için bir kerelik ayar gerekiyor:\n\n"
                             "1. Wallpaper Engine'i aç.\n2. Ekran seçme bölümünde \"Tek duvar kağıdını uzat\"ı seç.\n"
                             "3. Tamam'a bas, sonra burada yeniden \"Masaüstüne uygula\"ya tıkla."}
        proje.uygula(klasor)
        return {"mesaj": "Masaüstüne uygulandı."}
