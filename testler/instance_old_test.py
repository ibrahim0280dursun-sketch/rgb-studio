import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, subprocess, time, textwrap
sys.modules['openrgb']=None
sys.path.insert(0,_PROG)
import rgb_studio as r
r.INSTANCE_PORT=46770                   # test portu: açık duran gerçek RGB Studio ile çakışmasın / ona komut gitmesin
old=subprocess.Popen([sys.executable,"-I","-c",textwrap.dedent(f"""
import socket
s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1",{r.INSTANCE_PORT})); s.listen(2)
print("eski v8 dinliyor",flush=True)
while True:
    c,_=s.accept(); c.recv(16); c.close()
""")],stdout=subprocess.PIPE,text=True)
print(old.stdout.readline().strip())
res=r.claim_single_instance(lambda: None)
print("eski v8 açıkken sonuç:", res, "-> programda 'eski sürümü kapatayım mı?' sorusu çıkar")
old.kill()
assert res=="old"
print("ESKİ SÜRÜM TESTİ OK")
