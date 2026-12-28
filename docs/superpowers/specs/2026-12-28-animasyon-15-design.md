# RGB Studio 15.00 ve mobil 3.00: animasyonlar, sekmeli Tema, kart ve başlık tasarımları

Durum: İbrahim'in onayını bekliyor (2026-12-28).

## Neden
İbrahim'in sözü: uygulamayı "liseye giden yazılım öğrencisi seviyesinde tutan konu" animasyonların olmaması. Bugün yalnızca düğmeler hareketli;
sayfalar, pencereler, paneller ve telefondaki sayfalar bir anda değişiyor.

## İbrahim'in istedikleri
- Animasyon her yerde: sayfa geçişleri, uygulamanın açılışı ve kapanışı, telefonda da aynısı. Hepsi özelleştirilebilir, her sayfanın geçişi ayrı seçilebilir.
- Animasyonlar temanın parçası.
- Tema sayfası aşağı doğru uzamasın: panel panel ve sekmeli; renkler ile animasyonlar ayrı sekmelerde.
- Her animasyonda tür seçimi: fade in, fade out, fade in out ve benzerleri.
- Uygulama açılışı için 3'ten fazla tasarım.
- Başlık ve kart tasarımları (fütüristik, minimal, cam ve benzerleri). Yalnızca dış çizim değişir, renkler temadan gelmeye devam eder.
- PC 15.00, mobil 3.00.
- İkinci tur: bütün başlık tasarımlarında yer seçimi (solda, ortada, sağda); beşer yeni kart ve başlık tasarımı; başlık ve yazı için ayrı yazı tipi,
  büyüklük, kalınlık, italik; Tema'dan eklenen yazı tipinin duvar kağıdı gibi sayfalarda da çıkması; sayfa geçişine daha çok hareket, tür ve hız eğrisi.

## Hedef dışı
Duvar kağıdı editörünün içi, Finans Studio, parmakla sayfa kaydırma, kullanıcının kendi CSS animasyonunu yazması, duvar kağıdındaki yazıların kendi ayarları (yalnızca yazı tipi listesi genişler), aynı ailenin dosyalarını (Regular, Bold) tek ad altında toplamak, açılışta ışıkların da oynaması.

## Olmaması gerekenler
- Kullanıcı animasyonu beklemez: yeni tıklama süren geçişi keser, geçiş sürerken tıklama çalışır.
- Yarıda kesilen animasyon sayfayı ya da pencereyi görünmez bırakmaz.
- Boştayken ek yük yoktur: yeni animasyonların hiçbiri sonsuz dönmez.

## Yaklaşımlar
1. **Tarayıcının kendi sayfa geçişi (View Transitions), seçilen.** Eski ve yeni sayfa aynı anda ekranda; küp, daire, perde gibi geçişler yalnızca CSS ile yazılır.
   Desteklemeyen eski telefonda sayfa bugünkü gibi bir anda açılır.
2. Yalnızca yeni sayfayı oynatmak: daha az kod, her yerde çalışır; ama küp ve kayma gibi iki sayfalı geçişler olmaz.
3. Hazır animasyon kitaplığı (GSAP, Motion): iki sayfayı bir arada tutma işini yine bizim yazmamız gerekir, pakete bağımlılık ekler.

## Denenenler (2026-12-28)
- `startViewTransition` gerçek arayüzde (sahte cihazlarla) çalıştı: iki sayfa aynı anda çizildi. Bilgisayardaki WebView2 159.
- `#sayfa`ya `view-transition-name` verilince kartların arkasındaki bulanıklık kayboluyor (sabit dururken bile). Bu yüzden ad yalnızca geçiş sırasında verilir.
  Düz, Aurora ve Spektrum zaten yumuşak: fark görünmez. Wallpaper Engine videosunda geçiş bitince bulanıklık 150 ms'de geri gelir (`--bulaniklik` 0'dan).
