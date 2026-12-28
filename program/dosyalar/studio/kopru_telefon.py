"""Kopru'nun telefon kumandası, seçilen ekranda aç ve Modlar sayfası.
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: aktarim, anahtarlar, ayarlar, deste, duvar, ek_ekran, ekolayzir, ekranda, fare, izin_ekrani, kamera, kayit, monitor, ozellikler, qr, ses_eklenti, sistem, telefon, tuslar, uzak
"""

import json
import os
import subprocess
import threading
import time
import urllib.request

from . import aktarim, anahtarlar, deste as deste_mod, duvar, ozellikler
from .ayarlar import tr_key
from .ekolayzir import HAZIR
from . import ek_ekran as ek_mod, ekranda
from .fare import ekranlar
from . import izin_ekrani, kamera as kam_mod
from .kayit import gunluk, write_log
from .monitor import MONITOR
from . import ses_eklenti
from .sistem import bilgisayari_uyut
from . import telefon as tel_mod, uzak
from .qr import qr
from .telefon import guvenlik_duvari, Telefon, yerel_ip
from .ozellikler import KAPALI
from .tuslar import combo_codes, combo_keys, foreground_exe, KEYS

DESTE_ESKI = "Izgara başka bir telefonda değişti. Yeni hâli yüklendi, değişikliğini yeniden yap."
GEC_SN = .3                                  # yoklamada parça bu kadar beklenir (olağanı 1-15 ms)
HAVA_ADRES = "https://api.open-meteo.com/v1/forecast?latitude={:.1f}&longitude={:.1f}&current=temperature_2m,weather_code,is_day"
KURAL_YOK = "Güvenlik duvarı kuralı eklenemedi; telefon bağlanamayabilir"


