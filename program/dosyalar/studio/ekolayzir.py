"""Ekolayzır: ayar doğrulama (bant_temizle, eq_temizle), 10 bandın toplam eğrisi (egri_db), süzgeç (Suzgec), sesi işleyen
yardımcı süreç (yardimci) ve onun ana programdaki yöneticisi (tekil: EQ).

Ses yolu: uygulamalar -> "bos" çıkış (Windows varsayılanı, sesi duyulmaz) -> dinleme -> Suzgec -> Tampon -> "hedef" çıkış.
Ana süreç ayarı stdin'den, yardımcı durumunu stdout'tan satır satır JSON yollar. Hedefe ve varsayılana ses_cikis karar verir;
yardımcı varsayılana yalnızca biterken dokunur: hâlâ boş çıkıştaysa hedefe geri verir, ses kaybolmaz.

Bağlı olduğu modüller: kayit, ses; ayarlar, ses_cikis, ses_duzey ve sistem yalnızca fonksiyonların içinde alınır (ses_cikis bunu yükler)
numpy yalnızca fonksiyonların içinde alınır: modülü yüklemek ucuz kalır.
"""

import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time

from .kayit import gunluk, write_log
from .ses import com_init, patch_audio_libs

BANTLAR = (31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
DUZ = [0] * 10
HAZIR = {       # başlangıç değerleri (dB), kulakla düzeltilecek
    "Düz": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    "Bas": (6, 5, 4, 2, 0, 0, 0, 0, 0, 0),
    "Film": (4, 3, 1, 0, 1, 2, 2, 2, 1, 1),
    "Gece": (-6, -5, -3, -1, 1, 2, 2, 1, -1, -2),
    "Oyun": (-4, -3, -2, 0, 1, 3, 5, 5, 3, 1),
    "Vokal": (-3, -2, -1, 1, 3, 4, 3, 2, 0, -1),
}
HIZ, Q = 48000, 1.41
KATSAYI, FFT, IZGARA = 4096, 8192, 16384
BLOK = 480                  # 10 ms
SESSIZLIK = 30              # sn: bu kadar sessizlikten sonra hedefe çalmak durur (kulaklık uyuyabilsin)
BIRAK = .3                  # sn: sınırlayıcının kazancı bu sürede e katı toparlar
NABIZ = 1                   # sn: yardımcı bu aralıkla "yaşıyorum" der
NABIZ_EKSIK, ACILIS_EKSIK = 5, 20      # arka arkaya bu kadar nabız gelmezse (çalışırken, açılırken) takılmış sayılır
OLUM_ARASI = 60             # sn: yardımcı bu süre içinde ikinci kez ölürse yeniden denenmez
KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KOD = "import sys;sys.path.insert(0,sys.argv[1]);from studio.ekolayzir import yardimci;yardimci()"


# ----------------------------------------------------------------------------
# Ayar doğrulama (dosyadan ve köprüden gelen değerler)
# ----------------------------------------------------------------------------
def bant_temizle(v):
    """10 sonlu sayı -> -12..12 tam sayı listesi; değilse None."""
    if not isinstance(v, (list, tuple)) or len(v) != len(BANTLAR):
        return None
    # karşılaştırma NaN ve sonsuzu eler, dev tam sayıda taşmaz
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and -float("inf") < x < float("inf") for x in v):
        return None
    return [round(max(-12, min(12, x))) for x in v]


def eq_temizle(v):
    """Ayardaki `eq`: her zaman yeni ve tam sözlük; bozuk parça atılır."""
    v = v if isinstance(v, dict) else {}
    kimlik = lambda x: x if isinstance(x, str) and x else None
    cihaz = v.get("cihaz") if isinstance(v.get("cihaz"), dict) else {}
    from .ayarlar import tr_key
    benim, adlar = [], {tuple(tr_key(a)) for a in HAZIR}
    for k in v.get("benim") if isinstance(v.get("benim"), list) else []:
        if not isinstance(k, dict) or not isinstance(k.get("ad"), str):
            continue
        ad, bant = k["ad"].strip(), bant_temizle(k.get("bant"))
        if 1 <= len(ad) <= 30 and (anahtar := tuple(tr_key(ad))) not in adlar and bant is not None:     # büyük / küçük harf aynı ad
            adlar.add(anahtar)
            benim.append({"ad": ad, "bant": bant})
    return {"acik": v.get("acik") is True, "yukselt": v.get("yukselt") is True, "bos": kimlik(v.get("bos")), "hedef": kimlik(v.get("hedef")),
            "cihaz": {i: b for i, x in cihaz.items() if kimlik(i) and (b := bant_temizle(x)) is not None},
            "benim": benim}


