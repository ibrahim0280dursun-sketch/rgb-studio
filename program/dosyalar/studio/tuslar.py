"""Tuş atamaları ve makrolar (13.5): klavye tuşu / fare düğmesi başka tuşa, medya tuşuna, makroya ya da programa
atanır ya da kapatılır; öndeki uygulamaya göre profil seçilir.

Kanca tepkiler.InputHooks'taki kanca.Kanca'dır (süzgeci): `KEYS.keyboard` / `KEYS.mouse` True
dönerse basış Windows'a iletilmez. Kanca içinde yalnızca karar verilir; tuş gönderme, program açma ve makro ayrı iş
parçacığındadır (kanca yavaşlarsa Windows onu düşürür). Gönderilen tuşlar "enjekte" işaretli gelir ve yok sayılır.

Kimlikler: "sc:1E" (tarama kodu = tuşun fiziksel yeri; E0 önekliler "sc:E01C"), "vk:B3" (sanal tuş: medya tuşları),
"mouse:left|right|middle|x1|x2", "wheel:up|down", "hid:VVVV:PPPP:SAYFA:rapor" (ham_girdi: Windows'a tuş olarak
gelmeyen cihaz düğmesi; yalnızca atamanın kaynağı olur, yutulamaz: atanan iş düğmenin kendi işine EK çalışır).
Ayar ("keys"): {"on", "profiles": [{"name", "apps": ["oyun.exe"], "map": {kimlik: eylem}, "dev": {"VVVV:PPPP":
{kimlik: eylem}}}], "macros": [{"name", "mode": once|hold|toggle, "steps": [{"k": kimlik, "d": basıldı mı,
"w": önceki adımdan sonra beklenen ms}]}], "extra": [{"k": kimlik, "name", "kind": "klavye"|"fare"}]}
"dev": yalnızca o cihazda (ham_girdi.path_id) geçerli atamalar; "map"in önüne geçer. Kanca basışın hangi cihazdan
geldiğini bilmez, yutulan basış da Raw Input'a hiç gelmez: cihaz `owner` ile bulunur, bulunamazsa tuş yutulmaz ve atama
Raw Input'tan (`raw`) çalışır. "extra": tuş tanılamayla eklenen, çizimde olmayan tuşlar ("dev": hangi cihazın tuşu, "x" / "y": çizimdeki yeri 0–1).
Kancaya hiç gelmeyen düğme (bazı farelerin yan düğmeleri) Raw Input'tan çalıştırılır ({"t": "raw"}; yutulamaz).
`trace`: son olaylar (basış, kaynak, gönderilen tuş); Tuşlar sayfasındaki "Olay kaydı" dosyaya yazar.
Eylem: {"t": "key", "k": kimlik} | {"t": "macro", "m": ad} | {"t": "run", "p": yol} | {"t": "off"} | {"t": "dpi"}
(farenin sıradaki DPI kademesi: `KEYS.dpi`, uygulama bağlar).
İlk profil varsayılandır; öndeki pencerenin exe adı başka bir profilin "apps" listesindeyse o profil geçerli olur.

Bağlı olduğu modüller: ham_girdi (takılı cihazlar), medya (medya tuşu gönderilirken), kayit (hata olunca)
"""
import os
import queue
import re
import sys
import threading
import time
from collections import deque

from .ham_girdi import input_devices

KEY_MEDIA = (("vk:B3", "⏯  Oynat / duraklat"), ("vk:B0", "⏭  Sonraki parça"), ("vk:B1", "⏮  Önceki parça"),
         ("vk:B2", "⏹  Durdur"), ("vk:AD", "🔇  Sesi kapat / aç"), ("vk:AE", "🔉  Sesi kıs"), ("vk:AF", "🔊  Sesi aç"))
MACRO_MODES = (("once", "Bir kez çalışsın"), ("hold", "Basılı tuttukça tekrarlasın"), ("toggle", "Basınca başlasın, yine basınca dursun"))
MAX_WAIT_MS, MAX_STEPS = 60000, 500
_CODE = re.compile(r"^(sc:(E0)?[0-9A-F]{2}|vk:[0-9A-F]{2}|mouse:(left|right|middle|x1|x2)|wheel:(up|down))$")
_SOURCE = re.compile(_CODE.pattern[:-2] + r"|hid:[0-9A-F]{4}:[0-9A-F]{4}:[0-9A-F]{4}:[0-9a-f]{2,16})$")     # atanabilen
_DEVICE = re.compile(r"^[0-9A-F]{4}:[0-9A-F]{4}$")
HID_GAP = 0.3                 # cihaz düğmesi (HID) bu süre içinde yeniden tetiklenmez: bas / bırak iki ayrı rapor gönderebilir
DEVICE_WAIT = 0.04            # Raw Input'tan gelen basış, kancanın görüp görmediği belli olsun diye bu kadar bekletilir (sn)
_EXTRA_KEYS = frozenset({*(f"sc:{n:02X}" for n in range(0x64, 0x6F)), "sc:76"})      # F13–F24: klavyelerde yok, farelerin ek düğmeleri
_MOUSE_MSG = {0x204: ("mouse:right", True), 0x205: ("mouse:right", False),
              0x207: ("mouse:middle", True), 0x208: ("mouse:middle", False)}
