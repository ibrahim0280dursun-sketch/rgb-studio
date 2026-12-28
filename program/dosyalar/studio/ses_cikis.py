"""Ses çıkışı önceliği: Windows'un varsayılan ses çıkışını, kullanıcının sıraladığı listede kullanılabilir olan
ilk cihaza alır (SteelSeries GG kapalıyken onun yaptığı otomatik geçiş). Kablosuz kulaklığın açık / kapalı olduğu
USB alıcısından anlaşılır: alıcı dinlenir, dakikada bir (otomatik geçişte Nova 3P'ye 3 sn'de bir) durum sorgusu yazılır; pil de o cevaptadır. Otomatik geçişte aynı aygıtın mikrofonu da
varsayılan ses girişi olur, ses o aygıttan ayrılınca önceki giriş döner. Tekil nesne: OUTPUTS.

Bağlı olduğu modüller: dpi, kayit, ozellikler, ses
"""

import ctypes
import sys
import threading
import time

from . import ozellikler
from .dpi import hid_path
from .ses import AUDIO, com_init
from .kayit import write_log

# Açık / kapalı bilgisi alıcısından okunan kulaklıklar: {Windows ses cihazı adında geçen parça: (USB kimliği, sürekli sorulsun mu)}.
# Nova 3P'nin açılıp kapanınca kendiliğinden haber verdiği doğrulanmadı (sorgusu HeadsetControl'den), o yüzden sorulur.
# Diğer cihazlar Windows'un "etkin" bilgisine göre değerlendirilir.
HEADSETS = {"Arctis Nova 4": ("vid_1038&pid_12f2", False), "Arctis Nova 3P": ("vid_1038&pid_2269", True)}
HEADSET_HID = "&mi_05"                             # USB alıcının durum kanalı
HEADSET_ON, HEADSET_OFF = b"\xb9\x03", b"\xb9\x02"   # rapor[1:3]: kulaklık bağlandı / koptu
HEADSET_REPORT = 65
HEADSET_ASK_HID = "&mi_03"                         # durum sorgusu kanalı
HEADSET_ASK = b"\x00\xb0"                          # cevap rapor[1:3]: b0 03 açık / b0 02 kapalı (denenerek bulundu)
# Aynı cevapta pil: {kulaklık: (pilin yeri, %'ye çeviren kat)}; sonraki bayt 1 ise şarjda. Nova 4 pili 0-4 kademe verir
# (cngksy/wireless-battery, loteran/Arctis-Sound-Manager), Nova 3P doğrudan % (HeadsetControl).
HEADSET_PIL = {"Arctis Nova 4": (3, 25), "Arctis Nova 3P": (4, 1)}
PIL_ARA = 60                                       # sn; pil bu arayla sorulur
PIL_ESKI = 150                                     # sn; bundan eski değer gösterilmez (alıcı cevap vermiyor)
PIL_ESIK = (0, 10, 25, 50)                         # ayar `pil_uyari`nin seçenekleri, %; 0: uyarı kapalı
PIL_PAY = 5                                        # pil eşiğin bu kadar üstüne çıkınca uyarı yeniden kurulur (sınırda gidip gelen değer tekrarlatmasın)


def otomatik(s):
    return bool(s.get("audio_auto")) and ozellikler.acik(s, "ses")


def headset_name(name):
    """Ses cihazının adındaki tanınan kulaklık (HEADSETS anahtarı); değilse None."""
    return next((h for h in HEADSETS if h in name), None)


def yeni_yer(order, dev, name):
    """İlk kez görülen cihazı sıraya koyar: tanınan kulaklık en üste (açılınca ses ona geçsin), öteki sona."""
    order.insert(0 if headset_name(name) else len(order), dev)


def pick_speaker(order, hidden, active, off=()):
    """Öncelik sırasında kullanılabilir ilk cihaz: gizli değil, Windows'ta etkin, kapalı kulaklık (off) değil. Yoksa None."""
    for i in order:
        if i in active and i not in hidden and i not in off:
            return i
    return None


