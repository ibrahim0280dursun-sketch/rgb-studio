"""App'in mod yönetimi: mod anahtarları 'b:<ad>[|Bas/Tiz]' ya da 'c:<id>', favoriler, kendi modların, cihaza özel mod.

Bağlı olduğu modüller: atolye, ayarlar, efektler, ozellikler, sahne, sarki_modlari, ses, vitrin
"""

import time
from types import SimpleNamespace

from . import atolye
from .efektler import RainbowWave
from .ses import FOCUS
from .sarki_modlari import ALL_EFFECTS, MUSIC_EFFECTS
from . import ozellikler
from .ayarlar import tr_key
from .sahne import pct_from_speed
from .vitrin import GRUPLAR, onizleme

DENEME = "c:_deneme"       # Oluştur sekmesinde kaydedilmeden denenen katmanlı efekt (App.deneme); ayarlara yazılmaz


class Modlar:
    def _custom(self, key):
        if key == DENEME:
            return self.deneme
        if key and key.startswith("c:"):
            return next((m for m in self.custom_modes if m["id"] == key[2:]), None)
        return None

    @staticmethod
    def _split_builtin(key):
        """'b:Ad|Bas' -> ('Ad', 'Bas');  'b:Ad' -> ('Ad', '')"""
        body = key[2:]
        name, _, var = body.partition("|")
        return name, var

    def _mode_cls(self, key):
        by_name = {e.name: e for e in ALL_EFFECTS}
        if key and key.startswith("b:"):
            name, var = self._split_builtin(key)
            cls = by_name.get(name)
            if var and (var not in FOCUS or not getattr(cls, "needs_audio", False)):
                return None
            return cls
        m = self._custom(key)
        if m and m["base"] == atolye.KatmanliEfekt.name:
            return atolye.KatmanliEfekt if atolye.yukle() else None
        return by_name.get(m["base"]) if m else None

    def _mode_tarif(self, key):
        """Katmanlı modun motora hazır katmanları (atolye.hazirla); öteki modlarda None."""
        return atolye.hazirla(self._custom(key).get("tarif")) if self._mode_cls(key) is atolye.KatmanliEfekt else None

    def _ses_ister(self, key):
        """Mod bilgisayarın sesini dinliyor mu (şarkı modu ya da ses desenli katmanlı mod)?"""
        t = self._mode_tarif(key)
        return bool(t and t.ses or getattr(self._mode_cls(key), "needs_audio", False))

    def _dene(self, tarif, mid=None):
        """Tarifi kaydetmeden seçili cihazlarda (seçim yoksa kendi modu olmayanlarda) gösterir; tarif None: eski modlara döner."""
        m = self._custom(f"c:{mid}") or {"brightness": self.bright_pct}
        self.deneme = {"id": DENEME[2:], "name": "", "palette": [], "speed": 1.0, "intensity": 100,
                       **m, "base": atolye.KatmanliEfekt.name, "tarif": tarif} if tarif else None
        self._sync_zone_ov()

    def _mode_name(self, key):
        m = self._custom(key)
        if m:
            return m["name"]
        if not key:
            return ""
        name, var = self._split_builtin(key)
        return f"{name} ({var.lower()})" if var else name

    def _mode_audio(self, key):
        """Şarkı modu ses ayarları: odak (Tümü/Bas/Tiz), duyarlılık, vuruş eşiği."""
        m = self._custom(key)
        if m:
            return {"focus": m.get("focus", "Tümü") if m.get("focus") in FOCUS else "Tümü",
                    "sens": float(m.get("sens", 1.0)), "thr": float(m.get("thr", 1.5))}
        var = self._split_builtin(key)[1] if key and key.startswith("b:") else ""
        return {"focus": var or "Tümü", "sens": 1.0, "thr": 1.5}

    def _mode_acik(self, key):
        """Mod var mı ve kullanılabilir mi (Şarkı modları kapatılmışsa ses isteyenler kullanılmaz)?"""
        cls = self._mode_cls(key)
        return cls is not None and (not getattr(cls, "needs_audio", False) or ozellikler.acik(self.s, "sarki"))

    def _mode_sections(self):
        fav = [k for k in self.favorites if self._mode_acik(k)]
        mine = ["c:" + m["id"] for m in sorted(self.custom_modes, key=lambda m: tr_key(m["name"])) if self._mode_acik("c:" + m["id"])]
        music = ["b:" + e.name + suf for e in sorted(MUSIC_EFFECTS, key=lambda e: tr_key(e.name))
                 for suf in ("", "|Bas", "|Tiz")]          # her şarkı modunun bas ve tiz sürümü
        secs = []
        if mine:
            secs.append(("✦  MODLARIM", mine))
        if fav:
            secs.append(("★  FAVORİLER", fav))
        secs += [(ad, ["b:" + e for e in sorted(adlar, key=tr_key)]) for ad, adlar in GRUPLAR]
        if ozellikler.acik(self.s, "sarki"):
            secs.append(("♪  MÜZİK", music))
        return secs

    def _onizleme(self, key):
        """Modun vitrindeki önizlemesi (vitrin.onizleme): genel palet ve hızla, kendi modunda onun ayarlarıyla."""
        with self.lock:
            p = SimpleNamespace(**vars(self.params))
        ses, own = self._mode_audio(key), self._mode_own(key)
        p.focus, p.sens, p.thr, p.tarif = ses["focus"], ses["sens"], ses["thr"], own and own["tarif"]
        if own:
            p.speed = own["speed"]
            if own["colors"]:
                p.colors = own["colors"]
                p.c1, p.c2 = p.colors[0], p.colors[1 if len(p.colors) > 1 else 0]
        return onizleme(self._mode_cls(key), p)

    def _target_key(self):
        """Modlar listesinin üzerinde çalıştığı mod. Sahnede cihaz seçiliyse seçililerin ortak modu (hepsi
        aynı değilse None), değilse genel mod. Favori / Yeni mod / Düzenle / Sil bu modla çalışır."""
        if self.layout_multi:
            ks = {self.zone_modes.get(z, self.mode_key) for z in self.layout_multi}
            return ks.pop() if len(ks) == 1 else None
        return self.mode_key

    def _apply_mode(self, key):
        cls = self._mode_cls(key)
        if cls is None:
            return
        if self.layout_multi:                  # sahnede cihaz seçiliyse mod yalnızca seçililere
            if self._custom(key):               # kendi parlaklığı geçerli olsun
                self.zone_bright = {z: b for z, b in self.zone_bright.items() if z not in self.layout_multi}
            for z in self.layout_multi:
                if key == self.mode_key:
                    self.zone_modes.pop(z, None)
                else:
                    self.zone_modes[z] = key
            self._sync_zone_ov()
            return
        self.mode_key = key
        m = self._custom(key)
        if m:                                   # kendi modun: kendi renkleri, hızı, parlaklığı ve yoğunluğu
            self.palette = [{"rgb": tuple(c["rgb"]), "on": bool(c.get("on", True))} for c in m["palette"]] or self.palette
            self._sync_palette()
            self._set_sliders(pct_from_speed(m.get("speed", 1.0)), m.get("brightness"), m.get("intensity", 100))
            self.ortak_hiz = False
        au, tarif = self._mode_audio(key), self._mode_tarif(key)
        with self.lock:
            self.effect_cls = cls
            self.params.focus, self.params.sens, self.params.thr = au["focus"], au["sens"], au["thr"]
            self.params.tarif = tarif
            self.instances = {}
        self.wake.set()

    def _mod_ver(self, key, zones):
        """Telefondan: modu verilen bölgelere, None ise bütün cihazlara uygular (cihaza özel modlar kalkar). Mod yoksa False."""
        if not self._mode_acik(key):
            return False
        multi, self.layout_multi = self.layout_multi, set(zones or ())
        if zones is None:
            self.zone_modes = {}
            if self._custom(key):               # kendi parlaklığı geçerli olsun; hazır modda cihazların kısıklığı kalır
                self.zone_bright = {}
        self._apply_mode(key)
        self.layout_multi = multi
        self._sync_zone_ov()
        return True

    def _next_mode(self):
        cur = self._mode_cls(self.mode_key)
        group = getattr(cur, "needs_audio", False) and ozellikler.acik(self.s, "sarki")
        order = [k for ad, keys in self._mode_sections() if not ad.startswith("★") for k in keys]
        keys = [k for k in order if getattr(self._mode_cls(k), "needs_audio", False) == group]
        if not keys:
            return
        nxt = keys[(keys.index(self.mode_key) + 1) % len(keys)] if self.mode_key in keys else keys[0]
        self._apply_mode(nxt)

    def _toggle_favorite(self):
        key = self._target_key()
        if key is None:
            return
        if key in self.favorites:
            self.favorites.remove(key)
        else:
            self.favorites.append(key)

    def _current_settings(self):
        return {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in self.palette],
                "speed": round(self.params.speed, 3), "intensity": int(round(self.intensity * 100)),
                "brightness": int(self.bright_pct)}

    def _unique_mode_name(self, name, skip_id=None):
        names = {m["name"] for m in self.custom_modes if m["id"] != skip_id} | {e.name for e in ALL_EFFECTS}
        base, k = name, 2
        while name in names:
            name, k = f"{base} {k}", k + 1
        return name

    def _add_custom_mode(self, name, base, data=None):
        m = {"id": f"{int(time.time() * 1000):x}", "name": self._unique_mode_name(name), "base": base}
        m.update(data if isinstance(data, dict) else self._current_settings())
        self.custom_modes.append(m)
        self._apply_mode("c:" + m["id"])
        return m

    def _update_custom_mode(self, mid, name, data):
        """data: modun yeni ayarları (dict), True = şu anki ayarlar, False/None = sadece ad."""
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        if name:
            m["name"] = self._unique_mode_name(name, skip_id=mid)
        if isinstance(data, dict):
            m.update(data)
        elif data:
            m.update(self._current_settings())
        if "c:" + mid in self.zone_modes.values():
            self._sync_zone_ov()                     # cihaza özel olarak kullanılıyorsa yeni ayarları motora ver
        if self.mode_key == "c:" + mid and isinstance(data, dict):
            multi, self.layout_multi = self.layout_multi, set()   # genel mod: seçili cihazlara dokunma
            self._apply_mode(self.mode_key)          # aktif mod düzenlendiyse hemen uygula
            self.layout_multi = multi

    def _remove_custom_mode(self, mid):
        m = next((x for x in self.custom_modes if x["id"] == mid), None)
        if not m:
            return
        self.custom_modes.remove(m)
        key = "c:" + mid
        if key in self.favorites:
            self.favorites.remove(key)
        self._sync_zone_ov()                     # bu modu kullanan cihazlar genel moda döner
        if self.mode_key == key:
            multi, self.layout_multi = self.layout_multi, set()
            taban = "b:" + m["base"]
            self._apply_mode(taban if self._mode_cls(taban) else "b:" + RainbowWave.name)      # katmanlı modun hazır karşılığı yok
            self.layout_multi = multi

    def _mode_own(self, key):
        """Kendi modun renkleri, hızı, parlaklığı ve yoğunluğu (cihaza özel modda motor bunları kullanır);
        hazır modlarda None (genel ayarlar geçerli)."""
        m = self._custom(key)
        if not m:
            return None
        on = [tuple(c["rgb"]) for c in m.get("palette") or [] if c.get("on", True)] or \
            [tuple(c["rgb"]) for c in (m.get("palette") or [])[:1]]
        return {"colors": on or None, "speed": float(m.get("speed", 1.0)), "tarif": self._mode_tarif(key),
                "brightness": int(m.get("brightness", 100)) / 100, "intensity": max(1, int(m.get("intensity", 100))) / 100}

    def _sync_zone_ov(self):
        """zone_modes'u motorun okuyacağı biçime çevirir:
        {bölge: (anahtar, sınıf, odak, duyarlılık, eşik, kendi ayarları ya da None)}."""
        ov, own = {}, {}
        deneme = [] if not self.deneme else self.layout_multi or [z for z in (*self.layout, "_onizleme") if z not in self.zone_modes]
        for z, k in {**self.zone_modes, **dict.fromkeys(deneme, DENEME)}.items():
            cls = self._mode_cls(k)
            if cls is None:
                self.zone_modes.pop(z, None)
                continue
            au = self._mode_audio(k)
            if k not in own:
                own[k] = self._mode_own(k)
            ov[z] = (k, cls, au["focus"], au["sens"], au["thr"], own[k])
        with self.lock:
            self.zone_ov = ov
        self.wake.set()

    def _reset_selected_modes(self):
        for z in self.layout_multi:
            self.zone_modes.pop(z, None)
        self._sync_zone_ov()