_MOUSE_SEND = {"mouse:left": (2, 4, 0), "mouse:right": (8, 0x10, 0), "mouse:middle": (0x20, 0x40, 0),
               "mouse:x1": (0x80, 0x100, 1), "mouse:x2": (0x80, 0x100, 2)}     # (bas, bırak, mouseData)


def key_id(vk, sc, ext):
    """Kancadaki tuşun kimliği (fiziksel yer). Sağ Shift kancada "genişletilmiş" işaretli gelir; düzeltilir."""
    if vk == 0xA1:
        return "sc:36"
    if not sc:
        return f"vk:{vk & 0xFF:02X}"
    return f"sc:{'E0' if ext else ''}{sc & 0xFF:02X}"


# Durum raporu gönderen düğmeler: rapor düğmeden başka şey de taşır (Rival 5 DPI düğmesi: kademe sayısı, etkin sıra ve
# kademelerin baytları; kademeler değişince rapor da değişir, eski kimlikle eşleşmez). Kimlik raporun sabit başıdır (13.10).
_STATUS = ("hid:1038:183C:FFC1:00ad", "hid:1038:184C:FFC0:001b", "hid:1038:184C:FF00:001b")     # Rival 5; Rival 3 (iki üretici koleksiyonu)


def canon_key(k):
    k = str(k)
    return next((p for p in _STATUS if k.startswith(p)), k)


# telefondaki kısayol tuşunda seçilebilenler; harf ve işaretlerin yazısı klavye düzenine göre (key_labels)
COMBO_MODS = (("sc:1D", "Ctrl"), ("sc:2A", "Shift"), ("sc:38", "Alt"), ("sc:E05B", "Windows"))
_COMBO_KEYS = (("sc:1C", "Enter"), ("sc:39", "Boşluk"), ("sc:0F", "Tab"), ("sc:01", "Esc"), ("sc:0E", "Geri sil"), ("sc:E053", "Delete"),
               ("sc:E048", "Yukarı"), ("sc:E050", "Aşağı"), ("sc:E04B", "Sol"), ("sc:E04D", "Sağ"), ("sc:E047", "Home"), ("sc:E04F", "End"),
               ("sc:E049", "Page Up"), ("sc:E051", "Page Down"), ("sc:E052", "Insert"), ("sc:E037", "Print Screen"),
               *((f"sc:{k:02X}", f"F{i}") for i, k in enumerate((*range(0x3B, 0x45), 0x57, 0x58), 1)))


def combo_codes(d):
    """"sc:1D+sc:32" -> kodlar; geçersizse []: 1-5 klavye tuşu, fare ve tekerlek yok."""
    codes = d.split("+") if isinstance(d, str) else []
    return codes if len(codes) <= 5 and all(_CODE.fullmatch(c) and c.startswith(("sc:", "vk:")) for c in codes) else []


def combo_keys():
    """Telefonda seçilebilen tuşlar [[kod, ad]]: önce Ctrl, Shift, Alt, Windows; sonra harfler, sonra ötekiler."""
    codes = [f"sc:{sc:02X}" for sc in _LAYOUT_SCANS]
    labels = [[c, a.replace("i", "İ").upper() if a != "ß" else a] for c, a in key_labels(codes).items()]      # Windows ç, ş, i'yi küçük verir
    order = "ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ0123456789"
    return [*map(list, COMBO_MODS), *sorted(labels, key=lambda x: order.find(x[1]) % 99), *map(list, _COMBO_KEYS)]


def _clean_action(a, macros):
    if not isinstance(a, dict):
        return None
    t = a.get("t")
    if t == "key" and _CODE.match(str(a.get("k"))):
        return {"t": "key", "k": a["k"]}
    if t == "macro" and a.get("m") in macros:
        return {"t": "macro", "m": a["m"]}
    if t == "run" and str(a.get("p") or "").strip():
        return {"t": "run", "p": str(a["p"]).strip()}
    return {"t": t} if t in ("off", "dpi") else None