- Üst öğede `opacity` da bulanıklığı düşürüyor, yalnızca `transform` düşürmüyor.
- `Form.Opacity` WebView2'li pencereyi çerçevesiyle birlikte saydamlaştırıyor, 250 ms'de 55 adım. Çerçeve belirir / kaybolur; küçülme ve kesilme yalnızca içerikte.
- `corner-shape` (kesik, piksel ve oyuk köşe) bu sürümde var. Olmayan telefonda köşe yuvarlak kalır.
- 15 kart x 15 başlık x 3 yer, geniş ve dar kartta tarandı: taşan başlık yok. Bunun için arka planı yazı kadar olan başlıklarda `width: fit-content` şart (`max-content` dar kartta taşıyor).
- Zor hareketler (Saat, Noktalar, Girdap, Kapak, Küp) ve "Vurgu renginden" türü `::view-transition-old / -new` üzerinde çizildi. Saat ve Noktalar `mask` + `@property`,
  derinlikliler `::view-transition-image-pair` üzerinde `perspective`, üstte kalan eski sayfa `z-index: 1` ister.
- 75 geçiş art arda, bitmeleri beklenmeden: sonunda süren animasyon, gizli ya da maskeli kalan öğe yok (örnek sayfada).
- Diskten açılan sayfada `FontFace` ile dosyadan yazı tipi Edge'de yükleniyor. Wallpaper Engine'in kendi tarayıcısında denenmedi: olmazsa dosya `data:` olarak gömülür (o da çalıştı).

## Tasarım

### Tema sayfası
- Solda temalar, Kaydet / Vazgeç bugünkü yerinde ve hep görünür. Sağda yedi sekme, eşit genişlikte:
  Renkler, Tasarım (kart, başlık, başlığın yeri, köşeler), Yazı tipi, Düğmeler, Kaydırıcılar, Animasyonlar, Arka plan. Bugünkü ayarların hepsi durur, yalnızca yeri değişir.
- Sekmenin içi yan yana paneller. 1400 x 900 pencerede hiçbir sekme sayfayı kaydırmaz (bugün sağ kart 2111 piksel); 980 x 660'ta kayabilir.
- Tasarım, Düğmeler ve Animasyonlar'da canlı örnek ayarların yanında durur.
- Son açılan sekme hatırlanır. Arama (Ctrl+K) sonucu doğru sekmeyi açar: `ortak.js` `panelAc` gizli sekmeyi önce açar, dosya Finans Studio'ya da kopyalanır.
- Yeni yerleşim kuralları `stil.css`'e yazılır (`ortak.css` Finans Studio ile ortak).

### Kart ve başlık tasarımları
- Kart (15): Klasik (bugünkü), Cam, Minimal, Fütüristik, Neon, Köşebent, Piksel, Kabartma, Katmanlı, Çift çizgi, Geçişli (iki vurgu renkli çerçeve), Bilet (oyuk köşe),
  Yan bant, Kesikli, Teknik (kareli çizim kağıdı).
- Başlık (15): Sade (bugünkü), Alt çizgi, Şerit, Çubuk, Etiket, Parantez, Neon, Geçişli, Gösterge, Kanatlı (eski "Ortada": iki yanı çizgili), Kesik (eğik etiket), Noktalı,
  Çerçeveli, Fosforlu, Gölgeli.
