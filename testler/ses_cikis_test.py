import os as _os, sys
sys.modules['openrgb'] = None
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program", "dosyalar"))
import rgb_studio as r

p = r.pick_speaker
act = {"kulak": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}
assert p(["kulak", "hop", "mon"], [], act, "kulak", True) == "kulak"          # kulaklık açık: en üstteki
assert p(["kulak", "hop", "mon"], [], act, "kulak", False) == "hop"           # kapalı: sıradaki
assert p(["kulak", "hop", "mon"], ["hop"], act, "kulak", False) == "mon"      # gizlenen atlanır
assert p(["usb", "hop"], [], act) == "hop"                                    # takılı olmayan atlanır
assert p(["kulak"], [], act, "kulak", False) is None                          # geçilecek cihaz yok

# adım: kullanılabilir cihazlar değişince geçer, kullanıcının elle seçtiğine dokunmaz
calls, changes = [], []
state = {"cur": "hop"}
r.list_speakers = lambda: dict(act)
r.default_speaker_id = lambda: state["cur"]
asil_yaz = r.set_default_speaker
r.set_default_speaker = lambda i: (calls.append(i), state.update(cur=i))
r.HEADSET_SPEAKER = "Kulaklık"
s = {"audio_auto": True, "audio_order": ["kulak", "hop", "mon"], "audio_hidden": []}
o = r.OutputSwitch()
o.get_s, o.on_change = (lambda: s), (lambda: changes.append(1))
r.AUDIO.rebind = False
o.step()
assert calls == [] and o.view["head_on"] is False      # kulaklığın durumu bilinmiyor, ses onda değil: kapalı say
o.head_on = True; o.step()
assert calls == ["kulak"] and r.AUDIO.rebind and o.view["cur"] == "kulak"
state["cur"] = "mon"; o.step()                          # elle monitöre geçildi, cihazlar aynı
assert calls == ["kulak"] and o.view["cur"] == "mon"
o.head_on = False; o.step()
assert calls == ["kulak", "hop"]
s["audio_hidden"] = ["hop"]; o.step(forced=True)        # arayüzden gizlendi
assert calls == ["kulak", "hop", "mon"]
s["audio_hidden"] = []; s["kapali"] = ["ses"]; o.step(forced=True)      # özellik kapalı: ayar açık olsa da geçmez
assert calls == ["kulak", "hop", "mon"] and s["audio_auto"]
s["kapali"] = []
s["audio_auto"] = False; o.head_on = True; o.step()
assert calls == ["kulak", "hop", "mon"] and len(changes) >= 4

