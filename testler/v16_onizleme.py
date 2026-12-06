import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program")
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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v16_settings.json')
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
def wait_for(cond, t=5.0):
    end=time.time()+t
    while time.time()<end:
        try:
            if cond(): return True
        except (IndexError, KeyError): pass
        time.sleep(0.05); run_after(1)
    return False
ok=[]
# --- 1) Cihazlar sayfasında gizlenen cihaz önizlemede görünmez
ram=[z for z in app.zone_info if z["dtype"]=="DRAM"][0]["zid"]
app._hide_zone(ram, True); app._show_page("preview"); run_after(3)
assert ram not in app.preview_view.dots, "gizli cihaz önizlemede"
app._hide_zone(ram, False); app._show_page("preview"); run_after(3)
assert wait_for(lambda: ram in app.preview_view.dots), "geri gelen cihaz önizlemede yok"
ok.append("gizli cihaz önizlemede yok")
# --- 2) cihaza özel mod: seçili cihaza başka mod, diğerleri genel modda
gpu=[z for z in app.zone_info if z["dtype"]=="GPU"][0]["zid"]
kb=[z for z in app.zone_info if z["zone"]=="Keyboard"][0]["zid"]
glob_key=app.mode_key
other=[k for k in ("b:Statik renk","b:Nefes","b:Kalp atışı") if app._mode_cls(k) and k!=glob_key]
assert other, "deneme modu yok"
app._pv_toggle(gpu); assert app.preview_multi=={gpu}
app._apply_mode(other[0]); run_after(1)
assert app.zone_modes=={gpu: other[0]} and app.mode_key==glob_key, (app.zone_modes, app.mode_key)
assert app.zone_ov[gpu][1] is app._mode_cls(other[0])
time.sleep(0.4); run_after(2)
inst=[k for k in app.instances if k.startswith(gpu+":")]
assert inst, ("motor cihaza özel modu hesaplamıyor", list(app.instances)[:8])
# genel modu seçmek seçiliyi genel moda döndürür
app._apply_mode(glob_key); assert gpu not in app.zone_modes
app._apply_mode(other[0]); app._pv_reset_selected(); assert gpu not in app.zone_modes
ok.append("cihaza özel mod motorda ayrı hesaplanıyor")
# --- 3) gruplar: grup üyesine tıklamak bütün grubu seçer
app._pv_select({gpu, kb}); app._pv_group(); assert len(app.preview_groups)==1
app._pv_select(set()); app._pv_toggle(kb); assert app.preview_multi=={gpu, kb}
app._apply_mode(other[0]); assert app.zone_modes.get(gpu)==other[0] and app.zone_modes.get(kb)==other[0]
ok.append("grup birlikte seçiliyor ve mod alıyor")
# --- 4) şemalar: kaydet, değiştir, geri uygula
r.ask_text=lambda root, title, prompt, initial="": "Oyun"
app._pv_save_preset(); assert app.preview_presets[-1]["name"]=="Oyun"
app._pv_select({gpu, kb}); app._pv_ungroup(); app._pv_reset_selected(); assert not app.zone_modes and not app.preview_groups
app._pv_apply_preset("Oyun"); assert app.zone_modes.get(gpu)==other[0] and len(app.preview_groups)==1
app._pv_delete_preset("Oyun"); assert not app.preview_presets
app._pv_select(set(app.zone_modes)); app._pv_reset_selected(); app._pv_ungroup()
ok.append("şemalar kaydet / uygula / sil")
# --- 5) palet: 4 kare ve sıfırla (tek beyaz)
app._show_page("settings"); run_after(2)
pe=app.pal_editor; assert pe.tick and all(len(t.winfo_children())==4 for t in pe.tiles)
pe.reset(); assert app.palette==[{"rgb":(255,255,255),"on":True}] and len(pe.tiles)==1
ok.append("palet kareleri ve sıfırla")
# --- 6) tepki düğmeleri eşit genişlikte
ws={b.kw.get("width") for d in app.react_btns.values() for b in d.values()}
assert len(ws)==1 and None not in ws, ws
ok.append("tepki düğmeleri eşit genişlik")
# --- 7) yön sırası
assert tuple(r.DIRECTIONS)==("Aşağıdan yukarı","Yukarıdan aşağı","Sağdan sola","Soldan sağa","Merkezden dışa","Dıştan merkeze")
ok.append("yön sırası")
# --- 8) bölge penceresi: test rengi R/G/B ve Uygula testi kapatır
app._show_page("devices"); run_after(1)
z=[z for z in app.zone_info if z["zone"]=="D_LED1"][0]; app._zone_dialog(z); run_after(1)
win=[w for w in root.winfo_children() if w._cls=="Toplevel"][-1]
btn=lambda t: [x for x in find(win, lambda c: c._cls=="Button") if x.kw.get("text")==t][0]
btn("■  Yeşil").kw["command"](); assert app.test["rgb"]==(0,255,0)
time.sleep(0.3)
btn("Uygula").kw["command"](); assert app.test is None
btn("■  Mavi").kw["command"](); assert app.test and app.test["rgb"]==(0,0,255)
btn("Vazgeç").kw["command"](); assert app.test is None
ok.append("renk testi R/G/B, Uygula")
print("\n".join("  ✓ "+x for x in ok), flush=True)
print("V16 ÖNİZLEME VE ARAYÜZ TESTLERİ OK", flush=True)
app.running=False; os._exit(0)
