"""App sınıfı: sayfa sınıflarını (mixin) birleştirir. Kurulum (__init__), arayüz iskeleti, tema değişimi,
sayfa geçişi, tepsi, OpenRGB bekçisi, çakışma izleyici, eksik paketler ve çıkış (_quit).
Arayüz motora self.cmds ile komut yollar, motor arayüze self.uiq ile haber verir; ortak alanlar self.lock altında.

Bağlı olduğu modüller: ayarlar, efektler, fan, ikon, kayit, motor, parcaciklar, sarki_modlari, sayfa_ayarlar, sayfa_cihazlar, sayfa_fan, sayfa_onizleme, sayfa_sistem, sayfa_sunucu, sayfa_yerlesim, ses, sistem, tema, tepkiler, yerlesim
"""

from types import SimpleNamespace
import json
import os
import queue
import sys
import threading
import time

try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
except ImportError:  # sadece efekt testleri için
    tk = None

from .efektler import RainbowWave
from .ses import AUDIO
from .sarki_modlari import ALL_EFFECTS
from .tepkiler import clean_react_time, INPUT, KB_REACTIONS, MOUSE_REACTIONS, OLD_REACTIONS
from .tuslar import KEYS, set_layout
from .dpi import clean_dpi, next_level, restore_buttons
from .ayarlar import APP_VERSION, load_settings, save_settings
from .sahne import bright_from_pct, set_slider_max, SLIDER_MAX
from .tema import (theme_full, upgrade_settings, DANGER, SUCCESS, ACC, ACC_H, apply_theme, BG, BUILTIN_THEMES, CARD, CARD2, FONT, FONT_B, FONT_S, FONT_T, GREEN,
    MUTED, PINK, TXT)
from .parcaciklar import flat_button, ScrollFrame, set_button_bg
from .fan import FAN
from .kayit import write_log
from .ses_cikis import OUTPUTS
from . import gorev_cubugu, guncelleme
from .sistem import (close_processes, find_conflicts, find_openrgb, launch_openrgb, missing_packages,
    openrgb_processes, ORGB_MODES, pip_install, raise_priority, relaunch, server_up, stop_openrgb, startup_setup)
from .ikon import apply_window_icon, create_shortcut, ICON_B64, icon_for_shortcut, load_icon_image
from .yerlesim import DIRECTIONS, FLOWS, FPS, FPS_CHOICES, SCENE_H, SCENE_W, set_scene_size
from .reklam import ad_card, ads_enabled, TEST_ADS
from .sayfa_onizleme import OnizlemeSayfasi
from .sayfa_ayarlar import AyarlarSayfasi
from .sayfa_cihazlar import CihazlarSayfasi
from .sayfa_yerlesim import YerlesimSayfasi
from .sayfa_ses import SesSayfasi
from .sayfa_fan import FanSayfasi
from .sayfa_sunucu import SunucuSayfasi
from .sayfa_sistem import SistemSayfasi
from .motor import Motor