# ----------------------------------------------------------------------------
# Süzgeç: RBJ peaking bantları tek bir en küçük fazlı FIR'da birleşir
# ----------------------------------------------------------------------------
def _yanit(bant, f):
    """Bantların f (Hz) noktalarındaki toplam karmaşık yanıtı."""
    import numpy as np
    z = np.exp(-2j * np.pi * np.asarray(f, float) / HIZ)
    h = np.ones_like(z)
    for f0, db in zip(BANTLAR, bant):
        a, w = 10 ** (db / 40), 2 * np.pi * f0 / HIZ
        alfa, c = np.sin(w) / (2 * Q), -2 * np.cos(w)
        h *= (1 + alfa * a + c * z + (1 - alfa * a) * z * z) / (1 + alfa / a + c * z + (1 - alfa / a) * z * z)
    return h


def egri_db(bant, f):
    import numpy as np
    return 20 * np.log10(np.abs(_yanit(bant, f)))


class Suzgec:
    """(n, 2) float32 blokları süzer (overlap-save); eklediği gecikme yok."""

    def __init__(self, bant, yukselt=False):
        import numpy as np
        self.gecmis = np.zeros((KATSAYI - 1, 2), "float32")
        self.zarf = 0.0                         # sınırlayıcı: son örneğin tepe zarfı
        self.ayarla(bant, yukselt)
        self.h = self.yeni

    def ayarla(self, bant, yukselt=False):
        import numpy as np
        h = _yanit(bant, np.fft.rfftfreq(IZGARA, 1 / HIZ))
        if not yukselt:
            h /= max(1.0, np.abs(h).max())      # ön kısma: eğrinin tepesi 0 dB'de kalır, yalnızca ton değişir
        self.yeni = np.fft.rfft(np.fft.irfft(h, IZGARA)[:KATSAYI], FFT)[:, None]      # tek atama: başka iş parçacığından güvenli

    def isle(self, blok):
        import numpy as np
        adim = FFT - KATSAYI + 1
        if len(blok) > adim:
            return np.concatenate([self.isle(blok[i:i + adim]) for i in range(0, len(blok), adim)])
        x = np.concatenate((self.gecmis, blok))
        self.gecmis = x[len(blok):]
        X = np.fft.rfft(x, FFT, axis=0)
        suz = lambda h: np.fft.irfft(X * h, FFT, axis=0)[KATSAYI - 1:len(x)]
        yeni = self.yeni
        y = suz(yeni)
        if yeni is not self.h:                  # ayar değişti: bir blokta eskiden yeniye geç, tık çıkmasın
            oran = np.linspace(0, 1, len(blok))[:, None]
            y = suz(self.h) * (1 - oran) + y * oran
            self.h = yeni
        return self._sinirla(y)

    def _sinirla(self, y):
        """İki kanala aynı kazanç, gecikme yok: tepe 1'i aşınca anında kısar, yavaş bırakır."""
        import numpy as np
        if not len(y):
            return y.astype("float32")
        # zarf[n] = max(tepe[n], zarf[n-1] * e^-adim); logaritmada eğim eklenince birikimli en büyük olur
        egim = np.arange(len(y) + 1) / (HIZ * BIRAK)
        log = np.log(np.maximum(np.concatenate(([self.zarf], np.abs(y).max(axis=1))), 1e-9))
        zarf = np.exp(np.maximum.accumulate(log + egim) - egim)[1:]
        self.zarf = float(zarf[-1])
        return (y / np.maximum(zarf, 1)[:, None]).astype("float32")