def pil_coz(head, rapor):
    """Durum sorgusunun cevabındaki pil: (%, şarjda mı). Kulaklık kapalıysa (alıcı son değeri vermeyi sürdürür) ya da değer anlamsızsa None."""
    yer, kat = HEADSET_PIL[head]
    if rapor[1] != HEADSET_ASK[1] or rapor[2] == 2 or rapor[yer] * kat > 100:
        return None
    return rapor[yer] * kat, rapor[yer + 1] == 1


def headset_path(head, kanal=HEADSET_HID):
    """Kulaklığın alıcısının HID yolu (Raw Input cihaz listesinden); takılı değilse None."""
    return hid_path(HEADSETS[head][0] + kanal)


def _com_create(clsid, iid):
    ole = ctypes.OleDLL("ole32")        # OleDLL / HRESULT: hata kodu OSError olarak fırlar
    c, i, p = (ctypes.c_byte * 16)(), (ctypes.c_byte * 16)(), ctypes.c_void_p()
    ole.CLSIDFromString(ctypes.c_wchar_p(clsid), c)
    ole.IIDFromString(ctypes.c_wchar_p(iid), i)
    ole.CoCreateInstance(c, None, 23, i, ctypes.byref(p))     # CLSCTX_ALL
    return p


def _com_call(p, index, *args):
    """COM nesnesinin sanal tablosundaki index'inci yöntemi çağırır (2 = Release)."""
    vt = ctypes.cast(p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *[type(a) for a in args])(vt[index])(p, *args)


def _varsayilan_yap(dev_id):
    """Ses çıkışını / girişini Windows'un varsayılanı yapar. Resmî API yok: Ses panelinin de kullandığı IPolicyConfig."""
    p = _com_create("{870af99c-171d-4f9e-af0d-e63df40c2bc9}", "{f8679f50-850a-41cf-9c72-430f290290c8}")
    try:
        for role in (0, 1, 2):          # oyun/sistem, müzik, iletişim (Discord vb.)
            _com_call(p, 13, ctypes.c_wchar_p(dev_id), ctypes.c_int(role))   # SetDefaultEndpoint
    finally:
        _com_call(p, 2)


def set_default_speaker(dev_id):
    _varsayilan_yap(dev_id)


def set_default_mic(dev_id):
    _varsayilan_yap(dev_id)


def _varsayilan(akis):
    """Şu anki varsayılan cihazın kimliği (küçük harf); akis: 0 ses çıkışı, 1 ses girişi. Hiç yoksa ''."""
    enum = _com_create("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    dev, text = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        _com_call(enum, 4, ctypes.c_int(akis), ctypes.c_int(0), ctypes.pointer(dev))   # GetDefaultAudioEndpoint
        try:
            _com_call(dev, 5, ctypes.pointer(text))                                 # IMMDevice.GetId
            return ctypes.wstring_at(text.value).lower()
        finally:
            ctypes.windll.ole32.CoTaskMemFree(text)
            _com_call(dev, 2)
    except OSError:
        return ""
    finally:
        _com_call(enum, 2)


def default_speaker_id():
    return _varsayilan(0)


def default_mic_id():
    return _varsayilan(1)


SES_KAYDI = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio"
AKIS = (("{0.0.0.00000000}.", "Render"), ("{0.0.1.00000000}.", "Capture"))      # kimliğin başı, kayıt defterindeki klasör


def _etkinler(akis):
    """Windows'ta etkin ses çıkışları (0) / girişleri (1): {kimlik (küçük harf): ad}. Kayıt defterinden okunur."""
    import winreg
    bas, klasor = AKIS[akis]
    out = {}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, SES_KAYDI + "\\" + klasor) as root:
        for k in range(winreg.QueryInfoKey(root)[0]):
            guid = winreg.EnumKey(root, k)
            try:
                with winreg.OpenKey(root, guid) as dev, winreg.OpenKey(dev, "Properties") as props:
                    if winreg.QueryValueEx(dev, "DeviceState")[0] != 1:       # 1 = etkin
                        continue
                    part = []
                    for key in ("{a45c254e-df1c-4efd-8020-67d146a850e0},2",    # tür (Hoparlör, Kulaklıklar)
                                "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"):   # aygıt (2- Arctis Nova 4)
                        try:
                            part.append(str(winreg.QueryValueEx(props, key)[0]))
                        except OSError:
                            pass
                    name = f"{part[0]} ({part[1]})" if len(part) == 2 else (part[0] if part else guid)
                    out[(bas + guid).lower()] = name
            except OSError:
                continue
    return out


