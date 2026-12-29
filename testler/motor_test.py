"""App + motor uçtan uca: gecikme, akış ve yön, gruplar, cihaza özel mod, tepkiler, kilit tuşları, kısayollar, fan halkası,
şemalar, kayıt. Pencere yok; motor sahte OpenRGB'ye gerçekten yazar, sonuç app.preview'dan ve sunucudan okunur."""
import json, math, os, shutil, re, sys, tempfile, threading, time, types
from types import SimpleNamespace as NS
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import bekle as _bekle, Client, hatalar, keys, kur, listeners, pompala
r, app, srv=kur("motor", {3:0.08, 4:0.03})       # RAM 80 ms, ekran kartı 30 ms donanım yazma süresi
bekle=lambda kosul, sure=5.0: _bekle(app, kosul, sure)
ok=[]
def tgt(sub): return [t for t in app.scene_ui if sub in t["id"]][0]
def renk(zid, i=0):
    with app.lock: return tuple(app.preview[zid][i])
def palet(*c): app.palette=[{"rgb":x,"on":True} for x in c]; app._sync_palette()
def efekt(cls):
    with app.lock: app.effect_cls=cls; app.instances={}
zid=lambda ad: next(z["zid"] for z in app.zone_info if z["zone"]==ad)
ram, gpu, kb, fare, fan1, fan2, c2=(zid(a) for a in ("DRAM","GPU","Keyboard","Logo","D_LED1","D_LED2","LED_C2"))
assert next(z for z in app.zone_info if z["zid"]==fan1)["n"]==60
assert next(z for z in app.zone_info if z["zid"]==gpu)["slow"]          # Direct modu yok -> yavaş kanal
app._select_many([z["zid"] for z in app.zone_info], True)
zones, info=r.scan_devices(Client())
def hedefler(yon, cfg=None, akis="Ayrı ayrı"):
    """Motorun o ayarlarla hesapladığı hedefler: {bölge: hedef}."""
    return {t["id"]: t for t in app._build_targets(Client(),zones,info,{z["zid"] for z in info},set(cfg or ()),{},None,akis,yon,
                                                   {k:dict(v) for k,v in app.layout.items()},cfg or {})}

# --- gecikme: sürekli değişen efektten sonra yeni renk her cihaza ne kadar sürede ulaşıyor (kuyruk birikmemeli)
efekt(r.RainbowWave); time.sleep(2.0)
efekt(r.Static); t0=time.perf_counter(); palet((0,0,255)); lat={}
while time.perf_counter()<t0+2 and len(lat)<5:
    for dev in range(5):
        t, cols=srv.last_color(dev)
        if dev not in lat and t and t>t0 and cols and all(c==(0,0,255) for c in cols[-4:]): lat[dev]=(t-t0)*1000
    time.sleep(0.002)
assert len(lat)==5 and max(lat[0],lat[1],lat[2])<60 and lat[3]<250 and lat[4]<200, lat
ok.append("gecikme (ms): "+str({d:round(v) for d,v in sorted(lat.items())}))

# --- değişmeyen karede motor seyrek döner; basış ve hareketli mod onu hemen tam hıza döndürür
assert bekle(lambda: app.engine_fps<30, 5), app.engine_fps
from studio import motor as _motor
_aralik, _motor.BOS_ARALIK=_motor.BOS_ARALIK, 3.0; time.sleep(0.2)          # uyandırma çalışmazsa açıkça gecikir
with app.lock: once=list(app.preview[kb])
app.react_kb=r.KB_KEY; r.INPUT._olay("key", ["a"])
assert bekle(lambda: app.preview[kb]!=once, 1), "tepki seyrek kareyi bekledi"
_motor.BOS_ARALIK=_aralik
app.react_kb="Kapalı"; efekt(r.RainbowWave)
assert bekle(lambda: app.engine_fps>=120, 5), app.engine_fps
efekt(r.Static)
ok.append("değişmeyen kare")

# --- akış ve yön
app._set_flow("Birleşik"); app._set_direction("Soldan sağa"); palet((255,255,255)); efekt(r.Fill)
assert tgt(kb)["box4"][0]<tgt(fare)["box4"][0]
def klavye_once():
    with app.lock: pv=dict(app.preview)
    return sum(map(sum,pv[kb]))/len(pv[kb])>600 and sum(pv[fare][0])<100