def clean_keys(cfg):
    """Ayardan / sayfadan gelen yapıyı doğrular: bilinmeyen kimlik, silinmiş makroya atama ve sol tık ataması atılır
    (sol tık kapatılırsa program fareyle düzeltilemez)."""
    cfg = cfg if isinstance(cfg, dict) else {}
    macros = []
    for m in cfg.get("macros") or []:
        name = str(m.get("name") or "").strip()[:40] if isinstance(m, dict) else ""
        if not name or any(x["name"] == name for x in macros):
            continue
        steps = [{"k": s["k"], "d": bool(s.get("d")), "w": max(0, min(int(s.get("w") or 0), MAX_WAIT_MS))}
                 for s in (m.get("steps") or [])[:MAX_STEPS] if isinstance(s, dict) and _CODE.match(str(s.get("k")))]
        macros.append({"name": name, "mode": m.get("mode") if m.get("mode") in dict(MACRO_MODES) else "once", "steps": steps})
    names = {m["name"] for m in macros}
    clean_map = lambda mp: {k: a for k, a in ((canon_key(k), _clean_action(a, names)) for k, a in (mp if isinstance(mp, dict) else {}).items())
                            if a and _SOURCE.match(str(k)) and k != "mouse:left"}
    profiles = []
    for p in cfg.get("profiles") or []:
        if not isinstance(p, dict):
            continue
        dev = {d: m for d, m in ((d, clean_map(m)) for d, m in (p.get("dev") or {}).items()) if m and _DEVICE.match(str(d))}
        apps = [] if not profiles else sorted({os.path.basename(str(x)).strip().lower() for x in p.get("apps") or [] if str(x).strip()})
        profiles.append({"name": str(p.get("name") or "").strip()[:40] or f"Profil {len(profiles) + 1}", "apps": apps,
                         "map": clean_map(p.get("map")), "dev": dev})
    if not profiles:
        profiles = [{"name": "Varsayılan", "apps": [], "map": {}, "dev": {}}]
    extra = []
    for x in cfg.get("extra") or []:
        x = {**x, "k": canon_key(x.get("k"))} if isinstance(x, dict) else x
        if isinstance(x, dict) and _SOURCE.match(str(x.get("k"))) and x["k"] != "mouse:left":
            dev = ":".join(x["k"].split(":")[1:3]) if x["k"].startswith("hid:") else x.get("dev")
            dev = dev if _DEVICE.match(str(dev)) else ""
            if any(e["k"] == x["k"] and e["dev"] == dev for e in extra):       # iki cihaz aynı kodu gönderebilir: ayrı tuşlardır
                continue
            pos = [max(0.0, min(1.0, float(v))) if isinstance(v, (int, float)) else None for v in (x.get("x"), x.get("y"))]
            extra.append({"k": x["k"], "name": str(x.get("name") or "").strip()[:40] or x["k"],
                          "kind": "fare" if x.get("kind") == "fare" else "klavye",
                          "dev": dev, "x": pos[0], "y": pos[1]})
    return {"on": bool(cfg.get("on")), "profiles": profiles, "macros": macros, "extra": extra}


_types = None


# medya / ses tuşları: APPCOMMAND numarası. Tuş olarak gönderilince öndeki pencere yutabiliyor (yalnızca medya
# uygulaması öndeyken çalışıyordu); kabuğa komut olarak gidince Windows'un o anki medya oturumuna ulaşır (13.8)
_APPCMD = {"vk:AD": 8, "vk:AE": 9, "vk:AF": 10, "vk:B0": 11, "vk:B1": 12, "vk:B2": 13, "vk:B3": 14}


def _media(code, native):
    """Medya tuşu: önce Windows'un medya oturumuna doğrudan komut, oturum yoksa kabuğa (13.20)."""
    import ctypes
    from . import medya
    if not medya.send(code, native):
        shell = ctypes.windll.user32.FindWindowW("Shell_TrayWnd", None)
        ctypes.windll.user32.PostMessageW(shell, 0x319, shell, _APPCMD[code] << 16)      # WM_APPCOMMAND


def girdi_turleri():
    """SendInput yapıları (KEYBDINPUT, MOUSEINPUT, birleşim, INPUT); ilk çağrıda kurulur."""
    global _types
    import ctypes
    if _types is None:
        from ctypes import wintypes as W

        class KI(ctypes.Structure):
            _fields_ = [("wVk", W.WORD), ("wScan", W.WORD), ("dwFlags", W.DWORD), ("time", W.DWORD), ("extra", ctypes.c_size_t)]

        class MI(ctypes.Structure):
            _fields_ = [("dx", W.LONG), ("dy", W.LONG), ("mouseData", W.DWORD), ("dwFlags", W.DWORD), ("time", W.DWORD),
                        ("extra", ctypes.c_size_t)]

        class U(ctypes.Union):
            _fields_ = [("ki", KI), ("mi", MI)]

        class IN(ctypes.Structure):
            _fields_ = [("type", W.DWORD), ("u", U)]
        _types = (KI, MI, U, IN)
    return _types


