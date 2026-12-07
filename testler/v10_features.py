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


import json
def preview_of(sub):
    with app.lock: pv=dict(app.preview); sc=list(app.scene_ui)
    tid=[t["id"] for t in sc if sub in t["id"]][0]
    return pv[tid], [t for t in sc if t["id"]==tid][0]
def tgt(sub):
    return [t for t in app.scene_ui if sub in t["id"]][0]
ok=[]
# 1) mod listesi: seçimde kaydırma yerinde kalmalı
lb=app.listbox; lb.yview_moveto(0.37); lb._seen=None
idx=app.list_map.index("b:Okyanus"); lb.selection_set(idx); app._on_effect()
assert app.mode_key=="b:Okyanus" and abs(lb.yview()[0]-0.37)<1e-9 and lb._seen is None, (lb.yview(), lb._seen)
ok.append("seçimde kaydırma sabit")
# 2) favori: üstte FAVORİLER bölümü + listedeki yeri korunur
app._toggle_favorite()
assert app.list_map[1]=="b:Okyanus" and app.list_map.count("b:Okyanus")==2 and abs(lb.yview()[0]-0.37)<1e-9
assert "★" in lb.items[app.list_map.index("b:Okyanus", 2)]
ok.append("favoriler üstte, yerinde de duruyor")
# 3) kendi modum: kaydet -> MODLARIM ışık ve şarkı modları arasında, adlandır, sil
app.palette=[{"rgb":(1,2,3),"on":True},{"rgb":(4,5,6),"on":True}]; app._sync_palette()
m=app._add_custom_mode("Gece mavisi","Okyanus")
heads=[(i,lb.items[i]) for i,k in enumerate(app.list_map) if k is None and lb.items[i]]
names=[h for _,h in heads]; assert names.index("✦  MODLARIM")==names.index("IŞIK MODLARI")+1 and names[-1].startswith("♪"), names
assert app.mode_key=="c:"+m["id"] and "Gece mavisi" in app.mode_badge.kw["text"]
app.palette=[{"rgb":(200,0,0),"on":True}]; app._sync_palette()
app._apply_mode("b:Sabit renk"); app._apply_mode("c:"+m["id"])
assert app.palette[0]["rgb"]==(1,2,3), "kendi mod kaydedilen renkleri yüklemeli"
app._update_custom_mode(m["id"],"Gece",True); assert app._custom("c:"+m["id"])["name"]=="Gece"
app._toggle_favorite(); app._remove_custom_mode(m["id"])
assert app.mode_key=="b:Okyanus" and "c:"+m["id"] not in app.favorites and "c:"+m["id"] not in app.list_map
ok.append("kendi mod: kaydet/yükle/adlandır/sil")
# 4) palet silme: renkler kaybolmaz, yeni renk eklenince görünür
app.palette=[{"rgb":(255,0,0),"on":True},{"rgb":(0,255,0),"on":True},{"rgb":(0,0,255),"on":True}]; app._sync_palette(); app._render_palette()
app._palette_remove(1); run_after(2)
tiles=[w for w in app.palette_flow.winfo_children() if w._cls=="Frame" and not hasattr(w, "button")]
assert len(tiles)==2 and [p["rgb"] for p in app.palette]==[(255,0,0),(0,0,255)]
r.pick_color=lambda root, init, title="": (10,200,30)
app._palette_add(); run_after(2)
assert len([w for w in app.palette_flow.winfo_children() if w._cls=="Frame" and not hasattr(w, "button")])==3 and app.params.colors[-1]==(10,200,30)
ok.append("palet silme/ekleme")
# 5) tik kutusu: tıklayınca işaret görünür, kapatınca kalkar
v=tk.BooleanVar(value=False); hits=[]; tc=r.TickCheck(root, v, lambda: hits.append(v.get()), "deneme")
tc._click(); run_after(20); assert v.get() and tc.on and tc.box.kw["bg"]==r.ACC; tc._click(); assert not v.get() and hits==[True,False]
ok.append("tik kutusu")
# 6) koyu renk seçici
cp=r.ColorPicker(root,(255,0,0)); cp._on_hue(types.SimpleNamespace(x=5,y=60)); cp._on_sv(types.SimpleNamespace(x=179,y=0))
cp.hexvar.set("#00ff80"); cp._ok(); assert cp.result==(0,255,128), cp.result
ok.append("koyu renk seçici")
# 7) yoğunluk: %30'da renk geçişi yumuşak, %100'de anında
with app.lock: app.effect_cls=r.Static; app.instances={}
app.palette=[{"rgb":(255,0,0),"on":True}]; app._sync_palette(); app.intensity_var.set(30); app._on_sliders(); time.sleep(1.5)
app.palette=[{"rgb":(0,0,255),"on":True}]; app._sync_palette(); time.sleep(0.12)
c=preview_of("DRAM")[0][0]; assert 20<c[2]<250 and c[0]>5, c
time.sleep(2.5); c=preview_of("DRAM")[0][0]; assert c[2]>245 and c[0]<20, c
app.intensity_var.set(100); app._on_sliders(); app.palette=[{"rgb":(255,0,0),"on":True}]; app._sync_palette(); time.sleep(0.1)
assert preview_of("DRAM")[0][0]==(255,0,0)
ok.append("yoğunluk")
# 8) yönler: ayrı ayrı + merkezden dışa -> tek sıra cihazlarda n/2'den iki yana (simetrik)
app._set_flow("Ayrı ayrı"); app._set_direction("Merkezden dışa"); time.sleep(0.2)
eng_targets=None
u=app._build_targets(Client(), *[None]*0) if False else None
ram=tgt("DRAM"); pos=ram["pos"]
with app.lock: pass
# motorun hedef bilgisini doğrudan hesapla
zones,info=r.scan_devices(Client())
T=app._build_targets(Client(),zones,info,set(z["zid"] for z in info),set(),{},None,"Ayrı ayrı","Merkezden dışa",
                     {k:dict(v) for k,v in app.layout.items()},{})
