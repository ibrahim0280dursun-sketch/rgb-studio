"""Motorun OpenRGB bağlantısı: bağlanma, cihaz taraması, LED sayısı komutu, kopunca yeniden deneme ve kareleri cihaz
kanallarına (Lane) yazma. Yalnızca motor iş parçacığı kullanır; durum iletilerini app.uiq'ya yazar.

Bağlı olduğu modüller: ayarlar, kanal, kayit, ozellikler, temel
"""

import queue
import time

from . import ozellikler
from .temel import BLACK
from .ayarlar import AUTO_FAN_LEDS, reorder, RESCAN_EVERY, scan_devices, signature
from .kanal import Istemci, Lane, RivalLane
from .kayit import write_log


class Baglanti:
    def __init__(self, app):
        self.app, self.host, self.port = app, app.s["host"], int(app.s["port"])
        self.client, self.zones, self.info, self.sig = None, {}, [], ()
        self.ver = 0                                   # artınca motor hedefleri yeniden kurar
        self.next_try = self.next_scan = self.next_reassert = 0.0
        self.moded, self.auto_sized, self.yavas_mod = set(), set(), set()
        self.lanes, self.bufs, self.pushed, self.push_time = {}, {}, {}, {}
        self.agda = set()                              # E1.31 cihazları (WLED, studio/wled.py)

    def say(self, text, state):
        self.app.uiq.put(("status", (text, state)))

    def stop_lanes(self):
        for ln in self.lanes.values():
            ln.stop()
        for d in (self.lanes, self.bufs, self.pushed):
            d.clear()

    def close(self):
        self.stop_lanes()
        if self.client is not None:
            try:
                self.client.disconnect()
            except Exception:
                pass
        self.client = None

    def drop(self):
        self.close()
        self.next_try, self.ver = time.perf_counter() + 2.0, self.ver + 1
        self.app.connected = False
        self.say("Bağlantı koptu, yeniden bağlanıyor…", "bad")

    def scan(self):
        self.zones, self.info = scan_devices(self.client)
        self.agda = {d.id for d in self.client.devices if d.metadata.location.startswith("E1.31")}
        if not ozellikler.acik(self.app.s, "ram"):         # RAM ışıkları kapalı: RAM hiç yokmuş gibi, yazılmaz
            self.info = [z for z in self.info if z["dtype"] != "DRAM"]

    def rescan(self, force=False):
        self.scan()
        for z in self.info:
            if z["fan_ok"] and z["fan_hint"] and z["n"] == 0 and z["hi"] > z["lo"] and z["zid"] not in self.auto_sized:
                self.auto_sized.add(z["zid"])
                self.resize(z["zid"], min(AUTO_FAN_LEDS, z["hi"]))
                self.scan()
        new_sig = signature(self.info)
        if force or new_sig != self.sig:
            self.sig, self.ver = new_sig, self.ver + 1
            self.moded.clear()
            self.stop_lanes()
            self.app.uiq.put(("devices", self.info))
            self.say(f"Bağlı  ·  {len(self.client.devices)} cihaz", "ok")
        self.app.dev_count = len(self.client.devices)

    def resize(self, zid, n):
        self.zones[zid][1].resize(n)
        time.sleep(0.3)
        self.client.update()

    def step(self, now):
        """Her karede: gerekiyorsa bağlanır, bekleyen komutları yürütür, aralıklı tarar, kopan kanalı fark eder."""
        app = self.app
        if self.client is None and now >= self.next_try:
            try:
                self.client = Istemci(self.host, self.port, "RGB Studio")
                app.connected, app.connected_at = True, time.perf_counter()
                self.rescan(force=True)
                self.next_scan = now + RESCAN_EVERY
            except Exception:
                self.client, self.next_try = None, now + 3.0
                app.connected = False
                self.say("OpenRGB bekleniyor…", "wait")
        while True:
            try:
                cmd = app.cmds.get_nowait()
            except queue.Empty:
                break
            if cmd[0] == "rescan" and self.client is not None:       # klavye düzeni değişti: tuşların yerleri yeniden hesaplanır
                self.rescan(force=True)
            if cmd[0] == "resize" and self.client is not None and cmd[1] in self.zones:
                try:
                    if len(self.zones[cmd[1]][1].leds) != cmd[2]:
                        self.resize(cmd[1], cmd[2])
                        self.rescan()
                except Exception as e:
                    app.uiq.put(("error", f"LED sayısı değiştirilemedi:\n{e}"))
        if self.client is not None and now >= self.next_scan:
            self.next_scan = now + RESCAN_EVERY
            try:
                self.client.update()
                self.rescan()
            except Exception:
                self.drop()
        if any(ln.error for ln in self.lanes.values()):
            self.drop()

    def load(self, tg, cols):
        """Hedefin renklerini cihazının arabelleğine yazar (kanal sırası ve gerçek LED sayısıyla)."""
        di, start, n = tg["dev_index"], tg["z_start"], tg["n_phys"]
        if di not in self.bufs:
            self.bufs[di] = list(getattr(tg["dev"], "colors", None) or []) or \
                [BLACK] * len(getattr(tg["dev"], "leds", []) or [0] * (start + tg["n"]))
        buf = self.bufs[di]
        if len(buf) < start + n:
            buf.extend([BLACK] * (start + n - len(buf)))
        phys = cols if tg["pmap"] is None else [cols[k] for k in tg["pmap"]]
        buf[start:start + n] = phys if tg["order"] == "RGB" else [reorder(c, tg["order"]) for c in phys]

    def send(self, now, targets, fight):
        """Her cihaza kendi kanalından en son kareyi yollar. fight: çakışan program açık; cihazlar sık sık yeniden bizim
        moda alınır ve değişmeyen kare de 10 kez/sn tekrar yazılır -> diğer programın yazdığı renk hemen ezilir."""
        rival = {}                                     # Rival 3: OpenRGB'ye hiç yazdırılmaz (kanal.RivalLane)
        yerel = self.host in ("127.0.0.1", "localhost")
        for tg in targets:
            if tg["rival"] and yerel:
                rival[tg["dev_index"]] = tg
            elif tg["dev"] is not None and tg["dev_index"] not in self.moded:
                bas = time.perf_counter()
                try:
                    tg["dev"].set_custom_mode()
                except Exception:                      # bağlantı koptuysa sıradaki tarama fark eder
                    pass
                self.moded.add(tg["dev_index"])
                sure = (time.perf_counter() - bas) * 1000
                if fight and sure > 20 and tg["dev_index"] not in self.yavas_mod:      # bu sürede bütün ışıklar durur; cihaz başına bir kez yazılır
                    self.yavas_mod.add(tg["dev_index"])
                    write_log(f"Çakışan program açıkken {getattr(tg['dev'], 'name', 'cihaz')} {sure:.0f} ms bekletti (3 saniyede bir).", "cihaz modu")
        if fight and now >= self.next_reassert:
            self.next_reassert = now + 3.0
            self.moded.clear()
        for di, buf in self.bufs.items():
            frame = tuple(buf)
            # WLED 2,5 sn veri almazsa kendi efektine döner: tek kayıp paket yetmesin diye 1 sn'de bir yinelenir
            if frame == self.pushed.get(di) and now - self.push_time.get(di, 0.0) < (0.1 if fight else 1.0 if di in self.agda else 2.0):
                continue
            if di not in self.lanes:
                if di in rival:
                    self.lanes[di] = RivalLane(rival[di]["rival"], [l.deger for l in rival[di]["dev"].leds])
                else:
                    yavas = any(tg["slow"] for tg in targets if tg["dev_index"] == di)
                    self.lanes[di] = Lane(self.host, self.port, di, 0.05 if yavas else 0.025 if di in self.agda else 0.0)      # WLED: en çok 40 kare/sn
                self.lanes[di].start()
            self.lanes[di].push(frame)
            self.pushed[di], self.push_time[di] = frame, now
