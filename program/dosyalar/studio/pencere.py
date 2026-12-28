"""Programın penceresi: pywebview (WebView2) ile program/dosyalar/arayuz/index.html'i açar, arka plan iş
parçacıklarının uiq kuyruğuna yazdığı olayları sayfaya iletir.

Bağlı olduğu modüller: ayarlar, ikon, kayit, kopru, ozellikler, sistem, telefon, tema
"""

import ctypes
import json
import os
import queue
import shutil
import socket
import sys
import threading
import time

from . import ozellikler
from .ayarlar import APP_DIR
from .ikon import ICON_ICO
from .kayit import bir_kez, gunluk
from .kopru import Kopru
from .sistem import relaunch, RUNTIME_DIR
from .telefon import guvenlik_duvari
from .tema import theme_full

UI_DIR = os.path.join(APP_DIR, "arayuz")
UYKU = 10                 # tepsiye gizlenen sayfa bu kadar saniye sonra uyutulur (yarım kalan kayıtlar bitsin)
LOAD_TIMEOUT = 60         # sayfa bu kadar saniyede Python'a ulaşmazsa açılamadı sayılır


def _js(ad, veri=None):
    return "olay(%s, %s)" % (json.dumps(ad), json.dumps(veri, ensure_ascii=False))


def olay_js(kind, data):
    """uiq olayını sayfadaki olay(ad, veri) çağrısına çevirir; sayfayı ilgilendirmeyen olay için None.
    Uygulamada iş de gerektiren olaylar (cihazlar, güncelleme...) Pencere._olay ile işlenir."""
    if kind == "audio":
        return _js("ses")
    if kind == "status":
        return _js("durum", {"metin": str(data[0]), "durum": data[1]})
    if kind == "bildiri":
        return _js("bildiri", {"metin": str(data[0]), "durum": data[1], "sn": data[2]})
    if kind == "error":
        return _js("hata", str(data))
    if kind == "update_failed":
        return _js("bildiri", {"metin": "Güncelleme yapılamadı: " + str(data), "durum": "warn", "sn": 15})
    if kind == "colors":
        return _js("yenile")
    if kind == "deps_done":
        return _js("paketler", {"tamam": bool(data[0]), "cikti": str(data[1])})
    if kind == "whats_new":
        return _js("surum_notu", {"surum": data[0], "notlar": data[1], "yeni": False})
    if kind == "telefon":             # telefondan gelen değişiklik: güç düğmesi ve sayfa yenilenir (tepsi eylemiyle aynı)
        return _js("guc", bool(data)) + ";window.olay&&" + _js("yenile")
    if kind == "gorunum":             # renk uyumu: duvar kağıdı değişti
        return _js("gorunum")
    if kind == "openrgb_locate?":
        return _js("konum_sor")
    return None


def animasyon_acik():
    """Windows'ta Erişilebilirlik > Görsel efektler > Animasyon efektleri (sayfanın prefers-reduced-motion'ı da buna bakar)."""
    acik = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(acik), 0)
    return bool(acik.value)


