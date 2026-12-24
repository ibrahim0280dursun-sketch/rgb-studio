"""Ses çıkışı önceliği: Windows'un varsayılan ses çıkışını, kullanıcının sıraladığı listede kullanılabilir olan
ilk cihaza alır (SteelSeries GG kapalıyken onun yaptığı otomatik geçiş). Kablosuz kulaklığın açık / kapalı olduğu
USB alıcısı dinlenerek anlaşılır; alıcıya yalnızca açılışta tek bir durum sorgusu yazılır. Tekil nesne: OUTPUTS.
Ekolayzır açıkken varsayılan, sesi duyulmayan "boş çıkış"tır; seçilen cihaz ekolayzırın "hedef"i olur (OutputSwitch.step).

Bağlı olduğu modüller: dpi, ekolayzir, kayit, ozellikler, ses
"""

import ctypes
import sys
import threading
import time

from . import ozellikler
from .dpi import hid_path
from .ekolayzir import DUZ, EQ
from .ses import AUDIO, com_init
from .kayit import write_log

# shortcut: açık / kapalı bilgisi yalnızca Arctis Nova 4 için (raporları dinlenerek bulundu); başka kablosuz
# kulaklık gelince tabloya çevir. Diğer cihazlar Windows'un "etkin" bilgisine göre değerlendirilir.
HEADSET_HID = "vid_1038&pid_12f2&mi_05"            # USB alıcının durum kanalı
HEADSET_SPEAKER = "Arctis Nova 4"                  # Windows ses cihazı adında geçen parça
HEADSET_ON, HEADSET_OFF = b"\xb9\x03", b"\xb9\x02"   # rapor[1:3]: kulaklık bağlandı / koptu
HEADSET_REPORT = 65
HEADSET_ASK_HID = "vid_1038&pid_12f2&mi_03"        # durum sorgusu kanalı
HEADSET_ASK = b"\x00\xb0"                          # cevap rapor[1:3]: b0 03 açık / b0 02 kapalı (denenerek bulundu)


def otomatik(s):
    return bool(s.get("audio_auto")) and ozellikler.acik(s, "ses")


def eq_acik(s):
    return bool((s.get("eq") or {}).get("acik")) and ozellikler.acik(s, "ses")


def pick_speaker(order, hidden, active, head=None, head_on=True):
    """Öncelik sırasında kullanılabilir ilk cihaz: gizli değil, Windows'ta etkin, kulaklıksa açık. Yoksa None."""
    for i in order:
        if i in active and i not in hidden and (i != head or head_on):
            return i
    return None


def _siradaki(s, active, bos=None, head=None, head_on=True):
    """Ayardaki sıraya göre seçilecek çıkış; bos: seçilemeyen boş çıkış."""
    order = list(s.get("audio_order") or [])
    order += [i for i in active if i not in order]
    return pick_speaker(order, [*(s.get("audio_hidden") or []), bos], active, head, head_on)


def _kurtar(s, active, eq, head, head_on):
    """Ses boş çıkışta ya da çıkarılmış cihazda kalmasın: sıradaki; yoksa kapalı sayılan kulaklık (açık olup bilinmiyor
    olabilir); varsayılanı biz almışsak son çare gizlenmiş bir çıkış. Hiçbiri yoksa None."""
    bos = eq["bos"]
    return (_siradaki(s, active, bos, head, head_on) or _siradaki(s, active, bos)
            or (_siradaki({**s, "audio_hidden": []}, active, bos) if eq.get("hedef") else None))


def headset_path(tag=None):
    """Alıcının HID yolu (Raw Input cihaz listesinden); takılı değilse None. tag: aranan kanal (varsayılan durum kanalı)."""
    return hid_path(tag or HEADSET_HID)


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


def set_default_speaker(dev_id, roller=(1, 0, 2)):
    """Windows'un varsayılan ses çıkışını değiştirir. Resmî API yok: Ses panelinin de kullandığı IPolicyConfig.
    roller: 0 oyun/sistem, 1 müzik, 2 iletişim (Discord vb.). 0, 1'den sonra: varsayılan ona bakılarak okunur, yarıda kalan
    yazma bitmiş görünmesin. 2 en son: boş çıkışa hiç verilmez, yazılamazsa ötekileri tutmasın."""
    p = _com_create("{870af99c-171d-4f9e-af0d-e63df40c2bc9}", "{f8679f50-850a-41cf-9c72-430f290290c8}")
    try:
        for role in roller:
            _com_call(p, 13, ctypes.c_wchar_p(dev_id), ctypes.c_int(role))   # SetDefaultEndpoint
    finally:
        _com_call(p, 2)


