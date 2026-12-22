import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, types, time, os, tempfile, threading, numpy as np
sys.modules['openrgb']=None
sys.path.insert(0,_PROG)
import rgb_studio as r
r.INSTANCE_PORT=46770                   # test portu: açık duran gerçek RGB Studio ile çakışmasın / ona komut gitmesin
from types import SimpleNamespace as NS

# 1) NumPy 2 yaması: binary fromstring artık çalışmalı
r.patch_audio_libs()
buf=np.arange(4,dtype=np.float32).tobytes()
out=np.fromstring(buf, dtype='float32'); assert list(out)==[0,1,2,3] and out.flags.writeable
assert list(np.fromstring("1 2 3", dtype=int, sep=" "))==[1,2,3]
print("numpy yaması OK (", np.__version__, ")")

# 2) ses: soundcard okurken bozulursa PyAudioWPatch'e geçmeli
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
r.AUDIO.start(); time.sleep(4.5)
s=r.AUDIO.snapshot(); print("ses yolu:", r.AUDIO.backend, "| hata:", r.AUDIO.error, "| vuruş:", s["beats"])
assert r.AUDIO.backend=="PyAudioWPatch" and s["beats"]>=4
r.AUDIO.stop()
# ikisi de yoksa anlaşılır mesaj
try: r.CAPTURE_BACKENDS[:]=[]; r.open_capture()
except RuntimeError as e: print("hiç yol yoksa:", e)
print("hata çevirisi:", r.friendly_audio_error(RuntimeError("soundcard yüklü değil | PyAudioWPatch yüklü değil")))

# 3) OpenRGB.exe bulma (Downloads altında 3 seviye derin)
home=tempfile.mkdtemp(); os.environ["HOME"]=os.environ["USERPROFILE"]=home   # Windows USERPROFILE'a bakar
p=os.path.join(home,"Downloads","OpenRGB_1.0rc2_Windows_64","OpenRGB Windows 64-bit"); os.makedirs(p)
open(os.path.join(p,"OpenRGB.exe"),"w").close()
found=r.find_openrgb(""); print("bulundu:", found); assert found and found.endswith("OpenRGB.exe")
assert r.find_openrgb(found)==found

# 4) tek kopya kilidi
shown=[]
assert r.claim_single_instance(lambda: shown.append(1))
assert not r.claim_single_instance(lambda: None)      # ikinci kopya: ilkini öne getirir, kendisi kapanır
time.sleep(0.3); assert shown==[1]; print("tek kopya OK")

# 5) yardımcılar
r.set_layout("tr_q")                     # tuş yerleri Türkçe Q'ya göre; Windows'un klavye dili ne olursa olsun
assert r.key_candidates(NS(name=None, vk=0x51, char='q'))==['q']
assert r.key_candidates(NS(name=None, vk=0xBA, char='ş'))==[';']          # Türkçe Q: ş tuşu fiziksel ; konumu
assert r.key_candidates(NS(name="shift_r", vk=None))==['right shift']
# 13.20: tarama kodu varsa fiziksel yer geçerli (Türkçe Q: virgül Enter'ın solunda, ö ABD virgülünün yerinde)
assert r.key_candidates(NS(name=None, vk=0xBC, char=','), 0x2B)[0]=="#" and r.key_candidates(NS(name=None, vk=0xBF, char='ö'), 0x33)==[","]
assert r.key_candidates(NS(name="home", vk=None), 0x47)[0]=="number pad 7" and r.key_candidates(NS(name="home", vk=None), 0xE047)==["home"]
L=lambda n: NS(name="Key: "+n)
mz=NS(type=NS(name="MATRIX"), leds=[L("Escape"),L("'"),L("Enter"),L("Left Shift"),L("Z"),L("#"),L("\\ (ISO)")], matrix_map=[[0,None,None],[None,1,2],[3,None,4]])
mc=r.matrix_columns(mz); assert (mc[2][5],mc[3][5],mc[2][6],mc[3][6])==(2,1,1,2), mc      # haritada olmayan ISO tuşları komşusunun yanında
assert r.key_candidates(NS(name="f5", vk=None))==['f5']
assert r.norm_led_name("Key: Left Shift")=="left shift"
print("yardımcılar OK")

# 6) tüm modlar: 1, 12, 60 LED, 3 hız
r.CAPTURE_BACKENDS[:]=[GoodPA]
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
print(len(r.ALL_EFFECTS),"modun hepsi OK")
print("SİSTEM TESTİ OK")
