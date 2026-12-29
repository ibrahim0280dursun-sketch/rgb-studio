"""Temalar: 12 temel renk ("#rrggbb" ya da şeffaflıkla "#rrggbbaa") ve görünüm ayarları; Kopru._css stil.css değişkenlerine çevirir.
Tema arayüzün bütün görünümünü taşır: köşeler, animasyonlar, yazı tipi, arka plan (UI_NUMS, UI_CHOICES), kullanıcının düğme ve kaydırıcı tasarımları (TASARIMLAR).

Bağlı olduğu modüller: yok
"""

import re


# ----------------------------------------------------------------------------
# Temalar
# ----------------------------------------------------------------------------
# "heading" artık çizilmez ve düzenleyicide görünmez; eski sürümler onsuz temayı 13.19 öncesi sayıp bozduğu için kodda kalır
THEME_KEYS = (("bg", "Arka plan"), ("card", "Kart"), ("surface", "Yüzey"), ("line", "Çizgi"),
              ("button", "Düğme"), ("button_hover", "Üzerine gelince"),
              ("accent", "Vurgu"), ("accent2", "İkinci vurgu"), ("heading", "Başlık zemini"), ("text", "Yazı"),
              ("danger", "Sil / vazgeç"), ("success", "Kaydet / onay"))
BUILTIN_THEMES = {   # alfabetik
    "Aydınlık": {"bg": "#eceef4", "card": "#ffffff40", "surface": "#e4e7ef", "line": "#c9cfdc",
                 "accent": "#6d4aff", "accent2": "#38bdf8", "heading": "#6d4aff33", "text": "#1b1f2e", "danger": "#d63a3a", "success": "#1f9d55"},
    "Cam": {"bg": "#0a1120", "card": "#16243a59", "surface": "#1b2b45", "line": "#ffffff2e",
            "accent": "#2f8fe0", "accent2": "#a78bfa", "heading": "#2f8fe033", "text": "#eaf4ff", "danger": "#e0525c", "success": "#2aa66c",
            "kart_tasarim": "cam", "baslik_yer": "orta", "kart_kose": 80, "dugme_kose": 60, "bulaniklik": 20, "arkaplan": "aurora", "ustune": "isilda", "cubuk": "cam", "surgu": "cam"},
    "Fütüristik": {"bg": "#05080f", "card": "#0a1626a6", "surface": "#0f2036", "line": "#1c4a6e",
                   "accent": "#0b84d8", "accent2": "#22e3ff", "heading": "#0b84d833", "text": "#dff6ff", "danger": "#e0405e", "success": "#17a673",
                   "kart_tasarim": "futuristik", "baslik_tasarim": "gosterge", "kart_kose": 30, "dugme_kose": 0, "font": "Bahnschrift", "ustune": "supur", "basinca": "flas", "cubuk": "neon", "surgu": "neon"},
    "Karanlık": {"bg": "#0e1014", "card": "#16191f40", "surface": "#1f232b", "line": "#2d333d",
                 "accent": "#3b82f6", "accent2": "#38bdf8", "heading": "#3b82f633", "text": "#e6e9ef", "danger": "#d9443f", "success": "#22a35a"},
    "Minimal": {"bg": "#141416", "card": "#1d1d20cc", "surface": "#26262a", "line": "#3d3d44",
                "accent": "#787884", "accent2": "#c8c8d0", "heading": "#78788433", "text": "#ededf0", "danger": "#c9484d", "success": "#3f9468",
                "kart_tasarim": "minimal", "kart_kose": 0, "dugme_kose": 0, "bulaniklik": 0, "hover": 8, "press": 12, "ustune": "altcizgi", "basinca": "bas", "cubuk": "ince", "surgu": "ince"},
    "Mor": {"bg": "#0d0817", "card": "#170f2640", "surface": "#21163a", "line": "#33245a",
            "accent": "#8b5cf6", "accent2": "#38bdf8", "heading": "#8b5cf633", "text": "#f1ebff", "danger": "#d7434f", "success": "#2fa36b"},
}
# Düğme davranışı (temayla birlikte saklanır, tema düzenleyiciden ayarlanır): (anahtar, ad, en az, en çok, varsayılan)
THEME_OPTS = (("anim_ms", "Animasyon süresi (ms, 0 = kapalı)", 0, 400, 140),
              ("hover", "Üzerine gelince parlama (%)", 0, 100, 18),
              ("press", "Tıklayınca koyulaşma (%)", 0, 100, 22),
              ("outline", "Düğme çerçevesi (px)", 0, 6, 1))
