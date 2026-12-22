"""Görev çubuğu görünümü (Görev çubuğu sayfası): TranslucentTB'yi yönetir. Windows 11 görev çubuğunu değiştirmek
Explorer'ın içine kod yüklemeyi gerektirir; bunu TranslucentTB yapar (GPL-3.0, ayrı program). Taşınabilir sürümü
`translucenttb/` klasöründe zip olarak gelir (13.21); ilk açılışta runtime/TranslucentTB'ye açılır: güncelleme
çalışan programın dosyalarına takılmasın. RGB Studio onun settings.json'ını okuyup yazar (TranslucentTB dosyayı
izler, değişiklik hemen uygulanır), RGB Studio ile açıp kapatır. Bilinmeyen anahtarlar korunur.

Bağlı olduğu modüller: ayarlar (APP_DIR)
"""

import copy
import json
import os
import re
import subprocess
import sys
import zipfile

from .ayarlar import APP_DIR

EXE = "TranslucentTB.exe"
SURUM = "2026.4"                  # yeni sürüm koyunca translucenttb/KAYNAK.txt de değişir
ZIP = os.path.join(APP_DIR, "translucenttb", "TranslucentTB-portable-x64.zip")
KLASOR = os.path.join(APP_DIR, "runtime", "TranslucentTB")
MAGAZA_AYARI = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", "28017CharlesMilette.TranslucentTB_v826wp6bftszj",
                            "RoamingState", "settings.json")       # 13.20'de Store sürümü kullanılıyordu: ayarı bir kez alınır
LISANS = os.path.join(APP_DIR, "translucenttb", "LICENSE.md")
KAYNAK = f"https://github.com/TranslucentTB/TranslucentTB/tree/{SURUM}"
TURLER = (("normal", "Normal"), ("opaque", "Düz renk"), ("clear", "Saydam"), ("blur", "Bulanık"), ("acrylic", "Akrilik"))
DURUMLAR = (("desktop_appearance", "Masaüstü"), ("visible_window_appearance", "Pencere açıkken"),
            ("maximized_window_appearance", "Pencere ekranı kaplayınca"), ("start_opened_appearance", "Başlat menüsü açıkken"),
            ("search_opened_appearance", "Arama açıkken"), ("task_view_opened_appearance", "Görev görünümü açıkken"),
            ("battery_saver_appearance", "Pil tasarrufu açıkken"))
KURALLI = ("visible_window_appearance", "maximized_window_appearance")
OLCUT = (("process_name", "Program"), ("window_title", "Pencere başlığı"), ("window_class", "Pencere sınıfı"))
VARSAYILAN = {"accent": "normal", "color": "#00000000", "show_peek": True, "show_line": True, "blur_radius": 9.0}


def yol():
    return os.path.join(KLASOR, "settings.json")


def hazirla():
    """Paketi runtime'a açar (dosya yoksa ya da sürümü değiştiyse) ve ayar dosyası yoksa yazar."""
    with zipfile.ZipFile(ZIP) as z:
        for i in z.infolist():
            hedef = os.path.join(KLASOR, *i.filename.replace("\\", "/").split("/"))
            if not i.is_dir() and not (os.path.isfile(hedef) and os.path.getsize(hedef) == i.file_size):
                z.extract(i, KLASOR)
    if not os.path.isfile(yol()):
        try:
            d = oku(MAGAZA_AYARI)
        except (OSError, ValueError):
            d = {"desktop_appearance": {**VARSAYILAN, "accent": "clear"}}
        _dosyaya(yol(), "// See https://TranslucentTB.github.io/config for more information\n", {**d, "hide_tray": True})


def surecler():
    try:
        import psutil
        return [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == EXE.lower()]
    except Exception:
        return []


def _gorunum(g, eski=None, ek=()):
    """Bir durumun görünümü: tanınan alanlar doğrulanır, ötekiler eskisinden korunur."""
    g, out = g if isinstance(g, dict) else {}, {**VARSAYILAN, **(eski or {})}
    if g.get("accent") in dict(TURLER):
        out["accent"] = g["accent"]
    renk = str(g.get("color") or "")
    if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", renk):
        out["color"] = (renk if len(renk) == 9 else renk + "ff").upper()
    for k in ("show_peek", "show_line", *ek):
        if isinstance(g.get(k), bool):
            out[k] = g[k]
    if isinstance(g.get("blur_radius"), (int, float)):
        out["blur_radius"] = float(max(0, min(750, g["blur_radius"])))
    return out


def temizle(yeni, eski):
    """Sayfadan gelen ayarı doğrulayıp eski dosyanın üstüne işler."""
    yeni, out = yeni if isinstance(yeni, dict) else {}, copy.deepcopy(eski)
    for k, _ in DURUMLAR:
        if not isinstance(yeni.get(k), dict):
            continue
        onceki = out.get(k) or {}
        out[k] = _gorunum(yeni[k], onceki, () if k == "desktop_appearance" else ("enabled",))
        if k in KURALLI and isinstance(yeni[k].get("rules"), dict):
            kurallar = {}
            for o, _ in OLCUT:
                kurallar[o] = {}
                for ad, g in (yeni[k]["rules"].get(o) or {}).items():
                    ad = str(ad).strip()
                    if not ad or not isinstance(g, dict):
                        continue
                    kurallar[o][ad] = _gorunum(g)
                    if isinstance(g.get("inactive"), dict):
                        kurallar[o][ad]["inactive"] = _gorunum(g["inactive"])
            out[k]["rules"] = kurallar
    if isinstance(yeni.get("ignored_windows"), dict):
        out["ignored_windows"] = {o: sorted({str(x).strip() for x in yeni["ignored_windows"].get(o) or [] if str(x).strip()}) for o, _ in OLCUT}
    out["hide_tray"] = True
    return out


