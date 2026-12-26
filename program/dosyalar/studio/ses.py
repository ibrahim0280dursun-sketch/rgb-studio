"""Şarkı modu için ses yakalama (soundcard / PyAudioWPatch) ve analiz (FFT, bas/tiz, vuruş). Tekil nesne: AUDIO.

Bağlı olduğu modüller: yok
"""

from collections import deque
import math
import sys
import threading
import time
import warnings


# ----------------------------------------------------------------------------
# Şarkı modu: bilgisayarda çalan sesi dinleyip analiz eder
# ----------------------------------------------------------------------------


def com_init():
    """Windows ses sistemi (COM) bu iş parçacığında başlatılmazsa 0x800401f0 hatası gelir."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.ole32.CoInitializeEx(None, 0)   # COINIT_MULTITHREADED
        except Exception:
            pass


def friendly_audio_error(e):
    msg = str(e)
    if "0x800401f0" in msg.lower() or "800401f0" in msg.lower():
        return "Windows ses sistemi hazır değildi, yeniden deneniyor…"
    if "0x88890004" in msg.lower():
        return "Ses cihazı değişti/çıkarıldı, yeniden bağlanıyor…"
    if "yüklü değil" in msg and "|" in msg:
        return "Şarkı modu için ses kütüphanesi bulunamadı. Sistem > Eksik paketleri kur."
    return f"Ses yakalanamadı ({msg}), yeniden deneniyor…"


BLOCK = 512            # her okumada gelen örnek (48 kHz'de ~11 ms)
WINDOW = 2048          # frekans analizi penceresi (bas için yeterli çözünürlük)
CANLI = 4096           # ekolayzırın canlı çubukları: en pes bantlar ayrılsın
ONSET = 1024           # vuruş tespiti için kısa pencere (~21 ms): bas başlar başlamaz yakalar


def patch_audio_libs():
    """soundcard'ın Windows'taki iki bilinen hatasına yama:
    1) bazı Windows 11 + Python 3.11+ sistemlerde 'ole32' yüklenemiyor -> 'ole32.dll' dene
    2) NumPy 2.x'te numpy.fromstring (binary mod) kaldırıldı -> frombuffer kullan"""
    try:
        import cffi
        if not getattr(cffi.FFI, "_rgb_patched", False):
            orig = cffi.FFI.dlopen

            def dlopen(self, name, *a, **k):
                try:
                    return orig(self, name, *a, **k)
                except OSError:
                    if isinstance(name, str) and not name.lower().endswith(".dll"):
                        return orig(self, name + ".dll", *a, **k)
                    raise

            cffi.FFI.dlopen = dlopen
            cffi.FFI._rgb_patched = True
    except Exception:
        pass
    try:
        import numpy as np
        if not getattr(np, "_rgb_patched", False):
            orig_fs = np.fromstring

            def fromstring(string, dtype=float, count=-1, *, sep="", **kw):
                if sep == "":
                    return np.frombuffer(string, dtype=dtype, count=count).copy()
                return orig_fs(string, dtype=dtype, count=count, sep=sep, **kw)

            np.fromstring = fromstring
            np._rgb_patched = True
    except Exception:
        pass


class SoundcardCapture:
    name = "soundcard"

    def __init__(self):
        patch_audio_libs()
        import soundcard as sc
        warnings.filterwarnings("ignore", category=getattr(sc, "SoundcardRuntimeWarning", RuntimeWarning))
        spk = sc.default_speaker()
        mic = sc.get_microphone(id=spk.id, include_loopback=True)      # adla değil: aynı adlı iki çıkış olabilir
        self.rate = 48000
        self._ctx = mic.recorder(samplerate=self.rate, blocksize=BLOCK)
        self._rec = self._ctx.__enter__()

    def read(self, n):
        return self._rec.record(numframes=n)

    def close(self):
        self._ctx.__exit__(None, None, None)