# Öteki görünüm ayarları: (anahtar, en az, en çok, varsayılan) ve (anahtar, seçenekler; ilki varsayılan)
# yazi_boy, baslik_boy: 14 px'in yüzdesi (ortak.css --yazi-boyu); Tema sayfası piksel gösterir
# basinca_ms: tıklama animasyonunun süresi (anim_ms üzerine gelmeninki); ustune_enuzun: tekrarlayan animasyon kaç saniye sürer, 0 = sınırsız
UI_NUMS = (("basinca_ms", 0, 400, 140), ("ustune_enuzun", 0, 30, 3), ("dugme_kose", 0, 100, 14), ("kart_kose", 0, 100, 27), ("gorunurluk", 10, 100, 40), ("bulaniklik", 0, 30, 14),
           ("yazi_boy", 70, 130, 100), ("yazi_kalin", 100, 900, 400), ("baslik_boy", 70, 160, 100), ("baslik_kalin", 100, 900, 700))
# animasyon şekli -> CSS zamanlama eğrisi; "initial": değişken boş sayılır, ortak.css'teki animasyonun kendi eğrisi kullanılır
EGRILER = {"kendi": "initial", "duz": "linear", "yumusak": "ease-in-out", "hizlanan": "ease-in", "yavaslayan": "ease-out", "keskin": "cubic-bezier(.9, 0, .1, 1)",
           "yayli": "cubic-bezier(.34, 1.8, .64, 1)", "gerilen": "cubic-bezier(.36, 0, .66, -.8)", "esnek": "cubic-bezier(.68, -.6, .32, 1.6)", "adimli": "steps(4)",
           "sekerek": "linear(0, .06, .25, .56, 1 36%, .81, .75, .81, 1 73%, .94, 1 91%, .98, 1)",
           "salinarak": "linear(0, .5 9%, 1.25 20%, 1.32 25%, .9 40%, .87 45%, 1.05 60%, 1.06 65%, .98 80%, 1)",
           "inis": "cubic-bezier(.16, 1, .3, 1)", "ani": "cubic-bezier(.05, .95, .1, 1)", "agir": "cubic-bezier(.75, 0, .9, .3)", "ipeksi": "cubic-bezier(.65, 0, .35, 1)", "cokadimli": "steps(10)"}
DONGU = {"nabiz": 6, "zipla": 5, "gokkusagi": 14}       # durmadan tekrarlayanlar: bir tur kaç anim_ms sürer
CUBUKLAR = ("klasik", "neon", "hap", "ince", "cam", "cizgili", "noktali", "basamak", "kabartma", "halka", "elmas", "isi")
# Animasyonlar: yer -> (hareketler, varsayılanı {"h": hareket, "t": tür, "ms": süre, "e": eğri}); çizimleri arayuz/hareket.css, adları hareket.js
_GELIS = ("yuksel", "alcal", "yandan", "buyu", "cevir", "acil", "yerinde", "yok")
_PERDE = ("tv", "buyu", "yuksel", "perde", "daire", "kesik", "tarama", "bozulma", "netles", "kapi", "logo", "isik", "rastgele", "yok")
_dortlu = lambda h, t, ms, e: {"h": h, "t": t, "ms": ms, "e": e}
ANIM = {"sayfa": (("kay", "terskay", "alttan", "ustten", "yakin", "uzak", "kup", "cevir", "yaprak", "daire", "perde", "capraz", "jaluzi", "bozulma", "yerinde", "elmas", "yildiz", "saat", "noktalar",
                   "girdap", "sarkac", "deste", "akordeon", "dusus", "kapak", "rastgele", "yok"), _dortlu("kay", "ikisi", 380, "inis")),
        "acilis": (_PERDE, _dortlu("isik", "yok", 1000, "ipeksi")), "kapanis": (_PERDE, _dortlu("tv", "yok", 450, "ipeksi")),
        "kart": (_GELIS, _dortlu("yuksel", "gel", 420, "inis")), "pencere": (_GELIS, _dortlu("buyu", "ikisi", 220, "inis")), "menu": (_GELIS, _dortlu("acil", "ikisi", 160, "inis")),
        "panel": (_GELIS, _dortlu("alcal", "gel", 260, "inis")), "bildirim": (_GELIS, _dortlu("yandan", "gel", 320, "inis"))}
