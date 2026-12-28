"""Fan kontrolü: LibreHardwareMonitor ile AYRI SÜREÇTE (fan_worker) okur ve ayarlar.
fan_target: bir fanın hedef yüzdesi (saf fonksiyon). FanManager (tekil: FAN) ana programdaki temsilcidir.

Bağlı olduğu modüller: ayarlar
"""

import importlib.util
import sys
import threading
import time

from .ayarlar import tr_key


# ----------------------------------------------------------------------------
# Fan hızı: LibreHardwareMonitor (pip install HardwareMonitor) üzerinden
# Yönetici yetkisi ve PawnIO sürücüsü gerekir. Kendi iş parçacığında çalışır.
# ----------------------------------------------------------------------------
FAN_MODES = ("BIOS", "Özel eğri", "Sabit", "Sıcaklığa göre")           # alfabetik
CUSTOM_CURVE = [[30, 600], [50, 900], [65, 1300], [75, 1700], [85, 2200]]   # °C -> RPM (varsayılan)
FAN_RPM_GUESS = 2000.0      # RPM ölçülemezse yüzdeye çevirmek için tahmini en yüksek devir
FAN_PRESETS = {                                          # °C -> fan %
    "Dengeli":    [(40, 30), (60, 45), (70, 65), (80, 90), (85, 100)],
    "Performans": [(40, 45), (60, 65), (70, 85), (78, 100)],
    "Sessiz":     [(40, 25), (60, 35), (70, 50), (80, 80), (85, 100)],
}
PANIC_TEMP = 85.0            # bu sıcaklıkta ilgili fanlar %100
FAN_REWRITE = 10.0           # sn: hedef değişmese de yeniden yazılır (uyku / BIOS / başka program fanı geri almış olabilir)
FAN_BOSTA = 60.0            # sn: bütün fanlar BIOS'tayken bu kadar süre kimse sormazsa süreç kapanır
DISK_OKUMA = 30.0           # sn: disk sıcaklığı yavaş değişir, her turda sorulmaz
SICAKLIK_ESKI = 10.0        # sn: süreç bu kadar susarsa (takıldı, kapandı) son derece geçerli sayılmaz
PAKET_YOK = "Fan kontrolü için HardwareMonitor paketi gerekli. Sistem > Eksik paketleri kur."
FAN_MIN = {"pump": 50, "cpu": 30, "case": 20, "gpu": 30}


def is_admin():
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False



def curve_value(points, temp):
    if temp is None:
        return points[-1][1]                  # sıcaklık okunamıyorsa güvenli taraf
    if temp <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if temp <= t1:
            return v0 + (v1 - v0) * (temp - t0) / (t1 - t0)
    return points[-1][1]


def fan_kind(name, htype=""):
    u = name.upper()
    if "GPU" in str(htype).upper() or "GPU" in u:
        return "gpu"
    if "PUMP" in u or "POMPA" in u or "OPT" in u:
        return "pump"
    if "CPU" in u:
        return "cpu"
    return "case"


def temp_icon(name):
    """Sıcaklık kaynağının simgesi."""
    if name.startswith("💾"):
        return ""
    return {"CPU": "🖥", "Ekran kartı": "🎮", "Anakart": "🧩"}.get(name, "🌡")


def fan_target(cfg, kind, temps, rpm=None, state=None):
    """Bir fanın hedef yüzdesi. None = BIOS'a bırak. Ekran kartı fanları ekran kartı sıcaklığına bakar.
    'Özel eğri': kullanıcının seçtiği sıcaklık kaynağına göre hedef RPM; fanın ölçülen devriyle
    karşılaştırılıp yüzde adım adım ayarlanır (kapalı döngü). state: fan başına {"pct", "rpm_target"}."""
    mode = cfg.get("mode", "BIOS")
    if mode == "BIOS":
        return None
    temp = temps.get("Ekran kartı") if kind == "gpu" else temps.get("CPU")
    if mode == "Özel eğri":
        src = cfg.get("source")
        stemp = temps.get(src) if src else temp
        pts = sorted((float(t), float(v)) for t, v in (cfg.get("points") or CUSTOM_CURVE))
        target_rpm = curve_value(pts, stemp) if pts else 0.0
        st = state if state is not None else {}
        st["rpm_target"] = target_rpm
        if rpm:                                   # kapalı döngü: ölçülen devre göre yüzdeyi düzelt
            pct = float(st.get("pct", target_rpm / FAN_RPM_GUESS * 100))
            pct += max(-8.0, min(8.0, (target_rpm - rpm) * 0.02))
        else:
            pct = target_rpm / FAN_RPM_GUESS * 100
        if (stemp is not None and stemp >= PANIC_TEMP) or (temp is not None and temp >= PANIC_TEMP):
            pct = 100.0
        pct = max(float(FAN_MIN[kind]), min(100.0, pct))
        st["pct"] = pct
        return pct
    if mode == "Sabit":
        pct = float(cfg.get("pct", 60))
    else:
        pct = curve_value(FAN_PRESETS.get(cfg.get("preset", "Dengeli"), FAN_PRESETS["Dengeli"]), temp)
    if temp is not None and temp >= PANIC_TEMP:
        pct = 100.0
    return max(float(FAN_MIN[kind]), min(100.0, pct))


