"""Efekt Atölyesi'nin tarifleri (çizim yok, numpy gerekmez): desen ve karışım listesi, tarifi doğrulama, paylaşım kodu, yazıyla tarif,
şablonlar. Tarifi çizen: atolye.py.

Tarif: {"surum": 1, "katmanlar": [{"desen", "renkler": ["#rrggbb"], "hiz", "boyut", "opaklik", "fark": 0-100,
"yon": DIRECTIONS'tan biri ya da None (cihazın yönü), "karisim", "acik", "kapsam": [KAPSAM anahtarı ya da "g:<grup>"] (boş: hepsi)}],
"adimlar": [{"sure", "gecis": saniye, "katman": [katman sıra no]}]}. İlk katman en alttadır; adım yoksa bütün katmanlar hep yanar.

Bağlı olduğu modüller: yerlesim
"""

import base64
import json
import re
import zlib

from .yerlesim import DIRECTIONS

SURUM = 1
AZAMI_KATMAN = AZAMI_RENK = AZAMI_ADIM = 6
SURE, GECIS = (.5, 60), (0, 10)         # adımın süresi ve sonraki adıma geçişi: en az, en çok (sn)
KOD_ON = "RGBSTUDIO-EFEKT:"
SOL, SAG, ASAGI, YUKARI = "Soldan sağa", "Sağdan sola", "Yukarıdan aşağı", "Aşağıdan yukarı"
DISA, ICE = "Merkezden dışa", "Dıştan merkeze"

