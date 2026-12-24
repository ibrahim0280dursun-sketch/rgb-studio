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
        self.ac, self.bantlar, self.kapandi, self.hata, self.hazir, self.canli = a, [], False, None, True, True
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
msg = lambda hedef, bant=e.DUZ, no=1: {"bos": "bos", "hedef": hedef, "bant": bant, "no": no}
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak"))
bekle(lambda: soz == [{"durum": "calisiyor", "hedef": "kulak", "no": 1}]); assert duzey["bos"] == duzey["kulak"] == (.2, False)
duzey["bos"] = (.5, True); bekle(lambda: duzey["kulak"] == (.5, True))          # ses tuşları hedefe aktarılır
k.put(msg("kulak", [1] * 10)); bekle(lambda: SahteAkis.hepsi[0].bantlar == [[1] * 10]); assert len(SahteAkis.hepsi) == 1
SahteAkis.hepsi[0].tampon.takilma = 3; bekle(lambda: {"takilma": 3} in soz)
k.put(msg("hop", no=2)); bekle(lambda: soz[-1] == {"durum": "calisiyor", "hedef": "hop", "no": 2})
assert SahteAkis.hepsi[0].kapandi and SahteAkis.hepsi[1].ac == ("bos", "hop", e.DUZ)
assert duzey == {"bos": (.7, True), "kulak": (.5, True), "hop": (.7, True)}     # yeni hedefin düzeyi eskisine yazılmaz
k.put(None); is_.join(5); assert geri == [("bos", "hop")] and not any("hata" in x for x in soz)
k, soz, geri, duzey, is_ = dongu(); k.put(None); is_.join(5); assert not geri and not soz      # hiç başlamadan kapandı
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak")); bekle(lambda: soz)
SahteAkis.hepsi[0].hata = RuntimeError("Error 0x88890004"); is_.join(5)
assert "çıkarıldı" in soz[-1]["hata"] and geri == [("bos", "kulak")]
assert "çıkarıldı" in e._hata_metni(OSError(None, "Aygıt geçersiz", None, -2004287484))      # aynı hata, ctypes'ın yazışıyla
k, soz, geri, duzey, is_ = dongu(); k.put(msg("yok")); is_.join(5); assert soz[-1]["hata"] and geri == [("bos", "yok")]     # açılışta hata
def dolu(): raise RuntimeError("meşgul")
k, soz, geri, duzey, is_ = dongu(dolu); k.put(msg("kulak")); is_.join(5)
assert soz == [{"hata": "Ekolayzır çalışamadı: meşgul"}] and geri and not SahteAkis.hepsi and duzey["bos"] == (1.0, False)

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
    def _render_buffer(self, n): self.bellek = bytearray(np.full(n * 2, 7, "float32").tobytes()); return [self.bellek]     # 7: yazılmamış bellek
    def _render_release(self, n): self.verilen += n; self.calinan.append(np.frombuffer(self.bellek, "float32")[:n * 2].reshape(-1, 2))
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
import json, subprocess, types
from unittest import mock
gunluk = []; e.write_log = lambda *a: gunluk.append(a)
satirlar = []; e.gunluk = satirlar.append                 # gerçek calisma.log'a yazılmaz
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
    uyku = 0
    def wait(self, timeout=None):
        u, self.uyku = self.uyku, 0; time.sleep(u)            # bilgisayar uyudu: bekleyen de durur
        if not self.bitti.wait(timeout): raise subprocess.TimeoutExpired("x", timeout)