def default_speaker_id():
    """Şu anki varsayılan ses çıkışının kimliği (küçük harf); hiç ses çıkışı yoksa ''."""
    enum = _com_create("{BCDE0395-E52F-467C-8E3D-C4579291692E}", "{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    dev, text = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        _com_call(enum, 4, ctypes.c_int(0), ctypes.c_int(0), ctypes.pointer(dev))   # GetDefaultAudioEndpoint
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


def list_speakers():
    """Windows'ta etkin ses çıkışları: {kimlik (küçük harf): ad}. Kayıt defterinden okunur."""
    import winreg
    out = {}
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render") as root:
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
                    out[("{0.0.0.00000000}." + guid).lower()] = name
            except OSError:
                continue
    return out


class OutputSwitch:
    """İki kalıcı iş parçacığı: 'ses çıkışı' cihazları izleyip geçişi yapar, 'kulaklık' alıcıyı dinler."""

    def __init__(self):
        self.kick = threading.Event()
        self.head_on = None       # None: durumu bilinmiyor (alıcı yok, ayar kapalı ya da sorguya cevap gelmedi)
        self.view = None          # arayüz için son durum {"active", "cur", "head", "head_on", "hata": varsayılan neden değiştirilemedi}
        self.avail = None
        self.bekleyen = None      # yazılamayan seçim (o anki varsayılan, istenen): sonraki adım yeniden dener
        self.get_s = self.on_change = self.kaydet = None
        self.kilit = threading.RLock()      # step izleyiciden, ekolayzırdan ve sayfadan çağrılır
        self.kapandi = False      # program kapanıyor: step artık bir şey değiştirmez
        self.yarim = False        # boş çıkışa yönlendirirken rollerden biri yazılamadı: sonraki adım yeniden yazar
        self.started = False
        self.error = None

    def start(self, get_s, on_change, kaydet):
        """get_s: güncel ayar sözlüğünü veren fonksiyon (yalnızca `eq` değiştirilir). on_change: durum değişince çağrılır.
        kaydet: ayarları diske yazar, yazamadıysa False döner."""
        self.get_s, self.on_change, self.kaydet = get_s, on_change, kaydet
        if sys.platform == "win32" and not self.started:
            self.started = True
            threading.Thread(target=self._watch, daemon=True, name="ses çıkışı").start()
            threading.Thread(target=self._listen, daemon=True, name="kulaklık").start()

    def refresh(self):
        """Sıra / gizleme / ayar değişti: listeyi hemen yeniden değerlendir."""
        self.kick.set()

    def gercek(self, dev):
        """Sesin asıl gittiği çıkış: dev bizim varsayılan yaptığımız boş çıkışsa hedef, değilse dev."""
        eq = (self.get_s().get("eq") if self.get_s else None) or {}
        return eq["hedef"] if eq.get("hedef") and dev == eq["bos"] else dev

    def _istenen(self, eq, win, active):
        """win: Windows'un varsayılanı. eq["hedef"] doluyken varsayılan boş çıkış değilse kullanıcı başka çıkış seçmiştir;
        boş çıkış kaybolduysa seçen Windows'tur, hedef aynı kalır."""
        return eq["hedef"] if eq.get("hedef") and (win == eq["bos"] or eq["bos"] not in active) else win

    def _kulaklik(self, active, cur):
        """(kulaklığın kimliği, açık mı). Durumu bilinmeyen kulaklık: ses şu an ondaysa açık say, değilse kapalı."""
        head = next((i for i, n in active.items() if HEADSET_SPEAKER in n), None)
        return head, self.head_on if self.head_on is not None else cur == head

    def _varsayilan(self, *yazmalar):
        try:
            for y in yazmalar:
                set_default_speaker(*y)
        finally:                                # yazma yarıda kalsa da; önce değil: şarkı modu eski cihazı yeniden açardı
            AUDIO.rebind = True                 # şarkı modu yeni cihazı dinlesin

    def _dogrudan(self, eq, win, cur):
        """Varsayılan cur olur; hedef kaydı ancak bundan sonra silinir (arada kapanırsak açılışta onarılsın)."""
        if cur != win:
            self._varsayilan((cur,))
        elif eq.get("hedef"):               # başka bir araç yalnızca rol 0'ı değiştirmiş olabilir: müzik boş çıkışta kalmasın
            self._varsayilan((cur, (1,)))
        if eq.get("hedef"):
            eq["hedef"] = None
            self.kaydet()

    def geri_al(self):
        """Ekolayzırı durdurur; varsayılan bizim yüzümüzden boş çıkıştaysa hedefe verir."""
        com_init()
        with self.kilit:
            s = self.get_s() if self.get_s else {}
            eq = s.get("eq") or {}
            if eq.get("hedef"):
                win, active = default_speaker_id(), list_speakers()      # önce varsayılan: arada kaybolan boş çıkış kullanıcı seçimi sanılmasın
                cur = self._istenen(eq, win, active)
                if cur not in active:
                    cur = _kurtar(s, active, eq, *self._kulaklik(active, cur))
                if cur:
                    self._dogrudan(eq, win, cur)      # önce ses dönsün: yardımcının bitmesi 3 sn sürebilir
            EQ.durdur()

    def step(self, forced=False):
        with self.kilit:
            if not self.kapandi:
                self._step(forced)

    def _step(self, forced):
        s = self.get_s()
        eq = s.get("eq") or {}
        win, active, bos = default_speaker_id(), list_speakers(), eq.get("bos")      # önce varsayılan (geri_al'daki gibi)
        if default_speaker_id() != win:      # iki okuma arasında değişti: ikisi aynı ana ait olsun
            win, active = default_speaker_id(), list_speakers()
        cur = self._istenen(eq, win, active)
        ekolu = eq_acik(s) or bool(eq.get("hedef"))        # boş çıkış seçilemez, ses orada kalamaz
        head, head_on = self._kulaklik(active, cur)
        avail = (tuple(sorted(active)), self.head_on)
        # yalnızca kullanılabilir cihazlar değişince geç: kullanıcının Windows'tan elle seçtiği cihaza dokunma
        if ekolu and (cur == bos or cur not in active):
            cur = _kurtar(s, active, eq, head, head_on) or cur
        elif (forced or avail != self.avail) and otomatik(s):
            cur = _siradaki(s, active, bos if ekolu else None, head, head_on) or cur
        elif self.bekleyen and self.bekleyen[0] == win and self.bekleyen[1] in active and otomatik(s):
            cur = self.bekleyen[1]              # kullanıcı bu arada başka çıkış seçtiyse ona dokunulmaz
        self.bekleyen = None
        yol = eq_acik(s) and bos in active and cur in active and cur != bos
        if yol:
            EQ.calistir(bos, cur, eq["cihaz"].get(cur, DUZ), eq.get("yukselt", False))
        if eq.get("acik") and EQ.hata:          # başlatılamadı ya da iki kez öldü: nedeni kartta yazar
            eq["acik"] = yol = False
            self.kaydet()
        yonlu, hata = yol and EQ.hazir(cur) and not self.kapandi, ""       # kapandi: bu adım kapanıştan önce takılmış olabilir
        try:
            if yonlu and (self.yarim or (win, eq["hedef"]) != (bos, cur)):
                eski, eq["hedef"] = eq["hedef"], cur
                if self.kaydet() is False:          # önce diske: iki süreç birden ölürse açılışta onarılabilsin
                    eq["hedef"], yonlu, hata = eski, False, "Ayarlar diske yazılamadı, ekolayzır devreye giremiyor"
                else:
                    self.yarim = True
                    self._varsayilan((bos, (0, 1)), (cur, (2,)))        # rol 2 hedefte: aramalar gecikmesin
                    self.yarim = False
            if not yonlu:
                if cur in active:
                    self._dogrudan(eq, win, cur)
                if not yol:
                    EQ.durdur()
        except OSError as e:                        # sayfa bayatlamasın; yardımcı durdurulmaz: ses kesilmesin
            hata, self.bekleyen = f"Varsayılan ses çıkışı değiştirilemedi: {e}", (win, cur)
            cur = self._istenen(eq, default_speaker_id(), active)
        self.avail = avail
        view = {"active": active, "cur": cur, "head": head, "head_on": head_on, "hata": hata}
        if hata and hata != (self.view or {}).get("hata"):
            write_log(hata, "ses çıkışı")
        if view != self.view:
            self.view = view
            self.on_change()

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

    def _ask(self, k32):
        """Açılışta kulaklık açık mı: alıcıya tek bir durum sorgusu yazar (ayar değiştirmez), cevabı okur.
        Ayrı iş parçacığında çalışır: alıcı cevap vermezse okuma sonsuza kadar bekler, dinleyiciyi tutmasın."""
        path = headset_path(HEADSET_ASK_HID)
        h = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0, None) if path else None
        if h in (None, ctypes.c_void_p(-1).value):
            return
        out, buf = ctypes.create_string_buffer(HEADSET_ASK, HEADSET_REPORT), ctypes.create_string_buffer(HEADSET_REPORT)
        got = ctypes.c_uint()
        if k32.WriteFile(h, out, HEADSET_REPORT, ctypes.byref(got), None):
            for _ in range(5):                         # araya giren başka raporları atla
                if not k32.ReadFile(h, buf, HEADSET_REPORT, ctypes.byref(got), None):
                    break
                if buf.raw[1] == HEADSET_ASK[1]:
                    if self.head_on is None:           # bu arada açma / kapama olayı geldiyse o geçerli
                        self.head_on = buf.raw[2] == 3
                        self.kick.set()
                    break
        k32.CloseHandle(h)

    def _listen(self):
        k32 = ctypes.WinDLL("kernel32")
        k32.CreateFileW.restype = ctypes.c_void_p
        k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint,
                                    ctypes.c_uint, ctypes.c_void_p]
        k32.ReadFile.argtypes = k32.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
                                                          ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p]
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        buf, got = ctypes.create_string_buffer(HEADSET_REPORT), ctypes.c_uint()
        while True:
            if not otomatik(self.get_s()):     # ayar kapalıyken alıcıya hiç dokunma
                time.sleep(2)
                continue
            path = headset_path()
            # yalnızca okuma + paylaşımlı: GG ya da başka program aynı anda açabilir
            h = k32.CreateFileW(path, 0x80000000, 3, None, 3, 0, None) if path else None
            if h in (None, ctypes.c_void_p(-1).value):
                time.sleep(10)                         # alıcı takılı değil: ara sıra yeniden bak
                continue
            threading.Thread(target=self._ask, args=(k32,), daemon=True, name="kulaklık sorgusu").start()
            while k32.ReadFile(h, buf, HEADSET_REPORT, ctypes.byref(got), None):
                ev = buf.raw[1:3]
                if ev in (HEADSET_ON, HEADSET_OFF):
                    self.head_on = ev == HEADSET_ON
                    self.kick.set()
            k32.CloseHandle(h)
            self.head_on = None                        # alıcı çıkarıldı
            time.sleep(10)