class KopruTelefon:
    _deste_kilit = threading.Lock()          # okuyup karşılaştırıp yazma bölünmesin
    # telefonun tek istekte okuyabildikleri: hepsi `telefon.IZINLI`de de vardır; sıra telefonda işlenme sırasıdır
    _PARCALAR = {"durum": lambda k, elde: k.durum(True), "isiklar": lambda k, elde: k.isiklar(), "ses_durum": lambda k, elde: k.ses_durum(),
                 "fan": lambda k, elde: k.fan(), "calan": lambda k, elde: k.calan(elde), "tel_tuslar": lambda k, elde: k.tel_tuslar(),
                 "tel_anahtarlar": lambda k, elde: k.tel_anahtarlar(), "ekran_parlaklik": lambda k, elde: k.ekran_parlaklik()}

    # ================= Telefon kumandası =================
    def _telefon_kur(self):
        """Ayar açıksa ve sunucu çalışmıyorsa başlatır; hata metni ya da None."""
        a = self._app
        if not a.s.get("phone_remote") or not self._acik("telefon"):
            return None
        if self._telefon is None:
            self._telefon = Telefon(self, a.s, self._kaydet, lambda: a.uiq.put(("telefon", bool(a.power))),
                                    port=tel_mod.PORT, basinda=a.yokluk.basinda)
        self._telefon_hata = (None if self._telefon.acik else self._telefon.baslat()) or ""     # açılışta sessiz kalmasın: kart gösterir
        if self._telefon.acik:
            self._kamera.baslat()                # kurulu değilse bir şey yapmaz
            self._ek_ekran.baslat()
        if self._telefon.acik and a.s.get("phone_tunnel"):
            self._telefon.uzak_ac(a.s["phone_note"])
        return self._telefon_hata or None

    def _telefon_durdur(self):
        self._kamera.durdur()
        self._ek_ekran.durdur()
        if self._telefon:
            self._telefon.durdur()

    # ---- telefon kamerası (kamera.py): bilgisayardaki kart; yayını telefon başlatır ----
    def kamera(self):
        k, var = self._kamera, kam_mod.kurulu()
        return {"engel": "" if var else kam_mod.engel(), "kurulu": var, "eski": kam_mod.eski(), "acik": k.acik, "yayin": k.yayin, "hata": k.hata}

    def kamera_kur(self, kur):
        """Kurar / yeniler ya da kaldırır (yönetici izni sorulur)."""
        hata = kam_mod.engel() if kur else ""
        if not hata:
            self._kamera.durdur()
            hata = kam_mod.calistir("kur" if kur else "kaldir")
            if self._telefon and self._telefon.acik:
                self._kamera.baslat()
        return {**self.kamera(), "uyari": hata}

    def kamera_ayar(self):
        """Windows'un kamera ayarları: "Çok uygulamalı kamera"yı yalnızca kullanıcı açabilir (Windows değeri mühürler)."""
        os.startfile("ms-settings:camera")

    def kamera_kes(self):
        self._kamera.kes()
        return self.kamera()

    # ---- ek ekran (ek_ekran.py): bilgisayardaki kart; telefon bağlanınca monitör açılır ----
    def ek_ekran(self):
        var = ek_mod.kurulu()
        return {"engel": "" if var else ek_mod.engel(), "kurulu": var, "acik": bool(self._telefon and self._telefon.acik),
                "yayin": self._ek_ekran.yayin}

    def ek_ekran_kur(self, kur):
        """Kurar (sürücü yüklenir) ya da kaldırır; Windows sorar."""
        hata = ek_mod.engel() if kur else ""
        if not hata:
            self._ek_ekran.durdur()
            hata = ek_mod.calistir("kur" if kur else "kaldir")
        return {**self.ek_ekran(), "uyari": hata}

    def ek_ekran_kes(self):
        self._ek_ekran.durdur()
        return self.ek_ekran()

    def _ek_ekran_girdi(self, olaylar):
        """Ek ekrana dokunuş: ["p", x, y] (0..65535, ekranın kesri) masaüstündeki noktaya çevrilir, gerisi `girdi`nin olaylarıdır."""
        self._fare_izni()
        kutu = self._ek_ekran.kutu()
        if not kutu:
            return
        sol, ust, sag, alt = kutu
        nokta = lambda v, a, b: a + max(0, min(65535, int(v))) * (b - a - 1) // 65535
        self.girdi([["m", nokta(o[1], sol, sag), nokta(o[2], ust, alt)] if o[0] == "p" else o for o in olaylar])

    def telefon_uzak(self, acik):
        """Ev dışından erişimi açar / kapatır."""
        s = self._app.s
        s["phone_tunnel"] = bool(acik)
        if acik:
            s["phone_note"] = s.get("phone_note") or uzak.yeni_not()
            self._telefon_kur()
        elif self._telefon:
            self._telefon.uzak_kapat()
        self._kaydet()
        return self.telefon()

    def telefon(self):
        t = self._telefon
        liste = tel_mod.adresler()
        secili = self._app.s.get("phone_host") or ""
        if secili not in liste:                  # artık olmayan IP: kendiliğinden seçime dön
            secili = ""
        adres = f"http://{secili or yerel_ip()}:{t.port if t else tel_mod.PORT}"
        return {"acik": bool(t and t.acik), "adres": adres, "adresler": liste, "secili_adres": secili, "qr": qr(adres),
                "telefonlar": [{"ad": x["ad"], "ortak": not x.get("deste")} for x in self._app.s.get("phone_tokens", [])], "hata": self._telefon_hata,
                "kapatma": bool(self._app.s.get("phone_power")), "fare": bool(self._app.s.get("phone_mouse")), "uac": bool(self._app.s.get("phone_uac")),
                "aktarim": bool(self._app.s.get("phone_files")), "verilen": self._aktarim.liste(),
                "uzak": bool(self._app.s.get("phone_tunnel")),
                "uzak_durum": t.tunel.durum if t and t.tunel else "", "uzak_hazir": bool(t and t.tunel and t.tunel.adres)}

    def tel_yokla(self, imzalar, elde=""):
        """Telefonun bir yoklama turu tek istekte. imzalar: {parça: telefondakinin imzası ya da ""}; elde: `calan`ınki.
        Yanıtta parça: [imza, veri] | None (değişmedi) | {"hata"} | {"gec": True} (yetişmedi: telefon onu ayrı ister)."""
        istenen = [ad for ad in self._PARCALAR if ad in imzalar] if isinstance(imzalar, dict) else []
        yanit = dict.fromkeys(istenen, {"gec": True})

        def oku(ad):
            try:
                veri = self._PARCALAR[ad](self, elde)
                imza = tel_mod._imza(json.dumps(veri, ensure_ascii=False).encode())
                yanit[ad] = None if imzalar[ad] == imza else [imza, veri]
            except Exception as e:
                if not isinstance(e, PermissionError) or e.errno:
                    write_log(f"Telefon yoklama, {ad}: {e!r}")
                yanit[ad] = {"hata": str(e)}
        # donmuş müzik uygulaması ya da kapanan fan süreci saniyelerce bekletebilir: ötekiler onu beklemesin
        yavas = [threading.Thread(target=oku, args=(ad,), daemon=True) for ad in istenen if ad not in ("durum", "isiklar")]
        for t in yavas:
            t.start()
        for ad in ("durum", "isiklar"):          # burada: `durum` arayan telefonu iş parçacığından bilir (Telefon.arayan)
            if ad in istenen:
                oku(ad)
        son = time.monotonic() + GEC_SN
        for t in yavas:
            t.join(max(0, son - time.monotonic()))
        return dict(yanit)                       # kopya: geç kalan parça, yanıt yazılırken araya girmesin

    def bilgisayar(self, eylem):
        """Telefondan: uyut / kapat / yeniden (30 sn sonra) / iptal. Yalnızca Sistem kartında izin verildiyse."""
        if not self._app.s.get("phone_power"):
            raise PermissionError("Bilgisayarda izin verilmedi: Telefon > Telefondan kontrol")
        if eylem == "uyut":
            threading.Timer(1, bilgisayari_uyut).start()      # önce telefona yanıt gitsin
            return True
        komut = {"kapat": ["/s", "/t", "30"], "yeniden": ["/r", "/t", "30"], "iptal": ["/a"]}[eylem]     # /f yok: kaydedilmemiş belge korunur
        return subprocess.run(["shutdown", *komut], capture_output=True, creationflags=0x08000000).returncode == 0

    def zamanla(self, eylem, dakika=0):
        """Telefondan uyku zamanlayıcısı: dakika sonra uyut / kapat / yeniden; eylem "" ise iptal. RGB Studio kapanırsa zamanlayıcı da biter."""
        if eylem and not self._app.s.get("phone_power"):      # iptal izinsiz de olur: izin sonradan kapatılmış olabilir
            raise PermissionError("Bilgisayarda izin verilmedi: Telefon > Telefondan kontrol")
        if eylem not in ("", "uyut", "kapat", "yeniden") or eylem and not 1 <= dakika <= 720:
            raise ValueError("Geçersiz zamanlayıcı")
        eski, self._zamanli = self._zamanli, None
        if eski:
            eski[2].cancel()
        if eylem:
            t = threading.Timer(dakika * 60, self._zaman_doldu)
            t.daemon = True
            self._zamanli = (eylem, time.time() + dakika * 60, t)
            t.start()
        return self._zaman()

    def _zaman(self):
        """Kurulu zamanlayıcı {is, dk: kalan} ya da None. Dakikayla: saniye olsaydı telefona her yoklamada yeni veri giderdi."""
        z = self._zamanli
        kalan = z[1] - time.time() if z else 0
        return {"is": z[0], "dk": int(kalan // 60) + 1} if kalan > 0 else None

    def _zaman_doldu(self):
        z, self._zamanli = self._zamanli, None
        # bilgisayar o arada uyuyup geç uyandıysa süre çoktan geçmiştir: başına oturan kişinin elinde yeniden uyumasın
        if z and time.time() < z[1] + 60 and self._app.s.get("phone_power"):
            self.bilgisayar(z[0])

    # ---- pano ve dosya (aktarim.py); dosyanın kendisi telefon._Istek `/dosya` ve `/indir/`den akar ----
    def _aktarim_izni(self):
        if not self._app.s.get("phone_files"):
            raise PermissionError("Bilgisayarda izin verilmedi: Telefon > Telefondan kontrol")

    def _aktarim_durum(self):
        """Telefon sayfasına: verilen dosyalar ve sınırlar [evde, ev dışında]; izin yoksa None. Pano burada okunmaz."""
        return {"dosyalar": self._aktarim.liste(), "sinir": [aktarim.SINIR, aktarim.UZAK_SINIR]} if self._app.s.get("phone_files") else None

    def tel_pano_al(self):
        """Bilgisayarın panosundaki yazı: yalnızca telefondaki düğmeye basılınca."""
        self._aktarim_izni()
        yazi = aktarim.pano_oku()
        if len(yazi) > aktarim.PANO_SINIR:
            raise ValueError("Panodaki yazı çok uzun")
        return yazi

    def tel_pano_yolla(self, yazi):
        self._aktarim_izni()
        if not isinstance(yazi, str) or not 0 < len(yazi) <= aktarim.PANO_SINIR:
            raise ValueError("Yazı boş ya da çok uzun")
        aktarim.pano_yaz(yazi)
        return True

    def tel_indir(self, kimlik):
        self._aktarim_izni()
        return self._aktarim.bilet(kimlik, self._telefon.arayan.ad)

    def _dosya_geldi(self, ad):
        self._app._bildir(f"Telefondan geldi: {ad} (İndirilenler > RGB Studio)")

    # yalnızca bilgisayardaki sayfadan (telefon.IZINLI'de yok), yoksa telefon istediği dosyayı alabilirdi
    def telefon_dosya_ver(self):
        yol, hata = self._dosya(), ""
        try:
            if yol:
                self._aktarim.ver(yol)
        except (OSError, ValueError) as e:
            hata = str(e)
        return {**self.telefon(), "uyari": hata}

    def telefon_dosya_birak(self, kimlik):
        self._aktarim.birak(kimlik)
        return self.telefon()

    def _fare_izni(self):
        if not self._app.s.get("phone_mouse"):
            self._fare.birak()
            raise PermissionError("Bilgisayarda izin verilmedi: Telefon > Telefondan kontrol")

    def girdi(self, olaylar):
        """Telefondan fare / klavye olayları (fare.py). Yalnızca Sistem kartında izin verildiyse."""
        self._fare_izni()
        if olaylar:
            self._app.yokluk.basinda()
        if not izin_ekrani.acik():
            self._fare.isle(olaylar)
        elif self._app.s.get("phone_uac"):
            self._izin_ekrani.yolla(olaylar)
        else:
            raise PermissionError("Bilgisayar yönetici izni soruyor. Telefondan yanıtlamak için: Telefon > Telefondan kontrol")
        return True

    def oyuna_don(self):
        self._fare_izni()
        return self._fare.oyuna_don()

    def ekranlar(self):
        """Bağlı ekranların adları: önce ana ekran. İkiden çoksa yeri de yazar: "3. ekran (sağda)"."""
        return self._ekran_adlari(ekranlar())

    @staticmethod
    def _ekran_adlari(kutular):
        ana, *oteki = kutular or [(0, 0, 0, 0)]
        yer = lambda e: "solda" if e[2] <= ana[0] else "sağda" if e[0] >= ana[2] else "üstte" if e[3] <= ana[1] else "altta"
        return ["Ana ekran", *(f"{i}. ekran" + (f" ({yer(e)})" if len(oteki) > 1 else "") for i, e in enumerate(oteki, 2))]

    # ---- monitörlerin parlaklığı (monitor.py): Cihazlar sayfası, telefonun Ekran sayfası ve kaydırıcısı, mod formları ----
    def ekran_parlaklik(self):
        """[{"k", "ad", "v": % ya da None (ayarlanamıyor)}]; özellik kapalıysa boş (monitöre hiç sorulmaz)."""
        if not self._acik("parlaklik"):
            return []
        l = MONITOR.durum()
        return [{"k": m["k"], "ad": ad, "v": m["v"]} for m, ad in zip(l, self._ekran_adlari([m["kutu"] for m in l]))]

    def ekran_parlaklik_ayar(self, anahtarlar, v):
        """Beklemeden döner; monitöre arkada yazılır."""
        if not self._acik("parlaklik"):
            raise PermissionError(KAPALI)
        bagli = {m["k"] for m in MONITOR.durum()}
        MONITOR.ayarla({k: v for k in anahtarlar if k in bagli})
        return True

    # ---- seçilen ekranda aç (ekranda.py) ----
    def ekran_durum(self):
        self._fare_izni()
        return {"ekranlar": self.ekranlar(), "kisayollar": self._app.s["screen_items"]}

    def uygulamalar(self):
        """Kurulu uygulamalar ve oyunlar (telefonda kısayol eklerken)."""
        self._fare_izni()
        return ekranda.uygulamalar(yenile=True)

    # elle eklenen programlar: yalnızca bilgisayardaki sayfadan (telefon.IZINLI'de yok), yoksa telefon istediği dosyayı açtırabilirdi
    def program_listesi(self):
        return self._app.s["phone_programs"]

    def program_ekle(self):
        """Dosya penceresinden seçilen programı telefonda seçilebilenlere ekler."""
        yol = self.program_sec()
        return self._program_yaz(ekranda.DOSYA + yol, os.path.splitext(os.path.basename(yol))[0]) if yol else self.program_listesi()

    def program_sil(self, ac):
        return self._program_yaz(ac)

    def _program_yaz(self, ac, ad=""):
        kalan = [p for p in self._app.s["phone_programs"] if p["ac"] != ac]
        yeni = sorted([*kalan, *([{"ad": ad, "ac": ac}] if ad else [])], key=lambda p: tr_key(p["ad"]))
        self._app.s["phone_programs"] = ekranda.EKLENEN = yeni
        ekranda._liste = None                # sıradaki soruda yeniden okunur
        self._kaydet()
        return yeni

    def uygulama_simge(self, ac):
        """Uygulamanın ya da sitenin simgesi (veri adresi) ya da ""."""
        self._fare_izni()
        return ekranda.simge(ac) if ekranda.ADRES.fullmatch(str(ac)) or self._uygulama_ekli(ac) or self._listede(ac) else ""

    def ekranda_ac(self, ac, ekran, geri=False):
        """Siteyi ya da kısayollardaki uygulamayı o ekranda açar; pencere hemen yerleşmediyse False (arkada sürer).
        geri: penceresi zaten öndeyse küçültür (tuş ızgarası)."""
        self._fare_izni()
        if not ekranda.ADRES.fullmatch(str(ac)) and not self._uygulama_ekli(ac):
            raise ValueError("Bu uygulama kısayollarda yok")
        self._fare.oyunu_hatirla()
        return geri and self._ekranda.kucult(ac) or self._ekranda.ac(ac, int(ekran))

    def ekranda_kapat(self, ac):
        """Telefondan açılan pencereyi kapatır; False: hâlâ açık (kaydetmeyi soruyor olabilir)."""
        self._fare_izni()
        y = self._ekranda.kapat(str(ac))
        if y is None:
            raise ValueError("Açık değil ya da telefondan açılmadı")
        return y

    def ekran_ekle(self, ad, ac):
        self._fare_izni()
        s, ad = self._app.s, str(ad).strip()[:40]
        if not ad or not (ekranda.ADRES.fullmatch(str(ac)) or self._listede(ac)):
            raise ValueError("Bu adres ya da uygulama eklenemez")
        s["screen_items"] = [*(k for k in s["screen_items"] if k["ac"] != ac), {"ad": ad, "ac": ac}]
        self._kaydet()
        return self.ekran_durum()

    def ekran_sil(self, ac):
        self._fare_izni()
        self._app.s["screen_items"] = [k for k in self._app.s["screen_items"] if k["ac"] != ac]
        self._kaydet()
        return self.ekran_durum()

    # ---- telefondaki tuş ızgarası (deste.py) ----
    def _uygulama_ekli(self, ac):
        s = self._app.s
        return any(k["ac"] == ac for k in s["screen_items"]) or any(
            t and t["is"] == "ac" and t["d"] == ac for d in (s["deste"], *s["deste_semalar"], *(x["deste"] for x in s.get("phone_tokens", []) if x.get("deste"))) for t in d["tuslar"])

    @staticmethod
    def _listede(ac):
        return any(u["ac"] == ac for u in ekranda.uygulamalar())

    def _ozel(self):
        """İsteği yollayan telefonun kaydı; ortak ızgarayı kullanıyorsa None."""
        ad = getattr(self._telefon.arayan, "ad", "") if self._telefon else ""
        return next((x for x in self._app.s.get("phone_tokens", []) if x["ad"] == ad and x.get("deste")), None)

    def _deste_al(self):
        return (self._ozel() or self._app.s)["deste"]

    def _deste_yaz(self, d):
        ozel = self._ozel()
        if ozel:
            self._telefon.izgara_yaz(ozel["ad"], d)
        else:
            self._app.s["deste"] = d
        return {**d, "imza": deste_mod.imza(d)}

    def _izgara_izni(self):
        if not self._acik("izgara"):
            raise PermissionError(KAPALI)

    def deste(self):
        self._izgara_izni()
        with self._deste_kilit:
            return self._deste_yaz(deste_mod.temizle(self._deste_al(), lambda ac: True))      # eski sürümde kaydedilmiş düzen yeni biçime geçer

    def _ondeki(self):
        """Öndeki programın adı; ızgarada hiçbir sayfa programa bağlı değilse None (telefona boşuna gitmesin)."""
        return foreground_exe().lower() if self._acik("izgara") and self._deste_al().get("programlar") else None

    def hava(self, enlem, boylam):
        """Telefondaki hava widget'ı (gercek-hava.js seyrek sorar). Buradan sorulur: tarayıcı siteye sayfanın adresini, yani tüneli de yollardı."""
        if not (-90 <= enlem <= 90 and -180 <= boylam <= 180):
            raise ValueError("Konum geçersiz.")
        istek = urllib.request.Request(HAVA_ADRES.format(enlem, boylam), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(istek, timeout=5) as y:
            return json.loads(y.read(1 << 16))["current"]

    def tel_programlar(self):
        """Izgara sayfasına bağlanabilecek, şu an açık programlar."""
        self._fare_izni()
        return ekranda.acik_programlar()

    def _deste_temiz(self, d):
        """Yeni uygulama yalnızca listeden (`ekranda.uygulamalar`) ve fare izniyle eklenir; eldekiler izin kapansa da kalır."""
        yeni = lambda ac: bool(self._app.s.get("phone_mouse")) and self._listede(ac)
        return deste_mod.temizle(d, lambda ac: self._uygulama_ekli(ac) or yeni(ac))

    def deste_kaydet(self, d):
        """d["imza"]: telefonun elindeki düzenin imzası; o arada değiştiyse kaydedilmez."""
        self._izgara_izni()
        yeni, eski = self._deste_temiz(d), d.get("imza") if isinstance(d, dict) else None
        with self._deste_kilit:
            if eski and eski != deste_mod.imza(self._deste_al()):
                raise ValueError(DESTE_ESKI)
            y = self._deste_yaz(yeni)
        self._kaydet()
        return y

    def telefon_izgara(self, ad, ortak, kalan=None):
        """Telefon ortak ızgarayı mı kullansın. İkisi farklıysa ve ortağı kullanan başka telefon varsa yanıtta "sor" (onların adları) gelir;
        kalan: "ortak" ya da "telefon" ile yeniden çağrılır, silinen ızgara YEDEK şemasına gider."""
        s, sor = self._app.s, None
        with self._deste_kilit:
            kendi = next((x.get("deste") for x in s.get("phone_tokens", []) if x["ad"] == ad), None)
            temiz = lambda d: deste_mod.temizle(d, lambda ac: True)
            if self._telefon and not ortak and not kendi:
                self._telefon.izgara_yaz(ad, temiz(s["deste"]))
            elif self._telefon and ortak and kendi:
                kendi, genel = temiz(kendi), temiz(s["deste"])
                otekiler = [x["ad"] for x in s["phone_tokens"] if not x.get("deste")]
                if kendi != genel and otekiler and kalan not in ("ortak", "telefon"):
                    sor = otekiler
                else:
                    if kendi != genel and otekiler:
                        self._sema_yaz(deste_mod.YEDEK, True, kendi if kalan == "ortak" else genel)
                    if not otekiler or kalan == "telefon":
                        s["deste"] = kendi
                    self._telefon.izgara_yaz(ad, None)
        self._kaydet()
        return {**self.telefon(), "sor": sor}

    def deste_semalar(self):
        s = self._app.s
        s["deste_semalar"] = [{**x, "tuslar": t["tuslar"], "yan": t["yan"]} for x in s["deste_semalar"] for t in [deste_mod.temizle(x, lambda ac: True)]]
        return s["deste_semalar"]

    def _sema_yaz(self, ad, tum, d):
        oteki = [x for x in self._app.s["deste_semalar"] if (x["ad"], x["tum"]) != (ad, tum)]
        yeni = {"ad": ad, "tum": tum, **{k: d[k] for k in ("boy", "boylar", "yan", "tuslar")}}
        self._app.s["deste_semalar"] = sorted([*oteki, yeni], key=lambda x: (tr_key(x["ad"]), x["tum"]))

    def deste_sema_kaydet(self, ad, tum, d):
        """Düzeni adla saklar (tum: bütün sayfalar, değilse d tek sayfadır); aynı adlı eskisinin yerine geçer. Yeni listeyi döndürür."""
        ad, tum, d = str(ad or "").strip()[:40], bool(tum), self._deste_temiz(d)
        if not ad:
            raise ValueError("Şemanın adı boş olamaz")
        oteki = [x for x in self._app.s["deste_semalar"] if (x["ad"], x["tum"]) != (ad, tum)]
        if len(oteki) >= deste_mod.SEMA_EN_COK:
            raise ValueError(f"En çok {deste_mod.SEMA_EN_COK} şema saklanır: önce birini sil")
        self._sema_yaz(ad, tum, d)
        self._kaydet()
        return self._app.s["deste_semalar"]

    def deste_sema_sil(self, ad, tum):
        self._app.s["deste_semalar"] = [x for x in self._app.s["deste_semalar"] if (x["ad"], x["tum"]) != (ad, tum)]
        self._kaydet()
        return self._app.s["deste_semalar"]

    def tel_tuslar(self):
        """Tuş formundaki klavye tuşları ve makrolar ("Tuş atamaları" kapalıysa makrolar None)."""
        self._fare_izni()
        return {"tuslar": combo_keys(), "makrolar": list(KEYS.macros) if self._acik("tuslar") else None,
                "calisan": [a for a in list(KEYS.playing) if KEYS.macros.get(a, {}).get("mode") != "once"]}      # yanan tuş: dokununca durur

    def _klavye_izni(self):
        self._fare_izni()
        self._app.yokluk.basinda()
        if izin_ekrani.acik():               # Windows bu ekrana tuş geçirmez
            raise PermissionError("Bilgisayar yönetici izni soruyor; tuş gönderilemedi")

    def tel_kisayol(self, d):
        self._klavye_izni()
        kodlar = combo_codes(d)
        if not kodlar:
            raise ValueError("Bu kısayol geçersiz")
        KEYS.combo(kodlar)
        return True

    def tel_makro(self, ad):
        if ad in KEYS.playing:
            self._fare_izni()                # durdurmak yönetici sorusu açıkken de olur
        else:
            self._klavye_izni()
        if not self._acik("tuslar"):
            raise PermissionError(KAPALI)
        return KEYS.play(ad)

    def tel_anahtarlar(self):
        self._fare_izni()
        return anahtarlar.durum()

    def tel_anahtar(self, ad, acik):
        """Bluetooth, rahatsız etme, uçak modu ya da Wi-Fi'ı açar / kapatır; yeni durumu döndürür."""
        self._fare_izni()
        if ad not in anahtarlar.ADLAR:
            raise ValueError("Geçersiz anahtar")
        if (ad, bool(acik)) not in (("wifi", False), ("ucak", True)):
            anahtarlar.ayarla(ad, acik)
            return anahtarlar.durum()

        def kes():
            try:
                anahtarlar.ayarla(ad, acik)
            except OSError as e:
                write_log(f"Anahtar ({ad}): {e!r}")
        threading.Timer(1, kes).start()      # bilgisayar Wi-Fi'daysa bağlantı kopar: önce telefona yanıt gitsin
        return {**anahtarlar.durum(), ad: bool(acik)}

    # ---- Modlar sayfası (kipler.py; "mod_*" yöntemleri ışık efektleridir) ----
    def kipler(self):
        a = self._app
        return {**self._kipler.durum(), "ekranlar": self.ekranlar(), "semalar": [p["name"] for p in a.layout_presets], "guc": bool(a.power),
                "oto": [k for k in ozellikler.OTOMATIK if self._acik(k)],
                "eqler": [*HAZIR, *(k["ad"] for k in a.s["eq"]["benim"])] if self._acik("ses") and ses_eklenti.kurulu() else []}

    def _kip(self, is_, *args):
        self._kip_izni()
        is_(*args)
        self._kaydet()
        return self.kipler()

    def _kip_izni(self):
        if not self._acik("modlar"):
            raise PermissionError(KAPALI)

    def kip_ac(self, kid):
        """Modu açar; açıksa kapatır (önceki ışık ve duvar kağıdı döner)."""
        try:
            return self._kip(self._kipler.degistir, kid)
        except (ValueError, PermissionError) as e:
            return {"hata": str(e)}

    def kip_kaydet(self, kip):
        try:
            return self._kip(self._kipler.kaydet, kip)
        except (ValueError, PermissionError) as e:
            return {"hata": str(e)}

    def kip_sil(self, kid):
        return self._kip(self._kipler.sil, kid)

    def kip_uygulamalar(self):
        return ekranda.uygulamalar(yenile=True)

    def kip_programlar(self):
        return ekranda.acik_programlar()

    def _kip_izle(self):
        """Kendiliğinden açılan modlar (pencere.run başlatır)."""
        son = ""
        while self._app.running:
            try:
                if self._acik("modlar") and self._kipler.oto_bak():
                    self._kaydet()
                    self._app.uiq.put(("telefon", self._app.power))      # güç düğmesi ve sayfa yenilensin
            except Exception as e:
                if str(e) != son:                # aynı hata üç saniyede bir yazılmasın
                    son = str(e)
                    gunluk(f"Otomatik mod: {e}")
            time.sleep(3)

    def tel_kip_ac(self, kid):
        """Telefondan: uygulama açan mod, fareyle aynı izni ister."""
        self._kip_izni()
        if self._kipler.acacak_mi(kid):
            self._fare_izni()
            self._fare.oyunu_hatirla()
        return self._kip(self._kipler.degistir, kid)

    def tel_kip_kaydet(self, kip):
        if kip.get("ac"):
            self._fare_izni()
        return self._kip(self._kipler.kaydet, kip)

    def telefon_ac(self, acik):
        a = self._app
        if not self._acik("telefon"):
            return {**self.telefon(), "hata": KAPALI}
        if acik:
            a.s["phone_remote"] = True
            duvar = guvenlik_duvari(True)
            self._telefon_hata = self._telefon_kur() or ""
            if self._telefon_hata:               # açılamadı: ayar da kural da kapalı kalsın
                a.s["phone_remote"] = False
                guvenlik_duvari(False)
            elif duvar is False:                 # sunucu açık ama telefon ağdan ulaşamayabilir
                self._telefon_hata = KURAL_YOK
        else:
            a.s["phone_remote"], self._telefon_hata = False, ""
            self._telefon_durdur()
            KEYS.stop_all()
            guvenlik_duvari(False)
        self._kaydet()
        return self.telefon()

    def telefon_kod(self, uzak=False):
        if not (self._telefon and self._telefon.acik):
            return {"hata": "Telefon kumandası kapalı"}
        t = self._telefon
        adres = (t.tunel.adres if t.tunel else "") if uzak else self.telefon()["adres"]
        if not adres:
            return {"hata": "Ev dışından bağlantı henüz hazır değil"}
        kod = t.kod_uret(bool(uzak))
        return {"kod": kod, "sure": tel_mod.UZAK_KOD_SURE if uzak else tel_mod.KOD_SURE, "qr": qr(f"{adres}/#{kod}")}   # okutunca kod kendiliğinden girilir

    def telefon_adres(self, adres):
        self._app.s["phone_host"] = adres if adres in tel_mod.adresler() else ""
        self._kaydet()
        return self.telefon()

    def telefon_ad(self, eski, yeni):
        hata = self._telefon.ad_degistir(eski, yeni) if self._telefon else None
        return {**self.telefon(), "uyari": hata or ""}

    def telefon_unut(self, ad):
        if self._telefon:
            self._telefon.unut(ad)
        KEYS.stop_all()                      # çalışan makroyu o telefon başlatmış olabilir
        return self.telefon()