class Tampon:
    """Dinleme ile çalma arasındaki ses: bir iş parçacığı yazar, öteki okur. İki cihazın saat farkını, blokları en çok
    binde 2 uzatıp kısaltarak kapatır; bir örneklik fark birikene kadar ses olduğu gibi geçer."""

    def __init__(self, hedef=2 * BLOK):
        import numpy as np
        self.hedef, self.takilma = hedef, 0
        self._v = np.zeros((0, 2), "float32")
        self._artik = 0.0                       # henüz uygulanmamış örnek farkı
        self._akiyor, self._sessiz = False, True
        self._kilit = threading.Lock()

    @property
    def dolu(self):
        return len(self._v)

    def yaz(self, blok):
        import numpy as np
        n = len(blok)
        with self._kilit:
            self._sessiz = not blok.any()
            if self._sessiz:                    # sessizlikte tampon duyulmadan tam hedefe getirilir
                blok = np.zeros((max(0, self.hedef + n - self.dolu), 2), "float32")
            elif self._akiyor:                  # dolarken değil, çalarken ayarlanır
                self._artik += n * max(-.002, min(.002, (self.hedef - self.dolu) / self.hedef * .002))
                ek = int(self._artik)
                self._artik -= ek
                if ek:
                    yer = np.linspace(0, n - 1, n + ek)
                    blok = np.stack([np.interp(yer, np.arange(n), blok[:, k]) for k in (0, 1)], 1).astype("float32")
            v = np.concatenate((self._v, blok))
            self._v = v[-self.hedef:] if len(v) > 3 * self.hedef else v      # okuyan geride kaldı: gecikme birikmesin

    def oku(self, n):
        import numpy as np
        y = np.zeros((n, 2), "float32")
        with self._kilit:
            if not self._akiyor and self.dolu < max(self.hedef, n):          # başta ve takılınca önce hedefe kadar dolar
                return y
            self._akiyor = self.dolu >= n
            if not self._akiyor and not self._sessiz:
                self.takilma += 1
            y[:self.dolu] = self._v[:n]
            self._v = self._v[n:]
        return y


# ----------------------------------------------------------------------------
# Yardımcı süreç: sesi dinler, süzer, çalar
# ----------------------------------------------------------------------------
def _bul(cihazlar, kimlik):
    """soundcard cihazı. Kimlikler küçük harfle eşlenir; kütüphanenin kendi araması ada da bakar, yanlış cihazı verebilir."""
    for c in cihazlar:
        if c.id.lower() == kimlik:
            return c
    raise RuntimeError("Ses çıkışı bulunamadı")


class _Akis:
    """Dinleme ve çalma iş parçacıkları. Herhangi biri bozulursa neden `hata`da kalır, ikisi de durur."""

    def __init__(self, dinle_ac, cal_ac, bant, yukselt=False):
        self.tampon, self.suzgec, self.hata = Tampon(), Suzgec(bant, yukselt), None
        self.kazanc = 1.0                       # boş çıkışın Windows düzeyinin kıstığını geri ekler; denetim tek atamayla değiştirir
        self._acik, self._dur, self._son_ses = set(), threading.Event(), time.monotonic()
        self._ilerleme = {"dinle": self._son_ses, "cal": self._son_ses}
        self._isler = [threading.Thread(target=self._sar, args=a, daemon=True) for a in ((self._dinle, dinle_ac), (self._cal, cal_ac))]
        for i in self._isler:
            i.start()

    @property
    def hazir(self):
        return len(self._acik) == 2

    @property
    def canli(self):
        """İki iş parçacığı da son 1 sn'de ilerledi mi (ses çağrısında takılan ya da hiç yer açmayan cihaz: False)."""
        return time.monotonic() - min(self._ilerleme.values()) < 1

    def kapat(self, bekle=True):
        self._dur.set()
        for i in self._isler if bekle else ():
            i.join(2)

    def _sar(self, is_, ac):
        com_init()
        try:
            is_(ac)
        except Exception as e:
            self.hata = self.hata or e
            self._dur.set()

    def _dinle(self, ac):
        import numpy as np
        with ac() as r:
            self._acik.add("dinle")
            son, onceki = time.monotonic(), self.kazanc
            while not self._dur.is_set():
                self._ilerleme["dinle"] = time.monotonic()
                # hiçbir şey çalmıyorken paket gelmez. record() o zaman geçen süre kadar sıfır üretir (uykudan sonra saatlerce);
                # onun yerine paket yokken çağrılmaz, sessizliği 10 ms'de bir biz yazarız
                if r._capture_available_frames():
                    x, son, sesli = r.record(None), time.monotonic(), True
                elif time.monotonic() - son > .02:
                    x, son, sesli = np.zeros((BLOK, 2), "float32"), time.monotonic() - .01, False
                else:
                    time.sleep(.002)
                    continue
                g = self.kazanc
                x = x * (g if g == onceki else np.linspace(onceki, g, len(x), dtype="float32")[:, None])       # blok içinde geçiş: tık çıkmaz
                x = np.clip(np.nan_to_num(x), -1, 1)    # dev tepe (düzey sıçraması) zarfı saniyelerce kısık, tek NaN ise kalıcı bozuk bırakmasın
                onceki = g
                if sesli and np.abs(x).max(initial=0) > 1e-5:       # çarpımdan sonra: çok kısık düzeyde ses sessizlik sayılmasın
                    self._son_ses = son
                self.tampon.yaz(self.suzgec.isle(x))

    def _cal(self, ac):
        import cffi
        kopyala = cffi.FFI().memmove
        while not self._dur.is_set():
            self._ilerleme["cal"] = time.monotonic()
            if self._ilerleme["cal"] - self._son_ses > SESSIZLIK:
                time.sleep(.01)
                continue
            with ac() as o:
                ilk = True
                while not self._dur.is_set() and time.monotonic() - self._son_ses <= SESSIZLIK:
                    # kütüphanenin play()'i boş yeri kendisi yeniden sorar, arada büyürse yazılmamış bellek çalar: doğrudan yazılır
                    n = o._render_available_frames()
                    if not n:
                        time.sleep(.001)
                        continue
                    veri = bytes(n * 8) if ilk else self.tampon.oku(n).tobytes()      # ilk dolum sessizlik: tampon boşalmasın
                    kopyala(o._render_buffer(n)[0], veri, len(veri))
                    o._render_release(n)
                    self._ilerleme["cal"] = time.monotonic()
                    self._acik.add("cal")
                    ilk = False


