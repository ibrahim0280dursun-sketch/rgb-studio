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
