import os as _os, sys
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
import numpy as np
from studio import ekolayzir as e

# ayar doğrulama: dosyadan / köprüden gelen bozuk parça atılır
assert e.bant_temizle([20, -20, 1.4] + [0] * 7) == [12, -12, 1] + [0] * 7
for b in (None, "x", [0] * 9, [0] * 9 + [float("nan")], [0] * 9 + [float("inf")], [0] * 9 + ["a"], [0] * 9 + [True]):
    assert e.bant_temizle(b) is None, b
bos = {"acik": False, "bos": None, "hedef": None, "cihaz": {}, "benim": []}
for b in (None, 5, "x", [], {}, {"acik": 1, "bos": 3, "hedef": [], "cihaz": [], "benim": {}}):
    assert e.eq_temizle(b) == bos, b
v = e.eq_temizle({"acik": True, "cihaz": {"a": [1] * 10, "b": [1]}, "benim": [{"ad": "Bas", "bant": [0] * 10}, {"ad": " Ev ", "bant": [2] * 10}, {"ad": "Ev", "bant": [3] * 10}, {"ad": "x" * 31, "bant": [0] * 10}, 7]})
assert v["cihaz"] == {"a": [1] * 10} and v["benim"] == [{"ad": "Ev", "bant": [2] * 10}] and v["acik"] is True
v = e.eq_temizle({"bos": "{bos}", "hedef": "{hedef}"}); assert v["bos"] == "{bos}" and v["hedef"] == "{hedef}"

# süzgeç
def kazanc(bant, f, bol=480):          # sinüsün süzgeçten sonraki dB farkı
    t = np.arange(48000) / 48000; x = np.repeat((.1 * np.sin(2 * np.pi * f * t))[:, None], 2, 1).astype("float32")
    s = e.Suzgec(bant); y = np.concatenate([s.isle(x[i:i + bol]) for i in range(0, 48000, bol)])
    return 20 * np.log10(np.std(y[24000:]) / np.std(x[24000:]))
assert abs(kazanc(e.DUZ, 1000)) < .05
for i, f in enumerate(e.BANTLAR):
    b = list(e.DUZ); b[i] = -6
    assert abs(kazanc(b, f) + 6) < .7, f
    b[i] = 6; assert abs(kazanc(b, f)) < .7, f          # ön kısma: tepe 0 dB'de kalır
assert abs(kazanc(e.HAZIR["Bas"], 1000, 137) - kazanc(e.HAZIR["Bas"], 1000)) < .05      # blok boyu sonucu değiştirmez
s = e.Suzgec(e.DUZ); y = s.isle(np.full((480, 2), .5, "float32")); assert abs(y[0, 0] - .5) < .01      # süzgeç gecikme eklemez
# ayar değişince tık yok: değişen blok eski ayarın çıkışından başlar, yenisinin çıkışında biter (1 kHz; DC'de bantların etkisi yok)
x = np.repeat((.1 * np.sin(2 * np.pi * 1000 * np.arange(4800) / 48000 + 1))[:, None], 2, 1).astype("float32")
b1k = list(e.DUZ); b1k[e.BANTLAR.index(1000)] = -12
s, ref_eski, ref_yeni = e.Suzgec(e.DUZ), e.Suzgec(e.DUZ), e.Suzgec(b1k)
for r in (s, ref_eski, ref_yeni):
    r.isle(x[:4320])
s.ayarla(b1k)
y, eski, yeni = (r.isle(x[4320:]) for r in (s, ref_eski, ref_yeni))
assert np.abs(eski[[0, -1]] - yeni[[0, -1]]).min() > .03         # iki ayar belirgin farklı
assert np.abs(y[0] - eski[0]).max() < .001 and np.abs(y[-1] - yeni[-1]).max() < .001 and y.dtype == "float32"
assert np.abs(e.Suzgec([12] * 10).isle(np.random.default_rng(1).uniform(-1, 1, (4800, 2)).astype("float32"))).max() <= 1
print("ekolayzır: ayar doğrulama ve süzgeç tamam")

# ---- tampon ----
import queue, threading, time
def bekle(kosul, sn=5):
    son = time.monotonic() + sn
    while not kosul():
        assert time.monotonic() < son, "zaman aşımı"
        time.sleep(.005)

