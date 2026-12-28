"""Şarkı modu için ses yakalama (WASAPI loopback, yalnızca ctypes) ve analiz (FFT, bas/tiz, vuruş). Tekil nesne: AUDIO.

Bağlı olduğu modüller: ses_cikis (_com_call, _com_create; yalnızca dinlerken)
"""

from collections import deque
import ctypes
import math
import sys
import threading
import time


# ----------------------------------------------------------------------------
# Şarkı modu: bilgisayarda çalan sesi dinleyip analiz eder
# ----------------------------------------------------------------------------


def com_init():
    """Windows ses sistemi (COM) bu iş parçacığında başlatılmazsa 0x800401f0 hatası gelir."""
    if sys.platform == "win32":
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0)   # COINIT_MULTITHREADED
        except Exception:
            pass


def friendly_audio_error(e):
    msg, kod = str(e), (getattr(e, "winerror", None) or 0) & 0xFFFFFFFF
    if kod == 0x800401F0:
        return "Windows ses sistemi hazır değildi, yeniden deneniyor…"
    if kod == 0x88890004:
        return "Ses cihazı değişti/çıkarıldı, yeniden bağlanıyor…"
    if kod == 0x80070490:
        return "Ses çıkışı bulunamadı. Hoparlör ya da kulaklık takılınca kendiliğinden başlar."
    return f"Ses yakalanamadı ({msg}), yeniden deneniyor…"


BLOCK = 512            # her okumada gelen örnek (48 kHz'de ~11 ms)
WINDOW = 2048          # frekans analizi penceresi (bas için yeterli çözünürlük)
CANLI = 4096           # ekolayzırın canlı çubukları: en pes bantlar ayrılsın
BANDS = 16             # 40 Hz - 12 kHz arası çubuk sayısı
ONSET = 1024           # vuruş tespiti için kısa pencere (~21 ms): bas başlar başlamaz yakalar


class _Bicim(ctypes.Structure):       # WAVEFORMATEX
    _fields_ = [("tur", ctypes.c_ushort), ("kanal", ctypes.c_ushort), ("hiz", ctypes.c_uint), ("bayt_sn", ctypes.c_uint),
                ("kare", ctypes.c_ushort), ("bit", ctypes.c_ushort), ("ek", ctypes.c_ushort)]