def _akis_ac(bos, hedef, bant, yukselt):
    import soundcard as sc
    return _Akis(lambda: _bul(sc.all_microphones(include_loopback=True), bos).recorder(HIZ, channels=2, blocksize=BLOK),
                 lambda: _bul(sc.all_speakers(), hedef).player(HIZ, channels=2, blocksize=BLOK), bant, yukselt)


def _duzey_hazirla(bos, hedef, oku, yaz):
    """Boş çıkış hedefin düzeyini alır: ses birden yükselmez. Dönüş: _duzey_esitle'nin başlangıcı (boş çıkışın, hedefin düzeyi)."""
    h = oku(hedef)
    yaz(bos, *h)
    return oku(bos), h


def _duzey_esitle(bos, hedef, eski, oku, yaz, akis, kazanc):
    """Hangisi değiştiyse ötekine yazar (Windows'un ses tuşları boş çıkışı, kulaklığın tekerleği hedefi değiştirir).
    Yazılan taraf yeniden okunur: cihazın yuvarlaması yeni bir değişiklik sanılmasın. Boş çıkış değiştiyse akışın kazancı da;
    sıra, ses hiçbir anda olması gerekenden yüksek çıkmasın diye."""
    b, h = oku(bos), oku(hedef)
    if b != eski[0]:
        g = kazanc(bos)
        if g <= akis.kazanc:                    # boş çıkış yükseldi: önce kazanç düşer
            # shortcut: yoklama görene kadar (en çok 0.1 sn) eski kazanç yeni sese uygulanır, kırpılabilir (hedefin eski düzeyiyle sınırlı);
            # duyulursa IAudioEndpointVolumeCallback
            dustu = g < akis.kazanc             # eşitse (yalnız sessiz değişti) beklenecek yükseltilmiş ses yok
            akis.kazanc = g
            if dustu:
                time.sleep(.15)                 # kuyruktaki yükseltilmiş ses çalınsın: ölçülen yol ~80 ms + kablosuz kulaklığın kendi gecikmesi
            yaz(hedef, *b)
        else:
            yaz(hedef, *b)
            akis.kazanc = g
        h = oku(hedef)
    elif h != eski[1]:
        if h[0] - eski[1][0] > .1:              # yalnız büyük yükselişte kazanç önce bırakılır: her tekerlek adımında ses çukura düşmesin
            akis.kazanc = 1.0
            time.sleep(.02)
        yaz(bos, *h)
        b = oku(bos)
        akis.kazanc = kazanc(bos)
    return b, h


