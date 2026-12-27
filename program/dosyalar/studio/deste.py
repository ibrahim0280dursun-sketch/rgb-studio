"""Telefon yan çevrilince açılan tuş ızgarasının düzeni (ayar `deste`): telefondan gelen yapıyı doğrular.
Tuşların işini telefon yapar (arayuz/telefon/deste.js), bilgisayarda yeni bir iş kapısı açılmaz.

Tuş: {"is", "d": hedef, "ad", "simge", "renk"}; `ac` işinde ayrıca "ekran", simgesi "ikon" ise uygulamanın / sitenin kendi simgesi. Boş yer: None. `tuslar` tek düz listedir,
telefon onu sayfalara böler. Her sayfanın tuş boyu ayrıdır: `boylar` (sayfa sırasıyla), orada olmayan sayfa `boy`dadır. `gecis_dikey`: sayfalar yan yana değil alt alta.
Kaydırıcı (is "kaydirici") alt alta iki yer kaplar: listede üstteki yerdedir, altındaki None kalır. `yan`: None (kaydırıcılar ızgarada)
ya da sağdaki sabit şeridin iki kaydırıcısı. Widget (is "widget", d: WIDGET) aynı düzende `en` x `boy` yer kaplar, listede sol üstteki yerdedir;
müzikte ayrıca `kapak` (şarkının resmi) ve `soz` (şarkı sözleri) görünsün mü.

`karanlik_saat`: ekran kararınca loş saat görünsün. Görünüşü `SAAT`: `saat_kay` (kendiliğinden kayma: yatay bir kenardan ötekine, dikey, sabit), `saat_x` / `saat_y` (yeri, %; kaydığı yönde kullanılmaz), `saat_boy`, `saat_isik`.
`programlar`: sayfa sırasıyla program adları ([["fc27.exe"], [], ...]); o program öne gelince ızgara o sayfaya geçer. Bir program tek sayfadadır.

Şema (ayar `deste_semalar`): adla saklanan düzen. `tum` ise bütün sayfalar (boylar ve sağdaki şeritle), değilse tek sayfa (`boy`u ve tuşları).

Bağlı olduğu modüller: anahtarlar (ADLAR), ekranda (ADRES), tuslar (combo_codes)
"""
import os
import re

from .anahtarlar import ADLAR
from .ekranda import ADRES
from .tuslar import combo_codes

ISLER = ("guc", "efekt", "sema", "parlaklik", "kip", "medya", "sessiz", "cikis", "ac", "tus", "makro", "bilgisayar", "anahtar", "kaydirici", "widget")
BOYLAR = ("3x3", "4x2", "5x3", "6x3", "6x4")
KARART = (0, 1, 5, 15)             # dakika; 0: hiç
SAAT = {"saat_kay": ("yatay", "dikey", "sabit"), "saat_x": (50, 0, 100), "saat_y": (50, 0, 100), "saat_boy": (22, 14, 36), "saat_isik": (54, 30, 85)}      # ilki varsayılan (deste.js `SAAT` ile aynı); boy ve ışık: %
EN_COK = 120                       # 6x4'te 5 sayfa
SEMA_EN_COK = 50
KAYAN = ("parlaklik", "hiz", "fan")   # bir de "ses:" + ses_duzey anahtarı ("ses:ana", "ses:spotify.exe")
WIDGET = {"muzik": 2, "isi": 1, "fanlar": 1, "ses": 2, "yuk": 1, "saat": 1}      # widget -> en az kaç sütun
_SECENEK = {"widget": tuple(WIDGET), "medya": ("onceki", "oynat", "sonraki", "ses_ac", "ses_kis"), "bilgisayar": ("uyut", "kapat"), "anahtar": ADLAR}


def _sayi(x, en_cok):
    return max(0, min(en_cok, int(x))) if isinstance(x, (int, float)) and x == x else 0


