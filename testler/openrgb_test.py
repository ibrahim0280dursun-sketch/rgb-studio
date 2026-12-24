"""OpenRGB: programı bulma, bekçi (kapanınca açar, cevap vermeyince / cihaz yokken yeniden başlatır, kullanıcı durdurduysa karışmaz)."""
import os, sys, tempfile, threading, time, types
sys.modules['openrgb']=None
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r

# --- OpenRGB.exe bulma (Downloads altında 3 seviye derin)
home=tempfile.mkdtemp(prefix="rgb_ev_"); os.environ["HOME"]=os.environ["USERPROFILE"]=home   # Windows USERPROFILE'a bakar
p=os.path.join(home,"Downloads","OpenRGB_1.0rc2_Windows_64","OpenRGB Windows 64-bit"); os.makedirs(p)
open(os.path.join(p,"OpenRGB.exe"),"w").close()
found=r.find_openrgb(""); print("bulundu:", found); assert found and found.endswith("OpenRGB.exe")
assert r.find_openrgb(found)==found

# --- bekçi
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
r.time=types.SimpleNamespace(time=lambda: CLOCK[0], perf_counter=time.perf_counter, sleep=lambda s: (CLOCK.__setitem__(0, CLOCK[0]+s), real_sleep(0.001)))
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
app.running=False
print("OPENRGB TESTİ OK")
