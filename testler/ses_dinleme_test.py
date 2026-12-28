"""Şarkı modlarının sesi dinlemesi: vuruş gecikmesi, yanlış vuruş, sessizlik, kopunca yeniden açma."""
import os, sys, threading, time, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r
from studio.ses import Yakala as Gercek

# --- vuruş: gecikme ve sürekli basta yanlış vuruş
RATE=48000
class Synth:
    mode="kick"; t=0; onsets=[]
    def __init__(s): s.rate=RATE; Synth.t=0; Synth.t0=time.perf_counter()
    def read(s,n):
        tt=(np.arange(n)+Synth.t)/RATE; Synth.t+=n
        target=Synth.t0+Synth.t/RATE
        d=target-time.perf_counter()
        if d>0: time.sleep(d)
        mel=0.05*np.sin(2*np.pi*1000*tt)
        if Synth.mode=="kick":
            ph=(tt*2)%1                      # 120 BPM
            kick=(ph<0.1)*np.exp(-ph*30)*0.9*np.sin(2*np.pi*55*tt)
            prev=np.floor((np.arange(n)+Synth.t-n-1)/RATE*2)
            for k in np.where(np.floor(tt*2)>prev)[0]:
                Synth.onsets.append(Synth.t0+(Synth.t-n+k)/RATE)
            sig=mel+kick
        else:                                # sürekli bas, vuruş yok
            sig=mel+0.6*np.sin(2*np.pi*60*tt)
        return np.stack([sig,sig],1).astype(np.float32)
    def close(s): pass
r.Yakala=Synth
wake=threading.Event(); r.AUDIO.wake=wake
wakes=[]
def watch():
    while True:
        wake.wait(); now=time.perf_counter(); wake.clear()
        if r.AUDIO.beats!=getattr(watch,"seen",0):     # sadece bas vuruşu uyandırmaları (tiz olayları ayrı)
            watch.seen=r.AUDIO.beats; wakes.append(now)
threading.Thread(target=watch,daemon=True).start()
r.AUDIO.start(); time.sleep(5.0)
b=r.AUDIO.snapshot()["beats"]
lat=[]
for w in wakes:
    prev=[o for o in Synth.onsets if o<=w]
    if prev: lat.append((w-prev[-1])*1000)
print("gecikmeler:", sorted(round(x) for x in lat)); print(f"5 sn, 120 BPM: {b} vuruş (beklenen ~10) | vuruştan ışığa uyandırma: ort {np.mean(lat):.0f} ms, en kötü {max(lat):.0f} ms")
assert 8<=b<=11 and np.median(lat)<25 and max(lat)<40
# aynı ses doğrudan hesaba verilince (cihaz, iş parçacığı, saat yok) vuruş sayısı aynı; 16 kHz'lik kulaklıkta da çalışır
from studio.ses import Cozumleyici
for hiz in (RATE,16000):
    coz,vurus=Cozumleyici(np,hiz),0
    for i in range(5*hiz//512):
        tt=(np.arange(512)+i*512)/hiz; ph=(tt*2)%1
        x=(0.05*np.sin(2*np.pi*1000*tt)+(ph<0.1)*np.exp(-ph*30)*0.9*np.sin(2*np.pi*55*tt)).astype(np.float32)
        durum,_,var,_=coz.isle(np.stack([x,x],1),(i+1)*512/hiz); vurus+=var; assert np.isfinite(durum["bands"]).all()
    print(f"doğrudan hesap, {hiz} Hz: {vurus} vuruş"); assert abs(vurus-(b if hiz==RATE else 9))<=1
Synth.mode="drone"; time.sleep(0.6); b0=r.AUDIO.snapshot()["beats"]; time.sleep(3.0); b1=r.AUDIO.snapshot()["beats"]
print("sürekli basta yanlış vuruş:", b1-b0); assert b1-b0<=1
r.AUDIO.stop(); time.sleep(0.5)

# --- ekolayzır kartının canlı çubukları: ışıklar dinlemezken de çalışır, sorulmayınca dinleme durur
from studio.ekolayzir import BANTLAR
for _ in range(20): db=r.AUDIO.canli(BANTLAR); time.sleep(.05)
print("canlı bantlar (dB):", db)
assert len(db)==19 and not r.AUDIO.active and abs(db[10]+26)<=1 and db[2]>-7 and db[2]-max(db[0],db[4])>10 and max(db[13:])<-60      # 1 kHz'de 0,05'lik ton, 60 Hz'de 0,6
time.sleep(1.7); t=Synth.t; time.sleep(.3); assert Synth.t==t, "sorulmayınca dinleme durur"

# --- parçalar tam n kareye bölünür, artan sonrakine kalır; hiç ses gelmezse sessizlikle dolar (ışıklar donmaz)
y=Gercek.__new__(Gercek); y.np,y.kanal=np,2
gelen=[np.full((480,2),k,np.float32) for k in (1,2,3)]
y._paket=lambda: gelen.pop(0) if gelen else None
y._bekle=lambda: time.sleep(.005); y._kalan=np.zeros((0,2),np.float32)
a,b=y.read(512),y.read(512)
assert a.shape==b.shape==(512,2) and [(a==k).all(1).sum() for k in (1,2)]==[480,32] and [(b==k).all(1).sum() for k in (2,3)]==[448,64]
t=time.perf_counter(); c=y.read(512); t=time.perf_counter()-t
assert len(c)==512 and (c[:416]==3).all() and not c[416:].any() and .04<t<.3, t

# --- okurken cihaz koparsa yeniden açılır
class Kopan:
    acilan=0; t=0; rate=44100
    def __init__(s): Kopan.acilan+=1; s.bozuk=Kopan.acilan==1
    def read(s,n):
        if s.bozuk: raise OSError(None,"cihaz gitti",None,-2004287484)
        tt=(np.arange(n)+Kopan.t)/44100; Kopan.t+=n; time.sleep(n/44100)
        sig=((tt*2)%1<0.08)*0.8*np.sin(2*np.pi*60*tt)+0.05*np.sin(2*np.pi*3000*tt)
        return np.stack([sig,sig],1).astype(np.float32)
    def close(s): pass
r.Yakala=Kopan
once=r.AUDIO.snapshot()["beats"]; r.AUDIO.start(); time.sleep(.5); assert "yeniden bağlanıyor" in r.AUDIO.error, r.AUDIO.error
time.sleep(4); s=r.AUDIO.snapshot(); print("açılış:", Kopan.acilan, "| hata:", r.AUDIO.error, "| vuruş:", s["beats"]-once)
assert Kopan.acilan==2 and r.AUDIO.error is None and s["beats"]-once>=4
r.AUDIO.stop()
assert "Ses çıkışı bulunamadı" in r.friendly_audio_error(OSError(None,"yok",None,-2147023728))
print("SES DİNLEME TESTİ OK")
