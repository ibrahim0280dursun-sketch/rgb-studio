"""Motorun gerçek kare hızı ve cihaz başına gönderilen kare."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import kur
r, app, srv=kur("fps")
app._select_many([z["zid"] for z in app.zone_info], True)      # cihazlar varsayılan olarak seçili değil
time.sleep(3.0)
# 12.19: motor 144 kare/sn (Windows'ta bekleme 15,6 ms adımlıydı: 50 isteyen döngü 33'te kalıyordu)
print("motor:", app.engine_fps, "cihazlar:", app.dev_fps)
assert r.FPS == 144
assert app.engine_fps >= 130, app.engine_fps
kb=[z for z in app.zone_info if z["dtype"]=="KEYBOARD"][0]; gpu=[z for z in app.zone_info if z["dtype"]=="GPU"][0]
assert app.dev_fps[kb["dev_index"]] >= 110, app.dev_fps            # hızlı cihaz karelerin hepsini alır
assert app.dev_fps[gpu["dev_index"]] <= 22, app.dev_fps            # yavaş kanal 20 kare sınırında kalır
assert "kare/sn" in app._dev_info_text(kb)
# Sistem > Kare hızı: seçenekler ve seçilen hızın motora ulaşması
assert r.FPS_CHOICES == (30, 60, 144, 165, 244) and app.fps == 144
k=r.Kopru(app)
k.fps(30); time.sleep(2.5)
print("30 seçilince motor:", app.engine_fps); assert 27 <= app.engine_fps <= 31 and app.s["fps"] == 30
k.fps(244); time.sleep(2.5)
print("244 seçilince motor:", app.engine_fps); assert app.engine_fps >= 215, app.engine_fps
app.running=False; app.wake.set()
print("FPS TESTİ OK"); sys.stdout.flush()
os._exit(0)