def _tus(t, uygulama_mi):
    """Temiz tuş ya da None. Silinmiş efekt / şema / mod burada elenmez: telefon soluk gösterir, kullanıcı değiştirir."""
    if not isinstance(t, dict) or t.get("is") not in ISLER:
        return None
    is_, d = t["is"], t.get("d")
    if is_ in ("guc", "sessiz"):
        d = ""
    elif is_ == "parlaklik":
        d = _sayi(d, 100)
    elif not isinstance(d, str) or not d or len(d) > (900 if is_ == "ac" else 200):
        return None
    elif d not in _SECENEK.get(is_, (d,)) or is_ == "ac" and not (ADRES.fullmatch(d) or uygulama_mi(d)) or is_ == "tus" and not combo_codes(d) \
            or is_ == "kaydirici" and d not in KAYAN and not d.startswith("ses:"):
        return None
    renk = str(t.get("renk") or "")
    return {"is": is_, "d": d, "ad": str(t.get("ad") or "").strip()[:40], "simge": str(t.get("simge") or "").strip()[:8],
            "renk": renk if re.fullmatch(r"#[0-9a-fA-F]{6}", renk) else "", **({"ekran": _sayi(t.get("ekran"), 9)} if is_ == "ac" else {}),
            **({"en": max(WIDGET[d], _sayi(t.get("en"), 6)), "boy": max(1, _sayi(t.get("boy"), 4))} if is_ == "widget" else {}),
            **({"kapak": t.get("kapak") is not False, "soz": t.get("soz") is True} if is_ == "widget" and d == "muzik" else {})}


def _programlar(ham):
    gorulen, l = set(), []
    for sayfa in (ham if isinstance(ham, list) else [])[:EN_COK // 8]:
        adlar = {os.path.basename(x).strip().lower()[:100] for x in (sayfa if isinstance(sayfa, list) else [])[:20] if isinstance(x, str)}
        l.append(sorted(x for x in adlar - gorulen if x.endswith(".exe")))
        gorulen |= adlar
    while l and not l[-1]:
        l.pop()
    return l


def ad_degisti(s, is_, eski, yeni):
    """Işık şemasının / makronun adı değişti: ızgaradaki ve kayıtlı düzenlerdeki tuşu da izler; kullanıcının verdiği ad kalır. s: ayarlar."""
    def izle(d):
        return {**d, "tuslar": [{**t, "d": yeni, "ad": yeni if t["ad"] == eski else t["ad"]} if t and t["is"] == is_ and t["d"] == eski else t
                                for t in d["tuslar"]]}
    s["deste"], s["deste_semalar"] = izle(s["deste"]), [izle(x) for x in s["deste_semalar"]]


def temizle(d, uygulama_mi):
    """uygulama_mi(ac): bu uygulama tuşa konabilir mi."""
    d = d if isinstance(d, dict) else {}
    ham = d.get("tuslar")
    tuslar = [_tus(t, uygulama_mi) for t in (ham if isinstance(ham, list) else [])[:EN_COK]]
    boy, yan = d.get("boy") if d.get("boy") in BOYLAR else "5x3", d.get("yan")
    ham_boylar = d.get("boylar")
    boylar = [b if b in BOYLAR else boy for b in (ham_boylar if isinstance(ham_boylar, list) else [])[:EN_COK // 8]]
    sayfa = []                         # yer -> (sayfanın ilk yeri, sütun, satır)
    while len(sayfa) < EN_COK:
        no = len(set(sayfa))
        s, r = map(int, (boylar[no] if no < len(boylar) else boy).split("x"))
        sayfa += [(len(sayfa), s, r)] * (s * r)
    kapli = set()
    for i, t in enumerate(tuslar):     # kaplayacağı yer dolu ya da sayfanın dışında: kaydırıcı / widget sığmaz
        en, yuk = (1, 2) if t and t["is"] == "kaydirici" else (t["en"], t["boy"]) if t and t["is"] == "widget" else (1, 1)
        bas, s, r = sayfa[i]
        yer = {i + y * s + x for y in range(yuk) for x in range(en)}
        if t and ((i - bas) % s + en > s or (i - bas) // s + yuk > r or max(yer) >= EN_COK or yer & kapli or any(tuslar[k] for k in yer - {i} if k < len(tuslar))):
            tuslar[i] = None
        elif t:
            kapli |= yer
    while tuslar and tuslar[-1] is None:
        tuslar.pop()
    if isinstance(yan, list):
        yan = [t if t and t["is"] == "kaydirici" else None for t in (_tus(t, uygulama_mi) for t in (yan + [None, None])[:2])]
    else:
        yan = None
    return {"yatay": bool(d.get("yatay", True)), "gecis_dikey": d.get("gecis_dikey") is True,
            "boy": boy, "boylar": boylar, "programlar": _programlar(d.get("programlar")), "yan": yan, "acik": bool(d.get("acik", True)),
            **{k: d.get(k) if d.get(k) in l else l[0] for k, l in SAAT.items()},
            "karanlik_saat": d.get("karanlik_saat") is True, "karart": d.get("karart") if d.get("karart") in KARART else 5, "titre": bool(d.get("titre", True)), "tuslar": tuslar}
