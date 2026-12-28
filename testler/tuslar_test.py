"""13.5 tuş atamaları ve makrolar: kimlikler, doğrulama, atama / tekrar / bırakma, makro modları, kayıt, profiller, köprü."""
import json, os, sys, tempfile, time, types
_KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_KOK, "program", "dosyalar"))
import rgb_studio as r

A, B, C = "sc:1E", "sc:30", "sc:2E"
giden, acilan = [], []
K = r.KeyMap()
K.send = lambda kod, bas: giden.append((kod, bas))
K.launch = acilan.append
K.app = lambda: "oyun.exe"


def bekle():                       # kuyruk boşalsın, makrolar bitsin
    K.q.join()
    for _ in range(200):
        if not K.playing: break
        time.sleep(0.01)
    K.q.join()


# --- 1) kimlikler: fiziksel yer; sağ Shift düzeltilir, tarama kodu olmayan tuş sanal kodla
assert r.key_id(0x41, 0x1E, 0) == A and r.key_id(0x0D, 0x1C, 1) == "sc:E01C" and r.key_id(0xA1, 0x36, 1) == "sc:36"
assert r.key_id(0xB3, 0, 0) == "vk:B3"

# --- 2) doğrulama: bilinmeyen kimlik, sol tık, olmayan makro atılır; ilk profilin programı olmaz; bekleme sınırlanır
t = r.clean_keys({"on": 1, "macros": [{"name": " m ", "mode": "x", "steps": [{"k": A, "d": 1, "w": 10 ** 9}, {"k": "rm -rf", "d": 1}]}, {"name": "m"}, {"name": ""}],
                  "profiles": [{"name": "", "apps": ["a.exe"], "map": {A: {"t": "key", "k": B}, "mouse:left": {"t": "off"}, "zzz": {"t": "off"},
                                                                       C: {"t": "macro", "m": "yok"}, "sc:10": {"t": "run", "p": "  "}, "sc:11": {"t": "boş"}}},
                               {"name": "Oyun", "apps": ["C:\\Oyun\\OYUN.exe", ""], "map": {B: {"t": "macro", "m": "m"}}}, "çöp"]})
assert t["on"] is True and [m["name"] for m in t["macros"]] == ["m"] and t["macros"][0]["mode"] == "once"
assert t["macros"][0]["steps"] == [{"k": A, "d": True, "w": r.MAX_WAIT_MS}]
assert t["profiles"][0] == {"name": "Profil 1", "apps": [], "map": {A: {"t": "key", "k": B}}, "dev": {}}
assert t["profiles"][1]["apps"] == ["oyun.exe"] and t["profiles"][1]["map"] == {B: {"t": "macro", "m": "m"}}
assert r.clean_keys(None) == {"on": False, "profiles": [{"name": "Varsayılan", "apps": [], "map": {}, "dev": {}}], "macros": [], "extra": []}
assert r.clean_keys(r.DEFAULTS["keys"]) == r.clean_keys(None)

# --- 3) kapalıyken ve atanmamış tuşta hiçbir şey yutulmaz
K.configure({"on": False, "profiles": [{"map": {A: {"t": "key", "k": B}}}]})
assert not K.needed() and K.event(A, True) is False and K.event(A, False) is False
K.app = lambda: ""
K.configure({"on": True, "macros": [{"name": "bir", "mode": "once", "steps": [{"k": B, "d": True, "w": 0}, {"k": B, "d": False, "w": 5}]},
                                    {"name": "tut", "mode": "hold", "steps": [{"k": C, "d": True, "w": 0}, {"k": C, "d": False, "w": 2}]},
                                    {"name": "gecis", "mode": "toggle", "steps": [{"k": C, "d": True, "w": 1}]}],
             "profiles": [{"name": "V", "map": {A: {"t": "key", "k": B}, "sc:10": {"t": "off"}, "sc:11": {"t": "macro", "m": "bir"},
                                                "sc:12": {"t": "macro", "m": "tut"}, "sc:13": {"t": "macro", "m": "gecis"},
                                                "sc:14": {"t": "run", "p": "C:\\x.exe"}, "wheel:up": {"t": "key", "k": "vk:AF"},
                                                "mouse:x1": {"t": "key", "k": "mouse:left"}}},
                          {"name": "Oyun", "apps": ["oyun.exe"], "map": {A: {"t": "key", "k": C}}}]})
