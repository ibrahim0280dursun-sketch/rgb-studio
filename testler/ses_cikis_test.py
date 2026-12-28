import os as _os, sys
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r

p = r.pick_speaker
act = {"kulak": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}
assert p(["kulak", "hop", "mon"], [], act) == "kulak"          # kulaklık açık: en üstteki
assert p(["kulak", "hop", "mon"], [], act, {"kulak"}) == "hop"           # kapalı: sıradaki
assert p(["kulak", "hop", "mon"], ["hop"], act, {"kulak"}) == "mon"      # gizlenen atlanır
assert p(["usb", "hop"], [], act) == "hop"                                    # takılı olmayan atlanır
assert p(["kulak"], [], act, {"kulak"}) is None                          # geçilecek cihaz yok

# adım: kullanılabilir cihazlar değişince geçer, kullanıcının elle seçtiğine dokunmaz
calls, changes = [], []
state = {"cur": "hop"}
r.list_speakers = lambda: dict(act)
r.default_speaker_id = lambda: state["cur"]
r.set_default_speaker = lambda i: (calls.append(i), state.update(cur=i))
r.HEADSETS = {"Kulaklık": ("", False), "Nova 3P": ("", True)}
s = {"audio_auto": True, "audio_order": ["kulak", "hop", "mon"], "audio_hidden": [], "audio_mic": False}
o = r.OutputSwitch()
o.get_s, o.on_change = (lambda: s), (lambda: changes.append(1))
r.AUDIO.rebind = False
o.step()
assert calls == [] and o.view["off"] == {"kulak"}      # kulaklığın durumu bilinmiyor, ses onda değil: kapalı say
o.heads = {"Kulaklık": True}; o.step()
assert calls == ["kulak"] and r.AUDIO.rebind and o.view["cur"] == "kulak"
state["cur"] = "mon"; o.step()                          # elle monitöre geçildi, cihazlar aynı
assert calls == ["kulak"] and o.view["cur"] == "mon"
o.heads = {"Kulaklık": False}; o.step()
assert calls == ["kulak", "hop"]
s["audio_hidden"] = ["hop"]; o.step(forced=True)        # arayüzden gizlendi
assert calls == ["kulak", "hop", "mon"]
s["audio_hidden"] = []; s["kapali"] = ["ses"]; o.step(forced=True)      # özellik kapalı: ayar açık olsa da geçmez
assert calls == ["kulak", "hop", "mon"] and s["audio_auto"]
s["kapali"] = []
s["audio_auto"] = False; o.heads = {"Kulaklık": True}; o.step()
assert calls == ["kulak", "hop", "mon"] and len(changes) >= 4

# --- ses girişi: otomatik geçişte aynı aygıtın mikrofonu da girişe geçer, ses o aygıttan ayrılınca önceki döner
mics, giris, kayitlar = {"mk": "Mikrofon (Kulaklık)", "web": "Mikrofon (Webcam)", "hat": "Hat girişi"}, ["web"], []
r.list_mics, r.default_mic_id = lambda: dict(mics), lambda: giris[0]
r.set_default_mic = lambda i: giris.__setitem__(0, i)
r.mic_of = lambda cikis, m: {"kulak": "mk", "mon": "mm"}.get(cikis) if {"kulak": "mk", "mon": "mm"}.get(cikis) in m else None
s = {"audio_auto": True, "audio_order": ["kulak", "hop", "mon"], "audio_hidden": []}
def yeni_o():
    o = r.OutputSwitch(); o.get_s, o.on_change, o.kaydet = (lambda: s), (lambda: None), (lambda: kayitlar.append(s["audio_mic_once"])); return o
