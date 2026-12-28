"""Windows Raw Input ile fare düğmeleri ve HID raporları (12.11).

Neden: bazı farelerde (ör. SteelSeries) yan / ek düğmeler Windows'un fare kancasına gelmiyor. Raw Input fare sürücüsünden
gelen düğmeleri (sağ, orta, yan 4 / 5) kancadan bağımsız okur; üreticiye özel HID koleksiyonlarının raporları da
okunur (DPI gibi tuşlar Windows'a yalnızca böyle, ham rapor olarak gelebilir).

Ayrı bir iş parçacığında görünmez bir ileti penceresi (HWND_MESSAGE) açar, RIDEV_INPUTSINK ile program arka plandayken
de dinler. Olaylar `on_down(ad)` / `on_up(ad)` ve tanı için `on_diag(kaynak, metin)` ile bildirilir.
Klavye / fare olayının hangi cihazdan geldiği `on_dev(cihaz, kimlik, basıldı)` ile bildirilir (13.6: cihaza özel tuş
atamaları, tuş tanılama); `input_devices()` takılı klavyeleri / fareleri ürün adıyla verir.
Adlar kancadakiyle aynıdır ("mouse:right", "mouse:middle", "mouse:x1", "mouse:x2"); HID raporu "hid:VVVV:PPPP:<rapor>".
Windows dışında ya da hata olursa sessizce çalışmaz (`error` alanına yazar).
Bağımlılık: yalnızca ctypes (studio modülü içe aktarmaz).
"""
import re
import sys
import threading
import time

RI_MOUSE_BUTTONS = (          # usButtonFlags: (basıldı, bırakıldı, ad)
    (0x0004, 0x0008, "mouse:right"),
    (0x0010, 0x0020, "mouse:middle"),
    (0x0040, 0x0080, "mouse:x1"),
    (0x0100, 0x0200, "mouse:x2"),
)
NOISY_RATE = 15               # saniyede bundan çok rapor gönderen HID koleksiyonu tuş sayılmaz (sürekli veri akışı)


def hid_name(vid, pid, page, data):
    """HID raporundan kısayol adı: rapor kimliği + ilk 8 bayt (aynı tuş hep aynı raporu gönderir)."""
    return f"hid:{vid:04X}:{pid:04X}:{page:04X}:{bytes(data[:8]).hex()}"


def hid_label(name):
    parts = name.split(":")
    if len(parts) >= 5:
        return f"Cihaz tuşu {parts[1]}:{parts[2]} ({parts[4][:8]})"
    return name


_VIDPID = re.compile(r"VID[_&]([0-9A-F]+)[_&]PID[_&]([0-9A-F]+)", re.I)
RIDI_DEVICENAME = 0x20000007
_names = {}                   # cihaz kimliği -> ürün adı


def path_id(path):
    """Cihaz yolundan kimlik "VVVV:PPPP" (USB ve Bluetooth yolları); okunamazsa (dahili / sanal) "0000:0000".
    shortcut: aynı model iki cihaz tek cihaz sayılır; ayırmak gerekirse yolun seri / bağlantı kısmını kimliğe kat."""
    m = _VIDPID.search(path or "")
    return f"{m[1][-4:]:0>4}:{m[2][-4:]:0>4}".upper() if m else "0000:0000"


_kinds = {}                   # cihaz kimliği -> {"klavye", "fare"} (USB arayüzlerinin açılış protokolü)


def boot_kinds(did):
    """Cihazın gerçekte ne olduğu: USB arayüzlerinden biri klavye (Prot_01) / fare (Prot_02) açılış protokolünü
    bildiriyorsa o. Fareler klavye, klavyeler fare koleksiyonu da sunduğu için koleksiyon türü bunu söylemez.
    Boş küme: bilinmiyor (Bluetooth, dahili); o zaman cihaz koleksiyonu olan her listede görünür."""
    if did not in _kinds:
        kinds = set()
        try:
            import winreg
            pre = "VID_{}&PID_{}".format(*did.split(":"))
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\USB") as usb:
                for i in range(winreg.QueryInfoKey(usb)[0]):
                    name = winreg.EnumKey(usb, i)
                    if not name.upper().startswith(pre):
                        continue
                    with winreg.OpenKey(usb, name) as dev:
                        for j in range(winreg.QueryInfoKey(dev)[0]):
                            try:
                                with winreg.OpenKey(dev, winreg.EnumKey(dev, j)) as inst:
                                    ids = " ".join(winreg.QueryValueEx(inst, "CompatibleIDs")[0])
                            except OSError:
                                continue
                            kinds |= {k for k, p in (("klavye", "Prot_01"), ("fare", "Prot_02")) if "SubClass_01&" + p in ids}
        except Exception:
            pass
        _kinds[did] = kinds
    return _kinds[did]


