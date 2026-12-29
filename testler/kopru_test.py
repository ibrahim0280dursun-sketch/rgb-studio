"""Motorun hızı (kare/sn); motor ve arka plan iş parçacıkları hatasız çalışır; Kopru'nun (sayfanın çağırdığı) işleri gerçek App üzerinde denenir."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import hatalar, kur
r, app, srv=kur("kopru")
app._select_many([z["zid"] for z in app.zone_info], True); time.sleep(3.0)
# --- hız: motorun gerçek kare hızı ve cihaz başına gönderilen kare
k=r.Kopru(app)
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
k.fps(30); time.sleep(2.5)
print("30 seçilince motor:", app.engine_fps); assert 27 <= app.engine_fps <= 31 and app.s["fps"] == 30
k.fps(244); time.sleep(2.5)
print("244 seçilince motor:", app.engine_fps); assert app.engine_fps >= 215, app.engine_fps
k.fps(144)
# Kopru: bütün sayfaların durumu JSON'a çevrilir; Işıklar sayfasının işleri (seçim, grup, mod, taşıma, şema) çalışır
for ad in ("durum","isiklar","cihazlar","sunucu","sistem","sahne"): json.dumps(getattr(k,ad)())
# ilk açılış: yalnızca hiç ayar dosyası yokken; bitince kalıcı kapanır, eski kullanıcıya çıkmaz. "Yak" yalnızca o cihazı yakar
yol=r.SETTINGS_FILE; r.SETTINGS_FILE=yol+".yok"; assert r.load_settings()["karsilama"] is True; r.SETTINGS_FILE=yol
app.s["karsilama"]=True; app._save_now(); assert k.durum()["karsilama"] and not k.durum(telefondan=True)["karsilama"]
k.karsilama_bitti(); assert not k.durum()["karsilama"] and r.load_settings()["karsilama"] is False
bl=[b for g in k.cihazlar()["gruplar"] for b in g["bolgeler"] if b["led"]]
for b in bl[:2]:
    k.bolge_test(b["id"], "Kırmızı", b["led"]); time.sleep(.3); assert set(app.preview[b["id"]])=={(255,0,0)}, app.preview[b["id"]]
    k.bolge_vazgec(b["id"]); assert app.test is None
g=k.sahne(); ids=[b["id"] for b in g["kutular"]]
assert len(ids)>=5 and all(len(b["pos"])>=1 and len(b["kutu"])==4 for b in g["kutular"]), g
for b in g["kutular"]:               # noktalar kutunun dışına / başlığa taşmaz (13.0: fan halkasının üstü taşıyordu)
    x,y,w,h=b["kutu"]; assert all(x-.2<=px-b["r"] and px+b["r"]<=x+w+.2 and y-.2<=py-b["r"] and py+b["r"]<=y+h+.2 for px,py in b["pos"]), b
v=k.sec(ids[:2]); assert set(v["secili"])==set(ids[:2]), v["secili"]
k.gruptan_cikar()                # grupsuz seçimde hata vermez (12.20'de lay_tab yüzünden çöküyordu)
v=k.grupla(); assert len(v["gruplar"])==1 and set(v["gruplar"][0]["uyeler"])==set(ids[:2]), v["gruplar"]
gid=v["gruplar"][0]["id"]; assert k.grup_ad(gid,"Masa")["gruplar"][0]["ad"]=="Masa"
mod=v["bolumler"][-1]["modlar"][0]["k"]; v=k.mod_uygula(mod); assert v["hedef"]==mod, (mod, v["hedef"])
x0,y0=g["kutular"][0]["kutu"][:2]; k.tasi(ids[:1], 10, 5)
b=[b for b in k.sahne()["kutular"] if b["id"]==ids[0]][0]["kutu"]; assert (round(b[0]-x0), round(b[1]-y0))==(10,5), (b, x0, y0)
v=k.sema_kaydet("Deneme"); assert [s["ad"] for s in v["semalar"]]==["Deneme"]
assert k.grup_dagit(gid)["gruplar"]==[]
assert len(k.sema_yukle("Deneme")["gruplar"])==1 and k.sema_sil("Deneme")["semalar"]==[]
# ekran ve kasa: sahne onları alacak kadar büyür, kasa içindekiyle taşınır, şemaya girer; eşyasız eski şema sahnedekileri silmez
E=lambda tur, *kutu: {"tur": tur, "ad": " ", "boyut": "27″", "dik": False, "kutu": list(kutu)}
g=k.esyalar([E("ekran",900,40,598,336), E("kasa",0,0,470,490), E("bardak",0,0,99,99)])
assert [(e["tur"],e["ad"]) for e in g["esyalar"]]==[("ekran","Ekran"),("kasa","Kasa")] and g["en"]==1498 and k.alan(10,10)["en"]==1498, g
kx=app.layout[ids[0]]["x"]; k.tasi(ids[:1], 10, 0, 1); assert app.layout[ids[0]]["x"]==kx+10 and [e["kutu"][0] for e in k.sahne()["esyalar"]]==[900,10]
k.sema_kaydet("Masa"); k.esyalar([]); k.sema_yukle("Masa"); assert len(k.sahne()["esyalar"])==2
app.layout_presets[0].pop("esyalar"); k.sema_yukle("Masa"); assert len(k.sahne()["esyalar"])==2
k.sema_sil("Masa"); k.esyalar([]); k.alan(1000,620)
# LED şekli: ampul yalnızca tek LED'de; kutusu duruşa göre döner, vazgeçince eski boyutuna gelir; Döndür dikdörtgeni ve ampulü de çevirir
S=lambda tur, yon=180, en=120, boy=60: {"tur": tur, "en": en, "boy": boy, "yon": yon}
cok=next(b["id"] for b in g["kutular"] if len(b["pos"])>1); k.sekil([cok], S("ampul")); assert "sekil" not in app.layout[cok]
k.sekil([cok], S("dikdortgen", boy=9999)); k.sec([cok]); k.arac("rotate"); q=app.layout[cok]["sekil"]; assert (q["en"],q["boy"])==(600,120), q
k.arac("rotate"); k.sec([]); k.sekil([cok], S("daire")); json.dumps(k.sahne())
kutu=app.layout[cok]; w0=(kutu["w"],kutu["h"]); app._set_shape([cok],"ampul"); assert (kutu["w"],kutu["h"])==(100,135)
app._set_shape([cok],"ampul",yon=90); assert (kutu["w"],kutu["h"])==(135,100); app._set_shape([cok],"kare"); assert (kutu["w"],kutu["h"])==w0
# kutunun biçimi: ortası yerinde kalır, tek sıra LED'ler uzun kenar boyunca dizilir, klavye dönmez; sınır dışı ölçü kırpılır
mats=[z["zid"] for z in app.zone_info if z["mat"]]; duz=next(b["id"] for b in g["kutular"] if not b["daire"] and b["id"] not in mats); q=app.layout[duz]; q.update(x=400.0,y=300.0,w=100.0,h=60.0)
k.kutu_boyu({duz: [30,240], "yok": [50,50]}); assert (q["x"],q["y"],q["w"],q["h"],q["vertical"])==(435,210,30,240,True), q
k.kutu_boyu({duz: [80,80]}); assert q["vertical"]; k.kutu_boyu({duz: [200,1]}); assert (q["w"],q["h"],q["vertical"])==(200,20,False), q
mt=mats[0]; d0=app.layout[mt].get("vertical"); k.kutu_boyu({mt: [90,300]}); assert app.layout[mt].get("vertical")==d0
k.kaydirici("hiz", 40, True); assert k.isiklar()["hiz"]==40
app._ses_ister=lambda m: True; ip=k.isik_ipucu(); durum=k.isiklar(); del app._ses_ister; assert ip["ipucu"] and ip=={a: durum[a] for a in ("ipucu","ses_hata")}, ip       # sayfa 2 sn'de bir yalnızca bunu sorar
# telefondaki ışık tuşları ve kaydırıcıları cihaza özel modlara da işler; hedef yalnızca kendi cihazını değiştirir; ikinci basış öncekine döner
k.sec([]); once=(dict(app.zone_modes), dict(app.zone_bright), app.bright_pct, app.mode_key, list(app.palette), app.speed_pct, app.intensity)
hal=lambda: k.isiklar()["hal"]; a0,a1=list(hal())[:2]; m1,m2,m3=[m["k"] for b in k.isiklar()["bolumler"] for m in b["modlar"]][:3]
app.zone_modes={z: m1 for z in hal()}; app.zone_bright={}; app._sync_zone_ov(); k.kaydirici("parlaklik", 100, True, [])
k.guc(False); k.isik_tusu("efekt", m2); assert {h[0] for h in hal().values()}=={m2} and app.power, hal()
k.isik_tusu("efekt", m2); assert {h[0] for h in hal().values()}=={m1}, hal()
k.isik_tusu("efekt", m3, ["z:"+a0]); assert hal()[a0][0]==m3 and hal()[a1][0]==m1
k.isik_tusu("parlaklik", 30); assert {h[1] for h in hal().values()}=={30}
k.isik_tusu("parlaklik", 30); assert {h[1] for h in hal().values()}=={100}, hal()
# kendi parlaklığı olan mod (60): genel ayar onu değiştirmiyordu; kapatılmış cihaz (0) "bütün cihazlar"la yanmaz
ozel=[time.sleep(.005) or app._add_custom_mode("P%d" % p, "Sabit renk", {"palette":[{"rgb":[255,0,0],"on":True}], "speed":1.0, "brightness":p, "intensity":100}) for p in (60, 0)]      # kimlik milisaniyedir
app.zone_modes={a0: "c:"+ozel[0]["id"], a1: "c:"+ozel[1]["id"]}; app._sync_zone_ov(); k.isik_tusu("parlaklik", 30); assert (hal()[a0][1], hal()[a1][1:])==(30, [0, True]), hal()
assert app._frame_settings(None).zone_bright=={a0: 30}; k.isik_tusu("parlaklik", 30); assert hal()[a0][1]==60; k.isik_tusu("parlaklik", 40, ["z:"+a1]); assert hal()[a1][1:]==[40, False]
for m in ozel: app._remove_custom_mode(m["id"])
app.zone_modes={z: m1 for z in hal()}; app.zone_bright={}; app._sync_zone_ov(); app._set_sliders(bright=100)
k.kaydirici("parlaklik", 55, True, ["z:"+a1]); assert (hal()[a0][1], hal()[a1][1])==(100, 55)
k.sec([a0]); k.kaydirici("parlaklik", 20, True, ["sec"]); assert (hal()[a0][1], hal()[a1][1])==(20, 55); k.sec([])
gid=next(g["id"] for g in (k.sec([a0,a1]), k.grupla())[1]["gruplar"]); k.sec([]); k.isik_tusu("parlaklik", 80, ["g:"+gid]); assert {hal()[a0][1], hal()[a1][1]}=={80}; k.grup_dagit(gid)
k.sema_kaydet("Tel"); k.isik_tusu("parlaklik", 10); app.yuklu_sema=None; k.isik_tusu("efekt", m2, ["s:Tel"]); assert k.isiklar()["yuklu_sema"]=="Tel" and hal()[a0]==[m2, 80, False], hal(); k.sema_sil("Tel")
for bozuk in (["z:yok"], ["s:yok"]):
    try: k.isik_tusu("parlaklik", 5, bozuk); assert 0, bozuk
    except ValueError: pass
app.zone_modes,app.zone_bright=once[:2]; app._sync_zone_ov(); app._set_sliders(bright=once[2]); app._apply_mode(once[3]); app.palette=once[4]; app._sync_palette(); app._set_sliders(once[5], None, round(once[6]*100))
# efekt vitrini: her modun önizlemesi gelir ve hareketlidir; palet yansır; bilinmeyen anahtar atlanır; sesi dinlemeye başlamaz
import base64
hepsi=[m["k"] for b in k.isiklar()["bolumler"] for m in b["modlar"]]; t0=time.perf_counter(); vt=k.vitrin(hepsi+["b:Yok"]); sure=time.perf_counter()-t0
print(f"vitrin: {len(vt['kareler'])} önizleme {sure*1000:.0f} ms"); assert set(vt["kareler"])==set(hepsi), set(hepsi)^set(vt["kareler"])
kare=lambda a: (lambda h: [h[i:i+vt["led"]*3] for i in range(0,len(h),vt["led"]*3)])(base64.b64decode(k.vitrin([a])["kareler"][a]))
durgun={a for a in hepsi if len(set(kare(a)))<2}; assert durgun<={"b:Sabit renk","b:Günün saati","b:İşlemci yükü"}, durgun
assert all(any(map(any,kare(a))) for a in hepsi if a!="b:İşlemci yükü")      # kapkara kart yok
eski=k.isiklar()["palet"]; k.palet([{"rgb":"#0000ff","on":True}]); assert kare("b:Sabit renk")[0][:3]==bytes((0,0,255)); k.palet(eski)
# telefondaki cihaz seçimi (13.16): bolgeler listesi, seçiliye uygulanan mod yalnızca o cihazın modu olur
v=k.sec([]); bl=[b["id"] for b in v["bolgeler"]]; assert set(bl)>=set(ids[:2]) and all(b["ad"] for b in v["bolgeler"]), v["bolgeler"]
genel=v["mod"]; mod2=next(m["k"] for b in v["bolumler"] for m in b["modlar"] if m["k"]!=genel)
v=k.sec(bl[:1]); assert v["secili"]==bl[:1]
v=k.mod_uygula(mod2); assert v["hedef"]==mod2 and v["mod"]==genel and app.zone_modes.get(bl[0])==mod2, (v["hedef"], v["mod"])
k.mod_uygula(genel); k.sec([]); assert bl[0] not in app.zone_modes
import tempfile
from unittest import mock
from studio import oyun_isik as oi
_cfg=tempfile.mkdtemp()
with mock.patch.object(oi,"cs2_klasorleri",lambda: [_cfg]):      # oyun ışıkları: açınca dosya gelir, tek tepki kapanır, kapatınca dosya gider; anahtar sayfaya gitmez
    assert k.isiklar()["oyun"]["acik"] is False
    k.ozellik("oyun", True); v=k.oyun_isik("acik", True); a0=app.s["oyun_isik"]["anahtar"]; assert v["oyun"]["acik"] and not v["oyun"]["hata"] and os.listdir(_cfg)==[oi.CS2_DOSYA] and a0 not in json.dumps(v)
    v=k.oyun_isik("can", False); assert [o["acik"] for o in v["olaylar"]["oyun"] if o["k"]=="can"]==[False] and app.s["oyun_isik"]["anahtar"]==a0 and r.load_settings()["oyun_tepki"]["can"] is False
    k.oyun_isik("anahtar", True); assert app.s["oyun_isik"]["anahtar"]==a0
    v=k.mod_cihaz("oyun", bl[:1], False); assert all(o["cihazlar"]==[c["id"] for c in v["bolgeler"] if c["id"]!=bl[0]] for o in v["olaylar"]["oyun"]) and app.s["oyun_isik"]["anahtar"]==a0      # moddan çıkar / moda ekle
    k.mod_cihaz("oyun", bl[:1], True); v=k.mod_cihaz("oyun", bl[:1], False, "can"); assert [o["k"] for o in v["olaylar"]["oyun"] if bl[0] not in o["cihazlar"]]==["can"] and r.load_settings()["oyun_tepki"]["haric"]=={t: bl[:1] if t=="can" else [] for t,_ in oi.OYUN_TEPKILERI}      # yalnızca o tepkiden
    assert set(oi.oyun_ayari({"oyun_tepki":{"haric":["z",3]}})["haric"])==set(dict(oi.OYUN_TEPKILERI)) and oi.oyun_ayari({"oyun_tepki":{"haric":["z",3]}})["haric"]["raunt"]==["z"]      # eski ortak liste bütün tepkilere geçer
    v=k.oyun_isik("acik", False); assert not v["oyun"]["acik"] and os.listdir(_cfg)==[] and app.s["oyun_tepki"]["can"] is False
os.rmdir(_cfg)
assert k.mod_rengi("oyun","#FF00AA")["mod_renk"]=={"oyun":"#ff00aa"}==r.load_settings()["mod_renk"] and k.mod_rengi("baska","#ffffff")["mod_renk"]=={"oyun":"#ff00aa"} and k.mod_rengi("oyun","")["mod_renk"]=={}
assert k.isiklar()["panel"]==800; k.panel_genisligi(5); assert k.isiklar()["panel"]==320==r.load_settings()["isik_panel"]; k.panel_genisligi(800)
v=k.tepki_sure("ms", 99); assert v["tepki"]["sure"]["ms"]==[10.0, True] and app.react_time=={"kb": None, "ms": 10.0}       # 13.20: tuş ışığının süresi
v=k.tepki_sure("ms", 0); assert v["tepki"]["sure"]["ms"]==[.6, False] and r.react_life(r.KB_WAVE)==1.8 and r.react_life(r.KB_WAVE, 3)==3
G=r.lock_flash_power; assert G(0,True)==(0,True) and 0<G(.2,True)[0]<1 and G(.42,True)==(1,False) and 0<G(.7,True)[0]<1 and G(2,True)[0]==0       # açılınca yavaşça yanar
assert [G(t/10,False)[0] for t in range(10)]==sorted((G(t/10,False)[0] for t in range(10)), reverse=True) and G(0,False)==(1,False) and G(.9,False)[0]==0      # kapanınca yavaşça söner
assert "sec" in r.IZINLI and "sahne" not in r.IZINLI
assert k.akis("Birleşik")["akis"]=="Birleşik" and k.yon(r.DIRECTIONS[0])["yon"]==r.DIRECTIONS[0]
k.sahne_ac(True); time.sleep(0.3); kare=k._kare(); json.dumps(kare)
assert set(kare["k"])>=set(ids[:1]) and all(len(h)%6==0 for h in kare["k"].values()), kare
lb=k.led_bilgi(ids[0]); json.dumps(lb); assert len(lb["frac"])==len(lb["adlar"]); k.led_bitir(lb["id"], False)
assert k.guc(False) is False; time.sleep(0.5)
# --- 13.4: sahne büyür (cihazların kapladığı yerden küçülemez), kaydırıcının en küçük / en büyük ucu
g = k.alan(1500, 900); assert (g["en"], g["boy"]) == (1500, 900) and app.s["scene_size"] == [1500.0, 900.0], g["en"]
enson = max(b["kutu"][0] + b["kutu"][2] for b in g["kutular"])
assert k.alan(10, 10)["en"] >= max(1000, enson) and r.SCENE[1] >= 620                     # varsayılandan da küçülmez
k.alan(1500, 900); kutu0 = k.sahne()["kutular"][0]
k.tasi([kutu0["id"]], 5000, 0)
assert abs(max(b["kutu"][0] + b["kutu"][2] for b in k.sahne()["kutular"] if b["id"] == kutu0["id"]) - 1500) < 1, "kutu yeni alanın kenarına kadar taşınır"
k.alan(1000, 620)
v = k.yuzde100({"speed_ms": 200, "speed_min_ms": 2000, "bright": 80, "bright_min": 20, "intensity_ms": 100, "intensity_min_ms": 1000})
assert v["yuzde100"]["speed_min_ms"] == 2000 and app.s["slider_max"]["bright_min"] == 20
assert abs(r.speed_from_pct(100) - 5.0) < 1e-6 and abs(r.speed_from_pct(1) - 0.5) < 1e-6
assert abs(r.bright_from_pct(0) - 0.2) < 1e-6 and abs(r.bright_from_pct(100) - 0.8) < 1e-6 and abs(r.bright_from_pct(50) - 0.5) < 1e-6
assert abs(r.intensity_tau(100) - 0.1) < 1e-6 and abs(r.intensity_tau(1) - 1.0) < 1e-6 and 0.1 < r.intensity_tau(50) < 1.0
assert k.yuzde100({"speed_ms": 500, "speed_min_ms": 100})["yuzde100"]["speed_min_ms"] == 500     # en küçük uç en büyüğü geçemez
k.yuzde100(None)
assert abs(r.speed_from_pct(1) - 1000 / 9990) < 1e-6 and r.intensity_tau(100) == 0 and abs(r.intensity_tau(1) - 1.8) < 1e-6    # varsayılan: eski davranış
assert r.set_slider_max({"speed_ms": 400})["speed_min_ms"] == 12000                           # eski kayıt: %1 = otuzda bir
k.yuzde100(None)
# fan bilgisini isteyen her yol FAN.start'tan geçer: boştaki fan sürecini kapatan sayaç orada yenilenir
istek=[]; eski=r.FAN.start; r.FAN.start=lambda: istek.append(1)
k.fan(); k.fan_ayar("Fan 1", {"mode": "BIOS"}); k.fan_gizle("Fan 1", False); k.fan_ad("Fan 1", ""); r.FAN.start=eski
assert len(istek) == 4, istek
app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("KÖPRÜ TESTİ OK"); sys.stdout.flush()
os._exit(0)
