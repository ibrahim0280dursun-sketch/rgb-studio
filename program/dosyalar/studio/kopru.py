"""Arayüzün Python tarafı: sayfadaki (arayuz/) JavaScript'in çağırdığı yöntemler (pywebview js_api).
Yöntemler yalnızca JSON'a çevrilebilen değer alır ve döndürür. Alt çizgiyle başlamayan her yöntem sayfaya açıktır.
Mantık App'tedir; burada yalnızca durum sözlüğe
çevrilir ve onay / dosya penceresi isteyen birkaç iş pencere açmadan yapılır.
Bu dosyada kabuk, özellikler, PawnIO, Tuşlar ve Sistem sayfası var; öteki sayfalar kopru_*.py mixin'lerindedir.

Bağlı olduğu modüller: aktarim, ayarlar, deste, dpi, duvar, duvar_studio, ekranda, fan, fare, gorev_cubugu, guncelleme, ham_girdi, ikon, izin_ekrani, kipler, kopru_cihaz, kopru_gorunum, kopru_isik, kopru_ses, kopru_telefon, kopru_tepki, ozellikler, pawnio, reklam, renk_uyumu, ses_cikis, ses_eklenti, sistem, telefon, tema, tepkiler, tuslar, yazitipi, yedek, yerlesim, yokluk
"""

import json
import os
import threading
import time
import webbrowser
import zlib

from . import ayarlar, deste, duvar, gorev_cubugu, guncelleme, ozellikler, pawnio, renk_uyumu, yazitipi, yedek
from .ayarlar import APP_DIR, APP_VERSION, tr_key
from .duvar_studio import Duvar, kutuphane
from . import ekranda
from .fan import FAN
from .fare import Fare
from . import izin_ekrani
from .kipler import Kipler
from .ikon import create_shortcut, ICON_B64
from .reklam import ads_enabled, TEST_ADS
from . import ses_eklenti
from .ses_cikis import OUTPUTS
from .sistem import autostart_enabled, ekrandan_renk, missing_packages, relaunch, set_autostart
from .tema import DONGU, EGRILER, TASARIMLAR, theme_full, UI_CHOICES
from .tepkiler import INPUT
from .ham_girdi import input_devices
from . import dpi as _dpi
from .telefon import guvenlik_duvari
from .tuslar import KEY_MEDIA, key_labels, KEYS, layout_iso, LAYOUTS, MACRO_MODES, set_layout
from .yerlesim import FPS_CHOICES
from .yokluk import SURELER
from .aktarim import Aktarim
from .ek_ekran import EkEkran
from .kamera import Kamera
from .kopru_cihaz import KopruCihaz
from .kopru_gorunum import KopruGorunum
from .kopru_isik import KopruIsik
from .kopru_ses import KopruSes
from .kopru_telefon import KopruTelefon, KURAL_YOK
from .kopru_tepki import KopruTepki

# tema rengi -> arayuz/stil.css değişkeni
CSS_VARS = {"bg": "--zemin", "card": "--kart", "surface": "--yuzey", "line": "--cizgi", "accent": "--vurgu",
            "accent2": "--vurgu2", "button": "--dugme", "button_hover": "--dugme-ustune", "text": "--yazi", "danger": "--tehlike", "success": "--onay"}
SUPPORT_URL = "https://github.com/sponsors"     # Project Ads taslağı: kendi destek sayfası açılınca değişecek
IPUCU = ("yazi", "soru", "gizli")
KOSE_PX = 22      # %100 köşe yuvarlaklığı (düğme tam hap biçiminde olur)
SIMPLE_SETTINGS = ("menu_dar", "keep_in_tray", "auto_update", "auto_close_conflicts", "orgb_watch", "priority_mode", "led_snap", "audio_mic",
                   "phone_power", "phone_mouse", "phone_uac", "phone_files")