def list_speakers():
    return _etkinler(0)


def list_mics():
    return _etkinler(1)


def _aygit(akis, dev_id):
    """Ses cihazının ait olduğu aygıt (Windows'un kapsayıcı kimliği): kulaklığın çıkışı ile mikrofonunda aynıdır, aynı modelden iki
    kulaklıkta ayrıdır. Anakartın ve sanal ses kartlarının ortak kimliği sayılmaz; bilinmiyorsa None."""
    import winreg
    bas, klasor = AKIS[akis]
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{SES_KAYDI}\{klasor}\{dev_id[len(bas):]}\Properties") as k:
            kimlik = bytes(winreg.QueryValueEx(k, "{8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c},2")[0])[-16:]
    except OSError:
        return None
    return None if kimlik == bytes(8) + b"\xff" * 8 else kimlik


def sanal(dev_id):
    """Yazılımla kurulmuş ses çıkışı mı (Voicemeeter, SteelSeries Sonar). Sesini gerçek bir çıkışa verir: ona kopyalanan ses döngüye girer."""
    import winreg
    bas, klasor = AKIS[0]
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{SES_KAYDI}\{klasor}\{dev_id[len(bas):]}\Properties") as k:
            return winreg.QueryValueEx(k, "{a45c254e-df1c-4efd-8020-67d146a850e0},24")[0] == "ROOT"
    except OSError:
        return False


def mic_of(speaker, mics):
    """Ses çıkışıyla aynı aygıttaki mikrofon; yoksa None."""
    aygit = _aygit(0, speaker)
    return next((m for m in mics if _aygit(1, m) == aygit), None) if aygit else None