class App(OnizlemeSayfasi, AyarlarSayfasi, CihazlarSayfasi, YerlesimSayfasi, SesSayfasi, FanSayfasi, SunucuSayfasi, SistemSayfasi, Motor):
    PAGES = (("preview", "💡  Önizleme"), ("layout", "🧭  Yerleşim"), ("settings", "🎨  Ayarlar"),
             ("devices", "🖥  Cihazlar"), ("audio", "🔊  Ses"), ("fan", "🌀  Fan"), ("server", "🛰  Sunucu"), ("system", "⚙  Sistem"))

    def __init__(self, root):
        self.root = root
        self._init_state()
        root.title("RGB Studio")
        root.configure(bg=BG)
        root.geometry("1400x900")
        root.minsize(980, 660)
        try:
            root.state("zoomed")
        except Exception:
            pass
        apply_window_icon(root, self.s.get("icon", ""))
        apply_theme(self._theme_colors(self.s.get("theme", "Mor")))
        root.configure(bg=BG)

        root.report_callback_exception = self._on_ui_error
        self._build_ui()
        root.after(60, self._tick)
        root.protocol("WM_DELETE_WINDOW", self._on_window_close)
        # Windows kapanırken / yeniden başlarken (WM_QUERYENDSESSION) ayarları hemen yaz
        root.protocol("WM_SAVE_YOURSELF", lambda: self._save_now())
        self._start_background()
        if "--tray" in sys.argv and self.tray is not None:
            root.withdraw()
        root.after(1500, self._check_deps)

    tksiz = False             # True: yeni (HTML) arayüz, Tk penceresi yok (TksizApp)

    @classmethod
    def headless(cls):
        """Tk penceresi olmadan App: yeni (HTML) arayüz bunu kullanır (pencere.py). Arka plan iş parçacıklarını
        başlatmaz; çağıran _start_background() der."""
        self = TksizApp.__new__(TksizApp)
        self.root = _Kok()
        self._init_state()
        self._tksiz_kur()
        return self

    def _init_state(self):
        """Ayarları okur, motorla paylaşılan alanları kurar. Tk'ye dokunmaz."""
        self.s = load_settings()
        upgrade_settings(self.s)
        self.user_themes = [dict(t) for t in (self.s.get("user_themes") or [])]
        self.layout_presets = [dict(p) for p in (self.s.get("layout_presets") or [])]

        self.lock = threading.Lock()
        self.cmds = queue.Queue()
        self.uiq = queue.Queue()
        self.wake = threading.Event()          # mod/renk değişince ve bas vurunca motoru hemen uyandırır
        AUDIO.wake = self.wake
        self.running = True
        self._quitting = False

        # ---- motorla paylaşılan ayarlar (lock ile) ----
        self.sel = set(self.s.get("selected") or [])
        self.fans = set(self.s.get("fans") or [])
        self.color_order = dict(self.s.get("color_order") or {})
        self.zone_cfg = {k: dict(v) for k, v in (self.s.get("zone_cfg") or {}).items()}
        self.layout = {k: dict(v) for k, v in (self.s.get("layout") or {}).items()}
        self.layout_ver = 0
        set_scene_size(*(self.s.get("scene_size") or (SCENE_W, SCENE_H))[:2])
        lc = self.s.get("layout_center") or [SCENE_W / 2, SCENE_H / 2]
        self.layout_center = (float(lc[0]), float(lc[1]))      # Birleşik akışta merkez (sürüklenebilir)
        self.layout_groups = [dict(g) for g in (self.s.get("layout_groups") or [])]   # [{id, name, members, dir}]
        self.layout_multi = set()          # yerleşimde seçili cihazlar (Ctrl ile çoklu)
        self.led_probe = None              # (bölge, LED no): LED yerleşimi penceresinde yanıp gösterilen LED
        self.flow = self.s.get("flow") if self.s.get("flow") in FLOWS else FLOWS[0]
        self.direction = self.s.get("direction") if self.s.get("direction") in DIRECTIONS else "Soldan sağa"
        self.palette = [{"rgb": tuple(p["rgb"]), "on": bool(p.get("on", True))} for p in (self.s.get("palette") or [])]
        if not self.palette:
            self.palette = [{"rgb": tuple(self.s["c1"]), "on": True}, {"rgb": tuple(self.s["c2"]), "on": True}]
        self.params = SimpleNamespace(c1=self.palette[0]["rgb"], c2=self.palette[0]["rgb"], colors=[],
                                      speed=float(self.s["speed"]))
        set_slider_max(self.s.get("slider_max"))
        self.bright_pct = max(0, min(100, int(self.s["brightness"])))
        self.brightness = bright_from_pct(self.bright_pct)
        by_name = {e.name: e for e in ALL_EFFECTS}
        self.effect_cls = by_name.get(self.s["effect"], RainbowWave)
        self.custom_modes = [dict(m) for m in (self.s.get("custom_modes") or [])]
        self.favorites = list(self.s.get("favorites") or [])
        self.mode_key = self.s.get("mode") or ("b:" + self.effect_cls.name)
        if self._mode_cls(self.mode_key) is None:
            self.mode_key = "b:" + self.effect_cls.name
        self.effect_cls = self._mode_cls(self.mode_key)
        # Önizleme: cihaza / gruba özel mod, gruplar, şemalar
        self.zone_modes = {k: v for k, v in (self.s.get("zone_modes") or {}).items() if self._mode_cls(v)}
        self.preview_groups = [dict(g) for g in (self.s.get("preview_groups") or [])]
        self.preview_presets = [dict(p) for p in (self.s.get("preview_presets") or [])]
        self.preview_multi = set()
        self.split_groups = bool(self.s.get("split_groups"))
        if not self.split_groups:          # ortak: iki sayfanın grup ve şemalarını birleştir
            self._merge_shared()
        self.zone_ov = {}
        self._sync_zone_ov()
        au = self._mode_audio(self.mode_key)
        self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
        self.intensity = max(1, min(100, int(self.s.get("intensity", 100)))) / 100
        self.fps = self.s.get("fps") if self.s.get("fps") in FPS_CHOICES else FPS
        self.react_colors = [tuple(c) for c in (self.s.get("react_colors") or [])] or [(255, 0, 0), (0, 200, 255)]
        rl = self.s.get("react_light") if isinstance(self.s.get("react_light"), dict) else {}
        self.react_light = {k: tuple(int(v) for v in rl[k][:3]) if isinstance(rl.get(k), list) and len(rl[k]) >= 3 else None
                            for k in ("kb", "ms")}       # tuş ışığının rengi (13.11); None = kendisi seçer
        self.react_time = clean_react_time(self.s.get("react_time"))       # tuş ışığının süresi (13.20)
        self.react_idx = 0
        self.color_seq = None      # Renk değiştir son renkleri (motor, 12.11)
        self.hue_shift = {}        # Renk değiştir ton kayması {bölge: (kendi renkli modda, palet modunda)} (motor, 12.14)
        self.color_switch = "random" if self.s.get("color_switch") == "random" else "list"
        self.lock_keys = dict(self.s.get("lock_keys") or {})
        self.lock_color = tuple(self.s.get("lock_color") or (0, 255, 140))
        self.hotkeys = [dict(h) for h in (self.s.get("hotkeys") or []) if h.get("keys")]
        INPUT.set_hotkeys(self.hotkeys)
        self.s["kb_layout"] = set_layout(self.s.get("kb_layout"))
        self.s["keys"] = KEYS.configure(self.s.get("keys"))      # tuş atamaları (13.5)
        self.s["dpi"] = clean_dpi(self.s.get("dpi"))
        KEYS.dpi = lambda: next_level(self.s)                    # "DPI değiştir" tuş eylemi (13.8)
        if KEYS.needed():
            INPUT.start()
        if KEYS.need_raw():
            INPUT.start_raw()
        self.lock_flash = bool(self.s.get("lock_flash", True))
        self.lock_flash_color = tuple(self.s.get("lock_flash_color") or (255, 255, 255))
        self.dev_count = 0
        self.connected = False
        self.connected_at = 0.0
        self.orgb_user_stopped = False
        self.orgb_state = {"up": False, "procs": 0, "pid": None}
        self.conflicts = []            # açık olan çakışan ışık programları
        self._conf_key = None
        self._last_fans = []
        self.power = True
        kb = OLD_REACTIONS.get(self.s.get("react_kb"), self.s.get("react_kb"))
        ms = OLD_REACTIONS.get(self.s.get("react_ms"), self.s.get("react_ms"))
        self.react_kb = kb if kb in KB_REACTIONS else "Kapalı"
        self.react_ms = ms if ms in MOUSE_REACTIONS else "Kapalı"
        self.test = None
        self.tray = None
        self.zone_info = []
        self.preview = {}
        self.scene_ui = []
        self.instances = {}
        self.page = None
        self.layout_sel = None
        self._tickn = 0
        self._strip_last = {}
        self.fan_names = ()
        self.fan_rows = {}
        self._sync_palette(save=False)

    def _start_background(self):
        """Motor, tepsi, OpenRGB bekçisi, çakışma izleyici, ses çıkışı, güncelleme denetimi (iki arayüzde ortak)."""
        threading.Thread(target=self._engine, daemon=True).start()
        self._start_tray()
        threading.Thread(target=self._launcher, daemon=True).start()
        threading.Thread(target=self._conflict_watch, daemon=True).start()
        OUTPUTS.start(lambda: self.s, lambda: self.uiq.put(("audio", None)))
        if self.s.get("auto_update", True):       # yeni sürüm varsa notlarını gösterip onaylanınca kurar
            threading.Thread(target=guncelleme.find, args=(lambda *f: self.uiq.put(("update_found", f)),),
                             daemon=True).start()
        threading.Thread(target=guncelleme.drop_backup, daemon=True).start()   # açıldık: güncelleme yedeği gerekmez
        if self.s.get("ttb_auto"):
            threading.Thread(target=gorev_cubugu.baslat, daemon=True).start()
        threading.Thread(target=restore_buttons, args=(self.s.get("keys"),), daemon=True).start()
        if sys.platform == "win32":            # RGB Studio.exe ve Başlangıç kaydı (arka planda)
            threading.Thread(target=self._startup_setup, daemon=True).start()
        if self.s.get("seen_version") != APP_VERSION and not guncelleme.is_dev_copy():
            # güncellemeden sonraki ilk açılış: bu sürümün yenilikleri bir kez gösterilir
            self.s["seen_version"] = APP_VERSION
            threading.Thread(target=guncelleme.whats_new, args=(lambda *n: self.uiq.put(("whats_new", n)),),
                             daemon=True).start()

    def _startup_setup(self):
        if startup_setup():          # 13.3 öncesi klasör düzeni temizlendi: masaüstü kısayolunun ikonu da taşındı
            create_shortcut(icon_for_shortcut(self.s.get("icon", "")))

    def _on_ui_error(self, exc, val, tb):
        """Arayüzdeki bir hata programı asla kapatmaz: kaydedilir, durum satırında gösterilir.
        Aynı hata art arda gelirse kaydı şişirmez: 30 sn'de bir, kaç kez tekrarlandığıyla yazılır."""
        try:
            import traceback
            try:
                text = "".join(traceback.format_exception(exc, val, tb, limit=30))
            except BaseException:             # ör. RecursionError: iz bile yazılamıyorsa kısa bilgi yaz
                text = f"{getattr(exc, '__name__', exc)}: {val}"
            seen = self.__dict__.setdefault("_err_seen", {})
            sig = text[-400:]
            now = time.time()
            last, count = seen.get(sig, (0.0, 0))
            if now - last < 30:
                seen[sig] = (last, count + 1)
                return
            if count:
                text += f"\n(bu hata önceki kayıttan sonra {count} kez daha tekrarlandı)"
            seen[sig] = (now, 0)
            try:
                path = write_log(text, "arayüz")
            except OSError:
                path = None
            try:
                self._set_status("Bir hata oldu, 'loglar' klasörüne kaydedildi" if path else "Bir hata oldu", "bad")
            except BaseException:
                pass
        except BaseException:
            pass

    # ================= Arayüz iskeleti =================
    def _build_ui(self):
        root = self.root
        root.configure(bg=BG)
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.configure("Vertical.TScrollbar", background=CARD2, troughcolor=BG, bordercolor=BG, arrowcolor=MUTED,
                     lightcolor=CARD2, darkcolor=CARD2)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        # kenar menü (☰ ile daralıp genişler)
        narrow = bool(self.s.get("sidebar_collapsed"))
        side = tk.Frame(root, bg=CARD, width=76 if narrow else 230)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        flat_button(side, "☰", self._toggle_sidebar, bg=CARD).pack(
            anchor="center" if narrow else "w", padx=12, pady=(12, 0))
        try:
            self._side_icon = tk.PhotoImage(data=ICON_B64)
            tk.Label(side, image=self._side_icon, bg=CARD).pack(pady=(10 if narrow else 6, 6))
        except Exception:
            pass
        if not narrow:
            tk.Label(side, text="RGB Studio", bg=CARD, fg=TXT, font=("Segoe UI Semibold", 16)).pack()
            tk.Label(side, text=f"sürüm {APP_VERSION}", bg=CARD, fg=MUTED, font=FONT_S).pack(pady=(0, 18))
        self.nav = {}
        for key, text in self.PAGES:
            label = text.split("  ", 1)[0] if narrow else text
            b = flat_button(side, label, lambda k=key: self._show_page(k), bg=CARD,
                            size="menu", anchor="center" if narrow else "w")
            b.pack(fill="x", padx=12 if not narrow else 8, pady=2)
            self.nav[key] = b
        self.power_btn = flat_button(side, "⏻" if narrow else "⏻  Işıklar açık", self._toggle_power, size="menu")
        self.power_btn.pack(side="bottom", fill="x", padx=12 if not narrow else 8, pady=16)
        if ads_enabled(self.s) and not narrow:      # Geliştirici testi: kenar menüde küçük reklam alanı
            ad_card(side, TEST_ADS[1], wide=False).pack(side="bottom", fill="x", padx=12, pady=(0, 4))
        if not self.power:
            set_button_bg(self.power_btn, CARD2)
            self.power_btn.configure(text="⏻" if narrow else "⏻  Işıklar kapalı")

        # sağ taraf
        main = tk.Frame(root, bg=BG)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)
        head = tk.Frame(main, bg=BG)
        head.grid(row=0, column=0, sticky="ew", padx=26, pady=(20, 0))
        head.columnconfigure(0, weight=1)
        self.page_title = tk.Label(head, text="", bg=BG, fg=TXT, font=FONT_T, anchor="w")
        self.page_title.grid(row=0, column=0, sticky="w")
        self.mode_badge = tk.Label(head, text="", bg=BG, fg=ACC_H, font=FONT_B, anchor="w")
        self.mode_badge.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.status = tk.Label(head, text="●  OpenRGB bekleniyor…", bg=CARD2, fg=MUTED, font=FONT, padx=14, pady=7)
        self.status.grid(row=0, column=1, rowspan=2, sticky="e")
        if getattr(self, "_status_now", None):
            self._set_status(*self._status_now)
        self.strip = tk.Canvas(main, height=4, bg=BG, highlightthickness=0)
        self.strip.grid(row=1, column=0, sticky="ew", padx=26, pady=(14, 0))
        self.strip_items = [self.strip.create_rectangle(0, 0, 0, 4, fill=ACC, outline="") for _ in range(60)]
        self.strip.bind("<Configure>", lambda e: self._layout_strip(e.width))
        if ads_enabled(self.s):                     # Geliştirici testi: başlığın altında geniş reklam alanı
            ad_card(main, TEST_ADS[0]).grid(row=3, column=0, sticky="ew", padx=26, pady=(0, 18))
        box = tk.Frame(main, bg=BG)
        box.grid(row=2, column=0, sticky="nsew", padx=26, pady=18)
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.pages = {}
        for key, _ in self.PAGES:
            f = tk.Frame(box, bg=BG)
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = f
        self._build_preview_page(self.pages["preview"])
        self._build_settings_page(self.pages["settings"])
        self._build_devices_page(self.pages["devices"])
        self._build_layout_page(self.pages["layout"])
        self._build_audio_page(self.pages["audio"])
        self._build_fan_page(self.pages["fan"])
        self._build_server_page(self.pages["server"])
        self._build_system_page(self.pages["system"])
        root.bind_all("<MouseWheel>", self._on_wheel)
        # ayar ancak kullanıcı bir şey yapınca değişir: tıklama / tuş bırakılınca 2 sn sonra kaydet
        # (zamanlayıcıyla sürekli denetlemek yok; değişen bir şey yoksa diske de yazılmaz)
        root.bind_all("<ButtonRelease>", lambda e: self._schedule_save(), add="+")
        root.bind_all("<KeyRelease>", lambda e: self._schedule_save(), add="+")
        self._show_page("preview")

    def _rebuild_ui(self):
        """Tema ya da menü değişince bütün arayüzü yeni renklerle yeniden kurar (motor çalışmaya devam eder)."""
        page = self.page or "preview"
        for w in list(self.root.winfo_children()):
            try:
                w.destroy()
            except Exception:
                pass
        self._strip_last, self.fan_names, self._fan_err_shown = {}, (), None
        self.fan_rows = {}
        self._build_ui()
        self._show_page(page)

    def _toggle_sidebar(self):
        self.s["sidebar_collapsed"] = not self.s.get("sidebar_collapsed")
        self.root.after(10, self._rebuild_ui)

    # ---- temalar ----
    def _theme_colors(self, name):
        if name in BUILTIN_THEMES:
            return BUILTIN_THEMES[name]
        t = next((t for t in self.user_themes if t["name"] == name), None)
        return theme_full(t["colors"]) if t else BUILTIN_THEMES["Mor"]

    def _apply_theme_name(self, name):
        apply_theme(self._theme_colors(name))
        self.s["theme"] = name
        save_settings(self.s)
        self.root.after(10, self._rebuild_ui)     # tıklanan düğme kendi komutu içinde silinmesin

    def _show_page(self, key):
        self.page = key
        self.pages[key].tkraise()
        for k, b in self.nav.items():
            set_button_bg(b, ACC if k == key else CARD)
        self.page_title.configure(text=dict(self.PAGES)[key].split("  ", 1)[-1])
        if key == "fan":
            FAN.start()
        elif key == "audio":
            self._render_audio()
        elif key == "system":
            self._render_system()
        elif key == "server":
            self._update_server_page()
        self.preview_view.invalidate()
        self.layout_view.invalidate()

    def _on_wheel(self, e):
        w = e.widget
        while w is not None:
            if isinstance(w, ScrollFrame):
                if w.can_scroll():
                    w.canvas.yview_scroll(int(-e.delta / 120), "units")
                return
            if isinstance(w, tk.Listbox):
                return
            w = getattr(w, "master", None)

    def _layout_strip(self, width):
        k = len(self.strip_items)
        for i, it in enumerate(self.strip_items):
            self.strip.coords(it, width * i / k, 0, width * (i + 1) / k + 1, 4)

    def _set_status(self, text, state):
        self._status_now = (text, state)       # arayüz yeniden kurulunca (tema, menü daraltma) geri yazılır
        self.status.configure(text="●  " + text, fg={"ok": GREEN, "wait": MUTED, "bad": PINK}[state])



    # ================= Tepsi, OpenRGB başlatıcı, paketler =================
    def _start_tray(self):
        try:
            import pystray
            from PIL import Image, ImageDraw  # noqa: F401  (yalnızca kurulu mu diye bakılıyor)
        except Exception:
            return
        try:
            img = load_icon_image(self.s.get("icon", ""))

            self.tray = pystray.Icon("RGB Studio", img, "RGB Studio", self._tray_menu())
            self.tray.run_detached()
        except Exception:
            self.tray = None

    # Sistem simgesine sağ tıklama menüsü: "göster" ve "çıkış" hep var, diğerleri Sistem sayfasından seçilir
    TRAY_ITEMS = (("power", "Işıkları aç / kapat"), ("next_mode", "Sonraki mod"), ("favorites", "Favori modlar"),
                  ("bright", "Parlaklık"), ("page", "Sayfa aç"), ("restart_orgb", "OpenRGB'yi yeniden başlat"),
                  ("restart", "RGB Studio'yu yeniden başlat"))
    TRAY_DEFAULT = ["power", "next_mode", "favorites"]

    def _tray_menu(self):
        import pystray

        def post(action):
            return lambda icon, item: self.uiq.put(("tray", action))

        on = set(self.s.get("tray_items", self.TRAY_DEFAULT))
        items = [pystray.MenuItem("RGB Studio'yu göster", post("show"), default=True)]
        if "power" in on:
            items.append(pystray.MenuItem("Işıkları aç / kapat", post("power")))
        if "next_mode" in on:
            items.append(pystray.MenuItem("Sonraki mod", post("next")))
        if "favorites" in on and self.favorites:
            items.append(pystray.MenuItem("Favori modlar", pystray.Menu(
                *[pystray.MenuItem(self._mode_name(k), post("mode:" + k)) for k in self.favorites])))
        if "bright" in on:
            items.append(pystray.MenuItem("Parlaklık", pystray.Menu(
                *[pystray.MenuItem(f"%{v}", post(f"bright:{v}")) for v in (100, 75, 50, 25, 10)])))
        if "page" in on:
            items.append(pystray.MenuItem("Sayfa aç", pystray.Menu(
                *[pystray.MenuItem(t, post("page:" + k)) for k, t in self._tray_pages()])))
        if "restart_orgb" in on:
            items.append(pystray.MenuItem("OpenRGB'yi yeniden başlat", post("orgb")))
        if "restart" in on:
            items.append(pystray.MenuItem("RGB Studio'yu yeniden başlat", post("restart")))
        items += [pystray.Menu.SEPARATOR, pystray.MenuItem("Çıkış", post("quit"))]
        return pystray.Menu(*items)

    def _tray_pages(self):
        return [(k, t.split("  ", 1)[-1]) for k, t in self.PAGES]

    def _refresh_tray(self):
        """Menü seçenekleri ya da favoriler değişince tepsi menüsünü yeniler."""
        if self.tray is None:
            return
        try:
            self.tray.menu = self._tray_menu()
            self.tray.update_menu()
        except Exception:
            pass

    def _tray_action(self, action):
        self._schedule_save()
        if action == "show":
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        elif action == "power":
            self._toggle_power()
        elif action == "next":
            self._next_mode()
        elif action.startswith("mode:"):
            self._sel_index = None
            self._apply_mode(action[5:])
        elif action.startswith("bright:"):
            self.bright_var.set(int(action[7:]))
            self._on_sliders()
        elif action.startswith("page:"):
            self._tray_action("show")
            self._show_page(action[5:])
        elif action == "orgb":
            self._restart_openrgb()
        elif action == "restart":
            self._save_now()
            relaunch(["--restarted"])
            self._quit()
        elif action == "quit":
            self._quit()

    def _on_window_close(self):
        if self.tray is not None and self.s.get("keep_in_tray", True):
            self.root.withdraw()
            if not self.s.get("tray_told"):
                self.s["tray_told"] = True
                try:
                    self.tray.notify("Arka planda çalışmaya devam ediyor. Saatin yanındaki mor simgeden açabilirsin.",
                                     "RGB Studio")
                except Exception:
                    pass
        else:
            self._quit()

    def _launcher(self):
        """OpenRGB bekçisi: kapanırsa, cevap vermezse ya da hiç cihaz bulamazsa kendiliğinden (yeniden) başlatır."""
        if sys.platform != "win32":
            return
        asked_locate, last_search = False, 0.0
        down_since = zero_since = None
        last_restart = 0.0
        while self.running:
            try:
                host, port = self.s["host"], int(self.s["port"])
                up = server_up(host, port)
                procs = openrgb_processes()
                now = time.time()
                self.orgb_state = {"up": up, "procs": len(procs), "pid": procs[0].pid if procs else None}
                if self.s.get("orgb_watch", True) and not self.orgb_user_stopped:
                    if not up:
                        zero_since = None
                        if not procs:
                            exe = self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None
                            if not exe and now - last_search > 60:
                                last_search = now
                                exe = find_openrgb(self.s.get("openrgb_path", ""))
                            if exe:
                                self.s["openrgb_path"] = exe
                                self._start_openrgb(exe)
                                last_restart, down_since = now, now
                                time.sleep(8)
                                continue
                            if not asked_locate:
                                asked_locate = True
                                self.uiq.put(("openrgb_locate?", None))
                        else:
                            down_since = down_since or now
                            if now - down_since > 25 and now - last_restart > 120:
                                last_restart, down_since = now, None
                                self.uiq.put(("status", ("OpenRGB sunucusu cevap vermiyor, yeniden başlatılıyor…", "wait")))
                                self._restart_openrgb(wait=True)
                                time.sleep(8)
                                continue
                    else:
                        down_since = None
                        if self.connected and self.dev_count == 0:
                            zero_since = zero_since or now
                            if now - zero_since > 40 and now - last_restart > 300:
                                last_restart, zero_since = now, None
                                self.uiq.put(("status", ("OpenRGB hiç cihaz bulamadı, yeniden başlatılıyor…", "wait")))
                                self._restart_openrgb(wait=True)
                                time.sleep(8)
                                continue
                        else:
                            zero_since = None
            except Exception:
                pass
            for _ in range(6):
                if not self.running:
                    return
                time.sleep(0.5)

    def _conflict_watch(self):
        """Çakışan ışık programlarını izler; istenirse kapatır; önceliği yükseltir."""
        while self.running:
            try:
                conf = find_conflicts()
                self.conflicts = conf
                if self.s.get("priority_mode", True):
                    raise_priority([p.pid for p in openrgb_processes()])
                if conf and self.s.get("auto_close_conflicts"):
                    n = close_processes([pid for c in conf for pid, _ in c["procs"]])
                    if n:
                        self.uiq.put(("status", (f"Çakışan ışık programı kapatıldı: "
                                                 f"{', '.join(c['app'] for c in conf)}", "ok")))
                        self.conflicts = find_conflicts()
            except Exception:
                pass
            for _ in range(8):
                if not self.running:
                    return
                time.sleep(0.5)

    def _close_conflict(self, app=None):
        targets = [c for c in self.conflicts if app is None or c["app"] == app]
        if not targets:
            return
        names = ", ".join(c["app"] for c in targets)
        extra = ""
        if any(c["app"] == "SteelSeries GG" for c in targets):
            extra = "\n\nNot: SteelSeries GG kapanınca Sonar ses ayarları ve GG'deki makrolar da kapanır."
        if not messagebox.askyesno("RGB Studio", f"{names} kapatılsın mı?{extra}"):
            return
        pids = [pid for c in targets for pid, _ in c["procs"]]

        def work():
            close_processes(pids)
            self.conflicts = find_conflicts()
            self.uiq.put(("status", (f"Kapatıldı: {names}", "ok")))
        threading.Thread(target=work, daemon=True).start()

    def _render_conflicts(self):
        key = tuple((c["app"], tuple(n for _, n in c["procs"])) for c in self.conflicts)
        if key == self._conf_key:
            return
        self._conf_key = key
        box = self.conf_box
        for w in box.winfo_children():
            w.destroy()
        if not self.conflicts:
            tk.Label(box, text="✓  Işıkları etkileyen başka bir program açık değil.", bg=CARD, fg=GREEN, font=FONT,
                     anchor="w").pack(fill="x")
            return
        tk.Label(box, text="Bu programlar da ışıklara yazıyor; açık kaldıkça renkler arada değişebilir:", bg=CARD,
                 fg=PINK, font=FONT, anchor="w").pack(fill="x", pady=(0, 6))
        for c in self.conflicts:
            row = tk.Frame(box, bg=CARD2, padx=14, pady=8)
            row.pack(fill="x", pady=3)
            row.columnconfigure(0, weight=1)
            tk.Label(row, text=c["app"], bg=CARD2, fg=TXT, font=FONT_B, anchor="w").grid(row=0, column=0, sticky="w")
            procs = ", ".join(sorted({n for _, n in c["procs"]}, key=str.lower))
            tk.Label(row, text=procs, bg=CARD2, fg=MUTED, font=FONT, anchor="w").grid(row=1, column=0, sticky="w")
            flat_button(row, "Kapat", lambda a=c["app"]: self._close_conflict(a), bg=DANGER, size="small").grid(
                row=0, column=1, rowspan=2)
        if len(self.conflicts) > 1:
            flat_button(box, "Hepsini kapat", lambda: self._close_conflict(None), bg=DANGER).pack(
                anchor="w", pady=(8, 0))

    def _start_openrgb(self, exe):
        try:
            launch_openrgb(exe, self.s["port"], hidden=self.s.get("orgb_mode") == ORGB_MODES[0])
            self.uiq.put(("status", ("OpenRGB başlatılıyor…", "wait")))
        except Exception as e:
            self.uiq.put(("error", f"OpenRGB başlatılamadı:\n{e}"))

    def _restart_openrgb(self, wait=False):
        self.orgb_user_stopped = False

        def work():
            procs = openrgb_processes()
            exe = None
            for pr in procs:
                try:
                    exe = exe or pr.exe()
                except Exception:
                    pass
            exe = exe or (self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None) \
                or find_openrgb(self.s.get("openrgb_path", ""))
            stop_openrgb()
            if exe:
                self.s["openrgb_path"] = exe
                self._start_openrgb(exe)
            else:
                self.uiq.put(("openrgb_locate?", None))
        if wait:
            work()
        else:
            threading.Thread(target=work, daemon=True).start()

    def _stop_openrgb_user(self):
        self.orgb_user_stopped = True                  # bekçi kendiliğinden açmasın
        threading.Thread(target=stop_openrgb, daemon=True).start()
        self._set_status("OpenRGB durduruldu", "wait")

    def _start_openrgb_user(self):
        self.orgb_user_stopped = False
        if server_up(self.s["host"], self.s["port"]):
            return
        exe = self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else find_openrgb("")
        if exe:
            self.s["openrgb_path"] = exe
            threading.Thread(target=self._start_openrgb, args=(exe,), daemon=True).start()
        else:
            self._locate_openrgb()

    def _ask_restart_openrgb(self):
        if messagebox.askyesno("RGB Studio", "OpenRGB açık ama SDK sunucusu kapalı.\n\n"
                                             "Kapatıp sunucusu açık şekilde yeniden başlatayım mı?"):
            self._restart_openrgb()

    def _locate_openrgb(self):
        messagebox.showinfo("RGB Studio", "OpenRGB.exe bulunamadı. Açılan pencereden OpenRGB.exe dosyasını seç,\n"
                                          "konumu kaydedilir ve bir daha sorulmaz.")
        path = filedialog.askopenfilename(title="OpenRGB.exe dosyasını seç",
                                          filetypes=[("OpenRGB", "OpenRGB.exe"), ("Programlar", "*.exe")])
        if path:
            self.s["openrgb_path"] = os.path.normpath(path)
            save_settings(self.s)
            if server_up(self.s["host"], self.s["port"]):
                return
            if openrgb_processes():
                self._restart_openrgb()
            else:
                self._start_openrgb(self.s["openrgb_path"])

    def _check_deps(self):
        missing = missing_packages()
        if not missing or self.s.get("deps_declined") == missing:
            return
        if messagebox.askyesno("RGB Studio", "Bazı özellikler için şu paketler eksik:\n\n  " + "\n  ".join(missing) +
                               "\n\nŞimdi otomatik kurayım mı? (internet gerekir, 1-2 dakika sürebilir)"):
            self._install_deps(missing)
        else:
            self.s["deps_declined"] = missing

    def _install_deps(self, pkgs):
        self._set_status("Paketler kuruluyor…", "wait")
        threading.Thread(target=lambda: self.uiq.put(("deps_done", pip_install(pkgs))), daemon=True).start()

    def _deps_done(self, ok, output):
        if ok:
            if messagebox.askyesno("RGB Studio", "Paketler kuruldu. Program yeniden başlatılsın mı?"):
                relaunch(["--restarted"])
                self._quit()
        else:
            messagebox.showerror("RGB Studio", "Kurulum başarısız oldu:\n\n" + output)

    def _show_release_notes(self, ver, notes, url=None):
        """Sürüm notları penceresi. url verilirse yeni sürüm bulunmuştur: 'Güncelle' ile kurulur."""
        win = tk.Toplevel(self.root, bg=CARD, padx=24, pady=20)
        win.title("RGB Studio " + ("yeni sürüm" if url else "yenilikler"))
        win.transient(self.root)
        win.minsize(520, 0)
        head = (f"Yeni sürüm bulundu: {ver}  (şu an {APP_VERSION})" if url
                else f"RGB Studio {ver} sürümüne güncellendi. Yenilikler:")
        tk.Label(win, text=head, bg=CARD, fg=TXT, font=FONT_B, anchor="w").pack(fill="x", pady=(0, 10))
        box = tk.Frame(win, bg=CARD2, padx=12, pady=10)
        box.pack(fill="both", expand=True)
        lines = [("•  " + ln.strip()[2:]) if ln.strip().startswith(("- ", "* ")) else ln.replace("#", "").strip()
                 for ln in str(notes or "Not yazılmamış.").splitlines()]
        tk.Label(box, text="\n".join(lines).strip(), bg=CARD2, fg=TXT, font=FONT, anchor="w", justify="left",
                 wraplength=620).pack(fill="both", expand=True)
        btns = tk.Frame(win, bg=CARD)
        btns.pack(fill="x", pady=(14, 0))
        if url:
            def go():
                win.destroy()
                self._set_status(f"{ver} indiriliyor…", "ok")
                threading.Thread(target=guncelleme.install_async,
                                 args=(ver, url, lambda v: self.uiq.put(("updated", v)),
                                       lambda e: self.uiq.put(("update_failed", e))), daemon=True).start()

            flat_button(btns, "Güncelle ve yeniden başlat", go, bg=SUCCESS).pack(side="right")
            flat_button(btns, "Sonra", win.destroy, bg=DANGER).pack(side="right", padx=8)
        else:
            flat_button(btns, "Tamam", win.destroy, bg=SUCCESS).pack(side="right")
        return win

    def _update_found(self, ver, url, notes):
        self._show_release_notes(ver, notes, url)

    def _updated(self, ver):
        """Yeni sürüm kuruldu: yeni sürümü başlatıp bu kopyayı kapatır."""
        self._set_status(f"Yeni sürüm {ver} kuruldu, yeniden başlatılıyor…", "ok")
        try:
            relaunch(["--restarted"])
        finally:
            self.root.after(800, self._quit)

    def _quit(self):
        if self._quitting:
            return
        self._quitting = True
        self.running = False
        self.wake.set()
        if not getattr(self, "_settings_reset", False):     # "Bütün ayarları sıfırla" sonrası yazılmaz
            self._save_now()
        if self.s.get("ttb_auto"):
            gorev_cubugu.kapat()               # görev çubuğu RGB Studio ile açılıp kapanır
        FAN.stop(wait=3.0)
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.after(150, self.root.destroy)

    def _collect_settings(self):
        """Bellekteki bütün ayarları self.s'e yazar."""
        with self.lock:
            self.s.update({
                "speed": round(self.params.speed, 3), "brightness": int(self.bright_pct), "slider_max": dict(SLIDER_MAX),
                "effect": self.effect_cls.name, "mode": self.mode_key, "selected": sorted(self.sel),
                "fans": sorted(self.fans), "custom_modes": self.custom_modes, "favorites": list(self.favorites),
                "intensity": int(round(self.intensity * 100)), "react_colors": [list(c) for c in self.react_colors], "color_switch": self.color_switch,
                "react_time": dict(self.react_time), "lock_keys": dict(self.lock_keys), "lock_color": list(self.lock_color),
                "lock_flash": self.lock_flash, "hotkeys": [dict(h) for h in self.hotkeys], "lock_flash_color": list(self.lock_flash_color),
                "layout_presets": self.layout_presets, "zone_modes": dict(self.zone_modes),
                "preview_groups": self.preview_groups, "preview_presets": self.preview_presets,
                "split_groups": self.split_groups,
                "color_order": self.color_order, "react_kb": self.react_kb, "react_ms": self.react_ms,
                "palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette],
                "flow": self.flow, "direction": self.direction, "layout": self.layout, "zone_cfg": self.zone_cfg,
                "c1": list(self.params.c1), "c2": list(self.params.c2),
            })

    def _save_now(self):
        self._collect_settings()
        save_settings(self.s)
        self._saved_json = json.dumps(self.s, sort_keys=True, ensure_ascii=False, default=str)

    def _schedule_save(self, delay=2000):
        """Bir değişiklikten sonra kaydı erteler: art arda tıklamalarda (kaydırıcı sürükleme gibi) yalnızca
        sonuncusundan 2 sn sonra bir kez yazılır."""
        if self.tksiz:                        # yeni arayüz: Tk zamanlayıcısı yok, hemen yaz (içerik aynıysa yazılmaz)
            return self._autosave()
        if getattr(self, "_save_job", None):
            try:
                self.root.after_cancel(self._save_job)
            except Exception:
                pass
        self._save_job = self.root.after(delay, self._autosave)

    def _autosave(self):
        """Ayarlar yalnızca kapanışta yazılırdı: bilgisayar kapanınca / yeniden başlayınca program kapanış
        adımını yapamadan sonlandığından son değişiklikler kayboluyordu. Artık kullanıcı bir şey değiştirince
        (_schedule_save) ve Windows kapanırken yazılır; içerik aynıysa diske yazılmaz."""
        self._save_job = None
        if getattr(self, "_quitting", False) or getattr(self, "_settings_reset", False):
            return
        try:
            self._collect_settings()
            cur = json.dumps(self.s, sort_keys=True, ensure_ascii=False, default=str)
            if cur != getattr(self, "_saved_json", None):
                save_settings(self.s)
                self._saved_json = cur
        except Exception as e:
            write_log(f"otomatik kayıt yapılamadı: {e}", "ayarlar")


