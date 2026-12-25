"""Klavye / fare tepkileri (pynput): tuş adlarını OpenRGB LED adlarına çevirme, InputHooks (tekil: INPUT),
kilit tuşları ve tuş dalgası (ripple_overlay).

Bağlı olduğu modüller: ham_girdi, temel, tuslar
"""

from collections import deque
import time
import math
import sys
import threading

from .temel import mix
from .ham_girdi import RAW, hid_label, set_indicators
from .tuslar import canon_key, key_labels, KEYS, layout_iso


# ----------------------------------------------------------------------------
# Klavye / fare tepkileri (pip install pynput)
# Basılan tuş sadece o anki ışık efekti için kullanılır, hiçbir yere kaydedilmez.
# ----------------------------------------------------------------------------

# Klavye ve farede aynı sıra: Kapalı – Mod değiştir – Renk değiştir – Tuş ışığı (2 çeşit)
KB_WAVE, KB_KEY, KB_ROW = "Tuş ışığı (dalga)", "Tuş ışığı (sadece tuş)", "Tuş ışığı (yatay satır)"
MS_ALL, MS_KEY, MS_COL = "Tuş ışığı (tüm fare)", "Tuş ışığı (sadece tuş)", "Tuş ışığı (dikey satır)"
KB_HEX = "Tuş ışığı (altıgen)"
KB_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", KB_KEY, KB_HEX, KB_WAVE, KB_ROW)
MOUSE_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", MS_KEY, KB_HEX, MS_COL, MS_ALL)
OLD_REACTIONS = {"Tuş ışığı": KB_WAVE, "Flaş": MS_ALL, "Tuş ışığı (yatay dalga)": KB_ROW}
SPOT_TIME = 0.6           # sadece tuş / tüm fare ışığının sönme süresi (sn)
MOUSE_BUTTON_LEDS = {     # pynput düğmesi -> OpenRGB LED adında aranacak sözcükler
    "left": ("left button", "left", "button 1"),
    "right": ("right button", "right", "button 2"),
    "middle": ("scroll wheel", "wheel", "scroll", "middle", "button 3"),
    "x1": ("button 4", "side", "back"), "x2": ("button 5", "side", "forward"),
}


def mouse_led_for(keys, button):
    """Tıklanan düğmenin farede hangi LED'e denk geldiğini bulur (bulamazsa None)."""
    for word in MOUSE_BUTTON_LEDS.get(str(button or ""), ()):
        for name, idx in sorted(keys.items()):
            if name == word.strip() or word in name + " ":
                return idx
    return None

SPECIAL_KEYS = {
    "space": ["space"], "enter": ["enter", "return"], "shift": ["left shift"], "shift_l": ["left shift"],
    "shift_r": ["right shift"], "ctrl": ["left control", "left ctrl"], "ctrl_l": ["left control", "left ctrl"],
    "ctrl_r": ["right control", "right ctrl"], "alt": ["left alt"], "alt_l": ["left alt"],
    "alt_r": ["right alt"], "alt_gr": ["right alt"], "cmd": ["left windows", "left win"],
    "cmd_l": ["left windows", "left win"], "cmd_r": ["right windows", "right win"],
    "backspace": ["backspace"], "tab": ["tab"], "caps_lock": ["caps lock"], "esc": ["escape", "esc"],
    "up": ["up arrow", "up"], "down": ["down arrow", "down"], "left": ["left arrow", "left"],
    "right": ["right arrow", "right"], "delete": ["delete"], "insert": ["insert"], "home": ["home"],
    "end": ["end"], "page_up": ["page up"], "page_down": ["page down"], "print_screen": ["print screen"],
    "scroll_lock": ["scroll lock"], "pause": ["pause/break", "pause"], "menu": ["menu"],
    "num_lock": ["num lock"],
}
OEM_KEYS = {0xBA: [";"], 0xBB: ["="], 0xBC: [","], 0xBD: ["-"], 0xBE: ["."], 0xBF: ["/"], 0xC0: ["`"],
            0xDB: ["["], 0xDC: ["\\ (ansi)", "\\"], 0xDD: ["]"], 0xDE: ["'"], 0xE2: ["\\ (iso)", "#"]}


# Tarama kodu (tuşun fiziksel yeri) -> o yerdeki LED'in OpenRGB adı. Harf / işaret tuşlarının sanal kodu klavye düzeniyle
# değişir (Türkçe Q'da virgül Enter'ın solundadır, ö / ç ABD düzeninin , . yerindedir); LED'ler ise ABD yerleşimiyle adlanır.
SCAN_LEDS = {first + i: [ch] for first, row in ((0x02, "1234567890-="), (0x10, "qwertyuiop[]"), (0x1E, "asdfghjkl;'`"),
                                               (0x2C, "zxcvbnm,./")) for i, ch in enumerate(row)}
