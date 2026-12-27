"""Fare DPI ayarı (13.8). Bağımlılık: yalnızca ctypes; ham_girdi / tuslar bunu içe aktarmaz.
Protokol rivalcfg projesinden (github.com/flozz/rivalcfg, WTFPL): farenin üretici HID arayüzüne (MI_00) çıkış raporu
yazılır: [0x00 rapor no] + komut + veri. Ayar `dpi`: {"VVVV:PPPP": {"levels": [800, 1600...], "sel": etkin sıra}}.
Fare kademeleri kendi belleğinde tutar; kendi DPI düğmesi de aynı kademeler arasında gezer.
Yeni fare: MICE'a satır ekle (rivalcfg/devices/<ad>.py: "sensitivity" komutu, çıkış tablosu, en çok kademe)."""
import ctypes
import sys
import time

# TrueMove Air algılayıcısı: 100, 200 … 18000 DPI'ın fareye yazılan baytı (rivalcfg devices/dpi/truemove_air.py)
_AIR = bytes.fromhex(
    "000203040506070 90a0b 0c0d0e1011121314 1617 18191a1b1d1e1f20 2123 2526272829 2a2c2d2e2f"
    "303233343536 38393a3b 3c3e3f4041 4244454647 484a4b4c4d 4e50515253 5456575859 5a5c5d5e5f"
    "606263646566 68696a6b 6c6e6f7071 7274757677 787a7b7c7d 7e80818283 8486878889 8a8c8d8e8f"
    "909293949596 98999a9b 9c9e9fa0a1 a2a4a5a6a7 a8aaabacad aeb0b1b2b3 b4b5b6b7b8 b9babbbcbd"
    "bfc0c2c3c4c5 c6c7c9ca cbcccdcfd0 d1d2d3d5d6".replace(" ", ""))
assert len(_AIR) == 180 and _AIR[7] == 0x09 and _AIR[15] == 0x12 and _AIR[31] == 0x26 and _AIR[99] == 0x77 and _AIR[59] == 0x47 and _AIR[119] == 0x8F and _AIR[149] == 0xB3 and _AIR[160] == 0xBF and _AIR[179] == 0xD6

# Rival 5 düğme haritası (rivalcfg devices/rival5.py "buttons_mapping"): 11 düğme × 5 bayt. Düğme 1–5 kendisi, tekerlek
# yukarı / aşağı kendisi (0x31 / 0x32), 9. düğme DPI (0x30); fabrikada KAPALI gelen 6–8. düğmeler klavye tuşu (0x51 + HID
# tuş kodu) F13 / F14 / F15 yapılır: Windows'a tuş olarak gelir, Tuş tanıla görür, istenen iş atanır.
def _rival5_buttons():
    p = bytearray(55)
    for off, val in ((0x00, 1), (0x05, 2), (0x0A, 3), (0x0F, 4), (0x14, 5), (0x28, 0x30), (0x2D, 0x31), (0x32, 0x32)):
        p[off] = val
    for off, key in ((0x19, 0x68), (0x1E, 0x69), (0x23, 0x6A)):
        p[off], p[off + 1] = 0x51, key
    return bytes(p)


MICE = {"1038:183C": {"dugme_komut": 0x2A, "dugmeler": _rival5_buttons(), "dugme_tuslar": "F13, F14, F15",
"ad": "SteelSeries Rival 5", "yol": "vid_1038&pid_183c&mi_00", "komut": 0x2D, "kaydet": (0x11, 0x00),
                      "tablo": _AIR, "en_cok": 5, "rapor": 65, "varsayilan": [400, 800, 1200, 2400, 3200]}}
DPI_MIN, DPI_STEP = 100, 100


def clean_dpi(raw):
    """Ayarı doğrular: yalnızca tanınan fareler, 100'ün katı ve aralıkta kademeler, geçerli seçim."""
    out = {}
    for dev, cfg in (raw.items() if isinstance(raw, dict) else ()):
        m = MICE.get(dev)
        if not m or not isinstance(cfg, dict):
            continue
        top = len(m["tablo"]) * DPI_STEP
        try:
            lv = [max(DPI_MIN, min(top, int(round(float(x) / DPI_STEP)) * DPI_STEP)) for x in cfg.get("levels") or ()]
            sel = int(cfg.get("sel") or 0)
        except (TypeError, ValueError):
            continue
        lv = lv[:m["en_cok"]]
        if lv:
            out[dev] = {"levels": lv, "sel": sel if 0 <= sel < len(lv) else 0}
    return out


