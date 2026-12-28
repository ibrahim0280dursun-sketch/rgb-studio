"""OpenRGB: cihazları okuyan istemci, programı bulma, bekçi (kapanınca açar, cevap vermeyince / cihaz yokken yeniden başlatır, kullanıcı durdurduysa karışmaz)."""
import os, sys, tempfile, threading, time, types
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r

# --- istemci: cihaz paketini çözme, araya giren bildirim, moda alma, boyutlandırma; 4. sürüm ve sürüm sorusunu bilmeyen eski OpenRGB
import socket, struct
from studio.kanal import _recv_exact, Istemci
yz=lambda s: struct.pack("<H", len(s.encode())+1)+s.encode()+b"\0"
def paket(v, etkin):      # tür 5: klavye, 19: dizüstü (ASUS TUF); ikisi de klavye sayılır
    mod=lambda ad, i: yz(ad)+struct.pack("<12I" if v>=3 else "<9I", *range(i, i+(12 if v>=3 else 9)))+struct.pack("<H4B", 1, 9, 8, 7, 0)
    bol=lambda ad, tur, n, mat=b"\0\0": yz(ad)+struct.pack("<iIII", tur, 0, 200, n)+mat+(struct.pack("<H", 1)+yz("bölüm")+struct.pack("<iII", 1, 0, n) if v>=4 else b"")
    g=struct.pack("<i", 5 if v else 19)+yz("Klavye")+b"".join(yz(x) for x in ["Üretici"]*(v>=1)+["açıklama", "1.0", "", "HID: ı"])+struct.pack("<Hi", 2, etkin)+mod("Static", 1)+mod("Direct", 50)
    g+=struct.pack("<H", 2)+bol("Tuşlar", 2, 3, struct.pack("<HII4I", 4, 2, 2, 0, 1, 0xFFFFFFFF, 2))+bol("Şerit", 1, 1)
    g+=struct.pack("<H", 4)+b"".join(yz(f"Key: {k}")+struct.pack("<I", 0) for k in "ABCD")+struct.pack("<H", 4)+bytes(range(16))
    return struct.pack("<I", len(g)+4)+g, mod("Direct", 50)
for v in (4, 0):
    gelen=[]; srv=socket.create_server(("127.0.0.1", 0))
    def sun():
        c,_=srv.accept(); etkin=0
        yaz=lambda t, d: c.sendall(b"ORGB"+struct.pack("<III", 0, t, len(d))+d)
        try:
            while True:
                _,dev,t,n=struct.unpack("<4sIII", _recv_exact(c, 16)); d=_recv_exact(c, n); gelen.append((dev, t, d))
                if t==40 and v: yaz(40, struct.pack("<I", 5))
                if t==0: yaz(100, b""); yaz(0, struct.pack("<I", 1))
                if t==1100: etkin=1
                if t==1: yaz(1, paket(v, etkin)[0])
        except ConnectionError: pass
    threading.Thread(target=sun, daemon=True).start()
    i=Istemci("127.0.0.1", srv.getsockname()[1], "deneme"); c,=i.devices
    assert (i.surum, c.type, c.name, c.metadata.location)==(v, "KEYBOARD", "Klavye", "HID: ı") and [m.name for m in c.modes]==["Static", "Direct"]
    assert [(z.name, z.type, [l.name for l in z.leds], z.matrix_map) for z in c.zones]==[("Tuşlar", "MATRIX", ["Key: A", "Key: B", "Key: C"], [[0, 1], [None, 2]]), ("Şerit", "LINEAR", ["Key: D"], None)]
    assert c.colors==[(0, 1, 2), (4, 5, 6), (8, 9, 10), (12, 13, 14)]
    c.set_custom_mode(); c.zones[1].resize(7); i.update(); i.disconnect()
    ham=paket(v, 1)[1]; kom={t: (dev, d) for dev, t, d in gelen}
    assert kom[1101]==(0, struct.pack("<Ii", 8+len(ham), 1)+ham) and kom[1000]==(0, struct.pack("<ii", 1, 7)) and kom[50]==(0, b"deneme\0")
print("istemci OK")