# anahtar: (ad, açıklama, kullandığı ayarlar, boyut kaydırıcısının adı, desen seçilince gelen değerler). Çizimi: atolye.DESENLER
DESENLER = {
    "duz": ("Düz renk", "Bütün ışıklar tek renkte durur. Zemin olarak iyidir.", (), "", {}),
    "gecis": ("Geçiş", "Bütün ışıklar birlikte renkten renge geçer.", ("hiz", "fark"), "", {}),
    "dalga": ("Dalga", "Renkler cihazın üstünden akıp gider.", ("hiz", "boyut", "yon", "fark"), "Dalga boyu", {}),
    "nabiz": ("Nabız", "Kalp gibi çift vuruşla yanıp söner; arada alttaki katman görünür.", ("hiz", "fark"), "", {}),
    "kayan": ("Kayan ışık", "Kuyruklu bir ışık baştan sona geçer.", ("hiz", "boyut", "yon", "fark"), "Kuyruk", {}),
    "tarayici": ("Tarayıcı", "Bir ışık çubuğu iki kenar arasında gidip gelir.", ("hiz", "boyut", "yon", "fark"), "Genişlik", {}),
    "parilti": ("Parıltı", "Rastgele ışıklar tek tek yanıp söner.", ("hiz", "boyut"), "Sıklık", {"boyut": 22}),
    "bloklar": ("Bloklar", "Keskin kenarlı renk şeritleri kayar.", ("hiz", "boyut", "yon", "fark"), "Blok boyu", {}),
    "ates": ("Ateş", "Alevler titreyerek yükselir.", ("hiz", "boyut", "yon"), "Alev boyu",
             {"yon": YUKARI, "renkler": ["#FFD23A", "#FF6A00", "#E01000"]}),
    "nefes": ("Nefes", "Işık yavaşça açılıp kapanır, her nefeste sıradaki renge geçer.", ("hiz", "fark"), "", {}),
    "halka": ("Halka", "Rastgele noktalardan suya düşen damla gibi halkalar yayılır.", ("hiz", "boyut"), "Kalınlık", {}),
    "girdap": ("Girdap", "Renkler cihazın ortası çevresinde döner.", ("hiz", "boyut", "fark"), "Kol sayısı", {}),
    "plazma": ("Plazma", "Renkler lav lambası gibi birbirine karışarak dolaşır.", ("hiz", "boyut"), "Leke boyu", {}),
    "yagmur": ("Yağmur", "Her sütunda kendi hızında damlalar düşer.", ("hiz", "boyut", "yon"), "Kuyruk", {"yon": ASAGI}),
    "simsek": ("Şimşek", "Arada bir, rastgele bir yerde ışık çakar ve söner.", ("hiz", "boyut"), "Sıklık", {}),
    "dolgu": ("Dolgu", "Her renk bir kenardan başlayıp öncekinin üstünü kaplar.", ("hiz", "yon", "fark"), "", {}),
    "dama": ("Dama", "Renkler dama tahtası gibi dizilir ve sırayla yer değiştirir.", ("hiz", "boyut", "fark"), "Kare boyu", {}),
    "cubuk": ("Çubuklar", "İnip çıkan çubuklar. Müziği dinlemez, kendi kendine oynar.", ("hiz", "boyut", "yon"), "Yükseklik", {"yon": YUKARI}),
    "ses": ("♪ Ses düzeyi", "Bilgisayarda çalan ses yükseldikçe ışık başlangıçtan ileri uzar; sessizlikte söner.", ("boyut", "yon"), "Duyarlılık",
            {"yon": YUKARI, "renkler": ["#00FF6A", "#FFD23A", "#FF2030"]}),
}
KARISIMLAR = {
    "ustune": ("Üstüne", "Bu katman alttakini kapatır. Opaklığı kısarsan alttaki görünür."),
    "ekle": ("Ekle", "İki ışık toplanır, sonuç parlaklaşır. Parıltı için en iyisi."),
    "ekran": ("Ekran", "Ekle gibi parlatır ama daha yumuşaktır, renkler kolay beyaza kaçmaz."),
    "enparlak": ("En parlak", "Her LED'de iki ışıktan parlak olanı kalır."),
    "enkoyu": ("En koyu", "Her LED'de iki ışıktan koyu olanı kalır."),
    "carp": ("Çarp", "Alttaki ışık bu katmanın rengiyle süzülür: beyaz aynen bırakır, siyah söndürür."),
    "kaplama": ("Kaplama", "Parlak yerler daha parlak, koyu yerler daha koyu olur."),
    "renklendir": ("Renklendir", "Alttakinin hareketi ve parlaklığı kalır, rengi bu katmandan gelir."),
    "cikar": ("Çıkar", "Bu katmanın rengi alttakinden eksilir. Beyaz tam söndürür."),
    "fark": ("Fark", "İki rengin farkı kalır. Beklenmedik, ters renkler çıkar."),
    "maske": ("Maske", "Alttaki yalnızca bu katmanın yandığı yerde görünür. Bu katmanın rengi görünmez."),
    "del": ("Ters maske", "Bu katmanın yandığı yerde alttaki söner. Bu katmanın rengi görünmez."),
}
KAPSAM = {"klavye": "Klavye", "fare": "Fare", "fan": "Fanlar", "ram": "RAM", "gpu": "Ekran kartı", "anakart": "Anakart", "diger": "Öteki cihazlar"}
PALETLER = [("Mor gece", ["#7B3FF0", "#3F6BFF"]), ("Gün batımı", ["#FF3D2E", "#FF8A00", "#C2189B"]), ("Okyanus", ["#0036FF", "#00B7FF", "#00FFC8"]),
            ("Ateş", ["#FFD23A", "#FF6A00", "#E01000"]), ("Gökkuşağı", ["#FF0000", "#FFC800", "#00FF3C", "#00C8FF", "#5000FF", "#FF00B4"]),
            ("Buz", ["#FFFFFF", "#7FD8FF"])]


def kapsam_turu(dtype, fan):
    """Cihazın KAPSAM anahtarı (dtype: OpenRGB türü, fan: fan olarak kullanılan bağlantı noktası)."""
    return "fan" if fan else {"KEYBOARD": "klavye", "KEYPAD": "klavye", "MOUSE": "fare", "DRAM": "ram", "GPU": "gpu",
                              "MOTHERBOARD": "anakart"}.get(dtype, "diger")


