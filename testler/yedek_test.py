"""Ayar yedeği (yedek.py ve Kopru.yedekle / yedek_sec / yedek_geri): tur, gizli kayıtlar, bozuk ve kötü niyetli dosya, başka bilgisayar."""
import copy, json, os, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sahte
r, app, srv = sahte.kur("yedek")
from studio import kopru as km, yazitipi, yedek
from studio.ayarlar import DEFAULTS, animasyon_dosyasi, load_settings
D = tempfile.mkdtemp(prefix="rgb_yedek_test_")
yazitipi.KLASOR = os.path.join(D, "fontlar")
km.gorev_cubugu.baslat = lambda *a: None
k = km.Kopru(app); s = app.s
basladi = []; km.relaunch = lambda *a: basladi.append(1); k._cik = lambda: None
dosya = os.path.join(D, "yedek.zip"); k._dosya = lambda **kw: dosya
def oku(yol):
    with open(yol, "rb") as f: return f.read()
def koy(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "wb") as f: f.write(veri)
def json_(v): return json.loads(json.dumps(v))

# her ayar ya yedeğe girer ya girmez: yeni ayar eklenince karar verilsin
eksik = set(DEFAULTS) - set(yedek.DOGRULA) - yedek.GIRMEZ; assert not eksik, f"yedek.py BOLUMLER ya da GIRMEZ'e yaz: {eksik}"
assert not set(yedek.DOGRULA) & yedek.GIRMEZ and set(app.FIELDS) <= set(yedek.DOGRULA)
assert yedek.temizle(DEFAULTS)[1] == []

# ---- her bölümden ayar + gizli kayıtlar ----
GIZLI = {"phone_tokens": [{"ad": "Telefonum", "ozet": "GIZLI-ozet"}], "phone_note": {"konu": "GIZLI-konu", "anahtar": "GIZLI-anahtar"},
         "phone_host": "GIZLI-adres", "license_key": "GIZLI-destek", "phone_remote": False, "phone_tunnel": True, "phone_mouse": True,
         "oyun_isik": {"acik": False, "anahtar": "GIZLIoyun"}}
s.update(copy.deepcopy(GIZLI))
zid = next(iter(app.layout)); YOK = "Başka Kasa @HID9|D_LED9"       # bu bilgisayarda olmayan cihaz
app.layout[zid].update(x=321.0, custom_pos=[[0.1, 0.2]], sekil={"tur": "kare", "en": 100, "boy": 100, "yon": 180})
app.layout[YOK] = {"x": 5.0, "y": 6.0, "w": 70.0, "h": 80.0, "vertical": True, "rev": False}
app.zone_cfg[YOK] = {"bright": 40, "fan": k._halka({"on": True, "count": 2}, 16)}; app.color_order[YOK] = "GRB"
app._make_group("Masa", [zid, YOK]); app._store_preset("Gece")
mod = app._add_custom_mode("Benim", r.ALL_EFFECTS[0].name)
app.zone_modes[YOK] = "c:" + mod["id"]; app.zone_bright[YOK] = 55
app.user_themes.append({"name": "Temam", "colors": r.theme_full({"accent": "#123456"})}); s["theme"] = "Temam"
app.hotkeys = [{"keys": ["ctrl", "m"], "action": "mode"}]
s["keys"] = r.KEYS.configure({"on": True, "macros": [{"name": "Selam", "mode": "once", "steps": [{"k": "sc:1E", "d": True, "w": 5}, {"k": "sc:1E", "d": False}]}],
    "profiles": [{"name": "Varsayılan", "map": {"sc:3B": {"t": "macro", "m": "Selam"}, "sc:3C": {"t": "run", "p": r"C:\Oyun\oyun.exe"}}}]})
