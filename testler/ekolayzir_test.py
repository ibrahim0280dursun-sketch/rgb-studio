import os as _os, sys
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
from studio import ekolayzir as e

# ayar doğrulama: dosyadan / köprüden gelen bozuk parça atılır
assert e.bant_temizle([20, -20, 1.4] + [0] * 16) == [12, -12, 1] + [0] * 16
assert e.bant_temizle([20, -20, 1.4] + [0] * 7) == [12, 0, -12, 0, 1] + [0] * 14, "14.29'un 10 bantlı ayarı: ara bantlar 0"
assert len(e.BANTLAR) == 19 and all(e.bant_temizle(b) == b for b in e.HAZIR.values())
for b in (None, "x", [0] * 9, [0] * 11, [0] * 9 + [float("nan")], [0] * 9 + [float("inf")], [0] * 9 + ["a"], [0] * 18 + [True]):
    assert e.bant_temizle(b) is None, b
bos = {"acik": False, "cihaz": {}, "guc": {}, "benim": []}
for b in (None, 5, "x", [], {}, {"acik": 1, "bos": 3, "hedef": [], "cihaz": [], "benim": {}}):
    assert e.eq_temizle(b) == bos, b
v = e.eq_temizle({"acik": True, "cihaz": {"a": [1] * 19, "b": [1]}, "benim": [{"ad": "Bas", "bant": [0] * 19}, {"ad": " Ev ", "bant": [2] * 19}, {"ad": "Ev", "bant": [3] * 19}, {"ad": "x" * 31, "bant": [0] * 19}, 7]})
# Ses gücü: bozuk atılır, sınırlanır; 14.49 ve öncesinin ayarında o sesin yüksekliği ona geçer, bantlar kalır
assert e.eq_temizle({"cihaz": {"a": [1] * 19}, "guc": {"a": 20, "b": -3.4, "c": None, "": 1, "d": float("nan"), "e": True}})["guc"] == {"a": 12, "b": -3}
eski = {"cihaz": {"tam": [12] * 19, "ana": [12, 0] * 9 + [12], "bas": e.HAZIR["Bas"], "duz": [0] * 19}}
cev = e.eq_temizle({**eski, "yukselt": True}); assert cev["guc"] == {"tam": 12, "ana": 9, "bas": 1, "duz": 0} and cev["cihaz"] == eski["cihaz"]
assert e.eq_temizle(eski)["guc"] == {"tam": -12, "ana": -9, "bas": -6, "duz": 0} and e.eq_temizle(cev) == cev, "ikinci açılışta yeniden çevrilmez"
# süzgeç: komşu bantlar birbirini yükseltse de her bant tam kaydırıcı kadar
for b in (*e.HAZIR.values(), [12] * 19, [6] * 19, [-12] * 19, [12, 0] * 9 + [12], [0] * 8 + [12] + [0] * 10):
    g = e.filtre(tuple(b)); assert max(abs(e._egri(g, f) - h) for f, h in zip(e.BANTLAR, b)) < .1 and max(map(abs, g)) <= 24, b
assert max(map(abs, e.filtre((12, -12) * 9 + (12,)))) <= 24
assert v["cihaz"] == {"a": [1] * 19} and v["benim"] == [{"ad": "Ev", "bant": [2] * 19}] and v["acik"] is True
assert [x["ad"] for x in e.eq_temizle({"benim": [{"ad": a, "bant": [0] * 19} for a in ("Ev", "EV", "BAS", "IŞIK", "ışık")]})["benim"]] == ["Ev", "IŞIK"]      # Türkçe büyük / küçük harf aynı ad
assert "bos" not in e.eq_temizle({"bos": "x", "hedef": "y"})
print("ekolayzır: ayar doğrulama tamam")

# ---- köprü: sayfanın çağırdığı eq* işleri (cihazlar ve eklenti sahte) ----
import json, types
from unittest import mock
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from sahte import kur
r, app, srv = kur("ekolayzir")
import studio.kopru as kopru, studio.kopru_ses as km, studio.kopru_telefon as kt
from studio import telefon
hal, isler, yazilan = {"kulak": "yok", "hop": "yok"}, [], []
def calistir(adim, cikislar=()):
    isler.append((adim, list(cikislar)))
    if not hal["hata"]: hal.update({"kulak": "bekliyor" if adim == "kur" else "yok", "hop": "takisiz" if adim == "kur" else "yok"})
    return hal["hata"]
