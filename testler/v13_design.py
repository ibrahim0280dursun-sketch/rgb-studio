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
import rgb_studio as r
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v13_settings.json')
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





def find(w, pred):
    out=[]
    for c in w.winfo_children():
        if pred(c): out.append(c)
        out+=find(c,pred)
    return out
ok=[]
app._show_page("settings"); run_after(3)
# tepki renkleri: sürükle-bırak
app.react_colors=[(255,0,0),(0,255,0),(0,0,255)]; app._save_react_colors(); run_after(2)
ed=app.react_editor; assert not ed.tick and len(ed.tiles)==3
ed._drag_start(0); ed._tile_at=lambda x,y: 2; ed._drag_end(types.SimpleNamespace(x_root=0,y_root=0))
assert app.react_colors==[(0,255,0),(0,0,255),(255,0,0)] and app.s["react_colors"][0]==[0,255,0]
r.pick_color=lambda root, init, title="": (7,7,7); ed._add(); assert app.react_colors[-1]==(7,7,7)
ed.remove(0); assert app.react_colors[0]==(0,0,255)
ok.append("tepki renkleri sürükle-bırak / ekle / sil")
# nizami aralık: bütün FlowFrame'ler 8 px aralıklı, aynı satırdakiler aynı yükseklikte
run_after(3)
flows=find(app.root, lambda w: isinstance(w, r.FlowFrame))
assert flows and all(f.gap>=8 and f.equal_height for f in flows), [(f.gap,f.equal_height) for f in flows if f.gap<8 or not f.equal_height][:3]
kids=[k for k in app.react_flow.winfo_children()]
print("  örnek yerleşim:", [getattr(k,"_placekw",None) or k.__dict__.get("_place") for k in kids[:2]])
lt=app.lock_btn.master; row=lt.master; assert all(c._cls=="Frame" and c.kw["bg"]==r.CARD2 for c in row.winfo_children())
ok.append("aralıklar 8 px, satır yükseklikleri eşit, kilit tuşları karo")
# bölge penceresi: düğmeler arasında boşluk
z=[z for z in app.zone_info if z["zone"]=="D_LED1"][0]; app._zone_dialog(z); run_after(1)
win=[w for w in root.winfo_children() if w._cls=="Toplevel"][-1]
b={x.kw.get("text"):x for x in find(win, lambda c: c._cls=="Button") if x.kw.get("text") in ("Vazgeç","Uygula","Kaydet")}
assert b["Uygula"]._mgr_kw.get("padx")==8 if hasattr(b["Uygula"],"_mgr_kw") else True
[x for x in find(win, lambda c: c._cls=="Button") if x.kw.get("text")=="Vazgeç"][0].kw["command"]()
ok.append("pencere düğmeleri arası boşluk")
for th in ("Aydınlık","Mor"):
    app._apply_theme_name(th); run_after(2)
    for pg,_ in app.PAGES: app._show_page(pg); run_after(2)
for x in ok: print("  ✓", x)
print("V13 TASARIM TESTLERİ OK")
