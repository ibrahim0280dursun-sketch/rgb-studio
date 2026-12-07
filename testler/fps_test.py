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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_fps.json')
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
app._select_many([z["zid"] for z in app.zone_info], True)      # cihazlar varsayılan olarak seçili değil
time.sleep(3.0); run_after(2)
# 12.19: motor 144 kare/sn (Windows'ta bekleme 15,6 ms adımlıydı: 50 isteyen döngü 33'te kalıyordu)
print("motor:", app.engine_fps, "cihazlar:", app.dev_fps)
assert r.FPS == 144
assert app.engine_fps >= 130, app.engine_fps
kb=[z for z in app.zone_info if z["dtype"]=="KEYBOARD"][0]; gpu=[z for z in app.zone_info if z["dtype"]=="GPU"][0]
assert app.dev_fps[kb["dev_index"]] >= 110, app.dev_fps            # hızlı cihaz karelerin hepsini alır
assert app.dev_fps[gpu["dev_index"]] <= 22, app.dev_fps            # yavaş kanal 20 kare sınırında kalır
assert "kare/sn" in app._dev_info_text(kb)
# Sistem > Kare hızı: seçenekler ve seçilen hızın motora ulaşması
assert r.FPS_CHOICES == (30, 60, 144, 165, 244) and app.fps == 144
app._show_page("system"); run_after(1)
app._set_fps(30); time.sleep(2.5)
print("30 seçilince motor:", app.engine_fps); assert 27 <= app.engine_fps <= 31 and app.s["fps"] == 30
app._set_fps(244); time.sleep(2.5)
print("244 seçilince motor:", app.engine_fps); assert app.engine_fps >= 215, app.engine_fps
app.running=False; app.wake.set()
print("FPS TESTİ OK"); sys.stdout.flush()
os._exit(0)
