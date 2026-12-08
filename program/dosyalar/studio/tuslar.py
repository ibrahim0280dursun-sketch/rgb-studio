"""Tuş atamaları ve makrolar (13.5): klavye tuşu / fare düğmesi başka tuşa, medya tuşuna, makroya ya da programa
atanır ya da kapatılır; öndeki uygulamaya göre profil seçilir.

Kanca tepkiler.InputHooks'taki pynput dinleyicileridir (win32_event_filter): `KEYS.keyboard` / `KEYS.mouse` True
dönerse basış Windows'a iletilmez. Kanca içinde yalnızca karar verilir; tuş gönderme, program açma ve makro ayrı iş
parçacığındadır (kanca yavaşlarsa Windows onu düşürür). Gönderilen tuşlar "enjekte" işaretli gelir ve yok sayılır.

Kimlikler: "sc:1E" (tarama kodu = tuşun fiziksel yeri; E0 önekliler "sc:E01C"), "vk:B3" (sanal tuş: medya tuşları),
"mouse:left|right|middle|x1|x2", "wheel:up|down".
Ayar ("keys"): {"on", "profiles": [{"name", "apps": ["oyun.exe"], "map": {kimlik: eylem}}], "macros": [{"name",
"mode": once|hold|toggle, "steps": [{"k": kimlik, "d": basıldı mı, "w": önceki adımdan sonra beklenen ms}]}]}
Eylem: {"t": "key", "k": kimlik} | {"t": "macro", "m": ad} | {"t": "run", "p": yol} | {"t": "off"}.
İlk profil varsayılandır; öndeki pencerenin exe adı başka bir profilin "apps" listesindeyse o profil geçerli olur.

Bağlı olduğu modüller: yok (yalnızca ctypes)
"""
import os
import queue
import re
import sys
import threading
import time

KEY_MEDIA = (("vk:B3", "⏯  Oynat / duraklat"), ("vk:B0", "⏭  Sonraki parça"), ("vk:B1", "⏮  Önceki parça"),
         ("vk:B2", "⏹  Durdur"), ("vk:AD", "🔇  Sesi kapat / aç"), ("vk:AE", "🔉  Sesi kıs"), ("vk:AF", "🔊  Sesi aç"))
MACRO_MODES = (("once", "Bir kez çalışsın"), ("hold", "Basılı tuttukça tekrarlasın"), ("toggle", "Basınca başlasın, yine basınca dursun"))
MAX_WAIT_MS, MAX_STEPS = 60000, 500
_CODE = re.compile(r"^(sc:(E0)?[0-9A-F]{2}|vk:[0-9A-F]{2}|mouse:(left|right|middle|x1|x2)|wheel:(up|down))$")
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
    return {"t": "off"} if t == "off" else None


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
    profiles = []
    for p in cfg.get("profiles") or []:
        if not isinstance(p, dict):
            continue
        mp = {k: a for k, a in ((k, _clean_action(a, names)) for k, a in (p.get("map") or {}).items())
              if a and _CODE.match(str(k)) and k != "mouse:left"}
        apps = [] if not profiles else sorted({os.path.basename(str(x)).strip().lower() for x in p.get("apps") or [] if str(x).strip()})
        profiles.append({"name": str(p.get("name") or "").strip()[:40] or f"Profil {len(profiles) + 1}", "apps": apps, "map": mp})
    if not profiles:
        profiles = [{"name": "Varsayılan", "apps": [], "map": {}}]
    return {"on": bool(cfg.get("on")), "profiles": profiles, "macros": macros}


_types = None


def send_key(code, down):
    """Tuşu / fare düğmesini Windows'a gönderir (SendInput). Tarama koduyla gönderilir: oyunlar da görür."""
    global _types
    if not sys.platform.startswith("win"):
        return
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
    KI, MI, U, IN = _types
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


def key_labels(codes):
    """Harf / işaret tuşlarının o anki klavye düzenindeki yazısı ({"sc:1A": "Ğ"}); Türkçe Q / F ve başka düzenler için."""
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


