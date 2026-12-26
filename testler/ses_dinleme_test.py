"""Şarkı modlarının sesi dinlemesi: vuruş gecikmesi, yanlış vuruş, bozulan ses yolundan ötekine geçiş, NumPy yaması."""
import os, sys, threading, time, numpy as np
sys.modules['openrgb']=None
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r

# --- NumPy 2 yaması: binary fromstring artık çalışmalı
r.patch_audio_libs()
buf=np.arange(4,dtype=np.float32).tobytes()
out=np.fromstring(buf, dtype='float32'); assert list(out)==[0,1,2,3] and out.flags.writeable
assert list(np.fromstring("1 2 3", dtype=int, sep=" "))==[1,2,3]
print("numpy yaması OK (", np.__version__, ")")

# --- vuruş: gecikme ve sürekli basta yanlış vuruş
RATE=48000
class Synth:
    name="test"; mode="kick"; t=0; onsets=[]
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
r.CAPTURE_BACKENDS[:]=[Synth]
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
Synth.mode="drone"; time.sleep(0.6); b0=r.AUDIO.snapshot()["beats"]; time.sleep(3.0); b1=r.AUDIO.snapshot()["beats"]
print("sürekli basta yanlış vuruş:", b1-b0); assert b1-b0<=1
r.AUDIO.stop(); time.sleep(0.5)

# --- ekolayzır kartının canlı çubukları: ışıklar dinlemezken de çalışır, sorulmayınca dinleme durur
from studio.ekolayzir import BANTLAR
for _ in range(20): db=r.AUDIO.canli(BANTLAR); time.sleep(.05)
print("canlı bantlar (dB):", db)
assert len(db)==19 and not r.AUDIO.active and abs(db[10]+26)<=1 and db[2]>-7 and db[2]-max(db[0],db[4])>10 and max(db[13:])<-60      # 1 kHz'de 0,05'lik ton, 60 Hz'de 0,6
time.sleep(1.7); t=Synth.t; time.sleep(.3); assert Synth.t==t, "sorulmayınca dinleme durur"

# --- ses: soundcard okurken bozulursa PyAudioWPatch'e geçmeli
class BadSC:
    name="soundcard"
    def __init__(s): s.rate=48000
    def read(s,n): raise ValueError("The binary mode of fromstring is removed")
    def close(s): pass
class GoodPA:
    name="PyAudioWPatch"; t=0
    def __init__(s): s.rate=44100
    def read(s,n):
        tt=(np.arange(n)+GoodPA.t)/44100; GoodPA.t+=n; time.sleep(n/44100)
        sig=((tt*2)%1<0.08)*0.8*np.sin(2*np.pi*60*tt)+0.05*np.sin(2*np.pi*3000*tt)
        return np.stack([sig,sig],1).astype(np.float32)
    def close(s): pass
r.CAPTURE_BACKENDS[:]=[BadSC,GoodPA]
once=r.AUDIO.snapshot()["beats"]; r.AUDIO.start(); time.sleep(4.5)
s=r.AUDIO.snapshot(); print("ses yolu:", r.AUDIO.backend, "| hata:", r.AUDIO.error, "| vuruş:", s["beats"]-once)
assert r.AUDIO.backend=="PyAudioWPatch" and s["beats"]-once>=4
r.AUDIO.stop()
# ikisi de yoksa anlaşılır mesaj
try: r.CAPTURE_BACKENDS[:]=[]; r.open_capture()
except RuntimeError as e: assert str(e)
else: raise AssertionError("ses yolu yokken hata vermedi")
assert "Eksik paketleri kur" in r.friendly_audio_error(RuntimeError("soundcard yüklü değil | PyAudioWPatch yüklü değil"))
print("SES DİNLEME TESTİ OK")