assert K.needed() and K.active_name == "V" and K.event("sc:22", True) is False

# --- 4) başka tuş: bas, otomatik tekrar, bırak; kapalı tuş yutulur ama bir şey gönderilmez
assert K.event(A, True) and K.event(A, True) and K.event(A, False); bekle()
assert giden == [(B, True), (B, True), (B, False)], giden
assert K.event(A, False) is False                                    # yutulmamış bırakış olduğu gibi geçer
giden.clear(); assert K.event("sc:10", True) and K.event("sc:10", False); bekle(); assert giden == []
# fare hedefi tekrar basılmaz; tekerlek bir bas-bırak sayılır
assert K.event("mouse:x1", True) and K.event("mouse:x1", True) and K.event("mouse:x1", False); bekle()
assert giden == [("mouse:left", True), ("mouse:left", False)], giden
giden.clear(); assert K.event("wheel:up", True); bekle(); assert giden == [("vk:AF", True), ("vk:AF", False)] and not K.held

# --- 5) profil basılıyken değişse de bırakış basıştaki eylemi kullanır; program bir kez açılır
giden.clear(); K.event(A, True); K.pick_profile("OYUN.EXE"); assert K.active_name == "Oyun"
K.event(A, False); bekle(); assert giden == [(B, True), (B, False)], giden
giden.clear(); K.event(A, True); K.event(A, False); bekle(); assert giden == [(C, True), (C, False)]
assert K.event("sc:10", True) is False                              # bu profilde o tuş atanmamış
K.pick_profile("baska.exe"); assert K.active_name == "V"
K.event("sc:14", True); K.event("sc:14", True); K.event("sc:14", False); bekle(); assert acilan == ["C:\\x.exe"]

# program açılamazsa kuyruk sürer, neden günlüğe bir kez yazılır
r.LOG_DIR = tempfile.mkdtemp(prefix="rgb_tus_log_")
def _acilmaz(yol): raise FileNotFoundError(yol)
K.launch = _acilmaz
for _ in range(3): K.q.put(({"t": "run", "p": "yok.exe"}, True, False))
bekle(); K.launch = acilan.append
_g = "".join(open(os.path.join(r.LOG_DIR, f), encoding="utf-8").read() for f in os.listdir(r.LOG_DIR))
assert _g.count("(tuş ataması)") == 1 and "FileNotFoundError: yok.exe" in _g, _g
# --- 6) makrolar: bir kez / basılıyken tekrarla (bırakınca basılı tuş kalmaz) / geçiş
giden.clear(); K.event("sc:11", True); K.event("sc:11", True); K.event("sc:11", False); bekle()
assert giden == [(B, True), (B, False)], giden
giden.clear(); K.event("sc:12", True); time.sleep(0.15); assert "tut" in K.playing; K.event("sc:12", False); bekle()
assert len(giden) >= 4 and giden[0] == (C, True) and giden[-1] == (C, False) and "tut" not in K.playing
assert sum(b for _, b in giden) == sum(not b for _, b in giden), "basılı tuş kaldı"
giden.clear(); K.event("sc:13", True); K.event("sc:13", False); time.sleep(0.1); assert "gecis" in K.playing
K.event("sc:13", True); K.event("sc:13", False); bekle(); assert "gecis" not in K.playing and giden[-1] == (C, False)

# --- 6b) telefondan (deste.py): kısayol sırayla basılır, ters sırayla bırakılır; makro atamalar kapalıyken de çalışır
giden.clear(); K.combo(["sc:1D", "sc:2A", "sc:32"])
assert giden == [("sc:1D", True), ("sc:2A", True), ("sc:32", True), ("sc:32", False), ("sc:2A", False), ("sc:1D", False)], giden
_g = K.send; giden.clear()
def _bozuk(kod, bas):
    _g(kod, bas)
    if bas and kod == "sc:2A": raise OSError