def kulaklik(acik): o.heads = {} if acik is None else {"Kulaklık": acik}; o.step()
state["cur"] = "hop"; o = yeni_o(); kulaklik(False); assert giris == ["web"] and not kayitlar
kulaklik(True); assert giris == ["mk"] and s["audio_mic_once"] == {"mic": "mk", "once": "web"} == kayitlar[-1]
kulaklik(False); assert giris == ["web"] and s["audio_mic_once"] is None and state["cur"] == "hop"
kulaklik(True); giris[0] = "hat"; o.step(); kulaklik(False); assert giris == ["hat"]      # giriş arada elle değişti: dokunulmaz
giris[0] = "web"; kulaklik(True); o = yeni_o(); kulaklik(None); assert giris == ["mk"]     # program kulaklık açıkken yeniden başladı
kulaklik(False); assert giris == ["web"]
kulaklik(True); state["cur"] = "hop"; o.step(); assert giris == ["mk"]                     # çıkış elle seçildi: giriş kalır
kulaklik(False); assert giris == ["web"]
state["cur"] = "kulak"; o.step(); assert giris == ["web"]                                  # kulaklık elle seçildi: giriş değişmez
state["cur"] = "hop"; o.step(); kulaklik(True); del act["kulak"], mics["mk"]; giris[0] = "hat"; o.step()
assert giris == ["web"] and state["cur"] == "hop"                                          # çıkarıldı: Windows'un seçtiği yerine önceki
act["kulak"], mics["mk"] = "Kulaklık", "Mikrofon (Kulaklık)"; o.step(); assert giris == ["mk"]
mics["mm"] = "Mikrofon (Monitör)"; s["audio_hidden"] = ["hop"]; kulaklik(False); assert giris == ["mm"] and s["audio_mic_once"] == {"mic": "mm", "once": "web"}
s["audio_hidden"] = []; del mics["web"]; o.step(forced=True); assert giris == ["mm"] and s["audio_mic_once"] is None      # önceki giriş artık yok: olduğu gibi kalır
mics["web"], giris[0] = "Mikrofon (Webcam)", "web"; kulaklik(True); assert giris == ["mk"]
s["audio_mic"] = False; o.step(); assert giris == ["web"] and s["audio_mic_once"] is None                                  # mikrofon takılı değil: ayar kapatılınca önceki giriş döner
s["audio_mic"] = True; o.step(); assert giris == ["mk"] and s["audio_mic_once"] == {"mic": "mk", "once": "web"}             # açılınca kulaklığı kapatıp açmadan geçer
s["audio_mic"] = False; o.step(); kulaklik(False); assert giris == ["web"]
giris[0] = "web"; kulaklik(True); assert giris == ["web"] and state["cur"] == "kulak"
# ikinci kulaklık (Nova 3P): ilk görüldüğünde sıranın başına; iki alıcı da takılıyken durumları ayrı izlenir
act["3p"] = "Kulaklıklar (Nova 3P)"; r.HEADSETS = {"Kulaklık (": ("", False), "Nova 3P": ("", True)}; act["kulak"] = "Kulaklık (4)"
o.heads = {"Kulaklık (": True, "Nova 3P": False}; o.step(); assert state["cur"] == "kulak" and o.view["off"] == {"3p"}
o._durum("Nova 3P", True); assert o.kick.is_set(); o.step(); assert state["cur"] == "3p"
o._durum("Nova 3P", False); o.step(); assert state["cur"] == "kulak"
sira = {"audio_order": ["kulak", "hop"]}; r.audio_rows(sira, o.view); assert sira["audio_order"] == ["3p", "kulak", "hop", "mon"]
del act["3p"]; act["kulak"] = "Kulaklık"; r.HEADSETS = {"Kulaklık": ("", False)}