# --- arayüz satırları (Tk'siz; eski ve yeni arayüz aynı işlevleri kullanır)
r.OUTPUTS.refresh = lambda: calls.append("refresh")
s2 = {"audio_order": ["kulak", "hop", "eski"], "audio_hidden": ["mon"], "audio_names": {"eski": "Eski <b>&\"kart"}}
v = {"active": dict(act), "cur": "hop", "head": "kulak", "head_on": False}
assert r.audio_rows(s2, None) is None
rows = r.audio_rows(s2, v)
assert [(x["id"], x["state"], x["active"]) for x in rows["shown"]] == [("kulak", "off", True), ("hop", "current", True), ("eski", "missing", False)]
assert rows["shown"][2]["name"] == "Eski <b>&\"kart" and rows["hidden"] == [{"id": "mon", "name": "Monitör"}]
assert s2["audio_order"] == ["kulak", "hop", "eski", "mon"] and s2["audio_names"]["hop"] == "Hoparlör"   # yeni cihaz sona
v["head_on"] = True; assert r.audio_rows(s2, v)["shown"][0]["state"] == "ready"
assert r.audio_move(s2, "kulak", -1) is False and s2["audio_order"][0] == "kulak"       # en üstteki yukarı çıkmaz
assert r.audio_move(s2, "kulak", 1) is True and s2["audio_order"][:2] == ["hop", "kulak"] and calls[-1] == "refresh"
r.audio_hide(s2, "hop", True); assert s2["audio_hidden"] == ["mon", "hop"]
r.audio_hide(s2, "mon", False); assert s2["audio_hidden"] == ["hop"]
# aynı ada yeni kimlik: bağlı olmayan eski kayıt sırası ve gizliliğiyle yenisine geçer; bağlı iki aynı adlı cihaz kalır (13.20)
s3 = {"audio_order": ["eski", "hop", "yeni"], "audio_hidden": [], "audio_names": {"eski": "Kulaklık", "yeni": "Kulaklık", "hop": "Hoparlör"}}
v3 = {"active": {"yeni": "Kulaklık", "hop": "Hoparlör"}, "cur": "hop", "head": None, "head_on": True}
assert [x["id"] for x in r.audio_rows(s3, v3)["shown"]] == ["hop", "yeni"] and "eski" not in s3["audio_names"]
s3 = {"audio_order": ["eski", "hop"], "audio_hidden": ["eski"], "audio_names": {"eski": "Kulaklık"}}
w3 = r.audio_rows(s3, v3); assert s3["audio_order"] == ["yeni", "hop"] and w3["hidden"] == [{"id": "yeni", "name": "Kulaklık"}]
v3["active"]["iki"] = "Kulaklık"; assert len(r.audio_rows({}, v3)["shown"]) == 3
# --- ses düzeyleri (telefon): bir programın bütün oturumları tek satır, çalanınki gösterilir, sistem sesleri en sonda
from studio import ses_duzey as sd
g = sd.grupla([("", False, 1.0, False), ("spotify.exe", False, 0.2, True), ("çizim.exe", False, 0.333, False), ("discord.exe", True, 1.0, False),
               ("spotify.exe", True, 0.55, False)])
assert [x["ad"] for x in g] == ["Çizim", "Discord", "Spotify", "Sistem sesleri"], g
assert g[2] == {"k": "spotify.exe", "ad": "Spotify", "duzey": 55, "sessiz": False} and g[0]["duzey"] == 33 and sd.grupla([]) == []
# ekolayzırın yardımcısı kendi sesini çalar: uygulama listesinde görünmez; öteki oturumlar kalır
import os, types
sd_oku, sd_eq = sd._oku, sd.EQ
sd._oku = lambda p, sira, tur: {"adet": 1, "liste": 2, ("o", 0): sd._ETKIN, ("o", 1): sd._ETKIN, ("pid", 0): os.getpid(), ("pid", 1): 0}[p]
al = lambda p, sira, *g: {("kok", 3): "adet", ("adet", 4): "cihaz", ("cihaz", 3): "yon", ("yon", 5): "liste"}.get((p, sira)) or (
    ("o", g[0].value) if p == "liste" else ("pid" if p[0] == "o" and not al.__dict__.setdefault(p, 0) else "ses", p[1]))
def al2(p, sira, *g):
    r = al(p, sira, *g)
    if p[0] == "o": al.__dict__[p] = 1          # oturumdan önce IAudioSessionControl2, sonra ISimpleAudioVolume istenir
    return r
al2.kok = "kok"; sd._guid = lambda m: m
sd.EQ = types.SimpleNamespace(pid=None); assert len(list(sd._oturumlar(al2))) == 2
al.__dict__.clear(); sd.EQ.pid = os.getpid(); assert [x[0] for x in sd._oturumlar(al2)] == [""]
# --- ekolayzır: varsayılan boş çıkışa (mon) ancak yardımcı hazırken geçer, ses hiçbir durumda orada kalmaz
class SahteEQ:
    def __init__(self): self.hata, self.hazirlar, self.yollanan, self.durdu, self.acilmaz = "", set(), [], 0, False
    def calistir(self, bos, hedef, bant, yukselt=False):
        self.yukselt = yukselt
        if self.acilmaz: self.hata = "açılamadı"
        self.yollanan.append((bos, hedef, list(bant)))
    def hazir(self, hedef): return hedef in self.hazirlar
    def durdur(self): self.durdu += 1