def temizle(tarif):
    """Tarifin güvenli kopyası: bozuk alan varsayılanını alır, tanınmayan katman atlanır, hiç katman yoksa tek düz renk olur."""
    def sayi(d, ad, varsayilan, en_az=0, en_cok=100, tur=int):
        try:
            return max(en_az, min(en_cok, tur(d.get(ad, varsayilan)))) if d.get(ad) == d.get(ad) else varsayilan      # nan kendine eşit değildir
        except (TypeError, ValueError, OverflowError):
            return varsayilan

    def liste(d, ad):
        x = d.get(ad) if isinstance(d, dict) else None
        return x if isinstance(x, list) else []

    katmanlar, yeni_no = [], {}
    for no, k in enumerate(liste(tarif, "katmanlar")):
        if len(katmanlar) >= AZAMI_KATMAN or not isinstance(k, dict) or str(k.get("desen")) not in DESENLER:
            continue
        yeni_no[no] = len(katmanlar)
        katmanlar.append({
            "desen": k["desen"],
            "renkler": [x.upper() for x in liste(k, "renkler") if isinstance(x, str) and re.fullmatch("#[0-9a-fA-F]{6}", x)][:AZAMI_RENK] or ["#8B5CF6"],
            "hiz": sayi(k, "hiz", 50), "boyut": sayi(k, "boyut", 50), "opaklik": sayi(k, "opaklik", 100), "fark": sayi(k, "fark", 0),
            "yon": k.get("yon") if k.get("yon") in DIRECTIONS else None,
            "karisim": k["karisim"] if str(k.get("karisim")) in KARISIMLAR else "ustune", "acik": k.get("acik") is not False,
            "kapsam": [x for x in liste(k, "kapsam") if isinstance(x, str) and (x in KAPSAM or re.fullmatch(r"g:\w{1,40}", x))][:20]})
    if not katmanlar:
        return temizle({"katmanlar": [{"desen": "duz"}]})
    adimlar = [{"sure": sayi(a, "sure", 5.0, *SURE, float), "gecis": sayi(a, "gecis", 1.0, *GECIS, float),
                "katman": sorted({yeni_no[n] for n in liste(a, "katman") if type(n) is int and n in yeni_no})}
               for a in liste(tarif, "adimlar") if isinstance(a, dict)][:AZAMI_ADIM]
    return {"surum": SURUM, "katmanlar": katmanlar, "adimlar": adimlar if len(adimlar) > 1 else []}


# ---- paylaşım kodu ----
def koda(ad, tarif):
    """Tek satırlık paylaşım kodu. Gruplar bu bilgisayara özeldir: koda girmez."""
    t = temizle(tarif)
    for k in t["katmanlar"]:
        k["kapsam"] = [x for x in k["kapsam"] if not x.startswith("g:")]
    veri = json.dumps({"rgb_studio_efekt": 1, "ad": str(ad)[:40], **t}, ensure_ascii=False, separators=(",", ":"))
    return KOD_ON + base64.urlsafe_b64encode(zlib.compress(veri.encode("utf-8"), 9)).decode("ascii")


def koddan(metin):
    """Paylaşım kodundan (ad, tarif); geçersizse ValueError."""
    m = "".join(str(metin or "").split())
    try:
        if not m.startswith(KOD_ON) or len(m) > 20000:
            raise ValueError
        ham = m[len(KOD_ON):]
        acan = zlib.decompressobj()
        veri = acan.decompress(base64.urlsafe_b64decode(ham + "=" * (-len(ham) % 4)), 200000)      # sınırsız açılan kod belleği doldurmasın
        d = json.loads(veri.decode("utf-8"))
        if not isinstance(d, dict) or not isinstance(d.get("katmanlar"), list) or not d["katmanlar"]:
            raise ValueError
    except (ValueError, zlib.error, RecursionError):
        raise ValueError("Bu bir RGB Studio efekt kodu değil.") from None
    return str(d.get("ad") or "").strip()[:40] or "Paylaşılan efekt", temizle(d)


