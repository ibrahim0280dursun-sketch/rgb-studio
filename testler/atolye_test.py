"""Efekt Atölyesi (atolye.py, tarif.py ve Kopru'nun atolye_* yöntemleri): desenler, karışımlar, bozuk tarif, cihaza özel katmanlı mod,
grup, kapsam, zaman adımları, deneme, kaydetme, paylaşım kodu, yazıyla tarif, ses deseni, hız.
Tek başına hız ölçümü: python testler/atolye_test.py olc"""
import json, os, sys, time
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import bekle as _bekle, hatalar, kur
r, app, srv=kur("atolye")
bekle=lambda kosul, sure=5.0: _bekle(app, kosul, sure)
ok=[]
A=sys.modules["studio.atolye"]; T=sys.modules["studio.tarif"]
zid=lambda ad: next(z["zid"] for z in app.zone_info if z["zone"]==ad)
ram, gpu, kb, fare, fan1=(zid(a) for a in ("DRAM","GPU","Keyboard","Logo","D_LED1"))
app._select_many([z["zid"] for z in app.zone_info], True)
def kat(desen, *renkler, **k): return {"desen":desen, "renkler":list(renkler) or ["#FF0000"], **k}
def tarif(*k): return {"surum":1, "katmanlar":list(k)}
def mod(ad, *k, **ek): return app._add_custom_mode(ad, "Atölye", {"palette":[], "speed":1.0, "brightness":100, "intensity":100, "tarif":tarif(*k), **ek})
def renk(z, i=0):
    with app.lock: return tuple(app.preview[z][i])

# --- numpy yalnızca katmanlı mod kullanılınca yüklenir; katmanlı mod hazır modlar listesinde yok
assert A.np is None and "Atölye" not in {e.name for e in r.ALL_EFFECTS}
assert A.yukle()

# --- her desen her karışımla, tek ve çok renkle, bütün yönlerde sayı üretir
app._set_flow("Ayrı ayrı")
def hedef(n=20, yon="Soldan sağa"):
    pos=[(i*10.0,(i%4)*10.0) for i in range(n)]
    return {"id":f"h{n}", "n":n, "pos":pos, "cevre":None, "serit":False, "circles":[], "custom":True, "yon":yon,
            "akis":lambda d: [r.projector(pos,d)(*q) for q in pos]}
def kare(k, hs, dt=.01, e=None): return (e or A.KatmanliEfekt()).kare(hs, dt, NS(tarif=A.hazirla(tarif(*k)), speed=1.0, focus="Tümü", sens=1.0))
for d in A.DESENLER:
    for c in (["#FF0000"],["#FF0000","#00FF40","#2000FF"]):
        for yon in (None,)+tuple(r.DIRECTIONS):
            e=A.KatmanliEfekt(); hs=[hedef(), hedef(1)]
            for _ in range(12):
                out=kare([kat("duz","#404040"), kat(d,*c,yon=yon,hiz=100)], hs, .1, e)
                assert [len(out[h["id"]]) for h in hs]==[20,1]
                assert all(0<=v<=255.001 for l in out.values() for s in l for v in s), (d,yon)
u=lambda *k: tuple(round(v) for v in kare(k,[hedef(3)])["h3"][0])
Z="#6432C8"; S="#C86400"        # z=(100,50,200)  s=(200,100,0)
for ad, beklenen in {"ustune":(200,100,0),"ekle":(255,150,200),"ekran":(222,130,200),"enparlak":(200,100,200),"enkoyu":(100,50,0),"carp":(78,20,0),
                     "kaplama":(157,39,145),"renklendir":(200,100,0),"cikar":(0,0,200),"fark":(100,50,200),"maske":(78,39,157),"del":(22,11,43)}.items():
    assert u(kat("duz",Z),kat("duz",S,karisim=ad))==beklenen, (ad,u(kat("duz",Z),kat("duz",S,karisim=ad)))
    assert u(kat("duz",Z),kat("duz",S,karisim=ad,opaklik=0))==(100,50,200), ad       # opaklık 0: katman yokmuş gibi
assert set(A.KARISIMLAR)=={"ustune","ekle","ekran","enparlak","enkoyu","carp","kaplama","renklendir","cikar","fark","maske","del"} and set(A.DESENLER)==set(T.DESENLER) and set(A.KARISIMLAR)==set(T.KARISIMLAR) and len(A.DESENLER)==19
assert u(kat("duz",Z,karisim="carp"))==(100,50,200)                                  # en alttaki katman hep üstüne çizilir
assert u(kat("duz",S,acik=False),kat("duz",Z,karisim="carp"))==(100,50,200) and u(kat("duz",Z,acik=False))==(0,0,0)
ok.append("19 desen, 12 karışım")

