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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v12_settings.json')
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




import json, math
def tgt(sub): return [t for t in app.scene_ui if sub in t["id"]][0]
def find(w, pred):
    out=[]
    for c in w.winfo_children():
        if pred(c): out.append(c)
        out+=find(c,pred)
    return out
ok=[]
# 1) LED noktaları kutunun içinde (fare, klavye, RAM, fan)
time.sleep(0.3)
for t in app.scene_ui:
    rr=r.dot_radius(t["pos"], t["box4"]); x,y,w,h=t["box4"]
    for px,py in t["pos"]:
        assert x-1e-6<=px-rr and px+rr<=x+w+1e-6 and y-1e-6<=py-rr and py+rr<=y+h+1e-6, (t["label"],rr)
box={"x":0,"y":0,"w":80,"h":110,"vertical":True}
pos=r.led_positions(9,None,box); rr=r.dot_radius(pos,(0,0,80,110)); assert rr*2<=110/9+1e-6
ok.append("LED noktaları cihaz kutusundan taşmıyor")
# 2) tek LED'li fan ortada, çok LED'li halka devam
pos,seq,rad,circ=r.fan_layout(1,{"x":0,"y":0,"w":100,"h":100},{"count":1,"ring":"Dış çerçeve"})
assert pos==[(circ[0][0],circ[0][1])]
pos,_,_,circ=r.fan_layout(12,{"x":0,"y":0,"w":100,"h":100},{"count":1,"ring":"Dış çerçeve"})
assert all(abs(math.hypot(px-circ[0][0],py-circ[0][1])-circ[0][2])<1e-6 for px,py in pos)
ok.append("LED_C2: tek LED fanın ortasında, fazlası halkada")
# 3) fanlarda başlangıç/yön karenin ortasına göre
zones,info=r.scan_devices(Client())
dled=[z for z in info if z["zone"]=="D_LED1"][0]["zid"]
cfg={dled:{"fan":{"on":True,"count":3,"ring":"Dış çerçeve","inner":0.4,"start":-90,"cw":True}}}
T=app._build_targets(Client(),zones,info,{dled},{dled},{},None,"Ayrı ayrı","Merkezden dışa",{k:dict(v) for k,v in app.layout.items()},cfg)
fd=T[0]; bx,by,bw,bh=fd["box4"]; mid=(bx+bw/2,by+bh/2)
dist=[math.hypot(px-mid[0],py-mid[1]) for px,py in fd["pos"]]
near=dist.index(min(dist)); far=dist.index(max(dist))
assert fd["uidx"][near]==0 and fd["uidx"][far]==fd["m"]-1, (fd["uidx"][near], fd["uidx"][far], fd["m"])
T=app._build_targets(Client(),zones,info,{dled},{dled},{},None,"Ayrı ayrı","Yukarıdan aşağı",{k:dict(v) for k,v in app.layout.items()},cfg)
fd=T[0]; ys=[py for _,py in fd["pos"]]; assert fd["uidx"][ys.index(min(ys))]==0 and fd["uidx"][ys.index(max(ys))]==fd["m"]-1
ok.append("fan karesi: merkezden dışa ve yönler karenin ortasına göre")
# 4) palet: Renk ekle aynı yükseklik + kilit rengi karosu
app._show_page("settings"); app._render_palette(); run_after(3)
kids=app.palette_flow.winfo_children(); assert app.palette_flow.equal_height
assert all(k._place.get("height") for k in kids) if hasattr(kids[0],"_place") else True
lt=app.lock_btn.master; assert lt._cls=="Frame" and lt.kw["bg"]==r.CARD2 and app.lock_btn.kw.get("width")==4
r.pick_color=lambda root, init, title="": (1,2,3); app._pick_lock_color(); assert app.lock_btn.kw["bg"]=="#010203"
ok.append("Renk ekle düğmesi palet karolarıyla aynı boyda, kilit rengi palet karosu")
# 5) renk seçici: HEX alanı sabit, pencere büyüyünce renk alanı oranlı büyür
cp=r.ColorPicker(root,(255,255,0)); assert cp.right.kw["width"]==150 and cp.rgb_lbl.kw["width"]==16
cp._base=(400,450); cp.resize_to(600,675); assert cp.SV==380 and cp.sv.kw["width"]==380+2*cp.PAD and cp.right.kw["height"]==380
cp._on_sv(types.SimpleNamespace(x=379+2*cp.PAD,y=0)); assert cp.rgb()==(255,255,0)      # paydaki köşe tıklaması = tam köşe
cp.resize_to(400,450); assert cp.SV==180                                   # doğal boyutta kare büyümez (açılışta büyüme hatası)
cp.resize_to(200,200); assert cp.SV==120
ok.append("renk seçici: sabit HEX alanı, oranlı büyüme")
# 6) cihazlar: gizli panel her zaman (Fan sayfası gibi)
app._show_page("devices"); app.dev_hidden_open=False; app._render_devices()
b=find(app.dev_inner, lambda c: c._cls=="Button" and "GİZLİ CİHAZLAR (0)" in str(c.kw.get("text")))
assert b and b[0].kw["bg"]==r.CARD2 and b[0]._box._gm=="grid"
ok.append("gizli cihazlar paneli Fan sayfasıyla aynı")
# 7) çakışan programlar: tespit, listeleme, kapatma, öncelik
class P:
    def __init__(s,pid,name): s.pid=pid; s.info={"name":name}; s.dead=False
