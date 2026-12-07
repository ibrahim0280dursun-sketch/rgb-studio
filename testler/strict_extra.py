import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, types, os, time, threading
sys.path.insert(0,_os.path.join(_TEST,'stricttk'))
import tkinter as tk
from tkinter import messagebox
sys.modules['openrgb']=None
sys.path.insert(0,_PROG)
import rgb_studio as r
import tempfile as _tfl; r.LOG_DIR=_tfl.mkdtemp(prefix='rgb_test_log_')      # gerçek program/loglar klasörüne yazma / silme
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_strict_extra.json')
if os.path.exists(r.SETTINGS_FILE): os.remove(r.SETTINGS_FILE)
r.App._launcher=lambda self: None
r.claim_single_instance=lambda *a, **k: True
r.is_admin=lambda: True
def run_after(n=2):
    for _ in range(n):
        cbs=list(tk.AFTER); tk.AFTER.clear()
        for cb in cbs:
            if cb: cb()
# 1) gerçek açılış yolu: main()
orig_App=r.App; holder={}
class Spy(orig_App):
    def __init__(s, root): holder["app"]=s; super().__init__(root)
r.App=Spy
r.use_new_ui=lambda s: False        # bu test eski (Tk) arayüzün açılış yolunu dener
r.main(); app=holder["app"]; run_after(3)
print("main() ile açıldı; sayfa:", app.page, "| sürüm etiketi:", any("sürüm" in str(w.kw.get("text","")) for w in app.root.winfo_children()[0].winfo_children()))
# 2) fan sayfası: sahte fan verisiyle satırlar, mod düğmeleri, kaydırıcı, eğri, ad verme
r.FAN.start=lambda: None
with r.FAN.lock:
    r.FAN.fans=[{"name":"CPU Fan","rpm":1200.0,"can_control":True,"kind":"cpu","target":30.0},
                {"name":"GPU Fan","rpm":1500.0,"can_control":True,"kind":"gpu","target":None},
                {"name":"System Fan #1","rpm":0.0,"can_control":False,"kind":"case"}]
    r.FAN.temps={"CPU":50.0,"Ekran kartı":72.0}; r.FAN.error=None
app._show_page("fan"); app._update_fan_page(); run_after(2)
app._set_fan_mode("CPU Fan","Sabit"); app._set_fan_mode("GPU Fan","Sıcaklığa göre"); run_after(2)
app._hide_fan("System Fan #1", True); app._update_fan_page()
app._rename_fan("CPU Fan"); run_after(1)
with r.FAN.lock: r.FAN.error="admin"
app._update_fan_page(); app._fan_message("Başka bir hata")
# 3) palet: renk ekle / değiştir / kaldır (colorchooser sahte: (10,20,30))
app._show_page("settings"); app._palette_add(); app._palette_pick(0); app._palette_remove(1); run_after(2)
print("palet:", [p["rgb"] for p in app.palette])
# 4) diğer sayfalar ve araçlar
for pg in ("devices","layout","system","preview"): app._show_page(pg); run_after(1)
app._layout_selected(None); app._layout_tool("reset"); app._set_icon(""); app._next_mode()
app._toggle_power(); app._toggle_power()
# 5) hata kaydı
app._on_ui_error(ValueError, ValueError("deneme"), None)
r.report_crash("Traceback: deneme")
import re, shutil
logs=[l for l in os.listdir(r.LOG_DIR) if l.startswith("hata_") and l.endswith(time.strftime("%H-%M")+l[-7:])] or [l for l in os.listdir(r.LOG_DIR) if l.startswith("hata_")][-1:]; print("hata kaydı:", logs)
assert len(logs)==1 and re.fullmatch(r"hata_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.log", logs[0])
txt=open(os.path.join(r.LOG_DIR,logs[0]),encoding="utf-8").read(); assert "deneme" in txt and txt.count("=====")==4
assert not os.path.exists(os.path.join(r.APP_DIR,"rgb_studio_hata.log")); shutil.rmtree(r.LOG_DIR, ignore_errors=True)      # Windows: açık çökme kaydı silinemez
# 6) tepsi/çıkış
app._tray_action("show"); app._on_window_close(); run_after(2)
print("SIKI EK TEST OK")