# ---- yazıyla tarif: "mor ve mavi yavaş dalga, üstünde beyaz parıltı" ----
# Kelimeler sadeleştirilmiş hâlde ve kök olarak yazılır ("klavye": klavyede, klavyenin…); birden çok kök uyarsa en uzunu geçerlidir.
_RENK = {"kirmizi": "#FF0000", "bordo": "#8C0020", "turuncu": "#FF6A00", "sari": "#FFD000", "altin": "#FFB000", "yesil": "#00FF3C", "turkuaz": "#00E0C0",
         "camgobegi": "#00D0FF", "mavi": "#0050FF", "lacivert": "#0018A8", "mor": "#7B3FF0", "lila": "#B98CFF", "eflatun": "#C060FF", "pembe": "#FF4FA0",
         "beyaz": "#FFFFFF", "gri": "#808080", "siyah": "#000000", "kahverengi": "#8A4B1A"}
_PALET = {"gokkusagi": 4, "okyanus": 2, "deniz": 2, "buz": 5, "gunbatimi": 1}
_DESEN = {"duz": "duz", "zemin": "duz", "sabit": "duz", "gecis": "gecis", "dalga": "dalga", "nabiz": "nabiz", "kalp": "nabiz", "kayan": "kayan", "meteor": "kayan",
          "kuyruklu": "kayan", "tarayici": "tarayici", "tarama": "tarayici", "parilti": "parilti", "piril": "parilti", "yildiz": "parilti", "blok": "bloklar",
          "serit": "bloklar", "ates": "ates", "alev": "ates", "nefes": "nefes", "halka": "halka", "girdap": "girdap", "sarmal": "girdap", "plazma": "plazma",
          "lav": "plazma", "yagmur": "yagmur", "simsek": "simsek", "yildirim": "simsek", "dolgu": "dolgu", "dama": "dama", "satranc": "dama", "cubuk": "cubuk",
          "muzik": "ses", "ses": "ses", "sarki": "ses", "ritim": "ses"}
_DEGER = {"yavas": ("hiz", 25), "sakin": ("hiz", 25), "hizli": ("hiz", 78), "buyuk": ("boyut", 78), "genis": ("boyut", 78), "uzun": ("boyut", 78),
          "kalin": ("boyut", 78), "yogun": ("boyut", 65), "bol": ("boyut", 65), "kucuk": ("boyut", 22), "ince": ("boyut", 22), "kisa": ("boyut", 22),
          "seyrek": ("boyut", 18), "hafif": ("opaklik", 40), "silik": ("opaklik", 40), "soluk": ("opaklik", 40)}
_YER = {"klavye": "klavye", "fare": "fare", "mouse": "fare", "fan": "fan", "ram": "ram", "bellek": "ram", "gpu": "gpu", "ekrankart": "gpu", "anakart": "anakart"}
_TON = {"acik": .45, "koyu": -.55}
_SOZLUK = {**{k: ("renk", [v]) for k, v in _RENK.items()}, **{k: ("renk", PALETLER[i][1]) for k, i in _PALET.items()},
           **{k: ("desen", v) for k, v in _DESEN.items()}, **{k: ("deger", v) for k, v in _DEGER.items()}, **{k: ("yer", v) for k, v in _YER.items()},
           **{k: ("ton", v) for k, v in _TON.items()}, "altinda": ("alta", None), "arkada": ("alta", None)}
_YONLER = (("soldan", SOL), ("sagdan", SAG), ("yukaridan", ASAGI), ("asagidan", YUKARI), ("asagi dogru", ASAGI), ("yukari dogru", YUKARI),
           ("merkezden", DISA), ("ortadan", DISA), ("icten", DISA), ("distan", ICE), ("disaridan", ICE))