# --- bozuk tarif: motor durmaz, bozuk alan varsayılanını alır
for t in (None, [], "x", {}, {"katmanlar":None}, {"katmanlar":[1,None,{"desen":"yok"},{"desen":["duz"]}]}):
    assert [k.desen for k in A.hazirla(t).katmanlar]==[A.DESENLER["duz"]], t
k=A.hazirla(tarif(kat("dalga","kirmizi",5,"#12345",hiz="abc",boyut=9e99,opaklik=-4,fark=float("nan"),yon="Yukarı",karisim="yok",kapsam=["yok",3,"fan"]))).katmanlar[0]
assert (k.hiz,k.boyut,k.opaklik,k.fark,k.yon)==(1,1,0,0,None) and k.karisim is A.KARISIMLAR["ustune"] and k.renkler.tolist()==[[139,92,246]] and k.kapsam==("fan",), vars(k)
assert len(A.hazirla(tarif(*[kat("duz")]*9)).katmanlar)==6 and len(A.hazirla(tarif(kat("duz",*["#111111"]*9))).katmanlar[0].renkler)==6
# atlanan katman adımların sıra numaralarını kaydırmaz; tek adım adım sayılmaz
t=T.temizle({**tarif(kat("yok"),kat("duz"),kat("dalga")),"adimlar":[{"sure":"x","gecis":-3,"katman":[0,1,"a",True]},{"sure":1e9,"katman":[2,9]},5]})
assert t["adimlar"]==[{"sure":5.0,"gecis":0,"katman":[0]},{"sure":60,"gecis":1.0,"katman":[1]}], t["adimlar"]
assert T.temizle({**tarif(kat("duz")),"adimlar":[{"katman":[]}]})["adimlar"]==[] and T.temizle(t)==t and json.loads(json.dumps(t))==t
ok.append("bozuk tarif")

# --- genel mod: bütün cihazlar tek örnekten; cihaza özel katmanlı mod ötekini değiştirmez
m1=mod("Kırmızı", kat("duz","#FF0000")); assert app.mode_key=="c:"+m1["id"]
assert bekle(lambda: all(renk(z)==(255,0,0) for z in (ram,kb,fare,fan1)))
assert [k for k in app.instances if k.startswith("_atolye:")]==["_atolye:"] and all(k.startswith("_atolye:") for k in app.instances)
assert "c:"+m1["id"] in dict(app._mode_sections())["✦  MODLARIM"]
import base64, types; from studio.vitrin import onizleme      # vitrin kartı: yalnızca RAM'e ait katman da görünür, ses deseni örnek ritimle oynar
assert base64.b64decode(r.Kopru(app).vitrin(["c:"+m1["id"]])["kareler"]["c:"+m1["id"]])[:3]==bytes((255,0,0))
_p=lambda k: types.SimpleNamespace(speed=1.0, focus="Tümü", sens=1.0, thr=1.5, tarif=r.hazirla(tarif(k)))
assert base64.b64decode(onizleme(r.KatmanliEfekt, _p(kat("duz","#0000FF",kapsam=["ram"]))))[:3]==bytes((0,0,255))
_b=base64.b64decode(onizleme(r.KatmanliEfekt, _p(kat("ses","#00FF00")))); assert len(set(_b))>3, set(_b)
m2=mod("Yeşil dolgu", kat("duz","#00FF00")); app._apply_mode("c:"+m1["id"])
app.layout_multi={ram}; app._apply_mode("c:"+m2["id"]); app.layout_multi=set()
assert bekle(lambda: renk(ram)==(0,255,0) and renk(kb)==(255,0,0))
app._update_custom_mode(m2["id"], None, {"tarif":tarif(kat("duz","#0000FF"))})        # tarif değişince motor hemen yenisini gösterir
assert bekle(lambda: renk(ram)==(0,0,255) and renk(kb)==(255,0,0))
ok.append("genel ve cihaza özel katmanlı mod")

# --- akış sırası: katman cihazın yönünü izler, kendi yönü varsa onu; Birleşik'te ve grupta cihazlar tek yüzeydir
def yer():
    y=app.instances["_atolye:"].yer         # motor ilk kareyi çizene kadar KeyError: bekle() yeniden dener
    if y is None: raise KeyError
    return y
