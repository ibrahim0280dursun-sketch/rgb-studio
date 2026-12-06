"""Klavye / fare tepkileri (pynput): tuş adlarını OpenRGB LED adlarına çevirme, InputHooks (tekil: INPUT),
kilit tuşları ve tuş dalgası (ripple_overlay).

Bağlı olduğu modüller: temel
"""

from collections import deque
import colorsys
import math
import sys

from .temel import mix


# ----------------------------------------------------------------------------
# Klavye / fare tepkileri (pip install pynput)
# Basılan tuş sadece o anki ışık efekti için kullanılır, hiçbir yere kaydedilmez.
# ----------------------------------------------------------------------------

# Klavye ve farede aynı sıra: Kapalı – Mod değiştir – Renk değiştir – Tuş ışığı (2 çeşit)
KB_WAVE, KB_KEY = "Tuş ışığı (dalga)", "Tuş ışığı (sadece tuş)"
MS_ALL, MS_KEY = "Tuş ışığı (tüm fare)", "Tuş ışığı (sadece tuş)"
KB_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", KB_WAVE, KB_KEY)
MOUSE_REACTIONS = ("Kapalı", "Mod değiştir", "Renk değiştir", MS_ALL, MS_KEY)
OLD_REACTIONS = {"Tuş ışığı": KB_WAVE, "Flaş": MS_ALL}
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


def norm_led_name(name):
    n = str(name or "").strip().lower()
    return n[4:].strip() if n.startswith("key:") else n


def key_candidates(key):
    """pynput tuşunu OpenRGB LED adlarına çevirir (fiziksel konuma göre; Türkçe Q klavyede de çalışır)."""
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


class InputHooks:
    def __init__(self):
        self.events = deque(maxlen=128)
        self.started = False
        self.error = None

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
            self.kl = keyboard.Listener(on_press=lambda k: self.events.append(("key", key_candidates(k))))
            def on_click(x, y, button, pressed):     # None döndürmeli: False dönerse pynput dinlemeyi bırakır
                if pressed:
                    self.events.append(("click", getattr(button, "name", None)))

            self.ml = mouse.Listener(on_click=on_click)
            self.kl.daemon = self.ml.daemon = True
            self.kl.start()
            self.ml.start()
            self.error = None
        except Exception as e:
            self.error = f"Klavye/fare dinlenemedi: {e}"
            self.started = False

    def drain(self):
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


def rotate_hue(c, deg):
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    r, g, b = colorsys.hsv_to_rgb((h + deg / 360) % 1, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


RIPPLE_SPEED = 900.0     # yerleşim birimi / sn (yerleşim alanı 1000 birim genişliğinde)
RIPPLE_WIDTH = 45.0


def ripple_overlay(cols, positions, fx, now, color):
    """Tuşa basılan / tıklanan noktadan yayılan halka. Konumlar yerleşim alanında olduğu için
    dalga klavyeden kasa fanlarına, fareye, her cihaza gerçek mesafesine göre ulaşır."""
    out = list(cols)
    w2 = 2 * RIPPLE_WIDTH ** 2
    for t0, (ox, oy) in fx:
        age = now - t0
        fade = max(0.0, 1 - age / 1.2)
        if fade <= 0:
            continue
        radius = age * RIPPLE_SPEED
        for i, (px, py) in enumerate(positions):
            d = math.hypot(px - ox, py - oy)
            k = math.exp(-((d - radius) ** 2) / w2) * fade * 0.9
            if k > 0.02:
                out[i] = mix(out[i], color, min(1.0, k))
    return out
