import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, types, enum, time, threading, os
sys.path.insert(0, _os.path.join(_TEST,'stricttk')); sys.path.insert(0, _TEST)
import tkinter as tk
from tkinter import messagebox
from fake_server import FakeOpenRGB
class ZoneType(enum.IntEnum): SINGLE=0; LINEAR=1; MATRIX=2
class DeviceType(enum.IntEnum): MOTHERBOARD=0; DRAM=1; GPU=2; KEYBOARD=5; MOUSE=6
class RGBColor:
    def __init__(s,r,g,b): s.red,s.green,s.blue=r,g,b
class LED:
    def __init__(s,name): s.name=name
class Mode:
    def __init__(s,name): s.name=name
class Zone:
    def __init__(s,name,n,typ,mm=None,names=None):
        s.name=name; s.type=typ; s.matrix_map=mm; s.leds=[LED(x) for x in (names or [f"LED {i}" for i in range(n)])]
    def resize(s,n): s.leds=[LED(f"LED {i}") for i in range(n)]
class Dev:
    def __init__(s,i,name,typ,zones,loc,modes=("Direct","Static")):
        s.id=i; s.name=name; s.type=typ; s.zones=zones; s.metadata=types.SimpleNamespace(location=loc); s.modes=[Mode(m) for m in modes]
    @property
    def leds(s): return [l for z in s.zones for l in z.leds]
    @property
    def colors(s): return [RGBColor(1,2,3) for _ in s.leds]
    def set_custom_mode(s): pass
keys=["Key: Escape","Key: 1","Key: 2","Key: Q","Key: W","Key: A","Key: S","Key: Caps Lock","Key: Space","Key: Enter"]
mm=[[0,1,2,None],[3,4,None,9],[5,6,None,None],[7,8,None,None]]
kb=Zone('Keyboard',10,ZoneType.MATRIX,mm,keys)
d1=Zone('D_LED1',0,ZoneType.LINEAR); d2=Zone('D_LED2',0,ZoneType.LINEAR); c2=Zone('LED_C2',1,ZoneType.SINGLE)
mouse=Zone('Logo',1,ZoneType.SINGLE); ram=Zone('DRAM',8,ZoneType.LINEAR); gpu=Zone('GPU',4,ZoneType.LINEAR)
DEVS=[Dev(0,'B550 AORUS ELITE V2',DeviceType.MOTHERBOARD,[c2,d1,d2],"HID1"),
      Dev(1,'SteelSeries Apex 5',DeviceType.KEYBOARD,[kb],"HID2"),
      Dev(2,'SteelSeries Rival 5',DeviceType.MOUSE,[mouse],"HID3"),
      Dev(3,'ENE DRAM',DeviceType.DRAM,[ram],"I2C 0x58"),
      Dev(4,'Gigabyte RTX',DeviceType.GPU,[gpu],"I2C GPU",modes=("Static","Breathing"))]
class Client:
    def __init__(s,*a): s.devices=DEVS
    def update(s): pass
    def disconnect(s): pass
u=types.ModuleType('openrgb.utils'); u.RGBColor=RGBColor; u.ZoneType=ZoneType
m=types.ModuleType('openrgb'); m.OpenRGBClient=Client; m.utils=u
sys.modules['openrgb']=m; sys.modules['openrgb.utils']=u
listeners={}
class L:
    def __init__(s, **kw): s.kw=kw; listeners[len(listeners)]=s
    def start(s): pass
kbm=types.ModuleType('pynput.keyboard'); kbm.Listener=L
msm=types.ModuleType('pynput.mouse'); msm.Listener=L
pn=types.ModuleType('pynput'); pn.keyboard=kbm; pn.mouse=msm
sys.modules.update({'pynput':pn,'pynput.keyboard':kbm,'pynput.mouse':msm})

