import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, time, threading, numpy as np
sys.modules['openrgb']=None
sys.path.insert(0,_PROG)
import rgb_studio as r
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
print("VURUŞ TESTİ OK")