_ORTEN = {"duz", "gecis", "dalga", "bloklar", "girdap", "plazma", "dolgu", "dama"}      # LED'lerin hepsini dolduran desenler


def _sade(s):
    s = s.replace("İ", "i").replace("I", "ı").lower().translate(str.maketrans("ığüşöçâîû", "igusocaiu"))
    return s.replace("gun batimi", "gunbatimi").replace("ekran kart", "ekrankart").replace("cam gobegi", "camgobegi")


def _tonla(renk, k):
    return "#" + "".join("%02X" % round(v + (255 - v) * k if k > 0 else v * (1 + k)) for v in (int(renk[i:i + 2], 16) for i in (1, 3, 5)))


def _ad(metin):
    """Tarifin ilk katmanı, 40 harfi aşarsa kelime sınırından kesilir."""
    ad = re.split("[,.;:]", metin)[0].strip() or metin
    ad = ad if len(ad) <= 40 else ad[:41].rsplit(" ", 1)[0][:40]
    return ad[:1].replace("i", "İ").upper() + ad[1:]


def yazidan(metin):
    """Türkçe tariften (ad, tarif); hiçbir desen ya da renk anlaşılmazsa None. İnternetsizdir: kelime listesine bakar."""
    metin = " ".join(str(metin or "")[:500].split())
    parcalar = []               # [[(tür, değer), ...]]: her biri bir katman
    for cumle in re.split(r"[,.;:]|\b(?:ustunde|uzerinde|ustune|uzerine)\b", _sade(metin)):
        kelimeler, cok = [], False
        for x in re.findall(r"[a-z]+", cumle):
            kok = max((k for k in _SOZLUK if x.startswith(k)), key=len, default="")
            tur, deger = _SOZLUK.get(kok, ("", None))
            if tur == "deger" and cok and deger[0] != "opaklik":
                deger = (deger[0], deger[1] + (17 if deger[1] > 50 else -15))
            cok = x == "cok"
            if tur == "desen" and kelimeler and kelimeler[-1][0] == "desen":      # "kayan bloklar": asıl desen sondaki; "müzik çubukları": müzik
                if kelimeler[-1][1] != "ses":
                    kelimeler[-1] = (tur, deger)
                continue
            kelimeler.append((tur, deger))
        yon = min(((cumle.find(a), y) for a, y in _YONLER if a in cumle), default=None)
        if yon:
            kelimeler.insert(0, ("yon", yon[1]))
        kelimeler = [k for k in kelimeler if k[0]]
        desenler = [i for i, k in enumerate(kelimeler) if k[0] == "desen"]
        if parcalar and not any(k[0] == "desen" for k in parcalar[-1]):          # "mor, mavi ve pembe dalga": renkler sonraki desenin
            kelimeler = parcalar.pop() + kelimeler
            desenler = [i for i, k in enumerate(kelimeler) if k[0] == "desen"]
        elif parcalar and kelimeler and not desenler and not any(k[0] == "renk" for k in kelimeler):      # "… dalga, çok yavaş"
            parcalar[-1] += kelimeler
            continue
        bas = 0
        for i in desenler[:-1]:
            parcalar.append(kelimeler[bas:i + 1])
            bas = i + 1
        if kelimeler[bas:]:
            parcalar.append(kelimeler[bas:])
    katmanlar = []
    for p in parcalar:
        renkler, ton = [], 0
        for tur, d in p:
            if tur == "ton":
                ton = d
            elif tur == "renk":
                renkler += [_tonla(r, ton) if ton else r for r in d]
                ton = 0
        desen = next((d for tur, d in p if tur == "desen"), None)
        if not desen and not renkler:
            continue
        desen = desen or ("gecis" if len(renkler) > 1 else "duz")
        k = {"desen": desen, "renkler": ["#FFFFFF"] if desen in ("parilti", "simsek") else PALETLER[0][1], **DESENLER[desen][4]}
        if renkler:
            k["renkler"] = renkler
        k["kapsam"] = [d for tur, d in p if tur == "yer"]
        k.update(d for tur, d in p if tur == "deger")
        for tur, d in p:
            if tur == "yon" and "yon" in DESENLER[desen][2]:
                k["yon"] = d
        if ("alta", None) in p:
            katmanlar.insert(0, k)
        else:
            katmanlar.append(k)
    for k in katmanlar[1:]:
        if k["desen"] not in _ORTEN:
            k["karisim"] = "ekle"
        elif not k["kapsam"]:                    # alttakini tümden kapatmasın
            k.setdefault("opaklik", 50)
    return (_ad(metin), temizle({"katmanlar": katmanlar})) if katmanlar else None