# --- Rival 3: OpenRGB'ye uğramadan, paketler arasında bekleyerek yazılır; fare çıkıp takılınca sürer
from studio import baglanti, kanal
P=[]; TAKILI=[True]; KAPALI=[]
class SahteHid:
    def __init__(s, path, ad):
        if not TAKILI[0]: raise OSError("yok")
        s.path=path
    def yaz(s, d):
        if not TAKILI[0]: raise OSError("çıktı")
        P.append((time.perf_counter(), s.path, tuple(d)))
    def kapat(s): KAPALI.append(1)
kanal.Hid, kanal.write_log=SahteHid, lambda *a: None
YOL=r"\\?\HID#VID_1038&PID_184C&MI_03#8&3b82797d&0&0000#{4d1e55b2-f16f-11cf-88cb-001111000030}"
def fare(yer): return types.SimpleNamespace(metadata=types.SimpleNamespace(location=yer), colors=[(0,0,0)]*4, leds=[types.SimpleNamespace(deger=z) for z in (1,2,3,4)], set_custom_mode=lambda: OPENRGB.append(1))
OPENRGB=[]
assert kanal.rival3_yolu(fare("HID: "+YOL))==YOL and not kanal.rival3_yolu(fare("HID: "+YOL.replace("184C","183C"))) and not kanal.rival3_yolu(fare(""))
def renkler():      # yazılan son renkler, bölge bölge
    d={}
    for _,_,p in list(P):
        if p[1]==5: d.update(dict.fromkeys((1,2,3,4) if p[3]==0 else (p[3],), p[4:7]))
    return [d.get(z) for z in (1,2,3,4)]
def bekle(kosul, sn=5):
    son=time.time()+sn
    while not kosul() and time.time()<son: time.sleep(0.01)
    assert kosul(), P[-6:]
b=baglanti.Baglanti(types.SimpleNamespace(s={"host":"127.0.0.1","port":1}))
tg={"dev":fare("HID: "+YOL),"dev_index":0,"slow":False,"rival":YOL}; K=(255,0,0); A=[(1,2,3),(4,5,6),(7,8,9),(10,11,12)]
b.bufs[0]=[K]*4; b.send(10.0,[tg],True)
bekle(lambda: renkler()==[K]*4)
assert [p for _,_,p in P]==[(0,6,0,4),(0,5,0,0,255,0,0,100)] and P[0][1]==YOL and not OPENRGB      # tek renk tek paket
b.bufs[0]=list(A); b.send(10.01,[tg],False); bekle(lambda: renkler()==A)
n=len(P); b.send(13.0,[tg],False); bekle(lambda: len(P)>=n+4); assert renkler()==A                 # değişmeyen kare yeniden yazılır
for i in range(40):      # hızlı animasyon: bütün bölgeler sırayla, son kare kaybolmaz
    b.bufs[0]=[(i,z,0) for z in range(4)]; b.send(14+i/100,[tg],False); time.sleep(0.01)
bekle(lambda: renkler()==[(39,z,0) for z in range(4)])
assert min(y[0]-x[0] for x,y in zip(P,P[1:]))>=0.045, "paketler arasında beklenmedi"
TAKILI[0]=False; b.bufs[0]=[K]*4; b.send(20.0,[tg],False); bekle(lambda: KAPALI); n=len(P); TAKILI[0]=True
bekle(lambda: renkler()==[K]*4); assert P[n][2]==(0,6,0,4) and not b.lanes[0].error                # yeniden takıldı: önce mod
b.host="192.168.1.5"; b.stop_lanes(); b.bufs[0]=[K]*4; b.send(30.0,[tg],False)
assert type(b.lanes[0]) is kanal.Lane and OPENRGB; b.stop_lanes()                                  # başka bilgisayarın OpenRGB'si: eski yol
print("Rival 3 OK")
# çakışan program açıkken cihazın modu yenilenir: motoru uzun bekleten cihaz günlüğe bir kez yazılır, çabuk olan ve çakışmasızken bekleten yazılmaz
YAZILAN=[]; baglanti.write_log=lambda *a: YAZILAN.append(a[0]); b.bufs.clear()
agir,hafif=({"dev":types.SimpleNamespace(name=ad,set_custom_mode=lambda sn=sn: time.sleep(sn)),"dev_index":no,"slow":False,"rival":None} for no,(ad,sn) in enumerate((("Yavaş",.03),("Çabuk",0)),5))
b.moded.clear(); b.send(40.0,[agir,hafif],False); assert not YAZILAN
for sn in (44.0,44.1,48.0,48.1): b.send(sn,[agir,hafif],True)
assert len(YAZILAN)==1 and "Yavaş" in YAZILAN[0], YAZILAN

