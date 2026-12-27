"""App'in sahne işlemleri: akış ve yön, gruplar, şemalar, cihazları taşıma / döndürme / büyütme, elle LED konumu, merkez,
kutunun biçimi, LED'in çizim şekli (kutuda `sekil`) ve ışıksız eşyalar (ekran, kasa; ayar `sahne_esya`).

Bağlı olduğu modüller: yerlesim
"""

import json
import time

from .yerlesim import DIRECTIONS, FLOWS, SCENE, SCENE_LIMIT, set_scene_size

SEKILLER = ("daire", "kare", "dikdortgen", "ampul")
KUTU_EN_AZ = 20.0            # cihaz kutusunun en küçük kenarı
AMPUL = (100.0, 135.0)       # ampul çiziminin kutusu (duy yukarıda ya da aşağıda; yan duruşta en ve boy yer değiştirir)


def esya_temizle(liste):
    """Sayfadan gelen eşya listesi -> ayara yazılacak biçim."""
    cikti = []
    for e in list(liste or [])[:20]:
        if e.get("tur") not in ("ekran", "kasa"):
            continue
        x, y, w, h = (float(v) for v in e["kutu"])
        w, h = (max(60.0, min(sinir, v)) for v, sinir in zip((w, h), SCENE_LIMIT))
        x, y = (max(0.0, min(sinir - boy, v)) for v, boy, sinir in zip((x, y), (w, h), SCENE_LIMIT))
        cikti.append({"tur": e["tur"], "ad": str(e.get("ad") or "").strip()[:30] or {"ekran": "Ekran", "kasa": "Kasa"}[e["tur"]],
                      "boyut": str(e.get("boyut") or "")[:20], "dik": bool(e.get("dik")), "kutu": [x, y, w, h]})
    return cikti


