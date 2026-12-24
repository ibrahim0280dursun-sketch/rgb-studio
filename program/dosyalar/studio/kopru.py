"""Arayüzün Python tarafı: sayfadaki (arayuz/) JavaScript'in çağırdığı yöntemler (pywebview js_api).
Yöntemler yalnızca JSON'a çevrilebilen değer alır ve döndürür. Alt çizgiyle başlamayan her yöntem sayfaya açıktır.
Mantık App'tedir; burada yalnızca durum sözlüğe
çevrilir ve onay / dosya penceresi isteyen birkaç iş pencere açmadan yapılır.

Bağlı olduğu modüller: atolye, ayarlar, duvar_studio, efektler, ekolayzir, ekranda, fan, fare, guncelleme, ikon, kayit, kipler, modlar, ozellikler, pawnio, reklam, renk_uyumu, sahne, sarki_modlari, ses, ses_cikis, ses_duzey, ses_eklenti, sistem,
tarif, tema, telefon, tepkiler, tuslar, uygulama, uzak, yazitipi, yerlesim
"""

import json
import os
import subprocess
import threading
import time
import webbrowser

from . import atolye, ayarlar, duvar, gorev_cubugu, guncelleme, ozellikler, pawnio, renk_uyumu, tarif, yazitipi
from .ayarlar import APP_DIR, APP_VERSION, AUTO_FAN_LEDS, ORDERS, TEST_LEDS, to_hex, tr_key
from .duvar_studio import Duvar, kutuphane
from .duvar_studio.proje import we_ayari
from .efektler import color_badge
from .ekolayzir import bant_temizle, BANTLAR, bul, DUZ, HAZIR
from . import ekranda
from .fan import CUSTOM_CURVE, FAN, FAN_MODES, FAN_PRESETS, PANIC_TEMP, temp_icon
from .fare import ekranlar, Fare
from . import izin_ekrani
from .kipler import Kipler
from .modlar import DENEME
from .ikon import create_shortcut, ICON_B64
from .kayit import gunluk
from .reklam import ads_enabled, TEST_ADS
from .sahne import fit_dots, SLIDER_INFO, SLIDER_MAX, SLIDER_MAX_DEFAULT, SLIDER_MAX_LIMITS, pct_from_speed, speed_from_pct
from .ses import AUDIO, com_init, FOCUS, THR_STEPS
from . import ses_duzey, ses_eklenti
from .ses_cikis import audio_hide, audio_move, audio_rows, default_speaker_id, list_speakers, OUTPUTS, set_default_speaker
from .sistem import (autostart_enabled, bilgisayari_uyut, close_processes, ekrandan_renk, find_conflicts, find_openrgb, missing_packages,
                     openrgb_processes, ORGB_MODES, relaunch, restart_as_admin, server_up, set_autostart)
from .tema import BUILTIN_THEMES, hex_to_rgb, theme_from_text, theme_full, THEME_KEYS, theme_to_code, UI_CHOICES
from .tepkiler import (clean_react_time, HOTKEY_ACTIONS, hotkey_label, INPUT, KB_REACTIONS, led_label, MOUSE_REACTIONS,
                       react_life, REACT_MAX, REACT_MIN)
from .ham_girdi import input_devices
from . import dpi as _dpi
from . import telefon as tel_mod, uzak
from .telefon import guvenlik_duvari, qr, Telefon, yerel_ip
from .tuslar import KEY_MEDIA, key_labels, KEYS, layout_iso, LAYOUTS, MACRO_MODES, send_key, set_layout
from .yerlesim import (box4, DIRECTIONS, fan_layout, FAN_RINGS, FLOWS, FPS_CHOICES, led_positions, mouse_template,
                       ring_template, SCENE, set_scene_size)

# tema rengi -> arayuz/stil.css değişkeni
CSS_VARS = {"bg": "--zemin", "card": "--kart", "surface": "--yuzey", "line": "--cizgi", "accent": "--vurgu",
            "accent2": "--vurgu2", "text": "--yazi", "danger": "--tehlike", "success": "--onay"}
TEST_COLORS = {"Kırmızı": (255, 0, 0), "Yeşil": (0, 255, 0), "Mavi": (0, 0, 255)}
SUPPORT_URL = "https://github.com/sponsors"     # Project Ads taslağı: kendi destek sayfası açılınca değişecek
KAPALI = "Bu özellik kapalı: Sistem > Özellikler"
# eklentinin durumu (ses_eklenti.durum): (yazı, sorun mu, düğme)
EQ_DURUM = {
    "bekliyor": ("Kuruldu. Bilgisayarı yeniden başlatınca çalışmaya başlar.", False, ""),
    "kapandi": ("Eklenti, Windows'un ses motoru çöktüğü için devreden çıkarıldı. Sesin olduğu gibi çalar.", True, "Yeniden dene"),
    "takisiz": ("Ekolayzır bu ses çıkışına takılı değil.", True, "Çıkışa tak"),
    "eski": ("Eklentinin yeni sürümü var. Yenileyene kadar ara bantlar çalışmaz.", False, "Yenile"),
}
KURAL_YOK = "Güvenlik duvarı kuralı eklenemedi; telefon bağlanamayabilir"
IPUCU = ("yazi", "soru", "gizli")
KOSE_PX = 22      # %100 köşe yuvarlaklığı (düğme tam hap biçiminde olur)
SIMPLE_SETTINGS = ("menu_dar", "keep_in_tray", "auto_update", "auto_close_conflicts", "orgb_watch", "priority_mode", "led_snap",
                   "phone_power", "phone_mouse", "phone_uac")


def _rgb(h):
    return tuple(max(0, min(255, int(v))) for v in hex_to_rgb(str(h)))     # "#-1-1-1" gibi taşan değer paleti bozmasın


def _renkler(liste):
    """Sayfadan gelen [{rgb: "#rrggbb", on}] -> App'in palet biçimi."""
    return [{"rgb": _rgb(c["rgb"]), "on": bool(c.get("on", True))} for c in liste or []]


