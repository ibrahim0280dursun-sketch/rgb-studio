"""Kapatılabilen özellikler (Sistem > Özellikler). Ayar "kapali": kapatılanların anahtarları; listede olmayan açıktır,
yeni eklenen özellik eski kullanıcıda da açık gelir. Kapatmak özelliğin kendi ayarlarına dokunmaz: her özellik
çalıştığı yerde acik() diye sorar. Açıp kapatınca yapılacak işler: Kopru.ozellik.

Bağlı olduğu modüller: yok
"""

OZELLIKLER = (
    ("Işıklar", (("ram", "RAM ışıkları"), ("tepki", "Tuş tepkileri"), ("sarki", "Şarkı modları"))),
    ("Donanım", (("fan", "Fan kontrolü"), ("ses", "Ses çıkışı"), ("tuslar", "Tuş atamaları"))),
    ("Masaüstü", (("duvar", "Duvar kağıdı"), ("gorev", "Görev çubuğu"), ("renk", "Renk uyumu"))),
    ("Kumanda", (("modlar", "Modlar"), ("telefon", "Telefondan kontrol"))),
)
_ANAHTARLAR = frozenset(k for _, liste in OZELLIKLER for k, _ in liste)


def kapalilar(s):
    """Kapatılmış özellikler; ayardaki bozuk ya da artık olmayan anahtarlar sayılmaz."""
    v = s.get("kapali")
    return [k for k in v if isinstance(k, str) and k in _ANAHTARLAR] if isinstance(v, list) else []


def acik(s, k):
    return k not in kapalilar(s)


def ayarla(s, k, deger):
    if k not in _ANAHTARLAR:
        raise KeyError(k)
    s["kapali"] = [x for x in kapalilar(s) if x != k] + ([] if deger else [k])      # yeni liste: DEFAULTS'taki değişmesin