def _duzey_geri(ilk, yaz):
    """Boş çıkışa kullanıcının düzeyini ve sessizini geri yazar. ilk: (kimlik, (düzey, sessiz)) ya da None."""
    if ilk:
        try:
            yaz(ilk[0], *ilk[1])
        except OSError:                         # cihaz çıkarılmış
            pass


def _hata_metni(e):
    metin = str(e) or repr(e)
    cikti = any(k in metin for k in ("0x88890004", "-2004287484"))      # aynı hata: soundcard'ın ve ctypes'ın yazışı
    return "Ses cihazı çıkarıldı ya da ayarı değişti" if cikti else f"Ekolayzır çalışamadı: {metin}"


def _dongu(kuyruk, soyle, kilitle, akis_ac, oku, yaz, geri, kazanc):
    """Yardımcının denetimi. kuyruk: ana süreçten gelen ayarlar, None = kapan. Nasıl biterse bitsin varsayılan ve boş çıkışın
    ilk düzeyi geri verilir."""
    m, akis, cift, no, ilk = kuyruk.get(), None, None, None, None
    try:
        while m is not None:
            if m["no"] != no:                   # no: bos ya da hedef değişince artar
                no, cift = m["no"], (m["bos"], m["hedef"])
                bos, hedef = cift
                if akis:
                    akis.kapat()
                else:
                    kilitle()
                if not ilk or ilk[0] != bos:    # ilk yazmadan önce okunur; yalnız hedef değişince ilk değer kalır
                    _duzey_geri(ilk, yaz)
                    ilk = None
                    ilk = bos, oku(bos)
                duzey = _duzey_hazirla(bos, hedef, oku, yaz)
                ayar, hazir, takilma = (m["bant"], m["yukselt"]), False, 0
                g = kazanc(bos)
                akis = akis_ac(bos, hedef, *ayar)
                akis.kazanc = g
            elif (m["bant"], m["yukselt"]) != ayar:
                ayar = m["bant"], m["yukselt"]
                akis.suzgec.ayarla(*ayar)
            if akis.hata:
                raise akis.hata
            if akis.hazir and not hazir:
                hazir, nabiz = True, time.monotonic()
                soyle({"durum": "calisiyor", "hedef": hedef, "no": no})
            if hazir and akis.canli and time.monotonic() - nabiz >= NABIZ:
                nabiz = time.monotonic()
                soyle({"nabiz": 1})
            if akis.tampon.takilma != takilma:
                takilma = akis.tampon.takilma
                soyle({"takilma": takilma})
            duzey = _duzey_esitle(bos, hedef, duzey, oku, yaz, akis, kazanc)
            try:
                m = kuyruk.get(timeout=.1)
            except queue.Empty:
                pass
    except Exception as e:
        soyle({"hata": _hata_metni(e)})
    finally:
        if cift:
            try:
                geri(*cift)                     # önce: varsayılan boş çıkıştayken düzeyi değişmesin
            finally:
                if akis:
                    akis.kapat(False)           # yoksa eski kazanç geri yazılan düzeyi yükseltir; beklenmez: _son_care süreci bitirebilir
                _duzey_geri(ilk, yaz)


def _tek_yardimci():
    """Önceki yardımcı varsayılanı geri verip bitene kadar bekler. Mutex bırakılmaz: süreçle birlikte biter."""
    k = ctypes.WinDLL("kernel32")
    k.CreateMutexW.restype = ctypes.c_void_p
    h = k.CreateMutexW(None, False, "RGBStudioEkolayzir")
    if not h or k.WaitForSingleObject(ctypes.c_void_p(h), 5000) not in (0, 0x80):       # 0x80: önceki, bırakmadan bitmiş
        raise RuntimeError("Önceki ekolayzır kapanmadı")


def _geri(bos, hedef):
    from . import ses_cikis
    if ses_cikis.default_speaker_id() == bos:
        ses_cikis.set_default_speaker(hedef)


def _son_care(cift, geri, cik, sure=2):
    """stdin kapandı ama _dongu `sure` sn içinde bitmedi (bir ses çağrısında takıldı): varsayılanı buradan geri vermeyi dener,
    o da takılsa süreci bitirir. Ana süreç yoksa bunu yapacak başka kimse yok."""
    time.sleep(sure)

    def ver():
        com_init()
        geri(*cift)
    if cift:
        t = threading.Thread(target=ver, daemon=True)
        t.start()
        t.join(5)                               # ana süreç yaşıyorsa durdur zaten 3 sn'de bitirir
    cik(0)


