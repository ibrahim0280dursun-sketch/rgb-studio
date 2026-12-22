# Duvar Studio: tasarım

Durum: plan ve yaklaşım 2026-12-21'de İbrahim tarafından onaylandı; çoklu ekran aynı mesajda ana amaç olarak eklendi.
Aynı gün ilk sürüm de onaylandı; dinamik ekranlar ve indirilenleri düzenleme eklendi.
2026-12-22'de RGB Studio'ya "Duvar kağıdı" sayfası olarak taşındı (4. aşama): `program/dosyalar/arayuz/duvar/`, `program/dosyalar/studio/duvar_studio/`.

## Amaç

Boyutları farklı birden çok ekranı olan biri, bütün ekranlarını tek şablon üzerinde görerek duvar kağıdı
hazırlasın ve sonucu Wallpaper Engine'e **tek parça** olarak versin. Önce ayrı uygulama, sonra RGB Studio'nun bir sayfası.

## Şablon (asıl özellik)

- **Hiçbir ekran ölçüsü kodda sabit değildir.** Sayı, boyut ve diziliş her bilgisayarda Windows'tan okunur (ör. yan yana üç
  aynı ekran). Öğe konumu ve boyutu ekrana oranla tutulur. Örnek, İbrahim'in düzeni:
  - ekran 1: 2560×1440, Windows konumu (0, 0)
  - ekran 2: 1920×1080, Windows konumu (344, -1080), yani ekran 1'in üstünde
  - ikisini saran alan (çıktı): 2560×2520
- Üç iç içe alan vardır:
  1. **Tüm duvar kağıdı:** foto ya da video. Ekranlardan taşabilir; arkada kaydırılır ve büyütülür.
  2. **Ekranlar:** numaralı çerçeveler. Dışlarında kalan yer editörde soluk görünür, masaüstünde görünmez.
  3. **Öğeler:** saat, müzik vb. Bir ekrana aittir ve konumu o ekrana göre tutulur; başka ekrana sürüklenebilir.
- Parallax payı ekranların dışına taşan bölümden gelir; kenarda boşluk görünmeyecek kadar en az büyütme zorunludur.
- Tek ekran aynı şablonun tek çerçeveli hâlidir, ayrı kip yoktur.

## Yaklaşımlar

- **A) Web türü duvar kağıdı (seçildi).** Önizleme ile sonuç aynı koddan çıkar; saat, müzik bilgisi, ses ve fare canlıdır.
  Eksisi: Wallpaper Engine'in Android uygulamasında çalışmaz.
- **B) Scene türü.** Hazır efekti çok, ama biçim kapalı; güncellemede bozulabilir.
- **C) Video çıktısı.** En basiti, ama saat ve müzik canlı olamaz.

Tek parça sunma: Wallpaper Engine'in "Stretch single wallpaper" düzeni kullanılır, çıktı saran alan boyutundadır.

## İlk sürüm

- Foto / video, saat, tarih, müzik kartı (yalnızca gösterir), ses çubukları, basit parallax.
- Kaydet; Masaüstüne uygula.
- Kendi duvar kağıtlarımız `wallpaper_engine/projects/myprojects/` altına yeni klasör olarak yazılır; var olan projelere dokunulmaz.

## Var olan duvar kağıtlarını düzenleme

- Kendi yaptıklarımız bütün ayarlarıyla yeniden açılır.
- İndirilen bir duvar kağıdı **kopya olarak** açılır; atölye klasörüne dokunulmaz, sonuç yeni proje olur.
  - scene: `scene.pkg` içindeki ana görsel tam çözünürlükte çıkarılır. Scene'in kendi hareketleri ve saati gelmez.
  - video: açılırken WebM'e çevrilir (aşağıda).
  - web: ilk sürümde açılmaz; başkasının sayfası kendi ayarlarıyla birlikte gömülmek ister, ayrıca denenecek.
- Çıkarılan görsel kişisel kullanım içindir; atölyeye yükleme özelliği yoktur.

## İlk sürümde yok

Yağmur / kar, otomatik arka plan ayırma, Workshop'a yükleme, şarkı değiştirme düğmeleri. Saydam PNG katmanları 3. aşamadadır.

## Kısıtlar

- Python + pywebview + düz HTML / CSS / JS (RGB Studio ile aynı; çatı ve derleme yok). 4. aşamada oraya taşınır.
- Düğmeler aynı yükseklik ve genişlikte olur.

## Aşamalar

