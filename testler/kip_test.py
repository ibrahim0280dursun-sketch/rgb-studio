"""Modlar sayfası (kipler.py): ışık + duvar kağıdı + açılacaklar, geri alma, doğrulama, telefon izni. Masaüstü ve pencereler sahte."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import bekle, hatalar, kur
r, app, srv = kur("kip")
from studio import ekranda
ekranda._liste = [{"ad": "Oyun", "ac": "C:\\Oyun\\o.exe"}]
r.ekranlar = lambda: [(0, 0, 2560, 1440), (344, -1080, 2264, 0)]

class SahteZemin:
    renkler = []
    def goster(self, renkler): self.renkler = list(renkler)
acilan = []
def kopru():
    k = r.Kopru(app)
    k._kipler._zemin = SahteZemin()
    k._ekranda.ac = lambda ac, ekran, sn: acilan.append((ac, ekran)) or True
    return k
k = kopru(); z = k._kipler._zemin

# Oyun modu hazır gelir: ışıklar kapanır, ekranlar siyah olur; yeniden dokununca ikisi de döner
v = k.kipler(); assert [x["ad"] for x in v["liste"]] == ["Oyun modu"] and v["acik"] is None and v["ekranlar"] == ["Ana ekran", "2. ekran"]
assert app.power
v = k.kip_ac("oyun"); assert v["acik"] == "oyun" and not v["guc"] and not app.power and z.renkler == ["#000000"] * 8
v = k.kip_ac("oyun"); assert v["acik"] is None and v["guc"] and app.power and z.renkler == []
app.power = False; k.kip_ac("oyun"); k.kip_ac("oyun"); assert not app.power      # önceden kapalıysa kapalı kalır
app.power = True

# şemalı mod: önceki yerleşim, efekt, renk ve parlaklık aynen döner
def isik(): return {**app._preset_data(), **app._current_settings()}
app._apply_mode("b:" + r.ALL_EFFECTS[1].name); app._store_preset("Film")
app._apply_mode("b:" + r.ALL_EFFECTS[0].name); app._set_sliders(bright=70)
once = isik()
v = k.kip_kaydet({"ad": " Film gecesi ", "isik": "sema:Film", "duvar": [None, "#102030"], "ac": [
    {"ad": "Oyun", "ac": "C:\\Oyun\\o.exe", "ekran": 0}, {"ad": "YouTube", "ac": "https://www.youtube.com/", "ekran": 1}]})
film = v["liste"][1]; assert film["ad"] == "Film gecesi" and film["id"]
k.kip_ac("oyun"); k.kip_ac(film["id"])                                          # doğrudan ötekine geçiş
assert app.power and app.mode_key == "b:" + r.ALL_EFFECTS[1].name and z.renkler == [None, "#102030"]
bekle(app, lambda: len(acilan) == 2); assert acilan == [("C:\\Oyun\\o.exe", 0), ("https://www.youtube.com/", 1)]
app._set_sliders(bright=20); k.kip_ac(film["id"]); assert isik() == once and app.power and app.s["kip_onceki"] is None

# telefondaki şema tuşu: yeniden basınca önceki ışıklar döner; arada bir şey değiştiyse tuş yanmaz, o değişiklik silinmez
_s0 = app._preset_data(); assert k.sema_degistir("Film")["sema_acik"] == "Film" and app.mode_key == "b:" + r.ALL_EFFECTS[1].name
assert k.sema_degistir("Film")["sema_acik"] == "" and app._preset_data() == _s0
k.sema_degistir("Film"); app._apply_mode("b:" + r.ALL_EFFECTS[2].name); assert k.isiklar()["sema_acik"] == ""
k.sema_degistir("Film"); k.sema_degistir("Film"); assert app.mode_key == "b:" + r.ALL_EFFECTS[2].name
try: k.sema_degistir("yok"); assert False
except ValueError: pass
app._apply_preset(_s0); assert isik() == once

# program mod açıkken kapanıp açılırsa önceki ışıklar geri yüklenir
k.kip_ac(film["id"]); assert isik() != once and app.s["kip_onceki"]
k = kopru(); z = k._kipler._zemin; assert isik() == once and k.kipler()["acik"] is None and not app.s["kip_onceki"]

# açık mod düzenlenince yeni hâli görünür, kapanınca yine ilk ışıklar döner; şemanın yeni adı izlenir
app.s["deste"] = {**app.s["deste"], "tuslar": [None, {"is": "sema", "d": "Film", "ad": "Film"}, {"is": "sema", "d": "Film", "ad": "Gece"}, {"is": "efekt", "d": "Film", "ad": "Film"}]}
k.kip_ac(film["id"]); k.sema_ad("Film", "Sinema"); assert [t and (t["d"], t["ad"]) for t in k.deste()["tuslar"]] == [None, ("Sinema", "Sinema"), ("Sinema", "Gece"), ("Film", "Film")]      # telefondaki tuş da izler
film = k.kipler()["liste"][1]; assert film["isik"] == "sema:Sinema"
v = k.kip_kaydet({**film, "duvar": ["#ff000080"]}); assert z.renkler == ["#ff000080"] and v["acik"] == film["id"] and len(v["liste"]) == 2
k.kip_ac(film["id"]); assert isik() == once
# şema silinmiş: açık olan mod bozulmaz, hata söylenir
k.sema_sil("Sinema"); k.kip_ac("oyun"); assert "Sinema" in k.kip_ac(film["id"])["hata"] and k.kipler()["acik"] == "oyun" and not app.power
assert k.kip_sil("oyun")["acik"] is None and app.power and "hata" in k.kip_ac("oyun")

# doğrulama: ad, renk, ışık ve yalnızca bilinen uygulama / site
iyi = {"ad": "x", "isik": "ayni", "duvar": [], "ac": []}
for kotu in ({"ad": " "}, {"isik": "x"}, {"isik": "sema:yok"}, {"duvar": ["red"]}, {"duvar": ["#ff00008"]}, {"duvar": ["#000000"] * 9}, {"ac": [{"ad": "c", "ac": "calc.exe", "ekran": 0}]},
             {"ac": [{"ad": "c", "ac": 'https://a.b/" --x', "ekran": 0}]}):
    assert "hata" in k.kip_kaydet({**iyi, **kotu}), kotu
assert len(k.kipler()["liste"]) == 1
# ışığa dokunmayan mod kapanınca, bu arada elle değiştirilen ışık olduğu gibi kalır
kid = k.kip_kaydet(iyi)["liste"][-1]["id"]; k.kip_ac(kid); k.guc(False); k.kip_ac(kid); assert not app.power; k.guc(True)

# telefon: uygulama açan mod fare iznini ister (açmak ve kaydetmek); ötekiler ve kapatmak istemez
app.s["phone_mouse"] = False; acilan.clear()
k.tel_kip_ac(kid); k.tel_kip_ac(kid)
site = {**iyi, "ac": [{"ad": "s", "ac": "https://a.b/", "ekran": 1}]}
sid = k.kip_kaydet(site)["liste"][-1]["id"]
for f in (lambda: k.tel_kip_ac(sid), lambda: k.tel_kip_kaydet(site)):
    try: f(); assert False
    except PermissionError: pass
assert k.kipler()["acik"] is None and not acilan
k.kip_ac(sid); bekle(app, lambda: acilan); assert k.tel_kip_ac(sid)["acik"] is None
assert "kipler" in k.durum(True) and "kipler" not in k.durum()

# monitörlerin parlaklığı (monitor.py, DDC/CI sahte): A 20-120 aralıklı, C desteklemiyor
from studio import monitor as mn
from contextlib import contextmanager
hat, yazilan, bozuk = {"A": [20, 120, 120], "B": [0, 70, 100]}, [], set()
@contextmanager
def sahte_monitorler(): yield [("A", (0, 0, 2560, 1440), "A"), ("B", (344, -1080, 2264, 0), "B"), ("C", (2560, 0, 3840, 720), "C")]
def sahte_yaz(h, v):
    time.sleep(.05)                                                              # DDC yavaş
    if h in bozuk: return False
    hat[h][1] = v; yazilan.append((h, v)); return True
mn._monitorler, mn._oku, mn._yaz, mn.ARA_SN = sahte_monitorler, lambda h: tuple(hat[h]) if h in hat else None, sahte_yaz, .01
M = mn.MONITOR; bitti = lambda: bekle(app, lambda: not M._calisiyor); degerler = lambda: [x["v"] for x in k.ekran_parlaklik()]
assert [(x["ad"], x["v"]) for x in k.ekran_parlaklik()] == [("Ana ekran", 100), ("2. ekran (üstte)", 70), ("3. ekran (sağda)", None)]
t0 = time.perf_counter()                                                        # kaydırırken beklemez, ara değerler atlanır, sonuncusu yazılır
for i in range(100, 29, -1): k.ekran_parlaklik_ayar(["A", "C", "yok"], i)
assert time.perf_counter() - t0 < .05 and degerler() == [30, 70, None]
bitti(); assert yazilan[-1] == ("A", 50) and len(yazilan) < 5 and not M._bekleyen and degerler() == [30, 70, None], yazilan
hat["B"][1] = 65; M._an = -1e9; k.ekran_parlaklik(); bitti(); assert degerler() == [30, 65, None]      # monitörün kendi düğmesiyle değişti: arkada tazelenir
bozuk.add("B"); k.ekran_parlaklik_ayar(["B"], 10); bitti(); assert degerler() == [30, 65, None]; bozuk.clear()      # yazılamadı: gerçek değere döner
# mod: seçilen ekran kısılır, kapanınca eski değerine döner (arada elle değişse de); öteki moda geçince ve program kapanıp açılınca da
ka = k.kip_kaydet({**iyi, "parlak": {"A": 10, "C": 5, "bagsiz": 5}})["liste"][-1]["id"]; kb = k.kip_kaydet({**iyi, "parlak": {"A": 80, "B": 0}})["liste"][-1]["id"]
hat["B"][1] = 60                                                                # açılmadan hemen önce monitörden değişti
k.kip_ac(ka); bitti(); assert degerler() == [10, 60, None] and app.s["kip_parlak"] == {"A": 30}
k.ekran_parlaklik_ayar(["A"], 55); k.kip_ac(kb); assert app.s["kip_parlak"] == {"A": 30, "B": 60}; bitti(); assert degerler() == [80, 0, None]
k = kopru(); bitti(); assert degerler() == [30, 60, None] and app.s["kip_parlak"] is None and hat["A"][1] == 50
for kotu in ([1], {"A": 101}, {"A": "x"}, {"A": None}): assert "hata" in k.kip_kaydet({**iyi, "parlak": kotu}), kotu
assert not k.kip_ac(kid)["liste"][0].get("parlak"); once_y = len(yazilan); k.kip_ac(kid); bitti(); assert len(yazilan) == once_y      # parlaklık seçilmemiş mod dokunmaz

# Ekran parlaklığı özelliği (Sistem > Özellikler): kapanınca açık modun değiştirdiği ekran döner, sonra okunmaz ve yazılmaz; modun ayarı silinmez
k.kip_ac(ka); bitti(); assert degerler() == [10, 60, None]; k.ozellik("parlaklik", False); bitti()
assert hat["A"][1] == 50 and app.s["kip_parlak"] is None and k.ekran_parlaklik() == [] and k.kipler()["acik"] == ka
k.kip_ac(ka); once_y = len(yazilan); k.kip_ac(ka); bitti(); assert len(yazilan) == once_y and app.s["kip_parlak"] is None
try: k.ekran_parlaklik_ayar(["A"], 5); assert False
except PermissionError: pass
k.kip_ac(ka); k.ozellik("parlaklik", True); assert next(x for x in k.kipler()["liste"] if x["id"] == ka)["parlak"]["A"] == 10 and degerler() == [30, 60, None]

# kısık ışık: parlaklık iner, kapanınca döner; kapalı ışık yanmaz
for i in list(k.kipler()["liste"]): k.kip_sil(i["id"])
app._set_sliders(bright=80); once = isik()
kisik = k.kip_kaydet({**iyi, "isik": "kisik"})["liste"][-1]["id"]
k.kip_ac(kisik); assert app._current_settings()["brightness"] == 25 and app.power; k.kip_ac(kisik); assert isik() == once
k.kip_ac(kisik); app._apply_mode("b:" + r.ALL_EFFECTS[2].name); k = kopru()             # kısıkken efekt değişti, program kapanıp açıldı
assert app.bright_pct == 80 and app.mode_key == "b:" + r.ALL_EFFECTS[2].name; app._apply_mode(once["mode"])
k.guc(False); k.kip_ac(kisik); assert not app.power; k.kip_ac(kisik); assert not app.power; k.guc(True)

# kendiliğinden açılma: program saatten önce gelir; elle açılan / kapatılan kipe karışmaz
from studio import kipler as kp
adlar = set(); kp.calisanlar = lambda: adlar
K = k._kipler; acik = lambda: K.durum()["acik"]
assert not K.oto_bak("23:30")                                                    # "oto" boş
for o in ({"bas": "23:00"}, {"bas": "25:00", "bit": "07:00"}, {"bas": "07:00", "bit": "07:00"}, {"exe": ["a.lnk"]}):
    assert "hata" in k.kip_kaydet({**iyi, "oto": o}), o
gece = k.kip_kaydet({**site, "ad": "Gece", "isik": "kisik", "oto": {"bas": "23:00", "bit": "07:00"}})["liste"][-1]
oyun = k.kip_kaydet({**iyi, "ad": "Oyun", "isik": "kapali", "oto": {"exe": ["C:\\Oyun\\FC27.exe"]}})["liste"][-1]
assert oyun["oto"]["exe"] == ["fc27.exe"]; acilan.clear()
assert [kp.saatinde(gece["oto"], t) for t in ("22:59", "23:00", "03:00", "07:00")] == [False, True, True, False]
assert [kp.saatinde({"bas": "09:00", "bit": "17:00"}, t) for t in ("08:59", "09:00", "17:00")] == [False, True, False]
adlar.add("fc27.exe"); assert k.kipler()["oto"] == [] and not K.oto_bak("23:00")                  # iki özellik de kapalı gelir
k.ozellik("oto_saat", True); assert K.oto_bak("23:00") and acik() == gece["id"]                  # her biri ayrı açılır
k.ozellik("oto_saat", False); assert K.oto_bak("23:01") and acik() is None                       # kapatılınca açtığı mod da kapanır
k.ozellik("oto_program", True); assert K.oto_bak("23:02") and acik() == oyun["id"]
adlar.clear(); assert K.oto_bak("23:03") and acik() is None; k.ozellik("oto_saat", True); assert k.kipler()["oto"] == ["oto_program", "oto_saat"]
hepsi = app.s["kipler"]; app.s["kipler"] = [{**x, "oto": {"exe": [], "bas": "", "bit": ""}} for x in hepsi]
once2 = isik(); assert not K.oto_bak("23:04") and acik() is None and isik() == once2; app.s["kipler"] = hepsi      # özellikler açık, tanım boş
assert not K.oto_bak("22:00") and K.oto_bak("23:00") and acik() == gece["id"] and not K.oto_bak("23:01")
adlar.add("fc27.exe"); assert K.oto_bak("23:05") and acik() == oyun["id"] and not app.power      # oyun önce gelir
k.kip_kaydet({**oyun, "ad": "Oyun 2"}); assert not K.oto_bak("23:06")                            # düzenlenince de kendiliğinden açılmış sayılır
adlar.clear(); assert K.oto_bak("23:10") and acik() == gece["id"] and app.power                  # oyun bitti, saat sürüyor
assert K.oto_bak("07:00") and acik() is None and isik() == once and not acilan                   # site açılmadı
adlar.add("fc27.exe"); K.oto_bak("12:00"); k.kip_ac(oyun["id"]); assert not K.oto_bak("12:01") and acik() is None     # elle kapatıldı
adlar.clear(); K.oto_bak("12:02"); adlar.add("fc27.exe"); assert K.oto_bak("12:03") and acik() == oyun["id"]          # oyun yeniden açıldı
k.kip_ac(kisik); assert not K.oto_bak("12:04"); adlar.clear(); assert not K.oto_bak("12:05") and acik() == kisik      # elle açılan kalır
k.kip_ac(kisik)
k.ozellik("modlar", False); assert acik() is None; k.ozellik("modlar", True)
k.kip_kaydet({**oyun, "isik": "ayni"}); K._app.s["kipler"][-1]["isik"] = "sema:yok"; adlar.add("fc27.exe")
try: K.oto_bak("12:06"); assert False
except ValueError: pass
assert not K.oto_bak("12:07") and acik() is None                                 # silinmiş şema bir kez söylenir
assert not hatalar, hatalar
print("KİP TESTİ OK"); sys.stdout.flush(); os._exit(0)
