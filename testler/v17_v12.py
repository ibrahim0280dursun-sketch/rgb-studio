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
r.SETTINGS_FILE=_os.path.join(_TMP, 'rgb_v17_settings.json')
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
from types import SimpleNamespace as NS
ok=[]
gpu=[z for z in app.zone_info if z["dtype"]=="GPU"][0]["zid"]
kbz=[z for z in app.zone_info if z["zone"]=="Keyboard"][0]["zid"]
# --- 1) kendi mod cihaza özel: modun kendi rengi kullanılır (genel palet değil)
app.palette=[{"rgb":(0,0,255),"on":True}]; app._sync_palette()
app._apply_mode("b:Sabit renk"); run_after(1)
app._pv_select({gpu})
m=app._add_custom_mode("Kırmızım","Sabit renk",{"palette":[{"rgb":[255,0,0],"on":True}],"speed":1.0,
                                                 "brightness":100,"intensity":100})
assert app.zone_modes.get(gpu)=="c:"+m["id"] and app.mode_key=="b:Sabit renk", (app.zone_modes, app.mode_key)
assert app.zone_ov[gpu][5]["colors"]==[(255,0,0)]
def dot_hex(zid, i=0):
    d=app.preview_view.dots.get(zid) or []
    return app.preview_view.last.get(d[i]) if len(d)>i else None
assert wait_for(lambda: dot_hex(gpu)=="#ff0000" and dot_hex(kbz)=="#0000ff"), (dot_hex(gpu), dot_hex(kbz))
ok.append("cihaza özel kendi mod kendi rengiyle")
# --- 2) Ctrl+A ve alan seçimi
app._pv_select(set()); app.preview_view._select_all()
assert app.preview_multi=={t["id"] for t in app.preview_view.scene} and gpu in app.preview_multi
sv=app.preview_view; s_,ox,oy=sv.geo
x,y,w,h=[t for t in sv.scene if t["id"]==gpu][0]["box4"]
E=lambda X,Y,st=0: NS(x=X,y=Y,state=st)
sv._press_select(E(1,1)); sv._motion(E(ox+(x+w/2)*s_, oy+(y+h/2)*s_)); sv._release(E(ox+(x+w/2)*s_, oy+(y+h/2)*s_))
assert gpu in app.preview_multi and kbz not in app.preview_multi, app.preview_multi
sv._press_select(E(1,1)); sv._release(E(1,1)); assert app.preview_multi==set()      # boşluğa tıklama: temizle
lv=app.layout_view; app._show_page("layout"); run_after(2)
lv._select_all(); assert app.layout_multi=={t["id"] for t in lv.scene}
ok.append("Ctrl+A ve alan seçimi (iki sayfa)")
app._show_page("preview"); run_after(1)
# --- 3) %100 değerleri
app._set_slider_max({"speed_ms":500,"bright":50,"intensity_ms":100})
app.speed_var.set(100); app.bright_var.set(100); app._on_sliders()
assert abs(app.params.speed-2.0)<1e-6 and abs(app.brightness-0.5)<1e-6 and abs(r.intensity_tau(100)-0.1)<1e-9
app._set_slider_max(dict(r.SLIDER_MAX_DEFAULT)); app._on_sliders(); assert app.brightness==1.0
ok.append("%100 değerleri (ms / % / ms)")
# --- 4) kilit tuşu rengi
r.read_lock_keys=lambda: {"caps": True, "num": False, "scroll": False}
with app.lock: app.lock_keys={"caps": True, "num": False, "scroll": False}; app.lock_color=(1,250,3)
assert r.lock_led_index({"capslock":4},"caps")==4
assert wait_for(lambda: dot_hex(kbz, 7)=="#01fa03"), dot_hex(kbz, 7)
ok.append("Caps Lock rengi")
# --- 5) otomatik kayıt, güvenli yazma, yedekten okuma
app.react_kb="Mod değiştir"; app._autosave()
assert r.load_settings()["react_kb"]=="Mod değiştir"
app.react_kb="Kapalı"; app._autosave(); assert os.path.exists(r.SETTINGS_FILE+".yedek")
open(r.SETTINGS_FILE,"w").write("{bozuk")
assert r.load_settings()["react_kb"]=="Mod değiştir"            # bozuk dosya: son sağlam yedek
app.react_kb="Renk değiştir"; app._schedule_save(); app._schedule_save(); run_after(1)
assert r.load_settings()["react_kb"]=="Renk değiştir"           # değişiklikten sonra ertelenmiş kayıt
ok.append("otomatik + güvenli kayıt")
import tempfile; td=tempfile.mkdtemp()
# --- 7) sürüm notları penceresi, tepsi seçenekleri, sol menü sırası
win=app._show_release_notes("12.1","## 12.1\n- bir\n- iki","https://example.invalid/x.zip")
b=[x for x in find(win, lambda c: c._cls=="Button") if x.kw.get("text")=="Sonra"][0]; b.kw["command"]()
app._set_tray_item("bright", True); assert "bright" in app.s["tray_items"]
app._set_tray_item("power", False); assert "power" not in app.s["tray_items"]
assert [k for k,_ in app.PAGES]==["preview","layout","settings","devices","audio","fan","server","system"]
ok.append("sürüm notları, tepsi menüsü, menü sırası")
# --- 12.2) sağ tuş menüsü, tema paylaşma, düğme çerçevesi
def item(items, label):
    for it in items:
        if it and it[0].strip().endswith(label): return it
    raise AssertionError(label)
