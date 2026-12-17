"""App'in motoru: _build_targets (aktif bölgeler, LED konumları, akış sırası), _engine (144 FPS döngü:
bağlan, hesapla, cihazlara gönder) ve _tick (arayüzü yenileme, uiq kuyruğunu boşaltma).

Bağlı olduğu modüller: ayarlar, kanal, sahne, ses, tema, temel, tepkiler, yerlesim
"""

from types import SimpleNamespace
import json
import math
import random
import queue
import sys
import time

try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:  # sadece efekt testleri için
    tk = None

try:
    from openrgb import OpenRGBClient
except ImportError:
    OpenRGBClient = None

from .temel import BLACK, clamp, hsv, hue_rotate, mix, WHITE
from .ses import AUDIO
from .tepkiler import INPUT, KB_KEY, KB_ROW, KB_WAVE, mouse_led_for, MS_ALL, MS_KEY, lock_led_index, react_color, read_lock_keys, ripple_overlay, RIPPLE_TIME, react_life, row_overlay, ROW_TIME, lock_flash_power, LOCK_FLASH_TIME, LOCK_LIGHTS
from .ham_girdi import path_id
from .ayarlar import AUTO_FAN_LEDS, PREVIEW_LEDS, reorder, RESCAN_EVERY, scan_devices, signature, to_hex
from .tema import ACC, ACC_H, hex_to_rgb, PINK
from .yerlesim import (box4, CENTER_DIRS, custom_positions, default_layout, DIRECTIONS, fan_layout, FPS,
    led_positions, linear_u, projector, VIRTUAL)
from .kanal import Lane, rgb_of
from .sahne import bright_from_pct, intensity_tau


