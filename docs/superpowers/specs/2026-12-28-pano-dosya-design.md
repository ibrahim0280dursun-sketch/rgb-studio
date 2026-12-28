# Telefon ile PC arasında pano ve dosya

İbrahim 2026-12-28'de onayladı (ev dışında 90 MB sınırıyla).

## Ne yapar
- **Bilgisayar, Telefon sayfası:** "Telefon pano ve dosya aktarabilsin" (`phone_files`, kapalı gelir); "Telefona dosya ver" ile seçilen dosyalar listelenir (yalnızca bellekte, program kapanınca boşalır).
- **Telefon, PC > Telefon > Pano ve dosya:** yazıyı PC'nin panosuna yolla, PC'nin panosunu al (yalnızca düğmeyle), kopyala; dosya yolla (ilerlemeyle); verilen dosyaları indir.
- Gelen dosya `İndirilenler\RGB Studio`'ya yazılır, açılmaz.

## Kurallar
- Eşleşme ve izin gövde okunmadan denetlenir; aktarım sürerken izin kapanırsa ya da telefon unutulursa aktarım kesilir, yarım dosya silinir.
- Ad temizlenir (yol, denetim ve yön karakterleri, Windows'un yasak adları); aynı ad varsa "foto (2).jpg".
- Sınır evde 2 GB, tünelde 90 MB; pano 30.000 karakter, yalnızca yazı. Dosya 256 KB'lik parçalarla akar.
- İndirme, tarayıcı başlık yollayamadığı için 2 dakika içinde başlatılması gereken tahmin edilemez adresle yapılır.

## Yollar
- **Seçilen:** tek istekte akan gövde (`POST /dosya`) ve süreli indirme adresi (`GET /indir/<bilet>`).
- **Parçalı yükleme:** tünelde sınırı aşardı; yarım kalanları birleştirme ve temizleme ister. Seçilmedi.
- **JSON içinde base64:** dosya belleğe bütünüyle alınırdı. Seçilmedi.

## Kapsam dışı
Resim panosu, klasör yollama, yarım kalan aktarımı sürdürme.
