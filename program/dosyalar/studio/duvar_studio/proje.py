"""Duvar kağıdını Wallpaper Engine projesi olarak yazar, geri okur ve masaüstüne uygular."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import uuid
from ctypes import wintypes

from PIL import Image

from ..ayarlar import APP_DIR
from ..surec import surecler
from ..yazitipi import degisken
from .ekran import uzaklik
from .kutuphane import _icindeki, _proje, liste, we_klasoru

ARAYUZ = os.path.join(APP_DIR, "arayuz", "duvar")
RESIM = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".avif")
VIDEO = (".webm",)
CEVRILEN = (".mp4", ".m4v", ".mov")          # açılırken arayuz/duvar/video.js WebM'e çevirir
BAS = "window.TASARIM = "
SAYFA = """<!doctype html>
<html lang="tr"><meta charset="utf-8"><title>RGB Studio</title>
<style>html, body { margin: 0; height: 100%; overflow: hidden; background: #000; }</style>
<body><div id="sahne"></div>
<script src="tasarim.js"></script><script src="gercek-hava.js"></script><script src="ogeler.js"></script><script src="hava.js"></script><script src="net.js"></script><script src="cizim.js"></script><script>duvarKagidi();</script>
"""


def _yaz(yol, metin):
    """Yarım dosya kalmasın: önce yanına yazılır, sonra yerine geçer."""
    with open(yol + ".yeni", "w", encoding="utf-8") as f:
        f.write(metin)
    os.replace(yol + ".yeni", yol)


def web_hazirla(kaynak, sayfa, hedef):
    """İndirilen web duvar kağıdını hedef klasöre kopyalar ve sayfasına kopru.js'i ekler (aslına dokunulmaz)."""
    shutil.copytree(kaynak, hedef)
    yol = os.path.join(hedef, sayfa)
    with open(yol, "rb") as f:
        d = f.read()
    m = (re.search(rb"<head(\s[^>]*)?>", d, re.I) or re.search(rb"<html(\s[^>]*)?>", d, re.I) or re.search(rb"<!doctype[^>]*>", d, re.I))
    i = m.end() if m else 0
    with open(yol, "wb") as f:
        f.write(d[:i] + b'<script src="' + b"../" * sayfa.count("/") + b'ds-kopru.js"></script>' + d[i:])


def bizim_mi(klasor):
    return os.path.isfile(os.path.join(klasor, "tasarim.js"))


def hareketli_mi(yol):
    """GIF gibi birden çok kareli resim mi? (Netleştirme yalnızca ilk karesini gösterirdi.)"""
    try:
        with Image.open(yol) as im:
            return getattr(im, "is_animated", False)
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def resimler(t):
    """Tasarımın kendi dosyası olan parçaları: resim öğeleri ve öndeki katman."""
    return [o for o in t["ogeler"] if o.get("tur") == "resim"] + ([t["on"]] if t.get("on") else [])


def onizleme_yaz(klasor, kaynak):
    """kaynak (dosya yolu ya da açık dosya) -> preview.jpg; açılamıyorsa False: önizleme olmadan da çalışır."""
    try:
        with Image.open(kaynak) as im:
            im = im.convert("RGB")
            im.thumbnail((512, 512))
            im.save(os.path.join(klasor, "preview.jpg"), quality=88)
        return True
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def onizleme_ekle(klasor, kaynak):
    """Önizlemesiz kaydedilmiş duvar kağıdına sonradan önizleme koyar; tasarımına dokunmaz."""
    p = _proje(klasor)
    if p and onizleme_yaz(klasor, kaynak):
        _yaz(os.path.join(klasor, "project.json"), json.dumps({**p, "preview": "preview.jpg"}, ensure_ascii=False, indent=1))


def _yanina(klasor, on, kaynak):
    """Dosyayı duvar kağıdının klasörüne kopyalar, yeni adını döndürür. Adı içeriğinden: aynı dosya bir kez durur, değişmeyen yeniden yazılmaz."""
    with open(kaynak, "rb") as f:
        ad = on + hashlib.sha1(f.read()).hexdigest()[:12] + os.path.splitext(kaynak)[1].lower()
    if not os.path.isfile(os.path.join(klasor, ad)):
        shutil.copyfile(kaynak, os.path.join(klasor, ad))
    return ad


def kaydet(tasarim, arka, klasor=None, kok=None, ekler=None, kare=None, fontlar=None):
    """tasarim + arka plan (dosya; web ise web_hazirla'nın klasörü) -> proje klasörü. klasor verilmezse yeni klasör açılır; verilirse yalnızca bizimkinin üstüne yazar.
    ekler: {kimlik: dosya}, resim öğelerinin ve öndeki katmanın dosyaları. kare: sayfanın çektiği önizleme (açık dosya); Python video karesi okuyamaz.
    fontlar: {ad: dosya}, programa eklenmiş yazı tipleri; Wallpaper Engine programın klasörünü göremez, kullanılanlar yanına kopyalanır."""
    if klasor is None or not os.path.isdir(klasor):         # açıkken Wallpaper Engine'den silinmiş olabilir
        kok = kok or os.path.join(we_klasoru(), "projects", "myprojects")
        klasor = os.path.join(kok, "duvar-studio-" + uuid.uuid4().hex[:8])
        os.makedirs(klasor)
    elif not bizim_mi(klasor):
        raise ValueError("Bu klasör Duvar Kağıdı sayfasının değil; üstüne yazılmadı.")
    uz = os.path.splitext(arka)[1].lower()
    if os.path.normcase(os.path.dirname(os.path.abspath(arka))) == os.path.normcase(os.path.abspath(klasor)):
        ad = os.path.basename(arka)
    else:                                                   # her görsel yeni adla: eskisi masaüstünde açık (kilitli) olabilir
        ad = "arka-" + uuid.uuid4().hex[:8] + uz
        (shutil.copytree if os.path.isdir(arka) else shutil.copyfile)(arka, os.path.join(klasor, ad))
    web = os.path.isdir(arka)
    t = json.loads(json.dumps(tasarim))
    t["arka"]["dosya"] = ad + "/" + t["arka"]["sayfa"] if web else ad
    t["arka"]["tur"] = "web" if web else "video" if uz in VIDEO else "resim"
    for r in resimler(t):
        r.pop("adres", None)
        r["dosya"] = _yanina(klasor, "ek-", (ekler or {})[r.pop("kimlik")])
    t["fontlar"] = []
    for font in sorted({str(o.get("font")) for o in t["ogeler"]} & set(fontlar or {})):      # tasarımdan gelen ad yalnızca sözlükte aranır, yol olarak kullanılmaz
        try:
            t["fontlar"].append([font, _yanina(klasor, "font-", fontlar[font]), degisken(fontlar[font])])
        except OSError:
            pass                                            # dosya silinmiş: yazı Segoe UI ile çıkar
    kalan = {ad, *(r["dosya"] for r in resimler(t)), *(f[1] for f in t["fontlar"])}
    p = {"file": "index.html", "title": str(t.get("ad") or "Duvar kağıdım"), "type": "web",
         "general": {"supportsaudioprocessing": True, "properties": {}}}
    gorsel = os.path.join(klasor, ad) if uz in RESIM else ""
    if web:
        shutil.copyfile(os.path.join(ARAYUZ, "kopru.js"), os.path.join(klasor, ad, "ds-kopru.js"))
        gorsel = _icindeki(os.path.join(klasor, ad), _proje(os.path.join(klasor, ad)).get("preview"))
    if any(k and onizleme_yaz(klasor, k) for k in (kare, gorsel)):
        p["preview"] = "preview.jpg"
    for js in ("cizim.js", "hava.js", "net.js", "ogeler.js", "../gercek-hava.js"):
        shutil.copyfile(os.path.join(ARAYUZ, js), os.path.join(klasor, os.path.basename(js)))
    if web:                                                 # Wallpaper Engine çerçevede yerel sayfa açtırmaz: metni cizim.js yazar
        with open(os.path.join(klasor, t["arka"]["dosya"]), encoding="utf-8", errors="replace") as f:
            _yaz(os.path.join(klasor, "web.js"), "window.WEB_SAYFA = " + json.dumps(f.read(), ensure_ascii=False) + ";\n")
    _yaz(os.path.join(klasor, "index.html"), SAYFA.replace("<script", '<script src="web.js"></script><script', 1) if web else SAYFA)
    _yaz(os.path.join(klasor, "project.json"), json.dumps(p, ensure_ascii=False, indent=1))
    _yaz(os.path.join(klasor, "tasarim.js"), BAS + json.dumps(t, ensure_ascii=False) + ";\n")
    for eski in os.listdir(klasor):
        if eski.startswith(("arka-", "ek-", "font-")) and eski not in kalan:
            eski = os.path.join(klasor, eski)
            try:
                (shutil.rmtree if os.path.isdir(eski) else os.remove)(eski)
            except OSError:
                pass                                        # masaüstünde açık: sonraki kayıtta silinir
    return klasor


def oku(klasor):
    """(tasarim, arka plan dosyasının yolu; web ise klasörünün yolu)."""
    try:
        with open(os.path.join(klasor, "tasarim.js"), encoding="utf-8") as f:
            t = json.loads(f.read().removeprefix(BAS).rstrip().rstrip(";"))
        web = t["arka"].get("tur") == "web"
        arka = os.path.join(klasor, os.path.basename(t["arka"]["dosya"].split("/")[0]))
        t["ogeler"], t["ekranlar"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ValueError("Bu duvar kağıdının tasarım dosyası bozuk.") from e
    if not (os.path.isdir(arka) if web else os.path.isfile(arka)):
        raise ValueError("Bu duvar kağıdının arka plan dosyası silinmiş.")
    return t, arka


def ozet(klasor):
    """(ekran sayısı, arka plan dosyası; web ise ""); bizim değilse ya da bozuksa (0, "")."""
    try:
        t, arka = oku(klasor)
        return len(t["ekranlar"]), "" if t["arka"]["tur"] == "web" else arka
    except (ValueError, TypeError, KeyError):
        return 0, ""


def uygun(ekranlar, acik, son):
    """Bağlı ekranlara en uygun kayıtlı tasarımın klasörü; bu sayıda ekranı olan yoksa "". son: bu dizilişte en son kullanılanın adı, duruyorsa odur.
    Değilse ekranların yeri ve boyu en yakın olan; eşitse açık olanla aynı adı taşıyan, sonra en yeni kaydedilen."""
    ad, adaylar = _proje(acik).get("title"), []
    for d in liste():
        if d["tur"] != "bizim" or ozet(d["klasor"])[0] != len(ekranlar):
            continue
        if os.path.basename(d["klasor"]) == son:
            return d["klasor"]
        try:
            fark = uzaklik(ekranlar, oku(d["klasor"])[0]["ekranlar"])
        except (KeyError, TypeError, ZeroDivisionError):
            continue
        adaylar.append((fark, d["ad"] != ad, -os.path.getmtime(os.path.join(d["klasor"], "tasarim.js")), d["klasor"]))
    return min(adaylar)[3] if adaylar else ""


def we_ayari(we=None):
    """Wallpaper Engine'in masaüstü ayarı (layout, selectedwallpapers); okunamazsa None."""
    try:
        with open(os.path.join(we or we_klasoru(), "config.json"), encoding="utf-8-sig") as f:
            c = json.load(f)
        c = c.get(os.environ.get("USERNAME", "")) or next(v for v in c.values() if isinstance(v, dict) and "general" in v)
        c = c["general"]["wallpaperconfig"]
        return c if isinstance(c, dict) else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None


def duzen(we=None):
    """Wallpaper Engine'in ekran düzeni: 0 ekran başına, 1 tek duvar kağıdını uzat, 2 kopyala; okunamazsa None."""
    c = we_ayari(we)
    return c["layout"] or 0 if c and "layout" in c else None


def acik_mi():
    return bool(surecler("wallpaper64.exe"))


def masaustunde_mi(klasor):
    """Wallpaper Engine'de seçili mi? Tek duvar kağıdı uzatılırken yalnızca Monitor0 geçerlidir, ötekiler eskiden kalmadır."""
    c = we_ayari() or {}
    s = c.get("selectedwallpapers") or {}
    secili = [s.get("Monitor0")] if c.get("layout") else s.values()
    ayni = lambda yol: os.path.normcase(os.path.normpath(yol))
    return any(isinstance(m, dict) and isinstance(m.get("file"), str) and ayni(os.path.dirname(m["file"])) == ayni(klasor) for m in secili)


class _Islem(ctypes.Structure):             # SHFILEOPSTRUCTW
    _fields_ = [("pencere", wintypes.HWND), ("is_", wintypes.UINT), ("kaynak", wintypes.LPCWSTR), ("hedef", wintypes.LPCWSTR), ("bayrak", ctypes.c_uint16),
                ("vazgecildi", wintypes.BOOL), ("adlar", ctypes.c_void_p), ("baslik", wintypes.LPCWSTR)]


def cope_at(klasor):
    """Klasörü Geri Dönüşüm Kutusu'na taşır; kutuya sığmıyorsa kalıcı silmeden önce Windows sorar."""
    # FO_DELETE; FOF_SILENT | NOCONFIRMATION | ALLOWUNDO | NOERRORUI | WANTNUKEWARNING. Yol listesi çift sıfırla biter.
    i = _Islem(is_=3, kaynak=os.path.abspath(klasor) + "\0", bayrak=0x4 | 0x10 | 0x40 | 0x400 | 0x4000)
    if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(i)) or i.vazgecildi or os.path.exists(klasor):
        raise OSError("Silinemedi. Dosyaları başka bir program kullanıyor olabilir.")


def uygula(klasor):
    subprocess.Popen([os.path.join(we_klasoru(), "wallpaper64.exe"), "-control", "openWallpaper", "-file",
                      os.path.join(klasor, "project.json")])
