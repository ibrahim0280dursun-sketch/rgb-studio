"""Süreç: tek kopya (eski sürüm, takılı kopya, ikinci açılış), çökme / donma kaydı, temiz kapanış.
46770 test portunu kullanır (açık duran gerçek RGB Studio ile çakışmasın / ona komut gitmesin); psutil kurulu olmalı."""
import os, shutil, socket, subprocess, sys, tempfile, textwrap, threading, time
sys.modules['openrgb'] = None
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r
r.INSTANCE_PORT = 46770


def baska_kopya(yanit):
    """Portu tutan, her isteğe hep aynı yanıtı veren başka bir süreç."""
    p = subprocess.Popen([sys.executable, "-I", "-c", textwrap.dedent(f"""
        import socket
        s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", {r.INSTANCE_PORT})); s.listen(2)
        print("hazır", flush=True)
        while True:
            c, _ = s.accept(); c.recv(32); c.sendall({yanit!r})
            try: c.settimeout(2); c.recv(1)
            except OSError: pass
            c.close()
        """)], stdout=subprocess.PIPE, text=True)
    p.stdout.readline()
    return p


# --- tek kopya: devri bilmeyen eski sürüm (v8, yanıt vermez) -> "eski sürümü kapatayım mı?" sorusu
eski = baska_kopya(b"")
try: assert r.claim_single_instance(lambda: None) == "old"
finally: eski.kill(); eski.wait(5)

# --- "kapanıyorum" deyip kapanmayan (arayüzü çökmüş) kopya zorla kapatılır, yerine geçilir
zombi = baska_kopya(b"replace")
try:
    assert r.claim_single_instance(lambda: None, 0.0, on_replace=lambda: None) == "stuck"
    assert r.kill_other_instances(); zombi.wait(5)
finally: zombi.kill()
gosterilen = []
assert r.claim_single_instance(lambda: gosterilen.append(1), 10.0, on_replace=lambda: None) is True

# --- aynı sürüm ikinci kez açılınca ilki öne gelir, ikincisi kapanır
assert r.claim_single_instance(lambda: None) is False
time.sleep(0.3); assert gosterilen == [1]
c = socket.create_connection(("127.0.0.1", r.INSTANCE_PORT), 1); c.sendall(f"show:{r.APP_VERSION}".encode()); assert c.recv(16) == b"same"; c.close()

# --- iş parçacığı hatası ve donma yeri kaydedilir, temiz kapanışta boş çökme dosyası silinir
r.LOG_DIR = os.path.join(tempfile.mkdtemp(prefix="rgb_surec_"), "log")
beat = {"t": time.time()}
r.enable_crash_diagnostics(lambda: beat["t"])
threading.Thread(target=lambda: 1/0, name="motor").start(); time.sleep(0.3)
def busy():
    beat["t"] = time.time()-30; time.sleep(2.5)
busy()
with open(os.path.join(r.LOG_DIR, next(l for l in sorted(os.listdir(r.LOG_DIR)) if l.startswith("hata_"))), encoding="utf-8") as f: txt = f.read()
assert "ZeroDivisionError" in txt and "iş parçacığı: motor" in txt and "cevap vermiyor" in txt and "in busy" in txt
r.FAN.stop = lambda wait=0: None
p = r._CRASH_FILE["path"]; r.shutdown_process(); assert not os.path.exists(p)
shutil.rmtree(os.path.dirname(r.LOG_DIR), ignore_errors=True)
print("SÜREÇ TESTİ OK")