K.send = _bozuk
try: K.combo(["sc:1D", "sc:2A", "sc:32"]); assert False
except OSError: assert giden == [("sc:1D", True), ("sc:2A", True), ("sc:2A", False), ("sc:1D", False)], giden      # basılı tuş kalmaz
K.send = _g
assert r.combo_codes("sc:1D+sc:32") == ["sc:1D", "sc:32"] and not any(map(r.combo_codes, ("", None, "mouse:left", "wheel:up", "sc:1D+çöp", "+".join([A] * 6))))
r.set_layout("tr_q"); _l = [a for _, a in r.combo_keys()]; r.set_layout("")
assert _l[:9] == ["Ctrl", "Shift", "Alt", "Windows", "A", "B", "C", "Ç", "D"] and _l.index("I") + 1 == _l.index("İ") and _l.index("Z") + 1 == _l.index("0") and "F12" in _l
_eski = {"on": True, "macros": list(K.macros.values()), "profiles": K.profiles}
K.configure({"on": False, "macros": [{"name": "tut", "mode": "hold", "steps": [{"k": A, "d": True, "w": 5}, {"k": A, "d": False, "w": 5}]},
                                     {"name": "bir", "mode": "once", "steps": [{"k": B, "d": True, "w": 100}, {"k": B, "d": False, "w": 0}]}]})
giden.clear(); assert K.play("tut") is True; time.sleep(.1); assert K.play("tut") is False; bekle()
n = len(giden); assert n and giden[-1] == (A, False); time.sleep(.1); assert len(giden) == n and not K.playing
giden.clear(); assert K.play("bir") is K.play("bir") is True; bekle(); assert giden == [(B, True), (B, False)], giden      # üst üste başlamaz
K.TEL_SN = .1; assert K.play("tut"); time.sleep(.3); assert not K.playing and giden[-1] == (A, False)      # telefon koptu: kendiliğinden durur
try: K.play("yok"); assert False
except ValueError: pass
K.configure(_eski)

# --- 7) makro kaydı: tuşlar yutulur, tekrar yazılmaz, bırakılmayan tuş sonda bırakılır; kayıttan önce basılan geçer
K.event(A, True); K.record_start(); assert K.needed()
assert K.event(A, False) is True                                     # basışı yutulmuştu: bırakışı kayda girmez, atanan tuş bırakılır
assert K.event(B, True) and K.event(B, True); time.sleep(0.05); assert K.event(B, False) and K.event(C, True)
assert K.event("wheel:up", True) is False and K.event("sc:22", False) is False
s = K.record_stop()
assert [(x["k"], x["d"]) for x in s] == [(B, True), (B, False), (C, True), (C, False)], s
assert s[0]["w"] == 0 and 30 <= s[1]["w"] <= 400 and K.rec is None and not K.held
K.record_start(); K.rec_until = 0; assert K.event("sc:22", True) is False; K.record_stop()      # süre doldu: klavye kilitli kalmaz

# --- 8) kanca: kendi gönderdiğimiz (enjekte) olaylar ve fare hareketi yok sayılır
D = types.SimpleNamespace
giden.clear()
assert K.keyboard(0x100, D(vkCode=0x41, scanCode=0x1E, flags=0x10)) is False
assert K.keyboard(0x100, D(vkCode=0x41, scanCode=0x1E, flags=0)) is True and K.keyboard(0x101, D(vkCode=0x41, scanCode=0x1E, flags=0x80)) is True
assert K.mouse(0x200, D(mouseData=0, flags=0)) is False and K.mouse(0x20B, D(mouseData=1 << 16, flags=1)) is False
assert K.mouse(0x20B, D(mouseData=1 << 16, flags=0)) is True and K.mouse(0x20C, D(mouseData=1 << 16, flags=0)) is True
assert K.mouse(0x20A, D(mouseData=120 << 16, flags=0)) is True and K.mouse(0x20A, D(mouseData=(-120 & 0xFFFF) << 16, flags=0)) is False
assert K.mouse(0x201, D(mouseData=0, flags=0)) is False and K.keyboard(0x100, None) is False        # sol tık; bozuk veri tuşu yutmaz
bekle(); assert giden == [(B, True), (B, False), ("mouse:left", True), ("mouse:left", False), ("vk:AF", True), ("vk:AF", False)], giden

# --- 8b) cihaza özel atama (13.6): yutulan basışın Raw Input iletisi gelmez (13.23), cihaz takılı cihazlardan bilinir
TAK = {"klavye": [("1038:161C", "K")], "fare": [("1038:183C", "F")]}; K.devices = lambda: TAK
H = "hid:1038:183C:FFC0:0100"
t = r.clean_keys({"profiles": [{"map": {H: {"t": "key", "k": B}}, "dev": {"1038:161C": {A: {"t": "key", "k": C}, "mouse:left": {"t": "off"}}, "çöp": {A: {"t": "off"}}, "1111:2222": {}}}],
                  "extra": [{"k": H, "name": " DPI ", "kind": "fare", "x": 7, "y": "a"}, {"k": H, "name": "iki"}, {"k": "sc:64", "dev": "1038:161C", "x": .25, "y": .5}, {"k": "x"}, {"k": "mouse:left"}]})