class Pencere:
    """Pencerenin durumu ve olay döngüsü. win, webview penceresidir; adim() testte sahte pencereyle çalışır."""

    def __init__(self, app, api, win, gorunur=True):
        self.app, self.api, self.win = app, api, win
        self.gorunur = gorunur                # gizliyken sayfaya hiçbir şey gönderilmez
        self.gizlendi = time.monotonic()      # None: sayfa uyutuldu
        self.bekleyen = {}                    # gizliyken gelen olaylar: {tür: js}, her türün sonuncusu; pencere açılınca gönderilir
        self.son_kare = 0.0
        self.kapaniyor = self.windows_kapaniyor = self.acilamadi = False
        self.gidiyor = False                  # kapanış animasyonu oynuyor
        self.kilit = threading.Lock()         # gizle / goster: biten kapanış, o an yeniden açılan pencereyi gizlemesin
        self.t0 = time.time()

    def yolla(self, kind, js):
        if self.gorunur:
            self.win.evaluate_js("window.olay&&" + js)
        else:                             # uyuyan sayfada evaluate_js sayfa uyanana kadar döngüyü durdururdu
            self.bekleyen.pop(kind, None)
            self.bekleyen[kind] = js

    def _sayfa_gorunsun(self, acik):
        """Pencere gizlenince WebView2'nin haberi olmuyor, görünmeyen sayfayı çizmeyi sürdürüyordu: denetim de gizlenir."""
        from System import Action
        self.win.native.Invoke(Action(lambda: setattr(self.win.native.browser.webview, "Visible", acik)))

    def _saydam(self, x):
        """Pencerenin çerçevesiyle birlikte görünürlüğü (0-1). Beklemez: pencere yanıt vermese de çağıran sürer."""
        from System import Action
        form = self.win.native
        def yaz():
            form.Opacity = x
            if x == 1:
                form.AllowTransparency = False      # katmanlı pencere daha yavaş çizilir: yalnızca animasyon boyunca
        try:
            form.BeginInvoke(Action(yaz))
        except Exception:                 # pencere o arada yok edildi
            pass

    def _anim_sn(self, yer):
        """Temadaki "acilis" / "kapanis" kaç saniye sürer; oynamayacaksa 0."""
        a = theme_full(self.app._theme_colors(self.app.s.get("theme", "Mor")))["anim"][yer]
        return a["ms"] / 1000 if a["h"] != "yok" and animasyon_acik() else 0

    def _solma(self, sn, gidis):
        """Çerçeveyi sn sürede belirtir ya da soldurur (içerideki animasyon sayfanındır). Tersi başlarsa bırakır."""
        t0, t = time.monotonic(), 0
        while t < 1 and self.gidiyor == gidis:
            t = min(1, (time.monotonic() - t0) / sn)
            self._saydam(min(1, (1 - t) * 2.5 if gidis else t * 4))
            time.sleep(0.012)

    def _kapanis(self):
        """Kapanış animasyonu; süresi dolunca döner. Süre burada sayılır: takılan sayfa pencereyi açık tutamaz."""
        sn = self._anim_sn("kapanis")
        if sn:
            threading.Thread(target=self.win.evaluate_js, args=("window.olay&&void kapanisOynat()",), daemon=True).start()
            self._solma(sn, True)

    def _gizlen(self):
        try:
            self._kapanis()
        finally:
            with self.kilit:
                if self.gidiyor and not (self.kapaniyor or self.windows_kapaniyor):
                    self.gizle()
                self.gidiyor = False

    def goster(self):
        with self.kilit:
            sn = 0 if self.gorunur and not self.gidiyor else self._anim_sn("acilis") / 2      # zaten açık pencere yeniden oynatmaz
            self.gidiyor = False
            self._saydam(0 if sn else 1)
            self._sayfa_gorunsun(True)
            self.win.show()               # görünen WebView2 kendiliğinden uyanır
            self.win.restore()
            self.gorunur = True
        if sn:
            threading.Thread(target=self._solma, args=(sn, False), daemon=True).start()
        self.api._son_kare = None         # dönünce ilk kare mutlaka gitsin
        self.win.evaluate_js("window.olay&&void " + ("acilisOynat(.5)" if sn else "perdeKaldir()"))
        if self.bekleyen:
            js = ";".join("window.olay&&" + j for j in self.bekleyen.values())
            self.bekleyen.clear()
            self.win.evaluate_js(js)

    def gizle(self):
        self.gorunur = False
        self.gizlendi = time.monotonic()
        self._sayfa_gorunsun(False)       # pencereden önce: gizli pencerenin denetimi değişikliği bildirmez
        self.win.hide()

    def uyut(self):
        """Gizli sayfanın zamanlayıcılarını ve çizimini durdurur, belleğini geri verir."""
        from System import Action
        self.gizlendi = None
        try:
            self.win.native.Invoke(Action(lambda: self.win.native.browser.webview.CoreWebView2.TrySuspendAsync()))
        except Exception as e:            # eski WebView2: sayfa gizli ama uyanık kalır
            gunluk(f"sayfa uyutulamadı: {e}")

    def on_closing(self):
        app = self.app
        if self.kapaniyor:
            return True
        if app.tray is not None and app.s.get("keep_in_tray", True):
            if not self.gidiyor:
                self.gidiyor = True
                threading.Thread(target=self._gizlen, daemon=True).start()      # pencere iş parçacığı beklemez
            if not app.s.get("tray_told"):
                app.s["tray_told"] = True
                try:
                    app.tray.notify("Arka planda çalışmaya devam ediyor. Saatin yanındaki simgeden açabilirsin.",
                                    "RGB Studio")
                except Exception:
                    pass
        else:
            app.uiq.put(("tray", "quit?"))
        return False

    def _form_kapaniyor(self, _form, e):      # pywebview'inkinden sonra çalışır: Windows kapanırken tepsiye gizlenip kapanmayı durdurma (14.0)
        if str(e.CloseReason) == "WindowsShutDown":
            self.windows_kapaniyor = True
            e.Cancel = False

    def kapanisi_izle(self):
        self.win.native.FormClosing += self._form_kapaniyor

    def _duvar_sor(self, action):         # ayrı iş parçacığında: kutu açıkken olay döngüsü durmasın. 0x40134: evet / hayır, soru, üstte
        if ctypes.windll.user32.MessageBoxW(None, "Duvar kağıdı sayfasında kaydedilmemiş değişiklikler var. Yine de kapatılsın mı?",
                                            "RGB Studio", 0x40134) == 6:
            self.api.duvar._kirli = False
            self.app.uiq.put(("tray", action))

    def _tepsi(self, action):
        app, api = self.app, self.api
        if action in ("quit?", "restart") and api.duvar._kirli:       # "quit?": kullanıcı kapatıyor; "quit": program kendi kapanıyor, sorulmaz
            threading.Thread(target=self._duvar_sor, args=(action,), daemon=True).start()
            return
        if action in ("quit", "quit?", "restart"):
            gunluk("kapanıyor: " + ("yeniden başlatma" if action == "restart" else "çıkış istendi"))
            if action == "restart":
                app._save_now()
                relaunch(["--restarted"])
            self.kapaniyor = True
            if api._telefon:
                api._telefon_durdur()     # tünel süreci geride kalmasın
            solma = None
            if action == "quit?" and self.gorunur:      # güncelleme ve yeniden başlatma beklemez
                self.gidiyor = True
                solma = threading.Thread(target=self._kapanis, daemon=True)
                solma.start()             # _quit fanların bırakılmasını bekleyebilir: pencere bu sırada kapanır
            app._quit()
            if solma:
                solma.join(3)
            self.win.destroy()
            return
        if action == "show" or action.startswith("page:"):
            self.goster()
            if action != "show":
                self.win.evaluate_js("sayfaAc(%s)" % json.dumps(action[5:]))
            return
        app._tray_action(action)          # ışık, sonraki mod, favori mod, parlaklık, OpenRGB'yi yeniden başlat
        self.yolla("telefon", olay_js("telefon", app.power))

    def _olay(self, kind, data):
        """Uygulamada da iş gerektiren olaylar; sayfaya gidecek JS'i döndürür (yoksa None)."""
        app = self.app
        if kind == "status":              # sayfa henüz yüklenmediyse olay kaybolur: açılınca durum() bunu okur
            app._status_now = data
        if kind == "devices":
            app._on_devices(data)
            return _js("cihazlar")
        if kind == "next_mode":
            app._next_mode()
            return _js("yenile")
        if kind == "updated":             # yeni sürüm kuruldu: onu başlat, bu kopyayı kapat
            app._set_status(f"Yeni sürüm {data} kuruldu, yeniden başlatılıyor…", "ok")
            relaunch(["--restarted"])
            app.uiq.put(("tray", "quit"))
            return None
        if kind == "update_found" or (kind == "update_check" and isinstance(data, tuple)):
            ver, url, notes = data
            self.api._guncelleme = (ver, url)
            return _js("surum_notu", {"surum": ver, "notlar": notes, "yeni": True})
        if kind == "update_check":
            from .ayarlar import APP_VERSION
            return _js("guncelleme", data if isinstance(data, str)
                       else f"En güncel sürümü kullanıyorsun ({APP_VERSION}) ✓")
        return olay_js(kind, data)

    def dongu(self):
        app = self.app
        hata = self.api._telefon_kur()        # sayfanın yüklenmesi beklenmez: telefon bilgisayarın açıldığını hemen görsün (13.23)
        if app.s.get("phone_remote") and ozellikler.acik(app.s, "telefon"):         # kuralın içeriği sürümle değişebilir: her açılışta yenilenir
            threading.Thread(target=guvenlik_duvari, args=(True,), daemon=True).start()
        if hata:
            from .kayit import write_log
            write_log(hata, "telefon")
        while app.running and not self.acilamadi:
            self.adim()

    def adim(self):
        """Döngünün bir turu: gizli sayfayı uyutur, canlı kareyi yollar, en çok bir olay işler."""
        app, api = self.app, self.api
        app.ui_beat = time.time()             # tek kopya kilidi arayüzün yaşadığını buradan anlar
        if not api._loaded and time.time() - self.t0 > LOAD_TIMEOUT:      # sayfa hiç açılmadı (ör. WebView2 bozuk)
            self.acilamadi = self.kapaniyor = True
            if api._telefon:
                api._telefon_durdur()
            self.win.destroy()
            return
        if not self.gorunur and api._loaded and self.gizlendi is not None and time.monotonic() - self.gizlendi > UYKU:
            self.uyut()
        if api._sahne_acik and self.gorunur:                 # Işıklar açık: canlı kare en çok saniyede 60 kez; ara kareleri sayfa üretir
            now = time.perf_counter()
            if now - self.son_kare >= 1 / 60:
                self.son_kare = now
                try:
                    kare = api._kare()
                    if kare and (kare["y"] or kare != api._son_kare):     # y: sayfa sahneyi yeniden alana kadar söylenir (sürüklerken almaz)
                        api._son_kare = kare
                        self.win.evaluate_js("window.kare&&kare(%s)" % json.dumps(kare))
                except Exception as e:
                    api._son_kare = None        # ulaşmamış olabilir
                    if not self.kapaniyor:      # kapanan pencereye kare yollanamaz: arıza değil
                        bir_kez(("kare", type(e).__name__), "canlı önizleme")
        sure = 0.5 if not self.gorunur else max(0.001, self.son_kare + 1 / 60 - time.perf_counter()) if api._sahne_acik else 0.025
        try:
            kind, data = app.uiq.get(timeout=sure)          # gelen olay beklemeyi hemen bitirir
        except queue.Empty:
            return
        try:
            if kind == "tray":
                self._tepsi(data)
            else:
                js = self._olay(kind, data)
                if js:
                    self.yolla(kind, js)
        except Exception:
            if app.running:
                import traceback
                from .kayit import write_log
                write_log(traceback.format_exc(), "arayüz")