t = e.Tampon(960); b = np.ones((480, 2), "float32"); sifir = np.zeros((480, 2), "float32")
assert not t.oku(480).any() and t.takilma == 0           # ses başlamadan önceki sessizlik takılma sayılmaz
t.yaz(b); t.yaz(b); t.oku(480); t.oku(480); assert not t.oku(480).any() and t.takilma == 1
t.yaz(b); assert not t.oku(480).any() and t.takilma == 1 and t.dolu == 480      # takılınca önce tampon yeniden dolar
t.yaz(b); y = t.oku(1200); assert not y.any()            # istenenden az var: başlamaz
y = t.oku(480); assert y.all() and y.dtype == "float32"; y = t.oku(700); assert y[:480].all() and not y[480:].any() and t.takilma == 2
for ppm in (-300, 300):                                   # iki cihazın saat farkı: 10 dakika
    t, borc = e.Tampon(960), 0.0; t.yaz(b); t.yaz(b)
    for _ in range(60000):
        borc += 480 * (1 + ppm / 1e6); n = int(borc); borc -= n
        t.yaz(np.ones((n, 2), "float32")); t.oku(480)
        assert 240 < t.dolu < 2400
    assert t.takilma == 0
t = e.Tampon(960)
for _ in range(20): t.yaz(b)                              # okunmuyor: gecikme birikmez
assert t.dolu <= 3 * 960
t.yaz(sifir); fazla = t.dolu; t.oku(480); t.yaz(sifir); assert t.dolu <= fazla
t = e.Tampon(960); t.yaz(b); t.yaz(sifir); assert t.dolu == 1440                # sessizlik tamponu hedefe getirir, sesi atmaz
assert t.oku(480).all(); t.oku(480); t.oku(480); t.oku(480); assert t.takilma == 0      # sessizlikte boşalma duyulmaz, sayılmaz
r = (.5 * np.sin(2 * np.pi * 440 * np.arange(48000) / 48000)).astype("float32")[:, None].repeat(2, 1)
t = e.Tampon(960); cikan = []
for i in range(0, 48000, 480):
    t.yaz(r[i:i + 480]); cikan.append(t.oku(480))
assert np.abs(np.diff(np.concatenate(cikan)[960:, 0])).max() < .04              # yeniden örnekleme sıçrama yapmaz (sinüsün en dik yeri .029)

# ---- yardımcı: sahte akışla döngü ----
yazilan = []
e._duzey_hazirla("bos", "kulak", {"kulak": (.2, False), "bos": (1.0, False)}.get, lambda *a: yazilan.append(a))
assert yazilan == [("bos", .2, False)]

class SahteAkis:
    hepsi = []
    def __init__(self, *a):
        self.ac, self.bantlar, self.kapandi, self.hata, self.hazir = a, [], False, None, True
        self.suzgec, self.tampon = self, e.Tampon(); SahteAkis.hepsi.append(self)
    def ayarla(self, b): self.bantlar.append(b)
    def kapat(self): self.kapandi = True

def dongu(kilitle=lambda: None):
    k, soz, geri, duzey = queue.Queue(), [], [], {"bos": (1.0, False), "kulak": (.2, False), "hop": (.7, True)}
    SahteAkis.hepsi = []
    is_ = threading.Thread(target=e._dongu, daemon=True, args=(k, soz.append, kilitle, SahteAkis, lambda d: duzey[d],
                           lambda d, *v: duzey.update({d: v}), lambda *a: geri.append(a)))
    is_.start()
    return k, soz, geri, duzey, is_