hal.update(hata="", engel="", isliyor=True, yaz="")
kopru.ses_eklenti = kt.ses_eklenti = km.ses_eklenti = types.SimpleNamespace(durum=lambda d: hal[d or "kulak"], kurulu=lambda: hal["kulak"] != "yok", calistir=calistir, engel=lambda: hal["engel"],
                                       isliyor=lambda: hal["isliyor"], yaz=lambda s, once=None: yazilan.append((json.loads(json.dumps(s["eq"])), once)) or hal["yaz"])
km.ses_duzey = types.SimpleNamespace(caliyor=lambda: True)
k = r.Kopru(app); ayar = lambda: app.s["eq"]
def diskte():
    with open(r.SETTINGS_FILE, encoding="utf-8") as f: return json.load(f)["eq"]
v = k.eq()                                                            # cihazlar okunmadan önce
assert v["hedef"] is None and v["bant"] == [0] * 19 and not v["acik"] and not v["kurulu"] and v["yazi"] == ""
assert "hata" in k.eq_bant([1] * 19) and "hata" in k.eq_kaydet("Ev") and "hata" in k.eq_kur() and ayar() == e.eq_temizle({}) and not isler
def gec(cur): r.OUTPUTS.view = {"active": {"kulak": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}, "cur": cur, "head": None, "head_on": True}
gec("kulak"); v = k.eq(); json.dumps(v)
assert v["hedef"] == {"id": "kulak", "ad": "Kulaklık"} and v["bantlar"] == list(e.BANTLAR) and [x["ad"] for x in v["hazir"]] == list(e.HAZIR)

# kurma: sayfa sormadan kurulmaz; o anki çıkış başta, gizliler hariç; başarısızsa ayar açılmaz
assert "hata" in k.eq_ac(True) and not ayar()["acik"] and not isler
app.s["audio_hidden"] = ["mon"]
hal["engel"] = "olmaz"; assert k.eq_kur() == {"hata": "olmaz"} and not isler; hal["engel"] = ""
hal["hata"] = "izin yok"; assert k.eq_kur() == {"hata": "izin yok"} and not ayar()["acik"]; hal["hata"] = ""
app.s["kapali"] = ["ses"]; assert k.eq_kur() == k.eq_ac(True) == {"hata": km.KAPALI}; app.s["kapali"] = []
v = k.eq_kur()
assert isler[-1] == ("kur", ["kulak", "hop"]) and v["acik"] and v["kurulu"] and v["takili"] and "yeniden başlat" in v["yazi"] and not v["sorun"] and diskte()["acik"] is True
gec("hop"); v = k.eq(); assert v["sorun"] and v["dugme"] == "Çıkışa tak" and not v["takili"]; gec("kulak")
hal["kulak"] = "takili"; assert k.eq()["yazi"] == ""
hal["isliyor"] = False; assert "geçmiyor" in k.eq()["yazi"]; km.ses_duzey.caliyor = lambda: False; assert k.eq()["yazi"] == ""
for h, sorun, dugme in (("kapandi", True, "Yeniden dene"), ("eski", False, "Yenile")):
    hal["kulak"] = h; v = k.eq(); assert (v["sorun"], v["dugme"]) == (sorun, dugme) and v["yazi"], h
hal["kulak"] = "takili"

# bant: yalnızca o anki çıkışın kaydı, eklentiye hemen gider; sürüklerken ayar dosyasına yazılmaz
ayar()["cihaz"] = {"hop": [2] * 19}
v = k.eq_bant([3] * 19, False)
assert v["bant"] == [3] * 19 and ayar()["cihaz"] == {"hop": [2] * 19, "kulak": [3] * 19} == yazilan[-1][0]["cihaz"] and yazilan[-1][1] == "kulak"
assert "kulak" not in diskte()["cihaz"]
k.eq_bant([4] * 19, True, "kulak"); assert diskte()["cihaz"]["kulak"] == [4] * 19
for bozuk in ([1], None, "x", [float("nan")] * 19):
    assert "hata" in k.eq_bant(bozuk) and ayar()["cihaz"]["kulak"] == [4] * 19
