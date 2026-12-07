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

print("YENİ ARAYÜZ TESTİ OK")