srv=FakeOpenRGB()
sys.path.insert(0,os.environ.get('RGB_DIR',_PROG))
import rgb_studio as r
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_yeni_motor.json')
if os.path.exists(r.SETTINGS_FILE): os.remove(r.SETTINGS_FILE)
r.DEFAULTS["port"]=srv.port
r.App._launcher=lambda self: None
# Yeni (HTML) arayüz: App Tk'siz kurulunca motor ve arka plan iş parçacıkları hatasız çalışır
def _tk_yok(*a, **k): raise AssertionError("Tk açıldı")
tk.Tk = _tk_yok
hatalar=[]
threading.excepthook=lambda a: hatalar.append(repr(a.exc_value))
r.OUTPUTS.start=lambda *a, **k: None
app=r.App.headless(); app._start_background()
time.sleep(2.0)
app._select_many([z["zid"] for z in app.zone_info] or [], True) if app.zone_info else None
olaylar=[]
while not app.uiq.empty(): olaylar.append(app.uiq.get())
print("olaylar:", sorted({k for k,_ in olaylar}))
devs=[d for k,d in olaylar if k=="devices"]
assert devs and len(devs[-1])>=5, "motor cihazları taramadı"
with app.lock: app.sel=set(z["zid"] for z in devs[-1])
app.wake.set(); time.sleep(2.5)
print("motor:", app.engine_fps, "cihazlar:", app.dev_fps)
assert app.engine_fps >= 120 and max(app.dev_fps.values()) >= 100, (app.engine_fps, app.dev_fps)
# Kopru: bütün sayfaların durumu JSON'a çevrilir; Işıklar sayfasının işleri (seçim, grup, mod, taşıma, şema) çalışır
import json
k=r.Kopru(app)
for ad in ("durum","isiklar","cihazlar","sunucu","sistem","sahne"): json.dumps(getattr(k,ad)())
g=k.sahne(); ids=[b["id"] for b in g["kutular"]]
assert len(ids)>=5 and all(len(b["pos"])>=1 and len(b["kutu"])==4 for b in g["kutular"]), g
for b in g["kutular"]:               # noktalar kutunun dışına / başlığa taşmaz (13.0: fan halkasının üstü taşıyordu)
    x,y,w,h=b["kutu"]; assert all(x-.2<=px-b["r"] and px+b["r"]<=x+w+.2 and y-.2<=py-b["r"] and py+b["r"]<=y+h+.2 for px,py in b["pos"]), b
