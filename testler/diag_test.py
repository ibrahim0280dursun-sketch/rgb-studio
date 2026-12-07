import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, os, time, threading, shutil
sys.modules['openrgb']=None; sys.path.insert(0,_PROG)
import rgb_studio as r
r.LOG_DIR=_os.path.join(_TMP, "rgb_logtest"); shutil.rmtree(r.LOG_DIR, ignore_errors=True)
beat={"t":time.time()}
r.enable_crash_diagnostics(lambda: beat["t"])
threading.Thread(target=lambda: 1/0, name="motor").start(); time.sleep(0.3)
def busy():
    beat["t"]=time.time()-30; time.sleep(2.5)
busy()
logs=sorted(os.listdir(r.LOG_DIR))
txt=open(os.path.join(r.LOG_DIR,[l for l in logs if l.startswith("hata_")][0]),encoding="utf-8").read()
assert "ZeroDivisionError" in txt and "iş parçacığı: motor" in txt and "cevap vermiyor" in txt and "in busy" in txt
r.FAN.stop=lambda wait=0: None
p=r._CRASH_FILE["path"]; r.shutdown_process(); assert not os.path.exists(p)
print("TEŞHİS TESTİ OK (iş parçacığı hatası + donma yeri kaydediliyor, temiz kapanışta boş çökme dosyası siliniyor)")