def yardimci():
    """Yardımcı sürecin girişi. stdin kapanınca (ana süreç bitti ya da kapattı) ya da bir şey bozulunca biter."""
    kuyruk = queue.Queue()

    def dinle():
        cift = None
        try:
            for satir in girdi:
                m = json.loads(satir)
                cift = m["bos"], m["hedef"]
                kuyruk.put(m)
        finally:
            kuyruk.put(None)
            _son_care(cift, _geri, os._exit)

    def soyle(m):
        try:
            print(json.dumps(m), flush=True)
        except OSError:                         # ana süreç gitti: stdin de kapanır, geri verme sürsün
            pass

    try:
        # yüklenen DLL'ler (numpy) açılırken stdin'e bakar; dinle o sırada okuyorsa süreç sonsuza kadar takılır.
        # Boru bize özel bir kopyaya taşınır, stdin'in yerine boş aygıt konur
        girdi = open(os.dup(0), encoding="utf-8")
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
        ctypes.WinDLL("kernel32").SetStdHandle(-10, None)
        threading.Thread(target=dinle, daemon=True).start()
        patch_audio_libs()
        import soundcard                        # com_init'ten önce: COM bu iş parçacığında açıksa yüklenirken hata verir
        import warnings
        warnings.filterwarnings("ignore", category=soundcard.SoundcardRuntimeWarning)
        com_init()
        from . import ses_duzey, sistem
        ctypes.WinDLL("winmm").timeBeginPeriod(1)
        sistem.raise_priority()
        _dongu(kuyruk, soyle, _tek_yardimci, _akis_ac, ses_duzey.cihaz_duzeyi, ses_duzey.cihaz_ayarla, _geri,
               ses_duzey.cihaz_kazanci)
    except Exception as e:
        soyle({"hata": _hata_metni(e)})
    finally:
        os._exit(0)                             # ses kütüphanesinde takılmış bir iş parçacığı süreci açık tutmasın


