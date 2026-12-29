"""Bildirim ışığı: seçilen uygulamadan (Discord, WhatsApp…) Windows bildirimi gelince o uygulama için seçilen cihazlar kısa süre yanıp söner.
Kapalı gelir (özellik "bildirim"); ayar `bildirim_isik`. Resmî yol: UserNotificationListener, ctypes ile. Programa paket kimliği gerekmez;
yalnızca hazır olayı (NotificationChanged) paketsiz programda çalışmaz ("Eleman bulunamadı"), bu yüzden App._bildirim_izle saniyede bir bakar.
Bildirimin yalnızca hangi uygulamadan geldiği okunur: içeriği veren alana (IUserNotification.Notification, sıra 6) hiç dokunulmaz.
Işığı motor son karenin üstüne çizer (guc): efekt altta sürer, ışık bitince önceki görünüm kendiliğinden kalır.

Bağlı olduğu modüller: anahtarlar (sessiz_mi), ayarlar, kayit, medya (WinRT yardımcıları), ses (com_init), ses_cikis (_com_call)
"""
import ctypes
import math
import re

from .anahtarlar import sessiz_mi
from .ayarlar import tr_key
from .kayit import bir_kez
from .medya import _out, _result, _yazi, fabrika
from .ses import com_init
from .ses_cikis import _com_call

SURE_SN = 3                            # ışığın süresi: saniyede bir kez parlayıp söner
ARA_SN = 20                            # iki ışığın başlangıcı arasında en az bu kadar; aradaki bildirimler ışık yakmaz
RENK = "#00c8ff"
IZIN_YOK = "Windows bildirimlere erişim izni vermiyor: Windows Ayarları > Gizlilik ve güvenlik > Bildirimler."


def temizle(v):
    """Ayar dosyasından gelen değer -> {"acik": bool (hiç yazılmadıysa yok: ozellikler.yukselt), "uygulamalar": [{"k", "ad", "acik", "renk", "cihazlar": [bölge] ya da None (klavyeler)}]}."""
    v = v if isinstance(v, dict) else {}
    l, eski = v.get("uygulamalar"), v.get("cihazlar")      # 14.127'ye kadar bütün uygulamalar aynı cihazlarda yanardı
    bolgeler = lambda c: [z for z in c if isinstance(z, str)] if isinstance(c, list) else None
    acik = {"acik": v["acik"]} if isinstance(v.get("acik"), bool) else {}
    return {**acik, "uygulamalar": [{"k": u["k"], "ad": str(u.get("ad") or u["k"]), "acik": u.get("acik") is True,
                             "renk": u["renk"] if re.fullmatch("#[0-9a-fA-F]{6}", str(u.get("renk"))) else RENK, "cihazlar": bolgeler(u.get("cihazlar", eski))}
                            for u in (l if isinstance(l, list) else []) if isinstance(u, dict) and u.get("k") and isinstance(u["k"], str)]}


def ekle(liste, gelen):
    """Bildirimi görülen yeni uygulamalar kapalı olarak listeye girer. gelen: [(kimlik, ad)]."""
    var = {u["k"] for u in liste}
    return sorted([*liste, *({"k": k, "ad": ad, "acik": False, "renk": RENK, "cihazlar": None} for k, ad in dict(gelen).items() if k not in var)],
                  key=lambda u: tr_key(u["ad"]))


def guc(yas):
    """Işığın yas saniye sonraki gücü, 0-1."""
    return math.sin(math.pi * yas) ** 2 if 0 <= yas < SURE_SN else 0.0


def _uygulama(b):
    """Bildirimin sahibi (kimlik, ad); kaldırılmış uygulamada None."""
    a = ad = None
    try:
        a = _out(b, 7)                       # AppInfo
        if not a:
            return None
        kimlik, ad = _yazi(a, 7), _out(a, 8)     # AppUserModelId, DisplayInfo
        return kimlik and (kimlik, ad and _yazi(ad, 6) or kimlik)
    except OSError:
        return None
    finally:
        for p in (ad, a):
            if p:
                _com_call(p, 2)


def oku(bilinen):
    """Bildirim merkezinde duranlar: (numaraları, bilinen'de olmayanların uygulamaları [(kimlik, ad)]). İzin yoksa PermissionError."""
    com_init()
    fac = fabrika("Windows.UI.Notifications.Management.UserNotificationListener", "{ff6123cf-4386-4aa3-b73d-b804e5b63b23}")
    l = op = None
    liste, izin, n = ctypes.c_void_p(), ctypes.c_int(), ctypes.c_uint()
    try:
        l = _out(fac, 6)                     # Current
        _com_call(l, 7, ctypes.pointer(izin))      # GetAccessStatus: 0 sorulmadı, 1 izinli, 2 reddedildi
        if not izin.value:
            op = _out(l, 6)                  # RequestAccessAsync
            _result(op, izin, 30)
            _com_call(op, 2)
            op = None
        if izin.value != 1:
            raise PermissionError(IZIN_YOK)
        op = ctypes.c_void_p()
        _com_call(l, 10, ctypes.c_uint(1), ctypes.pointer(op))      # GetNotificationsAsync(Toast)
        if not _result(op, liste, 5):
            raise OSError("Windows bildirimleri vermedi")
        _com_call(liste, 7, ctypes.pointer(n))
        duran, yeni = set(), []
        for i in range(n.value):
            b, no = ctypes.c_void_p(), ctypes.c_uint()
            _com_call(liste, 6, ctypes.c_uint(i), ctypes.pointer(b))
            try:
                _com_call(b, 8, ctypes.pointer(no))
                duran.add(no.value)
                if no.value not in bilinen and (u := _uygulama(b)):
                    yeni.append(u)
            finally:
                _com_call(b, 2)
        return duran, yeni
    finally:
        for p in (liste, op, l, fac):
            if p:
                _com_call(p, 2)


class Bildirimler:
    def __init__(self):
        self.hata = ""
        self.son = -math.inf
        self.sifirla()

    def sifirla(self):
        """Özellik kapalıyken: yeniden açılınca o ana dek birikenler ışık yakmaz."""
        self.bilinen, self.hata = None, ""

    def bak(self, uygulamalar, simdi):
        """Yeni bildirimlere bakar: (ışığı yanacak uygulamalar, görülen uygulamalar [(kimlik, ad)]). simdi: sn."""
        gelen = []
        try:
            ilk = self.bilinen is None       # ilk bakışta duranlar eskidir
            self.bilinen, gelen = oku(self.bilinen or ())
            kimler = {k for k, _ in gelen}
            yanan = [] if ilk or simdi - self.son < ARA_SN else [u for u in uygulamalar if u["acik"] and u["cihazlar"] != [] and u["k"] in kimler]
            if yanan and sessiz_mi():        # okunamazsa da (OSError) yanmaz
                yanan = []
            self.hata = ""
        except OSError as e:
            bir_kez(("bildirim", type(e).__name__), "bildirim ışığı")
            self.hata = str(e) if isinstance(e, PermissionError) and str(e) == IZIN_YOK else "Windows bildirimleri okunamadı; yeniden deneniyor."
            return [], gelen
        if yanan:
            self.son = simdi
        return yanan, gelen
