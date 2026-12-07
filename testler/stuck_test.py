import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, subprocess, time, types
sys.modules['openrgb']=None
sys.path.insert(0,_PROG)
import rgb_studio as r
r.INSTANCE_PORT=46770                   # test portu: açık duran gerçek RGB Studio ile çakışmasın / ona komut gitmesin
z=subprocess.Popen([sys.executable,_os.path.join(_TEST, "rgb_studio_zombi.py")],stdout=subprocess.PIPE,text=True); z.stdout.readline()
t0=time.time(); res=r.claim_single_instance(lambda: None, 0.0, on_replace=lambda: None)
print("çökmüş v11.1 gibi takılı kopya:", res, f"({time.time()-t0:.1f} sn)"); assert res=="stuck"
assert r.kill_other_instances(); time.sleep(0.5); assert z.poll() is not None, "zombi kapanmadı"
res=r.claim_single_instance(lambda: None, 10.0, on_replace=lambda: None); print("yerine geçti:", res); assert res is True
# donmuş aynı sürüm: alive() False -> replace + kendini zorla kapatma zamanlayıcısı
import socket
fired=[]; r._force_exit_later=lambda d: fired.append(d)
srv_ok=r.claim_single_instance  # zaten bu süreç kilitli; yeni bir sorgu gönder
c=socket.create_connection(("127.0.0.1",r.INSTANCE_PORT),1); c.sendall(f"show:{r.APP_VERSION}".encode()); print("aynı sürüm, canlı:", c.recv(16)); c.close()
print("TAKILI KOPYA TESTİ OK")