def foreground_exe():
    """Öndeki pencerenin program adı ("oyun.exe"); okunamazsa ""."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import ctypes
        from ctypes import wintypes as W
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        u.GetForegroundWindow.restype = W.HWND
        u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
        k.OpenProcess.restype = W.HANDLE
        k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        k.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
        k.CloseHandle.argtypes = [W.HANDLE]
        pid = W.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ""
        try:
            buf, n = ctypes.create_unicode_buffer(520), W.DWORD(520)
            return os.path.basename(buf.value).lower() if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
        finally:
            k.CloseHandle(h)
    except Exception:
        return ""


class KeyMap:
    def __init__(self):
        self.on = False
        self.profiles = clean_keys(None)["profiles"]
        self.macros = {}             # ad -> makro
        self.active = {}             # geçerli profilin atamaları
        self.active_name = ""
        self.held = {}               # yutulan basışlar: kimlik -> basış anındaki eylem (bırakınca aynısı uygulanır)
        self.rec = None              # makro kaydı: [(kimlik, basıldı, zaman)]; None: kayıt yok
        self.rec_down = set()
        self.rec_until = 0.0         # kayıt en çok 2 dk tuşları yutar (pencere kapanmadan kalırsa klavye kilitlenmesin)
        self.playing = {}            # çalışan makro -> durdurma işareti
        self.q = queue.Queue()
        self.send = send_key             # testler değiştirir
        self.app = foreground_exe
        self.launch = getattr(os, "startfile", None)
        self.thread = None

    def configure(self, cfg):
        cfg = clean_keys(cfg)
        self.profiles, self.macros = cfg["profiles"], {m["name"]: m for m in cfg["macros"]}
        self.on = cfg["on"]
        for stop in list(self.playing.values()):          # ayar değişti: çalışan makrolar durur
            stop.set()
        self.pick_profile()
        if self.needed():
            self.start()
        return cfg

    def needed(self):
        """Kanca gerekli mi (tepkiler.INPUT.start): atama varsa ya da makro kaydediliyorsa."""
        return self.rec is not None or (self.on and any(p["map"] for p in self.profiles))

    def start(self):
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, name="tuslar", daemon=True)
            self.thread.start()

    def pick_profile(self, exe=None):
        p = self.profiles[0]
        if len(self.profiles) > 1:
            exe = (self.app() if exe is None else exe).lower()
            p = next((x for x in self.profiles[1:] if exe and exe in x["apps"]), p)
        self.active, self.active_name = p["map"], p["name"]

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
        if not down and kid in self.held:                 # yutulmuş basışın bırakışı (kayıt başlasa, ayar değişse de)
            self.q.put((self.held.pop(kid), False, False))
            return True
        if self.rec is not None and time.monotonic() < self.rec_until:
            if kid.startswith("wheel"):
                return False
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
        if not act:
            return False
        if kid.startswith("wheel"):                       # tekerleğin bırakışı yok
            self.q.put((act, True, False))
            self.q.put((act, False, False))
            return True
        self.held[kid] = act
        self.q.put((act, True, False))
        return True

    # ---- iş parçacığı ----
    def _run(self):
        last = 0.0
        while True:
            try:
                item = self.q.get(timeout=0.5)
            except queue.Empty:
                item = None
            if item:
                try:
                    self._do(*item)
                except Exception:
                    pass
                self.q.task_done()
            if len(self.profiles) > 1 and time.monotonic() - last > 0.5:
                last = time.monotonic()
                self.pick_profile()

    def _do(self, act, down, repeat):
        t = act.get("t")
        if t == "key":
            if not repeat or act["k"].startswith(("sc:", "vk:")):       # fare düğmesi tekrar basılmaz
                self.send(act["k"], down)
        elif t == "run":
            if down and not repeat and self.launch:
                self.launch(act["p"])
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
        stop = self.playing[name] = threading.Event()
        threading.Thread(target=self._play, args=(name, m, stop), name="makro", daemon=True).start()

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


KEYS = KeyMap()
