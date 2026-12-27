"""Süreç: tek kopya (eski sürüm, takılı kopya, ikinci açılış), çökme / donma kaydı, temiz kapanış.
46770 test portunu kullanır (açık duran gerçek RGB Studio ile çakışmasın / ona komut gitmesin)."""
import os, re, shutil, socket, subprocess, sys, tempfile, textwrap, threading, time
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

# --- süreç işleri (psutil'in yerine): ad, yol, liste, öncelik, kibar ve zorla kapatma, kapıyı dinleyen, işlemci süresi, ağ kartı
from studio import surec as sr
uyuyan = lambda: subprocess.Popen([sys.executable, "-I", "-c", "print(1, flush=True); import time; time.sleep(60)"], stdout=subprocess.PIPE)
p1, p2 = uyuyan(), uyuyan(); p1.stdout.readline(); p2.stdout.readline(); ad = os.path.basename(sys.executable).lower()
try:
    assert sr.exe_adi(p1.pid) == ad and os.path.samefile(sr.yol(p1.pid), sys.executable)
    assert {p1.pid, p2.pid, os.getpid()} <= {p.pid for p in sr.surecler(ad.upper())} and not sr.surecler("yok.exe")
    sr.one_al([p1.pid, 0, 999999]); assert sr._k.GetPriorityClass(int(p1._handle)) == 0x80 != sr._k.GetPriorityClass(int(p2._handle))
    t0 = time.monotonic(); assert sr.kapat([p1.pid], 10, once=p1.kill) == 1 and time.monotonic() - t0 < 5          # kibarca kapanan beklenmez
    assert sr.kapat([p2.pid, 0, 999999], 5) == 1 and p2.wait(1) == 15 and sr.kapat([]) == 0
finally: p1.kill(); p2.kill()
assert sr.dinleyen(r.INSTANCE_PORT) == {os.getpid()} and not sr.dinleyen(1) and sr.yol(999999) == sr.exe_adi(999999) == ""
b0, t0 = sr.islemci_suresi(); time.sleep(.3); b1, t1 = sr.islemci_suresi(); assert 0 <= b1 - b0 <= t1 - t0 and t1 > t0
assert sr.mac("192.0.2.1") == "" and re.fullmatch("|([0-9A-F]{2}:){5}[0-9A-F]{2}", r.mac_adresi())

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