SCAN_LEDS[0x2B] = ["#", "\\ (ansi)", "\\"]        # Enter'ın solu (ISO) / üstü (ANSI)
SCAN_LEDS[0x56] = ["\\ (iso)"]                     # sol Shift'in yanı
SCAN_LEDS.update({sc: [f"number pad {ch}", f"numpad {ch}"] for sc, ch in zip(
    (0x52, 0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49, 0x53, 0x37, 0x4A, 0x4E, 0xE035), "0123456789.*-+/")})
_NUMPAD = {0x52, 0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49, 0x53, 0x37, 0x4A, 0x4E}
SCAN_LEDS[0xE01C] = ["number pad enter", "numpad enter"]


def norm_led_name(name):
    n = str(name or "").strip().lower()
    return n[4:].strip() if n.startswith("key:") else n


def led_label(name):
    """LED'in OpenRGB adı ABD düzenindedir (";"): seçili klavye düzenindeki yazısı ("Ş"); harf tuşu değilse adın kendisi."""
    if name == "\\ (ansi)" and layout_iso():
        return name
    sc = next((s for s, names in SCAN_LEDS.items() if s < 0x57 and s not in _NUMPAD and name in names), None)
    return key_labels([f"sc:{sc:02X}"]).get(f"sc:{sc:02X}", name) if sc else name


def key_candidates(key, scan=0):
    """pynput tuşunu OpenRGB LED adlarına çevirir. scan: tuşun tarama kodu (E0 önekliler 0xE0xx); varsa fiziksel yere göre
    bulunur, yoksa (programların gönderdiği tuşlar) sanal koda göre."""
    if scan == 0x2B and not layout_iso():       # ANSI: Enter'ın üstündeki tuş (bazı cihazlar iki adı da listeler)
        return SCAN_LEDS[scan][1:]
    if scan in SCAN_LEDS:
        return SCAN_LEDS[scan]
    name = getattr(key, "name", None)
    vk = getattr(key, "vk", None)
    if vk is None:
        vk = getattr(getattr(key, "value", None), "vk", None)
    if name:
        if name in SPECIAL_KEYS:
            return SPECIAL_KEYS[name]
        if len(name) <= 3 and name.startswith("f") and name[1:].isdigit():
            return [name]
    if vk is not None:
        if 0x41 <= vk <= 0x5A:
            return [chr(vk).lower()]
        if 0x30 <= vk <= 0x39:
            return [chr(vk)]
        if 0x60 <= vk <= 0x69:
            return [f"number pad {vk - 0x60}", f"numpad {vk - 0x60}"]
        if vk in OEM_KEYS:
            return OEM_KEYS[vk]
    ch = getattr(key, "char", None)
    if ch and len(ch) == 1:
        return [ch.lower()]
    return []


LOCK_FLASH_TIME = 0.9     # kilit tuşu açılıp kapanınca yanıp sönme süresi (sn)
LOCK_RISE_TIME = 0.4      # kilit açılınca rengin belirme süresi (sn)
LOCK_KEY_NAMES = {"caps_lock": "caps", "num_lock": "num", "scroll_lock": "scroll"}
LOCK_VKS = {0x14: "caps", 0x90: "num", 0x91: "scroll"}


def lock_name_of(key):
    """pynput tuşu bir kilit tuşuysa 'caps' / 'num' / 'scroll'."""
    name = getattr(key, "name", None)
    if name in LOCK_KEY_NAMES:
        return LOCK_KEY_NAMES[name]
    vk = getattr(key, "vk", None)
    if vk is None:
        vk = getattr(getattr(key, "value", None), "vk", None)
    return LOCK_VKS.get(vk)


# ---- kısayol tuşları (12.9): klavye tuşları ve fare düğmeleri, aynı anda birden çok tuş ----
HOTKEY_ACTIONS = (("mode", "Mod değiştir"), ("color", "Renk değiştir"))
_HK_ALIAS = {"ctrl_l": "ctrl", "ctrl_r": "ctrl", "shift_l": "shift", "shift_r": "shift", "alt_l": "alt",
             "alt_r": "alt", "alt_gr": "alt", "cmd": "win", "cmd_l": "win", "cmd_r": "win"}