class OutputSwitch:
    """Kalıcı iş parçacıkları: 'ses çıkışı' cihazları izleyip geçişi yapar, her kulaklığınki onun alıcısını dinler."""

    def __init__(self):
        self.kick = threading.Event()
        self.heads = {}           # {kulaklık: açık mı}; yoksa durumu bilinmiyor (alıcı yok, ayar kapalı ya da sorguya cevap gelmedi)
        self.pil = {}             # {kulaklık: (%, şarjda mı, okunduğu an)}; okuyan: piller()
        self.mic_ayar = None      # `audio_mic`in son adımdaki hâli
        self.view = None          # arayüz için son durum {"active", "cur", "off": kapalı kulaklıklar, "pil": piller()}
        self.avail = None
        self.get_s = self.on_change = None
        self.kaydet = self.pil_az = lambda: None
        self.started = False
        self.error = None

    def start(self, get_s, on_change, kaydet, pil_az):
        """get_s: güncel ayar sözlüğünü veren fonksiyon (yalnızca `audio_mic_once` ve `pil_uyarildi` yazılır, ardından kaydet çağrılır).
        on_change: durum değişince, pil_az: pil seçilen düzeye inince çağrılır."""
        self.get_s, self.on_change, self.kaydet, self.pil_az = get_s, on_change, kaydet, pil_az
        if sys.platform == "win32" and not self.started:
            self.started = True
            threading.Thread(target=self._watch, daemon=True, name="ses çıkışı").start()
            for head in HEADSETS:
                threading.Thread(target=self._listen, args=(head,), daemon=True, name=f"kulaklık {head}").start()

    def refresh(self):
        """Sıra / gizleme / ayar değişti: listeyi hemen yeniden değerlendir."""
        self.kick.set()

    def piller(self):
        """Alıcısı takılı kulaklıklar: [{"ad", "yuzde", "sarj", "yazi"}]. Kapalıyken ya da değer eskiyse yuzde None."""
        out = []
        for head, on in list(self.heads.items()):
            yuzde, sarj, an = self.pil.get(head, (None, False, 0))
            if not on or time.monotonic() - an > PIL_ESKI:
                yuzde, sarj = None, False
            yazi = ("Okunuyor…" if on else "Kapalı") if yuzde is None else (f"%{yuzde}" if yuzde else "Bitiyor") + (", şarjda" if sarj else "")
            out.append({"ad": head, "yuzde": yuzde, "sarj": sarj, "yazi": yazi})
        return out

    def pil_yazi(self, name):
        """Ses cihazının pil yazısı; kulaklık değilse ya da pili bilinmiyorsa ''."""
        return next((p["yazi"] for p in self.piller() if p["yuzde"] is not None and p["ad"] == headset_name(name)), "")

    def _pil_uyar(self, s, piller):
        """Pil seçilen düzeye inince bir kez uyarır; şarja takılınca ya da düzeyin üstüne çıkınca yeniden kurulur. Uyarılanlar ayarda
        durur (`pil_uyarildi`): kulaklığı ya da programı kapatıp açmak aynı düşüşte uyarıyı tekrarlatmaz."""
        esik, eski = s.get("pil_uyari"), s.get("pil_uyarildi") or []
        if not esik or not ozellikler.acik(s, "ses"):
            return
        yeni = [h for h in eski if not any(p["ad"] == h and p["yuzde"] is not None and (p["sarj"] or p["yuzde"] > esik + PIL_PAY) for p in piller)]
        az = [p["ad"] for p in piller if p["yuzde"] is not None and not p["sarj"] and p["yuzde"] <= esik and p["ad"] not in yeni]
        if yeni + az != eski:
            s["pil_uyarildi"] = yeni + az
            self.kaydet()
        if az:
            self.pil_az()

    def step(self, forced=False):
        s = self.get_s()
        active, cur = list_speakers(), default_speaker_id()
        onceki = self.view["cur"] if self.view else cur
        heads = dict(self.heads)
        # durumu bilinmeyen kulaklık: ses şu an ondaysa açık say, değilse kapalı
        off = {i for i, n in active.items() if (h := headset_name(n)) and not heads.get(h, i == cur)}
        avail = (tuple(sorted(active)), heads)
        # yalnızca kullanılabilir cihazlar değişince geç: kullanıcının Windows'tan elle seçtiği cihaza dokunma
        degisti = forced or avail != self.avail
        if degisti and otomatik(s):
            order = list(s.get("audio_order") or [])
            for i in [i for i in active if i not in order]:
                yeni_yer(order, i, active[i])
            target = pick_speaker(order, s.get("audio_hidden") or [], active, off)
            if target and target != cur:
                set_default_speaker(target)
                cur = target
                AUDIO.rebind = True             # şarkı modu yeni cihazı dinlesin
        self.avail = avail
        view = {"active": active, "cur": cur, "off": off, "pil": self.piller()}
        if view != self.view:
            self.view = view
            self.on_change()
        self._pil_uyar(s, view["pil"])
        self._mikrofon(s, cur, degisti, degisti and cur != onceki)

    def _mikrofon(self, s, cur, degisti, gecti):
        """Ses otomatik geçişle mikrofonlu bir aygıta geçtiyse (gecti) girişi de ona alır, ayrılınca önceki girişe döner.
        Önceki giriş ayarda durur (`audio_mic_once`): program kulaklık açıkken yeniden başlayabilir.
        `audio_mic` kulaklık kullanılırken değişirse hemen uygulanır: mikrofon bazen takılı olmaz.
        shortcut: mikrofonu çıkışından saniyeler sonra görünen aygıtta (bazı Bluetooth) giriş değişmez; gerekirse birkaç adım beklet."""
        kayit, istenir = s.get("audio_mic_once"), bool(s.get("audio_mic", True))
        acik = otomatik(s) and istenir
        if istenir and self.mic_ayar is False:
            degisti = gecti = True
        self.mic_ayar = istenir
        if not kayit and not (acik and gecti):
            return
        simdi, mics, yeni = default_mic_id(), list_mics(), kayit      # bu sırayla: arada çıkarılan mikrofon elle değişmiş sanılmasın
        if kayit and not istenir and simdi == kayit["mic"] and kayit["once"] in mics:
            set_default_mic(kayit["once"])      # "Ses girişi de değişsin" kapatıldı: önceki mikrofona dön
        if kayit and (not acik or kayit["mic"] in mics and simdi != kayit["mic"]):
            yeni = None                         # ayar kapandı ya da giriş arada elle değiştirildi: dokunma
        if acik and degisti:
            mic = mic_of(cur, mics)
            if gecti and mic:
                if mic != simdi:
                    set_default_mic(mic)
                    yeni = yeni or {"once": simdi}
                yeni = yeni and {**yeni, "mic": mic}
            elif yeni and mic != yeni["mic"]:
                if yeni["once"] in mics:
                    set_default_mic(yeni["once"])
                yeni = None
        if yeni != kayit:
            s["audio_mic_once"] = yeni
            self.kaydet()

    def _watch(self):
        com_init()
        while True:
            forced = self.kick.wait(3)          # Windows'a takılan / çıkarılan cihazlar için 3 sn'de bir bak
            self.kick.clear()
            try:
                self.step(forced)
                self.error = None
            except Exception as e:
                if repr(e) != self.error:       # aynı hatayı 3 sn'de bir yazma
                    self.error = repr(e)
                    write_log(f"Ses çıkışı değiştirilemedi: {e!r}", "ses çıkışı")

    def _ask_loop(self, k32, head):
        """Alıcı takılı kaldıkça PIL_ARA'da bir sorar; kulaklık yeni açıldıysa ve otomatik geçişte açılışı kendi bildirmeyene 3 sn'de bir.
        Ayrı iş parçacığında çalışır: alıcı cevap vermezse okuma sonsuza kadar bekler, dinleyiciyi tutmasın."""
        while self._ask(k32, head):
            sordu = time.monotonic()
            while True:
                time.sleep(3)
                s = self.get_s()
                if ozellikler.acik(s, "ses") and (time.monotonic() - sordu >= PIL_ARA or self.heads.get(head) and head not in self.pil
                                                  or HEADSETS[head][1] and otomatik(s)):
                    break

    def _ask(self, k32, head):
        """Kulaklık açık mı, pili kaç: alıcıya bir durum sorgusu yazar (ayar değiştirmez), cevabı okur. Alıcıya ulaşılamadıysa False."""
        path = headset_path(head, HEADSET_ASK_HID)
        h = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0, None) if path else None
        if h in (None, ctypes.c_void_p(-1).value):
            return False
        out, buf = ctypes.create_string_buffer(HEADSET_ASK, HEADSET_REPORT), ctypes.create_string_buffer(HEADSET_REPORT)
        got = ctypes.c_uint()
        ok = k32.WriteFile(h, out, HEADSET_REPORT, ctypes.byref(got), None)
        if ok:
            for _ in range(5):                         # araya giren başka raporları atla
                if not (ok := k32.ReadFile(h, buf, HEADSET_REPORT, ctypes.byref(got), None)):
                    break
                if buf.raw[1] == HEADSET_ASK[1]:
                    # tek sorguda, bu arada açma / kapama olayı geldiyse o geçerli
                    if head not in self.heads or HEADSETS[head][1]:
                        self._durum(head, buf.raw[2] != 2)
                    pil = pil_coz(head, buf.raw)
                    if pil:
                        self.pil[head] = (*pil, time.monotonic())
                    else:
                        self.pil.pop(head, None)
                    break
        k32.CloseHandle(h)
        return bool(ok)

    def _durum(self, head, on):
        if not on:
            self.pil.pop(head, None)               # açılınca eski değer görünmesin
        if self.heads.get(head) != on:
            self.heads[head] = on
            self.kick.set()

    def _listen(self, head):
        k32 = ctypes.WinDLL("kernel32")
        k32.CreateFileW.restype = ctypes.c_void_p
        k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
                                    ctypes.c_uint, ctypes.c_void_p]
        k32.ReadFile.argtypes = k32.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
                                                          ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p]
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        buf, got = ctypes.create_string_buffer(HEADSET_REPORT), ctypes.c_uint()
        while True:
            if not ozellikler.acik(self.get_s(), "ses"):     # özellik kapalıyken alıcıya hiç dokunma
                time.sleep(2)
                continue
            path = headset_path(head)
            # yalnızca okuma + paylaşımlı: GG ya da başka program aynı anda açabilir
            h = k32.CreateFileW(path, 0x80000000, 3, None, 3, 0, None) if path else None
            if h in (None, ctypes.c_void_p(-1).value):
                time.sleep(10)                         # alıcı takılı değil: ara sıra yeniden bak
                continue
            threading.Thread(target=self._ask_loop, args=(k32, head), daemon=True, name=f"kulaklık sorgusu {head}").start()
            while k32.ReadFile(h, buf, HEADSET_REPORT, ctypes.byref(got), None):
                ev = buf.raw[1:3]
                if ev in (HEADSET_ON, HEADSET_OFF):
                    self._durum(head, ev == HEADSET_ON)
            k32.CloseHandle(h)
            self.heads.pop(head, None)                 # alıcı çıkarıldı
            self.pil.pop(head, None)
            time.sleep(10)


