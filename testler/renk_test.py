"""Renk uyumu: duvar kağıdından okunur renk, görev çubuğunu boyama / geri alma, kaynak seçimi. Gerçek Wallpaper Engine ve TranslucentTB kullanılmaz."""
import colorsys, copy, json, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import hatalar, kur
r, app, srv = kur("renk")
from PIL import Image
from studio import gorev_cubugu as gc, ozellikler as o, renk_uyumu as ru, tema as tm
import studio.kopru as km

# ================= 1) hangi duvar kağıdı, hangi renk
s_ = {"Monitor0": {"file": "C:/a/x.mp4"}, "Monitor1": {"file": "C:/b/y.mp4"}}
yol = lambda a, ana: ru.acik_duvar(a, ana).replace("\\", "/")
assert yol({"layout": 1, "selectedwallpapers": s_}, 1) == "C:/a" and yol({"layout": 2, "selectedwallpapers": s_}, 1) == "C:/a"
assert yol({"layout": 0, "selectedwallpapers": s_}, 1) == "C:/b" and yol({"layout": 0, "selectedwallpapers": {"Monitor0": s_["Monitor0"]}}, 1) == "C:/a"
for bozuk in (None, {}, {"selectedwallpapers": None}, {"selectedwallpapers": []}, {"selectedwallpapers": {"Monitor0": {}}}, {"selectedwallpapers": {"Monitor0": "x"}}, {"selectedwallpapers": {"Monitor0": {"file": 3}}}):
    assert ru.acik_duvar(bozuk, 0) == "", bozuk

kok = tempfile.mkdtemp(prefix="rgb_renk_")
def proje(scheme=None, resim=None, arka=None, sayi=[0]):
    sayi[0] += 1
    k = os.path.join(kok, "p%d" % sayi[0]); os.makedirs(k)
    p = {"file": "index.html", "general": {"properties": {}}}
    if scheme is not None: p["general"]["properties"]["schemecolor"] = {"value": scheme}
    if resim:
        im = Image.new("RGB", (80, 45), resim[0]); im.paste(resim[1], (0, 0, 40, 45)); im.save(os.path.join(k, "preview.png")); p["preview"] = "preview.png"
    if arka is not None: open(os.path.join(k, "tasarim.js"), "w", encoding="utf-8").write("window.TASARIM = " + json.dumps({"arkaRenk": arka}) + ";\n")
    json.dump(p, open(os.path.join(k, "project.json"), "w"))
    return k
ton = lambda h: colorsys.rgb_to_hls(*[x / 255 for x in tm.hex_to_rgb(h[:7])])[0] * 360
yakin = lambda h, t: min(abs(ton(h) - t), 360 - abs(ton(h) - t)) < 12
KIRMIZI, MAVI, GRI = ((200, 10, 10), (200, 10, 10)), ((10, 60, 200), (10, 60, 200)), ((0, 0, 0), (180, 180, 180))
assert yakin(ru.duvar_rengi(proje("0.13 0.27 0.37"))[0], 205)
assert yakin(ru.duvar_rengi(proje("0.9 0.1 0.1."))[0], 0)                       # gerçek dosyalarda sonda nokta var
assert yakin(ru.duvar_rengi(proje("0.9 0.1 0.1", MAVI))[0], 0)                  # sıra: schemecolor önce
assert yakin(ru.duvar_rengi(proje("0 0 0", KIRMIZI))[0], 0)                     # siyah: belirtilmemiş sayılır
assert yakin(ru.duvar_rengi(proje(arka=["#ff0000", "#00ff00"]))[0], 0) and yakin(ru.duvar_rengi(proje(arka=["#ff0000", "#00ff00"]))[1], 120)
a, b = ru.duvar_rengi(proje(resim=((200, 10, 10), (10, 60, 200)))); assert {yakin(a, 0), yakin(b, 0)} == {True, False}      # iki ayrı renk
for renksiz in (proje(), proje("0 0 0", GRI), proje("x"), proje("1 2"), proje("nan nan nan"), proje(arka=["#ffffff", "#c9ced6"]), proje(arka=None), proje(arka=[3]), os.path.join(kok, "yok"), ""):
    assert ru.duvar_rengi(renksiz) is None, renksiz