_HK_LABEL = {"ctrl": "Ctrl", "shift": "Shift", "alt": "Alt", "win": "Win", "space": "Boşluk", "enter": "Enter",
             "esc": "Esc", "tab": "Tab", "backspace": "Geri sil", "caps_lock": "Caps Lock", "delete": "Delete",
             "insert": "Insert", "home": "Home", "end": "End", "page_up": "Page Up", "page_down": "Page Down",
             "up": "↑", "down": "↓", "left": "←", "right": "→", "pause": "Pause", "menu": "Menü",
             "print_screen": "Print Screen", "num_lock": "Num Lock", "scroll_lock": "Scroll Lock",
             "mouse:right": "Fare sağ", "mouse:middle": "Fare orta", "mouse:x1": "Fare geri (yan)",
             "mouse:x2": "Fare ileri (yan)", "mouse:unknown": "Fare ek düğmesi"}
_HK_ORDER = {"ctrl": 0, "shift": 1, "alt": 2, "win": 3}


def hotkey_name(key):
    """pynput tuşunu kısayol adına çevirir: 'ctrl', 'f5', 'a', '7', 'num 3'... (Ctrl basılıyken harfler kontrol
    karakteri olduğu için harf / rakam sanal tuş kodundan okunur)."""
    vk = getattr(key, "vk", None)
    if vk is None:
        vk = getattr(getattr(key, "value", None), "vk", None)
    name = getattr(key, "name", None)
    if name:
        return _HK_ALIAS.get(name, name)
    if vk is not None:
        if 0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39:
            return chr(vk).lower()
        if 0x60 <= vk <= 0x69:
            return f"num {vk - 0x60}"
        if 0x70 <= vk <= 0x87:              # F1–F24 (fare yazılımında ek tuşa atanan F13–F24 için)
            return f"f{vk - 0x6F}"
        if vk in OEM_KEYS:
            return OEM_KEYS[vk][-1]
        return f"vk{vk}"
    ch = getattr(key, "char", None)
    return ch.lower() if ch else None


def hotkey_label(keys):
    """['ctrl', 'm'] -> 'Ctrl + M' (değiştirici tuşlar önde)."""
    ks = sorted(keys, key=lambda k: (_HK_ORDER.get(k, 9), str(k)))
    def one(k):
        if k in _HK_LABEL:
            return _HK_LABEL[k]
        if k.startswith("hid:"):
            return hid_label(k)
        if k.startswith("vk") and k[2:].isdigit():
            return f"Tuş kodu {k[2:]}"
        return k.upper() if len(k) <= 3 else k.replace("_", " ").title()
    return " + ".join(one(k) for k in ks)


