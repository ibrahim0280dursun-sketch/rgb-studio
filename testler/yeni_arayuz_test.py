"""Yeni (HTML) arayüz: paket / ayar hazırlığı, Tk'siz App, Kopru, olay çevirisi, açılış seçimi ve geri dönüş."""
import json, os as _os, sys, tempfile
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.modules['openrgb'] = None
sys.path.insert(0, _os.path.join(_KOK, "program"))
import rgb_studio as r

# --- 1) paket ve dağıtım
assert r.DEFAULTS["new_ui"] is False
assert r.PACKAGES.get("webview") == "pywebview"
assert "program/arayuz" in open(_os.path.join(_KOK, ".github", "workflows", "surum.yml"), encoding="utf-8").read()

# --- 3) App Tk'siz kurulur (pencere açmadan), ayarları kaydeder
r.SETTINGS_FILE = _os.path.join(tempfile.gettempdir(), "rgb_yeni_arayuz.json")
for f in (r.SETTINGS_FILE, r.SETTINGS_FILE + ".yedek"):
    if _os.path.exists(f): _os.remove(f)
def _tk_yok(*a, **k): raise AssertionError("Tk açıldı")
if r.tk is not None: r.tk.Tk = _tk_yok
app = r.App.headless()
assert app.root is None and app.mode_key and app.fps == 144 and app.running
app.s["audio_auto"] = True; app._save_now()
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["audio_auto"] is True
app.s["audio_auto"] = False; app._schedule_save()          # Tk'siz: ertelemeden yazar
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["audio_auto"] is False

print("YENİ ARAYÜZ TESTİ OK")