# --- kulaklığın pili: durum sorgusunun cevabı (ilk bayt rapor numarası)
N4, N3 = "Arctis Nova 4", "Arctis Nova 3P"
rapor = lambda *b: bytes((0, 0xb0, *b)).ljust(65, b"\0")
assert [r.pil_coz(N4, rapor(3, k, 3)) for k in range(5)] == [(0, False), (25, False), (50, False), (75, False), (100, False)]      # kademe
assert r.pil_coz(N4, rapor(3, 1, 1)) == (25, True) and r.pil_coz(N3, rapor(3, 0, 27, 0)) == (27, False) and r.pil_coz(N3, rapor(3, 0, 64, 1)) == (64, True)
assert r.pil_coz(N4, rapor(2, 4, 0)) is None is r.pil_coz(N3, rapor(2, 0, 64))      # gerçek Nova 4 alıcısı kapalıyken de son değeri (4) veriyor
assert r.pil_coz(N4, rapor(3, 9)) is None is r.pil_coz(N3, rapor(3, 0, 255)) and r.pil_coz(N4, b"\0\xb9\x03\x04".ljust(65, b"\0")) is None      # anlamsız değer, başka rapor
act["n4"] = "Kulaklıklar (2- Arctis Nova 4)"; _heads, r.HEADSETS = r.HEADSETS, {N4: ("", False)}
s = {"audio_auto": False, "pil_uyari": 25}; uyari, kayitlar[:] = [], []; saat = [1000.0]; _time, r.time = r.time, type("T", (), {"monotonic": staticmethod(lambda: saat[0])})
def pil_o():
    o = r.OutputSwitch(); o.get_s, o.on_change, o.kaydet, o.pil_az = (lambda: s), (lambda: degisen.append(1)), (lambda: kayitlar.append(list(s["pil_uyarildi"]))), (lambda: uyari.append(1)); return o
def pil(yuzde, sarj=False): o._durum(N4, True); o.pil[N4] = (yuzde, sarj, saat[0]); o.step(); return len(uyari)
degisen = []; o = pil_o(); o.step(); assert o.piller() == [] and o.pil_yazi(act["n4"]) == ""       # alıcı yok
assert pil(75) == 0 and o.pil_yazi(act["n4"]) == "%75" and o.pil_yazi("Hoparlör") == "" and o.view["pil"][0]["yuzde"] == 75
n = len(degisen); saat[0] += r.PIL_ESKI + 1; o.step(); assert o.piller() == [{"ad": N4, "yuzde": None, "sarj": False, "yazi": "Okunuyor…"}] and len(degisen) == n + 1      # alıcı susarsa eski değer kalkar
pil(75); o._durum(N4, False); o.step(); assert o.piller()[0]["yazi"] == "Kapalı" and o.pil_yazi(act["n4"]) == ""      # kapandı: değer hemen kalkar
o._durum(N4, True); o.step(); assert o.piller()[0]["yuzde"] is None                                # yeniden açılınca okunana kadar eskisi dönmez
assert [pil(x) for x in (50, 25, 25, 0)] == [0, 1, 1, 1] and kayitlar == [[N4]]                    # aynı düşüşte bir kez
o._durum(N4, False); o.step(); assert pil(25) == 1; o = pil_o(); assert pil(25) == 1               # kulaklık ya da program yeniden açıldı: aynı düşüş
assert [pil(x) for x in (28, 25)] == [1, 1] and [pil(x) for x in (50, 25)] == [1, 2]                # sınırda oynayan değer yeni düşüş değildir
assert pil(25, True) == 2 and pil(25) == 3 and o.pil_yazi(act["n4"]) == "%25"                       # şarja takılıp çıkarıldı: yeni düşüş
pil(50); s["pil_uyari"] = 0; assert pil(0) == 3 and o.pil_yazi(act["n4"]) == "Bitiyor"              # kapatıldı
s["pil_uyari"], s["kapali"] = 25, ["ses"]; assert pil(0) == 3; s["kapali"] = []; assert pil(0) == 4
r.HEADSETS, r.time = _heads, _time; del act["n4"]