def _hw_walk(hw, yenile=True):
    if yenile:
        hw.Update()
    yield hw
    for sub in hw.SubHardware:
        yield from _hw_walk(sub, yenile)


def read_hardware(computer, diskler=True, kaynaklar=()):
    """Fanlar (RPM + kontrol), CPU/ekran kartı/anakart sıcaklıkları, işlemci ve ekran kartı yükü (%).
    diskler=False: diskler son değerinde kalır; bir fan eğrisinin kaynağı olan disk (kaynaklar) yine okunur."""
    fans, controls, cpu_t, gpu_t, board_t = {}, {}, [], [], []
    loads = {}
    disks = {}                                   # disk adı -> sıcaklıklar
    htypes = {}
    for top in computer.Hardware:
        yenile = diskler or "STORAGE" not in str(getattr(top, "HardwareType", "")).upper() \
            or "💾 " + str(getattr(top, "Name", "") or "Disk") in kaynaklar
        for hw in _hw_walk(top, yenile):
            htype = str(getattr(hw, "HardwareType", "")).upper()
            hid = str(hw.Identifier)
            htypes[hid] = htype
            for sn in hw.Sensors:
                stype = str(sn.SensorType).split(".")[-1].upper()
                val = sn.Value
                val = None if val is None else float(val)
                key = (hid, int(sn.Index))
                if stype == "FAN":
                    fans[key] = (sn.Name, val)
                elif stype == "CONTROL":
                    controls[key] = (sn.Name, val, sn.Control)
                elif stype == "LOAD" and val is not None and sn.Name in ("CPU Total", "GPU Core"):
                    k = "CPU" if sn.Name == "CPU Total" else "Ekran kartı"
                    loads[k] = max(val, loads.get(k, 0))      # iki ekran kartı varsa çalışanı
                elif stype == "TEMPERATURE" and val is not None and 0 < val < 125:
                    n = sn.Name.upper()
                    if "STORAGE" in htype or "HDD" in htype or "SSD" in htype:
                        dname = str(getattr(hw, "Name", "") or "Disk")
                        disks.setdefault(dname, []).append((0 if n in ("TEMPERATURE", "COMPOSITE TEMPERATURE") else 1, val))
                    elif "GPU" in htype:
                        gpu_t.append((0 if "CORE" in n else 1, val))
                    elif "CPU" in htype:
                        cpu_t.append((0 if ("TCTL" in n or "PACKAGE" in n or "TDIE" in n) else 1, val))
                    elif "MOTHERBOARD" in htype or "SUPERIO" in htype:
                        board_t.append(val)

    def best(lst):
        if not lst:
            return None
        p = min(x for x, _ in lst)
        return max(v for x, v in lst if x == p)

    temps = {}
    for k, v in (("CPU", best(cpu_t)), ("Ekran kartı", best(gpu_t)), ("Anakart", max(board_t) if board_t else None)):
        if v is not None:
            temps[k] = v
    for dname, lst in disks.items():             # HDD / SSD / M.2 NVMe
        v = best(lst)
        if v is not None:
            temps["💾 " + dname] = v
    rows, seen = [], {}
    for key in sorted(set(fans) | set(controls)):
        fname, rpm = fans.get(key, (None, None))
        cname, pct, ctrl = controls.get(key, (None, None, None))
        name = fname or cname or f"Fan {key[1] + 1}"
        if "GPU" in htypes.get(key[0], "") and "GPU" not in name.upper():
            name = f"GPU {name}"
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        rows.append({"name": name, "rpm": rpm, "pct": pct, "ctrl": ctrl, "can_control": ctrl is not None,
                     "kind": fan_kind(name, htypes.get(key[0], ""))})
    rows.sort(key=lambda r: tr_key(r["name"]))
    return rows, temps, loads


