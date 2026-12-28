"""App'in motoru: _build_targets (aktif bölgeler, _hedef: LED konumları, _akis_sirasi: akış sırası) ve _engine (144 FPS döngü). Döngünün adımları:
Baglanti.step, _frame_settings, _kaynaklar, _read_inputs, _shared_frames, _kilitler, _hedef_rengi (_render, _draw_reactions, _draw_locks), Baglanti.send.

Bağlı olduğu modüller: atolye, ayarlar, baglanti, bildirim, efektler, ekran_rengi, ham_girdi, isi, kanal, kayit, oyun_isik, ozellikler, sahne, ses, temel, tepkiler, yerlesim
"""

from types import SimpleNamespace
import json
import math
import random
import sys
import time

from . import bildirim, ozellikler
from .atolye import cevre, KatmanliEfekt
from .efektler import RainbowWave, Static
from .ekran_rengi import AnimasyonIsik, DUVAR, EKRAN, EkranRengi, SECIM
from .isi import ISI, Sicaklik
from .temel import BLACK, hsv, hue_rotate, isikla, kirp, mix, WHITE
from .ses import AUDIO
from .tepkiler import column_leds, hex_neighbors, INPUT, KB_HEX, KB_KEY, KB_ROW, KB_WAVE, mouse_hex, mouse_led_for, MS_ALL, MS_COL, MS_KEY, lock_led_index, react_color, read_lock_keys, ripple_overlay, RIPPLE_TIME, react_life, row_leds, row_overlay, ROW_TIME, lock_flash_power, lock_flash_start, LOCK_FLASH_TIME, LOCK_LIGHTS
from .ham_girdi import path_id
from .ayarlar import PREVIEW_LEDS
from .kanal import rival3_yolu
from .kayit import bir_kez
from .oyun_isik import OYUN
from .baglanti import Baglanti
from .yerlesim import (box4, CENTER_DIRS, custom_positions, default_layout, DIRECTIONS, fan_layout,
    led_positions, linear_u, projector, VIRTUAL)
from .sahne import bright_from_pct, intensity_tau

BOS_ARALIK = 0.05         # sn; kare değişmiyorken döngü (çakışan programa karşı 10 kez/sn yazma buna sığar)

UYARI_SURE = 2.4          # sn; klavyedeki pil uyarısı: üç kez kırmızı yanıp söner