procs=[P(11,"SteelSeriesGG.exe"),P(12,"SteelSeriesEngine.exe"),P(13,"RGBFusion.exe"),P(14,"explorer.exe"),P(15,"OpenRGB.exe")]
killed=[]
ps=types.ModuleType("psutil")
ps.process_iter=lambda attrs=None: [p for p in procs if not p.dead]
class Proc:
    def __init__(s,pid): s.pid=pid
    def terminate(s): killed.append(s.pid); [setattr(p,"dead",True) for p in procs if p.pid==s.pid]
    def kill(s): pass
    def nice(s,v=None): return 0
ps.Process=lambda pid=None: Proc(pid); ps.wait_procs=lambda pr,timeout=0: (pr,[]); ps.HIGH_PRIORITY_CLASS=128
sys.modules["psutil"]=ps
c=r.find_conflicts(); assert [x["app"] for x in c]==["Gigabyte RGB Fusion","SteelSeries GG"], c
app.conflicts=c; app._show_page("server"); app._update_server_page(); run_after(1)
rows=find(app.conf_box, lambda w: w._cls=="Button" and w.kw.get("text")=="Kapat"); assert len(rows)==2
assert find(app.conf_box, lambda w: w._cls=="Button" and w.kw.get("text")=="Hepsini kapat")
tk.messagebox.askyesno=lambda *a, **k: True
app._close_conflict("SteelSeries GG"); time.sleep(0.3); assert sorted(killed)==[11,12] and [x["app"] for x in app.conflicts]==["Gigabyte RGB Fusion"]
app._update_server_page(); assert len(find(app.conf_box, lambda w: w._cls=="Button" and w.kw.get("text")=="Kapat"))==1
# öncelik: çakışma varken değişmeyen kare sık sık tekrar yazılır
with app.lock: app.effect_cls=r.Static; app.instances={}
app.palette=[{"rgb":(9,9,9),"on":True}]; app._sync_palette(); time.sleep(0.4)
def writes(sec):
    with srv.lock: k0=len(srv.log)
    time.sleep(sec)
    with srv.lock: return [e for e in srv.log[k0:] if e[1]==1]
app.conflicts=[]; w0=len(writes(1.0))
app.s["priority_mode"]=True; app.conflicts=[{"app":"x","procs":[]}]; time.sleep(0.2); w1=len(writes(1.0))
print("  değişmeyen kare yazımı (klavye, 1 sn): çakışma yok =", w0, " çakışma var =", w1)
assert w0<=2 and w1>=7, (w0, w1)      # 1 sn'lik pencere canlı tutma yazımının sınırına denk gelirse 2 olur (Windows)
ok.append("çakışan programlar: bulma, listeleme, kapatma")
app.conflicts=[]
for th in ("Aydınlık","Mor"):
    app._apply_theme_name(th); run_after(2)
    for pg,_ in app.PAGES: app._show_page(pg); run_after(1)
ok.append("bütün sayfalar (sıkı Tk)")
for x in ok: print("  ✓", x)
print("V12 TESTLERİ OK")