class InputHooks:
    def __init__(self):
        self.events = deque(maxlen=128)
        self.wake = None            # motorun uyandırma olayı: değişmeyen karede seyrek dönen motor basışı beklemesin
        self.started = False
        self.error = None
        # kilit tuşları (12.6): GetKeyState program arka plandayken eski değeri verebiliyor (kilit açıkken renk
        # yalnızca basış anında yanıyordu). Bu yüzden durum, genel klavye kancasındaki basışlardan izlenir.
        self.lock_track = {}      # {ad: (açık mı, zaman)} kancada görülen son durum
        self.lock_base = {}       # GetKeyState'ten okunan son değer (ilk durumu bilmek için)
        self.lock_down = set()    # basılı tutulan kilit tuşları (otomatik tekrar durumu çevirmesin)
        self.lock_flash = deque(maxlen=64)   # (ad, açıldı mı, zaman): açma / kapama yanıp sönmesi
        self.down = set()           # şu an basılı tuşlar / fare düğmeleri (kısayollar için)
        self.hotkeys = []           # [(frozenset(tuşlar), eylem)]
        self.hotkey_src = frozenset()   # son çalışan kısayolun tuşları
        self.capture = None         # kısayol kaydederken basılan tuşlar (set); None: kayıt yok
        self.capture_done = False
        self.diag = deque(maxlen=200)   # tanı (12.11): (zaman, kaynak, metin) kanca / Raw Input / HID olayları
        self.diag_on = False            # yalnızca kısayol penceresi açıkken doldurulur

    def _olay(self, *olay):
        self.events.append(olay)
        if self.wake is not None:
            self.wake.set()

    def note(self, src, text):
        if self.diag_on:
            self.diag.append((time.time(), src, text))

    def need_raw(self):
        """Raw Input yalnızca gerekince açılır (fare hareketi başına ileti gelir): kısayol penceresinde ya da bir
        kısayol fare düğmesi / cihaz tuşu kullanıyorsa."""
        return KEYS.need_raw() or any(k.startswith(("mouse:", "hid:")) for keys, _ in self.hotkeys for k in keys)

    def start_raw(self):
        RAW.on_dev, RAW.on_key = KEYS.raw, self._raw_key
        RAW.start(self.key_down, self.key_up, self.note)

    def set_hotkeys(self, items):
        self.hotkeys = [(frozenset(canon_key(k) for k in h.get("keys") or ()), h.get("action")) for h in (items or []) if h.get("keys")]
        if self.need_raw():
            self.start_raw()

    def start_capture(self):
        self.capture, self.capture_done = set(), False
        self.start_raw()

    def stop_capture(self):
        keys, self.capture, self.capture_done = sorted(self.capture or ()), None, False
        return keys

    def _hid_button(self, name):
        """Bazı cihaz tuşları basış değil durum bildirir: her basışta tek rapor gelir ve bir baytı değişir (Rival 5
        DPI tuşu: 01 / 00). Atanmış bir kısayolla aynı cihazdan gelen ve yalnızca bir baytı farklı olan rapor o
        kısayolun tuşu sayılır (12.15). Rapor ayrıca bir kısayola atanmışsa kendi adıyla kalır.
        shortcut: raporları tek baytla ayrılan iki AYRI tuş (ör. DPI + / DPI −) aynı kısayolu çalıştırır; ikisine
        ayrı kısayol atanırsa ayrılır. Gerekirse kısayol kaydında basışları toplayıp seçenek olarak sakla."""
        if not name or not name.startswith("hid:"):
            return name
        name = canon_key(name)
        if self.capture is not None:
            return name
        known = {k for keys, _ in self.hotkeys for k in keys if k.startswith("hid:")} | KEYS.hid_keys
        if name in known:
            return name
        dev, _, rep = name.rpartition(":")
        for k in known:
            kd, _, kr = k.rpartition(":")
            if kd == dev and len(kr) == len(rep) and sum(kr[i:i + 2] != rep[i:i + 2] for i in range(0, len(rep), 2)) == 1:
                return k
        return name

    def key_down(self, name):
        """Tuş / düğme basıldı. Kısayolun bütün tuşları basılıysa ve bu tuş onlardan biriyse kısayol çalışır
        (basılı tutmanın otomatik tekrarı ikinci kez çalıştırmaz)."""
        name = self._hid_button(name)
        if not name or name == "mouse:left" or name in self.down:
            return None
        if self.capture is None and name.startswith("hid:"):
            KEYS.hid(name)                     # tuş atamaları: cihaz düğmesi (13.6)
        if self.capture is not None and name.startswith("hid:"):
            dev = name.rsplit(":", 1)[0]          # aynı cihazın bırakma raporu yeni tuş sayılmasın
            if any(c.rsplit(":", 1)[0] == dev for c in self.capture if c.startswith("hid:")):
                return None
        self.down.add(name)
        if self.capture is not None:
            if self.capture_done:              # bıraktıktan sonra yeniden basıldı: yeni birleşim
                self.capture.clear()
                self.capture_done = False
            self.capture.add(name)
            return None
        fired = None
        for keys, action in self.hotkeys:
            if name in keys and keys <= self.down:
                self.hotkey_src = keys         # motor: renk hangi cihazın tuşuyla değişti (12.14)
                self._olay("hotkey", action)
                fired = action
        return fired

    def key_up(self, name):
        self.down.discard(self._hid_button(name))
        if self.capture and not self.down:
            self.capture_done = True          # bütün tuşlar bırakıldı: kayıt tamam

    def lock_key_press(self, key):
        name = lock_name_of(key)
        if name is None or name in self.lock_down:
            return None
        self.lock_down.add(name)
        prev = self.lock_track.get(name, (self.lock_base.get(name, False), 0.0))[0]
        now = time.time()
        self.lock_track[name] = (not prev, now)
        self.lock_flash.append((name, not prev, now))
        return not prev

    def lock_key_release(self, key):
        self.lock_down.discard(lock_name_of(key))

    def locks(self, read):
        """Motorun kullandığı durum: kancada görülen basışlar okunan değerin önüne geçer."""
        out = dict(read or {})
        for name, (on, _t) in list(self.lock_track.items()):
            out[name] = on
        return out

    def _raw_key(self, vk, down, scan=0):
        """Klavye Raw Input'a kayıtlıyken ve programın penceresi açıkken Windows klavye kancasını ÇAĞIRMAZ (pencere
        tepsiye gizliyken çağırır): tepkiler, kısayollar ve kısayol kaydı pencere açıkken çalışmıyordu. Kancanın
        görmediği basış Raw Input'tan aynı yola verilir (13.12). Kanca çalışıyorsa önce o görür; burası karışmaz
        (kancanın yuttuğu, yani başka işe atanmış tuş da tepki vermez)."""
        fn = getattr(self, "on_press" if down else "on_release", None)
        if fn and time.monotonic() - self.hook_seen > 0.3:
            from pynput.keyboard import KeyCode
            self.vk_scan[vk] = scan
            fn(self.vk_keys.get(vk) or KeyCode.from_vk(vk))

    def _watch(self):
        """Geri çağrıdaki hata pynput dinleyicisini durdurur: tepkiler ve tuş atamaları çalışmaz olur. Dinleyici
        durduysa kanca yeniden kurulur (13.8)."""
        kl, ml = getattr(self, "kl", None), getattr(self, "ml", None)
        if not self.started or kl is None or ml is None:
            return
        now = time.monotonic()
        dead = any(hasattr(l, "is_alive") and not l.is_alive() for l in (kl, ml))
        if dead and now - self.restarted > 5:
            self.restarted = now
            self.note("kanca", "yeniden kuruldu")
            for l in (kl, ml):
                try:
                    l.stop()
                except Exception:
                    pass
            self.started = False
            self.start()

    hook_seen = restarted = 0.0
    vk_scan = {}             # sanal kod -> son basışın tarama kodu (on_press yalnızca sanal kodu alır)
    react_held = {}          # tuş adı -> son "basıldı" anı (otomatik tekrarı ayırmak için)

    def start(self):
        if self.started:
            return
        self.started = True
        try:
            from pynput import keyboard, mouse
        except Exception:
            self.error = "Klavye/fare tepkisi için pynput gerekli. Sistem > Eksik paketleri kur."
            self.started = False
            return
        try:
            def on_press(k):
                self.lock_key_press(k)
                nm = hotkey_name(k)
                self.note("kanca", f"tuş {nm}")
                self.key_down(nm)
                # basılı tutulan tuş saniyede 30 kez "basıldı" der: her biri yeni dalga olmasın (13.11)
                now, last = time.monotonic(), self.react_held.get(nm)
                self.react_held[nm] = now
                if last is None or now - last > REPEAT_GAP:
                    vk = getattr(k, "vk", None) or getattr(getattr(k, "value", None), "vk", None)
                    self._olay("key", key_candidates(k, self.vk_scan.get(vk, 0)))

            def on_release(k):
                self.react_held.pop(hotkey_name(k), None)
                self.lock_key_release(k)
                self.key_up(hotkey_name(k))

            # tuş atamaları (13.5): KEYS True dönerse basış Windows'a iletilmez (on_press de çağrılmaz)
            def key_filter(msg, data):
                self.hook_seen = time.monotonic()
                self.vk_scan[data.vkCode] = data.scanCode | (0xE000 if data.flags & 1 else 0)
                if KEYS.keyboard(msg, data):
                    self.kl.suppress_event()

            def mouse_filter(msg, data):
                if KEYS.mouse(msg, data):
                    self.ml.suppress_event()

            self.on_press, self.on_release = on_press, on_release
            self.vk_keys = {k.value.vk: k for k in getattr(keyboard, "Key", ())}      # pynput'un kendi çevirisiyle aynı
            self.kl = keyboard.Listener(on_press=on_press, on_release=on_release, win32_event_filter=key_filter)

            def on_click(x, y, button, pressed):     # None döndürmeli: False dönerse pynput dinlemeyi bırakır
                name = "mouse:" + str(getattr(button, "name", ""))
                if pressed and name != "mouse:left":
                    self.note("kanca", f"fare {name}")
                if pressed:
                    self.key_down(name)
                    self._olay("click", getattr(button, "name", None))
                else:
                    self.key_up(name)

            self.ml = mouse.Listener(on_click=on_click, win32_event_filter=mouse_filter)
            self.kl.daemon = self.ml.daemon = True
            self.kl.start()
            self.ml.start()
            self.error = None
        except Exception as e:
            self.error = f"Klavye/fare dinlenemedi: {e}"
            self.started = False

    def drain(self):
        self._watch()
        out = []
        while self.events:
            out.append(self.events.popleft())
        return out


