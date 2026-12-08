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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v11_settings.json')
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
ok=[]
# 1) tema: hazır temalar, yeni tema oluştur, uygula -> arayüz yeniden kurulur, sil
assert set(r.BUILTIN_THEMES)=={"Aydınlık","Karanlık","Mor"}
app._show_page("system"); run_after(2)
app._apply_theme_name("Aydınlık"); run_after(2)
assert r.IS_LIGHT and r.BG==r.BUILTIN_THEMES["Aydınlık"]["bg"] and app.root.kw["bg"]==r.BG and app.page=="system"
assert app.s["theme"]=="Aydınlık" and app.preview_view.canvas.kw["bg"]==r.CANVAS_BG
cols=dict(r.BUILTIN_THEMES["Karanlık"]); cols["accent"]="#ff0066"
app._save_user_theme(None,"Gece pembesi",cols); app._apply_theme_name("Gece pembesi"); run_after(2)
assert r.ACC=="#ff0066" and app.theme_tab=="mine" and app.s["user_themes"][0]["name"]=="Gece pembesi"
app._theme_editor("Gece pembesi"); run_after(1)
app._remove_user_theme("Gece pembesi"); run_after(2)
assert app.s["theme"]=="Mor" and r.ACC==r.BUILTIN_THEMES["Mor"]["accent"] and not app.user_themes
app._set_theme_tab("builtin"); run_after(1)
ok.append("temalar: hazır / kendi temam / uygula / sil")
# 2) kenar menü daralır
app._toggle_sidebar(); run_after(2)
assert app.s["sidebar_collapsed"] and app.nav["preview"].kw["text"]=="💡" and app.power_btn.kw["text"]=="⏻"
app._toggle_sidebar(); run_after(2); assert app.nav["preview"].kw["text"].endswith("Önizleme")
ok.append("daraltılabilir menü")
# 3) beyaz tutamaklı kaydırıcı
v=tk.IntVar(value=10); hits=[]; sc=r.ModernScale(root, v, 0, 100, lambda: hits.append(v.get()))
sc._drag(types.SimpleNamespace(x=11+ (900-22)//2, y=5)); assert 48<=v.get()<=52 and hits, v.get()
sc.set_enabled(False); sc._drag(types.SimpleNamespace(x=11, y=5)); assert 48<=v.get()<=52
sc.set_range(1, 20); assert v.get()==20
ok.append("modern kaydırıcı (beyaz tutamak, aralık, kilit)")
# 4) palet sürükle-bırak sırası
app.palette=[{"rgb":(255,0,0),"on":True},{"rgb":(0,255,0),"on":True},{"rgb":(0,0,255),"on":True}]
app._sync_palette(); app._render_palette(); app._palette_move(0,2)
assert [p["rgb"] for p in app.palette]==[(0,255,0),(0,0,255),(255,0,0)] and app.params.colors[0]==(0,255,0)
pe=app.pal_editor; pe._drag_start(2); pe._tile_at=lambda x,y: 0; pe._drag_end(types.SimpleNamespace(x_root=0,y_root=0))
assert [p["rgb"] for p in app.palette]==[(255,0,0),(0,255,0),(0,0,255)]
ok.append("palet sürükle-bırak")
# 5) kaydırıcı açıklaması değişir + yoğunluk eşit ölçek
app._show_page("settings"); app._on_sliders(src="bright"); assert app.slider_info_lbl.kw["text"].startswith("Parlaklık")
app._on_sliders(src="intensity"); assert app.slider_info_lbl.kw["text"].startswith("Yoğunluk")
taus=[r.intensity_tau(p) for p in (10,20,30,40,50,60,70,80,90)]
ratios=[a/b for a,b in zip(taus,taus[1:])]; assert max(ratios)/min(ratios)<1.01 and r.intensity_tau(100)==0
assert r.intensity_tau(80) > 2.0*r.intensity_tau(95), (r.intensity_tau(80), r.intensity_tau(95))
ok.append("kaydırıcı açıklaması + eşit yoğunluk ölçeği (%%80=%.3f sn, %%50=%.3f sn)" % (r.intensity_tau(80), r.intensity_tau(50)))
# 6) mod düzenleyici: kendi ayarları, Ayarlar sayfasını kullanmaz
r.pick_color=lambda root, init, title="": (10,200,30)
app._apply_mode("b:Okyanus"); app.bright_var.set(40); app._on_sliders()
win=app._mode_editor(None,"Okyanus","Benim okyanus",{"palette":[{"rgb":[1,2,3],"on":True}],"speed":1.0,"intensity":100,"brightness":100})
run_after(1)
def find(w, pred):
    out=[]
    for c in w.winfo_children():
        if pred(c): out.append(c)
        out+=find(c,pred)
    return out
scales=find(win, lambda c: isinstance(c, r.ModernScale)); assert len(scales)==3, len(scales)
scales[1].var.set(70)
pes=find(win, lambda c: isinstance(c, r.PaletteEditor)); pes[0]._add()
save=[b for b in find(win, lambda c: c._cls=="Button") if b.kw.get("text")=="Kaydet"][0]; save.kw["command"](); run_after(1)
m=app._custom(app.mode_key); assert m and m["name"]=="Benim okyanus" and m["brightness"]==70
assert [c["rgb"] for c in m["palette"]]==[[1,2,3],[10,200,30]] and app.bright_var.get()==70
# Düzenle: mevcut mod kendi değerleriyle açılır
win=app._edit_mode() or None
ok.append("mod düzenleyici (kendi palet/hız/parlaklık/yoğunluk)")
# 7) şarkı modları: bas / tiz sürümleri + duyarlılık / hassasiyet
music=[k for k in app.list_map if k and k.startswith("b:") and getattr(app._mode_cls(k),"needs_audio",False)]
assert len(music)==3*len(r.MUSIC_EFFECTS) and "b:Ritim yıldızı spektrumu|Bas" in music
assert app._mode_name("b:Nabız|Tiz")=="Nabız (tiz)" if app._mode_cls("b:Nabız|Tiz") else True
k="b:%s|Tiz" % r.MUSIC_EFFECTS[0].name; app._apply_mode(k); assert app.params.focus=="Tiz"
assert app._mode_cls("b:Okyanus|Bas") is None
win=app._mode_editor(None, r.MUSIC_EFFECTS[0].name, "Bas kalbi", {"palette":[{"rgb":[255,0,0],"on":True}],"focus":"Bas","sens":1.5,"thr":1.3})
run_after(1)
sc5=find(win, lambda c: isinstance(c, r.ModernScale)); assert len(sc5)==5
sc5[3].var.set(200); sc5[4].var.set(len(r.THR_STEPS))
[b for b in find(win, lambda c: c._cls=="Button") if b.kw.get("text")=="Kaydet"][0].kw["command"](); run_after(1)
m=app._custom(app.mode_key); assert m["focus"]=="Bas" and m["sens"]==2.0 and m["thr"]==r.THR_STEPS[0]
assert app.params.focus=="Bas" and app.params.sens==2.0
# analizör: odak / duyarlılık / eşik
A=r.AudioAnalyzer(); A.updated=time.perf_counter(); A.state={"level":0.2,"bass":0.4,"mid":0.1,"treble":0.05,"bands":[i/16 for i in range(16)]}
A.ev["treble"]["count"][0]=3; A.ev["treble"]["time"][0]=time.perf_counter()
sb=A.snapshot("Bas",2.0,1.5); st=A.snapshot("Tiz",1.0,1.2); sa=A.snapshot()
assert abs(sb["level"]-0.8)<1e-9 and st["beats"]==3 and st["beat"]>0.9 and sa["beats"]==0 and sa["level"]==0.2
assert sb["bands"][0]==sb["bands"][1]==0.0 and st["bands"][0]==0.5
ok.append("şarkı modları: bas/tiz sürümleri, duyarlılık, hassasiyet")
# 8) tepkiler: aynı sıra + sadece tuş / tüm fare
assert r.KB_REACTIONS[:3]==r.MOUSE_REACTIONS[:3]==("Kapalı","Mod değiştir","Renk değiştir") and len(r.KB_REACTIONS)==6
with app.lock: app.effect_cls=r.Static; app.instances={}; app.power=True
app.palette=[{"rgb":(0,0,0),"on":True}]; app._sync_palette(); app.react_colors=[(0,255,0)]; app._save_react_colors()
app.intensity_var.set(100); app.bright_var.set(100); app._on_sliders()
app._set_reaction("kb", r.KB_KEY); app._set_reaction("ms", r.MS_ALL); time.sleep(0.3)
kl=[l for l in listeners.values() if 'on_press' in l.kw][0]; ml=[l for l in listeners.values() if 'on_click' in l.kw][0]
kl.kw['on_press'](types.SimpleNamespace(name=None, vk=0x51, char="q")); time.sleep(0.08)
with app.lock: pv=dict(app.preview)
kbid=[t["id"] for t in app.scene_ui if "Keyboard" in t["id"]][0]; kbv=pv[kbid]
qi=keys.index("Key: Q"); assert kbv[qi][1]>150 and kbv[keys.index("Key: Escape")]==(0,0,0), kbv
ml.kw['on_click'](0,0,types.SimpleNamespace(name="left"),True); time.sleep(0.08)
with app.lock: pv=dict(app.preview)
msid=[t["id"] for t in app.scene_ui if "Logo" in t["id"]][0]; assert pv[msid][0][1]>150
assert r.mouse_led_for({"left button":0,"right button":1,"scroll wheel":2},"middle")==2
assert r.mouse_led_for({"logo":0},"left") is None
# 13.8: yatay dalga yalnızca basılan tuşun satırını yakar; dalga (halka) komşu satıra da ulaşır
pos=[(x*10.0,y*10.0) for y in range(3) for x in range(10)]; c0=[(0,0,0)]*30
rw=r.row_overlay(c0,pos,(0,0,90,20),[(0.0,(40.0,10.0))],0.02,(0,255,0))
assert rw[14][1]>100 and all(rw[i]==(0,0,0) for i in list(range(10))+list(range(20,30))), rw
far=r.row_overlay(c0,pos,(0,0,90,20),[(0.0,(40.0,10.0))],0.25,(0,255,0)); assert far[12][1]>far[14][1]>20 and far[12][1]>far[10][1], far   # cephe ilerledi, ardında iz kaldı
for md in (r.KB_ROW, r.KB_WAVE):
    app._set_reaction("kb", md); time.sleep(0.3)
    kq=types.SimpleNamespace(name=None, vk=0x51, char="q"); kl.kw['on_release'](kq); kl.kw['on_press'](kq); lit=False
    for _ in range(12):
        time.sleep(0.03)
        with app.lock: kbv=dict(app.preview)[kbid]
        lit=lit or any(c[1]>60 for c in kbv)
    assert lit, md
# 13.11: basılı tutmanın otomatik tekrarı yeni tepki saymaz; bırakıp basınca sayar. Seçilen tuş ışığı rengi kullanılır
r.INPUT.drain(); kl.kw['on_press'](kq); kl.kw['on_press'](kq); assert r.INPUT.drain()==[]
kl.kw['on_release'](kq); kl.kw['on_press'](kq); assert [e[0] for e in r.INPUT.drain()]==["key"]
app._set_reaction("kb", r.KB_KEY)
with app.lock: app.react_light={"kb":(0,0,255),"ms":None}
time.sleep(0.3); kl.kw['on_release'](kq); kl.kw['on_press'](kq); time.sleep(0.08)
with app.lock: kbv=dict(app.preview)[kbid]
assert kbv[qi][2]>150 and kbv[qi][1]<60, kbv[qi]
with app.lock: app.react_light={"kb":None,"ms":None}
app.s["react_kb"]="Tuş ışığı"; assert r.OLD_REACTIONS["Tuş ışığı"]==r.KB_WAVE and r.OLD_REACTIONS["Flaş"]==r.MS_ALL
app._set_reaction("kb","Kapalı"); app._set_reaction("ms","Kapalı")
ok.append("klavye/fare tepkileri: aynı sıra, sadece tuş, tüm fare")
# 9) cihaz gizleme + açılır panel
ram=[z for z in app.zone_info if z["zone"]=="DRAM"][0]["zid"]
app._show_page("devices"); app._hide_zone(ram, True); run_after(1)
btns=find(app.dev_inner, lambda c: c._cls=="Button" and "GİZLİ CİHAZLAR (1)" in str(c.kw.get("text")))
assert btns and "▸" in btns[0].kw["text"]
app._toggle_dev_hidden(); run_after(1)
assert find(app.dev_inner, lambda c: c._cls=="Button" and "Göster" in str(c.kw.get("text")))
app._hide_zone(ram, False); assert ram not in app.s["hidden_zones"]
ok.append("cihaz gizleme paneli")
# 10) fan halkası penceresi: iç halka ayarı sadece İç + dış'ta açık, LED sayısıyla adım, Uygula
z=[z for z in app.zone_info if z["zone"]=="D_LED2"][0]
app._zone_live(z["zid"], fan={"on":True,"count":3,"ring":"Dış çerçeve","inner":0.4,"start":-90,"cw":True})
before=set(tk._ALL) if hasattr(tk,"_ALL") else None
app._zone_dialog(z); run_after(1)
wins=[w for w in root.winfo_children() if w._cls=="Toplevel"]; win=wins[-1]
inner_sc=[c for c in find(win, lambda c: isinstance(c, r.ModernScale)) if getattr(c,"value_lbl",None) and "LED" in str(c.value_lbl.kw.get("text","")) or (isinstance(c, r.ModernScale) and getattr(c,"value_lbl",None) is not None and c.value_lbl.kw.get("text")=="—")]
assert inner_sc and not inner_sc[0].enabled, "dış çerçevede iç halka ayarı kapalı olmalı"
ringb=[b for b in find(win, lambda c: c._cls=="Button") if b.kw.get("text")=="İç + dış"][0]; ringb.kw["command"]()
assert inner_sc[0].enabled and inner_sc[0].hi==19, (inner_sc[0].hi)     # 60 LED / 3 fan = 20 -> 1..19
inner_sc[0].var.set(8); inner_sc[0].cmd()
app_btn=[b for b in find(win, lambda c: c._cls=="Button") if b.kw.get("text")=="Uygula"][0]; app_btn.kw["command"]()
assert app.zone_cfg[z["zid"]]["fan"]["inner_leds"]==8 and win.winfo_exists() is not False
_,_,rad,_=r.fan_layout(60, app.layout[z["zid"]], app.zone_cfg[z["zid"]]["fan"]); assert rad.count(0.0)==24, rad.count(0.0)
[b for b in find(win, lambda c: c._cls=="Button") if b.kw.get("text")=="Vazgeç"][0].kw["command"]()
assert app.zone_cfg[z["zid"]]["fan"]["inner_leds"]==8, "Uygula'dan sonra Vazgeç kaydı geri almamalı"
ok.append("fan halkası: iç halka kilidi, LED adımları, Uygula")
# 11) yerleşim: merkez, döndür/ters çevir etiketi, fan kutusu, nokta boyutu
pts=[(0,0),(10,0),(20,0),(30,0)]; u=r.projector(pts,"Merkezden dışa",center=(20,0)); assert u(20,0)==0.0 and u(0,0)==1.0
u=r.projector([(100,0),(200,0)],"Merkezden dışa",center=(0,0)); assert u(100,0)==0.0
app._move_center(300, 200); assert app.layout_center==(300.0,200.0) and app.s["layout_center"]==[300.0,200.0]
kbz=[z for z in app.zone_info if z["zone"]=="Keyboard"][0]["zid"]; app._layout_selected(kbz)
b0=dict(app.layout[kbz]); app._layout_tool("rotate"); app._layout_tool("reverse"); time.sleep(0.25)
t0=time.perf_counter()
while "döndürülmüş" not in tgt("Keyboard")["label"] and time.perf_counter()-t0<3: time.sleep(0.005)
print("döndür -> yeni yerleşim motorda:", round((time.perf_counter()-t0)*1000), "ms")
tk_=tgt("Keyboard"); assert "döndürülmüş" in tk_["label"] and "ters çevrilmiş" in tk_["label"], tk_["label"]
x,y,w,h=tk_["box4"]; assert h>w and all(x<=px<=x+w and y<=py<=y+h for px,py in tk_["pos"])
assert abs((x+w/2)-(b0["x"]+b0["w"]/2))<1 and 0<=y and y+h<=r.SCENE_H+1e-6
app._layout_tool("rotate"); app._layout_tool("reverse"); time.sleep(0.2); assert "·" not in tgt("Keyboard")["label"]
t1=tgt("D_LED2"); bx=app.layout[t1["id"]]; x,y,w,h=t1["box4"]
cx,cy,R=t1["circles"][0]; assert abs(w-2.4*R)<1e-6 and abs(h-(t1["circles"][-1][1]-t1["circles"][0][1]+2.4*R))<1e-6, (w,h,R)
app._show_page("layout"); run_after(1); app.layout_view.invalidate(); app.layout_view.draw(app.scene_ui, app.preview)
sv=app.layout_view; sv.geo=(sv.geo[0],sv.geo[1],sv.geo[2]); s_,ox,oy=sv.geo
sv._press(types.SimpleNamespace(x=ox+300*s_, y=oy+200*s_)); assert sv.drag[2]=="center"
sv._motion(types.SimpleNamespace(x=ox+400*s_, y=oy+200*s_)); sv._release(types.SimpleNamespace(x=ox+400*s_, y=oy+200*s_))
assert abs(app.layout_center[0]-400)<1e-6
app._store_preset("Merkezli"); app._move_center(500,310); app._load_preset("Merkezli"); assert abs(app.layout_center[0]-400)<1e-6
ok.append("yerleşim: sürüklenen merkez, döndür/ters çevir etiketi, fan kutusu")
# 12) fan: özel eğri (kapalı döngü), sıcaklık satırları
st={}; cfg={"mode":"Özel eğri","source":"Anakart","points":[[30,500],[60,1000]]}
p1=r.fan_target(cfg,"case",{"Anakart":45.0,"CPU":50.0},None,st); assert abs(st["rpm_target"]-750)<1e-6 and abs(p1-37.5)<1e-6
p2=r.fan_target(cfg,"case",{"Anakart":45.0},500.0,st); assert p2>p1
p3=r.fan_target(cfg,"case",{"Anakart":45.0},1200.0,st); assert p3<p2
assert r.fan_target(cfg,"case",{"Anakart":90.0},1000.0,{})==100.0
assert r.FAN_MODES==("BIOS","Özel eğri","Sabit","Sıcaklığa göre")
with r.FAN.lock:
    r.FAN.fans=[{"name":"System Fan #2","rpm":800.0,"can_control":True,"kind":"case","target":40.0,"rpm_target":750.0}]
    r.FAN.temps={"CPU":50.0,"Anakart":45.0,"Ekran kartı":40.0,"💾 Samsung SSD 980":41.0}
app._show_page("fan"); app.fan_names=(); app._update_fan_page(); app._set_fan_mode("System Fan #2","Özel eğri"); run_after(1)
assert r.FAN.cfg["System Fan #2"]["mode"]=="Özel eğri"
app._set_fan("System Fan #2", source="Anakart", points=[[30,500],[70,1500]]); app._paint_fan_row("System Fan #2"); run_after(1)
assert app.s["fan_cfg"]["System Fan #2"]["points"]==[[30,500],[70,1500]] and r.FAN.cfg["System Fan #2"]["source"]=="Anakart"
app._update_fan_page(); txt=app.temp_lbl.kw["text"]
assert txt.split("\n")[0].startswith("🧩  Anakart") and "🎮  Ekran kartı" in txt and len(txt.split("\n"))==4, txt
assert "hedef 750 RPM" in app.fan_rows["System Fan #2"]["rpm"].kw["text"]
ok.append("fan: özel eğri (kaynak seçimi, RPM noktaları, kapalı döngü) + satır satır sıcaklık")
# 13) bütün sayfalar 3 temada
for th in ("Aydınlık","Karanlık","Mor"):
    app._apply_theme_name(th); run_after(2)
    for pg,_ in app.PAGES: app._show_page(pg); run_after(1)
app._update_server_page(); app._save_as_new_mode(); run_after(1)
ok.append("bütün sayfalar üç temada (sıkı Tk)")
for x in ok: print("  ✓", x)
print("V11 ÖZELLİK TESTLERİ OK")