class _Yazici:
    """Fana yazma kuralı: aynı değer yeniden yazılmaz, BIOS'a bir kez verilir."""

    def __init__(self):
        self.applied, self.written, self.touched = {}, {}, {}

    def uygula(self, r, ctrl, target):
        ad = r["name"]
        try:
            if target is None:
                if self.applied.get(ad) is not None:
                    ctrl.SetDefault()
                    self.applied[ad] = None
            elif self.applied.get(ad) is None or abs(self.applied[ad] - target) >= 1 \
                    or time.time() - self.written[ad][1] >= FAN_REWRITE:
                val = float(target)
                if val == self.written.get(ad, (None,))[0]:
                    val -= 0.5              # kütüphane aynı değeri çipe yeniden yazmaz
                ctrl.SetSoftware(val)
                self.written[ad] = (val, time.time())
                self.applied[ad] = target
                self.touched[ad] = ctrl
        except Exception as e:
            r["error"] = str(e)


def fan_worker(conn):
    """AYRI SÜREÇTE çalışır: LibreHardwareMonitor ana programı (ve ışıkları) kilitlemesin.
    Kapanırken (ya da ana program beklenmedik şekilde kapanırsa) bütün fanları BIOS'a geri verir."""
    def send(msg):
        conn.send(msg)

    if not is_admin():
        send({"error": "admin"})
        return
    try:
        from HardwareMonitor.Hardware import Computer
    except Exception:
        send({"error": PAKET_YOK})
        return
    computer, yazici, cfg, states = None, _Yazici(), {}, {}
    try:
        computer = Computer()
        computer.IsMotherboardEnabled = True
        computer.IsCpuEnabled = True
        computer.IsControllerEnabled = True
        computer.IsGpuEnabled = True
        computer.IsStorageEnabled = True
        computer.Open()
        disk_an = None
        while True:
            while conn.poll():
                msg = conn.recv()
                if msg == "stop":
                    return
                if isinstance(msg, dict):
                    cfg = msg
            diskler = disk_an is None or time.monotonic() - disk_an >= DISK_OKUMA
            if diskler:
                disk_an = time.monotonic()
            rows, temps, loads = read_hardware(computer, diskler, {c.get("source") for c in cfg.values() if c.get("mode") == "Özel eğri"})
            out = []
            for r in rows:
                ctrl = r.pop("ctrl")
                fc = cfg.get(r["name"], {})
                st = states.setdefault(r["name"], {})
                if fc.get("mode") != "Özel eğri":
                    st.clear()
                target = fan_target(fc, r["kind"], temps, r["rpm"], st) if ctrl is not None else None
                r["target"] = target
                r["rpm_target"] = st.get("rpm_target")
                if ctrl is not None:
                    yazici.uygula(r, ctrl, target)
                out.append(r)
            err = None
            if not any(r["rpm"] or r["can_control"] for r in out):
                err = "Anakartın fan çipi okunamadı. PawnIO kurulu mu, Gigabyte Control Center kapalı mı?"
            send({"fans": out, "temps": temps, "loads": loads, "error": err})
            for _ in range(10):
                if conn.poll():
                    break
                time.sleep(0.1)
    except (EOFError, BrokenPipeError, OSError):
        pass                                    # ana program kapandı
    except Exception as e:
        try:
            send({"error": f"Fan kontrolü başlatılamadı: {e}"})
        except Exception:
            pass
    finally:
        for ctrl in yazici.touched.values():    # kontrolü BIOS'a geri ver
            try:
                ctrl.SetDefault()
            except Exception:
                pass
        if computer is not None:
            try:
                computer.Close()
            except Exception:
                pass


