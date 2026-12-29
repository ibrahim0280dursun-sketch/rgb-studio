"""Arayüz: paket hazırlığı, App, Kopru, olay çevirisi, eksik paket ve açılamayan pencere."""
import json, os as _os, sys, tempfile
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
sys.path.insert(0, _os.path.join(_KOK, "program", "dosyalar"))
import rgb_studio as r
from studio.duvar_studio import kutuphane
kutuphane.we_klasoru = lambda: "C:\\we"      # menü bilgisayarda Wallpaper Engine olup olmamasına bağlı kalmasın
r.LOG_DIR = tempfile.mkdtemp(prefix="rgb_yeni_arayuz_log_")      # hiçbir log gerçek klasöre yazılmasın

# --- 1) paket
assert r.PACKAGES.get("webview") == "pywebview"

# --- 3) App pencere açmadan kurulur, ayarları kaydeder
r.SETTINGS_FILE = _os.path.join(tempfile.gettempdir(), "rgb_yeni_arayuz.json")
for f in (r.SETTINGS_FILE, r.SETTINGS_FILE + ".yedek"):
    if _os.path.exists(f): _os.remove(f)
def _tk_yok(*a, **k): raise AssertionError("Tk açıldı")
if r.tk is not None: r.tk.Tk = _tk_yok
app = r.App()
assert app.mode_key and app.fps == 144 and app.running
app.s["audio_auto"] = True; app._save_now()
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["audio_auto"] is True
app.s["audio_auto"] = False; app._autosave()
# 14.0: kapanmakta olan kopya canlı sayılmaz (yeniden başlatılan kopya onu bekler; yoksa ikisi de kapanırdı)
import threading as _th, time as _t, types as _ty
from studio import baslat as _b
_al, _eski = {}, (_b.claim_single_instance, _b.guncelleme.migrate_old_layout, sys.argv)
_b.claim_single_instance = lambda *a, **k: _al.update(k) or False
_b.guncelleme.migrate_old_layout = lambda: None
sys.argv = ["rgb_studio.py", "--elevated"]
_b.main(); _b.claim_single_instance, _b.guncelleme.migrate_old_layout, sys.argv = _eski
_sah = r.APP_HOLDER["app"] = _ty.SimpleNamespace(_quitting=False, ui_beat=_t.time())
assert _al["alive"]() is True
_sah._quitting = True; assert _al["alive"]() is False
r.APP_HOLDER.clear()
# 14.0: tepsi simgesi eklenemezse (görev çubuğu meşgul) eklenene kadar denenir; Windows'un kapanması durdurulmaz
if sys.platform == "win32":
    import ctypes as _ct
    from studio.tepsi import Tepsi as _T
    _bil, _secilen, _kilit = [], [], []
    class _Tepsi(_T):                       # gerçek pencere ve ileti döngüsü; yalnızca görev çubuğu sahte
        def _bildir(self, is_, alanlar, **d): _bil.append((is_, d)); return is_ != 0 or sum(b[0] == 0 for b in _bil) >= 3
    _te = _Tepsi("Deneme", lambda: [("Aç", "show"), ("A & B", [("%50", "bright:50"), ("%25", "bright:25")]), None, ("Çıkış", "quit?")], _secilen.append, .02, kilit=_kilit.append)
    _son = _t.time() + 5
    while (_te.deneme or sum(b[0] == 0 for b in _bil) < 3) and _t.time() < _son: _t.sleep(.01)
    assert [b[0] for b in _bil] == [2, 0] * 3 and all(b[1]["ikon"] for b in _bil if b[0] == 0), _bil
    _u = _ct.WinDLL("user32"); _u.SendMessageW.argtypes = [_ct.c_void_p, _ct.c_uint, _ct.c_size_t, _ct.c_ssize_t]
    assert _u.SendMessageW(_te.hwnd, 0x0011, 0, 0) == 1                             # WM_QUERYENDSESSION
    _u.SendMessageW(_te.hwnd, 0x0010, 0, 0); assert _te._is.is_alive()             # WM_CLOSE simgeyi götürmez
    _u.SendMessageW(_te.hwnd, 0x8001, 0, 0x0202); assert _secilen == ["show"]      # sol tık
    for _w in (7, 5, 8): _u.SendMessageW(_te.hwnd, 0x02B1, _w, 0)                    # WM_WTSSESSION_CHANGE: kilitlendi, oturum açıldı, kilit açıldı
    assert _kilit == [True, False]
    _ey = []; _h = _te._menu_kur(_te.menu(), _ey); _u.GetMenuItemCount.argtypes = [_ct.c_void_p]
    assert _ey == ["show", "bright:50", "bright:25", "quit?"] and _u.GetMenuItemCount(_h) == 4
    _te._u.DestroyMenu(_h)
    _u.SendMessageW(_te.hwnd, _te._cubuk, 0, 0); assert _bil[-1][0] == 0            # Gezgin yeniden başladı: yeniden eklenir
    _te.stop(); assert _bil[-1][0] == 2 and not _te._is.is_alive()
    assert [x if x is None else x[0] for x in app._tray_menu()][0::len(app._tray_menu()) - 1] == ["RGB Studio'yu göster", "Çıkış"]
    assert "2 denemeden sonra" in open(_os.path.join(r.LOG_DIR, "calisma.log"), encoding="utf-8").read()
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["audio_auto"] is False

# --- 4) Kopru: sayfanın çağırdığı yöntemler
r.OUTPUTS.refresh = lambda: None
k = r.Kopru(app)
d = k.durum(); json.dumps(d)
assert d["surum"] == r.APP_VERSION and d["guc"] is True and d["tema"]["--vurgu"] == "#8b5cf6"
assert d["menu_dar"] is False and d["ikon"].startswith("data:image/png;base64,iVBOR")
k.ayar("menu_dar", 1); k.ayar("theme", "x"); assert k.durum()["menu_dar"] is True and app.s["theme"] == "Mor"; k.ayar("menu_dar", False)
assert d["arkaplan"] == "duz" and d["ustune"] == "yuksel" and d["basinca"] == "kucul" and d["tema"]["--yazi-tipi"] == '"Segoe UI", "Segoe UI", sans-serif' and d["font_dosyalari"] == []
assert [(p["id"], p["ad"]) for p in d["sayfalar"]] == [("modlar", "Modlar"), ("isiklar", "Işıklar"), ("ses", "Ses"), ("fan", "Fanlar"),
    ("cihazlar", "Cihazlar"), ("tuslar", "Tuşlar"), ("sunucu", "Sunucu"), ("duvar", "Duvar kağıdı"), ("gorev", "Görev çubuğu"),
    ("tema", "Tema"), ("telefon", "Telefon"), ("sistem", "Sistem")]
_kapali = app.s.get("kapali"); app.s["kapali"] = ["modlar"]; assert k.durum()["sayfa"] == "isiklar"; app.s["kapali"] = _kapali
assert all(p["hazir"] for p in d["sayfalar"]) and d["sayfa"] == "isiklar"
r.OUTPUTS.view = None; assert k.ses() is None                 # cihazlar henüz okunmadı: sayfa "okunuyor" der
r.OUTPUTS.view = {"active": {"a": "Hoparlör", "b": "Ku<lak>&\"lık"}, "cur": "a", "off": set()}
v = k.ses(); json.dumps(v)
assert [x["id"] for x in v["shown"]] == ["a", "b"] and v["shown"][1]["name"] == "Ku<lak>&\"lık" and v["otomatik"] is False
assert [x["id"] for x in k.ses_tasi("b", -1)["shown"]] == ["b", "a"]
v = k.ses_gizle("a", True); assert v["hidden"] == [{"id": "a", "name": "Hoparlör"}] and app.s["audio_hidden"] == ["a"]
_adim, r.OUTPUTS.step = r.OUTPUTS.step, lambda: r.OUTPUTS.view.update(active={"b": "Kulaklık"}, cur="b")      # a kaldırıldı: Yenile siler
_v = dict(r.OUTPUTS.view); v = k.ses_tara(); assert [x["id"] for x in v["shown"]] == ["b"] and v["hidden"] == []
r.OUTPUTS.step, r.OUTPUTS.view = _adim, _v; k.ses(); k.ses_tasi("b", -1); k.ses_gizle("a", True)
assert k.ses_otomatik(True)["otomatik"] is True
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["audio_hidden"] == ["a"]      # değişiklik diske yazıldı
assert k.guc(False) is False and app.power is False and k.durum()["guc"] is False
_acik = lambda o: [n for n in dir(o) if not n.startswith("_") and not callable(getattr(o, n))]
assert _acik(k) == ["duvar"] and not _acik(k.duvar)  # sayfaya yalnızca yöntemler açılır (duvar: Duvar kağıdı sayfasınınkiler)

# --- 4a) Wallpaper Engine arka planı: tarama (video + scene; web ve klasör dışına çıkan ad yok), köprü, dosya sunucusu
import urllib.request, urllib.error
from studio import duvar
_we = tempfile.mkdtemp(prefix="rgb_we_")
def _proje(kimlik, **p):
    _os.makedirs(_os.path.join(_we, kimlik)); json.dump(p, open(_os.path.join(_we, kimlik, "project.json"), "w", encoding="utf-8"))
    for ad in ("a.mp4", "preview.jpg"): open(_os.path.join(_we, kimlik, ad), "wb").write(b"0123456789")
open(_os.path.join(_we, "gizli.mp4"), "wb").write(b"gizli")
_proje("11", type="video", title="Çay", file="a.mp4", preview="preview.jpg")
_proje("12", type="scene", title="Ağaç", file="scene.pkg", preview="preview.jpg")
_proje("13", type="web", title="Web", file="index.html", preview="preview.jpg")
_proje("14", type="video", title="Kaçak", file="..\gizli.mp4", preview="preview.jpg")     # klasörün dışı: alınmaz
_proje("15", type="video", title="Exe", file="a.exe", preview="preview.jpg")
duvar.steam_klasorleri = lambda: [_we]
v = k.duvar_kagitlari(); json.dumps(v)
assert [(x["id"], x["tur"], bool(x["dosya"])) for x in v] == [("12", "scene", False), ("11", "video", True)]     # Türkçe sıra
_mor = r.theme_full(r.BUILTIN_THEMES["Mor"])
for kotu in ("13", "14", "../x"): assert k.tema_kaydet("Duvarlı" if app.user_themes else None, "Duvarlı", {**_mor, "arkaplan": "we", "duvar": kotu})["arkaplan"] == "duz"
d = k.tema_kaydet("Duvarlı", "Duvarlı", {**_mor, "arkaplan": "we", "duvar": "11"})["duvar"]; assert d["dosya"].startswith("http://127.0.0.1:")
assert k.durum()["arkaplan"] == "we" and k.durum()["duvar"]["id"] == "11"
assert k.durum(True)["duvar"]["dosya"] == duvar.yol("11", "dosya") and d["dosya"].endswith(duvar.yol("11", "dosya"))      # telefona göreli adres
assert urllib.request.urlopen(d["dosya"]).read() == b"0123456789"
y = urllib.request.urlopen(urllib.request.Request(d["dosya"], headers={"Range": "bytes=2-4"}))
assert y.status == 206 and y.read() == b"234" and y.headers["Content-Range"] == "bytes 2-4/10"
for kotu in ("/13/dosya", "/14/dosya", "/11/project.json", "/11/../gizli.mp4"):
    try: urllib.request.urlopen(d["dosya"].rsplit("/", 2)[0] + kotu); raise AssertionError(kotu)
    except urllib.error.HTTPError as e: assert e.code == 404
_kut = _os.path.join(_we, "kut"); _hedef = _os.path.join(_kut, "steamapps", "workshop", "content", "431960", "21"); _os.makedirs(_hedef)      # 13.20: elle seçilen klasör
json.dump({"type": "video", "title": "Öz", "file": "a.mp4", "preview": ""}, open(_os.path.join(_hedef, "project.json"), "w")); open(_os.path.join(_hedef, "a.mp4"), "wb").write(b"0")
_os.makedirs(_os.path.join(_kut, "steamapps", "common", "wallpaper_engine")); _secilen = _os.path.join(_kut, "steamapps", "common", "wallpaper_engine")
k._dosya = lambda **a: _secilen
v = k.duvar_yolu_sec(); assert v["ozel"] and v["yol"] == _os.path.dirname(_hedef) and app.s["we_path"] == v["yol"] and [x["id"] for x in k.duvar_kagitlari()] == ["21"]
_secilen = tempfile.mkdtemp(prefix="rgb_bos_"); assert "hata" in k.duvar_yolu_sec() and app.s["we_path"]        # uygun olmayan klasör ayarı bozmaz
v = k.duvar_yolu_sec(True); assert v == {"yol": _we, "ozel": False, "gorunum": v["gorunum"]} and app.s["we_path"] == ""; del k._dosya
duvar.steam_klasorleri = lambda: []                       # duvar kağıdı silindi / Steam yok: Düz'e döner
assert k.durum()["arkaplan"] == "duz" and "duvar" not in k.durum() and k.duvar_kagitlari() == []
k.tema_sil("Duvarlı"); assert app.s["theme"] == "Mor" and not app.user_themes

# --- 4a2) Tema sayfası: kaydetme, doğrulama, eski ayarlardan geçiş, yazı tipi dosyası
v = k.temalar(); json.dumps(v)
assert len(v["anahtarlar"]) == 11 and [x["ad"] for x in v["temalar"]] == ["Aydınlık", "Cam", "Fütüristik", "Karanlık", "Minimal", "Mor"] and "Segoe UI" in v["fontlar"]
assert "hata" in k.tema_kaydet(None, "Mor", _mor) and "hata" in k.tema_kaydet(None, " ", _mor)
g = k.tema_kaydet(None, "Deneme", {**_mor, "accent": "#11223380", "hover": 100, "press": 250, "dugme_kose": 100, "ustune": "salla",
                                   "basinca": "<x>", "font": 'a";}', "text": "red;}", "bulaniklik": None})
c = g["tema"]; assert app.s["theme"] == "Deneme" and c["--vurgu"] == "#11223380" and c["--ustune"] == "2.0" and c["--basinca"] == "0.0"
assert c["--kose-kucuk"] == "22px" and g["ustune"] == "salla" and g["basinca"] == "kucul" and g["tema"]["--yazi-tipi"] == '"Segoe UI", "Segoe UI", sans-serif'
assert c["--yazi"] == _mor["text"] and c["--bulaniklik"] == "14px"
o = k.tema_onizle({**_mor, "kart_kose": 0, "cubuk": "neon", "surgu": "<x>"}); assert o["cubuk"] == "neon" and o["surgu"] == "klasik"
assert o["tema"]["--kose"] == "0px" and k.durum()["tema"]["--kose"] != "0px"     # önizleme kaydetmez
assert r.theme_from_text(k.tema_kod("Deneme"))[1] == r.theme_full(app.user_themes[0]["colors"])      # paylaşım kodu her ayarı taşır
assert k.tema_kaydet("Deneme", "Yeni ad", _mor) and [t["name"] for t in app.user_themes] == ["Yeni ad"] and app.s["theme"] == "Yeni ad"
k.tema_sil("Yeni ad")
eski = {"bg": "#101010", "card": "#202020", "line": "#ffffff", "accent": "#ff0000", "outline": 3}       # 13.18 ve öncesinin teması
s = {"theme": "Mor", "user_themes": [{"name": "E", "colors": eski}], "ui_shape": "koseli", "ui_bg": "we", "ui_bg_we": "11", "ui_bg_alpha": 100, "ui_blur": 0}
r.upgrade_settings(s); e = s["user_themes"][0]["colors"]
assert s["theme"] == "Mor (benim)" and not [x for x in s if x.startswith("ui_")] and len(s["user_themes"]) == 2
assert (e["dugme_kose"], e["arkaplan"], e["duvar"], e["gorunurluk"], e["bulaniklik"], e["outline"], e["heading"]) == (0, "we", "11", 100, 0, 1, "#ff000033")
son = json.dumps(s); r.upgrade_settings(s); assert json.dumps(s) == son and r.theme_full(e) == e            # ikinci kez bir şey değişmez
s = {"theme": "Mor", "ui_shape": "hafif", "ui_bg": "duz", "ui_bg_alpha": 40, "ui_blur": 14}
r.upgrade_settings(s); assert s["theme"] == "Mor" and s["user_themes"] == []                     # hiç değiştirilmemiş: kopya yok
_ui = _os.path.join(_KOK, "program", "dosyalar", "arayuz")
_css = "".join(open(_os.path.join(_ui, x), encoding="utf-8").read() for x in ("ortak.css", "stil.css", "cizim.css"))
_js = open(_os.path.join(_ui, "sayfalar", "tema.js"), encoding="utf-8").read()
for ad, secenek in r.UI_CHOICES:                          # her seçeneğin sayfada düğmesi, stil.css'te görünümü var
    for x in secenek: assert ad.endswith("_italik") and f'"{x}"' in _js or f" {x}: " in _js and (ad.startswith("kendi_") or ad.endswith("_sekil") or x in ("yok", "duz", "sade", "sol") or ad == "kart_tasarim" and x == "klasik" or (x == "klasik" and ad == "surgu") or f"body[data-{ad}={x}]" in _css), (ad, x)