assert t["profiles"][0]["dev"] == {"1038:161C": {A: {"t": "key", "k": C}}} and t["profiles"][0]["map"] == {H: {"t": "key", "k": B}}
assert t["extra"] == [{"k": H, "name": "DPI", "kind": "fare", "dev": "1038:183C", "x": 1.0, "y": None},                # cihaz düğmesinin cihazı adından
                      {"k": "sc:64", "name": "sc:64", "kind": "klavye", "dev": "1038:161C", "x": .25, "y": .5}]
K.configure({"on": True, "extra": t["extra"], "profiles": [{"map": {"sc:10": {"t": "key", "k": B}, H: {"t": "key", "k": "vk:B3"}},
                                                            "dev": {"1038:161C": {A: {"t": "key", "k": C}, "sc:10": {"t": "off"}, "wheel:up": {"t": "key", "k": B}}}}]})
assert K.need_raw() and K.hid_keys == {H} and K.dev_keys == {A, "sc:10", "wheel:up"}
giden.clear(); assert K.event(A, True) and K.event(A, True) and K.event(A, False); bekle()                                     # tek klavye: Raw Input'a gerek yok
assert giden == [(C, True), (C, True), (C, False)], giden
TAK["klavye"].append(("1111:2222", "K2")); K.scan(); giden.clear()                                                            # iki klavye: yutulmaz, Raw Input'tan çalışır
assert K.event(A, True) is False; K.raw("1111:2222", A, True); assert K.event(A, False) is False; K.raw("1111:2222", A, False); bekle(); assert giden == [], giden
assert K.event(A, True) is False; K.raw("1038:161C", A, True); assert K.event(A, False) is False; K.raw("1038:161C", A, False); bekle()
assert giden == [(C, True), (C, False)], giden
assert K.event("sc:10", True) is False; K.raw("1111:2222", "sc:10", True); K.event("sc:10", False); K.raw("1111:2222", "sc:10", False); bekle()      # öteki cihazda genel atama
assert giden[2:] == [(B, True), (B, False)] and not K.held and not K.raw_held, giden
TAK["klavye"].pop()
# farenin F13-F24 gönderen düğmesi (Rival 5): program arka plandayken, yani yalnızca kancadan; birden çok klavye olsa da
K.configure({"on": True, "profiles": [{"map": {}, "dev": {"1038:183C": {"sc:66": {"t": "key", "k": "vk:B3"}}}}]}); giden.clear()
assert K.event("sc:66", True) and K.event("sc:66", False); bekle(); assert giden == [("vk:B3", True), ("vk:B3", False)], giden
# aynı kodu gönderen iki fare: tuşları ayrı kayıttır, öteki farenin basışı ilkinin atamasını çalıştırmaz
iki = r.clean_keys({"on": True, "extra": [{"k": "sc:66", "name": "5", "kind": "fare", "dev": d} for d in ("1038:183C", "1038:184C", "1038:184C")],
                    "profiles": [{"map": {}, "dev": {"1038:183C": {"sc:66": {"t": "key", "k": "vk:B3"}}}}]})
assert [x["dev"] for x in iki["extra"]] == ["1038:183C", "1038:184C"], iki["extra"]
K.configure(iki); giden.clear()
for d in ("1038:184C", "1038:183C"):
    assert K.event("sc:66", True) is False; K.raw(d, "sc:66", True); K.event("sc:66", False); K.raw(d, "sc:66", False); bekle()
    assert giden == ([] if d == "1038:184C" else [("vk:B3", True), ("vk:B3", False)]), (d, giden)