def sira(z, yon=None):
    y=yer(); i=0
    for tg in y.hedefler:
        if tg["id"]==z: return y.u(yon)[i:i+tg["n"]].round(6).tolist()
        i+=tg["n"]
app._reset_selected_modes(); app.zone_modes={}; app._sync_zone_ov(); app._set_direction("Soldan sağa")
assert bekle(lambda: sira(ram)==sorted(sira(ram)) and sira(ram)[0]==0 and sira(ram)[-1]==1)
time.sleep(.1); assert sira(ram,"Sağdan sola")==sira(ram)[::-1] and sira(fare)==[0]
app._set_direction("Sağdan sola"); assert bekle(lambda: sira(ram)[0]==1)
app._set_flow("Birleşik"); assert bekle(lambda: yer().hedefler[0]["cevre"] is not None)
hepsi=[v for tg in yer().hedefler for v in sira(tg["id"])]; assert min(hepsi)==0 and max(hepsi)==1 and max(sira(ram))-min(sira(ram))<1
app._set_flow("Ayrı ayrı"); app._make_group("Kasa",[ram,gpu])
assert bekle(lambda: next(t for t in yer().hedefler if t["id"]==ram)["cevre"]==next(t for t in yer().hedefler if t["id"]==gpu)["cevre"]!=None)
ok.append("yön, birleşik akış, grup")

# --- 'Yeni mod olarak kaydet' katmanları da kopyalar; silinen katmanlı moddan hazır moda dönülür; kayıt JSON'a yazılabilir
kp=r.Kopru(app); b=kp.mod_bilgi(False); assert b["temel"]=="Atölye"
kp.mod_kaydet({**b, "ad":"Kopya"}); kopya=app.custom_modes[-1]
assert kopya["name"]=="Kopya" and kopya["tarif"]==m1["tarif"] and kopya["tarif"] is not m1["tarif"]
kp.mod_kaydet({**kp.mod_bilgi(True), "ad":"Kopya 2"}); assert kopya["name"]=="Kopya 2" and kopya["tarif"]==m1["tarif"]
app._remove_custom_mode(kopya["id"]); assert app.mode_key=="b:"+r.RainbowWave.name and app.effect_cls is r.RainbowWave
app._save_now(); assert next(m for m in r.load_settings()["custom_modes"] if m["id"]==m1["id"])["tarif"]==m1["tarif"]
A.yukle, eski=(lambda: False), A.yukle                                                # numpy yoksa: mod listede çıkmaz, program çalışır
assert app._mode_cls("c:"+m1["id"]) is None and "c:"+m1["id"] not in dict(app._mode_sections()).get("✦  MODLARIM",[])
A.yukle=eski
ok.append("kopya, silme, kayıt, numpy yokken")

# --- zaman adımları: süre, yumuşak ve ani geçiş, başa dönme
app._remove_custom_mode(m1["id"])
AD=[(2.0,1.0,frozenset({0})),(3.0,0,frozenset({1}))]
assert A.adim([],9)==(None,None,0) and A.adim(AD,1)==({0},None,0) and A.adim(AD,2.5)==({0},{1},.5) and A.adim(AD,3.0)==({1},None,0) and A.adim(AD,6.5)==({0},None,0)
def adimli(t):
    e=A.KatmanliEfekt(); p=NS(tarif=A.hazirla({**tarif(kat("duz","#FF0000"),kat("duz","#0000FF")),"adimlar":[{"sure":2,"gecis":1,"katman":[0]},{"sure":3,"gecis":0,"katman":[1]}]}), speed=1.0, focus="Tümü", sens=1.0)
    return [round(v) for v in e.kare([hedef()],t,p)["h20"][0]]
assert (adimli(1),adimli(2.5),adimli(4),adimli(6.5))==([255,0,0],[128,0,128],[0,0,255],[255,0,0]), adimli(2.5)
ok.append("zaman adımları")