assert [len(dict(r.UI_CHOICES)[x]) for x in ("ustune", "basinca", "cubuk", "surgu", "kart_tasarim", "baslik_tasarim", "baslik_yer")] == [15, 15, 12, 12, 15, 15, 3]
# kart ve başlık çizimi: yeni temada bugünkü hâl, bilinmeyen değer oraya döner, kodla taşınır; hazır temalar ayarlarıyla gelir ve eksiksizdir
_ciz = lambda t: (t["kart_tasarim"], t["baslik_tasarim"], t["baslik_yer"])
assert _ciz(_mor) == _ciz(r.theme_full({**_mor, "kart_tasarim": "<x>", "baslik_tasarim": ["neon"], "baslik_yer": 5})) == ("klasik", "sade", "sol")
x = {**_mor, "kart_tasarim": "bilet", "baslik_tasarim": "kesik", "baslik_yer": "sag", "mobil": {"kart_tasarim": "neon", "baslik_yer": "x"}}
x = r.theme_from_text(r.theme_to_code("Çizim", x))[1]; assert _ciz(x) == ("bilet", "kesik", "sag") and x["mobil"] == {"kart_tasarim": "neon", "baslik_yer": "sol"}
assert _ciz(k.tema_onizle(x)) == ("bilet", "kesik", "sag") and "#" not in _css.split("kart ve başlık çizimleri")[1].split("---- Başlık ----")[0].replace("#fff", "").replace("#000", "").replace("#pencere", "").replace("#sayfa", "")      # renk temadan gelir
# köşenin şeklini çizim verir, kart köşesi ayarı yalnızca yumuşatır; hiçbir çizim kartı opak yapmaz
assert [k._css({**_mor, "kart_kose": x})["--kose-oran"] for x in (0, 50, 100)] == ["0", "0.5", "1"]
for ad in r.KARTLAR[1:]:
    kurallar = [x.split("}")[0] for x in _css.split(f"body[data-kart_tasarim={ad}] :is(.kart, dialog.pencere) {{")[1:]]
    assert any("var(--kose" in x for x in kurallar), ad
    assert not any("--kart-dolu" in x.split("box-shadow")[0] for x in kurallar), ad
    assert all("corner-shape" in x or x.split("border-radius:")[1].split(";")[0].strip() in ("0", "var(--kose)") for x in kurallar if "border-radius:" in x), ad      # Köşeli'de sabit yuvarlaklık kalmaz
# animasyonlar: yeni temada varsayılan; bozuk ya da paylaşılan temadan gelen bilinmeyen değer varsayılana döner, süre sınıra çekilir; Python, hareket.js ve hareket.css aynı listeyi bilir
from studio import tema as _tm, uygulama as _uyg
_ilk = {y: d for y, (_, d) in _tm.ANIM.items()}
assert _mor["anim"] == _ilk and _mor["anim_sayfa"] == {} and all(_tm.anim_temizle(d, y) == d for y, d in _ilk.items())
for _b in ([], "x", 5, {"sayfa": 5, "yer": {}}, {"sayfa": {"h": ["kup"], "t": {}, "ms": "NaN x", "e": "kendi"}}): assert r.theme_full({**_mor, "anim": _b, "anim_sayfa": _b})["anim"] == _ilk, _b
x = r.theme_full({**_mor, "anim": {"sayfa": {"h": "kup", "t": "film", "ms": 1e9, "e": "sekerek"}, "kart": {"h": "kup", "ms": -5}, "menu": {"ms": 10 ** 400}}, "anim_sayfa": {"ses": {"h": "saat"}, "yok": {"h": "saat"}, "pc": 7}, "mobil": {"anim_sayfa": {"kip": {"h": "daire"}}}})
assert x["anim"]["sayfa"] == {"h": "kup", "t": "film", "ms": 1500, "e": "sekerek"} and x["anim"]["kart"] == {**_ilk["kart"], "ms": 100} and x["anim"]["menu"] == _ilk["menu"]
assert x["anim_sayfa"] == {"ses": {**_ilk["sayfa"], "h": "saat"}, "pc": _ilk["sayfa"]} and x["mobil"] == {"anim_sayfa": {"kip": {**_ilk["sayfa"], "h": "daire"}}}
assert r.theme_from_text(r.theme_to_code("A", x))[1] == x and k._gorunum(x)["anim"]["sayfa"] == ["kup", "film", 1500, r.EGRILER["sekerek"]] and k._gorunum(x, telefondan=True)["anim_sayfa"] == {"kip": ["daire", "ikisi", 380, r.EGRILER["inis"]]}
assert _tm.SAYFALAR[:12] == tuple(i for i, _ in _uyg.PAGES) and all(f"{i}: " in _js for i in _tm.SAYFALAR[12:])
_hjs, _hcss = (open(_os.path.join(_ui, x), encoding="utf-8").read() for x in ("hareket.js", "hareket.css"))
_adlar = lambda ad: set(__import__("re").findall(r"(\w+): \"", _hjs.split(f"{ad} = {{")[1].split("};")[0].split("acilis: PERDE")[0]))
assert _adlar("GELIS") == set(_tm.ANIM["kart"][0]) and _adlar("PERDE") == set(_tm.ANIM["acilis"][0]) and _adlar("HAREKET") == set(_tm.ANIM["sayfa"][0]) and _adlar("TUR") == set(_tm.TURLER)
for _h in _tm.ANIM["sayfa"][0][:-2]: assert f"html[data-gecis={_h}] {{" in _hcss, _h
for _o, _y in (("gi", "kart"), ("ga", "acilis")): assert all(f"@keyframes {_o}-{_h} {{" in _hcss for _h in _tm.ANIM[_y][0] if _h not in ("rastgele", "yok")), _o
assert all(f"html[data-gecis-tur={t}]" in _hcss and (f"@keyframes gt-{t} {{" in _hcss or t in ("gel", "git", "ikisi")) for t in _tm.TURLER[1:])
for ad, t in r.BUILTIN_THEMES.items(): assert {a: r.theme_full(t)[a] for a in t} == t and "heading" in t, ad
# animasyon süresi, şekli ve en uzun süresi: üzerine gelme ile tıklamanınki ayrı; tekrarlayan animasyon süre dolunca tam turda durur
_anim = lambda **x: [k.tema_onizle({**_mor, "ustune": "nabiz", "anim_ms": 100, **x})["tema"][a] for a in ("--ustune-tur", "--ustune-tekrar")]
assert _anim() == ["600ms", "5"] and _anim(ustune_enuzun=0) == ["600ms", "infinite"] and _anim(anim_ms=0) == ["0ms", "infinite"]
assert _anim(ustune="gokkusagi", anim_ms=400, ustune_enuzun=2) == ["2000ms", "1"]                # bir turu sınırdan uzun: tur kısalır
c = k.tema_onizle({**_mor, "anim_ms": 300, "basinca_ms": 80, "basinca_sekil": "adimli"})["tema"]
assert (c["--gecis"], c["--basinca-sure"], c["--ustune-egri"], c["--basinca-egri"]) == ("300ms", "80ms", "initial", "steps(4)")
x = r.theme_full({"heading": "#ff0000", "anim_ms": 80, "mobil": {"anim_ms": 200}}); assert (x["basinca_ms"], x["mobil"]) == (80, {"anim_ms": 200, "basinca_ms": 200})      # eski tema
assert all(f"dg-{a} var(--ustune-tur)" in _css for a in r.DONGU) and "infinite" not in _css.split("Düğme animasyonları (Tema")[1].split("@keyframes dg-zipla")[0]
# kendi düğme tasarımı: temada saklanır, kodla taşınır, listede değişince / silinince temalar da değişir
_dg = lambda ad="Neon", css=".b { color: red }", html="<button class=b>x</button>": {"ad": ad, "html": html, "css": css}
for kotu in (None, "x", [], {}, _dg(css=5), _dg(css="a" * 20001), _dg(html="a" * 4001), _dg(ad="a" * 41), _dg(css=" "), _dg(html="\0"), {"ad": "x"}): assert r.theme_full({**_mor, "kendi": kotu})["kendi"] is None, kotu
assert _mor["kendi"] is None and _mor["kendi_renk"] == "tasarim" and "--kendi" not in k.durum()["tema"]
assert k.dugme_kaydet(None, " Neon ", _dg()["html"], _dg()["css"]) == {"dugme": _dg()} and "hata" in k.dugme_kaydet(None, "Neon", "<b>x</b>", "a{}") and "hata" in k.dugme_kaydet(None, "Boş", "", "a{}")
g = k.tema_kaydet(None, "Düğmeli", {**_mor, "kendi": _dg(), "kendi_renk": "tema"}); assert g["kendi"] == _dg() and g["kendi_renk"] == "tema" and g["tema"]["--kendi"]
_kod = k.tema_kod("Düğmeli"); assert r.theme_from_text(_kod)[1]["kendi"] == _dg()
k.dugme_kaydet("Neon", "Neon 9", _dg()["html"], "i{}"); assert k._gorunum()["kendi"] == _dg("Neon 9", "i{}") and k._gorunum()["tema"]["--kendi"] != g["tema"]["--kendi"]
k.dugme_kaydet(None, "Neon", "<b>x</b>", "b{}"); _ad = k.tema_ice(_kod)["ad"]      # paylaşılan temanın düğmesi: aynı adla başkası var
assert [x["ad"] for x in k.temalar()["tasarimlar"]["kendi"]] == ["Neon", "Neon 2", "Neon 9"] and app.user_themes[-1]["colors"]["kendi"] == _dg("Neon 2")
k.dugme_sil("Neon 9"); assert k._gorunum()["kendi"] is None and [x["ad"] for x in json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["kendi_dugmeler"]] == ["Neon", "Neon 2"]
app.s["kendi_dugmeler"] = "bozuk"; assert k.temalar()["tasarimlar"]["kendi"] == []; app.s["kendi_dugmeler"] = []
# kaydırıcı tasarımları aynı yoldan: listeleri ayrıdır, kodla taşınır, silinince tema da değişir
_sg = _dg("Çubuk", ".b { height: 9px }", "<input type=range class=b>")
assert k.dugme_kaydet(None, "Çubuk", _sg["html"], _sg["css"], "kendi_dikey") == {"dugme": _sg} and k.temalar()["tasarimlar"] == {"kendi": [], "kendi_yatay": [], "kendi_dikey": [_sg]}
g = k.tema_kaydet(None, "Çubuklu", {**_mor, "kendi_dikey": _sg}); assert g["kendi_dikey"] == _sg and g["kendi_yatay"] is None and g["tema"]["--kendi"]
_kod2 = k.tema_kod("Çubuklu"); k.dugme_sil("Çubuk", "kendi_dikey"); assert k._gorunum()["kendi_dikey"] is None and "--kendi" not in k._gorunum()["tema"]
_ad2 = k.tema_ice(_kod2)["ad"]; assert k.temalar()["tasarimlar"]["kendi_dikey"] == [_sg]; k.dugme_sil("Çubuk", "kendi_dikey")
for x in ("Çubuklu", _ad2): k.tema_sil(x)
# "PC + mobil" kapalıyken ayar yalnızca telefonda değişir; bozuk ve ayrılamayan anahtarlar atılır, ortak olan PC'yi izler
assert _mor["mobil"] == {} and r.theme_full({**_mor, "mobil": "x"})["mobil"] == {}
k.dugme_kaydet(None, "Neon", _dg()["html"], _dg()["css"])
k.tema_kaydet(None, "Ayrı", {**_mor, "dugme_kose": 100, "hover": 40, "mobil": {"dugme_kose": 0, "ustune": "salla", "press": 999, "outline": 3, "font": 'a";}', "kendi": _dg(), "accent": "#ffffff", "x": 1}})
assert app.user_themes[-1]["colors"]["mobil"] == {"dugme_kose": 0, "ustune": "salla", "press": 100, "outline": 3, "font": "Segoe UI", "kendi": _dg()}
p, m = k._gorunum(), k._gorunum(telefondan=True)
assert (p["tema"]["--kose-kucuk"], p["ustune"], p["kendi"], "--kendi" in p["tema"]) == ("22px", "yuksel", None, False)
assert (m["tema"]["--kose-kucuk"], m["ustune"], m["kendi"], m["tema"]["--dugme-cerceve"]) == ("0px", "salla", _dg(), "3px") and "--kendi" in m["tema"]
assert m["tema"]["--ustune"] == p["tema"]["--ustune"] == "1.4" and m["tema"]["--vurgu"] == p["tema"]["--vurgu"]
_kod3 = k.tema_kod("Ayrı"); assert r.theme_from_text(_kod3)[1] == r.theme_full(app.user_themes[-1]["colors"])
k.dugme_kaydet("Neon", "Neon 9", "<b>y</b>", "i{}"); assert k._gorunum(telefondan=True)["kendi"]["ad"] == "Neon 9"      # listede değişen, telefonunkinde de değişir
_ad3 = k.tema_ice(_kod3)["ad"]; assert app.user_themes[-1]["colors"]["mobil"]["kendi"] == _dg() and [x["ad"] for x in k.temalar()["tasarimlar"]["kendi"]] == ["Neon", "Neon 9"]
k.dugme_sil("Neon 9"); assert k._gorunum(telefondan=True)["kendi"] is None; k.dugme_sil("Neon")
for x in ("Ayrı", _ad3): k.tema_sil(x)
# düğme rengi: eski temada yüzeyden ayrışan, şeffaf olmayan bir ton; seçilen renk aynen kalır
for x in (*r.BUILTIN_THEMES.values(), {"surface": "#10203040", "button": "bozuk"}):
    x = r.theme_full(x); assert len(x["button"]) == len(x["button_hover"]) == 7 and len({x["surface"][:7], x["button"], x["button_hover"]}) == 3, x