K.configure({"on": True, "extra": t["extra"], "profiles": [{"map": {"sc:10": {"t": "key", "k": B}, H: {"t": "key", "k": "vk:B3"}}}]})
# cihaz düğmesi (HID raporu): yutulamaz, ataması çalışır; tanılama: tuşlar yutulur, tuş ve cihazı görülür
giden.clear(); K.hid(H); K.hid(H); K.hid("hid:1038:183C:FFC0:0200"); bekle()                                                 # bas / bırak iki rapor: bir kez çalışır
assert giden == [("vk:B3", True), ("vk:B3", False)], giden
# kancaya hiç gelmeyen basış (bazı farelerin yan düğmeleri) Raw Input'tan çalışır; kanca gördüyse çift olmaz
K.configure({"on": True, "profiles": [{"map": {"mouse:x1": {"t": "key", "k": B}}, "dev": {"1038:183C": {"mouse:x2": {"t": "key", "k": C}}}}]})
assert K.need_raw(); giden.clear()
K.raw("1038:183C", "mouse:x2", True); K.raw("1038:183C", "mouse:x2", False); K.raw("1038:161C", "mouse:x2", True); K.raw("1038:161C", "mouse:x2", False)
K.raw("1038:183C", "mouse:x1", True); K.event("mouse:x1", True); K.raw("1038:183C", "mouse:x1", False); K.event("mouse:x1", False); bekle()
assert giden == [(C, True), (C, False), (B, True), (B, False)] and not K.raw_held and not K.held, giden
assert any("kancaya gelmedi" in x for _, x in K.trace)
K.configure({"on": True, "extra": t["extra"], "profiles": [{"map": {H: {"t": "key", "k": "vk:B3"}}}]})
K.detect_start(); assert K.event("sc:22", True) is True and K.seen == ("sc:22", None)
K.raw("1038:161C", "sc:22", True); assert K.seen == ("sc:22", "1038:161C")
K.hid(H); assert K.seen[0] == "sc:22"; K.seen = None; K.hid(H); assert K.seen == (H, "1038:183C")
K.event("sc:22", False); K.detect_stop(); giden.clear(); bekle(); assert K.rec is None and not K.detect and giden == []
assert r.path_id(r"\?\HID#VID_1038&PID_183C&MI_00#8&1") == "1038:183C" and r.path_id("HID#{1124}_VID&0002046d_PID&b342") == "046D:B342" and r.path_id("ACPI#PNP0303") == "0000:0000"
K.configure({"on": True, "profiles": [{"map": {A: {"t": "key", "k": B}}}]}); assert not K.need_raw()

# --- kanca: gerçek iş parçacığı ve ileti döngüsü; Windows'un çağrısı elle yapılır, tuş basılmaz
import ctypes, threading
from studio import kanca as Kn
_olay, _bit = [], threading.Event()
def _vk(v, sc=0, fl=0): return Kn._Tus(v, sc, fl, 0, 77)
def _al(*o):
    if o[1] in (0x87, 0x86, 0x1015F, 2): _olay.append(o)
    if o[1] == 0x86: _bit.set()
kl = Kn.Kanca(Kn.KLAVYE, lambda m, d: d.ek == 77 and d.vkCode == 0x85, _al); ms_ = Kn.Kanca(Kn.FARE, lambda m, d: 1 / 0 if m == 0x200 else False, _al)
_ara = sys.getswitchinterval(); kl.start(); ms_.start()
assert round(sys.getswitchinterval(), 6) == .001                                  # kanca açıkken Python sırayı daha sık devreder
_ver = lambda k, m, d: k._cagri(0, m, ctypes.addressof(d))
assert _ver(kl, 0x100, _vk(0x85)) == 1                                           # yutulan: Windows'a da olaya da gitmez
assert _ver(ms_, 0x200, Kn._Fare(mouseData=0)) != 1                              # hareket süzgece hiç uğramaz
_ver(ms_, 0x20B, Kn._Fare(mouseData=2 << 16)); ms_.stop(); ms_.join(3)
for v in (_vk(0x87), _vk(0xE7, 0x15F), _vk(0x86)): assert _ver(kl, 0x100, v) != 1
assert _bit.wait(3) and not ms_.is_alive() and sorted(_olay) == sorted([(0x20B, 2), (0x100, 0x87), (0x100, 0x1015F), (0x100, 0x86)]), _olay
assert round(sys.getswitchinterval(), 6) == .001                                            # biri kapandı, öteki açık
kl.stop(); kl.join(3); assert not kl.is_alive() and sys.getswitchinterval() == _ara
assert (Kn.tus(0x1015F).char, Kn.tus(0x7C).name, Kn.tus(0x41).name, Kn.tus(0x41).vk) == ("ş", "f13", None, 0x41)
class _Bozuk:                                  # kanca kurulamazsa hata yazılır ve her karede değil 5 sn'de bir denenir
    say = 0
    def __init__(s, *a): _Bozuk.say += 1
    def start(s): raise OSError("yok")
    def stop(s): pass
    def is_alive(s): return False
