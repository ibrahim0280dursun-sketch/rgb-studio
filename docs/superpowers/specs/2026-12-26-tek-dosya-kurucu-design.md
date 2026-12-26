# Tek dosyalık kurucu (İbrahim 2026-12-26'da onayladı)

**Neden:** zip'i ayıklayıp içinden Kurulum.bat'ı bulmak ilk kez kuran için karışık. İstenen: tek dosya, çift tık; 50-80 MB çok büyük.

**Ne:** `RGB-Studio-Kurulum.exe` (~3 MB): dağıtım zip'i + küçük bir ayıklayıcı. Sorar, `%LOCALAPPDATA%\Programs\RGB Studio` klasörüne
açar, içindeki bugünkü `Kurulum.bat`'ı çalıştırır (Python yoksa ve paketler resmî kaynaklarından iner, OpenRGB yoksa kurulur).
Başka bir klasörde kurulu RGB Studio varsa dokunmaz, yerini söyler. Aynı klasördeyse dosyaları yeniler; ayarlar kalır.

**Yaklaşımlar**
- Seçilen: Windows'ta hazır gelen `csc.exe` ile derlenen tek C# dosyası, zip içine gömülü. Yeni araç yok.
- Inno Setup / NSIS: hazır sihirbaz, ama derlemeye yeni araç ve ikinci bir kaldırma yolu ekler.
- PyInstaller: 50-80 MB; reddedildi.

**Yayın:** `surum.yml` sürümü çıkardıktan sonra ayrı bir Windows işinde derleyip aynı sürüme ekler; bu iş bozulursa zip ve güncelleme etkilenmez.
Zip Releases'ta kalır (program oradan güncellenir).

**Bilinen sınır:** dosya imzasız: Windows ilk açılışta "bilinmeyen yayımcı" der. İnternet gerekir.
