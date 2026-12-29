"""Özellikler (ozellikler.py): liste, kapatınca gerçekten durma, ayarların korunması, Wallpaper Engine yokken gizleme."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sahte import bekle, hatalar, kur
r, app, srv = kur("ozellik")
from studio import ozellikler as o
from studio.duvar_studio import kutuphane
kutuphane.we_klasoru = lambda: "C:\\we"

# --- liste
D = r.DEFAULTS
assert D["kapali"] == [] and D["ipucu"] == "soru" and D["we_var"] is None
s = {"kapali": []}
assert all(o.acik(s, k) != (k in o.ISTEGE_BAGLI) for _, l in o.OZELLIKLER for k, _ in l) and sum(len(l) for _, l in o.OZELLIKLER) == 21
o.ayarla(s, "fan", False); o.ayarla(s, "fan", False)
assert s["kapali"] == ["fan"] and not o.acik(s, "fan") and o.acik(s, "ses")
o.ayarla(s, "fan", True); assert s["kapali"] == []
# isteğe bağlı: eski kullanıcıda da kapalı gelir, ötekilerin listesine karışmaz
assert not D["bildirim"] and not o.acik({}, "bildirim") and not D["oto_saat"] and not o.acik({}, "oto_saat"); o.ayarla(s, "oto_saat", True)
assert o.acik(s, "oto_saat") and not o.acik(s, "oto_program") and s["kapali"] == []; o.ayarla(s, "oto_saat", False); assert not o.acik(s, "oto_saat")
# sayfasında ikinci anahtarı olanlar: ikisi birbirini değiştirmez, ikisi de açıkken çalışır; bozuk kayıt kapalı sayılır
assert set(o.IC) == {"isi_uyari", "oyun", "bildirim"}
for k_, (kayit, alan) in o.IC.items():
    for sayfada in (False, True):
        ic = {**D, k_: None, kayit: {**D[kayit], alan: sayfada, "x": 7}}; once = dict(ic[kayit]); o.ayarla(ic, k_, True)
        assert o.acik(ic, k_) and o.calisir(ic, k_) == sayfada and ic[kayit] == once; o.ayarla(ic, k_, False)
        assert not o.acik(ic, k_) and not o.calisir(ic, k_) and ic[kayit] == once and ic["kapali"] == []
    assert not o.calisir({k_: True, kayit: "bozuk"}, k_)
    # 15.1'e kadarki tek anahtar ikisine de geçer; sonradan değişen yeniden taşınmaz
    for eski in (False, True):
        ic = {"bildirim": eski, "bildirim_isik": {"x": 7}} if k_ == "bildirim" else {k_: None, kayit: {alan: eski, "x": 7}}
        o.yukselt(ic); assert (ic[k_], ic[kayit]) == (eski, {alan: eski, "x": 7}); o.ayarla(ic, k_, not eski); o.yukselt(ic); assert ic[k_] != eski and ic[kayit][alan] == eski
ortak = dict(D); o.ayarla(ortak, "fan", False); assert D["kapali"] == []       # ortak varsayılan liste değişmedi
for bozuk in ({}, {"kapali": None}, {"kapali": "fan"}, {"kapali": ["eski", 3, ["fan"]]}):
    assert o.acik(bozuk, "fan"), bozuk
try:
    o.ayarla(s, "yok", False); assert False
except KeyError:
    pass

# --- tuş tepkileri: yalnızca motorun kopyası değişir, kilit tuşları kalır
app.react_kb = r.KB_KEY; app.lock_keys = {"caps": True}
assert app._frame_settings(None).react_kb == r.KB_KEY
o.ayarla(app.s, "tepki", False); c = app._frame_settings(None)
assert c.react_kb == c.react_ms == "Kapalı" and c.lock_cfg["caps"] and app.react_kb == r.KB_KEY
o.ayarla(app.s, "tepki", True)

# --- şarkı modları: seçili mod silinmez, ışık Gökkuşağı dalgasına geçer
ses = lambda k: getattr(app._mode_cls(k), "needs_audio", False)
sarki = "b:" + r.MUSIC_EFFECTS[0].name; zid = app.zone_info[0]["zid"]
app._apply_mode(sarki); app.zone_modes[zid] = sarki; app._sync_zone_ov(); app.favorites = [sarki]
assert app._frame_settings(None).cls is r.MUSIC_EFFECTS[0]
o.ayarla(app.s, "sarki", False); c = app._frame_settings(None)
assert c.cls is r.RainbowWave and zid not in c.zone_ov and zid in app.zone_ov and app.mode_key == sarki
assert not any(ses(k) for _, l in app._mode_sections() for k in l)
app._next_mode(); assert app.mode_key != sarki and not ses(app.mode_key)          # tek favori şarkı moduyken de sıra bulunur
o.ayarla(app.s, "sarki", True); assert any(ses(k) for _, l in app._mode_sections() for k in l)
app.favorites = []; app.zone_modes.clear(); app._sync_zone_ov()

# --- bilgisayar başında yokken: yalnızca karenin kopyası söner / kısılır. Saat ve Windows'un durumu sahte, iş parçacıkları gerçek
from types import SimpleNamespace as NS
from studio import yokluk as y
Y, asil_y, saat, girdi, film, kol = app.yokluk, dict(vars(y)), [1000.0], [1000.0], [False], [False]
gec = lambda sn: saat.__setitem__(0, saat[0] + sn)
def oyna(): girdi[0] = saat[0]
y.time = NS(monotonic=lambda: saat[0]); y.bos_sn = lambda: saat[0] - girdi[0]; y.film_ya_da_oyun = lambda: film[0]; Y._kollar = NS(oynadi=lambda simdi: kol[0])
app.effect_cls = r.Static; app.palette = [{"rgb": (200, 100, 50), "on": True}]; app._sync_palette(); app.intensity = .3
led = lambda: app.preview[zid][0]
isikta = lambda c: bekle(app, lambda: all(abs(a - b) < 2 for a, b in zip(led(), c)), 3)
TAM = tuple(int(v * app.brightness) for v in (200, 100, 50)); assert isikta(TAM), (led(), TAM)
kayitli = lambda: (app.power, app.brightness, app.bright_pct, app.mode_key, app.effect_cls, dict(app.zone_bright), app._current_settings())
once = kayitli()
assert D["yokluk"] is False and D["yokluk_dk"] == 10 and not o.acik({}, "yokluk") and "yokluk" not in o.OTOMATIK
gec(99999); Y.adim(); assert not Y.yok and led() == TAM                          # kapalıyken hiçbir şey yapmaz
Y.kilit(True); Y.adim(); assert not Y.yok; Y.kilit(False)
app.s["yokluk"] = True; oyna(); Y.adim()
# süre dolması ve dönüş
gec(599); Y.adim(); assert not Y.yok
gec(2); Y.adim(); assert Y.yok and isikta((0, 0, 0)) and kayitli() == once
oyna(); assert isikta(TAM) and not Y.yok and kayitli() == once                   # dönüşü izleyen iş parçacığı kendisi görür
gec(700); Y._uyan.set(); assert isikta((0, 0, 0)); time.sleep(.2); oyna(); t0 = time.perf_counter(); assert isikta(TAM) and time.perf_counter() - t0 < .6
app.s["yokluk_isik"] = "kis"; gec(700); Y.adim(); assert isikta(tuple(int(v * y.KISIK_ISIK) for v in TAM)) and kayitli() == once
# açık mod, saatle açılan mod ve kapalı ışık: altta değişen kalır, yokluk onu geri almaz
app._parlaklik_ver(50); yari = tuple(int(v * app.brightness) for v in (200, 100, 50)); assert yari != TAM
assert isikta(tuple(int(v * y.KISIK_ISIK) for v in yari)) and Y.yok; oyna(); assert isikta(yari) and app.bright_pct == 50
app.s["yokluk_isik"] = "sondur"; app.power = False; gec(700); Y.adim(); assert Y.yok; oyna(); Y.adim(); assert not Y.yok and app.power is False and isikta((0, 0, 0))
app.power = True; app.wake.set(); app._parlaklik_ver(once[2]); assert isikta(TAM)
# film / tam ekran oyun ve oyun kolu: girdi yokken de başında; bitince süre baştan başlar
for durum in (film, kol):
    durum[0] = True
    for _ in range(30): gec(60); Y.adim(); assert not Y.yok
    durum[0] = False; gec(590); Y.adim(); assert not Y.yok
    gec(20); Y.adim(); assert Y.yok
    durum[0] = True; gec(6); Y.adim(); assert not Y.yok; durum[0] = False; oyna()
# kilit: süre beklenmez, film sayılmaz; kilit ekranındaki tuş ışığı açmaz, kilit açılınca gelir
film[0] = True; Y.adim(); assert not Y.yok; Y.kilit(True); assert isikta((0, 0, 0)); oyna(); gec(5); Y.adim(); assert Y.yok
Y.kilit(False); assert isikta(TAM); film[0] = False
# telefon: kilitliyken de başında sayılır, sonra süre yeniden işler
Y.kilit(True); Y.adim(); assert Y.yok; gec(1); Y.basinda(); assert isikta(TAM); gec(601); Y.adim(); assert Y.yok; Y.kilit(False); oyna(); Y.adim()
# okunamayan durum ışığı söndürmez, bozuk ayar 10 dk sayılır
y.bos_sn = lambda: 1 / 0; gec(9999); Y.adim(); assert not Y.yok; y.bos_sn = lambda: saat[0] - girdi[0]
oyna(); app.s["yokluk_dk"] = "x"; gec(599); Y.adim(); assert not Y.yok; gec(2); Y.adim(); assert Y.yok
assert isikta((0, 0, 0)); o.ayarla(app.s, "yokluk", False); assert isikta(TAM) and not Y.yok               # kapatınca ışık döner
app.s["yokluk_dk"] = 10; app.intensity = 1.0
# oyun kolu: titreme sayılmaz, düğme ve çubuk sayılır, yeni takılan kol tek başına sayılmaz
pad = [None]; y._xinput = lambda i: pad[0] if i == 0 else None; y._winmm = lambda i: None; K = y.Kollar()
assert not K.oynadi(0); pad[0] = (b"\0\0", [.5]); assert not K.oynadi(1) and not K.oynadi(6)
pad[0] = (b"\0\0", [.55]); assert not K.oynadi(7); pad[0] = (b"\1\0", [.55]); assert K.oynadi(8) and not K.oynadi(9)
pad[0] = (b"\1\0", [.9]); assert K.oynadi(10); pad[0] = None; assert not K.oynadi(11)
# Windows'un gerçek işlevleri çağrılabiliyor
if sys.platform == "win32":
    assert asil_y["bos_sn"]() >= 0 and isinstance(asil_y["film_ya_da_oyun"](), bool)
    for f in ("_xinput", "_winmm"): setattr(y, f, asil_y[f])
    assert y.Kollar().oynadi(0) is False

# --- sayfalar
assert app.sayfalar() == list(r.PAGES); app.s["we_var"] = None; r.Kopru(app).durum()
o.ayarla(app.s, "fan", False); assert "fan" not in dict(app.sayfalar()) and "sistem" in dict(app.sayfalar())
o.ayarla(app.s, "fan", True)

# --- köprü: aç / kapat. Gerçek görev çubuğu, güvenlik duvarı ve masaüstü kullanılmaz
import studio.kopru as km, studio.kopru_ses as ks
cagri = []
km.gorev_cubugu.baslat = lambda: cagri.append("ttb+")
km.gorev_cubugu.kapat = lambda: cagri.append("ttb-")
r.guvenlik_duvari = lambda ac: cagri.append("kural+" if ac else "kural-") or True
class SahteTelefon:
    acik = False; port = 1; tunel = None
    def __init__(self, *a, **k): pass
    def baslat(self): self.acik = True; cagri.append("tel+")
    def durdur(self): self.acik = False; cagri.append("tel-")
r.Telefon = SahteTelefon
r.ekranlar = lambda: [(0, 0, 1920, 1080)]
class SahteZemin:
    renkler = []
    def goster(self, renkler): self.renkler = list(renkler)
k = r.Kopru(app); k._kipler._zemin = z = SahteZemin(); k._ekranda.ac = lambda *a: True
json.dumps(k.ozellikler()); json.dumps(k.durum())
assert [x["k"] for g in k.ozellikler()["gruplar"] for x in g["ogeler"] if x["acik"]] == [x for _, l in o.OZELLIKLER for x, _ in l if x not in o.ISTEGE_BAGLI]

# yokluk ayarı: yalnızca açıkken sayfada; geçersiz değer yazılmaz. Telefondan fare / klavye başında sayılır
assert k.sistem()["yokluk"] is None; k.ozellik("yokluk", True); assert k.sistem()["yokluk"]["dk"] == 10
assert k.yokluk_ayar("dk", 5)["yokluk"]["dk"] == 5 and k.yokluk_ayar("dk", 7)["yokluk"]["dk"] == 5 and k.yokluk_ayar("isik", "kis")["yokluk"]["isik"] == "kis"
app.s["phone_mouse"] = True; k._fare = NS(isle=lambda olaylar: None, birak=lambda: None); km.izin_ekrani.acik = lambda: False
for is_ in (lambda: k.girdi([["m", 1, 1]]), k._klavye_izni):
    oyna(); gec(301); Y.adim(); assert Y.yok; is_(); Y.adim(); assert not Y.yok
oyna(); gec(301); Y.adim(); k.girdi([]); Y.adim(); assert Y.yok; k.ozellik("yokluk", False); app.s["phone_mouse"] = False
assert k.kipler()["oto"] == []

# ısı uyarısı ve oyun ışığı: kart ile Mod sekmesinin anahtarı ayrıdır, ikisinden biri kapanınca hemen durur
from studio import isi, oyun_isik as oi, wled
k.ozellik("isi_uyari", True); assert not isi.ISI.ayar["uyari"] and "isi_uyari" not in k.durum()["kapali"]
assert k.isi_ayar("uyari", True)["isi"]["uyari"] and isi.ISI.ayar["uyari"]; k.isi_ayar("uyari", False); assert not isi.ISI.ayar["uyari"] and "isi_uyari" not in k.durum()["kapali"]
k.isi_ayar("uyari", True); k.ozellik("isi_uyari", False); assert not isi.ISI.ayar["uyari"] and app.s["isi"]["uyari"]
k.isi_ayar("alt", 45); assert app.s["isi"]["uyari"] and not isi.ISI.ayar["uyari"]; k.ozellik("isi_uyari", True); assert isi.ISI.ayar["uyari"]; k.ozellik("isi_uyari", False)      # kaldığı yerden sürer
assert k.ozellik("oyun", True)["uyari"] == "" and not oi.OYUN._ayar["acik"]; k.oyun_isik("acik", True); k.ozellik("oyun", False)
assert "bulunamadı" in k.ozellik("oyun", True)["uyari"] and oi.OYUN._ayar["acik"]; _gizli = app.s["oyun_isik"]["anahtar"]      # sahte: CS2 kurulu değil
assert k.isiklar()["oyun"]["acik"] and k.ozellik("oyun", False)["uyari"] == "" and not oi.OYUN._ayar["acik"] and app.s["oyun_isik"]["anahtar"] == _gizli
k.oyun_isik("can", False); assert app.s["oyun_isik"]["acik"] and "oyun" in k.durum()["kapali"] and not oi.OYUN._ayar["acik"]; k.oyun_isik("acik", False); k.oyun_isik("can", True)

def izinsiz(*isler):
    for is_ in isler:
        try:
            is_(); assert False
        except PermissionError:
            pass
# tuş ızgarası: telefona verilmez, düzen silinmez
_duzen = k.deste(); assert k.durum(True)["deste"] == _duzen["imza"]
k.ozellik("izgara", False); d = k.durum(True); assert d["deste"] is None and d["ondeki"] is None and "izgara" in d["kapali"]
izinsiz(k.deste, lambda: k.deste_kaydet({"tuslar": []})); k.ozellik("izgara", True); assert k.deste() == _duzen
# WLED: ağda aranmaz, eklenmez. Efekt Atölyesi: düzenleyici kapanır
_ag = []; wled.bul = lambda: _ag.append(1) or []; wled.bilgi = lambda ip: _ag.append(ip)
k.ozellik("wled", False); assert k.wled_bul() == [] and "kapalı" in k.wled_ekle("192.168.1.5")["hata"] and not _ag
k.ozellik("wled", True); assert k.wled_bul() == [] and _ag == [1]
k.ozellik("atolye", False); assert "kapalı" in k.atolye_bilgi()["hata"]; k.ozellik("atolye", True); assert k.atolye_bilgi()["desenler"]

# Wallpaper Engine: ilk açılışta varsa soru yok; yokken gizli; sonradan kurulunca cevap verilene kadar sorulur
menu = lambda d: [p["id"] for p in d["sayfalar"]]
assert app.s["we_var"] is True and not k.durum()["we_sor"]
kutuphane.we_klasoru = lambda: ""
d = k.durum(); assert "duvar" not in menu(d) and not d["we"] and not d["we_sor"] and app.s["we_var"] is False
kutuphane.we_klasoru = lambda: "C:\\we"
d = k.durum(True); assert not d["we_sor"] and app.s["we_var"] is False       # telefon sormaz, bilgiyi harcamaz
d = k.durum(); assert d["we"] and d["we_sor"] and k.durum()["we_sor"] and "duvar" in menu(d)
k.we_yanit(False); d = k.durum(); assert not d["we_sor"] and "duvar" in d["kapali"] and "duvar" not in menu(d)
k.ozellik("duvar", True); assert "duvar" in menu(k.durum())

k.ipucu("gizli"); k.ipucu("bozuk"); assert k.durum()["ipucu"] == "gizli"

# kapanan paneller: hatırlanır, iki kez yazılmaz, bozuk ayar açılışı durdurmaz
assert D["katli_paneller"] == [] and k.durum()["katli"] == []
k.katla("ses:Uygulama sesleri", True); k.katla("ses:Uygulama sesleri", True); k.katla("fan:Fanlar", True)
assert k.durum()["katli"] == ["ses:Uygulama sesleri", "fan:Fanlar"] and D["katli_paneller"] == []
k.katla("fan:Fanlar", False); assert k.durum()["katli"] == ["ses:Uygulama sesleri"]
for bozuk in (None, 5, "ses", {"a": 1}):
    app.s["katli_paneller"] = bozuk; assert k.durum()["katli"] == [], bozuk

# Modlar: açık mod geri alınır, sonra bilgisayardan da telefondan da açılamaz
k.kip_ac("oyun"); assert not app.power and z.renkler
assert "kipler" in k.durum(True)
k.ozellik("modlar", False)
assert k.kipler()["acik"] is None and app.power and z.renkler == [] and "kipler" not in k.durum(True)
assert "hata" in k.kip_ac("oyun") and app.power
for is_ in (lambda: k.tel_kip_ac("oyun"), lambda: k.tel_kip_kaydet({"ad": "x"})):
    try:
        is_(); assert False
    except PermissionError:
        pass
k.ozellik("modlar", True); assert "hata" not in k.kip_ac("oyun") and k.kip_ac("oyun")["acik"] is None

# Ses: telefondan düzey ve çıkış cihazı; gizlenen cihaz listelenmez (o an kullanılan hariç), özellik kapalıyken hiçbiri çalışmaz
class SahteDuzey:
    yazilan = []
    durum = staticmethod(lambda: {"ana": {"duzey": 40, "sessiz": False}, "uygulamalar": []})
    ayarla = staticmethod(lambda *a: SahteDuzey.yazilan.append(a) or True)
secili = ["hop"]
ks.ses_duzey, ks.list_speakers = SahteDuzey, lambda: {"hop": "Hoparlör", "kulak": "Kulaklık", "mon": "Monitör"}
ks.default_speaker_id, ks.set_default_speaker = lambda: secili[0], lambda i: secili.__setitem__(0, i)
giris = ["m2"]; ks.list_mics = lambda: {"m1": "Mikrofon (Kulaklık)", "m2": "Mikrofon (Webcam)"}
ks.default_mic_id, ks.set_default_mic = lambda: giris[0], lambda i: giris.__setitem__(0, i)
app.s["audio_hidden"] = ["mon"]
ids = lambda d: [(c["id"], c["secili"]) for c in d["cihazlar"]]
assert k.durum(True)["ses"] and "ses" not in k.durum() and ids(k.ses_durum()) == [("hop", True), ("kulak", False)] and k.ses_durum()["ana"]["duzey"] == 40
r.AUDIO.rebind = False; assert ids(k.ses_cihaz("kulak")) == [("hop", False), ("kulak", True)]
secili[0] = "mon"; assert ids(k.ses_durum())[-1] == ("mon", True)
try:
    k.ses_cihaz("yok"); assert False
except ValueError:
    assert secili == ["mon"]
# çıkışlar izleyicinin son okumasından gelir; izleyici takıldıysa ya da ses onun görmediği cihazdaysa Windows'tan okunur
_oku, _say = ks.list_speakers, []; ks.list_speakers = lambda: _say.append(1) or _oku()
r.OUTPUTS.view = {"active": {"hop": "Hoparlör", "kulak": "Kulaklık"}, "cur": "hop", "off": set()}
secili[0] = "hop"; assert ids(k.ses_durum()) == [("hop", True), ("kulak", False)] and not _say
assert ids(k.ses_cihaz("kulak")) == [("hop", False), ("kulak", True)] and len(_say) == 1      # yalnızca seçimin denetimi
secili[0] = "mon"; assert ids(k.ses_durum())[-1] == ("mon", True) and len(_say) == 2
secili[0], r.OUTPUTS.error = "hop", "hata"; k.ses_durum(); assert len(_say) == 3
r.OUTPUTS.view = r.OUTPUTS.error = None; ks.list_speakers = _oku
# kulaklığın pili: Ses sayfasında ve telefonda; kapanınca görünmez, düzey yalnızca listeden seçilir
r.OUTPUTS.view = {"active": {"hop": "Hoparlör", "kulak": "Kulaklıklar (Arctis Nova 4)"}, "cur": "hop", "off": set()}
r.OUTPUTS.heads, r.OUTPUTS.pil = {"Arctis Nova 4": True}, {"Arctis Nova 4": (75, False, r.time.monotonic())}; secili[0] = "hop"
_p = lambda: ([d["pil"] for d in k.ses()["shown"] if d["active"]], [c["pil"] for c in k.ses_durum()["cihazlar"]], [p["yazi"] for p in k.ses_durum()["piller"]])
assert sorted(_p()[0]) == ["", "%75"] and _p()[1:] == (["", "%75"], ["%75"])
r.OUTPUTS.heads["Arctis Nova 4"] = False; assert set(_p()[0]) == {""} and _p()[1:] == (["", ""], ["Kapalı"])
assert k.ses()["pil_uyari"] == 25 and k.pil_uyari(10)["pil_uyari"] == 10 == k.pil_uyari(33)["pil_uyari"] and k.pil_uyari(0)["pil_uyari"] == 0
r.OUTPUTS.view, r.OUTPUTS.heads, r.OUTPUTS.pil = None, {}, {}
# aynı anda birden fazla çıkış: telefondan ve Ses sayfasından
secili[0], ks.sanal = "hop", lambda i: False
birlikte = lambda d: [c["id"] for c in d["cihazlar"] if c["birlikte"]]
assert birlikte(k.tel_birlikte("kulak", True)) == ["hop", "kulak"] and app.s["audio_ek"] == ["kulak"]
assert birlikte(k.tel_birlikte("hop", False)) == ["kulak"] == secili and "hata" in k.ses_birlikte("kulak", False)
secili[0] = "mon"
assert [g["secili"] for g in k.ses_durum()["girisler"]] == [False, True] and k.ses_giris("m1")["girisler"][0] == {"id": "m1", "ad": "Mikrofon (Kulaklık)", "secili": True}
try:
    k.ses_giris("yok"); assert False
except ValueError:
    assert giris == ["m1"]
assert k.ses_ayar("spotify.exe", 30, False) and SahteDuzey.yazilan == [("spotify.exe", 30, False)]
import base64, io; from PIL import Image
_b = io.BytesIO(); Image.new("RGBA", (1280, 720), "red").save(_b, "PNG"); _kp = ks.medya.kapak_adresi(_b.getvalue())      # şarkının resmi küçülür, oranı kalır; resim değilse boş
assert Image.open(io.BytesIO(base64.b64decode(_kp.split(",")[1]))).size == (320, 180) and ks.medya.kapak_adresi(b"") == ks.medya.kapak_adresi(b"<html>") == ""
ks.medya.calan = lambda: {"ad": "Şarkı"}; assert k.calan() == {"ad": "Şarkı"}
ks.medya.calan = lambda: {"ad": "Şarkı", "kapak": "data:x"}; _no = k.calan()["kapak_no"]; assert k.calan("eski")["kapak"] == "data:x" and k.calan(_no)["kapak"] is None      # aynı resim yeniden gitmez
# resmin rengi: beyaz zemin değil canlı renk seçilir ve beyaz yazı okunacak kadar koyulur; renksiz resimde gri, resim değilse boş
def _rk(zemin, serit):
    b = io.BytesIO(); i = Image.new("RGB", (90, 90), zemin); i.paste(serit, (0, 0, 90, 30)); i.save(b, "PNG"); return ks.medya.kapak_rengi(b.getvalue())
_kr = [int(_rk("white", "#57b0c4")[i:i + 2], 16) for i in (1, 3, 5)]; assert _kr[0] < _kr[1] < _kr[2] < 0xc4, _kr
_kr = _rk("white", "#eeeeee"); assert _kr[1:3] == _kr[3:5] == _kr[5:7] and int(_kr[1:3], 16) < 0x80 and _rk("black", "black") == "#000000" and ks.medya.kapak_rengi(b"<html>") == "", _kr
# çalan yer (başlıklar ve albüm bilgisi gerçek tarayıcıdan, 2026-12-27): sekme arkaya geçince son bilinen sürer, müzik çalar tarayıcı sanılmaz
_kn = lambda uyg, ad, album, *b: ks.medya.kaynak_bul(uyg, (ad, "S"), album, lambda: b); _ff, _v, _m = "308046B0AF4A39CB", "(5) Bir Video - YouTube — Mozilla Firefox", "YouTube Music — Mozilla Firefox"
assert _kn("SpotifyAB.SpotifyMusic_x!Spotify", "A", True, _m) == "spotify" and _kn("vlc.exe", "A", False, _m) == "" == _kn("Chrome", "A", True, "Haberler - Google Chrome")
assert _kn(_ff, "Bir Video", False, _m, _v) == "youtube" and _kn(_ff, "Sonraki Video", False, "Haberler") == "youtube" and _kn(_ff, "Şarkı", True, "Haberler") == ""
assert _kn(_ff, "Şarkı", True, _m) == "ytmusic" and _kn(_ff, "Şarkı", True, "Haberler") == "ytmusic" == _kn(_ff, "Klip", False, _m) and _kn(_ff, "Bir Video", False, _v) == "youtube"
# parçanın yeri: çalarken bildirildiği andan beri geçen süre eklenir, süreyi aşmaz; süre bilinmiyorsa 0
_z = lambda *a: tuple(ks.medya.zaman_hesapla(*a).values()); _an = int((1000 + 11644473600) * 1e7)
assert _z(0, 200 * 10**7, 50 * 10**7, _an, True, 1010) == (200, 60) and _z(0, 200 * 10**7, 50 * 10**7, _an, False, 1010) == (200, 50)
assert _z(0, 200 * 10**7, 50 * 10**7, _an, True, 9999) == (200, 200) and _z(0, 0, 5, 0, True, 9) == (0, 0)
# şarkı sözleri: video adları sadeleşir, süresi tutmayan kaydın zamanları kullanılmaz, yanlış şarkı gelmez (ağa çıkılmaz)
_sz = ks.sozler; assert _sz.sade("Grup - Parça (Official Video)", "GrupVEVO") == ("Parça", "Grup") and _sz.sade("Parça - 2011 Remaster", "Grup") == ("Parça", "Grup") and _sz.sade("Grup - Parça", "Kanal") == ("Grup - Parça", "Kanal")
_ky = {"duration": 100, "syncedLyrics": "[00:05.50] iki\n[00:01.00][01:02.00] bir\n[00:09.00]", "plainLyrics": "bir\n\niki"}
assert _sz.satirlar(_ky, 101) == [[1.0, "bir"], [5.5, "iki"], [9.0, ""], [62.0, "bir"]] and _sz.satirlar(_ky, 150) == [[None, "bir"], [None, ""], [None, "iki"]] and _sz.satirlar({}, 0) == []
_istek, _ara = [], _sz._ara
_sz._ara = lambda **s: _istek.append(s) or ([] if "track_name" in s and " - " in s["track_name"] else [{"duration": 300, "plainLyrics": "uzak"}, _ky])
assert k.sozler("Parça", "Grup", 100)[0] == [1.0, "bir"] and k.sozler("Grup - Parça", "Kanal", 100)[0] == [1.0, "bir"] and "q" in _istek[-1]
assert k.sozler("Parça", "", 200) == [] and k.sozler("", "", 0) == []; _sz._ara = _ara
k.ozellik("ses", False); assert not k.durum(True)["ses"]
for is_ in (k.ses_durum, k.calan, lambda: k.sozler("a", "b"), lambda: k.ses_ayar("ana", 5), lambda: k.ses_cihaz("hop"), lambda: k.tel_birlikte("hop", True), lambda: k.ses_giris("m2")):
    try:
        is_(); assert False
    except PermissionError:
        pass
_y = k.tel_yokla({"durum": "", "ses_durum": "", "calan": ""}); assert not _y["durum"][1]["ses"] and set(_y["ses_durum"]) == set(_y["calan"]) == {"hata"}      # tek istekte de
assert secili == ["mon"] and giris == ["m1"] and len(SahteDuzey.yazilan) == 1; k.ozellik("ses", True); app.s["audio_hidden"] = []

# Fan: süreç durur; cevap vermediyse uyarılır; kapalıyken telefon da yeniden açamaz
basla = []; r.FAN.start = lambda: basla.append(1); r.FAN.stop = lambda wait=3.0: False
assert "BIOS" in k.ozellik("fan", False)["uyari"] and not r.FAN.izin
assert "hata" in k.fan() and "hata" in k.fan_ayar("CPU Fan", {"mode": "Sabit"}) and not basla and "CPU Fan" not in app.s["fan_cfg"]
r.FAN.stop = lambda wait=3.0: True
app.s["fan_cfg"]["CPU Fan"] = {"mode": "Sabit", "pct": 50}
assert k.ozellik("fan", True)["uyari"] == "" and r.FAN.izin and basla           # ayarlı fan hemen sürer
assert k.ozellik("fan", False)["uyari"] == "" and app.s["fan_cfg"]["CPU Fan"]["pct"] == 50; k.ozellik("fan", True)

# Görev çubuğu, telefon, tuşlar: durur, açılınca kaldığı yerden sürer; ayarları aynı kalır
app.s.update(ttb_auto=True, phone_remote=True, phone_tokens=[{"ad": "T", "ozet": "x"}])
app.s["keys"] = r.KEYS.configure({"on": True, "profiles": [{"name": "V", "apps": [], "map": {"sc:1E": {"t": "key", "k": "sc:30"}}}]})
once = json.dumps([app.s[x] for x in ("ttb_auto", "phone_remote", "phone_tokens", "keys")])
k._telefon_kur(); cagri.clear()
for ad in ("gorev", "telefon", "tuslar"): assert k.ozellik(ad, False)["uyari"] == ""
assert cagri == ["ttb-", "tel-", "kural-"] and not r.KEYS.on
assert "hata" in k.gorev_calistir(True) and k.telefon_ac(True)["hata"] and k._telefon_kur() is None and len(cagri) == 3
for ad in ("gorev", "telefon", "tuslar"): assert k.ozellik(ad, True)["uyari"] == ""
assert cagri[3:] == ["ttb+", "kural+", "tel+"] and r.KEYS.on
assert once == json.dumps([app.s[x] for x in ("ttb_auto", "phone_remote", "phone_tokens", "keys")])
r.guvenlik_duvari = lambda ac: False                                            # kural geri eklenemedi: sessiz kalmaz
k.ozellik("telefon", False); assert "duvar" in k.ozellik("telefon", True)["uyari"]
r.guvenlik_duvari = lambda ac: True

# Farenin ek düğme haritası: kapalıyken açılışta yazılmaz, açılınca yeniden yazılır
yazilan = []; r.restore_buttons = lambda keys: yazilan.append(keys)
k.ozellik("tuslar", False); app._restore_buttons(); time.sleep(0.1); assert yazilan == []
k.ozellik("tuslar", True); assert bekle(app, lambda: yazilan == [app.s["keys"]])
app.s.update(ttb_auto=False, phone_remote=False); cagri.clear()
for ad in ("gorev", "telefon"): k.ozellik(ad, False); k.ozellik(ad, True)
assert cagri == [], cagri                                                       # kullanılmayan özellik için iş yapılmaz
def patla(): raise OSError("dolu")
km.gorev_cubugu.kapat = patla; app.s["ttb_auto"] = True
assert "dolu" in k.ozellik("gorev", False)["uyari"] and "gorev" in app.s["kapali"]
app.s["ttb_auto"] = False

# RAM ışıkları: RAM'e yazılmaz, sahneden kalkar; seçimi, yeri, grubu ve modu durur
dram = lambda: any(z["dtype"] == "DRAM" for z in app.zone_info)
ramz = next(z["zid"] for z in app.zone_info if z["dtype"] == "DRAM"); app.zone_modes[ramz] = app.mode_key
hal = lambda: json.dumps([sorted(app.sel), sorted(app.layout.items()), app.zone_modes, app.layout_groups], default=str)
def yazma():
    with srv.lock: return sum(e[1] == 3 for e in srv.log)
once = hal(); k.ozellik("ram", False)
assert bekle(app, lambda: not dram()) and app.zone_info
time.sleep(0.3); n = yazma(); time.sleep(2.5); assert yazma() == n              # değişmeyen kare de 2 sn'de bir yazılırdı
k.ozellik("ram", True); assert bekle(app, dram) and hal() == once
assert bekle(app, lambda: yazma() > n)

app._quit(); time.sleep(0.3)
assert not hatalar, hatalar
print("ÖZELLİK TESTİ OK"); sys.stdout.flush()
os._exit(0)