# --- WLED: ağda bulma, OpenRGB ayarına ekleme / silme; kopunca öteki cihaz akar, geri gelince sürer, kapanınca kendi efektine döner
import json
from studio import wled
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_server import FakeOpenRGB
from sahte_wled import SahteWLED, e131
W=SahteWLED(); wled.KAPI=W.http_kapi; wled.MDNS=("127.0.0.1", W.mdns_kapi); wled.adresler=lambda: ["127.0.0.1"]
BU={"ip":"127.0.0.1","ad":"Masa şeridi","led":200}
assert wled.bul(0.5)==[BU] and wled.bilgi(" 127.0.0.1 ")==BU
W.led=5000; assert wled.bilgi("127.0.0.1")["led"]==1530; W.led=200
assert not any(map(wled.bilgi, ("8.8.8.8", "127.0.0.1/x", "evdeki", "", None)))                    # yalnızca yerel ağdaki düz adres
wled.AYAR=os.path.join(tempfile.mkdtemp(prefix="rgb_wled_"), "OpenRGB", "OpenRGB.json"); oku=lambda: json.load(open(wled.AYAR, encoding="utf-8"))
wled.yaz("127.0.0.1", BU); assert wled.ekli()==[BU]                                                  # dosya hiç yoktu
once={"Server":{"x":"ı"},"E131Devices":None,"Detectors":{"detectors":{"E1.31":False,"DDP":False}}}
json.dump(once, open(wled.AYAR, "w", encoding="utf-8")); wled.yaz("127.0.0.1", BU); wled.yaz("127.0.0.1", BU)
v=oku(); assert v["Server"]==once["Server"] and v["Detectors"]["detectors"]=={"E1.31":True,"DDP":False} and len(v["E131Devices"]["devices"])==1
assert v["E131Devices"]["devices"][0]=={"name":"Masa şeridi","ip":"127.0.0.1","num_leds":200,"start_universe":1,"start_channel":1,"universe_size":510}
wled.yaz("127.0.0.1"); assert wled.ekli()==[] and oku()["Server"]==once["Server"]
open(wled.AYAR, "w").write("{bozuk")
try: wled.yaz("127.0.0.1", BU); assert 0, "bozuk ayarın üstüne yazıldı"
except ValueError: assert open(wled.AYAR).read()=="{bozuk" and wled.ekli()==[]
srv=FakeOpenRGB(); ag=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); oteki=lambda: sum(k[1]==8 for k in srv.log)
class Kayit(list):              # OpenRGB'nin E1.31 sürücüsü gibi: 7. cihazın karesini ağa yollar, cevap beklemez
    def append(s, k):
        list.append(s, k)
        if k[1]==7:
            veri=b"".join(map(bytes, k[2]))
            for e in range(0, len(veri), 510): ag.sendto(e131(e//510+1, veri[e:e+510]), ("127.0.0.1", W.kapi))
srv.log=Kayit()
b=baglanti.Baglanti(types.SimpleNamespace(s={"host":"127.0.0.1","port":srv.port})); b.agda={7}
def sur(sn, kare):              # motor gibi: ~200 kare/sn; 7 WLED, 8 başka bir cihaz
    son=time.perf_counter()+sn; i=0
    while time.perf_counter()<son:
        b.bufs[7], b.bufs[8]=[kare(i)]*200, [(i%256,0,0)]*4; b.send(time.perf_counter(), [], False); i+=1; time.sleep(0.005)
assert not W.canli
sur(1.5, lambda i: (i%256,1,2)); hiz=len(W.zaman)/1.5
assert W.canli and 20<hiz<=41 and None not in W.renk, hiz                                            # en çok 40 kare/sn, 200 LED iki evrende
W.zaman.clear(); sur(3.2, lambda i: (9,8,7)); ara=[y-x for x,y in zip(W.zaman, W.zaman[1:])]
assert W.canli and set(W.renk)=={(9,8,7)} and max(ara)<1.3, ara                                      # sabit renk: WLED'in 2,5 sn sınırına yaklaşılmaz
n=oteki(); W.kop(); sur(3, lambda i: (i%256,0,0)); m=oteki()-n
assert not W.canli and m>120 and not any(l.error for l in b.lanes.values()), m                       # koptu: öteki cihaz akmayı sürdürür
W.ac(); sur(0.5, lambda i: (5,5,5)); assert W.canli and set(W.renk)=={(5,5,5)}                       # geri geldi: kendiliğinden sürer
b.stop_lanes(); time.sleep(2.7); assert not W.canli                                                  # RGB Studio kapandı, OpenRGB açık: kendi efekti
W.kop(); print("WLED OK")

# --- OpenRGB.exe bulma (Downloads altında 3 seviye derin)
home=tempfile.mkdtemp(prefix="rgb_ev_"); os.environ["HOME"]=os.environ["USERPROFILE"]=home   # Windows USERPROFILE'a bakar
p=os.path.join(home,"Downloads","OpenRGB_1.0rc2_Windows_64","OpenRGB Windows 64-bit"); os.makedirs(p)
open(os.path.join(p,"OpenRGB.exe"),"w").close()
found=r.find_openrgb(""); print("bulundu:", found); assert found and found.endswith("OpenRGB.exe")
assert r.find_openrgb(found)==found

# --- bekçinin kararı: her dal bir örnek
from studio.uygulama import bekci_karari
for beklenen, *g in (            # izle, up, procs, exe, cevapsiz, cihazsiz, baslatma, arama, soruldu
        ("bekle",    False, False, [],  "x",  99, 99, 999, 99, False),      # izleme kapalı ya da kullanıcı durdurdu
        ("bekle",    True,  True,  [1], "x",  0,  0,  999, 99, False),      # çalışıyor
        ("bekle",    True,  True,  [1], "x",  0,  40, 999, 99, False),      # cihaz yok, daha erken
        ("bekle",    True,  True,  [1], "x",  0,  41, 300, 99, False),      # cihaz yok, yeni başlatıldı
        ("cihazsiz", True,  True,  [1], "x",  0,  41, 301, 99, False),
        ("bekle",    True,  False, [1], "x",  25, 0,  999, 99, False),      # cevap yok, daha erken
        ("bekle",    True,  False, [1], "x",  26, 0,  120, 99, False),      # cevap yok, yeni başlatıldı
        ("cevapsiz", True,  False, [1], "x",  26, 0,  121, 99, False),
        ("baslat",   True,  False, [],  "x",  0,  0,  0,   0,  False),
        ("ara",      True,  False, [],  None, 0,  0,  0,   61, True),
        ("sor",      True,  False, [],  None, 0,  0,  0,   60, False),
        ("bekle",    True,  False, [],  None, 0,  0,  0,   60, True)):
    assert bekci_karari(*g)==beklenen, (beklenen, g, bekci_karari(*g))

# --- bekçi
r.LOG_DIR=tempfile.mkdtemp(prefix="rgb_orgb_log_")
r.sys.platform="win32"            # bekçi sadece Windows'ta çalışıyor; davranışını burada simüle ediyoruz
LOG=[]; STATE={"up":False,"procs":[]}
r.server_up=lambda h,p,timeout=0.4: STATE["up"]
r.openrgb_processes=lambda: list(STATE["procs"])
r.find_openrgb=lambda saved="": "C:/OpenRGB/OpenRGB.exe"
r.os.path.isfile=lambda p: p=="C:/OpenRGB/OpenRGB.exe"
def fake_launch(exe, port, hidden=False):
    LOG.append(("başlat", hidden)); STATE["procs"]=[types.SimpleNamespace(pid=4242, exe=lambda: exe)]
r.launch_openrgb=fake_launch
r.stop_openrgb=lambda: (LOG.append(("durdur",)), STATE.__setitem__("procs", []))
real_sleep=time.sleep
r.time=types.SimpleNamespace(time=lambda: CLOCK[0], perf_counter=time.perf_counter, strftime=time.strftime, sleep=lambda s: (CLOCK.__setitem__(0, CLOCK[0]+s), real_sleep(0.001)))
CLOCK=[1000.0]
app=types.SimpleNamespace(s={"host":"127.0.0.1","port":6742,"orgb_watch":True,"orgb_mode":"Görünmez (sadece sunucu)","openrgb_path":""},
                          running=True, orgb_user_stopped=False, connected=False, dev_count=0, uiq=types.SimpleNamespace(put=lambda x: LOG.append(("ui",x[0]))))
A=r.App
app._start_openrgb=lambda exe: A._start_openrgb(app, exe)
app._restart_openrgb=lambda wait=False: A._restart_openrgb(app, wait)
th=threading.Thread(target=A._launcher, args=(app,), daemon=True); th.start()
real_sleep(0.3)
print("1) OpenRGB kapalı ->", [x for x in LOG if x[0]!="ui"])
assert ("başlat", True) in LOG                                       # görünmez modda başlatıldı
# 2) işlem var ama sunucu 25 sn cevap vermiyor -> yeniden başlat
LOG.clear(); real_sleep(0.6)
print("2) açık ama cevapsız ->", [x for x in LOG if x[0]!="ui"])
assert ("durdur",) in LOG and ("başlat", True) in LOG
# 3) sunucu açık ama 0 cihaz 40 sn -> yeniden başlat (5 dk'da bir)
LOG.clear(); STATE["up"]=True; app.connected=True; app.dev_count=0; CLOCK[0]+=400; real_sleep(0.6)
print("3) 0 cihaz ->", [x for x in LOG if x[0]!="ui"])
assert ("durdur",) in LOG
# 4) cihaz var -> dokunmaz; kullanıcı durdurduysa -> açmaz
LOG.clear(); app.dev_count=6; real_sleep(0.3); assert not [x for x in LOG if x[0]!="ui"]
app.orgb_user_stopped=True; STATE["up"]=False; STATE["procs"]=[]; CLOCK[0]+=400; real_sleep(0.3)
print("4) kullanıcı durdurdu ->", [x for x in LOG if x[0]!="ui"]); assert not [x for x in LOG if x[0]=="başlat"]
# 5) hata: bekçiler denemeyi sürdürür, neden günlüğe bir kez yazılır
DENEME=[]
def bozuk(*a): DENEME.append(1); raise PermissionError("yol okunamadı")
r.server_up=r.find_conflicts=bozuk
threading.Thread(target=A._conflict_watch, args=(app,), daemon=True).start(); real_sleep(0.6)
g="".join(open(os.path.join(r.LOG_DIR,f),encoding="utf-8").read() for f in os.listdir(r.LOG_DIR))
print("5) hata ->", len(DENEME), "deneme"); assert len(DENEME)>4 and g.count("(OpenRGB bekçisi)")==g.count("(çakışma izleyici)")==1 and g.count("PermissionError: yol okunamadı")==2, g
ts=[threading.Thread(target=lambda i=i: [r.write_log(f"yarış {i}-{k}.") for k in range(50)]) for i in range(8)]; [x.start() for x in ts]; [x.join() for x in ts]
g="".join(open(os.path.join(r.LOG_DIR,f),encoding="utf-8").read() for f in os.listdir(r.LOG_DIR)); assert g.count("yarış ")==400, g.count("yarış ")      # aynı anda yazan bekçiler birbirinin satırını ezmez
# 6) exe hiç yok: bir kez aranır, yeri bir kez sorulur; süre dolunca yeniden aranır
ARA=[]; LOG.clear(); r.find_openrgb=lambda saved="": ARA.append(CLOCK[0]); app.s["openrgb_path"]=""
r.server_up=lambda h,p,timeout=0.4: False; app.orgb_user_stopped=False; CLOCK[0]+=400; real_sleep(0.6)
assert LOG==[("ui","openrgb_locate?")] and len(ARA)>1 and min(y-x for x,y in zip(ARA,ARA[1:]))>60, (LOG, ARA)
app.running=False
print("OPENRGB TESTİ OK")