# --- kapsam: katman yalnızca seçilen türde / grupta yanar; dışındaki LED'lere karışımı da dokunmaz
def turlu(id, dtype, **k): return {**hedef(4),"id":id,"dtype":dtype,"kind":"linear","gid":None,**k}
hs=[turlu("k","KEYBOARD"),turlu("f","MOTHERBOARD",kind="fan"),turlu("r","DRAM",gid="g1")]
def yan(*k): o=kare(k,hs); return [tuple(round(v) for v in o[z][0]) for z in "kfr"]
assert yan(kat("duz",Z),kat("duz",S,kapsam=["klavye"]))==[(200,100,0),(100,50,200),(100,50,200)]
assert yan(kat("duz",Z),kat("duz",S,kapsam=["fan","g:g1"]))==[(100,50,200),(200,100,0),(200,100,0)]
for ad in ("carp","maske","del","fark"): assert yan(kat("duz",Z),kat("duz",S,karisim=ad,kapsam=["fan"]))[0]==(100,50,200), ad
assert yan(kat("duz",Z,kapsam=["klavye"]),kat("duz",S,karisim="carp"))[1]==(200,100,0)      # altında katman olmayan cihazda üstüne çizilir
assert T.kapsam_turu("KEYPAD",False)=="klavye" and T.kapsam_turu("MOTHERBOARD",True)=="fan" and T.kapsam_turu("LEDSTRIP",False)=="diger"
ok.append("cihaz kapsamı")

# --- Oluştur sekmesi: deneme kaydedilmez, seçimi izler, bitince eski mod döner; Kaydet denendiği yerde çalıştırır
app._delete_group(app.layout_groups[0]["id"]); app.layout_multi=set(); app._apply_mode("b:"+r.Static.name)
kp.palet([{"rgb":"#00ff00","on":True}]); assert bekle(lambda: renk(kb)==renk(ram)==(0,255,0))
b=kp.atolye_bilgi(); json.dumps(b); assert len(b["desenler"])==19 and all(T.temizle(x["tarif"])==x["tarif"] for x in b["sablonlar"])
assert {x["k"] for x in kp.atolye_kapsamlar()}>={"klavye","fare","ram","gpu"}
kirmizi=tarif(kat("duz","#FF0000")); n_mod=len(app.custom_modes)
kp.atolye_dene(kirmizi); assert bekle(lambda: renk(kb)==renk(ram)==(255,0,0))
kp.sec([ram]); assert bekle(lambda: renk(ram)==(255,0,0) and renk(kb)==(0,255,0))
app._save_now(); st=r.load_settings(); assert len(app.custom_modes)==n_mod and "_deneme" not in json.dumps(st)
kp.atolye_dene(None); assert bekle(lambda: renk(ram)==(0,255,0)) and not app.zone_modes
kp.atolye_dene(kirmizi); j=kp.atolye_kaydet(None," Deneme ",kirmizi); mid=j["kayit"]["id"]
assert j["kayit"]["ad"]=="Deneme" and j["hedef_atolye"] and app.zone_modes=={ram:"c:"+mid} and app.deneme is None
assert kp.atolye_ac()=={"id":mid,"ad":"Deneme","tarif":T.temizle(kirmizi)}
kp.sec([]); assert kp.atolye_ac() is None and bekle(lambda: renk(ram)==(255,0,0) and renk(kb)==(0,255,0))
j=kp.atolye_kaydet(mid,"Deneme",tarif(kat("duz","#0000FF"))); assert j["kayit"]["id"]==mid and app.mode_key=="c:"+mid and bekle(lambda: renk(kb)==renk(ram)==(0,0,255))
assert kp.atolye_kaydet("silinmis","",kirmizi)["kayit"]["ad"]=="Adsız efekt"
ok.append("deneme ve kaydetme")

# --- paylaşım kodu: gidip gelen aynı, grup girmez, bozuk ve şişirilmiş kod reddedilir
for ad,t in T.SABLONLAR: assert T.koddan("  "+T.koda(ad,t)+"\n")==(ad,t)
assert T.koddan(T.koda("x",tarif(kat("duz",kapsam=["g:g1","fan"]))))[1]["katmanlar"][0]["kapsam"]==["fan"]
import base64, zlib
def kod(b): return T.KOD_ON+base64.urlsafe_b64encode(zlib.compress(b)).decode()
for k in ("", None, "merhaba", T.KOD_ON, T.KOD_ON+"ğ", T.KOD_ON+"AAAA", kod(b"[]"), kod(b'{"katmanlar":[]}'), kod(b" "*5_000_000+b"{}"), kod(b"["*100000), T.koda(*T.SABLONLAR[0])[:-20]):
    assert "hata" in kp.atolye_koddan(k), k and k[:40]
ok.append("paylaşım kodu")

