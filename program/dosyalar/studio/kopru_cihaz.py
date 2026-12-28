"""Kopru'nun Sunucu, Fan ve Cihazlar sayfaları.
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: ayarlar, fan, ozellikler, pawnio, sistem, surec, wled, yerlesim
"""

import json
import os
import threading

from . import pawnio, surec, wled
from .ayarlar import AUTO_FAN_LEDS, ORDERS, TEST_LEDS, tr_key
from .fan import CUSTOM_CURVE, FAN, FAN_MODES, FAN_PRESETS, PANIC_TEMP, temp_icon
from .sistem import find_conflicts, find_openrgb, openrgb_processes, ORGB_MODES, restart_as_admin, server_up
from .yerlesim import FAN_RINGS
from .ozellikler import KAPALI

TEST_COLORS = {"Kırmızı": (255, 0, 0), "Yeşil": (0, 255, 0), "Mavi": (0, 0, 255)}


class KopruCihaz:
    # ================= Sunucu sayfası =================
    def sunucu(self):
        a = self._app
        st = a.orgb_state
        if a.orgb_user_stopped and not st.get("up"):
            text, tur = "■  Durduruldu", ""
        elif st.get("up") and a.connected:
            text, tur = f"●  Çalışıyor  ·  {a.dev_count} cihaz", "ok"
        elif st.get("up"):
            text, tur = "●  Sunucu açık, bağlanılıyor…", "warn"
        elif st.get("procs"):
            text, tur = "●  OpenRGB açık ama sunucusu cevap vermiyor", "bad"
        else:
            text, tur = "●  Kapalı", "bad"
        mode = a.s.get("orgb_mode", ORGB_MODES[1])
        devs = {}
        for z in a.zone_info:
            devs.setdefault(z["dev"], []).append(z["zone"])
        return {"durum": text, "tur": tur,
                "ayrinti": f"Adres {a.s['host']}:{a.s['port']}   ·   İşlem: {st.get('pid') or '–'}   ·   Otomatik izleme: "
                           f"{'açık' if a.s.get('orgb_watch', True) else 'kapalı'}   ·   Başlatma: {mode}",
                "konum": a.s.get("openrgb_path") or "",
                "cihazlar": [f"{d}   ({len(zs)} bölge)" for d, zs in sorted(devs.items(), key=lambda kv: tr_key(kv[0]))],
                "cakisan": [{"ad": c["app"], "surecler": ", ".join(sorted({n for _, n in c["procs"]}, key=str.lower))}
                            for c in a.conflicts],
                "oncelik": bool(a.s.get("priority_mode", True)), "otokapat": bool(a.s.get("auto_close_conflicts")),
                "izleme": bool(a.s.get("orgb_watch", True)), "mod": mode, "modlar": list(ORGB_MODES)}

    def sunucu_baslat(self):
        """True: başlatıldı / zaten açık; False: OpenRGB.exe bulunamadı (sayfa konumu sorar)."""
        a = self._app
        a.orgb_user_stopped = False
        if server_up(a.s["host"], a.s["port"]):
            return True
        exe = a.s.get("openrgb_path") if os.path.isfile(a.s.get("openrgb_path") or "") else find_openrgb("")
        if not exe:
            return False
        a.s["openrgb_path"] = exe
        threading.Thread(target=a._start_openrgb, args=(exe,), daemon=True).start()
        return True

    def sunucu_durdur(self):
        self._app._stop_openrgb_user()

    def sunucu_yeniden(self):
        self._app._restart_openrgb()

    def sunucu_mod(self, mod):
        """Başlatma şeklini seçer; True dönerse sunucu açıktır, sayfa yeniden başlatmayı sorar."""
        a = self._app
        if mod in ORGB_MODES:
            a.s["orgb_mode"] = mod
            self._kaydet()
        return bool(server_up(a.s["host"], a.s["port"]))

    def sunucu_konum(self):
        a = self._app
        path = self._dosya(turler=("OpenRGB (OpenRGB.exe)", "Programlar (*.exe)"))
        if not path:
            return False
        a.s["openrgb_path"] = path
        self._kaydet()
        if not server_up(a.s["host"], a.s["port"]):
            if openrgb_processes():
                a._restart_openrgb()
            else:
                a._start_openrgb(path)
        return True

    def cakisan_kapat(self, ad=None):
        a = self._app
        targets = [c for c in a.conflicts if ad is None or c["app"] == ad]
        pids = [pid for c in targets for pid, _ in c["procs"]]
        names = ", ".join(c["app"] for c in targets)

        def work():
            surec.kapat(pids)
            a.conflicts = find_conflicts()
            a._bildir(f"Kapatıldı: {names}")
        if pids:
            threading.Thread(target=work, daemon=True).start()

    # ================= Fan sayfası =================
    def _fan_baslik(self, name):
        return self._app.s.setdefault("fan_names", {}).get(name, name)

    def fan(self):
        a = self._app
        if not self._acik("fan"):
            return {"hata": KAPALI}
        FAN.start()
        fans, temps, err = FAN.snapshot()
        a._last_fans = list(fans)
        if temps:
            a._last_temps = dict(temps)
        saved = a.s.setdefault("fan_cfg", {})
        hidden = set(a.s.get("hidden_fans", []))
        shown, hid = [], []
        for f in sorted(fans, key=lambda f: tr_key(self._fan_baslik(f["name"]))):
            name = f["name"]
            cfg = saved.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
            if cfg.get("mode") == "Özel eğri":
                cfg.setdefault("source", "Ekran kartı" if f.get("kind") == "gpu" else "CPU")
                cfg.setdefault("points", [list(p) for p in CUSTOM_CURVE])
            txt = "– RPM" if f["rpm"] is None else f"{int(f['rpm'])} RPM"
            if f.get("rpm_target") is not None and f.get("target") is not None:
                txt += f"  →  hedef {int(f['rpm_target'])} RPM  ·  %{int(f['target'])}"
            elif f.get("target") is not None:
                txt += f"  ·  %{int(f['target'])}"
            title = self._fan_baslik(name)
            row = {"ad": name, "baslik": title, "rpm": txt}
            if name in hidden:
                hid.append(row)
            else:
                shown.append(dict(row, kontrol=bool(f["can_control"]), cfg=cfg))
        main = sorted(((k, v) for k, v in temps.items() if not k.startswith("💾")), key=lambda kv: tr_key(kv[0]))
        disks = sorted(((k, v) for k, v in temps.items() if k.startswith("💾")), key=lambda kv: tr_key(kv[0]))
        srcs = sorted(set(temps) | {"CPU", "Ekran kartı", "Anakart"}, key=tr_key)
        return {"hata": err, "pawnio": pawnio.kurulu(), "fanlar": shown, "gizli": hid, "bos": not fans,
                "sicaklik": [f"{temp_icon(k)}  {k}   {v:.0f}°C".strip() for k, v in main + disks],
                "sicak": any(v >= PANIC_TEMP for _, v in main), "modlar": list(FAN_MODES),
                "hazirlar": sorted(FAN_PRESETS, key=tr_key), "panik": int(PANIC_TEMP), "yuk": {k: round(v) for k, v in FAN.loads.items()},
                "kaynaklar": [{"ad": s, "yazi": (temp_icon(s) + "  " if temp_icon(s) else "") + s +
                               (f"  {temps[s]:.0f}°C" if s in temps else ""), "derece": temps.get(s)} for s in srcs]}

    def fan_ayar(self, ad, veri):
        """veri: mode / pct / preset / source / points alanlarından verilenler."""
        if not self._acik("fan"):
            return {"hata": KAPALI}
        cfg = self._app.s.setdefault("fan_cfg", {}).setdefault(ad, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"})
        kw = {}
        if veri.get("mode") in FAN_MODES:
            kw["mode"] = veri["mode"]
        if "pct" in veri:
            kw["pct"] = max(0, min(100, int(veri["pct"])))
        if veri.get("preset") in FAN_PRESETS:
            kw["preset"] = veri["preset"]
        if veri.get("source"):
            kw["source"] = str(veri["source"])
        if "points" in veri:
            pts = {max(0, min(110, int(float(t)))): max(0, min(6000, int(float(v)))) for t, v in veri["points"]}
            if len(pts) >= 2:
                kw["points"] = [list(p) for p in sorted(pts.items())][:10]
        cfg.update(kw)
        FAN.set_cfg(ad, **kw)
        if veri.get("kaydet", True):
            self._kaydet()
        return self.fan()

    def fan_gizle(self, ad, gizle):
        hidden = self._app.s.setdefault("hidden_fans", [])
        if gizle and ad not in hidden:
            hidden.append(ad)
        elif not gizle and ad in hidden:
            hidden.remove(ad)
        self._kaydet()
        return self.fan()

    def fan_ad(self, ad, yeni):
        names = self._app.s.setdefault("fan_names", {})
        yeni = str(yeni or "").strip()
        if yeni and yeni != ad:
            names[ad] = yeni
        else:
            names.pop(ad, None)
        self._kaydet()
        return self.fan()

    def yonetici(self):
        """Programı yönetici olarak yeniden başlatır; onay verilmezse False."""
        try:
            ok = restart_as_admin()
        except Exception:
            ok = False
        if ok:
            self._cik()
        return bool(ok)

    # ================= Cihazlar sayfası =================
    def cihazlar(self):
        a = self._app
        hidden = set(a.s.get("hidden_zones") or [])
        info = list(a.zone_info or [])
        key = lambda z: (tr_key(z["title"]), tr_key(z["zone"]))
        groups = []
        for g in sorted({z["group"] for z in info if z["zid"] not in hidden}, key=tr_key):
            groups.append({"ad": g, "bolgeler": [
                {"id": z["zid"], "baslik": ("🌀  " if z["zid"] in a.fans else "") + z["title"],
                 "alt": f"{z['dev']}  ›  {z['zone']}", "bilgi": a._dev_info_text(z), "led": z["n"], "secili": z["zid"] in a.sel}
                for z in sorted((z for z in info if z["group"] == g and z["zid"] not in hidden), key=key)]})
        return {"gruplar": groups, "bos": not info,
                "gizli": [{"id": z["zid"], "baslik": f"{z['title']}  ›  {z['zone']}", "bilgi": f"{z['n']} LED"}
                          for z in sorted((z for z in info if z["zid"] in hidden), key=key)]}

    def cihaz_sec(self, idler, acik):
        self._app._select_many(list(idler), bool(acik))
        self._kaydet()
        return self.cihazlar()

    def cihaz_gizle(self, zid, gizle):
        self._app._hide_zone(zid, bool(gizle))
        self._kaydet()
        return self.cihazlar()

    def wled(self):
        return wled.ekli()

    def wled_bul(self):
        return wled.bul() if self._acik("wled") else []

    def wled_ekle(self, ip):
        """IP'deki WLED'i OpenRGB'ye ekler; OpenRGB yeniden başlar."""
        if not self._acik("wled"):
            return {"hata": KAPALI}
        w = wled.bilgi(ip)
        if w is None:
            return {"hata": "Bu adreste WLED bulunamadı. Adresi ve şeridin aynı ağda açık olduğunu denetle."}
        return self._wled_yaz(w["ip"], w)

    def wled_sil(self, ip):
        return self._wled_yaz(ip)

    def _wled_yaz(self, ip, w=None):
        a = self._app
        if a.s["host"] not in ("127.0.0.1", "localhost"):
            return {"hata": "OpenRGB başka bilgisayarda çalışıyor; WLED'i o bilgisayarda ekle."}
        a._restart_openrgb(wait=True, arada=lambda: wled.yaz(ip, w))
        return wled.ekli()

    def _bolge_bul(self, zid):
        return next((z for z in self._app.zone_info if z["zid"] == zid), None)

    def bolge_ac(self, zid):
        """Bölge ayarı penceresi açılır: test rengi yanar, pencerenin göstereceği değerler döner."""
        a, z = self._app, self._bolge_bul(zid)
        if z is None:
            return None
        resizable = z["hi"] > z["lo"]
        start = z["n"] or AUTO_FAN_LEDS
        if resizable and z["n"] < TEST_LEDS:
            a.cmds.put(("resize", zid, min(TEST_LEDS, z["hi"])))
        with a.lock:
            a.test = {"zid": zid, "leds": start, "rgb": TEST_COLORS["Kırmızı"]}
            cfg = json.loads(json.dumps(a.zone_cfg.get(zid, {})))
        a.wake.set()
        self._bolge = {"zid": zid, "cfg": cfg, "sira": a.color_order.get(zid, "RGB"), "n": z["n"]}
        fan = dict({"on": False, "count": 3, "ring": FAN_RINGS[0], "inner": 0.4, "start": -90, "cw": True,
                    "order": "Sıralı", "first": "İç"}, **(cfg.get("fan") or {}))
        return {"id": zid, "baslik": f"{z['title']}  ›  {z['zone']}", "cihaz": z["dev"], "fan_ok": bool(z["fan_ok"]),
                "fan": zid in a.fans, "ters": bool(a.layout.get(zid, {}).get("rev", False)),
                "sira": self._bolge["sira"], "siralar": list(ORDERS), "parlaklik": int(cfg.get("bright", 100)),
                "boyutlanir": resizable, "led": start, "led_ust": min(TEST_LEDS, z["hi"]), "matris": bool(z["mat"]),
                "sabit": z["n"], "gorunen": int(cfg.get("vleds") or z["n"] or 1), "halka": fan,
                "halkalar": sorted(FAN_RINGS, key=tr_key), "test_renkleri": list(TEST_COLORS)}

    def bolge_test(self, zid, renk=None, led=None):
        """Test rengini / test edilen LED sayısını değiştirir."""
        a = self._app
        with a.lock:
            if a.test is None:
                a.test = {"zid": zid, "leds": int(led or 1), "rgb": TEST_COLORS["Kırmızı"]}
            if renk in TEST_COLORS:
                a.test["rgb"] = TEST_COLORS[renk]
            if led is not None:
                a.test["leds"] = int(led)
        a.wake.set()

    def bolge_sira(self, zid, sira):
        a = self._app
        with a.lock:
            if sira == "RGB" or sira not in ORDERS:
                a.color_order.pop(zid, None)
            else:
                a.color_order[zid] = sira
        a.wake.set()

    def bolge_canli(self, zid, veri):
        """Pencere açıkken canlı uygulanır (sahnede hemen görünür): vleds ya da halka (fan) ayarı."""
        kw = {}
        if "vleds" in veri:
            kw["vleds"] = max(1, min(120, int(veri["vleds"])))
        if "halka" in veri:
            kw["fan"] = self._halka(veri["halka"], int(veri.get("toplam") or 1))
        self._app._zone_live(zid, **kw)

    @staticmethod
    def _halka(h, total):
        count = max(1, min(8, int(h.get("count", 3))))
        per = max(2, total // count)
        k = max(1, min(per - 1, int(h.get("inner_leds") or round(per * float(h.get("inner", 0.4))))))
        return {"on": bool(h.get("on")), "count": count, "ring": h.get("ring") if h.get("ring") in FAN_RINGS else FAN_RINGS[0],
                "inner_leds": k, "inner": round(k / per, 3), "start": int(h.get("start", -90)), "cw": bool(h.get("cw", True)),
                "order": "Ardışık" if h.get("order") == "Ardışık" else "Sıralı", "first": "Dış" if h.get("first") == "Dış" else "İç"}

    def bolge_kaydet(self, zid, veri, uygula=True):
        """Kaydeder. veri: fan, ters, parlaklik, led, gorunen. uygula: LED sayısını donanıma yazar, testi kapatır."""
        a, z = self._app, self._bolge_bul(zid)
        if z is None:
            return
        resizable = z["hi"] > z["lo"]
        with a.lock:
            if z["fan_ok"]:
                (a.fans.add if veri.get("fan") else a.fans.discard)(zid)
            cfg = a.zone_cfg.setdefault(zid, {})
            cfg["bright"] = max(0, min(100, int(veri.get("parlaklik", 100))))
            if not resizable and not z["mat"]:
                cfg["vleds"] = max(1, min(120, int(veri.get("gorunen", 1))))
            if zid in a.layout:
                a.layout[zid]["rev"] = bool(veri.get("ters"))
            a.layout_ver += 1
            if uygula:
                a.test = None
            if self._bolge and self._bolge["zid"] == zid:
                self._bolge.update(cfg=json.loads(json.dumps(cfg)), sira=a.color_order.get(zid, "RGB"))
                if resizable:
                    self._bolge["n"] = int(veri.get("led", z["n"]))
        if uygula and resizable:
            a.cmds.put(("resize", zid, max(int(veri.get("led", z["n"])), z["lo"])))
        a._save_now()
        a.wake.set()

    def bolge_vazgec(self, zid):
        """Pencere kaydetmeden kapandı: son kayıtlı hâle döner."""
        a, z, b = self._app, self._bolge_bul(zid), self._bolge
        if not b or b["zid"] != zid:
            with a.lock:
                a.test = None
            return
        with a.lock:
            a.test = None
            if b["cfg"]:
                a.zone_cfg[zid] = b["cfg"]
            else:
                a.zone_cfg.pop(zid, None)
            a.layout_ver += 1
        self.bolge_sira(zid, b["sira"])
        if z is not None and z["hi"] > z["lo"]:
            a.cmds.put(("resize", zid, max(b["n"], z["lo"])))
        self._bolge = None
        a.wake.set()
