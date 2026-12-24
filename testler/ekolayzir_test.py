import os as _os, sys
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
from studio import ekolayzir as e

# ayar doğrulama: dosyadan / köprüden gelen bozuk parça atılır
assert e.bant_temizle([20, -20, 1.4] + [0] * 7) == [12, -12, 1] + [0] * 7
for b in (None, "x", [0] * 9, [0] * 9 + [float("nan")], [0] * 9 + [float("inf")], [0] * 9 + ["a"], [0] * 9 + [True]):
    assert e.bant_temizle(b) is None, b
bos = {"acik": False, "yukselt": False, "cihaz": {}, "benim": []}
for b in (None, 5, "x", [], {}, {"acik": 1, "bos": 3, "hedef": [], "cihaz": [], "benim": {}}):
    assert e.eq_temizle(b) == bos, b
v = e.eq_temizle({"acik": True, "cihaz": {"a": [1] * 10, "b": [1]}, "benim": [{"ad": "Bas", "bant": [0] * 10}, {"ad": " Ev ", "bant": [2] * 10}, {"ad": "Ev", "bant": [3] * 10}, {"ad": "x" * 31, "bant": [0] * 10}, 7]})
assert e.eq_temizle({"yukselt": True})["yukselt"] is True and e.eq_temizle({"yukselt": 1})["yukselt"] is False
assert v["cihaz"] == {"a": [1] * 10} and v["benim"] == [{"ad": "Ev", "bant": [2] * 10}] and v["acik"] is True
assert [x["ad"] for x in e.eq_temizle({"benim": [{"ad": a, "bant": [0] * 10} for a in ("Ev", "EV", "BAS", "IŞIK", "ışık")]})["benim"]] == ["Ev", "IŞIK"]      # Türkçe büyük / küçük harf aynı ad
assert "bos" not in e.eq_temizle({"bos": "x", "hedef": "y"})
print("ekolayzır: ayar doğrulama tamam")

# ---- köprü: sayfanın çağırdığı eq* işleri (cihazlar ve eklenti sahte) ----
import json, types
from unittest import mock
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from sahte import kur
r, app, srv = kur("ekolayzir")
import studio.kopru as km
from studio import telefon
hal, isler, yazilan = {"kulak": "yok", "hop": "yok"}, [], []
def calistir(adim, cikislar=()):
    isler.append((adim, list(cikislar)))
    if not hal["hata"]: hal.update({"kulak": "bekliyor" if adim == "kur" else "yok", "hop": "takisiz" if adim == "kur" else "yok"})
    return hal["hata"]
hal.update(hata="", engel="", isliyor=True, yaz="")
km.ses_eklenti = types.SimpleNamespace(durum=lambda d: hal[d or "kulak"], kurulu=lambda: hal["kulak"] != "yok", calistir=calistir, engel=lambda: hal["engel"],
                                       isliyor=lambda: hal["isliyor"], yaz=lambda s, once=None: yazilan.append((json.loads(json.dumps(s["eq"])), once)) or hal["yaz"])
km.ses_duzey = types.SimpleNamespace(caliyor=lambda: True)
k = r.Kopru(app); ayar = lambda: app.s["eq"]
def diskte():
    with open(r.SETTINGS_FILE, encoding="utf-8") as f: return json.load(f)["eq"]
v = k.eq()                                                            # cihazlar okunmadan önce
assert v["hedef"] is None and v["bant"] == [0] * 10 and not v["acik"] and not v["kurulu"] and v["yazi"] == ""
assert "hata" in k.eq_bant([1] * 10) and "hata" in k.eq_kaydet("Ev") and "hata" in k.eq_kur() and ayar() == e.eq_temizle({}) and not isler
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
ayar()["cihaz"] = {"hop": [2] * 10}
v = k.eq_bant([3] * 10, False)
assert v["bant"] == [3] * 10 and ayar()["cihaz"] == {"hop": [2] * 10, "kulak": [3] * 10} == yazilan[-1][0]["cihaz"] and yazilan[-1][1] == "kulak"
assert "kulak" not in diskte()["cihaz"]
k.eq_bant([4] * 10, True, "kulak"); assert diskte()["cihaz"]["kulak"] == [4] * 10
for bozuk in ([1], None, "x", [float("nan")] * 10):
    assert "hata" in k.eq_bant(bozuk) and ayar()["cihaz"]["kulak"] == [4] * 10
