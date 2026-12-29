"""Kapatılabilen özellikler (Sistem > Özellikler). Ayar "kapali": kapatılanların anahtarları; listede olmayan açıktır,
yeni eklenen özellik eski kullanıcıda da açık gelir. Kapatmak özelliğin kendi ayarlarına dokunmaz: her özellik
çalıştığı yerde acik() diye sorar. ISTEGE_BAGLI olanlar kapalı gelir; her birinin kendi ayarı vardır (True: açık).
IC'dekilerin kendi sayfasında ikinci bir anahtarı vardır: özellik kapalıyken sayfada hiç görünmez, açıkken oradan ayrıca açılıp kapatılır; çalıştığı yerde calisir() sorulur. Açıp kapatınca yapılacak işler: Kopru.ozellik.

Bağlı olduğu modüller: yok
"""

KAPALI = "Bu özellik kapalı: Sistem > Özellikler"
OZELLIKLER = (
    ("Işıklar", (("ram", "RAM ışıkları"), ("tepki", "Tuş tepkileri"), ("sarki", "Şarkı modları"), ("bildirim", "Bildirim ışığı"), ("yokluk", "Bilgisayar başında yokken"),
                 ("isi_uyari", "Isı uyarısı"), ("oyun", "Oyun ışığı (CS2)"), ("atolye", "Efekt Atölyesi"))),
    ("Donanım", (("fan", "Fan kontrolü"), ("ses", "Ses çıkışı"), ("tuslar", "Tuş atamaları"), ("parlaklik", "Ekran parlaklığı"), ("wled", "WLED şeritleri"))),
    ("Masaüstü", (("duvar", "Duvar kağıdı"), ("gorev", "Görev çubuğu"), ("renk", "Renk uyumu"))),
    ("Kumanda", (("modlar", "Modlar"), ("telefon", "Telefondan kontrol"), ("izgara", "Telefondaki tuş ızgarası"))),
    ("Otomatik modlar", (("oto_program", "Program açılınca"), ("oto_saat", "Saat aralığında"))),
)
OTOMATIK = ("oto_program", "oto_saat")          # modları kendiliğinden açanlar (kipler.oto_bak)
IC = {"isi_uyari": ("isi", "uyari"), "oyun": ("oyun_isik", "acik"), "bildirim": ("bildirim_isik", "acik")}      # özellik -> sayfasındaki anahtarın yeri (kayıt, alan)
ISTEGE_BAGLI = (*OTOMATIK, "yokluk", *IC)
_ANAHTARLAR = frozenset(k for _, liste in OZELLIKLER for k, _ in liste)


def _ic(s, k):
    kayit, alan = IC[k]
    v = s.get(kayit)
    return v.get(alan) if isinstance(v, dict) else None


def yukselt(s):
    """15.1'e kadar IC'dekilerin iki anahtarı aynı kayıttı: eksik olanı ötekinden alır, açık olan açık kalır."""
    for k, (kayit, alan) in IC.items():
        if s.get(k) is None:
            s[k] = _ic(s, k) is True
        elif _ic(s, k) is None:
            s[kayit] = {**(s.get(kayit) or {}), alan: s[k] is True}


def kapalilar(s):
    """Kapatılmış özellikler; ayardaki bozuk ya da artık olmayan anahtarlar sayılmaz."""
    v = s.get("kapali")
    v = [k for k in v if isinstance(k, str) and k in _ANAHTARLAR and k not in ISTEGE_BAGLI] if isinstance(v, list) else []
    return v + [k for k in ISTEGE_BAGLI if s.get(k) is not True]


def acik(s, k):
    return k not in kapalilar(s)


def calisir(s, k):
    """IC'deki özellik hem Sistem'de hem kendi sayfasında açık mı."""
    return acik(s, k) and _ic(s, k) is True


def ayarla(s, k, deger):
    if k not in _ANAHTARLAR:
        raise KeyError(k)
    if k in ISTEGE_BAGLI:
        s[k] = bool(deger)
        return
    s["kapali"] = [x for x in kapalilar(s) if x != k and x not in ISTEGE_BAGLI] + ([] if deger else [k])      # yeni liste: DEFAULTS'taki değişmesin