s["fan_cfg"] = {"Olmayan fan": {"mode": "Özel eğri", "pct": 50, "preset": "Dengeli", "source": "CPU", "points": [[30, 600], [80, 2000]]}}
s["audio_order"] = ["{yok-ses-cihazi}"]; s["eq"]["cihaz"] = {"{yok-ses-cihazi}": [1] * 19}
s["deste"] = {**s["deste"], "titre": False}; s["oyun_tepki"] = {"can": False, "bomba": True, "oldurme": True, "olum": True, "raunt": True, "haric": {"can": [YOK]}}; s["mod_renk"] = {"isi": "#00ff00"}
assert yedek.temizle({"oyun_tepki": {"haric": [YOK]}})[0]["oyun_tepki"]["haric"] == [YOK]      # 14.127'ye kadarki yedek
s["phone_programs"] = [{"ad": "Oyun", "ac": r"dosya:C:\Oyun\oyun.exe"}]
FONT = b"\x00\x01\x00\x00" + b"yazi tipi" * 50; KARELER = bytes(range(256)) * 81        # 81 * 256 = 32 kare
koy(os.path.join(yazitipi.KLASOR, "Benim Yazı.ttf"), FONT); koy(animasyon_dosyasi(), KARELER)
ozel = {z: dict(b) for z, b in app.layout.items()}
k._kipler.kaydet({"ad": "Gece modu", "isik": "sema:Gece", "duvar": ["#00000080", None], "ac": [{"ad": "Site", "ac": "https://ornek.com/", "ekran": 1}], "parlak": {"SAM1#a": 35},
                  "oto": {"exe": ["oyun.exe"], "bas": "23:00", "bit": "07:00"}})
s["deste_semalar"] = []; k._sema_yaz("Düzen", True, s["deste"])
# programın kendi yazdığı kayıtların hiçbir alanı yedekte kaybolmaz: kayda yeni alan eklenince doğrulayıcısına da eklenmeli
app._collect_settings(); temiz = json_(yedek.temizle(s)[0])
for a_ in temiz: assert temiz[a_] == json_(s[a_]), f"yedek.py doğrulayıcısı '{a_}' ayarını değiştiriyor: {json_(s[a_])} -> {temiz[a_]}"

# ---- yedekle: gizli kayıt dosyanın hiçbir yerinde yok ----
v = k.yedekle(); assert v == {"yol": dosya, "bozuk": []}, v
with zipfile.ZipFile(dosya) as z:
    assert sorted(z.namelist()) == ["animasyon.bin", "fontlar/Benim Yazı.ttf", "yedek.json"]
    ham = z.read("yedek.json"); assert not any(b"GIZLI" in z.read(a) for a in z.namelist())
veri = json.loads(ham); assert not set(veri["ayarlar"]) & yedek.GIRMEZ and b"Telefonum" not in ham
app._collect_settings(); ILK = json_(yedek.temizle(s)[0])
assert k.yedek_sec()["degisen"] == []                                        # aynı ayarlar: değişecek bir şey yok

# ---- geri yükle: değişenler söylenir, önce kendiliğinden yedek alınır, gizliler ve izinler yerinde kalır ----
app.layout = {zid: {**ozel[zid], "x": 1.0}}; app.layout_presets = []; app.custom_modes = []; app.zone_modes = {}; app.mode_key = "b:" + r.ALL_EFFECTS[0].name
app.user_themes = []; s["theme"] = "Mor"; s["keys"] = r.KEYS.configure({}); s["fan_cfg"] = {}; s["phone_programs"] = []; s["oyun_tepki"] = {}
s["kip_onceki"] = {"parlaklik": 7, "zone_bright": {}}; os.remove(os.path.join(yazitipi.KLASOR, "Benim Yazı.ttf")); koy(animasyon_dosyasi(), b"")
s["phone_note"]["konu"] = "GIZLI-yeni"; s["host"] = "10.0.0.9"
app._save_now(); once = oku(r.SETTINGS_FILE)
v = k.yedek_sec()
for b in ("Işık yerleşimi ve cihazlar", "Işık şemaları", "Kendi ışık modların", "Temalar ve görünüm", "Tuş atamaları, makrolar ve fare DPI", "Fanlar",
          "Telefon ızgarası ve kısayolları", "Eklediğin yazı tipleri", "Işıklardaki GIF / video"): assert b in v["degisen"], (b, v)