OUTPUTS = OutputSwitch()


# ---- aynı anda birden fazla çıkış (coklu_cikis.py): varsayılan çıkış + ayar `audio_ek` ----
def ek_cikislar(s, view):
    """Varsayılan çıkışla birlikte şu an çalması gerekenler: bağlı, gizli değil. Ayardaki öteki kayıtlar cihaz dönünce sürer."""
    if not ozellikler.acik(s, "ses"):
        return []
    gizli = s.get("audio_hidden") or []
    return [d for d in s.get("audio_ek") or [] if d in view["active"] and d not in gizli and d != view["cur"]]


def audio_birlikte(s, dev, ac, view):
    """Çıkışı çalanlara ekler ya da çıkarır. Varsayılan çıkış çıkarılırsa yerine geçecek olan döner, yoksa None."""
    ek = [d for d in s.get("audio_ek") or [] if d != dev]
    if dev != view["cur"]:
        if ac and dev not in view["active"]:
            raise ValueError("Bu ses çıkışı artık bağlı değil")
        if ac and sanal(dev):
            raise ValueError("Sanal ses çıkışı ötekilerle birlikte çalamaz: ses döngüye girer")
        s["audio_ek"] = ek + [dev] if ac else ek
        return None
    if ac:
        return None
    yeni = next(iter(ek_cikislar({**s, "audio_ek": ek}, view)), None)
    if not yeni:
        raise ValueError("En az bir ses çıkışı açık kalmalı")
    s["audio_ek"] = [d for d in ek if d != yeni]
    return yeni