class FanManager:
    """Ana programdaki temsilci: ayrı süreçle boru (pipe) üzerinden konuşur."""

    def __init__(self):
        self.lock = threading.Lock()
        self.io = threading.RLock()       # süreci açma ve boruya yazma: sayfa, telefon ve bekçi aynı anda çağırabilir
        self.cfg = {}
        self.fans = []
        self.temps = {}
        self.loads = {}
        self.error = None
        self.proc = None
        self.conn = None
        self.istendi = 0.0               # son start(): sayfa ve telefon fan bilgisini hep onunla ister
        self.okundu = -SICAKLIK_ESKI     # son okumanın anı (monotonic)
        self.tut = False                  # Sıcaklık efekti ya da uyarısı açık (isi.py): süreç BIOS'tayken de açık kalır
        self.izin = True                  # Fan kontrolü kapatıldıysa False (ozellikler.py): süreç açılmaz

    def start(self):
        with self.io:
            self.istendi = time.monotonic()
            if not self.izin or (self.proc is not None and self.proc.is_alive()):
                return
            import multiprocessing as mp
            ctx = mp.get_context("spawn") if sys.platform == "win32" else mp.get_context()
            parent, child = ctx.Pipe()
            self.proc = ctx.Process(target=fan_worker, args=(child,), daemon=True)
            self.proc.start()
            child.close()                  # açık kalırsa süreç ölünce okuyucu bunu fark etmez
            self.conn = parent
            self._push()
            threading.Thread(target=self._reader, args=(parent,), daemon=True).start()

    def follow(self, saved, alive):
        """Program açılırken: kayıtlı ayarları yükler; BIOS dışında ayar ya da `tut` varken fan sürecini hep açık tutar,
        yokken kimse sormuyorsa kapatır."""
        with self.lock:
            self.cfg = {k: dict(v) for k, v in saved.items()}

        def watch():
            if not is_admin() or importlib.util.find_spec("HardwareMonitor") is None:
                return                     # süreç zaten çalışamaz; nedenini Fan sayfası gösterir
            while alive():
                tut = self.tut
                self._bekci_turu()
                for _ in range(20):
                    if not alive():
                        return
                    if self.tut and not tut:
                        break              # efekt / uyarı şimdi açıldı: sıradaki turu beklemesin
                    time.sleep(0.5)

        threading.Thread(target=watch, daemon=True).start()

    def _bekci_turu(self):
        with self.io:                      # kapanırken gelen istek bekler, sonra start() yeniden açar
            with self.lock:
                need = self.tut or any(c.get("mode", "BIOS") != "BIOS" for c in self.cfg.values())
            if need:
                self.start()
            elif self.proc is not None and self.proc.is_alive() and time.monotonic() - self.istendi >= FAN_BOSTA:
                self.stop()
                with self.lock:            # yeniden açılınca eski dereceler görünmesin
                    self.fans, self.temps, self.loads = [], {}, {}

    def _reader(self, conn):
        while True:
            try:
                msg = conn.recv()
            except Exception:              # süreç bitti ya da boru bozuldu: kapatınca süreç de çıkar, yeniden açılır
                conn.close()
                break
            with self.lock:
                if "fans" in msg:
                    self.fans, self.temps, self.loads = msg["fans"], msg["temps"], msg["loads"]
                    self.okundu = time.monotonic()
                self.error = msg.get("error")

    def _push(self):
        with self.io:
            if self.conn is not None:
                try:
                    with self.lock:
                        cfg = {k: dict(v) for k, v in self.cfg.items()}
                    self.conn.send(cfg)
                except Exception:
                    pass

    def set_cfg(self, name, **kw):
        with self.lock:
            self.cfg.setdefault(name, {"mode": "BIOS", "pct": 60, "preset": "Dengeli"}).update(kw)
        self._push()

    def snapshot(self):
        with self.lock:
            return [dict(f) for f in self.fans], dict(self.temps), self.error

    def sicaklik(self, kaynak):
        """Kaynağın taze derecesi ya da None. Motor her karede sorar: kilit beklemez, süreci açmaz (onu `tut` açtırır)."""
        return self.temps.get(kaynak) if time.monotonic() - self.okundu < SICAKLIK_ESKI else None

    def sicaklik_engeli(self):
        """Sıcaklığın neden okunamadığı; bilinmiyorsa ""."""
        if not self.izin:
            return "Fan kontrolü kapalı. Sistem > Özellikler'den aç."
        if self.error == "admin" or not is_admin():
            return "Program yönetici olarak çalışmalı."
        return PAKET_YOK if importlib.util.find_spec("HardwareMonitor") is None else self.error or ""

    def stop(self, wait=3.0):
        """Süreci kapatır; o da fanları BIOS'a verir. False: süreç cevap vermedi, zorla sonlandırıldı."""
        if self.conn is not None:
            try:
                self.conn.send("stop")
            except Exception:
                pass
        if self.proc is not None:
            self.proc.join(wait)
            if self.proc.is_alive():
                self.proc.terminate()
                return False
        return True


FAN = FanManager()