def packet(dev, levels, sel):
    """Fareye yazılacak rapor: [0, komut, kademe sayısı, etkin sıra, her kademenin baytı…], rapor boyuna doldurulur."""
    m = MICE[dev]
    body = [0x00, m["komut"], len(levels), sel] + [m["tablo"][dpi // DPI_STEP - 1] for dpi in levels]
    return bytes(body).ljust(m["rapor"], b"\0")


def hid_path(tag):
    """Yolunda tag geçen ilk HID aygıtının yolu (Raw Input cihaz listesinden); takılı değilse None."""
    u32 = ctypes.WinDLL("user32")      # ayrı kopya: ham_girdi'nin argtypes ayarlarıyla karışmasın

    class Dev(ctypes.Structure):
        _fields_ = [("h", ctypes.c_void_p), ("t", ctypes.c_uint)]

    n = ctypes.c_uint()
    u32.GetRawInputDeviceList(None, ctypes.byref(n), ctypes.sizeof(Dev))
    lst = (Dev * n.value)()
    cnt = u32.GetRawInputDeviceList(lst, ctypes.byref(n), ctypes.sizeof(Dev))
    for d in lst[:max(cnt, 0)]:
        buf, sz = ctypes.create_unicode_buffer(512), ctypes.c_uint(512)
        u32.GetRawInputDeviceInfoW(ctypes.c_void_p(d.h), 0x20000007, buf, ctypes.byref(sz))   # RIDI_DEVICENAME
        if tag in buf.value.lower():
            return buf.value
    return None


def write(dev, levels, sel, save=False):
    """Kademeleri fareye yazar. save: farenin kalıcı belleğine de (fişten çıkınca unutmasın). Hata: OSError."""
    _send(dev, [packet(dev, levels, sel)], save)


def buttons_packet(dev):
    m = MICE[dev]
    return (bytes((0, m["dugme_komut"])) + m["dugmeler"]).ljust(m["rapor"], b"\0")


def open_buttons(dev):
    """Farenin kapalı gelen ek düğmelerini klavye tuşu yapar ve kalıcı belleğine kaydeder. Hata: OSError."""
    _send(dev, [buttons_packet(dev)], True)


def restore_buttons(keys):
    """Açılışta: ek düğmelere iş atanmışsa (keys: tuslar ayarı) düğme haritası yeniden yazılır; SteelSeries GG ya da
    başka bilgisayar farenin belleğindeki haritayı değiştirmiş olabilir. Kalıcı belleğe yazılmaz."""
    used = {k for p in (keys or {}).get("profiles") or [] for m in (p.get("map") or {}, *(p.get("dev") or {}).values()) for k in m}
    for dev, m in MICE.items():
        if m.get("dugmeler") and (keys or {}).get("on") and used & {"sc:64", "sc:65", "sc:66"}:
            try:
                _send(dev, [buttons_packet(dev)], False)
            except OSError:
                pass                    # fare takılı değil


class Hid:
    """HID aygıtına çıkış raporu yazar; rapor boyunu aygıtın kendisi söyler. `kanal.RivalLane` de kullanır. Hata: OSError."""

    def __init__(self, path, ad):
        self.ad, self.k32 = ad, ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.CreateFileW.restype = ctypes.c_void_p
        self.k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
                                         ctypes.c_uint, ctypes.c_void_p]
        self.k32.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        self.k32.CloseHandle.argtypes = [ctypes.c_void_p]
        self.h = self.k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0, None)
        if self.h in (None, ctypes.c_void_p(-1).value):
            raise OSError(f"{ad} açılamadı (başka bir program kullanıyor olabilir).")
        hid, bilgi, caps = ctypes.WinDLL("hid"), ctypes.c_void_p(), (ctypes.c_ushort * 32)()
        if hid.HidD_GetPreparsedData(ctypes.c_void_p(self.h), ctypes.byref(bilgi)):
            hid.HidP_GetCaps(bilgi, caps)
            hid.HidD_FreePreparsedData(bilgi)
        self.boy = caps[3]             # OutputReportByteLength

    def yaz(self, data):
        data, got = data.ljust(self.boy, b"\0"), ctypes.c_uint()
        if not self.k32.WriteFile(self.h, data, len(data), ctypes.byref(got), None):
            raise OSError(f"{self.ad} yazılamadı (hata {ctypes.get_last_error()}).")

    def kapat(self):
        self.k32.CloseHandle(self.h)


def _send(dev, packets, save):
    m = MICE[dev]
    if not sys.platform.startswith("win"):
        raise OSError("DPI yalnızca Windows'ta ayarlanır.")
    path = hid_path(m["yol"])
    if not path:
        raise OSError(f"{m['ad']} takılı değil.")
    hid = Hid(path, m["ad"])
    try:
        for data in packets + ([bytes((0,) + m["kaydet"]).ljust(m["rapor"], b"\0")] if save else []):
            hid.yaz(data)
            time.sleep(0.05)           # fare komutlar arasında 50 ms ister
    finally:
        hid.kapat()


def next_level(s, send=None):
    """"DPI değiştir" tuş eylemi: ayarlı ilk farede sıradaki kademeye geçer (s: ayarlar; seçimi içine yazar)."""
    for dev, cfg in clean_dpi(s.get("dpi")).items():
        cfg["sel"] = (cfg["sel"] + 1) % len(cfg["levels"])
        (send or write)(dev, cfg["levels"], cfg["sel"])
        s["dpi"] = {**(s.get("dpi") or {}), dev: cfg}
        return cfg["levels"][cfg["sel"]]
    return None