# ---- arayüz için (kopru) ----
def audio_rows(s, view):
    """Ses sayfasının satırları. view = OUTPUTS.view (None: henüz okunmadı). Yeni görülen cihazları sıraya (`yeni_yer`),
    adlarını (cihaz çıkarılınca da gösterebilmek için) s'e yazar.
    Dönüş: {"shown": [{"id", "name", "state", "active", "birlikte", "eklenir"}], "hidden": [{"id", "name"}]};
    birlikte: ses ondan çıkıyor; eklenir: çalanlara eklenebilir ya da çıkarılabilir;
    state: "current" (şu an kullanılan) / "together" (onunla birlikte çalan) / "missing" (bağlı değil) / "off" (kulaklık kapalı) / "ready"."""
    if view is None:
        return None
    active = view["active"]
    names, order = {**(s.get("audio_names") or {}), **active}, list(s.get("audio_order") or [])
    hidden, ek = list(s.get("audio_hidden") or []), list(s.get("audio_ek") or [])
    # Windows aynı cihaza bazen yeni kimlik verir (başka USB girişi, sürücü güncellemesi): bağlı olmayan eski kayıt listede
    # ikinci kez görünmesin; sırası ve gizliliği yeni kimliğe geçer (13.20)
    for dev in [i for i in active if i not in order]:
        old = next((i for i in order if i not in active and names.get(i) == active[dev]), None)
        if old is None:
            yeni_yer(order, dev, active[dev])
        else:
            order[order.index(old)] = dev
            hidden, ek = ([dev if i == old else i for i in l] for l in (hidden, ek))
    drop = {i for i in names if i not in active and names[i] in active.values()}
    eq = s.get("eq") or {}
    for k in ("guc", "cihaz"):                      # ekolayzır ayarı da
        if not (tasinan := {i: b for i, b in eq.get(k, {}).items() if i in drop}):
            continue
        kalan = {i: b for i, b in eq[k].items() if i not in drop}
        eq[k] = {**{next(i for i in active if active[i] == names[old]): b for old, b in tasinan.items()}, **kalan}
    names = {i: n for i, n in names.items() if i not in drop}
    order, hidden = [i for i in order if i not in drop], [i for i in hidden if i not in drop]
    s["audio_names"], s["audio_order"], s["audio_hidden"], s["audio_ek"] = names, order, hidden, ek
    calan = ek_cikislar(s, view)

    def state(dev):
        if dev == view["cur"]:
            return "current"
        if dev not in active:
            return "missing"
        if dev in calan:
            return "together"
        return "off" if dev in view["off"] else "ready"
    return {"shown": [{"id": d, "name": names.get(d, d), "state": state(d), "active": d in active,
                       "birlikte": d == view["cur"] or d in calan, "eklenir": d in active and (d == view["cur"] or not sanal(d))}
                      for d in order if d not in hidden],
            "hidden": [{"id": d, "name": names[d]} for d in hidden if d in names]}