1. Deneme (aşağıdaki sonuçlar).
2. İlk sürüm.
3. Derinlik katmanları.
4. RGB Studio'da "Duvar Kağıdı" sayfası.

## Deneme sonuçları (2026-12-21)

Önce ayrı bir pencerede (Wallpaper Engine 2.8.52, Chrome 146), sonra iki ekranlı gerçek masaüstünde (2.9.74, Chrome 156) denendi.

| Ne | Sonuç |
|---|---|
| MP4 (H.264) | **Oynamıyor** (`no supported streams`): video WebM'e çevrilmeli |
| WebM | Oynuyor; `canPlayType` VP9 ve AV1 için "probably" |
| Müzik bilgisi ve kapak | Geliyor |
| Ses verisi | Geliyor: 128 değer; 1'i aşabiliyor (3,1 görüldü), çizerken sınırlanmalı |
| Fare | Masaüstünde iki ekranda da geliyor, konum bütün tuvale göre |
| "Tek duvar kağıdını uzat" ile iki ekran | Çalışıyor: sayfa 2560×2520, ölçek 1; çerçeveler iki ekrana da tam oturdu |

Uygulama için sonuçlar:

- Uzatma düzeni açıkken `wallpaper64.exe -control openWallpaper -file <project.json>` iki ekranı birden kaplar.
- Düzenin kendisini değiştiren bir komut bulunmadı; kullanıcı Wallpaper Engine'de bir kez "Tek duvar kağıdını uzat"ı seçer.
  Seçim `config.json` içinde `wallpaperconfig.layout` alanında durur (0: ekran başına, 1: uzat); uygulama yalnızca okuyup
  uyarır, dosyaya yazmaz.

## Video çevirme (ffmpeg yok; İbrahim uygulamanın içinde olmasını istedi)

- `arayuz/duvar/video.js` MP4 / MOV kutularını okur ve WebM yazar; çözme ve sıkıştırma WebView2'nin WebCodecs'idir (AV1 ekran kartıyla,
  yoksa VP9, yoksa VP8). H.264 ve HEVC okunur; parçalı MP4, MKV ve AVI okunmaz. Ses alınmaz.
- Boyut sınırı yok: yalnızca `moov` kutusu ve sıradaki 16 MB okunur, sonuç küme küme Blob'a yazılır.
- Çevirme arkada sürer; editör bu arada MP4'ün aslını oynatır, kaydetme çevirmenin bitmesini bekler.
- Sürücü 4K'da 30 fps'ten fazlasını reddediyor: hız en çok 30 bildirilir, bit hızı ona göre küçültülür, zamanlar aynı kalır.
- 60 fps'ten hızlı video 60'a seyreltilir. Anahtar kare yalnızca ilk karedir (ekran kartının anahtar kareleri soluk: 35 dB'e karşı 44 dB).
- Denendi (RTX 4060 Ti): 60 sn'lik 3440×1440 video yaklaşık 12 sn'de, bütün kareleriyle; Wallpaper Engine'de oynuyor.

## Gerçek boyuta göre hizalama (onaylandı; varsayılan açık, kapatılabilir)

Ekran 1 yaklaşık 60 cm / 2560 piksel, ekran 2 yaklaşık 53 cm / 1920 piksel. Aynı görüntü piksel piksel
yayılırsa ekran 2'de yaklaşık %18 daha büyük görünür ve ekranların birleştiği yerde çizgiler tutmaz. Web türünde her ekranın
arka planı ayrı ölçeklenebildiği için bu düzeltilebilir.

## İndirilen web duvar kağıtları

- Klasör projeye kopyalanır, sayfaya `arayuz/duvar/kopru.js` eklenir; ayar, ses, şarkı ve fare bilgisi dış sayfadan iletiyle gider.
- Wallpaper Engine çerçevede yerel dosya açmıyor (`src` ve `srcdoc` boş kalıyor). Çalışan yol: sayfanın metni `web.js`'te durur,
  çerçeveye `document.write` ile yazılır, dosya yolları `<base>` ile bulunur.
- Varsayılan: her ekranda ayrı ayrı. İstenirse tek parça olarak bütün ekranlara yayılır (her ekranda ayrı kopya çalışır).

## Öğeler

`arayuz/duvar/ogeler.js`: 9 saat, 7 tarih, 3 müzik kartı, 6 ses çubuğu modeli ve 6 efekt. Yeni model = `MODEL` içine bir kayıt.
Kenar tutamacı bir yönde uzatır (`gx`, `gy`), köşe tutamacı oranı koruyarak büyütür (`boyut`); karşı kenar yerinde kalır.