INPUT = InputHooks()


LOCK_LED_NAMES = {     # OpenRGB / üretici LED adları (norm_led_name sonrası): önce tam eşleşme aranır
    "caps": ("caps lock", "capslock", "caps", "caps lock led", "key: caps lock"),
    "num": ("num lock", "numlock", "number lock", "num", "number pad lock", "numpad lock", "num lock led"),
    "scroll": ("scroll lock", "scrolllock", "scroll", "scr lock", "scrlk", "scroll lock led"),
}
LOCK_LED_PARTS = {     # tam eşleşme yoksa: boşluk / alt çizgi / tire atılmış adın içinde geçen parça
    "caps": ("capslock", "capslk", "caps"),
    "num": ("numlock", "numlk", "numberlock", "numpadlock"),
    "scroll": ("scrolllock", "scrolllk", "scrlock", "scrlk", "scroll"),
}


def _compact(name):
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


def lock_led_index(keys, name):
    """Cihazın LED adları sözlüğünde (keys: ad -> sıra) kilit tuşunun LED'i; yoksa None.
    Önce bilinen adlar, sonra "Caps_Lock", "CapsLock LED", "Key: Num-Lock" gibi yazımlar denenir."""
    for cand in LOCK_LED_NAMES.get(name, ()):
        if cand in keys:
            return keys[cand]
    compact = {_compact(k): i for k, i in keys.items()}
    for part in LOCK_LED_PARTS.get(name, ()):
        if part in compact:
            return compact[part]
    for part in LOCK_LED_PARTS.get(name, ())[:2]:
        for k, i in compact.items():
            if part in k:
                return i
    return None


