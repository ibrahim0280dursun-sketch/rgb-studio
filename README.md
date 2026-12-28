# RGB Studio

Kasa fanları, anakart, RAM, ekran kartı, klavye ve fare ışıklarını tek yerden yöneten,
fan hızlarını da ayarlayan Windows programı (Python + HTML arayüz, ışıklar OpenRGB üzerinden).

## Kullanmak isteyenler
GitHub'daki **Releases** sayfasından en yeni `RGB-Studio-Kurulum.exe` dosyasını indirip çift tıkla. Windows "bilinmeyen yayımcı" derse: Ek bilgi > Yine de çalıştır.
Klasörü kendin seçmek istersen `RGB-Studio-v*.zip` dosyasını aç, içindeki **Kurulum.bat**'a çift tıkla.
Kaldırmak için Windows Ayarlar > Uygulamalar > RGB Studio (ya da programda Sistem > Programı kaldır, `dosyalar` klasöründeki **Kaldir.bat**).
Ayrıntılar: `program/dosyalar/KURULUM REHBERİ.txt`.

## Geliştirenler
- Kod: `program/dosyalar/rgb_studio.py` (giriş noktası) ve `program/dosyalar/studio/` (konu konu modüller, harita: `docs/harita.md`)
- Testler: `python testler/testleri_calistir.py` (gerçek ekran / OpenRGB gerekmez)
- Proje notları, donanım, kurallar, öğrenilen dersler: `PROJE NOTLARI.md`
- Sürüm geçmişi: `CHANGELOG.md` (eski sürümler git geçmişinde)

## Lisans
[GNU GPL v3](LICENSE). İçindeki üçüncü taraf programlar kendi lisanslarıyla gelir (TranslucentTB: `program/dosyalar/translucenttb/LICENSE.md`; Virtual Display Driver: `program/dosyalar/ek_ekran/LICENSE.txt`).
