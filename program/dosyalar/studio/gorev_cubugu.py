"""Görev çubuğu görünümü (Görev çubuğu sayfası): TranslucentTB'yi yönetir. Windows 11 görev çubuğunu değiştirmek
Explorer'ın içine kod yüklemeyi gerektirir; bunu TranslucentTB yapar, RGB Studio onun settings.json'ını okuyup yazar
(TranslucentTB dosyayı izler, değişiklik hemen uygulanır) ve programı açıp kapatır. Bilinmeyen anahtarlar korunur.

shortcut: yalnızca Microsoft Store sürümü; taşınabilir sürümün ayarı başka yerde, isteyen olursa yolu seçtir.

Bağlı olduğu modüller: yok
"""

import copy
import json
import os
import re
import subprocess
import sys

PAKET = "28017CharlesMilette.TranslucentTB_v826wp6bftszj"
EXE = "TranslucentTB.exe"
MAGAZA = "ms-windows-store://pdp/?ProductId=9PF4KZ2VN4W9"
TURLER = (("normal", "Normal"), ("opaque", "Düz renk"), ("clear", "Saydam"), ("blur", "Bulanık"), ("acrylic", "Akrilik"))
DURUMLAR = (("desktop_appearance", "Masaüstü"), ("visible_window_appearance", "Pencere açıkken"),
            ("maximized_window_appearance", "Pencere ekranı kaplayınca"), ("start_opened_appearance", "Başlat menüsü açıkken"),
            ("search_opened_appearance", "Arama açıkken"), ("task_view_opened_appearance", "Görev görünümü açıkken"),
            ("battery_saver_appearance", "Pil tasarrufu açıkken"))
KURALLI = ("visible_window_appearance", "maximized_window_appearance")
OLCUT = (("process_name", "Program"), ("window_title", "Pencere başlığı"), ("window_class", "Pencere sınıfı"))
KAYIT = ("trace", "debug", "info", "warn", "err", "critical", "off")
ANAHTARLAR = ("hide_tray", "disable_saving", "use_xaml_context_menu")
VARSAYILAN = {"accent": "normal", "color": "#00000000", "show_peek": True, "show_line": True, "blur_radius": 9.0}


def yol():
    d = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", PAKET)
    return os.path.join(d, "RoamingState", "settings.json") if os.path.isdir(d) else ""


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
    for k in ANAHTARLAR:
        if isinstance(yeni.get(k), bool):
            out[k] = yeni[k]
    if yeni.get("verbosity") in KAYIT:
        out["verbosity"] = yeni["verbosity"]
    dil = yeni.get("language")
    if dil == "":
        out.pop("language", None)               # Windows'un dili
    elif re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", str(dil or "")):
        out["language"] = dil
    return out


def _ayir(metin):
    """(başlık yorumu, ayar sözlüğü). Dosya BOM ve "// See https://…" satırıyla başlar."""
    i = metin.index("{")
    return metin[:i], json.loads(metin[i:])


def oku(p=None):
    with open(p or yol(), encoding="utf-8-sig") as f:
        return _ayir(f.read())[1]


def yaz(yeni, p=None):
    p = p or yol()
    with open(p, encoding="utf-8-sig") as f:
        bas, eski = _ayir(f.read())
    d = temizle(yeni, eski)
    veri = bas + json.dumps(d, ensure_ascii=False, indent=2) + "\n"
    with open(p, "w", encoding="utf-8-sig", newline="\n") as f:      # yerine yazılır: TranslucentTB dosyayı izliyor
        f.write(veri)
    return d


def durum():
    """Sayfanın durumu. ayar None: kurulu değil ya da henüz hiç açılmamış."""
    p, d = yol(), None
    hata = ""
    if p and os.path.isfile(p):
        try:
            d = temizle(oku(p), oku(p))
            for k, _ in DURUMLAR:                      # dosyada olmayan durumlar da sayfada görünsün
                d[k] = {**VARSAYILAN, **({} if k == "desktop_appearance" else {"enabled": False}), **(d.get(k) or {})}
            for k in KURALLI:
                d[k]["rules"] = {o: (d[k].get("rules") or {}).get(o) or {} for o, _ in OLCUT}
            d["ignored_windows"] = {o: (d.get("ignored_windows") or {}).get(o) or [] for o, _ in OLCUT}
        except (OSError, ValueError) as e:
            d, hata = None, f"TranslucentTB'nin ayar dosyası okunamadı: {e}"
    return {"kurulu": bool(p), "acik": bool(surecler()), "ayar": d, "hata": hata,
            "turler": [{"k": k, "ad": a} for k, a in TURLER], "durumlar": [list(x) for x in DURUMLAR], "kuralli": list(KURALLI),
            "olcutler": [{"k": k, "ad": a} for k, a in OLCUT], "kayitlar": list(KAYIT), "varsayilan": dict(VARSAYILAN)}


def baslat():
    if sys.platform == "win32" and yol() and not surecler():       # explorer üzerinden: yönetici hakkı aktarılmaz
        subprocess.Popen(["explorer.exe", rf"shell:AppsFolder\{PAKET}!TranslucentTB"])


def kapat():
    import psutil
    ps = surecler()
    subprocess.run(["taskkill", "/IM", EXE], capture_output=True, creationflags=0x08000000)     # önce kibarca: çubuğu eski hâline döndürsün
    for p in psutil.wait_procs(ps, timeout=3)[1]:
        p.kill()