class PyAudioCapture:
    name = "PyAudioWPatch"

    def __init__(self):
        import numpy as np
        import pyaudiowpatch as pyaudio
        self.np = np
        self.pa = pyaudio.PyAudio()
        try:
            wasapi = self.pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            dev = self.pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            if not dev.get("isLoopbackDevice"):
                for lb in self.pa.get_loopback_device_info_generator():
                    if dev["name"] in lb["name"]:
                        dev = lb
                        break
                else:
                    raise RuntimeError("varsayılan hoparlör için loopback bulunamadı")
            self.ch = max(1, int(dev["maxInputChannels"]))
            self.rate = int(dev["defaultSampleRate"])
            self.stream = self.pa.open(format=pyaudio.paFloat32, channels=self.ch, rate=self.rate, input=True,
                                       input_device_index=dev["index"], frames_per_buffer=BLOCK)
        except Exception:
            self.pa.terminate()
            raise

    def read(self, n):
        raw = self.stream.read(n, exception_on_overflow=False)
        return self.np.frombuffer(raw, dtype=self.np.float32).reshape(-1, self.ch)

    def close(self):
        try:
            self.stream.stop_stream()
            self.stream.close()
        finally:
            self.pa.terminate()


CAPTURE_BACKENDS = [SoundcardCapture, PyAudioCapture]


def open_capture(skip=()):
    """Sırayla ses yakalama yollarını dener. Hepsi başarısızsa hepsinin hatasını birlikte bildirir."""
    errors = []
    for cls in CAPTURE_BACKENDS:
        if cls.name in skip:
            continue
        try:
            return cls()
        except ImportError:
            errors.append(f"{cls.name} yüklü değil")
        except Exception as e:
            errors.append(f"{cls.name}: {e}")
    raise RuntimeError(" | ".join(errors) or "ses yakalama yolu yok")


THR_STEPS = [round(1.2 + 0.1 * i, 1) for i in range(14)]     # vuruş eşikleri 1.2 .. 2.5 (hassasiyet)
FOCUS = ("Tümü", "Bas", "Tiz")