q = e.Ekolayzir(); q._baslat = SahteSurec; olay = []
def degisti(): assert q._kilit.acquire(timeout=1); q._kilit.release(); olay.append(1)       # bizim kilidimiz tutulmadan çağrılır
q.degisti = degisti
q.durdur(); assert q.pid is None and SahteSurec.son is None
q.calistir("bos", "kulak", e.DUZ); assert not q.hazir("kulak") and q.pid == SahteSurec.son.pid
bekle(lambda: SahteSurec.son.gelen == [msg("kulak")])
calisiyor = lambda: SahteSurec.son.soyle({"durum": "calisiyor", "hedef": q._son["hedef"], "no": q._son["no"]})
SahteSurec.son.q.put("bozuk satır\n"); calisiyor()
bekle(lambda: q.hazir("kulak")); bekle(lambda: olay); assert not q.hazir("hop")
n = len(SahteSurec.son.gelen); q.calistir("bos", "kulak", tuple(e.DUZ)); time.sleep(.05); assert len(SahteSurec.son.gelen) == n
q.calistir("bos", "kulak", [1] * 10); assert q.hazir("kulak"); bekle(lambda: len(SahteSurec.son.gelen) == n + 1)     # yalnızca ayar: ses kesilmez
SahteSurec.son.soyle({"takilma": 4}); bekle(lambda: q.takilma == 4)
q.calistir("bos", "hop", e.DUZ); assert not q.hazir("kulak") and not q.hazir("hop"); q.calistir("bos", "kulak", e.DUZ)
ilk = SahteSurec.son; olay.clear(); ilk.ol(); bekle(lambda: olay); assert not q.hazir("kulak") and not q.hata and q.pid is None
q.calistir("bos", "kulak", e.DUZ); assert SahteSurec.son is not ilk and q.takilma == 0
SahteSurec.son.soyle({"hata": "cihaz gitti"}); SahteSurec.son.soyle({"hata": "geri verilemedi"}); SahteSurec.son.ol(); bekle(lambda: q.hata)      # 60 sn içinde ikinci ölüm
assert q.hata == "cihaz gitti" and len(gunluk) == 2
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
q.calistir("bos", "kulak", e.DUZ); calisiyor(); bekle(lambda: q.pid is None)
def acilmaz(): raise OSError("exe yok")
q = e.Ekolayzir(); q._baslat = acilmaz; gunluk.clear(); q.calistir("bos", "kulak", e.DUZ); assert "exe yok" in q.hata and q.pid is None
assert len(gunluk) == 1 and "exe yok" in gunluk[0][0]       # M2

# ---- çalma: boş yer iki sorgu arasında büyürse de yazılmamış bellek çalınmaz ----
import itertools
class Buyuyen(SahteCihaz):
    def __init__(self): super().__init__(); self.sira = itertools.cycle([480, 960])
    def _render_available_frames(self): return next(self.sira)
hop = Buyuyen(); a = e._Akis(SahteCihaz, lambda: hop, e.DUZ)
bekle(lambda: len(hop.calinan) > 5 or a.hata); a.kapat(); assert not a.hata, a.hata
assert not any((x == 7).any() for x in hop.calinan)

# ---- geç gelen eski "calisiyor" yeni isteği hazır saydırmaz ----
def esitle(n): SahteSurec.son.soyle({"takilma": n}); bekle(lambda: q.takilma == n)
def calisti(i): SahteSurec.son.soyle({"durum": "calisiyor", "hedef": SahteSurec.son.gelen[i]["hedef"], "no": SahteSurec.son.gelen[i].get("no")})
q = e.Ekolayzir(); q._baslat = SahteSurec
q.calistir("bos1", "kulak", e.DUZ); q.calistir("bos2", "kulak", e.DUZ); q.calistir("bos2", "kulak", [1] * 10); bekle(lambda: len(SahteSurec.son.gelen) == 3)
calisti(0); esitle(1); assert not q.hazir("kulak")
calisti(1); bekle(lambda: q.hazir("kulak"))              # ayar bu arada değişti: aynı yolun onayı yine geçerli
q.durdur(); q.calistir("bos", "kulak", e.DUZ); q.calistir("bos", "hop", e.DUZ); q.calistir("bos", "kulak", e.DUZ); bekle(lambda: len(SahteSurec.son.gelen) == 3)
calisti(0); esitle(2); assert not q.hazir("kulak")
calisti(2); bekle(lambda: q.hazir("kulak")); q.durdur()

