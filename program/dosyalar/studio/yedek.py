"""Ayarları tek dosyaya yedekleme ve geri yükleme (Sistem > Yedek). Dosya bir zip: yedek.json (tür, biçim, sürüm, ayarlar), fontlar/<dosya>, animasyon.bin.

Yedeğe yalnızca BOLUMLER'deki ayarlar girer; her birinin doğrulayıcısı yanında durur. GIRMEZ'dekiler (telefon anahtarları, tünel notu, izinler,
bu bilgisayara özgü durum) hiç yazılmaz, dosyada varsa okunmaz. DEFAULTS'a eklenen ayar ikisinden birine yazılır (yedek_test denetler).

Dosya güvenilmez sayılır: oku() her şeyi bellekte doğrular ve hiçbir yere yazmaz; zip'teki ad yalnızca beklenen adlardan biriyse kabul edilir,
zip hiç klasöre açılmaz. Tek bir ayar bile bozuksa dosyanın tamamı reddedilir.

Bağlı olduğu modüller: ayarlar, bildirim, deste, dpi, duzen, ekolayzir, ekran_rengi, fan, guncelleme (version_tuple), isi, kayit, kipler (SAAT), oyun_isik, tarif, tema, tepkiler, tuslar, yazitipi, yerlesim
"""

import json
import math
import os
import re
import tempfile
import time
import zipfile
from types import SimpleNamespace

from . import ayarlar, deste, yazitipi
from .ayarlar import APP_VERSION, ORDERS
from .bildirim import temizle as bildirim_temizle
from .dpi import clean_dpi
from .duzen import esya_temizle, SEKILLER
from .ekolayzir import bant_temizle, eq_temizle
from .ekran_rengi import DOSYA_FPS, EN_COK_SN, SATIR, SUTUN
from .fan import FAN_MODES, FAN_PRESETS
from .guncelleme import version_tuple
from .isi import temizle as isi_temizle
from .kayit import write_log
from .kipler import SAAT
from .oyun_isik import OYUN_TEPKILERI
from .tarif import temizle as tarif_temizle
from .tema import dugme_temizle, FONT_RE, theme_full
from .tepkiler import clean_react_time, HOTKEY_ACTIONS
from .tuslar import clean_keys
from .yerlesim import FAN_RINGS

TUR, BICIM = "RGB Studio yedeği", 1        # BICIM: dosyanın düzeni eski programın okuyamayacağı biçimde değişirse artar
OTO_TUT = 5                                # geri yüklemeden önce kendiliğinden alınan yedeklerden kaçı saklanır
EN_COK_BOY, EN_COK_JSON, EN_COK_DOSYA = 300 << 20, 20 << 20, 500       # açılmış toplam, yedek.json, zip'teki dosya sayısı
KARE = SATIR * SUTUN * 3                   # animasyonun bir karesi
AYRILMIS = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.I)      # Windows'ta aygıt adı: dosya olarak yazılamaz


class Gecersiz(ValueError):
    """Yedek dosyası kullanılamaz; yazısı kullanıcıya gösterilir."""


# ---- doğrulayıcılar: değer -> temiz değer, uymuyorsa ValueError ----
def _bak(kosul):
    if not kosul:
        raise ValueError("geçersiz değer")


def _tur(*turler):
    def f(v):
        _bak(type(v) in turler)
        return v
    return f


acma = _tur(bool)


def yazi(n=300, secenek=None):
    def f(v):
        _bak(type(v) is str and len(v) <= n and (secenek is None or v in secenek))
        return v
    return f


def sayi(en_az, en_cok, tam=False):
    def f(v):
        _bak(type(v) in (int, float) and math.isfinite(v))
        v = max(en_az, min(en_cok, v))
        return int(v) if tam else v
    return f


def bos(f):
    return lambda v: None if v is None else f(v)