class Motor:
    # ================= Motor =================
    def _instance(self, key, cls, m):
        inst = self.instances.get(key)
        if inst is None or type(inst) is not cls or inst.n != m:
            inst = cls()
            inst.setup(m)
            self.instances[key] = inst
        return inst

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
                n_phys = len(z.leds)
                if n_phys == 0:
                    continue
                cfg = zone_cfg.get(zid, {})
                vleds = int(cfg.get("vleds") or 0)
                resizable = inf["hi"] > inf["lo"]
                nr = vleds if (vleds > 0 and not resizable and not inf["mat"] and not testing) else n_phys
                box = layout.get(zid) or {"x": 100.0, "y": 100.0, "w": 200.0, "h": 50.0}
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
                if box.get("dir") in DIRECTIONS and not groups_of.get(zid):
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
                gid = groups_of.get(zid)
                if gid:
                    notes.append(f"grup: {groups[gid]['name']}")
                    label = f"{inf['title']}  ›  {inf['zone']}  ·  " + ", ".join(notes)
                tdir = (groups[gid].get("dir") if gid else box.get("dir")) or direction
                targets.append({
                    "dir": tdir if tdir in DIRECTIONS else direction, "gid": gid,
                    "custom": custom_positions(nr, box) is not None,
                    "id": zid, "zone": z, "dev": d, "dev_index": inf["dev_index"], "z_start": inf["z_start"],
                    "n": nr, "n_phys": n_phys, "pmap": pmap, "mat": inf["mat"],
                    "kind": "fan" if (inf["fan_ok"] and zid in fans) else ("matrix" if inf["mat"] else "linear"),
                    "slow": inf["slow"], "order": orders.get(zid, "RGB"), "test": testing, "dtype": inf["dtype"],
                    "keys": inf.get("keys", {}), "lock_leds": inf.get("lock_leds"), "label": label,
                    "pos": pos, "seq": seq, "radial": radial, "circles": circles or [], "fan_on": fan_on,
                    "box4": shape, "rev": box.get("rev", False), "mul": cfg.get("bright", 100) / 100})
        if not targets:
            box = {"x": 100.0, "y": 270.0, "w": 800.0, "h": 80.0}
            targets = [{"id": "_onizleme", "zone": None, "dev": None, "dev_index": None, "z_start": 0,
                        "n": PREVIEW_LEDS, "n_phys": PREVIEW_LEDS, "pmap": None, "mat": None, "kind": "fan",
                        "slow": False, "order": "RGB", "test": False, "dtype": "", "keys": {},
                        "label": "Önizleme (OpenRGB bağlı değil)", "pos": led_positions(PREVIEW_LEDS, None, box),
                        "seq": None, "radial": None, "circles": [], "fan_on": False, "box4": box4(box),
                        "rev": False, "mul": 1.0, "dir": direction, "gid": None, "custom": False}]
        if flow == "Birleşik":
            # bütün cihazlar tek şerit: merkez, yerleşim alanının (ızgaradaki) merkez noktası
            u = projector([pt for tg in targets for pt in tg["pos"]], direction, center=tuple(self.layout_center))
            for tg in targets:
                tg["m"] = VIRTUAL
                tg["uidx"] = [int(round(u(px, py) * (VIRTUAL - 1))) for px, py in tg["pos"]]
            return targets
        # gruplar: gruptaki cihazlar tek şerit gibi, grubun yönüyle ve grubun ortasına göre akar
        for gid in {tg["gid"] for tg in targets if tg.get("gid")}:
            members = [tg for tg in targets if tg.get("gid") == gid]
            pts = [pt for tg in members for pt in tg["pos"]]
            gdir = members[0]["dir"]
            xs, ys = [p_[0] for p_ in pts], [p_[1] for p_ in pts]
            u = projector(pts, gdir, center=((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
            for tg in members:
                tg["m"] = VIRTUAL
                tg["uidx"] = [int(round(u(px, py) * (VIRTUAL - 1))) for px, py in tg["pos"]]
        for tg in targets:
            if tg.get("gid"):
                continue
            n = tg["n"]
            direction = tg["dir"]
            center = direction in CENTER_DIRS
            if n == 1:
                tg["m"], tg["uidx"] = 12, [0]
                continue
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
            tg["m"] = max(2, m)
            tg["uidx"] = [min(tg["m"] - 1, int(round(x * (tg["m"] - 1)))) for x in us]
        return targets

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

    def _engine(self):
        start = last = time.perf_counter()
        client, zones, info, sig = None, {}, [], ()
        next_try, next_scan = 0.0, 0.0
        moded, auto_sized = set(), set()
        lanes, dev_bufs, pushed, push_time = {}, {}, {}, {}
        next_reassert = 0.0
        key_fx, click_fx, last_switch = [], [], 0.0
        spot_fx = []              # [(zaman, hedef id, LED no ya da None = bütün cihaz)]
        row_fx = []               # yatay dalga: [(zaman, hedef id, (x, y))]
        targets, tkey = [], None
        cfg_ver, zone_cfg, layout, zone_key = None, {}, {}, ""   # bölge ayarı / yerleşim kopyası (layout_ver değişince)
        trails = {}                       # yoğunluk: her LED'in bir önceki gösterilen rengi
        locks, next_lock = {}, 0.0        # Caps/Num/Scroll Lock durumu
        host, port = self.s["host"], int(self.s["port"])
        # Windows'ta bekleme ~15,6 ms'lik adımlarla uyanır (50 FPS isteyen döngü 33'te kalıyordu): 1 ms'ye indir
        winmm = None
        if sys.platform == "win32":
            try:
                import ctypes
                winmm = ctypes.windll.winmm
                winmm.timeBeginPeriod(1)
            except Exception:
                winmm = None
        next_frame = start                # kare son tarihi: gecikme bir sonraki karede telafi edilir (ortalama FPS tutar)
        fps_t, fps_n, sent_prev = start, 0, {}
        self.engine_fps, self.dev_fps = 0, {}      # gerçekte ulaşılan kare/sn: motor, {cihaz sırası: gönderilen}

        if OpenRGBClient is None:
            self.uiq.put(("status", ("openrgb-python yüklü değil: Sistem > Eksik paketleri kur", "bad")))

        def stop_lanes():
            for ln in lanes.values():
                ln.stop()
            lanes.clear()
            dev_bufs.clear()
            pushed.clear()

        def drop(msg):
            nonlocal client, next_try, tkey
            stop_lanes()
            try:
                client.disconnect()
            except Exception:
                pass
            client, next_try, tkey = None, time.perf_counter() + 2.0, None
            self.connected = False
            self.uiq.put(("status", (msg, "bad")))

        def rescan(force=False):
            nonlocal zones, info, sig, tkey
            zones, info = scan_devices(client)
            for z in info:
                if (z["fan_ok"] and z["fan_hint"] and z["n"] == 0 and z["hi"] > z["lo"]
                        and z["zid"] not in auto_sized):
                    auto_sized.add(z["zid"])
                    zones[z["zid"]][1].resize(min(AUTO_FAN_LEDS, z["hi"]))
                    time.sleep(0.3)
                    client.update()
                    zones, info = scan_devices(client)
            new_sig = signature(info)
            if force or new_sig != sig:
                sig, tkey = new_sig, None
                moded.clear()
                stop_lanes()
                self.uiq.put(("devices", info))
                self.uiq.put(("status", (f"Bağlı  ·  {len(client.devices)} cihaz", "ok")))
            self.dev_count = len(client.devices)

        while self.running:
            now = time.perf_counter()
            dt, last, t = min(0.1, now - last), now, now - start

            # --- bağlantı ---
            if client is None and OpenRGBClient is not None and now >= next_try:
                try:
                    client = OpenRGBClient(host, port, "RGB Studio")
                    self.connected, self.connected_at = True, time.perf_counter()
                    rescan(force=True)
                    next_scan = now + RESCAN_EVERY
                except Exception:
                    client, next_try = None, now + 3.0
                    self.connected = False
                    self.uiq.put(("status", ("OpenRGB bekleniyor…", "wait")))

            # --- komutlar ---
            while True:
                try:
                    cmd = self.cmds.get_nowait()
                except queue.Empty:
                    break
                if cmd[0] == "rescan" and client is not None:       # klavye düzeni değişti: tuşların yerleri yeniden hesaplanır
                    rescan(force=True)
                if cmd[0] == "resize" and client is not None and cmd[1] in zones:
                    try:
                        z = zones[cmd[1]][1]
                        if len(z.leds) != cmd[2]:
                            z.resize(cmd[2])
                            time.sleep(0.3)
                            client.update()
                            rescan()
                    except Exception as e:
                        self.uiq.put(("error", f"LED sayısı değiştirilemedi:\n{e}"))

            if client is not None and now >= next_scan:
                next_scan = now + RESCAN_EVERY
                try:
                    client.update()
                    rescan()
                except Exception:
                    drop("Bağlantı koptu, yeniden bağlanıyor…")
            if any(ln.error for ln in lanes.values()):
                drop("Bağlantı koptu, yeniden bağlanıyor…")

            # --- ayarların kopyası ---
            with self.lock:
                cls = self.effect_cls
                p = SimpleNamespace(**vars(self.params))
                bright = self.brightness if self.power else 0.0
                power = bool(self.power)
                sel, fans = set(self.sel), set(self.fans)
                orders = dict(self.color_order)
                test = dict(self.test) if self.test else None
                react_kb, react_ms = self.react_kb, self.react_ms
                flow, direction, lver = self.flow, self.direction, self.layout_ver
                if lver != cfg_ver:
                    # bölge ayarları ve yerleşim her değiştiğinde layout_ver artar: kopya sadece o zaman alınır
                    # (eskiden her karede kopyalanıp JSON'a çevriliyordu)
                    zone_cfg = {k: dict(v) for k, v in self.zone_cfg.items()}
                    layout = {k: dict(v) for k, v in self.layout.items()}
                    zone_key, cfg_ver = json.dumps(zone_cfg, sort_keys=True), lver
                intensity = self.intensity
                react_cols = list(self.react_colors)
                light = dict(getattr(self, "react_light", None) or {})
                rtime = dict(getattr(self, "react_time", None) or {})
                rand_cols = getattr(self, "color_switch", "list") == "random"
                lock_cfg, lock_col = dict(self.lock_keys), tuple(self.lock_color)
                lock_flash_on = bool(getattr(self, "lock_flash", True))
                lock_flash_col = tuple(getattr(self, "lock_flash_color", (255, 255, 255)))
                color_seq = getattr(self, "color_seq", None)   # Renk değiştir'in son renkleri (12.11)
                zone_ov = dict(getattr(self, "zone_ov", {}))   # cihaza özel mod: {zid: (anahtar, sınıf, odak, duy., eşik)}

            # cihaza özel modların parametreleri (renk / hız ortak, şarkı modu ayarı moda özel)
            # kendi modunun renk / hız / parlaklık / yoğunluğu varsa o kullanılır
            ov_p, ov_own = {}, {}
            for ov in zone_ov.values():
                ok, ocls, ofocus, osens, othr = ov[:5]
                own = ov[5] if len(ov) > 5 else None
                if ok not in ov_p:
                    op = SimpleNamespace(**vars(p))
                    op.focus, op.sens, op.thr = ofocus, osens, othr
                    if own:
                        if own.get("colors"):
                            op.colors = list(own["colors"])
                            if color_seq:      # Renk değiştir kendi renkli modları da değiştirir
                                op.colors = [color_seq[j % len(color_seq)] for j in range(len(op.colors))]
                            op.c1 = op.colors[0]
                            op.c2 = op.colors[1] if len(op.colors) > 1 else op.colors[0]
                        op.speed = own.get("speed", op.speed)
                        ov_own[ok] = own
                    ov_p[ok] = (ocls, op)
            if getattr(cls, "needs_audio", False) or any(getattr(c, "needs_audio", False) for c, _ in ov_p.values()):
                AUDIO.start()
            else:
                AUDIO.stop()

            key = (sig, client is not None, frozenset(sel), frozenset(fans), lver, flow, direction,
                   tuple(sorted(orders.items())), zone_key,
                   test["zid"] if test else None, len(layout))
            if key != tkey:
                targets = self._build_targets(client, zones, info, sel, fans, orders, test, flow, direction,
                                              layout, zone_cfg)
                tkey = key
                with self.lock:
                    self.scene_ui = [{"id": tg["id"], "label": tg["label"], "box4": tg["box4"], "pos": tg["pos"],
                                      "circles": tg["circles"]} for tg in targets]
                trails = {k: v for k, v in trails.items() if any(tg["id"] == k for tg in targets)}

            # --- klavye / fare tepkileri ---
            if react_kb != "Kapalı" or react_ms != "Kapalı" or any(lock_cfg.values()) or INPUT.hotkeys:
                INPUT.start()                  # kilit tuşları ve kısayollar da kancadan izlenir
            for kind, data in INPUT.drain():    # Raw Input pynput olmadan da olay yazar (12.11)
                if kind == "hotkey":           # kısayol tuşu: mod ya da renk değiştir (12.9)
                    mode = "Mod değiştir" if data == "mode" else "Renk değiştir"   # renkler: tepki renkleri
                else:
                    mode = react_kb if kind == "key" else react_ms
                if mode == "Mod değiştir" and now - last_switch > 0.4:
                    last_switch = now
                    self.uiq.put(("next_mode", None))
                elif mode == "Renk değiştir" and now - last_switch > 0.08:
                    last_switch = now
                    # 12.14: kısayolun cihazı bir gruptaysa yalnızca cihaz + grubu değişir (ton kayar); değilse hepsi.
                    # Kendi renklerini kullanan modlarda (Şelale, Galaksi…) liste rengi olmaz, tonları kayar.
                    # tepki olarak seçilen Renk değiştir de aynı kurala uyar: fare tıklaması fareyi, tuş klavyeyi kaynak sayar
                    scope = self._color_scope(targets, INPUT.hotkey_src if kind == "hotkey" else
                                              frozenset(["mouse:"] if kind == "click" else ()))
                    step = random.uniform(0.15, 0.85) if rand_cols else 1 / 6
                    # 12.16: palet modları listeden renk alır; ama listede tek renk varsa "sıradaki" olmaz (hep o renge,
                    # ör. beyaza geçip kalıyordu): o zaman onların da tonu kayar, paletin rengi korunur
                    use_list = scope is None and (rand_cols or len(react_cols) > 1)
                    sh = dict(self.hue_shift)
                    for tg in targets:
                        if scope is None or tg["id"] in scope:
                            own, pal = sh.get(tg["id"], (0.0, 0.0))
                            sh[tg["id"]] = ((own + step) % 1.0, pal if use_list else (pal + step) % 1.0)
                    self.hue_shift = sh
                    if not use_list:
                        continue
                    # tepki renk listesinden sıradakine geç (paletteki işaretli renk sayısı kadar renk kullanılır)
                    with self.lock:
                        k = max(1, len(self.params.colors))
                        # 12.11: bütün renkler birden değişsin diye k adım ilerler; cihaza özel (kendi renkli)
                        # modlar da color_seq'ten renk alır (eskiden yalnızca genel mod değişiyordu)
                        self.react_idx += k if len(react_cols) > k else 1
                        if rand_cols:          # rastgele: birbirinden uzak, canlı tonlar (12.10)
                            h0 = random.random()
                            seq = [tuple(int(v) for v in hsv(h0 + j * 0.382 + random.uniform(-0.05, 0.05)))
                                   for j in range(8)]
                        else:
                            seq = [tuple(react_cols[(self.react_idx + j) % len(react_cols)]) for j in range(8)]
                        self.color_seq = seq
                        on = [seq[j % len(seq)] for j in range(k)]
                        self.params.colors, self.params.c1 = on, on[0]
                        self.params.c2 = on[1] if len(on) > 1 else on[0]
                        p = SimpleNamespace(**vars(self.params))
                elif mode in (KB_KEY, KB_ROW) and kind == "key":
                    for tg in targets:
                        if tg["dtype"] in ("KEYBOARD", "KEYPAD"):
                            idx = next((tg["keys"][c] for c in data if c in tg["keys"]), None)
                            if idx is not None:
                                if mode == KB_ROW:
                                    row_fx.append((now, tg["id"], tg["pos"][idx]))
                                else:
                                    spot_fx.append((now, tg["id"], idx))
                                break
                elif mode in (MS_ALL, MS_KEY) and kind == "click":
                    mice = [tg for tg in targets if tg["dtype"] == "MOUSE"]
                    if mode == MS_ALL:
                        spot_fx.extend((now, tg["id"], None) for tg in mice)
                    else:
                        hit = next(((tg, i) for tg in mice for i in [mouse_led_for(tg["keys"], data)]
                                    if i is not None), None)
                        if hit:
                            spot_fx.append((now, hit[0]["id"], hit[1]))
                        elif mice:        # LED adları düğmeyi söylemiyorsa: tek LED'li bölgeyi / ilk bölgeyi yak
                            small = min(mice, key=lambda tg: tg["n"])
                            spot_fx.append((now, small["id"], None))
                elif mode == KB_WAVE and kind == "key":
                    origin = None
                    for tg in targets:
                        if tg["dtype"] in ("KEYBOARD", "KEYPAD"):
                            idx = next((tg["keys"][c] for c in data if c in tg["keys"]), None)
                            if idx is not None:
                                origin = tg["pos"][idx]
                                break
                            x, y, w, h = tg["box4"]
                            origin = origin or (x + w / 2, y + h / 2)
                    if origin:
                        key_fx.append((now, origin))
            # süre seçildiyse (13.20) dalga aynı yolu o sürede alır: yaşı türün kendi süresine ölçeklenir
            kb_life, ms_life = react_life(react_kb, rtime.get("kb")), react_life(react_ms, rtime.get("ms"))
            spot_fx[:] = [f for f in spot_fx if now - f[0] < max(kb_life, ms_life)][-48:]
            key_fx[:] = [f for f in key_fx if now - f[0] < kb_life][-24:]
            row_fx[:] = [f for f in row_fx if now - f[0] < kb_life][-24:]
            click_fx[:] = [f for f in click_fx if now - f[0] < 1.2][-8:]
            fx = [(now - (now - t0) * RIPPLE_TIME / kb_life, o) for t0, o in key_fx] + click_fx

            # --- kareyi hesapla ---
            # genel mod "" anahtarıyla, cihaza özel modlar kendi anahtarlarıyla ayrı hesaplanır
            used = {""} | {zone_ov[tg["id"]][0] for tg in targets if tg["id"] in zone_ov}
            modes = {"": (cls, p)}
            modes.update({k: v for k, v in ov_p.items() if k in used})
            vframes, gframes_by = {}, {}
            for mk, (mcls, mp) in modes.items():
                sfx = (":" + mk) if mk else ""
                if flow == "Birleşik":
                    try:
                        vframes[mk] = self._instance("_sahne" + sfx, mcls, VIRTUAL).frame(t, dt, mp)
                    except Exception:
                        vframes[mk] = [BLACK] * VIRTUAL
                else:
                    gf = {}
                    for gid in {tg.get("gid") for tg in targets if tg.get("gid")
                                and (zone_ov.get(tg["id"], ("",))[0] == mk)}:
                        try:
                            gf[gid] = self._instance("_grup:" + gid + sfx, mcls, VIRTUAL).frame(t, dt, mp)
                        except Exception:
                            gf[gid] = [BLACK] * VIRTUAL
                    gframes_by[mk] = gf
            with self.lock:
                probe = self.led_probe
            with self.lock:
                ri = self.react_idx
            ripple_col = tuple(react_cols[ri % len(react_cols)]) if react_cols else mix(p.c2, WHITE, 0.3)
            # Caps / Num / Scroll Lock durumu (sadece açıldıysa, 5 kez/sn)
            if any(lock_cfg.values()) and now >= next_lock:
                next_lock = now + 0.2
                with self.lock:
                    ui_lock = getattr(self, "lock_state", None)
                # arayüz iş parçacığının okuduğu değer (Tk mesaj işlediği için güncel) varsa o, yoksa burada oku
                locks = ui_lock[1] if ui_lock and time.time() - ui_lock[0] < 1.0 else read_lock_keys()
                locks = INPUT.locks(locks)     # kancada görülen basışlar (arka plandayken de doğru)
            own_leds = {}                      # klavyenin kendi göstergesi bizim rengimizi ezmesin
            if client is not None and bright > 0 and any(lock_cfg.values()):
                for tg in targets:
                    did = path_id(str(getattr(getattr(tg["dev"], "metadata", None), "location", "") or ""))
                    names = frozenset(n for n in tg.get("lock_leds") or () if lock_cfg.get(n))
                    if names and did != "0000:0000":
                        own_leds[did] = own_leds.get(did, frozenset()) | names
            LOCK_LIGHTS.update(own_leds, kb_life + 0.3)
            # yoğunluk: %100 = anında geçiş; azaldıkça LED önce kısmen yanar, eski LED yavaşça söner
            def alphas(it):
                tau = intensity_tau(it * 100)
                return ((1.0 - math.exp(-dt / tau)) if tau > 1e-3 else 1.0,
                        (1.0 - math.exp(-dt / (tau * 0.35))) if tau > 1e-3 else 1.0)
            a_dn0, a_up0 = alphas(intensity)
            own_a = {k: alphas(o.get("intensity", intensity)) for k, o in ov_own.items()}
            preview = {}
            hue_sh = self.hue_shift            # Renk değiştir'in ton kayması (sözlük her seferinde yenisiyle değişir)
            for tg in targets:
                n = tg["n"]
                rc = kc = ripple_col
                if tg["test"]:
                    k = max(0, min(n, int(test["leds"])))
                    cols = [tuple(test.get("rgb") or (255, 0, 0))] * k + [BLACK] * (n - k)
                else:
                    mk = zone_ov[tg["id"]][0] if tg["id"] in zone_ov and zone_ov[tg["id"]][0] in modes else ""
                    mcls, mp = modes[mk]
                    if react_cols and (fx or row_fx or spot_fx) and getattr(mcls, "colors", 0):
                        rc = react_color(react_cols, ri, getattr(mp, "colors", None))      # modun renginden ayrışsın
                    kc = light.get("kb") or rc                # klavye tepkisinin rengi: seçildiyse o
                    rc = (light.get("ms") or rc) if tg["dtype"] == "MOUSE" else kc      # tek tuş / tüm fare ışığı
                    try:
                        raw = self._render(tg, mcls, t, dt, mp, flow, vframes.get(mk), gframes_by.get(mk),
                                           key=tg["id"] + ((":" + mk) if mk else ""))
                    except Exception:
                        raw = [BLACK] * n
                    hs = hue_sh.get(tg["id"])
                    hs = hs and hs[1 if getattr(mcls, "colors", 0) else 0]   # palet modu / kendi renkli mod
                    if hs:
                        raw = [hue_rotate(c, hs) for c in raw]
                    own = ov_own.get(mk) if mk else None
                    if own:                               # kendi modunun parlaklığı ve yoğunluğu
                        b = (bright_from_pct(own.get("brightness", 1.0) * 100) if power else 0.0) * tg["mul"]
                        a_dn, a_up = own_a[mk]
                    else:
                        b = bright * tg["mul"]
                        a_dn, a_up = a_dn0, a_up0
                    cols = [(r * b, g * b, bl * b) for r, g, bl in raw]
                    if a_dn < 1.0:
                        prev = trails.get(tg["id"])
                        if prev is None or len(prev) != n:
                            prev = cols
                        else:
                            prev = [tuple(o + (c - o) * (a_up if c > o else a_dn) for o, c in zip(pc, nc))
                                    for pc, nc in zip(prev, cols)]
                        trails[tg["id"]] = prev
                        cols = prev
                    if bright > 0 and fx:
                        cols = ripple_overlay(cols, tg["pos"], fx, now, kc)
                    if bright > 0 and row_fx:
                        mine = [(now - (now - t0) * ROW_TIME / kb_life, o) for t0, tid, o in row_fx if tid == tg["id"]]
                        if mine:
                            cols = row_overlay(cols, tg["pos"], tg["box4"], mine, now, kc, tg["mat"][1] if tg.get("mat") else 6)
                    if bright > 0 and spot_fx:
                        life = ms_life if tg["dtype"] == "MOUSE" else kb_life
                        for t0, tid, idx in spot_fx:
                            if tid != tg["id"]:
                                continue
                            k = max(0.0, 1 - (now - t0) / life) ** 1.5
                            cols = list(cols)
                            for j in (range(n) if idx is None else (idx,)):
                                if j < n:
                                    cols[j] = mix(cols[j], rc, k)
                    if bright > 0 and locks and tg["keys"]:      # kilit tuşu LED'i olan her cihaz (klavye türü şart değil)
                        cols = list(cols)
                        lmap = tg.get("lock_leds")
                        for name, on in locks.items():
                            if not (on and lock_cfg.get(name)):
                                continue
                            # kalıcı renk, basışın ışığı (geçiş rengi / tuş tepkisi) sönünce gelir
                            if (lock_flash_on or react_kb in (KB_KEY, KB_ROW, KB_WAVE)) and \
                                    time.time() - INPUT.lock_track.get(name, (on, 0.0))[1] < kb_life:
                                continue
                            if lmap is not None:
                                idxs = lmap.get(name, ())
                            else:
                                i1 = lock_led_index(tg["keys"], name)
                                idxs = () if i1 is None else (i1,)
                            for idx in idxs:
                                if idx < n:
                                    cols[idx] = lock_col
                    if bright > 0 and lock_flash_on and tg["keys"] and INPUT.lock_flash:
                        # açılınca / kapanınca kısa yanıp sönme
                        lmap = tg.get("lock_leds") or {}
                        for name, on, t0 in list(INPUT.lock_flash):
                            k = lock_flash_power(time.time() - t0, kb_life if on else LOCK_FLASH_TIME)
                            # son basışla tersine dönen yanıp sönme biter (açılıp hemen kapatıldı)
                            if k <= 0 or not lock_cfg.get(name) or on != INPUT.lock_track.get(name, (on,))[0]:
                                continue
                            idxs = lmap.get(name) or [i for i in [lock_led_index(tg["keys"], name)] if i is not None]
                            cols = list(cols)
                            for idx in idxs:
                                if idx < n:
                                    cols[idx] = mix(cols[idx], lock_flash_col, k)
                    if probe and probe[0] == tg["id"]:       # LED yerleşimi: seçilen LED'i göster
                        cols = [(18, 18, 18)] * n
                        if 0 <= probe[1] < n:
                            cols[probe[1]] = (255, 255, 255)
                    cols = [(clamp(r), clamp(g), clamp(bl)) for r, g, bl in cols]
                preview[tg["id"]] = cols
                if tg["zone"] is not None and client is not None:
                    di = tg["dev_index"]
                    if di not in dev_bufs:
                        dev_bufs[di] = [rgb_of(c) for c in (getattr(tg["dev"], "colors", None) or [])] or \
                            [BLACK] * len(getattr(tg["dev"], "leds", []) or [0] * (tg["z_start"] + n))
                    buf = dev_bufs[di]
                    np_ = tg["n_phys"]
                    if len(buf) < tg["z_start"] + np_:
                        buf.extend([BLACK] * (tg["z_start"] + np_ - len(buf)))
                    phys = cols if tg["pmap"] is None else [cols[k] for k in tg["pmap"]]
                    order = tg["order"]
                    buf[tg["z_start"]:tg["z_start"] + np_] = [reorder(c, order) for c in phys]
            with self.lock:
                self.preview = preview

            # --- cihazlara gönder: her cihaz kendi kanalından, en son kare ---
            if client is not None:
                slow_devs = {tg["dev_index"] for tg in targets if tg["slow"]}
                for tg in targets:
                    di = tg["dev_index"]
                    if tg["dev"] is not None and di not in moded:
                        try:
                            tg["dev"].set_custom_mode()
                        except Exception:
                            try:
                                tg["dev"].set_mode("direct")
                            except Exception:
                                pass
                        moded.add(di)
                # öncelik: başka bir ışık programı açıkken cihazları sık sık yeniden bizim moda alır ve
                # değişmeyen kareyi de 10 kez/sn tekrar yazar -> diğer programın yazdığı renk hemen ezilir
                fight = bool(self.conflicts) and self.s.get("priority_mode", True)
                if fight and now >= next_reassert:
                    next_reassert = now + 3.0
                    moded.clear()
                repush = 0.1 if fight else 2.0
                for di, buf in dev_bufs.items():
                    tb = tuple(buf)
                    if tb == pushed.get(di) and now - push_time.get(di, 0.0) < repush:
                        continue
                    ln = lanes.get(di)
                    if ln is None:
                        ln = Lane(host, port, di, 0.05 if di in slow_devs else 0.0)
                        ln.start()
                        lanes[di] = ln
                    ln.push(list(buf))
                    pushed[di], push_time[di] = tb, now

            # --- bekle: kare süresi dolana kadar ya da bir değişiklik/vuruş olana kadar ---
            fps_n += 1
            if now - fps_t >= 1.0:
                sent = {di: ln.sent for di, ln in lanes.items()}
                self.dev_fps = {di: round(max(0, n - sent_prev.get(di, 0)) / (now - fps_t)) for di, n in sent.items()}
                self.engine_fps, fps_t, fps_n, sent_prev = round(fps_n / (now - fps_t)), now, 0, sent
            next_frame = max(next_frame + 1.0 / getattr(self, "fps", FPS), now)
            remaining = next_frame - time.perf_counter()
            if remaining > 0 and self.wake.wait(remaining):
                next_frame = time.perf_counter()        # erken uyandı (mod / renk / vuruş): sayaç buradan
            self.wake.clear()

        if winmm is not None:
            winmm.timeEndPeriod(1)
        AUDIO.stop()
        LOCK_LIGHTS.restore()
        stop_lanes()
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass

    # ================= Ekran yenileme =================
    def _tick(self):
        self.ui_beat = time.time()            # arayüz yaşıyor (tek kopya kilidi bunu kontrol eder)
        while True:
            try:
                kind, data = self.uiq.get_nowait()
            except queue.Empty:
                break
            if kind == "status":
                self._set_status(*data)
            elif kind == "devices":
                self._on_devices(data)
            elif kind == "error":
                messagebox.showerror("RGB Studio", data)
            elif kind == "next_mode":
                self._next_mode()
            elif kind == "colors":
                self._render_palette()
            elif kind == "tray":
                self._tray_action(data)
            elif kind == "openrgb_restart?":
                self._ask_restart_openrgb()
            elif kind == "openrgb_locate?":
                self._locate_openrgb()
            elif kind == "deps_done":
                self._deps_done(*data)
            elif kind == "updated":
                self._updated(data)
            elif kind == "update_found":
                self._update_found(*data)
            elif kind == "update_failed":
                self._set_status("Güncelleme yapılamadı: " + str(data), "warn")
            elif kind == "update_check":
                self._update_checked(data)
            elif kind == "whats_new":
                self._show_release_notes(*data)
            elif kind == "audio":
                self._render_audio()

        self._tickn += 1
        if self._tickn % 5 == 0 and any(self.lock_keys.values()):   # kilit tuşları: 0,2 sn'de bir, ana iş parçacığında
            st = read_lock_keys()
            if st:
                with self.lock:
                    self.lock_state = (time.time(), st)
                try:                                 # program öndeyse okuma güvenilir: izlenen durumu düzelt
                    focused = self.root.focus_displayof() is not None
                except Exception:
                    focused = False
                INPUT.lock_seen(st, focused)
        try:
            visible = str(self.root.state()) not in ("withdrawn", "iconic")
        except Exception:
            visible = True
        if visible:
            if self.page in ("preview", "layout"):
                with self.lock:
                    scene, preview = list(self.scene_ui), dict(self.preview)
                if self.page == "preview":                 # Cihazlar sayfasında gizlenenler önizlemede görünmez
                    hidden = set(self.s.get("hidden_zones") or [])
                    scene = [t for t in scene if t["id"] not in hidden]
                (self.preview_view if self.page == "preview" else self.layout_view).draw(scene, preview)
            if self._tickn % 3 == 0:
                with self.lock:
                    first = next(iter(self.preview.values()), [])
                k = len(self.strip_items)
                for i, it in enumerate(self.strip_items):
                    c = first[int(i * len(first) / k)] if first else mix(hex_to_rgb(ACC), hex_to_rgb(PINK), i / k)
                    hx = to_hex(c)
                    if self._strip_last.get(i) != hx:
                        self.strip.itemconfigure(it, fill=hx)
                        self._strip_last[i] = hx
            if self.page == "devices" and self._tickn % 25 == 1:      # kare/sn yazıları saniyede bir yenilenir
                self._render_devices()
            if self.page == "fan" and self._tickn % 25 == 1:
                self._update_fan_page()
            if self.page == "server" and self._tickn % 12 == 1:
                self._update_server_page()
            if self._tickn % 10 == 0:
                cls = self.effect_cls
                self.react_hint.configure(text=INPUT.error or "")
                if getattr(cls, "needs_audio", False):
                    self.hint.configure(text=AUDIO.error or f"♪  Bilgisayarda çalan sesi dinliyor"
                                        f"{' (' + AUDIO.backend + ')' if AUDIO.backend else ''}. Bir şarkı aç.",
                                        fg=PINK if AUDIO.error else ACC_H)
                else:
                    self.hint.configure(text="")
        if self.running:
            self.root.after(40, self._tick)