for bozuk in (5, ["hop"], "", True):
    assert "acik" not in k.eq_bant([9] * 10, True, bozuk) and ayar()["cihaz"]["kulak"] == [4] * 10, bozuk
gec("hop"); n = len(yazilan); v = k.eq_bant([9] * 10, True, "kulak")           # sayfanın gösterdiği çıkış artık o değil: hiçbir şey yazılmaz
assert v["hedef"]["id"] == "hop" and v["bant"] == [2] * 10 and len(yazilan) == n and ayar()["cihaz"]["kulak"] == [4] * 10; gec("kulak")
hal["yaz"] = "yazılamadı"; v = k.eq_bant([5] * 10); assert v["sorun"] and v["yazi"] == "yazılamadı" and v["bant"] == [5] * 10; hal["yaz"] = ""
v = k.eq_yukselt(True); assert v["yukselt"] is True and diskte()["yukselt"] is True and yazilan[-1][0]["yukselt"] is True

# kendi ayarları
assert k.eq_kaydet("Bas") == {"hata": "Bu ad hazır ayarlarda var."}
for bozuk in ("", "  ", "x" * 31, None, 5):
    assert "hata" in k.eq_kaydet(bozuk) and ayar()["benim"] == [], bozuk
k.eq_kaydet("Ev"); k.eq_kaydet("İş"); k.eq_bant([1] * 10); v = k.eq_kaydet(" Ev ")
assert v["benim"] == [{"ad": "Ev", "bant": [1] * 10}, {"ad": "İş", "bant": [5] * 10}] == diskte()["benim"]
v = k.eq_kaydet("Gece 2", [7] * 10)                   # sayfa, düğmeye basıldığında ekranda duran bantları yollar
assert v["benim"][-1] == {"ad": "Gece 2", "bant": [7] * 10} and ayar()["cihaz"]["kulak"] == [1] * 10 and v["bant"] == [1] * 10
for bozuk in ([1], "x", [float("nan")] * 10):
    assert k.eq_kaydet("Gece 3", bozuk) == {"hata": "Ekolayzır ayarı geçersiz"} and len(ayar()["benim"]) == 3, bozuk
k.eq_sil("Gece 2")
assert [x["ad"] for x in k.eq_sil("Bas")["hazir"]] == list(e.HAZIR) and len(ayar()["benim"]) == 2
assert [x["ad"] for x in k.eq_sil("Ev")["benim"]] == ["İş"] and r.DEFAULTS["eq"] == {}

for a in ("bas", "GECE", "düz"):
    assert k.eq_kaydet(a) == {"hata": "Bu ad hazır ayarlarda var."}, a
assert [x["ad"] for x in k.eq_kaydet("iş")["benim"]] == ["iş"]

# kapatınca eklentiye de yazılır; Ses özelliği kapanınca / açılınca ve çıkışın kimliği değişince de
v = k.eq_ac(False); assert not v["acik"] and v["yazi"] == "" and yazilan[-1][0]["acik"] is False and diskte()["acik"] is False
assert k.eq_ac(True)["acik"]; n = len(yazilan); k._ozellik_ses(False); assert len(yazilan) == n + 1
app.s["audio_names"] = {"eski": "Kulaklık"}; ayar()["cihaz"] = {"eski": [6] * 10}; n = len(yazilan)
k.ses(); assert ayar()["cihaz"] == {"kulak": [6] * 10} and len(yazilan) == n + 1; k.ses(); assert len(yazilan) == n + 1
hal["hata"] = "olmadı"; assert k.eq_kaldir() == {"hata": "olmadı"} and ayar()["acik"]; hal["hata"] = ""
v = k.eq_kaldir(); assert isler[-1] == ("onar", []) and not v["kurulu"] and not v["acik"] and ayar()["cihaz"] == {"kulak": [6] * 10}
ayar()["acik"] = True; assert k.eq()["acik"] is False                  # eklenti dışarıdan kaldırılmış
assert not [a for a in telefon.IZINLI if a.startswith("eq")]
app._quit()
print("ekolayzır: köprü tamam"); sys.stdout.flush()
_os._exit(0)