bozuk_resim = proje(); json.dump({"preview": "p.png"}, open(os.path.join(bozuk_resim, "project.json"), "w")); open(os.path.join(bozuk_resim, "p.png"), "w").write("x")
assert ru.duvar_rengi(bozuk_resim) is None

def isik(h): return sum(k * (v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), [x / 255 for x in tm.hex_to_rgb(h[:7])]))
def karsitlik(a, b): a, b = sorted((isik(a), isik(b))); return (b + .05) / (a + .05)
for ad, t in tm.BUILTIN_THEMES.items():
    t = tm.theme_full(t)
    for i in range(24):
        renk = "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb(i / 24, .5, 1))
        u = ru.uyarla(t, (renk, renk))
        assert karsitlik(u["accent"], t["bg"]) >= 3 and karsitlik(u["accent"], "#ffffff") >= 3, (ad, i, u["accent"])
        assert yakin(u["accent"], i * 15) and u["accent2"] != u["accent"] and karsitlik(u["accent2"], t["bg"]) >= 3
        assert {k for k in t if u[k] != t[k]} <= {"accent", "accent2", "heading"} and u["heading"] == u["accent"][:7] + t["heading"][7:]
    assert ru.uyarla(t, None) == t

# ================= 2) görev çubuğunu boyama
ILK = {"desktop_appearance": {"accent": "clear", "color": "#00000000", "yeni": 1},
       "maximized_window_appearance": {"enabled": True, "accent": "opaque", "color": "#11223380", "rules": {"process_name": {"a.exe": {"accent": "clear", "color": "#01020304"}}}},
       "search_opened_appearance": {"accent": "normal", "color": "#00000000"}, "language": "tr"}
yedek = copy.deepcopy(ILK); asil = gc.renkler(ILK)
assert asil == {"desktop_appearance": "#00000000", "maximized_window_appearance": "#11223380", "search_opened_appearance": "#00000000"}
b = gc.boya(ILK, "#8b5cf6", asil)
assert ILK == yedek and b["desktop_appearance"]["color"] == "#8B5CF640" and b["maximized_window_appearance"]["color"] == "#8B5CF680"
assert b["search_opened_appearance"] == ILK["search_opened_appearance"] and b["maximized_window_appearance"]["rules"] == ILK["maximized_window_appearance"]["rules"]
assert gc.boya(b, None, asil) == ILK and gc.boya(b, "#ff0000", asil)["maximized_window_appearance"]["color"] == "#FF000080"
assert gc.boya(ILK, "#8b5cf6", {})["desktop_appearance"]["color"] == "#8B5CF640"      # saklanmamış durum: dosyadaki renk

# ================= 3) köprü
we = os.path.join(kok, "we"); os.makedirs(we)
km.kutuphane.we_klasoru = lambda: we; km.renk_uyumu.ana_sira = lambda: 0
def duvar_sec(klasor): json.dump({os.environ.get("USERNAME", "x"): {"general": {"wallpaperconfig": {"layout": 1, "selectedwallpapers": {"Monitor0": {"file": klasor + "/x.mp4"}}}}}}, open(os.path.join(we, "config.json"), "w"))
ttb = os.path.join(kok, "ttb.json"); gc.yol = lambda: ttb; gc.surecler = lambda: []; gc.hazirla = lambda: (_ for _ in ()).throw(AssertionError("paket açıldı"))
gc.baslat = gc.kapat = lambda: None
def dosya(): return open(ttb, "rb").read()
def renkli(): return gc.oku(ttb)["desktop_appearance"]["color"]
def sakla(ayar): gc._dosyaya(ttb, "// yorum\n", ayar)
kirmizi, mavi, gri = proje(resim=KIRMIZI), proje(resim=MAVI), proje("0 0 0", GRI)
k = r.Kopru(app); s = app.s; MOR = tm.BUILTIN_THEMES["Mor"]["accent"]
vurgu = lambda g=None: (g or k._gorunum())["tema"]["--vurgu"]