# --- arayüz satırları (Tk'siz; eski ve yeni arayüz aynı işlevleri kullanır)
r.OUTPUTS.refresh = lambda: calls.append("refresh")
s2 = {"audio_order": ["kulak", "hop", "eski"], "audio_hidden": ["mon"], "audio_names": {"eski": "Eski <b>&\"kart"}}
v = {"active": dict(act), "cur": "hop", "off": {"kulak"}}
assert r.audio_rows(s2, None) is None
rows = r.audio_rows(s2, v)
assert [(x["id"], x["state"], x["active"]) for x in rows["shown"]] == [("kulak", "off", True), ("hop", "current", True), ("eski", "missing", False)]
assert rows["shown"][2]["name"] == "Eski <b>&\"kart" and rows["hidden"] == [{"id": "mon", "name": "Monitör"}]
assert s2["audio_order"] == ["kulak", "hop", "eski", "mon"] and s2["audio_names"]["hop"] == "Hoparlör"   # yeni cihaz sona
v["off"] = set(); assert r.audio_rows(s2, v)["shown"][0]["state"] == "ready"
assert r.audio_move(s2, "kulak", -1) is False and s2["audio_order"][0] == "kulak"       # en üstteki yukarı çıkmaz
assert r.audio_move(s2, "kulak", 1) is True and s2["audio_order"][:2] == ["hop", "kulak"] and calls[-1] == "refresh"
r.audio_hide(s2, "hop", True); assert s2["audio_hidden"] == ["mon", "hop"]
r.audio_hide(s2, "mon", False); assert s2["audio_hidden"] == ["hop"]
# aynı ada yeni kimlik: bağlı olmayan eski kayıt sırası ve gizliliğiyle yenisine geçer; bağlı iki aynı adlı cihaz kalır (13.20)
s3 = {"audio_order": ["eski", "hop", "yeni"], "audio_hidden": [], "audio_names": {"eski": "Kulaklık", "yeni": "Kulaklık", "hop": "Hoparlör"}}
v3 = {"active": {"yeni": "Kulaklık", "hop": "Hoparlör"}, "cur": "hop", "off": set()}
assert [x["id"] for x in r.audio_rows(s3, v3)["shown"]] == ["hop", "yeni"] and "eski" not in s3["audio_names"]
s3 = {"audio_order": ["eski", "hop"], "audio_hidden": ["eski"], "audio_names": {"eski": "Kulaklık"}}
w3 = r.audio_rows(s3, v3); assert s3["audio_order"] == ["yeni", "hop"] and w3["hidden"] == [{"id": "yeni", "name": "Kulaklık"}]
v3["active"]["iki"] = "Kulaklık"; assert len(r.audio_rows({}, v3)["shown"]) == 3
# Yenile: artık bilgisayarda olmayan çıkışlar görünen ve gizlenen listeden silinir; ekolayzır ayarı kalır, cihaz listesi boşsa dokunulmaz
s4 = {"audio_order": ["hop", "eski", "sonar", "yeni"], "audio_hidden": ["sonar", "yeni"], "eq": {"cihaz": {"eski": [1]}},
      "audio_names": {"hop": "Hoparlör", "yeni": "Kulaklık", "eski": "Eski kart", "sonar": "Sonar"}}
v4 = {"active": {"yeni": "Kulaklık", "hop": "Hoparlör"}, "cur": "hop", "off": set()}
r.audio_forget(s4, {}); assert len(s4["audio_order"]) == 4
r.audio_forget(s4, v4["active"]); w4 = r.audio_rows(s4, v4)
assert [x["id"] for x in w4["shown"]] == ["hop"] and [x["id"] for x in w4["hidden"]] == ["yeni"]
assert s4["audio_order"] == ["hop", "yeni"] and s4["eq"]["cihaz"] == {"eski": [1]} and "sonar" not in s4["audio_names"]
# --- aynı anda birden fazla çıkış: ekle, çıkar, varsayılan çıkarılınca sıradakine geç
v5 = {"active": dict(act), "cur": "hop", "off": set()}
s5 = {"audio_order": ["hop", "kulak", "mon"], "audio_hidden": [], "audio_names": {}}
r.sanal = lambda d: d == "mon"
assert r.audio_birlikte(s5, "kulak", True, v5) is None and s5["audio_ek"] == ["kulak"] == r.ek_cikislar(s5, v5)
w5 = r.audio_rows(s5, v5)["shown"]
assert [(x["state"], x["birlikte"], x["eklenir"]) for x in w5] == [("current", True, True), ("together", True, True), ("ready", False, False)]
def olmaz(*a):
    try:
        r.audio_birlikte(*a)
    except ValueError:
        return True