for bozuk in (5, ["hop"], "", True):
    assert "acik" not in k.eq_bant([9] * 19, True, bozuk) and ayar()["cihaz"]["kulak"] == [4] * 19, bozuk
gec("hop"); n = len(yazilan); v = k.eq_bant([9] * 19, True, "kulak")           # sayfanın gösterdiği çıkış artık o değil: hiçbir şey yazılmaz
assert v["hedef"]["id"] == "hop" and v["bant"] == [2] * 19 and len(yazilan) == n and ayar()["cihaz"]["kulak"] == [4] * 19; gec("kulak")
hal["yaz"] = "yazılamadı"; v = k.eq_bant([5] * 19); assert v["sorun"] and v["yazi"] == "yazılamadı" and v["bant"] == [5] * 19; hal["yaz"] = ""
v = k.eq_guc(5, False); assert v["guc"] == 5 and yazilan[-1][0]["guc"] == {"kulak": 5} and diskte()["guc"] == {}
assert k.eq_guc(-20, True, "kulak")["guc"] == -12 and diskte()["guc"] == {"kulak": -12}
for bozuk in (None, "x", float("nan"), True): assert "hata" in k.eq_guc(bozuk) and ayar()["guc"] == {"kulak": -12}, bozuk
gec("hop"); n = len(yazilan); assert k.eq_guc(3, True, "kulak")["guc"] == 0 and len(yazilan) == n; gec("kulak"); k.eq_guc(0)
app.s["kapali"] = ["ses"]; assert k.eq_canli() == []; app.s["kapali"] = []      # özellik kapalıyken dinlenmez

# kendi ayarları
assert k.eq_kaydet("Bas") == {"hata": "Bu ad hazır ayarlarda var."}
for bozuk in ("", "  ", "x" * 31, None, 5):
    assert "hata" in k.eq_kaydet(bozuk) and ayar()["benim"] == [], bozuk
k.eq_kaydet("Ev"); k.eq_kaydet("İş"); k.eq_bant([1] * 19); v = k.eq_kaydet(" Ev ")
assert v["benim"] == [{"ad": "Ev", "bant": [1] * 19}, {"ad": "İş", "bant": [5] * 19}] == diskte()["benim"]
v = k.eq_kaydet("Gece 2", [7] * 19)                   # sayfa, düğmeye basıldığında ekranda duran bantları yollar
assert v["benim"][-1] == {"ad": "Gece 2", "bant": [7] * 19} and ayar()["cihaz"]["kulak"] == [1] * 19 and v["bant"] == [1] * 19
for bozuk in ([1], "x", [float("nan")] * 19):
    assert k.eq_kaydet("Gece 3", bozuk) == {"hata": "Ekolayzır ayarı geçersiz"} and len(ayar()["benim"]) == 3, bozuk
k.eq_sil("Gece 2")
assert [x["ad"] for x in k.eq_sil("Bas")["hazir"]] == list(e.HAZIR) and len(ayar()["benim"]) == 2
assert [x["ad"] for x in k.eq_sil("Ev")["benim"]] == ["İş"] and r.DEFAULTS["eq"] == {}

for a in ("bas", "GECE", "düz"):
    assert k.eq_kaydet(a) == {"hata": "Bu ad hazır ayarlarda var."}, a
assert [x["ad"] for x in k.eq_kaydet("iş")["benim"]] == ["iş"]

