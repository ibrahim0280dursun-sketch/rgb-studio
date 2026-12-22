"""PawnIO: RAM modeli, sürücüyü kurma, ne zaman sorulacağı. Gerçek winget, sürücü ve PowerShell kullanılmaz."""
import json, os, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import hatalar, kur
r, app, srv = kur("pawnio")
from studio import pawnio as p
import kurulum
kurulum.RECORD = os.path.join(tempfile.mkdtemp(prefix="rgb_kayit_"), "kurulum_kaydi.json")
cp = lambda kod, cikti="": subprocess.CompletedProcess([], kod, cikti, "")

# --- RAM modeli: okunamadı (None) ile değişti karışmaz
def model(yanit): p._calistir = lambda k, sure: yanit; return p._ram_modeli()
p._ram_modeli = r.GERCEK_RAM
assert model(cp(0, '["B X2","A X1"]')) == ["A X1", "B X2"]
assert model(cp(0, '"A X1"')) == ["A X1"]                                       # tek modül
for bozuk in (cp(1), cp(0), cp(0, "{"), cp(0, "[]"), cp(0, "3")): assert model(bozuk) is None

# --- kurma: sonucu winget kodu değil sürücünün varlığı belirler
def dene(kod=0, sonra=True, winget="winget"):
    durum = [False]
    p.kurulu = lambda: durum[0]
    p.shutil = type("S", (), {"which": staticmethod(lambda ad: winget)})
    def calistir(k, sure): komut.append(k); durum[0] = sonra; return cp(kod)
    p._calistir = calistir
    return p.kur()
komut = []
kayit = lambda: json.load(open(kurulum.RECORD, encoding="utf-8")).get("winget") if os.path.exists(kurulum.RECORD) else None
v = dene(1, False); assert not v["kuruldu"] and v["hata"] and kayit() is None
v = dene(winget=None, sonra=False); assert "winget" in v["hata"] and len(komut) == 1
assert "yeniden başlat" in dene(0x8A15010A, False)["hata"]
assert dene() == {"kuruldu": True, "yeniden": False, "hata": ""} and "namazso.PawnIO" in komut[-1]
assert dene(0x8A150109) == {"kuruldu": True, "yeniden": True, "hata": ""}
assert dene(0x8A150109 - 2**32)["yeniden"] and kayit() == ["namazso.PawnIO"]    # Kaldir.bat bunu okur

kurulum.RECORD = tempfile.mkdtemp(prefix="rgb_kayit_")                           # klasör: yazılamaz; kurulum yine başarılıdır
assert dene() == {"kuruldu": True, "yeniden": False, "hata": ""}

# --- ne zaman sorulur
k = r.Kopru(app); s = app.s
def sor(var, eski, ram, acik=True):
    p.kurulu = lambda: var
    p.ram_modeli = lambda: ram
    s["pawnio_ram"], s["kapali"] = eski, [] if acik else ["ram"]
    return k.pawnio_sor(), s["pawnio_ram"]
assert r.DEFAULTS["pawnio_ram"] is None
assert sor(True, None, ["A"]) == ("", ["A"]) and sor(True, None, None) == ("", None)
assert sor(False, None, ["A"]) == ("ilk", None) and k.pawnio_sor() == "ilk"      # yanıtlanmadan soru kaybolmaz
assert sor(False, None, None) == ("ilk", None)
for var in (True, False):
    assert sor(var, ["A"], ["A"]) == ("", ["A"]) and sor(var, ["A"], None) == ("", ["A"])
    assert sor(var, [], ["A"]) == ("", ["A"])                                   # yanıt verilirken okunamamıştı: değişti sayılmaz
assert sor(False, ["A"], ["B"]) == ("ram", ["A"]) and sor(True, ["A"], ["B"], False) == ("ram", ["A"])
assert sor(True, ["A"], ["B"]) == ("", ["B"])
assert "pawnio_sor" not in r.IZINLI and "pawnio_kur" not in r.IZINLI and "pawnio_yanit" not in r.IZINLI