IKI, HEPSI = (0, 1), (1, 0, 2)
def kur(varsayilan="kulak", eq=None, hazir=("kulak", "hop"), oto=False, **ek):
    """Dönüş: ayar, OutputSwitch, SahteEQ, etkin çıkışlar, iş listesi (varsayılan yazmaları ve kayıtlar, sırayla)."""
    s = {"audio_auto": oto, "audio_order": ["kulak", "hop", "mon"], "audio_hidden": [], "eq": r.eq_temizle({"acik": True, "bos": "mon", **(eq or {})}), **ek}
    etkin, isler, o = dict(act), [], r.OutputSwitch()
    state["cur"] = varsayilan
    def yaz(i, roller=HEPSI):
        isler.append((i, roller))
        if 0 in roller: state["cur"] = i
    r.list_speakers, r.set_default_speaker, r.EQ = (lambda: dict(etkin)), yaz, SahteEQ()
    r.EQ.hazirlar = set(hazir)
    o.get_s, o.on_change, o.kaydet = (lambda: s), (lambda: None), lambda: isler.append(("kayıt", s["eq"]["hedef"]))
    return s, o, r.EQ, etkin, isler
def acik_kur(**k):
    """Ses kulak'a gidiyor, varsayılan mon'da; iş listesi boş."""
    x = kur(**k); x[1].step(); assert x[4] == [("kayıt", "kulak"), ("mon", IKI), ("kulak", (2,))] and x[1].view["cur"] == "kulak"; x[4].clear(); return x

s, o, q, etkin, isler = kur(hazir=()); o.step()
assert not isler and o.view["cur"] == "kulak" and q.yollanan == [("mon", "kulak", [0] * 10)] and not q.durdu
q.hazirlar = {"kulak"}; r.AUDIO.rebind = False; o.step()
assert isler == [("kayıt", "kulak"), ("mon", IKI), ("kulak", (2,))] and o.view["cur"] == "kulak" and r.AUDIO.rebind       # önce diske, sonra yönlendirme
assert o.gercek("mon") == "kulak" and o.gercek("hop") == "hop"
isler.clear(); o.step(); assert not isler
state["cur"] = "hop"; o.step(); assert isler == [("hop", (1,)), ("kayıt", None)] and o.view["cur"] == "hop" and s["eq"]["hedef"] is None      # Windows'tan hop seçildi; henüz hazır değil, müzik rolü de hop'a
q.hazirlar = {"hop"}; isler.clear(); o.step(); assert isler == [("kayıt", "hop"), ("mon", IKI), ("hop", (2,))] and o.view["cur"] == "hop"
s["eq"]["cihaz"]["hop"] = [3] * 10; o.step(); assert q.yollanan[-1] == ("mon", "hop", [3] * 10) and q.yukselt is False
s["eq"]["yukselt"] = True; o.step(); assert q.yukselt is True; s["eq"]["yukselt"] = False
s, o, q, etkin, isler = acik_kur(); state["cur"] = "hop"; o.step(); assert isler == [("kayıt", "hop"), ("mon", IKI), ("hop", (2,))]     # yardımcı zaten hazırsa hemen

s, o, q, etkin, isler = acik_kur(oto=True); o.head_on = False; q.hazirlar = set(); o.step()          # kulaklık kapandı
assert isler == [("hop", HEPSI), ("kayıt", None)] and o.view["cur"] == "hop" and q.yollanan[-1][1] == "hop" and not q.durdu
for sira in (["kulak", "hop", "mon"], ["mon", "kulak", "hop"]):                                       # hedef çıkarıldı, otomatik geçiş kapalı
    s, o, q, etkin, isler = acik_kur(audio_order=sira); del etkin["kulak"]; o.step(); assert o.view["cur"] == "hop" and isler[-1] == ("hop", (2,)), isler
s, o, q, etkin, isler = acik_kur(); del etkin["kulak"], etkin["hop"]; o.step(); o.step()              # gidecek başka çıkış yok: hedef unutulmaz
assert not isler and s["eq"]["hedef"] == "kulak" and q.durdu
etkin["kulak"] = "Kulaklık"; q.hazirlar = set(); o.step(); assert isler == [("kulak", HEPSI), ("kayıt", None)]
s, o, q, etkin, isler = kur("mon"); o.step(); assert o.view["cur"] == "hop" and state["cur"] == "mon" and s["eq"]["hedef"] == "hop"      # varsayılan zaten boş çıkıştı: hedef olamaz (kulaklığın durumu bilinmiyor: atlanır)

