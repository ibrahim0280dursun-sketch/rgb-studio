"""Yeni (HTML) arayüzün Python tarafı: sayfadaki JavaScript'in çağırdığı yöntemler (pywebview js_api). Tk'siz.
Yöntemler yalnızca JSON'a çevrilebilen değer alır ve döndürür. Alt çizgiyle başlamayan her yöntem sayfaya açıktır.

Bağlı olduğu modüller: ayarlar, ses_cikis, sistem, tema
"""

from .ayarlar import APP_VERSION
from .ses_cikis import audio_hide, audio_move, audio_rows, OUTPUTS
from .sistem import relaunch
from .tema import theme_full

# tema rengi -> arayuz/stil.css değişkeni
CSS_VARS = {"bg": "--zemin", "card": "--kart", "surface": "--yuzey", "line": "--cizgi", "accent": "--vurgu",
            "text": "--yazi", "danger": "--tehlike", "success": "--onay"}
PAGES = (("isiklar", "Işıklar"), ("cihazlar", "Cihazlar"), ("ses", "Ses"), ("fan", "Fan"), ("sunucu", "Sunucu"),
         ("sistem", "Sistem"))
READY = ("ses",)        # yeni arayüze taşınmış sayfalar; diğerleri "henüz eski arayüzde" notu gösterir


class Kopru:
    def __init__(self, app):
        self._app = app
        self._loaded = False          # sayfa açılıp ilk kez durum() çağırınca True (pencere.py bekler)

    def durum(self):
        a = self._app
        self._loaded = True
        colors = theme_full(a._theme_colors(a.s.get("theme", "Mor")))
        return {"surum": APP_VERSION, "tema": {css: colors[k] for k, css in CSS_VARS.items()},
                "sayfalar": [{"id": i, "ad": ad, "hazir": i in READY} for i, ad in PAGES],
                "guc": bool(a.power), "sayfa": READY[0]}

    def guc(self, acik):
        a = self._app
        with a.lock:
            a.power = bool(acik)
        a.wake.set()
        return a.power

    def eski_arayuz(self):
        """Eski (Tkinter) arayüze döner: ayarı kapatır, programı yeniden açar."""
        a = self._app
        a.s["new_ui"] = False
        a._save_now()
        relaunch(["--restarted"])
        a.uiq.put(("tray", "quit"))

    # ---- Ses sayfası ----
    def ses(self):
        a = self._app
        rows = audio_rows(a.s, OUTPUTS.view)
        if rows is not None:
            rows["otomatik"] = bool(a.s.get("audio_auto"))
        return rows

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
        self._app._schedule_save()
        return self.ses()
