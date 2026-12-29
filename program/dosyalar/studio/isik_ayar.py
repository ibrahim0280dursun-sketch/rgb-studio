"""App'in ışık ayarları: renk paleti, hız / parlaklık / yoğunluk, klavye-fare tepkileri, kısayol tuşları, kilit tuşları.

Bağlı olduğu modüller: ayarlar, ekran_rengi, ham_girdi, isi, kayit, oyunlar, ozellikler, sahne, tepkiler
"""

import os
import threading
import time

from . import ozellikler
from .ayarlar import animasyon_dosyasi
from .ekran_rengi import SATIR, SECIM, SUTUN
from .ham_girdi import RAW
from .isi import ISI, temizle
from .oyunlar import OYUNLAR
from .tepkiler import HOTKEY_ACTIONS, INPUT, lock_led_index
from .kayit import LOG_DIR, write_log
from .sahne import bright_from_pct, set_slider_max, speed_from_pct


class IsikAyarlari:
    def _animasyon_yukle(self):
        """Ekran ve animasyon seçimini ayarlardan motorun okuduğu yere (SECIM) taşır; tanınmayan değer varsayılana döner."""
        no, a = self.s.get("isik_ekran"), self.s.get("animasyon")
        a = a if isinstance(a, dict) else {}
        secim = a.get("secim") if a.get("secim") in (*OYUNLAR, "duvar", "dosya") else "Pacman"
        self.s["animasyon"] = {"secim": secim, "dosya": str(a.get("dosya") or "")}
        SECIM.ekran = no if isinstance(no, int) and no >= 0 else 0
        try:
            with open(animasyon_dosyasi(), "rb") as f:
                veri = f.read()
        except OSError:
            veri = b""
        SECIM.kareler = b"" if len(veri) % (SATIR * SUTUN * 3) else veri
        SECIM.animasyon = secim
        self.wake.set()

    def _isi_yukle(self):
        """Sıcaklık efektinin ve ısı uyarısının ayarını motorun okuduğu yere (ISI) taşır."""
        self.s["isi"] = temizle(self.s.get("isi"))
        ISI.ayar = {**self.s["isi"], "uyari": ozellikler.calisir(self.s, "isi_uyari")}
        self.wake.set()

    # ---- kilit tuşları ----
    def _show_lock_leds(self, step=0):
        """Bulunan kilit LED'lerini cihazda sırayla 1,5 sn beyaz yakar (diğer LED'ler söner)."""
        found = list(self._lock_found)
        if not found:
            self._update_lock_info()
            found = list(self._lock_found)
        with self.lock:
            self.led_probe = found[step] if step < len(found) else None
        self.wake.set()
        if step < len(found):
            threading.Timer(1.5, self._show_lock_leds, (step + 1,)).start()
        return found

    def _update_lock_info(self):
        """Kilit tuşu LED'i bulunan cihazları yazar; hiç yoksa LED adlarını loga yazar (sorunu bulmak için)."""
        info = list(self.zone_info)
        found, self._lock_found = [], []
        for z in info:
            lmap = z.get("lock_leds")
            if lmap is None:
                lmap = {k: [i] for k in ("caps", "num", "scroll")
                        for i in [lock_led_index(z.get("keys") or {}, k)] if i is not None}
            hit = []
            for k, t in (("caps", "Caps"), ("num", "Num"), ("scroll", "Scroll")):
                if lmap.get(k):
                    hit.append(f"{t} (LED {', '.join(str(i) for i in lmap[k])})")
                    self._lock_found += [(z["zid"], i) for i in lmap[k]]
            if hit:
                found.append(f"{z.get('title') or z.get('dev')}: {', '.join(hit)}")
        dark = max(self.lock_color) < 200
        if found:
            self.lock_info = "Kilit LED'i bulunan: " + "; ".join(found) + (
                "\nSeçtiğin renk koyu: klavyede sönük görünebilir, daha parlak bir renk seç." if dark else "") \
                + "\n'Klavyede göster' bu LED'leri sırayla beyaz yakar: yanan tuş kilit tuşu değilse bana bildir."
        elif info:
            self.lock_info = "Cihazlarında Caps / Num / Scroll Lock LED'i bulunamadı." + (
                " Klavyenin LED adları loglar klasörüne yazıldı." if any(
                    z.get("dtype") in ("KEYBOARD", "KEYPAD") for z in info) else "")
            kbs = [z for z in info if z.get("dtype") in ("KEYBOARD", "KEYPAD")]
            if kbs and any(self.lock_keys.values()) and not getattr(self, "_lock_logged", False):
                self._lock_logged = True
                try:
                    write_log("Kilit tuşu LED'i bulunamadı. LED adları:\n" + "\n".join(
                        f"{z.get('dev')} / {z.get('zone')} [{z.get('dtype')}]: {sorted(z.get('keys') or {})[:200]}"
                        for z in kbs[:6]), "kilit tuşları")
                except Exception:
                    pass
        else:
            self.lock_info = ""

    # ---- palet, kaydırıcılar, tepkiler, kısayollar ----
    def _set_sliders(self, speed=None, bright=None, intensity=None):
        """Kaydırıcı değerleri (%); verilmeyen değişmez ama yeniden uygulanır (%100 değerleri değişmiş olabilir)."""
        with self.lock:
            if speed is not None:
                self.speed_pct = int(speed)
            if bright is not None:
                self.bright_pct = int(bright)
            if intensity is not None:
                self.intensity = max(1, int(intensity)) / 100
            self.params.speed = speed_from_pct(self.speed_pct)
            self.brightness = bright_from_pct(self.bright_pct)
        self.wake.set()

    def _own_pct(self, z):
        """Bölgeyi gösteren cihaza özel modun kendi parlaklığı (%); yoksa None."""
        m = self._custom(self.zone_modes.get(z))
        return int(m.get("brightness", 100)) if m else None

    def _zone_pct(self, z):
        """Bölgenin şu anki parlaklığı (%): telefondan verilen, yoksa cihaza özel modunki, yoksa genel."""
        own = self._own_pct(z)
        return self.zone_bright.get(z, self.bright_pct if own is None else own)

    def _parlaklik_ver(self, pct, zones=None, en_cok=False):
        """Parlaklığı verilen bölgelere, None ise bütün cihazlara uygular. Kendi modunda parlaklığı 0 olan (kapatılmış) cihaz
        yalnızca adıyla istenince yanar. en_cok: yalnızca kısar, daha kısık olan öyle kalır."""
        pct = max(0, min(100, int(pct)))
        deger = lambda z: min(pct, self._zone_pct(z)) if en_cok else pct
        if zones is None:
            yeni = {z: deger(z) for z in self.zone_modes if self._own_pct(z)}
            genel = min(pct, self.bright_pct) if en_cok else pct
        else:
            yeni, genel = {**self.zone_bright, **{z: deger(z) for z in zones}}, None
        with self.lock:
            self.zone_bright = yeni
        self._set_sliders(bright=genel)

    def _sync_palette(self):
        if not self.palette:
            self.palette = [{"rgb": (139, 92, 246), "on": True}]
        if not any(p["on"] for p in self.palette):
            self.palette[0]["on"] = True
        on = [tuple(p["rgb"]) for p in self.palette if p["on"]]
        with self.lock:
            self.color_seq = None           # palet elle değişti: Renk değiştir'in renkleri bırakılır
            self.hue_shift = {}
            self.params.colors = list(on)
            self.params.c1 = on[0]
            self.params.c2 = on[1] if len(on) > 1 else on[0]
        self.wake.set()

    def _set_slider_max(self, vals):
        """%100 değerlerini değiştirir. Hız kaydırıcısı aynı yüzdede kalır (yeni hız o yüzdeden hesaplanır)."""
        with self.lock:
            set_slider_max(vals)
        self._set_sliders()

    def _set_reaction(self, key, option):
        with self.lock:
            if key == "kb":
                self.react_kb = option
            else:
                self.react_ms = option

    def _set_color_switch(self, key):
        with self.lock:
            self.color_switch = key

    def _store_hotkeys(self):
        INPUT.set_hotkeys(self.hotkeys)
        self.wake.set()

    def _add_hotkey(self, keys, action, index=None):
        """Kısayol ekler; index verilirse o satırı değiştirir (Düzenle, 12.11)."""
        keys = sorted(set(keys))
        if not keys or action not in dict(HOTKEY_ACTIONS):
            return False
        new = {"keys": keys, "action": action}
        old = self.hotkeys[index] if index is not None and 0 <= index < len(self.hotkeys) else None
        self.hotkeys = [h for h in self.hotkeys if h is old or sorted(h["keys"]) != keys]   # aynı tuşlar: yenisi geçerli
        if old is not None:
            self.hotkeys[self.hotkeys.index(old)] = new
        else:
            self.hotkeys.append(new)
        self._store_hotkeys()
        return True

    def _remove_hotkey(self, i):
        if 0 <= i < len(self.hotkeys):
            del self.hotkeys[i]
            self._store_hotkeys()

    def _save_key_diag(self):
        """Kısayol penceresinde görülen olayları ve giriş cihazlarını loglar/tus_tani_*.txt'ye yazar (12.11)."""
        os.makedirs(LOG_DIR, exist_ok=True)
        path = os.path.join(LOG_DIR, time.strftime("tus_tani_%Y-%m-%d_%H-%M-%S.txt"))
        lines = [f"kanca: {'açık' if INPUT.started else 'kapalı'} {INPUT.error or ''}",
                 f"Raw Input: {'açık' if RAW.started else 'kapalı'} {RAW.error or ''}", "Cihazlar:"]
        lines += [f"  {t} {v:04X}:{p:04X} sayfa {pg:04X} kullanım {us:04X}" for t, v, p, pg, us in RAW.devices]
        lines += ["Olaylar:"] + [f"  {time.strftime('%H:%M:%S', time.localtime(ts))} {src} {text}"
                                 for ts, src, text in INPUT.diag]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path