# --- yazıyla tarif
def yazi(m): return [(k["desen"],k["renkler"]) for k in T.yazidan(m)[1]["katmanlar"]]
t=T.yazidan("mor ve mavi yavaş dalga, üstünde beyaz parıltı")[1]["katmanlar"]
assert [(k["desen"],k["renkler"],k["hiz"],k["karisim"]) for k in t]==[("dalga",["#7B3FF0","#0050FF"],25,"ustune"),("parilti",["#FFFFFF"],50,"ekle")]
assert yazi("MOR, MAVİ ve pembe dalga")==[("dalga",["#7B3FF0","#0050FF","#FF4FA0"])] and yazi("kırmızı")==[("duz",["#FF0000"])]
assert yazi("altın renginde nabız, altında siyah zemin")==[("duz",["#000000"]),("nabiz",["#FFB000"])]
assert yazi("müzik çubukları yeşil")==[("ses",["#00FF3C"])] and yazi("kayan bloklar mavi")==[("bloklar",["#0050FF"])]
k=T.yazidan("klavyede çok hızlı kırmızı dalga sağdan sola")[1]["katmanlar"][0]; assert (k["kapsam"],k["hiz"],k["yon"])==(["klavye"],95,"Sağdan sola"), k
assert "hata" in kp.atolye_yazidan("merhaba dünya") and "hata" in kp.atolye_yazidan(None)
ok.append("yazıyla tarif")

# --- ses deseni: ses düzeyi kadar yanar; dinleme yalnızca gerekince ve Şarkı modları açıkken
SES=sys.modules["studio.ses"].AUDIO; cagri=[]; SES.start=lambda: cagri.append("ac"); SES.stop=lambda: cagri.append("kapat")
duzey=[0.0]; SES.snapshot=lambda *a: {"level":duzey[0],"beat":0,"beats":0,"bass":0,"bands":[0]*16}
def son(): cagri.clear(); time.sleep(.15); return cagri[-1]
assert son()=="kapat"
sesli=tarif(kat("ses","#00FF00",yon="Soldan sağa")); app.zone_modes={}; kp.sec([]); kp.atolye_dene(sesli)
assert bekle(lambda: son()=="ac") and renk(ram)==(0,0,0) and kp.isiklar()["ipucu"]
duzey[0]=.5; assert bekle(lambda: renk(ram,0)==(0,255,0) and renk(ram,7)==(0,0,0))
app.s["kapali"]=["sarki"]; assert bekle(lambda: son()=="kapat")
b=kp.atolye_bilgi(); assert "ses" not in {x["k"] for x in b["desenler"]} and len(b["sablonlar"])==len(T.SABLONLAR)-1
app.s["kapali"]=[]; kp.atolye_dene(None); assert bekle(lambda: son()=="kapat")
ok.append("ses deseni")

# --- hız: 6 ağır katman, 300 LED; 144 FPS'te bir kareye 6,9 ms düşer, hesap bunun küçük bir payı olmalı
agir=[kat(d,"#FF2000","#20FF40","#2000FF",karisim=k,hiz=80) for d,k in (("plazma","ustune"),("ates","ekran"),("halka","ekle"),("yagmur","enparlak"),("cubuk","renklendir"),("parilti","kaplama"))]
def olc(k, hs, tur=400):
    e=A.KatmanliEfekt(); p=NS(tarif=A.hazirla(tarif(*k)), speed=1.0, focus="Tümü", sens=1.0); e.kare(hs,.007,p); s=[]
    for _ in range(tur):
        t0=time.perf_counter(); e.kare(hs,.007,p); s.append((time.perf_counter()-t0)*1000)
    s.sort(); return s[tur//2], s[int(tur*.99)]
hs=[{**hedef(n),"id":str(i)} for i,n in enumerate((110,60,60,24,20,10,8,8))]
if "olc" in sys.argv:
    app.running=False; app.wake.set(); time.sleep(.5)
    for d in sorted(A.DESENLER): print(f"{d:10} {olc([kat(d,'#FF2000','#20FF40')],hs)[0]:.3f} ms")
    for n in (1,3,6): print(n,"katman: ortanca %.2f ms, %%99 %.2f ms"%olc(agir[:n],hs))
    sys.stdout.flush(); os._exit(0)
ortanca, _=olc(agir,hs); assert ortanca<3.0, ortanca
app._set_flow("Ayrı ayrı"); mod("Ağır",*agir); time.sleep(3.2)
print("6 katman: %.2f ms, motor: %s kare/sn"%(ortanca,app.engine_fps)); assert app.engine_fps>=130, app.engine_fps
ok.append("hız")
assert not hatalar, hatalar
app.running=False; app.wake.set()
print("ATÖLYE TESTİ OK:", ", ".join(ok)); sys.stdout.flush()
os._exit(0)