def lock_led_map(names):
    """LED adları listesinden (sırayla) her kilit tuşunun BÜTÜN LED'leri: {"caps": [12], "num": [37, 104]}.
    Aynı adlı iki LED (ör. tuşun LED'i ve ayrı gösterge LED'i) varsa ikisi de yanar (sözlükte biri kayboluyordu)."""
    out = {}
    for name in LOCK_LED_NAMES:
        hits = [i for i, n in enumerate(names) if lock_led_index({n: i}, name) is not None]
        if hits:
            out[name] = hits
    return out


def read_lock_keys():
    """Caps / Num / Scroll Lock açık mı (Windows). GetKeyState iş parçacığının tuş durumunu verir ve bu durum
    ancak iş parçacığı mesaj kuyruğuna baktığında sistemle eşitlenir. Bu yüzden önce PeekMessage ile kuyruğa
    bakılır (mesaj alınmaz). Arayüz iş parçacığı (Tk sürekli mesaj işler) bunu ayrıca 0,2 sn'de bir okur."""
    if sys.platform != "win32":
        return {}
    try:
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        msg = wintypes.MSG()
        u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)     # PM_NOREMOVE: yalnızca eşitlensin
        gks = u32.GetKeyState
        return {"caps": bool(gks(0x14) & 1), "num": bool(gks(0x90) & 1), "scroll": bool(gks(0x91) & 1)}
    except Exception:
        return {}


class LockLights:
    """Kilit açıkken klavye kendi göstergesini yakar (Apex 5: tuş beyaz olur) ve bizim gönderdiğimiz rengi ezer: uygulamada
    görünen geçiş rengi klavyede hiç görünmüyordu (13.23). Rengini bizim verdiğimiz kilitlerin göstergesi bu yüzden söndürülür."""
    BITS = {"scroll": 1, "num": 2, "caps": 4}
    GAP = 0.03                   # geçiş ışığı boyunca bu aralıkla yazılır: Windows göstergeyi basıştan sonra yeniden yakar

    def __init__(self):
        self.own = {}                # cihaz kimliği -> göstergesini söndürdüğümüz kilitler
        self.gone = set()            # artık bizim boyamadığımız cihazlar: göstergesi geri verilir
        self.last = None
        self.ev = threading.Event()
        self.thread = None
        self.write = set_indicators  # testler değiştirir

    def update(self, own, life):
        """Motor her karede çağırır; kilide basılınca ya da own değişince göstergeler arka planda life sn boyunca yazılır."""
        key = (own, tuple(sorted((n, t) for n, (_, t) in list(INPUT.lock_track.items()))))
        if key == self.last or not (own or self.own):
            return
        self.last, self.gone = key, set(self.own) - set(own)
        self.own, self.life = own, life
        if self.thread is None:
            self.thread = threading.Thread(target=self._run, name="kilit-isigi", daemon=True)
            self.thread.start()
        self.ev.set()

    def _run(self):
        while True:
            self.ev.wait()
            self.ev.clear()
            end = time.monotonic() + self.life
            while True:
                self.apply()
                if time.monotonic() > end or self.ev.wait(self.GAP):       # süre doldu ya da yeni basış: baştan
                    break

    def apply(self):
        on = INPUT.locks(read_lock_keys())
        for did in (*self.own, *self.gone):
            try:
                self.write(did, sum(b for n, b in self.BITS.items() if on.get(n) and n not in self.own.get(did, ())))
            except Exception:
                pass

    def restore(self):
        """Program kapanıyor: göstergeler klavyeye geri verilir."""
        if self.own:
            self.own, self.gone = {}, set(self.own)
            self.apply()