class Kopru:
    def __init__(self, app):
        self._app = app
        self._loaded = False          # sayfa açılıp ilk kez durum() çağırınca True (pencere.py bekler)
        self._zamanli = None          # telefondan uyku zamanlayıcısı: (eylem, dolacağı an, Timer)
        self._win = None              # pywebview penceresi (dosya seçme pencereleri için; pencere.py yazar)
        self._sahne_acik = False      # Işıklar sayfası görünüyor: pencere.py canlı kare gönderir
        self._son_sahne = None
        self._guncelleme = None       # (sürüm, zip adresi): bulunan yeni sürüm
        self._bolge = None            # açık bölge ayarı penceresinin geri alma bilgisi
        self._telefon = None          # telefon kumandası sunucusu (ayar açıksa kurulur)
        self._telefon_hata = ""
        self._ozellik_kilit = threading.Lock()
        self._pawnio_kilit = threading.Lock()
        self._renk_kilit = threading.RLock()      # görev çubuğunun dosyasına ve renk_* ayarlarına aynı anda tek iş yazar
        self._renk_bozuk = False
        self._renk_iz = self._renk_klasor = None  # _renk_bak: son bakılan dosya tarihleri, açık duvar kağıdının klasörü
        self._renk_hata = ""
        self._fare = Fare()
        self._izin_ekrani = izin_ekrani.IzinEkrani()
        self._ekranda = ekranda.Ekranda()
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
            a._refresh_tray()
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

    def _ozellik_telefon(self, acik):
        if not self._app.s.get("phone_remote"):
            return
        if not acik and self._telefon:
            self._telefon.durdur()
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
        css["--ustune"] = str(1 + t["hover"] / 100)
        css["--basinca"] = str(1 - t["press"] / 100)
        css["--dugme-cerceve"] = f"{t['outline']}px"
        css["--kose-kucuk"] = f"{t['dugme_kose'] * KOSE_PX / 100:g}px"
        css["--kose"] = f"{t['kart_kose'] * KOSE_PX / 100:g}px"
        css["--we-gorunurluk"] = str(t["gorunurluk"] / 100)
        css["--bulaniklik"] = f"{t['bulaniklik']}px"
        css["--yazi-tipi"] = f'"{t["font"]}", "Segoe UI", sans-serif'
        return css

    def _gorunum(self, taslak=None, telefondan=False):
        """Temanın sayfaya yazılacak hâli (gorunum.js: gorunumYaz): kullanılan tema ya da düzenlenen taslak."""
        a = self._app
        t = theme_full(taslak or a._theme_colors(a.s.get("theme", "Mor")))
        if not taslak and self._renk_kaynagi() == "duvar":
            t = renk_uyumu.uyarla(t, a.s.get("renk_son"))
        d = {"tema": self._css(t), **{k: t[k] for k, _ in UI_CHOICES},
             "font": t["font"], "font_dosya": yazitipi.eklenenler().get(t["font"])}
        if t["arkaplan"] == "we":
            we = (duvar.son() if taslak or telefondan else duvar.liste()).get(t["duvar"])
            if we:
                d["duvar"] = self._duvar(t["duvar"], we, duvar.yol if telefondan else duvar.adres)
            else:
                d["arkaplan"] = "duz"            # duvar kağıdı bu bilgisayarda yok (silinmiş ya da tema paylaşılmış)
        return d

    def _duvar(self, kimlik, d, adres=duvar.adres):
        return {"id": kimlik, "ad": d["ad"], "tur": d["tur"], "onizleme": d["onizleme"] and adres(kimlik, "onizleme"),
                "dosya": d["dosya"] and adres(kimlik, "dosya")}

    def duvar_kagitlari(self):
        """Wallpaper Engine kütüphanesi (Tema > Arka plan > Wallpaper Engine penceresi)."""
        return sorted((self._duvar(k, d) for k, d in duvar.liste().items()), key=lambda d: tr_key(d["ad"]))

    # ================= Görev çubuğu sayfası (gorev_cubugu.py) =================
    def gorev(self):
        """Renk uyumu boyadıysa sayfa yine kullanıcının kendi renklerini gösterir ("uyum": True)."""
        with self._renk_kilit:
            d, asil = gorev_cubugu.durum(), self._app.s.get("renk_gorev")
        if d["ayar"] and asil:
            d["ayar"] = gorev_cubugu.boya(d["ayar"], None, asil)
        return {**d, "uyum": bool(asil)}

    def gorev_yaz(self, ayar):
        s = self._app.s
        try:
            with self._renk_kilit:
                if s.get("renk_gorev") is None:
                    gorev_cubugu.yaz(ayar)
                else:
                    yeni = gorev_cubugu.temizle(ayar, gorev_cubugu.boya(gorev_cubugu.oku(), None, s["renk_gorev"]))
                    s["renk_gorev"] = gorev_cubugu.renkler(yeni)
                    self._kaydet()
                    gorev_cubugu.degistir(gorev_cubugu.boya(yeni, self._renk_vurgu(), s["renk_gorev"]))
        except (OSError, ValueError) as e:
            return {"hata": f"Görev çubuğu ayarı yazılamadı: {e}"}
        return {}

    def gorev_calistir(self, ac):
        if not self._acik("gorev"):
            return {"hata": KAPALI}
        try:
            (gorev_cubugu.baslat if ac else gorev_cubugu.kapat)()
        except Exception as e:
            return {"hata": f"TranslucentTB {'açılamadı' if ac else 'kapatılamadı'}: {e}"}
        self._app.s["ttb_auto"] = bool(ac)
        self._kaydet()
        self._renk_uygula()
        for _ in range(50):                     # sayfa yeni durumu görsün (en çok 5 sn)
            if gorev_cubugu.durum()["acik"] == bool(ac):
                return {}
            time.sleep(0.1)
        return {"hata": "TranslucentTB açılmadı. Windows 11 gerekir; Microsoft Store'daki uygulamaları güncelleyip yeniden dene." if ac
                else "TranslucentTB kapanmadı."}

    def gorev_belge(self, ne):
        """TranslucentTB'nin lisans metni ("lisans") ya da kaynak kodu sayfası."""
        if ne == "lisans":
            subprocess.Popen(["notepad.exe", gorev_cubugu.LISANS])
        else:
            webbrowser.open(gorev_cubugu.KAYNAK)

    # ================= Renk uyumu (Tema sayfası; renk_uyumu.py) =================
    def _renk_kaynagi(self):
        return self._app.s.get("renk_kaynak") if self._acik("renk") else ""

    def _renk_vurgu(self):
        """Görev çubuğunun boyanacağı renk; uyum kapalıysa ya da duvar kağıdı renksizse None."""
        s, kaynak = self._app.s, self._renk_kaynagi()
        if not kaynak or kaynak == "duvar" and not s.get("renk_son"):
            return None
        t = theme_full(self._app._theme_colors(s.get("theme", "Mor")))
        return (renk_uyumu.uyarla(t, s["renk_son"]) if kaynak == "duvar" else t)["accent"][:7]

    def renk_uyumu(self):
        s, kaynak = self._app.s, self._app.s.get("renk_kaynak") or ""
        return {"kaynak": kaynak, "acik": self._acik("renk"), "we": bool(kutuphane.we_klasoru()),
                "renk": (self._renk_vurgu() or "") if kaynak == "duvar" else "", "gorev": bool(s.get("ttb_auto")) and self._acik("gorev")}

    def renk_kaynak(self, k):
        if k not in ("", "duvar", "tema"):
            return {"hata": "Bilinmeyen renk kaynağı."}
        self._app.s["renk_kaynak"] = k
        self._kaydet()
        self._renk_uygula()
        return {"gorunum": self._gorunum(), **self.renk_uyumu(), **({"hata": self._renk_hata} if self._renk_hata else {})}

    def _renk_uygula(self):
        """Duvar kağıdının rengini okur, görev çubuğunu boyar ya da geri alır. Dönüş: duvar kağıdının rengi değişti mi (sayfaya haber verilir).
        Okunamazsa (Wallpaper Engine o an yazıyor) son renk kalır, _renk_izle yeniden dener."""
        s, onceki, okundu = self._app.s, self._app.s.get("renk_son"), True
        with self._renk_kilit:
            duvardan = self._renk_kaynagi() == "duvar"
            if duvardan:
                we = kutuphane.we_klasoru()
                ayar = we_ayari(we) if we else {}
                okundu = ayar is not None
                if okundu:
                    self._renk_klasor = renk_uyumu.acik_duvar(ayar, renk_uyumu.ana_sira())
                    renk = renk_uyumu.duvar_rengi(self._renk_klasor)
                    s["renk_son"] = list(renk) if renk else None
            degisti = duvardan and s.get("renk_son") != onceki
            try:
                self._renk_boya(self._renk_vurgu())
                self._renk_hata = ""
            except (OSError, ValueError) as e:
                self._renk_bozuk = isinstance(e, ValueError)
                self._renk_hata = f"Görev çubuğunun rengi değiştirilemedi: {e}"
            if degisti:
                self._kaydet()
                self._app.uiq.put(("gorunum", None))
            if not okundu or self._renk_hata:
                self._renk_iz = None
        return degisti

    def _renk_boya(self, renk):
        s, eski = self._app.s, self._app.s.get("renk_gorev")
        if not os.path.isfile(gorev_cubugu.yol()) or renk is None and eski is None:
            return
        ayar = gorev_cubugu.oku()
        asil = {**gorev_cubugu.renkler(ayar), **(eski or {})}
        if asil != eski:                         # boyamadan önce diske: program tam o anda kapansa da asıl renkler kaybolmaz
            s["renk_gorev"] = asil
            self._kaydet()
            try:                                 # save_settings hatayı yutar, kapanırken hiç yazmaz: gerçekten yazıldı mı
                with open(ayarlar.SETTINGS_FILE, encoding="utf-8") as f:
                    yazildi = json.load(f).get("renk_gorev") == asil
            except (OSError, ValueError):
                yazildi = False
            if not yazildi:
                s["renk_gorev"] = eski
                raise OSError("ayarlar diske yazılamadı")
        gorev_cubugu.degistir(gorev_cubugu.boya(ayar, renk, asil))
        if renk is None:
            s["renk_gorev"] = None
            self._kaydet()

    def _renk_izi(self):
        """Duvar kağıdı değişince değişen şey: kaynak ve ilgili dosyaların tarihi."""
        def tarih(*yol):
            try:
                return os.stat(os.path.join(*yol)).st_mtime_ns
            except OSError:
                return 0
        kaynak = self._renk_kaynagi()
        if kaynak != "duvar":
            return kaynak, 0
        return (kaynak, tarih(kutuphane.we_klasoru(), "config.json"),
                *(tarih(self._renk_klasor or "", ad) for ad in ("project.json", "tasarim.js")))

    def _renk_bak(self):
        iz = self._renk_izi()
        if iz == self._renk_iz:
            return
        self._renk_iz = iz
        self._renk_uygula()
        if self._renk_iz and (yeni := self._renk_izi())[:2] == iz[:2]:       # duvar kağıdı değiştiyse artık onun dosyaları izlenir
            self._renk_iz = yeni

    def _renk_izle(self):
        son = ""
        while self._app.running:
            try:
                self._renk_bak()
            except Exception as e:
                if str(e) != son:                # aynı hata üç saniyede bir yazılmasın
                    son = str(e)
                    gunluk(f"Renk uyumu: {e}")
            time.sleep(3)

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
                "we_sor": not telefondan and self._we_sor(we),
                "guc": bool(a.power), "sayfa": "isiklar", "durum": list(a._status_now),
                "menu_dar": bool(a.s.get("menu_dar")),
                "kapatma": bool(a.s.get("phone_power")), "fare": bool(a.s.get("phone_mouse")), "uzak": a.s.get("phone_note") if a.s.get("phone_tunnel") else None,
                **({"ses": self._acik("ses"), "zaman": self._zaman()} if telefondan
                   else {"ikon": "data:image/png;base64," + "".join(ICON_B64.split())}),
                **({"kipler": self.kipler()} if telefondan and self._acik("modlar") else {}),
                "reklam": [{"baslik": ad["title"], "yazi": ad["text"]} for ad in TEST_ADS] if ads_enabled(a.s) else []}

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

    # ================= Ses sayfası =================
    def ses(self):
        a = self._app
        eq = a.s["eq"]["cihaz"]
        rows = audio_rows(a.s, OUTPUTS.view)
        if a.s["eq"]["cihaz"] is not eq:
            ses_eklenti.yaz(a.s)
        if rows is not None:
            rows["otomatik"] = bool(a.s.get("audio_auto"))
        return rows

    def ses_tara(self):
        """Yenile düğmesi: ses cihazlarını 3 sn'lik taramayı beklemeden yeniden okur."""
        com_init()
        try:
            OUTPUTS.step()
        except Exception as e:
            return {"hata": f"Ses cihazları okunamadı: {e}"}
        return self._kaydet_ses()

    def ses_tasi(self, dev, adim):
        audio_move(self._app.s, dev, int(adim))
        return self._kaydet_ses()

    def ses_gizle(self, dev, gizle):
        audio_hide(self._app.s, dev, bool(gizle))
        return self._kaydet_ses()

    def ses_otomatik(self, acik):
        self._app.s["audio_auto"] = bool(acik)
        OUTPUTS.refresh()
        return self._kaydet_ses()

    def _kaydet_ses(self):
        self._kaydet()
        return self.ses()

    # ---- ekolayzır: Ses sayfasındaki kart (ekolayzir.py). Ayardaki listeler değiştirilmez, yenisi atanır ----
    def _eq_hedef(self):
        """Windows'un varsayılan ses çıkışı, son adımın gördüğü (cihaz taraması yapmaz); yoksa None."""
        return (OUTPUTS.view or {}).get("cur")

    def eq(self, hata=""):
        s, eq, hedef = self._app.s, self._app.s["eq"], self._eq_hedef()
        ad = (OUTPUTS.view or {}).get("active", {}).get(hedef) or (s.get("audio_names") or {}).get(hedef, hedef)
        durum = ses_eklenti.durum(hedef)
        acik = eq["acik"] and durum != "yok"         # eklenti dışarıdan kaldırılmış olabilir (Sesi onar)
        yazi, sorun, dugme = EQ_DURUM.get(durum, ("", False, "")) if acik else ("", False, "")
        if acik and durum == "takili" and not hata and not ses_eklenti.isliyor():
            try:
                if ses_duzey.caliyor():
                    yazi, sorun = "Ses çalıyor ama ekolayzırdan geçmiyor. Bilgisayarı yeniden başlat; düzelmezse eklentiyi kaldır.", True
            except OSError:
                pass                                # çıkış o an değişiyor
        return {"acik": acik, "yukselt": eq["yukselt"], "kurulu": durum != "yok", "takili": durum in ("takili", "eski", "bekliyor"),
                "yazi": hata or yazi, "sorun": bool(hata) or sorun, "dugme": dugme,
                "hedef": {"id": hedef, "ad": ad} if hedef else None, "bant": list(eq["cihaz"].get(hedef, DUZ)), "bantlar": list(BANTLAR),
                "hazir": [{"ad": a, "bant": list(b)} for a, b in HAZIR.items()], "benim": eq["benim"]}

    def _eq_yaz(self, bitti=True):
        """Değişen ayarı eklentiye, bitti ise diske de yazar; dönüş: eq()."""
        if bitti:
            self._kaydet()
        return self.eq(ses_eklenti.yaz(self._app.s, self._eq_hedef()))

    def eq_kur(self):
        """Eklentiyi kurar ya da yeniler, bağlı ve gizli olmayan çıkışlara takar, ekolayzırı açar. Onayı sayfa sorar."""
        s, hedef = self._app.s, self._eq_hedef()
        if not self._acik("ses"):
            return {"hata": KAPALI}
        if not hedef:
            return {"hata": "Ses çıkışı bulunamadı"}
        gizli = s.get("audio_hidden") or []
        hata = ses_eklenti.engel() or ses_eklenti.calistir("kur", [hedef, *(i for i in OUTPUTS.view["active"] if i != hedef and i not in gizli)])
        if hata:
            return {"hata": hata}
        s["eq"]["acik"] = True
        return self._eq_yaz()

    def eq_kaldir(self):
        if hata := ses_eklenti.calistir("onar"):
            return {"hata": hata}
        self._app.s["eq"]["acik"] = False
        return self._eq_yaz()

    def eq_ac(self, acik):
        if acik and not self._acik("ses"):
            return {"hata": KAPALI}
        if acik and not ses_eklenti.kurulu():
            return {"hata": "Ekolayzır eklentisi kurulu değil"}
        self._app.s["eq"]["acik"] = bool(acik)
        return self._eq_yaz()

    def eq_bant(self, bant, bitti=True, hedef=None):
        """O anki çıkışın ayarı. Sürüklerken bitti=False: ayar dosyasına yazılmaz.
        hedef: sayfanın gösterdiği çıkış; ses bu arada başkasına geçtiyse hiçbir şey değişmez, güncel durum döner."""
        b, eq, simdiki = bant_temizle(bant), self._app.s["eq"], self._eq_hedef()
        if b is None or hedef is not None and not (isinstance(hedef, str) and hedef):
            return {"hata": "Ekolayzır ayarı geçersiz"}
        if hedef and hedef != simdiki:
            return self.eq()
        if not simdiki:
            return {"hata": "Ses çıkışı bulunamadı"}
        eq["cihaz"] = {**eq["cihaz"], simdiki: b}
        return self._eq_yaz(bitti)

    def eq_yukselt(self, acik):
        """"Sesi yükselt": açıkken bantlar ön kısma olmadan yükseltir (bütün çıkışlar için tek seçenek)."""
        self._app.s["eq"]["yukselt"] = bool(acik)
        return self._eq_yaz()

    def eq_kaydet(self, ad, bant=None):
        """Ayarı adıyla saklar; aynı ad kendi ayarının üstüne yazar.
        bant: düğmeye basıldığında ekranda duran bantlar (ad sorulurken çıkış değişebilir); yoksa o anki hedefinki."""
        ad, eq, hedef = ad.strip() if isinstance(ad, str) else "", self._app.s["eq"], self._eq_hedef()
        if not 1 <= len(ad) <= 30:
            return {"hata": "Ayara 1-30 harflik bir ad ver"}
        b = bant_temizle(bant)
        if bant is not None and b is None:
            return {"hata": "Ekolayzır ayarı geçersiz"}
        anahtar = tr_key(ad)                        # Türkçe büyük / küçük harf ayrımı yok
        if any(tr_key(h) == anahtar for h in HAZIR):
            return {"hata": "Bu ad hazır ayarlarda var."}
        if not hedef:
            return {"hata": "Ses çıkışı bulunamadı"}
        yeni, benim = {"ad": ad, "bant": b if b is not None else list(eq["cihaz"].get(hedef, DUZ))}, eq["benim"]
        eq["benim"] = ([yeni if tr_key(k["ad"]) == anahtar else k for k in benim] if any(tr_key(k["ad"]) == anahtar for k in benim)
                       else [*benim, yeni])
        self._kaydet()
        return self.eq()

    def eq_sil(self, ad):
        eq = self._app.s["eq"]
        if any(k["ad"] == ad for k in eq["benim"]):
            eq["benim"] = [k for k in eq["benim"] if k["ad"] != ad]
            self._kipler.eq_silindi(ad)
            self._kaydet()
        return self.eq()

    def _kip_eq(self, ad):
        """Açılan modun ekolayzır ayarını o anki çıkışa uygular; ad None: mod kapandı, önceki ayar döner.
        Mod açıkken elle değiştirilen bantlar ve elle kapatılan ekolayzır olduğu gibi kalır."""
        s, eq = self._app.s, self._app.s["eq"]
        if ad is None:
            o = s.get("kip_eq")
            if not o:
                return
            s["kip_eq"] = None
            if eq["cihaz"].get(o["dev"]) != o["yazilan"]:
                return
            cihaz = {d: b for d, b in eq["cihaz"].items() if d != o["dev"]}
            eq["cihaz"] = cihaz if o["bant"] is None else {**cihaz, o["dev"]: o["bant"]}
            eq["acik"] = eq["acik"] and o["acik"]
        else:
            k, hedef = bul(eq, ad), self._eq_hedef()
            if not (k and hedef and self._acik("ses") and ses_eklenti.kurulu()):
                return
            s["kip_eq"] = {"dev": hedef, "bant": eq["cihaz"].get(hedef), "acik": eq["acik"], "yazilan": k["bant"]}
            eq["cihaz"], eq["acik"] = {**eq["cihaz"], hedef: k["bant"]}, True
        ses_eklenti.yaz(s, self._eq_hedef())

    def _tel_eq(self):
        """Telefondaki ekolayzır bölümü; eklenti kurulu değilse None."""
        if not ses_eklenti.kurulu():
            return None
        eq, hedef = self._app.s["eq"], self._eq_hedef()
        bant = eq["cihaz"].get(hedef, DUZ)
        ayarlar = [*HAZIR.items(), *((k["ad"], k["bant"]) for k in eq["benim"])]
        return {"acik": eq["acik"], "secili": next((ad for ad, b in ayarlar if b == bant), "") if eq["acik"] else None, "ayarlar": [ad for ad, _ in ayarlar],
                "yazi": EQ_DURUM.get(ses_eklenti.durum(hedef), ("",))[0] if eq["acik"] else ""}

    def tel_eq(self, ad):
        """Telefondan: ayarı uygular ve ekolayzırı açar; ad None: kapatır. Eklenti telefondan kurulmaz."""
        self._ses_izni()
        if ad is not None:
            k = bul(self._app.s["eq"], str(ad))
            if not k:
                raise ValueError("Bu ekolayzır ayarı silinmiş")
            v = self.eq_bant(k["bant"])
            if v.get("hata"):
                raise ValueError(v["hata"])
        v = self.eq_ac(ad is not None)
        if v.get("hata"):
            raise ValueError(v["hata"])
        return self.ses_durum()

    # ---- ses düzeyleri: Ses sayfası ve telefondaki Ses bölümü (ses_duzey.py) ----
    def _ses_izni(self):
        if not self._acik("ses"):
            raise PermissionError(KAPALI)
        com_init()

    def ses_durum(self):
        """Ses çıkışları (Ses sayfasında gizlenenler hariç), ana ses ve uygulamaların sesi."""
        self._ses_izni()
        gizli, simdiki = self._app.s.get("audio_hidden") or [], default_speaker_id()
        return {"cihazlar": [{"id": i, "ad": ad, "secili": i == simdiki} for i, ad in list_speakers().items() if i not in gizli or i == simdiki], "eq": self._tel_eq(),
                **ses_duzey.durum()}

    def ses_ayar(self, k, duzey=None, sessiz=None):
        self._ses_izni()
        return ses_duzey.ayarla(k, duzey, sessiz)

    def ses_cihaz(self, dev):
        """Ses çıkışını elle seçer; otomatik geçiş açıksa cihazlar değişene kadar bu seçim kalır (OutputSwitch.step)."""
        self._ses_izni()
        if dev not in list_speakers():
            raise ValueError("Bu ses çıkışı artık bağlı değil")
        set_default_speaker(dev)
        AUDIO.rebind = True             # şarkı modu yeni cihazı dinlesin
        return self.ses_durum()

    def medya(self, is_):
        """Telefondan: o an çalan uygulamaya komut (tuşlardaki medya eylemiyle aynı yol)."""
        self._ses_izni()
        send_key({"onceki": "vk:B1", "oynat": "vk:B3", "sonraki": "vk:B0", "ses_ac": "vk:AF", "ses_kis": "vk:AE"}[is_], True)
        return True

    # ================= Sunucu sayfası =================
    def sunucu(self):
        a = self._app
        st = a.orgb_state
        if a.orgb_user_stopped and not st.get("up"):
            text, tur = "■  Durduruldu", ""
        elif st.get("up") and a.connected:
            text, tur = f"●  Çalışıyor  ·  {a.dev_count} cihaz", "ok"
        elif st.get("up"):
            text, tur = "●  Sunucu açık, bağlanılıyor…", "warn"
        elif st.get("procs"):
            text, tur = "●  OpenRGB açık ama sunucusu cevap vermiyor", "bad"
        else:
            text, tur = "●  Kapalı", "bad"
        mode = a.s.get("orgb_mode", ORGB_MODES[1])
        devs = {}
        for z in a.zone_info:
            devs.setdefault(z["dev"], []).append(z["zone"])
        return {"durum": text, "tur": tur,
                "ayrinti": f"Adres {a.s['host']}:{a.s['port']}   ·   İşlem: {st.get('pid') or '–'}   ·   Otomatik izleme: "
                           f"{'açık' if a.s.get('orgb_watch', True) else 'kapalı'}   ·   Başlatma: {mode}",
                "konum": a.s.get("openrgb_path") or "",
                "cihazlar": [f"{d}   ({len(zs)} bölge)" for d, zs in sorted(devs.items(), key=lambda kv: tr_key(kv[0]))],
                "cakisan": [{"ad": c["app"], "surecler": ", ".join(sorted({n for _, n in c["procs"]}, key=str.lower))}
                            for c in a.conflicts],
                "oncelik": bool(a.s.get("priority_mode", True)), "otokapat": bool(a.s.get("auto_close_conflicts")),
                "izleme": bool(a.s.get("orgb_watch", True)), "mod": mode, "modlar": list(ORGB_MODES)}

    def sunucu_baslat(self):
        """True: başlatıldı / zaten açık; False: OpenRGB.exe bulunamadı (sayfa konumu sorar)."""
        a = self._app
        a.orgb_user_stopped = False
        if server_up(a.s["host"], a.s["port"]):
            return True
        exe = a.s.get("openrgb_path") if os.path.isfile(a.s.get("openrgb_path") or "") else find_openrgb("")
        if not exe:
            return False
        a.s["openrgb_path"] = exe
        threading.Thread(target=a._start_openrgb, args=(exe,), daemon=True).start()
        return True

    def sunucu_durdur(self):
        self._app._stop_openrgb_user()

    def sunucu_yeniden(self):
        self._app._restart_openrgb()

    def sunucu_mod(self, mod):
        """Başlatma şeklini seçer; True dönerse sunucu açıktır, sayfa yeniden başlatmayı sorar."""
        a = self._app
        if mod in ORGB_MODES:
            a.s["orgb_mode"] = mod
            self._kaydet()
        return bool(server_up(a.s["host"], a.s["port"]))

    def sunucu_konum(self):
        a = self._app
        path = self._dosya(turler=("OpenRGB (OpenRGB.exe)", "Programlar (*.exe)"))
        if not path:
            return False
        a.s["openrgb_path"] = path
        self._kaydet()
        if not server_up(a.s["host"], a.s["port"]):
            if openrgb_processes():
                a._restart_openrgb()
            else:
                a._start_openrgb(path)
        return True

    def cakisan_kapat(self, ad=None):
        a = self._app
        targets = [c for c in a.conflicts if ad is None or c["app"] == ad]
        pids = [pid for c in targets for pid, _ in c["procs"]]
        names = ", ".join(c["app"] for c in targets)

        def work():
            close_processes(pids)
            a.conflicts = find_conflicts()
            a.uiq.put(("status", (f"Kapatıldı: {names}", "ok")))
        if pids:
            threading.Thread(target=work, daemon=True).start()

    # ================= Fan sayfası =================
    def _fan_baslik(self, name):
        return self._app.s.setdefault("fan_names", {}).get(name, name)

    def fan(self):
        a = self._app
        if not self._acik("fan"):
            return {"hata": KAPALI}
        FAN.start()
        fans, temps, err = FAN.snapshot()
        a._last_fans = list(fans)
        if temps:
            a._last_temps = dict(temps)
        saved = a.s.setdefault("fan_cfg", {})
        hidden = set(a.s.get("hidden_fans", []))
        shown, hid = [], []
        for f in sorted(fans, key=lambda f: tr_key(self._fan_baslik(f["name"]))):
            name = f["name"]
            cfg = saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
            if cfg.get("mode") == "Özel eğri":
                cfg.setdefault("source", "Ekran kartı" if f.get("kind") == "gpu" else "CPU")
                cfg.setdefault("points", [list(p) for p in CUSTOM_CURVE])
            txt = "– RPM" if f["rpm"] is None else f"{int(f['rpm'])} RPM"
            if f.get("rpm_target") is not None and f.get("target") is not None:
                txt += f"  →  hedef {int(f['rpm_target'])} RPM  ·  %{int(f['target'])}"
            elif f.get("target") is not None:
                txt += f"  ·  %{int(f['target'])}"
            title = self._fan_baslik(name)
            row = {"ad": name, "baslik": title, "rpm": txt}
            if name in hidden:
                hid.append(row)
            else:
                shown.append(dict(row, kontrol=bool(f["can_control"]), cfg=cfg))
        main = sorted(((k, v) for k, v in temps.items() if not k.startswith("💾")), key=lambda kv: tr_key(kv[0]))
        disks = sorted(((k, v) for k, v in temps.items() if k.startswith("💾")), key=lambda kv: tr_key(kv[0]))
        srcs = sorted(set(temps) | {"CPU", "Ekran kartı", "Anakart"}, key=tr_key)
        return {"hata": err, "pawnio": pawnio.kurulu(), "fanlar": shown, "gizli": hid, "bos": not fans,
                "sicaklik": [f"{temp_icon(k)}  {k}   {v:.0f}°C".strip() for k, v in main + disks],
                "sicak": any(v >= PANIC_TEMP for _, v in main), "modlar": list(FAN_MODES),
                "hazirlar": sorted(FAN_PRESETS, key=tr_key), "panik": int(PANIC_TEMP),
                "kaynaklar": [{"ad": s, "yazi": (temp_icon(s) + "  " if temp_icon(s) else "") + s +
                               (f"  {temps[s]:.0f}°C" if s in temps else ""), "derece": temps.get(s)} for s in srcs]}

    def fan_ayar(self, ad, veri):
        """veri: mode / pct / preset / source / points alanlarından verilenler."""
        if not self._acik("fan"):
            return {"hata": KAPALI}
        cfg = self._app.s.setdefault("fan_cfg", {}).setdefault(ad, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
        kw = {}
        if veri.get("mode") in FAN_MODES:
            kw["mode"] = veri["mode"]
        if "pct" in veri:
            kw["pct"] = max(0, min(100, int(veri["pct"])))
        if veri.get("preset") in FAN_PRESETS:
            kw["preset"] = veri["preset"]
        if veri.get("source"):
            kw["source"] = str(veri["source"])
        if "points" in veri:
            pts = {max(0, min(110, int(float(t)))): max(0, min(6000, int(float(v)))) for t, v in veri["points"]}
            if len(pts) >= 2:
                kw["points"] = [list(p) for p in sorted(pts.items())][:10]
        cfg.update(kw)
        FAN.set_cfg(ad, **kw)
        if veri.get("kaydet", True):
            self._kaydet()
        return self.fan()

    def fan_gizle(self, ad, gizle):
        hidden = self._app.s.setdefault("hidden_fans", [])
        if gizle and ad not in hidden:
            hidden.append(ad)
        elif not gizle and ad in hidden:
            hidden.remove(ad)
        self._kaydet()
        return self.fan()

    def fan_ad(self, ad, yeni):
        names = self._app.s.setdefault("fan_names", {})
        yeni = str(yeni or "").strip()
        if yeni and yeni != ad:
            names[ad] = yeni
        else:
            names.pop(ad, None)
        self._kaydet()
        return self.fan()

    def yonetici(self):
        """Programı yönetici olarak yeniden başlatır; onay verilmezse False."""
        try:
            ok = restart_as_admin()
        except Exception:
            ok = False
        if ok:
            self._cik()
        return bool(ok)

    # ================= Cihazlar sayfası =================
    def cihazlar(self):
        a = self._app
        hidden = set(a.s.get("hidden_zones") or [])
        info = list(a.zone_info or [])
        key = lambda z: (tr_key(z["title"]), tr_key(z["zone"]))
        groups = []
        for g in sorted({z["group"] for z in info if z["zid"] not in hidden}, key=tr_key):
            groups.append({"ad": g, "bolgeler": [
                {"id": z["zid"], "baslik": ("🌀  " if z["zid"] in a.fans else "") + z["title"],
                 "alt": f"{z['dev']}  ›  {z['zone']}", "bilgi": a._dev_info_text(z), "secili": z["zid"] in a.sel}
                for z in sorted((z for z in info if z["group"] == g and z["zid"] not in hidden), key=key)]})
        return {"gruplar": groups, "bos": not info,
                "gizli": [{"id": z["zid"], "baslik": f"{z['title']}  ›  {z['zone']}", "bilgi": f"{z['n']} LED"}
                          for z in sorted((z for z in info if z["zid"] in hidden), key=key)]}

    def cihaz_sec(self, idler, acik):
        self._app._select_many(list(idler), bool(acik))
        self._kaydet()
        return self.cihazlar()

    def cihaz_gizle(self, zid, gizle):
        self._app._hide_zone(zid, bool(gizle))
        self._kaydet()
        return self.cihazlar()

    def _bolge_bul(self, zid):
        return next((z for z in self._app.zone_info if z["zid"] == zid), None)

    def bolge_ac(self, zid):
        """Bölge ayarı penceresi açılır: test rengi yanar, pencerenin göstereceği değerler döner."""
        a, z = self._app, self._bolge_bul(zid)
        if z is None:
            return None
        resizable = z["hi"] > z["lo"]
        start = z["n"] or AUTO_FAN_LEDS
        if resizable and z["n"] < TEST_LEDS:
            a.cmds.put(("resize", zid, min(TEST_LEDS, z["hi"])))
        with a.lock:
            a.test = {"zid": zid, "leds": start, "rgb": TEST_COLORS["Kırmızı"]}
            cfg = json.loads(json.dumps(a.zone_cfg.get(zid, {})))
        a.wake.set()
        self._bolge = {"zid": zid, "cfg": cfg, "sira": a.color_order.get(zid, "RGB"), "n": z["n"]}
        fan = dict({"on": False, "count": 3, "ring": FAN_RINGS[0], "inner": 0.4, "start": -90, "cw": True,
                    "order": "Sıralı", "first": "İç"}, **(cfg.get("fan") or {}))
        return {"id": zid, "baslik": f"{z['title']}  ›  {z['zone']}", "cihaz": z["dev"], "fan_ok": bool(z["fan_ok"]),
                "fan": zid in a.fans, "ters": bool(a.layout.get(zid, {}).get("rev", False)),
                "sira": self._bolge["sira"], "siralar": list(ORDERS), "parlaklik": int(cfg.get("bright", 100)),
                "boyutlanir": resizable, "led": start, "led_ust": min(TEST_LEDS, z["hi"]), "matris": bool(z["mat"]),
                "sabit": z["n"], "gorunen": int(cfg.get("vleds") or z["n"] or 1), "halka": fan,
                "halkalar": sorted(FAN_RINGS, key=tr_key), "test_renkleri": list(TEST_COLORS)}

    def bolge_test(self, zid, renk=None, led=None):
        """Test rengini / test edilen LED sayısını değiştirir."""
        a = self._app
        with a.lock:
            if a.test is None:
                a.test = {"zid": zid, "leds": int(led or 1), "rgb": TEST_COLORS["Kırmızı"]}
            if renk in TEST_COLORS:
                a.test["rgb"] = TEST_COLORS[renk]
            if led is not None:
                a.test["leds"] = int(led)
        a.wake.set()

    def bolge_sira(self, zid, sira):
        a = self._app
        with a.lock:
            if sira == "RGB" or sira not in ORDERS:
                a.color_order.pop(zid, None)
            else:
                a.color_order[zid] = sira
        a.wake.set()

    def bolge_canli(self, zid, veri):
        """Pencere açıkken canlı uygulanır (sahnede hemen görünür): vleds ya da halka (fan) ayarı."""
        kw = {}
        if "vleds" in veri:
            kw["vleds"] = max(1, min(120, int(veri["vleds"])))
        if "halka" in veri:
            kw["fan"] = self._halka(veri["halka"], int(veri.get("toplam") or 1))
        self._app._zone_live(zid, **kw)

    @staticmethod
    def _halka(h, total):
        count = max(1, min(8, int(h.get("count", 3))))
        per = max(2, total // count)
        k = max(1, min(per - 1, int(h.get("inner_leds") or round(per * float(h.get("inner", 0.4))))))
        return {"on": bool(h.get("on")), "count": count, "ring": h.get("ring") if h.get("ring") in FAN_RINGS else FAN_RINGS[0],
                "inner_leds": k, "inner": round(k / per, 3), "start": int(h.get("start", -90)), "cw": bool(h.get("cw", True)),
                "order": "Ardışık" if h.get("order") == "Ardışık" else "Sıralı", "first": "Dış" if h.get("first") == "Dış" else "İç"}

    def bolge_kaydet(self, zid, veri, uygula=True):
        """Kaydeder. veri: fan, ters, parlaklik, led, gorunen. uygula: LED sayısını donanıma yazar, testi kapatır."""
        a, z = self._app, self._bolge_bul(zid)
        if z is None:
            return
        resizable = z["hi"] > z["lo"]
        with a.lock:
            if z["fan_ok"]:
                (a.fans.add if veri.get("fan") else a.fans.discard)(zid)
            cfg = a.zone_cfg.setdefault(zid, {})
            cfg["bright"] = max(0, min(100, int(veri.get("parlaklik", 100))))
            if not resizable and not z["mat"]:
                cfg["vleds"] = max(1, min(120, int(veri.get("gorunen", 1))))
            if zid in a.layout:
                a.layout[zid]["rev"] = bool(veri.get("ters"))
            a.layout_ver += 1
            if uygula:
                a.test = None
            if self._bolge and self._bolge["zid"] == zid:
                self._bolge.update(cfg=json.loads(json.dumps(cfg)), sira=a.color_order.get(zid, "RGB"))
                if resizable:
                    self._bolge["n"] = int(veri.get("led", z["n"]))
        if uygula and resizable:
            a.cmds.put(("resize", zid, max(int(veri.get("led", z["n"])), z["lo"])))
        a._save_now()
        a.wake.set()

    def bolge_vazgec(self, zid):
        """Pencere kaydetmeden kapandı: son kayıtlı hâle döner."""
        a, z, b = self._app, self._bolge_bul(zid), self._bolge
        if not b or b["zid"] != zid:
            with a.lock:
                a.test = None
            return
        with a.lock:
            a.test = None
            if b["cfg"]:
                a.zone_cfg[zid] = b["cfg"]
            else:
                a.zone_cfg.pop(zid, None)
            a.layout_ver += 1
        self.bolge_sira(zid, b["sira"])
        if z is not None and z["hi"] > z["lo"]:
            a.cmds.put(("resize", zid, max(b["n"], z["lo"])))
        self._bolge = None
        a.wake.set()

    # ================= Telefon kumandası =================
    def _telefon_kur(self):
        """Ayar açıksa ve sunucu çalışmıyorsa başlatır; hata metni ya da None."""
        a = self._app
        if not a.s.get("phone_remote") or not self._acik("telefon"):
            return None
        if self._telefon is None:
            self._telefon = Telefon(self, a.s, self._kaydet, lambda: a.uiq.put(("telefon", bool(a.power))),
                                    port=tel_mod.PORT)
        self._telefon_hata = (None if self._telefon.acik else self._telefon.baslat()) or ""     # açılışta sessiz kalmasın: kart gösterir
        if self._telefon.acik and a.s.get("phone_tunnel"):
            self._telefon.uzak_ac(a.s["phone_note"])
        return self._telefon_hata or None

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
                "telefonlar": [x["ad"] for x in self._app.s.get("phone_tokens", [])], "hata": self._telefon_hata,
                "kapatma": bool(self._app.s.get("phone_power")), "fare": bool(self._app.s.get("phone_mouse")), "uac": bool(self._app.s.get("phone_uac")),
                "uzak": bool(self._app.s.get("phone_tunnel")),
                "uzak_durum": t.tunel.durum if t and t.tunel else "", "uzak_hazir": bool(t and t.tunel and t.tunel.adres)}

    def bilgisayar(self, eylem):
        """Telefondan: uyut / kapat / yeniden (30 sn sonra) / iptal. Yalnızca Sistem kartında izin verildiyse."""
        if not self._app.s.get("phone_power"):
            raise PermissionError("Bilgisayarda izin verilmedi: Sistem > Telefondan kontrol")
        if eylem == "uyut":
            threading.Timer(1, bilgisayari_uyut).start()      # önce telefona yanıt gitsin
            return True
        komut = {"kapat": ["/s", "/t", "30"], "yeniden": ["/r", "/t", "30"], "iptal": ["/a"]}[eylem]     # /f yok: kaydedilmemiş belge korunur
        return subprocess.run(["shutdown", *komut], capture_output=True, creationflags=0x08000000).returncode == 0

    def zamanla(self, eylem, dakika=0):
        """Telefondan uyku zamanlayıcısı: dakika sonra uyut / kapat; eylem "" ise iptal. RGB Studio kapanırsa zamanlayıcı da biter."""
        if eylem and not self._app.s.get("phone_power"):      # iptal izinsiz de olur: izin sonradan kapatılmış olabilir
            raise PermissionError("Bilgisayarda izin verilmedi: Sistem > Telefondan kontrol")
        if eylem not in ("", "uyut", "kapat") or eylem and not 1 <= dakika <= 720:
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

    def _fare_izni(self):
        if not self._app.s.get("phone_mouse"):
            self._fare.birak()
            raise PermissionError("Bilgisayarda izin verilmedi: Sistem > Telefondan kontrol")

    def girdi(self, olaylar):
        """Telefondan fare / klavye olayları (fare.py). Yalnızca Sistem kartında izin verildiyse."""
        self._fare_izni()
        if not izin_ekrani.acik():
            self._fare.isle(olaylar)
        elif self._app.s.get("phone_uac"):
            self._izin_ekrani.yolla(olaylar)
        else:
            raise PermissionError("Bilgisayar yönetici izni soruyor. Telefondan yanıtlamak için: Sistem > Telefondan kontrol")
        return True

    def oyuna_don(self):
        self._fare_izni()
        return self._fare.oyuna_don()

    def ekranlar(self):
        """Bağlı ekranların adları: önce ana ekran."""
        return ["Ana ekran", *(f"{i}. ekran" for i in range(2, len(ekranlar()) + 1))]

    # ---- seçilen ekranda aç (ekranda.py) ----
    def ekran_durum(self):
        self._fare_izni()
        return {"ekranlar": self.ekranlar(), "kisayollar": self._app.s["screen_items"]}

    def uygulamalar(self):
        """Başlat menüsündeki uygulamalar (telefonda kısayol eklerken)."""
        self._fare_izni()
        return ekranda.uygulamalar(yenile=True)

    def ekranda_ac(self, ac, ekran):
        """Siteyi ya da kısayollardaki uygulamayı o ekranda açar; pencere hemen yerleşmediyse False (arkada sürer)."""
        self._fare_izni()
        if not ekranda.ADRES.fullmatch(str(ac)) and all(k["ac"] != ac for k in self._app.s["screen_items"]):
            raise ValueError("Bu uygulama kısayollarda yok")
        self._fare.oyunu_hatirla()
        return self._ekranda.ac(ac, int(ekran))

    def ekran_ekle(self, ad, ac):
        self._fare_izni()
        s, ad = self._app.s, str(ad).strip()[:40]
        if not ad or not (ekranda.ADRES.fullmatch(str(ac)) or any(u["ac"] == ac for u in ekranda.uygulamalar())):
            raise ValueError("Bu adres ya da uygulama eklenemez")
        s["screen_items"] = [*(k for k in s["screen_items"] if k["ac"] != ac), {"ad": ad, "ac": ac}]
        self._kaydet()
        return self.ekran_durum()

    def ekran_sil(self, ac):
        self._fare_izni()
        self._app.s["screen_items"] = [k for k in self._app.s["screen_items"] if k["ac"] != ac]
        self._kaydet()
        return self.ekran_durum()

    # ---- Modlar sayfası (kipler.py; "mod_*" yöntemleri ışık efektleridir) ----
    def kipler(self):
        a = self._app
        return {**self._kipler.durum(), "ekranlar": self.ekranlar(), "semalar": [p["name"] for p in a.layout_presets], "guc": bool(a.power),
                "oto": [k for k in ozellikler.ISTEGE_BAGLI if self._acik(k)],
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
            if self._telefon:
                self._telefon.durdur()
            guvenlik_duvari(False)
        self._kaydet()
        return self.telefon()

    def telefon_kod(self):
        if not (self._telefon and self._telefon.acik):
            return {"hata": "Telefon kumandası kapalı"}
        kod = self._telefon.kod_uret()
        return {"kod": kod, "sure": tel_mod.KOD_SURE, "qr": qr(f"{self.telefon()['adres']}/#{kod}")}   # okutunca kod kendiliğinden girilir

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
        return self.telefon()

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
                "reklam_test": bool(a.s.get("dev_ads"))}

    # ================= Tema sayfası =================
    def temalar(self):
        a = self._app
        tile = lambda n, c, mine: {"ad": n, "t": theme_full(c), "benim": mine}
        return {"secili": a.s.get("theme", "Mor"), "anahtarlar": [list(k) for k in THEME_KEYS if k[0] != "heading"],
                "temalar": [tile(n, BUILTIN_THEMES[n], False) for n in sorted(BUILTIN_THEMES, key=tr_key)] +
                           [tile(t["name"], t["colors"], True) for t in sorted(a.user_themes, key=lambda t: tr_key(t["name"]))],
                "fontlar": yazitipi.liste(), "font_dosyalari": yazitipi.eklenenler()}

    def tema_uygula(self, ad):
        self._app._apply_theme_name(ad)
        self._renk_uygula()
        return self._gorunum()

    def tema_onizle(self, tema):
        """Kaydetmeden CSS değerleri (kaydırıcı sürüklenirken)."""
        return self._gorunum(tema or {})

    def tema_kaydet(self, eski, ad, tema):
        """Kendi temasını yazar (eski None: yeni tema) ve uygular; yeni görünüm ya da {"hata"}."""
        a = self._app
        ad = str(ad or "").strip()[:40]
        if not ad:
            return {"hata": "Temaya bir ad ver."}
        if ad in BUILTIN_THEMES or any(t["name"] == ad and t["name"] != eski for t in a.user_themes):
            return {"hata": "Bu adla bir tema zaten var, başka bir ad seç."}
        a._save_user_theme(eski, ad, theme_full(tema))
        return self.tema_uygula(ad)

    def tema_sil(self, ad):
        self._app._remove_user_theme(ad)
        self._kaydet()
        self._renk_uygula()
        return self._gorunum()

    def font_ekle(self):
        """Yazı tipi dosyası seçtirip programa ekler: {"ad"}, {"hata"} ya da None (vazgeçildi)."""
        path = self._dosya(turler=("Yazı tipi (*.ttf;*.otf;*.woff;*.woff2)",))
        if not path:
            return None
        try:
            return {"ad": yazitipi.ekle(path)}
        except (OSError, ValueError) as e:
            return {"hata": f"Yazı tipi eklenemedi: {e}"}

    def tema_kod(self, ad):
        return theme_to_code(ad, self._app._theme_colors(ad))

    def tema_ice(self, metin):
        """Paylaşım kodundan / dosya içeriğinden tema ekler: {"ad"} ya da {"hata"}."""
        a = self._app
        try:
            name, cols = theme_from_text(metin)
        except ValueError as e:
            return {"hata": f"Tema eklenemedi: {e}"}
        used = set(BUILTIN_THEMES) | {t["name"] for t in a.user_themes}
        base, k = name, 2
        while name in used:
            name, k = f"{base} {k}", k + 1
        a.user_themes.append({"name": name, "colors": dict(cols)})
        self._kaydet()
        return {"ad": name}

    def tema_dosyadan(self):
        path = self._dosya(turler=("RGB Studio teması (*.json)", "Hepsi (*.*)"))
        if not path:
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return self.tema_ice(f.read(200000))
        except OSError as e:
            return {"hata": f"Dosya okunamadı: {e}"}

    def tema_dosyaya(self, ad):
        safe = "".join(ch for ch in ad if ch.isalnum() or ch in " -_").strip() or "tema"
        path = self._dosya(kaydet=True, ad=f"{safe}.rgbtema.json", turler=("RGB Studio teması (*.json)",))
        if not path:
            return None
        import base64
        data = base64.urlsafe_b64decode(self.tema_kod(ad).split(":", 1)[1]).decode("utf-8")
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
        except OSError as e:
            return {"hata": f"Tema kaydedilemedi: {e}"}
        return {"yol": path}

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
        a._set_status(f"{ver} indiriliyor…", "ok")
        threading.Thread(target=guncelleme.install_async,
                         args=(ver, url, lambda v: a.uiq.put(("updated", v)),
                               lambda e: a.uiq.put(("update_failed", e))), daemon=True).start()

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

    # ================= Işıklar sayfası =================
    def sahne(self):
        """Sahnedeki kutular ve LED konumları (1000×620'lik alanda). Canlı renkler ayrı gelir (_kare)."""
        a = self._app
        with a.lock:
            scene = a.scene_ui
            center = list(a.layout_center)
        self._son_sahne = scene
        return {"en": SCENE[0], "boy": SCENE[1], "merkez": center, "gizli": list(a.s.get("hidden_zones") or []),
                "kutular": [{"id": t["id"], "ad": t["label"], "kutu": [round(v, 1) for v in t["box4"]],
                             "pos": [[round(x, 1), round(y, 1)] for x, y in pos], "r": round(r, 2),
                             "daire": [[round(v, 1) for v in c] for c in t.get("circles") or []]}
                            for t in scene for pos, r in [fit_dots(t["pos"], t["box4"])]]}   # noktalar kutudan / başlıktan taşmaz

    def sahne_ac(self, acik):
        self._sahne_acik = bool(acik)

    def _kare(self):
        """Canlı kare: {bölge: "rrggbb…"} ve sahne değiştiyse y=true (sayfa sahne() ile yeniden alır)."""
        a = self._app
        with a.lock:
            pv, scene = a.preview, a.scene_ui
        try:
            k = {z: bytes(max(0, min(255, int(v))) for c in cols for v in c).hex() for z, cols in pv.items()}
        except (TypeError, ValueError):
            return None
        return {"k": k, "y": scene is not self._son_sahne}

    def isiklar(self):
        a = self._app
        favs, target = set(a.favorites), a._target_key()
        sel = [z for z in a.layout_multi if z in a.layout]
        dirs = {a._effective_dir(z) for z in sel} if sel else {a.direction}
        groups = []
        for g in sorted(a.layout_groups, key=lambda g: tr_key(g["name"])):
            mk = {a.zone_modes.get(m) for m in g["members"]}
            groups.append({"id": g["id"], "ad": g["name"], "uyeler": list(g["members"]),
                           "adlar": sorted((a._zone_title(m) for m in g["members"]), key=tr_key),
                           "yon": g.get("dir") if g.get("dir") in DIRECTIONS else f"genel ({a.direction.lower()})",
                           "mod": a._mode_name(next(iter(mk))) if len(mk) == 1 and None not in mk else "genel mod"})
        hint = ""
        with a.lock:
            scene = a.scene_ui
        hidden = set(a.s.get("hidden_zones") or [])
        if (a._ses_ister(a.mode_key) or a._ses_ister(DENEME)) and self._acik("sarki"):
            hint = AUDIO.error or ("♪  Bilgisayarda çalan sesi dinliyor" +
                                   (f" ({AUDIO.backend})" if AUDIO.backend else "") + ". Bir şarkı aç.")
        return {
            "mod": a.mode_key, "mod_adi": a._mode_name(a.mode_key), "hedef": target,
            "hedef_benim": a._custom(target) is not None, "hedef_atolye": a._mode_cls(target) is atolye.KatmanliEfekt,
            "bolumler": [{"ad": t, "modlar": [{"k": k, "ad": a._mode_name(k), "rozet": color_badge(a._mode_cls(k)),
                                               "fav": k in favs} for k in keys]} for t, keys in a._mode_sections()],
            "bolgeler": [{"id": t["id"], "ad": t["label"]} for t in scene if t["id"] not in hidden],   # telefondaki cihaz seçimi
            "secili": sorted(a.layout_multi), "ozel": len(a.zone_modes), "ipucu": hint, "ses_hata": bool(AUDIO.error),
            "palet": [{"rgb": to_hex(p["rgb"]), "on": bool(p["on"])} for p in a.palette],
            "hiz": a.speed_pct, "parlaklik": a.bright_pct, "yogunluk": int(round(a.intensity * 100)),
            "kaydirici_bilgi": SLIDER_INFO, "yuzde100": dict(SLIDER_MAX), "yuzde100_varsayilan": dict(SLIDER_MAX_DEFAULT),
            "yuzde100_sinir": {k: list(v) for k, v in SLIDER_MAX_LIMITS.items()},
            "akis": a.flow, "akislar": list(FLOWS), "yon": next(iter(dirs)) if len(dirs) == 1 else None,
            "yonler": list(DIRECTIONS), "yon_secili": len(sel),
            "yon_ozel": any((a.layout.get(z) or {}).get("dir") or (a._group_of(z) or {}).get("dir") for z in sel),
            "gruplar": groups,
            "semalar": [{"ad": p["name"], "fav": bool(p.get("fav"))} for p in a.layout_presets],
            "tepki": {"kb": a.react_kb, "ms": a.react_ms, "kb_sec": list(KB_REACTIONS), "ms_sec": list(MOUSE_REACTIONS),
                      "isik": {k: to_hex(c) if c else "" for k, c in a.react_light.items()},
                      "sure": {"kb": [react_life(a.react_kb, a.react_time["kb"]), bool(a.react_time["kb"])],
                               "ms": [react_life(a.react_ms, a.react_time["ms"]), bool(a.react_time["ms"])],
                               "sinir": [REACT_MIN, REACT_MAX]},
                      "gecis": a.color_switch, "renkler": [{"rgb": to_hex(c), "on": True} for c in a.react_colors],
                      "hata": INPUT.error or ""},
            "kisayollar": [{"tuslar": hotkey_label(h["keys"]), "eylem": dict(HOTKEY_ACTIONS).get(h.get("action"), "?"),
                            "k": h.get("action")} for h in a.hotkeys],
            "eylemler": [list(x) for x in HOTKEY_ACTIONS],
            "kilit": {"caps": bool(a.lock_keys.get("caps")), "num": bool(a.lock_keys.get("num")),
                      "scroll": bool(a.lock_keys.get("scroll")), "renk": to_hex(a.lock_color), "yanip": bool(a.lock_flash),
                      "yanip_renk": to_hex(a.lock_flash_color), "bilgi": a.lock_info},
        }

    def _isik(self):
        self._kaydet()
        return self.isiklar()

    # ---- seçim ve modlar ----
    def sec(self, idler):
        a = self._app
        a.layout_multi = {z for z in idler if z in a.layout}
        if a.deneme:
            a._sync_zone_ov()          # denenen efekt yeni seçime geçer
        return self.isiklar()

    def mod_uygula(self, k):
        self._app._apply_mode(k)
        return self._isik()

    def mod_favori(self):
        self._app._toggle_favorite()
        return self._isik()

    def mod_sil(self):
        a = self._app
        m = a._custom(a._target_key())
        if m:
            a._remove_custom_mode(m["id"])
        return self._isik()

    def mod_bilgi(self, duzenle):
        """Mod düzenleyicinin açılış değerleri. duzenle False: seçili moddan yeni mod. {"hata"} dönebilir."""
        a = self._app
        key = a._target_key()
        cls, m = a._mode_cls(key), a._custom(key)
        if cls is None:
            return {"hata": "Seçili cihazların modları farklı. Önce listeden bir mod seç."}
        if duzenle and not m:
            return {"hata": "Hazır modlar değiştirilemez. Bu modu düzenlemek için önce 'Yeni mod olarak kaydet' ile "
                            "kendi modunu oluştur."}
        data = {k: m[k] for k in ("palette", "speed", "intensity", "brightness") if k in m} if m else a._current_settings()
        data.update(a._mode_audio(key))
        thr = float(data.get("thr", 1.5))
        step = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
        return {"id": m["id"] if duzenle else None, "temel": cls.name, "sarki": bool(getattr(cls, "needs_audio", False)),
                "ad": m["name"] if duzenle else f"{a._mode_name(key)} (benim)",
                "palet": [{"rgb": to_hex(c["rgb"]), "on": bool(c.get("on", True))} for c in data.get("palette") or []]
                         or [{"rgb": "#8b5cf6", "on": True}],
                "hiz": pct_from_speed(data.get("speed", 1.0)), "parlaklik": int(data.get("brightness", a.bright_pct)),
                "yogunluk": int(data.get("intensity", 100)), "duyarlilik": int(round(float(data.get("sens", 1.0)) * 100)),
                "hassasiyet": len(THR_STEPS) - step, "hassasiyet_ust": len(THR_STEPS),
                "odak": data.get("focus", "Tümü") if data.get("focus") in FOCUS else "Tümü", "odaklar": list(FOCUS),
                "bilgi": SLIDER_INFO}

    def mod_kaydet(self, veri):
        a = self._app
        name = str(veri.get("ad") or "").strip()
        if not name:
            return self.isiklar()
        out = {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in _renkler(veri.get("palet"))],
               "speed": round(speed_from_pct(int(veri["hiz"])), 3), "brightness": int(veri["parlaklik"]),
               "intensity": int(veri["yogunluk"])}
        if veri.get("sarki"):
            n = len(THR_STEPS)
            out.update({"focus": veri.get("odak") if veri.get("odak") in FOCUS else "Tümü",
                        "sens": round(int(veri["duyarlilik"]) / 100, 2),
                        "thr": THR_STEPS[max(0, min(n - 1, n - int(veri["hassasiyet"])))]})
        if veri.get("id"):
            a._update_custom_mode(veri["id"], name, out)
        else:
            kaynak = a._custom(a._target_key())
            if kaynak and "tarif" in kaynak and veri["temel"] == kaynak["base"]:      # katmanlı modun kopyası katmanlarıyla
                out["tarif"] = json.loads(json.dumps(kaynak["tarif"]))
            a._add_custom_mode(name, veri["temel"], out)
        return self._isik()

    # ---- Efekt Atölyesi (Oluştur sekmesi) ----
    def atolye_bilgi(self):
        """Oluştur sekmesinin seçenekleri; numpy kurulu değilse {"hata"}."""
        if not atolye.yukle():
            return {"hata": "Katmanlı efektler için numpy paketi gerekli. Sistem sayfasından eksik paketleri kur."}
        ses = self._acik("sarki")
        return {"desenler": [{"k": k, "ad": ad, "not": yazi, "ayar": list(ayar), "boyut": boyut, "bas": bas}
                             for k, (ad, yazi, ayar, boyut, bas) in tarif.DESENLER.items() if ses or k != "ses"],
                "ses_acik": ses, "ses_adi": tarif.DESENLER["ses"][0],
                "karisimlar": [{"k": k, "ad": ad, "not": yazi} for k, (ad, yazi) in tarif.KARISIMLAR.items()],
                "paletler": [{"ad": ad, "renkler": r} for ad, r in tarif.PALETLER], "yonler": list(DIRECTIONS),
                "azami": tarif.AZAMI_KATMAN, "sure": list(tarif.SURE), "gecis": list(tarif.GECIS),
                "sablonlar": [{"ad": ad, "tarif": t} for ad, t in tarif.SABLONLAR if ses or all(k["desen"] != "ses" for k in t["katmanlar"])]}

    def atolye_kapsamlar(self):
        """Katmanın yanabileceği yerler: bilgisayarda bulunan cihaz türleri ve gruplar."""
        a = self._app
        var = {tarif.kapsam_turu(z["dtype"], z["fan_ok"] and z["zid"] in a.fans) for z in a.zone_info}
        return [{"k": k, "ad": ad} for k, ad in tarif.KAPSAM.items() if k in var] + \
               [{"k": "g:" + g["id"], "ad": "▣ " + g["name"]} for g in a.layout_groups]

    def atolye_ac(self):
        """Seçili (hedef) mod katmanlıysa düzenlenecek hâli: {"id", "ad", "tarif"}; değilse None."""
        a = self._app
        k = a._target_key()
        m = a._custom(k)
        return {"id": m["id"], "ad": m["name"], "tarif": tarif.temizle(m.get("tarif"))} if m and a._mode_cls(k) is atolye.KatmanliEfekt else None

    def atolye_dene(self, veri, mid=None):
        """Tarifi kaydetmeden cihazlarda gösterir; None: denemeyi bitirir."""
        self._app._dene(veri and tarif.temizle(veri), mid)

    def atolye_kaydet(self, mid, ad, veri):
        """Efekti Modlarım'a yazar ve denendiği cihazlarda çalıştırır. Dönüş: isiklar() + "kayit": {"id", "ad"}."""
        a, t = self._app, tarif.temizle(veri)
        ad = str(ad or "").strip()[:40] or "Adsız efekt"
        a._dene(None)
        m = a._custom(f"c:{mid}") if mid else None
        if m:
            a._update_custom_mode(mid, ad, {"tarif": t})
            if a._target_key() != "c:" + mid:
                a._apply_mode("c:" + mid)
        else:
            m = a._add_custom_mode(ad, atolye.KatmanliEfekt.name,
                                   {"palette": [], "speed": 1.0, "brightness": int(a.bright_pct), "intensity": 100, "tarif": t})
        return {**self._isik(), "kayit": {"id": m["id"], "ad": m["name"]}}

    def atolye_kod(self, ad, veri):
        return tarif.koda(ad, veri)

    def atolye_koddan(self, metin):
        try:
            ad, t = tarif.koddan(metin)
        except ValueError as e:
            return {"hata": str(e)}
        return {"ad": ad, "tarif": t}

    def atolye_yazidan(self, metin):
        r = tarif.yazidan(metin)
        if not r:
            return {"hata": "Yazıda bildiğim bir desen ya da renk yok. Örnek: mor ve mavi yavaş dalga, üstünde beyaz parıltı"}
        return {"ad": r[0], "tarif": r[1]}

    def genel_moda(self):
        self._app._reset_selected_modes()
        return self._isik()

    # ---- palet ve kaydırıcılar ----
    def palet(self, liste):
        a = self._app
        a.palette = _renkler(liste)
        a._sync_palette()
        self._kaydet()
        return [{"rgb": to_hex(p["rgb"]), "on": bool(p["on"])} for p in a.palette]

    def kaydirici(self, ad, deger, bitti=False):
        """ad: hiz / parlaklik / yogunluk. Sürüklerken kaydetmez; bırakınca (bitti) kaydeder."""
        a = self._app
        ad = {"hiz": "speed", "parlaklik": "bright", "yogunluk": "intensity"}.get(ad)
        if ad is None:
            return
        a._set_sliders(**{ad: max(0 if ad == "bright" else 1, min(100, int(deger)))})
        if bitti:
            self._kaydet()

    def yuzde100(self, degerler=None):
        self._app._set_slider_max(degerler or dict(SLIDER_MAX_DEFAULT))
        return self._isik()

    # ---- yerleşim ----
    def akis(self, f):
        if f in FLOWS:
            self._app._set_flow(f)
        return self._isik()

    def yon(self, d):
        if d in DIRECTIONS:
            self._app._set_direction(d)
        return self._isik()

    def yon_sifirla(self):
        self._app._clear_dir_override()
        return self._isik()

    def arac(self, eylem):
        if eylem in ("rotate", "reverse", "grow", "shrink", "reset"):
            self._app._layout_tool(eylem)
        return self._isik()

    def tasi(self, idler, dx, dy):
        self._app._move_boxes(list(idler), float(dx), float(dy))
        self._kaydet()

    def alan(self, en, boy):
        """Sahnenin boyutu (çerçeve sürüklenince). Cihazların ve MERKEZ'in kapladığı yerden küçük olamaz."""
        a = self._app
        with a.lock:
            kutular = [t["box4"] for t in a.scene_ui]
            mx, my = a.layout_center
        en = max([float(en), mx] + [b[0] + b[2] for b in kutular])
        boy = max([float(boy), my] + [b[1] + b[3] for b in kutular])
        a.s["scene_size"] = set_scene_size(en, boy)
        self._kaydet()
        return self.sahne()

    def merkez(self, x, y):
        self._app._move_center(float(x), float(y))
        self._kaydet()

    # ---- gruplar ve şemalar ----
    def grupla(self):
        a = self._app
        ids = sorted(z for z in a.layout_multi if z in a.layout)
        if len(ids) < 2:
            return {"hata": "Gruplamak için sahnede en az iki cihaz seç."}
        used, k = {g["name"] for g in a.layout_groups}, 1
        while f"Grup {k}" in used:
            k += 1
        a._make_group(f"Grup {k}", ids)
        return self._isik()

    def gruptan_cikar(self):
        self._app._ungroup_selected()
        return self._isik()

    def grup_dagit(self, gid):
        self._app._delete_group(gid)
        return self._isik()

    def grup_ad(self, gid, ad):
        a = self._app
        g = next((g for g in a.layout_groups if g["id"] == gid), None)
        if g and str(ad or "").strip():
            g["name"] = str(ad).strip()
            a._save_groups()
        return self._isik()

    def sema_kaydet(self, ad):
        if str(ad or "").strip():
            self._app._store_preset(str(ad).strip())
        return self._isik()

    def sema_yukle(self, ad):
        a = self._app
        a._load_preset(ad)
        self.sec([])
        return self._isik()

    def sema_sil(self, ad):
        a = self._app
        a.layout_presets = [p for p in a.layout_presets if p["name"] != ad]
        return self._isik()

    def sema_ad(self, eski, yeni):
        a = self._app
        yeni = str(yeni or "").strip()
        if not yeni or yeni == eski:
            return self.isiklar()
        if any(p["name"] == yeni for p in a.layout_presets):
            return {"hata": "Bu adla bir şema zaten var."}
        for p in a.layout_presets:
            if p["name"] == eski:
                p["name"] = yeni
        self._kipler.sema_ad(eski, yeni)
        return self._isik()

    def sema_fav(self, ad):
        self._app._fav_preset(ad)
        return self._isik()

    # ---- tepkiler, kısayollar, kilit tuşları ----
    def tepki(self, tur, secenek):
        if secenek in (KB_REACTIONS if tur == "kb" else MOUSE_REACTIONS):
            self._app._set_reaction("kb" if tur == "kb" else "ms", secenek)
        return self._isik()

    def tepki_isik(self, tur, renk):
        """Tuş ışığı tepkisinin rengi ("kb" klavye, "ms" fare); renk boşsa program tepki renklerinden kendisi seçer."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        c = next((tuple(x["rgb"]) for x in _renkler([{"rgb": renk, "on": True}])), None) if renk else None
        with a.lock:
            a.react_light = {**a.react_light, tur: c}
        return self._isik()

    def tepki_sure(self, tur, saniye):
        """Tuş ışığının süresi ("kb" klavye, "ms" fare; sn); 0: türün kendi süresi."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        with a.lock:
            a.react_time = clean_react_time({**a.react_time, tur: saniye})
        return self._isik()

    def renk_gecis(self, k):
        self._app._set_color_switch("random" if k == "random" else "list")
        return self._isik()

    def tepki_renkleri(self, liste):
        a = self._app
        cols = [c["rgb"] for c in _renkler(liste)] or [(255, 0, 0)]
        with a.lock:
            a.react_colors = cols
        self._kaydet()
        return [{"rgb": to_hex(c), "on": True} for c in cols]

    def kisayol_basla(self):
        """Kısayol penceresi açıldı: tuşlar dinlenmeye başlar (kisayol_durum ile okunur)."""
        INPUT.start()
        INPUT.diag.clear()
        INPUT.diag_on = True
        INPUT.start_capture()

    def kisayol_durum(self):
        cap = INPUT.capture
        keys = sorted(cap) if cap else []
        return {"tuslar": keys, "etiket": hotkey_label(keys) if keys else "", "bitti": bool(INPUT.capture_done),
                "olaylar": [f"{src:5} {text}" for _, src, text in list(INPUT.diag)[-6:]], "hata": INPUT.error or ""}

    def kisayol_bitir(self):
        INPUT.stop_capture()
        INPUT.diag_on = False

    def kisayol_kaydet(self, tuslar, eylem, index=None):
        a = self._app
        if not tuslar and index is not None and 0 <= index < len(a.hotkeys):
            tuslar = list(a.hotkeys[index]["keys"])           # yalnızca eylem değişti
        if not tuslar or not a._add_hotkey(list(tuslar), eylem, index):
            return {"hata": "Önce tuşlara bas."}
        self.kisayol_bitir()
        return self._isik()

    def kisayol_sil(self, i):
        self._app._remove_hotkey(int(i))
        return self._isik()

    def kisayol_tani(self):
        return self._app._save_key_diag()

    def kilit(self, anahtar, acik):
        a = self._app
        if anahtar in ("caps", "num", "scroll"):
            with a.lock:
                a.lock_keys[anahtar] = bool(acik)
        elif anahtar == "yanip":
            with a.lock:
                a.lock_flash = bool(acik)
        a._update_lock_info()
        a.wake.set()
        return self._isik()

    def kilit_renk(self, renk, yanip=False):
        a = self._app
        rgb = _rgb(renk)
        with a.lock:
            if yanip:
                a.lock_flash_color = rgb
            else:
                a.lock_color = rgb
        a._update_lock_info()
        return self._isik()

    def kilit_goster(self):
        return len(self._app._show_lock_leds())

    # ---- LED yerleşimi penceresi ----
    def _hedef(self, zid):
        a = self._app
        with a.lock:
            return next((t for t in a.scene_ui if t["id"] == zid), None)

    def led_bilgi(self, zid):
        a = self._app
        tg = self._hedef(zid)
        if not zid or zid not in a.layout or tg is None:
            return {"hata": "Önce sahnede tek bir cihaz seç."}
        z = self._bolge_bul(zid) or {}
        names = {i: k for k, i in (z.get("keys") or {}).items()}
        box = a.layout[zid]
        bx, by, bw, bh = box4(box)
        f = lambda v, lo, size: max(0.0, min(1.0, (v - lo) / size if size else 0.5))
        self._led_eski = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
        return {"id": zid, "baslik": a._zone_title(zid), "en": bw, "boy": bh,
                "adlar": [led_label(names[i]) if names.get(i) else f"LED {i + 1}" for i in range(len(tg["pos"]))],
                "frac": [[f(px, bx, bw), f(py, by, bh)] for px, py in tg["pos"]],
                "daire": [[(cx - bx) / bw, (cy - by) / bh, r / bw, r / bh] for cx, cy, r in tg.get("circles") or []],
                "yapistir": bool(a.s.get("led_snap", True))}

    def led_sec(self, zid, i):
        """Seçilen LED cihazda beyaz yanar (i None: söner)."""
        a = self._app
        with a.lock:
            a.led_probe = (zid, int(i)) if i is not None else None
        a.wake.set()

    def led_konum(self, zid, frac):
        self._app._set_custom_pos(zid, [(float(x), float(y)) for x, y in frac] if frac else None)

    def led_sablon(self, zid, tur):
        """Şablonu uygular, yeni konumları döndürür. tur: line (varsayılan) / mouse / ring."""
        a = self._app
        tg, box = self._hedef(zid), a.layout.get(zid)
        if tg is None or box is None:
            return []
        n = len(tg["pos"])
        if tur == "mouse":
            new = mouse_template(n)
        elif tur == "ring":
            new = ring_template(n)
        else:
            a._set_custom_pos(zid, None)
            z = self._bolge_bul(zid) or {}
            plain = dict(box, custom_pos=None)
            bx, by, bw, bh = box4(box)
            fcfg = (a.zone_cfg.get(zid) or {}).get("fan") or {}
            pos = fan_layout(n, plain, fcfg)[0] if tg.get("circles") and fcfg.get("on") else \
                led_positions(n, z.get("mat"), plain)
            return [[(px - bx) / bw, (py - by) / bh] for px, py in pos]
        a._set_custom_pos(zid, new)
        return [list(p) for p in new]

    def led_bitir(self, zid, kaydet):
        """Pencere kapandı: kaydet False ise açılıştaki konumlara döner."""
        a = self._app
        with a.lock:
            a.led_probe = None
        if kaydet:
            box = a.layout.get(zid) or {}
            self._led_eski = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
            self._kaydet()
        else:
            a._set_custom_pos(zid, getattr(self, "_led_eski", None))
        a.wake.set()