assert bekle(klavye_once, 3), "birleşik akışta soldaki klavye fareden önce dolmalı"
app._set_flow("Ayrı ayrı")
for t in hedefler("Merkezden dışa").values():
    if t["n"]>1 and not t["mat"] and not t["fan_on"]:
        u=t["uidx"]; assert u==u[::-1] and min(u)==u[len(u)//2], (t["label"],u)
u=hedefler("Sağdan sola")[ram]["uidx"]; assert u==sorted(u, reverse=True)
u=r.projector([(0,0),(10,0),(20,0),(30,0)],"Merkezden dışa",center=(20,0)); assert u(20,0)==0.0 and u(0,0)==1.0
assert tuple(r.DIRECTIONS)==("Aşağıdan yukarı","Yukarıdan aşağı","Sağdan sola","Soldan sağa","Merkezden dışa","Dıştan merkeze")
app.layout_multi={ram,gpu}; app._set_direction("Soldan sağa"); app.layout_multi=set(); app._set_direction("Merkezden dışa")
assert app.direction=="Merkezden dışa" and app.layout[ram]["dir"]==app.layout[gpu]["dir"]=="Soldan sağa"
assert bekle(lambda: tgt(ram)["label"].endswith("yön: soldan sağa"))
T=hedefler("Merkezden dışa"); assert T[ram]["uidx"]==sorted(T[ram]["uidx"]) and T[kb]["dir"]=="Merkezden dışa"
app.layout_multi={ram,gpu}; app._clear_dir_override(); assert "dir" not in app.layout[ram]
ok.append("akış, yönler, seçili cihaza ayrı yön")

# --- gruplar, taşıma, döndürme, merkez, şemalar
g=app._make_group("Kasa önü",[ram,gpu]); app.layout_multi={ram}; app._set_direction("Yukarıdan aşağı"); assert app.layout_groups[0]["dir"]=="Yukarıdan aşağı"
T=hedefler("Merkezden dışa"); a, b=T[ram], T[gpu]; orta=lambda t: sum(p[1] for p in t["pos"])/len(t["pos"])
assert a["gid"]==b["gid"]==g["id"] and a["m"]==b["m"]==r.VIRTUAL and (orta(a)<orta(b))==(max(a["uidx"])<min(b["uidx"]))
assert bekle(lambda: "grup: Kasa önü" in tgt(ram)["label"])
efekt(r.RainbowWave); assert bekle(lambda: any(k.startswith("_grup:") for k in app.instances))
b0={z:dict(app.layout[z]) for z in (ram,gpu)}; app._move_boxes([ram,gpu], 30, 10)
assert all(abs(app.layout[z]["x"]-b0[z]["x"]-30)<1e-6 and abs(app.layout[z]["y"]-b0[z]["y"]-10)<1e-6 for z in b0)
app.layout_multi=set(); app._move_center(400, 200); app._store_preset("Masa"); onceki=json.dumps(app.layout, sort_keys=True)
app._delete_group(g["id"]); app._move_boxes([fan1], 50, 0); app._move_center(500, 310); app._set_flow("Birleşik"); app._load_preset("Masa")
assert json.dumps(app.layout, sort_keys=True)==onceki and app.flow=="Ayrı ayrı" and app.layout_center==(400.0,200.0)
assert app.layout_groups[0]["name"]=="Kasa önü"
app._fav_preset("Masa"); assert app.layout_presets[0]["fav"]
app.layout_multi={ram,gpu}; app._ungroup_selected(); assert not app.layout_groups
app.layout_multi={kb}; b0=dict(app.layout[kb]); app._layout_tool("rotate"); app._layout_tool("reverse")
assert bekle(lambda: "döndürülmüş" in tgt(kb)["label"] and "ters çevrilmiş" in tgt(kb)["label"])
x,y,w,h=tgt(kb)["box4"]; assert h>w and all(x<=px<=x+w and y<=py<=y+h for px,py in tgt(kb)["pos"]) and abs((x+w/2)-(b0["x"]+b0["w"]/2))<1
app._layout_tool("rotate"); app._layout_tool("reverse"); assert bekle(lambda: "·" not in tgt(kb)["label"])
# 12.5 öncesinde ayrı tutulan Önizleme grup / şemaları bir kez katılır, sonra anahtarlar silinir (silinen grup geri gelmez)
app.s.update({"split_groups":True, "preview_groups":[{"id":"e1","name":"Eski","members":[ram,kb]}],
              "preview_presets":[{"name":"Masa","mode":"b:Okyanus"},{"name":"Eski şema","mode":"b:Okyanus","zone_modes":{},"groups":[]}]})
app._merge_old_presets()
assert [g["id"] for g in app.layout_groups]==["e1"] and {p["name"] for p in app.layout_presets}=={"Masa","Eski şema"}
assert next(p for p in app.layout_presets if p["name"]=="Masa")["layout"] and not {"split_groups","preview_groups","preview_presets"}&set(app.s)
onceki=json.dumps(app.layout, sort_keys=True); app._load_preset("Eski şema")
assert json.dumps(app.layout, sort_keys=True)==onceki and app.mode_key=="b:Okyanus" and not app.layout_groups      # yerleşimi olmayan şema yerleşime dokunmaz
ok.append("gruplar, taşıma, döndürme, şemalar, eski kayıttan geçiş")

# --- elle LED yerleşimi
app._set_custom_pos(ram, r.mouse_template(8)); app.led_probe=(ram,3)
assert bekle(lambda: tgt(ram)["label"].endswith("özel LED yerleşimi") and renk(ram,3)==(255,255,255) and renk(ram,0)==(18,18,18))
app.led_probe=None; cp=list(app.layout[ram]["custom_pos"]); app.layout_multi={ram}; app._layout_tool("rotate")
assert app.layout[ram]["custom_pos"][0]==[1-cp[0][1], cp[0][0]]
t=hedefler("Yukarıdan aşağı")[ram]; assert t["custom"] and t["uidx"][t["pos"].index(min(t["pos"],key=lambda p:p[1]))]==0
app._set_custom_pos(ram, None); assert "custom_pos" not in app.layout[ram]
for t in app.scene_ui:                       # noktalar kutunun içinde
    rr=r.dot_radius(t["pos"], t["box4"]); x,y,w,h=t["box4"]
    assert all(x-1e-6<=px-rr and px+rr<=x+w+1e-6 and y-1e-6<=py-rr and py+rr<=y+h+1e-6 for px,py in t["pos"]), t["label"]
p,rr=r.fit_dots([(50,0),(10,20),(90,20),(50,150)], (0,0,100,150)); assert all(rr<=px<=100-rr and rr<=py<=150-rr for px,py in p)
assert r.fit_dots([(10,10),(30,10)], (0,0,100,150))[0]==[(10,10),(30,10)]       # sığan noktalar değişmez
ok.append("elle LED yerleşimi, noktalar kutuda")

# --- fan halkası ve görünen LED sayısı
halka={"on":True,"count":3,"ring":"İç + dış","inner":0.4,"start":-90,"cw":True}
app._zone_live(fan1, fan=halka); app._zone_live(c2, vleds=12, fan=dict(halka, count=1, ring="Dış çerçeve"))
assert bekle(lambda: len(tgt(fan1)["circles"])==3 and len(tgt(fan1)["pos"])==60 and len(tgt(c2)["pos"])==12 and len(tgt(c2)["circles"])==1)
T=hedefler("Merkezden dışa", {k:dict(v) for k,v in app.zone_cfg.items()}); assert T[c2]["n"]==12 and T[c2]["pmap"]==[0]
kutu=app.layout[fan1]; _,_,rad,_=r.fan_layout(60, kutu, dict(halka, inner_leds=8)); assert rad.count(0.0)==24
_,_,rad,_=r.fan_layout(60, kutu, dict(halka, order="Ardışık", first="Dış")); assert rad[:3]==[1.0,0.0,1.0], rad[:20]
p,_,_,c=r.fan_layout(1, {"x":0,"y":0,"w":100,"h":100}, {"count":1,"ring":"Dış çerçeve"}); assert p==[tuple(c[0][:2])]      # tek LED fanın ortasında
dis={fan1:{"fan":dict(halka, ring="Dış çerçeve")}}; t=hedefler("Merkezden dışa", dis)[fan1]; x,y,w,h=t["box4"]
uz=[math.hypot(px-x-w/2, py-y-h/2) for px,py in t["pos"]]; assert t["uidx"][uz.index(min(uz))]==0 and t["uidx"][uz.index(max(uz))]==t["m"]-1
t=hedefler("Yukarıdan aşağı", dis)[fan1]; ys=[p[1] for p in t["pos"]]; assert t["uidx"][ys.index(min(ys))]==0 and t["uidx"][ys.index(max(ys))]==t["m"]-1
ok.append("fan halkası: iç / dış, sıra, yön, tek LED")

# --- modlar: favori, kendi modun, cihaza özel mod
app.layout_multi=set(); app._apply_mode("b:Okyanus"); app._toggle_favorite()
assert app._mode_sections()[0]==("★  FAVORİLER",["b:Okyanus"]) and "b:Okyanus" in dict(app._mode_sections())["DOĞA"]
palet((1,2,3),(4,5,6)); m=app._add_custom_mode("Gece mavisi","Okyanus"); assert app.mode_key=="c:"+m["id"]
palet((200,0,0)); app._apply_mode("b:Sabit renk"); app._apply_mode("c:"+m["id"]); assert app.palette[0]["rgb"]==(1,2,3)
assert [a for a,_ in app._mode_sections()]==["✦  MODLARIM","★  FAVORİLER","EKRAN TAKİBİ","BİLGİSAYAR","OYUNLAR","SAKİN","DOĞA","ENERJİK","NEON","♪  MÜZİK"]      # kendi modları hep en üstte
from studio.vitrin import GRUPLAR; adlar=[a for _,l in GRUPLAR for a in l]; _e=[e.name for e in r.ALL_EFFECTS if e not in r.MUSIC_EFFECTS]; assert sorted(adlar)==sorted(_e), set(adlar)^set(_e)      # her efekt tek bir grupta
app._update_custom_mode(m["id"],"Gece",True); assert app._mode_name("c:"+m["id"])=="Gece"
app._toggle_favorite(); app._remove_custom_mode(m["id"]); assert app.mode_key=="b:Okyanus" and app.favorites==["b:Okyanus"]
sarki=dict(app._mode_sections())["♪  MÜZİK"]; assert len(sarki)==3*len(r.MUSIC_EFFECTS) and app._mode_cls("b:Okyanus|Bas") is None
app._apply_mode(next(k for k in sarki if k.endswith("|Tiz"))); assert app.params.focus=="Tiz"; onceki=app.mode_key; app._next_mode()
assert app.mode_key!=onceki and app.mode_key in sarki
m=app._add_custom_mode("Bas kalbi", r.MUSIC_EFFECTS[0].name, {"palette":[{"rgb":[255,0,0],"on":True}],"focus":"Bas","sens":2.0,"thr":1.3})
assert (app.params.focus, app.params.sens, app.params.thr)==("Bas",2.0,1.3); app._remove_custom_mode(m["id"])
A=r.AudioAnalyzer(); A.updated=time.perf_counter(); A.state={"level":0.2,"bass":0.4,"mid":0.1,"treble":0.05,"bands":[i/16 for i in range(16)]}
A.ev["treble"]["count"][0]=3; A.ev["treble"]["time"][0]=time.perf_counter(); sb, st, sa=A.snapshot("Bas",2.0,1.5), A.snapshot("Tiz",1.0,1.2), A.snapshot()
assert abs(sb["level"]-0.8)<1e-9 and st["beats"]==3 and st["beat"]>0.9 and sa["beats"]==0 and sa["level"]==0.2 and sb["bands"][0]==0.0 and st["bands"][0]==0.5
app._apply_mode("b:Sabit renk"); palet((0,0,255)); app._set_sliders(intensity=100); app.layout_multi={gpu}
m=app._add_custom_mode("Kırmızım","Sabit renk",{"palette":[{"rgb":[255,0,0],"on":True}],"speed":1.0,"brightness":100,"intensity":100})
assert app.zone_modes=={gpu:"c:"+m["id"]} and app.mode_key=="b:Sabit renk"
assert bekle(lambda: renk(gpu)==(255,0,0) and renk(kb)==(0,0,255)), (renk(gpu), renk(kb))       # kendi rengiyle, diğerleri genel modda
app.layout_multi={gpu,kb}; assert app._target_key() is None
app.layout_multi={gpu}; assert app._target_key()=="c:"+m["id"]; app._reset_selected_modes(); assert not app.zone_modes
app.layout_multi=set(); app._remove_custom_mode(m["id"]); assert app._target_key()==app.mode_key
ok.append("favoriler, kendi modun, şarkı modu ayarları, cihaza özel mod")

# --- kaydırıcılar ve yoğunluk
app._set_sliders(speed=100, bright=40); assert abs(app.params.speed-r.speed_from_pct(100))<1e-6 and app.brightness==0.4
app._set_slider_max({"speed_ms":500,"bright":50,"intensity_ms":100}); app._set_sliders(bright=100)
assert abs(app.params.speed-2.0)<1e-6 and abs(app.brightness-0.5)<1e-6 and abs(r.intensity_tau(100)-0.1)<1e-9
app._set_slider_max(dict(r.SLIDER_MAX_DEFAULT)); assert app.brightness==1.0
tau=[r.intensity_tau(p) for p in range(10,100,10)]; oran=[a/b for a,b in zip(tau,tau[1:])]; assert max(oran)/min(oran)<1.01 and r.intensity_tau(100)==0
palet((255,0,0)); app._set_sliders(intensity=30); assert bekle(lambda: renk(ram)[0]>=250, 8)
palet((0,0,255)); time.sleep(0.12); c=renk(ram); assert 20<c[2]<250 and c[0]>5, c              # %30: yumuşak geçiş
app._set_sliders(intensity=100); palet((255,0,0)); time.sleep(0.1); assert renk(ram)==(255,0,0)      # %100: anında
ok.append("kaydırıcılar, yoğunluk")

# --- klavye / fare tepkileri
app._set_reaction("kb", r.KB_KEY); app._set_reaction("ms", r.MS_ALL)
assert bekle(lambda: len(listeners)>=2)          # kanca ilk tepki açılınca kurulur
kl, ml = r.INPUT, listeners[1]
q=NS(name=None, vk=0x51, char="q"); qi, esc, capsi=(keys.index("Key: "+k) for k in ("Q","Escape","Caps Lock"))
def bas(k=q): kl.on_release(k); kl.on_press(k)
palet((0,0,0)); app.react_colors=[(0,255,0)]; time.sleep(0.3)
bas(); assert bekle(lambda: renk(kb,qi)[1]>150, 0.5) and renk(kb,esc)==(0,0,0)
ml.olay(0x201,0); assert bekle(lambda: renk(fare)[1]>150, 0.5)
app._set_reaction("kb", r.KB_HEX); time.sleep(0.7); bas(); assert bekle(lambda: renk(kb,qi)[1]>150 and renk(kb,keys.index("Key: W"))[1]>150, 0.5) and renk(kb,keys.index("Key: Space"))==(0,0,0)
satirlar=["`1234567890-=","T.QWERTYUIOP[]","C.ASDFGHJKL;'","L<ZXCVBNM,./","....._"]; ad=[a for s in satirlar for a in s if a!="."]       # altıgen: Apex 5'in harita düzeni
yer=[(c,y+1) for y,s in enumerate(satirlar) for c,a in enumerate(s) if a!="."]; alti=lambda a: "".join(sorted(ad[i] for i in r.hex_neighbors((22,6,[c for c,_ in yer],[y for _,y in yer]),ad.index(a)) if ad[i]!=a))
assert (alti("S"),alti("G"),alti("Q"),alti("A"),alti("J"))==("ADEWXZ","BFHTVY","12ACTW","<CQSWZ","HIKMNU"), [alti(a) for a in "SGQAJ"]; assert r.hex_neighbors(None,3)=={3}
for md in (r.KB_ROW, r.KB_WAVE):
    app._set_reaction("kb", md); time.sleep(0.3)
    assert bekle(lambda: all(renk(z,i)==(0,0,0) for z in (kb,fan1) for i in range(10)), 3); t0=time.perf_counter(); bas(); assert bekle(lambda: any(renk(kb,i)[1]>60 for i in range(10)), 0.6), md
assert bekle(lambda: max(renk(fan1,i)[1] for i in range(60))>60, 1.3) and time.perf_counter()-t0>0.05, "dalga kasaya ulaşmadı"
r.INPUT.drain(); kl.on_press(q); kl.on_press(q); assert r.INPUT.drain()==[]      # otomatik tekrar yeni tepki değil
app._set_reaction("kb", r.KB_KEY); app.react_light={"kb":(0,0,255),"ms":None}; time.sleep(0.5)
bas(); assert bekle(lambda: renk(kb,qi)[2]>150 and renk(kb,qi)[1]<60, 0.5); app.react_light={"kb":None,"ms":None}
pos=[(x*10.0,y*10.0) for y in range(3) for x in range(10)]; sat=r.row_overlay([(0,0,0)]*30,90,[(0.0,r.row_leds(pos,(0,0,90,20),(40.0,10.0)))],0.02,(0,255,0))
assert sat[14][1]>100 and all(sat[i]==(0,0,0) for i in list(range(10))+list(range(20,30)))        # yalnızca basılan satır
assert r.mouse_led_for({"left button":0,"right button":1,"scroll wheel":2},"middle")==2 and r.mouse_led_for({"logo":0},"left") is None
assert r.mouse_led_for({"middle":0},"middle") is None and r.mouse_led_for({"middle mouse button":3},"middle")==3      # Rival 3'ün "Middle"ı gövde ışığı, tekerlek değil
# bölgeleri ayrı gelen fare (Rival 3: 4 tek LED) tek cihaz olur: ışıklar farenin önünden arkasına, renkler doğru LED'e; klavye ve anakart bölgeleri ayrı kalır
from sahte import Dev, DEVS, DeviceType, Zone, ZoneType
R3=Dev(0,"SteelSeries Rival 3",DeviceType.MOUSE,[Zone(x,1,ZoneType.SINGLE,None,[x]) for x in ("Front","Middle","Rear","Logo")],"HID9"); C3=NS(devices=[R3])
z3,i3=r.scan_devices(C3); f3="SteelSeries Rival 3 @HID9|Whole Mouse"; assert [(z["zid"],z["n"],z["lo"],z["hi"],z["z_start"]) for z in i3]==[(f3,4,4,4,0)], i3
y3=r.default_layout(i3,{},set()); t3,=app._build_targets(C3,z3,i3,{f3},set(),{},None,app.flow,"Yukarıdan aşağı",dict(y3),{})
with app.lock: app.layout.pop(f3,None)
assert t3["n_phys"]==4 and sorted(range(4),key=lambda i: t3["pos"][i][1])==[0,1,3,2] and len({round(p[1]) for p in t3["pos"]})==4, t3["pos"]      # ön, orta, logo, arka
assert r.default_layout([z for z in info if z["zid"]==fare],{},set())=={fare:dict(x=740.0,y=450.0,w=80.0,h=110.0,vertical=True,rev=False)}
assert len(r.scan_devices(NS(devices=DEVS[:1]))[1])==3
fp=[(20+x*80,30+y*110) for x,y in ((.5,.05),(.25,.1875),(.75,.1875),(.25,.375),(.75,.375),(.25,.625),(.75,.625),(.75,.8125),(.25,.8125),(.5,.95))]; fk=(20,30,80,110)      # Rival 5'in ışıkları
assert [r.mouse_hex(fp,fk,i) for i in (0,1,2)]==[{0,1,2,3,4},{0,1,2,3,4,5},{0,1,2,3,4,6}] and r.mouse_hex([(5,5)],fk,0)=={0}      # tekerlek, sol, sağ
def sutun(i): return {j for a in range(1,13) for j,x in enumerate(r.row_overlay([(0,0,0)]*10,fk[3],[(0.0,r.column_leds(fp,fk,fp[i]))],a/10,(0,255,0))) if x[1]>40}
assert (sutun(1),sutun(2),sutun(0))==({1,3,5,8},{2,4,6,7},{0,9}), [sutun(i) for i in (1,2,0)]
app._set_reaction("kb","Kapalı"); tek=dict(id="f",dtype="MOUSE",keys={"scroll wheel":0,"body left 1":1,"body right 1":2},pos=fp,box4=fk,n=10,mat=None)      # tıklama → motor → ışık
for md,yanan in ((r.KB_HEX,{0,1,2,3,4,6}),(r.MS_COL,{2,4,6,7})):
    fx=NS(switched=0,spot=[],wave=[],row=[]); fc=NS(react_kb="Kapalı",react_ms=md,lock_cfg={},kb_life=.2,ms_life=2.0)
    r.INPUT.events.append(("click","right")); app._read_inputs(10.0,fc,[tek],fx); kare=[app._draw_reactions(tek,[(0,0,0)]*10,10+a/10,fc,fx,(255,0,0),(0,255,0)) for a in range(20)]
    assert {j for k in kare for j,x in enumerate(k) if x[1]>40}==yanan and not any(x[0] for k in kare for x in k), md
assert r.OLD_REACTIONS["Tuş ışığı (yatay dalga)"]==r.KB_ROW in r.KB_REACTIONS      # eski ad ayarda kalmışsa seçim kaybolmasın
assert r.KB_REACTIONS[:3]==r.MOUSE_REACTIONS[:3]==("Kapalı","Mod değiştir","Renk değiştir")
app._set_reaction("kb","Kapalı"); app._set_reaction("ms","Kapalı")
ok.append("tuş ışığı, satır, dalga, fare, tekrar, kendi rengi")

# --- oyun ışıkları: örnek CS2 verisi gerçek sunucuya gönderilir; can, ölüm, olaylar, geçersiz veri, oyunun kapanması
import http.client
from studio import oyun_isik as oi
eski_oi=(app.react_kb, app.react_ms, app.effect_cls, [dict(x) for x in app.palette], app.speed_pct, app.bright_pct, app.intensity)
app._set_reaction("kb", "Kapalı"); app._set_reaction("ms", "Kapalı"); efekt(r.Static); palet((0,0,200)); app._set_sliders(50,100,100)
cfg=tempfile.mkdtemp(prefix="rgb_cs2_"); dosya=os.path.join(cfg, oi.CS2_DOSYA); steel=os.path.join(cfg,"gamestate_integration_steelseries.cfg"); open(steel,"w").close()
oa=oi.oyun_ayari({}); assert not oa["acik"] and all(oa[t] for t,_ in oi.OYUN_TEPKILERI); oa["acik"]=True
def veri(can=100, oldurme=0, ben="1", bomba=None, kazanan=None, anahtar=None, no=730):
    return {"provider":{"name":"Counter-Strike: Global Offensive","appid":no,"steamid":"1"}, "auth":{"token":anahtar or oa["anahtar"]},
            "player":{"steamid":ben,"team":"CT","activity":"playing","state":{"health":can,"armor":0,"round_kills":oldurme}},
            "round":{"phase":"live", **({"bomb":bomba} if bomba else {}), **({"win_team":kazanan} if kazanan else {})}}
def yolla(d, ham=None):
    h=http.client.HTTPConnection("127.0.0.1", oi.OYUN._sunucu.server_address[1], timeout=5)
    h.request("POST","/",ham if ham is not None else json.dumps(d)); kod=h.getresponse().status; h.close(); return kod
with mock.patch.object(oi,"cs2_klasorleri",lambda: [cfg]), mock.patch.object(oi,"OYUN_SUS",1.0):
    assert bekle(lambda: renk(fare)==(0,0,200)==renk(fan1)), renk(fare)
    assert oi.OYUN.uygula(oa, app.wake)=="" and oi.OYUN._sunucu.server_address[0]=="127.0.0.1"
    assert f'"http://127.0.0.1:{oi.OYUN._sunucu.server_address[1]}/"' in open(dosya).read() and oa["anahtar"] in open(dosya).read()
    # can: doluyken mod olduğu gibi, azaldıkça bütün cihazlar kırmızıya döner
    assert yolla(veri())==200; time.sleep(.15); assert renk(fare)==(0,0,200)
    assert yolla(veri(50))==200 and bekle(lambda: renk(fare)==renk(fan1)==renk(kb)==(127,0,100), .5), renk(fare)
    assert yolla(veri(10))==200 and bekle(lambda: renk(fare)[0]>220 and renk(fare)[2]<30, .5), renk(fare)
    # can klavyede, öldürme farede: her tepki yalnızca kendi cihazlarında yanar, ötekiler kendi modunda kalır
    bos=oi.OYUN._ayar["haric"]; oi.OYUN._ayar["haric"]={**bos,"can":[fare],"oldurme":[kb]}
    assert bekle(lambda: renk(fare)==(0,0,200) and renk(kb)[0]>220, .5), renk(fare)
    yolla(veri(10,oldurme=1)); assert bekle(lambda: renk(fare)[1]>100, .5) and renk(kb)[0]>220 and renk(kb)[1]<30, (renk(fare),renk(kb))
    oi.OYUN._ayar["haric"]=bos; assert bekle(lambda: renk(fare)[0]>220, 1.5), renk(fare)
    # geçersiz veri işlenmez ve son durumu değiştirmez
    for d in (veri(100,anahtar="yanlış"), veri(100,no=570), veri(500), veri("9"), veri(True), veri(100,oldurme=-1), [], {"auth":[]}): assert yolla(d)==403, d
    for ham, kod in ((b"{bozuk",400), (b"\xff\xfe",400), (b"",413), (b" "*(oi.EN_COK_BAYT+1),413)): assert yolla(None,ham)==kod, kod
    assert oi.OYUN._can==10
    # ölüm: kısa beyaz ışık, sonra mod; izlenen oyuncunun canı bizim ışığımızı değiştirmez
    assert yolla(veri(0))==200 and bekle(lambda: min(renk(fare))>150, .5), renk(fare)
    for _ in range(4): time.sleep(.5); yolla(veri(20,ben="2"))
    assert bekle(lambda: renk(fare)==(0,0,200), .5), renk(fare)
    # oyun kapanınca (veri kesilince) önceki ışıklar geri gelir; oyun yeniden açılınca süren durum olay sayılmaz
    yolla(veri(20)); assert bekle(lambda: renk(fare)[0]>150, .5)
    assert bekle(lambda: renk(fare)==renk(fan1)==(0,0,200), 2), renk(fare)
    yolla(veri(100,3,bomba="planted",kazanan="T")); assert not oi.OYUN._olaylar
    # tepkiler tek tek kapatılır
    yolla(veri(100,3)); yolla(veri(100,4,bomba="planted",kazanan="CT")); yolla(veri(0,4,bomba="planted",kazanan="CT"))
    t=time.perf_counter(); renkler=lambda: {c for c,*_ in oi.OYUN.katman(t)}; R_=oi.OYUN_OLAYLARI
    acik={"olum":{R_["olum"][0]}, "oldurme":{R_["oldurme"][0]}, "bomba":{R_["bomba"][0]}, "raunt":{R_["kazandi"][0]}}
    assert renkler()==set().union(*acik.values())
    for ad, c in acik.items(): oi.OYUN._ayar[ad]=False; assert not renkler()&c, ad; oi.OYUN._ayar[ad]=True
    yolla(veri(30)); t=time.perf_counter(); assert oi.CAN_RENGI in renkler(); oi.OYUN._ayar["can"]=False; assert oi.CAN_RENGI not in renkler()
    # kapatılınca dosyamız silinir (başkasınınki kalır), sunucu durur
    assert oi.OYUN.uygula({**oa,"acik":False}, app.wake)=="" and os.listdir(cfg)==[os.path.basename(steel)] and oi.OYUN._sunucu is None and oi.OYUN.katman(t)==[]
with mock.patch.object(oi,"cs2_klasorleri",lambda: []): assert "bulunamadı" in oi.OYUN.uygula(oa, app.wake) and oi.OYUN._sunucu is None
oi.OYUN.uygula({}, app.wake); shutil.rmtree(cfg)
app._set_reaction("kb", eski_oi[0]); app._set_reaction("ms", eski_oi[1]); efekt(eski_oi[2]); app.palette=eski_oi[3]; app._sync_palette(); app._set_sliders(*eski_oi[4:6], eski_oi[6]*100)
ok.append("oyun ışıkları (CS2: can, ölüm, kapanma)")
# --- kilit tuşları: durum kancadan izlenir, kalıcı renk ve yanıp sönme, klavyenin kendi göstergesi
assert r.lock_led_map(["a","num lock","x","num lock led","caps_lock"])=={"num":[1,3],"caps":[4]}
assert r.lock_led_index({"capslock":4},"caps")==4 and r.lock_led_index({"scrlk":2},"scroll")==2 and r.lock_led_index({"numpad 1":4},"num") is None
I=r.INPUT; caps=NS(name="caps_lock", vk=None)
def kilit(acik, yanip):
    I.lock_track.clear(); I.lock_down.clear(); I.lock_flash.clear()
    with app.lock: app.lock_keys={"caps":acik,"num":False,"scroll":False}; app.lock_flash=yanip; app.lock_color=(1,250,3); app.lock_flash_color=(250,2,4)
r.read_lock_keys=lambda: {"caps":True,"num":False,"scroll":False}; kilit(True, False)
assert bekle(lambda: renk(kb,capsi)==(1,250,3) and I.lock_base["caps"])
assert I.lock_key_press(caps) is False; I.lock_key_release(caps)        # program açılırken açıktı: ilk basış kapatır
r.read_lock_keys=lambda: {"caps":False,"num":False,"scroll":False}; kilit(True, False); assert bekle(lambda: renk(kb,capsi)!=(1,250,3) and not I.lock_base["caps"])
assert I.lock_key_press(caps) is True and I.lock_key_press(caps) is None      # basılı tutmak çevirmez
assert bekle(lambda: renk(kb,capsi)==(1,250,3)); I.lock_key_release(caps); assert I.lock_key_press(caps) is False; I.lock_key_release(caps)
assert bekle(lambda: renk(kb,capsi)!=(1,250,3)) and [f[:2] for f in I.lock_flash]==[("caps",True),("caps",False)]
kilit(True, True); app.react_time={"kb":1.5,"ms":None}; time.sleep(0.4); t0=time.time(); I.lock_key_press(caps); I.lock_key_release(caps)
time.sleep(0.1); assert 0<renk(kb,capsi)[0]<200      # bir anda değil, yavaşça belirir
assert bekle(lambda: renk(kb,capsi)==(250,2,4), 1)                   # sonra yanıp sönme rengi tek başına
while time.time()-t0<1.3: assert renk(kb,capsi)!=(1,250,3); time.sleep(0.05)
assert bekle(lambda: renk(kb,capsi)==(1,250,3)); I.lock_key_press(caps); I.lock_key_release(caps); time.sleep(0.45); assert 20<renk(kb,capsi)[0]<230      # kapanınca yavaşça söner
assert bekle(lambda: renk(kb,capsi)[0]<5, 1.5)
app._set_reaction("kb", r.KB_KEY); app.react_light={"kb":(0,0,255),"ms":None}; kilit(True, True); I.lock_track["caps"]=(True,0.0); time.sleep(0.3)
t0=time.time(); kl.on_press(caps); kl.on_release(caps); mavi=[]
while time.time()-t0<1.6: mavi.append(renk(kb,capsi)[2]); time.sleep(0.02)
assert max(mavi[5:])<40, "kapanış ışığı bitince tuş tepkisi yeniden parladı"
# art arda basış: ışık o anki parlaklığından sürer, sıfırdan başlayıp titremez
ciz=lambda: r.Motor._draw_locks({"n":1,"lock_leds":{"caps":[0]},"keys":{"x":0}},[(0,0,0)],kc,{},[(0,0,0)])[0][0]
kc=NS(lock_cfg={"caps":True},lock_col=(255,255,255),lock_flash=True,lock_flash_col=(255,0,0),react_kb=r.KB_KEY,kb_life=1.5)
for ara in (0.15,0.3,0.6):
    simdi=time.time(); once=None
    for adim in range(6):
        I.lock_flash.clear(); I.lock_flash.extend(("caps",j%2==0,simdi-(adim-j)*ara) for j in range(adim+1)); I.lock_track["caps"]=(adim%2==0,simdi)
        with mock.patch("time.time",lambda: simdi): yeni=ciz()
        assert once is None or abs(yeni-once)<5, (ara,adim,once,yeni)
        with mock.patch("time.time",lambda: simdi+ara): once=ciz()
app._set_reaction("kb","Kapalı"); app.react_light={"kb":None,"ms":None}; app.react_time={"kb":None,"ms":None}; kilit(False, True)
# kulaklığın pili azaldı: klavye üç kez kırmızı yanıp söner, öteki cihazlar ve ışığı kapalı klavye değişmez, sonra eski renk döner
hr=lambda dt,an,bright=1.0: r.Motor._hedef_rengi(NS(uyari_an=10.0),dict(id="x",n=2,test=None,dtype=dt,keys={},mul=1.0),NS(zone_ov={},flow="",zone_bright={},power=True,bright=bright,probe=None),
    NS(wave=[],row=[],spot=[],locks={}),NS(now=an,uyari=None,oyun=[],modes={"":(r.Static,None)},katmanli={"":{"x":[(0,90,0)]*2}},hue_sh={},own_look={},general=(bright,1.0,1.0)))[0]
kare=[hr("KEYBOARD",10+a/50) for a in range(int(r.UYARI_SURE*50))]; assert not any(x[1] for x in kare) and sum(a[0]<128<=b[0] for a,b in zip(kare,kare[1:]))==3
assert hr("MOUSE",10.4)==hr("KEYBOARD",9.9)==hr("KEYBOARD",10+r.UYARI_SURE)!=hr("KEYBOARD",10.4) and hr("KEYBOARD",10.4,0.0)[0]==0
app._pil_uyarisi(); assert bekle(lambda: renk(kb,capsi)[0]>200 and renk(kb,capsi)[1]==0) and bekle(lambda: time.perf_counter()-app.uyari_an>r.UYARI_SURE)
app.lock_keys["caps"]=True; app._update_lock_info(); assert "Caps (LED 7)" in app.lock_info and app._lock_found==[(kb,7)]; app.lock_keys["caps"]=False
L=r.LockLights(); yz=[]; L.write=lambda d,f: yz.append((d,f)); D={"1038:161C":frozenset({"caps"})}
I.lock_track.update({"caps":(True,1.0),"num":(True,1.0),"scroll":(False,1.0)}); L.update(D,0); assert bekle(lambda: yz==[("1038:161C",2)]), yz
L.update(D,0); time.sleep(0.1); assert len(yz)==1                     # değişmedi: yeniden yazılmaz
I.lock_track["num"]=(False,2.0); L.update(D,0); assert bekle(lambda: yz[1:]==[("1038:161C",0)]), yz
L.update({},0); assert bekle(lambda: yz[2:]==[("1038:161C",4)]), yz; L.restore(); assert len(yz)==3; I.lock_track.clear()
ok.append("kilit tuşları")

# --- bildirim ışığı: uygulama seçimi, rahatsız etme, tekrar sınırı, cihaz seçimi, önceki görünümün aynen dönmesi
from studio import anahtarlar as A, bildirim as B
DC,WA=("com.squirrel.Discord.Discord","Discord"),("WhatsApp!App","WhatsApp")
# okuma: yalnızca yeni bildirimin uygulamasına bakılır; içeriği veren alana (bildirimde sıra 6) hiç dokunulmaz, her nesne bırakılır
cagri=[]; verilen=[0]; izin=[1]
def com(p,i,*a):
    p=getattr(p,"value",p); cagri.append((p,i))
    if i==2: verilen[0]-=1
    elif (p,i)==(2,7): a[0][0]=izin[0]                # GetAccessStatus
    elif (p,i)==(2,10): a[1][0]=3; verilen[0]+=1       # GetNotificationsAsync
    elif (p,i)==(4,7): a[0][0]=2                       # Size
    elif (p,i)==(4,6): a[1][0]=100+a[0].value; verilen[0]+=1      # GetAt
    elif p>=100 and i==8: a[0][0]=p-90                 # Id: 10, 11
def ver(p,i): p=getattr(p,"value",p); cagri.append((p,i)); verilen[0]+=1; return {1:2,2:3}.get(p) or (200 if i==7 else 300)
def sonuc(op,kutu,sn): verilen[0]+=1; kutu.value=4 if sn==5 else 2; return True
def fab(*a): verilen[0]+=1; return 1
with mock.patch.multiple(B, _com_call=com, _out=ver, _result=sonuc, fabrika=fab, com_init=lambda: None, _yazi=lambda p,i: {200:DC[0],300:DC[1]}[p]):
    assert B.oku({10})==({10,11},[DC]) and verilen==[0] and (101,7) in cagri and (100,7) not in cagri and not {(100,6),(101,6)}&set(cagri), cagri
    izin[0]=2; b=B.Bildirimler(); assert b.bak([],0)==([],[]) and b.hata==B.IZIN_YOK and verilen==[0]
# rahatsız etme: kullanıcının seçimi ya da Windows'un kendiliğinden açtığı (tam ekran)
for secim,an,sessiz in ((A._NORMAL,"",False),(A._NORMAL,A._NORMAL,False),(A._ONCELIKLI,"",True),(A._NORMAL,"Microsoft.QuietHoursProfile.AlarmsOnly",True)):
    with mock.patch.multiple(A, _sessiz_ayar=lambda: 0, _profil=lambda p,i: {3:secim,10:an}[i], _com_call=lambda *a: None): assert A.sessiz_mi() is sessiz
merkez, sessiz={1:DC}, [False]                        # bildirim merkezinde duranlar
B.oku=lambda bilinen: (set(merkez),[u for no,u in merkez.items() if no not in bilinen]); B.sessiz_mi=lambda: sessiz[0]
uyg=[dict(k=DC[0],ad="Discord",acik=True,renk="#0000ff",cihazlar=None),dict(k=WA[0],ad="WhatsApp",acik=False,renk="#00ff00",cihazlar=None)]
b=B.Bildirimler(); renkler=lambda t: [u["renk"] for u in b.bak(uyg,t)[0]]; assert b.bak(uyg,0)==([],[DC])                                             # program açılırken duran bildirim yakmaz
merkez[2]=WA; assert b.bak(uyg,1)==([],[WA]) and b.bak(uyg,2)==([],[])                      # kapalı uygulama yakmaz
merkez[3]=DC; assert b.bak(uyg,3)==([u for u in uyg if u["k"]==DC[0]],[DC]) and b.bak(uyg,4)[0]==[]                 # aynı bildirim ikinci kez yakmaz
for i in range(1,B.ARA_SN): merkez[10+i]=DC; assert b.bak(uyg,3+i)[0]==[], i                # art arda gelenler
assert b.bak(uyg,3+B.ARA_SN)[0]==[]; merkez[50]=DC; assert renkler(4+B.ARA_SN)==["#0000ff"]      # aradakiler birikip sonradan yanmaz
sessiz[0]=True; merkez[51]=DC; assert b.bak(uyg,100)[0]==[]; sessiz[0]=False; assert b.bak(uyg,101)[0]==[]      # rahatsız etmedeyken gelen sonra da yakmaz
merkez[52]=DC; assert b.bak([{**u,"cihazlar":[]} for u in uyg],102)[0]==[]; merkez[56]=DC; assert renkler(102)==["#0000ff"]                                              # yanmayan ışık sınırı işletmez
merkez[53]=DC; B.sessiz_mi=mock.Mock(side_effect=OSError("yok")); assert b.bak(uyg,200)[0]==[] and b.hata; B.sessiz_mi=lambda: sessiz[0]      # okunamayan durumda yanmaz
b.sifirla(); merkez[54]=DC; assert b.bak(uyg,300)[0]==[] and not b.hata                     # kapalıyken birikenler
for bozuk in (None,[],{"uygulamalar":5,"cihazlar":"x"},{"uygulamalar":[3,{"k":""},{"k":["a"]}]}): assert B.temizle(bozuk)=={"uygulamalar":[]}, bozuk
assert B.temizle({"acik":True})=={"acik":True,"uygulamalar":[]} and "acik" not in B.temizle({"acik":1})
assert B.temizle({"uygulamalar":[{"k":"a","acik":1,"renk":"kırmızı"},{"k":"b","cihazlar":None}],"cihazlar":["z",3]})=={"uygulamalar":[{"k":k,"ad":k,"acik":False,"renk":B.RENK,"cihazlar":c} for k,c in (("a",["z"]),("b",None))]}      # eski ortak cihaz listesi uygulamalara geçer
# motorla: özellik kapalıyken okunmaz; yeni uygulama kapalı eklenir; ışık yalnızca seçilen cihazda yanar, bitince görünüm aynıdır
kp=r.Kopru(app); efekt(r.Static); palet((90,30,10)); kilit(False,False); app._set_reaction("kb","Kapalı"); merkez.clear(); merkez[1]=DC
app._bildirim_bak(0); assert not app.s["bildirim"] and app.s["bildirim_isik"]["uygulamalar"]==[] and app.bildirimler.bilinen is None
kp.ozellik("bildirim",True); app._bildirim_bak(0); assert app.bildirimler.bilinen is None and not kp.isiklar()["bildirim"]["acik"]      # Sistem'den açıldı, Işıklar'da daha kapalı
assert kp.bildirim_ac(True)["bildirim"]["acik"]; app._bildirim_bak(time.perf_counter()); u,=kp.isiklar()["olaylar"]["bildirim"]; assert (u["ad"],u["acik"],u["cihazlar"])==("Discord",False,[kb])      # cihaz seçilmediyse klavye
merkez[60]=WA; app._bildirim_bak(time.perf_counter()); cihaz=lambda: {u["ad"]:set(u["cihazlar"]) for u in kp.isiklar()["olaylar"]["bildirim"]}
kp.bildirim_uygulama(DC[0],True,"#0000ff"); kp.mod_cihaz("bildirim",[fare],True); assert cihaz()=={"Discord":{kb,fare},WA[1]:{kb,fare}}      # şeritten: bütün uygulamalara
kp.mod_cihaz("bildirim",[kb],False,WA[0]); kp.mod_cihaz("bildirim",[fare],False,DC[0]); assert cihaz()=={"Discord":{kb},WA[1]:{fare}}      # her uygulama kendi cihazında
assert {"k":DC[0],"ad":"Discord","acik":True,"renk":"#0000ff","cihazlar":[kb]} in r.load_settings()["bildirim_isik"]["uygulamalar"]
def kare():
    with app.lock: return {z:[tuple(x) for x in l] for z,l in app.preview.items()}
time.sleep(1); once=kare(); assert len(set(once[kb]))==1 and kare()==once
def yak(no): merkez[no]=DC; app.bildirimler.son=-math.inf; t=time.perf_counter(); app._bildirim_bak(t); return t
t0=yak(2); mavi=[]; digeri=set()
while time.perf_counter()-t0<B.SURE_SN-0.1: x=kare(); mavi.append(x[kb][0][2]); digeri.add(x[fare][0]); time.sleep(0.01)
assert max(mavi)>240 and digeri=={once[fare][0]}, (max(mavi),digeri)
assert sum(a<128<=c for a,c in zip(mavi,mavi[1:]))==B.SURE_SN, "saniyede bir parlamadı"
assert bekle(lambda: kare()==once,1); time.sleep(0.3); assert kare()==once, "önceki görünüm dönmedi"
kp.bildirim_uygulama(WA[0],True,"#00ff00"); merkez[61]=WA; yak(62); time.sleep(.5); x=kare(); assert x[kb][0][2]>200 and x[fare][0][1]>200, (x[kb][0],x[fare][0])      # birlikte gelenler: Discord klavyede, WhatsApp farede
assert bekle(lambda: kare()==once,4)
yak(3); time.sleep(0.4); assert kare()!=once; kp.ozellik("bildirim",False); assert bekle(lambda: kare()==once,0.5); kp.ozellik("bildirim",True)      # kapatınca hemen söner
assert bekle(lambda: kare()!=once,0.5); kp.bildirim_ac(False); assert bekle(lambda: kare()==once,0.5) and app.s["bildirim"]; kp.bildirim_ac(True)
app.power=False; app.wake.set(); assert bekle(lambda: renk(kb)==(0,0,0)); app._bildirim_bak(0); t0=yak(4)
while time.perf_counter()-t0<1: assert renk(kb)==(0,0,0); time.sleep(0.01)                      # ışıklar kapalıyken yanmaz
app.power=True; kp.ozellik("bildirim",False); app.bildirim_isigi=None; app.wake.set(); pompala(app)
ok.append("bildirim ışığı")

# --- kısayollar ve Renk değiştir
K=lambda **kw: NS(**{"name":None,"vk":None,"char":None,**kw})
assert r.hotkey_name(K(name="ctrl_l"))=="ctrl" and r.hotkey_name(K(vk=0x4D, char="\r"))=="m" and r.hotkey_label(["m","ctrl","shift"])=="Ctrl + Shift + M"
I.down.clear(); I.drain(); assert app._add_hotkey(["ctrl","m"],"color") and app._add_hotkey(["mouse:x1"],"mode"); app._autosave(); assert app.s["hotkeys"]==app.hotkeys
assert I.key_down("m") is None and I.key_down("ctrl")=="color" and I.key_down("ctrl") is None     # tek tuş değil; basılı tutmak tekrarlamaz
I.key_up("ctrl"); I.key_up("m"); assert I.key_down("mouse:x1")=="mode" and I.key_down("mouse:left") is None; I.key_up("mouse:x1")
def kisayol(): time.sleep(0.2); I.drain(); I.key_down("ctrl"); I.key_down("m"); I.key_up("m"); I.key_up("ctrl")
time.sleep(0.2)                              # yukarıdaki basışları motor işlesin
app.react_colors=[(7,7,7),(9,9,9)]; n=app.react_idx; kisayol(); assert bekle(lambda: app.react_idx>n)
app._set_color_switch("random"); n=app.react_idx; kisayol(); assert bekle(lambda: app.react_idx>n)
assert bekle(lambda: app.params.colors and all(tuple(c) not in ((7,7,7),(9,9,9)) for c in app.params.colors)); app._set_color_switch("list")
assert [round(x) for x in r.hue_rotate((255,0,0),1/3)]==[0,255,0] and [round(x) for x in r.hue_rotate((255,255,255),0.4)]==[255,255,255]
H=lambda i,d,g=None: {"id":i,"dtype":d,"gid":g}; sc=r.Motor._color_scope        # kısayolun cihazı bir gruptaysa yalnızca cihaz + grubu
tg=[H("Rival @HID: VID_1038&PID_183C&MI_00|Whole Mouse","MOUSE","g1"),H("RAM|DRAM","DRAM","g1"),H("Apex @HID: VID_1038&PID_161C|Keyboard","KEYBOARD"),H("GPU|GPU","GPU","g2")]
grup={tg[0]["id"],tg[1]["id"]}; assert sc(tg,frozenset(["hid:1038:183C:FFC1:00ad0201"]))==sc(tg,frozenset(["mouse:x1"]))==sc(tg,frozenset(["mouse:"]))==grup
assert sc(tg,frozenset(["ctrl","m"])) is sc(tg,frozenset(["hid:dead:beef:1:2"])) is sc(tg,frozenset()) is None
app.hue_shift={}; kisayol(); assert bekle(lambda: len(app.hue_shift)==len(app.zone_info)) and all(o>0 and p==0 for o,p in app.hue_shift.values())
app._sync_palette(); assert app.hue_shift=={}                              # palet elle değişince sıfırlanır
app.react_colors=[(255,255,255)]; c0=list(app.params.colors)               # listede tek renk: palet modlarının tonu kayar, palet bozulmaz
for n in (1,2): kisayol(); assert bekle(lambda: app.hue_shift and all(abs(p-n/6)<1e-6 for o,p in app.hue_shift.values())), app.hue_shift
assert list(app.params.colors)==c0; palet((255,0,0)); efekt(r.Static); app.hue_shift={z["zid"]:(0.0,1/3) for z in app.zone_info}
assert bekle(lambda: (lambda c: c[1]>c[0] and c[1]>c[2])(srv.last_color(1)[1][0])); app.hue_shift={}
R="hid:1038:183C:FFC1:00ad02%s1f2c0000"; I.set_hotkeys([{"keys":[R%"01"],"action":"color"}]); I.drain()       # durum bildiren cihaz tuşu
for s in ("01","00","01","00"): assert I.key_down(R%s)=="color", s; I.key_up(R%s)
assert I.key_down("hid:1038:183C:FFC1:00ae03001f2d0000") is None and I.key_down("hid:1038:161C:FFC1:00ad02001f2c0000") is None
I.set_hotkeys([{"keys":[R%"01"],"action":"color"},{"keys":[R%"00"],"action":"mode"}]); assert I.key_down(R%"00")=="mode"; I.key_up(R%"00")
I.down.clear(); app._remove_hotkey(0); app._remove_hotkey(0); assert not app.hotkeys
ok.append("kısayollar, renk değiştir kapsamı")

# --- çakışan programlar ve öncelik
from studio import surec
gercek=surec.surecler; surec.surecler=lambda ad=None: [surec.Surec(i,ad) for i,ad in enumerate(("SteelSeriesGG.exe","SteelSeriesEngine.exe","RGBFusion.exe","explorer.exe","OpenRGB.exe"),11)]
assert [x["app"] for x in r.find_conflicts()]==["Gigabyte RGB Fusion","SteelSeries GG"]==[x["app"] for x in r.find_conflicts(surec.surecler())] and not r.find_conflicts([])
surec.surecler=gercek
r.find_conflicts=lambda *a: app.conflicts; palet((9,9,9))      # izleyici bu bilgisayarda gerçekten açık olan programı görmesin
time.sleep(0.4)
def yazim(sn):
    with srv.lock: n=len(srv.log)
    time.sleep(sn)
    with srv.lock: return sum(e[1]==1 for e in srv.log[n:])
app.conflicts=[]; n0=yazim(1.0); app.s["priority_mode"]=True; app.conflicts=[{"app":"x","procs":[]}]; time.sleep(0.2); n1=yazim(1.0); app.conflicts=[]
assert n0<=3 and n1>=7, (n0, n1)               # çakışma varken değişmeyen kare sık yazılır; yokken yalnızca canlı tutma
ok.append(f"çakışan programlar, öncelik ({n0} -> {n1} yazma/sn)")

# --- fan hedefi (özel eğri, kapalı döngü)
st={}; cfg={"mode":"Özel eğri","source":"Anakart","points":[[30,500],[60,1000]]}; hedef=lambda t,rpm,s: r.fan_target(cfg,"case",{"Anakart":t,"CPU":50.0},rpm,s)
p1=hedef(45.0,None,st); assert abs(st["rpm_target"]-750)<1e-6 and abs(p1-37.5)<1e-6; p2=hedef(45.0,500.0,st); assert p2>p1>0 and hedef(45.0,1200.0,st)<p2
assert hedef(90.0,1000.0,{})==100.0

# --- kayıt: değişince yazılır, bozuk dosyada yedek okunur; temalar, gizli cihaz, tepsi
app.react_kb="Mod değiştir"; app._autosave(); assert r.load_settings()["react_kb"]=="Mod değiştir"
app.react_kb="Kapalı"; app._autosave(); open(r.SETTINGS_FILE,"w").write("{bozuk"); assert r.load_settings()["react_kb"]=="Mod değiştir"
app._autosave(); app._hide_zone(ram, True); app._autosave(); assert app.s["hidden_zones"]==[ram]
app._save_user_theme(None,"Gece",dict(r.BUILTIN_THEMES["Karanlık"], accent="#ff0066")); app._apply_theme_name("Gece")
assert app._theme_colors("Gece")["accent"]=="#ff0066" and r.load_settings()["theme"]=="Gece"
app._remove_user_theme("Gece"); assert app.s["theme"]=="Mor" and not app.user_themes
app._set_tray_item("bright", True); app._set_tray_item("power", False); assert app.s["tray_items"]==["next_mode","favorites","bright"]
app._tray_action("bright:25"); assert app.bright_pct==25; app._tray_action("power"); assert app.power is False
assert bekle(lambda: renk(kb)==(0,0,0)); app._tray_action("power"); n=app.mode_key; app._tray_action("next"); assert app.mode_key!=n
app._tray_action("mode:b:Okyanus"); assert app.mode_key=="b:Okyanus" and r.load_settings()["mode"]=="b:Okyanus"
ok.append("fan eğrisi, kayıt ve yedek, temalar, tepsi")

# --- Ekran rengi: her cihaz ekranın tamamını birebir renkle gösterir, film şeridi sayılmaz, lamba dışarıda kalır; korumalı (siyah) videoda ses sürer
from studio import ekran_rengi as E
resim=lambda f: b"".join(bytes((*f(x,y)[::-1],0)) for y in range(E.BOY) for x in range(E.EN))
K,M=(200,0,0),(0,0,200); yari=lambda x,y: K if x<E.EN//2 else M
b=E.bolgeler(resim(yari)); assert len(b)==E.SUTUN*E.SATIR and b[0]==K and b[-1]==M       # renk değişmeden gelir
assert E.bolgeler(resim(lambda x,y: (0,0,0) if y<5 or y>30 else yari(x,y)))==b                      # sinema şeridi
assert E.bolgeler(resim(lambda x,y: (255,255,255) if (x,y)==(9,9) else (0,0,0))) is None             # siyahın üstündeki imleç görüntü değildir
import random; rs=random.Random(3)
for ust,alt,sol,sag in ((0,0,0,0),(5,0,0,0),(0,8,0,0),(0,0,7,15),(3,4,0,1)):      # rastgele resim ve siyah şeritler: her bölge kendi piksellerinin düz ortalaması
    w,h=E.EN-sol-sag,E.BOY-ust-alt; nokta={(x,y):tuple(rs.randrange(7,256) for _ in "rgb") for y in range(ust,ust+h) for x in range(sol,sol+w)}
    kutu=lambda i,j: [nokta[x,y] for y in range(ust+j*h//E.SATIR,ust+(j+1)*h//E.SATIR) for x in range(sol+i*w//E.SUTUN,sol+(i+1)*w//E.SUTUN)]
    beklenen=[tuple(sum(k)/len(k) for k in zip(*kutu(i,j))) for j in range(E.SATIR) for i in range(E.SUTUN)]
    out=E.bolgeler(resim(lambda x,y: nokta.get((x,y),(0,0,0)))); assert out==beklenen and type(out[0][0]) is float, (ust,alt,sol,sag)      # float: köprü JSON'a çevirebilsin
az=lambda n: E.bolgeler(resim(lambda x,y: (3,0,0) if y*E.EN+x<n else (0,0,0))); assert az(0) is None and az(46) is None and az(47)      # görüntü sayılma sınırı %2
assert set(E.bolgeler(resim(lambda x,y:(1,2,250))))=={(1,2,250)}
o=E.EkranOkuyucu(None,0); np_eski=sys.modules.get("numpy"); sys.modules["numpy"]=None; o._run(); assert "numpy" in o.error and not o._basladi      # numpy yok: okuma başlamaz, sayfa nedenini yazar
sys.modules.pop("numpy"); sys.modules.update({"numpy":np_eski} if np_eski else {})
o=E.EkranOkuyucu(None,0); o.isle(resim(yari),0); o.isle(resim(lambda x,y:(0,0,0)),1); assert not o.siyah; o.isle(resim(lambda x,y:(0,0,0)),1.6); assert o.siyah and o.izgara==b
o.isle(None,2); o.isle(resim(yari),2.1); assert not o.siyah
e=E.EkranRengi(); e.kaynak=NS(izgara=b,siyah=False); p=NS(c1=(9,9,9),c2=(9,9,9),speed=1.0)
k=e.kare([{"id":"a","n":2,"pos":[(0,0),(100,0)]},{"id":"b","n":2,"pos":[(400,300),(500,300)]},{"id":"t","n":1,"pos":[(50,0)]}],.01,p); assert k["a"]==k["b"]==[K,M] and k["t"]==[(100,0,100)], k
e=E.EkranRengi(); e.kaynak=NS(izgara=E.bolgeler(resim(lambda x,y: K if y<E.BOY//2 else M)),siyah=False)        # dikey şerit: satırların ortalaması
k=e.kare([{"id":"d","n":2,"pos":[(7,0),(7,90)]}],.01,p)["d"]; assert k==[K,M], k
assert E.KOPYA.oku((-9,-9,-8,-8),E.EN,E.BOY) is None and E.KOPYA._bekle>time.perf_counter() and E.KOPYA.kutu is None      # ekran kartından okunamıyor: hata çıkmaz, sırayı GDI alır
E.KOPYA.kapat(); E.KOPYA._bekle=0.0
resimler=[resim(yari)]; E._yakala=lambda: resimler[0]; app.layout_multi=set(); app.zone_modes={}; app._sync_zone_ov(); app.power=True; app._set_sliders(bright=100); app._apply_mode("b:Ekran rengi")
def renkli(): c=[renk(z) for z in (ram,gpu,kb,fan1,c2)]; return all(any(x) for x in c) and any(x[0]>x[2] for x in c)
assert bekle(renkli) and not r.AUDIO.active
app._apply_mode("b:Okyanus"); assert bekle(lambda: not E.EKRAN.active.is_set())                       # mod kapanınca ekran okunmaz
app.layout_multi={kb}; app._apply_mode("b:Ekran rengi"); app.layout_multi=set(); assert bekle(lambda: E.EKRAN.active.is_set() and renk(kb)[0]>90)      # tek cihaz
app.power=False; assert bekle(lambda: not E.EKRAN.active.is_set()); app.power=True
r.AUDIO.start=lambda: setattr(r.AUDIO,"active",True); resimler[0]=resim(lambda x,y:(0,0,0)); assert bekle(lambda: E.EKRAN.siyah and r.AUDIO.active)
assert bekle(lambda: 0<max(renk(kb))<60), renk(kb)                                                    # sessizken kısılır, sönmez
resimler[0]=resim(yari); assert bekle(lambda: not E.EKRAN.siyah and not r.AUDIO.active and max(renk(kb))>90)
tg=lambda i,t: {"id":i,"n":1,"pos":[(0,0)],"test":False,"dtype":t}; c=NS(zone_ov={}); P=NS(c1=(1,2,3),c2=(1,2,3),speed=1.0)
lk=app._katmanli_kareler(.01,c,[tg("L","LIGHT"),tg("Yeelight @IP: 1.2.3.4|x","UNKNOWN"),tg("F","CASE")],{"":(E.EkranRengi,P)})[""]; assert lk["L"]==lk["Yeelight @IP: 1.2.3.4|x"]==[(1,2,3)]!=lk["F"], lk
del r.AUDIO.start; app.zone_modes={}; app._sync_zone_ov(); app._apply_mode("b:Okyanus")
ok.append("ekran rengi: yer, film şeridi, lamba, korumalı video")

# --- oyunlar: Pacman klavyede satır satır gezer; Tetris yukarıdan düşer, dolan satır silinir
from studio import oyunlar as O; import random; random.seed(4); p=NS(c1=(9,9,9),c2=(9,9,9),speed=1.0)
mat={"id":"k","n":132,"pos":[(i%22,i//22) for i in range(132)],"mat":(22,6,[i%22 for i in range(132)],[i//22 for i in range(132)])}
e=O.Pacman(); e.kare([mat],.01,p); assert e.oyunlar["k"].yol[:2]==[0,1] and e.oyunlar["k"].yol[22:24]==[43,42]
mavi=0
for _ in range(1500): mavi+=any(c[2]>200 and c[0]<60 and c[1]<60 for c in e.kare([mat],.02,p)["k"])
assert mavi>20                                                                                        # dönüşte hayaletler maviye döner
e=O.Tetris(); satir=[]; silinen=0
for _ in range(9000):
    k=e.kare([mat],.02,p)["k"]; oy=e.oyunlar["k"]; silinen+=bool(oy.sil) and len(oy.sil)<6
    if len(satir)<20 and not oy.dolu: satir.append(max([i//22 for i,c in enumerate(k) if any(c)],default=-1))
assert satir==sorted(satir) and satir[-1]>satir[0] and silinen, (satir,silinen)
# Yılan oyunu, Tuğla kırma, Uzay savaşı, Pong: her boyda (LED'siz, tek LED, şerit, klavye) renkler geçerli, tur bitince yenisi başlar
serit=[{"id":str(n),"n":n,"pos":[(0,i) for i in range(n)]} for n in (0,1,2,20)]
for ad in ("Yılan oyunu","Tuğla kırma","Uzay savaşı","Pong"):
    e=O.OYUNLAR[ad](); tur=dict.fromkeys(["k","1","2","20"],0); hizli=NS(c1=(255,0,0),c2=(0,0,255),speed=4.0)
    for _ in range(6000):
        once={i:o.bitti for i,o in e.oyunlar.items()}; k=e.kare([mat]+serit,.02,hizli)
        for i in tur: tur[i]+=once.get(i,0)>0==e.oyunlar[i].bitti
        assert k["0"]==[] and len(k["k"])==132 and all(0<=v<=255 for c in k["k"]+k["20"] for v in c), ad
    assert min(tur.values())>1, (ad,tur)
# --- Animasyondan ışıklara: hazır animasyon sahneye yayılır; dosya kaydedilir, yeniden açılınca sürer; bozuk veri reddedilir
import base64; kp=r.Kopru(app); app.layout_multi=set(); app._apply_mode("b:Animasyondan ışıklara"); g=kp.isiklar()["goruntu"]; assert g["secim"]=="Pacman" and g["hazir"]==["Pacman","Pong","Tetris","Tuğla kırma","Uzay savaşı","Yılan oyunu"]
assert bekle(lambda: any(renk(kb)) or any(renk(ram)))
kare=lambda c: bytes(c)*(E.SATIR*E.SUTUN)
assert "hata" in kp.isik_dosya("x",base64.b64encode(b"123").decode()) and "hata" in kp.isik_dosya("x","?") and "hata" in kp.isik_animasyon("yok")
assert kp.isik_dosya("a.gif",base64.b64encode(kare((0,200,0))*3).decode())["goruntu"]["dosya"]=="a.gif"
assert bekle(lambda: renk(kb)[1]>150 and renk(kb)[0]==0) and r.load_settings()["animasyon"]=={"secim":"dosya","dosya":"a.gif"}
E.SECIM.kareler=b""; app._animasyon_yukle(); assert len(E.SECIM.kareler)==3*E.SATIR*E.SUTUN*3
E._yakala=lambda duvar=False: resim(lambda x,y: M) if duvar else resim(yari)
kp.isik_animasyon("duvar"); assert bekle(lambda: E.DUVAR.active.is_set() and renk(kb)[2]>150 and renk(kb)[0]<9) and not E.EKRAN.active.is_set()
kp.isik_ekran(1); assert E.SECIM.ekran==1; kp.isik_ekran(0)
app._apply_mode("b:Okyanus"); assert bekle(lambda: not E.DUVAR.active.is_set()) and kp.isiklar()["goruntu"] is None
ok.append("oyunlar, animasyondan ışıklara")

# --- sıcaklık (isi.py): renk maviden kırmızıya geçer; okunamazsa ışık beyaza döner, sönmez
from studio import isi as I
def derece(**t): r.FAN.temps={"Ekran kartı" if k=="GPU" else k:float(v) for k,v in t.items()}; r.FAN.okundu=time.monotonic()
mavi,kirmizi=(0,0,255),(255,0,0); yakin=lambda c,h: max(abs(a-b) for a,b in zip(c,h))<=3
assert I.oran(None,40,80) is None and [I.oran(x,40,80) for x in (20,40,60,80,99)]==[0,0,.5,1,1]
gecis=[I.isi_rengi(k/50) for k in range(51)]; assert yakin(gecis[0],mavi) and yakin(gecis[-1],kirmizi) and all(max(c)>=250 for c in gecis)
assert all(a[0]<=b[0]+1 and a[2]>=b[2]-1 and max(abs(x-y) for x,y in zip(a,b))<=12 for a,b in zip(gecis,gecis[1:])), gecis      # basamaksız, geri dönmeden
assert I.temizle(None)==I.temizle({"alt":"x","uyari":1,"kaynak":["a"]})==I.temizle({"uyarilar":[1]})==r.DEFAULTS["isi"] and I.temizle({"alt":95,"ust":20})["ust"]==100
assert I.temizle({"uyari":True,"uyari_kaynak":"Ekran kartı","uyari_derece":70,"haric":["z"]})["uyarilar"]=={"Ekran kartı":{"acik":True,"derece":70,"haric":["z"]},"CPU":{"acik":False,"derece":85,"haric":[]}}      # tek kaynaklı eski ayar
app.hue_shift={}; derece(CPU=30,GPU=90); app._apply_mode("b:Sıcaklık"); assert bekle(lambda: yakin(renk(kb),mavi) and yakin(renk(ram),mavi)) and r.FAN.tut
derece(CPU=99,GPU=90); time.sleep(.15); c=renk(kb); assert c[0]>5 and c[2]>5, c                        # birden değil, yumuşayarak
assert bekle(lambda: yakin(renk(kb),kirmizi)); app.hue_shift={kb:(.5,.5)}; time.sleep(.1); assert yakin(renk(kb),kirmizi); app.hue_shift={}      # Renk değiştir dereceyi yanıltmaz
i=kp.isi_ayar("kaynak","Ekran kartı"); assert i["isi"]["kaynak"]=="Ekran kartı" and i["isi_efekt"]; derece(CPU=99,GPU=30); assert bekle(lambda: yakin(renk(kb),mavi))
kp.isi_ayar("ust",50); kp.isi_ayar("alt",60); assert (I.ISI.ayar["alt"],I.ISI.ayar["ust"])==(60,65)      # biri ötekini iter
kp.isi_ayar("ust",45); assert (I.ISI.ayar["alt"],I.ISI.ayar["ust"])==(40,45) and r.load_settings()["isi"]==I.ISI.ayar
assert "30°C" in kp.isik_ipucu()["ipucu"] and not kp.isik_ipucu()["ses_hata"]
derece(CPU=50); assert bekle(lambda: min(renk(kb))>=250) and "okunam" in kp.isik_ipucu()["ipucu"] and kp.isik_ipucu()["ses_hata"], (renk(kb),kp.isik_ipucu())
derece(GPU=30); assert bekle(lambda: yakin(renk(kb),mavi)); r.FAN.okundu-=1000; assert bekle(lambda: min(renk(kb))>=250)      # fan süreci sustu: eski derece kullanılmaz
r.FAN.izin=False; assert "Özellikler" in kp.isik_ipucu()["ipucu"]; r.FAN.izin=True
app.power=False; assert bekle(lambda: not r.FAN.tut) and kp.isik_ipucu()["ipucu"]==""; app.power=True; assert bekle(lambda: r.FAN.tut)
app._apply_mode("b:Okyanus"); assert bekle(lambda: not r.FAN.tut) and not kp.isiklar()["isi_efekt"]     # mod kapanınca süreç dinlenebilir

# --- ısı uyarısı: derece aşılınca hangi mod açık olursa olsun, ışıklar kapalıyken de yanıp söner; SOGUMA kadar soğuyunca biter
u=False; iz=[]
for x in (84,85,86,84,86,81,80,84,85,86,None,84): u=I.uyari_surer(u,x,85); iz.append(u)
assert iz==[False,False,True,True,True,True,False,False,False,True,False,False], iz
def yanip():
    """Bir süre izlenen renkler: yalnızca kırmızı ile siyah görülmeli."""
    c=set(); son=time.time()+1.3
    while time.time()<son: c|={renk(kb),renk(ram),renk(fan1,30)}; time.sleep(.01)
    return c=={kirmizi,(0,0,0)}
app._apply_mode("b:Sabit renk"); palet((0,255,0)); derece(CPU=90); kp.isi_kaynak("CPU",True,85); assert bekle(lambda: yakin(renk(kb),(0,255,0))) and not r.FAN.tut      # uyarı kapalıyken karışmaz
kp.ozellik("isi_uyari",True); kp.isi_ayar("uyari",True); assert bekle(lambda: I.ISI.uyari and r.FAN.tut) and yanip(); yazi=kp.durum(True)["isi_uyari"]; assert "85°C" in yazi and "İşlemci" in yazi and "isi_uyari" not in kp.durum()
assert yazi in kp.isik_ipucu()["ipucu"]
app.power=False; assert yanip(); app.power=True
isinan=lambda v,k="CPU": next(o["cihazlar"] for o in v["olaylar"]["isi"] if o["k"]==k)
v_=isinan(kp.mod_cihaz("isi",[fare,ram],False)); assert kb in v_ and fare not in v_ and bekle(lambda: yakin(renk(fare),(0,255,0)) and yakin(renk(ram),(0,255,0)))      # moddan çıkan cihaz efektini sürdürür
assert all(u["haric"]==sorted([fare,ram]) for u in r.load_settings()["isi"]["uyarilar"].values()) and I.ISI.uyari; assert fare in isinan(kp.mod_cihaz("isi",[fare,ram],True)) and yanip()
# ekran kartı ve işlemci ayrı: kendi derecesi, kendi cihazları
kp.isi_kaynak("Ekran kartı",True,70); kp.mod_cihaz("isi",[kb],False,"Ekran kartı"); v_=kp.mod_cihaz("isi",[fare],False,"CPU"); assert fare in isinan(v_,"Ekran kartı") and kb in isinan(v_)
yesil,uyariyor=(0,255,0),lambda z: bekle(lambda: renk(z)==kirmizi,1.2)
derece(CPU=90,GPU=60); assert uyariyor(kb) and yakin(renk(fare),yesil); derece(CPU=60,GPU=75); assert uyariyor(fare) and yakin(renk(kb),yesil) and "Ekran kartı sıcaklığı 70°C" in kp.durum(True)["isi_uyari"]
derece(CPU=90,GPU=75); assert uyariyor(fare) and uyariyor(kb); yazi2=kp.durum(True)["isi_uyari"]; assert "İşlemci" in yazi2 and "Ekran kartı" in yazi2
kp.isi_kaynak("Ekran kartı",False,70); assert bekle(lambda: yakin(renk(fare),yesil)); kp.mod_cihaz("isi",[kb,fare],True); derece(CPU=90); assert yanip()
app.s["bildirim"]=True; app.bildirim_isigi=(time.perf_counter(),{kb:(0,0,255),ram:(0,0,255)}); assert yanip(), "bildirim ışığı ısı uyarısını örttü"; app.s["bildirim"]=False; app.bildirim_isigi=None
eski_yok,app.yokluk=app.yokluk,NS(isik=.2); assert yanip(), "başında yokken uyarı kısıldı"; app.yokluk.isik=0; assert yanip(); app.yokluk=eski_yok
derece(CPU=81); time.sleep(.1); assert I.ISI.uyari; assert yanip()                                    # sınırın hemen altında sürer
derece(CPU=80); assert bekle(lambda: yakin(renk(kb),(0,255,0))) and kp.durum(True)["isi_uyari"]==""
derece(CPU=84); time.sleep(.1); assert not I.ISI.uyari and yakin(renk(kb),(0,255,0))
derece(CPU=90); assert bekle(lambda: I.ISI.uyari); r.FAN.temps={}; assert bekle(lambda: not I.ISI.uyari and yakin(renk(kb),(0,255,0))) and "okunam" in kp.isik_ipucu()["ipucu"]
derece(CPU=90); assert bekle(lambda: I.ISI.uyari); kp.isi_ayar("uyari",False); assert bekle(lambda: not I.ISI.uyari and not r.FAN.tut and yakin(renk(kb),(0,255,0)))
r.FAN.temps={}; app._apply_mode("b:Okyanus")
ok.append("sıcaklık efekti ve ısı uyarısı")

# --- hata kaydı
r.messagebox=NS(showerror=lambda *a, **k: None); r.tk=None; r.report_crash("Traceback: deneme")
kayit=[f for f in os.listdir(r.LOG_DIR) if f.startswith("hata_")]; assert len(kayit)==1 and re.fullmatch(r"hata_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.log", kayit[0])
assert "deneme" in open(os.path.join(r.LOG_DIR,kayit[0]),encoding="utf-8").read(); shutil.rmtree(r.LOG_DIR, ignore_errors=True)
# hata veren efekt: cihaz siyah, motor döner, günlükte tek kayıt (iki akışta da; katmanlı mod ayrı sınıf olduğu için ayrı kayıt)
class Bozuk(r.Static):
    kare_no=0
    def frame(self, *a): Bozuk.kare_no+=1; raise ZeroDivisionError("bozuk efekt")
class BozukKatman(Bozuk):
    hedefli=True
    def kare(self, *a): return self.frame()
_akis=app.flow
for sinif, akis in ((Bozuk,"Ayrı ayrı"),(Bozuk,"Birleşik"),(BozukKatman,"Ayrı ayrı")):
    app.flow=akis; Bozuk.kare_no=0; efekt(sinif); app.wake.set(); bekle(lambda: Bozuk.kare_no>100 and renk(ram)==(0,0,0), 20)
app.flow=_akis; efekt(r.Static)
kayit="".join(open(os.path.join(r.LOG_DIR,f),encoding="utf-8").read() for f in os.listdir(r.LOG_DIR) if f.startswith("hata_"))
assert kayit.count("(efekt) =====")==2 and kayit.count("ZeroDivisionError: bozuk efekt")==2, kayit
# --- kaldırma betiği: zip'ten açılmış programda bütün klasör silinir
import kaldirma as k
kd=tempfile.mkdtemp(); k.ROOT_DIR=os.path.join(kd,"program"); k.APP_DIR=os.path.join(k.ROOT_DIR,"dosyalar"); os.makedirs(k.APP_DIR); os.makedirs(os.path.join(kd,"testler")); open(os.path.join(kd,"README.md"),"w").close()
assert k.install_root()==kd; c=open(k.cleanup_script([], kd), encoding="utf-8").read(); assert 'cd /d "%TEMP%"' in c and "goto tekrar" in c
# --- ayarların tek kayıt yeri (_collect_settings): her alan değiştirilir, kaydedilir, yeniden açılınca aynı gelir
app.react_light={"kb":(1,2,3),"ms":None}; app.react_colors=[(9,8,7),(6,5,4)]; app.lock_color=(1,1,2); app.lock_flash_color=(3,3,4); app.lock_flash=not app.lock_flash
app.layout_center=(123.0,234.0); app.fps=60; app.flow=r.FLOWS[1]; app.direction=r.DIRECTIONS[2]; app.color_switch="random"; app.favorites=["b:Okyanus"]; app.color_order={"z":"BGR"}
app.layout_groups=[{"id":"g1","name":"G","members":["x","y"]}]; app.layout_presets=[{"name":"S","fav":True}]; app.user_themes=[{"name":"T","colors":{"bg":"#010203"}}]; app.react_ms=r.MOUSE_REACTIONS[1]
app._autosave(); a2=r.App(); farkli=[k for k in r.App.FIELDS if getattr(a2,k)!=getattr(app,k)]; assert not farkli, farkli
# --- ekolayzır: bozuk ayar temizlenir; yazılamayan kayıt yazılmış sayılmaz
assert app.s["eq"]==r.eq_temizle(None) and r.DEFAULTS["eq"]=={}
yol=r.SETTINGS_FILE; r.SETTINGS_FILE=os.path.join(kd,"yok","a.json"); app.s["eq"]["acik"]=True; app._save_now(); assert app._autosave() is False
r.SETTINGS_FILE=yol; assert app._autosave() is True and r.load_settings()["eq"]["acik"] is True
app._quit(); pompala(app); time.sleep(0.3); assert not hatalar, hatalar
# --- bütün modlar: 1, 2, 12, 60 LED, 3 hız (motor durduktan sonra)
with r.AUDIO.lock:
    r.AUDIO.state={"level":0.6,"bass":0.8,"mid":0.4,"treble":0.7,"bands":[i/15 for i in range(16)]}
    r.AUDIO.updated=time.perf_counter()+999; r.AUDIO.beat_time=time.perf_counter(); r.AUDIO.beats=5
p=NS(c1=(139,92,246),c2=(217,70,239),speed=1.0)
for E in r.ALL_EFFECTS:
    for n in (1,2,12,60):
        for sp in (0.1,1,3):
            p.speed=sp; e=E(); e.setup(n); t=0
            for k in range(120):
                t+=1/40; o=e.frame(t,1/40,p)
                assert len(o)==n, (E.name,n,len(o))
                for c in o: assert len(c)==3 and all(x==x and -1<x<1000 for x in c), (E.name,c)
ok.append(f"{len(r.ALL_EFFECTS)} mod 1 / 2 / 12 / 60 LED'de")
from studio import kanal, temel as R      # uç değerler: taşan renk ve oran kırpılır, paket biçimi değişmez
assert R.kirp([(-3,255.9,300),(0.9,12.7,-0.5)])==[(0,255,255),(0,12,0)] and R.kirp([])==[]
_ham=[(-3,255.9,300),(0.9,12.7,-0.5),(float("inf"),-1e300,254.99999)]; assert all(R.isikla(_ham,k)==R.kirp([R.scale(x,k) for x in _ham]) for k in (.003,.37,1.0,1.9))
assert R.mix((0,10,20),[100,110,120],2)==(100,110,120) and R.mix((0,10,20),(100,110,120),-1)==(0,10,20) and R.add((200,1,0),(100,1,0))==(255,2,0)
assert kanal.pack_leds([(1,2,3),(4,5,6)])==bytes([14,0,0,0,2,0,1,2,3,0,4,5,6,0]) and kanal.pack_leds([])==bytes([6,0,0,0,0,0])
ok.append("renk yardımcıları")
for x in ok: print("  ✓", x)
print("MOTOR TESTİ OK"); sys.stdout.flush(); os._exit(0)