msg = lambda hedef, bant=e.DUZ: {"bos": "bos", "hedef": hedef, "bant": bant}
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak"))
bekle(lambda: soz == [{"durum": "calisiyor", "hedef": "kulak"}]); assert duzey["bos"] == duzey["kulak"] == (.2, False)
duzey["bos"] = (.5, True); bekle(lambda: duzey["kulak"] == (.5, True))          # ses tuşları hedefe aktarılır
k.put(msg("kulak", [1] * 10)); bekle(lambda: SahteAkis.hepsi[0].bantlar == [[1] * 10]); assert len(SahteAkis.hepsi) == 1
SahteAkis.hepsi[0].tampon.takilma = 3; bekle(lambda: {"takilma": 3} in soz)
k.put(msg("hop")); bekle(lambda: soz[-1] == {"durum": "calisiyor", "hedef": "hop"})
assert SahteAkis.hepsi[0].kapandi and SahteAkis.hepsi[1].ac == ("bos", "hop", e.DUZ)
assert duzey == {"bos": (.7, True), "kulak": (.5, True), "hop": (.7, True)}     # yeni hedefin düzeyi eskisine yazılmaz
k.put(None); is_.join(5); assert geri == [("bos", "hop")] and not any("hata" in x for x in soz)
k, soz, geri, duzey, is_ = dongu(); k.put(None); is_.join(5); assert not geri and not soz      # hiç başlamadan kapandı
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak")); bekle(lambda: soz)
SahteAkis.hepsi[0].hata = RuntimeError("Error 0x88890004"); is_.join(5)
assert "çıkarıldı" in soz[-1]["hata"] and geri == [("bos", "kulak")]
k, soz, geri, duzey, is_ = dongu(); k.put(msg("yok")); is_.join(5); assert soz[-1]["hata"] and geri == [("bos", "yok")]     # açılışta hata
def dolu(): raise RuntimeError("meşgul")
k, soz, geri, duzey, is_ = dongu(dolu); k.put(msg("kulak")); is_.join(5)
assert soz == [{"hata": "meşgul"}] and geri and not SahteAkis.hepsi and duzey["bos"] == (1.0, False)

# ---- akış: sahte dinleme ve çalma cihazı ----
class SahteCihaz:
    buffersize = 1056
    def __init__(self): self.acilis, self.acik, self.calinan, self.paket, self.bozuk = 0, False, [], queue.Queue(), False
    def __enter__(self): self.acilis += 1; self.acik = True; self.t, self.verilen = time.monotonic(), 0; return self
    def __exit__(self, *a): self.acik = False
    def _capture_available_frames(self): return 0 if self.paket.empty() else 480
    def record(self, n): return self.paket.get_nowait()
    def _render_available_frames(self):
        if self.bozuk: raise RuntimeError("koptu")
        return max(0, min(1056, int((time.monotonic() - self.t) * 100) * 480 + 1056 - self.verilen))
    def play(self, x): self.verilen += len(x); self.calinan.append(x)
e.SESSIZLIK = .3
mik, hop = SahteCihaz(), SahteCihaz(); a = e._Akis(lambda: mik, lambda: hop, e.DUZ)
bekle(lambda: a.hazir); assert hop.acik and len(hop.calinan[0]) == 1056
bekle(lambda: not hop.acik); assert mik.acik and a.tampon.takilma == 0          # uzun sessizlik: yalnızca çalma kapanır
for _ in range(20): mik.paket.put(b * .5); time.sleep(.01)
bekle(lambda: hop.acilis == 2 and any(x.any() for x in hop.calinan))            # ses gelince açılır
hop.bozuk = True; bekle(lambda: a.hata); assert str(a.hata) == "koptu"
a.kapat(); assert not mik.acik and not hop.acik
def yok(): raise RuntimeError("cihaz yok")
a = e._Akis(yok, SahteCihaz, e.DUZ); bekle(lambda: a.hata); assert not a.hazir; a.kapat()
class C: id = "{0.0.0.00000000}.{ABC}"
assert e._bul([C], "{0.0.0.00000000}.{abc}") is C
try: e._bul([C], "x"); assert False
except RuntimeError: pass

# ---- yönetici: SahteSurec yollanan satırları tutar ----
import json, subprocess
gunluk = []; e.write_log = lambda *a: gunluk.append(a)
class SahteSurec:
    son, takili = None, False
    def __init__(self):
        SahteSurec.son = self; self.gelen, self.q, self.bitti, self.olduruldu = [], queue.Queue(), threading.Event(), False
        self.stdin = self; self.stdout = iter(self.q.get, None); self.pid = id(self)
    def write(self, x):
        if self.takili: self.bitti.wait(); raise OSError("kapandı")
        self.gelen.append(json.loads(x))
    def flush(self): pass
    def close(self): self.ol()
    def soyle(self, m): self.q.put(json.dumps(m) + "\n")
    def ol(self): self.bitti.set(); self.q.put(None)
    def kill(self): self.olduruldu = True; self.ol()
    def wait(self, timeout=None):
        if not self.bitti.wait(timeout): raise subprocess.TimeoutExpired("x", timeout)