# varsayılan kapalı: hiçbir şey değişmez
duvar_sec(kirmizi); sakla(ILK); once = dosya(); g0 = k._gorunum()
assert s["renk_kaynak"] == "" and k.renk_uyumu()["kaynak"] == "" and k._renk_uygula() is False and k._gorunum() == g0 and dosya() == once
# dosya yokken: oluşturulmaz, hata yok
os.remove(ttb); assert "hata" not in k.renk_kaynak("duvar") and not os.path.exists(ttb) and s["renk_gorev"] is None; k.renk_kaynak(""); sakla(ILK)
assert "hata" in k.renk_kaynak("baska") and s["renk_kaynak"] == ""

# duvar kağıdı
v = k.renk_kaynak("duvar"); json.dumps(v)
assert yakin(vurgu(v["gorunum"]), 0) and yakin(vurgu(), 0) and v["renk"] == vurgu() and v["kaynak"] == "duvar"
assert k.temalar()["temalar"][0]["t"]["accent"] != vurgu() and renkli() == vurgu().upper() + "40" and s["renk_gorev"] == asil
assert k._renk_uygula() is False and s["renk_gorev"] == asil                  # ikinci kez: boyalı renk "asıl" diye saklanmaz
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["renk_gorev"] == asil
zaman = os.stat(ttb).st_mtime_ns; k._renk_uygula(); assert os.stat(ttb).st_mtime_ns == zaman                  # aynı içerik yeniden yazılmaz
assert vurgu(k.tema_onizle({**tm.BUILTIN_THEMES["Mor"]})) == MOR and yakin(vurgu(k.tema_onizle(None)), 0)     # taslak kendi renginde
duvar_sec(mavi); assert k._renk_uygula() is True and yakin(vurgu(), 220) and renkli().startswith(vurgu().upper())
eski = vurgu(); open(os.path.join(we, "config.json"), "w").write('{"yarım'); assert k._renk_uygula() is False and vurgu() == eski                 # WE o an yazıyor
duvar_sec(gri); assert k._renk_uygula() is True and vurgu() == MOR and gc.oku(ttb) == ILK and k.renk_uyumu()["renk"] == ""        # renksiz: herkes kendi renginde
duvar_sec(kirmizi); assert k._renk_uygula() is True and renkli() != "#00000000"

# Görev çubuğu sayfası kullanıcının kendi rengini gösterir; orada yapılan değişiklik uyum kapanınca gelir
y = k.gorev(); assert y["ayar"]["desktop_appearance"]["color"] == "#00000000" and y["uyum"] is True
y["ayar"]["desktop_appearance"].update(color="#01020360", accent="acrylic"); assert k.gorev_yaz(y["ayar"]) == {}
assert gc.oku(ttb)["desktop_appearance"]["accent"] == "acrylic" and renkli() == vurgu().upper() + "60" and s["renk_gorev"]["desktop_appearance"] == "#01020360"

# program kapandı / çöktü, yeniden açıldı: kapatınca asıl renk
k = r.Kopru(app); assert yakin(vurgu(), 0); k._renk_uygula(); v = k.renk_kaynak("")
assert vurgu(v["gorunum"]) == MOR and renkli() == "#01020360" and s["renk_gorev"] is None and k.gorev()["uyum"] is False

# tema: yalnızca görev çubuğu
sakla(ILK); v = k.renk_kaynak("tema"); assert vurgu(v["gorunum"]) == MOR and renkli() == MOR.upper() + "40"
k.tema_uygula("Aydınlık"); assert renkli() == tm.BUILTIN_THEMES["Aydınlık"]["accent"].upper() + "40"; k.tema_uygula("Mor")

# yazılamazsa: asıl renkler ayarda durur, sayfaya hata döner
k.renk_kaynak(""); gercek = gc._dosyaya
def patla(*a): raise OSError("dolu")
gc._dosyaya = patla; v = k.renk_kaynak("tema"); assert "dolu" in v["hata"] and json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["renk_gorev"] == asil
gc._dosyaya = gercek; assert "hata" not in k.renk_kaynak("tema") and renkli() != "#00000000"
v = k.renk_kaynak("tema"); gc._dosyaya = patla; assert "hata" in k.renk_kaynak("") and s["renk_gorev"] == asil; gc._dosyaya = gercek; k._renk_uygula(); assert gc.oku(ttb) == ILK and s["renk_gorev"] is None

