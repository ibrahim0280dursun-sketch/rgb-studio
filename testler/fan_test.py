import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import importlib.machinery, sys, threading, types, time, multiprocessing as mp
LOGFILE=_os.path.join(_TMP, "fan_ctrl_log.txt"); open(LOGFILE,"w").close()
class Ctrl:
    def __init__(s,name): s.name=name
    def SetSoftware(s,v): open(LOGFILE,"a").write(f"{s.name}={round(v)}\n")
    def SetDefault(s): open(LOGFILE,"a").write(f"{s.name}=default\n")
class Sensor:
    def __init__(s,name,stype,idx,val,ctrl=None): s.Name=name; s.SensorType=stype; s.Index=idx; s.Value=val; s.Control=ctrl
class HW:
    def __init__(s,ident,htype,sensors,subs=()): s.Identifier=ident; s.HardwareType=htype; s.Sensors=sensors; s.SubHardware=list(subs)
    n=0
    def Update(s): s.n+=1
class Disk(HW):                          # her okumada 10 derece ısınır
    def __init__(s,ad): super().__init__("/nvme/"+ad,"Storage",[Sensor("Temperature","Temperature",0,None)]); s.Name=ad
    def Update(s): s.n+=1; s.Sensors[0].Value=30.0+10*s.n
superio=HW("/lpc/it8688e","SuperIO",[
    Sensor("CPU Fan","Fan",0,1200.0), Sensor("CPU Fan","Control",0,40.0,Ctrl("CPU Fan")),
    Sensor("System Fan #1","Fan",1,0.0), Sensor("System Fan #1","Control",1,35.0,Ctrl("System Fan #1")),
    Sensor("System Fan #2","Fan",2,0.0), Sensor("System","Temperature",0,38.0)])
gpu=HW("/gpu-nvidia/0","GpuNvidia",[Sensor("GPU Core","Temperature",0,72.0),Sensor("GPU Hot Spot","Temperature",1,84.0),Sensor("GPU Core","Load",0,82.0),Sensor("GPU Memory","Load",1,95.0),
    Sensor("GPU Fan","Fan",0,1500.0), Sensor("GPU Fan","Control",0,45.0,Ctrl("GPU Fan"))])
cpu=HW("/amdcpu/0","Cpu",[Sensor("Core (Tctl/Tdie)","Temperature",0,50.0),Sensor("CPU Total","Load",0,37.5),Sensor("CPU Core #1","Load",1,99.0)])
class Computer:
    def __init__(s): s.Hardware=[HW("/mb","Motherboard",[],[superio]),cpu,gpu]
    def Open(s): pass
    def Close(s): pass