def send_key(code, down, native=False):
    """Tuşu / fare düğmesini Windows'a gönderir (SendInput). Tarama koduyla gönderilir: oyunlar da görür.
    native: basılan düğme aynı medya komutunu kendisi de gönderiyor (medya.send)."""
    if not sys.platform.startswith("win"):
        return
    import ctypes
    if code in _APPCMD:
        if down:                     # ayrı iş parçacığı: uygulamanın cevabı beklenirken öteki tuşlar durmasın
            threading.Thread(target=_media, args=(code, native), name="medya", daemon=True).start()
        return
    KI, MI, U, IN = girdi_turleri()
    code = {"sc:45": "vk:13", "sc:E045": "vk:90"}.get(code, code)      # Pause / Num Lock: tarama kodları karışık, sanal tuşla
    kind, _, val = str(code).partition(":")
    if kind == "sc":
        n = int(val, 16)
        inp = IN(1, U(ki=KI(0, n & 0xFF, 8 | (1 if n > 0xFF else 0) | (0 if down else 2), 0, 0)))
    elif kind == "vk":
        inp = IN(1, U(ki=KI(int(val, 16), 0, 1 | (0 if down else 2), 0, 0)))
    elif kind == "wheel":
        if not down:
            return
        inp = IN(0, U(mi=MI(0, 0, (120 if val == "up" else -120) & 0xFFFFFFFF, 0x800, 0, 0)))
    elif code in _MOUSE_SEND:
        d, u, data = _MOUSE_SEND[code]
        inp = IN(0, U(mi=MI(0, 0, data, d if down else u, 0, 0)))
    else:
        return
    ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(IN))


# Seçilebilen klavye düzenleri: (ad, ISO mu, tuş yazıları). ISO: iki satırlık Enter, sol Shift'in yanında fazladan tuş;
# ANSI (ABD): tek satırlık Enter, üstünde \. Yazılar _LAYOUT_SCANS sırasındadır.
_LAYOUT_SCANS = (0x29, *range(0x02, 0x0E), *range(0x10, 0x1C), *range(0x1E, 0x29), 0x2B, 0x56, *range(0x2C, 0x36))
LAYOUTS = {
    "tr_q": ("Türkçe Q", True, '"1234567890*-QWERTYUIOPĞÜASDFGHJKLŞİ,<ZXCVBNMÖÇ.'),
    "tr_f": ("Türkçe F", True, "+1234567890/-FGĞIODRNHPQWUİEAÜTKMLYŞX<JÖVCÇZSB.,"),
    "us": ("QWERTY (ABD)", False, "`1234567890-=QWERTYUIOP[]ASDFGHJKL;'\\\\ZXCVBNM,./"),
    "uk": ("QWERTY (İngiltere)", True, "`1234567890-=QWERTYUIOP[]ASDFGHJKL;'#\\ZXCVBNM,./"),
    "de": ("QWERTZ (Almanca)", True, "^1234567890ß´QWERTZUIOPÜ+ASDFGHJKLÖÄ#<YXCVBNM,.-"),
    "fr": ("AZERTY (Fransızca)", True, "²1234567890)=AZERTYUIOP^$QSDFGHJKLMÙ*<WXCVBN,;:!"),
}
_ANSI_LANGS = {0x0409, 0x0404, 0x0804, 0x0412}      # ABD, Çince, Korece: bu dillerde klavyeler ANSI
_layout = ""                                         # ayar "kb_layout"; "": Windows'un düzeni


def set_layout(k):
    """Klavye düzenini seçer; geçersizse kendiliğinden. Uygulanan anahtarı döndürür."""
    global _layout
    _layout = k if k in LAYOUTS else ""
    return _layout


def layout_iso():
    """Klavye ISO mu (iki satırlık Enter)? Seçim yoksa Windows'un klavye diline göre."""
    if _layout:
        return LAYOUTS[_layout][1]
    if not sys.platform.startswith("win"):
        return True
    import ctypes
    u = ctypes.windll.user32
    u.GetKeyboardLayout.restype = ctypes.c_void_p
    return (u.GetKeyboardLayout(0) or 0) & 0xFFFF not in _ANSI_LANGS