def _device_path(u32, handle):
    import ctypes
    n = ctypes.c_uint(0)
    u32.GetRawInputDeviceInfoW(handle, RIDI_DEVICENAME, None, ctypes.byref(n))
    buf = ctypes.create_unicode_buffer(n.value + 1)
    u32.GetRawInputDeviceInfoW(handle, RIDI_DEVICENAME, buf, ctypes.byref(n))
    return buf.value


def _product_name(path):
    """HID ürün adı ("SteelSeries Apex 3"); okunamazsa ""."""
    import ctypes
    from ctypes import wintypes as W
    k32, hid = ctypes.WinDLL("kernel32"), ctypes.WinDLL("hid")
    k32.CreateFileW.restype = W.HANDLE
    k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, W.LPVOID, W.DWORD, W.DWORD, W.HANDLE]
    k32.CloseHandle.argtypes = [W.HANDLE]
    hid.HidD_GetProductString.argtypes = [W.HANDLE, W.LPVOID, W.ULONG]
    h = k32.CreateFileW(path, 0, 3, None, 3, 0, None)           # erişim istemeden: klavye / fare de açılır
    if not h or h == W.HANDLE(-1).value:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(128)
        return buf.value.strip() if hid.HidD_GetProductString(h, buf, 256) else ""
    finally:
        k32.CloseHandle(h)


def set_indicators(did, flags):
    """Klavyenin kilit göstergelerini yazar (1 Scroll, 2 Num, 4 Caps); kilitlerin kendisi değişmez. Başarılıysa True.
    Sorgulama (IOCTL_KEYBOARD_QUERY_INDICATORS) USB klavyede hep 0 döner, ona güvenilmez."""
    if not sys.platform.startswith("win"):
        return False
    import ctypes
    from ctypes import wintypes as W

    class RAWINPUTDEVICELIST(ctypes.Structure):
        _fields_ = [("hDevice", W.HANDLE), ("dwType", W.DWORD)]
    u32, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u32.GetRawInputDeviceList.argtypes = [W.LPVOID, ctypes.POINTER(W.UINT), W.UINT]
    u32.GetRawInputDeviceInfoW.argtypes = [W.HANDLE, W.UINT, W.LPVOID, ctypes.POINTER(W.UINT)]
    k32.CreateFileW.restype = W.HANDLE
    k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, W.LPVOID, W.DWORD, W.DWORD, W.HANDLE]
    k32.DeviceIoControl.argtypes = [W.HANDLE, W.DWORD, W.LPVOID, W.DWORD, W.LPVOID, W.DWORD, ctypes.POINTER(W.DWORD), W.LPVOID]
    k32.CloseHandle.argtypes = [W.HANDLE]
    n, size, done = W.UINT(0), ctypes.sizeof(RAWINPUTDEVICELIST), W.DWORD()
    u32.GetRawInputDeviceList(None, ctypes.byref(n), size)
    lst = (RAWINPUTDEVICELIST * max(1, n.value))()
    cnt, ok = u32.GetRawInputDeviceList(lst, ctypes.byref(n), size), False
    for d in lst[:0 if cnt == 0xFFFFFFFF else cnt]:
        path = _device_path(u32, d.hDevice) if d.dwType == 1 else ""
        if not path or path_id(path) != did:
            continue
        hnd = k32.CreateFileW(path, 0, 3, None, 3, 0, None)
        if hnd and hnd != W.HANDLE(-1).value:
            ok |= bool(k32.DeviceIoControl(hnd, 0xB0008, (W.USHORT * 2)(0, flags), 4, None, 0, ctypes.byref(done), None))
            k32.CloseHandle(hnd)
    return ok


