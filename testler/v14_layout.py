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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v14_settings.json')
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
def find(w, pred):
    out=[]
    for c in w.winfo_children():
        if pred(c): out.append(c)
        out+=find(c,pred)
    return out
def tgt(sub): return [t for t in app.scene_ui if sub in t["id"]][0]
def wait_for(cond, sec=2.0):
    t0=time.time()
    while time.time()-t0<sec:
        try:
            if cond(): return True
        except (IndexError, KeyError):    # motor sahneyi henüz kurmadı
            pass
        time.sleep(0.02)
    return False
ok=[]
zid=lambda name: [z for z in app.zone_info if z["zone"]==name][0]["zid"]
ram=[z["zid"] for z in app.zone_info if z["zone"]=="DRAM"][0]; gpu=zid("GPU"); kb=zid("Keyboard"); c2=zid("LED_C2")
app._show_page("layout"); run_after(2)
assert wait_for(lambda: tgt(ram) and tgt(kb), 5), "motor sahneyi kurmadı"   # yeni seçilen cihazlar sahnede
sv=app.layout_view; sv.invalidate(); sv.draw(app.scene_ui, app.preview)
s_,ox,oy=sv.geo
def center_of(z):
    x,y,w,h=tgt(z)["box4"]; return ox+(x+w/2)*s_, oy+(y+h/2)*s_
def ev(x,y,ctrl=False): return types.SimpleNamespace(x=x,y=y,state=4 if ctrl else 0)
# 1) Ctrl ile çoklu seçim + seçim kutucuğu
sv._press(ev(*center_of(ram))); sv._release(ev(*center_of(ram)))
assert app.layout_multi=={ram}
sv._press(ev(*center_of(gpu),ctrl=True)); assert app.layout_multi=={ram,gpu}
x,y,w,h=tgt(kb)["box4"]; c0=sv._chk_rect(ox+x*s_, oy+y*s_); cx,cy=(c0[0]+c0[2])/2, (c0[1]+c0[3])/2   # başlık kartındaki kutucuk
sv._press(ev(cx,cy)); assert app.layout_multi=={ram,gpu,kb}, app.layout_multi
sv._press(ev(cx,cy)); assert app.layout_multi=={ram,gpu}
assert "2 cihaz seçili" in app.layout_sel_lbl.kw["text"]
ok.append("Ctrl + tıklama ve seçim kutucuğuyla çoklu seçim")
# 2) seçilileri birlikte sürükle
b0={z:dict(app.layout[z]) for z in (ram,gpu)}
px,py=center_of(ram); sv._press(ev(px,py)); sv._motion(ev(px+30*s_,py+10*s_)); sv._release(ev(px+30*s_,py+10*s_))
assert all(abs(app.layout[z]["x"]-b0[z]["x"]-30)<1e-6 and abs(app.layout[z]["y"]-b0[z]["y"]-10)<1e-6 for z in (ram,gpu))
assert app.layout_multi=={ram,gpu}
ok.append("seçililer birlikte taşınıyor")
# 3) seçililere ayrı başlangıç ve yön
app._set_flow("Ayrı ayrı"); app._set_direction("Soldan sağa")         # (seçim var -> seçililere)
app._layout_select(set()); app._set_direction("Merkezden dışa")       # genel
assert app.direction=="Merkezden dışa" and app.layout[ram]["dir"]=="Soldan sağa" and app.layout[gpu]["dir"]=="Soldan sağa"
assert wait_for(lambda: tgt("DRAM")["label"].endswith("yön: soldan sağa"))
zones,info=r.scan_devices(Client())
T=app._build_targets(Client(),zones,info,{z["zid"] for z in info},set(),{},None,"Ayrı ayrı","Merkezden dışa",
                     {k:dict(v) for k,v in app.layout.items()},{})
tr=[t for t in T if t["id"]==ram][0]; assert tr["dir"]=="Soldan sağa" and tr["uidx"]==sorted(tr["uidx"]), tr["uidx"]
tk_=[t for t in T if t["id"]==kb][0]; assert tk_["dir"]=="Merkezden dışa"
app._layout_select({ram,gpu}); app._paint_flow(); assert "seçili 2 cihaz" in app.dir_title.kw["text"]
assert app.dir_btns["Soldan sağa"].base_bg==r.ACC and app.dir_reset_btn._gm=="pack"
app._clear_dir_override(); assert "dir" not in app.layout[ram]
ok.append("seçili cihazlara ayrı başlangıç ve yön, genel yöne dönüş")
# 4) gruplama: tek şerit, grubun yönü, sağ panelde sekme, şemaya kayıt
g=app._make_group("Kasa önü",[ram,gpu])
assert app.layout_groups[0]["members"]==[ram,gpu] and app.lay_tab_btns["grup"].kw["text"].startswith("Seçim")
app._layout_select({ram}); app._set_direction("Yukarıdan aşağı"); assert app.layout_groups[0]["dir"]=="Yukarıdan aşağı"
T=app._build_targets(Client(),zones,info,{z["zid"] for z in info},set(),{},None,"Ayrı ayrı","Merkezden dışa",
                     {k:dict(v) for k,v in app.layout.items()},{})