- **Başlığın yeri:** Solda (bugünkü), Ortada, Sağda. 15 tasarımın hepsinde geçerli; tek seçim, tasarımdan ayrı ayar. Çizgiler yere uyar (Çubuk sağda sağ kenara geçer, Kanatlı'da kısa çizgi kenarda kalır).
  "?" ve kapatma düğmeleri hep sağ uçta kalır; ortadaki başlık onlara rağmen kartın ortasında durur. Bunun için başlığın yazısı kendi öğesine sarılır (bugün düğmelerle aynı `h2`'nin içinde çıplak yazı).
- Ayrı ayrı seçilir, yazılar ve kart içi değişmez. Bütün renkler tema değişkenlerinden gelir; sabit renk yazılmaz.
- Kart köşesi ayarı Klasik, Cam, Neon, Kabartma, Katmanlı ve Çift çizgi'de geçerlidir (Geçişli ve Kesikli'de de). Minimal, Köşebent, Yan bant ve Teknik köşelidir; Fütüristik, Piksel ve Bilet'te ayar kesiğin boyunu verir.
- Kartlar, pencereler ve telefondaki kartlar aynı tasarımı alır. "PC + mobil" kutucuğuyla telefona ayrısı verilebilir.
- Üç yeni hazır tema: Cam, Fütüristik, Minimal. Kendi renk, kart, başlık ve animasyonlarıyla gelir; öteki hazır temalar gibi düzenleyince kopyası oluşur.

### Yazı tipi
- İki panel: **Başlıklar** ve **Yazılar**. Her birinde yazı tipi, büyüklük, kalınlık (100-900), italik. Başlık: sayfa, kart ve pencere başlıkları; gerisi yazı.
- Büyüklük yüzde olarak: yazılar %80-130, başlıklar %80-160, 100 bugünkü boy. Başlıklar yazının büyüklüğünden etkilenmez.
- Bugün kalın duran yazılar (düğmeler, satır adları, değerler) seçilen kalınlıktan hep 200 fazladır (en çok 900): kalın yazı seçilince vurgu kaybolmaz.
- Başlığın yazı tipi ilk açılışta "Yazılarla aynı"dır: eski temalar değişmez.
- "Font ekle…" iki panelde de vardır, eklenen ad ikisinin listesine de gelir.
- Her dosyada bütün kalınlıklar yoktur. Değişken (`fvar` tablolu) .ttf / .otf 100-900 arasında tam çalışır (`FontFace` `weight: "100 900"`);
  tek kalınlıklıda 600 ve üstünü tarayıcı kendisi kalınlaştırır, altı aynı görünür. Panelin "?"i bunu yazar.
- **Öteki sayfalar:**
  - Duvar kağıdı: editördeki 28 adlık sabit liste (`editor.js` `FONT`) yerine Tema'daki liste gelir (`yazitipi.liste`), eklenenler en üstte.
    Kaydederken kullanılan eklenmiş yazı tiplerinin dosyası duvar kağıdının klasörüne kopyalanır (resimler gibi içeriğinden adla; `proje.kaydet`) ve sayfa oradan yükler: Wallpaper Engine programın klasörünü göremez.
    Yalnızca `yazitipi.eklenenler()` içindeki dosyalar kopyalanır; tasarımdan gelen ad yol olarak kullanılmaz.
  - Işıklar'daki oda çizimi ve Fan eğrisinin sayıları bugün hep Segoe UI: temanın yazı tipine geçer.
  - Telefon: başlık ve yazı ayrı, "PC + mobil" ile telefona ayrısı. Kumanda sayfası eklenen dosyayı bilgisayardan zaten alıyor.

### Animasyonlar
Her yerin dört ayarı var: hareket, tür, süre (100-1500 ms), hız eğrisi. "Oynat" düğmesi taslağı hemen gösterir.

| Yer | Hareketler |
|---|---|
| Sayfa geçişi (25) | Kay, Ters kay, Alttan gel, Üstten in, Yakınlaş, Uzaklaş, Küp, Çevir, Yaprak, Daire (tıklanan düğmeden açılır), Perde, Çapraz, Jaluzi, Bozulma, Yerinde, Elmas, Yıldız, Saat, Noktalar, Girdap, Sarkaç, Deste, Akordeon, Düşüş, Kapak; artı Rastgele, Yok |
| Uygulama açılışı; ayrı seçimle kapanışı (aynı liste, tersten) | Eski televizyon, Büyüyerek, Alttan yüksel, Perde, Daire, Çapraz kesik, Tarama, Bozulma, Netleşerek, Kapı, Logo çizimi, Işık dalgası, Rastgele, Yok |
| Kartların gelişi, pencereler, menüler ve balonlar, paneller, bildirimler | Yükselerek, Alçalarak, Yandan, Büyüyerek, Çevrilerek, Açılarak, Yerinde, Yok |

- **Tür (13):** Solma yok, Belirerek gel (fade in), Solarak git (fade out), Belir ve sol (fade in out), Karararak, Beyazlaşarak, Bulanıklaş, Parla, Vurgu renginden (temanın vurgu renginin içinden geçer),
  Siyah beyaz, Renk kayması, Negatif, Eski film. Hareketten bağımsızdır, her hareketle birleşir.
- **Hız eğrisi (16):** `tema.EGRILER`'deki 9 eğriye ("Kendi" yalnızca düğmeler içindir) 7 yenisi eklenir: Sekerek, Salınarak (`linear()`), Yumuşak iniş, Ani, Ağır kalkış, İpeksi, Çok adımlı. Tek liste: yenileri düğme animasyonlarında da çıkar.
  Değerler: Sekerek `linear(0, .06, .25, .56, 1 36%, .81, .75, .81, 1 73%, .94, 1 91%, .98, 1)`, Salınarak `linear(0, .5 9%, 1.25 20%, 1.32 25%, .9 40%, .87 45%, 1.05 60%, 1.06 65%, .98 80%, 1)`,
  Yumuşak iniş `cubic-bezier(.16, 1, .3, 1)`, Ani `cubic-bezier(.05, .95, .1, 1)`, Ağır kalkış `cubic-bezier(.75, 0, .9, .3)`, İpeksi `cubic-bezier(.65, 0, .35, 1)`, Çok adımlı `steps(10)`.
  Solma eğriden etkilenmez (`ease`): sekerek ve salınarak giden eğriler saydamlıkta yanıp sönme yapar.
- **Sayfaya özel:** "Bütün sayfalar" ayarı geçerlidir; istenen sayfaya ayrısı verilir ve geri alınabilir. Gidilen sayfanın animasyonu oynar.
  PC'nin 12 sayfası ve telefonun 5 sayfası (Fare, Ekran, Modlar, Işıklar, PC) aynı listede, iki başlık altında. Telefondaki PC sekmeleri sayfa geçişinin genel ayarını kullanır.
- Menüdeki seçili işareti yeni sayfaya kayar; süresi sayfa geçişininki.
- Tuş ızgarasının açılıp kapanması sayfa geçişi sayılır; sayfaları arasında parmakla kaydırma bugünkü gibi kalır.
- **PC açılışı:** ilk açılışta tam animasyon, tepsiden dönüşte aynısı yarı sürede. Tepsiye inerken ve çıkarken kapanış oynar, sonra pencere gizlenir.
  Süreyi Python sayar, sayfanın cevabını beklemez: sayfa takılsa da pencere kapanır. Windows kapanırken ve güncelleme yeniden başlatırken animasyon yoktur.
- **Telefon açılışı:** uygulamanın kendi ekranında oynar, bilgisayara bağlanınca kumanda sayfası aynı animasyonla gelir. Geri tuşuyla çıkarken kapanış oynar.
- Windows'ta ya da telefonda animasyonlar kapalıysa hiçbiri oynamaz; Animasyonlar sekmesi bunu yazar.

### Kayıt
- Temaya eklenenler: `kart_tasarim`, `baslik_tasarim`, `baslik_yer`, `baslik_font` (boş: yazılarla aynı), `baslik_boy`, `baslik_kalin`, `baslik_italik`, `yazi_boy`, `yazi_kalin`, `yazi_italik` (yazının tipi bugünkü `font`), `anim` (yer -> hareket, tür, ms, eğri), `anim_sayfa` (sayfa -> aynı dörtlü, yalnızca ayrılanlar).
  Hepsi `tema.MOBIL`'e girer. Sayfa kimlikleri PC'de ve telefonda çakışmıyor, tek sözlük yeter.
- Tema paylaşılabildiği için gelen değer güvenilmez: `theme_full` listede olmayanı varsayılana çevirir, süreyi sınıra çeker, bilinmeyen sayfayı atar. CSS'e yalnızca bilinen anahtarlar gider.
- Eski temalarda kart, başlık ve yazılar bugünkü gibi kalır, animasyonlar varsayılanla açılır.

### Dosyalar
- Yeni `arayuz/hareket.css` ve `arayuz/hareket.js`: PC ve telefon birlikte kullanır. Kart ve başlık tasarımları `arayuz/cizim.css`.
- Değişenler: `kopru.js` (`sayfaAc`, `pencereAc`, `menuAc`), `sayfalar/tema.js`, `gorunum.js`, `telefon/telefon.js`, `studio/tema.py`, `studio/kopru.py`, `studio/pencere.py`, `studio/telefon.py`, `studio/yazitipi.py`, `studio/duvar_studio/`, `duvar/editor.js`, `duvar/cizim.js`, `sayfalar/isiklar.js`, `sayfalar/sahne_cizim.js`, `sayfalar/fan.js`, `android/`.
- Sayfanın HTML'i ve betiği geçiş başlamadan yüklenir: geçiş sırasında ekran donuk kalmaz.

## Yapım sırası
Tek dal (`claude/animasyon-15`), her adım ayrı commit, sonunda tek PR. Ara adımlar yayınlanmaz, hepsi 15.00 ile gelir.
0. PR 220 (düğme animasyon süresi) birleşti, dal onun üstünde (14.131). Bitti.
1. Tema sayfası sekmeleri: yeni özellik yok, bugünkü ayarlar yer değiştirir.
2. Kart ve başlık tasarımları, başlığın yeri, üç hazır tema.
3. Yazı tipi sekmesi; duvar kağıdı, Işıklar ve Fan.
4. PC sayfa geçişleri ve Animasyonlar sekmesi.
5. PC'nin geri kalanı: kartlar, pencereler, menüler, paneller, bildirimler, açılış ve kapanış.
6. Telefon sayfası, Android uygulaması 3.00 (`versionCode` ve `KABUK_SURUM` 24, imzalı APK Actions'tan).
7. Hız ölçümü, sürüm notu, `APP_VERSION = "15.00"`, PR.

`APP_VERSION` elle yalnızca bu ana sürüm için yazılır; sonraki yayın kendiliğinden 15.1 olur.

## Denetim
- `arayuz_test`: tema doğrulaması (bozuk, eski, paylaşılan tema), CSS'e giden değerler. `telefon_test`: telefona ayrı animasyon, sürüm eşleşmesi. `ortak_test`: ortak dosyalar.
- Python ile CSS / JS listeleri aynı mı: listedeki her hareket, tür ve tasarımın kuralı var.
- Tarayıcıda: bütün hareket ve türler art arda hızla; sonunda süren animasyon ve gizli kalan öğe yok.
- Her kart ve başlık tasarımı üç yerde, bütün sayfalarda, açık ve koyu temada, telefonda görüntüyle: taşan yazı, okunmayan renk, kesilen odak çerçevesi yok.
- Yazı en büyük ve en kalınken (%130, başlık %160, 900) bütün sayfalar: üst üste binen ve düğmeden taşan yazı yok.
- `duvar_test`: eklenen yazı tipi kayıtta klasöre kopyalanır, uydurma ad ya da yol kopyalanmaz. Sonra gerçek Wallpaper Engine'de görüntü.
- Hız gerçek pencerede ya da Edge'de ölçülür (uygulama içindeki tarayıcı arka planda saniyede 2 kare çiziyor). En ağır sayfa Sistem ve canlı sahnesi olan Işıklar:
  geçişte 60 kare / sn (en ağırları Bulanıklaş türü, Noktalar ve Jaluzi); düşerse geçiş boyunca canlı sahne karesi durdurulur. Sayfanın açılması bugünkünden yavaş olmaz.
- Gerçek pencerede açılış, tepsiye inme, dönüş, çıkış; oyun öndeyken denenmez. Gerçek telefonda deneme İbrahim'de.