OUTPUTS = OutputSwitch()


# ---- arayüz için (kopru) ----
def _bos(s):
    """Ekolayzır açıkken listelerde görünmeyen boş çıkış; kapalıyken None."""
    return s["eq"]["bos"] if eq_acik(s) else None


def audio_rows(s, view):
    """Ses sayfasının satırları. view = OUTPUTS.view (None: henüz okunmadı). Yeni görülen cihazları sıranın sonuna,
    adlarını (cihaz çıkarılınca da gösterebilmek için) s'e yazar.
    Dönüş: {"shown": [{"id", "name", "state", "active"}], "hidden": [{"id", "name"}]};
    state: "current" (şu an kullanılan) / "missing" (bağlı değil) / "off" (kulaklık kapalı) / "ready"."""
    if view is None:
        return None
    active = view["active"]
    names, order = {**(s.get("audio_names") or {}), **active}, list(s.get("audio_order") or [])
    hidden, yeni = list(s.get("audio_hidden") or []), {}       # yeni: {eski kimlik: yenisi}
    # Windows aynı cihaza bazen yeni kimlik verir (başka USB girişi, sürücü güncellemesi): bağlı olmayan eski kayıt listede
    # ikinci kez görünmesin; sırası ve gizliliği yeni kimliğe geçer (13.20)
    for dev in [i for i in active if i not in order]:
        old = next((i for i in order if i not in active and names.get(i) == active[dev]), None)
        if old is None:
            order.append(dev)
        else:
            order[order.index(old)], yeni[old] = dev, dev
            hidden = [dev if i == old else i for i in hidden]
    drop = {i for i in names if i not in active and names[i] in active.values()}
    eq = s.get("eq") or {}
    if drop and eq:
        with OUTPUTS.kilit:                 # step aynı kayıtları değiştirir
            for old in drop:
                dev = yeni.get(old) or next(i for i in active if active[i] == names[old])
                if old in (eq["bos"], eq["hedef"]) and dev in (eq["bos"], eq["hedef"]):      # aynı adlı iki çıkış: ikisi bir olamaz
                    continue
                if old == eq["bos"] and dev == view["cur"]:       # uyuyan boş çıkışın kaydı, sesin gittiği adaşına geçmesin
                    continue
                eq.update({k: dev for k in ("bos", "hedef") if eq[k] == old})
                if old in eq["cihaz"]:
                    eq["cihaz"].setdefault(dev, eq["cihaz"].pop(old))
    names = {i: n for i, n in names.items() if i not in drop}
    order, hidden = [i for i in order if i not in drop], [i for i in hidden if i not in drop]
    s["audio_names"], s["audio_order"], s["audio_hidden"] = names, order, hidden
    bos = _bos(s)

    def state(dev):
        if dev == view["cur"]:
            return "current"
        if dev not in active:
            return "missing"
        return "off" if dev == view["head"] and not view["head_on"] else "ready"
    return {"shown": [{"id": d, "name": names.get(d, d), "state": state(d), "active": d in active}
                      for d in order if d not in hidden and d != bos],
            "hidden": [{"id": d, "name": names[d]} for d in hidden if d in names and d != bos]}


def audio_move(s, dev, step):
    """Cihazı görünen listede bir yukarı (-1) / aşağı (+1) taşır. Taşındıysa True."""
    order = list(s.get("audio_order") or [])
    hidden = [*(s.get("audio_hidden") or []), _bos(s)]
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