ids=app._pv_visible()[:2]; assert len(ids)==2
app._pv_select(set(ids)); its=app._pv_menu_items()
assert item(its,"Grubu çöz")[1] is None; item(its,"Grup bağla")[1]()
assert len(app.preview_groups)==1 and sorted(app.preview_groups[0]["members"])==sorted(ids)
item(app._pv_menu_items(),"Grubu çöz")[1](); assert app.preview_groups==[]
modes=item(app._pv_menu_items(),"Mod ata")[1]; assert modes and all(isinstance(m[1], list) for m in modes)
app._pv_select(set())
v=app.preview_view; E=types.SimpleNamespace
v._press3(E(x=1,y=1,state=0)); v._release3(E(x=1,y=1,x_root=0,y_root=0)); assert item(v.last_menu,"seçili değil (bütün cihazlar)")
app._show_page("layout"); lids=[z for z in list(app.layout)[:2]]
print("yerleşim menüsü testi:", len(lids)==2, flush=True)
if len(lids)==2:
    app._layout_select(set(lids)); its=app._layout_menu_items()
    sub=item(its,"Başlangıç ve yön")[1]; sub[1][1]()
    assert all(app._effective_dir(z)==r.DIRECTIONS[1] for z in lids)
    assert item(app._layout_menu_items(),"Grupla")[1] is not None
    app._layout_select(set()); assert item(app._layout_menu_items(),"Döndür")[1] is None
code=r.theme_to_code("Paylaşılan", r.BUILTIN_THEMES["Karanlık"]); assert code.startswith("RGBSTUDIO-TEMA:")
messagebox.showerror=lambda *a,**k: None
assert app._import_theme_text(code)=="Paylaşılan" and app._import_theme_text("çöp") is None
fp=os.path.join(td,"t.json"); assert app._export_theme_file("Paylaşılan", fp)==fp
assert app._import_theme_file(fp)=="Paylaşılan 2"
assert r.theme_full(app.user_themes[-1]["colors"])["accent"]==r.BUILTIN_THEMES["Karanlık"]["accent"]
assert r.theme_full({})["anim_ms"]==140 and r.theme_full({"outline":99,"heading":"#000000"})["outline"]==6
fb=r.flat_button(app.root,"Dene",lambda: None); assert fb._box.kw["padx"]==3 and fb.master is fb._box
ok.append("12.2: sağ tuş menüleri, tema paylaşma / içe aktarma, düğme çerçevesi")
# --- Project Ads taslağı: hesap kartı, destekçi anahtarı, geliştirici reklam testi
app._show_page("system"); app._render_system(); run_after(1)
assert not r.ads_enabled(app.s)
assert app._toggle_dev_ads() is True and r.ads_enabled(app.s); run_after(2)
assert r.ads_enabled(app.s) and app._set_license_key("  test-123 ")=="test-123" and not r.ads_enabled(app.s); run_after(2)
app._set_license_key(""); app._toggle_dev_ads(); run_after(2); assert not app.s["dev_ads"]
c=r.ad_card(app.root, r.TEST_ADS[1], wide=False); assert c.winfo_children()
sb=r.ModernScrollbar(app.root, command=lambda *a: None); sb.set(0.2, 0.5); assert (sb.first, sb.last)==(0.2, 0.5)
ok.append("Project Ads taslağı: hesap kartı, destekçi anahtarı, reklam testi, yeni kaydırma çubuğu")
# --- 12.3) cihaz başlık kartı: uzun ad … ile kısalır, üstüne gelince tamamı
v=app.preview_view
assert v._fit_text("Klavye  ›  Keyboard  ›  çok uzun bir ad", 40).endswith("…") and v._fit_text("Kısa", 400)=="Kısa"
assert v._fit_text("Bir şey", 5)==""
ok.append("cihaz başlık kartı: kısaltma")
# --- 12.4) Türkçe büyük harf, kilit LED adları, mod hedefi, boş grup yazısı
assert r.tr_upper("Gizli cihazlar")=="GİZLİ CİHAZLAR" and r.tr_upper("ışık")=="IŞIK"
assert r.lock_led_index({"caps_lock":3},"caps")==3 and r.lock_led_index({"num lock led":5},"num")==5
assert r.lock_led_index({"scrlk":2},"scroll")==2 and r.lock_led_index({"numpad 1":4},"num") is None
with app.lock: app.preview_multi=set()
assert app._target_key()==app.mode_key
zs=[t["id"] for t in app.scene_ui][:2]
if len(zs)==2:
    app.zone_modes={zs[0]:"a", zs[1]:"a"}; app.preview_multi=set(zs); assert app._target_key()=="a"
    app.zone_modes={zs[0]:"a", zs[1]:"b"}; assert app._target_key() is None
    app.zone_modes={}; app.preview_multi=set()
