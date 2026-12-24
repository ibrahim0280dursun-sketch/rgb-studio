import os as _os, sys
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
import numpy as np
from studio import ekolayzir as e

# ayar doğrulama: dosyadan / köprüden gelen bozuk parça atılır
assert e.bant_temizle([20, -20, 1.4] + [0] * 7) == [12, -12, 1] + [0] * 7
for b in (None, "x", [0] * 9, [0] * 9 + [float("nan")], [0] * 9 + [float("inf")], [0] * 9 + ["a"], [0] * 9 + [True]):
    assert e.bant_temizle(b) is None, b
bos = {"acik": False, "yukselt": False, "bos": None, "hedef": None, "cihaz": {}, "benim": []}
for b in (None, 5, "x", [], {}, {"acik": 1, "bos": 3, "hedef": [], "cihaz": [], "benim": {}}):
    assert e.eq_temizle(b) == bos, b
v = e.eq_temizle({"acik": True, "cihaz": {"a": [1] * 10, "b": [1]}, "benim": [{"ad": "Bas", "bant": [0] * 10}, {"ad": " Ev ", "bant": [2] * 10}, {"ad": "Ev", "bant": [3] * 10}, {"ad": "x" * 31, "bant": [0] * 10}, 7]})
assert e.eq_temizle({"yukselt": True})["yukselt"] is True and e.eq_temizle({"yukselt": 1})["yukselt"] is False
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
    b[i] = 6; assert abs(kazanc(b, f)) < .7, f          # yükseltme kapalı: tepe 0 dB'de kalır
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
# "Sesi yükselt" ve sınırlayıcı
def sinus(genlik, sn=1.0, f=1000):
    return np.repeat((genlik * np.sin(2 * np.pi * f * np.arange(int(48000 * sn)) / 48000))[:, None], 2, 1).astype("float32")
def suz(s, x, bol=480):
    return np.concatenate([s.isle(x[i:i + bol]) for i in range(0, len(x), bol)])