def audio_forget(s, active):
    """Yenile: Windows'un artık etkin görmediği çıkışları görünen ve gizlenen listeden siler. Cihaz yeniden takılırsa yeni gibi eklenir."""
    if not active:                    # ses hizmeti yeniden başlıyor olabilir: bütün sıra silinmesin
        return
    for k in ("audio_order", "audio_hidden", "audio_ek"):
        s[k] = [i for i in s.get(k) or [] if i in active]
    eq = s.get("eq") or {}
    eq = {*eq.get("cihaz", {}), *eq.get("guc", {})}       # adı kalsın: aynı cihaz yeni kimlikle gelirse ekolayzır ayarı ona geçer
    s["audio_names"] = {i: n for i, n in (s.get("audio_names") or {}).items() if i in active or i in eq}


def audio_move(s, dev, step):
    """Cihazı görünen listede bir yukarı (-1) / aşağı (+1) taşır. Taşındıysa True."""
    order = list(s.get("audio_order") or [])
    hidden = s.get("audio_hidden") or []
    shown = [i for i in order if i not in hidden]
    k = shown.index(dev) + step
    if not 0 <= k < len(shown):
        return False
    a, b = order.index(dev), order.index(shown[k])
    order[a], order[b] = order[b], order[a]
    s["audio_order"] = order
    OUTPUTS.refresh()
    return True


def audio_hide(s, dev, hide):
    hidden = [i for i in (s.get("audio_hidden") or []) if i != dev]
    s["audio_hidden"] = hidden + [dev] if hide else hidden
    OUTPUTS.refresh()