assert "Ses çıkışı ve ekolayzır" not in v["degisen"] and v["yeni_acilacak"] == [r"C:\Oyun\oyun.exe", r"dosya:C:\Oyun\oyun.exe"], v
assert oku(r.SETTINGS_FILE) == once and not basladi and not os.path.exists(yedek.oto_klasor())      # onaydan önce hiçbir şey yazılmaz

gercek = yedek.ayarlar.save_settings; yedek.ayarlar.save_settings = lambda s: False      # disk dolu: ayarlar kalır, program kapanmaz
v = k.yedek_geri(); assert "hata" in v and not basladi and not app._settings_reset and oku(r.SETTINGS_FILE) == once
yedek.ayarlar.save_settings = gercek; assert "hata" in k.yedek_geri()         # yeniden seçilmeden uygulanmaz
k.yedek_sec(); assert k.yedek_geri() is None and basladi
assert app._settings_reset and not app._autosave()                            # kapanırken eski ayarlar yeniden yazılmaz
yeni = load_settings(); assert json_(yedek.temizle(yeni)[0]) == ILK
assert yeni["oyun_isik"] == GIZLI["oyun_isik"] and yeni["oyun_tepki"]["can"] is False
assert yeni["phone_tokens"] == GIZLI["phone_tokens"] and yeni["phone_note"]["konu"] == "GIZLI-yeni" and yeni["license_key"] == "GIZLI-destek" and yeni["host"] == "10.0.0.9"
assert yeni["kip_onceki"] is None and yeni["layout"][zid]["x"] == 321.0
assert oku(os.path.join(yazitipi.KLASOR, "Benim Yazı.ttf")) == FONT and oku(animasyon_dosyasi()) == KARELER
oto = sorted(os.listdir(yedek.oto_klasor())); eski = yedek.oku(os.path.join(yedek.oto_klasor(), oto[-1]))
assert eski.ayarlar["layout"][zid]["x"] == 1.0 and eski.ayarlar["layout_presets"] == [] and eski.ayarlar["theme"] == "Mor"
for i in range(7): koy(os.path.join(yedek.oto_klasor(), f"geri-yuklemeden-once-2020-01-0{i + 1}-000000.zip"), b"x")
koy(os.path.join(yedek.oto_klasor(), "benim.zip"), b"x"); yedek.oto_yaz(s)
kalan = os.listdir(yedek.oto_klasor()); assert len(kalan) == yedek.OTO_TUT + 1 and "benim.zip" in kalan

# ---- başka bilgisayarın cihazları: program o ayarlarla açılır, motor hatasız döner ----
app2 = r.App(); app2._start_background()
assert sahte.bekle(app2, lambda: app2.zone_info and app2.scene_ui) and app2.layout[YOK]["w"] == 70.0 and app2.zone_modes[YOK] == "c:" + mod["id"]
k2 = km.Kopru(app2); k2.isiklar(); k2.fan(); k2.temalar(); assert not sahte.hatalar, sahte.hatalar
yedek.uygula(app2.s, yedek.oku(os.path.join(yedek.oto_klasor(), max(d for d in kalan if d.startswith("geri")))))      # eski hâline de dönülür
app2._settings_reset = True; app2._quit()

# ---- bozuk, kötü niyetli ve yeni sürümden gelen dosya: reddedilir, ayara ve diske dokunulmaz ----
app._settings_reset = False; app._save_now(); once, agac = oku(r.SETTINGS_FILE), sorted(os.walk(D))
saglam = oku(dosya)
def dene(ad, yaz, bekle="bozuk"):
    yaz(); v = k.yedek_sec(); assert set(v) == {"hata"} and bekle in v["hata"], (ad, v)
    assert "hata" in k.yedek_geri(), ad
    assert oku(r.SETTINGS_FILE) == once and sorted(os.walk(D)) == agac and not os.path.exists(os.path.join(D, "..", "kacak.ttf")), ad
def zipla(ogeler):
    def f():
        with zipfile.ZipFile(dosya, "w", zipfile.ZIP_DEFLATED) as z:
            for a, b in ogeler: z.writestr(a, b)
    return f