# --- yanıt
kurulan, yeniden = [], []
app._restart_openrgb = lambda wait=False: yeniden.append("orgb")
r.FAN.stop = lambda wait=3.0: yeniden.append("fan-") or True
r.FAN.start = lambda: yeniden.append("fan+")
def yanit(*a, sonuc=dict(kuruldu=True, yeniden=False, hata=""), var=False, ram=["A"]):
    kurulan.clear(); yeniden.clear(); s.update(pawnio_ram=None, kapali=[])
    p.kurulu = lambda: var
    p.ram_modeli = lambda: ram
    p.kur = lambda: kurulan.append(1) or dict(sonuc)
    return k.pawnio_yanit(*a)
v = yanit(False, False, False); assert not kurulan and not v["kuruldu"] and not v["hata"] and set(s["kapali"]) == {"ram", "fan"} and s["pawnio_ram"] == ["A"]
yanit(False, True, False); assert len(kurulan) == 1 and set(s["kapali"]) == {"ram", "fan"} and "orgb" in yeniden
yanit(True, False, True); assert kurulan and s["kapali"] == [] and yeniden.count("orgb") == 1
yanit(True, False, True, sonuc=dict(kuruldu=True, yeniden=True, hata="")); assert not yeniden      # önce bilgisayar yeniden başlayacak
v = yanit(True, False, True, sonuc=dict(kuruldu=False, yeniden=False, hata="olmadı")); assert v["hata"] == "olmadı" and not yeniden and s["kapali"] == [] and s["pawnio_ram"] == ["A"]
yanit(True, True, True, ram=None); assert s["pawnio_ram"] == []
yanit(True, True, True, var=True); assert not kurulan
yanit(True); s.update(pawnio_ram=["A"], kapali=["ram", "fan"]); k.pawnio_yanit(True); assert s["kapali"] == ["fan"]    # yalnızca RAM soruldu
s["kapali"] = []; k.pawnio_yanit(False); assert s["kapali"] == ["ram"]
app.orgb_user_stopped = True; yanit(True); assert "orgb" not in yeniden; app.orgb_user_stopped = False                # kullanıcı durdurdu: açılmaz

r.FAN.stop = lambda wait=3.0: False                                             # fan süreci cevap vermedi: bu yolda da söylenir
assert "BIOS" in yanit(False, False, False)["uyari"] and yanit(True, False, True)["uyari"] == ""
r.FAN.stop = lambda wait=3.0: True
# kullanılan özellik soruda işaretli gelir: "Devam et" onu yanlışlıkla kapatmasın
s["fan_cfg"] = {}; app.zone_info = [z for z in app.zone_info if z["dtype"] != "DRAM"]; assert k.pawnio_secili() == [False, False, False]
s["fan_cfg"] = {"GPU": {"mode": "BIOS"}}; assert not k.pawnio_secili()[2]
s["fan_cfg"] = {"GPU": {"mode": "Sabit"}}; app.zone_info = [{"dtype": "DRAM"}]; assert k.pawnio_secili() == [True, False, True]
s["fan_cfg"] = {}; app.zone_info = []

# --- aynı anda iki istek: winget bir kez
bekle_ = threading.Event(); p.kur = lambda: kurulan.append(1) or bekle_.wait(5) and dict(kuruldu=True, yeniden=False, hata="")
kurulan.clear(); t = threading.Thread(target=k.pawnio_kur); t.start()
while not kurulan: time.sleep(0.01)
assert "sürüyor" in k.pawnio_kur()["hata"] and len(kurulan) == 1
bekle_.set(); t.join(5); assert not t.is_alive()
p.kur = lambda: 1 / 0
try: k.pawnio_kur()
except ZeroDivisionError: pass
p.kur = lambda: dict(kuruldu=True, yeniden=False, hata=""); assert k.pawnio_kur()["kuruldu"]                           # hata kilidi tutmaz

# --- Kurulum.bat PawnIO kurmaz
istenen = []
kurulum._openrgb_path = lambda: None; kurulum._winget = lambda: "winget"; kurulum.line = kurulum.head = lambda *a: None
kurulum._winget_install = lambda pkg, ad: istenen.append(pkg) or True
assert kurulum.install_openrgb() == [] and istenen == ["OpenRGB.OpenRGB"]

app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("PAWNIO TESTİ OK")