s, o, q, etkin, isler = acik_kur(); q.hazirlar = set(); o.step(); assert isler == [("kulak", HEPSI), ("kayıt", None)] and s["eq"]["acik"]      # yardımcı öldü
s, o, q, etkin, isler = acik_kur(); q.hazirlar, q.hata = set(), "öldü"; o.step()
assert state["cur"] == "kulak" and s["eq"]["acik"] is False and s["eq"]["hedef"] is None and q.durdu
s, o, q, etkin, isler = kur(); q.acilmaz = True; o.step(); assert s["eq"]["acik"] is False and isler == [("kayıt", None)] and q.durdu          # başlatılamadı: degisti gelmez
s, o, q, etkin, isler = acik_kur(); del etkin["mon"]; state["cur"] = "hop"; o.step()                  # boş çıkış kayboldu, Windows başkasını seçti
assert state["cur"] == "kulak" and s["eq"]["hedef"] is None and s["eq"]["acik"] and q.durdu
for is_ in ("step", "geri_al"):                                                                        # boş çıkış iki okumanın arasında kayboldu: seçen Windows'tur, hedef kulaklık kalır
    s, o, q, etkin, isler = acik_kur()
    def araya(okunan):
        if "mon" in etkin: del etkin["mon"]; state["cur"] = "hop"
        return okunan
    r.default_speaker_id, r.list_speakers = lambda: araya(state["cur"]), lambda: araya(dict(etkin))
    getattr(o, is_)(); o.step()
    assert state["cur"] == "kulak" and s["eq"]["hedef"] is None, (is_, state, s["eq"])
    r.default_speaker_id = lambda: state["cur"]
for ekolu in (False, True):                                                                            # USB çıkışı iki okumanın arasında takıldı, Windows onu varsayılan yaptı: ses kulaklığa döner
    s, o, q, etkin, isler = kur("kulak", {"acik": ekolu}, oto=True); o.head_on = True; o.step()
    def tak():
        okunan = state["cur"]
        if "usb" not in etkin: etkin["usb"] = "USB"; state["cur"] = "usb"
        return okunan
    r.default_speaker_id = tak
    o.step(); o.step()
    assert state["cur"] == ("mon" if ekolu else "kulak") and o.view["cur"] == "kulak" and s["eq"]["hedef"] == ("kulak" if ekolu else None), (ekolu, state, o.view["cur"])
    r.default_speaker_id = lambda: state["cur"]
s, o, q, etkin, isler = acik_kur(); s["kapali"] = ["ses"]; o.step(); assert isler == [("kulak", HEPSI), ("kayıt", None)] and s["eq"]["acik"] and q.durdu
s, o, q, etkin, isler = acik_kur(); eski_kaydet = o.kaydet; q.hazirlar = {"hop"}; state["cur"] = "hop"; o.kaydet = lambda: False
gunluk = []; r.write_log = lambda *a: gunluk.append(a)
o.step(); o.step(); assert isler == [("hop", (1,))] and state["cur"] == "hop" == o.view["cur"] and "yazılamadı" in o.view["hata"] and len(gunluk) == 1      # diske yazılamadı: doğrudan çalar, nedeni görünür
o.kaydet = eski_kaydet; o.step(); assert state["cur"] == "mon" and s["eq"]["hedef"] == "hop" and not o.view["hata"]
s, o, q, etkin, isler = acik_kur(); q.hazirlar = {"hop"}; del etkin["kulak"]; o.kaydet = lambda: False; o.step(); assert state["cur"] == "hop" == o.view["cur"]      # varsayılan boş çıkıştayken de

