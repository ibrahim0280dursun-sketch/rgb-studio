"""GERÇEK pencere: sahte cihazlarla açılır, bütün sayfalar gezilir; JavaScript hatası ve boş sayfa olmamalı, tepsideki
"Sayfa aç" sayfayı değiştirmeli, "Çıkış" pencereyi kapatmalı. Ekran ya da pywebview yoksa atlanır."""
import importlib.util, os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.platform!="win32" or importlib.util.find_spec("webview") is None:
    print("ATLANDI (pencere açılamıyor)"); sys.exit(0)
from sahte import hatalar, kur
r, app, srv=kur("pencere")
import webview
sonuc=[]
def gez():
    try:
        while not webview.windows: time.sleep(0.05)
        w=webview.windows[0]; js=w.evaluate_js
        def bekle(kosul, ne):
            son=time.time()+20
            while time.time()<son:
                if js(kosul): return
                time.sleep(0.05)
            raise AssertionError(ne+" | JS hataları: "+str(js("window._h")))
        w.events.loaded.wait(30)
        js("window._h=[];addEventListener('error',e=>_h.push(e.message));addEventListener('unhandledrejection',e=>_h.push(String(e.reason)));0")
        bekle("typeof sayfaAc=='function'&&document.querySelectorAll('.menu-oge').length==%d" % len(r.PAGES), "menü kurulmadı")
        bekle("document.getElementById('durum').innerText.includes('Bağlı ')", "sayfa yüklenmeden gelen durum kayboldu")
        assert app._status_now[0].startswith("Bağlı "), app._status_now      # sayfa durum() ile bunu okur; eski kalırsa yazı takılır
        for k, _ in r.PAGES:
            app.uiq.put(("tray", "page:"+k))
            if k=="duvar":                         # editör kendi çerçevesinde
                C="document.querySelector('#duvar-cerceve.acik')?.contentWindow"
                bekle(C+"?.document.getElementById('ekran-bilgi').textContent.startsWith('Ekran 1')&&document.getElementById('duvar-cerceve').offsetWidth>500", "duvar kağıdı editörü açılmadı")
                assert js(C+".document.getElementById('mesaj').textContent")=="", js(C+".document.getElementById('mesaj').textContent")
                continue
            bekle("acikSayfa==%r&&!!sayfalar[%r]&&document.getElementById('sayfa').innerText.trim().length>40" % (k, k), k+" sayfası açılmadı")
            time.sleep(0.4)                        # sayfanın Python'dan istediği veriler gelsin
        assert js("_h.length")==0, js("_h")
        import ctypes                              # 14.0: Windows "kapanabilir miyim" diye sorunca (WM_QUERYENDSESSION) evet denir
        assert ctypes.windll.user32.SendMessageW(ctypes.c_void_p(w.native.Handle.ToInt64()), 0x0011, 0, 0)==1, "Windows'un kapanması durduruluyor"
        sonuc.append("tamam")
    except BaseException as e:
        sonuc.append(repr(e))
    app.uiq.put(("tray", "quit"))
threading.Thread(target=gez, daemon=True).start()
app.uiq.put(("status", ("Bağlı  ·  5 cihaz", "ok")))       # motor sayfadan önce bağlanır: yazı "Bağlanıyor…" kalmamalı
r.run(app)
assert sonuc==["tamam"], sonuc
assert not app.running and not hatalar, hatalar
print("GERÇEK PENCERE TESTİ OK"); sys.stdout.flush(); os._exit(0)