tr=[t for t in T if t["id"]==ram][0]; tg=[t for t in T if t["id"]==gpu][0]
assert tr["gid"]==tg["gid"]==g["id"] and tr["m"]==tg["m"]==r.VIRTUAL
ry=sum(p[1] for p in tr["pos"])/len(tr["pos"]); gy=sum(p[1] for p in tg["pos"])/len(tg["pos"])
assert (ry<gy)==(max(tr["uidx"])<min(tg["uidx"])), "grupta üstteki cihaz önce yanmalı"
assert wait_for(lambda: "grup: Kasa önü" in tgt("DRAM")["label"])
with app.lock: app.effect_cls=r.RainbowWave; app.instances={}
time.sleep(0.3); assert any(k.startswith("_grup:") for k in app.instances)
app._lay_tab("grup"); run_after(1); assert app.lay_tabs["grup"]._gm=="grid" and app.lay_tabs["ayar"].__dict__.get("_gm") in ("grid",None)
assert find(app.group_box, lambda c: c._cls=="Button" and c.kw.get("text")=="Dağıt")
app._select_group(g["id"]); assert app.layout_multi=={ram,gpu}
app._store_preset("Gruplu"); app._delete_group(g["id"]); assert not app.layout_groups
app._load_preset("Gruplu"); assert app.layout_groups and app.layout_groups[0]["name"]=="Kasa önü"
sv.invalidate(); sv.draw(app.scene_ui, app.preview)
app._ungroup_selected(); assert not app.layout_groups
ok.append("gruplama: tek şerit, grup yönü, Gruplar sekmesi, şemaya kayıt")
# 5) LED yerleşimi: ⚙ ile açılır, şablon, sürükle, cihazda LED gösterme, vazgeç / kaydet, döndür
app._layout_select(set()); sv.invalidate(); sv.draw(app.scene_ui, app.preview); s_,ox,oy=sv.geo
x,y,w,h=tgt("DRAM")["box4"]; g0=sv._gear_rect(ox+x*s_, oy+y*s_, w*s_); gx,gy=(g0[0]+g0[2])/2, (g0[1]+g0[3])/2
sv._press(ev(gx,gy)); run_after(1)
L=app._led_win; assert len(L["frac"])==8
L["template"]("mouse"); assert app.layout[ram]["custom_pos"][0]==[0.5,0.08]
X,Y=L["to_canvas"](*L["frac"][3]); L["press"](types.SimpleNamespace(x=X,y=Y)); assert app.led_probe==(ram,3)
L["motion"](types.SimpleNamespace(x=X-40,y=Y)); L["release"](types.SimpleNamespace(x=X-40,y=Y))
assert app.layout[ram]["custom_pos"][3][0] < 0.9
assert wait_for(lambda: tgt("DRAM")["label"].endswith("özel LED yerleşimi"))
with app.lock: pv=list(app.preview[ram])
assert pv[3]==(255,255,255) and pv[0]==(18,18,18), pv
bx,by,bw,bh=tgt("DRAM")["box4"]; p0=tgt("DRAM")["pos"][0]; assert abs(p0[0]-(bx+0.5*bw))<1e-6 and abs(p0[1]-(by+0.08*bh))<1e-6
L["close"](False); assert "custom_pos" not in app.layout[ram] and app.led_probe is None
app._led_editor(ram); L=app._led_win; L["template"]("mouse"); L["close"](True)
cp=list(app.layout[ram]["custom_pos"]); app._layout_select({ram}); app._layout_tool("rotate")
assert app.layout[ram]["custom_pos"][0]==[1-cp[0][1], cp[0][0]]
T=app._build_targets(Client(),zones,info,{z["zid"] for z in info},set(),{},None,"Ayrı ayrı","Yukarıdan aşağı",
                     {k:dict(v) for k,v in app.layout.items()},{})
tr=[t for t in T if t["id"]==ram][0]; assert tr["custom"] and tr["dir"]=="Yukarıdan aşağı"
assert tr["uidx"][tr["pos"].index(min(tr["pos"],key=lambda p:p[1]))]==0
ok.append("LED yerleşimi: ⚙, fare şablonu, sürükle, LED'i cihazda gösterme, vazgeç/kaydet, döndürme")
for th in ("Aydınlık","Mor"):
    app._apply_theme_name(th); run_after(2)
    for pg,_ in app.PAGES: app._show_page(pg); run_after(2)
    for k in ("ayar","grup","sema"): app._lay_tab(k); run_after(1)
for x in ok: print("  ✓", x)
print("V14 YERLEŞİM TESTLERİ OK")