# ----------------------------------------------------------------------------
# Yeni (HTML) arayüz için Tk'siz App. Sayfa sınıflarındaki mantık (mod uygulama, gruplar, şemalar, yerleşim...)
# aynen kullanılır; yalnızca Tk parçalarını çizen yöntemler boştur ve parçaların yerinde her çağrıyı yutan
# _Yok durur. Çizimi sayfa (arayuz/sayfalar/*.js) kendi yapar: durumu Kopru üzerinden okur.
# ----------------------------------------------------------------------------
class _Yok:
    """Olmayan Tk parçası: her özelliği, çağrıyı ve dizini yutar; boş ve yanlış (False) sayılır."""
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return self

    def __call__(self, *a, **k):
        return self

    __getitem__ = __getattr__

    def __bool__(self):
        return False

    def __iter__(self):
        return iter(())


class _Etiket(_Yok):
    """Yazısı sayfaya gösterilecek etiket: son yazıyı saklar (ör. kilit tuşu bilgisi)."""
    text = ""

    def configure(self, **kw):
        self.text = kw.get("text", self.text)

    config = configure

    def winfo_exists(self):
        return True


class _Deger:
    """tk.IntVar / BooleanVar yerine."""
    def __init__(self, value=0):
        self._v = value

    def get(self):
        return self._v

    def set(self, v):
        self._v = v


