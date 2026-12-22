"""Özellikler (ozellikler.py): liste, kapatınca gerçekten durma, ayarların korunması, Wallpaper Engine yokken gizleme."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import bekle, hatalar, kur
r, app, srv = kur("ozellik")
from studio import ozellikler as o
from studio.duvar_studio import kutuphane
kutuphane.we_klasoru = lambda: "C:\\we"

# --- liste
D = r.DEFAULTS
assert D["kapali"] == [] and D["ipucu"] == "soru" and D["we_var"] is None
s = {"kapali": []}
assert all(o.acik(s, k) for _, l in o.OZELLIKLER for k, _ in l) and sum(len(l) for _, l in o.OZELLIKLER) == 9
o.ayarla(s, "fan", False); o.ayarla(s, "fan", False)
assert s["kapali"] == ["fan"] and not o.acik(s, "fan") and o.acik(s, "ses")
o.ayarla(s, "fan", True); assert s["kapali"] == []
ortak = dict(D); o.ayarla(ortak, "fan", False); assert D["kapali"] == []       # ortak varsayılan liste değişmedi
for bozuk in ({}, {"kapali": None}, {"kapali": "fan"}, {"kapali": ["eski", 3, ["fan"]]}):
    assert o.acik(bozuk, "fan"), bozuk
try:
    o.ayarla(s, "yok", False); assert False
except KeyError:
    pass

# --- tuş tepkileri: yalnızca motorun kopyası değişir, kilit tuşları kalır
app.react_kb = r.KB_KEY; app.lock_keys = {"caps": True}
assert app._frame_settings(None).react_kb == r.KB_KEY
o.ayarla(app.s, "tepki", False); c = app._frame_settings(None)
assert c.react_kb == c.react_ms == "Kapalı" and c.lock_cfg["caps"] and app.react_kb == r.KB_KEY
o.ayarla(app.s, "tepki", True)

# --- şarkı modları: seçili mod silinmez, ışık Gökkuşağı dalgasına geçer
ses = lambda k: getattr(app._mode_cls(k), "needs_audio", False)
sarki = "b:" + r.MUSIC_EFFECTS[0].name; zid = app.zone_info[0]["zid"]
app._apply_mode(sarki); app.zone_modes[zid] = sarki; app._sync_zone_ov(); app.favorites = [sarki]
assert app._frame_settings(None).cls is r.MUSIC_EFFECTS[0]
o.ayarla(app.s, "sarki", False); c = app._frame_settings(None)
assert c.cls is r.RainbowWave and zid not in c.zone_ov and zid in app.zone_ov and app.mode_key == sarki
assert not any(ses(k) for _, l in app._mode_sections() for k in l)
app._next_mode(); assert app.mode_key != sarki and not ses(app.mode_key)          # tek favori şarkı moduyken de sıra bulunur
o.ayarla(app.s, "sarki", True); assert any(ses(k) for _, l in app._mode_sections() for k in l)
app.favorites = []; app.zone_modes.clear(); app._sync_zone_ov()

# --- sayfalar
assert app.sayfalar() == list(r.PAGES)
o.ayarla(app.s, "fan", False); assert "fan" not in dict(app.sayfalar()) and "sistem" in dict(app.sayfalar())
o.ayarla(app.s, "fan", True)

app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("ÖZELLİK TESTİ OK"); sys.stdout.flush()
os._exit(0)