class Motor:
    # ================= Motor =================
    def _instance(self, key, cls, m):
        inst = self.instances.get(key)
        if inst is None or type(inst) is not cls or inst.n != m:
            inst = cls()
            inst.setup(m)
            self.instances[key] = inst
        return inst

    @staticmethod
    def _hedef(inf, d, z, box, cfg, grup, fans, orders, direction, testing):
        """Tek bölgenin hedefi: LED sayısı ve konumları, fan halkası, sahnedeki kutusu ve adı, yönü. grup: içinde olduğu grup ya da None."""
        zid = inf["zid"]
        n_phys = len(z.leds)
        vleds = int(cfg.get("vleds") or 0)
        resizable = inf["hi"] > inf["lo"]
        nr = vleds if (vleds > 0 and not resizable and not inf["mat"] and not testing) else n_phys
        fan = cfg.get("fan") if inf["fan_ok"] else None
        fan_on = bool(fan and fan.get("on")) and not inf["mat"]
        seq = radial = circles = None
        if fan_on:
            pos, seq, radial, circles = fan_layout(nr, box, fan)
            cpos = custom_positions(nr, box)
            if cpos is not None:              # fan LED'leri elle yerleştirildi
                pos = cpos
        else:
            pos = led_positions(nr, inf["mat"], box)
        if nr == n_phys:
            pmap = None
        elif n_phys == 1:
            pmap = [0]
        else:
            pmap = [min(nr - 1, int(i * nr / n_phys)) for i in range(n_phys)]
        notes = []
        if box.get("rot"):
            notes.append("döndürülmüş")
        if box.get("rev"):
            notes.append("ters çevrilmiş")
        if custom_positions(nr, box) is not None:
            notes.append("özel LED yerleşimi")
        if box.get("dir") in DIRECTIONS and not grup:
            notes.append("yön: " + box["dir"].lower())
        label = f"{inf['title']}  ›  {inf['zone']}" + ("  ·  " + ", ".join(notes) if notes else "")
        shape = box4(box)
        if fan_on and circles:     # fan şekli: kutu, fanları saran kare / dikdörtgen olur
            m_ = max(R for _, _, R in circles) * 1.2
            shape = (min(cx - m_ for cx, _, _ in circles), min(cy - m_ for _, cy, _ in circles),
                     max(cx + m_ for cx, _, _ in circles) - min(cx - m_ for cx, _, _ in circles),
                     max(cy + m_ for _, cy, _ in circles) - min(cy - m_ for _, cy, _ in circles))
            if custom_positions(nr, box) is not None:   # elle taşınan LED'ler kutunun dışında kalmasın
                pad = 6.0
                x0 = min([shape[0]] + [p_[0] - pad for p_ in pos])
                y0 = min([shape[1]] + [p_[1] - pad for p_ in pos])
                x1 = max([shape[0] + shape[2]] + [p_[0] + pad for p_ in pos])
                y1 = max([shape[1] + shape[3]] + [p_[1] + pad for p_ in pos])
                shape = (x0, y0, x1 - x0, y1 - y0)
        if grup:
            notes.append(f"grup: {grup['name']}")
            label = f"{inf['title']}  ›  {inf['zone']}  ·  " + ", ".join(notes)
        tdir = (grup.get("dir") if grup else box.get("dir")) or direction
        return {
            "dir": tdir if tdir in DIRECTIONS else direction, "gid": grup and grup["id"],
            "custom": custom_positions(nr, box) is not None,
            "id": zid, "zone": z, "dev": d, "dev_index": inf["dev_index"], "z_start": inf["z_start"],
            "n": nr, "n_phys": n_phys, "pmap": pmap, "mat": inf["mat"],
            "kind": "fan" if (inf["fan_ok"] and zid in fans) else ("matrix" if inf["mat"] else "linear"),
            "slow": inf["slow"], "order": orders.get(zid, "RGB"), "test": testing, "dtype": inf["dtype"],
            "keys": inf.get("keys", {}), "lock_leds": inf.get("lock_leds"), "label": label,
            "pos": pos, "seq": seq, "radial": radial, "circles": circles or [], "fan_on": fan_on,
            "box4": shape, "rev": box.get("rev", False), "mul": cfg.get("bright", 100) / 100,
            "rival": rival3_yolu(d), "did": path_id(str(getattr(getattr(d, "metadata", None), "location", "") or ""))}

    def _build_targets(self, client, zones, info, sel, fans, orders, test, flow, direction, layout, zone_cfg):
        """Aktif bölgeler + her LED'in yerleşimdeki konumu ve akış sırası. Sadece ayar değişince çalışır."""
        targets = []
        with self.lock:
            groups = {g["id"]: dict(g) for g in self.layout_groups}
        groups_of = {m: g["id"] for g in groups.values() for m in g["members"]}
        if client is not None:
            missing = [z for z in info if z["zid"] not in layout]
            if missing:
                new = default_layout(info, layout, fans)
                layout.update(new)
                with self.lock:
                    for k, v in new.items():
                        self.layout.setdefault(k, dict(v))
            for inf in info:
                zid = inf["zid"]
                testing = test is not None and test["zid"] == zid
                if zid not in zones or ((zid not in sel) and not testing):
                    continue
                d, z = zones[zid]
                if len(z.leds) == 0:
                    continue
                targets.append(self._hedef(inf, d, z, layout.get(zid) or {"x": 100.0, "y": 100.0, "w": 200.0, "h": 50.0}, zone_cfg.get(zid, {}),
                                           groups.get(groups_of.get(zid)), fans, orders, direction, testing))
        if not targets:
            box = {"x": 100.0, "y": 270.0, "w": 800.0, "h": 80.0}
            targets = [{"id": "_onizleme", "zone": None, "dev": None, "dev_index": None, "z_start": 0,
                        "n": PREVIEW_LEDS, "n_phys": PREVIEW_LEDS, "pmap": None, "mat": None, "kind": "fan",
                        "slow": False, "order": "RGB", "test": False, "dtype": "", "keys": {},
                        "label": "Önizleme (OpenRGB bağlı değil)", "pos": led_positions(PREVIEW_LEDS, None, box),
                        "seq": None, "radial": None, "circles": [], "fan_on": False, "box4": box4(box),
                        "rev": False, "mul": 1.0, "dir": direction, "gid": None, "custom": False,
                        "rival": None, "did": path_id("")}]
        self._akis_sirasi(targets, flow, direction)
        return targets

    def _akis_sirasi(self, targets, flow, direction):
        """Her hedefe akış sırasını yazar (m, uidx, yon, akis, cevre): Birleşik akışta ve grupta tek şerit gibi, yoksa kendi yönünde."""
        def tek_serit(tgs, yon, merkez):
            """Verilen hedefler tek şerit gibi akar (Birleşik akış ya da grup)."""
            pts = [pt for tg in tgs for pt in tg["pos"]]

            def akis(tg, d):
                u = projector(pts, d, center=merkez)
                return [u(px, py) for px, py in tg["pos"]]

            for tg in tgs:
                tg["m"], tg["yon"], tg["cevre"] = VIRTUAL, yon, cevre(pts)
                tg["akis"] = lambda d, tg=tg: akis(tg, d)
                tg["uidx"] = [int(round(x * (VIRTUAL - 1))) for x in akis(tg, yon)]

        if flow == "Birleşik":
            # bütün cihazlar tek şerit: merkez, yerleşim alanının (ızgaradaki) merkez noktası
            tek_serit(targets, direction, tuple(self.layout_center))
            return
        # gruplar: gruptaki cihazlar tek şerit gibi, grubun yönüyle ve grubun ortasına göre akar
        for gid in {tg["gid"] for tg in targets if tg.get("gid")}:
            members = [tg for tg in targets if tg.get("gid") == gid]
            x0, y0, x1, y1 = cevre([pt for tg in members for pt in tg["pos"]])
            tek_serit(members, members[0]["dir"], ((x0 + x1) / 2, (y0 + y1) / 2))
        for tg in targets:
            if tg.get("gid"):
                continue
            tg["yon"], tg["cevre"] = tg["dir"], None
            tg["serit"] = tg["n"] == 1 or not (tg["custom"] or tg["mat"] or tg["fan_on"])
            tg["akis"] = lambda d, tg=tg: self._akis(tg, d)[0]
            us, m = self._akis(tg, tg["dir"])
            tg["m"] = max(2, m)
            tg["uidx"] = [min(tg["m"] - 1, int(round(x * (tg["m"] - 1)))) for x in us]

    @staticmethod
    def _akis(tg, direction):
        """Tek başına akan cihazda LED'lerin akış sırası (0-1) ve efektin hesaplanacağı LED sayısı."""
        n = tg["n"]
        center = direction in CENTER_DIRS
        if n == 1:
            return [0.0], 12
        if tg.get("custom"):                    # elle yerleştirilen LED'ler: gerçek konuma göre
            # merkez = cihaz kutusunun ortası (LED'lerin dağılımına göre değil); sıra her LED'e ayrı
            bx, by, bw, bh = tg["box4"]
            u = projector(tg["pos"], direction, center=(bx + bw / 2, by + bh / 2))
            us = [u(px, py) for px, py in tg["pos"]]
            m = max(2, n)
        elif tg["mat"]:
            W, H = tg["mat"][0], tg["mat"][1]
            m = W if direction in ("Soldan sağa", "Sağdan sola") else \
                H if direction in ("Yukarıdan aşağı", "Aşağıdan yukarı") else math.ceil(max(W, H) / 2) + 1
            u = projector(tg["pos"], direction)
            us = [u(px, py) for px, py in tg["pos"]]
        elif tg["fan_on"]:
            radial = tg["radial"]
            if center and 0.0 in radial and 1.0 in radial:          # iç + dış çerçeve: içten dışa
                us = [r if direction == "Merkezden dışa" else 1 - r for r in radial]
                m = 6
            else:
                # başlangıç ve yön, fanları saran karenin ortasına göre hesaplanır
                bx, by, bw, bh = tg["box4"]
                mid = (bx + bw / 2, by + bh / 2)
                ds = [math.hypot(px - mid[0], py - mid[1]) for px, py in tg["pos"]]
                if center and max(ds) - min(ds) < 1e-3 * max(1.0, max(ds)):
                    # tek fan, tek halka: bütün LED'ler ortaya eşit uzaklıkta -> halkanın sırasına göre
                    us = []
                    for j, k in tg["seq"]:
                        c = (k - 1) / 2
                        dd = abs(j - c) / c if c > 0 else 0.0
                        us.append(dd if direction == "Merkezden dışa" else 1 - dd)
                    m = max(2, math.ceil(max(k for _, k in tg["seq"]) / 2) + 1)
                else:
                    u = projector(tg["pos"], direction, center=mid)
                    us = [u(px, py) for px, py in tg["pos"]]
                    m = max(2, min(n, 48))
        else:                                                       # tek sıra LED: n/2 merkez
            us = linear_u(n, direction)
            if tg["rev"]:
                us = us[::-1]
            m = math.ceil(n / 2) + (n % 2 == 0) if center else n
        return us, m

    @staticmethod
    def _color_scope(targets, keys):
        """Renk değiştir kısayolunun kapsamı: tuşun ait olduğu cihaz + o cihazın grubu (bölge kimlikleri).
        Cihaz bulunamazsa ya da hiçbir grupta değilse None = bütün cihazlar."""
        hid = [k.upper().split(":")[1:3] for k in keys if k.startswith("hid:")]
        mouse = any(k.startswith("mouse:") for k in keys)

        def mine(tg):
            if hid or mouse:
                return (mouse and tg["dtype"] == "MOUSE") or any(
                    f"VID_{v}&PID_{p}" in tg["id"].upper() for v, p in (h for h in hid if len(h) == 2))
            return tg["dtype"] in ("KEYBOARD", "KEYPAD")

        src = [tg for tg in targets if mine(tg)]
        gids = {tg["gid"] for tg in src if tg.get("gid")}
        if not gids:
            return None
        return {tg["id"] for tg in targets if tg in src or tg.get("gid") in gids}

    def _render(self, tg, cls, t, dt, p, flow, vframe, gframes=None, key=None):
        key = key or tg["id"]
        if flow == "Birleşik":
            return [vframe[k] for k in tg["uidx"]]
        if tg.get("gid") and gframes and tg["gid"] in gframes:
            return [gframes[tg["gid"]][k] for k in tg["uidx"]]
        if tg["n"] == 1:   # 12V girişler (LED_C1/C2): efekti 12 LED'lik bir fanmış gibi hesapla, ilk LED'i al
            return [self._instance(key, cls, 12).frame(t, dt, p)[0]]
        cols = self._instance(key, cls, tg["m"]).frame(t, dt, p)
        return [cols[k] for k in tg["uidx"]]

    # ---- _engine'in parçaları; c: bu karenin ayar kopyası (_frame_settings) ----
    def _frame_settings(self, old):
        """Ortak ayarların bu kareye ait kopyası. Bölge ayarı / yerleşim yalnızca layout_ver değişince kopyalanır (old'dan sürer)."""
        with self.lock:
            c = SimpleNamespace(
                cls=self.effect_cls, p=SimpleNamespace(**vars(self.params)), power=bool(self.power),
                bright=self.brightness if self.power else 0.0, intensity=self.intensity,
                sel=set(self.sel), fans=set(self.fans), orders=dict(self.color_order),
                test=dict(self.test) if self.test else None, probe=self.led_probe,
                react_kb=self.react_kb, react_ms=self.react_ms, react_cols=list(self.react_colors),
                light=dict(self.react_light), rand_cols=self.color_switch == "random",
                kb_life=react_life(self.react_kb, self.react_time.get("kb")),
                ms_life=react_life(self.react_ms, self.react_time.get("ms")),
                lock_cfg=dict(self.lock_keys), lock_col=self.lock_color, lock_flash=self.lock_flash,
                lock_flash_col=self.lock_flash_color, zone_ov=dict(self.zone_ov), zone_bright=self.zone_bright, ortak_hiz=self.ortak_hiz, color_seq=self.color_seq,
                flow=self.flow, direction=self.direction, ver=self.layout_ver)
            if old is not None and old.ver == c.ver:
                c.zone_cfg, c.layout, c.zone_key = old.zone_cfg, old.layout, old.zone_key
            else:
                c.zone_cfg = {k: dict(v) for k, v in self.zone_cfg.items()}
                c.layout = {k: dict(v) for k, v in self.layout.items()}
                c.zone_key = json.dumps(c.zone_cfg, sort_keys=True)
        c.bildirim = self.bildirim_isigi if ozellikler.acik(self.s, "bildirim") else None
        # kapatılan özellikler: yalnızca bu karenin kopyası değişir, kullanıcının seçimi durur
        if not ozellikler.acik(self.s, "tepki"):
            c.react_kb = c.react_ms = "Kapalı"
        if not ozellikler.acik(self.s, "sarki"):
            if getattr(c.cls, "needs_audio", False):
                c.cls = RainbowWave
            c.zone_ov = {z: o for z, o in c.zone_ov.items() if not getattr(o[1], "needs_audio", False)}
        c.yok = self.yokluk.isik           # başında yokken (yokluk.py); 0: ışık kapalıymış gibi, kaynaklar da durur
        if not c.yok:
            c.power, c.bright = False, 0.0
        return c

    @staticmethod
    def _zone_params(c):
        """Cihaza özel modların parametreleri: {anahtar: (sınıf, p)} ve {anahtar: kendi ayarları}. Renk / hız ortaktır, şarkı modu
        ayarı moda özeldir; kendi modunun renk / hız / parlaklık / yoğunluğu varsa o kullanılır."""
        params, owns = {}, {}
        for key, cls, focus, sens, thr, own in c.zone_ov.values():
            if key in params:
                continue
            p = SimpleNamespace(**vars(c.p))
            p.focus, p.sens, p.thr, p.tarif = focus, sens, thr, own["tarif"] if own else None
            if own:
                if own["colors"]:
                    p.colors = list(own["colors"])
                    if c.color_seq:      # Renk değiştir kendi renkli modları da değiştirir
                        p.colors = [c.color_seq[j % len(c.color_seq)] for j in range(len(p.colors))]
                    p.c1, p.c2 = p.colors[0], p.colors[1 if len(p.colors) > 1 else 0]
                if not c.ortak_hiz:
                    p.speed = own["speed"]
                owns[key] = own
            params[key] = (cls, p)
        return params, owns

    def _change_colors(self, c, targets, scope):
        """Renk değiştir (12.14): kısayolun cihazı bir gruptaysa yalnızca cihaz + grubu değişir (scope; ton kayar), değilse hepsi.
        Kendi renklerini kullanan modlarda (Şelale, Galaksi…) liste rengi olmaz, tonları kayar."""
        step = random.uniform(0.15, 0.85) if c.rand_cols else 1 / 6
        # 12.16: palet modları listeden renk alır; ama listede tek renk varsa "sıradaki" olmaz (hep o renge,
        # ör. beyaza geçip kalıyordu): o zaman onların da tonu kayar, paletin rengi korunur
        use_list = scope is None and (c.rand_cols or len(c.react_cols) > 1)
        sh = dict(self.hue_shift)
        for tg in targets:
            if scope is None or tg["id"] in scope:
                own, pal = sh.get(tg["id"], (0.0, 0.0))
                sh[tg["id"]] = ((own + step) % 1.0, pal if use_list else (pal + step) % 1.0)
        self.hue_shift = sh
        if not use_list:
            return
        # tepki renk listesinden sıradakine geç (paletteki işaretli renk sayısı kadar renk kullanılır)
        with self.lock:
            k = max(1, len(self.params.colors))
            # 12.11: bütün renkler birden değişsin diye k adım ilerler; cihaza özel (kendi renkli)
            # modlar da color_seq'ten renk alır (eskiden yalnızca genel mod değişiyordu)
            self.react_idx += k if len(c.react_cols) > k else 1
            if c.rand_cols:          # rastgele: birbirinden uzak, canlı tonlar (12.10)
                h0 = random.random()
                seq = [tuple(int(v) for v in hsv(h0 + j * 0.382 + random.uniform(-0.05, 0.05))) for j in range(8)]
            else:
                seq = [tuple(c.react_cols[(self.react_idx + j) % len(c.react_cols)]) for j in range(8)]
            self.color_seq = seq
            on = [seq[j % len(seq)] for j in range(k)]
            self.params.colors, self.params.c1 = on, on[0]
            self.params.c2 = on[1] if len(on) > 1 else on[0]
            c.p = SimpleNamespace(**vars(self.params))

    def _read_inputs(self, now, c, targets, fx):
        """Basılan tuş / düğme ve kısayolları işler; fx: süren ışıklar (wave: dalga, row: klavyede yatay / farede dikey satır, spot: LED'ler ya da None = bütün cihaz).
        wave ve row'un sonundaki sözlük: {bölge: uzaklıklar}, ilk çizimde dolar (_draw_reactions), hedefler yeniden kurulunca boşalır."""
        if c.react_kb != "Kapalı" or c.react_ms != "Kapalı" or any(c.lock_cfg.values()) or INPUT.hotkeys:
            INPUT.start()                  # kilit tuşları ve kısayollar da kancadan izlenir
        boards = [tg for tg in targets if tg["dtype"] in ("KEYBOARD", "KEYPAD")]

        def key_led(tg, names):
            return next((tg["keys"][k] for k in names if k in tg["keys"]), None)

        for kind, data in INPUT.drain():    # Raw Input kanca olmadan da olay yazar (12.11)
            if kind == "hotkey":           # kısayol tuşu: mod ya da renk değiştir (12.9)
                mode = "Mod değiştir" if data == "mode" else "Renk değiştir"   # renkler: tepki renkleri
            else:
                mode = c.react_kb if kind == "key" else c.react_ms
            if mode == "Mod değiştir" and now - fx.switched > 0.4:
                fx.switched = now
                self.uiq.put(("next_mode", None))
            elif mode == "Renk değiştir" and now - fx.switched > 0.08:
                fx.switched = now
                # tepki olarak seçilen Renk değiştir: fare tıklaması fareyi, tuş klavyeyi kaynak sayar
                self._change_colors(c, targets, self._color_scope(targets, INPUT.hotkey_src if kind == "hotkey" else
                                                                  frozenset(["mouse:"] if kind == "click" else ())))
            elif mode in (KB_KEY, KB_HEX, KB_ROW) and kind == "key":
                tg, idx = next(((tg, i) for tg in boards for i in [key_led(tg, data)] if i is not None), (None, None))
                if tg and mode == KB_ROW:
                    fx.row.append((now, tg["id"], tg["pos"][idx], {}))
                elif tg:
                    fx.spot.append((now, tg["id"], hex_neighbors(tg["mat"], idx) if mode == KB_HEX else {idx}))
            elif mode in (MS_ALL, MS_KEY, KB_HEX, MS_COL) and kind == "click":
                mice = [tg for tg in targets if tg["dtype"] == "MOUSE"]
                if mode == MS_ALL:
                    fx.spot.extend((now, tg["id"], None) for tg in mice)
                else:
                    hit = next(((tg, i) for tg in mice for i in [mouse_led_for(tg["keys"], data)] if i is not None), None)
                    if hit and mode == MS_COL:
                        fx.row.append((now, hit[0]["id"], hit[0]["pos"][hit[1]], {}))
                    elif hit:
                        tg, idx = hit
                        fx.spot.append((now, tg["id"], mouse_hex(tg["pos"], tg["box4"], idx) if mode == KB_HEX else {idx}))
                    elif mice:        # LED adları düğmeyi söylemiyorsa: tek LED'li bölgeyi / ilk bölgeyi yak
                        fx.spot.append((now, min(mice, key=lambda tg: tg["n"])["id"], None))
            elif mode == KB_WAVE and kind == "key":
                origin = None
                for tg in boards:
                    idx = key_led(tg, data)
                    if idx is not None:
                        origin = tg["pos"][idx]
                        break
                    x, y, w, h = tg["box4"]
                    origin = origin or (x + w / 2, y + h / 2)
                if origin:
                    fx.wave.append((now, origin, {}))
        fx.spot = [f for f in fx.spot if now - f[0] < max(c.kb_life, c.ms_life)][-48:]
        fx.wave = [f for f in fx.wave if now - f[0] < c.kb_life][-24:]
        fx.row = [f for f in fx.row if now - f[0] < max(c.kb_life, c.ms_life)][-24:]

    def _shared_frames(self, t, dt, c, targets, modes):
        """Tek şerit gibi akan kareler: {mod: kare} (Birleşik akış) ve {mod: {grup: kare}}."""
        def frame(key, cls, p):
            try:
                return self._instance(key, cls, VIRTUAL).frame(t, dt, p)
            except Exception as e:
                bir_kez((cls.__name__, type(e).__name__), "efekt")
                return [BLACK] * VIRTUAL

        whole, by_group = {}, {}
        for mk, (cls, p) in modes.items():
            if cls.hedefli:
                continue
            sfx = (":" + mk) if mk else ""
            if c.flow == "Birleşik":
                whole[mk] = frame("_sahne" + sfx, cls, p)
            else:
                gids = {tg["gid"] for tg in targets if tg["gid"] and c.zone_ov.get(tg["id"], ("",))[0] == mk}
                by_group[mk] = {gid: frame("_grup:" + gid + sfx, cls, p) for gid in gids}
        return whole, by_group

    def _katmanli_kareler(self, dt, c, targets, modes):
        """Katmanlı modların kareleri: {mod: {bölge: kare}}. Aynı modu gösteren cihazlar tek seferde hesaplanır (atolye.py)."""
        out = {}
        for mk, (cls, p) in modes.items():
            if not cls.hedefli:
                continue
            mine = [tg for tg in targets if not tg["test"] and c.zone_ov.get(tg["id"], ("",))[0] == mk]
            lamba = {}
            if cls is EkranRengi and not mk:        # genel modda lambalar (Yeelight) ekranı izlemez, paletin ilk renginde kalır
                lamba = {tg["id"]: [p.c1] * tg["n"] for tg in mine if tg["dtype"] == "LIGHT" or "@IP:" in tg["id"]}
                mine = [tg for tg in mine if tg["id"] not in lamba]
            try:
                out[mk] = self._instance("_atolye:" + mk, cls, 1).kare(mine, dt, p) if mine else {}
            except Exception as e:
                bir_kez((cls.__name__, type(e).__name__), "efekt")
                out[mk] = {tg["id"]: [BLACK] * tg["n"] for tg in mine}
            out[mk].update(lamba)
        return out

    @staticmethod
    def _draw_reactions(tg, cols, now, c, fx, col_wave, col_spot):
        """Tuş / tıklama ışıkları. Süre seçildiyse (13.20) dalga aynı yolu o sürede alır: yaşı türün kendi süresine ölçeklenir."""
        def sakla(uzaklik, hesapla):
            if tg["id"] not in uzaklik:
                uzaklik[tg["id"]] = hesapla()
            return uzaklik[tg["id"]]

        if fx.wave:
            cols = ripple_overlay(cols, [(now - (now - t0) * RIPPLE_TIME / c.kb_life, sakla(u, lambda: [math.hypot(px - ox, py - oy) for px, py in tg["pos"]]))
                                         for t0, (ox, oy), u in fx.wave], now, col_wave)
        mouse = tg["dtype"] == "MOUSE"
        life = c.ms_life if mouse else c.kb_life
        mine = [(now - (now - t0) * ROW_TIME / life, sakla(u, lambda: column_leds(tg["pos"], tg["box4"], o) if mouse else
                                                           row_leds(tg["pos"], tg["box4"], o, tg["mat"][1] if tg["mat"] else 6)))
                for t0, tid, o, u in fx.row if tid == tg["id"]]
        if mine:
            cols = row_overlay(cols, tg["box4"][3 if mouse else 2], mine, now, col_spot if mouse else col_wave)
        for t0, tid, leds in fx.spot:
            if tid == tg["id"]:
                k = max(0.0, 1 - (now - t0) / life) ** 1.5
                cols = [mix(col, col_spot, k) if leds is None or j in leds else col for j, col in enumerate(cols)]
        return cols

    @staticmethod
    def _draw_locks(tg, cols, c, locks, raw):
        """Kilit tuşlarının ışığı (LED'i olan her cihazda, klavye türü şart değil): açıkken kalıcı renk, basınca yanıp sönme.
        raw: tuş tepkisi çizilmeden önceki renkler; yanıp sönme bunların üstünde belirir (tepki tuşu bir anda yakmasın)."""
        n, lmap, cols = tg["n"], tg["lock_leds"], list(cols)

        def leds(name, use_map):
            if use_map:
                return [i for i in lmap.get(name, ()) if i < n]
            i = lock_led_index(tg["keys"], name)
            return [] if i is None or i >= n else [i]

        for name, on in locks.items():
            if not (on and c.lock_cfg.get(name)):
                continue
            # kalıcı renk, basışın ışığı (geçiş rengi / tuş tepkisi) sönünce gelir
            if (c.lock_flash or c.react_kb in (KB_KEY, KB_HEX, KB_ROW, KB_WAVE)) and \
                    time.time() - INPUT.lock_track.get(name, (on, 0.0))[1] < c.kb_life:
                continue
            for i in leds(name, lmap is not None):
                cols[i] = c.lock_col
        if c.lock_flash:
            presses = {}
            for name, on, t0 in list(INPUT.lock_flash):
                presses.setdefault(name, []).append((on, t0))
            for name, seq in presses.items():
                on, t0 = seq[-1]              # yalnızca son basış: açılıp hemen kapatılınca önceki yanıp sönme biter
                # kapanış, tuş tepkisinden önce bitmez: yoksa alttaki tepki ışığı sonda bir anda görünür
                off_life = max(LOCK_FLASH_TIME, c.kb_life)
                age, life = time.time() - t0, c.kb_life if on else off_life
                if age >= life or not c.lock_cfg.get(name):
                    continue
                k, rising = lock_flash_power(age, on, life, lock_flash_start(seq, c.kb_life, off_life))
                for i in leds(name, bool(lmap and lmap.get(name))):
                    cols[i] = mix(c.lock_col if on and not rising else raw[i], c.lock_flash_col, k)
        return cols

    def _kaynaklar(self, c, ov_p):
        """Açık modların istediği kaynakları (ekran, duvar kağıdı, sıcaklık, ses) açar, kimsenin istemediğini kapatır."""
        acik = [(c.cls, c.p), *ov_p.values()]
        ekran = c.power and any(k is EkranRengi for k, _ in acik)
        (EKRAN.start if ekran else EKRAN.stop)()
        (DUVAR.start if c.power and SECIM.animasyon == "duvar" and any(k is AnimasyonIsik for k, _ in acik) else DUVAR.stop)()
        ISI.tur(c.power and any(k is Sicaklik for k, _ in acik))
        if any(getattr(k, "needs_audio", False) or (k is KatmanliEfekt and q.tarif.ses and ozellikler.acik(self.s, "sarki"))
               for k, q in acik) or ekran and EKRAN.siyah and ozellikler.acik(self.s, "sarki"):
            AUDIO.start()
        else:
            AUDIO.stop()

    @staticmethod
    def _kilitler(now, c, targets, fx, bagli):
        """Kilit tuşlarının durumunu okur (fx.locks); rengini bizim verdiğimiz kilitlerin klavyedeki göstergesini söndürtür."""
        # Caps / Num / Scroll Lock durumu (sadece açıldıysa, 5 kez/sn)
        if any(c.lock_cfg.values()) and now >= fx.next_lock:
            fx.next_lock = now + 0.2
            INPUT.lock_base = read_lock_keys()     # program açılırken açık olan kilit: ilk basış onu kapatır
            fx.locks = INPUT.locks(INPUT.lock_base)     # kancada görülen basışlar (arka plandayken de doğru)
        own_leds = {}                      # klavyenin kendi göstergesi bizim rengimizi ezmesin
        if bagli and c.bright > 0 and any(c.lock_cfg.values()):
            for tg in targets:
                did = tg["did"]
                names = frozenset(n for n in tg.get("lock_leds") or () if c.lock_cfg.get(n))
                if names and did != "0000:0000":
                    own_leds[did] = own_leds.get(did, frozenset()) | names
        LOCK_LIGHTS.update(own_leds, c.kb_life + 0.3)

    def _hedef_rengi(self, tg, c, fx, k):
        """Bir hedefin bu karedeki renkleri (0-255): deneme, efekt, ton, parlaklık, iz, tepki, kilit, sonda. k: karenin ortak değerleri (_engine)."""
        n = tg["n"]
        if tg["test"]:
            yanan = max(0, min(n, int(c.test["leds"])))
            return [tuple(c.test.get("rgb") or (255, 0, 0))] * yanan + [BLACK] * (n - yanan)
        if k.uyari:                                      # ısı uyarısı her modun üstünde, ışıklar kapalıyken de
            return [k.uyari] * n
        mk = c.zone_ov[tg["id"]][0] if tg["id"] in c.zone_ov else ""
        mcls, mp = k.modes[mk]
        try:
            raw = k.katmanli[mk][tg["id"]] if mk in k.katmanli else \
                self._render(tg, mcls, k.t, k.dt, mp, c.flow, k.vframes.get(mk), k.gframes.get(mk),
                             key=tg["id"] + ((":" + mk) if mk else ""))
        except Exception as e:
            bir_kez((mcls.__name__, type(e).__name__), "efekt")
            raw = [BLACK] * n
        hs = k.hue_sh.get(tg["id"])
        hs = hs and hs[1 if mcls.colors else 0]   # palet modu / kendi renkli mod
        if hs and not issubclass(mcls, (EkranRengi, Sicaklik)):
            raw = [hue_rotate(x, hs) for x in raw]
        b, a_dn, a_up = k.own_look.get(mk, k.general)
        if tg["id"] in c.zone_bright:
            b = bright_from_pct(c.zone_bright[tg["id"]]) if c.power else 0.0
        b *= tg["mul"]
        iz = a_dn < 1.0 and mcls is not EkranRengi     # ekranın rengi gecikmesin
        tepki = c.bright > 0 and (fx.wave or fx.row or fx.spot)
        kilit = c.bright > 0 and tg["keys"] and (fx.locks or INPUT.lock_flash)
        sonda = c.probe and c.probe[0] == tg["id"]       # LED yerleşimi: seçilen LED'i göster
        oyun = b > 0 and k.oyun
        uyari = c.bright > 0 and tg["dtype"] in ("KEYBOARD", "KEYPAD") and 0 <= k.now - self.uyari_an < UYARI_SURE
        if not (iz or tepki or kilit or sonda or oyun or uyari):
            return isikla(raw, b)
        cols = [(r * b, g * b, bl * b) for r, g, bl in raw]
        if iz:
            prev = fx.trails.get(tg["id"])
            if prev is not None and len(prev) == n:
                cols = [(r0 + (r - r0) * (a_up if r > r0 else a_dn), g0 + (g - g0) * (a_up if g > g0 else a_dn),
                         b0 + (bl - b0) * (a_up if bl > b0 else a_dn)) for (r0, g0, b0), (r, g, bl) in zip(prev, cols)]
            fx.trails[tg["id"]] = cols
        raw = cols
        if tepki:
            rc = react_color(c.react_cols, k.ri, mp.colors) if c.react_cols and mcls.colors else k.ripple_col     # modun renginden ayrışsın
            kc = c.light["kb"] or rc                # klavye tepkisinin rengi: seçildiyse o
            cols = self._draw_reactions(tg, cols, k.now, c, fx, kc, (c.light["ms"] or rc) if tg["dtype"] == "MOUSE" else kc)
        if oyun:
            for renk, oran in oyun:
                hedef = [x * b for x in renk]
                cols = [mix(col, hedef, oran) for col in cols]
        if kilit:
            cols = self._draw_locks(tg, cols, c, fx.locks, raw)
        if uyari:                                # efektin üstüne karışmaz: kırmızı modda da fark edilsin
            cols = [(255 * math.sin(3 * math.pi * (k.now - self.uyari_an) / UYARI_SURE) ** 2, 0, 0)] * n
        if sonda:
            cols = [WHITE if i == c.probe[1] else (18, 18, 18) for i in range(n)]
        return kirp(cols)

    def _engine(self):
        start = last = time.perf_counter()
        link = Baglanti(self)
        # kareden kareye süren durum; trails: yoğunluk için her LED'in bir önceki gösterilen rengi, locks: Caps/Num/Scroll Lock durumu
        fx = SimpleNamespace(wave=[], row=[], spot=[], switched=0.0, trails={}, locks={}, next_lock=0.0, yok=1.0)
        c, targets, tkey = None, [], None
        # Windows'ta bekleme ~15,6 ms'lik adımlarla uyanır (50 FPS isteyen döngü 33'te kalıyordu): 1 ms'ye indir
        winmm = None
        if sys.platform == "win32":
            try:
                import ctypes
                winmm = ctypes.windll.winmm
                winmm.timeBeginPeriod(1)
            except Exception:
                winmm = None
        degisti = start                   # son değişen karenin anı
        next_frame = start                # kare son tarihi: gecikme bir sonraki karede telafi edilir (ortalama FPS tutar)
        fps_t, fps_n, sent_prev = start, 0, {}
        self.engine_fps, self.dev_fps = 0, {}      # gerçekte ulaşılan kare/sn: motor, {cihaz sırası: gönderilen}

        while self.running:
            now = time.perf_counter()
            dt, last, t = min(0.1, now - last), now, now - start
            link.step(now)
            c = self._frame_settings(c)
            if c.yok != fx.yok:              # yoğunluğun izi geçişi geciktirmesin: eski ışık hemen dönsün
                fx.yok = c.yok
                fx.trails.clear()
            ov_p, ov_own = self._zone_params(c)
            self._kaynaklar(c, ov_p)

            key = (link.ver, link.client is not None, frozenset(c.sel), frozenset(c.fans), c.ver, c.flow, c.direction,
                   tuple(sorted(c.orders.items())), c.zone_key, c.test["zid"] if c.test else None, len(c.layout))
            if key != tkey:
                targets = self._build_targets(link.client, link.zones, link.info, c.sel, c.fans, c.orders, c.test, c.flow,
                                              c.direction, c.layout, c.zone_cfg)
                tkey = key
                with self.lock:
                    self.scene_ui = [{"id": tg["id"], "label": tg["label"], "box4": tg["box4"], "pos": tg["pos"],
                                      "circles": tg["circles"]} for tg in targets]
                fx.trails = {k: v for k, v in fx.trails.items() if any(tg["id"] == k for tg in targets)}
                for *_, uzaklik in (*fx.wave, *fx.row):
                    uzaklik.clear()              # LED'lerin yeri değişmiş olabilir

            self._read_inputs(now, c, targets, fx)

            # --- kareyi hesapla ---
            # genel mod "" anahtarıyla, cihaza özel modlar kendi anahtarlarıyla ayrı hesaplanır
            used = {c.zone_ov[tg["id"]][0] for tg in targets if tg["id"] in c.zone_ov}
            modes = {"": (c.cls, c.p), **{k: v for k, v in ov_p.items() if k in used}}
            vframes, gframes = self._shared_frames(t, dt, c, targets, modes)
            katmanli = self._katmanli_kareler(dt, c, targets, modes)
            ri = self.react_idx
            ripple_col = tuple(c.react_cols[ri % len(c.react_cols)]) if c.react_cols else mix(c.p.c2, WHITE, 0.3)
            self._kilitler(now, c, targets, fx, link.client is not None)

            # yoğunluk: %100 = anında geçiş; azaldıkça LED önce kısmen yanar, eski LED yavaşça söner
            def alphas(it):
                tau = intensity_tau(it * 100)
                return ((1.0 - math.exp(-dt / tau)) if tau > 1e-3 else 1.0,
                        (1.0 - math.exp(-dt / (tau * 0.35))) if tau > 1e-3 else 1.0)
            general = (c.bright, *alphas(c.intensity))
            own_look = {k: (bright_from_pct(o["brightness"] * 100) if c.power else 0.0, *alphas(o["intensity"]))
                        for k, o in ov_own.items()}             # kendi modunun parlaklığı ve yoğunluğu
            preview = {}
            k = SimpleNamespace(now=now, t=t, dt=dt, modes=modes, katmanli=katmanli, vframes=vframes, gframes=gframes, general=general,
                                own_look=own_look, ri=ri, ripple_col=ripple_col,
                                hue_sh=self.hue_shift)       # Renk değiştir'in ton kayması (sözlük her seferinde yenisiyle değişir)
            parla = bildirim.guc(now - c.bildirim[0]) if c.bildirim and c.bright > 0 else 0.0
            uyari, oyun = ISI.uyari_rengi(now), OYUN.katman(now)
            for tg in targets:
                k.uyari = None if tg["id"] in ISI.ayar["haric"] else uyari
                k.oyun = () if tg["id"] in OYUN.haric else oyun
                cols = self._hedef_rengi(tg, c, fx, k)
                if parla and not k.uyari and tg["id"] in c.bildirim[2] and not tg["test"]:      # en üste (ısı uyarısı dışında): efektin kendi durumu değişmez
                    cols = kirp([mix(x, c.bildirim[1], parla) for x in cols])
                if 0 < c.yok < 1 and not tg["test"] and not k.uyari:
                    cols = isikla(cols, c.yok)
                preview[tg["id"]] = cols
                if tg["zone"] is not None and link.client is not None:
                    link.load(tg, cols)
            # değişmeyen kare (sabit renk ya da ışık kapalı; tepki ve geçiş de sönmüş): 0,5 sn sonra seyrek dön. Yeni ayar ve basış uyandırır
            if fx.wave or fx.row or fx.spot or preview != self.preview or \
                    c.power and any(cls not in (Static, Sicaklik) for cls, _ in modes.values()):
                degisti = now
            with self.lock:
                self.preview = preview
            if link.client is not None:
                link.send(now, targets, bool(self.conflicts) and self.s.get("priority_mode", True))

            # --- bekle: kare süresi dolana kadar ya da bir değişiklik/vuruş olana kadar ---
            fps_n += 1
            if now - fps_t >= 1.0:
                sent = {di: ln.sent for di, ln in link.lanes.items()}
                self.dev_fps = {di: round(max(0, n - sent_prev.get(di, 0)) / (now - fps_t)) for di, n in sent.items()}
                self.engine_fps, fps_t, fps_n, sent_prev = round(fps_n / (now - fps_t)), now, 0, sent
            next_frame = max(next_frame + (BOS_ARALIK if now - degisti > 0.5 else 1.0 / self.fps), now)
            remaining = next_frame - time.perf_counter()
            if remaining > 0 and self.wake.wait(remaining):
                next_frame = time.perf_counter()        # erken uyandı (mod / renk / vuruş): sayaç buradan
            self.wake.clear()

        if winmm is not None:
            winmm.timeEndPeriod(1)
        AUDIO.stop()
        EKRAN.stop()
        DUVAR.stop()
        LOCK_LIGHTS.restore()
        link.close()
