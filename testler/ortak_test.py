"""Ortak görünüm: ortak.css ile stil.css çakışmasın; Finans Studio yanındaysa iki programın ortak.css'i birebir aynı olsun."""
import os, re
_KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_UI = os.path.join(_KOK, "program", "dosyalar", "arayuz")
# iki dosyada da bulunabilen seçiciler: stil.css yalnızca farklı satırları yazar
ISTISNA = {":root", ".kart", ".durum", ".aciklama", "dialog.pencere", ".tema-sayfa > .kart:first-child"}


def oku(ad):
    with open(os.path.join(_UI, ad), encoding="utf-8") as f:
        return f.read()


def kurallar(metin, ust=""):
    """CSS metni -> {seçici: [gövde, ...]}; @media içindekiler "@media … >> seçici", @keyframes tek kural."""
    metin, sonuc, i = re.sub(r"/\*.*?\*/", "", metin, flags=re.S), {}, 0
    while (j := metin.find("{", i)) >= 0:
        secici, derinlik, k = " ".join(metin[i:j].split()), 1, j + 1
        while derinlik:
            derinlik += {"{": 1, "}": -1}.get(metin[k], 0)
            k += 1
        govde = metin[j + 1:k - 1]
        if secici.startswith("@media"):
            for s, g in kurallar(govde, secici + " >> ").items():
                sonuc.setdefault(s, []).extend(g)
        else:
            sonuc.setdefault(ust + secici, []).append(" ".join(govde.split()))
        i = k
    return sonuc


def satirlar(govdeler):
    return {s.strip() for g in govdeler for s in g.split(";") if s.strip()}


assert kurallar("/* a { */ .x { a: 1; } @media (m) { .x { b: 2 } .y { c: 3 } } .x { d: 4 } @keyframes k { to { e: 5 } }") == {
    ".x": ["a: 1;", "d: 4"], "@media (m) >> .x": ["b: 2"], "@media (m) >> .y": ["c: 3"], "@keyframes k": ["to { e: 5 }"]}
assert satirlar(["a: 1; b: 2;", "a: 1"]) == {"a: 1", "b: 2"}

ortak, stil = kurallar(oku("ortak.css")), kurallar(oku("stil.css"))
ikisinde = set(ortak) & set(stil)
assert ikisinde <= ISTISNA, f"hem ortak.css'te hem stil.css'te: {sorted(ikisinde - ISTISNA)}"
for k in ikisinde:
    assert not satirlar(ortak[k]) & satirlar(stil[k]), f"{k}: ortak.css'teki satır stil.css'te yinelenmiş"
iki = [k for k, v in ortak.items() if len(v) > 1]
assert not iki, f"ortak.css'te iki kez yazılmış: {iki}"
for sayfa in ("index.html", os.path.join("telefon", "index.html")):
    h = oku(sayfa)
    assert 0 < h.find("ortak.css") < h.find("stil.css"), f"{sayfa}: ortak.css, stil.css'ten önce yüklenmeli"

oteki = os.path.join(_KOK, "..", "finans-studio-main", "app", "arayuz", "ortak.css")
if os.path.exists(oteki):       # yalnızca iki proje yan yanayken (GitHub'da atlanır)
    with open(oteki, encoding="utf-8") as f:
        assert f.read() == oku("ortak.css"), "iki programın ortak.css'i farklı: değişikliği ötekine de kopyala"
print("ortak test OK")