def run(app):
    """Pencereyi açar; kapanana kadar döner. Ana iş parçacığından çağrılır."""
    import webview            # burada: paket yokken modül yine yüklenebilsin (baslat kurmayı önerir)
    gizli = "--tray" in sys.argv and app.tray is not None
    api = Kopru(app)
    api._win = win = webview.create_window("RGB Studio", url=os.path.join(UI_DIR, "index.html"), js_api=api, width=1400,
                                height=900, min_size=(980, 660), background_color="#0b0714", hidden=gizli)
    p = Pencere(app, api, win, not gizli)
    win.events.closing += p.on_closing
    win.events.loaded += p.kapanisi_izle
    threading.Thread(target=api._renk_izle, daemon=True).start()
    threading.Thread(target=api._kip_izle, daemon=True).start()

    # Sabit adreste (pywebview: 42001) WebView2 eski stil.css / kopru.js'i önbellekten açıyordu: her açılışta boş bir port
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    # Adres her açılışta değiştiği için önceki önbellek bir daha kullanılamaz, yalnızca birikir (14.44: 257 MB olmuştu)
    for ad in ("Cache", "Code Cache"):
        shutil.rmtree(os.path.join(RUNTIME_DIR, "webview", "EBWebView", "Default", ad), ignore_errors=True)
    webview.start(p.dongu, http_port=port, storage_path=os.path.join(RUNTIME_DIR, "webview"), private_mode=False,
                  icon=ICON_ICO)       # verilmezse simge kurulumda hazırlanan exe'den alınır; güncelleme o exe'yi yenilemez
    api.duvar._kapat()
    if p.acilamadi:                    # baslat._run hatayı gösterir
        raise RuntimeError(f"Arayüz {LOAD_TIMEOUT} sn içinde yüklenmedi")
    if not p.kapaniyor:               # pencere başka yoldan kapandıysa da düzgün çık
        gunluk("kapanıyor: " + ("Windows kapanıyor" if p.windows_kapaniyor else "pencere beklenmedik şekilde kapandı"))
        if not p.windows_kapaniyor and time.time() - p.t0 > LOAD_TIMEOUT:      # hemen kapanan pencere sonsuz döngüye girmesin
            relaunch(["--restarted", "--tray"])
        if api._telefon:
            api._telefon_durdur()
        app._quit()