def key_labels(codes):
    """Harf / işaret tuşlarının seçili (yoksa Windows'un o anki) klavye düzenindeki yazısı ({"sc:1A": "Ğ"})."""
    if _layout:
        table = {f"sc:{sc:02X}": ch for sc, ch in zip(_LAYOUT_SCANS, LAYOUTS[_layout][2])}
        return {c: table[c] for c in codes if c in table}
    out = {}
    if not sys.platform.startswith("win"):
        return out
    try:
        import ctypes
        u = ctypes.windll.user32
        u.GetKeyboardLayout.restype = ctypes.c_void_p
        u.MapVirtualKeyExW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
        hkl = u.GetKeyboardLayout(0)
        for c in codes:
            ch = u.MapVirtualKeyExW(u.MapVirtualKeyExW(int(c[3:], 16), 1, hkl), 2, hkl) & 0xFFFF
            if ch > 32:
                out[c] = chr(ch)
    except Exception:
        pass
    return out


def klavye_yazilari():
    """Ek ekrandaki klavyenin yazıları: {"sc:03": ["2", "'", "£"]} (yalın, Shift, AltGr). Tuşlar Windows'a tarama koduyla gittiği
    için seçili çizim düzenine (`_layout`) değil, Windows'un düzenine bakılır."""
    if not sys.platform.startswith("win"):
        return {}
    import ctypes
    u = ctypes.WinDLL("user32")
    u.GetKeyboardLayout.restype = ctypes.c_void_p
    u.MapVirtualKeyExW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
    u.ToUnicodeEx.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_char_p, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_uint, ctypes.c_void_p]
    hkl, out = u.GetKeyboardLayout(0), {}

    def yazi(sc, *basili):
        buf = ctypes.create_unicode_buffer(8)
        n = u.ToUnicodeEx(u.MapVirtualKeyExW(sc, 1, hkl), sc, bytes(128 * (i in basili) for i in range(256)), buf, 8, 4, hkl)      # 4: klavyenin durumunu bozma
        return buf[0] if n and buf[0] > " " else ""                # n < 0: ölü tuş (^)
    for sc in _LAYOUT_SCANS:
        out[f"sc:{sc:02X}"] = [yazi(sc), yazi(sc, 0x10), yazi(sc, 0x11, 0x12)]
    return out