tam, tepe = [12] * 10, lambda y: np.abs(y[len(y) // 2:]).max()
x = sinus(.05)
acik, kapali, duz = (tepe(suz(e.Suzgec(*a), x)) for a in ((tam, True), (tam,), (e.DUZ, True)))
assert abs(20 * np.log10(acik / .05) - e.egri_db(tam, 1000)) < .5 and acik > 4 * duz and kapali < 1.1 * duz, (acik, kapali, duz)
y = suz(e.Suzgec(tam, True), sinus(.8)); g = np.abs(np.fft.rfft(y[24000:, 0]))           # 0.5 sn: kova = 2 Hz
assert y.dtype == "float32" and np.abs(y).max() <= 1 and g[1500] < .03 * g[500], (np.abs(y).max(), g[1500] / g[500])
x = sinus(.9)
assert np.abs(suz(e.Suzgec(e.DUZ, True), x) - x).max() < 1e-4 and np.abs(suz(e.Suzgec(e.DUZ), x) - x).max() < 1e-4       # tepe 1'i aşmıyor: olduğu gibi
s = e.Suzgec(tam, True); suz(s, sinus(.8)); assert s.zarf > 1
y = suz(s, sinus(.05, 3.0)); assert s.zarf < 1 and tepe(y) > 2 * np.abs(y[4800:9600]).max()          # kazanç zamanla geri gelir
x = sinus(.6); x[:, 1] *= .5; x[20000:21000] *= .1
a = suz(e.Suzgec(tam, True), x); s, i, parca = e.Suzgec(tam, True), 0, []
for n in [1, 7, 480, 5000, 137, 9000, 3] * 4:
    if i < len(x): parca.append(s.isle(x[i:i + n])); i += n
assert np.abs(a - np.concatenate(parca)).max() < 1e-4                                   # blok boyu sonucu değiştirmez
assert np.abs(a[:, 1] - .5 * a[:, 0]).max() < 1e-4                                      # iki kanala aynı kazanç
assert np.abs(e.Suzgec(tam, True).isle(np.random.default_rng(2).uniform(-1, 1, (4800, 2)).astype("float32"))).max() <= 1
s = e.Suzgec(tam); s.isle(sinus(.05, .5)); s.ayarla(tam, True); y = s.isle(sinus(.05, .5)); assert tepe(y) > .15        # yalnız seçenek değişir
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
        self.suzgec, self.tampon, self.kazanc = self, e.Tampon(), 1.0; SahteAkis.hepsi.append(self)
    def ayarla(self, b, yukselt): self.bantlar.append((b, yukselt))
    def kapat(self, bekle=True): self.kapandi = True

def dongu(kilitle=lambda: None):
    k, soz, geri, duzey = queue.Queue(), [], [], {"bos": (1.0, False), "kulak": (.2, False), "hop": (.7, True)}
    SahteAkis.hepsi = []
    is_ = threading.Thread(target=e._dongu, daemon=True, args=(k, soz.append, kilitle, SahteAkis, lambda d: duzey[d],
                           lambda d, *v: duzey.update({d: v}), lambda *a: geri.append(a),
                           lambda d: 1 / max(duzey[d][0], .01)))
    is_.start()
    return k, soz, geri, duzey, is_
msg = lambda hedef, bant=e.DUZ, no=1, yukselt=False: {"bos": "bos", "hedef": hedef, "bant": bant, "yukselt": yukselt, "no": no}
k, soz, geri, duzey, is_ = dongu(); k.put(msg("kulak"))
bekle(lambda: soz == [{"durum": "calisiyor", "hedef": "kulak", "no": 1}]); assert duzey["bos"] == duzey["kulak"] == (.2, False)
duzey["bos"] = (.5, True); bekle(lambda: duzey["kulak"] == (.5, True))          # ses tuşları hedefe aktarılır
k.put(msg("kulak", [1] * 10)); bekle(lambda: SahteAkis.hepsi[0].bantlar == [([1] * 10, False)]); assert len(SahteAkis.hepsi) == 1
k.put(msg("kulak", [1] * 10, yukselt=True)); bekle(lambda: SahteAkis.hepsi[0].bantlar[-1] == ([1] * 10, True)); assert len(SahteAkis.hepsi) == 1      # yalnız seçenek: akış yeniden açılmaz
SahteAkis.hepsi[0].tampon.takilma = 3; bekle(lambda: {"takilma": 3} in soz)
k.put(msg("hop", no=2)); bekle(lambda: soz[-1] == {"durum": "calisiyor", "hedef": "hop", "no": 2})
assert SahteAkis.hepsi[0].kapandi and SahteAkis.hepsi[1].ac == ("bos", "hop", e.DUZ, False)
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
q.calistir("bos", "kulak", [1] * 10, True); bekle(lambda: len(SahteSurec.son.gelen) == n + 2); assert SahteSurec.son.gelen[-1]["yukselt"] is True and q.hazir("kulak")
q.calistir("bos", "kulak", [1] * 10, True); time.sleep(.05); assert len(SahteSurec.son.gelen) == n + 2
y_ = e.Ekolayzir(); y_._baslat = SahteSurec; asil_surec = SahteSurec.son
adet = len(gunluk); y_.calistir("bos", "kulak", e.DUZ, True); SahteSurec.son.ol(); bekle(lambda: len(gunluk) > adet); del gunluk[adet:]; y_.calistir("bos", "kulak", e.DUZ, True)
bekle(lambda: SahteSurec.son.gelen); assert SahteSurec.son.gelen[0]["yukselt"] is True; y_.durdur(); SahteSurec.son = asil_surec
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
ak = types.SimpleNamespace(kazanc=1.0); es = lambda son, d, yaz: e._duzey_esitle("bos", "kulak", son, d.get, yaz, ak, lambda _: 1.0)
son = es((d2["bos"], d2["kulak"]), d2, kaba); assert not yazma
d2["bos"] = (.62, False); son = es(son, d2, kaba); son = es(son, d2, kaba)
assert yazma == ["kulak"] and d2 == {"bos": (.62, False), "kulak": (.6, False)}          # yuvarlama yankılanmaz
d3 = {"bos": (1.0, False), "kulak": (.6, False)}
son = e._duzey_hazirla("bos", "kulak", d3.get, lambda dev, *v: d3.update({dev: v, "kulak": (.1, False)}))     # hazırlanırken hedef kısıldı
es(son, d3, lambda dev, *v: d3.update({dev: v})); assert d3["bos"] == (.1, False)

# ---- boş çıkışın kıstığı ses geri eklenir ----
import contextlib
from studio import ses_duzey as sd
def kazanc_oku(db, donanim=0):
    with mock.patch.object(sd, "_nesneler", lambda: contextlib.nullcontext(mock.Mock())), mock.patch.object(sd, "_duzey_nesnesi", lambda *a: None), \
            mock.patch.object(sd, "_oku", lambda v, sira, tur: {8: db, 19: donanim}[sira]):
        return sd.cihaz_kazanci("bos")
assert kazanc_oku(0.0) == 1 and abs(kazanc_oku(-20.0) - 10) < 1e-9 and kazanc_oku(3.0) == 1
for bit in (0, 2, 4): assert abs(kazanc_oku(-20.0, bit) - 10) < 1e-9, bit      # yalnız sessiz / ölçer donanımda: düzey yazılımda
for bit in (1, 3): assert kazanc_oku(-20.0, bit) == 1, bit

def dinlet(*parcalar):
    """_dinle'yi iş parçacığı açmadan, verilen (kazanç, blok) parçalarıyla koşturur."""
    a = e._Akis.__new__(e._Akis); yazilan, sira = [], list(parcalar)
    a._dur, a._acik, a._ilerleme, a._son_ses, a.suzgec = threading.Event(), set(), {}, 0, e.Suzgec(e.DUZ)
    a.tampon, a.kazanc = types.SimpleNamespace(yaz=yazilan.append), sira[0][0]
    class Kayit:
        def __enter__(self): return self
        def __exit__(self, *h): pass
        def _capture_available_frames(self):
            if sira:
                a.kazanc = sira[0][0]; return len(sira[0][1])
            a._dur.set(); return 0
        def record(self, n): return sira.pop(0)[1]
    a._dinle(Kayit)
    return a, yazilan
blok = lambda g: np.full((480, 2), g, "float32")
x = blok(.1); a, y = dinlet((4.0, x), (4.0, x)); assert abs(y[1][-1, 0] - .4) < .005 and y[1].dtype == "float32" and (x == blok(.1)).all()
a, y = dinlet((1000.0, blok(1e-6))); assert a._son_ses and y[0].max() > 9e-4           # çok kısık ses sessizlik sayılmaz
a, y = dinlet((1.0, blok(1e-6))); assert not a._son_ses
a, y = dinlet((1.0, blok(.1)), (4.0, blok(.1)), (4.0, blok(.1)))
z = np.concatenate(y)[:, 0]; assert np.abs(np.diff(z[100:])).max() < .001 and abs(z[479] - .1) < .005 and abs(z[-1] - .4) < .005      # sıçrama yok
a, y = dinlet((8.0, blok(.5))); assert y[0].max() <= 1
giren, asil = [], e.Suzgec.isle
with mock.patch.object(e.Suzgec, "isle", lambda s, x: (giren.append(x), asil(s, x))[1]):
    dinlet((49.0, blok(.1)))
assert np.abs(giren[0]).max() <= 1 and giren[0].dtype == "float32"             # düzey sıçraması zarfa dev tepe göstermez
ses = (.3 * np.sin(2 * np.pi * 440 * np.arange(480) / 48000)).astype("float32")[:, None].repeat(2, 1)
for d in (1, .2, .05):                                   # bos düzeyi d: dinlenen d*x, hedefe giden x
    a, y = dinlet((kazanc_oku(float(20 * np.log10(d))), ses * np.float32(d)))
    duz = e.Suzgec(e.DUZ).isle(ses)
    assert np.abs(y[0] - duz).max() < 1e-5, d

for bozuk in (np.nan, np.inf, -np.inf):                  # tek bozuk örnek sınırlayıcının zarfını kalıcı bozmasın
    kirli = blok(.1); kirli[7, 0] = bozuk
    a, y = dinlet((1.0, kirli), (1.0, blok(.1)), (1.0, blok(.1)))
    z = np.concatenate(y); assert np.isfinite(z).all() and np.isfinite(a.suzgec.zarf) and np.abs(y[-1]).max() > .05, (bozuk, np.abs(z).max())

# sıra: ses hiçbir anda olması gerekenden yüksek çıkmaz
iz = []
class IzAkis(SahteAkis):
    kazanc = property(lambda s: s._k, lambda s, g: (setattr(s, "_k", g), iz.append(("kazanç", g))))
    def __init__(self, *a): self._k = 1.0; self.ac, self.hata, self.hazir, self.canli, self.kapandi = a, None, True, True, False; self.suzgec, self.tampon = self, e.Tampon(); SahteAkis.hepsi.append(self)
    def kapat(self, bekle=True): self.kapandi = True; iz.append(("kapat",) if bekle else ("işaret",))
duzey = {"bos": (.5, False), "kulak": (.2, False), "bos2": (.9, True), "hop": (.7, False)}
def yaz_(d, *v): duzey[d] = v; iz.append(("yaz", d, v[0]))
def oku_kazanc(d): iz.append(("oku", d)); return 1 / duzey[d][0]
def baslat(yaz=yaz_, geri=lambda *a: iz.append(("geri",) + a), akis=IzAkis, oku=duzey.get):
    k = queue.Queue(); SahteAkis.hepsi = []
    is_ = threading.Thread(target=e._dongu, daemon=True, args=(k, lambda m: None, lambda: None, akis, oku, yaz, geri, oku_kazanc)); is_.start()
    return k, is_
msg2 = lambda bos, hedef, no: {"bos": bos, "hedef": hedef, "bant": e.DUZ, "yukselt": False, "no": no}
def bitti(n):
    bekle(lambda: len(iz) >= n); time.sleep(.25); r_ = iz[:]; iz.clear(); return r_
k, is_ = baslat(); k.put(msg2("bos", "kulak", 1))
assert bitti(3) == [("yaz", "bos", .2), ("oku", "bos"), ("kazanç", 5)]                  # sonra: değişiklik yok, kazanç okunmaz
duzey["bos"] = (.4, False); assert bitti(3) == [("oku", "bos"), ("kazanç", 2.5), ("yaz", "kulak", .4)]       # bos yükseldi
duzey["bos"] = (.1, False); assert bitti(3) == [("oku", "bos"), ("yaz", "kulak", .1), ("kazanç", 10)]        # bos kısıldı
duzey["kulak"] = (.19, False); assert bitti(3) == [("yaz", "bos", .19), ("oku", "bos"), ("kazanç", 1 / .19)]        # tekerleğin küçük adımı: kazanç düşürülmez
duzey["kulak"] = (.8, False); assert bitti(4) == [("kazanç", 1.0), ("yaz", "bos", .8), ("oku", "bos"), ("kazanç", 1.25)]      # büyük sıçrama: önce kazanç bırakılır
duzey["kulak"] = (.2, False); assert bitti(3) == [("yaz", "bos", .2), ("oku", "bos"), ("kazanç", 5)]                 # büyük düşüş: bugünkü sıra
duzey["kulak"] = (.8, False); bitti(4)
k.put(msg2("bos", "hop", 2))                            # yalnız hedef: bos'un ilk değeri araya yazılmaz
assert bitti(4) == [("kapat",), ("yaz", "bos", .7), ("oku", "bos"), ("kazanç", 1 / .7)]
k.put(msg2("bos2", "hop", 3))                           # bos değişti: eskisine kendi değeri, yenisinin kazancı
assert bitti(5) == [("kapat",), ("yaz", "bos", .5), ("yaz", "bos2", .7), ("oku", "bos2"), ("kazanç", 1 / .7)]
k.put(None); is_.join(5); assert iz == [("geri", "bos2", "hop"), ("işaret",), ("yaz", "bos2", .9)] and duzey["bos2"] == (.9, True); iz.clear()

def dongu_bir(**kw):                                    # açılır ve hemen kapanır, aynı iş parçacığında
    k = queue.Queue(); k.put(msg2("bos", "kulak", 1)); k.put(None); iz.clear(); duzey.update(bos=(.5, False), kulak=(.2, False))
    arg = dict(akis=IzAkis, oku=duzey.get, yaz=yaz_, geri=lambda *a: iz.append(("geri",))); arg.update(kw)
    e._dongu(k, lambda m: None, lambda: None, arg["akis"], arg["oku"], arg["yaz"], arg["geri"], oku_kazanc)
def cikmis(d, *v):
    if v == (.5, False): raise OSError("çıkarıldı")
    yaz_(d, *v)
dongu_bir(yaz=cikmis); assert iz[-1] == ("işaret",)                    # OSError yutulur
def bozuk_geri(*a): raise RuntimeError("geri olmadı")
try: dongu_bir(geri=bozuk_geri); assert False
except RuntimeError as h: assert str(h) == "geri olmadı" and duzey["bos"] == (.5, False)
def acilmadi(*a): raise RuntimeError("cihaz yok")
dongu_bir(akis=acilmadi); assert iz[-2:] == [("geri",), ("yaz", "bos", .5)]
def okunmadi(d): raise OSError("yok")
dongu_bir(oku=okunmadi); assert iz == [("geri",)]
# boş çıkış yükselince hedefe yazmadan önce kuyruktaki yükseltilmiş ses (tampon + çalıcı + geçiş bloğu) çalınır
an = {}
class AnAkis:
    kazanc = property(lambda s: 10.0, lambda s, g: an.update(kazanc=time.perf_counter()))
e._duzey_esitle("bos", "kulak", ((.1, False), (.1, False)), {"bos": (.5, False), "kulak": (.1, False)}.get, lambda d, *v: an.update(yaz=time.perf_counter()), AnAkis(), lambda d: 2.0)
assert an["yaz"] - an["kazanc"] >= .149, an
t0 = time.perf_counter(); an.clear()                    # kazanç aynı (yalnız sessiz değişti): beklemeden yazılır
e._duzey_esitle("bos", "kulak", ((.5, False), (.5, False)), {"bos": (.5, True), "kulak": (.5, False)}.get, lambda d, *v: an.update(yaz=time.perf_counter()), AnAkis(), lambda d: 10.0)
assert an["yaz"] - t0 < .05, an

# kapanışta akışın bitmesi beklenmez: _son_care / ana süreç süreci bitirmeden boş çıkışın düzeyi yazılır
class Takilan(IzAkis):
    def kapat(self, bekle=True):
        if bekle: time.sleep(4)
t0 = time.perf_counter(); dongu_bir(akis=Takilan); assert time.perf_counter() - t0 < 1 and iz[-1] == ("yaz", "bos", .5), iz
a = e._Akis(SahteCihaz, SahteCihaz, e.DUZ); a._isler = [mock.Mock()]; a.kapat(False); assert a._dur.is_set() and not a._isler[0].join.called
print("ekolayzır: kısma geri ekleme tamam")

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
    def calistir(self, bos, hedef, bant, yukselt=False): self.acik, self.yukselt = True, yukselt; self.yollanan.append((bos, hedef, list(bant)))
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
assert k.eq()["adaylar"] == [{"id": "mon", "ad": "Monitör"}] and not yazma     # kullanılmayan (gizli) çıkış varken dinlenebilecek olan önerilmez
secilebilir = lambda: [c["id"] for c in k.eq()["adaylar"]]
ayar()["bos"] = "hop"; assert secilebilir() == ["mon", "hop"]                  # kayıtlı boş çıkış görünür olsa da listede; gizli başta
ayar()["bos"] = "kulak"; assert secilebilir() == ["mon"]                        # hedef hiçbir zaman aday değil
ayar()["bos"] = None
for gizli in ([], ["kulak"], ["yok"]):                                          # hedef dışında etkin gizli yoksa hepsi
    app.s["audio_hidden"] = gizli; assert secilebilir() == ["hop", "mon"], gizli
app.s["audio_hidden"] = ["mon"]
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

# "Sesi yükselt": yazılır, kaydedilir, çalışan yardımcıya yollanır; telefona açık değil
assert k.eq()["yukselt"] is False and q.yukselt is False
n = len(q.yollanan); v = k.eq_yukselt(True)
assert v["yukselt"] is True and diskte()["yukselt"] is True and len(q.yollanan) == n + 1 and q.yukselt is True and q.yollanan[-1] == ("mon", "kulak", [5] * 10)
k.eq_bant([5] * 10); assert q.yukselt is True
o.step(); assert q.yukselt is True
q.hazirlar = set(); n = len(q.yollanan); assert k.eq_yukselt(False)["yukselt"] is False and len(q.yollanan) == n and diskte()["yukselt"] is False; q.hazirlar = {"kulak", "hop", "mon"}
from studio import telefon
assert "eq_yukselt" not in telefon.IZINLI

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