from studio import tepkiler as Tp
Tp.Kanca, _I = _Bozuk, r.InputHooks(); _I.start()
for _ in range(20): _I.start(); _I.drain()
assert "dinlenemedi" in _I.error and _Bozuk.say == 4, (_I.error, _Bozuk.say)      # ilk kurulum + bir yeniden deneme, ikişer kanca
Tp.Kanca = Kn.Kanca

# --- 9) köprü: sayfa bütün yapıyı yollar, ayara yazılır, yeniden açılınca geri gelir
r.SETTINGS_FILE = os.path.join(tempfile.gettempdir(), "rgb_tuslar_test.json")
for f in (r.SETTINGS_FILE, r.SETTINGS_FILE + ".yedek"):
    if os.path.exists(f): os.remove(f)
r.INPUT.start = lambda: None                                         # gerçek kanca kurulmaz
r.KEYS.send = lambda *a: None
app = r.App()
k = r.Kopru(app)
assert "tuslar" in [p["id"] for p in k.durum()["sayfalar"]]
v = k.tuslar(["sc:1E"]); json.dumps(v)
assert v["acik"] is False and v["profiller"] == [{"name": "Varsayılan", "apps": [], "map": {}, "dev": {}}] and v["ekler"] == [] and set(v["cihazlar"]) == {"klavye", "fare"} and len(v["medya"]) == 7 and len(v["modlar"]) == 3
v = k.tuslar_kaydet({"acik": True, "makrolar": [{"name": "m", "mode": "hold", "steps": [{"k": A, "d": True, "w": 5}]}],
                     "profiller": [{"name": "Varsayılan", "map": {A: {"t": "macro", "m": "m"}, "mouse:left": {"t": "off"}}}]})