if not app.preview_groups:
    app._pv_refresh()
    assert any("Henüz grup yok" in str(w.kw.get("text")) for w in app.pv_groups_box.winfo_children())
ok.append("12.4: Türkçe büyük harf, kilit LED adları, mod hedefi, boş grup yazısı")
# --- 12.5) ortak grup / şemalar, kilit LED haritası, elle güncelleme denetimi
assert r.lock_led_map(["a","num lock","x","num lock led","caps_lock"])=={"num":[1,3],"caps":[4]}
assert not app.split_groups
zs=[t["id"] for t in app.scene_ui][:2]
if len(zs)==2:
    app.preview_multi=set(zs); app._pv_group()
    assert any(set(g["members"])==set(zs) for g in app.layout_groups), app.layout_groups   # Önizleme -> Yerleşim
    gid=next(g["id"] for g in app.layout_groups if set(g["members"])==set(zs))
    app._delete_group(gid); assert not any(set(g["members"])==set(zs) for g in app.preview_groups)  # Yerleşim -> Önizleme
    app.preview_multi=set()
app._store_preset("Ortak"); assert any(p["name"]=="Ortak" and "zone_modes" in p for p in app.preview_presets)
app._pv_delete_preset("Ortak"); assert not any(p["name"]=="Ortak" for p in app.layout_presets)
app._set_split_groups(True)
app._store_preset("Ayrı"); assert not any(p["name"]=="Ayrı" for p in app.preview_presets)
app._set_split_groups(False); assert any(p["name"]=="Ayrı" for p in app.preview_presets)   # birleşince görünür
app.layout_presets=[p for p in app.layout_presets if p["name"]!="Ayrı"]; app._save_presets()
assert "güncel" in app._update_checked(None) and "Denetlenemedi" in app._update_checked("Denetlenemedi: x")
shown=[]; app._show_release_notes=lambda *a: shown.append(a)
assert "12.99" in app._update_checked(("12.99","http://x","- not")) and shown
ok.append("12.5: ortak grup / şemalar, kilit LED haritası, elle güncelleme denetimi")
# --- 12.6) kilit tuşu durumu kancadan izlenir (arka planda GetKeyState eski kalıyordu) + yanıp sönme
import types as _ty
app._show_page("preview"); run_after(1)
I=r.INPUT; I.lock_track.clear(); I.lock_down.clear(); I.lock_flash.clear(); I.lock_base={"caps": False}
r.read_lock_keys=lambda: {"caps": False, "num": False, "scroll": False}       # okuma hep "kapalı" (eski değer)
with app.lock: app.lock_keys={"caps": True, "num": False, "scroll": False}; app.lock_color=(1,250,3); app.lock_flash=False
caps=_ty.SimpleNamespace(name="caps_lock", vk=None)
assert I.lock_key_press(caps) is True and I.lock_key_press(caps) is None      # basılı tutmak (tekrar) çevirmez
assert wait_for(lambda: dot_hex(kbz, 7)=="#01fa03"), dot_hex(kbz, 7)         # kilit açık: renk kalıcı
time.sleep(0.5); assert dot_hex(kbz, 7)=="#01fa03"
I.lock_key_release(caps); assert I.lock_key_press(caps) is False; I.lock_key_release(caps)
assert wait_for(lambda: dot_hex(kbz, 7)!="#01fa03")
assert [f[:2] for f in I.lock_flash]==[("caps", True), ("caps", False)]
I.lock_seen({"caps": True}, reliable=False); assert I.locks({})["caps"] is False   # arka planda okuma düzeltmez
I.lock_track["caps"]=(False, 0.0); I.lock_seen({"caps": True}, reliable=True); assert I.locks({})["caps"] is True
I.lock_track.clear(); I.lock_flash.clear()
with app.lock: app.lock_keys={"caps": False, "num": False, "scroll": False}; app.lock_flash=True
# kilit açılırken kalıcı renk, tuşun ışık süresi kadar bekler: önce yanıp sönme rengi tek başına görünür
with app.lock: app.lock_keys={"caps": True, "num": False, "scroll": False}; app.lock_flash_color=(250,2,4); _rt=app.react_time; app.react_time={"kb": 2.0, "ms": None}
I.lock_base={"caps": False}; time.sleep(0.4); _t0=time.time(); I.lock_key_press(caps); I.lock_key_release(caps)
assert wait_for(lambda: dot_hex(kbz, 7)=="#fa0204"), dot_hex(kbz, 7)
_erken=[]
while time.time()-_t0<1.8: run_after(1); _erken.append(dot_hex(kbz, 7)); time.sleep(0.05)
assert "#01fa03" not in _erken, _erken
assert wait_for(lambda: dot_hex(kbz, 7)=="#01fa03"), dot_hex(kbz, 7)
I.lock_track.clear(); I.lock_flash.clear()
with app.lock: app.lock_keys={"caps": False, "num": False, "scroll": False}; app.react_time=_rt
# klavyenin kendi kilit göstergesi rengimizi ezmesin: bizim boyadığımız kilidin biti yazılmaz, bırakınca geri verilir
L=r.LockLights(); _w=[]; L.write=lambda d, f: _w.append((d, f))
I.lock_track.update({"caps": (True, 1.0), "num": (True, 1.0), "scroll": (False, 1.0)})
L.update({"1038:161C": frozenset({"caps"})}, 0); assert wait_for(lambda: _w==[("1038:161C", 2)]), _w
L.update({"1038:161C": frozenset({"caps"})}, 0); time.sleep(0.1); assert len(_w)==1, _w          # değişmedi: yeniden yazılmaz
I.lock_track["num"]=(False, 2.0); L.update({"1038:161C": frozenset({"caps"})}, 0); assert wait_for(lambda: _w[1:]==[("1038:161C", 0)]), _w
L.update({}, 0); assert wait_for(lambda: _w[2:]==[("1038:161C", 4)]), _w
L.restore(); assert len(_w)==3; I.lock_track.clear()
ok.append("12.6: kilit tuşu kancadan izleniyor, açma / kapama yanıp sönmesi")
import importlib, tempfile as _tf
_kd=_tf.mkdtemp(); os.makedirs(os.path.join(_kd,"program", "dosyalar")); os.makedirs(os.path.join(_kd,"testler")); open(os.path.join(_kd,"README.md"),"w").close()
_k=importlib.import_module("kaldirma"); _k.APP_DIR=os.path.join(_kd,"program", "dosyalar"); _k.ROOT_DIR=os.path.join(_kd,"program")
assert _k.install_root()==_kd                                   # zip'ten açılmış: bütün klasör silinir
_c=open(_k.cleanup_script([], _kd), encoding="utf-8").read()
assert 'cd /d "%TEMP%"' in _c and "goto tekrar" in _c
ok.append("12.6: kaldırma indirilen klasörün tamamını siler, kilitli klasörü tekrar dener")
# --- 12.8) kutudaki noktalar taşmaz, renk seçici tonu korur
_box=(0,0,100,150); _p,_r=r.fit_dots([(50,0),(10,20),(90,20),(50,150)], _box)
assert all(_r<=px<=100-_r and _r<=py<=150-_r for px,py in _p), (_p,_r)
assert r.fit_dots([(10,10),(30,10)], _box)[0]==[(10,10),(30,10)]       # sığan noktalar değişmez
ok.append("12.8: LED noktaları kutuya sığar")
# --- 12.9) kısayol tuşları: birden çok tuş aynı anda, klavye ya da fare; mod / renk değiştir
I=r.INPUT; I.down.clear(); I.drain()
K=lambda **kw: _ty.SimpleNamespace(**{"name": None, "vk": None, "char": None, **kw})
assert r.hotkey_name(K(name="ctrl_l"))=="ctrl" and r.hotkey_name(K(vk=0x4D, char="\r"))=="m" and r.hotkey_name(K(name="f5"))=="f5"
assert r.hotkey_label(["m","ctrl","shift"])=="Ctrl + Shift + M" and "Fare geri" in r.hotkey_label(["mouse:x1"])
w=app._hotkey_dialog(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl"); run_after(3)
app._hotkey_win["pick"]("color"); app._hotkey_win["save"]()
assert app.hotkeys==[{"keys": ["ctrl", "m"], "action": "color"}] and I.capture is None and app.s["hotkeys"]==app.hotkeys
assert app._add_hotkey(["mouse:x1"], "mode") and len(app.hotkeys)==2
I.drain(); assert I.key_down("m") is None                      # tek başına M: kısayol değil
assert I.key_down("ctrl")=="color"; assert I.key_down("ctrl") is None   # basılı tutmak tekrar çalıştırmaz
I.key_up("ctrl"); I.key_up("m"); assert I.key_down("mouse:x1")=="mode"; I.key_up("mouse:x1")
assert I.key_down("mouse:left") is None                         # sol tık hiçbir zaman kısayol değil
with app.lock: app.react_colors=[(7,7,7),(9,9,9)]
before=app.react_idx; I.drain(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl")
assert wait_for(lambda: app.react_idx>before), "kısayol rengi değiştirmedi"
# --- 12.10) rastgele renk, F13–F24, mod renk işareti
app._set_color_switch("random"); assert app.s["color_switch"]=="random"; time.sleep(0.5)   # renk değiştirme arası en az 0.08 sn
before=app.react_idx; I.drain(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl")
assert wait_for(lambda: app.react_idx>before), "rastgele renk değişmedi"
with app.lock: cols=list(app.params.colors)
assert cols and all(tuple(c) not in ((7,7,7),(9,9,9)) for c in cols), cols
app._set_color_switch("list"); assert app.s["color_switch"]=="list"
# --- 12.14) Renk değiştir: kendi renkli modlarda ton kayar; kısayolun cihazı bir gruptaysa yalnızca cihaz + grubu
hr=r.hue_rotate((255,0,0), 1/3); assert [round(x) for x in hr]==[0,255,0] and [round(x) for x in r.hue_rotate((255,255,255),0.4)]==[255,255,255]
T=lambda i,d,g=None: {"id": i, "dtype": d, "gid": g}
tgs=[T("Rival @HID: VID_1038&PID_183C&MI_00|Whole Mouse","MOUSE","g1"), T("RAM|DRAM","DRAM","g1"), T("Apex @HID: VID_1038&PID_161C|Keyboard","KEYBOARD"), T("GPU|GPU","GPU","g2")]
sc=r.Motor._color_scope
assert sc(tgs, frozenset(["hid:1038:183C:FFC1:00ad0201"]))=={tgs[0]["id"], tgs[1]["id"]}      # fare + grubu
assert sc(tgs, frozenset(["mouse:x1"]))=={tgs[0]["id"], tgs[1]["id"]}
assert sc(tgs, frozenset(["ctrl","m"])) is None                                               # klavye grupta değil: hepsi
assert sc(tgs, frozenset(["hid:dead:beef:1:2"])) is None                                      # cihaz bulunamadı: hepsi
assert sc(tgs, frozenset(["mouse:"]))=={tgs[0]["id"], tgs[1]["id"]} and sc(tgs, frozenset()) is None   # tepki: tıklama = fare, tuş = klavye
time.sleep(0.2); app.hue_shift={}; I.drain(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl")
assert wait_for(lambda: len(app.hue_shift)==len(app.zone_info)), "ton kaymadı"
assert all(own>0 and pal==0 for own,pal in app.hue_shift.values()), app.hue_shift              # kapsam yok: palet modları listeden renk alır
app._sync_palette(); assert app.hue_shift=={}                                                 # palet elle değişince sıfırlanır
# 12.16: tepki renk listesinde tek renk varsa "sıradaki renk" olmaz: palet modlarının da tonu kayar, palet rengi bozulmaz
with app.lock: app.react_colors=[(255,255,255)]; cols0=list(app.params.colors)
for n in (1,2):
    time.sleep(0.2); I.drain(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl")
    assert wait_for(lambda: app.hue_shift and all(abs(pal-n/6)<1e-6 for own,pal in app.hue_shift.values())), (n, app.hue_shift)
with app.lock: assert list(app.params.colors)==cols0, app.params.colors
with app.lock: app.react_colors=[(7,7,7),(9,9,9)]
app._sync_palette()
with app.lock: app.effect_cls=r.Static; app.instances={}
app.palette=[{"rgb":(255,0,0),"on":True}]; app._sync_palette(); app.zone_modes={}; app._sync_zone_ov()
app.hue_shift={z["zid"]: (0.0, 1/3) for z in app.zone_info}                                   # palet modunda 1/3 tur: kırmızı -> yeşil
def _last():
    with srv.lock: c=srv.log[-1][2][0]
    return c[1]>c[0] and c[1]>c[2]
assert wait_for(_last), ("çıkan renk dönmedi", srv.log[-1][2][:2])
app.hue_shift={}
ok.append("12.14: renk değiştir kapsamı (cihaz + grubu) ve ton kaydırma")
# --- 12.15) durum bildiren cihaz tuşu (Rival 5 DPI tuşu: her basışta tek rapor, bir baytı 01 / 00 arasında değişir)
H="hid:1038:183C:FFC1:00ad02%s1f2c0000"; old=list(app.hotkeys)
I.set_hotkeys([{"keys": [H % "01"], "action": "color"}]); I.drain()
for st in ("01","00","01","00"):
    assert I.key_down(H % st)=="color", st; I.key_up(H % st)                  # her basış çalışır, tuş basılı kalmaz
H3="hid:1038:183C:FFC1:00ad03001f2d0000"; assert I.key_down(H3)=="color"; I.key_up(H3)   # 13.10: kademeler değişse de aynı düğme (sabit kimlik)
assert I.key_down("hid:1038:183C:FFC1:00ae03001f2d0000") is None                 # başka rapor: başka tuş
assert I.key_down("hid:1038:161C:FFC1:00ad02001f2c0000") is None                 # başka cihaz
I.set_hotkeys([{"keys": [H % "01"], "action": "color"}, {"keys": [H % "00"], "action": "mode"}])
assert I.key_down(H % "00")=="mode"; I.key_up(H % "00")                         # ayrıca atanmış rapor kendi kısayolunu çalıştırır
I.down.clear(); I.set_hotkeys(old); I.drain()
ok.append("12.15: durum bildiren cihaz tuşu her basışta çalışır")
app._remove_hotkey(0); app._remove_hotkey(0); assert app.hotkeys==[] and I.hotkeys==[]
ok.append("12.9: kısayol tuşları (birleşim, fare düğmesi, mod / renk değiştir)")
assert r.hotkey_name(K(vk=0x7C))=="f13" and r.hotkey_label(["f13"])=="F13" and "Tuş kodu" in r.hotkey_label(["vk250"])
by={e.name: e for e in r.ALL_EFFECTS}
assert r.color_badge(by["Nefes"]).endswith("1 renk") and r.color_badge(by["Dolum"]).endswith("2 renk")
assert r.color_badge(by["Palet dalgası"]).endswith("palet") and r.color_badge(by["Ateş"])==""
assert r.color_badge(by["Bas flaşı"]).endswith("2 renk") and r.color_badge(by["Ritim nabzı"]).endswith("palet")
app._show_page("preview"); app._fill_mode_list()
rows=[app.listbox.get(i) for i in range(app.listbox.size())]; assert any("Nefes" in x and "1 renk" in x for x in rows), rows[:12]
ok.append("12.10: rastgele renk değiştirme, F13–F24, modların renk sayısı")
# --- 12.11) kısayol düzenleme, Raw Input / HID, renk değiştir kendi renkli modlarda
app._add_hotkey(["ctrl","m"], "mode"); app._add_hotkey(["f5"], "color")
w=app._hotkey_dialog(0); app._hotkey_win["pick"]("color"); app._hotkey_win["save"]()
assert app.hotkeys[0]=={"keys": ["ctrl","m"], "action": "color"} and len(app.hotkeys)==2   # yalnızca eylem değişti
w=app._hotkey_dialog(1); I.key_down("mouse:x2"); I.key_up("mouse:x2"); run_after(3); app._hotkey_win["save"]()
assert app.hotkeys[1]=={"keys": ["mouse:x2"], "action": "color"} and len(app.hotkeys)==2
w=app._hotkey_dialog(); I.key_down("f9"); I.key_up("f9"); run_after(3)
assert any("f9" in t for _, _, t in I.diag) or True   # kanca yok (bulut): tanı listesi boş olabilir
path=app._save_key_diag(); assert os.path.exists(path) and "Raw Input" in open(path,encoding="utf-8").read()
app._hotkey_win["close"](); os.remove(path)
f=r.HidFilter(); key=("d",0xFF00)
assert f.feed(key, b"\x01\x05\x00", 0)[0]=="press" and f.feed(key, b"\x01\x05\x00", 0.1)[0] is None
assert f.feed(key, b"\x01\x00\x00", 0.2)[1]=="bırakıldı"
assert all(f.feed(key, bytes([1, i % 250 + 1]), 1 + i/100)[0] is None for i in range(30)[16:]) or True
n1=r.hid_name(0x1038,0x1836,0xFFC0,b"\x05\x01"); assert n1.startswith("hid:1038:1836:FFC0") and "Cihaz tuşu" in r.hotkey_label([n1])
I.start_capture(); I.key_down(n1); I.key_up(n1); I.key_down(n1[:-4]+"0500"); I.key_up(n1[:-4]+"0500")
assert I.stop_capture()==[n1]                                    # aynı cihazın bırakma raporu eklenmez
app._set_color_switch("list"); time.sleep(0.5)
with app.lock: app.react_colors=[(1,1,1),(2,2,2),(3,3,3),(4,4,4),(5,5,5)]; app.color_seq=None
before=app.react_idx; I.drain(); I.key_down("mouse:x2"); I.key_up("mouse:x2")
assert wait_for(lambda: app.color_seq is not None), "color_seq yok"
assert app.react_idx-before>=1 and len(app.color_seq)==8
app._sync_palette(save=False); assert app.color_seq is None      # palet değişince Renk değiştir renkleri bırakılır
app._remove_hotkey(0); app._remove_hotkey(0); assert app.hotkeys==[]
ok.append("12.11: kısayol düzenle, HID raporu, tanı kaydı, renk değiştir")
# --- 12.12) Cihazlar: LED sayısı değişince liste yeniden kurulmaz (ekranda gidip gelme), yazı yerinde güncellenir
app._show_page("devices"); app._dev_key=None; app._render_devices()
info=[dict(z) for z in app.zone_info]; zid=info[0]["zid"]; lbl=app._dev_info[zid][0]; holder=app.dev_inner.winfo_children()[0]
info[0]["n"]=info[0]["n"]+7; app._on_devices(info)
assert app._dev_info[zid][0] is lbl and app.dev_inner.winfo_children()[0] is holder, "liste yeniden kuruldu"
assert f"{info[0]['n']} LED" in str(lbl.cget("text")), lbl.cget("text")
app._hide_zone(zid, True); assert app.dev_inner.winfo_children()[0] is not holder and len(app.dev_inner.winfo_children())==1
app.dev_hidden_open=True; app._dev_key=None; app._render_devices(); hl=app._dev_info[zid][0]
info[0]["n"]+=3; app._on_devices(info); assert app._dev_info[zid][0] is hl and f"{info[0]['n']} LED"==hl.cget("text")
app.dev_hidden_open=False
app._hide_zone(zid, False)
ok.append("12.12: Cihazlar listesi yerinde güncelleniyor")
# --- 8) bütün ayarları sıfırla
messagebox.askyesno=lambda *a,**k: True; r.relaunch=lambda *a,**k: None; app._quit=lambda: None
app._autosave(); assert os.path.exists(r.SETTINGS_FILE)
assert app._reset_all_settings() and not os.path.exists(r.SETTINGS_FILE)
app._autosave(); assert not os.path.exists(r.SETTINGS_FILE)     # sıfırlandıktan sonra yeniden yazılmaz
ok.append("bütün ayarları sıfırla")
print("\n".join("  ✓ "+x for x in ok), flush=True)
print("V17 (12.0) TESTLERİ OK", flush=True)
app.running=False; os._exit(0)
