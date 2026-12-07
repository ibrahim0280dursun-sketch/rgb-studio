"""Yeni (HTML) arayüzün penceresi: pywebview (WebView2) ile program/arayuz/index.html'i açar, arka plan iş
parçacıklarının uiq kuyruğuna yazdığı olayları sayfaya iletir (Tk arayüzündeki Motor._tick'in karşılığı).

Bağlı olduğu modüller: ayarlar, kopru, sistem
"""

import json
import os
import queue
import sys
import time

from .ayarlar import APP_DIR
from .kopru import Kopru
from .sistem import relaunch, RUNTIME_DIR

UI_DIR = os.path.join(APP_DIR, "arayuz")
LOAD_TIMEOUT = 60         # sayfa bu kadar saniyede Python'a ulaşmazsa açılamadı sayılır


def olay_js(kind, data):
    """uiq olayını sayfadaki olay(ad, veri) çağrısına çevirir; sayfayı ilgilendirmeyen olay için None."""
    def durum(metin, tur):
        return 'olay("durum", %s)' % json.dumps({"metin": str(metin), "durum": tur}, ensure_ascii=False)
    if kind == "audio":
        return 'olay("ses", null)'
    if kind == "status":
        return durum(*data)
    if kind == "error":
        return durum(data, "bad")
    if kind == "update_found":        # güncelleme penceresi Sistem sayfasıyla gelecek (2. aşama)
        return durum("Yeni sürüm var; kurmak için eski arayüze dön", "warn")
    return None


def run(app):
    """Pencereyi açar; kapanana kadar döner. Ana iş parçacığından çağrılır."""
    import webview            # burada: paket yokken modül yine yüklenebilsin (baslat eski arayüze döner)
    api = Kopru(app)
    win = webview.create_window("RGB Studio", url=os.path.join(UI_DIR, "index.html"), js_api=api, width=1400,
                                height=900, min_size=(980, 660), background_color="#0b0714",
                                hidden="--tray" in sys.argv and app.tray is not None)
    closing = []

    def on_closing():
        if closing:
            return True
        if app.tray is not None and app.s.get("keep_in_tray", True):
            win.hide()
            if not app.s.get("tray_told"):
                app.s["tray_told"] = True
                try:
                    app.tray.notify("Arka planda çalışmaya devam ediyor. Saatin yanındaki mor simgeden açabilirsin.",
                                    "RGB Studio")
                except Exception:
                    pass
        else:
            app.uiq.put(("tray", "quit"))
        return False

    win.events.closing += on_closing

    def tray(action):
        if action == "quit" or action == "restart":
            if action == "restart":
                app._save_now()
                relaunch(["--restarted"])
            closing.append(1)
            app._quit()
            win.destroy()
            return
        if action == "power":
            api.guc(not app.power)
            win.evaluate_js("window.olay&&olay('guc', %s)" % json.dumps(app.power))
        if action == "show" or action.startswith("page:"):
            win.show()
            win.restore()
        # shortcut: "sonraki mod", favori mod ve parlaklık tepsi seçenekleri mod mantığı Tk'den ayrılınca gelir (3. aşama)

    failed = []
    t0 = time.time()

    def loop():
        while app.running:
            app.ui_beat = time.time()         # tek kopya kilidi arayüzün yaşadığını buradan anlar
            if not api._loaded and time.time() - t0 > LOAD_TIMEOUT:      # sayfa hiç açılmadı (ör. WebView2 bozuk)
                failed.append(1)
                closing.append(1)
                win.destroy()
                return
            try:
                kind, data = app.uiq.get(timeout=0.025)
            except queue.Empty:
                continue
            try:
                if kind == "tray":
                    tray(data)
                else:
                    js = olay_js(kind, data)
                    if js:
                        win.evaluate_js("window.olay&&" + js)
            except Exception:
                if app.running:
                    import traceback
                    from .kayit import write_log
                    write_log(traceback.format_exc(), "yeni arayüz")

    webview.start(loop, storage_path=os.path.join(RUNTIME_DIR, "webview"), private_mode=False)
    if failed:                    # baslat._run_new_ui eski arayüze döner
        raise RuntimeError(f"Yeni arayüz {LOAD_TIMEOUT} sn içinde yüklenmedi")
    if not closing:               # pencere başka yoldan kapandıysa da düzgün çık
        app._quit()