def input_devices():
    """Takılı klavyeler ve fareler: {"klavye": [(kimlik, ad)], "fare": [...]}. Bir cihazın birden çok HID
    koleksiyonu tek cihaz sayılır; cihaz yalnızca gerçekte olduğu türün listesine girer (`boot_kinds`)."""
    out = {"klavye": {}, "fare": {}}
    if not sys.platform.startswith("win"):
        return {k: [] for k in out}
    try:
        import ctypes
        from ctypes import wintypes as W

        class RAWINPUTDEVICELIST(ctypes.Structure):
            _fields_ = [("hDevice", W.HANDLE), ("dwType", W.DWORD)]
        u32 = ctypes.WinDLL("user32")
        u32.GetRawInputDeviceList.argtypes = [W.LPVOID, ctypes.POINTER(W.UINT), W.UINT]
        u32.GetRawInputDeviceInfoW.argtypes = [W.HANDLE, W.UINT, W.LPVOID, ctypes.POINTER(W.UINT)]
        n, size = W.UINT(0), ctypes.sizeof(RAWINPUTDEVICELIST)
        u32.GetRawInputDeviceList(None, ctypes.byref(n), size)
        lst = (RAWINPUTDEVICELIST * max(1, n.value))()
        cnt = u32.GetRawInputDeviceList(lst, ctypes.byref(n), size)
        for d in lst[:0 if cnt == 0xFFFFFFFF else cnt]:
            path = _device_path(u32, d.hDevice)
            if " RID\\" in path:                      # Windows'un sanal (uzak masaüstü) klavyesi / faresi
                continue
            did = path_id(path)
            if not _names.get(did):                   # ad her koleksiyondan okunamaz: cihazın okunabilen ilk koleksiyonu
                try:
                    _names[did] = _product_name(path)
                except Exception:
                    pass
            kind = "fare" if d.dwType == 0 else "klavye"
            if d.dwType < 2 and kind in (boot_kinds(did) or (kind,)):
                out[kind][did] = ""
        for lst in out.values():
            for did in lst:
                lst[did] = "Dahili / diğer" if did == "0000:0000" else _names.get(did) or did
    except Exception as e:
        from .kayit import bir_kez          # kayit → ayarlar → tuslar → ham_girdi: yukarıda alınırsa döngü olur
        bir_kez(("input_devices", type(e).__name__), "klavye / fare listesi")
    return {k: sorted(v.items(), key=lambda x: x[1].lower()) for k, v in out.items()}


class HidFilter:
    """Bir HID koleksiyonunun raporlarını tuş basışına çevirir: boş olmayan ve öncekinden farklı rapor = basış.
    Sürekli veri gönderen (gürültülü) koleksiyonlar yok sayılır."""

    def __init__(self):
        self.last = {}
        self.times = {}

    def feed(self, key, data, now=None):
        now = time.monotonic() if now is None else now
        ts = [t for t in self.times.get(key, []) if now - t < 1.0] + [now]
        self.times[key] = ts
        prev = self.last.get(key)
        self.last[key] = bytes(data)
        if len(ts) > NOISY_RATE:
            return None, "gürültülü"
        body = bytes(data[1:]) if len(data) > 1 else bytes(data)
        if not any(body):
            return None, "bırakıldı"
        if prev == bytes(data):
            return None, "aynı"
        return "press", ""