# ---- düzey iki yönde eşitlenir, ses birden yükselmez ----
k, soz, geri, duzey, is_ = dongu(); duzey["kulak"] = (.6, False); k.put(msg("kulak")); bekle(lambda: soz)
duzey["kulak"] = (.1, False); bekle(lambda: duzey["bos"] == (.1, False))        # kulaklığın kendi tekerleği
duzey["bos"] = (.12, False); bekle(lambda: duzey["kulak"] == (.12, False)); k.put(None); is_.join(5)
d2, yazma = {"bos": (.6, False), "kulak": (.6, False)}, []
def kaba(dev, v, sessiz): yazma.append(dev); d2[dev] = (round(v * 20) / 20, sessiz)      # cihaz düzeyi yuvarlar
son = e._duzey_esitle("bos", "kulak", (d2["bos"], d2["kulak"]), d2.get, kaba); assert not yazma
d2["bos"] = (.62, False); son = e._duzey_esitle("bos", "kulak", son, d2.get, kaba); son = e._duzey_esitle("bos", "kulak", son, d2.get, kaba)
assert yazma == ["kulak"] and d2 == {"bos": (.62, False), "kulak": (.6, False)}          # yuvarlama yankılanmaz
d3 = {"bos": (1.0, False), "kulak": (.6, False)}
son = e._duzey_hazirla("bos", "kulak", d3.get, lambda dev, *v: d3.update({dev: v, "kulak": (.1, False)}))     # hazırlanırken hedef kısıldı
e._duzey_esitle("bos", "kulak", son, d3.get, lambda dev, *v: d3.update({dev: v})); assert d3["bos"] == (.1, False)

# ---- takılan yardımcı ----
# nabız iki iş parçacığının da ilerlemesine bağlı; uzun sessizlikte kapalı çalma sağlıklıdır
e.SESSIZLIK = .3
a = e._Akis(SahteCihaz, SahteCihaz, e.DUZ); time.sleep(1.3); assert a.canli and a.hazir; a.kapat()
class Tikali(SahteCihaz):
    def _render_available_frames(self): return 1056 if not self.calinan else 0
class Donuk(SahteCihaz):
    def _capture_available_frames(self): time.sleep(1.5); return 0
e.SESSIZLIK = 30
for m_, c_ in ((SahteCihaz, Tikali), (Donuk, SahteCihaz)):
    a = e._Akis(m_, c_, e.DUZ); bekle(lambda: a.hazir); assert a.canli; bekle(lambda: not a.canli); assert not a.hata; a.kapat()

e.NABIZ = .05
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak")); bekle(lambda: {"nabiz": 1} in soz); assert soz[0]["durum"] == "calisiyor"
SahteAkis.hepsi[0].canli = False; time.sleep(.2); n = len(soz); time.sleep(.3); assert len(soz) == n; k.put(None); is_.join(5)
SahteAkis.hazir = property(lambda self: False, lambda self, v: None)
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak")); time.sleep(.4); assert not soz; k.put(None); is_.join(5); del SahteAkis.hazir      # açılmadan nabız yok

q = e.Ekolayzir(); q._baslat = SahteSurec; olay = []; q.degisti = lambda: olay.append(1); gunluk.clear()
q.calistir("bos", "kulak", e.DUZ); time.sleep(.4); assert q.pid                 # açılışın süresi daha uzun
calisiyor(); bekle(lambda: q.hazir("kulak")); p = SahteSurec.son
for _ in range(10): p.soyle({"nabiz": 1}); time.sleep(.04)
assert q.pid and len(olay) == 1                          # nabız degisti'yi çağırmaz
p.uyku = .6; time.sleep(.65); p.soyle({"nabiz": 1}); time.sleep(.1); assert q.pid        # uyku: tek kaçan nabız
bekle(lambda: q.pid is None); assert p.olduruldu and not q.hazir("kulak"); bekle(lambda: len(olay) == 2 and gunluk); assert "yanıt vermiyor" in gunluk[0][0]
q.calistir("bos", "kulak", e.DUZ); bekle(lambda: q.hata); assert SahteSurec.son.olduruldu and "yanıt vermiyor" in q.hata      # açılışta takılan da biter
q.unut(); q.degisti = lambda: time.sleep(.6); q.calistir("bos", "kulak", e.DUZ); p = SahteSurec.son; calisiyor()      # yavaş degisti: nabızlar boruda bekler
for _ in range(20): p.soyle({"nabiz": 1}); time.sleep(.04)
assert q.hazir("kulak") and not p.olduruldu; q.durdur()
e.NABIZ = 1