assert olmaz(s5, "mon", True, v5) and olmaz(s5, "yok", True, v5) and s5["audio_ek"] == ["kulak"]      # sanal çıkış döngü yapar
assert r.ek_cikislar({**s5, "kapali": ["ses"]}, v5) == [] == r.ek_cikislar({**s5, "audio_hidden": ["kulak"]}, v5) == r.ek_cikislar(s5, {**v5, "cur": "kulak"})
assert r.audio_birlikte(s5, "hop", False, v5) == "kulak" and s5["audio_ek"] == []                    # varsayılan çıkarıldı: öteki varsayılan olur
assert olmaz(s5, "hop", False, v5)                                                                    # son çıkış kapanmaz
s5 = {"audio_order": ["eski", "hop"], "audio_ek": ["eski"], "audio_names": {"eski": "Kulaklık"}}
r.audio_rows(s5, v5); assert s5["audio_ek"] == ["kulak"]                                              # yeni kimlik alan cihaz seçili kalır
s5["audio_ek"].append("giden"); r.audio_forget(s5, v5["active"]); assert s5["audio_ek"] == ["kulak"]
import numpy as np
from studio.coklu_cikis import dengele
_p = np.ones((480, 2), np.float32); _d = lambda dolu: dengele(_p, dolu, 48000)
assert [len(_d(x)) for x in (0, 500, 1920, 3000)] == [480 + 1920, 481, 480, 479] and _d(6000) is None and not _d(0)[:1920].any()
# --- ses düzeyleri (telefon): bir programın bütün oturumları tek satır, çalanınki gösterilir, sistem sesleri en sonda
from studio import ses_duzey as sd
g = sd.grupla([("", False, 1.0, False), ("spotify.exe", False, 0.2, True), ("çizim.exe", False, 0.333, False), ("discord.exe", True, 1.0, False),
               ("spotify.exe", True, 0.55, False)])
assert [x["ad"] for x in g] == ["Çizim", "Discord", "Spotify", "Sistem sesleri"], g
assert g[2] == {"k": "spotify.exe", "ad": "Spotify", "duzey": 55, "sessiz": False} and g[0]["duzey"] == 33 and sd.grupla([]) == []
import contextlib
_sd = sd._nesneler, sd._ana, sd._oturumlar, sd._oku       # Spotify'ın düzeyi duyulan sesi değiştirmez: kaydırıcısı hiç çıkmaz
sd._nesneler, sd._ana, sd._oku = contextlib.nullcontext, lambda al: None, lambda *a: 1
sd._oturumlar = lambda al, ad=None: [("spotify.exe", True, 0), ("discord.exe", True, 0)]
_uyg = lambda: [x["k"] for x in sd.durum()["uygulamalar"]]
assert _uyg() == ["discord.exe"]
# uygulama listesi 3 sn saklanır; düzey değişince hemen, okuma sürerken değiştiyse bir sonrakinde taze okunur
_saat, _gercek, _pid, _ad = [100.0], (sd.time, sd.exe_adi), [7], {7: "a.exe", 8: "b.exe"}
sd.time, sd.exe_adi = type("T", (), {"monotonic": staticmethod(lambda: _saat[0])}), lambda p: _ad[p]
sd._oturumlar = lambda al, ad=None: [((ad or sd.exe_adi)(p), True, 0) for p in _pid]
sd._uyg = None; assert _uyg() == ["a.exe"]; _pid[:] = [8]; assert _uyg() == ["a.exe"]
sd.ayarla("yok.exe", 5); assert _uyg() == ["b.exe"] and list(sd._adlar) == [8]      # listeden çıkan pid atılır
_ad[8] = "c.exe"; _saat[0] += 4; assert _uyg() == ["b.exe"]; _saat[0] += 27; assert _uyg() == ["c.exe"]      # pid'in adı en çok 30 sn saklanır
_oturum = sd._oturumlar
sd._oturumlar = lambda al, ad=None: (_pid.__setitem__(slice(None), [7]), sd.__dict__.__setitem__("_yazma", sd._yazma + 1), [("b.exe", True, 0)])[2]
_saat[0] += 4; assert _uyg() == ["b.exe"]; sd._oturumlar = _oturum; assert _uyg() == ["a.exe"]
(sd.time, sd.exe_adi), sd._uyg, sd._adlar = _gercek, None, {}
sd._nesneler, sd._ana, sd._oturumlar, sd._oku = _sd
print("SES ÇIKIŞI TESTİ OK (öncelik sırası, gizleme, kulaklık açık / kapalı, elle seçime dokunmama, ses girişi, kulaklık pili ve uyarısı)")
