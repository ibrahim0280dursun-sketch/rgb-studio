"""Programın penceresi: pywebview (WebView2) ile program/dosyalar/arayuz/index.html'i açar, arka plan iş
parçacıklarının uiq kuyruğuna yazdığı olayları sayfaya iletir.

Bağlı olduğu modüller: ayarlar, ikon, kayit, kopru, ozellikler, sistem, telefon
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

UI_DIR = os.path.join(APP_DIR, "arayuz")
UYKU = 10                 # tepsiye gizlenen sayfa bu kadar saniye sonra uyutulur (yarım kalan kayıtlar bitsin)
LOAD_TIMEOUT = 60         # sayfa bu kadar saniyede Python'a ulaşmazsa açılamadı sayılır


def _js(ad, veri=None):
    return "olay(%s, %s)" % (json.dumps(ad), json.dumps(veri, ensure_ascii=False))


def olay_js(kind, data):
    """uiq olayını sayfadaki olay(ad, veri) çağrısına çevirir; sayfayı ilgilendirmeyen olay için None.
    Uygulamada iş de gerektiren olaylar (cihazlar, güncelleme...) run() içindeki olay() ile işlenir."""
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


def run(app):
    """Pencereyi açar; kapanana kadar döner. Ana iş parçacığından çağrılır."""
    import webview            # burada: paket yokken modül yine yüklenebilsin (baslat kurmayı önerir)
    api = Kopru(app)
    api._win = win = webview.create_window("RGB Studio", url=os.path.join(UI_DIR, "index.html"), js_api=api, width=1400,
                                height=900, min_size=(980, 660), background_color="#0b0714",
                                hidden="--tray" in sys.argv and app.tray is not None)
    closing = []
    windows_kapaniyor = []
    gorunur = [not ("--tray" in sys.argv and app.tray is not None)]     # gizliyken sayfaya hiçbir şey gönderilmez
    gizlendi = [time.monotonic()]         # None: sayfa uyutuldu
    bekleyen = {}                         # gizliyken gelen olaylar: {tür: js}, her türün sonuncusu; pencere açılınca gönderilir

    def yolla(kind, js):
        if gorunur[0]:
            win.evaluate_js("window.olay&&" + js)
        else:                             # uyuyan sayfada evaluate_js sayfa uyanana kadar döngüyü durdururdu
            bekleyen.pop(kind, None)
            bekleyen[kind] = js

    def sayfa_gorunsun(acik):
        """Pencere gizlenince WebView2'nin haberi olmuyor, görünmeyen sayfayı çizmeyi sürdürüyordu: denetim de gizlenir."""
        from System import Action
        win.native.Invoke(Action(lambda: setattr(win.native.browser.webview, "Visible", acik)))

    def goster():
        sayfa_gorunsun(True)
        win.show()                        # görünen WebView2 kendiliğinden uyanır
        win.restore()
        gorunur[0] = True
        if bekleyen:
            js = ";".join("window.olay&&" + j for j in bekleyen.values())
            bekleyen.clear()
            win.evaluate_js(js)

    def uyut():
        """Gizli sayfanın zamanlayıcılarını ve çizimini durdurur, belleğini geri verir."""
        from System import Action
        gizlendi[0] = None
        try:
            win.native.Invoke(Action(lambda: win.native.browser.webview.CoreWebView2.TrySuspendAsync()))
        except Exception as e:            # eski WebView2: sayfa gizli ama uyanık kalır
            gunluk(f"sayfa uyutulamadı: {e}")

    def on_closing():
        if closing:
            return True
        if app.tray is not None and app.s.get("keep_in_tray", True):
            gorunur[0] = False
            gizlendi[0] = time.monotonic()
            sayfa_gorunsun(False)         # pencereden önce: gizli pencerenin denetimi değişikliği bildirmez
            win.hide()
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

    win.events.closing += on_closing

    def form_kapaniyor(_form, e):         # pywebview'inkinden sonra çalışır: Windows kapanırken tepsiye gizlenip kapanmayı durdurma (14.0)
        if str(e.CloseReason) == "WindowsShutDown":
            windows_kapaniyor.append(1)
            e.Cancel = False

    def kapanisi_izle():
        win.native.FormClosing += form_kapaniyor

    win.events.loaded += kapanisi_izle

    def duvar_sor(action):                # ayrı iş parçacığında: kutu açıkken olay döngüsü durmasın. 0x40134: evet / hayır, soru, üstte
        if ctypes.windll.user32.MessageBoxW(None, "Duvar kağıdı sayfasında kaydedilmemiş değişiklikler var. Yine de kapatılsın mı?",
                                            "RGB Studio", 0x40134) == 6:
            api.duvar._kirli = False
            app.uiq.put(("tray", action))

    def tray(action):
        if action in ("quit?", "restart") and api.duvar._kirli:       # "quit?": kullanıcı kapatıyor; "quit": program kendi kapanıyor, sorulmaz
            threading.Thread(target=duvar_sor, args=(action,), daemon=True).start()
            return
        if action in ("quit", "quit?", "restart"):
            gunluk("kapanıyor: " + ("yeniden başlatma" if action == "restart" else "çıkış istendi"))
            if action == "restart":
                app._save_now()
                relaunch(["--restarted"])
            closing.append(1)
            if api._telefon:
                api._telefon_durdur()     # tünel süreci geride kalmasın
            app._quit()
            win.destroy()
            return
        if action == "show" or action.startswith("page:"):
            goster()
            if action != "show":
                win.evaluate_js("sayfaAc(%s)" % json.dumps(action[5:]))
            return
        app._tray_action(action)          # ışık, sonraki mod, favori mod, parlaklık, OpenRGB'yi yeniden başlat
        yolla("telefon", olay_js("telefon", app.power))

    def olay(kind, data):
        """Uygulamada da iş gerektiren olaylar; sayfaya gidecek JS'i döndürür (yoksa None)."""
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
            api._guncelleme = (ver, url)
            return _js("surum_notu", {"surum": ver, "notlar": notes, "yeni": True})
        if kind == "update_check":
            from .ayarlar import APP_VERSION
            return _js("guncelleme", data if isinstance(data, str)
                       else f"En güncel sürümü kullanıyorsun ({APP_VERSION}) ✓")
        return olay_js(kind, data)

    threading.Thread(target=api._renk_izle, daemon=True).start()
    threading.Thread(target=api._kip_izle, daemon=True).start()
    failed = []
    t0 = time.time()
    son_kare = [0.0]

    def loop():
        hata = api._telefon_kur()             # sayfanın yüklenmesi beklenmez: telefon bilgisayarın açıldığını hemen görsün (13.23)
        if app.s.get("phone_remote") and ozellikler.acik(app.s, "telefon"):         # kuralın içeriği sürümle değişebilir: her açılışta yenilenir
            threading.Thread(target=guvenlik_duvari, args=(True,), daemon=True).start()
        if hata:
            from .kayit import write_log
            write_log(hata, "telefon")
        while app.running:
            app.ui_beat = time.time()         # tek kopya kilidi arayüzün yaşadığını buradan anlar
            if not api._loaded and time.time() - t0 > LOAD_TIMEOUT:      # sayfa hiç açılmadı (ör. WebView2 bozuk)
                failed.append(1)
                closing.append(1)
                if api._telefon:
                    api._telefon_durdur()
                win.destroy()
                return
            if not gorunur[0] and api._loaded and gizlendi[0] is not None and time.monotonic() - gizlendi[0] > UYKU:
                uyut()
            if api._sahne_acik and gorunur[0]:               # Işıklar açık: canlı kare en çok saniyede 60 kez; ara kareleri sayfa üretir
                now = time.perf_counter()
                if now - son_kare[0] >= 1 / 60:
                    son_kare[0] = now
                    try:
                        kare = api._kare()
                        if kare:
                            win.evaluate_js("window.kare&&kare(%s)" % json.dumps(kare))
                    except Exception as e:
                        if not closing:             # kapanan pencereye kare yollanamaz: arıza değil
                            bir_kez(("kare", type(e).__name__), "canlı önizleme")
            try:
                kind, data = app.uiq.get(timeout=0.5 if not gorunur[0] else 0.004 if api._sahne_acik else 0.025)
            except queue.Empty:
                continue
            try:
                if kind == "tray":
                    tray(data)
                else:
                    js = olay(kind, data)
                    if js:
                        yolla(kind, js)
            except Exception:
                if app.running:
                    import traceback
                    from .kayit import write_log
                    write_log(traceback.format_exc(), "arayüz")

    # Sabit adreste (pywebview: 42001) WebView2 eski stil.css / kopru.js'i önbellekten açıyordu: her açılışta boş bir port
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    # Adres her açılışta değiştiği için önceki önbellek bir daha kullanılamaz, yalnızca birikir (14.44: 257 MB olmuştu)
    for ad in ("Cache", "Code Cache"):
        shutil.rmtree(os.path.join(RUNTIME_DIR, "webview", "EBWebView", "Default", ad), ignore_errors=True)
    webview.start(loop, http_port=port, storage_path=os.path.join(RUNTIME_DIR, "webview"), private_mode=False,
                  icon=ICON_ICO)       # verilmezse simge kurulumda hazırlanan exe'den alınır; güncelleme o exe'yi yenilemez
    api.duvar._kapat()
    if failed:                    # baslat._run hatayı gösterir
        raise RuntimeError(f"Arayüz {LOAD_TIMEOUT} sn içinde yüklenmedi")
    if not closing:               # pencere başka yoldan kapandıysa da düzgün çık
        gunluk("kapanıyor: " + ("Windows kapanıyor" if windows_kapaniyor else "pencere beklenmedik şekilde kapandı"))
        if not windows_kapaniyor and time.time() - t0 > LOAD_TIMEOUT:      # hemen kapanan pencere sonsuz döngüye girmesin
            relaunch(["--restarted", "--tray"])
        if api._telefon:
            api._telefon_durdur()
        app._quit()