def _ayir(metin):
    """(başlık yorumu, ayar sözlüğü). Dosya BOM ve "// See https://…" satırıyla başlar."""
    i = metin.index("{")
    return metin[:i], json.loads(metin[i:])


def oku(p=None):
    with open(p or yol(), encoding="utf-8-sig") as f:
        return _ayir(f.read())[1]


def _dosyaya(p, bas, d):
    with open(p, "w", encoding="utf-8-sig", newline="\n") as f:      # yerine yazılır: TranslucentTB dosyayı izliyor
        f.write(bas + json.dumps(d, ensure_ascii=False, indent=2) + "\n")


def yaz(yeni, p=None):
    p = p or yol()
    with open(p, encoding="utf-8-sig") as f:
        bas, eski = _ayir(f.read())
    d = temizle(yeni, eski)
    _dosyaya(p, bas, d)
    return d


def renkler(ayar):
    """{durum: rengi}: renk uyumu boyamadan önce saklanır."""
    return {k: ayar[k].get("color") or VARSAYILAN["color"] for k, _ in DURUMLAR if isinstance(ayar.get(k), dict)}


def boya(ayar, renk, asil):
    """Durumların rengi değişmiş yeni ayar; saydamlık asıl renkten gelir, tam saydamsa hafif boyanır (40 = %25), yoksa renk
    görünmez. "Normal" durumlara ve programa özel kurallara dokunulmaz. renk None: asıl renkler geri gelir."""
    out = copy.deepcopy(ayar)
    for k, eski in renkler(ayar).items():
        eski = asil.get(k, eski)
        if renk is None:
            out[k].update({"color": eski} if "color" in out[k] or eski != VARSAYILAN["color"] else {})
        elif out[k].get("accent", "normal") != "normal":
            saydam = eski[7:] or "FF"
            out[k]["color"] = (renk[:7] + ("40" if saydam == "00" else saydam)).upper()
    return out


def degistir(ayar):
    """Hazır ayarı başlık yorumunu koruyarak yazar; içerik aynıysa dosyaya dokunmaz (TranslucentTB izliyor)."""
    with open(yol(), encoding="utf-8-sig") as f:
        bas, eski = _ayir(f.read())
    if ayar != eski:
        _dosyaya(yol(), bas, ayar)


def durum():
    """Sayfanın durumu. ayar None: dosya okunamadı (nedeni hata'da)."""
    p, d = yol(), None
    hata = ""
    try:
        if not os.path.isfile(p):
            hazirla()
        d = temizle(oku(p), oku(p))
        for k, _ in DURUMLAR:                      # dosyada olmayan durumlar da sayfada görünsün
            d[k] = {**VARSAYILAN, **({} if k == "desktop_appearance" else {"enabled": False}), **(d.get(k) or {})}
        for k in KURALLI:
            d[k]["rules"] = {o: (d[k].get("rules") or {}).get(o) or {} for o, _ in OLCUT}
        d["ignored_windows"] = {o: (d.get("ignored_windows") or {}).get(o) or [] for o, _ in OLCUT}
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        d, hata = None, f"Görev çubuğu ayarı okunamadı: {e}"
    return {"surum": SURUM, "acik": any(_bizim(p) for p in surecler()), "ayar": d, "hata": hata,
            "turler": [{"k": k, "ad": a} for k, a in TURLER], "durumlar": [list(x) for x in DURUMLAR], "kuralli": list(KURALLI),
            "olcutler": [{"k": k, "ad": a} for k, a in OLCUT], "varsayilan": dict(VARSAYILAN)}


def _bizim(p):
    """Bu süreç RGB Studio'nun açtığı kopya mı (Store'dan kurulan değil)?"""
    try:
        return os.path.normcase(p.exe()) == os.path.normcase(os.path.join(KLASOR, EXE))
    except Exception:
        return False


def baslat():
    """Bizim kopyayı açar. Store sürümü açıksa önce o kapatılır: aynı anda yalnızca biri çalışabilir."""
    if sys.platform != "win32":
        return
    acik = surecler()
    if any(_bizim(p) for p in acik):
        return
    if acik:
        kapat()
    hazirla()
    subprocess.Popen(["explorer.exe", os.path.join(KLASOR, EXE)])       # explorer üzerinden: yönetici hakkı aktarılmaz


def kapat():
    import psutil
    ps = surecler()
    if not ps:
        return
    subprocess.run(["taskkill", "/IM", EXE], capture_output=True, creationflags=0x08000000)     # önce kibarca: çubuğu eski hâline döndürsün
    for p in psutil.wait_procs(ps, timeout=3)[1]:
        p.kill()