assert v["acik"] and v["profiller"][0]["map"] == {A: {"t": "macro", "m": "m"}} and r.KEYS.on and r.KEYS.active == v["profiller"][0]["map"]
v["makrolar"] = []; v = k.tuslar_kaydet(v)                           # makro silindi: ataması düşer
assert v["profiller"][0]["map"] == {} and not r.KEYS.needed()
k.tuslar_kaydet({"acik": True, "profiller": [{"name": "V", "map": {A: {"t": "key", "k": "vk:B3"}}}]})
app._save_now()
assert json.load(open(r.SETTINGS_FILE, encoding="utf-8"))["keys"]["profiles"][0]["map"] == {A: {"t": "key", "k": "vk:B3"}}
assert k.makro_kayit(True) == {} and r.KEYS.rec == [] and k.makro_kayit(False) == [] and r.KEYS.rec is None
r.INPUT.start_raw = lambda: None
v = k.tuslar_kaydet({"acik": True, "ekler": [{"k": "sc:64", "name": "F13", "kind": "klavye"}], "profiller": [{"name": "V", "map": {}, "dev": {"1038:161C": {"sc:64": {"t": "off"}}}}]})
assert v["ekler"] == [{"k": "sc:64", "name": "F13", "kind": "klavye", "dev": "", "x": None, "y": None}] and v["profiller"][0]["dev"] == {"1038:161C": {"sc:64": {"t": "off"}}}
assert k.tus_tani(True) == {} and k.tus_tani_durum() == {} and r.KEYS.detect
r.LOG_DIR = tempfile.mkdtemp(); assert "Olaylar:" in open(k.tus_kayit(), encoding="utf-8").read()
r.KEYS.raw("1038:161C", A, True); assert k.tus_tani_durum() == {"k": A, "cihaz": "1038:161C"} and k.tus_tani(False) == {} and not r.KEYS.detect
# 13.8: "DPI değiştir" eylemi, DPI paketi, köprü
assert r.clean_keys({"on": True, "profiles": [{"name": "a", "map": {"mouse:x1": {"t": "dpi"}}}]})["profiles"][0]["map"] == {"mouse:x1": {"t": "dpi"}}
hit = []; r.KEYS.dpi = lambda: hit.append(1) or 800
r.KEYS._do({"t": "dpi"}, True, False); r.KEYS._do({"t": "dpi"}, False, False); r.KEYS._do({"t": "dpi"}, True, True); assert hit == [1]
import studio.dpi as D
assert D.packet("1038:183C", [400, 800, 1600, 3200], 1)[:8].hex() == "002d040104091226" and len(D.packet("1038:183C", [18000], 0)) == 65
assert D.clean_dpi({"1038:183C": {"levels": [500, 99999, "7"], "sel": 9}, "0000:0000": {"levels": [800]}}) == {"1038:183C": {"levels": [500, 18000, 100], "sel": 0}}
calls = []; D.write = lambda *a, **kw: calls.append((a, kw))
assert "dpi" in k.dpi_kaydet("1038:183C", [500, 1600], 1) and calls == [(("1038:183C", [500, 1600], 1), {"save": True})]
assert app.s["dpi"] == {"1038:183C": {"levels": [500, 1600], "sel": 1}} and "hata" in k.dpi_kaydet("1038:183C", [], 0)
assert D.next_level(app.s) == 500 and calls[-1] == (("1038:183C", [500, 1600], 0), {}) and app.s["dpi"]["1038:183C"]["sel"] == 0
assert isinstance(k.tuslar()["dpi"], list)
# 13.10: DPI düğmesinin raporu kademelere göre değişir; kimlik raporun sabit başı, eski kayıt ona taşınır
L, C = "hid:1038:183C:FFC1:00ad02001f2c0000", "hid:1038:183C:FFC1:00ad"
cf = r.clean_keys({"on": True, "profiles": [{"name": "a", "map": {L: {"t": "dpi"}}}], "extra": [{"k": L, "name": "dpi", "kind": "fare"}]})
assert cf["profiles"][0]["map"] == {C: {"t": "dpi"}} and cf["extra"][0]["k"] == C and r.INPUT._hid_button("hid:1038:183C:FFC1:00ad02011f280000") == C
r.KEYS.configure({"on": True, "profiles": [{"name": "a", "map": {C: {"t": "dpi"}}}]}); hit.clear(); r.KEYS.hid(C); time.sleep(0.1); assert hit == []
# Rival 3'ün kendi DPI düğmesi de durum raporudur: "DPI değiştir" atanınca Rival 5'in kademesini değiştirmesin
R3 = r.canon_key("hid:1038:184C:FFC0:001b000201121b00"); assert R3 == "hid:1038:184C:FFC0:001b"
r.KEYS.configure({"on": True, "profiles": [{"name": "a", "map": {R3: {"t": "dpi"}}}]}); r.KEYS.hid(R3); time.sleep(0.1); assert hit == []
r.KEYS.configure({"on": True, "profiles": [{"name": "a", "map": {C: {"t": "key", "k": "sc:1E"}}}]}); got = []; r.KEYS.send = lambda *a: got.append(a)
r.KEYS.hid(C); time.sleep(0.2); assert got == [("sc:1E", True), ("sc:1E", False)], got
r.KEYS.send = lambda *a: None
assert r.react_color([(255, 255, 255), (139, 92, 246)], 0, [(255, 255, 255), (78, 0, 255)]) == (139, 92, 246)
assert r.react_color([(255, 255, 255), (139, 92, 246)], 0, [(0, 0, 255)]) == (255, 255, 255) and r.react_color([(9, 9, 9)], 3, None) == (9, 9, 9)
bp = D.buttons_packet("1038:183C")       # 13.9: ek düğmeler F13-F15, ötekiler fabrika değeri
assert len(bp) == 65 and bp[:3].hex() == "002a01" and bp[2 + 0x19:2 + 0x1B].hex() == "5168" and bp[2 + 0x23:2 + 0x25].hex() == "516a"
assert bp[2 + 0x28] == 0x30 and bp[2 + 0x2D] == 0x31 and bp[2 + 0x32] == 0x32 and bp[2 + 0x14] == 5 and not any(bp[57:])
sent = []; D._send = lambda *a: sent.append(a)
assert k.fare_dugme_ac("1038:183C") == {} and sent == [("1038:183C", [bp], True)] and "hata" in k.fare_dugme_ac("0000:0000")
got = []                                  # 13.12: kancanın görmediği basış Raw Input'tan aynı yola girer; gördüğü girmez
I = r.INPUT; I.on_press, I.on_release = (lambda k: got.append(("b", k))), (lambda k: got.append(("k", k)))
I.hook_seen = 0.0; I._raw_key(0xA0, True); I._raw_key(0x41, False)
assert got[0][0] == "b" and got[0][1].name == "shift" and got[1][0] == "k" and got[1][1].vk == 0x41, got
I.hook_seen = time.monotonic(); I._raw_key(0xA0, True); assert len(got) == 2
# --- klavye düzeni (13.21): yazılar, ISO / ANSI, tepkinin ve ışıkların yeri
from studio import tuslar as T
from studio.tepkiler import key_candidates, led_label
assert all(len(x[2]) == len(T._LAYOUT_SCANS) == 48 for x in T.LAYOUTS.values()), {n: len(x[2]) for n, x in T.LAYOUTS.items()}
d = k.klavye_duzeni("tr_q", ["sc:1A", "sc:2B", "sc:56", "sc:34"])
assert d["duzen"] == "tr_q" and d["iso"] and d["etiketler"] == {"sc:1A": "Ğ", "sc:2B": ",", "sc:56": "<", "sc:34": "Ç"} and app.s["kb_layout"] == "tr_q"
assert led_label(";") == "Ş" and led_label("#") == "," and led_label("caps lock") == "caps lock" and key_candidates(None, 0x2B)[0] == "#"
def sutunlar():                                # ABD matrisi + matriste olmayan ISO tuşları (Apex 5 gibi)
    ad = ["Key: A", "Key: '", "Key: Enter", "Key: Left Shift", "Key: Z", "Key: #", "Key: \\ (ISO)"]
    z = types.SimpleNamespace(type=types.SimpleNamespace(name="MATRIX"), leds=[types.SimpleNamespace(name=x) for x in ad],
                              matrix_map=[[0, None, 1, 2, None], [3, None, 4, None, None]])
    return r.matrix_columns(z)[2]