# kulaklığın açık olduğu bilinmese de sessiz boş çıkıştan iyidir; gizli çıkış yalnızca varsayılanı biz aldıysak son çare
for oto in (False, True):
    for acik in (False, True):
        for bilgi in (None, False):
            for is_ in ("step", "geri_al"):
                s, o, q, etkin, isler = kur("mon", {"acik": acik, "hedef": "hop"}, hazir=(), oto=oto); o.head_on = bilgi; del etkin["hop"]
                getattr(o, is_)(); assert state["cur"] == "kulak" and s["eq"]["hedef"] is None, (oto, acik, bilgi, is_)
                s, o, q, etkin, isler = kur("mon", {"acik": acik, "hedef": "yok"}, hazir=(), oto=oto); o.head_on = bilgi
                getattr(o, is_)(); assert state["cur"] == "hop"                                       # başka görünen çıkış varken kapalı kulaklık seçilmez
                s, o, q, etkin, isler = kur("mon", {"acik": acik, "hedef": "yok"}, hazir=(), oto=oto, audio_hidden=["hop", "kulak"], audio_order=["mon", "hop", "kulak"])
                getattr(o, is_)(); assert state["cur"] == "hop" and s["eq"]["hedef"] is None
                s, o, q, etkin, isler = kur("mon", {"acik": acik, "hedef": "yok"}, hazir=(), oto=oto); del etkin["hop"], etkin["kulak"]
                getattr(o, is_)(); assert not isler and s["eq"]["hedef"] == "yok"
    s, o, q, etkin, isler = kur("mon", oto=oto, audio_hidden=["hop", "kulak"]); o.step(); assert not isler and state["cur"] == "mon"

# üç rol: yarıda kalan hiçbir yazma müziği boş çıkışta kayıtsız bırakmaz
from studio import ekolayzir, ses_cikis
from unittest import mock
rol, bozuk = {}, []
def com(p, sira, *a):
    if sira == 13:
        if a[1].value in bozuk:
            bozuk.clear(); raise OSError("yazılamadı")
        rol[a[1].value] = a[0].value
def rol_kur(hazir=("kulak",), **k):
    x = kur(hazir=hazir, **k); rol.update({i: state["cur"] for i in HEPSI})
    r.set_default_speaker, r.default_speaker_id = asil_yaz, lambda: rol[0]
    return x
with mock.patch.object(ses_cikis, "_com_create", lambda *a: None), mock.patch.object(ses_cikis, "_com_call", com):
    for k in HEPSI:                                                       # yönlendirirken tek seferlik hata: sonraki adım tamamlar
        s, o, q, etkin, isler = rol_kur(); bozuk[:] = [k]; r.AUDIO.rebind = False
        o.step(); assert o.view["hata"] and r.AUDIO.rebind and s["eq"]["hedef"] == "kulak"; o.step(); assert rol == {0: "mon", 1: "mon", 2: "kulak"}, (k, rol)
    for k in HEPSI:                                                       # geri verirken (yardımcı öldü): sonraki adım, sonraki açılış ya da yardımcı tamamlar
        for tamamla in ("adım", "açılış", "yardımcı"):
            s, o, q, etkin, isler = rol_kur(); o.step(); q.hazirlar = set(); bozuk[:] = [k]; r.AUDIO.rebind = False
            o.step(); assert o.view["hata"] and r.AUDIO.rebind and s["eq"]["hedef"] == "kulak", (k, tamamla)
            assert rol[0] == ("kulak" if k == 2 else "mon") and (k != 2 or rol[1] == "kulak"), rol       # rol 2 en son: ötekileri tutmaz
            if tamamla == "yardımcı": ekolayzir._geri("mon", "kulak")
            else:
                if tamamla == "açılış": s["eq"]["acik"] = False; o2 = r.OutputSwitch(); o2.get_s, o2.on_change, o2.kaydet = o.get_s, o.on_change, o.kaydet; o = o2
                o.step(); assert s["eq"]["hedef"] is None
            assert set(rol.values()) == {"kulak"}, (k, tamamla, rol)
            ekolayzir._geri("mon", "hop"); assert set(rol.values()) == {"kulak"}
    # kapanış iki adımla yarışır: varsayılan hedefte kalır, sonra yönlendiren olmaz
    import threading, time
    for _ in range(20):
        s, o, q, etkin, isler = rol_kur(); dur, hatalar = threading.Event(), []; r.default_speaker_id = lambda: (rol[0], time.sleep(.001))[0]
        def adimla():
            while not dur.is_set():
                try: o.step(True)
                except Exception as e: hatalar.append(e)
        isl = [threading.Thread(target=adimla) for _ in range(2)]
        for t in isl: t.start()
        time.sleep(.005); o.kapandi = True; o.geri_al(); son = dict(rol); time.sleep(.005); dur.set()
        for t in isl: t.join()
        assert not hatalar and rol == son == {i: "kulak" for i in HEPSI} and s["eq"]["hedef"] is None, (hatalar, rol)
    sira = []
    with mock.patch.object(ses_cikis, "_com_call", lambda p, n, *a: n == 13 and sira.append(a[1].value)):
        asil_yaz("x"); assert sira == [1, 0, 2], sira                     # rol 0, rol 1'den sonra: yarım yazma onarılabilsin