# ----------------------------------------------------------------------------
# Yönetici (ana süreç)
# ----------------------------------------------------------------------------
class Ekolayzir:
    """Yardımcıyı başlatır, ayarı yollar, durumunu dinler. Çağıranı bekletmez (durdur hariç): yazma ve okuma ayrı iş parçacığında."""

    def __init__(self):
        self.hata, self.takilma = "", 0
        self.degisti = lambda: None             # durum değişince okuyan iş parçacığından, kilitsiz çağrılır
        self._kilit = threading.Lock()
        self._no, self._nabiz, self._haberde, self._takilan = 0, False, False, None
        self._surec = self._kuyruk = self._son = self._calisan = self._olum = None

    @property
    def pid(self):
        p = self._surec
        return p.pid if p else None

    def hazir(self, hedef):
        return self._calisan is not None and self._calisan == hedef

    def unut(self):
        """Kullanıcı yeniden açtı: eski hata ve ölüm sayılmasın."""
        with self._kilit:
            self.hata, self._olum = "", None

    def calistir(self, bos, hedef, bant, yukselt=False):
        """Gerekirse yardımcıyı başlatır, değişen ayarı yollar. `hata` doluyken bir şey yapmaz (unut ile silinir)."""
        bant = list(bant)
        with self._kilit:
            yeni_yol = not self._surec or (bos, hedef) != (self._son["bos"], self._son["hedef"])
            if self.hata or not yeni_yol and (bant, yukselt) == (self._son["bant"], self._son["yukselt"]):
                return
            if self._surec or self._ac():
                if yeni_yol:                    # numara yalnızca yol değişince artar: ayar değişse de beklenen onay geçerli
                    self._no, self._calisan = self._no + 1, None
                self._son = {"bos": bos, "hedef": hedef, "bant": bant, "yukselt": yukselt, "no": self._no}
                self._kuyruk.put(self._son)
                return
        write_log(self.hata, "ekolayzır")

    def _ac(self):
        try:
            p = self._baslat()
        except OSError as e:
            self.hata = f"Ekolayzır başlatılamadı: {e}"
            return False
        self._surec, self._kuyruk, self.takilma, self._nabiz = p, queue.Queue(), 0, False
        for is_, girdi in ((self._yaz, (p, self._kuyruk)), (self._oku, (p, self._kuyruk)), (self._bekci, (p,))):
            threading.Thread(target=is_, args=girdi, daemon=True, name="ekolayzır").start()
        return True

    def durdur(self, sure=3.0):
        """Yardımcıyı kapatır; varsayılanı geri vermesi için en çok `sure` sn bekler."""
        with self._kilit:
            p, self._surec, self._calisan = self._surec, None, None
            if not p:
                return
            self._kuyruk.put(None)
        try:
            p.wait(sure)
        except subprocess.TimeoutExpired:
            p.kill()

    def _baslat(self):
        from . import sistem
        return subprocess.Popen([sistem.app_launcher(), "-B", "-c", KOD, KLASOR], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                encoding="utf-8", creationflags=sistem.NO_WINDOW)

    def _yaz(self, p, kuyruk):
        try:
            while (m := kuyruk.get()) is not None:
                p.stdin.write(json.dumps(m) + "\n")
                p.stdin.flush()
        except OSError:                         # öldü: _oku görür
            pass
        try:
            p.stdin.close()
        except OSError:
            pass

    def _oku(self, p, kuyruk):
        com_init()                              # degisti ses cihazlarına bakar
        neden = ""
        basla, toplam, son = None, 0, 0         # çalışma günlüğü: ilk çalmadan beri takılma; yardımcı her yeni yolda sıfırdan sayar
        for satir in p.stdout:
            try:
                m = json.loads(satir)
            except ValueError:
                continue
            neden = neden or m.get("hata", "")  # ilki asıl neden; sonraki, geri verirken çıkan hatadır
            if "durum" in m:
                basla, son = basla or time.monotonic(), 0
            if "takilma" in m:
                toplam, son = toplam + m["takilma"] - son, m["takilma"]
            with self._kilit:
                if p is not self._surec:
                    continue
                self._nabiz = True
                self.takilma = m.get("takilma", self.takilma)
                calisiyor = "durum" in m and m["no"] == self._no        # eski yolun geç gelen onayı sayılmaz
                if calisiyor:
                    self._calisan = m["hedef"]
            if calisiyor:
                self._haber()
        kuyruk.put(None)
        with self._kilit:
            olum = p is self._surec             # değilse durdur ile kapandı: ölüm sayılmaz
            if olum:
                self._surec = self._calisan = None
                neden = neden or "Ses işleyen süreç " + ("yanıt vermiyor" if p is self._takilan else "beklenmedik şekilde kapandı")
                simdi = time.monotonic()
                if self._olum is not None and simdi - self._olum < OLUM_ARASI:
                    self.hata = neden
                self._olum = simdi
        if olum:
            self._haber()                       # önce ses geri gelsin, sonra günlükler (yavaş disk sessizliği uzatmasın)
        if basla is not None:
            dk, sn = divmod(int(time.monotonic() - basla), 60)
            gunluk(f"ekolayzır: {dk} dk {sn} sn çaldı, {toplam} takılma")
        if olum:
            write_log(neden, "ekolayzır")

    def _bekci(self, p):
        """Nabzı kesilen yardımcıyı bitirir; gerisini _oku ölüm olarak yürütür. Saat değil nabız arası sayılır: bilgisayar uyuyunca
        bekleme de durur, uyanınca en çok bir nabız eksik görünür."""
        eksik = 0
        while True:
            try:
                return p.wait(NABIZ)
            except subprocess.TimeoutExpired:
                pass
            with self._kilit:
                if p is not self._surec:        # durdur kendisi bitirir
                    return
                # degisti sürerken gelen nabızlar boruda bekler, okunmaz: eksik sayılmaz
                eksik, self._nabiz = 0 if self._nabiz or self._haberde else eksik + 1, False
                if eksik < (NABIZ_EKSIK if self._calisan else ACILIS_EKSIK):
                    continue
                self._takilan = p
            return p.kill()

    def _haber(self):
        self._haberde = True
        try:
            self.degisti()
        except Exception as e:                  # okuyan iş parçacığı ölürse yardımcının bittiği görülmez
            write_log(repr(e), "ekolayzır")
        finally:
            self._haberde = False


EQ = Ekolayzir()