def ayarla(**kw): return zipla([("yedek.json", json.dumps({**veri, "ayarlar": {**veri["ayarlar"], **kw}}))])
def baslik(**kw): return zipla([("yedek.json", json.dumps({**veri, **kw}))])
dene("boş", lambda: koy(dosya, b"")); dene("zip değil", lambda: koy(dosya, b"merhaba" * 99)); dene("yarım", lambda: koy(dosya, saglam[:len(saglam) // 2]))
i = saglam.index(b"yedek.json") + 200
dene("bir baytı değişmiş", lambda: koy(dosya, saglam[:i] + bytes([saglam[i] ^ 255]) + saglam[i + 1:]))
dene("json yok", zipla([("baska.txt", "x")])); dene("json bozuk", zipla([("yedek.json", ham[:-9])])); dene("başka json", zipla([("yedek.json", "[]")]))
dene("çok derin", zipla([("yedek.json", "[" * 200000)])); dene("ayar yok", baslik(ayarlar={})); dene("tür başka", baslik(tur="x"))
dene("yeni sürüm", baslik(surum="999.1"), "daha yeni bir sürümden"); dene("yeni biçim", baslik(bicim=2), "daha yeni bir sürümden"); dene("sürüm yazısı", baslik(surum="abc"))
for a in ("../kacak.ttf", "fontlar/../../kacak.ttf", "fontlar\\..\\..\\kacak.ttf", "/kacak.ttf", "C:/kacak.ttf", "fontlar/C:kacak.ttf", "fontlar/alt/kacak.ttf",
          "fontlar/con.ttf", "fontlar/kacak.exe", "studio/kopru.py", "rgb_studio_ayarlar.json"):
    dene(a, zipla([("yedek.json", ham), (a, FONT)]))
dene("yazı tipi değil", zipla([("yedek.json", ham), ("fontlar/a.ttf", b"MZ program")])); dene("animasyon yarım", zipla([("yedek.json", ham), ("animasyon.bin", b"123")]))
dene("iki kez", zipla([("yedek.json", ham), ("fontlar/a.ttf", FONT), ("fontlar/A.ttf", FONT)]))
sinir, yedek.EN_COK_BOY = yedek.EN_COK_BOY, 1 << 20; dene("zip bombası", zipla([("yedek.json", ham), ("fontlar/a.ttf", FONT + bytes(2 << 20))]), "çok büyük"); yedek.EN_COK_BOY = sinir
for ad, kw in {"tür": {"speed": "hızlı"}, "nan": {"speed": float("nan")}, "renk": {"palette": [{"rgb": [1, 2]}]}, "yerleşim": {"layout": {"a": {"x": 1}}},
               "liste": {"custom_modes": {}}, "mod": {"custom_modes": [{"id": "1", "name": "a", "base": "b"}]}, "tuş": {"keys": []}, "makro": {"keys": {"macros": [{"name": "a", "steps": 5}]}},
               "fan": {"fan_cfg": {"a": {"mode": "Uçur"}}}, "eğri": {"fan_cfg": {"a": {"mode": "Özel eğri", "points": [[1]]}}}, "ızgara": {"deste": 3}, "kip": {"kipler": [{"id": "a"}]},
               "önceki": {"kip_onceki": {"mode": "x"}}}.items():
    dene(ad, ayarla(**kw))
dene("sonsuz", zipla([("yedek.json", ham.replace(b'"speed": ', b'"speed": -Infinity, "x": ', 1))]))
# dosyaya elle konan gizli kayıt ve izin okunmaz
ayarla(phone_tokens=[{"ad": "Hırsız", "ozet": "x"}], phone_remote=True, phone_files=True, phone_note={"konu": "x", "anahtar": "x"}, host="kotu.example", bilinmeyen=1)()
y = yedek.oku(dosya); assert not set(y.ayarlar) & (yedek.GIRMEZ | {"bilinmeyen"})
# telefondan çağrılamaz
assert not {"yedekle", "yedek_sec", "yedek_geri"} & set(r.IZINLI)
app._quit(); assert not sahte.hatalar, sahte.hatalar
print("yedek: tamam")