# hazır temaların kendi animasyonları; yazılmayan yer varsayılanda kalır
for _ad, _anim in {
    "Cam": {"sayfa": _dortlu("yakin", "bulanik", 420, "inis"), "acilis": _dortlu("netles", "yok", 900, "ipeksi"), "kapanis": _dortlu("netles", "yok", 420, "ipeksi"),
            "kart": _dortlu("buyu", "bulanik", 460, "inis"), "pencere": _dortlu("buyu", "bulanik", 240, "inis")},
    "Fütüristik": {"sayfa": _dortlu("jaluzi", "vurgu", 440, "ipeksi"), "acilis": _dortlu("tarama", "yok", 900, "ipeksi"), "kapanis": _dortlu("bozulma", "yok", 420, "ipeksi"),
                   "kart": _dortlu("acil", "gel", 360, "ani"), "pencere": _dortlu("acil", "parla", 240, "ani"), "bildirim": _dortlu("yandan", "parla", 320, "ani")},
    "Minimal": {"sayfa": _dortlu("yerinde", "ikisi", 240, "yumusak"), "acilis": _dortlu("buyu", "gel", 420, "inis"), "kapanis": _dortlu("buyu", "git", 260, "yumusak"),
                "kart": _dortlu("yerinde", "gel", 260, "yumusak"), "pencere": _dortlu("yerinde", "ikisi", 160, "yumusak"), "panel": _dortlu("yerinde", "gel", 180, "yumusak"), "bildirim": _dortlu("yerinde", "gel", 200, "yumusak")},
}.items():
    BUILTIN_THEMES[_ad]["anim"] = {yer: _anim.get(yer, ilk) for yer, (_, ilk) in ANIM.items()}
TURLER = ("yok", "gel", "git", "ikisi", "karar", "beyaz", "bulanik", "parla", "vurgu", "gri", "renk", "negatif", "film")
ANIM_MS = (100, 1500)
# geçişi ayrı seçilebilen sayfalar: PC'ninkiler (uygulama.PAGES), sonra telefonunkiler
SAYFALAR = ("modlar", "isiklar", "ses", "fan", "cihazlar", "tuslar", "sunucu", "duvar", "gorev", "tema", "telefon", "sistem", "fare", "ekran", "kip", "isik", "pc")
KARTLAR = ("klasik", "cam", "minimal", "futuristik", "neon", "kosebent", "piksel", "kabartma", "katmanli", "cift", "gecisli", "bilet", "bant", "kesikli", "teknik")      # çizimleri: cizim.css
BASLIKLAR = ("sade", "altcizgi", "serit", "cubuk", "etiket", "parantez", "neon", "gecisli", "gosterge", "kanatli", "kesik", "noktali", "cerceveli", "fosforlu", "golgeli")
UI_CHOICES = (("ustune", ("yuksel", "buyu", "isilda", "supur", "dol", "cerceve", "nabiz", "salla", "egil", "altcizgi", "golge", "ucboyut", "zipla", "gokkusagi", "yok")),
              ("basinca", ("kucul", "bas", "sisir", "cevir", "halka", "dalga", "yaylan", "titre", "flas", "gom", "don", "sek", "negatif", "tara", "yok")),
              ("ustune_sekil", tuple(EGRILER)), ("basinca_sekil", tuple(EGRILER)),
              ("arkaplan", ("duz", "aurora", "spektrum", "we")),
              ("cubuk", CUBUKLAR),       # dikey: sayfaların kaydırma çubuğu
              ("surgu", CUBUKLAR),       # yatay: yüzde kaydırıcıları
              ("kart_tasarim", KARTLAR), ("baslik_tasarim", BASLIKLAR), ("baslik_yer", ("sol", "orta", "sag")),
              ("yazi_italik", ("normal", "italic")), ("baslik_italik", ("normal", "italic")),
              # kullanıcının kendi düğmesi ("kendi") seçiliyken bu özellikler ondan mı gelir, temadan mı
              ("kendi_renk", ("tasarim", "tema")), ("kendi_kose", ("tasarim", "tema")), ("kendi_hareket", ("tasarim", "tema")))
# kullanıcının HTML ve CSS ile eklediği tasarımlar: temadaki anahtar -> eklenenlerin listesinin ayarı
TASARIMLAR = {"kendi": "kendi_dugmeler", "kendi_yatay": "kendi_yataylar", "kendi_dikey": "kendi_dikeyler"}
# telefonda ayrı değer alabilen ayarlar (Tema sayfası > "PC + mobil"): temadaki "mobil" yalnızca ayrılanları tutar
MOBIL = ("font", "yazi_boy", "yazi_kalin", "yazi_italik", "baslik_font", "baslik_boy", "baslik_kalin", "baslik_italik", "dugme_kose", "kart_kose", "outline", "ustune", "hover", "basinca", "press", "anim_ms", "ustune_sekil", "ustune_enuzun", "basinca_ms", "basinca_sekil", "cubuk", "surgu",
         "kart_tasarim", "baslik_tasarim", "baslik_yer", "anim", "anim_sayfa", *TASARIMLAR, "kendi_renk", "kendi_kose", "kendi_hareket")