# modlar: ayar o anki çıkışa uygulanır, kapanınca bantlar ve açık / kapalı döner; elle yapılan değişiklik kalır
k._kipler._zemin = types.SimpleNamespace(goster=lambda r: None)
def kip(eq, **x): return k.kip_kaydet({"ad": "m", "isik": "ayni", "duvar": [], "ac": [], "eq": eq, **x})
assert "artık yok" in kip("Yok")["hata"] and k.kipler()["eqler"] == [*e.HAZIR, "iş"]
oyun, benimki, ayni = (kip(a)["liste"][-1]["id"] for a in ("Oyun", "İŞ", ""))
kulak = lambda: ayar()["cihaz"].get("kulak")
once = kulak(); ayar()["acik"] = False
k.kip_ac(oyun); assert kulak() == e.HAZIR["Oyun"] == yazilan[-1][0]["cihaz"]["kulak"] and ayar()["acik"] and yazilan[-1][0]["acik"]
k.kip_ac(benimki); assert kulak() == ayar()["benim"][0]["bant"]                   # doğrudan ötekine geçiş
k.kip_ac(benimki); assert kulak() == once and not ayar()["acik"] and not yazilan[-1][0]["acik"] and app.s["kip_eq"] is None
n = len(yazilan); k.kip_ac(ayni); k.kip_ac(ayni); assert len(yazilan) == n         # ekolayzıra dokunmayan mod
ayar()["acik"] = True
k.kip_ac(oyun); k.eq_bant([9] * 19); k.kip_ac(oyun); assert kulak() == [9] * 19 and ayar()["acik"]
k.kip_ac(oyun); k.eq_ac(False); k.kip_ac(oyun); assert kulak() == [9] * 19 and not ayar()["acik"]; ayar()["acik"] = True
k.kip_ac(oyun); gec("hop"); k.kip_ac(oyun); gec("kulak"); assert kulak() == [9] * 19                 # çıkış arada değişti
ayar()["cihaz"] = {}; k.kip_ac(oyun); k.kip_ac(oyun); assert ayar()["cihaz"] == {}; ayar()["cihaz"] = {"kulak": [9] * 19}
k.kip_ac(oyun); assert diskte()["cihaz"]["kulak"] == e.HAZIR["Oyun"]; r.Kopru(app); assert kulak() == [9] * 19      # program mod açıkken kapandı
k.kip_ac(oyun); hal["kulak"] = "yok"; k.kip_ac(oyun); assert kulak() == [9] * 19 and k.kipler()["eqler"] == []; hal["kulak"] = "takili"
k.eq_kaydet("Sil beni"); sil = kip("Sil beni")["liste"][-1]["id"]; k.eq_sil("sil BENİ"); k.eq_sil("Sil beni")
assert next(x for x in k.kipler()["liste"] if x["id"] == sil)["eq"] == ""

# telefon: ayar seçmek açar, "Kapalı" kapatır; eklenti telefondan kurulmaz
k.ses_durum = lambda: {"eq": k._tel_eq()}; k._ses_izni = lambda: None
v = k.tel_eq("Gece")["eq"]; assert v["acik"] and v["secili"] == "Gece" and kulak() == e.HAZIR["Gece"] and v["ayarlar"][-1] == "iş" and v["yazi"] == ""
v = k.tel_eq(None)["eq"]; assert not v["acik"] and v["secili"] is None and kulak() == e.HAZIR["Gece"]
k.eq_ac(True); k.eq_bant([8] * 19); assert k._tel_eq()["secili"] == ""
for bozuk in ("Yok", 5, ["Bas"]):
    try: k.tel_eq(bozuk); assert False
    except ValueError: pass
hal["kulak"] = "yok"; assert k._tel_eq() is None
try: k.tel_eq("Bas"); assert False
except ValueError: pass
hal["kulak"] = "takili"

# kapatınca eklentiye de yazılır; Ses özelliği kapanınca / açılınca ve çıkışın kimliği değişince de
v = k.eq_ac(False); assert not v["acik"] and v["yazi"] == "" and yazilan[-1][0]["acik"] is False and diskte()["acik"] is False
assert k.eq_ac(True)["acik"]; n = len(yazilan); k._ozellik_ses(False); assert len(yazilan) == n + 1
app.s["audio_names"] = {"eski": "Kulaklık"}; ayar()["cihaz"] = {"eski": [6] * 19}; ayar()["guc"] = {"eski": 4}; n = len(yazilan)
k.ses(); assert ayar()["cihaz"] == {"kulak": [6] * 19} and ayar()["guc"] == {"kulak": 4} and len(yazilan) == n + 1; k.ses(); assert len(yazilan) == n + 1
hal["hata"] = "olmadı"; assert k.eq_kaldir() == {"hata": "olmadı"} and ayar()["acik"]; hal["hata"] = ""
v = k.eq_kaldir(); assert isler[-1] == ("onar", []) and not v["kurulu"] and not v["acik"] and ayar()["cihaz"] == {"kulak": [6] * 19}
ayar()["acik"] = True; assert k.eq()["acik"] is False                  # eklenti dışarıdan kaldırılmış
assert not [a for a in telefon.IZINLI if a.startswith("eq")]
app._quit()
print("ekolayzır: köprü tamam"); sys.stdout.flush()
_os._exit(0)