# özellik kapanınca ikisi de geri döner, seçim silinmez
k.renk_kaynak("duvar"); assert k.ozellik("renk", False) == {"uyari": ""} and vurgu() == MOR and gc.oku(ttb) == ILK and s["renk_kaynak"] == "duvar" and not k.renk_uyumu()["acik"]
k.ozellik("renk", True); assert yakin(vurgu(), 0) and renkli() != "#00000000"

# özellik açılıp kapanınca ve başka bir iş duvar kağıdı değişikliğini önce görünce de sayfa yenilenir
def olaylar_(): return [app.uiq.get() for _ in range(app.uiq.qsize())]
for ac in (False, True): olaylar_(); k.ozellik("renk", ac); assert ("gorunum", None) in olaylar_(), ac
duvar_sec(mavi); k.ozellik("gorev", True); assert ("gorunum", None) in olaylar_(); duvar_sec(kirmizi); k._renk_uygula()
# boyalıyken dosyaya eklenen durumun rengi de saklanır
ek = gc.oku(ttb); ek["start_opened_appearance"] = {"accent": "clear", "color": "#112233FF"}; sakla(ek)
duvar_sec(mavi); k._renk_uygula(); k.renk_kaynak(""); assert gc.oku(ttb)["start_opened_appearance"]["color"] == "#112233FF" and gc.oku(ttb)["desktop_appearance"] == ILK["desktop_appearance"]
# asıl renkler diske yazılamıyorsa (disk dolu, program kapanıyor) boyanmaz; yazılınca boyanır
sakla(ILK); app._quitting = True; assert "hata" in k.renk_kaynak("tema") and gc.oku(ttb) == ILK and s["renk_gorev"] is None
assert "hata" in k.renk_kaynak("tema") and gc.oku(ttb) == ILK
os.rename(r.SETTINGS_FILE, r.SETTINGS_FILE + ".x")                              # ayar dosyası hiç yok
assert all("hata" in k.renk_kaynak("tema") for _ in range(2)) and gc.oku(ttb) == ILK and s["renk_gorev"] is None; os.rename(r.SETTINGS_FILE + ".x", r.SETTINGS_FILE)
app._quitting = False; assert "hata" not in k.renk_kaynak("tema") and gc.oku(ttb) != ILK
duvar_sec(kirmizi); k.renk_kaynak("duvar")

# izleme: dosya değişince sayfaya haber gider, değişmeyince iş yapılmaz
while not app.uiq.empty(): app.uiq.get()
k._renk_bak(); duvar_sec(mavi); os.utime(os.path.join(we, "config.json"), (1, 1)); k._renk_bak()
assert ("gorunum", None) in [app.uiq.get() for _ in range(app.uiq.qsize())] and yakin(vurgu(), 220)
uy, k._renk_uygula = k._renk_uygula, lambda: (_ for _ in ()).throw(AssertionError("boşuna")); k._renk_bak(); k._renk_uygula = uy
from studio.pencere import olay_js
assert olay_js("gorunum", None) == 'olay("gorunum", null)'
assert not {"renk_uyumu", "renk_kaynak"} & set(r.IZINLI)

# sıfırlama: ayar (ve asıl renkler) silinmeden önce görev çubuğu geri alınır
km.relaunch = lambda *a: None; k._cik = lambda: None
basladi = []; km.relaunch = lambda *a: basladi.append(1)
gc._dosyaya = patla; v = k.sifirla(); assert "dolu" in v["hata"] and not basladi and os.path.exists(r.SETTINGS_FILE) and s["renk_kaynak"] == "duvar"      # geri alınamadı: ayar silinmez
gc._dosyaya = gercek; assert not k.sifirla() and basladi and gc.oku(ttb) == ILK
app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("RENK TESTİ OK")
