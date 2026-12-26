"""Telefon yan çevrilince açılan tuş ızgarasının düzeni (ayar `deste`): telefondan gelen yapıyı doğrular.
Tuşların işini telefon yapar (arayuz/telefon/deste.js), bilgisayarda yeni bir iş kapısı açılmaz.

Tuş: {"is", "d": hedef, "ad", "simge", "renk"}; `ac` işinde ayrıca "ekran", simgesi "ikon" ise uygulamanın / sitenin kendi simgesi. Boş yer: None. `tuslar` tek düz listedir,
telefon onu tuş boyuna göre sayfalara böler: boy küçülünce tuş kaybolmaz. `gecis_dikey`: sayfalar yan yana değil alt alta.
Kaydırıcı (is "kaydirici") alt alta iki yer kaplar: listede üstteki yerdedir, altındaki None kalır. `yan`: None (kaydırıcılar ızgarada)
ya da sağdaki sabit şeridin iki kaydırıcısı. Widget (is "widget", d: WIDGET) aynı düzende `en` x `boy` yer kaplar, listede sol üstteki yerdedir.

Bağlı olduğu modüller: ekranda (ADRES), tuslar (combo_codes)
"""
import re

from .ekranda import ADRES
from .tuslar import combo_codes

ISLER = ("guc", "efekt", "sema", "parlaklik", "kip", "medya", "sessiz", "cikis", "ac", "tus", "makro", "bilgisayar", "kaydirici", "widget")
BOYLAR = ("4x2", "5x3", "6x3")
KARART = (0, 1, 5, 15)             # dakika; 0: hiç
EN_COK = 90                        # 6x3'te 5 sayfa
KAYAN = ("parlaklik", "hiz", "fan")   # bir de "ses:" + ses_duzey anahtarı ("ses:ana", "ses:spotify.exe")
WIDGET = {"muzik": 2, "isi": 1, "fanlar": 1, "ses": 2}      # widget -> en az kaç sütun
_SECENEK = {"widget": tuple(WIDGET), "medya": ("onceki", "oynat", "sonraki", "ses_ac", "ses_kis"), "bilgisayar": ("uyut", "kapat")}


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
            **({"en": max(WIDGET[d], _sayi(t.get("en"), 6)), "boy": max(1, _sayi(t.get("boy"), 3))} if is_ == "widget" else {})}


def ad_degisti(d, is_, eski, yeni):
    """Şemanın / makronun adı değişti: tuşu da izler; kullanıcının verdiği ad kalır."""
    return {**d, "tuslar": [{**t, "d": yeni, "ad": yeni if t["ad"] == eski else t["ad"]} if t and t["is"] == is_ and t["d"] == eski else t
                            for t in d["tuslar"]]}


def temizle(d, uygulama_mi):
    """uygulama_mi(ac): bu uygulama tuşa konabilir mi."""
    d = d if isinstance(d, dict) else {}
    ham = d.get("tuslar")
    tuslar = [_tus(t, uygulama_mi) for t in (ham if isinstance(ham, list) else [])[:EN_COK]]
    boy, yan = d.get("boy") if d.get("boy") in BOYLAR else "5x3", d.get("yan")
    s, r = map(int, boy.split("x"))
    kapli = set()
    for i, t in enumerate(tuslar):     # kaplayacağı yer dolu ya da sayfanın dışında: kaydırıcı / widget sığmaz
        en, yuk = (1, 2) if t and t["is"] == "kaydirici" else (t["en"], t["boy"]) if t and t["is"] == "widget" else (1, 1)
        yer = {i + y * s + x for y in range(yuk) for x in range(en)}
        if t and (i % s + en > s or i % (s * r) // s + yuk > r or max(yer) >= EN_COK or yer & kapli or any(tuslar[k] for k in yer - {i} if k < len(tuslar))):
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
            "boy": boy, "yan": yan, "acik": bool(d.get("acik", True)),
            "karart": d.get("karart") if d.get("karart") in KARART else 5, "titre": bool(d.get("titre", True)), "tuslar": tuslar}