def foreground_exe():
    """Öndeki pencerenin program adı ("oyun.exe"); okunamazsa ""."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import ctypes
        from ctypes import wintypes as W
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = W.HWND
        u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
        pid = W.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        return exe_adi(pid.value) if pid.value else ""
    except Exception:
        return ""


class KeyMap:
    TEL_SN = 60                      # telefondan başlatılan tekrarlı makro en çok bu kadar sürer (bağlantı kopabilir)

    def __init__(self):
        self.lock = threading.Lock()     # makro başlatma: kanca ve telefon ayrı iş parçacıkları
        self.combo_lock = threading.Lock()   # iki kısayolun tuşları birbirine karışmasın
        self.on = False
        self.profiles = clean_keys(None)["profiles"]
        self.macros = {}             # ad -> makro
        self.active = {}             # geçerli profilin atamaları
        self.active_dev = {}         # geçerli profilin cihaza özel atamaları: cihaz -> {kimlik: eylem}
        self.dev_keys = frozenset()  # cihaza özel ataması olan kimlikler (bunların cihazı beklenir)
        self.hid_keys = frozenset()  # tanılamayla eklenmiş cihaz düğmeleri (tepkiler._hid_button raporları bunlara eşler)
        self.shared = frozenset()    # birden çok cihaza eklenmiş tuşlar (ikisi de F13 gönderen iki fare)
        self.devices = input_devices     # takılı klavyeler / fareler (testler değiştirir)
        self.sole = {}               # türünün takılı tek cihazı: {"klavye": kimlik, "fare": kimlik}
        self.hook_at = {}            # kimlik -> kancada son görüldüğü an (Raw Input'tan çalıştırma çift olmasın)
        self.raw_held = {}           # yalnızca Raw Input'tan görülen basışlar: kimlik -> eylem
        self.hid_at = {}             # cihaz düğmesi -> son tetiklendiği an
        self.trace = deque(maxlen=80)    # son olaylar: (zaman, metin)
        self.detect = False          # tuş tanılama açık mı
        self.seen = None             # tanılamada görülen son tuş: (kimlik, cihaz ya da None)
        self.active_name = ""
        self.held = {}               # yutulan basışlar: kimlik -> basış anındaki eylem (bırakınca aynısı uygulanır)
        self.rec = None              # makro kaydı: [(kimlik, basıldı, zaman)]; None: kayıt yok
        self.rec_down = set()
        self.rec_until = 0.0         # kayıt en çok 2 dk tuşları yutar (pencere kapanmadan kalırsa klavye kilitlenmesin)
        self.playing = {}            # çalışan makro -> durdurma işareti
        self.q = queue.Queue()
        self.send = send_key             # testler değiştirir
        self.izin = True                 # özellik kapatıldıysa False (ozellikler.py): atamalar durur, ayar değişmez
        self.app = foreground_exe
        self.launch = getattr(os, "startfile", None)
        self.dpi = None                  # "DPI değiştir" eylemi (uygulama bağlar: dpi.next_level)
        self.thread = None

    def configure(self, cfg):
        cfg = clean_keys(cfg)
        self.profiles, self.macros = cfg["profiles"], {m["name"]: m for m in cfg["macros"]}
        self.hid_keys = frozenset(x["k"] for x in cfg["extra"] if x["k"].startswith("hid:"))
        codes = [x["k"] for x in cfg["extra"]]
        self.shared = frozenset(k for k in codes if codes.count(k) > 1)
        self.on = cfg["on"] and self.izin
        self.stop_all()                                   # ayar değişti: çalışan makrolar durur
        self.pick_profile()
        self.scan()
        if self.needed():
            self.start()
        return cfg

    def needed(self):
        """Kanca gerekli mi (tepkiler.INPUT.start): atama varsa ya da makro kaydediliyorsa."""
        return self.rec is not None or (self.on and any(p["map"] or p["dev"] for p in self.profiles))

    def need_raw(self):
        """Raw Input gerekli mi (tepkiler.INPUT.start_raw): cihaza özel atama, cihaz düğmesi (hid:) ya da fare düğmesi
        (kancaya gelmeyen yan düğmeler Raw Input'tan çalışır) varsa."""
        return self.on and any(p["dev"] or any(k.startswith(("hid:", "mouse:")) for k in p["map"]) for p in self.profiles)

    def start(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, name="tuslar", daemon=True)
            self.thread.start()

    def pick_profile(self, exe=None):
        p = self.profiles[0]
        if len(self.profiles) > 1:
            exe = (self.app() if exe is None else exe).lower()
            p = next((x for x in self.profiles[1:] if exe and exe in x["apps"]), p)
        self.active, self.active_name, self.active_dev = p["map"], p["name"], p["dev"]
        self.dev_keys = frozenset(k for m in p["dev"].values() for k in m)

    def lookup(self, kid, dev):
        return self.active_dev.get(dev, {}).get(kid) or self.active.get(kid)

    # ---- Raw Input (ham_girdi iş parçacığı): basış hangi cihazdan geldi ----
    def note(self, text):
        self.trace.append((time.time(), text))

    def raw(self, dev, kid, down):
        now = time.monotonic()
        if down:
            if self.detect and not kid.startswith("wheel"):
                self.seen = (kid, dev)
        # kancaya hiç gelmeyen basış buradan çalıştırılır (iş parçacığı kancanın görmediğinden emin olunca)
        if self.on and self.rec is None and (kid in self.raw_held or self.lookup(kid, dev)):      # bırakış basış işlenmeden de gelebilir
            self.start()
            self.q.put(({"t": "raw", "k": kid, "dev": dev, "at": now}, down, False))
            if kid.startswith("wheel"):
                self.q.put(({"t": "raw", "k": kid, "dev": dev, "at": now}, False, False))

    def hid(self, name):
        """Windows'a tuş olarak gelmeyen cihaz düğmesi (HID raporu) basıldı. Yutulamaz; ataması varsa çalışır."""
        dev = ":".join(name.split(":")[1:3])
        if self.detect:
            if self.seen is None or self.seen[0].startswith("hid:"):      # gerçek tuşun yanında gelen rapor onu ezmesin
                self.seen = (name, dev)
            return
        act = self.lookup(name, dev) if self.on else None
        if act and act["t"] == "dpi" and name in _STATUS:        # farenin kendi DPI düğmesi kademeyi zaten değiştirdi
            return self.note(f"cihaz düğmesi {name}: fare kademeyi kendi değiştirdi")
        now = time.monotonic()
        fresh = now - self.hid_at.get(name, 0) > HID_GAP
        self.note(f"cihaz düğmesi {name}: {'atama yok' if not act else 'çalıştı' if fresh else 'yinelenen rapor, atlandı'}")
        if act and fresh:
            self.hid_at[name] = now
            rep = name.rsplit(":", 1)[-1]
            if act.get("k") == "vk:B3" and ":000C:" in name and "cd" in (rep[:2], rep[2:4]):      # farenin kendi Oynat düğmesi
                act = {**act, "native": True}
            self.start()
            self.q.put((act, True, False))
            self.q.put((act, False, False))

    def scan(self):
        self.sole = {tur: l[0][0] for tur, l in self.devices().items() if len(l) == 1} if any(p["dev"] for p in self.profiles) else {}

    def owner(self, kid):
        """Kancada görülen basışın cihazı; belli değilse None. Raw Input'a sorulamaz: kanca bir basışı yutunca Windows
        onun Raw Input iletisini hiç göndermez (13.23'te ölçüldü; atama yalnızca kancanın çağrılmadığı, programın
        penceresi öndeyken çalışıyordu)."""
        if kid in _EXTRA_KEYS:
            devs = [d for d, m in self.active_dev.items() if kid in m]
            return devs[0] if len(devs) == 1 and kid not in self.shared else None
        dev = self.sole.get("fare" if kid.startswith(("mouse:", "wheel:")) else "klavye")
        return dev if kid in self.active_dev.get(dev, ()) else None

    # ---- kanca (hızlı olmalı; hata olursa tuş olduğu gibi geçer) ----
    def keyboard(self, msg, data):
        try:
            if not (self.on or self.held or self.rec is not None) or data.flags & 0x12:      # kapalı / kendi gönderdiğimiz
                return False
            return self.event(key_id(data.vkCode, data.scanCode, data.flags & 1), msg in (0x100, 0x104))
        except Exception:
            return False

    def mouse(self, msg, data):
        try:
            if msg == 0x200 or not (self.on or self.held or self.rec is not None) or data.flags & 3:
                return False
            if msg in _MOUSE_MSG:
                kid, down = _MOUSE_MSG[msg]
            elif msg in (0x20B, 0x20C):
                kid, down = f"mouse:x{(data.mouseData >> 16) & 3}", msg == 0x20B
            elif msg == 0x20A:
                kid, down = ("wheel:down" if (data.mouseData >> 16) & 0x8000 else "wheel:up"), True
            else:
                return False
            return self.event(kid, down)
        except Exception:
            return False

    def event(self, kid, down):
        """Fiziksel basış / bırakış. True: Windows'a iletilmesin."""
        if down:
            self.hook_at[kid] = time.monotonic()
        if not down and kid in self.held:                 # yutulmuş basışın bırakışı (kayıt başlasa, ayar değişse de)
            self.q.put((self.held.pop(kid), False, False))
            return True
        if self.rec is not None and time.monotonic() < self.rec_until:
            if kid.startswith("wheel"):
                return False
            if self.detect and down and (self.seen is None or self.seen[0] != kid):   # Raw Input gelirse cihazı da yazar
                self.seen = (kid, None)
            if down:
                if kid not in self.rec_down:              # basılı tutmanın otomatik tekrarı yazılmaz
                    self.rec_down.add(kid)
                    self.rec.append((kid, True, time.monotonic()))
                return True
            if kid not in self.rec_down:                  # kayıttan önce basılmıştı: bırakışı olduğu gibi geçer
                return False
            self.rec_down.discard(kid)
            self.rec.append((kid, False, time.monotonic()))
            return True
        if not down:
            return False
        if kid in self.held:
            self.q.put((self.held[kid], True, True))      # otomatik tekrar
            return True
        act = self.active.get(kid) if self.on else None
        if self.on and kid in self.dev_keys:
            dev = self.owner(kid)
            if dev is None:
                # shortcut: aynı tuş birden çok cihazda varsa tuş yutulmaz (cihazı ancak öyle öğrenilir), atama Raw
                # Input'tan çalışır ve tuşun kendisi de öndeki programa gider; gerekirse sürücü düzeyinde süzgeç
                self.hook_at.pop(kid, None)
                return False
            act = self.lookup(kid, dev)
        if not act:
            return False
        self.note(f"kanca {kid}: yutuldu")
        if kid.startswith("wheel"):                       # tekerleğin bırakışı yok
            self.q.put((act, True, False))
            self.q.put((act, False, False))
            return True
        self.held[kid] = act
        self.q.put((act, True, False))
        return True

    # ---- iş parçacığı ----
    def _run(self):
        last = scanned = 0.0
        while True:
            try:
                item = self.q.get(timeout=0.5)
            except queue.Empty:
                item = None
            if item:
                try:
                    self._do(*item)
                except Exception as e:
                    from .kayit import bir_kez          # kayit → ayarlar → tuslar: yukarıda alınırsa döngü olur
                    bir_kez(("KeyMap", type(e).__name__), "tuş ataması")
                self.q.task_done()
            now = time.monotonic()
            if len(self.profiles) > 1 and now - last > 0.5:
                last = now
                self.pick_profile()
            if now - scanned > 5:       # sonradan takılan / çıkarılan klavye ve fare
                scanned = now
                self.scan()

    def _do(self, act, down, repeat):
        t = act.get("t")
        if t == "raw":                                    # kanca görmediyse (DEVICE_WAIT içinde) atama buradan çalışır
            k = act["k"]
            if not down:
                held = self.raw_held.pop(k, None)
                return self._do(held, False, False) if held else None
            time.sleep(max(0.0, act["at"] + DEVICE_WAIT - time.monotonic()))
            found = self.lookup(k, act["dev"])
            if not found or self.hook_at.get(k, 0) > act["at"] - DEVICE_WAIT:
                return
            self.note(f"ham girdi {k} ({act['dev']}): kancaya gelmedi, buradan çalıştı")
            repeat = k in self.raw_held
            self.raw_held[k] = found
            return self._do(found, True, repeat)
        if t == "key":
            if not repeat or act["k"].startswith(("sc:", "vk:")):       # fare düğmesi tekrar basılmaz
                if not repeat:
                    self.note(f"  gönderildi {act['k']} {'bas' if down else 'bırak'}")
                self.send(act["k"], down, *([True] if act.get("native") else []))
        elif t == "run":
            if down and not repeat and self.launch:
                self.launch(act["p"])
        elif t == "dpi":
            if down and not repeat and self.dpi:
                self.note(f"  DPI: {self.dpi()}")
        elif t == "macro" and not repeat:
            self._macro(act["m"], down)

    def _macro(self, name, down):
        m, stop = self.macros.get(name), self.playing.get(name)
        if not m:
            return
        if not down:
            if m["mode"] == "hold" and stop:
                stop.set()
            return
        if stop:                                          # çalışıyor: "toggle" durdurur, ötekiler üst üste başlamaz
            if m["mode"] == "toggle":
                stop.set()
            return
        self._macro_start(name, m)

    def _macro_start(self, name, m):
        """Makroyu başlatır ve durdurma işaretini verir; zaten çalışıyorsa None."""
        with self.lock:
            if name in self.playing:
                return None
            stop = self.playing[name] = threading.Event()
        threading.Thread(target=self._play, args=(name, m, stop), name="makro", daemon=True).start()
        return stop

    # ---- telefondaki tuşlar (deste.py): tuş atamaları kapalıyken de çalışır ----
    def play(self, name):
        """Makroyu başlatır (True); çalışan tekrarlı makroyu durdurur (False)."""
        m = self.macros.get(name)
        if not m:
            raise ValueError("Bu makro artık yok")
        stop = self._macro_start(name, m)
        if m["mode"] == "once":
            return True
        if stop is None:
            stop = self.playing.get(name)
            if stop:
                stop.set()
            return False
        t = threading.Timer(self.TEL_SN, stop.set)
        t.daemon = True
        t.start()
        return True

    def stop_all(self, wait=0):
        """Çalışan bütün makroları durdurur; `wait`: basılı tuşlar bırakılsın diye en çok bu kadar bekler (sn)."""
        for stop in list(self.playing.values()):
            stop.set()
        end = time.monotonic() + wait
        while self.playing and time.monotonic() < end:
            time.sleep(0.005)

    def combo(self, codes):
        """Kısayol: sırayla basar, ters sırayla bırakır."""
        with self.combo_lock:
            down = []
            try:
                for c in codes:
                    down.append(c)
                    self.send(c, True)
                time.sleep(0.03)     # oyunlar bir karelik basışı görmeyebilir
            finally:
                for c in reversed(down):
                    self.send(c, False)

    def _play(self, name, m, stop):
        down = set()
        try:
            while m["steps"]:
                for s in m["steps"]:
                    if stop.wait(s["w"] / 1000):
                        return
                    self.send(s["k"], s["d"])
                    (down.add if s["d"] else down.discard)(s["k"])
                if m["mode"] == "once" or stop.wait(0.01):        # 0.01: beklemesiz makro işlemciyi yemesin
                    return
        finally:
            for k in down:                                # yarıda kesildi: basılı tuş kalmasın
                self.send(k, False)
            self.playing.pop(name, None)

    # ---- makro kaydı ----
    def record_start(self):
        self.rec_down = set()
        self.rec = []
        self.rec_until = time.monotonic() + 120
        self.start()

    def record_stop(self):
        """Kaydı bitirir; adımları verir (ilk adımın beklemesi 0; bırakılmamış tuşlar sonda bırakılır)."""
        rec, self.rec = self.rec or [], None
        steps, prev = [], None
        for kid, down, t in rec[:MAX_STEPS]:
            steps.append({"k": kid, "d": down, "w": 0 if prev is None else min(MAX_WAIT_MS, int(round((t - prev) * 1000)))})
            prev = t
        steps += [{"k": kid, "d": False, "w": 0} for kid in sorted(self.rec_down)]
        self.rec_down = set()
        return steps

    # ---- tuş tanılama: basılan tuş / düğme ve cihazı (tuşlar kayıttaki gibi yutulur) ----
    def detect_start(self):
        self.seen, self.detect = None, True
        self.record_start()

    def detect_stop(self):
        self.detect = False
        self.record_stop()


KEYS = KeyMap()