LOCK_LIGHTS = LockLights()


RIPPLE_SPEED = 450.0     # yerleşim birimi / sn (yerleşim alanı 1000 birim genişliğinde)
RIPPLE_WIDTH = 45.0      # cephenin ön kenarı
RIPPLE_TAIL = 160.0      # cephenin ardındaki izin sönme uzunluğu


ROW_TIME = 1.3           # yatay / dikey satırın sönme süresi (sn)
RIPPLE_TIME = 1.8        # dalganın (halka) sönme süresi (sn)
REACT_MIN, REACT_MAX = 0.2, 10.0      # ayarlanabilen tuş ışığı süresi (sn)
REPEAT_GAP = 1.1         # basılı tutulan tuşun otomatik tekrarı bu aralıkla gelirse yeni tepki sayılmaz (sn)


def react_life(mode, secs=None):
    """Tuş ışığının süresi (sn): kullanıcının seçtiği, yoksa türün kendi süresi."""
    return secs or {KB_WAVE: RIPPLE_TIME, KB_ROW: ROW_TIME, MS_COL: ROW_TIME}.get(mode, SPOT_TIME)


def clean_react_time(raw):
    """Ayardaki süreler: {"kb": sn | None, "ms": sn | None}."""
    out = {}
    for k in ("kb", "ms"):
        v = raw.get(k) if isinstance(raw, dict) else None
        out[k] = max(REACT_MIN, min(REACT_MAX, round(float(v), 1))) if isinstance(v, (int, float)) and v else None
    return out


def lock_flash_power(age, on, life=LOCK_FLASH_TIME, start=None):
    """Kilit tuşunun yanıp sönme rengi: (gücü, yükseliyor mu). Açılınca yavaşça yanar, yarıya kadar tam kalır, sonra kalıcı
    renge karışır; kapanınca baştan sona yavaşça söner. start: basış anındaki parlaklık (lock_flash_start)."""
    if start is None:
        start = 0 if on else 1
    rise = min(LOCK_RISE_TIME, life / 2)
    up = on and age < rise
    k = age / rise if up else (2 if on else 1) * (1 - age / life)
    k = max(0.0, min(1.0, k))
    k = k * k * (3 - 2 * k)
    return (start + (1 - start) * k if up else k if on else start * k), up


def lock_flash_start(presses, on_life, off_life):
    """Son basış anında tuşun parlaklığı (None: önceki basış yok). Art arda basınca ışık sıfırdan başlayıp titremesin,
    kaldığı yerden sürsün. presses: bir tuşun [(açıldı mı, zaman)] basışları, eskiden yeniye."""
    start = None
    for (on, t0), (_, t1) in zip(presses, presses[1:]):
        k, up = lock_flash_power(t1 - t0, on, on_life if on else off_life, start)
        start = 1 if on and not up else k          # yükseldikten sonra kalıcı renge karışır: tuş tam yanıktır
    return start


def _wave(gap, width2, tail):
    """Dalganın bir LED'deki gücü. gap: LED'in dalga cephesine uzaklığı (> 0: cephe henüz gelmedi). Cephenin önü keskin,
    ardı yavaş sönen bir izdir: ince halka gerçek klavyede (saniyede 20-30 kare) göze çarpmadan geçiyordu (13.11)."""
    return math.exp(-gap * gap / width2) if gap >= 0 else math.exp(gap / tail)