hm=types.ModuleType('HardwareMonitor'); hm.__spec__=importlib.machinery.ModuleSpec('HardwareMonitor',None); hmh=types.ModuleType('HardwareMonitor.Hardware'); hmh.Computer=Computer
sys.modules['HardwareMonitor']=hm; sys.modules['HardwareMonitor.Hardware']=hmh
sys.path.insert(0,_PROG)
import rgb_studio as r
r.FAN_REWRITE=1.0                       # alt süreçte de geçerli
r.is_admin=lambda: True                 # Windows'ta yönetici değilken de sahte donanımla dene (alt süreçte de geçerli)
if __name__=="__main__":
    # diskler 30 saniyede bir okunur, son dereceleri kaybolmaz; eğrinin kaynağı olan disk ile işlemci / ekran kartı / anakart her turda
    class Boru:                         # beklemeden art arda tur attırır, sonra ana program kapanmış gibi yapar
        def __init__(s,cfg): s.cfg=cfg; s.var=True; s.gelen=[]
        def poll(s): return s.var
        def recv(s): s.var=False; return s.cfg
        def send(s,m):
            s.gelen.append(m); s.var=True
            if len(s.gelen)==3: raise EOFError
    def uc_tur(cfg):
        a,b=Disk("A"),Disk("B"); hep=(cpu,gpu,superio); once=[h.n for h in hep]
        class Pc(Computer):
            def __init__(s): super().__init__(); s.Hardware+=[a,b]
        hmh.Computer=Pc; boru=Boru(cfg); r.fan_worker(boru); hmh.Computer=Computer
        assert [h.n-o for h,o in zip(hep,once)]==[3,3,3]
        return a.n,b.n,boru.gelen
    a,b,g=uc_tur({}); assert (a,b)==(1,1) and [m["temps"]["💾 A"] for m in g]==[40.0]*3, (a,b,g)
    egri={"mode":"Özel eğri","source":"💾 B","points":[[40,400],[90,2000]]}
    a,b,g=uc_tur({"CPU Fan":egri}); assert (a,b)==(1,3), (a,b)
    assert [next(f["rpm_target"] for f in m["fans"] if f["name"]=="CPU Fan") for m in g]==[400,720,1040], g      # eğri taze dereceye uyar
    assert open(LOGFILE).read().splitlines()[-1]=="CPU Fan=default"      # süreç bitince fan BIOS'a döner
    assert uc_tur({"CPU Fan":dict(egri,mode="BIOS")})[:2]==(1,1)       # eğri kullanılmıyorsa kaynağı da okunmaz
    r.DISK_OKUMA=0; assert uc_tur({})[:2]==(3,3); r.DISK_OKUMA=30.0      # süresi dolunca yeniden okunur
    F=r.FAN
    acik=[1]; kayitli={"CPU Fan":{"mode":"Sıcaklığa göre","preset":"Sessiz"},"GPU Fan":{"mode":"Sıcaklığa göre","preset":"Dengeli"},
           "System Fan #1":{"mode":"Sabit","pct":5}}
    t0=time.perf_counter(); F.follow(kayitli, lambda: acik); started=time.perf_counter()-t0
    time.sleep(2.0)
    fans,temps,err=F.snapshot()
    print("başlatma ana programı bekletti mi:", round(started*1000),"ms")
    print("sıcaklıklar:",temps,"| hata:",err)
    for f in fans: print(f'  {f["name"]:15} {f["rpm"]} RPM  tür={f["kind"]}  hedef={f.get("target")}')
    t={f["name"]:f.get("target") for f in fans}
    assert temps["Ekran kartı"]==72.0 and temps["CPU"]==50.0
    assert F.loads=={"CPU":37.5,"Ekran kartı":82.0}, F.loads      # çekirdek ve bellek yükü karışmaz
    # GPU fanı GPU sıcaklığına göre (Dengeli 72°C -> 65 + (90-65)*2/10 = 70), CPU fanı CPU'ya göre (Sessiz 50 -> 30)
    assert abs(t["GPU Fan"]-70)<0.5 and abs(t["CPU Fan"]-30)<0.5 and t["System Fan #1"]==20, t
    F.set_cfg("GPU Fan", mode="Sabit", pct=10); time.sleep(1.3)
    t={f["name"]:f.get("target") for f in F.snapshot()[0]}; assert t["GPU Fan"]==30, t   # GPU alt sınırı %30
    # sabit hız değişmese de yeniden yazılır (uyku / BIOS araya girerse fan ayara döner)
    n=lambda: sum(x in ("GPU Fan=30","GPU Fan=29","GPU Fan=30.0") for x in open(LOGFILE).read().splitlines())
    once=n(); time.sleep(3.2); assert n()>=once+2, (once, n())
    # fan süreci ölürse sayfa açılmadan kendiliğinden geri gelir ve ayarı uygular
    eski=F.proc; eski.terminate(); eski.join(5); F.fans=[]
    son=time.time()+15
    while time.time()<son and not F.snapshot()[0]: time.sleep(0.1)
    t={f["name"]:f.get("target") for f in F.snapshot()[0]}; assert F.proc is not eski and t.get("GPU Fan")==30, t
    # kayıtlı ayar varken kimse sormasa da süreç kapanmaz; bütün fanlar BIOS'tayken istek kesilince kapanır, yeni istekte açılır
    def bekle(kosul):
        son=time.time()+15
        while time.time()<son and not kosul(): time.sleep(0.05)
        assert kosul()
    p=F.proc; F.istendi-=1000; F._bekci_turu(); assert F.proc is p and p.is_alive()
    for ad in kayitli: F.set_cfg(ad, mode="BIOS")
    F.start(); F._bekci_turu(); assert p.is_alive()                     # yeni soruldu
    F.istendi-=1000; F._bekci_turu(); assert not p.is_alive() and F.snapshot()==([],{},None) and F.loads=={}
    assert set(open(LOGFILE).read().splitlines()[-3:])=={x+"=default" for x in kayitli}
    F._bekci_turu(); assert F.proc is p                                 # kendiliğinden açılmaz
    # Sıcaklık efekti / uyarısı açıkken (tut) bekçi süreci açar ve kimse sormasa da açık tutar; kapanınca süreç yine dinlenir
    assert F.sicaklik("CPU") is None
    F.tut=True; bekle(lambda: F.sicaklik("CPU")==50.0 and F.sicaklik("Ekran kartı")==72.0); assert F.sicaklik("Yok") is None
    p=F.proc; F.istendi-=1000; F._bekci_turu(); assert F.proc is p and p.is_alive()
    with F.lock: F.okundu-=1000; eski=F.sicaklik("CPU")
    assert eski is None                                                 # süreç takılırsa donmuş derece geçerli sayılmaz
    F.tut=False; F._bekci_turu(); assert p.is_alive()
    F.istendi-=1000; F._bekci_turu(); assert not p.is_alive() and F.sicaklik("CPU") is None
    F.start(); bekle(lambda: F.snapshot()[0])
    # kapanma ile yeni istek aynı anda: istek kapanmanın bitmesini bekler, süreç açık kalır
    p=F.proc; asil=F.stop; istek=threading.Thread(target=F.start)
    def yavas(): istek.start(); time.sleep(0.3); return asil()
    F.stop=yavas; F.istendi-=1000; F._bekci_turu(); del F.stop
    istek.join(10); assert not p.is_alive() and F.proc is not p and F.proc.is_alive()
    for ad in kayitli: F.set_cfg(ad, mode="Sabit", pct=50)
    bekle(lambda: [f.get("target") for f in F.snapshot()[0] if f["can_control"]]==[50]*3)
    # kapanınca bekçi yeniden açmaz
    acik.clear()
    assert F.stop(wait=4) is True
    log=open(LOGFILE).read().splitlines()
    print("son komutlar:", log[-3:])
    assert all(x.endswith("=default") for x in log[-3:]) and not F.proc.is_alive()
    # Fan kontrolü kapatıldı: süreç açılmaz; cevap vermeyen süreç zorla kapanırsa haber verilir
    F.izin=False; F.start(); assert not F.proc.is_alive()
    class Takili:
        def join(s,w): pass
        def is_alive(s): return True
        def terminate(s): s.bitti=True
    F.proc=Takili(); assert F.stop(wait=0.1) is False and F.proc.bitti
    print("FAN SÜRECİ TESTİ OK")