def liste(f, en_cok=500, en_az=0):
    def g(v):
        _bak(type(v) is list and en_az <= len(v) <= en_cok)
        return [f(x) for x in v]
    return g


def sozluk(f):
    ad = yazi(500)

    def g(v):
        _bak(type(v) is dict and len(v) <= 2000)
        return {ad(k): f(x) for k, x in v.items()}
    return g


def kayit(sart, istege={}):
    """Alanları belli sözlük; tanınmayan alan atılır."""
    def g(v):
        _bak(type(v) is dict and sart.keys() <= v.keys())
        return {k: f(v[k]) for k, f in {**sart, **istege}.items() if k in v}
    return g


def temizleyen(tur, f):
    """Programın kendi temizleyicisi (sayfadan gelen veriyi doğrulayan işlev); None dönerse geçersiz."""
    def g(v):
        _bak(type(v) is tur)
        y = f(v)
        _bak(y is not None)
        return y
    return g


def _kisa(n):                              # tam n sayılı liste
    return lambda f: liste(f, n, n)


ad, adlar, kimlik, yuzde = yazi(), liste(yazi(500), 2000), yazi(500), sayi(0, 100, True)
renk, nokta = _kisa(3)(sayi(0, 255, True)), _kisa(2)(sayi(-20000, 20000))
palet = liste(kayit({"rgb": renk}, {"on": acma}))
boy = sayi(1, 10000)
kutu = kayit({"x": sayi(-20000, 20000), "y": sayi(-20000, 20000), "w": boy, "h": boy},
             {"vertical": acma, "rev": acma, "rot": acma, "dir": bos(ad), "custom_pos": bos(liste(nokta, 5000)),
              "sekil": kayit({"tur": yazi(20, SEKILLER), "en": sayi(20, 600, True), "boy": sayi(20, 600, True), "yon": sayi(0, 270, True)},
                             {"once": _kisa(2)(boy)})})
grup = kayit({"id": ad, "name": ad, "members": adlar}, {"dir": bos(ad)})
esyalar = lambda v: esya_temizle(liste(kayit({"tur": yazi(20, ("ekran", "kasa")), "kutu": _kisa(4)(sayi(-20000, 20000))},
                                             {"ad": ad, "boyut": ad, "dik": acma}))(v))
modlar, parlakliklar = sozluk(ad), sozluk(yuzde)
SAHNE = {"layout": sozluk(kutu), "flow": ad, "direction": ad, "center": nokta, "groups": liste(grup), "mode": ad, "zone_modes": modlar,
         "esyalar": esyalar, "zone_bright": parlakliklar, "ortak_hiz": acma}
GENEL = {"palette": palet, "speed": sayi(0.001, 1000), "intensity": yuzde, "brightness": yuzde}
ses_sayi = sayi(0, 100)
kendi_mod = kayit({"id": ad, "name": ad, "base": ad, "palette": palet},
                  {**GENEL, "focus": ad, "sens": ses_sayi, "thr": ses_sayi, "tarif": temizleyen(dict, tarif_temizle)})
_deste = temizleyen(dict, lambda d: deste.temizle(d, lambda ac: True))      # açılacaklar onay penceresinde tek tek gösterilir
acilacak = kayit({"ad": ad, "ac": yazi(1000)})
onalti = lambda v: v if re.fullmatch("#[0-9a-f]{6}([0-9a-f]{2})?", yazi(9)(v)) else _bak(False)
saat = lambda v: v if v == "" or SAAT.fullmatch(yazi(5)(v)) else _bak(False)
kip = kayit({"id": ad, "ad": ad, "isik": ad, "duvar": liste(bos(onalti), 8),
             "ac": liste(kayit({"ad": ad, "ac": yazi(1000), "ekran": sayi(0, 7, True)}), 8)},
            {"eq": ad, "parlak": parlakliklar, "oto": kayit({"exe": adlar, "bas": saat, "bit": saat})})
tasarimlar = liste(temizleyen(dict, dugme_temizle))