r.default_speaker_id = lambda: state["cur"]

# açılışta onarım: yalnızca varsayılanı biz almışsak
s, o, q, etkin, isler = kur("mon", {"acik": False, "hedef": "kulak"}); o.step(); assert isler == [("kulak", HEPSI), ("kayıt", None)]
s, o, q, etkin, isler = kur("mon", {"acik": False}); o.step(); assert not isler and o.view["cur"] == "mon"
s, o, q, etkin, isler = kur("mon", {"acik": False, "hedef": "kulak"}); del etkin["kulak"]; o.step(); assert state["cur"] == "hop"

# kapanış: geri verilir, sonra hiçbir adım yeniden yönlendirmez
s, o, q, etkin, isler = acik_kur(); o.kapandi = True; o.geri_al(); assert isler == [("kulak", HEPSI), ("kayıt", None)] and q.durdu == 1
isler.clear(); o.step(True); assert not isler and state["cur"] == "kulak"
s, o, q, etkin, isler = acik_kur(); state["cur"] = "hop"; o.geri_al(); assert isler == [("hop", (1,)), ("kayıt", None)] and state["cur"] == "hop"      # kullanıcının seçimine dokunulmaz
s, o, q, etkin, isler = acik_kur(); del etkin["kulak"]; o.geri_al(); assert state["cur"] == "hop"      # hedef az önce çıkarılmış
s, o, q, etkin, isler = kur("mon", {"acik": False}); o.geri_al(); assert not isler
r.OutputSwitch().geri_al()                                                                            # hiç başlamadı

# sayfa: boş çıkış listelerde yok, sırada görünmeyen engel değil; yeni kimlik ekolayzır kayıtlarına da geçer
s, *_ = kur(eq={"hedef": "kulak", "cihaz": {"kulak": [1] * 10}}, audio_names=dict(act))
s["audio_order"] = ["hop", "mon", "kulak"]; v = {"active": {"kulak2": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}, "cur": "kulak2", "head": None, "head_on": True}
w = r.audio_rows(s, v); assert [x["id"] for x in w["shown"]] == ["hop", "kulak2"] and not w["hidden"]
assert s["eq"]["hedef"] == "kulak2" and s["eq"]["cihaz"] == {"kulak2": [1] * 10} and s["eq"]["bos"] == "mon"
assert r.audio_move(s, "kulak2", -1) and [x["id"] for x in r.audio_rows(s, v)["shown"]] == ["kulak2", "hop"]
s["audio_hidden"] = ["mon"]; assert not r.audio_rows(s, v)["hidden"]
s["eq"]["acik"] = False; assert r.audio_rows(s, v)["hidden"] == [{"id": "mon", "name": "Monitör"}]
s["eq"]["cihaz"]["kulak0"] = [5] * 10; s["audio_names"]["kulak0"] = "Kulaklık"; s["audio_order"].append("kulak0"); s["eq"].update(bos="kulak0", hedef=None)
r.audio_rows(s, {**v, "cur": "hop"}); assert s["eq"]["cihaz"] == {"kulak2": [1] * 10} and s["eq"]["bos"] == "kulak2"        # yenisinin kendi ayarı ezilmez
for bos, hedef in (("kulak0", "kulak2"), ("kulak2", "kulak0")):                                       # aynı adlı iki çıkış: boş çıkış ile hedef aynı olmaz
    s["eq"].update(bos=bos, hedef=hedef); s["audio_names"]["kulak0"] = "Kulaklık"; r.audio_rows(s, v); assert (s["eq"]["bos"], s["eq"]["hedef"]) == (bos, hedef)