# ana süreç gitti, _dongu takıldı: varsayılan yine verilir, geri verme de takılsa süreç biter
cik, verilen = [], []
e._son_care(("bos", "kulak"), lambda *a: verilen.append(a), cik.append, 0); assert verilen == [("bos", "kulak")] and cik == [0]
e._son_care(("bos", "kulak"), lambda *a: (time.sleep(1.2), verilen.append(a)), cik.append, 0); assert len(verilen) == 2 and cik == [0, 0]; cik.pop()      # yavaş ama biten geri verme yarıda kesilmez
e._son_care(("bos", "kulak"), lambda *a: time.sleep(30), cik.append, 0); assert cik == [0, 0]
e._son_care(None, 1 / 1, cik.append, 0); assert cik == [0, 0, 0]
if sys.platform == "win32":
    kod = "import sys,time;sys.path.insert(0,sys.argv[1]);from studio import ekolayzir as e;e._dongu=lambda *a:time.sleep(99);e.yardimci()"
    p = subprocess.Popen([sys.executable, "-B", "-c", kod, e.KLASOR], stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8")
    p.stdin.close()
    try: assert p.wait(15) == 0
    finally: p.kill()

# yardımcı biterken takılma sayısı ve süresi çalışma günlüğüne bir satır yazılır; hiç çalmadıysa yazılmaz
satirlar.clear()
q = e.Ekolayzir(); q._baslat = SahteSurec; q.calistir("bos", "kulak", e.DUZ); q.durdur(); time.sleep(.1); assert not satirlar
def takil(n): SahteSurec.son.soyle({"takilma": n}); bekle(lambda: q.takilma == n)
q.calistir("bos", "kulak", e.DUZ); calisiyor(); bekle(lambda: q.hazir("kulak")); takil(1); takil(2)
q.calistir("bos", "hop", e.DUZ); calisiyor(); bekle(lambda: q.hazir("hop")); takil(1); takil(2)       # yeni yol: yardımcı yeniden sayar
q.durdur(); bekle(lambda: satirlar); assert len(satirlar) == 1 and "4 takılma" in satirlar[0] and "0 dk" in satirlar[0], satirlar
once = []; q.degisti = lambda: once.append(len(satirlar))
satirlar.clear(); q.calistir("bos", "kulak", e.DUZ); calisiyor(); bekle(lambda: q.hazir("kulak")); SahteSurec.son.ol(); bekle(lambda: satirlar)      # ölünce de
assert len(satirlar) == 1 and "0 takılma" in satirlar[0] and once == [0, 0], once      # önce ses geri verilir, sonra günlük: yavaş disk sessizliği uzatmasın

# gerçek süreç, var olmayan cihazla: hiçbir akış açılmaz, varsayılan değişmez; neden geri bildirilir
if sys.platform == "win32":
    q = e.Ekolayzir(); gunluk.clear(); q.calistir("yok-bos", "yok-hedef", e.DUZ); assert q.pid
    bekle(lambda: gunluk, 60); assert q.pid is None and ("WinError" in gunluk[0][0] or "Önceki ekolayzır" in gunluk[0][0]), gunluk      # GetDevice'a kadar geldi; ya da canlı bir yardımcı mutex'i tutuyor
    p = e.Ekolayzir()._baslat(); p.stdin.close(); assert p.wait(60) == 0 and not p.stdout.read()
print("ekolayzır: tampon, yardımcı ve yönetici tamam")

# ---- köprü: sayfanın çağırdığı eq* işleri (cihazlar, varsayılan çıkış ve EQ sahte) ----
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from sahte import kur
r, app, srv = kur("ekolayzir")
import studio.kopru as km, studio.ses_cikis as sc
cihazlar, varsayilan, yazma = {"kulak": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}, ["kulak"], []
class SahteEQ:
    hata, pid, hazirlar, yollanan, acik = "", None, set(), [], False
    def calistir(self, bos, hedef, bant): self.acik = True; self.yollanan.append((bos, hedef, list(bant)))
    def hazir(self, hedef): return self.acik and hedef in self.hazirlar
    def durdur(self): self.acik = False
    def unut(self): self.hata = ""
def yaz(dev, roller=(1, 0, 2)):
    yazma.append(dev)
    if 0 in roller: varsayilan[0] = dev
sc.list_speakers = km.list_speakers = lambda: dict(cihazlar)
sc.default_speaker_id = km.default_speaker_id = lambda: varsayilan[0]
sc.set_default_speaker = km.set_default_speaker = yaz
sc.EQ = km.EQ = q = SahteEQ()
o = r.OUTPUTS; o.get_s, o.on_change, o.kaydet = (lambda: app.s), (lambda: None), app._autosave
app.s.update(audio_auto=False, audio_hidden=[], audio_order=["kulak", "hop", "mon"])
k = r.Kopru(app); ayar = lambda: app.s["eq"]
def diskte():
    with open(r.SETTINGS_FILE, encoding="utf-8") as f: return json.load(f)["eq"]

v = k.eq()                                                            # ilk adımdan önce: tarama yapmadan boş
assert v["hedef"] is None and v["bant"] == [0] * 10 and v["adaylar"] == [] and v["bos"] is None and not v["acik"] and v["hata"] == ""
assert "hata" in k.eq_bant([1] * 10) and "hata" in k.eq_kaydet("Ev") and ayar() == e.eq_temizle({})
o.step(); v = k.eq(); json.dumps(v)
assert v["hedef"] == {"id": "kulak", "ad": "Kulaklık"} and v["bant"] == [0] * 10 and v["bantlar"] == list(e.BANTLAR) and not v["calisiyor"]
assert [x["ad"] for x in v["hazir"]] == list(e.HAZIR) and v["hazir"][1]["bant"] == list(e.HAZIR["Bas"]) and v["benim"] == []
assert k.eq_ac(True) == {"hata": "Önce sesi duyulmayan bir boş çıkış seç."} and not ayar()["acik"] and ayar()["bos"] is None
tum = dict(cihazlar); del cihazlar["hop"], cihazlar["mon"]
assert k.eq_ac(True) == {"hata": "Boş çıkış yok: ekolayzır için sesi duyulmayan ikinci bir ses çıkışı gerekir."} and not ayar()["acik"]
cihazlar.update(tum); app.s["audio_hidden"] = ["mon"]; o.step()
assert k.eq()["adaylar"] == [{"id": "mon", "ad": "Monitör"}, {"id": "hop", "ad": "Hoparlör"}] and not yazma
q.hata, q.hazirlar = "eski hata", {"kulak", "hop", "mon"}
v = k.eq_ac(True)
assert v["acik"] and v["calisiyor"] and v["hata"] == "" and v["bos"] == "mon" and v["hedef"]["id"] == "kulak" and varsayilan[0] == "mon"
assert ayar()["hedef"] == "kulak" and diskte()["acik"] is True

# bant: yalnızca o anki hedefin kaydı; sürüklerken diske yazılmaz, cihazlar taranmaz
ayar()["cihaz"] = {"hop": [2] * 10}
with mock.patch.object(km, "list_speakers", None), mock.patch.object(sc, "list_speakers", None):
    v = k.eq_bant([3] * 10, False)
assert v["bant"] == [3] * 10 and ayar()["cihaz"] == {"hop": [2] * 10, "kulak": [3] * 10} and q.yollanan[-1] == ("mon", "kulak", [3] * 10)
assert "kulak" not in diskte()["cihaz"]
k.eq_bant([4] * 10); assert diskte()["cihaz"]["kulak"] == [4] * 10
for bozuk in ([1], None, "x", [float("nan")] * 10):
    assert "hata" in k.eq_bant(bozuk) and ayar()["cihaz"]["kulak"] == [4] * 10
q.hazirlar = set(); n = len(q.yollanan); k.eq_bant([5] * 10); assert len(q.yollanan) == n; q.hazirlar = {"kulak", "hop", "mon"}      # yardımcı hazır değilse başlatılmaz

# boş çıkış: hedef olamaz, bağlı olmayan olamaz; değişirken eski boş çıkış hedef sanılmaz
for bozuk in ("kulak", "yok", None, ["hop"]):
    assert "hata" in k.eq_bos(bozuk) and ayar()["bos"] == "mon", bozuk
v = k.eq_bos("hop"); assert v["bos"] == "hop" and v["hedef"]["id"] == "kulak" and varsayilan[0] == "hop" and ayar()["hedef"] == "kulak"

def yazamaz(): raise OSError("meşgul")
with mock.patch.object(o, "geri_al", yazamaz):
    assert "meşgul" in k.eq_bos("mon")["hata"] and ayar()["bos"] == "hop"

# kendi ayarları
assert k.eq_kaydet("Bas") == {"hata": "Bu ad hazır ayarlarda var."}
for bozuk in ("", "  ", "x" * 31, None, 5):
    assert "hata" in k.eq_kaydet(bozuk) and ayar()["benim"] == [], bozuk
k.eq_kaydet("Ev"); k.eq_kaydet("İş"); k.eq_bant([1] * 10); v = k.eq_kaydet(" Ev ")
assert v["benim"] == [{"ad": "Ev", "bant": [1] * 10}, {"ad": "İş", "bant": [5] * 10}] == diskte()["benim"]
v = k.eq_kaydet("Gece 2", [7] * 10)                   # sayfa, düğmeye basıldığında ekranda duran bantları yollar
assert v["benim"][-1] == {"ad": "Gece 2", "bant": [7] * 10} and ayar()["cihaz"]["kulak"] == [1] * 10 and v["bant"] == [1] * 10
for bozuk in ([1], "x", [float("nan")] * 10):
    assert k.eq_kaydet("Gece 3", bozuk) == {"hata": "Ekolayzır ayarı geçersiz"} and len(ayar()["benim"]) == 3, bozuk
k.eq_sil("Gece 2")
assert [x["ad"] for x in k.eq_sil("Bas")["hazir"]] == list(e.HAZIR) and len(ayar()["benim"]) == 2
assert [x["ad"] for x in k.eq_sil("Ev")["benim"]] == ["İş"] and r.DEFAULTS["eq"] == {}

# telefon: boş çıkış listede yok, seçili olan hedef; başka çıkış seçilince o hedef olur
ids = lambda d: [(c["id"], c["secili"]) for c in d["cihazlar"]]
app.s["audio_hidden"] = []
with mock.patch.object(km, "ses_duzey", types.SimpleNamespace(durum=lambda: {})):
    assert ids(k.ses_durum()) == [("kulak", True), ("mon", False)]
    assert ids(k.ses_cihaz("mon")) == [("kulak", False), ("mon", True)] and varsayilan[0] == "hop" and ayar()["hedef"] == "mon"
assert k.eq()["bant"] == [0] * 10 and k.eq()["hedef"]["id"] == "mon"

v = k.eq_ac(False); assert not v["acik"] and not v["calisiyor"] and varsayilan[0] == "mon" and ayar()["hedef"] is None and diskte()["acik"] is False
assert "hata" in k.eq_bos("mon") and ayar()["bos"] == "hop"          # kapalıyken de sesin gittiği çıkış boş çıkış olamaz
del cihazlar["mon"]; varsayilan[0] = "kulak"; app.s["audio_hidden"] = ["hop"]
ayar()["bos"] = None; assert k.eq_ac(True)["bos"] == "hop"              # boş çıkış seçilmemiş: gizli aday seçilir
app.s["kapali"] = ["ses"]; assert k.eq_ac(True) == {"hata": km.KAPALI}; app.s["kapali"] = []
# ---- inceleme turu 1 ----
def sifirla(gizli=(), bos="mon", simdiki="kulak", bagli=("kulak", "hop", "mon")):
    cihazlar.clear(); cihazlar.update({i: tum[i] for i in bagli}); varsayilan[0] = simdiki
    app.s.update(audio_hidden=list(gizli), audio_names=dict(tum), eq=e.eq_temizle({"bos": bos}))
    q.acik, q.hata = False, ""; o.step()
def kilitli():                                    # OUTPUTS.kilit şu an tutuluyor mu
    sonuc = []
    def dene():
        al = o.kilit.acquire(blocking=False)
        if al: o.kilit.release()
        sonuc.append(not al)
    t = threading.Thread(target=dene); t.start(); t.join()
    return sonuc[0]

# I1: sesi verecek çıkış yoksa anahtar açık kalmaz
for bagli, gizli, metin in ((("mon",), (), "Boş çıkış yok: ekolayzır için sesi duyulmayan ikinci bir ses çıkışı gerekir."),
                            (("kulak", "hop", "mon"), ("kulak", "hop"), "Sesin verileceği çıkış yok: gizlenen çıkışlardan birini göster ya da başka bir çıkış bağla.")):
    sifirla(gizli, simdiki="mon", bagli=bagli)
    assert k.eq_ac(True) == {"hata": metin} and not ayar()["acik"] and diskte()["acik"] is False, k.eq()

# I2: kaybolan boş çıkış sessiz kalmaz
sifirla(); assert k.eq_ac(True)["hata"] == ""
del cihazlar["mon"]; varsayilan[0] = "kulak"; o.step(); v = k.eq()
assert v["acik"] and v["hata"] == "Boş çıkış bağlı değil: Monitör. Bağlanınca ekolayzır kendiliğinden sürer.", v
app.s["audio_names"] = {}; assert k.eq()["hata"] == "Boş çıkış bağlı değil. Bağlanınca ekolayzır kendiliğinden sürer."
q.hata = "yardımcı öldü"; assert k.eq()["hata"] == "yardımcı öldü"; q.hata = ""
assert k.eq_ac(False)["hata"] == ""

# M2: kayıtlı boş çıkış bağlı değilse (uyuyan monitör) kullanıcının seçimi değiştirilmez
sifirla(("hop",), bagli=("kulak", "hop"))
assert k.eq_ac(True) == {"hata": "Boş çıkış bağlı değil: Monitör. Bağla ya da başka bir boş çıkış seç."}
assert ayar()["bos"] == "mon" and not ayar()["acik"]

# I3 + M1: telefon boş çıkışı seçemez; yazma ile adım aynı kilidin içinde
sifirla(); k.eq_ac(True); n = len(yazma)
try:
    k.ses_cihaz("mon"); assert False, "boş çıkış seçildi"
except ValueError as hata:
    assert "artık bağlı değil" in str(hata) and len(yazma) == n
gorulen, adim = [], o.step
with mock.patch.object(km, "set_default_speaker", lambda i: (gorulen.append(kilitli()), yaz(i))), \
     mock.patch.object(o, "step", lambda *a: (gorulen.append(kilitli()), adim(*a))), \
     mock.patch.object(km, "ses_duzey", types.SimpleNamespace(durum=lambda: {})):
    k.ses_cihaz("hop")
assert gorulen == [True, True], gorulen

# M3: adlar Türkçe büyük / küçük harfe bakmadan aynı sayılır
assert [x["ad"] for x in e.eq_temizle({"benim": [{"ad": a, "bant": [0] * 10} for a in ("Ev", "EV", "BAS", "IŞIK", "ışık")]})["benim"]] == ["Ev", "IŞIK"]
sifirla()
for a in ("bas", "GECE", "düz"):
    assert k.eq_kaydet(a) == {"hata": "Bu ad hazır ayarlarda var."}, a
k.eq_kaydet("Ev"); k.eq_kaydet("İş"); k.eq_kaydet("ev")
assert [x["ad"] for x in k.eq_kaydet("iş")["benim"]] == ["ev", "iş"]

# M4: kendi ayarları kilit içinde değişir
class Izle(dict):
    def __setitem__(self, a, b): gorulen.append(kilitli()); super().__setitem__(a, b)
app.s["eq"], gorulen[:] = Izle(ayar()), []
k.eq_kaydet("Yeni"); k.eq_sil("Yeni"); assert gorulen == [True, True], gorulen

# M5: boş çıkış seçilirken hedef güncel
sifirla(); varsayilan[0] = "hop"                      # Windows'tan seçildi, henüz adım atılmadı
assert k.eq_bos("hop") == {"hata": "Sesin gittiği çıkış boş çıkış olamaz"} and ayar()["bos"] == "mon"

# M6: cihaz okunamayınca iki yol da aynı şeyi söyler
with mock.patch.object(o, "step", lambda *a: 1 / 0):
    assert k.ses_tara() == k.eq_ac(True) and "okunamadı" in k.ses_tara()["hata"]
# ---- köprü denetiminden kalanlar ----
# N1: boş çıkış denetimi de kilidin içinde: boş çıkış denetimle yazma arasında değişemez
sifirla(); k.eq_ac(True); gorulen = []
with mock.patch.object(km, "_bos", lambda s: gorulen.append(kilitli())), mock.patch.object(km, "ses_duzey", types.SimpleNamespace(durum=lambda: {})):
    k.ses_cihaz("hop")
assert gorulen[0] is True, gorulen

# N2: kayıp boş çıkışın yazısı daha önemli hatanın üstünü örtmez
sifirla(); k.eq_ac(True); del cihazlar["mon"]; varsayilan[0] = "kulak"; o.step()
o.view = {**o.view, "hata": "yazılamadı"}; assert k.eq()["hata"] == "yazılamadı", k.eq()["hata"]
q.hata = "yardımcı öldü"; assert k.eq()["hata"] == "yardımcı öldü"; q.hata = ""

# N3: açıkken yalnızca boş çıkış kaldı: neden yazar, anahtar açık kalır
sifirla(); k.eq_ac(True); del cihazlar["kulak"], cihazlar["hop"]; o.step(); v = k.eq()
assert v["acik"] and v["hata"] == "Sesin verileceği çıkış yok: gizlenen çıkışlardan birini göster ya da başka bir çıkış bağla.", v

# T1: sayfanın gösterdiği hedef artık hedef değilse bant hiçbir çıkışa yazılmaz, çalınmaz, saklanmaz; güncel durum döner
sifirla(); k.eq_ac(True); k.eq_bant([3] * 10, True, "kulak"); varsayilan[0] = "hop"; o.step(); k.eq_bant([2] * 10)
assert ayar()["hedef"] == "hop" and ayar()["cihaz"] == {"kulak": [3] * 10, "hop": [2] * 10}
n = len(q.yollanan)
with mock.patch.object(k, "_kaydet", lambda: 1 / 0):
    v = k.eq_bant([9] * 10, True, "kulak")
assert "hata" in v and v["hata"] == "" and v["hedef"]["id"] == "hop" and v["bant"] == [2] * 10 and len(q.yollanan) == n
assert ayar()["cihaz"] == diskte()["cihaz"] == {"kulak": [3] * 10, "hop": [2] * 10}
for bozuk in (5, ["hop"], "", True):
    assert "acik" not in k.eq_bant([9] * 10, True, bozuk) and ayar()["cihaz"]["hop"] == [2] * 10, bozuk
assert k.eq_bant([4] * 10, True, "hop")["bant"] == [4] * 10 and k.eq_bant([5] * 10)["bant"] == [5] * 10 == diskte()["cihaz"]["hop"]
app._quit()
print("ekolayzır: köprü tamam"); sys.stdout.flush()
_os._exit(0)
