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

## Hedef dışı
Duvar kağıdı editörünün içi, Finans Studio, parmakla sayfa kaydırma, kullanıcının kendi CSS animasyonunu yazması, açılışta ışıkların da oynaması.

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
- `corner-shape` (kesik ve piksel köşe) bu sürümde var. Olmayan telefonda köşe yuvarlak kalır.

## Tasarım

### Tema sayfası
- Solda temalar, Kaydet / Vazgeç bugünkü yerinde ve hep görünür. Sağda yedi sekme, eşit genişlikte:
  Renkler, Tasarım, Yazı ve köşeler, Düğmeler, Kaydırıcılar, Animasyonlar, Arka plan. Bugünkü ayarların hepsi durur, yalnızca yeri değişir.
- Sekmenin içi yan yana paneller. 1400 x 900 pencerede hiçbir sekme sayfayı kaydırmaz (bugün sağ kart 2111 piksel); 980 x 660'ta kayabilir.
- Tasarım, Düğmeler ve Animasyonlar'da canlı örnek ayarların yanında durur.
- Son açılan sekme hatırlanır. Arama (Ctrl+K) sonucu doğru sekmeyi açar: `ortak.js` `panelAc` gizli sekmeyi önce açar, dosya Finans Studio'ya da kopyalanır.
- Yeni yerleşim kuralları `stil.css`'e yazılır (`ortak.css` Finans Studio ile ortak).

### Kart ve başlık tasarımları
- Kart (10): Klasik (bugünkü), Cam, Minimal, Fütüristik, Neon, Köşebent, Piksel, Kabartma, Katmanlı, Çift çizgi.
- Başlık (10): Sade (bugünkü), Alt çizgi, Şerit, Çubuk, Etiket, Parantez, Neon, Geçişli, Gösterge, Ortada.
- Ayrı ayrı seçilir, yazılar ve kart içi değişmez. Bütün renkler tema değişkenlerinden gelir; sabit renk yazılmaz.
- Kart köşesi ayarı Klasik, Cam, Neon, Kabartma, Katmanlı ve Çift çizgi'de geçerlidir. Minimal ve Köşebent köşelidir; Fütüristik ve Piksel'de ayar kesiğin boyunu verir.
- Kartlar, pencereler ve telefondaki kartlar aynı tasarımı alır. "PC + mobil" kutucuğuyla telefona ayrısı verilebilir.
- Üç yeni hazır tema: Cam, Fütüristik, Minimal. Kendi renk, kart, başlık ve animasyonlarıyla gelir; öteki hazır temalar gibi düzenleyince kopyası oluşur.

### Animasyonlar
Her yerin dört ayarı var: hareket, tür, süre (100-1500 ms), hız eğrisi. "Oynat" düğmesi taslağı hemen gösterir.

| Yer | Hareketler |
|---|---|
| Sayfa geçişi | Kay, Ters kay, Alttan gel, Üstten in, Yakınlaş, Uzaklaş, Küp, Çevir, Yaprak, Daire (tıklanan düğmeden açılır), Perde, Çapraz, Jaluzi, Bozulma, Yerinde, Rastgele, Yok |
| Uygulama açılışı; ayrı seçimle kapanışı (aynı liste, tersten) | Eski televizyon, Büyüyerek, Alttan yüksel, Perde, Daire, Çapraz kesik, Tarama, Bozulma, Netleşerek, Kapı, Logo çizimi, Işık dalgası, Rastgele, Yok |
| Kartların gelişi, pencereler, menüler ve balonlar, paneller, bildirimler | Yükselerek, Alçalarak, Yandan, Büyüyerek, Çevrilerek, Açılarak, Yerinde, Yok |

- **Tür:** Solma yok, Belirerek gel (fade in), Solarak git (fade out), Belir ve sol (fade in out), Karararak, Bulanıklaş, Parla. Hareketten bağımsızdır, her hareketle birleşir.
- **Hız eğrisi:** düğme animasyonları için eklenen liste (`tema.EGRILER`, PR 220) aynen kullanılır.
- **Sayfaya özel:** "Bütün sayfalar" ayarı geçerlidir; istenen sayfaya ayrısı verilir ve geri alınabilir. Gidilen sayfanın animasyonu oynar.
  PC'nin 12 sayfası ve telefonun 5 sayfası (Fare, Ekran, Modlar, Işıklar, PC) aynı listede, iki başlık altında. Telefondaki PC sekmeleri sayfa geçişinin genel ayarını kullanır.