v=k.sec(ids[:2]); assert set(v["secili"])==set(ids[:2]), v["secili"]
k.gruptan_cikar()                # grupsuz seçimde hata vermez (12.20'de lay_tab yüzünden çöküyordu)
v=k.grupla(); assert len(v["gruplar"])==1 and set(v["gruplar"][0]["uyeler"])==set(ids[:2]), v["gruplar"]
gid=v["gruplar"][0]["id"]; assert k.grup_ad(gid,"Masa")["gruplar"][0]["ad"]=="Masa"
mod=v["bolumler"][-1]["modlar"][0]["k"]; v=k.mod_uygula(mod); assert v["hedef"]==mod, (mod, v["hedef"])
x0,y0=g["kutular"][0]["kutu"][:2]; k.tasi(ids[:1], 10, 5)
b=[b for b in k.sahne()["kutular"] if b["id"]==ids[0]][0]["kutu"]; assert (round(b[0]-x0), round(b[1]-y0))==(10,5), (b, x0, y0)
v=k.sema_kaydet("Deneme"); assert [s["ad"] for s in v["semalar"]]==["Deneme"]
assert k.grup_dagit(gid)["gruplar"]==[]
assert len(k.sema_yukle("Deneme")["gruplar"])==1 and k.sema_sil("Deneme")["semalar"]==[]
k.kaydirici("hiz", 40, True); assert k.isiklar()["hiz"]==40
# telefondaki cihaz seçimi (13.16): bolgeler listesi, seçiliye uygulanan mod yalnızca o cihazın modu olur
v=k.sec([]); bl=[b["id"] for b in v["bolgeler"]]; assert set(bl)>=set(ids[:2]) and all(b["ad"] for b in v["bolgeler"]), v["bolgeler"]
genel=v["mod"]; mod2=next(m["k"] for b in v["bolumler"] for m in b["modlar"] if m["k"]!=genel)
v=k.sec(bl[:1]); assert v["secili"]==bl[:1]
v=k.mod_uygula(mod2); assert v["hedef"]==mod2 and v["mod"]==genel and app.zone_modes.get(bl[0])==mod2, (v["hedef"], v["mod"])
k.mod_uygula(genel); k.sec([]); assert bl[0] not in app.zone_modes
v=k.tepki_sure("ms", 99); assert v["tepki"]["sure"]["ms"]==[10.0, True] and app.react_time=={"kb": None, "ms": 10.0}       # 13.20: tuş ışığının süresi
v=k.tepki_sure("ms", 0); assert v["tepki"]["sure"]["ms"]==[.6, False] and r.react_life(r.KB_WAVE)==1.8 and r.react_life(r.KB_WAVE, 3)==3
assert r.lock_flash_power(0)==r.lock_flash_power(.4)==1 and 0<r.lock_flash_power(.7)<1 and r.lock_flash_power(2)==0
assert "sec" in r.IZINLI and "sahne" not in r.IZINLI
assert k.akis("Birleşik")["akis"]=="Birleşik" and k.yon(r.DIRECTIONS[0])["yon"]==r.DIRECTIONS[0]
k.sahne_ac(True); time.sleep(0.3); kare=k._kare(); json.dumps(kare)
assert set(kare["k"])>=set(ids[:1]) and all(len(h)%6==0 for h in kare["k"].values()), kare
lb=k.led_bilgi(ids[0]); json.dumps(lb); assert len(lb["frac"])==len(lb["adlar"]); k.led_bitir(lb["id"], False)
assert k.guc(False) is False; time.sleep(0.5)
# --- 13.4: sahne büyür (cihazların kapladığı yerden küçülemez), kaydırıcının en küçük / en büyük ucu
g = k.alan(1500, 900); assert (g["en"], g["boy"]) == (1500, 900) and app.s["scene_size"] == [1500.0, 900.0], g["en"]
enson = max(b["kutu"][0] + b["kutu"][2] for b in g["kutular"])
assert k.alan(10, 10)["en"] >= max(1000, enson) and r.SCENE[1] >= 620                     # varsayılandan da küçülmez
k.alan(1500, 900); kutu0 = k.sahne()["kutular"][0]
k.tasi([kutu0["id"]], 5000, 0)
assert abs(max(b["kutu"][0] + b["kutu"][2] for b in k.sahne()["kutular"] if b["id"] == kutu0["id"]) - 1500) < 1, "kutu yeni alanın kenarına kadar taşınır"
k.alan(1000, 620)
v = k.yuzde100({"speed_ms": 200, "speed_min_ms": 2000, "bright": 80, "bright_min": 20, "intensity_ms": 100, "intensity_min_ms": 1000})
assert v["yuzde100"]["speed_min_ms"] == 2000 and app.s["slider_max"]["bright_min"] == 20
assert abs(r.speed_from_pct(100) - 5.0) < 1e-6 and abs(r.speed_from_pct(1) - 0.5) < 1e-6
assert abs(r.bright_from_pct(0) - 0.2) < 1e-6 and abs(r.bright_from_pct(100) - 0.8) < 1e-6 and abs(r.bright_from_pct(50) - 0.5) < 1e-6
assert abs(r.intensity_tau(100) - 0.1) < 1e-6 and abs(r.intensity_tau(1) - 1.0) < 1e-6 and 0.1 < r.intensity_tau(50) < 1.0
assert k.yuzde100({"speed_ms": 500, "speed_min_ms": 100})["yuzde100"]["speed_min_ms"] == 500     # en küçük uç en büyüğü geçemez
k.yuzde100(None)
assert abs(r.speed_from_pct(1) - 1000 / 9990) < 1e-6 and r.intensity_tau(100) == 0 and abs(r.intensity_tau(1) - 1.8) < 1e-6    # varsayılan: eski davranış
assert r.set_slider_max({"speed_ms": 400})["speed_min_ms"] == 12000                           # eski kayıt: %1 = otuzda bir
k.yuzde100(None)
assert not hasattr(k, "eski_arayuz")
app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("YENİ ARAYÜZ MOTOR TESTİ OK"); sys.stdout.flush()
os._exit(0)