DUGME_SINIR = {"ad": 40, "html": 4000, "css": 20000}
DEFAULT_FONT = "Segoe UI"
COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?")
FONT_RE = re.compile(r"[\w .,+&()-]{1,60}")          # CSS'e tırnak içinde yazılır: tırnak, ters bölü, ; olamaz


def dugme_temizle(d):
    """Kullanıcının düğme ya da kaydırıcı tasarımı {"ad", "html", "css"}: tür ve boy denetimi; geçersizse None.
    İçerik burada güvenli sayılmaz: sayfa her kullanımda ayıklar (gorunum.js: kendiKur, surguKur)."""
    if not isinstance(d, dict) or not all(isinstance(d.get(k), str) and len(d[k]) <= n and "\0" not in d[k] for k, n in DUGME_SINIR.items()):
        return None
    out = {k: d[k].strip() for k in DUGME_SINIR}
    return out if all(out.values()) else None


def _karistir(renk, oteki, oran):
    return "#" + "".join(f"{round(a + (b - a) * oran):02x}" for a, b in zip(hex_to_rgb(renk[:7]), hex_to_rgb(oteki[:7])))


def anim_temizle(d, yer):
    """Bir yerin animasyonu, her zaman tam dörtlü: bilinmeyen ya da bozuk değer o yerin varsayılanına döner, süre sınıra çekilir."""
    hareketler, ilk = ANIM[yer]
    d = d if isinstance(d, dict) else {}
    out = {k: d[k] if d.get(k) in izinli else ilk[k] for k, izinli in (("h", hareketler), ("t", TURLER), ("e", tuple(EGRILER)[1:]))}      # "kendi" yalnızca düğmeler için
    try:
        out["ms"] = int(max(ANIM_MS[0], min(ANIM_MS[1], float(d["ms"]))))
    except (KeyError, TypeError, ValueError, OverflowError):
        out["ms"] = ilk["ms"]
    return out


def theme_full(colors):
    """Temayı doğrular ve eksiklerini tamamlar: eksik / bozuk renkler Mor temadan, ayarlar varsayılanlardan.
    13.19 öncesinin temaları (başlık rengi yok) bugünkü görünümlerini koruyacak biçimde çevrilir."""
    c = dict(colors or {})
    if "heading" not in c:
        if "outline" in c:                     # HTML'de çerçeve 2 px ince çiziliyordu; artık yazan değer çizilir
            try:
                c["outline"] = max(min(1, int(c["outline"])), int(c["outline"]) - 2)
            except (TypeError, ValueError):
                pass
        for k, alfa in (("card", "40"), ("line", "59")):       # HTML'de cam gibiydiler: bu iki renk kullanılmıyordu
            if len(str(c.get(k) or "")) == 7:
                c[k] += alfa
    mobil = dict(c["mobil"]) if isinstance(c.get("mobil"), dict) else {}
    if "basinca_ms" not in c:                  # eski tema: tek süre ikisine de geçerliydi
        for x in (c, mobil):
            if "anim_ms" in x:
                x["basinca_ms"] = x["anim_ms"]
    ok = lambda k: COLOR_RE.fullmatch(str(c.get(k) or ""))
    if not ok("heading") and ok("accent"):
        c["heading"] = c["accent"][:7] + "33"
    out = {k: c[k] if ok(k) else BUILTIN_THEMES["Mor"].get(k) for k, _ in THEME_KEYS}
    # düğme rengi olmayan tema (hazırlar ve eskiler): yüzeyden ayrışan, şeffaf olmayan bir ton
    out["button"] = out["button"] or _karistir(out["surface"], out["text"], .10)
    out["button_hover"] = out["button_hover"] or _karistir(out["button"], out["text"], .14)
    for k, lo, hi, d in [(k, lo, hi, d) for k, _, lo, hi, d in THEME_OPTS] + list(UI_NUMS):
        try:
            out[k] = int(max(lo, min(hi, float(c.get(k, d)))))
        except (TypeError, ValueError, OverflowError):
            out[k] = d
    for k, choices in UI_CHOICES:
        out[k] = c[k] if c.get(k) in choices else choices[0]
    font, baslik, duvar = (str(c.get(k) or "") for k in ("font", "baslik_font", "duvar"))
    out["font"] = font if FONT_RE.fullmatch(font) else DEFAULT_FONT
    out["baslik_font"] = baslik if FONT_RE.fullmatch(baslik) else ""      # boş: yazılarla aynı
    out.update({k: dugme_temizle(c.get(k)) for k in TASARIMLAR})
    out["duvar"] = duvar if re.fullmatch(r"[0-9]{1,20}", duvar) else ""       # Wallpaper Engine atölye kimliği
    anim, sayfa = (x if isinstance(x, dict) else {} for x in (c.get("anim"), c.get("anim_sayfa")))
    out["anim"] = {yer: anim_temizle(anim.get(yer), yer) for yer in ANIM}
    out["anim_sayfa"] = {s: anim_temizle(sayfa[s], "sayfa") for s in SAYFALAR if s in sayfa}       # yalnızca ayrılanlar; ötekiler anim["sayfa"]
    ayri = {k: mobil[k] for k in MOBIL if k in mobil}
    tam = theme_full({**ayri, "heading": out["heading"]}) if ayri else {}      # aynı doğrulama; heading: eski tema sayılmasın
    out["mobil"] = {k: tam[k] for k in ayri}
    return out