- Menüdeki seçili işareti yeni sayfaya kayar; süresi sayfa geçişininki.
- Tuş ızgarasının açılıp kapanması sayfa geçişi sayılır; sayfaları arasında parmakla kaydırma bugünkü gibi kalır.
- **PC açılışı:** ilk açılışta tam animasyon, tepsiden dönüşte aynısı yarı sürede. Tepsiye inerken ve çıkarken kapanış oynar, sonra pencere gizlenir.
  Süreyi Python sayar, sayfanın cevabını beklemez: sayfa takılsa da pencere kapanır. Windows kapanırken ve güncelleme yeniden başlatırken animasyon yoktur.
- **Telefon açılışı:** uygulamanın kendi ekranında oynar, bilgisayara bağlanınca kumanda sayfası aynı animasyonla gelir. Geri tuşuyla çıkarken kapanış oynar.
- Windows'ta ya da telefonda animasyonlar kapalıysa hiçbiri oynamaz; Animasyonlar sekmesi bunu yazar.

### Kayıt
- Temaya eklenenler: `kart_tasarim`, `baslik_tasarim`, `anim` (yer -> hareket, tür, ms, eğri), `anim_sayfa` (sayfa -> aynı dörtlü, yalnızca ayrılanlar).
  Dördü de `tema.MOBIL`'e girer. Sayfa kimlikleri PC'de ve telefonda çakışmıyor, tek sözlük yeter.
- Tema paylaşılabildiği için gelen değer güvenilmez: `theme_full` listede olmayanı varsayılana çevirir, süreyi sınıra çeker, bilinmeyen sayfayı atar. CSS'e yalnızca bilinen anahtarlar gider.
- Eski temalarda kart ve başlık bugünkü gibi kalır, animasyonlar varsayılanla açılır.

### Dosyalar
- Yeni `arayuz/hareket.css` ve `arayuz/hareket.js`: PC ve telefon birlikte kullanır. Kart ve başlık tasarımları `arayuz/cizim.css`.
- Değişenler: `kopru.js` (`sayfaAc`, `pencereAc`, `menuAc`), `sayfalar/tema.js`, `gorunum.js`, `telefon/telefon.js`, `studio/tema.py`, `studio/kopru.py`, `studio/pencere.py`, `studio/telefon.py`, `android/`.
- Sayfanın HTML'i ve betiği geçiş başlamadan yüklenir: geçiş sırasında ekran donuk kalmaz.

## Yapım sırası
Tek dal (`claude/animasyon-15`), her adım ayrı commit, sonunda tek PR. Ara adımlar yayınlanmaz, hepsi 15.00 ile gelir.
0. PR 220 (düğme animasyon süresi) birleşir, dal güncellenir.
1. Tema sayfası sekmeleri: yeni özellik yok, bugünkü ayarlar yer değiştirir.
2. Kart ve başlık tasarımları, üç hazır tema.
3. PC sayfa geçişleri ve Animasyonlar sekmesi.
4. PC'nin geri kalanı: kartlar, pencereler, menüler, paneller, bildirimler, açılış ve kapanış.
5. Telefon sayfası, Android uygulaması 3.00 (`versionCode` ve `KABUK_SURUM` 24, imzalı APK Actions'tan).
6. Hız ölçümü, sürüm notu, `APP_VERSION = "15.00"`, PR.

`APP_VERSION` elle yalnızca bu ana sürüm için yazılır; sonraki yayın kendiliğinden 15.1 olur.

## Denetim
- `arayuz_test`: tema doğrulaması (bozuk, eski, paylaşılan tema), CSS'e giden değerler. `telefon_test`: telefona ayrı animasyon, sürüm eşleşmesi. `ortak_test`: ortak dosyalar.
- Python ile CSS / JS listeleri aynı mı: listedeki her hareket, tür ve tasarımın kuralı var.
- Tarayıcıda: bütün hareket ve türler art arda hızla; sonunda süren animasyon ve gizli kalan öğe yok.
- Her kart ve başlık tasarımı bütün sayfalarda, açık ve koyu temada, telefonda görüntüyle: taşan yazı, okunmayan renk, kesilen odak çerçevesi yok.
- Hız gerçek pencerede ya da Edge'de ölçülür (uygulama içindeki tarayıcı arka planda saniyede 2 kare çiziyor). En ağır sayfa Sistem ve canlı sahnesi olan Işıklar:
  geçişte 60 kare / sn; düşerse geçiş boyunca canlı sahne karesi durdurulur. Sayfanın açılması bugünkünden yavaş olmaz.
- Gerçek pencerede açılış, tepsiye inme, dönüş, çıkış; oyun öndeyken denenmez. Gerçek telefonda deneme İbrahim'de.