class _Kok(_Yok):
    """Tk kök penceresi yerine: after() bir zamanlayıcı iş parçacığıyla çalışır."""
    def after(self, ms, fn=None, *args):
        t = threading.Timer(max(0, ms) / 1000, fn, args)
        t.daemon = True
        t.start()
        return t

    def after_cancel(self, job):
        job.cancel()


def _bos(self, *a, **k):
    return None


class TksizApp(App):
    tksiz = True
    # yalnızca Tk parçalarını çizen / boyayan yöntemler
    for _ad in ("_fill_mode_list", "_update_mode_ui", "_pv_refresh", "_pv_tab", "_lay_tab", "_paint_flow",
                "_paint_reactions", "_render_groups", "_render_presets", "_render_palette", "_render_react_colors",
                "_render_hotkeys", "_render_devices", "_render_system", "_rebuild_ui", "_show_page", "_render_audio",
                "_update_fan_page", "_update_server_page", "_render_conflicts", "_slider_info", "_tick",
                "_check_deps", "_show_release_notes"):
        locals()[_ad] = _bos
    del _ad

    def _tksiz_kur(self):
        from .sahne import pct_from_speed
        self.speed_var = _Deger(pct_from_speed(self.params.speed))
        self.bright_var = _Deger(int(self.bright_pct))
        self.intensity_var = _Deger(int(round(self.intensity * 100)))
        for ad in ("speed_lbl", "bright_lbl", "intensity_lbl", "preview_view", "layout_view", "listbox", "status"):
            setattr(self, ad, _Yok())
        self.lock_info = _Etiket()
        self.sel_index = self._sel_index = None
        self.list_map = []
        self.lay_tab = self.pv_tab = None
        self._status_now = ("Bağlanıyor…", "wait")
        if self.split_groups:             # tek sayfa: gruplar ve şemalar her zaman ortak
            self._set_split_groups(False)

    def _set_status(self, text, state):
        self._status_now = (text, state)
        self.uiq.put(("status", (text, state)))

    def _toggle_power(self):
        with self.lock:
            self.power = not self.power
        self.wake.set()
