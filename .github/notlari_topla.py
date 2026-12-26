"""Dalların notlar/*.md dosyalarını CHANGELOG.md'de tek sürüm bölümünde toplar, dosyaları siler, o bölümü yazdırır
(surum.yml çalıştırır: python3 .github/notlari_topla.py <sürüm>). Her dal kendi dosyasına yazar: CHANGELOG.md'de çakışma olmaz."""
import glob
import os
import re
import sys


def bolum(metin, v):
    """v sürümünün notları; bölümü yoksa en üstteki bölüm."""
    parcalar = [p.partition("\n") for p in re.split(r"(?m)^## ", metin)[1:]]
    return next((g for ad, _, g in parcalar if ad.strip() == v), parcalar[0][2] if parcalar else "").strip()


def topla(kok, v):
    yol = os.path.join(kok, "CHANGELOG.md")
    with open(yol, encoding="utf-8") as f:
        metin = f.read()
    dosyalar = sorted(glob.glob(os.path.join(glob.escape(kok), "notlar", "*.md")))
    notlar = []
    for d in dosyalar:
        with open(d, encoding="utf-8-sig") as f:
            notlar.append(f.read().strip())
    yeni = "\n".join(filter(None, notlar))
    if yeni:
        baslik = f"## {v}\n"
        if baslik in metin:                       # bölümü elle yazılmış: notlar onun başına eklenir
            metin = metin.replace(baslik, baslik + yeni + "\n", 1)
        else:
            bas, ayrac, son = metin.partition("\n## ")
            metin = f"{bas.rstrip()}\n\n{baslik}{yeni}\n" + (ayrac + son if ayrac else "")
        with open(yol, "w", encoding="utf-8", newline="\n") as f:
            f.write(metin)
    for d in dosyalar:
        os.remove(d)
    return bolum(metin, v)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(topla(".", sys.argv[1]) or "Değişiklikler için CHANGELOG.md dosyasına bak.")