def upgrade_settings(s):
    """13.19: şekil ve arka plan programın ayarıydı, artık temanın parçası. Kullanılan görünüm bütün kendi temalarına
    yazılır; hazır tema kullanılıyor ve görünüm değiştirilmişse "<ad> (benim)" kopyası yapılıp seçilir."""
    old = {k: s.pop(k) for k in ("ui_shape", "ui_bg", "ui_bg_alpha", "ui_blur", "ui_bg_we") if k in s}
    if not old:
        return
    dugme, kart = {"koseli": (0, 0), "yassi": (55, 82)}.get(old.get("ui_shape"), (14, 27))
    ui = {"dugme_kose": dugme, "kart_kose": kart, "arkaplan": old.get("ui_bg"),
          "duvar": old.get("ui_bg_we") if old.get("ui_bg") == "we" else "",
          "gorunurluk": old.get("ui_bg_alpha"), "bulaniklik": old.get("ui_blur")}
    themes = [{**t, "colors": theme_full({**theme_full(t.get("colors")), **ui})} for t in s.get("user_themes") or []]
    name = s.get("theme")
    if name in BUILTIN_THEMES:
        mine = theme_full({**BUILTIN_THEMES[name], **ui})
        if mine != theme_full(BUILTIN_THEMES[name]):
            new, k = f"{name} (benim)", 2
            while any(t["name"] == new for t in themes):
                new, k = f"{name} (benim) {k}", k + 1
            themes.append({"name": new, "colors": mine})
            s["theme"] = new
    s["user_themes"] = themes


THEME_CODE_PREFIX = "RGBSTUDIO-TEMA:"


def theme_to_code(name, colors):
    """Temayı paylaşılabilir tek satırlık koda çevirir (dosyaya da aynı JSON yazılır)."""
    import base64
    import json
    data = json.dumps({"rgb_studio_tema": 1, "name": str(name), "colors": theme_full(colors)},
                      ensure_ascii=False, separators=(",", ":"))
    return THEME_CODE_PREFIX + base64.urlsafe_b64encode(data.encode("utf-8")).decode("ascii")


def theme_from_text(text):
    """Paylaşım kodundan ya da tema dosyasının JSON'undan (ad, renkler) döndürür; geçersizse ValueError."""
    import base64
    import json
    t = str(text or "").strip()
    try:
        if t.startswith(THEME_CODE_PREFIX):
            raw = t[len(THEME_CODE_PREFIX):].strip()
            t = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8")
        d = json.loads(t)
    except Exception:
        raise ValueError("Bu bir RGB Studio teması değil.")
    cols = d.get("colors") if isinstance(d, dict) else None
    if not isinstance(cols, dict):
        raise ValueError("Bu bir RGB Studio teması değil.")
    for k, _ in THEME_KEYS:
        if k in cols and not COLOR_RE.fullmatch(str(cols[k])):
            raise ValueError(f"Temadaki '{k}' rengi geçersiz.")
    if not any(k in cols for k, _ in THEME_KEYS):
        raise ValueError("Temada hiç renk yok.")
    name = str(d.get("name") or "Paylaşılan tema").strip()[:40] or "Paylaşılan tema"
    return name, theme_full(cols)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
