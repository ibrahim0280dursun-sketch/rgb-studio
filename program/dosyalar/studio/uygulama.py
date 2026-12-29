"""App: programın durumu ve işleri. Mantık sınıflarını (Modlar, IsikAyarlari, Duzen, Motor) birleştirir; kendisi ayarları,
tepsiyi, OpenRGB bekçisini, çakışma izleyiciyi, cihaz listesini, temaları ve çıkışı (_quit) yürütür. Pencereyi bilmez:
sayfa (arayuz/) buraya Kopru üzerinden ulaşır. Motora self.cmds ile komut gider, motor ve arka plan iş parçacıkları
self.uiq'ya yazar (pencere.run boşaltır); ortak alanlar self.lock altında.

Bağlı olduğu modüller: ayarlar, bildirim, dpi, duvar_studio, duzen, efektler, ekolayzir, fan, gorev_cubugu, guncelleme, ikon, isik_ayar, kayit, modlar, motor, oyun_isik, ozellikler, sahne,
sarki_modlari, ses, ses_cikis, coklu_cikis, ses_eklenti, sistem, tema, tepkiler, tepsi, tuslar, yerlesim, yokluk
"""

from types import SimpleNamespace
import copy
import json
import os
import queue
import sys
import threading
import time

from .efektler import RainbowWave
from .ses import AUDIO
from .sarki_modlari import ALL_EFFECTS
from .tepkiler import clean_react_time, INPUT, KB_REACTIONS, MOUSE_REACTIONS, OLD_REACTIONS
from .tuslar import KEYS, set_layout
from .dpi import clean_dpi, next_level, restore_buttons
from .ayarlar import APP_VERSION, load_settings, save_settings
from .sahne import bright_from_pct, pct_from_speed, set_slider_max, SLIDER_MAX
from .tema import BUILTIN_THEMES, hex_to_rgb, theme_full, upgrade_settings
from .fan import FAN
from .kayit import bir_kez, gunluk, write_log
from .ekolayzir import eq_temizle
from .coklu_cikis import COKLU
from .ses_cikis import OUTPUTS
from .oyun_isik import OYUN, oyun_ayari
from . import bildirim, gorev_cubugu, guncelleme, ozellikler, ses_eklenti, surec
from .duvar_studio import kutuphane
from .sistem import (find_conflicts, find_openrgb, launch_openrgb, openrgb_processes, ORGB_MODES,
    pip_install, raise_priority, server_up, stop_openrgb, startup_setup)
from .ikon import create_shortcut
from .tepsi import Tepsi
from .yerlesim import DIRECTIONS, FLOWS, FPS, FPS_CHOICES, SCENE_H, SCENE_W, set_scene_size
from .modlar import Modlar
from .isik_ayar import IsikAyarlari
from .duzen import Duzen
from .motor import Motor
from .yokluk import Yokluk

PAGES = (("modlar", "Modlar"), ("isiklar", "Işıklar"), ("ses", "Ses"), ("fan", "Fanlar"), ("cihazlar", "Cihazlar"), ("tuslar", "Tuşlar"), ("sunucu", "Sunucu"),
         ("duvar", "Duvar kağıdı"), ("gorev", "Görev çubuğu"), ("tema", "Tema"), ("telefon", "Telefon"), ("sistem", "Sistem"))      # telefondaki sırayla


def bekci_karari(izle, up, procs, exe, cevapsiz, cihazsiz, baslatma, arama, soruldu):
    """OpenRGB bekçisinin kararı (_launcher uygular). Süreler sn: cevapsiz / cihazsiz = ne zamandır öyle, baslatma / arama = son
    başlatmadan / exe aramasından beri. "bekle" | "baslat" | "ara" (exe'yi) | "sor" (yerini) | yeniden başlat: "cevapsiz", "cihazsiz"."""
    if not izle:
        return "bekle"
    if up:
        return "cihazsiz" if cihazsiz > 40 and baslatma > 300 else "bekle"
    if procs:
        return "cevapsiz" if cevapsiz > 25 and baslatma > 120 else "bekle"
    if exe:
        return "baslat"
    if arama > 60:
        return "ara"
    return "bekle" if soruldu else "sor"