class AudioAnalyzer:
    """Tek ve kalıcı bir iş parçacığında çalışır. Şarkı modu kapalıyken dinlemeyi bırakıp bekler."""
    BANDS = 16

    def __init__(self):
        self.lock = threading.Lock()
        self.active = False
        self.started = False
        self.error = None
        self.state = self._empty()
        self.updated = 0.0
        self.beat_time = -10.0
        self.beats = 0
        self.bad = set()
        self.backend = ""
        self.rebind = False
        self.izle, self.izlenen, self.duzey = 0.0, (), []      # canli(): bu ana kadar dinle, bant ortaları (Hz), son düzeyler (dB)
        self.wake = None          # motorun uyandırma olayı (threading.Event)
        # bas ve tiz vuruşları, her hassasiyet eşiği için ayrı sayılır (modlar kendi eşiğini seçer)
        self.ev = {b: {"count": [0] * len(THR_STEPS), "time": [-10.0] * len(THR_STEPS)} for b in ("bass", "treble")}

    def _empty(self):
        return {"level": 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0, "bands": [0.0] * self.BANDS}

    def start(self):
        self.active = True
        self._basla()

    def _basla(self):
        if not self.started:
            self.started = True
            threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.active = False

    def _dinle(self):
        return self.active or time.perf_counter() < self.izle

    def canli(self, bantlar):
        """Ekolayzır kartı: çalan sesin bu bantlardaki düzeyi (dB; tam ses 0). Işıklar dinlemese de son sorudan sonra 1,5 sn dinler."""
        self.izlenen, self.izle = bantlar, time.perf_counter() + 1.5
        self._basla()
        with self.lock:
            return self.duzey if time.perf_counter() - self.updated < .4 else []

    def snapshot(self, focus="Tümü", sens=1.0, thr=1.5):
        """focus: Tümü / Bas / Tiz.  sens: duyarlılık (ses değerlerini büyütür).  thr: vuruş eşiği (düşük = daha
        çok vuruş yakalar)."""
        now = time.perf_counter()
        default = focus == "Tümü" and abs(thr - 1.5) < 0.05
        with self.lock:
            s = dict(self.state) if now - self.updated < 0.4 else self._empty()
            if default:
                bt, beats = self.beat_time, self.beats
            else:
                k = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
                band = self.ev["treble" if focus == "Tiz" else "bass"]
                bt, beats = band["time"][k], band["count"][k]
        bands = list(s["bands"])
        if focus == "Bas":
            s["level"] = s["bass"]
            bands = [bands[i // 2] for i in range(self.BANDS)]               # alçak yarı tüm şeride yayılır
        elif focus == "Tiz":
            s["level"] = s["treble"]
            bands = [bands[self.BANDS // 2 + i // 2] for i in range(self.BANDS)]
        if sens != 1.0:
            for key in ("level", "bass", "mid", "treble"):
                s[key] = min(1.0, s[key] * sens)
            bands = [min(1.0, b * sens) for b in bands]
        s["bands"] = bands
        s["beat"] = math.exp(-(now - bt) * 7.0)   # vuruştan sonra sönümlenen 1 -> 0
        s["beats"] = beats
        return s

    def _run(self):
        com_init()
        try:
            import numpy as np
        except Exception as e:
            self.error = f"numpy yüklenemedi: {e}"
            self.started = False
            return
        cache = {}

        def analyser(rate):
            if rate not in cache:
                freqs = np.fft.rfftfreq(WINDOW, 1 / rate)
                edges = np.geomspace(40, 12000, self.BANDS + 1)
                band_idx = []
                for i in range(self.BANDS):
                    a = int(np.searchsorted(freqs, edges[i]))
                    b = max(int(np.searchsorted(freqs, edges[i + 1])), a + 1)
                    band_idx.append((a, b))
                masks = {"bass": (freqs >= 30) & (freqs < 150), "mid": (freqs >= 150) & (freqs < 2000),
                         "treble": (freqs >= 2000) & (freqs < 10000)}
                sf = np.fft.rfftfreq(ONSET, 1 / rate)
                cache[rate] = (band_idx, masks, (sf >= 30) & (sf < 160), (sf >= 3000) & (sf < 12000))
            return cache[rate]

        def bant_db(ring, rate):
            spec = np.abs(np.fft.rfft(ring * uzun))
            orta, adim = np.array(self.izlenen, dtype=float), rate / CANLI
            sinir = np.sqrt(orta[1:] * orta[:-1])
            kenar = np.concatenate(([orta[0] ** 2 / sinir[0]], sinir, [orta[-1] ** 2 / sinir[-1]])) / adim
            guc = [float((spec[a:max(b, a + 1)] ** 2).sum()) for a, b in zip(kenar[:-1].round().astype(int), kenar[1:].round().astype(int))]
            return [round(10 * math.log10(g * (4 / CANLI) ** 2 / 1.5 + 1e-9)) for g in guc]

        uzun = np.hanning(CANLI).astype(np.float32)
        window = np.hanning(WINDOW).astype(np.float32)
        swin = np.hanning(ONSET).astype(np.float32)
        while True:
            if not self._dinle():
                time.sleep(0.1)
                continue
            cap = None
            try:
                self.rebind = False                     # ses_cikis.py: varsayılan cihaz değişti, yeniden aç; açmadan önce: açılırken gelen değişiklik kaybolmasın
                cap = open_capture(self.bad)
                self.backend = cap.name
                band_idx, masks, smask, tmask = analyser(cap.rate)
                self.error = None
                ring = np.zeros(CANLI, dtype=np.float32)
                peaks = {"level": 1e-6, "bass": 1e-6, "mid": 1e-6, "treble": 1e-6}
                band_peak = np.full(self.BANDS, 1e-6)
                ehist = deque(maxlen=90)                # ~1 sn bas enerjisi geçmişi
                onset = {b: {"hist": deque(maxlen=90), "prev": 0.0, "last": 0.0} for b in ("bass", "treble")}
                prev_e, last_beat = 0.0, 0.0
                while self._dinle() and not self.rebind:
                    data = cap.read(BLOCK)
                    if data.ndim > 1:
                        data = data.mean(axis=1)
                    data = np.asarray(data, dtype=np.float32)[:BLOCK]
                    k = len(data)
                    if k == 0:
                        continue
                    ring = np.roll(ring, -k)
                    ring[-k:] = data
                    spec = np.abs(np.fft.rfft(ring[-WINDOW:] * window))
                    duzey = bant_db(ring, cap.rate) if time.perf_counter() < self.izle else []
                    raw = {"level": float(np.sqrt(np.mean(data ** 2)))}
                    for name, m in masks.items():
                        raw[name] = float(spec[m].mean())
                    bands = np.array([spec[a:b].mean() for a, b in band_idx])
                    now = time.perf_counter()
                    if raw["level"] < 1e-4:          # sessizlik
                        out = self._empty()
                    else:
                        out = {}
                        for name, v in raw.items():
                            peaks[name] = max(peaks[name] * 0.997, v, 1e-6)
                            out[name] = min(1.0, (v / peaks[name]) ** 0.8)
                        band_peak = np.maximum(np.maximum(band_peak * 0.997, bands), 1e-6)
                        out["bands"] = [float(x) for x in np.clip(bands / band_peak, 0, 1) ** 0.8]
                    # vuruş: son ~21 ms'deki bas enerjisi, son 1 sn ortalamasının belirgin üstüne ani çıkarsa
                    short = np.abs(np.fft.rfft(ring[-ONSET:] * swin))
                    e = float((short[smask] ** 2).sum())
                    avg = (sum(ehist) / len(ehist)) if ehist else e
                    beat = (len(ehist) > 20 and raw["level"] > 1e-3 and e > 1.5 * avg and e > prev_e * 1.05
                            and now - last_beat > 0.16)
                    ehist.append(e)
                    prev_e = e
                    if beat:
                        last_beat = now
                    # bas ve tiz için ani yükselişin gücü (oran); her eşik kovasına ayrı sayılır
                    events = []
                    for band, en in (("bass", e), ("treble", float((short[tmask] ** 2).sum()))):
                        o = onset[band]
                        av = (sum(o["hist"]) / len(o["hist"])) if o["hist"] else en
                        ratio = en / av if av > 1e-12 else 0.0
                        if (len(o["hist"]) > 20 and raw["level"] > 1e-3 and ratio >= THR_STEPS[0]
                                and en > o["prev"] * 1.05 and now - o["last"] > 0.16):
                            o["last"] = now
                            events.append((band, ratio))
                        o["hist"].append(en)
                        o["prev"] = en
                    with self.lock:
                        self.state, self.updated, self.duzey = out, now, duzey
                        if beat:
                            self.beat_time, self.beats = now, self.beats + 1
                        for band, ratio in events:
                            b = self.ev[band]
                            for k, th in enumerate(THR_STEPS):
                                if ratio >= th:
                                    b["count"][k] += 1
                                    b["time"][k] = now
                    if (beat or events) and self.wake is not None:
                        self.wake.set()                # motoru hemen uyandır: ışık vuruşla aynı anda
            except Exception as e:
                if cap is not None:                      # okurken bozulan yolu bir sonraki denemede atla
                    self.bad.add(cap.name)
                    if len(self.bad) >= len(CAPTURE_BACKENDS):
                        self.bad.clear()
                self.error = friendly_audio_error(e)
                com_init()
                time.sleep(1.5)
            finally:
                if cap is not None:
                    try:
                        cap.close()
                    except Exception:
                        pass


AUDIO = AudioAnalyzer()