for t in T:
    if t["n"]>1 and not t["mat"] and not t["fan_on"]:
        assert t["uidx"]==t["uidx"][::-1] and min(t["uidx"])==t["uidx"][len(t["uidx"])//2], (t["label"],t["uidx"])
T2=app._build_targets(Client(),zones,info,set(z["zid"] for z in info),set(),{},None,"Ayrı ayrı","Sağdan sola",
                      {k:dict(v) for k,v in app.layout.items()},{})
d=[t for t in T2 if "DRAM" in t["id"]][0]; assert d["uidx"]==sorted(d["uidx"],reverse=True)
ok.append("yönler tüm tek sıra cihazlarda tutarlı (RAM uidx: %s)" % [t for t in T if "DRAM" in t["id"]][0]["uidx"])
# 9) ARGB fan halkası + sanal LED (LED_C2 -> 12 nokta)
dled=[z for z in app.zone_info if z["zone"]=="D_LED1"][0]["zid"]; lc2=[z for z in app.zone_info if z["zone"]=="LED_C2"][0]["zid"]
app._zone_live(dled, fan={"on":True,"count":3,"ring":"İç + dış","inner":0.4,"start":-90,"cw":True})
app._zone_live(lc2, vleds=12, fan={"on":True,"count":1,"ring":"Dış çerçeve","inner":0.4,"start":-90,"cw":True})
time.sleep(0.3)
td=tgt("D_LED1"); tl=tgt("LED_C2")
assert len(td["circles"])==3 and len(td["pos"])==60 and len(tl["pos"])==12 and len(tl["circles"])==1
T=app._build_targets(Client(),zones,info,set(z["zid"] for z in info),set(),{},None,"Ayrı ayrı","Merkezden dışa",
                     {k:dict(v) for k,v in app.layout.items()},{k:dict(v) for k,v in app.zone_cfg.items()})
fd=[t for t in T if t["id"]==dled][0]; assert set(fd["uidx"])=={0,5}, set(fd["uidx"])
fl=[t for t in T if t["id"]==lc2][0]; assert fl["n"]==12 and fl["pmap"]==[0]
ok.append("fan halkası (iç+dış) ve görünen LED sayısı")
# 10) kilit tuşları + tepki renkleri
r.read_lock_keys=lambda: {"caps":True,"num":False,"scroll":False}
app.lock_vars["caps"].set(True); app._set_lock("caps"); time.sleep(0.4)
kbv,_=preview_of("Keyboard"); assert kbv[keys.index("Key: Caps Lock")]==tuple(app.lock_color), kbv
app.react_colors=[(1,1,1),(9,9,9)]; app._save_react_colors(); app._set_reaction("kb","Renk değiştir"); time.sleep(0.4)
kl=[l for l in listeners.values() if 'on_press' in l.kw][0]
kl.kw['on_press'](types.SimpleNamespace(name="space", vk=None, char=None)); time.sleep(0.2)
assert app.params.colors[0] in [(1,1,1),(9,9,9)], app.params.colors
ok.append("Caps Lock göstergesi ve tepki renkleri")
# 11) şemalar
app._store_preset("Masa"); before=json.dumps(app.layout,sort_keys=True); app._move_box(dled, 100, 0)
app._set_flow("Birleşik"); app._load_preset("Masa")
assert json.dumps(app.layout,sort_keys=True)==before and app.flow=="Ayrı ayrı"
app._fav_preset("Masa"); app._store_preset("Arka"); assert [p["name"] for p in sorted(app.layout_presets,key=lambda p:(not p.get("fav"),r.tr_key(p["name"])))][0]=="Masa"
ok.append("yerleşim şemaları + favori")
# 12) fan gizleme + açılır panel + disk sıcaklığı
r.FAN.start=lambda: None
with r.FAN.lock:
    r.FAN.fans=[{"name":"CPU Fan","rpm":1200.0,"can_control":True,"kind":"cpu","target":30.0},
                {"name":"System Fan #1","rpm":0.0,"can_control":True,"kind":"case"}]
    r.FAN.temps={"CPU":50.0,"💾 Samsung SSD 980":41.0}; r.FAN.error=None
app._show_page("fan"); app._update_fan_page(); app._hide_fan("System Fan #1", True)
assert "System Fan #1" in app.s["hidden_fans"] and "GİZLİ FANLAR (1)" in app.hidden_btn.kw["text"]
app._toggle_hidden_panel(); assert "▾" in app.hidden_btn.kw["text"] and app.hidden_list._gm=="pack"
app._hide_fan("System Fan #1", False); assert "GİZLİ FANLAR (0)" in app.hidden_btn.kw["text"]
assert "Samsung SSD 980   41°C" in app.temp_lbl.kw["text"]; assert "\n" in app.temp_lbl.kw["text"] and "🖥  CPU" in app.temp_lbl.kw["text"]
ok.append("fan gizleme paneli + disk sıcaklığı")
# 13) sayfalar + diyaloglar (sıkı Tk)
for pg,_ in app.PAGES: app._show_page(pg); run_after(1)
app._update_server_page(); app._edit_mode()
z=[z for z in app.zone_info if z["zone"]=="D_LED1"][0]; app._zone_dialog(z); run_after(1)
with app.lock: app.test=None
ok.append("bütün sayfalar ve pencereler")
for x in ok: print("  ✓", x)
print("V10 ÖZELLİK TESTLERİ OK")