class Kopru(KopruIsik, KopruTepki, KopruGorunum, KopruCihaz, KopruTelefon, KopruSes):
    def __init__(self, app):
        self._app = app
        self._loaded = False          # sayfa açılıp ilk kez durum() çağırınca True (pencere.py bekler)
        self._sema_geri = None        # telefondaki şema tuşunun döneceği ışıklar (sema_degistir)
        self._isik_geri = {}          # telefondaki efekt / parlaklık tuşu -> basılmadan önceki ışıklar (isik_tusu)
        self._zamanli = None          # telefondan uyku zamanlayıcısı: (eylem, dolacağı an, Timer)
        self._win = None              # pywebview penceresi (dosya seçme pencereleri için; pencere.py yazar)
        self._sahne_acik = False      # Işıklar sayfası görünüyor: pencere.py canlı kare gönderir
        self._son_sahne = None
        self._son_kare = None         # sayfaya son yollanan kare: aynısı yeniden yollanmaz
        self._guncelleme = None       # (sürüm, zip adresi): bulunan yeni sürüm
        self._bolge = None            # açık bölge ayarı penceresinin geri alma bilgisi
        self._telefon = None          # telefon kumandası sunucusu (ayar açıksa kurulur)
        self._telefon_hata = ""
        self._kamera = Kamera()
        self._ek_ekran = EkEkran()
        self._aktarim = Aktarim()     # telefona verilen dosyalar
        self._ozellik_kilit = threading.Lock()
        self._pawnio_kilit = threading.Lock()
        self._renk_kilit = threading.RLock()      # görev çubuğunun dosyasına ve renk_* ayarlarına aynı anda tek iş yazar
        self._renk_bozuk = False
        self._renk_iz = self._renk_klasor = None  # _renk_bak: son bakılan dosya tarihleri, açık duvar kağıdının klasörü
        self._renk_hata = ""
        self._duzen_iz = self._duzen_son = None   # _duzen_bak: son görülen ekranlar; son işlenen (ekranlar, WE ayarının tarihi)
        self._fare = Fare()
        self._izin_ekrani = izin_ekrani.IzinEkrani()
        self._yedek = None            # seçilip doğrulanan yedek, onay bekliyor (yedek_sec -> yedek_geri)
        self._ekranda = ekranda.Ekranda()
        ekranda.EKLENEN = app.s["phone_programs"]
        self._kipler = Kipler(app, self._ekranda, self._kip_eq)
        duvar.OZEL = app.s.get("we_path") or ""
        self.duvar = Duvar(self)      # Duvar Kağıdı sayfası: pywebview.api.duvar.<yöntem>

    # ================= Özellikler (Sistem sayfası; ozellikler.py) =================
    def _acik(self, k):
        return ozellikler.acik(self._app.s, k)

    def ozellikler(self):
        return {"gruplar": [{"ad": g, "ogeler": [{"k": k, "ad": ad, "acik": self._acik(k)} for k, ad in liste]} for g, liste in ozellikler.OZELLIKLER],
                "ipucu": self._ipucu(), "we": bool(kutuphane.we_klasoru()), "pawnio": pawnio.kurulu()}

    def ozellik(self, k, acik):
        """Özelliği açar / kapatır; kendi ayarları değişmez, açılınca kaldığı yerden sürer. Dönüş: {"uyari": metin ya da ""}."""
        a, acik, uyari = self._app, bool(acik), ""
        with self._ozellik_kilit:
            ozellikler.ayarla(a.s, k, acik)
            try:
                uyari = getattr(self, "_ozellik_" + k, lambda _: None)(acik) or ""
            except Exception as e:
                uyari = f"Ayar kaydedildi ama işlem tamamlanamadı: {e}"
            a.wake.set()
            self._kaydet()
        return {"uyari": uyari}

    def _ozellik_ram(self, acik):
        self._app.cmds.put(("rescan",))

    def _ozellik_fan(self, acik):
        with FAN.io:                      # süreç tam o sırada açılıyorsa bitsin: sonra kapatılır
            FAN.izin = acik
        if acik:
            if any(c.get("mode", "BIOS") != "BIOS" for c in (self._app.s.get("fan_cfg") or {}).values()):
                FAN.start()
        elif not FAN.stop():
            return "Fanlar BIOS'a dönmemiş olabilir. Bilgisayarı yeniden başlat."

    def _ozellik_tuslar(self, acik):
        KEYS.izin = acik
        KEYS.configure(self._app.s["keys"])
        self._tus_kancalari()
        self._app._restore_buttons()

    def _ozellik_ses(self, acik):
        ses_eklenti.yaz(self._app.s)        # kapanınca ekolayzır sesi olduğu gibi geçirir
        if acik:
            OUTPUTS.refresh()

    def _ozellik_gorev(self, acik):
        if self._app.s.get("ttb_auto"):
            (gorev_cubugu.baslat if acik else gorev_cubugu.kapat)()
        self._renk_uygula()

    def _ozellik_renk(self, acik):
        self._renk_uygula()
        self._app.uiq.put(("gorunum", None))      # duvar kağıdı aynı kalsa da programın rengi değişir
        return self._renk_hata

    def _ozellik_modlar(self, acik):
        if not acik:
            self._kipler.kapat()

    def _ozellik_isi_uyari(self, acik):
        self._app._isi_yukle()

    def _ozellik_oyun(self, acik):
        return self._oyun_yaz()

    def _ozellik_parlaklik(self, acik):
        if not acik:
            self._kipler.parlak_don()

    def _ozellik_telefon(self, acik):
        if not self._app.s.get("phone_remote"):
            return
        if not acik and self._telefon:
            self._telefon_durdur()
            KEYS.stop_all()
        kural = guvenlik_duvari(acik)
        if acik:
            hata = self._telefon_kur()
            if not hata and kural is False:
                self._telefon_hata = hata = KURAL_YOK
            return hata

    # ---- PawnIO sürücüsü (pawnio.py): yalnızca gerekirse, sorularak kurulur ----
    def pawnio_sor(self):
        """Açılışta: "" sorma | "ilk" (sürücü yok, hiç sorulmadı) | "ram" (RAM değişti). Yanıt gelene kadar soru sürer."""
        s, var, ram = self._app.s, pawnio.kurulu(), pawnio.ram_modeli()
        eski = s.get("pawnio_ram")
        if eski is None and not var:
            return "ilk"
        if ram is None or ram == eski:                   # okunamadı: değişti sayılmaz
            return ""
        if eski and not (var and self._acik("ram")):
            return "ram"
        s["pawnio_ram"] = ram
        self._kaydet()
        return ""

    def pawnio_secili(self):
        """İlk soruda işaretli gelecekler [RAM, anakart, fan]: zaten kullanılanı "Devam et" yanlışlıkla kapatmasın."""
        a = self._app
        return [any(z["dtype"] == "DRAM" for z in a.zone_info), False,
                self._acik("fan") and any(c.get("mode", "BIOS") != "BIOS" for c in (a.s.get("fan_cfg") or {}).values())]

    def pawnio_yanit(self, ram, anakart=False, fan=None):
        """Sorunun yanıtı (fan None: yalnızca RAM soruldu). Gerekiyorsa kurar; dönüş pawnio_kur gibi."""
        s = self._app.s
        s["pawnio_ram"] = pawnio.ram_modeli() or []
        uyari = ""
        for k, v in (("ram", ram), ("fan", fan)):
            if v is not None and bool(v) != self._acik(k):
                uyari = self.ozellik(k, v)["uyari"] or uyari
        self._kaydet()
        v = self.pawnio_kur() if (ram or anakart or fan) and not pawnio.kurulu() else {"kuruldu": False, "yeniden": False, "hata": ""}
        return {**v, "uyari": uyari}

    def pawnio_kur(self):
        """Kurar, sonra sürücüyü görsünler diye fan sürecini ve OpenRGB'yi yeniden başlatır."""
        if not self._pawnio_kilit.acquire(blocking=False):
            return {"kuruldu": False, "yeniden": False, "hata": "Kurulum zaten sürüyor, bitmesini bekle."}
        try:
            v = pawnio.kur()
            if v["kuruldu"] and not v["yeniden"]:
                if self._acik("fan"):
                    FAN.stop()
                    FAN.start()
                if not self._app.orgb_user_stopped:
                    self._app._restart_openrgb()
            return v
        finally:
            self._pawnio_kilit.release()

    def pawnio_sayfa(self):
        webbrowser.open(pawnio.SAYFA)

    def _ipucu(self):
        v = self._app.s.get("ipucu")
        return v if v in IPUCU else "soru"

    def ipucu(self, bicim):
        if bicim in IPUCU:
            self._app.s["ipucu"] = bicim
            self._kaydet()

    def _we_sor(self, var):
        """Wallpaper Engine sonradan mı kuruldu (sayfası bir kez sorulur)? Cevap gelene kadar True."""
        s = self._app.s
        if var and s.get("we_var") is False and self._acik("duvar"):
            return True
        if s.get("we_var") is not var:
            s["we_var"] = var
            self._kaydet()
        return False

    def we_yanit(self, acik):
        self._app.s["we_var"] = True
        self.ozellik("duvar", acik)

    # ================= Kabuk =================
    def _css(self, t):
        """Tema (theme_full) -> stil.css değişkenleri."""
        css = {v: t[k] for k, v in CSS_VARS.items()}
        css["--kart-dolu"] = t["card"][:7]                 # pencere ve menüler: kart şeffaf olsa da okunur
        css["--cam-cizgi"] = t["line"]
        css["--gecis"] = f"{t['anim_ms']}ms"
        css["--basinca-sure"] = f"{t['basinca_ms']}ms"
        css["--ustune-egri"], css["--basinca-egri"] = EGRILER[t["ustune_sekil"]], EGRILER[t["basinca_sekil"]]
        tur, sinir = t["anim_ms"] * DONGU.get(t["ustune"], 1), t["ustune_enuzun"] * 1000
        if tur and sinir:
            tur = min(tur, sinir)
        css["--ustune-tur"] = f"{tur}ms"
        css["--ustune-tekrar"] = str(sinir // tur) if tur and sinir else "infinite"      # tam tur: yarıda kesilip sıçramaz
        css["--ustune"] = str(1 + t["hover"] / 100)
        css["--basinca"] = str(1 - t["press"] / 100)
        css["--dugme-cerceve"] = f"{t['outline']}px"
        css["--kose-kucuk"] = f"{t['dugme_kose'] * KOSE_PX / 100:g}px"
        css["--kose"] = f"{t['kart_kose'] * KOSE_PX / 100:g}px"
        css["--kose-oran"] = f"{t['kart_kose'] / 100:g}"      # kart çizimlerinin keskinliği: cizim.css
        css["--we-gorunurluk"] = str(t["gorunurluk"] / 100)
        css["--bulaniklik"] = f"{t['bulaniklik']}px"
        for ad, font in (("yazi", t["font"]), ("baslik", t["baslik_font"] or t["font"])):       # kullanan kurallar: cizim.css
            css.update({f"--{ad}-tipi": f'"{font}", "Segoe UI", sans-serif', f"--{ad}-oran": f"{t[ad + '_boy'] / 100:g}",
                        f"--{ad}-kalin": str(t[ad + "_kalin"]), f"--{ad}-bicim": t[ad + "_italik"]})
        return css

    def _gorunum(self, taslak=None, telefondan=False):
        """Temanın sayfaya yazılacak hâli (gorunum.js: gorunumYaz): kullanılan tema ya da düzenlenen taslak."""
        a = self._app
        t = theme_full(taslak or a._theme_colors(a.s.get("theme", "Mor")))
        if not taslak and self._renk_kaynagi() == "duvar":
            t = renk_uyumu.uyarla(t, a.s.get("renk_son"))
        if telefondan:
            t = {**t, **t["mobil"]}
        anim_yaz = lambda a: [a["h"], a["t"], a["ms"], EGRILER[a["e"]]]      # hareket.js: hareketYaz
        d = {"tema": self._css(t), **{k: t[k] for k, _ in UI_CHOICES},
             "anim": {yer: anim_yaz(a) for yer, a in t["anim"].items()}, "anim_sayfa": {s: anim_yaz(a) for s, a in t["anim_sayfa"].items()},
             "font_dosyalari": yazitipi.dosyalar({t["font"], t["baslik_font"]}), **{k: t[k] for k in TASARIMLAR}}
        if any(t[k] for k in TASARIMLAR):                           # telefon yalnızca değişen temayı yeniden yazar: tasarım değişince bu değer de değişir
            d["tema"]["--kendi"] = str(zlib.crc32(json.dumps([*(t[k] for k in TASARIMLAR), t["kendi_renk"], t["kendi_kose"], t["kendi_hareket"]]).encode()))
        if t["arkaplan"] == "we":
            we = (duvar.son() if taslak or telefondan else duvar.liste()).get(t["duvar"])
            if we:
                d["duvar"] = self._duvar(t["duvar"], we, duvar.yol if telefondan else duvar.adres)
            else:
                d["arkaplan"] = "duz"            # duvar kağıdı bu bilgisayarda yok (silinmiş ya da tema paylaşılmış)
        return d

    def _duvar(self, kimlik, d, adres=duvar.adres):
        return {"id": kimlik, "ad": d["ad"], "tur": d["tur"], "onizleme": d["onizleme"] and adres(kimlik, "onizleme"),
                "dosya": d["dosya"] and adres(kimlik, "dosya"), "gorsel": d["paket"] and adres(kimlik, "gorsel")}

    def duvar_kagitlari(self):
        """Wallpaper Engine kütüphanesi (Tema > Arka plan > Wallpaper Engine penceresi)."""
        return sorted((self._duvar(k, d) for k, d in duvar.liste().items()), key=lambda d: tr_key(d["ad"]))

    def duvar_yolu(self):
        """Wallpaper Engine klasörü: {"yol", "ozel": kullanıcı mı seçti}."""
        return {"yol": "\n".join(duvar.klasorler()), "ozel": bool(duvar.OZEL)}

    def duvar_yolu_sec(self, varsayilan=False):
        """Klasör seçtirir (varsayilan: Steam'den bulunana döner). Dönüş: duvar_yolu + "gorunum" ya da {"hata"}; vazgeçildi: None."""
        yol = ""
        if not varsayilan:
            secilen = self._dosya(klasor=True)
            if not secilen:
                return None
            yol = duvar.coz(secilen)
            if not yol:
                return {"hata": "Bu klasörde Wallpaper Engine duvar kağıdı bulunamadı. Steam klasörünü, wallpaper_engine klasörünü ya da steamapps\\workshop\\content\\431960 klasörünü seç."}
        duvar.OZEL = self._app.s["we_path"] = yol
        self._kaydet()
        self._renk_uygula()
        return {**self.duvar_yolu(), "gorunum": self._gorunum()}

    def durum(self, telefondan=False):
        a, we = self._app, bool(kutuphane.we_klasoru())
        if not telefondan:            # pencerenin yüklendiğini yalnızca kendi sayfası gösterir (pencere.LOAD_TIMEOUT)
            self._loaded = True
        return {"surum": APP_VERSION, **self._gorunum(telefondan=telefondan),
                "sayfalar": [{"id": i, "ad": ad, "hazir": True} for i, ad in a.sayfalar()],
                "ipucu": self._ipucu(), "katli": self._katli(), "kapali": ozellikler.kapalilar(a.s), "we": we, "we_tema": we or bool(duvar.klasorler()),
                "karsilama": not telefondan and bool(a.s.get("karsilama")), "we_sor": not telefondan and self._we_sor(we),
                "guc": bool(a.power), "sayfa": "isiklar", "durum": list(a._status_now),
                "menu_dar": bool(a.s.get("menu_dar")),
                "kapatma": bool(a.s.get("phone_power")), "fare": bool(a.s.get("phone_mouse")), "uzak": a.s.get("phone_note") if a.s.get("phone_tunnel") else None,
                **({"ses": self._acik("ses"), "aktarim": self._aktarim_durum(), "zaman": self._zaman(), "ekranlar": self.ekranlar(), "ondeki": self._ondeki(), "isi_uyari": self._isi_uyari(), "deste": deste.imza(self._deste_al()) if self._acik("izgara") else None} if telefondan
                   else {"ikon": "data:image/png;base64," + "".join(ICON_B64.split())}),
                **({"kipler": self.kipler()} if telefondan and self._acik("modlar") else {}),
                "reklam": [{"baslik": ad["title"], "yazi": ad["text"]} for ad in TEST_ADS] if ads_enabled(a.s) else []}

    def karsilama_bitti(self):
        self._app.s["karsilama"] = False
        self._kaydet()

    def guc(self, acik):
        a = self._app
        with a.lock:
            a.power = bool(acik)
        a.wake.set()
        return a.power

    def _cik(self):
        self._app.uiq.put(("tray", "quit"))

    def _kaydet(self):
        self._app._autosave()

    def ayar(self, ad, deger):
        """Aç / kapa türündeki basit ayarlar."""
        if ad in SIMPLE_SETTINGS:
            self._app.s[ad] = bool(deger)
            if ad == "phone_mouse" and not deger:
                KEYS.stop_all()                      # telefondan başlatılan makro izinle birlikte biter
            self._app.wake.set()
            self._kaydet()

    def _katli(self):
        v = self._app.s.get("katli_paneller")
        return [a for a in v if isinstance(a, str)] if isinstance(v, list) else []

    def katla(self, ad, kapali):
        """Başlığından kapatılan paneli hatırlar ("sayfa:panel")."""
        ad = str(ad)[:120]
        self._app.s["katli_paneller"] = [a for a in self._katli() if a != ad] + ([ad] if kapali else [])      # yeni liste: DEFAULTS'taki değişmesin
        self._kaydet()

    def reklam_ac(self, i):
        try:
            webbrowser.open(TEST_ADS[int(i)]["link"])
        except Exception:
            pass

    def ekran_rengi(self):
        """Renk seçicideki damlalık düğmesi: ekrandan tıklanan renk ya da ""."""
        return ekrandan_renk()

    def _dosya(self, kaydet=False, ad="", turler=(), klasor=False):
        """Dosya / klasör seçme penceresi; yol ya da None."""
        import webview
        fd = getattr(webview, "FileDialog", None)
        kind = (fd.SAVE if kaydet else fd.OPEN) if fd else (webview.SAVE_DIALOG if kaydet else webview.OPEN_DIALOG)
        if klasor:
            kind = fd.FOLDER if fd else webview.FOLDER_DIALOG
        try:
            res = self._win.create_file_dialog(kind, save_filename=ad, file_types=tuple(turler))
        except Exception:
            return None
        if not res:
            return None
        return os.path.normpath(res if isinstance(res, str) else res[0])

    # ================= Tuşlar sayfası (tuslar.py) =================
    def tuslar(self, harfler=()):
        """Atamalar, makrolar, profiller. harfler: sayfadaki harf / işaret tuşlarının kimlikleri (yazıları klavye
        düzeninden okunur)."""
        cfg = self._app.s["keys"]
        return {"duzen": self._app.s.get("kb_layout") or "", "iso": layout_iso(),
                "duzenler": [{"k": "", "ad": "Kendiliğinden (Windows)"}] + [{"k": k, "ad": x[0]} for k, x in LAYOUTS.items()],
                "acik": cfg["on"], "profiller": cfg["profiles"], "makrolar": cfg["macros"], "etkin": KEYS.active_name,
                "ekler": cfg["extra"], "cihazlar": {t: [{"k": k, "ad": ad} for k, ad in l] for t, l in input_devices().items()},
                "dpi": self._dpi_durum(),
                "etiketler": key_labels(harfler or ()), "medya": [{"k": k, "ad": ad} for k, ad in KEY_MEDIA],
                "modlar": [{"k": k, "ad": ad} for k, ad in MACRO_MODES], "hata": INPUT.error or ""}

    def tuslar_kaydet(self, veri):
        """Sayfa bütün yapıyı gönderir ({acik, profiller, makrolar}); doğrulanır, uygulanır, kaydedilir."""
        veri = veri or {}
        a = self._app
        a.s["keys"] = KEYS.configure({"on": veri.get("acik"), "profiles": veri.get("profiller"), "macros": veri.get("makrolar"),
                                     "extra": veri.get("ekler")})
        if veri.get("makro_ad"):                     # [eski, yeni]: telefondaki makro tuşu yeni adı izler
            deste.ad_degisti(a.s, "makro", *veri["makro_ad"])
        self._tus_kancalari()
        self._kaydet()
        return self.tuslar(veri.get("harfler"))

    @staticmethod
    def _tus_kancalari():
        if KEYS.needed():
            INPUT.start()
        if KEYS.need_raw():
            INPUT.start_raw()

    def klavye_duzeni(self, k, harfler=()):
        """Klavye düzenini seçer: çizim, tuş yazıları ve klavyedeki ışıkların yerleri buna göre değişir."""
        a = self._app
        a.s["kb_layout"] = set_layout(k)
        a.cmds.put(("rescan",))
        a.wake.set()
        self._kaydet()
        return self.tuslar(harfler)

    def _dpi_durum(self):
        """Takılı farelerden DPI'ı ayarlanabilenler: [{k, ad, en_cok, en_az, en_ust, kademeler, secili}]."""
        cfg, out = _dpi.clean_dpi(self._app.s.get("dpi")), []
        for k, ad in input_devices().get("fare", ()):
            m = _dpi.MICE.get(k)
            if m:
                c = cfg.get(k) or {"levels": list(m["varsayilan"]), "sel": 0}
                out.append({"k": k, "ad": ad or m["ad"], "en_cok": m["en_cok"], "en_az": _dpi.DPI_MIN,
                            "en_ust": len(m["tablo"]) * _dpi.DPI_STEP, "kademeler": c["levels"], "secili": c["sel"],
                            "yazildi": k in cfg, "dugme_tuslar": m.get("dugme_tuslar", "")})
        return out

    def dpi_kaydet(self, dev, kademeler, secili):
        """Kademeleri fareye (kalıcı belleğine de) yazar ve ayarlara kaydeder."""
        c = _dpi.clean_dpi({dev: {"levels": kademeler, "sel": secili}}).get(dev)
        if not c:
            return {"hata": "Geçerli bir DPI kademesi yok."}
        try:
            _dpi.write(dev, c["levels"], c["sel"], save=True)
        except OSError as e:
            return {"hata": str(e)}
        self._app.s["dpi"] = {**(self._app.s.get("dpi") or {}), dev: c}
        self._kaydet()
        return {"dpi": self._dpi_durum()}

    def fare_dugme_ac(self, dev):
        """Farenin kapalı ek düğmelerini klavye tuşu (F13…) yapar: Tuş tanıla görsün, iş atansın."""
        if not _dpi.MICE.get(dev, {}).get("dugmeler"):
            return {"hata": "Bu farenin düğmeleri ayarlanamıyor."}
        try:
            _dpi.open_buttons(dev)
        except OSError as e:
            return {"hata": str(e)}
        return {}

    def tus_tani(self, basla):
        """Tuş tanılama: basla=True dinler (tuşlar Windows'a gitmez), tus_tani_durum ile okunur; False bitirir."""
        if not basla:
            KEYS.detect_stop()
            return {}
        INPUT.start()
        INPUT.start_raw()
        if INPUT.error:
            return {"hata": INPUT.error}
        KEYS.detect_start()
        return {}

    def tus_kayit(self):
        """Son tuş olaylarını (KEYS.trace: basış, kaynak, gönderilen tuş) loglar/tus_atama_*.txt'ye yazar; dosya yolu."""
        from .ham_girdi import RAW
        from .kayit import LOG_DIR
        os.makedirs(LOG_DIR, exist_ok=True)
        path = os.path.join(LOG_DIR, time.strftime("tus_atama_%Y-%m-%d_%H-%M-%S.txt"))
        lines = [f"açık: {KEYS.on}  profil: {KEYS.active_name}  kanca: {INPUT.started} {INPUT.error or ''}  Raw Input: {RAW.started} {RAW.error or ''}",
                 f"genel: {json.dumps(KEYS.active, ensure_ascii=False)}", f"cihaza özel: {json.dumps(KEYS.active_dev, ensure_ascii=False)}", "Olaylar:"]
        lines += [f"  {time.strftime('%H:%M:%S', time.localtime(t))}.{int(t % 1 * 1000):03d} {text}" for t, text in list(KEYS.trace)]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path

    def tus_tani_durum(self):
        """Tanılamada görülen son tuş: {"k": kimlik, "cihaz": cihaz kimliği ya da ""}; henüz yoksa {}."""
        return {"k": KEYS.seen[0], "cihaz": KEYS.seen[1] or ""} if KEYS.seen else {}

    def makro_kayit(self, basla):
        """Makro kaydı: basla=True dinlemeye başlar (tuşlar Windows'a gitmez); False bitirir ve adımları verir."""
        if not basla:
            return KEYS.record_stop()
        INPUT.start()
        if INPUT.error:
            return {"hata": INPUT.error}
        KEYS.record_start()
        return {}

    def program_sec(self):
        return self._dosya(turler=("Program (*.exe;*.lnk;*.bat;*.cmd)", "Hepsi (*.*)"))

    # ================= Sistem sayfası =================
    def sistem(self):
        a = self._app
        on = a.s.get("tray_items", a.TRAY_DEFAULT)
        return {"otomatik": bool(autostart_enabled()), "tepside": bool(a.s.get("keep_in_tray", True)),
                "guncelle": bool(a.s.get("auto_update", True)), "surum": APP_VERSION, "tepsi_var": a.tray is not None,
                "fps": a.fps, "fpsler": list(FPS_CHOICES), "eksik": missing_packages(),
                "tepsi": [{"k": k, "ad": ad, "acik": k in on} for k, ad in a.TRAY_ITEMS],
                "hesap": {"modlar": len(a.custom_modes), "temalar": len(a.user_themes),
                          "anahtar": a.s.get("license_key", "")},
                "yokluk": {"dk": a.s["yokluk_dk"], "isik": a.s["yokluk_isik"], "dkler": SURELER} if self._acik("yokluk") else None,
                "reklam_test": bool(a.s.get("dev_ads"))}

    def yokluk_ayar(self, ad, deger):
        """Bilgisayar başında yokken: "dk" (yokluk.SURELER) ya da "isik" ("kis" | "sondur")."""
        if deger in {"dk": SURELER, "isik": ("kis", "sondur")}[ad]:
            self._app.s["yokluk_" + ad] = deger
            self._kaydet()
        return self.sistem()

    def otomatik_baslat(self, acik):
        ok, msg = set_autostart(bool(acik))
        return {"hata": None if ok else f"Ayarlanamadı: {msg}", "acik": bool(autostart_enabled())}

    def guncelleme_denetle(self):
        self._app._check_updates_now()          # sonuç "update_check" olayıyla gelir (pencere.py)

    def guncelle(self):
        """Bulunan yeni sürümü indirip kurar; bitince program yeniden başlar ("updated" olayı)."""
        a = self._app
        if not self._guncelleme:
            return
        ver, url = self._guncelleme
        a._bildir(f"{ver} indiriliyor…", sn=0)
        threading.Thread(target=guncelleme.install_async,
                         args=(ver, url, lambda v: a.uiq.put(("updated", v)),
                               lambda e: a.uiq.put(("update_failed", e))), daemon=True).start()

    def surum_notlari(self):
        return guncelleme.tum_notlar()

    def kisayol_olustur(self):
        ok, msg = create_shortcut()
        return "Masaüstüne 'RGB Studio' kısayolu oluşturuldu." if ok else f"Kısayol oluşturulamadı: {msg}"

    def fps(self, n):
        a = self._app
        if int(n) in FPS_CHOICES:
            a.fps = int(n)
            self._kaydet()
        return self.sistem()

    def paket_kur(self):
        self._app._install_deps(missing_packages())       # sonuç "deps_done" olayıyla gelir

    def yeniden_baslat(self):
        self._app._save_now()
        relaunch(["--restarted"])
        self._cik()

    def tepsi_ogesi(self, k, acik):
        self._app._set_tray_item(k, bool(acik))
        self._kaydet()

    # ---- yedek (yedek.py) ----
    def yedekle(self):
        """Ayarları kullanıcının seçtiği dosyaya yedekler; vazgeçerse None."""
        yol = self._dosya(kaydet=True, ad=time.strftime("RGB Studio yedeği %Y-%m-%d.zip"), turler=("RGB Studio yedeği (*.zip)",))
        if not yol:
            return None
        a = self._app
        try:
            with a._kayit_kilidi:
                a._collect_settings()
                bozuk = yedek.yaz(a.s, yol)
        except (OSError, ValueError) as e:
            return {"hata": f"Yedek alınamadı: {e}"}
        return {"yol": yol, "bozuk": bozuk}

    def yedek_sec(self):
        """Yedek dosyasını seçtirir ve doğrular, ayarlara dokunmaz: neyin değişeceği döner (yedek.fark); vazgeçilirse None."""
        self._yedek = None
        yol = self._dosya(turler=("RGB Studio yedeği (*.zip)",))
        if not yol:
            return None
        a = self._app
        try:
            y = yedek.oku(yol)
            with a._kayit_kilidi:
                a._collect_settings()
                v = yedek.fark(a.s, y)
        except (OSError, ValueError) as e:
            return {"hata": str(e)}
        self._yedek = y
        return {**v, "tarih": y.tarih, "surum": y.surum, "klasor": yedek.oto_klasor()}

    def yedek_geri(self):
        """yedek_sec'in doğruladığı yedeği geri yükler: önce şu anki ayarlar yedeklenir, bitince program yeniden başlar."""
        a, y, self._yedek = self._app, self._yedek, None
        if y is None:
            return {"hata": "Önce yedek dosyasını seç."}
        with a._kayit_kilidi:
            a._collect_settings()
            a._settings_reset = True          # kapanışta eski ayarlar yeniden yazılmasın
            try:
                yedek.oto_yaz(a.s)
                yedek.uygula(a.s, y)
            except (OSError, ValueError) as e:
                a._settings_reset = False
                return {"hata": f"Geri yüklenemedi: {e}\n\nAyarların değişmedi."}
        relaunch(["--restarted"])
        self._cik()

    def sifirla(self):
        """Bütün ayarları siler, programı yeniden başlatır (onayı sayfa alır)."""
        a = self._app
        kaynak, a.s["renk_kaynak"] = a.s["renk_kaynak"], ""
        self._renk_uygula()               # görev çubuğunun asıl renkleri de siliniyor: önce geri alınır
        if self._renk_hata and not self._renk_bozuk:       # bozuk dosyada geri alınacak bir şey yok
            a.s["renk_kaynak"] = kaynak
            return {"hata": self._renk_hata + "\n\nAyarlar silinmedi, biraz sonra yeniden dene."}
        a._settings_reset = True          # kapanışta eski ayarlar yeniden yazılmasın
        for p in (ayarlar.SETTINGS_FILE, ayarlar.SETTINGS_FILE + ".yedek", ayarlar.SETTINGS_FILE + ".tmp"):
            try:
                os.remove(p)
            except OSError:
                pass
        relaunch(["--restarted"])
        self._cik()

    def kaldir(self):
        """Kaldir.bat'ı açıp programı kapatır; olmazsa hata yazısı döner."""
        bat = os.path.join(APP_DIR, "Kaldir.bat")
        if not os.path.isfile(bat):
            return "Kaldir.bat bulunamadı. Programı güncelleyip tekrar dene."
        try:
            os.startfile(bat)
        except Exception as e:
            return f"Kaldırma başlatılamadı: {e}"
        self._cik()
        return None

    # ---- Project Ads taslağı: destekçi anahtarı ve reklam alanı testi ----
    def anahtar(self, k):
        a = self._app
        a.s["license_key"] = str(k or "").strip()
        self._kaydet()
        return self.sistem()

    def destek(self):
        webbrowser.open(SUPPORT_URL)

    def reklam_test(self):
        a = self._app
        a.s["dev_ads"] = not a.s.get("dev_ads")
        self._kaydet()
        return self.sistem()