class RawInput:
    def __init__(self):
        self.started = False
        self.error = None
        self.devices = []            # tanı: [(tür, vid, pid, sayfa, kullanım)]
        self.on_down = self.on_up = self.on_diag = None
        self.on_key = None           # (sanal tuş kodu, basıldı, tarama kodu): her klavye olayı; kanca sağırken tepkiler buradan (13.12)
        self.on_dev = None           # (cihaz kimliği, tuş kimliği, basıldı): klavye / fare olayı hangi cihazdan geldi
        self.filter = HidFilter()

    def start(self, on_down, on_up, on_diag=None):
        if self.started or not sys.platform.startswith("win"):
            if not sys.platform.startswith("win"):
                self.error = "Raw Input yalnızca Windows'ta"
            return
        self.on_down, self.on_up, self.on_diag = on_down, on_up, on_diag
        self.started = True
        threading.Thread(target=self._run, name="ham-girdi", daemon=True).start()

    def _diag(self, src, text):
        if self.on_diag:
            try:
                self.on_diag(src, text)
            except Exception:
                pass

    def _run(self):
        try:
            self._loop()
        except Exception as e:          # Windows API hatası: kanca yine çalışır
            self.error = f"Raw Input açılamadı: {e}"
            self.started = False
            self._diag("raw", self.error)

    def _loop(self):
        import ctypes
        from ctypes import wintypes as W
        u32 = ctypes.WinDLL("user32", use_last_error=True)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)

        class WNDCLASSEXW(ctypes.Structure):
            _fields_ = [("cbSize", W.UINT), ("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE), ("hIcon", W.HICON),
                        ("hCursor", W.HANDLE), ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR),
                        ("lpszClassName", W.LPCWSTR), ("hIconSm", W.HICON)]

        class RAWINPUTDEVICE(ctypes.Structure):
            _fields_ = [("usUsagePage", W.USHORT), ("usUsage", W.USHORT), ("dwFlags", W.DWORD), ("hwndTarget", W.HWND)]

        class RAWINPUTHEADER(ctypes.Structure):
            _fields_ = [("dwType", W.DWORD), ("dwSize", W.DWORD), ("hDevice", W.HANDLE), ("wParam", W.WPARAM)]

        class RAWMOUSE(ctypes.Structure):
            _fields_ = [("usFlags", W.USHORT), ("_pad", W.USHORT), ("usButtonFlags", W.USHORT),
                        ("usButtonData", W.USHORT), ("ulRawButtons", W.ULONG), ("lLastX", W.LONG),
                        ("lLastY", W.LONG), ("ulExtraInformation", W.ULONG)]

        class RAWKEYBOARD(ctypes.Structure):
            _fields_ = [("MakeCode", W.USHORT), ("Flags", W.USHORT), ("Reserved", W.USHORT), ("VKey", W.USHORT),
                        ("Message", W.UINT), ("ExtraInformation", W.ULONG)]

        class RAWHID(ctypes.Structure):
            _fields_ = [("dwSizeHid", W.DWORD), ("dwCount", W.DWORD)]

        class RAWINPUTDEVICELIST(ctypes.Structure):
            _fields_ = [("hDevice", W.HANDLE), ("dwType", W.DWORD)]

        class RID_DEVICE_INFO_HID(ctypes.Structure):
            _fields_ = [("dwVendorId", W.DWORD), ("dwProductId", W.DWORD), ("dwVersionNumber", W.DWORD),
                        ("usUsagePage", W.USHORT), ("usUsage", W.USHORT)]

        class _U(ctypes.Union):
            _fields_ = [("hid", RID_DEVICE_INFO_HID), ("_kb", W.DWORD * 6)]

        class RID_DEVICE_INFO(ctypes.Structure):
            _fields_ = [("cbSize", W.DWORD), ("dwType", W.DWORD), ("u", _U)]

        u32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        u32.DefWindowProcW.restype = LRESULT
        u32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
        u32.CreateWindowExW.restype = W.HWND
        u32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
        u32.RegisterClassExW.restype = W.ATOM
        u32.GetRawInputData.argtypes = [W.HANDLE, W.UINT, W.LPVOID, ctypes.POINTER(W.UINT), W.UINT]
        u32.GetRawInputData.restype = W.UINT
        u32.GetRawInputDeviceList.argtypes = [W.LPVOID, ctypes.POINTER(W.UINT), W.UINT]
        u32.GetRawInputDeviceList.restype = W.UINT
        u32.GetRawInputDeviceInfoW.argtypes = [W.HANDLE, W.UINT, W.LPVOID, ctypes.POINTER(W.UINT)]
        u32.GetRawInputDeviceInfoW.restype = W.UINT
        u32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), W.UINT, W.UINT]
        u32.RegisterRawInputDevices.restype = W.BOOL
        u32.GetMessageW.argtypes = [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT]
        u32.GetMessageW.restype = W.BOOL
        u32.DispatchMessageW.argtypes = [ctypes.POINTER(W.MSG)]
        u32.DispatchMessageW.restype = LRESULT
        u32.TranslateMessage.argtypes = [ctypes.POINTER(W.MSG)]
        k32.GetModuleHandleW.argtypes = [W.LPCWSTR]
        k32.GetModuleHandleW.restype = W.HMODULE

        WM_INPUT_DEVICE_CHANGE = 0x00FE
        WM_INPUT, RID_INPUT, RIDI_DEVICEINFO = 0x00FF, 0x10000003, 0x2000000B
        RIDEV_INPUTSINK, RIDEV_DEVNOTIFY, HWND_MESSAGE = 0x00000100, 0x00002000, W.HWND(-3)
        hdr_size = ctypes.sizeof(RAWINPUTHEADER)

        # cihazlar: HID koleksiyonlarının üretici / ürün kimliği ve kullanım sayfası
        info_of, dev_ids, pages = {}, {}, {}          # pages: (sayfa, kullanım) -> dinleniyor mu

        def scan():
            """Takılı cihazları okur, yeni HID koleksiyonlarını dinlemeye alır. Cihaz takılıp çıkınca yeniden çağrılır:
            yoksa sonradan takılanın düğmesi "0000:0000" cihazından gelmiş görünür."""
            n = W.UINT(0)
            u32.GetRawInputDeviceList(None, ctypes.byref(n), ctypes.sizeof(RAWINPUTDEVICELIST))
            lst = (RAWINPUTDEVICELIST * max(1, n.value))()
            cnt = u32.GetRawInputDeviceList(lst, ctypes.byref(n), ctypes.sizeof(RAWINPUTDEVICELIST))
            if cnt == 0xFFFFFFFF:
                return
            info_of.clear()
            dev_ids.clear()                           # Windows çıkarılan cihazın numarasını başkasına verebilir
            devices = []
            for d in lst[:cnt]:
                inf = RID_DEVICE_INFO()
                inf.cbSize = ctypes.sizeof(RID_DEVICE_INFO)
                sz = W.UINT(ctypes.sizeof(RID_DEVICE_INFO))
                if u32.GetRawInputDeviceInfoW(d.hDevice, RIDI_DEVICEINFO, ctypes.byref(inf), ctypes.byref(sz)) in (0, 0xFFFFFFFF):
                    continue
                if inf.dwType == 2:
                    h = inf.u.hid
                    info_of[d.hDevice] = (h.dwVendorId, h.dwProductId, h.usUsagePage)
                    devices.append(("hid", h.dwVendorId, h.dwProductId, h.usUsagePage, h.usUsage))
                    # genel masaüstü (fare / klavye / oyun kolu) ve sayısallaştırıcı dışındaki koleksiyonlar
                    if h.usUsagePage not in (0x01, 0x0D) and h.usUsage and (h.usUsagePage, h.usUsage) not in pages:
                        pages[h.usUsagePage, h.usUsage] = register(h.usUsagePage, h.usUsage)     # her biri ayrı: biri reddedilirse ötekiler çalışır
                else:
                    devices.append(("mouse" if inf.dwType == 0 else "keyboard", 0, 0, 0, 0))
            self.devices = devices

        def dev_of(handle):
            if handle not in dev_ids:
                dev_ids[handle] = path_id(_device_path(u32, handle))
            return dev_ids[handle]

        def wndproc(hwnd, msg, wp, lp):
            if msg == WM_INPUT:
                try:
                    handle(lp)
                except Exception as e:
                    self._diag("raw", f"okuma hatası: {e}")
            elif msg == WM_INPUT_DEVICE_CHANGE:
                scan()
            return u32.DefWindowProcW(hwnd, msg, wp, lp)

        def handle(lp):
            size = W.UINT(0)
            u32.GetRawInputData(W.HANDLE(lp), RID_INPUT, None, ctypes.byref(size), hdr_size)
            if not size.value:
                return
            buf = ctypes.create_string_buffer(size.value)
            if u32.GetRawInputData(W.HANDLE(lp), RID_INPUT, buf, ctypes.byref(size), hdr_size) != size.value:
                return
            hdr = RAWINPUTHEADER.from_buffer_copy(buf, 0)
            # hDevice 0: SendInput ile gönderilmiş (bizim ya da başka programın) olay; cihazı yok
            dev = self.on_dev and hdr.hDevice and hdr.dwType < 2 and dev_of(hdr.hDevice)
            if hdr.dwType == 0:                       # fare
                m = RAWMOUSE.from_buffer_copy(buf, hdr_size)
                for down, up, name in RI_MOUSE_BUTTONS:
                    if m.usButtonFlags & down:
                        self._diag("raw", name + " basıldı")
                        self.on_down(name)
                        if dev:
                            self.on_dev(dev, name, True)
                    if m.usButtonFlags & up:
                        self.on_up(name)
                        if dev:
                            self.on_dev(dev, name, False)
                if dev and m.usButtonFlags & 0x0400:  # tekerlek
                    self.on_dev(dev, "wheel:down" if m.usButtonData & 0x8000 else "wheel:up", True)
            elif hdr.dwType == 1:                     # klavye: kimlik tuslar.key_id ile aynı (kancadaki gibi)
                k = RAWKEYBOARD.from_buffer_copy(buf, hdr_size)
                if self.on_key and k.VKey != 0xFF:    # Shift / Ctrl / Alt burada yansız gelir: kancadaki sol / sağ koda çevrilir
                    e0 = bool(k.Flags & 2)
                    self.on_key({0x10: 0xA1 if k.MakeCode == 0x36 else 0xA0, 0x11: 0xA3 if e0 else 0xA2,
                                 0x12: 0xA5 if e0 else 0xA4}.get(k.VKey, k.VKey), not k.Flags & 1, k.MakeCode | (0xE000 if e0 else 0))
                if dev and k.VKey != 0xFF:            # 0xFF: Print Screen / Pause'un sahte ön tuşu
                    kid = ("sc:45" if k.VKey == 0x13 else "sc:E045" if k.VKey == 0x90 else "sc:36" if k.VKey == 0xA1
                           else f"sc:{'E0' if k.Flags & 2 else ''}{k.MakeCode & 0xFF:02X}" if k.MakeCode else f"vk:{k.VKey & 0xFF:02X}")
                    self.on_dev(dev, kid, not k.Flags & 1)
            elif hdr.dwType == 2:                     # HID raporu
                h = RAWHID.from_buffer_copy(buf, hdr_size)
                off = hdr_size + ctypes.sizeof(RAWHID)
                vid, pid, page = info_of.get(hdr.hDevice, (0, 0, 0))
                for j in range(h.dwCount):
                    data = buf.raw[off + j * h.dwSizeHid: off + (j + 1) * h.dwSizeHid]
                    kind, why = self.filter.feed((hdr.hDevice, page), data)
                    if why != "gürültülü":
                        self._diag("hid", f"{vid:04X}:{pid:04X} sayfa {page:04X}: {data[:12].hex()} {why}".rstrip())
                    if kind == "press":
                        name = hid_name(vid, pid, page, data)
                        self.on_down(name)
                        self.on_up(name)               # HID raporu anlık: basıp bırakmış say

        self._proc = WNDPROC(wndproc)                 # referansı tut: çöp toplanırsa Windows çöker
        hinst = k32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.lpszClassName = "RGBStudioRawInput"
        u32.RegisterClassExW(ctypes.byref(wc))
        hwnd = u32.CreateWindowExW(0, "RGBStudioRawInput", "RGBStudioRawInput", 0, 0, 0, 0, 0, HWND_MESSAGE,
                                   None, hinst, None)
        if not hwnd:
            raise OSError(f"pencere açılamadı ({ctypes.get_last_error()})")
        def register(pg, us):
            one = (RAWINPUTDEVICE * 1)(RAWINPUTDEVICE(pg, us, RIDEV_INPUTSINK | RIDEV_DEVNOTIFY, hwnd))
            return bool(u32.RegisterRawInputDevices(one, 1, ctypes.sizeof(RAWINPUTDEVICE)))

        if not register(0x01, 0x02):
            raise OSError(f"fare kaydı reddedildi ({ctypes.get_last_error()})")
        register(0x01, 0x06)                          # klavye: tuşun hangi klavyeden geldiği (tuş atamaları)
        scan()
        self._diag("raw", f"fare ve {sum(pages.values())}/{len(pages)} HID koleksiyonu dinleniyor")
        msg = W.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg))
            u32.DispatchMessageW(ctypes.byref(msg))


RAW = RawInput()