class App(Modlar, IsikAyarlari, Duzen, Motor):
    # Bellekte aynı adla tutulan ayarlar. Yalnızca _collect_settings self.s'e yazar; değiştiren kod alanı değiştirir, _autosave der.
    FIELDS = ("color_order", "color_switch", "custom_modes", "direction", "favorites", "flow", "fps", "hotkeys", "layout",
              "layout_center", "layout_groups", "layout_presets", "lock_color", "lock_flash", "lock_flash_color", "lock_keys",
              "react_colors", "react_kb", "react_light", "react_ms", "react_time", "user_themes", "zone_bright", "zone_cfg", "zone_modes", "ortak_hiz")

    def __init__(self):
        """Ayarları okur, motorla paylaşılan alanları kurar. İş parçacıklarını başlatmaz: çağıran _start_background() der."""
        self.s = load_settings()
        upgrade_settings(self.s)
        self.s["eq"] = eq_temizle(self.s.get("eq"))
        self.s["bildirim_isik"] = bildirim.temizle(self.s.get("bildirim_isik"))
        ozellikler.yukselt(self.s)
        self.bildirimler = bildirim.Bildirimler()
        self.bildirim_isigi = None             # yanan bildirim ışığı: (başladığı an, {bölge: renk}); motor okur
        self.user_themes = [dict(t) for t in (self.s.get("user_themes") or [])]
        self.layout_presets = [dict(p) for p in (self.s.get("layout_presets") or [])]

        self.lock = threading.Lock()
        self._kayit_kilidi = threading.Lock()  # sayfa ve telefon aynı anda kaydedebilir: ikisi de aynı geçici dosyaya yazar
        self.cmds = queue.Queue()
        self.uiq = queue.Queue()
        self.wake = threading.Event()          # mod/renk değişince ve bas vurunca motoru hemen uyandırır
        AUDIO.wake = INPUT.wake = self.wake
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
        self.layout_multi = set()          # sahnede seçili cihazlar
        self.led_probe = None              # (bölge, LED no): LED yerleşimi penceresinde yanıp gösterilen LED
        self.flow = self.s.get("flow") if self.s.get("flow") in FLOWS else FLOWS[0]
        self.direction = self.s.get("direction") if self.s.get("direction") in DIRECTIONS else "Soldan sağa"
        self.palette = [{"rgb": tuple(p["rgb"]), "on": bool(p.get("on", True))} for p in (self.s.get("palette") or [])]
        if not self.palette:
            self.palette = [{"rgb": tuple(self.s["c1"]), "on": True}, {"rgb": tuple(self.s["c2"]), "on": True}]
        self.params = SimpleNamespace(c1=self.palette[0]["rgb"], c2=self.palette[0]["rgb"], colors=[],
                                      speed=float(self.s["speed"]))
        set_slider_max(self.s.get("slider_max"))
        self.speed_pct = pct_from_speed(self.params.speed)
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
        # cihaza özel mod
        self.zone_modes = {k: v for k, v in (self.s.get("zone_modes") or {}).items() if self._mode_cls(v)}
        self.zone_bright = {str(z): max(0, min(100, int(b))) for z, b in (self.s.get("zone_bright") or {}).items() if isinstance(b, (int, float))}
        self.ortak_hiz, self.yuklu_sema = self.s.get("ortak_hiz") is True, None
        self._merge_old_presets()
        self.zone_ov, self.deneme = {}, None
        self._sync_zone_ov()
        au = self._mode_audio(self.mode_key)
        self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
        self.params.tarif = self._mode_tarif(self.mode_key)
        self.intensity = max(1, min(100, int(self.s.get("intensity", 100)))) / 100
        self._animasyon_yukle()
        self._isi_yukle()
        self.fps = self.s.get("fps") if self.s.get("fps") in FPS_CHOICES else FPS
        self.react_colors = [tuple(c) for c in (self.s.get("react_colors") or [])] or [(255, 0, 0), (0, 200, 255)]
        rl = self.s.get("react_light") if isinstance(self.s.get("react_light"), dict) else {}
        self.react_light = {k: tuple(int(v) for v in rl[k][:3]) if isinstance(rl.get(k), list) and len(rl[k]) >= 3 else None
                            for k in ("kb", "ms")}       # tuş ışığının rengi (13.11); None = kendisi seçer
        self.react_time = clean_react_time(self.s.get("react_time"))       # tuş ışığının süresi (13.20)
        self.react_idx = 0
        self.color_seq = None      # Renk değiştir son renkleri (motor, 12.11)
        self.uyari_an = -1e9       # klavyedeki pil uyarısının başladığı an (motor, perf_counter)
        self.hue_shift = {}        # Renk değiştir ton kayması {bölge: (kendi renkli modda, palet modunda)} (motor, 12.14)
        self.color_switch = "random" if self.s.get("color_switch") == "random" else "list"
        self.lock_keys = dict(self.s.get("lock_keys") or {})
        self.lock_color = tuple(self.s.get("lock_color") or (0, 255, 140))
        self.hotkeys = [dict(h) for h in (self.s.get("hotkeys") or []) if h.get("keys")]
        INPUT.set_hotkeys(self.hotkeys)
        self.s["kb_layout"] = set_layout(self.s.get("kb_layout"))
        KEYS.izin, FAN.izin = ozellikler.acik(self.s, "tuslar"), ozellikler.acik(self.s, "fan")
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
        self.power = True
        self.yokluk = Yokluk(self)     # başında yokken ışığı geçici kısar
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
        self.lock_info, self._lock_found = "", []      # kilit LED'i bilgisi (_update_lock_info)
        self._status_now = ("Bağlanıyor…", "wait")
        self._sync_palette()

    def _restore_buttons(self):
        """Farenin ek düğme haritası (dpi.py); tuş atamaları kapalıysa fareye hiç yazılmaz."""
        if ozellikler.acik(self.s, "tuslar"):
            threading.Thread(target=restore_buttons, args=(self.s.get("keys"),), daemon=True).start()

    def _pil_uyarisi(self):
        """Kulaklığın pili azaldı (ses_cikis): klavye kısa süre kırmızı yanıp söner."""
        self.uyari_an = time.perf_counter()
        self.wake.set()

    def _start_background(self):
        """Motor, tepsi, OpenRGB bekçisi, çakışma izleyici, ses çıkışı, güncelleme denetimi."""
        threading.Thread(target=self._engine, daemon=True).start()
        self._start_tray()
        threading.Thread(target=self.yokluk.izle, daemon=True, name="yokluk").start()
        threading.Thread(target=self._launcher, daemon=True).start()
        threading.Thread(target=self._conflict_watch, daemon=True).start()
        threading.Thread(target=self._bildirim_izle, daemon=True).start()
        FAN.follow(self.s.get("fan_cfg") or {}, lambda: self.running)      # Fan sayfası açılmasa da ayar uygulanır
        OUTPUTS.start(lambda: self.s, lambda: self.uiq.put(("audio", None)), self._autosave, self._pil_uyarisi)
        COKLU.start(lambda: self.s, lambda: self.uiq.put(("audio", None)))
        ses_eklenti.yaz(self.s)
        threading.Thread(target=ses_eklenti.izle, args=(lambda: self.running, lambda: self.uiq.put(("audio", None))), daemon=True, name="ses eklentisi").start()
        if self.s.get("auto_update", True):       # yeni sürüm varsa notlarını gösterip onaylanınca kurar
            threading.Thread(target=guncelleme.find, args=(lambda *f: self.uiq.put(("update_found", f)),),
                             daemon=True).start()
        threading.Thread(target=guncelleme.drop_backup, daemon=True).start()   # açıldık: güncelleme yedeği gerekmez
        if self.s.get("ttb_auto") and ozellikler.acik(self.s, "gorev"):
            threading.Thread(target=gorev_cubugu.baslat, daemon=True).start()
        # kapalıyken de: ayarlar sıfırlandıysa oyunun klasöründe kalan dosya silinir
        threading.Thread(target=OYUN.uygula, args=({**oyun_ayari(self.s), "acik": ozellikler.calisir(self.s, "oyun")}, self.wake), daemon=True).start()
        self._restore_buttons()
        if sys.platform == "win32":            # RGB Studio.exe ve Başlangıç kaydı (arka planda)
            threading.Thread(target=self._startup_setup, daemon=True).start()
        if self.s.get("seen_version") != APP_VERSION and not guncelleme.is_dev_copy():
            # güncellemeden sonraki ilk açılış: bu sürümün yenilikleri bir kez gösterilir
            self.s["seen_version"] = APP_VERSION
            threading.Thread(target=guncelleme.whats_new, args=(lambda *n: self.uiq.put(("whats_new", n)),),
                             daemon=True).start()

    def _startup_setup(self):
        if startup_setup():          # 13.3 öncesi klasör düzeni temizlendi: masaüstü kısayolunun ikonu da taşındı
            create_shortcut()

    # ---- temalar ----
    def _theme_colors(self, name):
        if name in BUILTIN_THEMES:
            return BUILTIN_THEMES[name]
        t = next((t for t in self.user_themes if t["name"] == name), None)
        return theme_full(t["colors"]) if t else BUILTIN_THEMES["Mor"]

    def _apply_theme_name(self, name):
        self.s["theme"] = name
        self._autosave()

    def _set_status(self, text, state):
        self._status_now = (text, state)
        self.uiq.put(("status", (text, state)))

    def _bildir(self, text, state="ok", sn=6):
        """Geçici ileti: sn saniye sonra (0: sıradaki iletiye kadar) sayfa asıl duruma, kaç cihaz bağlı olduğuna döner (kopru.js: durumYaz)."""
        self.uiq.put(("bildiri", (text, state, sn)))

    # ================= Cihazlar =================
    def _hide_zone(self, zid, hide):
        """Cihazı listeden gizler / geri getirir. Sadece görünüm: ışığı açık/kapalı durumu değişmez."""
        lst = [x for x in (self.s.get("hidden_zones") or []) if x != zid]
        if hide:
            lst.append(zid)
        self.s["hidden_zones"] = lst

    def _dev_info_text(self, z):
        zid = z["zid"]
        zc = self.zone_cfg.get(zid, {})
        nled = f"{z['n']} LED" if z["n"] else "LED yok"
        if zc.get("vleds") and zc["vleds"] != z["n"] and not (z["hi"] > z["lo"]):
            nled += f" (görünen {zc['vleds']})"
        parts = [nled, f"Renk: {self.color_order.get(zid, 'RGB')}"]
        if (zc.get("fan") or {}).get("on"):
            parts.append(f"{zc['fan'].get('count', 3)} fan halkası")
        b = zc.get("bright", 100)
        if b != 100:
            parts.append(f"Parlaklık %{b}")
        fps = getattr(self, "dev_fps", {}).get(z.get("dev_index"))
        if fps is not None:           # gerçekte gönderilen kare (hedef 144; cihaz / OpenRGB yetişemezse düşük kalır)
            parts.append(f"{fps} kare/sn")
        return "  ·  ".join(parts)

    def _select_many(self, ids, on):
        with self.lock:
            for zid in ids:
                (self.sel.add if on else self.sel.discard)(zid)
        self.wake.set()

    def _on_devices(self, info):
        known = set(self.s.get("known") or [])
        with self.lock:
            for z in info:
                zid = z["zid"]
                if zid not in known:                 # yeni cihaz (RAM, ekran kartı vb.) -> otomatik aktif
                    self.sel.add(zid)
                    if z["fan_ok"] and z["fan_hint"]:
                        self.fans.add(zid)
                    known.add(zid)
            ok_ids = {z["zid"] for z in info if z["fan_ok"]}
            all_ids = {z["zid"] for z in info}
            self.fans = {f for f in self.fans if f in ok_ids or f not in all_ids}
            self.zone_info = info
        self.s["known"] = sorted(known)
        self._update_lock_info()

    def _zone_live(self, zid, **kw):
        """Bölge ayarını pencere açıkken canlı uygula (sahnede hemen görünsün)."""
        with self.lock:
            self.zone_cfg.setdefault(zid, {}).update(kw)
            self.layout_ver += 1
        self.wake.set()

    # ================= Tepsi, OpenRGB başlatıcı, paketler =================
    # Sistem simgesine sağ tıklama menüsü: "göster" ve "çıkış" hep var, diğerleri Sistem sayfasından seçilir
    TRAY_ITEMS = (("power", "Işıkları aç / kapat"), ("next_mode", "Sonraki mod"), ("favorites", "Favori modlar"),
                  ("bright", "Parlaklık"), ("page", "Sayfa aç"), ("restart_orgb", "OpenRGB'yi yeniden başlat"),
                  ("restart", "RGB Studio'yu yeniden başlat"))
    TRAY_DEFAULT = ["power", "next_mode", "favorites"]

    def sayfalar(self):
        """Menüde görünen sayfalar: PAGES'ten kapatılan özelliklerinki çıkar. Wallpaper Engine yoksa Duvar kağıdı da görünmez."""
        return [(k, ad) for k, ad in PAGES if ozellikler.acik(self.s, k) and (k != "duvar" or kutuphane.we_klasoru())]

    def _start_tray(self):
        try:
            self.tray = Tepsi("RGB Studio", self._tray_menu, lambda eylem: self.uiq.put(("tray", eylem)), kilit=self.yokluk.kilit)
        except Exception as e:
            gunluk(f"tepsi simgesi açılamadı: {e!r}")

    def _tray_menu(self):
        """Tepsi menüsünün öğeleri (tepsi.Tepsi); her sağ tıkta yeniden okunur."""
        on = set(self.s.get("tray_items", self.TRAY_DEFAULT))
        items = [("RGB Studio'yu göster", "show")]
        if "power" in on:
            items.append(("Işıkları aç / kapat", "power"))
        if "next_mode" in on:
            items.append(("Sonraki mod", "next"))
        favoriler = [k for k in self.favorites if self._mode_acik(k)]
        if "favorites" in on and favoriler:
            items.append(("Favori modlar", [(self._mode_name(k), "mode:" + k) for k in favoriler]))
        if "bright" in on:
            items.append(("Parlaklık", [(f"%{v}", f"bright:{v}") for v in (100, 75, 50, 25, 10)]))
        if "page" in on:
            items.append(("Sayfa aç", [(t, "page:" + k) for k, t in self.sayfalar()]))
        if "restart_orgb" in on:
            items.append(("OpenRGB'yi yeniden başlat", "orgb"))
        if "restart" in on:
            items.append(("RGB Studio'yu yeniden başlat", "restart"))
        return items + [None, ("Çıkış", "quit?")]

    def _tray_action(self, action):
        """Pencereyi ilgilendirmeyen tepsi eylemleri; göster / sayfa / yeniden başlat / çıkış pencere.py'de."""
        if action == "power":
            with self.lock:
                self.power = not self.power
            self.wake.set()
        elif action == "next":
            self._next_mode()
        elif action.startswith("mode:"):
            self._apply_mode(action[5:])
        elif action.startswith("bright:"):
            self._parlaklik_ver(action[7:])
        elif action == "orgb":
            self._restart_openrgb()
        self._autosave()

    def _set_tray_item(self, key, on):
        items = [k for k, _ in self.TRAY_ITEMS if k in self.s.get("tray_items", self.TRAY_DEFAULT)]
        if on and key not in items:
            items.append(key)
        elif not on and key in items:
            items.remove(key)
        self.s["tray_items"] = [k for k, _ in self.TRAY_ITEMS if k in items]

    def _check_updates_now(self):
        """Sistem > 'Güncellemeleri şimdi denetle': GitHub'daki son sürüme bakar (arka planda).
        Yeni sürüm varsa notlarını 'Güncelle ve yeniden başlat' düğmesiyle gösterir."""

        def work():
            try:
                self.uiq.put(("update_check", guncelleme.check_latest()))
            except Exception as e:
                self.uiq.put(("update_check", f"Denetlenemedi: {e}"))

        threading.Thread(target=work, daemon=True).start()

    def _save_user_theme(self, old_name, name, cols):
        t = next((t for t in self.user_themes if t["name"] == old_name), None)
        if t:
            t.update({"name": name, "colors": dict(cols)})
            if self.s.get("theme") == old_name:
                self.s["theme"] = name
        else:
            self.user_themes.append({"name": name, "colors": dict(cols)})

    def _remove_user_theme(self, name):
        self.user_themes = [t for t in self.user_themes if t["name"] != name]
        if self.s.get("theme") == name:
            self._apply_theme_name("Mor")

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
                izle = self.s.get("orgb_watch", True) and not self.orgb_user_stopped
                if izle:                     # izleme kapalıyken sayaçlar olduğu gibi kalır
                    if up:
                        down_since = None
                    elif procs:
                        down_since = down_since or now
                    zero_since = (zero_since or now) if up and self.connected and self.dev_count == 0 else None
                exe = self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None

                def karar_ver():
                    return bekci_karari(izle, up, procs, exe, now - (down_since or now), now - (zero_since or now),
                                        now - last_restart, now - last_search, asked_locate)
                karar = karar_ver()
                if karar == "ara":
                    last_search = now
                    exe = find_openrgb(self.s.get("openrgb_path", ""))
                    karar = karar_ver()
                if karar == "baslat":
                    self.s["openrgb_path"] = exe
                    self._start_openrgb(exe)
                    last_restart, down_since = now, now
                    time.sleep(8)
                    continue
                if karar in ("cevapsiz", "cihazsiz"):
                    last_restart, down_since, zero_since = now, None, None
                    self.uiq.put(("status", ("OpenRGB sunucusu cevap vermiyor, yeniden başlatılıyor…" if karar == "cevapsiz" else
                                             "OpenRGB hiç cihaz bulamadı, yeniden başlatılıyor…", "wait")))
                    self._restart_openrgb(wait=True)
                    time.sleep(8)
                    continue
                if karar == "sor":
                    asked_locate = True
                    self.uiq.put(("openrgb_locate?", None))
            except Exception as e:
                bir_kez(("_launcher", type(e).__name__), "OpenRGB bekçisi")
            for _ in range(6):
                if not self.running:
                    return
                time.sleep(0.5)

    def _conflict_watch(self):
        """Çakışan ışık programlarını izler; istenirse kapatır; önceliği yükseltir."""
        while self.running:
            try:
                procs = surec.surecler()
                conf = find_conflicts(procs)
                self.conflicts = conf
                if self.s.get("priority_mode", True):
                    raise_priority([p.pid for p in procs if p.ad.lower() == "openrgb.exe"])
                if conf and self.s.get("auto_close_conflicts"):
                    n = surec.kapat([pid for c in conf for pid, _ in c["procs"]])
                    if n:
                        self._bildir(f"Çakışan ışık programı kapatıldı: {', '.join(c['app'] for c in conf)}")
                        self.conflicts = find_conflicts()
            except Exception as e:
                bir_kez(("_conflict_watch", type(e).__name__), "çakışma izleyici")
            for _ in range(8):
                if not self.running:
                    return
                time.sleep(0.5)

    def _bildirim_ayarla(self, degis):
        """Bildirim ışığı ayarını değiştirir: degis(kopya) kopyayı düzenler (izleyici ile sayfa aynı anda yazabilir)."""
        with self.lock:
            v = copy.deepcopy(self.s["bildirim_isik"])
            degis(v)
            self.s["bildirim_isik"] = v

    def _bildirim_bolgeleri(self, uygulama):
        """Uygulamanın bildiriminde yanacak bölgeler; seçilmediyse klavyeler."""
        c = uygulama["cihazlar"]
        return frozenset(c if c is not None else (z["zid"] for z in self.zone_info if z["dtype"] in ("KEYBOARD", "KEYPAD")))

    def _bildirim_bak(self, simdi):
        """Bildirim ışığının tek adımı (bildirim.py). simdi: time.perf_counter()."""
        if not ozellikler.calisir(self.s, "bildirim"):
            self.bildirimler.sifirla()
            return
        hata, liste = self.bildirimler.hata, self.s["bildirim_isik"]["uygulamalar"]
        yanan, gelen = self.bildirimler.bak(liste, simdi)
        yeni = {k for k, _ in gelen} - {u["k"] for u in liste}
        if yeni:
            self._bildirim_ayarla(lambda v: v.update(uygulamalar=bildirim.ekle(v["uygulamalar"], gelen)))
            self._autosave()
        if yeni or hata != self.bildirimler.hata:
            self.uiq.put(("telefon", self.power))      # açık sayfa yenilensin
        if yanan:                                      # aynı anda gelenler aynı cihazdaysa listede ilk olanın rengi
            self.bildirim_isigi = simdi, {z: hex_to_rgb(u["renk"]) for u in reversed(yanan) for z in self._bildirim_bolgeleri(u)}
            self.wake.set()

    def _bildirim_izle(self):
        while self.running:
            try:
                self._bildirim_bak(time.perf_counter())
            except Exception as e:
                bir_kez(("_bildirim_izle", type(e).__name__), "bildirim ışığı")
            time.sleep(1)

    def _start_openrgb(self, exe):
        try:
            launch_openrgb(exe, self.s["port"], hidden=self.s.get("orgb_mode") == ORGB_MODES[0])
            self.uiq.put(("status", ("OpenRGB başlatılıyor…", "wait")))
        except Exception as e:
            self.uiq.put(("error", f"OpenRGB başlatılamadı:\n{e}"))

    def _restart_openrgb(self, wait=False, arada=None):
        """arada(): OpenRGB kapalıyken yapılacak iş (ayar dosyasını yazma)."""
        self.orgb_user_stopped = False

        def work():
            procs = openrgb_processes()
            exe = next(filter(None, (surec.yol(p.pid) for p in procs)), None)
            exe = exe or (self.s.get("openrgb_path") if os.path.isfile(self.s.get("openrgb_path") or "") else None) \
                or find_openrgb(self.s.get("openrgb_path", ""))
            stop_openrgb()
            if arada:
                try:
                    arada()
                except (OSError, ValueError) as e:
                    self.uiq.put(("error", f"OpenRGB ayarı yazılamadı:\n{e}"))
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

    def _install_deps(self, pkgs):
        self._bildir("Paketler kuruluyor…", "wait", sn=0)
        threading.Thread(target=lambda: self.uiq.put(("deps_done", pip_install(pkgs))), daemon=True).start()

    def _quit(self):
        if self._quitting:
            return
        self._quitting = True
        self.running = False
        self.wake.set()
        if not getattr(self, "_settings_reset", False):     # "Bütün ayarları sıfırla" sonrası yazılmaz
            self._save_now()
        if self.s.get("ttb_auto") and ozellikler.acik(self.s, "gorev"):
            gorev_cubugu.kapat()               # görev çubuğu RGB Studio ile açılıp kapanır
        KEYS.stop_all(wait=0.3)                # yarıda kesilen makronun tuşu basılı kalmasın
        FAN.stop(wait=3.0)
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass

    def _collect_settings(self):
        """Bellekteki bütün ayarları self.s'e yazar."""
        with self.lock:
            self.s.update({k: copy.deepcopy(getattr(self, k)) for k in self.FIELDS})
            self.s.update(self._current_settings(), slider_max=dict(SLIDER_MAX), effect=self.effect_cls.name, mode=self.mode_key,
                          selected=sorted(self.sel), fans=sorted(self.fans), c1=list(self.params.c1), c2=list(self.params.c2))

    def _save_now(self):
        with self._kayit_kilidi:
            self._collect_settings()
            yazildi = save_settings(self.s)
            self._saved_json = json.dumps(self.s, sort_keys=True, ensure_ascii=False, default=str) if yazildi else None

    def _autosave(self):
        """Ayarlar yalnızca kapanışta yazılırdı: bilgisayar kapanınca / yeniden başlayınca program kapanış
        adımını yapamadan sonlandığından son değişiklikler kayboluyordu. Artık kullanıcı bir şey değiştirince
        (Kopru._kaydet) yazılır; içerik aynıysa diske yazılmaz. Dönüş: ayarların bu hâli diskte mi."""
        if getattr(self, "_quitting", False) or getattr(self, "_settings_reset", False):
            return False
        try:
            with self._kayit_kilidi:
                self._collect_settings()
                cur = json.dumps(self.s, sort_keys=True, ensure_ascii=False, default=str)
                if cur != getattr(self, "_saved_json", None):
                    if not save_settings(self.s):
                        return False
                    self._saved_json = cur
            return True
        except Exception as e:
            write_log(f"otomatik kayıt yapılamadı: {e}", "ayarlar")
            return False