# aynı adlı iki çıkış: boş çıkış uyuyunca kayıt, sesin şu an gittiği çıkışa taşınmaz
s, *_ = kur(eq={"bos": "m1"}, audio_names={"m1": "Monitör", "m2": "Monitör"}, audio_order=["m1", "m2"])
r.audio_rows(s, {"active": {"m2": "Monitör"}, "cur": "m2", "head": None, "head_on": True}); assert s["eq"]["bos"] == "m1"

# varsayılan yazılamazsa adım yarıda kalmaz: neden görünür, bir kez yazılır, sonraki adım yeniden dener
def bozuk_kur():
    s, o, q, etkin, isler = kur("hop", {"acik": False}, oto=True); o.head_on = True
    yaz, bozuk = r.set_default_speaker, [True]
    def yazamaz(*a):
        if bozuk[0]: raise OSError("aygıt meşgul")
        yaz(*a)
    r.set_default_speaker = yazamaz; gunluk.clear()
    return o, isler, bozuk
o, isler, bozuk = bozuk_kur(); o.step()
assert o.view["cur"] == "hop" and "aygıt meşgul" in o.view["hata"] and o.avail and len(gunluk) == 1
o.step(); assert len(gunluk) == 1 and o.view["hata"]
bozuk[0] = False; o.step(); assert o.view["cur"] == "kulak" == state["cur"] and not o.view["hata"]
o, isler, bozuk = bozuk_kur(); o.step(); bozuk[0] = False; state["cur"] = "mon"; o.step()      # arada elle seçildi: ezilmez
assert not isler and o.view["cur"] == "mon" and not o.view["hata"]
# şarkı modu: açılış sürerken varsayılan yine değişirse yeni cihaz yeniden açılır; açılamayan yol yeniden denenir (gerçek akış açılmaz)
acilis, ses = [], r.AudioAnalyzer()
import numpy as np
class SahteYakalama:
    name, rate = "sahte", 48000
    def read(self, n): time.sleep(.01); return np.zeros(n)
    def close(self): pass
def sahte_ac(atla=()):
    acilis.append(1)
    if len(acilis) == 1: raise RuntimeError("açılamadı")
    if len(acilis) == 2: ses.rebind = True              # açılırken ikinci değişiklik
    return SahteYakalama()
with mock.patch("studio.ses.open_capture", sahte_ac), mock.patch("studio.ses.friendly_audio_error", str):
    ses.start(); son = time.monotonic() + 6
    while len(acilis) < 3 and time.monotonic() < son: time.sleep(.02)
    time.sleep(.1); ses.stop(); time.sleep(.1)
assert len(acilis) == 3, acilis
# yankı dinlemesi adla değil kimlikle aranır: aynı adlı iki çıkışta yanlışı dinlenmez
from studio import ses as ses_modulu
import types, contextlib
istenen = []
sc_sahte = types.SimpleNamespace(default_speaker=lambda: types.SimpleNamespace(id="{ikinci}", name="Hoparlör"),
    get_microphone=lambda id, include_loopback=False: istenen.append((id, include_loopback)) or types.SimpleNamespace(recorder=lambda **k: contextlib.nullcontext()))
with mock.patch.dict(sys.modules, {"soundcard": sc_sahte}):
    ses_modulu.SoundcardCapture().close()
assert istenen == [("{ikinci}", True)], istenen
print("SES ÇIKIŞI TESTİ OK (öncelik sırası, gizleme, kulaklık açık / kapalı, elle seçime dokunmama)")