class Yakala:
    """Varsayılan hoparlörden çıkan sesi dinler (WASAPI loopback), Windows'un karıştırdığı biçimde: 32 bit ondalık.
    Aynı iş parçacığında açılır, okunur, kapatılır; o iş parçacığında COM açık olmalı (com_init)."""
    BEKLE_MS = 10            # yeni ses bildirimi bu sürede gelmezse yine de bakılır
    SESSIZ_SN = 0.05         # hiçbir şey çalmıyorken Windows veri vermez: bu kadar beklenir, eksiği sessizlikle dolar
    TAMPON = 2000000         # 100 ns birimiyle: 200 ms

    def __init__(self):
        import numpy as np
        from .ses_cikis import _com_call, _com_create       # ses_cikis bu modüle bağlı: yalnızca burada
        self.np, self._cagir = np, _com_call
        self._acik, self._olay, self._basladi = [], None, False
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32.CreateEventW.restype = ctypes.c_void_p
        self._k32.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p]
        self._k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        self._k32.CloseHandle.argtypes = [ctypes.c_void_p]
        try:
            liste = _com_create("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            self._acik.append(liste)
            cihaz = self._al(liste, 4, ctypes.c_int(0), ctypes.c_int(0))                                     # GetDefaultAudioEndpoint
            self._ses = self._al(cihaz, 3, _guid("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}"), ctypes.c_uint(23), ctypes.c_void_p())
            bicim = ctypes.POINTER(_Bicim)()
            _com_call(self._ses, 8, ctypes.pointer(bicim))                                                   # GetMixFormat
            try:
                self.rate, self.kanal = bicim[0].hiz, bicim[0].kanal
                self.bicim = ctypes.string_at(bicim, 18 + bicim[0].ek)      # coklu_cikis.py aynı biçimde yazar
                if bicim[0].bit != 32:
                    raise RuntimeError(f"beklenmeyen ses biçimi: {bicim[0].bit} bit")
                _com_call(self._ses, 3, ctypes.c_int(0), ctypes.c_uint(0x20000 | 0x40000), ctypes.c_longlong(self.TAMPON),
                          ctypes.c_longlong(0), bicim, ctypes.c_void_p())                                    # Initialize: LOOPBACK | EVENTCALLBACK
            finally:
                ctypes.windll.ole32.CoTaskMemFree(ctypes.cast(bicim, ctypes.c_void_p))
            self._olay = ctypes.c_void_p(self._k32.CreateEventW(None, 0, 0, None))
            _com_call(self._ses, 13, self._olay)                                                             # SetEventHandle
            self._veri = self._al(self._ses, 14, _guid("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}"))            # IAudioCaptureClient
            self._kalan = np.zeros((0, self.kanal), dtype=np.float32)
            _com_call(self._ses, 10)                                                                         # Start
            self._basladi = True
        except Exception:
            self.close()
            raise

    def _al(self, p, sira, *girdi):
        r = ctypes.c_void_p()
        self._cagir(p, sira, *girdi, ctypes.pointer(r))
        self._acik.append(r)
        return r

    def _paket(self):
        """Bekleyen sıradaki ses parçası (kare x kanal); yoksa None."""
        boy = ctypes.c_uint()
        self._cagir(self._veri, 5, ctypes.pointer(boy))                                                      # GetNextPacketSize
        if not boy.value:
            return None
        yer, bayrak = ctypes.c_void_p(), ctypes.c_uint()
        self._cagir(self._veri, 3, ctypes.pointer(yer), ctypes.pointer(boy), ctypes.pointer(bayrak), ctypes.c_void_p(), ctypes.c_void_p())
        try:
            if bayrak.value & 2 or not boy.value:                                                            # SILENT: içerik geçersiz
                return self.np.zeros((boy.value, self.kanal), dtype=self.np.float32)
            ham = ctypes.string_at(yer.value, boy.value * self.kanal * 4)
            return self.np.frombuffer(ham, dtype=self.np.float32).reshape(-1, self.kanal)
        finally:
            self._cagir(self._veri, 4, boy)                                                                  # ReleaseBuffer

    def _bekle(self):
        self._k32.WaitForSingleObject(self._olay, self.BEKLE_MS)

    def read(self, n):
        """Tam n kare."""
        parca, var, son = [self._kalan], len(self._kalan), time.perf_counter()
        while var < n:
            p = self._paket()
            if p is not None:
                parca.append(p)
                var, son = var + len(p), time.perf_counter()
            elif time.perf_counter() - son > self.SESSIZ_SN:
                parca.append(self.np.zeros((n - var, self.kanal), dtype=self.np.float32))
                break
            else:
                self._bekle()
        hepsi = self.np.concatenate(parca)
        self._kalan = hepsi[n:]
        return hepsi[:n]

    def bosalt(self):
        """Birikmiş sesi atar: okuma şu andan sürer."""
        while self._paket() is not None:
            pass
        self._kalan = self._kalan[:0]

    def close(self):
        try:
            if self._basladi:
                self._cagir(self._ses, 11)                                                                   # Stop
        except OSError:
            pass                                    # cihaz çıkarılmış olabilir
        while self._acik:
            self._cagir(self._acik.pop(), 2)
        if self._olay:
            self._k32.CloseHandle(self._olay)
            self._olay = None


def _guid(metin):
    g = (ctypes.c_byte * 16)()
    ctypes.OleDLL("ole32").IIDFromString(ctypes.c_wchar_p(metin), g)
    return ctypes.pointer(g)


THR_STEPS = [round(1.2 + 0.1 * i, 1) for i in range(14)]     # vuruş eşikleri 1.2 .. 2.5 (hassasiyet)
FOCUS = ("Tümü", "Bas", "Tiz")


def _sessiz():
    return {"level": 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0, "bands": [0.0] * BANDS}


class Cozumleyici:
    """Ses hesabı: art arda gelen parçalardan düzeyler, bantlar ve vuruşlar. Cihaz ve iş parçacığı bilmez; cihaz her açılışta yenisi kurulur."""

    def __init__(self, np, hiz):
        self.np, self.hiz = np, hiz
        freqs = np.fft.rfftfreq(WINDOW, 1 / hiz)
        edges = np.geomspace(40, 12000, BANDS + 1)
        self.band_idx = []
        for i in range(BANDS):
            a = int(np.searchsorted(freqs, edges[i]))
            b = max(int(np.searchsorted(freqs, edges[i + 1])), a + 1)
            self.band_idx.append((a, b))
        self.masks = {"bass": (freqs >= 30) & (freqs < 150), "mid": (freqs >= 150) & (freqs < 2000),
                      "treble": (freqs >= 2000) & (freqs < 10000)}
        sf = np.fft.rfftfreq(ONSET, 1 / hiz)
        self.smask, self.tmask = (sf >= 30) & (sf < 160), (sf >= 3000) & (sf < 12000)
        self.uzun = np.hanning(CANLI).astype(np.float32)
        self.window = np.hanning(WINDOW).astype(np.float32)
        self.swin = np.hanning(ONSET).astype(np.float32)
        self.ring = np.zeros(CANLI, dtype=np.float32)
        self.peaks = {"level": 1e-6, "bass": 1e-6, "mid": 1e-6, "treble": 1e-6}
        self.band_peak = np.full(BANDS, 1e-6)
        self.ehist = deque(maxlen=90)                # ~1 sn bas enerjisi geçmişi
        self.onset = {b: {"hist": deque(maxlen=90), "prev": 0.0, "last": 0.0} for b in ("bass", "treble")}
        self.prev_e, self.last_beat = 0.0, 0.0

    def _bant_db(self, izlenen):
        np = self.np
        spec = np.abs(np.fft.rfft(self.ring * self.uzun))
        orta, adim = np.array(izlenen, dtype=float), self.hiz / CANLI
        sinir = np.sqrt(orta[1:] * orta[:-1])
        kenar = np.concatenate(([orta[0] ** 2 / sinir[0]], sinir, [orta[-1] ** 2 / sinir[-1]])) / adim
        guc = [float((spec[a:max(b, a + 1)] ** 2).sum()) for a, b in zip(kenar[:-1].round().astype(int), kenar[1:].round().astype(int))]
        return [round(10 * math.log10(g * (4 / CANLI) ** 2 / 1.5 + 1e-9)) for g in guc]

    def isle(self, data, now, izlenen=()):
        """data: en çok BLOCK kare (tek ya da çok kanallı), now: geldiği an (sn), izlenen: bant ortaları (Hz).
        (durum, izlenen bantların dB'si, vuruş var mı, [(bant, yükseliş oranı)]) döndürür."""
        np = self.np
        if data.ndim > 1:
            data = data.mean(axis=1)
        data = np.asarray(data, dtype=np.float32)[:BLOCK]
        k = len(data)
        self.ring = np.roll(self.ring, -k)
        self.ring[-k:] = data
        spec = np.abs(np.fft.rfft(self.ring[-WINDOW:] * self.window))
        duzey = self._bant_db(izlenen) if izlenen else []
        raw = {"level": float(np.sqrt(np.mean(data ** 2)))}
        for name, m in self.masks.items():
            raw[name] = float(spec[m].mean())
        bands = np.array([spec[a:b].mean() for a, b in self.band_idx])
        if raw["level"] < 1e-4:          # sessizlik
            out = _sessiz()
        else:
            out = {}
            for name, v in raw.items():
                self.peaks[name] = max(self.peaks[name] * 0.997, v, 1e-6)
                out[name] = min(1.0, (v / self.peaks[name]) ** 0.8)
            self.band_peak = np.maximum(np.maximum(self.band_peak * 0.997, bands), 1e-6)
            out["bands"] = [float(x) for x in np.clip(bands / self.band_peak, 0, 1) ** 0.8]
        # vuruş: son ~21 ms'deki bas enerjisi, son 1 sn ortalamasının belirgin üstüne ani çıkarsa
        short = np.abs(np.fft.rfft(self.ring[-ONSET:] * self.swin))
        e = float((short[self.smask] ** 2).sum())
        avg = (sum(self.ehist) / len(self.ehist)) if self.ehist else e
        beat = (len(self.ehist) > 20 and raw["level"] > 1e-3 and e > 1.5 * avg and e > self.prev_e * 1.05
                and now - self.last_beat > 0.16)
        self.ehist.append(e)
        self.prev_e = e
        if beat:
            self.last_beat = now
        # bas ve tiz için ani yükselişin gücü (oran); her eşik kovasına ayrı sayılır
        events = []
        for band, en in (("bass", e), ("treble", float((short[self.tmask] ** 2).sum()))):
            o = self.onset[band]
            av = (sum(o["hist"]) / len(o["hist"])) if o["hist"] else en
            ratio = en / av if av > 1e-12 else 0.0
            if (len(o["hist"]) > 20 and raw["level"] > 1e-3 and ratio >= THR_STEPS[0]
                    and en > o["prev"] * 1.05 and now - o["last"] > 0.16):
                o["last"] = now
                events.append((band, ratio))
            o["hist"].append(en)
            o["prev"] = en
        return out, duzey, beat, events


class AudioAnalyzer:
    """Tek ve kalıcı bir iş parçacığında çalışır. Şarkı modu kapalıyken dinlemeyi bırakıp bekler."""

    def __init__(self):
        self.lock = threading.Lock()
        self.active = False
        self.started = False
        self.error = None
        self.state = _sessiz()
        self.updated = 0.0
        self.beat_time = -10.0
        self.beats = 0
        self.rebind = False
        self.izle, self.izlenen, self.duzey = 0.0, (), []      # canli(): bu ana kadar dinle, bant ortaları (Hz), son düzeyler (dB)
        self.wake = None          # motorun uyandırma olayı (threading.Event)
        # bas ve tiz vuruşları, her hassasiyet eşiği için ayrı sayılır (modlar kendi eşiğini seçer)
        self.ev = {b: {"count": [0] * len(THR_STEPS), "time": [-10.0] * len(THR_STEPS)} for b in ("bass", "treble")}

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
            s = dict(self.state) if now - self.updated < 0.4 else _sessiz()
            if default:
                bt, beats = self.beat_time, self.beats
            else:
                k = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
                band = self.ev["treble" if focus == "Tiz" else "bass"]
                bt, beats = band["time"][k], band["count"][k]
        bands = list(s["bands"])
        if focus == "Bas":
            s["level"] = s["bass"]
            bands = [bands[i // 2] for i in range(BANDS)]               # alçak yarı tüm şeride yayılır
        elif focus == "Tiz":
            s["level"] = s["treble"]
            bands = [bands[BANDS // 2 + i // 2] for i in range(BANDS)]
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
        while True:
            if not self._dinle():
                time.sleep(0.1)
                continue
            cap = None
            try:
                self.rebind = False                     # ses_cikis.py: varsayılan cihaz değişti, yeniden aç; açmadan önce: açılırken gelen değişiklik kaybolmasın
                cap = Yakala()
                coz = Cozumleyici(np, cap.rate)
                self.error = None
                while self._dinle() and not self.rebind:
                    data = cap.read(BLOCK)
                    if len(data) == 0:
                        continue
                    now = time.perf_counter()
                    out, duzey, beat, events = coz.isle(data, now, self.izlenen if now < self.izle else ())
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
