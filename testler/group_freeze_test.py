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

srv=FakeOpenRGB(delays={3:0.08, 4:0.03})       # RAM 80 ms, ekran kartı 30 ms donanım yazma süresi
sys.path.insert(0,os.environ.get('RGB_DIR',_PROG))

BINDS={}
_orig_bind=tk.Misc.bind
def _bind(self, seq=None, func=None, add=None):
    self._chk()
    if func: BINDS.setdefault(seq,[]).append((self,func))
    return "b"
tk.Misc.bind=_bind
import rgb_studio as r
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_gf.json')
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






import math, json

import math, json, traceback
errors=[]
def fire_configure(rounds=3):
    for _ in range(rounds):
        for w,f in list(BINDS.get("<Configure>",[])):
            if not w.winfo_exists(): continue
            try: f(types.SimpleNamespace(width=777, height=333, widget=w))
            except Exception as e: errors.append(traceback.format_exc())
        for _ in range(4):
            cbs=list(tk.AFTER); tk.AFTER.clear()
            for cb in cbs:
                try: cb and cb()
                except Exception as e: errors.append(traceback.format_exc())
    assert not tk.IDLE_LOOP, "boşta-iş döngüsü"
ram=[z["zid"] for z in app.zone_info if z["zone"]=="DRAM"][0]
gpu=[z["zid"] for z in app.zone_info if z["zone"]=="GPU"][0]
app._show_page("layout"); fire_configure()
r.ask_text=lambda *a, **k: "Grup A"
app._layout_select({ram,gpu}); app._group_selected(); fire_configure()
app._lay_tab("grup"); fire_configure(); app._lay_tab("ayar"); fire_configure()
app._layout_select({ram}); app._set_direction("Yukarıdan aşağı"); fire_configure()
app._make_group("Grup B",[ram]); fire_configure(); app._ungroup_selected(); fire_configure()
for g in list(app.layout_groups): app._delete_group(g["id"]); fire_configure()
app._make_group("Grup C",[ram,gpu]); app._store_preset("P"); app._load_preset("P"); fire_configure()
app._apply_theme_name("Aydınlık"); fire_configure(); app._show_page("layout"); fire_configure()
app._led_editor(ram); fire_configure(); app._led_win["close"](False); fire_configure()
time.sleep(0.5)
print("Configure olayları:", len(BINDS.get("<Configure>",[])), "bağlantı | hata:", len(errors))
if errors: print(errors[0][-1500:])
assert not errors
print("GRUP + CONFIGURE FIRTINASI TESTİ OK")