def _kip_onceki(v):
    return kayit({"parlaklik": yuzde}, {"zone_bright": parlakliklar})(v) if type(v) is dict and "parlaklik" in v else \
        kayit({"genel": kayit(GENEL)}, SAHNE)(v)


def _deste_sema(v):
    return {**kayit({"ad": yazi(40), "tum": acma})(v), **{k: x for k, x in _deste(v).items() if k in ("boy", "boylar", "yan", "tuslar")}}


BOLUMLER = (      # (onay penceresindeki ad, {ayar: doğrulayıcı}); sıra onay penceresinin sırasıdır
    ("Işık yerleşimi ve cihazlar", {
        "selected": adlar, "known": adlar, "fans": adlar, "hidden_zones": adlar, "color_order": sozluk(yazi(3, ORDERS)),
        "layout": SAHNE["layout"], "layout_groups": liste(grup), "layout_center": nokta, "scene_size": nokta, "sahne_esya": esyalar,
        "flow": ad, "direction": ad, "led_snap": acma,
        "zone_cfg": sozluk(kayit({}, {"bright": yuzde, "vleds": sayi(0, 120, True), "fan": kayit({}, {
            "on": acma, "count": sayi(1, 8, True), "ring": yazi(30, FAN_RINGS), "inner": sayi(0, 1), "inner_leds": sayi(1, 1024, True),
            "start": sayi(-360, 360, True), "cw": acma, "order": ad, "first": ad})}))}),
    ("Işık efekti ve renkler", {
        **GENEL, "c1": renk, "c2": renk, "effect": ad, "mode": ad, "zone_modes": modlar, "zone_bright": parlakliklar, "ortak_hiz": acma,
        "slider_max": sozluk(sayi(0, 60000, True)), "color_switch": ad, "favorites": adlar, "isik_ekran": sayi(0, 63, True),
        "animasyon": kayit({"secim": ad, "dosya": ad}), "isi": temizleyen(dict, isi_temizle), "kip_onceki": bos(_kip_onceki)}),
    ("Işık şemaları", {"layout_presets": liste(kayit({"name": ad}, {"fav": acma, **SAHNE}))}),
    ("Kendi ışık modların", {"custom_modes": liste(kendi_mod)}),
    ("Modlar sayfası", {"kipler": liste(kip), "oto_program": acma, "oto_saat": acma}),
    ("Tuş tepkileri, kilit ışıkları ve bildirim ışığı", {
        "react_kb": ad, "react_ms": ad, "react_colors": liste(renk), "react_light": kayit({}, {"kb": bos(renk), "ms": bos(renk)}),
        "react_time": temizleyen(dict, clean_react_time), "lock_keys": kayit({}, {"caps": acma, "num": acma, "scroll": acma}),
        "lock_color": renk, "lock_flash": acma, "lock_flash_color": renk,
        "oyun_tepki": kayit({}, {**{k: acma for k, _ in OYUN_TEPKILERI}, "haric": lambda v: (adlar if type(v) is list else sozluk(adlar))(v)}),      # liste: 14.127'ye kadarki yedekler
        "bildirim": acma, "isi_uyari": bos(acma), "bildirim_isik": temizleyen(dict, bildirim_temizle), "mod_renk": sozluk(onalti)}),
    ("Temalar ve görünüm", {
        "theme": ad, "user_themes": liste(kayit({"name": ad, "colors": temizleyen(dict, theme_full)})), "kendi_dugmeler": tasarimlar,
        "kendi_yataylar": tasarimlar, "kendi_dikeyler": tasarimlar, "renk_kaynak": yazi(10, ("", "duvar", "tema")), "ipucu": ad,
        "menu_dar": acma, "isik_panel": sayi(320, 4000, True), "katli_paneller": adlar, "duvar_oto": acma}),
    ("Tuş atamaları, makrolar ve fare DPI", {
        "keys": temizleyen(dict, clean_keys), "dpi": temizleyen(dict, clean_dpi), "kb_layout": ad,
        "hotkeys": liste(kayit({"keys": adlar, "action": yazi(20, dict(HOTKEY_ACTIONS))}))}),
    ("Fanlar", {
        "fan_cfg": sozluk(kayit({"mode": yazi(30, FAN_MODES)}, {
            "pct": yuzde, "preset": yazi(30, FAN_PRESETS), "source": ad,
            "points": liste(lambda v: [sinir(x) for sinir, x in zip((sayi(0, 110, True), sayi(0, 6000, True)), nokta(v))], 10, 2)})),
        "fan_names": sozluk(ad), "hidden_fans": adlar, "hide_idle_fans": acma}),
    ("Ses çıkışı ve ekolayzır", {
        "audio_auto": acma, "audio_mic": acma, "audio_order": adlar, "audio_hidden": adlar, "audio_ek": adlar, "audio_names": sozluk(ad), "pil_uyari": sayi(0, 100, True),
        "eq": temizleyen(dict, eq_temizle),
        "kip_eq": bos(kayit({"dev": kimlik, "bant": bos(temizleyen(list, bant_temizle)), "acik": acma, "yazilan": temizleyen(list, bant_temizle)}))}),
    ("Telefon ızgarası ve kısayolları", {
        "deste": _deste, "deste_semalar": liste(_deste_sema), "screen_items": liste(acilacak), "phone_programs": liste(acilacak)}),
    ("Program ayarları", {
        "fps": sayi(1, 1000, True), "kapali": adlar, "tray_items": adlar, "keep_in_tray": acma, "auto_update": acma, "orgb_mode": ad,
        "orgb_watch": acma, "priority_mode": acma, "auto_close_conflicts": acma,
        "yokluk": acma, "yokluk_dk": sayi(1, 60, True), "yokluk_isik": yazi(10, ("kis", "sondur"))}),
)
DOGRULA = {k: f for _, alanlar in BOLUMLER for k, f in alanlar.items()}
GIRMEZ = frozenset((
    "phone_tokens", "phone_note", "phone_host", "license_key",                              # gizli: telefon anahtarları, tünel / adres notu, destekçi anahtarı
    "oyun", "oyun_isik",                                                                     # gizli anahtar ve oyunun klasörüne dosya koyma izni
    "phone_remote", "phone_tunnel", "phone_power", "phone_mouse", "phone_uac", "phone_files",            # izin: dosya telefona kapı açamasın
    "version", "host", "port", "we_path", "we_var", "duvar_duzen", "ttb_auto", "renk_son", "renk_gorev", "kip_parlak",      # bu bilgisayarın durumu
    "audio_mic_once", "pil_uyarildi", "pawnio_ram", "karsilama", "dev_ads"))