assert k.tema_onizle({**_mor, "button": "#010203", "button_hover": "#04050680"})["tema"]["--dugme"] == "#010203" and k.tema_onizle({**_mor, "button_hover": "#04050680"})["tema"]["--dugme-ustune"] == "#04050680"
for x in ("Düğmeli", _ad): k.tema_sil(x)
# ayıklama (gorunum.js: kendiKur) gerçek tarayıcı motorunda, penceresiz: yapıştırılan HTML çalışmaz, CSS düğmenin dışına çıkamaz
import shutil, subprocess
_edge = next((p for p in (_os.path.join(_os.environ.get(x, ""), r"Microsoft\Edge\Application\msedge.exe") for x in ("ProgramFiles(x86)", "ProgramFiles")) if _os.path.exists(p)), None)
if _edge:
    _kl = tempfile.mkdtemp(prefix="rgb_dugme_"); shutil.copy(_os.path.join(_ui, "gorunum.js"), _kl); shutil.copy(_os.path.join(_ui, "ortak.css"), _kl); shutil.copy(_os.path.join(_ui, "stil.css"), _kl)
    open(_os.path.join(_kl, "d.html"), "w", encoding="utf-8").write(r"""<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="ortak.css"><body style="--gecis:0ms;display:block"><div id="a"><button class="dugme">Bir</button><button class="dugme tehlike"><i>✕</i> Sil</button></div>
<div class="kendisiz"><button class="dugme">Panel</button></div><p id="p">yazı</p><pre id="sonuc">bitmedi</pre><script>
window.pywebview = { api: new Proxy({}, { get() { window.kacti = true; } }) };</script><script src="gorunum.js"></script><script>
(async () => { try {
  const olmali = (x, ne) => { if (!x) throw new Error(ne); }, q = s => document.querySelector(s), b = q("#a .dugme"), g = { ustune: "yuksel", basinca: "kucul", kendi_renk: "tasarim", kendi_kose: "tasarim", kendi_hareket: "tasarim", tema: { "--vurgu": "#8b5cf6", "--onay": "#2fa36b", "--tehlike": "#d7434f" } };
  const giy = (html, css, ek) => kendiYaz(document.body, "kendi", { ad: "x", html, css }, { ...g, ...ek }), kurallar = () => [...kendiler.kendi.sayfa.cssRules].map(r => r.cssText).join("\n");
  const onceki = q("#a").innerHTML, boy = [b.offsetWidth, b.offsetHeight].join();
  // sıradan tasarım: yazı korunur, boy değişmez, sonradan eklenen ve yazısı değişen düğme de giyinir
  olmali(giy('<button class="btn"><span class="t">Hover</span><i class="s"></i></button>', '.btn{background:rgb(1,2,3);padding:40px;width:900px;font-size:40px;display:none;margin:50px}.btn:hover .t{color:red}.s{position:absolute;inset:0;background:lime}.btn::after{content:"Kaydet";inset:0}'), "giyilmedi");
  const cs = e => getComputedStyle(e);
  olmali(cs(b).backgroundColor === "rgb(1, 2, 3)" && b.textContent === "Bir" && q("#a .kd.kd1"), "görünüm"); olmali([b.offsetWidth, b.offsetHeight].join() === boy, "boy değişti");
  olmali(!/Kaydet|900px|40px|display: none/.test(kurallar()) && kurallar().includes("attr(data-yazi)"), "boy ya da yazı kuralı"); olmali(/@media[^{]*hover: hover[^{]*{[^{]*:hover/.test(kurallar().replace(/\n/g, " ")), "hover dokunmatikte kalır");
  olmali(!q(".kendisiz .dugme.kendi") && q("#a .tehlike").textContent === "✕ Sil", "panel ya da simgeli düğme");
  b.textContent = "İki"; const yeni = document.createElement("button"); yeni.className = "dugme"; yeni.textContent = "Üç"; q("#a").append(yeni); await 0; await new Promise(r => setTimeout(r));
  olmali(b.querySelector(".kd-yazi").textContent === "İki" && yeni.matches(".kendi") && yeni.querySelector(".kd1"), "gözcü"); yeni.className = "dugme secili"; await new Promise(r => setTimeout(r)); olmali(yeni.matches(".kendi"), "sınıf silindi");
  yeni.remove(); b.textContent = "Bir"; await new Promise(r => setTimeout(r));
  kendiYaz(document.body, "kendi", null); olmali(q("#a").innerHTML.replace(/ class="dugme( tehlike)?"| style="[^"]*"/g, "") === onceki.replace(/ class="dugme( tehlike)?"/g, "") && !document.adoptedStyleSheets.length, "eski hâline dönmedi: " + q("#a").innerHTML);
  // kötü niyetli
  const p0 = JSON.stringify([...cs(q("#p"))].map(x => cs(q("#p"))[x])), html = `<button class="btn" id="p" onclick="kacti=1" style="position:fixed" name="pywebview"><img src=x onerror="kacti=1"><script>kacti=1<\/script><svg class="s" onload="kacti=1"><use href="//kotu.test/a"/><path class="y" d="M0 0" fill="url(//kotu.test/b)" onclick="kacti=1"/><foreignObject><iframe srcdoc="x"></iframe></foreignObject><style>#p{color:red}</style></svg><a class="s" href="javascript:kacti=1">git</a><b class="s"><input name="x">y</b>Ad</button><script>kacti=1<\/script>`;
  const css = `@import url(//kotu.test/i.css); @font-face{font-family:q;src:url(//kotu.test/f)} @property --z{syntax:"*";inherits:true} @layer a{body{color:red}}
    #p,p,body,html,*,:root,.kart,.dugme,div,#sayfa > *{color:rgb(9,9,9)!important;display:none!important} body:has(input[value^="a"]) .btn{color:red} p .btn, .kendisiz .btn, .btn + p, .btn ~ div, .btn:not(p):is(:hover) p{color:rgb(9,9,9)}
    .btn{position:fixed;inset:0;z-index:99999;opacity:0;visibility:hidden;transform:scale(50);pointer-events:none;zoom:9;width:100vw;font:900 90px x;--vurgu:red;--dugme-cerceve:900px;--u:u\\72l(//kotu.test/c);--b:0 0 0 9999px red;--k:calc(100px * 99);
      background:url(//kotu.test/d);background-image:image-set("//kotu.test/e" 1x);box-shadow:0 0 0 9999px red;outline:9999px solid red;border:300px solid red;filter:drop-shadow(0 0 100vw red);animation:a 1s infinite;list-style:url(//kotu.test/g);cursor:url(//kotu.test/h),auto;mask:url("data:text/html,x");color:rgb(1,2,3)}
    .btn::before{content:url(//kotu.test/j);position:fixed;inset:-9999px;background:red;pointer-events:auto} .s{position:absolute;inset:-9999px;background:url("data:image/png;base64,AAAA");z-index:99999;pointer-events:auto} .y{position:absolute}
    @keyframes a{from{opacity:0;transform:scale(90);width:9999px;background:url(//kotu.test/k)}to{color:red}} @media (min-width:1px){body{display:none} .btn{position:fixed;font-weight:700}} @supports (color:red){p{color:rgb(9,9,9)}}
    .btn{&:hover{position:fixed} & p{color:rgb(9,9,9)} p &{color:rgb(9,9,9)}} .btn{--q:"} body{display:none} x{`;
  for (const ek of [{}, { kendi_renk: "tema", kendi_kose: "tema", kendi_hareket: "tema" }]) {
    olmali(giy(html, css, ek), "kötü niyetli tasarım uygulanamadı"); await new Promise(r => setTimeout(r, 50));
    const k = kurallar().replace(/inset: -9999px/g, ""), ic = q("#a").innerHTML;
    olmali(!/kotu|fixed|9999px|99999|100vw|300px|image-set|calc|text\/html|zoom|visibility|has\(input|\\72/i.test(k), "CSS: " + k.match(/.{0,80}(kotu|fixed|9999px|99999|100vw|300px|image-set|calc|text\/html|zoom|visibility|has\(input|\\72).{0,40}/i)?.[0]);
    olmali(!/<(img|script|a|input|iframe|use|style|foreignobject)\b| (on\w+|href|src|id|name|style)=|url/i.test(ic), "HTML: " + ic);
    const gezin = l => { for (const r of l) if (r.selectorText) olmali(kdBol(r.selectorText, ",").every(x => /^(body \.dugme\.kendi|:where\(body \.dugme\.kendi\))/.test(x.trim())), "seçici: " + r.selectorText); else if (r instanceof CSSMediaRule) gezin(r.cssRules); else olmali(r instanceof CSSKeyframesRule && r.name.startsWith("kendi-kare-"), r.cssText); };
    gezin(kendiler.kendi.sayfa.cssRules);
    olmali(JSON.stringify([...cs(q("#p"))].map(x => cs(q("#p"))[x])) === p0 && cs(document.body).display !== "none", "sayfa değişti: " + [...cs(q("#p"))].map(x => cs(q("#p"))[x]).map((x, i) => x === JSON.parse(p0)[i] ? "" : cs(q("#p"))[i] + ": " + JSON.parse(p0)[i] + " > " + x + "; ").join(""));
    olmali(cs(b).position === "relative" && cs(b).opacity === "1" && cs(b).transform === "none" && cs(b).overflow === "clip" && b.offsetHeight < 80 && document.elementFromPoint(...(r => [r.x + r.width / 2, r.y + r.height / 2])(q("#p").getBoundingClientRect())) === q("#p"), "düğme taştı ya da gizlendi");
    olmali(!window.kacti && !performance.getEntriesByType("resource").some(r => /kotu/.test(r.name)), "çalıştı ya da adrese gitti");
  }
  for (const [h, c] of [["", ".x{}"], ["düz yazı", "a{}"], ["<script>1<\/script>", "a{}"]]) olmali(!giy(h, c) && !q(".kendi") && !document.adoptedStyleSheets.length, "düğmesiz HTML");
  olmali(giy("<button>a</button>", "}}}{{{ ;;; @media{ <!-- :is(") && b.textContent === "Bir", "bozuk CSS");
  // uzunluk sınırı ve renk
  olmali(kdKis("0 0 9999px #1e90ff", 40) === "0 0 40px #1e90ff" && kdKis("0 0 1e9px red", 40) === "0 0 40px red" && kdKis("-99em 2px", 40) === "-2.5em 2px" && kdKis("5vw", 40) === null && kdKis("calc(9px*9)", 40) === null && kdKis("0-9999px", 40) === null, "kdKis");
  olmali(kdDonusum("translateY(-6px)") && !kdDonusum("scale(0)") && !kdDonusum("translateX(900px)") && !kdDonusum("rotateY(90deg)") && !kdDonusum("translate(100vw)"), "kdDonusum"); olmali(kdBoya("1px solid #808080", "#ff0000") === "1px solid #808080" && kdBoya("0 0 #00f", "#ff0000").includes("oklch("), "kdBoya");
  // kaydırıcı tasarımı (surguKur): görünüş uygulanır, sayfa ve uzunluk değişmez
  kendiYaz(document.body, "kendi", null);
  const kay = document.createElement("div"); kay.innerHTML = '<div style="display:flex;width:300px"><input type="range" id="yy"></div><div class="deste-kay" style="height:200px;display:flex;flex-direction:column"><input type="range" id="dd"></div><div id="ses-eq" style="width:500px"><div class="ses-eq-alan"><div class="ses-eq-bant"><input type="range" id="e1"></div><div class="ses-eq-bant ara"><input type="range" id="e2"></div></div></div>'; document.body.append(kay);
  const yy = q("#yy"), dd = q("#dd"), sg = (yon, css, html = '<div class="w"><input type="range" class="s"></div>') => surguYaz(yon, { ad: "x", html, css }), sgk = () => [...document.adoptedStyleSheets].flatMap(s => [...s.cssRules]).map(r => r.cssText).join("\n");
  document.body.dataset.surgu = "neon"; const p1 = JSON.stringify([...cs(q("#p"))].map(x => cs(q("#p"))[x])), en = yy.offsetWidth, ddOnce = cs(dd).backgroundColor;
  olmali(sg("yatay", ":root{--r:rgb(1,2,3)} .w{--k:9px;display:none} .s{height:var(--k);width:900px;background:var(--r);position:fixed} .s::-webkit-slider-thumb{width:20px;background:lime} .s:hover::-webkit-slider-thumb{width:24px}"), "kaydırıcı giyilmedi");
  olmali(yy.offsetHeight === 9 && yy.offsetWidth === en && cs(yy).backgroundColor === "rgb(1, 2, 3)" && cs(yy).position === "static" && cs(dd).backgroundColor === ddOnce, "yatay görünüm " + yy.offsetHeight + " " + yy.offsetWidth);
  olmali(/hover: hover[^]*:hover::-webkit-slider-thumb/.test(sgk()) && sgk().includes("width: 24px"), "tutamak kuralı");
  olmali(sg("dikey", ".s{width:14px;height:5px;background:rgb(4,5,6)}") && dd.offsetWidth === 14 && dd.offsetHeight > 100 && cs(dd).writingMode === "vertical-lr" && cs(yy).backgroundColor === "rgb(1, 2, 3)", "dikey görünüm " + dd.offsetWidth + " " + dd.offsetHeight);
  // ekolayzır bantları: aynı tasarım, sütuna sığar; ara bant küçük ama aynı uzunlukta
  const stil = Object.assign(document.createElement("link"), { rel: "stylesheet", href: "stil.css" }); await new Promise(r => { stil.onload = r; document.head.append(stil); });
  document.body.classList.add("kendi-dikey"); sg("dikey", ".s{width:40px;background:rgb(4,5,6)}");
  const [b1, b2] = ["#e1", "#e2"].map(x => q(x).getBoundingClientRect()), sutun = q(".ses-eq-bant").offsetWidth;
  olmali(cs(q("#e1")).backgroundColor === "rgb(4, 5, 6)" && b1.width < sutun * .7 && b2.width < sutun * .7 && Math.abs(b1.height - 190) < 1 && Math.abs(b2.height - 190) < 1, `ekolayzır bandı ${b1.width} ${b2.width} ${b1.height} ${b2.height} ${sutun}`);
  sg("dikey", ".s{width:10px}"); olmali(q("#e1").getBoundingClientRect().width === 10 && Math.round(q("#e2").getBoundingClientRect().width) === 7, "ara bant küçülmedi");
  // listelerin kaydırma çubuğu da aynı tasarımı alır: kalınlığı sınırlı, tutamağın yüzdeli köşesi hap olur
  const kutu = document.body.appendChild(document.createElement("div")); kutu.style.cssText = "width:100px;height:50px;overflow-y:scroll"; const en1 = () => kutu.offsetWidth - kutu.clientWidth;
  olmali(en1() === 10, "kaydırma çubuğu " + en1()); sg("dikey", ".s{width:40px} .s:hover::-webkit-slider-thumb{background:rgb(7,8,9);border-radius:50%} .s:disabled::-webkit-slider-thumb{background:rgb(3,3,3)}");
  const cub = [...document.adoptedStyleSheets].flatMap(s => [...s.cssRules]).map(r => r.cssText).filter(x => x.startsWith("::-webkit-scrollbar")).join("\n");
  olmali(en1() === 14 && /-thumb:hover \{[^}]*rgb\(7, 8, 9\)[^}]*99px/.test(cub) && !/%;? \}|rgb\(3, 3, 3\)/.test(cub), "kaydırma çubuğu " + en1() + cub);
  kutu.remove(); document.body.classList.remove("kendi-dikey"); stil.remove();
  for (const yon of ["yatay", "dikey"]) sg(yon, "body,p,*,.w,#p,.dugme{color:rgb(9,9,9);display:none!important} @import url(//kotu.test/s1); .s{position:fixed;inset:0;height:9999px;width:9999px;background:url(//kotu.test/s2);box-shadow:0 0 0 9999px red;--a:url(//kotu.test/s3);transform:scale(9);opacity:0;pointer-events:none} .s, p{outline:9999px solid red} .s::-webkit-slider-thumb{width:9999px;box-shadow:0 0 0 9999px red;transform:scale(50);content:url(//kotu.test/s4)} .s::before{content:'x'}");
  olmali(!/kotu|9999px|fixed|scale\((9|50)|before|display/.test(sgk()) && JSON.stringify([...cs(q("#p"))].map(x => cs(q("#p"))[x])) === p1 && yy.offsetHeight <= 40 && dd.offsetWidth <= 40, "kaydırıcı taştı: " + sgk());
  sg("yatay", ".s{overflow:hidden} .s::-webkit-slider-thumb{box-shadow:-407px 0 0 400px red}"); olmali(cs(yy).overflow === "hidden" && sgk().includes("400px"), "gölgeyle dolan çubuk");
  olmali(!sg("yatay", "a{}", "<button>x</button>") && !performance.getEntriesByType("resource").some(r => /kotu/.test(r.name)), "kaydırıcısız HTML"); surguYaz("yatay", null); surguYaz("dikey", null); olmali(!document.adoptedStyleSheets.length, "kaydırıcı geri alınmadı");
  q("#sonuc").textContent = "tamam";
} catch (h) { document.getElementById("sonuc").textContent = "HATA " + h.stack; } })();
</script>""")
    _n = subprocess.run([_edge, "--headless=new", "--inprivate", "--enable-automation", "--disable-extensions", "--no-first-run", "--disable-gpu", "--virtual-time-budget=5000", "--user-data-dir=" + _os.path.join(_kl, "profil"), "--dump-dom", "file:///" + _kl.replace("\\", "/") + "/d.html"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    assert '<pre id="sonuc">tamam</pre>' in _n.stdout, _n.stdout[_n.stdout.find('<pre id="sonuc">'):][:1500] or _n.stderr[-500:]
    shutil.rmtree(_kl, ignore_errors=True)
from studio import yazitipi
yazitipi.KLASOR = tempfile.mkdtemp(prefix="rgb_font_")
_f = _os.path.join(_we, "Güzel 'Yazı'.ttf"); open(_f, "wb").write(b"\x00\x01\x00\x00veri")
k._dosya = lambda **a: _f
_ek = k.font_ekle(); assert _ek["ad"] == "Güzel Yazı" and "Güzel Yazı" in _ek["tek_kalinlik"] and "Güzel Yazı" in k.temalar()["fontlar"]
assert k.tema_kaydet(None, "Yazılı", {**_mor, "font": "Güzel Yazı"})["font_dosyalari"] == [["Güzel Yazı", "fontlar/G%C3%BCzel%20Yaz%C4%B1.ttf", False]]; k.tema_sil("Yazılı")
_tablo = lambda *adlar: b"\0\1\0\0" + len(adlar).to_bytes(2, "big") + bytes(6) + b"".join(a + bytes(12) for a in adlar)      # .ttf'nin başı: tablo listesi
for _d, _b in (("Tek.ttf", _tablo(b"glyf", b"head")), ("Çok.ttf", _tablo(b"fvar", b"glyf")), ("Kısa.ttf", b"\0\1\0\0"), ("Sıkışık.woff2", b"wOF2" + bytes(40))):
    open(_os.path.join(yazitipi.KLASOR, _d), "wb").write(_b)
assert {ad: d for ad, _, d in yazitipi.dosyalar()} == {"Güzel Yazı": False, "Tek": False, "Çok": True, "Kısa": False, "Sıkışık": False} and not yazitipi.degisken("yok.ttf")
_yuz = yazitipi._yuzler      # kalınlık ayarı yalnızca birden çok kalınlığı olan yazı tipinde görünür; eklenen dosya aynı adlı kurulu olanı geçer
yazitipi._yuzler = lambda aileler=("",): {("A", 400), ("B", 400), ("Çok", 400), ("Tek", 400)} | (set() if "" in aileler else {("A", 700), ("Tek", 700)})
assert k.temalar()["tek_kalinlik"] == ["B", "Güzel Yazı", "Kısa", "Sıkışık", "Tek"], k.temalar()["tek_kalinlik"]
yazitipi._yuzler = _yuz; assert r.theme_full({**_mor, "yazi_boy": round(10 / .14)})["yazi_boy"] == 71      # en küçük: 10 px
g = k._gorunum({**_mor, "font": "Tek", "baslik_font": "Çok", "yazi_boy": 9e9, "yazi_kalin": "x", "baslik_boy": 120, "baslik_kalin": 900, "baslik_italik": "italic", "yazi_italik": "a;b"})      # başlıklar ve yazılar ayrı
assert [f[0] for f in g["font_dosyalari"]] == ["Tek", "Çok"] or [f[0] for f in g["font_dosyalari"]] == ["Çok", "Tek"]
assert [g["tema"][f"--{y}-{x}"] for y in ("yazi", "baslik") for x in ("tipi", "oran", "kalin", "bicim")] == ['"Tek", "Segoe UI", sans-serif', "1.3", "400", "normal", '"Çok", "Segoe UI", sans-serif', "1.2", "900", "italic"]
assert r.theme_full({**_mor, "baslik_font": 'a";}'})["baslik_font"] == "" and k._gorunum(_mor)["tema"]["--baslik-tipi"] == k._gorunum(_mor)["tema"]["--yazi-tipi"]
_g = k._gorunum({**_mor, "mobil": {"baslik_font": "Çok", "baslik_boy": 150}}, telefondan=True); assert _g["tema"]["--baslik-oran"] == "1.5" and _g["font_dosyalari"][0][0] == "Çok"      # telefona ayrı
open(_f, "wb").write(b"<html>"); assert "hata" in k.font_ekle()                                     # yazı tipi değil
k._dosya = lambda **a: None; assert k.font_ekle() is None
del k._dosya

# --- 4a3) görev çubuğu (13.20): TranslucentTB'nin dosyası; yorum satırı ve bilinmeyen anahtarlar korunur, bozuk değer yazılmaz
from studio import gorev_cubugu as gc
_gc = _os.path.join(_we, "settings.json")
open(_gc, "w", encoding="utf-8-sig").write('// See https://x\n{"desktop_appearance": {"accent": "clear", "color": "#00000000", "yeni_alan": 1}, "copy_dlls": true, "language": "de"}')
gc.KLASOR = tempfile.mkdtemp(prefix="rgb_ttb_"); gc.surecler = lambda: []; gc.MAGAZA_AYARI = _gc
_v = k.gorev(); assert _v["ayar"]["hide_tray"] is True and _v["ayar"]["desktop_appearance"]["accent"] == "clear" and not _v["hata"], _v["hata"]      # ilk açılış: paket açılır, Store sürümünün ayarı alınır
assert all(_os.path.isfile(_os.path.join(gc.KLASOR, x)) for x in (gc.EXE, "ExplorerTAP.dll", "settings.json", "Assets/SplashScreen.jpeg")) and _os.path.isfile(gc.LISANS)
_zam = _os.path.getmtime(_os.path.join(gc.KLASOR, gc.EXE)); gc.hazirla(); assert _os.path.getmtime(_os.path.join(gc.KLASOR, gc.EXE)) == _zam      # değişmeyen dosyaya dokunulmaz
gc.yol = lambda: _gc
v = k.gorev(); json.dumps(v); assert not v["acik"] and v["ayar"]["maximized_window_appearance"]["enabled"] is False and not v["hata"]
y = v["ayar"]; y["desktop_appearance"].update(accent="acrylic", color="#11223380", blur_radius=9999); y["hide_tray"] = False
y["maximized_window_appearance"].update(enabled=True, accent="yok", rules={"process_name": {" a.exe ": {"accent": "blur", "inactive": {"accent": "clear"}}, " ": {}}})
assert k.gorev_yaz(y) == {} and open(_gc, "rb").read().startswith(b"\xef\xbb\xbf// See https://x\n{")
d = gc.oku(_gc); assert d["copy_dlls"] is True and d["language"] == "de" and d["hide_tray"] is True and d["desktop_appearance"]["yeni_alan"] == 1
assert d["desktop_appearance"]["color"] == "#11223380" and d["desktop_appearance"]["accent"] == "acrylic" and d["desktop_appearance"]["blur_radius"] == 750
m_ = d["maximized_window_appearance"]; assert m_["enabled"] and m_["accent"] == "normal" and list(m_["rules"]["process_name"]) == ["a.exe"] and m_["rules"]["process_name"]["a.exe"]["inactive"]["accent"] == "clear"
open(_gc, "w").write("bozuk"); assert k.gorev()["ayar"] is None and k.gorev()["hata"] and "hata" in k.gorev_yaz(y) and open(_gc).read() == "bozuk"

# --- 4b) telefon kumandası: bulma, güvenlik duvarı, köprü yöntemleri (netsh hep sahte)
import socket
assert r.DEFAULTS["phone_remote"] is False and r.DEFAULTS["phone_tokens"] == []
cagri = []
r.guvenlik_duvari = lambda ac: cagri.append(ac)
assert "telefon" not in r.IZINLI and "telefon_ac" not in r.IZINLI
k.guc(True); app.s["phone_remote"] = False
r.LOG_DIR = tempfile.mkdtemp(prefix="rgb_telefon_log_")            # port hatası log yazar: gerçek loglara gitmesin
tutan = socket.socket(); tutan.bind(("0.0.0.0", 0))                 # port dolu
r.PORT = tutan.getsockname()[1]
k2 = r.Kopru(app)
d = k2.telefon_ac(True)
assert d["hata"] == f"{r.PORT} numaralı port kullanımda" and d["acik"] is False and app.s["phone_remote"] is False and cagri[-1] is False
app.s["phone_remote"] = True                                         # açılışta port doluyken: hata kartta görünür
k2 = r.Kopru(app)
assert "numaralı port kullanımda" in (k2._telefon_kur() or "") and "numaralı port kullanımda" in k2.telefon()["hata"]
assert r._rgb("#ff8000") == (255, 128, 0) and r._rgb("#-1-1-1") == (0, 0, 0)     # taşan renk 0..255'e çekilir
tutan.close(); cagri.clear(); r._LOG_FILE.clear()
app.s["phone_remote"] = False
r.PORT = 0
assert k.telefon()["acik"] is False and k.telefon()["hata"] == ""
d = k.telefon_ac(True); json.dumps(d)
assert d["acik"] is True and d["hata"] == "" and cagri == [True] and app.s["phone_remote"] is True, (d["hata"], cagri)
assert d["adres"].startswith("http://") and d["adres"].endswith(f":{k._telefon.port}")
kod = k.telefon_kod(); assert len(kod["kod"]) == 6 and kod["sure"] == 120
app.s["phone_tokens"] = [{"ad": "Pixel", "ozet": "x"}]
_a = d["adresler"][0]; d = k.telefon_adres(_a); assert d["secili_adres"] == _a and f"//{_a}:" in d["adres"]
assert k.telefon_adres("kotu.com")["secili_adres"] == "" and app.s["phone_host"] == ""
assert k.telefon_ad("Pixel", "Ev")["telefonlar"] == [{"ad": "Ev", "ortak": True}] and k.telefon_ad("Ev", "Pixel")["uyari"] == ""
assert [x["ad"] for x in k.telefon()["telefonlar"]] == ["Pixel"] and k.telefon_unut("Pixel")["telefonlar"] == []
k._telefon.degisti()
assert ("telefon", True) in list(app.uiq.queue)
# bilgisayarı kapatma (13.21): izin yoksa komut çalışmaz; zorla (/f) hiç yok
from studio import kopru_ses as _kp
import subprocess as _sp
_km, _r = [], _sp.run
_sp.run = lambda c, **a: _km.append(c) or _sp.CompletedProcess(c, 0)
try: k.bilgisayar("kapat"); assert False
except PermissionError: assert not _km and k.telefon()["kapatma"] is False and k.durum()["kapatma"] is False
k.ayar("phone_power", True); assert k.durum()["kapatma"] and k.bilgisayar("kapat") and k.bilgisayar("iptal") and _km == [["shutdown", "/s", "/t", "30"], ["shutdown", "/a"]]
# pano ve dosya: izin kapalı gelir, izinsizken pano okunmaz; dosyayı yalnızca bilgisayardaki sayfa seçer
from studio import aktarim as _akt
_pn = {"yazi": "a\r\nş", "okuma": 0}
def _pano_oku(): _pn["okuma"] += 1; return _pn["yazi"]
_akt.pano_oku, _akt.pano_yaz = _pano_oku, lambda y: _pn.update(yazi=y)
assert r.DEFAULTS["phone_files"] is False and k.telefon()["aktarim"] is False and k.durum(True)["aktarim"] is None and "aktarim" not in k.durum()
for _f in (k.tel_pano_al, lambda: k.tel_pano_yolla("x"), lambda: k.tel_indir("x"), k._aktarim_izni):
    try: _f(); assert False
    except PermissionError as e: assert not e.errno
assert _pn == {"yazi": "a\r\nş", "okuma": 0}
k.ayar("phone_files", True); assert k.telefon()["aktarim"] and k.durum(True)["aktarim"] == {"dosyalar": [], "sinir": [2 * 10 ** 9, 90 * 10 ** 6]} and not _pn["okuma"]      # yoklama panoya bakmaz
assert k.tel_pano_al() == "a\r\nş" and k.tel_pano_yolla("yeni") is True and _pn == {"yazi": "yeni", "okuma": 1}
for _x in ("x" * 30001, "", None, 5):
    try: k.tel_pano_yolla(_x); assert False
    except ValueError: pass
assert _pn["yazi"] == "yeni"
_ds, k._dosya = k._dosya, lambda: __file__; assert [x["ad"] for x in k.telefon_dosya_ver()["verilen"]] == ["arayuz_test.py"]
_id = k.durum(True)["aktarim"]["dosyalar"][0]["id"]; k._telefon.arayan.ad = "Pixel"; assert k.tel_indir(_id).startswith("/indir/")
k._dosya = lambda: None; assert len(k.telefon_dosya_ver()["verilen"]) == 1 and k.telefon_dosya_birak(_id)["verilen"] == []; k._dosya = _ds
assert {"tel_pano_al", "tel_pano_yolla", "tel_indir"} <= r.IZINLI and not {"telefon_dosya_ver", "telefon_dosya_birak", "ayar"} & r.IZINLI
k.ayar("phone_files", False)
# uyku zamanlayıcısı (14.26): süresi dolunca kapatır, iptal edilince / izin kalkınca / bilgisayar uykudan geç uyanınca bir şey yapmaz
_km.clear()
assert k.zamanla("kapat", 30) == {"is": "kapat", "dk": 30} == k.durum(True)["zaman"] and "zaman" not in k.durum() and "ikon" not in k.durum(True)
_ilk = k._zamanli[2]; assert k.zamanla("uyut", 15)["is"] == "uyut" and _ilk.finished.is_set() and k.zamanla("") is None and k.durum(True)["zaman"] is None
for _z in (("format", 5), ("kapat", 0), ("kapat", 9999)):
    try: k.zamanla(*_z); assert False
    except ValueError: pass
def _dol(kayma=0):
    k.zamanla("kapat", 30); e, an, t_ = k._zamanli; t_.cancel(); k._zamanli = (e, _t.time() - kayma, t_); k._zaman_doldu()
_dol(); assert _km == [["shutdown", "/s", "/t", "30"]] and k._zamanli is None
_dol(600); assert len(_km) == 1
k.zamanla("kapat", 30); _zt = k._zamanli[2]; k.ayar("phone_power", False); k._zaman_doldu(); _zt.cancel(); assert len(_km) == 1
try: k.zamanla("uyut", 15); assert False
except PermissionError: pass
_mt, _sk = [], _kp.send_key; _kp.send_key = lambda *a: _mt.append(a)
assert k.medya("oynat") and k.medya("sonraki") and k.medya("ses_kis") and _mt == [("vk:B3", True), ("vk:B0", True), ("vk:AE", True)]; _kp.send_key = _sk
_sp.run = _r
# telefondan fare ve klavye (14.2): izin yoksa hiçbir şey gitmez; basılı düğme telefon susunca bırakılır
from studio import fare as _fr
_gy, _es = [], (_fr.send_key, _fr.fare_yolla, _fr.yazi_yolla, _fr.imlec_goturu, _fr.BIRAK_SN)
_fr.send_key = lambda c, b: _gy.append((c, b)); _fr.fare_yolla = lambda *a: _gy.append(a)
_fr.yazi_yolla = lambda y: _gy.append(y); _fr.imlec_goturu = lambda i: _gy.append(i); _fr.BIRAK_SN = .2
for _f in (lambda: k.girdi([["g", 1, 1]]), k.oyuna_don):
    try: _f(); assert False
    except PermissionError: assert not _gy and k.telefon()["fare"] is k.durum()["fare"] is False
_y = k.tel_yokla(dict.fromkeys(("tel_tuslar", "tel_anahtarlar", "isiklar"), "")); assert set(_y["tel_tuslar"]) == set(_y["tel_anahtarlar"]) == {"hata"} and _y["isiklar"][1] == k.isiklar()
k.ayar("phone_mouse", True); assert k.durum()["fare"] and k.ekranlar()[0] == "Ana ekran"
k.girdi([["g", 3, -4], ["t", -120], ["y", "ığ"], ["e", 1], ["k", "enter"], ["k", "yok"], ["b", "mouse:x1", True]])
assert _gy == [(3, -4), (0, 0, -120), "ığ", 1, ("sc:1C", True), ("sc:1C", False)], _gy
_gy.clear(); k.girdi([["b", "mouse:left", True]]); _t.sleep(.5); assert _gy == [("mouse:left", True), ("mouse:left", False)], _gy
_gy.clear(); k.girdi([["b", "mouse:right", True], ["b", "mouse:right", False]]); _t.sleep(.4); assert len(_gy) == 2
# ek ekrandaki klavye: kısayol sırayla basılır, ters sırayla bırakılır; fare düğmesi ve bozuk kod geçmez
_fr.KEYS.send, _ks = lambda c, b: _gy.append((c, b)), _fr.KEYS.send; _gy.clear()
k.girdi([["c", "sc:1D+sc:2E"], ["c", "mouse:left"], ["c", "sc:1D+yok"], ["c", 5]]); _fr.KEYS.send = _ks
assert _gy == [("sc:1D", True), ("sc:2E", True), ("sc:2E", False), ("sc:1D", False)], _gy
# hareket küçük adımlara yayılır (14.24), toplam yol değişmez; tıklama yolun tamamlanmasını bekletmez
_gy.clear(); k.girdi([["g", 83, -41]]); k.girdi([["g", 40, 3]]); _t.sleep(.3)
assert len(_gy) >= 8 and (sum(a[0] for a in _gy), sum(a[1] for a in _gy)) == (123, -38) and max(a[0] for a in _gy) < 40, _gy
_gy.clear(); k.girdi([["g", 80, 0], ["b", "mouse:left", True], ["b", "mouse:left", False]]); _t.sleep(.2)
assert sum(a[0] for a in _gy[:-2]) == 80 and _gy[-2:] == [("mouse:left", True), ("mouse:left", False)], _gy
# seçilen ekranda aç (14.4): yalnızca site ya da kısayollardaki uygulama; listede olmayan kimlik eklenemez
from studio import ekranda as _ek
_ek._liste = [{"ad": "Oyun", "ac": "C:\\Oyun Yeri\\o.exe"}]; _ac, k._ekranda.ac = [], lambda *a: _ac.append(a) or True
assert [x["ad"] for x in k.ekran_durum()["kisayollar"]] == ["YouTube"]
for _f in (lambda: k.ekranda_ac("C:\\Oyun Yeri\\o.exe", 0), lambda: k.ekran_ekle("x", "calc.exe"), lambda: k.ekran_ekle("x", 'https://a.b/" --x')):
    try: _f(); assert False
    except ValueError: assert not _ac
assert [x["ad"] for x in k.ekran_ekle("Oyun", "C:\\Oyun Yeri\\o.exe")["kisayollar"]] == ["YouTube", "Oyun"]
assert k.ekranda_ac("C:\\Oyun Yeri\\o.exe", 1) and k.ekranda_ac("https://a.b/c?d=1", 0) and len(_ac) == 2
assert [x["ad"] for x in k.ekran_sil("C:\\Oyun Yeri\\o.exe")["kisayollar"]] == ["YouTube"] == [x["ad"] for x in r.DEFAULTS["screen_items"]]
# ikiden çok ekran: adında yeri yazar, telefona her yoklamada gider
from studio import kopru_telefon as _kt
_el, _kt.ekranlar = _kt.ekranlar, lambda: [(0, 0, 2560, 1440), (-1920, 0, 0, 1080), (344, -1080, 2264, 0), (2560, 0, 4480, 1080)]
assert k.durum(True)["ekranlar"] == ["Ana ekran", "2. ekran (solda)", "3. ekran (üstte)", "4. ekran (sağda)"] and "ekranlar" not in k.durum()
_kt.ekranlar = lambda: [(0, 0, 9, 9), (9, 0, 18, 9)]; assert k.ekranlar() == ["Ana ekran", "2. ekran"]
_kt.ekranlar = lambda: []; assert k.ekranlar() == ["Ana ekran"]; _kt.ekranlar = _el
# Steam oyunları: yalnızca kurulu olanlar; Başlat menüsünde de olan bir kez; bozuk dosya ötekileri engellemez
_sd = _os.path.join(tempfile.mkdtemp(), "steamapps"); _os.makedirs(_sd)
for _i, _ad, _b in ((730, "Counter-Strike 2", 4), (10, "Duran", 516), (20, "İnmemiş", 1026), (228980, "Steamworks Common Redistributables", 4)):
    with open(_os.path.join(_sd, f"appmanifest_{_i}.acf"), "w", encoding="utf-8") as f: f.write(f'"AppState"\n{{\n\t"appid"\t\t"{_i}"\n\t"name"\t\t"{_ad}"\n\t"StateFlags"\t\t"{_b}"\n}}')
open(_os.path.join(_sd, "appmanifest_5.acf"), "w").close()
_ep, _kp, _ek._epic, _ek._kurulu_programlar = _ek._epic, _ek._kurulu_programlar, lambda: [], lambda: []
_sk2, _ps, _ls = _ek.steam_kutuphaneleri, _ek._powershell, _ek._liste
_ek.steam_kutuphaneleri, _ek._powershell = lambda: [_os.path.dirname(_sd)], lambda *a: '[{"Name": "CS2", "AppID": "steam://rungameid/730"}, {"Name": "Hesap", "AppID": "calc"}]'
assert [(u["ad"], u["ac"]) for u in _ek.uygulamalar(yenile=True)] == [("Counter-Strike 2", "steam://rungameid/730"), ("Duran", "steam://rungameid/10"), ("Hesap", "calc")]
# öteki mağazaların oyunları, masaüstündekiler ve kurulu programlar: Başlat menüsünde / Steam'de adı olan bir kez, kaldırıcı hiç
_ek._powershell = lambda *a: '[{"Name": "Hesap", "AppID": "calc"}, {"Name": "FC 27", "AppID": "dosya:C:\\\\m\\\\FC 27.lnk"}, {"Name": "OCCT", "AppID": "dosya:C:\\\\m\\\\OCCT.exe"}, {"Name": "Setup", "AppID": "dosya:C:\\\\m\\\\Setup.exe"}]'
_ek._kurulu_programlar = lambda: [("FC 27™", "C:\\o\\fc.exe"), ("GTA V", "C:\\o\\gta.exe"), ("Hesap 2.1.0", "C:\\o\\h.exe"), ("Counter-Strike 2", "C:\\o\\cs.exe")]
_pd, _os.environ["PROGRAMDATA"], _ek._epic = _os.environ.get("PROGRAMDATA", ""), tempfile.mkdtemp(), _ep
_md = _os.path.join(_os.environ["PROGRAMDATA"], "Epic", "EpicGamesLauncher", "Data", "Manifests"); _os.makedirs(_md)
_oyun = {"DisplayName": "Fortnite", "LaunchExecutable": "f.exe", "InstallLocation": "C:\\e", "CatalogNamespace": "n", "CatalogItemId": "i", "AppName": "F", "MainGameAppName": "F"}
for _i, _d in enumerate((_oyun, {**_oyun, "DisplayName": "Eklenti", "AppName": "D"}, {**_oyun, "DisplayName": "Yarım", "bIsIncompleteInstall": True}, {}, [])):
    with open(_os.path.join(_md, f"{_i}.item"), "w", encoding="utf-8") as f: json.dump(_d, f)
_u = {u["ad"]: u["ac"] for u in _ek.uygulamalar(yenile=True)}
assert _u == {"Counter-Strike 2": "steam://rungameid/730", "Duran": "steam://rungameid/10", "FC 27": "dosya:C:\\m\\FC 27.lnk", "Fortnite": "com.epicgames.launcher://apps/n%3Ai%3AF?action=launch&silent=true",
              "GTA V": "dosya:C:\\o\\gta.exe", "Hesap": "calc", "OCCT": "dosya:C:\\m\\OCCT.exe"}, _u
# kurulu programın exe'si: simgesindeki; o kaldırıcıysa ya da yoksa klasördeki en büyük
_pk = tempfile.mkdtemp()
for _ad, _n in (("oyun.exe", 50), ("yan.exe", 5), ("unins000.exe", 99), ("CrashReporter.exe", 99)):
    with open(_os.path.join(_pk, _ad), "wb") as f: f.write(b"x" * _n)
_yb = lambda ad: _os.path.join(_pk, ad)
assert _ek._asil_exe(f'"{_yb("yan.exe")}",0', _pk) == _yb("yan.exe") and _ek._asil_exe(_yb("unins000.exe"), f'"{_pk}"') == _yb("oyun.exe") == _ek._asil_exe("", _pk)
assert _ek._asil_exe("", "") == _ek._asil_exe(_yb("yok.exe"), "") == ""
# elle eklenen program (yalnızca bilgisayardan): telefon seçebilir; kaldırılınca listeden düşer
_se, k.program_sec = k.program_sec, lambda: "C:\\t\\Araç.exe"
assert k.program_ekle() == [{"ad": "Araç", "ac": "dosya:C:\\t\\Araç.exe"}] == k.program_ekle() and k._listede("dosya:C:\\t\\Araç.exe")
k.program_sec = lambda: ""; assert len(k.program_ekle()) == 1 and k.program_sil("dosya:C:\\t\\Araç.exe") == [] and not k._listede("dosya:C:\\t\\Araç.exe")
from studio import telefon as _tl
assert not {"program_ekle", "program_sil", "program_sec", "program_listesi"} & _tl.IZINLI and {"tel_anahtarlar", "tel_anahtar"} <= _tl.IZINLI
k.program_sec, _os.environ["PROGRAMDATA"], _ek._kurulu_programlar = _se, _pd, _kp
_ek.steam_kutuphaneleri, _ek._powershell, _ek._liste = _sk2, _ps, _ls
# uygulamanın simgesi yalnızca listedekiler için; öndeki pencere yalnızca tuş ızgarasından küçülür
_sm, _ek.simge = _ek.simge, lambda ac: "resim:" + ac
assert k.uygulama_simge("C:\\Oyun Yeri\\o.exe").startswith("resim:") and k.uygulama_simge("C:\\gizli.exe") == ""
assert k.uygulama_simge("https://a.b/c") == "resim:https://a.b/c" and k.uygulama_simge("file:///c:/x.png") == ""
# sitenin ikonu: sayfada yazan en büyüğü (SVG değil), açılmazsa sıradaki, sayfa kapalıysa /favicon.ico; bulunamayan saklanmaz
import base64 as _b64, io as _io, urllib.request as _ur
from PIL import Image as _Im
def _png(n): b = _io.BytesIO(); _Im.new("RGB", (n, n), "red").save(b, "PNG"); return b.getvalue()
class _Yanit(_io.BytesIO): url = "https://s.tr/ana/"
_site, _uo, _wl = {}, _ur.urlopen, _ek.write_log
def _ac_site(istek, timeout): return _Yanit(_site[istek.full_url])
_boy = lambda a: _Im.open(_io.BytesIO(_b64.b64decode(v.split(",")[1]))).width if (v := _sm(a)) else 0
_ur.urlopen, _ek.write_log = _ac_site, lambda m: None
try:
    assert _boy("https://s.tr/") == 0
    _site["https://s.tr/favicon.ico"] = _png(16); assert _boy("https://s.tr/") == 16
    _site["https://s.tr/1"] = b'<link rel="icon" href="b.svg" sizes="512x512"><link rel="icon" sizes="192x192" href="bozuk.png"><link rel="shortcut icon" sizes="72x72" href="i.png"><link rel="icon" sizes="999x999" href="file:///c:/x.png">'
    _site["https://s.tr/ana/bozuk.png"], _site["https://s.tr/ana/i.png"] = b"<html>", _png(72); assert _boy("https://s.tr/1") == 72
finally: _ur.urlopen, _ek.write_log = _uo, _wl
_ek.simge = _sm; _ac.clear(); k._ekranda.kucult = lambda ac: True
assert k.ekranda_ac("https://a.b/c", 0, True) and not _ac and k.ekranda_ac("https://a.b/c", 0) and _ac
del k._ekranda.kucult
# basılı tutunca kapatma: açık değilse hata; çarpıya basılmış gibi kapanır, kapanmayan pencere hatırlanır
try: k.ekranda_kapat("https://a.b/c"); assert False
except ValueError: pass
from types import SimpleNamespace as _SN
_u, _on, _acikp, _posta = _ek.U, k._ekranda._onceki, [True], []
k._ekranda._onceki, k._ekranda._acik["x"] = lambda ac: 7, (7, 1)
_ek.U = _SN(IsWindow=lambda h: _acikp[0], IsWindowVisible=lambda h: _acikp[0], PostMessageW=lambda *a: _posta.append(a))
try:
    assert k._ekranda.kapat("x", .2) is False and k._ekranda._acik["x"] == (7, 1) and _posta == [(7, 0x10, 0, 0)]
    _acikp[0] = False
    assert k.ekranda_kapat("x") is True and "x" not in k._ekranda._acik
finally: _ek.U, k._ekranda._onceki = _u, _on
# telefondaki tuş ızgarası (deste.py): bozuk tuş boş yer olur, öteki tuşların yeri kaymaz; uygulama yalnızca izinli listeden
_o = {"is": "ac", "d": "C:\\Oyun Yeri\\o.exe", "ad": "Oyun", "ekran": 1}
v = k.deste_kaydet({"boy": "9x9", "karart": 7, "tuslar": [_o, None, {"is": "ac", "d": "calc.exe"}, {"is": "yok"}, "çöp", {"is": "parlaklik", "d": 500},
                    {"is": "medya", "d": "sil"}, {"is": "bilgisayar", "d": "bitir"}, {"is": "guc", "ad": "x" * 99, "renk": "red"}, None, None]})
assert (v["boy"], v["karart"]) == ("5x3", 5) and v["yatay"] is v["acik"] is v["titre"] is True and v["gecis_dikey"] is False
assert k.deste_kaydet({"gecis_dikey": True})["gecis_dikey"] is True and k.deste_kaydet({"gecis_dikey": "x"})["gecis_dikey"] is False
del v["imza"]; k.deste_kaydet(v)
assert [t and t["is"] for t in v["tuslar"]] == ["ac", None, None, None, None, "parlaklik", None, None, "guc"], v
assert v["tuslar"][5]["d"] == 100 and len(v["tuslar"][8]["ad"]) == 40 and v["tuslar"][8]["renk"] == ""
_d = k.deste(); assert _d.pop("imza") == k.durum(True)["deste"] and _d == v == app.s["deste"] and len(k.deste_kaydet({"tuslar": [{"is": "guc"}] * 300})["tuslar"]) == 225      # 15 sayfa x 5x3
# telefon başına ızgara: senkronu kapanan kopyayla sürer; açılınca farklıysa sorulur, silinen yedeklenir
_tl, _dy, _sy = app.s["phone_tokens"], app.s["deste"], app.s["deste_semalar"]
app.s["phone_tokens"] = [{"ad": x, "ozet": x} for x in "AB"]
_guc, _uyku = {"tuslar": [{"is": "guc"}]}, {"tuslar": [{"is": "bilgisayar", "d": "uyut"}]}
def _tel(ad, d=None):
    k._telefon.arayan.ad = ad
    try: return k.deste_kaydet(d) if d else k.deste()
    finally: k._telefon.arayan.ad = ""
_ilki = lambda ad: _tel(ad)["tuslar"][0]["is"]
_ort = lambda: [x["ortak"] for x in k.telefon()["telefonlar"]]
_tel("A", _guc); assert _ilki("B") == "guc" and _ort() == [True, True]
assert k.telefon_izgara("A", False)["sor"] is None and _ort() == [False, True] and _tel("A") == _tel("B")
assert k.telefon_izgara("A", True)["sor"] is None and _ort() == [True, True]                 # ızgaralar aynı: sorulmaz
k.telefon_izgara("A", False); _tel("A", _uyku); assert (_ilki("A"), _ilki("B")) == ("bilgisayar", "guc")
assert k.telefon_izgara("A", True)["sor"] == ["B"] and _ort() == [False, True] and _ilki("A") == "bilgisayar"      # vazgeçilirse bir şey değişmez
k.telefon_izgara("A", True, "ortak"); assert _ilki("A") == "guc" and _ort() == [True, True]
_yd = lambda: [x["tuslar"][0]["is"] for x in k.deste_semalar() if x["ad"] == "Önceki ızgara" and x["tum"]]
assert _yd() == ["bilgisayar"]
k.telefon_izgara("A", False); _tel("A", _uyku); k.telefon_izgara("A", True, "telefon")
assert _ilki("A") == _ilki("B") == "bilgisayar" and _yd() == ["guc"]
k.telefon_izgara("A", False); k.telefon_izgara("B", False); _tel("A", _guc)
assert k.telefon_izgara("A", True)["sor"] is None and _ilki("A") == "guc" == app.s["deste"]["tuslar"][0]["is"] and _ilki("B") == "bilgisayar"      # ortağı kullanan yok
_e = _tel("A"); _tel("A", _uyku)
try: _tel("A", {**_guc, "imza": _e["imza"]}); assert False
except ValueError: assert _ilki("A") == "bilgisayar"          # eski düzenin üstüne kaydedilmez
_tel("B", {"tuslar": [{"is": "sema", "d": "E", "ad": "E"}]}); r.ad_degisti(app.s, "sema", "E", "Y"); assert _tel("B")["tuslar"][0]["d"] == "Y"
assert k.telefon_ad("B", "C")["telefonlar"][1] == {"ad": "C", "ortak": False} and _ilki("C") == "sema"
app.s["phone_tokens"], app.s["deste"], app.s["deste_semalar"] = _tl, _dy, _sy
# sayfayı açan programlar: bir program tek sayfada; öndeki program yalnızca bağlı sayfa varken telefona gider
import studio.kopru_telefon as _kt
_fe, _kt.foreground_exe = _kt.foreground_exe, lambda: "FC27.exe"
assert k.deste_kaydet({"programlar": [["a.lnk", 5], ["C:\\Oyun\\FC27.exe", "b.exe"], "x", ["fc27.exe"], []]})["programlar"] == [[], ["b.exe", "fc27.exe"]]
assert k.durum(True)["ondeki"] == "fc27.exe" and "ondeki" not in k.durum()
assert k.deste_kaydet({"programlar": "x"})["programlar"] == [] and k.durum(True)["ondeki"] is None
_kt.foreground_exe = _fe
k.deste_kaydet({"tuslar": [_o]}); _ac.clear()
assert k.ekranda_ac(_o["d"], 1) and _ac                       # kısayollarda olmasa da destede: açılır
k.ayar("phone_mouse", False); assert k.deste_kaydet({"tuslar": [_o]})["tuslar"]      # izin kapalıyken eldeki kalır, yenisi eklenemez
k.deste_kaydet({"tuslar": []}); assert k.deste_kaydet({"tuslar": [_o]})["tuslar"] == []; k.ayar("phone_mouse", True)
try: k.ekranda_ac(_o["d"], 1); assert False
except ValueError: pass
assert k.deste_kaydet(None)["tuslar"] == [] and r.DEFAULTS["deste"]["tuslar"]
# kaydırıcı alt alta iki yer ister: altı dolu, son satırda ya da bilinmeyen değerli olan atılır; sağdaki şerit yalnızca iki kaydırıcı alır
_ky = lambda d="hiz": {"is": "kaydirici", "d": d, "ad": "K"}
v = k.deste_kaydet({"boy": "4x2", "tuslar": [_ky(), _ky("ses:ana"), _ky("yok"), None, None, {"is": "guc"}, _ky()], "yan": [_ky("ses:spotify.exe"), {"is": "guc"}, _ky()]})
assert [t and t["d"] for t in v["tuslar"]] == ["hiz", None, None, None, None, ""] and [t and (t["d"], t["hedef"]) for t in v["yan"]] == [("ses", ["spotify.exe"]), None], v
# hedefler, widget'ta gösterilenler ve zamanlayıcı süresi: bozuk değer atılır, boşsa yazılmaz; şemanın adı değişince hedef de izler
_hd = lambda t: k.deste_kaydet({"tuslar": [{"ad": "A", **t}]})["tuslar"][0]
assert _hd({"is": "efekt", "d": "b:X", "hedef": ["z:1", 5, "yok", "z:1", "g:2"]})["hedef"] == ["z:1", "g:2"] and "hedef" not in _hd({"is": "parlaklik", "d": 30, "hedef": []})
assert _hd(_ky("ses"))["hedef"] == ["ana"] and _hd({**_ky("ses"), "hedef": ["a.exe", "", "b.exe"]})["hedef"] == ["a.exe", "", "b.exe"] and "hedef" not in _hd({**_ky(), "hedef": ["z:1"]})
assert _hd({**_ky("ekran"), "hedef": ["SAM1#5", 3]})["hedef"] == ["SAM1#5"] and "hedef" not in _hd(_ky("ekran"))
assert _hd({"is": "widget", "d": "hava", "sehir": "Ankara"})["sehir"] == "Ankara" and "sehir" not in _hd({"is": "widget", "d": "hava", "sehir": None}) and "sehir" not in _hd({"is": "widget", "d": "saat", "sehir": "Ankara"})
# telefondaki hava: siteye yalnızca yuvarlanmış konum gider, bozuk konum hiç gitmez (ağa çıkılmaz)
import io as _io, studio.kopru_telefon as _kt
_ac, _giden = _kt.urllib.request.urlopen, []
_kt.urllib.request.urlopen = lambda istek, timeout: _giden.append(istek.full_url) or _io.BytesIO(b'{"current": {"weather_code": 61}}')
assert k.hava(39.94321, 32.87) == {"weather_code": 61} and "latitude=39.9&longitude=32.9&" in _giden[0]
for _e, _b in ((91, 0), (0, 181), (float("nan"), 0), ("39", 32)):
    try: k.hava(_e, _b); assert False
    except (ValueError, TypeError): pass
assert len(_giden) == 1; _kt.urllib.request.urlopen = _ac
assert _hd({"is": "widget", "d": "isi", "goster": ["GPU", "CPU", "GPU"]})["goster"] == ["GPU", "CPU"] and _hd({"is": "bilgisayar", "d": "uyut", "dk": 9999})["dk"] == 720
_hd({"is": "parlaklik", "d": 5, "hedef": ["s:Eski"]}); r.ad_degisti(app.s, "sema", "Eski", "Yeni"); assert app.s["deste"]["tuslar"][0]["hedef"] == ["s:Yeni"]
assert (lambda v: (v["dongu"], v["onay"]))(k.deste_kaydet({"dongu": False, "onay": "x"})) == (False, True)
assert k.deste_kaydet({"tuslar": [None] * 10 + [_ky()]})["tuslar"] == [] and k.deste_kaydet({"yan": "x"})["yan"] is None
# widget en x boy yer ister: boyutu sınırlanır, taşan, başkasıyla çakışan ve bilinmeyen atılır
_w = lambda d, en=2, boy=1: {"is": "widget", "d": d, "ad": "W", "en": en, "boy": boy}
v = k.deste_kaydet({"tuslar": [_w("muzik", 0, 3), None, _w("isi", 1, 0), _w("ses", 2, 2), None, None, None, _w("fanlar"), None, None, None, None, _w("yok"), {"is": "guc"}, _w("fanlar")]})
assert [(i, t["d"], t.get("en"), t.get("boy")) for i, t in enumerate(v["tuslar"]) if t] == [(0, "muzik", 2, 3), (2, "isi", 1, 1), (3, "ses", 2, 2), (13, "", None, None)], v
# her sayfanın boyu ayrı: ikinci sayfa 6x4, ötekiler 5x3; bozuk boy `boy`a döner, sayfa sınırını aşan atılır; müzikte resim / söz seçimi
v = k.deste_kaydet({"boylar": ["9x9", "6x4"], "tuslar": [None] * 14 + [_w("isi")] + [_w("isi", 6, 4)] + [None] * 23 + [_w("muzik", 5, 9)]})
assert v["boylar"] == ["5x3", "6x4"] and [(i, t["en"], t["boy"]) for i, t in enumerate(v["tuslar"]) if t] == [(15, 6, 4)], v
# sınır yer değil sayfa sayısıdır: boylar ne olursa olsun 15 sayfa vardır, sonuncusu da tamdır
v = k.deste_kaydet({"boylar": ["6x4"] * 4 + ["3x3", "6x4"], "tuslar": [None] * 263 + [{"is": "guc"}] * 2}); assert len(v["tuslar"]) == 264, len(v["tuslar"])
v = k.deste_kaydet({"boylar": ["3x3"], "tuslar": [{**_w("muzik"), "soz": True, "kapak": False}, None, _w("isi", 1), _w("muzik"), None, _w("fanlar", 1)] + [None] * 3 + [_w("isi", 5, 3)]})
assert [(t["d"], t.get("kapak"), t.get("soz")) for t in v["tuslar"] if t] == [("muzik", False, True), ("isi", None, None), ("muzik", True, False), ("fanlar", None, None), ("isi", None, None)], v
assert _hd({**_w("muzik"), "tema": True, "sarki_renk": 1, "video": True, "son_kapak": True}).items() >= {"tema": True, "video": True, "son_kapak": True}.items() and not {"tema", "sarki_renk", "video", "son_kapak"} & set(_hd({**_w("muzik"), "sarki_renk": 1}))      # yeni görünümler seçilmedikçe kapalı
assert [t and (t["en"], t["boy"]) for t in k.deste_kaydet({"karanlik_saat": True, "tuslar": [_w("saat", 0, 0), _w("yuk", 2, 1)]})["tuslar"]] == [(1, 1), (2, 1)] and app.s["deste"]["karanlik_saat"]
v = k.deste_kaydet({"saat_kay": "dikey", "saat_x": 100, "saat_y": 7, "saat_boy": [], "saat_isik": 85})      # kararınca saat: seçenek dışı değer varsayılana döner
assert [v[x] for x in ("saat_kay", "saat_x", "saat_y", "saat_boy", "saat_isik")] == ["dikey", 100, 50, 22, 85], v
assert k.deste_kaydet({"boylar": "x"})["boylar"] == []
# şemalar: tek sayfa ve bütün sayfalar ayrı saklanır, aynı ad üstüne yazar; şemadaki uygulama düzenden silinse de yüklenebilir
k.deste_kaydet({"tuslar": [_o]})
assert [(x["ad"], x["tum"]) for x in k.deste_sema_kaydet(" İş ", False, {"boy": "3x3", "tuslar": [_o, {"is": "yok"}]})] == [("İş", False)]
k.deste_sema_kaydet("İş", True, {"boylar": ["6x4"], "yan": [_ky()], "tuslar": [None] * 24 + [{"is": "guc"}]}); v = k.deste_sema_kaydet("Çay", False, {"tuslar": [{"is": "sema", "d": "A", "ad": "A"}]})
assert [(x["ad"], x["tum"]) for x in v] == [("Çay", False), ("İş", False), ("İş", True)] and v[2]["boylar"] == ["6x4"] and len(v[2]["tuslar"]) == 25 and v[2]["yan"][0]["d"] == "hiz", v
assert (v[1]["boy"], len(v[1]["tuslar"])) == ("3x3", 1) and len(k.deste_sema_kaydet("İş", False, {"boy": "4x2", "tuslar": [_o]})) == 3
k.deste_kaydet(None); k.ayar("phone_mouse", False); assert k.deste_kaydet(k.deste_semalar()[1])["tuslar"][0]["d"] == _o["d"]; k.ayar("phone_mouse", True)
for ad in ("", "  ", None):
    try: k.deste_sema_kaydet(ad, False, {}); assert False
    except ValueError: pass
assert [(x["ad"], x["tum"]) for x in k.deste_sema_sil("İş", False)] == [("Çay", False), ("İş", True)] and k.deste_semalar() == app.s["deste_semalar"] and r.DEFAULTS["deste_semalar"] == []
# telefondaki yer hesabı (deste.js): taşıma ve tuş boyu değişince hiçbir tuş kaybolmaz, kaydırıcının altı hep boştur
import shutil, subprocess
if shutil.which("node"):
    _js = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _w = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste-widget.js"), encoding="utf-8").read()
    _js = "const DESTE_SAYFA = 15;\n" + _w[_w.index("function wYay"):_w.index("// satırlar: [[ad")] + _js[_js.index("function sayfalar"):_js.index("const desteSayfa =")] + """
const K = (n) => ({ is: "kaydirici", n }), T = (n) => ({ is: "guc", n }), W = (n, en, boy) => ({ is: "widget", n, en, boy }), sira = (l) => l.filter(Boolean).map((t) => t.n).sort().join();
// hiçbir kare sayfadan taşmaz, ikisi aynı yere gelmez
const saglam = (l, b) => { const d = new Set(); return l.every((t, i) => !t || yerler(i, olcu(t), b)?.every((k) => !d.has(k) && d.add(k))); };
const esit = (a, b) => { if (a !== b) throw new Error(a + " != " + b); }, B = { boy: "5x3" };
const ilk = [K(1), T(2), K(3), T(4), null, null, T(5), null, T(6), T(7), T(8), T(9), null, T(10)], genis = [W(1, 2, 2), null, T(2), W(3, 2, 1), null, null, null, K(4), T(5), T(6), T(7), T(8), null, W(9, 2, 1)];
for (const l of [ilk, genis]) {
  esit(saglam(l, B), true);
  for (let i = 0; i < 14; i++) for (let j = 0; j < 45; j++) {
    const y = l[i] && desteTasi(l, i, j, B);
    if (y) { esit(sira(y), sira(l)); esit(saglam(y, B), true); }
  }
  for (const b of ["3x3", "4x2", "5x3", "6x3", "6x4"]) for (const no of [0, 1, 2]) { const d = { boy: "5x3", boylar: Array.from({ length: no + 1 }, (_, j) => j === no ? b : "5x3") }, y = desteDiz(l, B, d, no); esit(sira(y), sira(l)); esit(saglam(y, d), true); }
}
const tak = desteTasi([T(1), T(2)], 0, 1, B); esit(tak[0].n + "" + tak[1].n, "21");
const buy = desteTasi([W(1, 2, 2), null, T(2), null, T(3)], 4, 0, B); esit(buy[3].n + "" + buy[0].n, "13");                          // küçük tuş büyüğün üstüne: büyük olan sayfanın içine çekilip onun yerine geçer
esit(desteTasi([W(1, 5, 3), ...Array(14).fill(null), ...Array(15).fill(T(2))], 0, 15, B).length, 30);      // dolu sayfayla yer değiştirir
esit(desteYerlestir(Array(15).fill(T(1)), 0, W(2, 2, 1), B), null);
esit(desteDiz([W(1, 6, 3)], { boy: "6x3" }, { boy: "4x2" }, 0)[0].boy, 2);
// ilk sayfa büyüyünce sonraki sayfanın tuşları kendi sayfasında ve yerinde kalır; tuş da satırını, sütununu korur
const K1 = { boy: "5x3", boylar: ["6x4"] }, buyuk = desteDiz([T(1), null, null, null, null, T(2), ...Array(11).fill(null), T(3)], B, K1, 0);
esit(buyuk.findIndex((t) => t?.n === 2), 6); esit(buyuk.findIndex((t) => t?.n === 3), 24 + 2);
esit(sayfasi(23, K1).no + "" + sayfasi(24, K1).no, "01"); const dar = desteTasi([W(1, 6, 4)], 0, 24 + 7, K1); esit([dar[24].en, dar[24].boy, dar.length].join(), "5,3,25");      // 6x4 widget boş 5x3 sayfaya küçülerek geçer
// sıcaklık / fan kareleri: 4 değer 2x2 dizilir, yazı kareden taşmaz; yer yoksa 16 pikselin altına iner (sıkışık liste)
esit(wYay(4, 300, 200)[0], 2); esit(wYay(3, 600, 100)[0], 2); esit(wYay(3, 600, 60)[0], 3); esit(wYay(8, 100, 40)[1] < 16, true); esit(wYay(0, 100, 100)[1], 0);
// sayfa temizleme ve şema yükleme: öteki sayfalar yerinde kalır, sona sığmayan geri çevrilir
const D3 = { ...B, tuslar: [T(1), ...Array(14).fill(null), T(2), W(3, 2, 2), ...Array(13).fill(null), T(4)] }, bos1 = desteSayfaKoy(D3, 1, { boy: "5x3", tuslar: [] }), kucuk1 = desteSayfaKoy(D3, 1, { boy: "3x3", tuslar: [T(9)] });
esit(bos1.tuslar[0].n + "" + bos1.tuslar[30].n + bos1.tuslar.filter(Boolean).length, "142"); esit(desteSayfaKoy(D3, 2, { boy: "5x3", tuslar: [] }).tuslar.length, 17);
esit([kucuk1.tuslar[0].n, kucuk1.tuslar[15].n, kucuk1.tuslar[24].n, kucuk1.boylar.join()].join(" "), "1 9 4 5x3,3x3"); esit(saglam(kucuk1.tuslar, kucuk1), true);
// boş sayfanın boyu değişince uzaktaki tuşlar sınırın dışına düşmez: her boyda, her sayfada
const BOYLAR = ["3x3", "4x2", "5x3", "6x3", "6x4"];
for (const g of BOYLAR) for (let sp = 0; sp < 15; sp++) for (let no = 0; no < 15; no++) for (const b of BOYLAR) if (no !== sp) {
  const d = { boy: g }, e = { boy: g, boylar: Array.from({ length: no + 1 }, (_, j) => j === no ? b : g) }, l = [...Array(sayfalar(d)[sp].bas).fill(null), T(7)];
  esit(sayfalar(e).length, 15); esit(desteDiz(l, d, e, no)?.length, sayfalar(e)[sp].bas + 1);
  esit(desteSayfaKoy({ ...d, tuslar: l }, no, { boy: b, tuslar: [] })?.tuslar.length, sayfalar(e)[sp].bas + 1);
}
const DOLU = { boy: "5x3" };                               // 15 x 15 = 225 yer
esit(yerler(224, [1, 1], DOLU)?.[0], 224); esit(yerler(225, [1, 1], DOLU), null); esit(desteKoy(Array(224).fill(T(1)), T(2), DOLU)?.length, 225);
esit(saglam(desteKoy(ilk, K(11), B), B), true); esit(desteKoy(Array(225).fill(T(1)), K(2), B), null); esit(desteDiz(Array(225).fill(T(1)), DOLU, { boy: "5x3", boylar: ["3x3"] }, 0), null); esit(desteDiz(Array(120).fill(T(1)), B, { boy: "5x3", boylar: ["6x4"] }, 0).filter(Boolean).length, 120);
"""
    _n = subprocess.run(["node", "-"], input=_js, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # sonsuz geçiş: kaydırma kopyada ya da iki sayfa arasında bitince asıl sayfaya oturur, yerindeyse dokunmaz
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _d = _d[_d.index("const desteDikey"):_d.index("function desteCiz")] + """
const kap = { clientWidth: 100, classList: { contains: () => false } }, $ = () => kap; let git = null, sonSayfa = 0;
function desteSayfaya(j) { git = j; }
const bak = (yer) => { kap.scrollLeft = yer; git = null; desteSar(); return git; }, esit = (a, b) => { if (a !== b) throw new Error(a + " != " + b); };
sayfaSayisi = 3; ekSayfa = 1; esit(bak(400), 0); esit(bak(0), 2); esit(bak(396), 0); esit(bak(100), null); esit(bak(300), null); esit(bak(204), 1);
ekSayfa = 0; esit(bak(0), null); esit(bak(200), null);
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # müzik widget'ının görünümü: seçilmeyen hiç uygulanmaz; şarkı rengi yalnızca müzikte, video kapağı yalnızca YouTube videosunda
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste-widget.js"), encoding="utf-8").read()
    _d = _d[_d.index("const calanYer"):_d.index("let sonCalan")] + _d[_d.index("const muzikHali"):_d.index("// söylenen satır ortada")] + """
const hepsi = { tema: true, sarki_renk: true, video: true }, bak = (t, kaynak) => Object.values(muzikHali(t, kaynak === null ? null : { kaynak, renk: "#123456", kapak: "x" })).join();
const esit = (a, b) => { if (a !== b) throw new Error(a + " != " + b); };
esit(bak(hepsi, "spotify"), "spotify,#123456,false"); esit(bak(hepsi, "ytmusic"), "ytmusic,#123456,false"); esit(bak(hepsi, "youtube"), "youtube,,true");
esit(bak(hepsi, ""), ",,false"); esit(bak(hepsi, null), ",,false"); for (const k of ["spotify", "ytmusic", "youtube"]) esit(bak({}, k), ",,false");
// son parça: kapanınca durmuş hâliyle kalır; başka uygulamanın duraklatılmış parçası onu silmez, çalan parça ve aynı uygulamadaki yenisi siler
const P = (ad, kaynak, caliyor) => ({ ad, sanatci: "S", kaynak, caliyor, konum: 10, an: performance.now() - 5000 }), v = P("V", "youtube", true), kalan = sonParca(v, null);
esit([kalan.ad, kalan.caliyor, Math.round(kalan.konum)].join(), "V,false,15"); esit(sonParca(kalan, null), kalan); esit(sonParca(kalan, P("A", "spotify", false)), kalan);
esit(sonParca(kalan, P("A", "spotify", true)).ad, "A"); esit(sonParca(kalan, P("V2", "youtube", false)).ad, "V2"); esit(sonParca(null, P("A", "spotify", false)).ad, "A"); esit(sonParca(null, null), null);
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # ızgara her turda bütün sayfalarıyla çizilir: aynı yazı yeniden yazılmaz (yazılırsa her çizim yerleşimi baştan hesaplatır)
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    assert ".textContent = " not in _w[_w.index("const WIDGETLAR"):]
    for _bas, _son in (("function desteCiz", "function bosYer"), ("function desteKay", "function desteWidget")):
        assert ".textContent = " not in _d[_d.index(_bas):_d.index(_son)].replace('$("deste-duzenle").textContent = ', ""), _bas
    _d = _d[_d.index("const yaziKoy"):_d.index("const kayMi")] + """
let yazma = 0, v = ""; const d = { get textContent() { return v; }, set textContent(x) { yazma++; v = x; } };
for (const [x, n] of [["%5", 1], ["%5", 1], ["%6", 2], ["", 3], ["", 3]]) { yaziKoy(d, x); if (v !== x || yazma !== n) throw new Error(x + " " + yazma); }
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # programa göre sayfa: arkaya geçince önceki sayfaya döner, arada elle değiştirildiyse dokunmaz
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _d = _d[_d.index("function desteGecisi"):_d.index("let ondeki")] + """
const esit = (a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(JSON.stringify(a) + " != " + JSON.stringify(b)); };
esit(desteGecisi(null, 0, 2), [{ no: 2, geri: 0 }, 2]); esit(desteGecisi({ no: 2, geri: 0 }, 2, -1), [null, 0]);
esit(desteGecisi({ no: 2, geri: 0 }, 1, -1), [null, null]); esit(desteGecisi({ no: 2, geri: 0 }, 2, 1), [{ no: 1, geri: 0 }, 1]);
esit(desteGecisi(null, 2, 2), [null, null]); esit(desteGecisi({ no: 2, geri: 0 }, 1, 2), [{ no: 2, geri: 1 }, 2]); esit(desteGecisi(null, 1, -1), [null, null]);
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # telefonda kayıt: art arda kayıtlar birbirine çakışmaz; başka telefonda değişen düzenin üstüne yazılmaz, yenisi gelir; yarım iş varken beklenir
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _d = _d[_d.index("let desteImza"):_d.index("// ---- sürükleyip taşıma")] + _d[_d.index("const desteYarim"):_d.index("// yalnızca görünen sayfada onu")] + """
let pc = { n: 0, imza: "0" }, deste = { ...pc }, desteDuzen = false, surukle = null, kapanan = 0; desteImza = "0";
const form = { hidden: true }, $ = (k) => k === "deste-form" ? form : { open: false }, bos = () => {}, desteCiz = bos, desteYon = bos, desteVeri = bos, desteOku = bos, desteKaranlik = () => false;
const formKapat = () => { form.hidden = true; kapanan++; }, bekle = () => new Promise((t) => setTimeout(t, 5));
const py = async () => { await bekle(); return { ...pc }; }, yaz = (n) => { pc = { n, imza: String(n) }; };
const eylem = async (ad, d) => { await bekle(); if (d.imza !== pc.imza) return null; yaz(d.n); return { ...pc }; };
const esit = (a, b) => { if (String(a) !== String(b)) throw new Error(a + " != " + b); };
(async () => {
  esit(await Promise.all([1, 2, 3].map((n) => desteKaydet({ ...deste, n }))), "true,true,true"); esit([pc.n, deste.n, desteImza], "3,3,3");
  yaz(7); form.hidden = false; esit(await desteKaydet({ ...deste, n: 4 }), false); esit([pc.n, deste.n, kapanan], "7,7,1");
  esit(await desteKaydet({ ...deste, n: 8 }), true); esit(pc.n, 8);
  yaz(9); desteDuzen = true; desteYokla("9"); await bekle(); await bekle(); await bekle(); esit(deste.n, 8);
  desteDuzen = false; desteYokla("9"); await bekle(); await bekle(); await bekle(); esit([deste.n, desteImza], "9,9");
})().catch((e) => { console.error(e); process.exit(1); });
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # yalnızca görünen sayfanın (ve sağdaki sabit şeridin) verisi okunur; form açıkken ve ekran kararınca hiçbiri
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _d = "const DESTE_SAYFA = 15;\n" + _d[_d.index("function sayfalar"):_d.index("// ---- düzen: kaydırıcı")] + _d[_d.index("function desteKaranlik"):_d.index("function desteFanli")] + """
const gizli = { "deste-form": true, "deste-karanlik": true }, $ = (id) => ({ hidden: gizli[id] }), makro = (t) => t.is === "makro";
let desteAcik = true, sayfa = 0; const desteSayfa = () => sayfa;
const deste = { boy: "3x3", tuslar: [{ is: "guc" }, ...Array(8).fill(null), { is: "makro" }, { is: "widget", d: "ses" }], yan: null };
const esit = (a, b) => { if (String(a) !== String(b)) throw new Error(a + " != " + b); }, bak = () => [desteGorunur(makro), desteGorunen("ses")];
esit(bak(), "false,false"); sayfa = 1; esit(bak(), "true,true");
gizli["deste-karanlik"] = false; esit(bak(), "false,false"); gizli["deste-karanlik"] = true; gizli["deste-form"] = false; esit(bak(), "false,false"); gizli["deste-form"] = true;
sayfa = 0; deste.yan = [{ is: "makro" }, null]; esit(bak(), "true,false"); desteAcik = false; esit(bak(), "false,false");
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # bir yoklama turu tek istektir (sayfanın dosyaları birlikte denenir); değişmeyen, geciken, hata veren parçalar ve bağlantı kopması
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _tjs = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "telefon.js"), encoding="utf-8").read()
    assert "window.deste" not in _tjs and "?.()" not in _tjs      # sayfa ızgaraya gizli bağla konuşmaz: adı değişen işlev hata verir
    _d = """
const imza = {}, say = {}, dugum = {}, bos = () => {}, bekle = () => new Promise((t) => setTimeout(t, 5));
const $ = (id) => dugum[id] ??= { hidden: false }, document = { hidden: false, querySelector: () => null };
const anahtar = "a", UZAK = false, KABUK = { yaz: (k) => { say[k] = (say[k] || 0) + 1; } }, PC = {}, parmak = new Set(), kanal = null, ekEkranAcik = false, ULASILMIYOR = "yok";
let sonEylem = 0, surukleme = false, bekleyen = 0, kopuk = 0, geldi = false, kapanis = null, zaman, gucAcik, kipler, isik, fan, ses, fareAcik = true, deste = {}, desteImza = "0", bozuk = false, fanli = false, cizim = 0, basaDonus = 0, kapali = [];
const gorunumYaz = bos, fareIzni = bos, aktarimCiz = bos, ekranListesi = bos, kipYaz = bos, kipGoster = bos, ciz = bos, pcSekme = bos, sozOku = bos, desteProgram = bos, kanalKapat = bos, fanCiz = bos, ekranda = () => false, calanYaz = (y) => { calan = y; };
const ekranIsikCiz = bos, ekranIsikOku = bos, desteEkranli = () => false, desteYon = bos, desteYarim = () => false, desteOku = () => { deste = {}; }, desteFanli = () => fanli, desteGorunur = () => true, desteGorunen = () => true;      // sayfada makro, anahtar ve müzik var
let desteCiz = () => { cizim++; };
const basaDon = () => { basaDonus++; }, sesGerek = () => true, sesCiz = (d) => { ses = d; }, sesYokla = async () => sesCiz(await py("ses_durum"));
// bilgisayar (kopru_telefon.py tel_yokla): imza burada verinin kendisidir
const pc = { durum: { ses: true, deste: "0", guc: true, kapali: [], uzak: { ip: "1" } }, isiklar: { n: 1 }, ses_durum: { n: 1 }, fan: { n: 1 }, calan: { ad: "p", kapak_no: "k1", kapak: "resim" }, tel_tuslar: { n: 1 }, tel_anahtarlar: { n: 1 } }, ozel = {};
let istenen;
const oku = (ad, elde) => ad === "calan" && pc.calan?.kapak_no === elde ? { ...pc.calan, kapak: null } : pc[ad];
const py = async (ad, a, elde) => {
  say[ad] = (say[ad] || 0) + 1; await bekle();
  if (bozuk) throw new Error(ULASILMIYOR);
  if (ad !== "tel_yokla") return structuredClone(oku(ad, a));
  istenen = Object.keys(a);
  return structuredClone(Object.fromEntries(istenen.map((k) => { const v = oku(k, elde), i = JSON.stringify(v); return [k, ozel[k] || (a[k] === i ? null : [i, v])]; })));
};
""" + _tjs[_tjs.index("function degistiyse"):_tjs.index("function tus(")] + _tjs[_tjs.index("function zamanCiz"):_tjs.index("async function zamanIptal")] + _tjs[_tjs.index("let yoklaniyor"):_tjs.index("function baslat()")] \
        + _d[_d.index("let klavye = null"):_d.index("const kisayolAd")] + _d[_d.index("let anahtarlar = null"):_d.index("async function anahtarBas")] \
        + _w[_w.index("let calan;"):_w.index("const calanYer")] + _d[_d.index("function desteYokla"):_d.index("function desteTazele")] + """
const esit = (a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(JSON.stringify(a) + " != " + JSON.stringify(b)); };
const hepsi = ["durum", "isiklar", "ses_durum", "calan", "tel_tuslar", "tel_anahtarlar"], sil = () => { for (const k in say) delete say[k]; }, turla = async () => { sil(); tur++; await yokla(); await bekle(); await bekle(); };
(async () => {
  await turla(); esit(say, { tel_yokla: 1, tema: 1, anim: 1, uzak: 1 }); esit(istenen, hepsi); esit(cizim, 1);
  esit([gucAcik, isik.n, ses.n, klavye.n, anahtarlar.n, calan.kapak], [true, 1, 1, 1, 1, "resim"]);
  // değişmeyen parça eldekiyle yeniden yazılır (sayfa kendi kopyasını değiştirmiş olabilir), boş kalmaz; resim yeniden gelmez
  for (let i = 0; i < 2; i++) { gucAcik = false; isik.n = 9; ses = null; await turla(); esit(say, { tel_yokla: 1 }); esit([gucAcik, isik.n, ses.n, calan.kapak], [true, 1, 1, "resim"]); }
  // çalan parça sayfada silindiyse eski imzayla resimsiz kalmaz
  calan = null; await turla(); await turla(); esit(calan.kapak, "resim");
  pc.calan = null; await turla(); esit(calan, null); pc.calan = { ad: "q", kapak_no: "k2", kapak: "yeni" }; await turla(); esit(calan.kapak, "yeni");
  // fan: görünürken 2, değilken 10 turda bir, o da aynı istekte
  const fanSay = async () => { let n = 0; for (let i = 0; i < 20; i++) { await turla(); esit(say, { tel_yokla: 1 }); n += istenen.includes("fan"); } return n; };
  esit(await fanSay(), 2); fanli = true; esit(await fanSay(), 10); fanli = false; esit(fan.n, 1);
  // hata veren parça ötekileri düşürmez ve eldekini silmez
  ozel.ses_durum = { hata: "" }; ozel.durum = { hata: "x" }; pc.isiklar = { n: 2 }; await turla(); esit([isik.n, ses.n], [2, 1]); delete ozel.ses_durum; delete ozel.durum;
  // geciken parça bir süre ayrı istenir, sonra yeniden denenir
  ozel.calan = { gec: true }; await turla(); esit([say.tel_yokla, say.calan], [1, 1]); delete ozel.calan;
  await turla(); esit([istenen.includes("calan"), say.calan], [false, 1]); tur += AYRI_TUR; await turla(); esit([istenen.includes("calan"), say.calan], [true, undefined]);
  // izin kapalı: fare ve klavye izni isteyenler sorulmaz
  fareAcik = false; $("medya").hidden = true; istenen = 0; pc.durum.ses = false; await turla(); esit(istenen, ["durum", "isiklar", "ses_durum"]); fareAcik = true; pc.durum.ses = true; await turla();
  // bağlantı kopup gelince eldeki veri yeniden yazılır; art arda üç yanıtsız turda uygulama açılış ekranına döner
  bozuk = true; await turla(); esit([kopuk, basaDonus], [1, 0]); await turla(); await turla(); esit([kopuk, basaDonus], [3, 1]);
  bozuk = false; isik = null; await turla(); esit([kopuk, isik.n], [0, 2]);
  // yoklama sürerken dokunulduysa yanıt çizilmez ama imzasıyla birlikte saklanır: sonraki "değişmedi" onu yazar
  pc.isiklar = { n: 3 }; let y = turla(); sonEylem = performance.now() + 1; await y; esit(isik.n, 2); sonEylem = 0; await turla(); esit(isik.n, 3);
  // istek sürerken ikincisi yeni istek açmaz
  sil(); await Promise.all([yokla(), yokla()]); esit(say.tel_yokla, 1); await Promise.all([calanOku(), calanOku()]); esit(say.calan, 1);
  // bilgisayarda kapatılan ızgara ve ekran parlaklığı (Sistem > Özellikler) kalkar, açılınca gelir
  pc.durum.deste = null; pc.durum.kapali = ["izgara", "parlaklik"]; await turla(); esit([deste, $("ekran-isik").hidden], [null, true]);
  pc.durum.deste = "0"; pc.durum.kapali = []; await turla(); esit([deste, $("ekran-isik").hidden], [{}, false]);
  // ızgaradaki işlev bozulursa sessizce geçilmez
  desteCiz = undefined; esit(await turla().then(() => "sessiz", (e) => e.name), "TypeError");
})().catch((e) => { console.error(e); process.exit(1); });
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    import studio.deste as _ds
    _d = open(_os.path.join(r.APP_DIR, "arayuz", "telefon", "deste.js"), encoding="utf-8").read()
    _d = _d[_d.index("const SAAT ="):_d.index("function karanlikSaat")] + "const V = " + json.dumps({x: l[0] for x, l in _ds.SAAT.items()}) + """;
const esit = (a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(JSON.stringify(a) + " != " + JSON.stringify(b)); };
esit(SAAT, V);
const yerler = (kay) => [0, .5, 1, 1.5, 2].map((n) => saatYeri({ saat_kay: kay, saat_x: 0, saat_y: 100 }, n * SAAT_TUR));
esit(yerler("yatay"), [[0, 100], [50, 100], [100, 100], [50, 100], [0, 100]]);
esit(yerler("dikey"), [[0, 0], [0, 50], [0, 100], [0, 50], [0, 0]]); esit(yerler("sabit"), Array(5).fill([0, 100]));
"""
    _n = subprocess.run(["node", "-"], input=_d, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # değer girilen pencerede Enter ana düğmeye basar: önce alan yazılanı işler (change), Enter açılan uyarıya geçmez
    _js = open(_os.path.join(r.APP_DIR, "arayuz", "kopru.js"), encoding="utf-8").read()
    _js = _js[_js.index("function pencereAc"):_js.index("function bilgi")] + """
const olan = [], ana = { click: () => olan.push("kaydet") };
const el = (ad) => ({ ad, on: {}, append() {}, addEventListener(k, f) { this.on[k] = f; }, showModal() {}, querySelectorAll: () => dugmeler });
const document = { body: el("body") };
let dugmeler = [{ click: () => olan.push("uygula") }, ana];
const d = pencereAc("x").d;
const bas = (tur, ek) => { olan.length = 0; d.on.keydown({ key: "Enter", target: { matches: (s) => s === tur, blur: () => olan.push("blur"), focus: () => olan.push("focus") }, preventDefault: () => olan.push("dur"), ...ek }); return olan.join(); };
const esit = (a, b) => { if (a !== b) throw new Error(a + " != " + b); };
esit(bas("input"), "dur,blur,focus,kaydet");
esit(bas("textarea") + bas("button") + bas("input", { key: "a" }) + bas("input", { repeat: true }), "");
dugmeler = []; esit(bas("input"), "");
"""
    _n = subprocess.run(["node", "-"], input=_js, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
    # renk seçiciye yazılan hex kodu: "#" isteğe bağlı, üç haneli olur; yarım kod renk sayılmaz
    _js = open(_os.path.join(r.APP_DIR, "arayuz", "gorunum.js"), encoding="utf-8").read()
    _js = _js[_js.index("function hexOku"):] + """
const esit = (a, b) => { if (String(a) !== String(b)) throw new Error(a + " != " + b); };
esit(hexOku("#0e1014"), "#0e1014"); esit(hexOku(" 0E1014 "), "#0e1014"); esit(hexOku("f80"), "#ff8800"); esit(hexOku("#0e101480"), "#0e101480"); esit(hexOku("f808"), "#ff880088");
for (const y of ["", "#", "#0e", "#0e101", "#0e10141", "zzzzzz"]) esit(hexOku(y), null);
// ışıkta görünürlük parlaklıktır
esit(isikRengi("#0000ff"), "#0000ff"); esit(isikRengi("#0000ff80"), "#000080"); esit(isikRengi("#ffffff00"), "#000000"); esit(isikRengi(null), null);
"""
    _n = subprocess.run(["node", "-"], input=_js, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
# Windows anahtarları: bağlantıyı koparabilen (Wi-Fi kapat, uçak modu aç) yanıttan sonra yapılır; fare izni ister
from studio import anahtarlar as _an
_ay, _du, _yapilan = _an.ayarla, _an.durum, []
_an.ayarla, _an.durum = lambda ad, acik: _yapilan.append((ad, acik)), lambda: {"bluetooth": True, "rahatsiz": False, "ucak": False, "wifi": True}
assert k.tel_anahtar("rahatsiz", True) and k.tel_anahtar("wifi", True) and _yapilan == [("rahatsiz", True), ("wifi", True)]
assert k.tel_anahtar("wifi", False)["wifi"] is False and k.tel_anahtar("ucak", True)["ucak"] is True and len(_yapilan) == 2
_son = _t.time() + 5
while len(_yapilan) < 4 and _t.time() < _son: _t.sleep(.05)
assert sorted(_yapilan[2:]) == [("ucak", True), ("wifi", False)]
try: k.tel_anahtar("yok", True); assert False
except ValueError: pass
k.ayar("phone_mouse", False)
for _f in (k.tel_anahtarlar, lambda: k.tel_anahtar("wifi", True)):
    try: _f(); assert False
    except PermissionError: assert len(_yapilan) == 4
k.ayar("phone_mouse", True); _an.ayarla, _an.durum = _ay, _du
assert [t and t["d"] for t in k.deste_kaydet({"tuslar": [{"is": "anahtar", "d": d} for d in (*_an.ADLAR, "yok")]})["tuslar"]] == [*_an.ADLAR]
# klavye kısayolu ve makro: bozuk kısayol düzene girmez; ikisi de fare iznini ister
v = k.deste_kaydet({"tuslar": [{"is": "tus", "d": d} for d in ("sc:1D+sc:32", "mouse:left", "sc:1D+çöp", "+".join(["sc:1E"] * 6), "")] + [{"is": "makro", "d": "m"}]})
assert [t and t["d"] for t in v["tuslar"]] == ["sc:1D+sc:32", None, None, None, None, "m"], v
from studio import izin_ekrani as izin_e
_ts, r.KEYS.send = r.KEYS.send, lambda *a: _gy.append(a)
app.s["keys"] = r.KEYS.configure({"macros": [{"name": "m", "mode": "once", "steps": [{"k": "sc:1E", "d": True}, {"k": "sc:1E", "d": False}]}]})
k.ayar("phone_mouse", False); _gy.clear()
for _f in (k.tel_tuslar, lambda: k.tel_kisayol("sc:1D+sc:32"), lambda: k.tel_makro("m")):
    try: _f(); assert False
    except PermissionError: assert not _gy
k.ayar("phone_mouse", True); v = k.tel_tuslar()
assert v["makrolar"] == ["m"] and v["calisan"] == [] and ["sc:1C", "Enter"] in v["tuslar"] and r.combo_codes("+".join(x for x, _ in v["tuslar"][:5])) and len({x for x, _ in v["tuslar"]}) == len(v["tuslar"])
k.tel_kisayol("sc:1D+sc:32"); assert _gy == [("sc:1D", True), ("sc:32", True), ("sc:32", False), ("sc:1D", False)], _gy
_gy.clear(); assert k.tel_makro("m") is True; assert k.tel_tuslar()["calisan"] == []; _t.sleep(.2); assert _gy == [("sc:1E", True), ("sc:1E", False)], _gy
r.KEYS.configure({"macros": [{"name": "t", "mode": "hold", "steps": [{"k": "sc:1E", "d": True, "w": 9}]}]})
assert k.tel_makro("t") and k.tel_tuslar()["calisan"] == ["t"] and k.tel_makro("t") is False
# izin kapanınca, telefon unutulunca ve kumanda kapanınca çalışan makro durur, basılı tuş kalmaz
for _f in (lambda: k.ayar("phone_mouse", False), lambda: k.telefon_unut("yok"), lambda: k.telefon_ac(False)):
    k.ayar("phone_mouse", True); _t.sleep(.1); _gy.clear(); assert k.tel_makro("t"); _t.sleep(.05); _f(); _t.sleep(.1)
    assert not r.KEYS.playing and _gy[-1] == ("sc:1E", False), _gy
k.telefon_ac(True); k.ayar("phone_mouse", True); assert k.tel_makro("t")
_iz, izin_e.acik = izin_e.acik, lambda: True                 # yönetici sorusu açıkken makro başlatılamaz ama durdurulur
assert k.tel_makro("t") is False; _t.sleep(.1)
for _f in (lambda: k.tel_makro("t"), lambda: k.tel_kisayol("sc:1D")):
    try: _f(); assert False
    except PermissionError: pass
izin_e.acik = _iz
k.deste_sema_kaydet("M", False, {"tuslar": [{"is": "makro", "d": "t", "ad": "t"}]})
k.deste_kaydet({"tuslar": [{"is": "makro", "d": "t", "ad": "t"}, {"is": "makro", "d": "t", "ad": "Zıpla"}, {"is": "kip", "d": "t", "ad": "t"}]})
k.tuslar_kaydet({"makrolar": [{"name": "u", "mode": "hold", "steps": []}], "makro_ad": ["t", "u"]})      # makronun adı değişti: tuşu da izler
assert next(x for x in k.deste_semalar() if x["ad"] == "M")["tuslar"][0]["d"] == "u"      # kayıtlı düzendeki tuş da izler
assert [(t["d"], t["ad"]) for t in k.deste()["tuslar"]] == [("u", "u"), ("u", "Zıpla"), ("t", "t")]
for _f in (lambda: k.tel_kisayol("mouse:left"), lambda: k.tel_makro("yok")):
    try: _f(); assert False
    except ValueError: pass
_ac2, k._acik = k._acik, lambda o: o != "tuslar"      # "Tuş atamaları" özelliği kapalı: makro yok, kısayol çalışır
assert k.tel_tuslar()["makrolar"] is None and k.tel_kisayol("sc:1D")
try: k.tel_makro("m"); assert False
except PermissionError: pass
k._acik, r.KEYS.send = _ac2, _ts; k.deste_kaydet(None)
from studio import deste as _de
assert _de.temizle(r.DEFAULTS["deste"], lambda ac: False) == r.DEFAULTS["deste"]       # hazır düzen kendi denetiminden geçer
# varsayılan tarayıcıyı Windows söyler (UserChoice kaydı eski kalabiliyor); dosyası yoksa ""
_sh = _ek.ctypes.windll.shlwapi; _asil = _sh.AssocQueryStringW
for _yol, _bek in ((sys.executable, sys.executable), ("C:\\yok\\firefox.exe", "")):
    _sh.AssocQueryStringW = lambda bayrak, tur, ad, eylem, b, n: setattr(b, "value", _yol) or 0
    assert _ek.tarayici() == _bek
_sh.AssocQueryStringW = _asil
# açılışta beliren pencere bulunur ve yerleşir; açılış resmi kapanırsa asıl pencere beklenir; aynı şey yeniden açılınca pencere geri gelir
class _W:
    acik, on = {1}, 1
    IsWindow = IsWindowVisible = lambda s, h: h in s.acik
    GetForegroundWindow = lambda s: s.on
_w, _yr = _W(), []
_es2 = {n: getattr(_ek, n) for n in ("U", "_metin", "_asil_pencere", "_surec", "yerlestir", "baslat", "YERLESME_SN")}
_pe, _fr._pencereler = _fr._pencereler, lambda: sorted(_w.acik); _fr.imlec_goturu = lambda i: None
_ek.U, _ek._asil_pencere, _ek._surec, _ek.YERLESME_SN = _w, lambda h: h in _w.acik, lambda h: 7, 2
_ek.yerlestir = lambda h, e, site: _yr.append((h, e))
def _bas(ac):
    _w.acik.add(2)
    def splash(): _t.sleep(1.2); _w.acik.discard(2); _w.acik.add(3)
    __import__("threading").Thread(target=splash, daemon=True).start()
_ek.baslat = _bas; _e = _ek.Ekranda()
assert _e.ac("Oyun!App", 0, 3) and _yr == [(2, 0)]; _t.sleep(2); assert _yr == [(2, 0), (3, 0)], _yr
_ek.baslat = lambda ac: 1 / 0; assert _e.ac("Oyun!App", 1, 3) and _yr[-1][0] == 3
# yeni YouTube araması, sayfası hâlâ yüklenen (başlığı adres olan) önceki pencereyi de kapatır; başka sayfaya geçilmişse dokunmaz
_yt, _kp = "https://www.youtube.com/results?search_query=", []; _w.PostMessageW, _w.GetWindowTextW = lambda h, *a: _kp.append(h), None
for _b, _son in (("youtube.com/results?search_query=a - Edge", [3]), ("a - YouTube - Edge", [3]), ("Banka - Edge", [])):
    _kp.clear(); _ek._metin = lambda f, h: _b; _e._acik = {_yt + "a": (3, 7)}; _e.ac(_yt + "b", 0, .5); assert _kp == _son, (_b, _kp)
for _n, _v in _es2.items(): setattr(_ek, _n, _v)
_fr._pencereler = _pe
# yönetici izni ekranı: ayar kapalıyken telefona söylenir, açıkken olaylar yardımcıya gider; kilit ekranı izin ekranı sayılmaz
from studio import izin_ekrani as _ie
_ms, _sr, _yg = _ie._masaustu, _ie._surecler, []; k._izin_ekrani.yolla = _yg.append; _gy.clear()
for _m, _p, _bek in (("Default", {"consent.exe"}, False), ("", {"consent.exe"}, True), ("Winlogon", {"consent.exe", "logonui.exe"}, False), ("", {"logonui.exe"}, False)):
    _ie._masaustu, _ie._surecler, _ie._son = lambda: _m, lambda: _p, (0, False); assert _ie.acik() is _bek, (_m, _p)
_ie._masaustu, _ie._surecler, _ie._son = lambda: "", lambda: {"consent.exe"}, (0, False)
try: k.girdi([["g", 1, 1]]); assert False
except PermissionError: assert not _yg and not _gy and k.telefon()["uac"] is False
k.ayar("phone_uac", True); assert k.girdi([["g", 1, 1]]) and _yg == [[["g", 1, 1]]] and not _gy and k.telefon()["uac"]
k.ayar("phone_uac", False); _ie._masaustu, _ie._surecler = _ms, _sr
# kanal: SYSTEM olmayan bağlanamaz; bağlanan olayları sırayla alır, kanal kapanınca basılı düğmeyi bırakıp biter
import _winapi as _wa
_h = _ie._kanal_ac(r"\\.\pipe\rgb-test-" + _os.urandom(8).hex()); _wa.CloseHandle(_h)
_ad = r"\\.\pipe\rgb-test-" + _os.urandom(8).hex(); _h = _ie._kanal_ac(_ad)
try: open(_ad, "rb"); assert False
except PermissionError: _wa.CloseHandle(_h)
_kim, _ie.KIMLER = _ie.KIMLER, "D:P(A;;GA;;;WD)"; _h = _ie._kanal_ac(_ad); _ie.KIMLER = _kim
_ov, _al = _wa.ConnectNamedPipe(_h, overlapped=True), []
_dn = _th.Thread(target=_ie.dinle, args=(_ad, _ty.SimpleNamespace(isle=_al.append, birak=lambda: _al.append("bırak")))); _dn.start(); _ie._bekle(_ov, 5)
_izn = _ie.IzinEkrani(); _izn._kanal = _h; _izn.yolla([["y", "ığ"]]); _izn.yolla([["g", 1, 2]]); _izn._kapat(); _dn.join(5)
assert _al == [[["y", "ığ"]], [["g", 1, 2]], "bırak"], _al
k.ayar("phone_mouse", False); _fr.send_key, _fr.fare_yolla, _fr.yazi_yolla, _fr.imlec_goturu, _fr.BIRAK_SN = _es
js = r.olay_js("telefon", False)
assert "guc" in js and "yenile" in js
# ev dışından (13.23): not bir kez üretilir, telefon onu durum()'dan öğrenir; kumanda kapanınca tünel de kapanır
from studio import telefon as _tl
class _T:
    adres, durum = "", "Bağlanıyor…"
    def __init__(self, port, notu): self.notu = notu
    def kapat(self): cagri.append("tunel")
_tl.Tunel, _T0 = _T, _tl.Tunel
assert k.telefon()["uzak"] is False and k.durum()["uzak"] is None
d = k.telefon_uzak(True); json.dumps(d); _n = app.s["phone_note"]
assert d["uzak"] and d["uzak_durum"] == "Bağlanıyor…" and not d["uzak_hazir"] and k._telefon.tunel.notu == _n == k.durum()["uzak"]
assert "hazır değil" in k.telefon_kod(True)["hata"]
k._telefon.tunel.adres = "https://dort-kelimelik-tunel-adresi.trycloudflare.com"; _u = k.telefon_kod(True); assert len(_u["kod"]) == 16 and _u["sure"] == 600 and len(_u["qr"]) == 37
k.telefon_uzak(False); assert cagri[-1] == "tunel" and k._telefon.tunel is None and k.durum()["uzak"] is None
k.telefon_uzak(True); assert app.s["phone_note"] == _n
d = k.telefon_ac(False); assert cagri[-2] == "tunel"; _tl.Tunel = _T0; app.s["phone_tunnel"] = False
assert d["acik"] is False and cagri[-1] is False and k._telefon.acik is False and app.s["phone_remote"] is False
r.guvenlik_duvari = lambda ac: False                                # kural eklenemedi: sunucu açık, hata yazılı
d = k.telefon_ac(True)
assert d["acik"] is True and "Güvenlik duvarı" in d["hata"] and app.s["phone_remote"] is True
k.telefon_ac(False)

# --- 5) arka plan olayları sayfaya JS çağrısı olarak gider
assert r.olay_js("audio", None) == 'olay("ses", null)'
assert r.olay_js("bilinmeyen", 1) is None
js = r.olay_js("status", ('a"b</script>', "ok"))
assert js.startswith('olay("durum", ') and json.loads(js[len('olay("durum", '):-1]) == {"metin": 'a"b</script>', "durum": "ok"}
# geçici ileti asıl durumun yerine yazılmaz: sayfa süre dolunca ona döner (şema yüklendi yazısı takılı kalıyordu)
app._status_now = ("Bağlı  ·  5 cihaz", "ok"); app.uiq.queue.clear(); app._store_preset("Gece"); app._load_preset("Gece")
_b = [x for x in app.uiq.queue if x[0] in ("status", "bildiri")]; assert _b == [("bildiri", ("'Gece' şeması yüklendi", "ok", 6))] and k.durum()["durum"][0] == "Bağlı  ·  5 cihaz"
assert json.loads(r.olay_js(*_b[0])[len('olay("bildiri", '):-1]) == {"metin": "'Gece' şeması yüklendi", "durum": "ok", "sn": 6} and '"sn": 15' in r.olay_js("update_failed", "ağ yok")
app.layout_presets.pop()
if shutil.which("node"):
    _js = open(_os.path.join(r.UI_DIR, "kopru.js"), encoding="utf-8").read()
    _js = "const gir = () => {}, document = { getElementById() {} }; let yazan, kur = null; const setTimeout = (f) => (kur = f, 1), clearTimeout = () => { kur = null; };\n" + _js[_js.index("let asilDurum"):_js.index("function durumCiz")] + """
const durumCiz = (m) => { yazan = m; }, esit = (a) => { if (yazan !== a) throw new Error(yazan + " != " + a); };
bildir("şema", "ok", 6); durumYaz("Bağlı 5", "ok"); esit("Bağlı 5");
bildir("şema", "ok", 6); esit("şema"); kur(); esit("Bağlı 5");
bildir("şema", "ok", 6); durumYaz("koptu", "bad"); esit("koptu"); if (kur) throw new Error("zamanlayıcı kaldı");      // arada gelen kalıcı durum örtülmez
bildir("iniyor", "ok", 0); if (kur) throw new Error("süren iş kendiliğinden silinmez"); bildir("yapılamadı", "warn", 15); kur(); esit("koptu");
"""
    _n = subprocess.run(["node", "-"], input=_js, capture_output=True, text=True, encoding="utf-8"); assert _n.returncode == 0, _n.stderr
assert r.olay_js("update_found", ("12.99", "url", "notlar")) is None      # run() içinde işlenir (sürüm notu penceresi)
assert json.loads(r.olay_js("whats_new", ("13.0", "- a"))[len('olay("surum_notu", '):-1]) == {"surum": "13.0", "notlar": "- a", "yeni": False}
# olay döngüsünün bir turu sahte pencereyle: gizliyken gelen olay birikir (türün sonuncusu), gösterilince sırayla gider; gizli sayfa bir kez uyutulur
from studio import pencere as _p
_p.animasyon_acik = lambda: True      # GitHub'ın Windows'unda animasyon efektleri kapalı
_js, _uyku = [], []
_w = _ty.SimpleNamespace(evaluate_js=_js.append, show=lambda: None, restore=lambda: None, hide=lambda: None)
_api = _ty.SimpleNamespace(_loaded=True, _sahne_acik=False, _telefon=None)
app.uiq.queue.clear(); _pen = _p.Pencere(app, _api, _w); _pen._sayfa_gorunsun = lambda acik: None; _saydam = []; _pen._saydam = _saydam.append; _pen._solma = lambda sn, gidis: None
_pen.uyut = lambda: (_uyku.append(1), setattr(_pen, "gizlendi", None))
def _tur(*olaylar):
    for o in olaylar: app.uiq.put(o); _pen.adim()
_tur(("status", ("görünürken", "ok"))); assert len(_js) == 1 and "görünürken" in _js[0]; _js.clear()
_pen.gizle(); _tur(("status", ("bir", "ok")), ("error", "iki"), ("status", ("üç", "ok"))); assert not _js and not _uyku
_pen.gizlendi -= _p.UYKU + 1; _tur(("colors", None), ("colors", None)); assert _uyku == [1] and not _js
_tur(("tray", "page:ses")); assert "acilisOynat(.5)" in _js.pop(0) and _js[0].count("window.olay&&") == 3 and "bir" not in _js[0] and _js[0].index("iki") < _js[0].index("üç") < _js[0].index("yenile") and _js[1:] == ['sayfaAc("ses")'], _js
# canlı kare: aynısı yeniden yollanmaz; sahne değiştiyse sayfa alana kadar, sayfa yenilenince ve pencere dönünce mutlaka yollanır; olay kare beklenirken gecikmez
_kare, _hata = {"k": {"a": "ff0000"}, "y": False}, []
def _yolla(js):
    if _hata: raise RuntimeError("ulaşmadı")
    _js.append(js)
_w.evaluate_js = _yolla; _api._kare = lambda: dict(_kare); _api._son_kare = None; _api._sahne_acik = True; _js.clear()
def _kareler(n=3):
    _js.clear()
    for _ in range(n): _pen.son_kare = 0.0; _pen.adim()
    return len(_js)
assert _kareler() == 1 and _kareler() == 0
_kare["k"] = {"a": "00ff00"}; assert _kareler() == 1 and _kareler() == 0
_kare["y"] = True; assert _kareler() == 3; _kare["y"] = False; assert _kareler() == 1
r.Kopru.sahne_ac(_api, True); assert _kareler() == 1
_pen.gizle(); assert _kareler(1) == 0; _pen.goster(); assert _kareler() == 1
_kare["k"] = {}; _hata.append(1); _kareler(1); _hata.clear(); assert _kareler() == 1
# kapanış animasyonu: çarpı hemen döner, pencere süre dolunca gizlenir; arada açılırsa gizlenmez; sayfa takılsa da kapanır; Windows kapanırken, kapalıyken ve program kendi kapanırken beklenmez
del _pen._solma; _gizli = []; _pen.gizle = lambda: (_gizli.append(1), setattr(_pen, "gorunur", False)); _asil = app._theme_colors, app.tray, app.running, app._quit, _p.animasyon_acik, _p.relaunch
_ms = [300, "tv"]; app._theme_colors = lambda ad: {**_mor, "anim": {y: {"h": _ms[1], "ms": _ms[0]} for y in ("acilis", "kapanis")}}
app.tray = _ty.SimpleNamespace(notify=lambda *a: None); _pen.gorunur = True; _dur = _th.Event(); _w.evaluate_js = lambda js: _dur.wait(5)
_api._sahne_acik = False; _bek = lambda f, sn: any(f() or _t.sleep(.01) for _ in range(int(sn * 80)))
_say = lambda f: (_t0 := _t.perf_counter(), f(), _t.perf_counter() - _t0)[2]
_saydam.clear(); assert _say(lambda: (_pen.on_closing(), _pen.on_closing())) < .15 and not _gizli and _bek(lambda: _gizli == [1], 2) and _saydam[0] == 1 and _saydam[-1] == 0 and not _pen.gidiyor, _saydam
_w.evaluate_js = _js.append; _gizli.clear(); _js.clear(); _pen.goster(); assert "acilisOynat(.5)" in _js[-1] and _bek(lambda: _saydam[-1] == 1, 2)
_pen.on_closing(); _t.sleep(.1); _pen.goster(); _t.sleep(.45); assert not _gizli and _saydam[-1] == 1 and not _pen.gidiyor
_js.clear(); _pen.goster(); assert "perdeKaldir" in _js[-1]             # zaten açık pencere: animasyon yok
_ms[1] = "yok"; _pen.on_closing(); assert _bek(lambda: _gizli == [1], .25); _pen.gorunur = True; _ms[1] = "tv"
_pen.on_closing(); _e = _ty.SimpleNamespace(CloseReason="WindowsShutDown", Cancel=True); _pen._form_kapaniyor(None, _e); _t.sleep(.4); assert not _e.Cancel and _gizli == [1]; _pen.windows_kapaniyor = False
_yok = []; _w.destroy = lambda: _yok.append(1); app._quit = lambda: None; _p.relaunch = lambda a: None; _api.duvar = _ty.SimpleNamespace(_kirli=False)
for _a, _sn in (("quit", 0), ("restart", 0), ("quit?", .3)):
    _pen.gorunur, _pen.kapaniyor, _pen.gidiyor = True, False, False
    x = _say(lambda: _pen._tepsi(_a)); assert _sn <= x < _sn + .25, (_a, x)
assert _yok == [1, 1, 1] and _pen.on_closing() is True
_pen.kapaniyor = _pen.gidiyor = False; _pen.gorunur = True; app._theme_colors, app.tray, app.running, app._quit, _p.animasyon_acik, _p.relaunch = _asil; _w.evaluate_js = _yolla; _api._sahne_acik = True; _kareler()
_js.clear(); _pen.son_kare = _t.perf_counter() + 5; _th.Timer(0.05, app.uiq.put, [("colors", None)]).start(); _t0 = _t.perf_counter(); _pen.adim(); assert len(_js) == 1 and _t.perf_counter() - _t0 < 2

# --- 6) açılış: pywebview eksikse (güncelleme zip'i paket kurmaz) sorup kurar, pencere açılamazsa nedenini gösterir
acilan, sorulan, kurulan = [], [], []
r.relaunch = lambda extra=(): acilan.append(list(extra))
r.pip_install = lambda p: (kurulan.append(p), (pip_ok, "ağ yok"))[1]
r._kutu = lambda tur, yazi: sorulan.append(yazi) or cevap
r.App._start_background = lambda self: None
r.missing_packages = lambda: ["pywebview"]
for cevap, pip_ok, yeniden in ((False, True, 0), (True, False, 0), (True, True, 1)):
    acilan.clear(); kurulan.clear(); holder = {}; r._run(holder)
    assert "app" not in holder and len(kurulan) == int(cevap) and acilan == [["--restarted"]] * yeniden, (cevap, pip_ok, acilan)
assert any("ağ yok" in y for y in sorulan)
r.missing_packages = lambda: []; acilan.clear(); sorulan.clear()
def _bozuk(app): raise RuntimeError("pencere yok")
r.run = _bozuk
holder = {}; r._run(holder)
assert holder["app"].running is False and not acilan and "WebView2" in sorulan[0] and "pencere yok" in sorulan[0]
assert any("pencere yok" in open(_os.path.join(r.LOG_DIR, f), encoding="utf-8").read() for f in _os.listdir(r.LOG_DIR))

print("ARAYÜZ TESTİ OK")
