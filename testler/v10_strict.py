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
keys=["Key: Escape","Key: 1","Key: 2","Key: Q","Key: W","Key: A","Key: S","Key: Left Shift","Key: Space","Key: Enter"]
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

srv=FakeOpenRGB(delays={3:0.08, 4:0.03})       # RAM 80 ms, ekran kartı 30 ms donanım yazma süresi
sys.path.insert(0,os.environ.get('RGB_DIR',_PROG))
import rgb_studio as r
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v9_settings.json')
if os.path.exists(r.SETTINGS_FILE): os.remove(r.SETTINGS_FILE)
r.DEFAULTS["port"]=srv.port
r.App._launcher=lambda self: None
root=tk.Tk(); app=r.App(root)
def run_after(times=1):
    for _ in range(times):
        cbs=list(tk.AFTER); tk.AFTER.clear()
        for cb in cbs:
            if cb: cb()
time.sleep(2.0); run_after(2)
print("durum:", app.status.kw.get("text"))
print("cihazlar:", sorted((z["group"], z["title"], z["zone"], z["n"], z["slow"]) for z in app.zone_info))
assert any(z["zone"]=="D_LED1" and z["n"]==60 for z in app.zone_info)
assert [z for z in app.zone_info if z["dtype"]=="GPU"][0]["slow"]          # Direct modu yok -> yavaş kanal
# --- sayfalar
for pgk,_ in app.PAGES: app._show_page(pgk); run_after(1)
app._show_page("preview"); run_after(1)
assert app.preview_view.dots, "önizleme çizilmedi"
print("sahne kutuları:", [(t["label"], tuple(round(v) for v in t["box4"])) for t in app.scene_ui])

# --- 1) GECİKME: sabit kırmızıdan maviye geçiş her cihaza ne kadar sürede ulaşıyor (kuyruk yok mu?)
app.listbox.selection_set(app.list_map.index('b:Sabit renk')); app._on_effect()
app.palette=[{"rgb":(255,0,0),"on":True}]; app._sync_palette()
time.sleep(1.0)
with app.lock: app.effect_cls=r.RainbowWave; app.instances={}
time.sleep(2.0)                                   # 2 sn boyunca sürekli değişen efekt (eskiden kuyruk birikirdi)
with app.lock: app.effect_cls=r.Static; app.instances={}
app.palette=[{"rgb":(0,0,255),"on":True}]; t0=time.perf_counter(); app._sync_palette()
lat={}
deadline=t0+2
while time.perf_counter()<deadline and len(lat)<5:
    for dev in range(5):
        if dev in lat: continue
        t,cols=srv.last_color(dev)
        if t and t>t0 and cols and all(c==(0,0,255) for c in cols[-4:]): lat[dev]=(t-t0)*1000
    time.sleep(0.002)
names={0:"Anakart",1:"Klavye",2:"Fare",3:"RAM (80ms donanım)",4:"Ekran kartı (30ms)"}
for d,ms in sorted(lat.items()): print(f"  {names[d]:22} yeni renge geçiş: {ms:5.0f} ms")
assert len(lat)==5 and lat[0]<60 and lat[1]<60 and lat[2]<60 and lat[3]<250 and lat[4]<200, lat
# --- 2) birleşik akış + soldan sağa: klavye (solda) fareden (sağda) önce yanmalı
app.palette=[{"rgb":(255,255,255),"on":True}]; app._sync_palette()
app._set_flow("Birleşik"); app._set_direction("Soldan sağa")
with app.lock: app.effect_cls=r.Fill; app.instances={}
time.sleep(0.3)
tg={t["id"]:t for t in app.scene_ui}
kbid=[k for k in tg if "Keyboard" in k][0]; msid=[k for k in tg if "Logo" in k][0]
assert tg[kbid]["box4"][0] < tg[msid]["box4"][0]
# Fill: seviye 0'dan dolar -> belli bir anda klavye dolu, fare boş olmalı
seen=False
for _ in range(200):
    with app.lock: pv=dict(app.preview)
    k=sum(sum(c) for c in pv.get(kbid,[]))/max(1,len(pv.get(kbid,[]))); mo=sum(pv.get(msid,[(0,0,0)])[0])
    if k>600 and mo<100: seen=True; break
    time.sleep(0.01)
print("birleşik akış: klavye fareden önce doluyor:", seen); assert seen
# --- 3) tuş dalgası kasaya ulaşıyor mu: klavyede Q'ya bas, D_LED fanlarında dalga görünmeli
app._set_flow("Ayrı ayrı")
with app.lock: app.effect_cls=r.Static; app.instances={}
app.palette=[{"rgb":(0,0,0),"on":True},{"rgb":(255,0,0),"on":True}]; app._sync_palette()
app._set_reaction("kb","Tuş ışığı (dalga)"); time.sleep(0.4)
kl=[l for l in listeners.values() if 'on_press' in l.kw][0]
fanid=[k for k in tg if "D_LED1" in k][0]
kl.kw['on_press'](types.SimpleNamespace(name=None, vk=0x51, char='q')); tq=time.perf_counter()
reached=None
while time.perf_counter()-tq<1.3:
    with app.lock: pv=dict(app.preview)
    if max(max(c) for c in pv[fanid])>60: reached=time.perf_counter()-tq; break
    time.sleep(0.005)
print(f"tuş dalgası kasa fanına ulaştı: {reached and round(reached*1000)} ms sonra"); assert reached and reached>0.05
# --- 4) palet: ekle/kaldır/işaret
app.palette=[{"rgb":(255,0,0),"on":True},{"rgb":(0,255,0),"on":False},{"rgb":(0,0,255),"on":True}]; app._sync_palette()
assert app.params.colors==[(255,0,0),(0,0,255)]
app._palette_toggle(0, False); app._palette_toggle(2, False)
assert any(p["on"] for p in app.palette), "en az bir renk açık kalmalı"
app._render_palette(); run_after(1)
# --- 5) hız/parlaklık yüzdesi
app.speed_var.set(100); app.bright_var.set(40); app._on_sliders()
assert abs(app.params.speed-r.speed_from_pct(100))<1e-6 and app.params.speed>2.9 and app.brightness==0.4 and app.speed_lbl.kw["text"]=="%100" and app.bright_lbl.kw["text"]=="%40"
# --- 6) yerleşim aracı
app._layout_selected(msid); before=dict(app.layout[msid]); app._layout_tool("rotate"); app._layout_tool("reverse"); app._move_box(msid, 50, -20)
after=app.layout[msid]; assert after["vertical"]!=before["vertical"] and after["rev"]!=before.get("rev",False)
app._show_page("layout"); run_after(1); assert app.layout_view.dots
# --- 7) bölge diyaloğu, fan adlandırma, sistem sayfası
z=[z for z in app.zone_info if z["zone"]=="D_LED1"][0]; app._zone_dialog(z); time.sleep(0.2)
with app.lock: app.test=None
app._rename_fan("System Fan #1"); app._show_page("system"); run_after(1)
app._on_window_close(); run_after(2)
print("mesajlar:", [x[0] for x in messagebox.LOG])
print("V9 ARAYÜZ + MOTOR TESTİ OK")