# ---- yedekleme ----
def temizle(s):
    """Ayarların yedeğe girecek hâli ve bozuk olduğu için giremeyenlerin adları."""
    temiz, bozuk = {}, []
    for k, f in DOGRULA.items():
        if k in s:
            try:
                temiz[k] = f(json.loads(json.dumps(s[k])))       # demetler listeye döner, dosyadan okunmuş gibi doğrulanır
            except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError, ValueError):
                bozuk.append(k)
    return temiz, bozuk


def _font_adi(dosya):
    """Zip'teki / klasördeki ad yazı tipi dosyası olabilir mi (klasör, sürücü ya da aygıt adı içermez)?"""
    kok, uz = os.path.splitext(dosya)
    return uz.lower() in yazitipi.IMZA and FONT_RE.fullmatch(kok) and kok == kok.strip() and not AYRILMIS.fullmatch(dosya)


def _dosyadan(yol):
    try:
        with open(yol, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return b""


def yaz(s, yol):
    """s: ayarlar. Yedeği yazar, geri okuyup doğrular; eskisi ancak o zaman değişir. Dönüş: yedeğe giremeyen (bozuk) ayarların adları."""
    veri, bozuk = temizle(s)
    gecici = yol + ".tmp"
    try:
        with zipfile.ZipFile(gecici, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("yedek.json", json.dumps({"tur": TUR, "bicim": BICIM, "surum": APP_VERSION, "tarih": time.strftime("%Y-%m-%d %H:%M"),
                                                 "ayarlar": veri}, ensure_ascii=False, indent=1))
            for d in os.listdir(yazitipi.KLASOR) if os.path.isdir(yazitipi.KLASOR) else ():
                if _font_adi(d):
                    z.write(os.path.join(yazitipi.KLASOR, d), "fontlar/" + d)
            kareler = _dosyadan(ayarlar.animasyon_dosyasi())
            if kareler and len(kareler) % KARE == 0:
                z.writestr("animasyon.bin", kareler)
        oku(gecici)
        os.replace(gecici, yol)
    finally:
        if os.path.exists(gecici):
            os.remove(gecici)
    return bozuk


def oto_klasor():
    return os.path.join(os.path.dirname(ayarlar.SETTINGS_FILE), "ayar_yedekleri")


def oto_yaz(s):
    """Geri yüklemeden önce şu anki ayarların yedeği; son OTO_TUT tanesi kalır. Dönüş: dosyanın yolu."""
    klasor = oto_klasor()
    os.makedirs(klasor, exist_ok=True)
    yol = os.path.join(klasor, time.strftime("geri-yuklemeden-once-%Y-%m-%d-%H%M%S.zip"))
    yaz(s, yol)
    for d in sorted(d for d in os.listdir(klasor) if re.fullmatch(r"geri-yuklemeden-once-[\d-]+\.zip", d))[:-OTO_TUT]:
        try:
            os.remove(os.path.join(klasor, d))
        except OSError:
            pass
    return yol


# ---- geri yükleme ----
def _sabit_yok(ad):
    raise ValueError(f"{ad} sayı değil")


def _oku(yol):
    with zipfile.ZipFile(yol) as z:
        ogeler = z.infolist()
        _bak(len(ogeler) <= EN_COK_DOSYA and len({i.filename.lower() for i in ogeler}) == len(ogeler))
        if sum(i.file_size for i in ogeler) > EN_COK_BOY:       # zipfile yazan boydan fazlasını açmaz
            raise Gecersiz(f"Yedek çok büyük: açılınca en çok {EN_COK_BOY >> 20} MB olabilir (yazı tipleri dahil).")
        boylar = {i.filename: i.file_size for i in ogeler}
        _bak(0 < boylar.get("yedek.json", 0) <= EN_COK_JSON)
        _bak(all(a in ("yedek.json", "animasyon.bin") or a.startswith("fontlar/") and _font_adi(a[8:]) for a in boylar))
        d = json.loads(z.read("yedek.json").decode("utf-8"), parse_constant=_sabit_yok)
        _bak(type(d) is dict and d.get("tur") == TUR and type(d.get("bicim")) is int and type(d.get("ayarlar")) is dict)
        surum = yazi(20)(d.get("surum"))
        _bak(re.fullmatch(r"[0-9]+(\.[0-9]+){0,3}", surum))
        if d["bicim"] > BICIM or version_tuple(surum) > version_tuple(APP_VERSION):
            raise Gecersiz(f"Bu yedek daha yeni bir sürümden ({surum}); sende {APP_VERSION} var. Önce RGB Studio'yu güncelle.")
        temiz = {k: f(d["ayarlar"][k]) for k, f in DOGRULA.items() if k in d["ayarlar"]}
        _bak(temiz)
        fontlar = {a[8:]: z.read(a) for a in boylar if a.startswith("fontlar/")}
        _bak(all(v[:4] in yazitipi.IMZA[os.path.splitext(a)[1].lower()] for a, v in fontlar.items()))
        kareler = z.read("animasyon.bin") if "animasyon.bin" in boylar else b""
        _bak(len(kareler) % KARE == 0 and len(kareler) <= KARE * DOSYA_FPS * EN_COK_SN)
        return SimpleNamespace(ayarlar=temiz, fontlar=fontlar, animasyon=kareler, surum=surum, tarih=yazi(20)(d.get("tarih")))


def oku(yol):
    """Yedeği bellekte açıp doğrular; hiçbir şeye dokunmaz. Kullanılamıyorsa Gecersiz."""
    try:
        return _oku(yol)
    except Gecersiz:
        raise
    except Exception as e:                 # dosya güvenilmez: zip, sıkıştırma, json ve ayar hatalarının hepsi aynı sonuç
        write_log(f"yedek okunamadı: {type(e).__name__}: {e}", "yedek")
        raise Gecersiz("Bu dosya bozuk ya da RGB Studio yedeği değil. Ayarlarına dokunulmadı.") from None


def acilacaklar(s):
    """Ayarların açtırabileceği programlar ve siteler: tuş atamaları, telefon ızgarası ve kısayolları, Modlar."""
    tuslar = [t for d in (s.get("deste"), *s.get("deste_semalar", ())) if d for t in d["tuslar"] if t and t["is"] == "ac"]
    atama = [a for p in s.get("keys", {}).get("profiles", ()) for m in (p["map"], *p["dev"].values()) for a in m.values() if a["t"] == "run"]
    return {t["d"] for t in tuslar} | {a["p"] for a in atama} | {x["ac"] for k in s.get("kipler", ()) for x in k["ac"]} | \
        {x["ac"] for k in ("screen_items", "phone_programs") for x in s.get(k, ())}


def fark(s, y):
    """Geri yüklenince ne değişecek: {"degisen": [bölüm], "yeni_acilacak": [program / site]}."""
    simdi = json.loads(json.dumps(temizle(s)[0]))
    yeni = json.loads(json.dumps(y.ayarlar))
    degisen = [b for b, alanlar in BOLUMLER if any(k in yeni and yeni[k] != simdi.get(k) for k in alanlar)]
    if any(_dosyadan(os.path.join(yazitipi.KLASOR, a)) != v for a, v in y.fontlar.items()):
        degisen.append("Eklediğin yazı tipleri")
    if y.animasyon and y.animasyon != _dosyadan(ayarlar.animasyon_dosyasi()):
        degisen.append("Işıklardaki GIF / video")
    return {"degisen": degisen, "yeni_acilacak": sorted(acilacaklar(yeni) - acilacaklar(simdi))}


def uygula(s, y):
    """Doğrulanmış yedeği s'nin üstüne koyup diske yazar; s değişmez. GIRMEZ'dekiler ve yedekte olmayan ayarlar kalır. Olmazsa OSError.
    Ayar dosyası sona yakın, tek adımda değişir: önceki adımlar başarısızsa ayarlar eskisi gibidir."""
    yeni = {**s, "kip_onceki": None, "kip_eq": None, "isi_uyari": None, **y.ayarlar}      # açık modun "önceki"si başka ışıkları geri getirmesin; isi_uyari 15.1'e kadarki yedekte yok: ozellikler.yukselt yazar
    with tempfile.TemporaryDirectory(prefix="rgb_yedek_") as d:
        for a, v in y.fontlar.items():
            yol = os.path.join(d, a)
            with open(yol, "wb") as f:
                f.write(v)
            yazitipi.ekle(yol)
    animasyon = ayarlar.animasyon_dosyasi()
    if y.animasyon:
        os.makedirs(os.path.dirname(animasyon), exist_ok=True)
        with open(animasyon + ".tmp", "wb") as f:
            f.write(y.animasyon)
    if not ayarlar.save_settings(yeni):
        raise OSError("ayar dosyası yazılamadı")
    if y.animasyon:
        os.replace(animasyon + ".tmp", animasyon)
