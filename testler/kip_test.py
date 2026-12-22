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
v = k.kip_ac("oyun"); assert v["acik"] == "oyun" and not v["guc"] and not app.power and z.renkler == ["#000000"] * 2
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

# program mod açıkken kapanıp açılırsa önceki ışıklar geri yüklenir
k.kip_ac(film["id"]); assert isik() != once and app.s["kip_onceki"]
k = kopru(); z = k._kipler._zemin; assert isik() == once and k.kipler()["acik"] is None and not app.s["kip_onceki"]

# açık mod düzenlenince yeni hâli görünür, kapanınca yine ilk ışıklar döner; şemanın yeni adı izlenir
k.kip_ac(film["id"]); k.sema_ad("Film", "Sinema"); film = k.kipler()["liste"][1]; assert film["isik"] == "sema:Sinema"
v = k.kip_kaydet({**film, "duvar": ["#ff0000"]}); assert z.renkler == ["#ff0000"] and v["acik"] == film["id"] and len(v["liste"]) == 2
k.kip_ac(film["id"]); assert isik() == once
# şema silinmiş: açık olan mod bozulmaz, hata söylenir
k.sema_sil("Sinema"); k.kip_ac("oyun"); assert "Sinema" in k.kip_ac(film["id"])["hata"] and k.kipler()["acik"] == "oyun" and not app.power
assert k.kip_sil("oyun")["acik"] is None and app.power and "hata" in k.kip_ac("oyun")

# doğrulama: ad, renk, ışık ve yalnızca bilinen uygulama / site
iyi = {"ad": "x", "isik": "ayni", "duvar": [], "ac": []}
for kotu in ({"ad": " "}, {"isik": "x"}, {"isik": "sema:yok"}, {"duvar": ["red"]}, {"duvar": ["#000000"] * 9}, {"ac": [{"ad": "c", "ac": "calc.exe", "ekran": 0}]},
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
assert not hatalar, hatalar
print("KİP TESTİ OK"); sys.stdout.flush(); os._exit(0)