q = e.Ekolayzir(); q._baslat = SahteSurec; olay = []
def degisti(): assert q._kilit.acquire(timeout=1); q._kilit.release(); olay.append(1)       # bizim kilidimiz tutulmadan çağrılır
q.degisti = degisti
q.durdur(); assert q.pid is None and SahteSurec.son is None
q.calistir("bos", "kulak", e.DUZ); assert not q.hazir("kulak") and q.pid == SahteSurec.son.pid
bekle(lambda: SahteSurec.son.gelen == [msg("kulak")])
SahteSurec.son.q.put("bozuk satır\n"); SahteSurec.son.soyle({"durum": "calisiyor", "hedef": "kulak"})
bekle(lambda: q.hazir("kulak")); bekle(lambda: olay); assert not q.hazir("hop")
n = len(SahteSurec.son.gelen); q.calistir("bos", "kulak", tuple(e.DUZ)); time.sleep(.05); assert len(SahteSurec.son.gelen) == n
q.calistir("bos", "kulak", [1] * 10); assert q.hazir("kulak"); bekle(lambda: len(SahteSurec.son.gelen) == n + 1)     # yalnızca ayar: ses kesilmez
SahteSurec.son.soyle({"takilma": 4}); bekle(lambda: q.takilma == 4)
q.calistir("bos", "hop", e.DUZ); assert not q.hazir("kulak") and not q.hazir("hop"); q.calistir("bos", "kulak", e.DUZ)
ilk = SahteSurec.son; olay.clear(); ilk.ol(); bekle(lambda: olay); assert not q.hazir("kulak") and not q.hata and q.pid is None
q.calistir("bos", "kulak", e.DUZ); assert SahteSurec.son is not ilk and q.takilma == 0
SahteSurec.son.soyle({"hata": "cihaz gitti"}); SahteSurec.son.ol(); bekle(lambda: q.hata)      # 60 sn içinde ikinci ölüm
assert "cihaz gitti" in q.hata and len(gunluk) == 2
son = SahteSurec.son; q.calistir("bos", "kulak", e.DUZ); assert SahteSurec.son is son       # hata silinmeden yeniden başlamaz
q.durdur(); assert q.pid is None and not q.hazir("kulak") and q.hata
q.unut(); assert not q.hata; q.calistir("bos", "kulak", e.DUZ); SahteSurec.son.ol(); bekle(lambda: q.pid is None); assert not q.hata
q.unut(); olay.clear(); q.calistir("bos", "kulak", e.DUZ); q.durdur(); time.sleep(.05)
assert not olay and not q.hata and not SahteSurec.son.olduruldu                            # beklenen kapanış ölüm sayılmaz
SahteSurec.takili = True; t0 = time.monotonic()                                            # takılan yardımcı çağıranı bekletmez
for i in range(500): q.calistir("bos", "kulak", [i % 12] * 10)
assert time.monotonic() - t0 < 1; q.durdur(.1); assert SahteSurec.son.olduruldu and q.pid is None
SahteSurec.takili = False
q.degisti = lambda: q.durdur() if q.hazir("kulak") else 1 / 0                              # okuyan iş parçacığından durdurma; hatası yutulur
q.calistir("bos", "kulak", e.DUZ); SahteSurec.son.soyle({"durum": "calisiyor", "hedef": "kulak"}); bekle(lambda: q.pid is None)
def acilmaz(): raise OSError("exe yok")
q = e.Ekolayzir(); q._baslat = acilmaz; q.calistir("bos", "kulak", e.DUZ); assert "exe yok" in q.hata and q.pid is None

# gerçek süreç, var olmayan cihazla: hiçbir akış açılmaz, varsayılan değişmez; neden geri bildirilir
if sys.platform == "win32":
    q = e.Ekolayzir(); gunluk.clear(); q.calistir("yok-bos", "yok-hedef", e.DUZ); assert q.pid
    bekle(lambda: gunluk, 60); assert q.pid is None and "WinError" in gunluk[0][0], gunluk      # GetDevice'a kadar geldi: soundcard ve COM yüklendi
    p = e.Ekolayzir()._baslat(); p.stdin.close(); assert p.wait(60) == 0 and not p.stdout.read()
print("ekolayzır: tampon, yardımcı ve yönetici tamam")