assert sutunlar() == [0, 2, 4, 0, 2, 3, 1]     # ISO: # Enter'ın yerinde, Enter bir sağda
NS = types.SimpleNamespace                     # basılan tuş -> ışık adı (Türkçe Q seçiliyken)
assert key_candidates(NS(name=None, vk=0x51, char='q'))==['q']
assert key_candidates(NS(name=None, vk=0xBA, char='ş'))==[';']          # Türkçe Q: ş tuşu fiziksel ; konumu
assert key_candidates(NS(name="shift_r", vk=None))==['right shift']
# 13.20: tarama kodu varsa fiziksel yer geçerli (Türkçe Q: virgül Enter'ın solunda, ö ABD virgülünün yerinde)
assert key_candidates(NS(name=None, vk=0xBC, char=','), 0x2B)[0]=="#" and key_candidates(NS(name=None, vk=0xBF, char='ö'), 0x33)==[","]
assert key_candidates(NS(name="home", vk=None), 0x47)[0]=="number pad 7" and key_candidates(NS(name="home", vk=None), 0xE047)==["home"]
L=lambda n: NS(name="Key: "+n)
mz=NS(type=NS(name="MATRIX"), leds=[L("Escape"),L("'"),L("Enter"),L("Left Shift"),L("Z"),L("#"),L("\\ (ISO)")], matrix_map=[[0,None,None],[None,1,2],[3,None,4]])
mc=r.matrix_columns(mz); assert (mc[2][5],mc[3][5],mc[2][6],mc[3][6])==(2,1,1,2), mc      # haritada olmayan ISO tuşları komşusunun yanında
assert key_candidates(NS(name="f5", vk=None))==['f5']
assert r.norm_led_name("Key: Left Shift")=="left shift"
assert k.klavye_duzeni("us")["iso"] is False and key_candidates(None, 0x2B)[0] == "\\ (ansi)" and sutunlar()[2] == 3
assert k.klavye_duzeni("uydurma")["duzen"] == "" and app.s["kb_layout"] == ""
# özellik kapalı (ozellikler.py): atamalar çalışmaz, kullanıcının ayarı "açık" kalır
_a = {"on": True, "profiles": [{"name": "V", "apps": [], "map": {A: {"t": "key", "k": B}}}]}
r.KEYS.izin = False; _c = r.KEYS.configure(_a); assert _c["on"] and not r.KEYS.on and not r.KEYS.needed() and not r.KEYS.need_raw()
r.KEYS.izin = True; r.KEYS.configure(_c); assert r.KEYS.on and r.KEYS.needed()
r.KEYS.configure(None)
app._quit() if hasattr(app, "_quit") else None
print("TUŞLAR TESTİ OK", flush=True)
os._exit(0)