def row_overlay(cols, positions, box4, fx, now, color, rows=6):
    """Basılan tuşun satırında, tuştan iki yana yayılan dalga (13.8). fx: [(an, (x, y))]; ölçü klavyenin kutusundan,
    rows: klavyenin satır sayısı (matristen). shortcut: satır yerleşim alanında yatay sayılır, döndürülmüş klavyede
    satır yerine o yöndeki tuşlar yanar."""
    out = list(cols)
    w, h = max(1.0, box4[2]), max(1.0, box4[3])
    tol, wide = h / max(1, rows) * 0.4, 2 * (w / 18) ** 2
    for t0, (ox, oy) in fx:
        age = now - t0
        fade = max(0.0, 1 - age / ROW_TIME)
        if fade <= 0:
            continue
        radius = age * w * 0.9
        for i, (px, py) in enumerate(positions):
            if abs(py - oy) <= tol:
                k = _wave(abs(px - ox) - radius, wide, w / 3) * fade
                if k > 0.02:
                    out[i] = mix(out[i], color, min(1.0, k))
    return out


def column_overlay(cols, positions, box4, fx, now, color):
    """row_overlay'in dikeyi: tıklanan ışığın sütununda öne ve arkaya yayılır. Fare üç sütun sayılır (sol, orta, sağ)."""
    x, y, w, h = box4
    return row_overlay(cols, [(py, px) for px, py in positions], (y, x, h, w), [(t0, (oy, ox)) for t0, (ox, oy) in fx], now, color, 3)


def mouse_hex(positions, box4, idx):
    """Farede tıklanan ışık ve çevresindeki en yakın, en çok altı ışık. Uzaklık sınırı farenin yarı boyudur: sınır olmasa
    az ışıklı farede hangi düğmeye tıklansa aynı ışıklar yanardı."""
    near = sorted((math.dist(p, positions[idx]), i) for i, p in enumerate(positions) if i != idx)
    return {idx, *(i for d, i in near[:6] if d <= max(box4[2:]) / 2)}


ROW_SHIFT = (0, .75, .25, 0, .5)     # alttan yukarı: harf bloğunun satırları gerçek klavyede bu kadar (tuş) sağa kayıktır


def hex_neighbors(mat, idx):
    """Basılan tuş ve çevresindeki altı tuş (S: A D W E Z X). mat: matrix_columns; kenarda olmayan yön atlanır.
    shortcut: harflerin haritada düz sütunlarda durduğu varsayılır (Q, A, Z aynı sütunda); değilse çapraz komşu bir tuş kayar."""
    if not mat:
        return {idx}
    _, h, col, row = mat

    def x(i):
        up = h - 1 - row[i]
        if col[i] == 0 and up in (2, 3):         # Caps Lock ve Tab geniştir: ortaları sağda
            return .9
        return col[i] + (ROW_SHIFT[up] if up < len(ROW_SHIFT) and col[i] < 15 else 0)

    near = [(x(i) - x(idx), row[i] - row[idx], i) for i in range(len(col)) if i != idx]
    out = {idx}
    for side in (-1, 1):
        out.update(i for _, i in sorted((abs(dx), i) for dx, dy, i in near if dy == 0 and 0 < dx * side < 5)[:1])      # boşluğun komşusu 4 sütun ötede
        out.update(i for _, _, i in sorted((abs(dx), -dx, i) for dx, dy, i in near if dy == side and abs(dx) < 1.3)[:2])
    return out


def react_color(react_cols, start, mode_cols):
    """Tepki ışığının rengi: sıradaki tepki rengi; o renk modun kendi renklerinden biriyle neredeyse aynıysa moddan en
    uzak tepki rengi (beyaz renkli modda beyaz tepki ışığı görünmüyordu, 13.10)."""
    order = [tuple(react_cols[(start + i) % len(react_cols)]) for i in range(len(react_cols))]
    if not mode_cols:
        return order[0]
    far = lambda c: min(sum((a - b) ** 2 for a, b in zip(c, m)) for m in mode_cols)
    return order[0] if far(order[0]) > 60 ** 2 else max(order, key=far)


def ripple_overlay(cols, positions, fx, now, color):
    """Tuşa basılan / tıklanan noktadan yayılan halka. Konumlar yerleşim alanında olduğu için
    dalga klavyeden kasa fanlarına, fareye, her cihaza gerçek mesafesine göre ulaşır."""
    out = list(cols)
    w2 = 2 * RIPPLE_WIDTH ** 2
    for t0, (ox, oy) in fx:
        age = now - t0
        fade = max(0.0, 1 - age / RIPPLE_TIME)
        if fade <= 0:
            continue
        radius = age * RIPPLE_SPEED
        for i, (px, py) in enumerate(positions):
            k = _wave(math.hypot(px - ox, py - oy) - radius, w2, RIPPLE_TAIL) * fade
            if k > 0.02:
                out[i] = mix(out[i], color, min(1.0, k))
    return out
