"""Ses çıkışı önceliği: Windows'un varsayılan ses çıkışını, kullanıcının sıraladığı listede kullanılabilir olan
ilk cihaza alır (SteelSeries GG kapalıyken onun yaptığı otomatik geçiş). Kablosuz kulaklığın açık / kapalı olduğu
USB alıcısı dinlenerek anlaşılır; alıcıya yalnızca açılışta tek bir durum sorgusu yazılır. Tekil nesne: OUTPUTS.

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


def pick_speaker(order, hidden, active, head=None, head_on=True):
    """Öncelik sırasında kullanılabilir ilk cihaz: gizli değil, Windows'ta etkin, kulaklıksa açık. Yoksa None."""
    for i in order:
        if i in active and i not in hidden and (i != head or head_on):
            return i
    return None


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


def set_default_speaker(dev_id):
    """Windows'un varsayılan ses çıkışını değiştirir. Resmî API yok: Ses panelinin de kullandığı IPolicyConfig."""
    p = _com_create("{870af99c-171d-4f9e-af0d-e63df40c2bc9}", "{f8679f50-850a-41cf-9c72-430f290290c8}")
    try:
        for role in (0, 1, 2):          # oyun/sistem, müzik, iletişim (Discord vb.)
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
        self.view = None          # arayüz için son durum {"active", "cur", "head", "head_on"}
        self.avail = None
        self.get_s = self.on_change = None
        self.started = False
        self.error = None

    def start(self, get_s, on_change):
        """get_s: güncel ayar sözlüğünü veren fonksiyon (yalnızca okunur). on_change: durum değişince çağrılır."""
        self.get_s, self.on_change = get_s, on_change
        if sys.platform == "win32" and not self.started:
            self.started = True
            threading.Thread(target=self._watch, daemon=True, name="ses çıkışı").start()
            threading.Thread(target=self._listen, daemon=True, name="kulaklık").start()

    def refresh(self):
        """Sıra / gizleme / ayar değişti: listeyi hemen yeniden değerlendir."""
        self.kick.set()

    def step(self, forced=False):
        s = self.get_s()
        active, cur = list_speakers(), default_speaker_id()
        head = next((i for i, n in active.items() if HEADSET_SPEAKER in n), None)
        # durumu bilinmeyen kulaklık: ses şu an ondaysa açık say, değilse kapalı
        head_on = self.head_on if self.head_on is not None else cur == head
        avail = (tuple(sorted(active)), self.head_on)
        # yalnızca kullanılabilir cihazlar değişince geç: kullanıcının Windows'tan elle seçtiği cihaza dokunma
        if (forced or avail != self.avail) and otomatik(s):
            order = list(s.get("audio_order") or [])
            order += [i for i in active if i not in order]
            target = pick_speaker(order, s.get("audio_hidden") or [], active, head, head_on)
            if target and target != cur:
                set_default_speaker(target)
                cur = target
                AUDIO.rebind = True             # şarkı modu yeni cihazı dinlesin
        self.avail = avail
        view = {"active": active, "cur": cur, "head": head, "head_on": head_on}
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
def audio_rows(s, view):
    """Ses sayfasının satırları. view = OUTPUTS.view (None: henüz okunmadı). Yeni görülen cihazları sıranın sonuna,
    adlarını (cihaz çıkarılınca da gösterebilmek için) s'e yazar.
    Dönüş: {"shown": [{"id", "name", "state", "active"}], "hidden": [{"id", "name"}]};
    state: "current" (şu an kullanılan) / "missing" (bağlı değil) / "off" (kulaklık kapalı) / "ready"."""
    if view is None:
        return None
    active = view["active"]
    names, order = {**(s.get("audio_names") or {}), **active}, list(s.get("audio_order") or [])
    hidden = list(s.get("audio_hidden") or [])
    # Windows aynı cihaza bazen yeni kimlik verir (başka USB girişi, sürücü güncellemesi): bağlı olmayan eski kayıt listede
    # ikinci kez görünmesin; sırası ve gizliliği yeni kimliğe geçer (13.20)
    for dev in [i for i in active if i not in order]:
        old = next((i for i in order if i not in active and names.get(i) == active[dev]), None)
        if old is None:
            order.append(dev)
        else:
            order[order.index(old)] = dev
            hidden = [dev if i == old else i for i in hidden]
    drop = {i for i in names if i not in active and names[i] in active.values()}
    eq = s.get("eq") or {}
    for k in ("guc", "cihaz"):                      # ekolayzır ayarı da
        if not (tasinan := {i: b for i, b in eq.get(k, {}).items() if i in drop}):
            continue
        kalan = {i: b for i, b in eq[k].items() if i not in drop}
        eq[k] = {**{next(i for i in active if active[i] == names[old]): b for old, b in tasinan.items()}, **kalan}
    names = {i: n for i, n in names.items() if i not in drop}
    order, hidden = [i for i in order if i not in drop], [i for i in hidden if i not in drop]
    s["audio_names"], s["audio_order"], s["audio_hidden"] = names, order, hidden

    def state(dev):
        if dev == view["cur"]:
            return "current"
        if dev not in active:
            return "missing"
        return "off" if dev == view["head"] and not view["head_on"] else "ready"
    return {"shown": [{"id": d, "name": names.get(d, d), "state": state(d), "active": d in active}
                      for d in order if d not in hidden],
            "hidden": [{"id": d, "name": names[d]} for d in hidden if d in names]}


def audio_forget(s, active):
    """Yenile: Windows'un artık etkin görmediği çıkışları görünen ve gizlenen listeden siler. Cihaz yeniden takılırsa sona eklenir."""
    if not active:                    # ses hizmeti yeniden başlıyor olabilir: bütün sıra silinmesin
        return
    for k in ("audio_order", "audio_hidden"):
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