class Duzen:
    # ---- akış ve yön ----
    def _set_flow(self, f):
        with self.lock:
            self.flow = f
            self.instances = {}
        self.wake.set()

    def _group_of(self, zid):
        return next((g for g in self.layout_groups if zid in g["members"]), None)

    def _effective_dir(self, zid):
        g = self._group_of(zid)
        d = (g.get("dir") if g else (self.layout.get(zid) or {}).get("dir"))
        return d if d in DIRECTIONS else self.direction

    def _set_direction(self, d):
        sel = [z for z in self.layout_multi if z in self.layout]
        with self.lock:
            if sel:                      # seçili cihazlar (ya da grupları) kendi yönünü alır
                for zid in sel:
                    g = self._group_of(zid)
                    if g:
                        g["dir"] = d
                    else:
                        self.layout[zid]["dir"] = d
                self.layout_ver += 1
            else:
                self.direction = d
            self.instances = {}
        self.wake.set()

    def _clear_dir_override(self):
        with self.lock:
            for zid in self.layout_multi:
                g = self._group_of(zid)
                if g:
                    g.pop("dir", None)
                if zid in self.layout:
                    self.layout[zid].pop("dir", None)
            self.layout_ver += 1
            self.instances = {}
        self.wake.set()

    # ---- gruplar, şemalar, yerleşim ----
    def _merge_old_presets(self):
        """12.5 öncesinde Önizleme ve Yerleşim'in grup / şema listeleri ayrı tutulabiliyordu: eski kayıttaki Önizleme
        grupları ve şemaları Yerleşim'inkilere katılır (çakışmada Yerleşim esastır), eski anahtarlar ayardan silinir."""
        old_groups, old_presets = self.s.pop("preview_groups", None) or [], self.s.pop("preview_presets", None) or []
        self.s.pop("split_groups", None)
        used = {m for g in self.layout_groups for m in g["members"]}
        ids = {g["id"] for g in self.layout_groups}
        for g in old_groups:
            if g["id"] not in ids and not used & set(g["members"]) and len(g["members"]) > 1:
                self.layout_groups.append({"id": g["id"], "name": g["name"], "members": list(g["members"])})
                used |= set(g["members"])
        names = {}
        for p in list(old_presets) + self.layout_presets:
            names[p["name"]] = dict(names.get(p["name"], {}), **p)
        self.layout_presets = list(names.values())

    def _save_groups(self):
        with self.lock:
            # boş kalan grupları at, olmayan cihazları temizle
            self.layout_groups = [g for g in self.layout_groups if g["members"]]
            self.layout_ver += 1
            self.instances = {}
        self.wake.set()

    def _make_group(self, name, ids):
        dirs = {self._effective_dir(z) for z in ids}
        with self.lock:
            for g in self.layout_groups:                       # bir cihaz tek bir grupta olur
                g["members"] = [m for m in g["members"] if m not in ids]
            g = {"id": f"g{int(time.time() * 1000):x}", "name": name, "members": list(ids)}
            if len(dirs) == 1 and next(iter(dirs)) != self.direction:
                g["dir"] = next(iter(dirs))
            self.layout_groups.append(g)
        self._save_groups()
        return g

    def _ungroup_selected(self):
        with self.lock:
            for g in self.layout_groups:
                g["members"] = [m for m in g["members"] if m not in self.layout_multi]
        self._save_groups()

    def _delete_group(self, gid):
        with self.lock:
            self.layout_groups = [g for g in self.layout_groups if g["id"] != gid]
        self._save_groups()

    def _set_custom_pos(self, zid, frac):
        with self.lock:
            b = self.layout.get(zid)
            if b is None:
                return
            if frac:
                b["custom_pos"] = [[round(fx, 4), round(fy, 4)] for fx, fy in frac]
            else:
                b.pop("custom_pos", None)
            self.layout_ver += 1
        self.wake.set()

    def _set_shape(self, ids, tur, en=100, boy=100, yon=180):
        """LED'lerin sahnedeki çizimi. en, boy: dikdörtgenin dairenin çapına göre yüzdesi; yon: ampulün dönüşü (0 duy aşağıda, 180 yukarıda)."""
        if tur not in SEKILLER or yon not in (0, 90, 180, 270):
            return
        en, boy = (max(20, min(600, int(v))) for v in (en, boy))
        with self.lock:
            for b in (self.layout[z] for z in ids if z in self.layout):
                eski = b.get("sekil") or {}
                once, w, h = eski.get("once"), b["w"], b["h"]
                if tur == "ampul":
                    if eski.get("tur") != "ampul":
                        once, (w, h) = [w, h], AMPUL if yon % 180 == 0 else AMPUL[::-1]
                    elif (yon - eski["yon"]) % 180:
                        w, h = h, w
                elif once:                       # ampulden dönünce kutu eski boyutuna gelir
                    (w, h), once = once, None
                b["x"] = max(0.0, min(SCENE[0] - w, b["x"] + (b["w"] - w) / 2))
                b["y"] = max(0.0, min(SCENE[1] - h, b["y"] + (b["h"] - h) / 2))
                b["w"], b["h"] = w, h
                b["sekil"] = {"tur": tur, "en": en, "boy": boy, "yon": yon, **({"once": once} if once else {})}
            self.layout_ver += 1
        self.wake.set()

    def _resize_boxes(self, boylar, duz):
        """Kutuların eni ve boyu ({bölge: (en, boy)}), ortası yerinde kalarak. duz: LED'leri tek sıra olanlar (uzun kenar boyunca dizilir)."""
        with self.lock:
            for z, (w, h) in boylar.items():
                b = self.layout.get(z)
                if b is None:
                    continue
                w, h = (max(KUTU_EN_AZ, min(sinir, float(v))) for v, sinir in zip((w, h), SCENE))
                if z in duz and w != h:
                    b["vertical"] = h > w
                b["x"] = max(0.0, min(SCENE[0] - w, b["x"] + (b["w"] - w) / 2))
                b["y"] = max(0.0, min(SCENE[1] - h, b["y"] + (b["h"] - h) / 2))
                b["w"], b["h"] = w, h
            self.layout_ver += 1
        self.wake.set()

    def _set_items(self, liste):
        """Işıksız eşyalar; sahne hepsini alacak kadar büyür."""
        self.s["sahne_esya"] = liste = esya_temizle(liste)
        self.s["scene_size"] = set_scene_size(*(max([SCENE[i]] + [e["kutu"][i] + e["kutu"][i + 2] for e in liste]) for i in (0, 1)))

    def _preset_data(self):
        """Şu anki yerleşim, akış, yön, gruplar, modlar ve eşyalar (şemanın içeriği)."""
        with self.lock:
            return {"layout": json.loads(json.dumps(self.layout)), "flow": self.flow,
                    "direction": self.direction, "center": list(self.layout_center),
                    "groups": json.loads(json.dumps(self.layout_groups)), "mode": self.mode_key,
                    "zone_modes": dict(self.zone_modes), "esyalar": json.loads(json.dumps(self.s.get("sahne_esya") or []))}

    def _store_preset(self, name):
        data = {"name": name, **self._preset_data(), "zone_bright": dict(self.zone_bright), "ortak_hiz": self.ortak_hiz}
        old = next((p for p in self.layout_presets if p["name"] == name), None)
        if old:
            old.update(data)
        else:
            data["fav"] = False
            self.layout_presets.append(data)

    def _load_preset(self, name):
        p = next((p for p in self.layout_presets if p["name"] == name), None)
        if not p:
            return
        self._apply_preset(p)
        self._set_status(f"'{name}' şeması yüklendi", "ok")

    def _apply_preset(self, p):
        with self.lock:
            if "layout" in p:                  # eski Önizleme sayfasında kaydedilmiş şemada yerleşim yok
                self.layout = json.loads(json.dumps(p.get("layout") or {}))
            if p.get("flow") in FLOWS:
                self.flow = p["flow"]
            if p.get("direction") in DIRECTIONS:
                self.direction = p["direction"]
            if p.get("center"):
                self.layout_center = (float(p["center"][0]), float(p["center"][1]))
            if "groups" in p:
                self.layout_groups = json.loads(json.dumps(p.get("groups") or []))
            self.layout_ver += 1
            self.instances = {}
        if "esyalar" in p:                     # eski şemada eşya yok: sahnedekiler kalır
            self._set_items(p["esyalar"])
        if "zone_modes" in p:                  # 12.5 öncesi şemada mod yok
            self.layout_multi = set()          # genel mod değişsin, seçili cihazların modu değil
            self.zone_modes = dict(p["zone_modes"] or {})
            if self._mode_cls(p.get("mode")):
                self._apply_mode(p["mode"])
            self._sync_zone_ov()
            self.zone_bright, self.ortak_hiz = dict(p.get("zone_bright") or {}), p.get("ortak_hiz") is True
        self.yuklu_sema = p.get("name")
        self.wake.set()

    def _fav_preset(self, name):
        for p in self.layout_presets:
            if p["name"] == name:
                p["fav"] = not p.get("fav")

    def _zone_title(self, zid):
        z = next((z for z in self.zone_info if z["zid"] == zid), None)
        return f"{z['title']}  ›  {z['zone']}" if z else zid

    def _move_boxes(self, ids, dx, dy):
        with self.lock:
            boxes = [self.layout[z] for z in ids if z in self.layout]
            if boxes:            # hep birlikte taşınır; alan dışına taşan olmasın diye ortak sınır
                dx = max(dx, max(-b["x"] for b in boxes))
                dx = min(dx, min(SCENE[0] - b["w"] - b["x"] for b in boxes))
                dy = max(dy, max(-b["y"] for b in boxes))
                dy = min(dy, min(SCENE[1] - b["h"] - b["y"] for b in boxes))
                for b in boxes:
                    b["x"] += dx
                    b["y"] += dy
                self.layout_ver += 1
        self.wake.set()

    def _layout_tool(self, action):
        with self.lock:
            if action == "reset":
                self.layout = {}
            else:
                boxes = [self.layout[z] for z in sorted(self.layout_multi) if z in self.layout]
                if not boxes:
                    return
                for b in boxes:
                    cp, sekil = b.get("custom_pos"), b.get("sekil")
                    if action == "rotate":
                        b["vertical"] = not b.get("vertical", False)
                        b["rot"] = not b.get("rot", False)
                        cx, cy = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2      # kendi merkezi etrafında döner
                        b["w"], b["h"] = b["h"], b["w"]
                        b["x"], b["y"] = cx - b["w"] / 2, cy - b["h"] / 2
                        if cp:                       # elle yerleştirilen LED'ler de 90° döner
                            b["custom_pos"] = [[1 - fy, fx] for fx, fy in cp]
                        if sekil:
                            b["sekil"] = {**sekil, "en": sekil["boy"], "boy": sekil["en"], "yon": (sekil["yon"] + 90) % 360}
                    elif action == "reverse":
                        b["rev"] = not b.get("rev", False)
                        if cp:                       # elle yerleştirilenler yatayda aynalanır
                            b["custom_pos"] = [[1 - fx, fy] for fx, fy in cp]
                        if sekil:
                            b["sekil"] = {**sekil, "yon": (sekil["yon"] + 180) % 360}
                    elif action in ("grow", "shrink"):
                        k = 1.2 if action == "grow" else 1 / 1.2
                        b["w"] = max(KUTU_EN_AZ, min(SCENE[0], b["w"] * k))
                        b["h"] = max(KUTU_EN_AZ, min(SCENE[1], b["h"] * k))
                    b["x"] = max(0.0, min(SCENE[0] - b["w"], b["x"]))
                    b["y"] = max(0.0, min(SCENE[1] - b["h"], b["y"]))
            self.layout_ver += 1
        self.wake.set()

    def _move_center(self, x, y):
        with self.lock:
            self.layout_center = (max(0.0, min(SCENE[0], x)), max(0.0, min(SCENE[1], y)))
            self.layout_ver += 1
            self.instances = {}
        self.wake.set()