# ---- şablonlar ----
def _k(desen, *renkler, **ek):
    return {"desen": desen, "renkler": list(renkler), **ek}


SABLONLAR = [(ad, temizle({"katmanlar": k, "adimlar": a})) for ad, k, a in (
    ("Mor gece", [_k("dalga", "#7B3FF0", "#3F6BFF", hiz=35), _k("parilti", "#FFFFFF", boyut=22, karisim="ekle"), _k("nabiz", "#FF6FA8", opaklik=30, hiz=45)], []),
    ("Okyanus", [_k("dalga", "#0018A8", "#0090FF", "#00E0C0", hiz=25, boyut=70), _k("kayan", "#D8FFFF", "#00B7FF", hiz=30, boyut=35, karisim="ekle", opaklik=70)], []),
    ("Şömine", [_k("duz", "#2A0400"), _k("ates", "#FFD23A", "#FF6A00", "#E01000", yon=YUKARI, boyut=55),
                _k("parilti", "#FFE9A0", boyut=6, hiz=80, karisim="ekle")], []),
    ("Kutup ışığı", [_k("dalga", "#00FF9C", "#0060FF", "#8A2BFF", hiz=20, boyut=60),
                     _k("dalga", "#FFFFFF", "#202020", hiz=30, boyut=30, yon=SAG, karisim="carp", opaklik=85)], []),
    ("Devriye", [_k("bloklar", "#FF1030", "#1040FF", boyut=100, hiz=60), _k("tarayici", "#FFFFFF", boyut=20, hiz=90, karisim="ekle")], []),
    ("Fırtına", [_k("duz", "#04081C"), _k("yagmur", "#2F7BFF", "#7FD8FF", yon=ASAGI, hiz=70, karisim="ekle"),
                 _k("simsek", "#FFFFFF", boyut=30, karisim="ekle")], []),
    ("Gökkuşağı girdabı", [_k("girdap", *PALETLER[4][1], boyut=0, hiz=40), _k("parilti", "#FFFFFF", boyut=12, karisim="ekran")], []),
    ("Yıldızlı klavye", [_k("dalga", "#0036FF", "#7B3FF0", hiz=25), _k("parilti", "#FFFFFF", boyut=30, karisim="ekle", kapsam=["klavye"]),
                         _k("nefes", "#00FFC8", hiz=50, kapsam=["fan"])], []),
    ("Gündüz ve gece", [_k("dalga", "#FFB000", "#FF6A00", hiz=25), _k("dalga", "#0018A8", "#3F1F90", hiz=20), _k("parilti", "#FFFFFF", boyut=18, karisim="ekle")],
     [{"sure": 10, "gecis": 4, "katman": [0]}, {"sure": 10, "gecis": 4, "katman": [1, 2]}]),
    ("♪ Ses göstergesi", [_k("duz", "#08001C"), _k("ses", "#00FF6A", "#FFD23A", "#FF2030", yon=YUKARI)], []),
)]
