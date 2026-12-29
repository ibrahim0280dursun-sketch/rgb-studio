# Sürüm geçmişi

## 15.2
- Kart tasarımı: Kabartma ve Geçişli artık kartları opak yapmıyor, arka plan temanın şeffaflığıyla görünüyor.
- Kart tasarımı: her çizim kendi köşesiyle gelir (Fütüristik kesik, Piksel basamaklı, Bilet oyuk, Cam ve Kabartma yuvarlak); kart köşesi ayarı 0 iken hepsi düz dikdörtgen kalmıyor.
- Kart tasarımı: köşenin şeklini artık tasarım verir, kart köşesi ayarı yalnızca keskinliğini yumuşatır. Bilet'in delikleri Köşeli'de kare, Yassı'da yuvarlak kesilir; Fütüristik, Piksel, Köşebent ve ötekiler de şeklini korur.
- Menü: bir sayfa açılırken (geçiş animasyonu sürerken) başka bir menü tuşuna basılınca artık beklenmez, hemen o sayfa açılır. Telefon sayfasında da öyle.
- Sistem > Özellikler'de kapalı olan ısı uyarısı, oyun ışığı ve bildirim ışığı artık Işıklar'da hiç görünmez; üçü de kapalıysa Mod sekmesi de kalkar.
- Bu üçünü Sistem'den açtıktan sonra Işıklar > Mod'dan ayrıca açıp kapatabilirsin: iki anahtar artık birbirini değiştirmez. Şu an açık olanlar açık kalır.
- Tema > Yazı tipi: büyüklük artık piksel; yanındaki sayıya tıklayıp klavyeyle de yazabilirsin (10 px'e kadar küçülür).
- Kalınlık ayarı yalnızca birden çok kalınlığı olan yazı tiplerinde görünür. Tek kalınlıklı bir yazı tipi seçince yazı kendi kalınlığıyla gösterilir.
- Düz / İtalik düğmelerinin yerine "İtalik" kutucuğu geldi.

## 15.1
- Duvar kağıdı: 10 yeni hava durumu modeli: Simgeli, Küçük rozet, Ayrıntılı kart (hissedilen, nem, rüzgâr), Saat saat, 5 günlük, Haftalık liste, Sıcaklık eğrisi, Yağış olasılığı, Gün ışığı, Rüzgâr pusulası.
- Duvar kağıdı: öğeye sağ tıklayınca hızlı menü açılır: Öne al, Arkaya al, Çoğalt, Yatay ortala, Dikey ortala, Sil.

## 15.00
- Her yere animasyon geldi: sayfa geçişleri, programın açılışı ve kapanışı, kartlar, pencereler, menüler, paneller ve bildirimler. Hepsi Tema > Animasyonlar'dan ayarlanır; her birinin yanındaki "Oynat" düğmesi hemen gösterir.
- Sayfa geçişi için 25 hareket (Kay, Küp, Yaprak, Yıldız, Saat, Girdap…), 13 tür (Belirerek gel, Solarak git, Belir ve sol, Bulanıklaş, Vurgu renginden, Eski film…) ve 16 hız eğrisi var; süre 0,1 ile 1,5 saniye arasında. İstersen "Rastgele" seç.
- Her sayfaya ayrı geçiş verilebilir (Tema > Animasyonlar > Sayfaya özel geçişler), telefonun sayfalarına da.
- Programın açılışı ve kapanışı için 12 tasarım: Eski televizyon, Büyüyerek, Alttan yüksel, Perde, Daire, Çapraz kesik, Tarama, Bozulma, Netleşerek, Kapı, Logo çizimi, Işık dalgası. Açılış ile kapanış ayrı seçilir.
- Tema sayfası sekmelere bölündü: Renkler, Tasarım, Yazı tipi, Düğmeler, Kaydırıcılar, Animasyonlar, Arka plan. Artık aşağı doğru uzun uzun kaydırılmıyor.
- 15 kart ve 15 başlık tasarımı: Cam, Minimal, Fütüristik, Neon, Piksel, Bilet, Teknik ve ötekiler. Yalnızca çizim değişir, renkler seninkiler kalır. Başlıklar bütün tasarımlarda solda, ortada ya da sağda durabilir.
- Üç yeni hazır tema: Cam, Fütüristik, Minimal. Her biri kendi renkleri, çizimi ve animasyonlarıyla gelir.
- Başlıklar ve yazılar için ayrı yazı tipi seçilir; ikisinin de büyüklüğü, kalınlığı ve italiği ayarlanır. Eklediğin yazı tipi Duvar kağıdı sayfasında da çıkar.
- Telefon uygulaması 3.00: sayfa geçişleri, açılış ve kapanış animasyonu telefonda da oynar; bilgisayarla aynı ya da ayrı ayarlanabilir. Açılış ve kapanış için telefondaki uygulamayı bir kez güncellemek gerekir.
- Windows'ta ya da telefonda animasyonlar kapatılmışsa program da oynatmaz.

## 14.131
- Tema > Düğme animasyonları: üzerine gelince ve tıklayınca için ayrı animasyon süresi ve on animasyon şekli (Düz, Yumuşak, Yaylı, Adımlı…). Nabız, Zıpla ve Gökkuşağı artık sonsuza kadar sürmez: "En uzun süre" dolunca durur (başlangıçta 3 sn, 0 = sınırsız).
- Bütün renk seçicilerde "Görünürlük" kaydırıcısı var; hex koduna 8 hane yazınca da ayarlanır (`#0000ff80` = yarı saydam mavi). Duvar kağıdı öğeleri, hava efektleri, Modlar'daki ekran rengi ve telefondaki tuş renkleri artık saydam olabilir
- Işık renklerinde görünürlük parlaklık demektir: %50 mavi, yarı parlak mavi yanar; %0 seçilen renk söner

## 14.130
- Duvar kağıdı: "Kütüphaneden aç" penceresinde kendi yaptığın duvar kağıtları köşedeki çarpıyla silinir ve Geri Dönüşüm Kutusu'na gider; masaüstünde ya da düzenleyicide açık olan silinmez.

## 14.129
- Duvar kağıdı: renkler artık ışıklardaki renk penceresiyle seçilir (hex kodu ve ekrandan renk alma dahil); seçerken önizlemede görünür, Vazgeç eski renge döndürür.

## 14.128
- Isı uyarısında ekran kartı ve işlemci ayrıldı: ikisinin de derecesi ve yanacak cihazları ayrı seçilir.
- Oyun ışıklarında her olayın cihazı ayrı seçilir: can klavyede, öldürme farede yanabilir.
- Bildirim ışığında her uygulama kendi seçtiğin cihazlarda yanar.
- Mod sekmesindeki modların rengi (başlıktaki nokta ve cihazların altındaki şerit) değiştirilebilir.
- Tepkiler: fare seçenekleri artık fare çizimiyle gösteriliyor. Kısayol tuşları öne geçti; Tepki renkleri yalnızca "Renk değiştir" bir tuşa ya da tepkiye atanınca görünür.
- Işıklar paneli genişleyince efekt kartlarının ve düğmelerin yanında boşluk kalmıyor.
- Oluştur sekmesinde alttaki düğmelerin üstünde duran boş kutu kaldırıldı.

## 14.127
- Işıklar sayfasında soldaki panelin normal genişliği iki katına çıktı. Kenarından sürükleyerek genişletip daraltabilirsin; çift tıklayınca normal genişliğine döner, seçtiğin genişlik hatırlanır.
- Tepkiler sekmesi açılır kapanır bölümlere ayrıldı: klavye ayarları Klavye'de, fare ayarları Fare'de. Tuş ışığı seçenekleri küçük çizimleriyle görünüyor.
- Yeni Mod sekmesi: ısı uyarısı, oyun (CS2) ışığı ve bildirim ışığı burada açılıp kapanıyor, her birinin hangi cihazlarda yanacağı seçiliyor.
- Sahnede her cihazın altında hangi modlara tepki verdiği yazıyor. Oraya ya da sağ tuşa tıklayıp cihazı moda ekleyebilir, moddan çıkarabilirsin.
- Sağ tuş menüsünde "Mod ata" artık "Efekt ata", "Genel moda dönsün" de "Genel efekte dönsün".

## 14.126
- Sistem > Özellikler'e altı anahtar eklendi: Isı uyarısı, Oyun ışığı (CS2), Efekt Atölyesi, Ekran parlaklığı, WLED şeritleri ve Telefondaki tuş ızgarası.
- Kapatılan özelliğin kartı ya da sekmesi bilgisayardan ve telefondan kalkar, ayarları silinmez. Efekt Atölyesi kapanınca kayıtlı efektlerin, WLED şeritleri kapanınca eklediğin şeritler çalışmayı sürdürür.
- Isı uyarısı ve Oyun ışığı Işıklar > Tepkiler'deki anahtarın aynısıdır: birinden açınca ötekinde de açılır.

## 14.125
- Monitörlerin parlaklığı artık RGB Studio'dan ayarlanıyor: bilgisayarda Cihazlar sayfasında, telefonda Ekran sayfasında her monitörün kendi kaydırıcısı var. Parlaklığı bilgisayardan değiştirilemeyen ekranda kaydırıcı yerine kısa bir açıklama yazar.
- Telefondaki tuş ızgarasına "Ekran parlaklığı" kaydırıcısı eklenebilir; hangi ekranları ayarlayacağı seçilir.
- Modlar'da her ekran için isteğe bağlı parlaklık seçilir; mod kapanınca ekran önceki parlaklığına döner.
- Işıklar artık CS2'ye tepki verebiliyor: can azaldıkça kırmızıya döner; ölünce, öldürünce, bombada ve raunt bitince kısa bir ışık yanar. Oyun kapanınca önceki ışıklar geri gelir. Işıklar > Tepkiler > Oyun (CS2) bölümünden açılır, tepkiler tek tek kapatılabilir.
- Yeni "Sıcaklık" efekti (Işıklar > Efektler > Bilgisayar): işlemci ya da ekran kartı ısındıkça ışıklar maviden kırmızıya yumuşakça geçer. Kaynağı, mavi ve kırmızı dereceyi sen seçersin.
- Isı uyarısı (Işıklar > Tepkiler): seçtiğin derece aşılınca hangi mod açık olursa olsun, ışıklar kapalıyken de bütün ışıklar kırmızı yanıp söner; 5 derece soğuyunca biter. Telefon sayfası açıksa orada da görünür.
- Sıcaklık okunamazsa nedeni Işıklar sayfasında yazar; Sıcaklık efektinde ışıklar sönmez, beyaz yanar.
- Yeni sürüm yalnızca testlerden geçmiş kodla yayınlanır: iki yenilik art arda eklenince, birlikte denenmemiş hâlleri sürüme girmez.
- WLED desteği: Cihazlar sayfasındaki "WLED şeritleri" kartı ağdaki WLED'leri bulur, tek tıkla ekler (istersen IP adresini yaz). Eklenen şerit öteki cihazlar gibi sahneye yerleşir; efektler, şarkı modları ve ekran rengi onda da çalışır.
- WLED ağdan düşünce öteki ışıklar sürer, geri gelince kendiliğinden devam eder; RGB Studio kapanınca WLED kendi ayarına döner. Şimdilik yalnızca sahte bir WLED ile denendi, gerçek cihazda denenmedi.

## 14.124
- Telefon ile bilgisayar arasında pano ve dosya: telefonda PC > Telefon > "Pano ve dosya". Yazıyı bilgisayarın panosuna yolla, bilgisayarın panosundakini al, fotoğraf ve dosya yolla (İndirilenler > RGB Studio), bilgisayarda seçtiğin dosyayı indir.
- Kapalı gelir: Telefon sayfasında "Telefon pano ve dosya aktarabilsin"i aç. Pano yalnızca telefonda düğmeye basınca okunur, gelen dosya açılmaz. Bir dosya evde en çok 2 GB, ev dışında 90 MB.
- Telefon uygulaması 2.20: uygulamadan dosya ve fotoğraf seçilebilir.

## 14.123
- Bilgisayar başında yokken: seçtiğin süre boyunca klavyeye, fareye ya da oyun koluna dokunulmazsa veya Windows kilitlenirse ışıklar kısılır ya da söner, dönünce hemen eski hâline gelir. Sistem > Özellikler'den açılır (kapalı gelir); süresi ve kısılsın mı sönsün mü aynı sayfada seçilir.
- Film izlerken, tam ekran oyunda, oyun koluyla oynarken ve telefondan kullanırken devreye girmez. Seçili modun, parlaklığın ve açık olan mod değişmez.

## 14.122
- Yeni: Bildirim ışığı (Işıklar > Tepkiler). Discord, WhatsApp gibi seçtiğin uygulamadan bildirim gelince seçtiğin cihazlar üç saniye yanıp söner, sonra önceki görünüm sürer. Kapalı gelir; rahatsız etme açıkken yanmaz, bildirimin içeriği okunmaz.
- Duvar kağıdında "Gerçek hava" efekti: seçtiğin ilde yağmur varsa yağmur, karda kar, fırtınada fırtına, siste sis görünür; hava açık ya da bulutluysa efekt olmaz.
- Duvar kağıdına "Hava durumu" öğesi ve telefondaki tuş ızgarasına "Hava durumu" widget'ı eklendi: sıcaklığı ve havayı yazar. İli sen seçersin, konumun aranmaz.
- Hava Open-Meteo.com'dan 20 dakikada bir okunur; internet yoksa son bilinen hava 3 saat kullanılır.

## 14.120
- Sistem sayfasına "Yedekle" ve "Geri yükle" geldi: ışık yerleşimi, şemalar, modlar, temalar, tuş atamaları, makrolar, fan ve ses ayarları, telefon ızgarası ve eklediğin yazı tipleri tek dosyada. Geri yüklemeden önce neyin değişeceği sorulur ve o anki ayarların kendiliğinden yedeklenir.
- Telefon anahtarları, tünel / adres notu, telefon izinleri ve destekçi anahtarı yedeğe girmez; bozuk ya da daha yeni sürümden gelen dosya ayarlarına dokunmadan reddedilir.
- Arctis Nova 3P ve Nova 4'ün pili Ses sayfasında ve telefonda görünür; tuş ızgarası için "Kulaklık pili" widget'ı var. SteelSeries GG'nin açık olması gerekmez. Nova 4 pilini %25'lik adımlarla bildirir. Kulaklık kapalıyken eski değer gösterilmez.
- Kulaklığın pili seçilen düzeye inince klavye üç kez kırmızı yanıp söner (Ses > Kulaklık pili uyarısı: Kapalı, %10, %25, %50). Aynı düşüşte bir kez uyarır.

## 14.119
- "Güncellemeleri şimdi denetle" artık "HTTP Error 403: rate limit exceeded" hatası vermiyor: yeni sürüm, GitHub'ın saatlik istek sınırı olmayan adresinden denetleniyor.
- Güncellemeden sonraki "Yenilikler" penceresi internet olmadan da açılıyor.

## 14.118
- Geliştirme testlerinde açılan tarayıcı, bilgisayardaki tarayıcı verisini (parola, geçmiş, yer imi) geçici klasöre kopyalamıyor.

## 14.117
- Başka bir ışık programı açıkken ışıkları bekleten cihaz günlüğe yazılıyor; takılma olursa nedeni oradan görülür.

## 14.116
- Telefondaki tuş ızgarasının kodu bölündü: görünüşü ve kullanımı aynı, düzeltmeleri kolaylaşacak.
- Testler ve ölçümler geçici dosyalarını arkalarında bırakmıyor; ölçüm tarayıcısı artık her açılışta 730 MB eklenti indirmiyor.

## 14.115
- Işıklar sayfasının tepki, kısayol ve kilit tuşu kodu kendi dosyasına ayrıldı. Kullanımda değişen bir şey yok.
- Duvar kağıdı: hava efektlerine "Kare hızı" ayarı geldi. 30 kare/sn seçilince kar, yağmur, kum gibi efektler bilgisayarı daha az yorar; kayıtlı tasarımlar 60 kare/sn ile aynen çalışır.
- Tuş tepkileri: hızlı yazarken yayılan dalga ve satır ışığı işlemciyi daha az yorar, görünüşü aynıdır.
- Tuş tepkileri ya da tuş atamaları açıkken arka planda yoğun iş olsa da fare ve klavye daha az bekler.

## 14.114
- Telefon uygulaması 2.19: bilgisayar kapalıyken uygulama giderek seyrek arıyor ve ışıklı halka yavaşlıyor; masada açık duran tablet boşuna pil harcamıyor. Ekrana dokununca hemen yeniden arar
- Telefon uygulaması, modem bilgisayara yeni adres verdiğinde birkaç saniye daha çabuk bağlanıyor
- Telefon kamerası dik tutulunca hem telefonu hem bilgisayarı daha az yoruyor; zayıf ağda telefon gidemeyecek görüntüyü hazırlamıyor
- Bildirim panelindeki ışık ve mod düğmeleri daha çabuk yanıt veriyor
- Telefondaki tuş ızgarası yalnızca değişen yazıları yeniliyor: eski tabletler daha az yorulur

## 14.113
- Işıklar sayfası açık dururken bilgisayarı daha az yorar: sahne yalnızca renkler ya da sen bir şey değiştirince yeniden çizilir.
- Tema rengi duvar kağıdına uyarken değişirse Işıklar sahnesindeki seçim çerçevesi de hemen yeni renge geçer.

## 14.112
- Işıkların hesabı hafifledi: gökkuşağı gibi hareketli modlarda bilgisayar bir kareyi yaklaşık %13 daha kısa sürede hazırlıyor. Renkler ve davranış aynı.
- Telefon sayfası bilgisayara her turda beş ayrı soru yerine tek soru yolluyor: telefonun pili ve Wi-Fi'ı daha az çalışır

## 14.111
- Telefon ek ekran olarak kullanılırken görüntü değişmiyorsa artık saniyede 60 yerine 4 kare gidiyor: telefonun pili, Wi-Fi ve ekran kartı boşuna çalışmıyor. Görüntü değişince yeni kare beklemeden yollanıyor.
- Ekran rengi ve duvar kağıdından ışıklar daha az işlemci kullanır; renkler aynı kalır. Bu iki mod artık numpy paketini ister: paket eksikse Işıklar sayfası bunu yazar, Sistem sayfasından kurulur.
- Aynı anda çıkan iki hata artık günlükte birbirinin yerine yazılmaz.
- Bir ayarı değiştirince ayar dosyası daha çabuk yazılıyor.
- Duvar kağıdındaki yazılar yalnızca değişince yenileniyor ve ses çubukları daha az işlemci kullanıyor. Kayıtlı tasarımına geçmesi için onu Duvar kağıdı sayfasında yeniden uygula.
- Ev dışı bağlantı sorunsuzken daha seyrek denetleniyor (20 yerine 60 saniyede bir). Kopan bağlantının fark edilmesi biraz daha uzun sürebilir.
- Şarkı modu çalan sesi yaklaşık yarı işlemci yüküyle çözümlüyor; ışıkların müziğe tepkisi değişmedi.
- Telefon görüşmesi kipindeki Bluetooth kulaklık gibi düşük hızlı ses çıkışlarında en tiz bantların değeri bozuk hesaplanıyordu, düzeltildi.

## 14.110
- Telefon tuş ızgarası: müzik, makro ve Wi-Fi / Bluetooth bilgisi artık her turda iki kez değil bir kez soruluyor; telefonun pili ve Wi-Fi'ı daha az çalışır

## 14.109
- Fan kontrolü daha az işlemci kullanır: disk sıcaklıkları artık her saniye değil 30 saniyede bir okunur. İşlemci, ekran kartı ve anakart yine her saniye okunur; bir fan eğrisi disk sıcaklığına bakıyorsa o disk de.
- Bütün fanlar BIOS'tayken fan bilgisine bir dakika bakan olmazsa arka plandaki fan süreci kapanır, bakılınca kendiliğinden açılır. Kayıtlı fan ayarı varken hep açık kalır.
- Telefondaki ses düzeyleri ve çalan parça bilgisi daha çabuk gelir, bilgisayarı daha az yorar. Bilgisayardan değiştirilen uygulama sesi telefonda en geç birkaç saniyede görünür.
- Bir ışık efekti hata verirse nedeni artık `loglar` klasörüne yazılıyor (aynı hata bir kez). Eskiden cihaz yalnızca siyah kalıyordu.
- OpenRGB'yi ve çakışan programları izleyen bölümler, tuş atamaları, klavye / fare listesi, canlı önizleme ve otomatik başlatma da karşılaştıkları hatayı günlüğe yazıyor.

## 14.108
- Programda değişiklik yok: yalnızca geliştirme belgeleri düzenlendi.

## 14.107
- Telefon: her telefonun yatay ızgarası ayrı olabilir. Telefon sayfasında telefonun satırındaki "Yatay ızgara senkronize edilsin" işaretliyse ortak ızgara gelir ve değişiklikler açık telefonlara kendiliğinden geçer; işareti kaldırılan telefon o anki ızgarasıyla ayrı devam eder. İki ızgara farklıysa hangisinin kalacağı sorulur, silinen "Önceki ızgara" şemasına kaydedilir

## 14.106
- SteelSeries Rival 3 bazı bilgisayarlarda ilk renklerden sonra donup kalıyordu. Işıkları artık OpenRGB üzerinden değil, doğrudan ve farenin kaldırdığı hızda yazılıyor.

## 14.105
- Tuşlar: program açıkken takılan farenin ya da klavyenin düğmesi artık doğru cihaza kaydedilir (önceden cihazı bilinmiyordu, ör. Rival 3'ün DPI düğmesi)
- Tuşlar: tanılanan yeni tuş, basıldığı cihazın listesinde açılır; aynı kodu gönderen iki fare ya da klavyenin tuşları ayrı ayrı eklenir
- Tuşlar: Rival 3'ün DPI düğmesine "DPI değiştir" atanınca Rival 5'in kademesi değişmez

## 14.104
- Dizüstü bilgisayarın klavyesi (ASUS TUF gibi) artık Kasa içi altında "Cihaz" değil, Çevre birimleri altında "Klavye"; klavyeye verilen efekt ve tepkiler onu da kapsar

## 14.103
- Işıklarını ayrı ayrı bildiren fareler (SteelSeries Rival 3 gibi) artık Cihazlar ve Işıklar sayfasında dört ayrı kutu değil, LED'leri içinde tek fare. LED'lerin yerini kutunun dişlisinden değiştirebilirsin; bu farelerin eski kutularına verdiğin yer ve renk ayarları yeniden yapılır

## 14.102
- Düzeltme: ışık bölgeleri ayrı ayrı gelen farelerin (SteelSeries Rival 3 gibi) kutuları Işıklar sayfasında üst üste binmiyor, alt alta diziliyor. Üst üste kaydedilmiş yerleşim kendiliğinden düzelir, elle taşıdığın kutular yerinde kalır
- Düzeltme: Rival 3'te tekerleğe basınca gövdenin ortasındaki ışık yanmıyor

## 14.101
- Telefon tuş ızgarasındaki müzik widget'ının önceki, oynat / duraklat ve sonraki ikonları yenilendi: üçü aynı çizim takımından, her telefonda aynı görünür

## 14.100
- Hex kodu görünürlüğü de içeriyor: `#0e101480` gibi 8 haneli kod görünürlük kaydırıcısını da ayarlar
- Telefondaki renk seçiciye "Hex kodu" alanı eklendi
- Telefonda renk seçerken üstteki yazının seçilmesi düzeltildi

## 14.99
- Renk seçiciye "Hex kodu" alanı eklendi: kodu yaz ya da yapıştır (#0e1014, 0e1014 veya f80), seçili rengin kodunu oradan kopyala

## 14.98
- Tema sayfasında yazı tipi, köşeler, düğme animasyonları, kendi düğmelerin ve kaydırıcıların yanında "PC + mobil" kutucuğu var: açıkken ayar bilgisayarda ve telefonda aynıdır, kapatınca altında telefonun kendi ayarı açılır.

## 14.97
- Telefonda tuş ızgarasının Ayarlar'ı artık tam ekran ve sekmeli (Bu sayfa, Kullanım, Ekran, Saat): küçük telefonda da uzun uzun kaydırman gerekmez, Vazgeç ve Kaydet hep üstte durur. Saat sekmesi "Kararınca saat görünsün" açıkken çıkar.
- Tuşlar yeni düzene sığmazsa ayarlar kapanmaz: uyarı üstte yazar, seçimlerin kaybolmaz.

## 14.96
- Telefondaki müzik widget'ı: şarkı değişirken başlık artık yerinden kaymaz, sözler ortalı durur, söylenen satır büyür.
- Müzik widget'ına dört yeni seçenek geldi (widget'ı eklerken ya da düzenlerken seçilir, kapalı gelir): Uygulama teması (Spotify / YouTube Music / YouTube görünümü), Şarkı rengi (zemin şarkının kapağının rengini alır; temayla üst üste biner), Video kapağı (YouTube videosunun kapağı bütün widget'ı kaplar) ve Son kapak kalsın (şarkı ya da video kapanınca, yenisi çalana dek son görünüm durur).

## 14.95
- Tema > Kendi kaydırıcılarım: dikey tasarımın artık programdaki ekolayzır bantlarında da görünür. Kalın tasarım sütuna sığacak kadar daralır, ara bantlar küçük kalır, canlı ses çubukları görünmeye devam eder.
- Aynı dikey tasarım listelerin ve sayfaların kaydırma çubuklarında da görünür.
- Telefon kamerası Discord ve WhatsApp gibi uygulamalarda aynı anda kullanılabilir. Bunun için Windows'ta bir kez "Çok uygulamalı kamera" ayarını açmak gerekir (Windows 11 24H2): Telefon > Telefon kamerası'ndaki yeni "Windows kamera ayarları" düğmesi sayfayı açar, tarifi kartta yazar.
- Telefon kamerası RGB Studio kapalıyken de uygulamaların kamera listesinde durur (görüntü gelmez); açtığın Windows ayarı böylece silinmez. "Kamerayı kaldır" listeden de siler.
- Telefon kamerası güncellemeden sonra bazen açılmıyordu; artık kendiliğinden yeniden deneniyor.
- Tuş ızgarası: boş bir sayfanın tuş boyu değişince çıkan "Bütün tuşlar bu düzene sığmıyor" uyarısı düzeltildi; ızgara artık her boyda 15 sayfa.
- Telefon ve tablet: bilgisayardaki RGB Studio güncellenince açık kalan sayfa kendini yeniler, eski sürümle çalışmayı sürdürmez.

## 14.94
- Düğmeler artık arka plana karışmaz: Tema > Renkler'e "Düğme" ve "Üzerine gelince" renkleri eklendi. Eski temalarda ikisi de temanın yüzey renginden kendiliğinden bulunur.
- Tema sayfasında HTML ve CSS ile kendi kaydırıcını da ekleyebilirsin: yatay (yüzde kaydırıcıları) ve dikey (telefondaki yatay ızgara).
- Düğme ve kaydırıcı ekleme pencerelerinde hazır bir örnek ("Örneği yükle") ve neyi nasıl değiştireceğini anlatan bir liste var.
- Telefon uygulaması: "Güncellemeyi denetle" düğmesinde yüklü sürüm, yenisi varsa onun numarası da yazar.

## 14.93
- Ses: Arctis Nova 3P Wireless da tanınıyor. Kulaklığı açınca ses çıkışı ve mikrofonu varsayılan olur, kapatınca önceki cihazlara döner; SteelSeries GG'nin açık olması gerekmez. İlk takıldığında öncelik sırasının en üstüne kendiliğinden konur, Arctis Nova 4 ile birlikte kullanılabilir
- Ses: "Ses girişi de değişsin" kulaklık açıkken de hemen işler: kapatınca giriş önceki mikrofona döner, açınca kulaklığın mikrofonuna geçer. Mikrofonu takmadığın zaman kapatman yeter
- Tuş ızgarası: uygulama ya da site tuşuna basılı tutunca telefondan açılan pencere, arkada olsa da, sorularak kapatılır.

## 14.92
- Ses aynı anda birden fazla çıkıştan çalabilir: Ses sayfasında her çıkışın yanına "Çal" düğmesi geldi, yananların hepsinden ses gelir.
- Telefonda PC > Ses > Ses çıkışı bölümüne "Aynı anda çalanlar" eklendi; yatay ızgaraya aynı adla yeni bir widget konabilir.
- Birlikte çalan çıkışların sesi, "Birlikte çalan çıkışlar" kaydırıcısından ayrıca ayarlanır.
- Telefon uygulaması: tuş eklerken "Butonlar / Kaydırıcılar / Widgetlar" satırı altındaki seçeneklere yapışmıyor.
- Telefon uygulaması: eski Android sürümlü tabletlerde dokunmatik yüzey artık boş kalan alanı dolduruyor; imleç hızı ve öteki çubuklar silik kalmıyor.
- Tuş ızgarası: çok sayfalı düzende son sayfanın bir bölümünde "+" çıkmıyordu; artık sayfanın tamamı kullanılabiliyor.

## 14.91
- Telefon kamerası: dosyası kullanımdayken de kaldırılır ve yeniden kurulur. Yarım kalan kaldırmadan sonra kart "Sistem belirtilen yolu bulamıyor" yerine "Kamerayı kur" düğmesini gösterir.

## 14.90
- Telefondaki tuş ızgarasında büyük bir widget daha küçük bir sayfaya (ör. 3 × 3) taşınınca "sığmıyor" denmiyor; sayfaya göre küçülüyor.
- Sonsuz geçişte son sayfadan ilk sayfaya (ya da tersine) kaydırınca önceki sayfanın bir kısmı ekranda kalmıyor.

## 14.89
- Duvar kağıdı: ekran takılınca (telefonu ek ekran yapmak da sayılır) masaüstünde o sayıda ekran için kaydettiğin en yakın duvar kağıdı kendiliğinden açılır, ekran çıkınca önceki düzenin geri gelir. Yalnızca masaüstünde RGB Studio ile yaptığın bir duvar kağıdı varken çalışır; Duvar kağıdı sayfasındaki "Ekran sayısına göre değiştir" ile kapatılır
- Duvar kağıdı: bir tasarımı farklı sayıda ekranla açıp kaydedince eskisinin üstüne yazılmaz, yeni düzen ayrıca kaydedilir
- Duvar kağıdı: "Kütüphaneden aç" penceresinde RGB Studio ile yaptıkların ve indirdiklerin ayrı sekmelerde; seninkilerin altında kaç ekranlı olduğu yazar
- Duvar kağıdı: videolu tasarımların önizlemesi çıkmıyordu, düzeldi; eskiden kaydettiklerinin önizlemesi pencere ilk açıldığında oluşur
- Duvar kağıdı: sekiz yeni saat modeli: Kelime ızgarası, Güneş yolu, Dönen makara, Roma rakamlı, Dergi kapağı, Dolan rakamlar, 3B kabartma, Kayan cetvel.
- Duvar kağıdı: yedi yeni tarih modeli: Gün başlığı, Dikey şerit, Cümle, Ay halkası, Yıl haritası, Ayın evresi, Posta damgası.
- Duvar kağıdı: sekiz yeni müzik kartı: Süre çubuğu, Kılıfından çıkan plak, Kaset, Şipşak fotoğraf, Konser bileti, Bulanık kapak, Oynayan çubuklar, Kayan yazı.
- Duvar kağıdı: sekiz yeni ses çubuğu modeli: Düşen tepeler, Yarım halka, Titreşim, Katmanlı dalga, Sivri dağlar, Nokta ızgarası, Nabız halkaları, Sarmal.
- Duvar kağıdında yazı: altı kalınlık, italik, altı / üstü çizili, büyük / küçük harf, satır aralığı, kenar çizgisi, içi boş harf, arkasına kutu, renk geçişinin yönü, kavis ve altı canlandırma (daktilo, dalgalanma, renk akışı…).
- Duvar kağıdında yazının içine canlı bilgi konabiliyor: {saat}, {gün}, {tarih}, {şarkı}, {sanatçı}; {kalan:2027-06-01} o güne kaç gün kaldığını yazar.
- Duvar kağıdında resim: 12 şekil (daire, altıgen, yıldız, kalp…), en boy oranı ve kırpma, çerçeve, eriyen kenar, yansıma, çevirme, renk ayarları, bulanıklık ve sepya.
- Duvar kağıdında yazı ve resim: gölgenin rengi ve yeri, arka planla karışım, 3B eğim. Yeni efektler: zıplama, kendi çevresinde dönme, 3B dönme; resimde yavaşça yakınlaşma.
- Duvar kağıdına on yeni hava efekti: Şimşekli fırtına, Camda yağmur damlaları, Dolu, Kar kristalleri, Kum fırtınası, Sonbahar yaprakları, Karahindiba tohumları, Kutup ışığı, Güneş huzmeleri, Konfeti.
- Telefon ızgarası: "Işık efekti" ve "Parlaklık" tuşları ile parlaklık kaydırıcısı artık kendi modu olan cihazlara da işliyor (önce hiçbir şey değişmiyordu). İkinci basış önceki hâline döndürür.
- Işık tuşu ve parlaklık kaydırıcısında neyin değişeceğini seçebilirsin: bütün cihazlar, seçili cihazlar, bir grup, tek tek cihazlar ya da bir şema.
- Uyut, yeniden başlat ve kapat tuşları önce sorar (Ayarlar'dan kapatılabilir), kaç dakika sonra olacağını seçtirir. Zamanlayıcı kuruluyken tuşta kalan süre yazar, yeniden basınca iptal olur. PC sayfasındaki Güç bölümü sadeleşti.
- Izgarada sonsuz geçiş: son sayfadan sonra ilk sayfa gelir (Ayarlar'dan kapatılabilir). Sonda her zaman boş bir sayfa durur.
- Tuş eklerken önce Butonlar, Kaydırıcılar ya da Widgetlar seçilir.
- Tek bir "Ses" kaydırıcısı var: hangi uygulamaları ayarlayacağını içinden seçersin. Eski uygulama kaydırıcıların kendiliğinden dönüşür.
- Fan kaydırıcısı bir, birkaç ya da bütün fanları ayarlar; simgesine dokununca sıfırlar, yeniden dokununca eski ayarına döner.
- Sıcaklık, Fanlar ve Sistem yükü widget'larında hangi değerlerin hangi sırayla görüneceğini seçebilirsin. Değerler ikişerli iner, tek kalan ortada durur.
- Ses girişi telefondan da değişir (PC > Ses, ızgarada "Ses girişi" tuşu). Yeni "Ses çıkışı" ve "Ses girişi" widget'larında cihaza dokunman yeter.
- Tuşu komşu sayfaya sürüklerken kullanılan kenar genişledi ve parlıyor.
- Android uygulaması 2.18: tuş eklerken geri ve ana ekran çubukları çıkmaz, sayfa kaymaz.
- Ses: otomatik geçiş açıkken kulaklığı açınca ses çıkışıyla birlikte ses girişi de kulaklığın mikrofonuna geçer, kapatınca önceki mikrofona döner. Mikrofonu arada elle değiştirdiysen dokunmaz; Ses sayfasından kapatılabilir
- Sol alttaki yazı "şeması yüklendi" gibi iletilerde takılı kalmıyor, birkaç saniye sonra kaç cihazın bağlı olduğuna dönüyor
- Yeni sayfa: Sürüm notları. Sistem > Başlangıç'taki "Sürüm notları" düğmesiyle açılır; bütün sürümlerin notları ve arama vardır, internet gerekmez
- Tema > Düğme animasyonları: üzerine gelince için beş yeni tasarım (Alt çizgi, Sert gölge, Üç boyut, Zıpla, Gökkuşağı), tıklayınca için beş yeni tasarım (Göm, Dön, Sek, Negatif, Tara).
- Tema > Kaydırıcılar: hem sayfaların kaydırma çubuğuna hem yüzde kaydırıcılarına altışar yeni tasarım (Noktalı, Basamak, Kabartma, Halka, Elmas, Isı).
- Tema > Kendi düğmelerim: bir siteden kopyaladığın düğmenin HTML ve CSS'ini yapıştır, önizle, kaydet; seçince bilgisayardaki ve telefondaki düğmeler o görünümü alır. Renkleri, köşesi ve hareketi istersen tasarımdan, istersen temadan gelir.
- Kendi düğmen temayla birlikte saklanır ve paylaşım koduyla arkadaşına gider. Yapıştırılan kod çalıştırılmaz, yalnızca görünüşü alınır; Kendi düğmelerim bölümü hep programın düğmeleriyle çizilir, beğenmezsen "Programın düğmesi"ni seçip geri dönersin.

## 14.88
- Telefon tuş ızgarası: ekran kararınca görünen saat özelleştirilebiliyor (Ayarlar > "Kararınca saat görünsün" açıkken): boyu, ışığı, yeri ve hareketi seçiliyor
- Kararınca görünen saat artık rastgele yer değiştirmiyor: sabit durur ya da bir kenardan ötekine yavaşça gidip gelir (sağa sola veya yukarı aşağı)

## 14.87
- Telefon uygulaması: ekran kapanıp açılınca alt menünün boyu değişip öyle kalabiliyordu; artık sabit.
- Telefon tuş ızgarası: iki yeni widget. **Saat** saati ve tarihi, **Sistem yükü** işlemci ve ekran kartı kullanımını gösterir (Fan kontrolü açık olmalı)
- Telefon tuş ızgarası: ekran kararınca istersen loş bir saat görünür (Ayarlar > "Kararınca saat görünsün"); ekranda iz bırakmaması için her dakika yer değiştirir
- Müzik widget'ında duraklat simgesi öteki düğmelerle aynı görünümde

## 14.86
- Telefon tuş ızgarası: bir sayfa programlara bağlanabiliyor (o sayfadayken Ayarlar > "Öndeyken bu sayfayı açan programlar"). Program bilgisayarda öne gelince ızgara o sayfaya geçer, arkaya geçince ya da kapanınca önceki sayfaya döner; sayfayı bu arada elle değiştirdiysen dokunmaz

## 14.85
- Telefon tuş ızgarası: ekran kararınca telefon bilgisayara saniyede bir yerine 10 saniyede bir soruyor, dokununca hemen tazeleniyor; masada açık duran telefonun daha az pil harcaması için
- Telefon tuş ızgarası: ses, makro ve Wi-Fi / Bluetooth tuşlarının durumu yalnızca o tuşların olduğu sayfa açıkken soruluyor
- Telefon tuş ızgarası: yanıtı geciken tuş, iş bitene kadar soluk görünür
- Telefon tuş ızgarası: 6 × 4 düzende uzun tuş adları küçük ekranda yarım satırda kesilmiyor

## 14.84
- Ek ekran: görüntüyü artık programın kendi kodu yakalıyor ve ekran kartında kodluyor; kurarken 120 MB FFmpeg inmiyor, eskiden inen dosya kendiliğinden siliniyor.

## 14.83
- Açık programları izleme ve kapatma artık programın kendi koduyla yapılıyor; `psutil` paketi kalktı (dışarıdan gelen 4 paket kaldı).
- Sıfırdan kurulumda "RGB Studio.exe" yerine düz Python ile açılma hatası düzeltildi (14.77'den beri vardı; kurulu programları etkilemiyordu).

## 14.82
- Telefon: uygulama seçerken Epic Games, EA, Rockstar, Ubisoft, GOG gibi öteki mağazaların oyunları, masaüstündeki kısayollar ve kurulu programlar da listelenir
- Telefon sayfası (bilgisayarda): listede çıkmayan .exe'yi "Telefondan açılacak programlar" kartından ekleyebilirsin
- Telefon tuş ızgarası: Bluetooth, rahatsız etme, uçak modu ve Wi-Fi tuşları (yeni iş: "Wi-Fi, Bluetooth…"); bilgisayardakini açıp kapatır, açıkken yanar
- Telefon tuş ızgarası: Fanlar widget'ında dönmeyen (0 RPM) fanlar artık görünmez

## 14.81
- Ek ekranda sürüklenen **✕** ve **⌨** düğmeleri artık kaybolmaz.
- Telefon uygulaması 2.17 (Android): bu düzeltme için gerekir. Uygulama yeni sürümü kendisi sorar.
- Telefon: Fare sayfası tablet gibi büyük ekranlarda ortada dar kalmıyor, dokunmatik yüzey ekranı enine de dolduruyor

## 14.80
- Telefon: tuş düzenleme ekranında üst çubuğun koyu zemini artık Vazgeç'in kenarında kesilmiyor, ekranın bir kenarından ötekine uzanıyor

## 14.79
- Tuş tepkileri, kısayollar ve tuş atamaları artık Windows'u programın kendi koduyla dinliyor; `pynput` ve `six` paketleri kalktı
- Fare hareketi artık programın süzgecinden geçmeden iletiliyor

## 14.78
- Tuş ızgarasındaki **Kamera** düğmesi yayın sürerken **Kamera ✕** olur: aynı düğmeye yeniden dokununca yayın kapanır.
- Ek ekranda ⌨ düğmesinin üstünde **✕** düğmesi var: ek ekranı kapatır. İkisi de sürüklenip kenara çekilebilir.
- Telefon uygulaması 2.16 (Android): ek ekrandaki ✕ düğmesi için gerekir. Uygulama yeni sürümü kendisi sorar.

## 14.77
- OpenRGB bağlantısı ve saatin yanındaki simge artık programın kendi koduyla çalışıyor; `openrgb-python` ve `pystray` paketleri kalktı, kurulum iki paket daha az indiriyor
- Tepsi menüsü her sağ tıkta güncel ayarla açılıyor
- Telefon ev dışından da ilk kez bağlanabilir: bilgisayarda Telefon sayfasındaki **Ev dışından telefon ekle** bir QR kod gösterir; telefonun kamerasıyla okutup "Uygulamada aç"a basmak yeter. Kod 10 dakika geçerlidir ve tek telefon içindir. "Telefon başka ağdayken de bağlanabilsin" açık olmalı.
- Telefon uygulaması 2.15: ev dışından eklemek için gerekir. Yeni bilgisayarı eklemeden önce sorar.

## 14.76
- Işıklar: cihazın sahnedeki kutusu kare, dikdörtgen, yatay ya da dikey şerit yapılır; eni ve boyu ayrıca ayarlanır. LED'ler kutunun uzun kenarı boyunca dizilir. Ayar cihazın ⚙ düğmesinde ve Yerleşim > Şekil'de (eski adı "LED şekli")

## 14.75
- Ev dışından internetle bağlanan telefon artık aynı Wi-Fi'daki her şeyi yapar: fare ve klavye, ekranda uygulama / site açma, Modlar, ses ve medya, tuş ızgarası, kamera, ek ekran ve bildirim paneli düğmeleri. Fare / klavye, uygulama açma ve kapatma yine bilgisayardaki izinlere bağlıdır; eşleşme evde yapılır.
- Bilgisayarda Telefon sayfası, ev dışındaki telefonda PC sayfası aynı Wi-Fi'da performansın daha iyi olduğunu söyler.
- Telefon uygulaması 2.14: ev dışından kamera ve ek ekran için gerekir.

## 14.74
- Ek ekran daha akıcı: her saniye araya giren büyük görüntü paketi artık 10 saniyede bir gidiyor. Telefon geride kalırsa yayın hemen güncel görüntüyle yeniden başlıyor.
- Ek ekranda biriken eski kareler gösterilmiyor, dokunuşun karşılığı daha çabuk görünüyor.
- Telefon kamerasında bir kare yoldayken sonraki hazırlanıyor: yavaş telefonda ve ağda saniyede daha çok kare. Dik tutulan telefonun görüntüsü bilgisayarda daha az işlemciyle çevriliyor.
- Kamera ve ek ekran açıkken telefonun Wi-Fi güç tasarrufu kapanıyor; bu biraz daha çok pil harcar.
- Telefon uygulaması 2.13 (Android): son üç yenilik için gerekir. Uygulama yeni sürümü kendisi sorar.

## 14.73
- Telefonu bilgisayara bağlama ekranı yenilendi: ışıklı fan halkası aramayı, bulunan bilgisayarı, girilen kodu ve bağlantıyı gösterir (telefon uygulaması 2.12).
- Kod ekranında rakam tuşları ekranın içinde: altıncı rakamda kendiliğinden bağlanır. Telefonun adı bilgisayardaki Telefon sayfasından değiştirilir.
- Bilgisayar bulunamayınca nelere bakılacağı alt alta yazar.
- Telefondaki tuş ızgarasının alt satırına **Ek ekran** ve **Kamera** düğmeleri geldi: telefonu dikeye çevirmeden ek ekrana geçilir, kamera yayını başlatılıp durdurulur. Yalnızca Android uygulamasında ve evdeki ağda görünürler.
- Işıklar daha az işlemci harcar: renk hesabı moda göre dörtte bir ile yarı arası daha kısa sürer. Işıkların görünüşü değişmedi.
- Işıklar: sahneye "＋ Ekran" ve "＋ Kasa" ile ışığı olmayan ekranlar ve bilgisayar kasası eklenir; cihazlar onlara göre dizilir. Ekranlar gerçek boyutlarıyla orantılıdır, kasa içindeki parçalarla birlikte taşınır; hepsi şemalara da kaydedilir
- Işıklar: LED'ler sahnede daire, kare ya da eni ve boyu ayarlanan dikdörtgen olarak çizilir (LED şeritte tek bir bant olur); tek LED'li cihaz dört yöne dönebilen LED ampul olarak gösterilebilir. Ayar cihazın ⚙ düğmesinde ve Yerleşim > LED şekli'nde
- Şarkı modları ve ekolayzırın canlı çubukları bilgisayarın sesini artık programın kendi koduyla dinliyor; `soundcard` ve `PyAudioWPatch` paketleri kalktı, kurulum iki paket daha az indiriyor
- Ses çıkışı hiç yokken Işıklar sayfasında bunu söyleyen anlaşılır bir yazı çıkıyor

## 14.72
- Ek ekranda klavye: telefonun kenarındaki ⌨ düğmesine dokununca bilgisayar klavyesi açılır. Altta durur; üstteki çubuğundan sürükleyince süzülür, ⇅ yeniden alta yaslar.
- Klavyenin sağ üstündeki ⤢ köşesini sürükleyerek büyütüp küçültürsün. Yeri ve boyu bir sonraki açılışta aynı kalır.
- Tuşların yazısı bilgisayarın klavye düzeninden gelir. Shift, Ctrl, Alt, AltGr ve Fn'ye bir dokunuş sonraki tuş için, iki dokunuş sürekli açar; Fn açıkken sayılar F1–F12 olur.
- Telefonda fare izni açık olmalı. Geri tuşu önce klavyeyi, sonra ek ekranı kapatır.
- Telefon uygulaması 2.11 (Android): klavye için gerekir. Uygulama yeni sürümü kendisi sorar.

## 14.71
- Tuş ızgarasında dokunulan tuşun ve kaydırıcının üst çizgisi artık kesilmiyor.
- Büyük ve küçük bütün widget'lar kendi alanına sığıyor; telefonun yazı boyutu büyütülmüşse sıcaklık ve fan değerleri sığana kadar küçülüyor.
- Tuş ekleme sayfası üç sekmeye toplandı: İş, Seçim, Görünüm. Vazgeç, Sil ve Kaydet hep üstte, aynı satırda. Widget'ın eni ve boyu ayrı seçiliyor.
- Müzik widget'ında sayfa, şarkı sözlerinin üstünden de çevriliyor.
- İşe yaramayan Spotify ses kaydırıcısı telefondan kaldırıldı.

## 14.70
- Değer girilen pencerelerde (ör. Kaydırıcı sınırları, Yeni mod, Makro, Kural ekle, Renk seç) Enter artık Kaydet / Tamam düğmesine basar: kaydeder ve pencereyi kapatır. Telefonda şema adı yazarken de öyle.
- Telefon uygulaması artık Windows'ta da derlenebiliyor (geliştirme için; kullanımda değişiklik yok).

## 14.69
- Sürüm notları artık kendiliğinden toplanıyor. Programda görünen bir değişiklik yok.

## 14.68
- Tuş ızgarasında bir sayfanın ya da bütün sayfaların tuşları tek seferde temizlenir: Düzenle > Sayfalar > "Tuşları temizle". Önce sorar; sayfaların tuş boyu ve sağdaki sabit kaydırıcılar kalır.
- Izgaranın düzeni şema olarak saklanır: tek sayfa ya da bütün sayfalar, istediğin adla. Kayıtlı şemaya dokununca yüklenir. Şemalar bilgisayarda durur, eşleşmiş bütün telefonlarda görünür.
- Telefondaki PC sayfası dört sekmeye ayrıldı: Ses, Güç, Fanlar, Telefon. Kamera ve Ek ekran artık PC > Telefon'da.
- Bilgisayarda telefonla ilgili her şey (Telefondan kontrol, Telefon kamerası, Ek ekran) Sistem'den çıktı, menüdeki yeni Telefon sayfasında. "Telefondan kontrol" özelliği kapatılınca bu sayfa menüden kalkar.

## 14.67
- Telefon ek ekranken tuş ızgarası artık arkada açılmaz: ek ekran birkaç dakika sonra kararmaz. Ek ekran kapanınca telefon yan duruyorsa ızgara geri gelir.
- Ek ekran bir hatayla kapanırsa nedeni ızgaranın üstünde de yazar.
- Telefon uygulaması 2.10: Android 9 ve öncesindeki bazı tabletlerde ek ekranın görüntüsü bozuk çiziliyordu, düzeltildi. Uygulama yeni sürümü kendisi sorar.

## 14.66
- Android telefon bilgisayarın ek ekranı olabilir: Windows onu gerçek bir monitör olarak görür, pencereleri telefona sürükleyebilirsin.
- Kurmak için Sistem > Ek ekran > "Ek ekranı kur" (Windows sürücü için izin sorar, 120 MB iner). Sonra telefondaki uygulamada PC > Ek ekran > "Ek ekranı aç".
- Dokunmak tıklar, sürüklemek taşır, uzun basmak sağ tıklar, iki parmak kaydırır (telefonun fare izni açık olmalı). Telefonun geri tuşu kapatır; pencereler öteki ekranlara döner.
- Yalnızca evdeki ağda çalışır, aynı anda tek telefon bağlanır, ses telefona gitmez.
- Telefon uygulaması 2.9 (Android): ek ekran için gerekir. Uygulama yeni sürümü kendisi sorar.

## 14.65
- Android telefonun bilgisayarın kamerası olabilir (Windows 11): Discord gibi uygulamaların kamera listesinde "RGB Studio Kamera" çıkar. Ön ya da arka kamera seçilir, telefonu yan çevirince görüntü düz kalır.
- Kurmak için Sistem > Telefon kamerası > "Kamerayı kur" (Windows bir kez yönetici izni sorar). Sonra telefondaki uygulamada PC > Kamera'dan yayını başlat.
- Aynı anda tek telefon yayın yapar. Yayın yalnızca telefondan başlatılır, bilgisayardan da durdurulabilir; yalnızca evdeki ağda çalışır, ses göndermez, görüntüyü kaydetmez. Yayın sırasında uygulama açık kalmalı, ekran kendiliğinden kısılır.
- Telefon uygulaması 2.8 (Android): kamera için gerekir. Uygulama yeni sürümü kendisi sorar.

## 14.64
- Telefondaki Sıcaklık ve Fanlar widget'ları bütün alanını doldurur: değerler büyük ve ortada, eşit karelerde durur; widget büyüdükçe yazı da büyür. O sayfaya gelince değerler beklemeden yenilenir.
- Müzik widget'ı şarkının sözlerini gösterebilir: resmin yanındaki boşlukta yukarıdan aşağı akar, söylenen satır ortada parlar. Düzenle > widget'a dokun > "Görünsün" bölümünden resim ve sözler ayrı ayrı açılıp kapanır; ikisi de kapalıyken şarkının adı büyük ve ortada durur.
- Sözler lrclib.net sitesinden gelir ve kapalı başlar: açarsan çalan şarkının adı ve sanatçısı o siteye gönderilir. Her şarkının sözü bulunmaz.
- Tuş ızgarasında her sayfanın boyu ayrı seçilir (ızgaranın ayarları, o sayfadayken); 3 × 3 ve 6 × 4 eklendi. Boy değişince öteki sayfalar yerinde kalır.

## 14.63
- Telefondaki Müzik widget'ı çalan şarkının resmini de gösterir (Spotify, tarayıcıdaki YouTube gibi resim veren her uygulamada).
- Tuş ızgarasındaki siteler (YouTube, Netflix gibi) kendi ikonlarıyla görünür; önceden eklenenler de. İstersen yine başka simge seçersin.

## 14.62
- Efekt kartlarının önizlemeleri sayfa açılınca hepsi birden hazırlanır: kaydırırken boş kart görünmez.
- Işıklar telefondan ya da tepsiden açılıp kapatılınca, parlaklık kısılınca efekt kartları bir an kaybolup geri gelmez.

## 14.61
- Telefon kumandası evdeki ağda daha hızlı: telefon her istekte yeniden bağlanmaz, bağlantı açık kalır. Dokunuşun bilgisayara gidip gelmesi yaklaşık yarı sürede biter.
- Telefondaki kaydırıcılar (parlaklık, hız, ses) daha akıcı: saniyede 10 yerine 25'e kadar güncellenir. Yavaş bağlantıda istekler birikmez.
- Duvar kağıdı ve videosu değişmediyse telefon her açılışta yeniden indirmez.

## 14.60
- Telefondaki tuş ızgarasına widget eklenebilir: Müzik (çalan şarkı, sanatçı, önceki / oynat / sonraki), Sıcaklık, Fanlar ve Ses (− / + ve sessiz). Boş bir yere dokun, "Widget"ı seç.
- Widget'ların yeri Düzenle'de sürüklenerek, boyutu dokununca açılan formdan değişir. Yolundaki tuşlar silinmez, aynı sayfadaki boş yerlere geçer.

## 14.59
- Telefondaki tuş ızgarasına kaydırıcı eklenebilir: ışık parlaklığı, efekt hızı, bilgisayarın sesi, tek bir uygulamanın sesi ve fan hızı. Yukarı aşağı sürüklenir, simgesine dokununca ses susar ya da ışıklar kapanır.
- Yeri Ayarlar > Kaydırıcılar'dan seçilir: "Izgarada" tuşların arasında durur ve taşınır, "Sağda sabit" iki kaydırıcıyı her sayfada sağda tutar. Adı, simgesi ve rengi tuşlar gibi değişir.

## 14.58
- Tuş ızgarasında sayfalar yukarı aşağı da geçilebilir: ızgaranın ayarları > Sayfa geçişi > Dikey.

## 14.57
- Telefon: ikiden fazla ekranı olan bilgisayarlarda ekranların yeri de yazar ("3. ekran (sağda)"). Sonradan takılan ekran listeye kendiliğinden gelir.
- Telefonda uygulama ararken kurulu Steam oyunları da çıkar (Counter-Strike 2 gibi); aramada tire ve boşluk fark etmez. Modlar sayfasında da seçilebilirler.
- Tuş ızgarasında uygulamanın kendi simgesi kullanılabilir. Uygulama seçince kendiliğinden gelir, istersen başka simge seçersin.
- Yanan tuşa yeniden basınca önceki seçime döner: efekt, şema, parlaklık ve ses çıkışı. Penceresi önde olan uygulamanın tuşu onu küçültür, kapatmaz.
- Ses aç / kıs, tek tuşluk klavye kısayolları ve Fare sayfasındaki oklarla Sil, basılı tutunca yinelenir. Alt + F4 gibi birleşimler yinelenmez.
- Tuş ızgarasında her zaman en az üç sayfa var: sağa sola kaydır ya da alttaki noktalara dokun.

## 14.56
- Telefon uygulaması 2.7 (Android): uygulama kendini günceller. Yeni sürüm çıkınca sorar, "Yükle" deyince indirir ve Android'in kurulum onayını açar; tarayıcıya gitmek gerekmez.
- PC sayfasında "Güncellemeyi denetle" düğmesi: istediğin an yeni sürüm olup olmadığına bakar.
- 2.7'ye geçiş son kez eski yolla olur: indirilen dosyayı açıp üstüne kur. İlk güncellemede Android bir kez "bilinmeyen kaynak" izni ister.

## 14.55
- Telefondaki tuş ızgarasına klavye kısayolu eklenebilir: Ctrl, Shift, Alt, Windows ve yanına bir tuş (Ctrl + Shift + M gibi).
- Tuşlar sayfasında kaydettiğin makrolar telefondan başlatılır. Tekrarlayan makronun tuşu çalışırken yanar, yeniden dokununca durur; unutulursa bir dakika sonra kendiliğinden durur.
- İkisi de "Telefondan kontrol" iznini ister ve yalnızca evdeki ağda çalışır.

## 14.54
- Telefonda tuş ızgarası: telefonu yan çevirince kumanda Stream Deck gibi tuşlara dönüşür. Işık, efekt, şema, parlaklık, mod, medya, sessiz, ses çıkışı, uygulama / site ve uyut / kapat tuşları koyabilirsin; açık olan tuş yanar. Dik çevirince eski sayfa döner.
- Tuşları telefonda düzenlersin: Düzenle ile adı, simgesi ve rengi değişir, sürükleyince yeri değişir. Düzen bilgisayarda saklanır. Ayarlar: tuş boyu (4 × 2, 5 × 3, 6 × 3), titreşim, yatayda açılıp açılmaması.
- Telefon uygulaması 2.6 (Android): tuş ızgarası tam ekran açılır, ekran açık kalır ve bir süre dokunulmazsa kararır. Kararmış ekrana ilk dokunuş yalnızca ekranı açar. Uygulamayı telefondaki "Uygulamayı güncelle" düğmesiyle yenile.

## 14.53
- Ekran rengi çok daha hızlı: ekrandaki değişiklik ışıklara ~100 ms yerine ~17 ms'de hesaplanıyor (ekran kartının kendi kopyalama yolu kullanılıyor; desteklenmezse eski yönteme döner).
- Dört yeni oyun efekti: Yılan oyunu (yem yiyip uzar), Tuğla kırma, Uzay savaşı ve Pong. Klavyede tuş satırlarında, öteki cihazlarda LED sırasıyla oynar; Animasyondan ışıklara'da da seçilebilir.
- Efekt listesi baştan sıralandı: kendi modların en üstte, sonra favoriler, Ekran takibi, Bilgisayar (İşlemci yükü, Günün saati), Oyunlar, Sakin, Doğa, Enerjik, Neon ve Müzik.

## 14.52
- Telefon uygulaması 2.5 (Android): birden fazla bilgisayar. PC sayfasındaki "Bilgisayar değiştir" ağdaki ve eşleştiğin bilgisayarları listeler; her birinin eşleşmesi ayrı saklanır, geri dönünce yeniden kod istenmez. Kapalı olanı da seçip uyandırabilirsin. Bildirim panelindeki düğmeler son bağlandığın bilgisayarı yönetir.

## 14.51
- Ekolayzır bantları artık gösterdiği kadar çalışıyor. Eskiden komşu bantlar üst üste biniyordu: hepsi +12'deyken ses bazı yerlerde +30 dB'ye kadar yükselip eziliyordu.
- Yeni: Ses gücü (Ses > Ekolayzır, "Sesi yükselt" kutusunun yerine). Tona dokunmadan bütün sesi 12 dB'ye kadar açar ya da kısar; her ses çıkışında ayrı. Kayıtlı ayarların durur, eski sesin yüksekliği sığdığı kadar Ses gücü'ne geçer.
- Yüksek seste cızırtı azaldı: sesin tepeleri artık bir anda kesilmiyor, yumuşakça kısılıyor. Ekolayzır açıkken ses 1,5 milisaniye gecikir (duyulmaz).
- Bantların arkasında canlı çubuklar: o an hangi bandın çaldığını görürsün.
- Bunlar için Ses > Ekolayzır'da "Yenile"ye bir kez bas (yönetici izni ister, sesler birkaç saniye kesilir). Basana kadar ses eskisi gibi çalar.

## 14.50
- Düzeltme: Duvar kağıdı editörü ekran düzenini yalnızca açılırken okuyordu; Windows'ta bir ekranı kaydırınca önizleme eski düzende kalıyordu. Artık düzen değişince önizleme birkaç saniyede kendiliğinden uyar. Masaüstüne uygulanmış duvar kağıdını yeni düzen için yeniden uygula.
- Duvar kağıdı: 9 yeni yazı efekti (renk değiştiren neon, alev, uçuşan ışıklar, yükselen kıvılcımlar, glitch, sönüp yanma, süzülme, sallanma, kalp atışı) ve hareketli efektlerin hepsine hız ayarı. Hava efektlerine kiraz çiçeği yaprakları, kıvılcımlar, kabarcıklar ve kayan yıldızlar eklendi.
- Duvar kağıdı: 21 yeni hazır model. Saat: Kontur, İki ton, Kutulu, Nokta matris, Terminal, İkili, Yörünge, Gün çubuğu. Tarih: Ay takvimi, Gün şeridi, Rozet, Gün / ay, Yıl çubuğu. Müzik: Kapak sağda, Kapak üstünde yazı, Dönen plak, Mini, Büyük başlık. Ses çubukları: İkiz dalga, Yansıma, Dalgalı daire.

## 14.49
- Ekran rengi düzeldi: hangi ekranın izleneceği seçilebiliyor, her cihaz ekranın tamamını gösteriyor (eskiden klavye yalnızca ekranın alt kısmını görüyordu) ve renk ekranda neyse o geliyor: doygunluk eklenmiyor, Hız ve Yoğunluk ayarı renkleri geciktirmiyor.
- Yeni ışık modu: Animasyondan ışıklara. Işıklar hazır bir animasyonu (Pacman, Tetris), Wallpaper Engine duvar kağıdını (pencerelerin arkasındayken de) ya da seçtiğin bir GIF / videoyu oynatır. Işıklar > Efektler > Oyun.
- Yeni klavye efektleri: Pacman tuş satırlarında yem yer, hayaletlerden kaçar, sonra onları kovalar; Tetris'te parçalar yukarıdan düşer, dolan satır silinir. Öteki cihazlarda LED sırasıyla oynar.

## 14.48
- Yeni kurulum yolu: tek dosya. `RGB-Studio-Kurulum.exe` indirilip çift tıklanır, zip ayıklamak gerekmez (~3 MB; Python ve OpenRGB yoksa internetten kurulur). Kurulu programlar için bir şey değişmez.

## 14.47
- Yeni ışık modu: Ekran rengi. Ana ekranın renkleri kasaya, klavyeye ve fareye yayılır. Sahnede bir ya da birden çok cihaz seçersen yalnızca onlara uygulanır; seçim yoksa lambalar (Yeelight) dışında hepsine. Işıklar > Efektler > Oyun.
- Netflix gibi korumalı videolar ekran okumaya siyah görünür: o zaman son renkler filmin sesiyle dalgalanır, görüntü gelince ekrana döner. Film üstündeki siyah şeritler sayılmaz.

## 14.46
- Canlı efekt vitrini: Işıklar > Efektler'deki liste artık hareketli önizlemeli kartlardan oluşuyor. Efekti denemeden ne yaptığını görürsün; kendi paletin, hızın ve kendi modların da önizlemeye yansır.
- Efektler gruplandı: Sakin, Enerjik, Oyun ve Müzik. Favoriler ve Modlarım üstte. Müzik kartları şarkı açık olmasa da örnek bir ritimle oynar. Telefondaki liste de aynı gruplarla gelir.

## 14.45
- Kurulum artık programın denendiği paket sürümlerini kuruyor: bir paketin yeni sürümü çıktı diye kurulum bozulmaz.
- Güncellemeler artık imzalı: program, bizim imzalamadığımız bir güncellemeyi kurmaz. Bu sürümden sonraki güncellemelerde geçerli.
- Lisans: RGB Studio artık GPLv3 ile dağıtılıyor.

## 14.44
- Tepsideyken hafif: pencere gizlenince arayüz 10 saniye sonra uyur ve işlemci kullanmaz. Eskiden pencere görünmese de sayfa çizilmeye devam ediyordu. Uykudayken gelen bildirimler kaybolmaz, pencere açılınca görünür.
- Sabit renkte ya da ışık kapalıyken motor değişmeyen kareyi saniyede 144 yerine 20 kez hesaplar; tuşa basınca ya da ayar değişince anında tam hıza döner.
- Arayüzün önbelleği artık birikmiyor: önceki açılışlardan kalan ve bir daha kullanılmayan dosyalar her açılışta silinir (yüzlerce MB olabiliyordu).

## 14.43
- İlk açılış: programı ilk kez kuran kullanıcıyı kısa bir karşılama bekliyor. Bulunan cihazları tek tek yakıp dener, bir atmosfer seçer, açılış tercihlerini ayarlar. Her adımda atlanabilir; daha önce kullananlara çıkmaz.
- Henüz çalışmayan "Hesap ve destek" taslağı Sistem sayfasından kalktı; yalnızca Sistem > Geliştirici'den reklam alanları açılınca görünür.

## 14.42
- Test düzeni: küçük testler konusuna göre birleşti (27 dosya yerine 22), hangi testin hangi modüle baktığı haritada yazılı ve denetleniyor. Kullanımda değişen bir şey yok.

## 14.41
- Düzeltme: Tema > Arka plan'da seçilen "Durağan resim" duvar kağıtları aşırı bulanık görünüyordu, çünkü küçük önizleme resmi kullanılıyordu. Artık duvar kağıdının kendi görseli net olarak gösterilir; görseli çıkarılamayan birkaç duvar kağıdında bulanık önizleme kalır.
- Düzeltme: Duvar kağıdı editörü bazı sahnelerde resim yerine yan yana dizilmiş animasyon karelerini açıyordu.

## 14.40
- Düzeltme: Ses > Ses çıkışları > Yenile, artık bilgisayarda olmayan ses çıkışlarını (kaldırılan SteelSeries Sonar gibi) listede ve Gizlenen cihazlar altında bırakıyordu. Artık siler; cihaz geri gelirse listenin sonuna eklenir, ekolayzır ayarı korunur.

## 14.39
- Renk gösteren kutular her yerde kare: Işıklar'daki renk paleti ve tepki renkleri, Duvar kağıdı editöründeki renk seçimi, telefondaki renk seçici önizlemesi ve Modlar'daki duvar rengi işareti.

## 14.38
- Sol menü daha yumuşak daralıp genişliyor: simgeler artık ortaya zıplamıyor, yazılar iki satıra bölünmüyor, alttaki durum satırı ve düğme yerinden oynamıyor.

## 14.37
- Test düzeni: gerçek pencere testi artık tek başına çalışıyor, yük altında takılıp sürümü geciktirmiyor. Kullanımda değişen bir şey yok.

## 14.36
- Fare tıklamasına iki yeni ışık: Tuş ışığı (altıgen) tıkladığın düğmenin ışığını yakınındakilerle birlikte yakar, Tuş ışığı (dikey satır) ışığı o düğmenin sütununda öne ve arkaya yayar. Işıklar > Tepkiler'den seçilir.
- Klavyedeki "yatay dalga"nın adı "yatay satır" oldu: "dalga" bütün cihazlara yayılır, bu yalnızca basılan tuşun satırında kalır. Seçimin korunur.

## 14.35
- Düzeltme: Ses > Ekolayzır'da bütün bantları +12'ye çekince arkadaki çizgi aşağıda ve dalgalı duruyordu, ayar olmamış gibi görünüyordu. Çizgi artık kaydırıcıların sınırında kalıyor: hepsi +12 ise o da +12'de düz. Ses değişmedi.

## 14.34
- Düzeltme: kilit tuşuna (Caps / Num / Scroll) art arda basınca ışık her basışta sıfırdan başlayıp titriyordu. Artık o anki parlaklığından devam eder.

## 14.33
- Düzeltme: kilit tuşu (Caps / Num / Scroll) kapanırken ışığı sönmesinin sonunda bir an yeniden parlıyordu. Artık tuş tepkisinin süresi boyunca kesintisiz söner.

## 14.32
- Kod düzeni: arayüzün Python tarafı (kopru.py) sayfalara göre 6 dosyaya bölündü. Kullanımda değişen bir şey yok.

## 14.31
- Yeni tuş tepkisi: Tuş ışığı (altıgen). Bastığın tuşla birlikte çevresindeki altı tuş da yanıp söner. Işıklar > Tepkiler'den seçilir, hangi ışık modu açıksa onun üstünde çalışır.
- Işıklar > Efektler listesinde bölümler (Işık modları, Şarkı modları…) başlığına tıklayınca kapanıp açılır ve öyle hatırlanır. Arama kapalı bölümde de bulur.
- Kilit tuşları açılınca renk yavaşça belirip kalıcı renge karışır, kapanınca yavaşça söner.
- Düzeltme: "Büyü" düğme animasyonunda geniş düğmeler yanındaki düğmenin üstüne çıkıyordu.

## 14.30
- Ekolayzıra 9 ara bant geldi (44 Hz - 11 kHz, küçük kaydırıcılar): iki ana bandın arasını da ayarlarsın. Kayıtlı ayarların sesi değişmez. Çizgi artık bantların birlikte verdiği eğrinin biçimini gösteriyor.
- Yeni hazır ayar: Dolgun bas. SteelSeries Sonar'da bütün bantlar açıkkenki sese yakındır; ses de yükselsin istersen "Sesi yükselt"i aç.
- Ara bantlar için Ses > Ekolayzır'da "Yenile"ye bir kez bas (yönetici izni ister, sesler birkaç saniye kesilir). Basana kadar ana bantlar eskisi gibi çalışır.
- Modlara ekolayzır eklendi: Modlar > Düzenle'de bir ayar seç. Mod açılınca (oyunla kendiliğinden de) o an kullanılan ses çıkışına uygulanır, kapanınca önceki ayarın döner. Mod açıkken bantları elle değiştirirsen senin ayarın kalır.
- Telefonda PC > Ses > Ekolayzır: hazır ve kendi ayarlarını seç ya da ekolayzırı kapat (evdeki ağda).

## 14.29
- Yeni: Ses > Ekolayzır. Bilgisayarın bütün sesini 10 bantta (31 Hz - 16 kHz, ±12 dB) ayarlarsın. Gecikme eklemez, ses sürücünün kendi ekolayzırıyla birlikte çalışır. Kapalı gelir.
- Hazır ayarlar: Düz, Bas, Film, Gece, Oyun, Vokal. Kendi ayarını adıyla kaydedebilirsin; her ses çıkışı kendi ayarını hatırlar.
- "Sesi yükselt" seçeneği (kapalı gelir): bantları açınca ses de gerçekten yükselir; çok açarsan ses ezilebilir / bozulabilir.
- İlk açışta RGB Studio, Windows'un ses motoruna kendi eklentisini kurar; neyin değişeceğini önce yazar ve onayını ister (yönetici izni ve bir kez yeniden başlatma gerekir). "Eklentiyi kaldır" ya da programı kaldırmak her şeyi eski hâline döndürür.
- Eklenti ses motorunu çökertirse kendini devreden çıkarır, sesin çalmayı sürdürür. RGB Studio açılmasa da `C:\Program Files\RGB Studio Ses Onarim\Sesi onar.bat` hepsini geri alır.

## 14.28
- Yeni: modlar kendiliğinden açılıp kapanabiliyor. Kapalı gelir: Sistem > Özellikler > Otomatik modlar'dan "Program açılınca" ve "Saat aralığında"yı ayrı ayrı açarsın. Sonra Modlar > Düzenle > Otomatik bölümünden modu bir programa (ör. oyun) ya da saat aralığına (ör. 23:00 - 07:00) bağla; bitince önceki ışıkların ve duvar kağıdın döner. Hiçbir mod bağlı değilse özellikler açık kalabilir, bir şey değişmez.
- Oyun saatten önce gelir. Elle açtığın moda karışılmaz; elle kapattığın mod, oyun yeniden açılana ya da saat yeniden gelene kadar açılmaz. Modun "Açılacaklar" listesi otomatikte açılmaz, oyunu bölmesin.
- Modlarda yeni ışık seçeneği: Kısık (parlaklık %25'e iner, mod kapanınca eski hâline döner).

## 14.27
- Yeni: Işıklar > Oluştur. Kendi efektini en çok 6 katmanı üst üste koyarak yaparsın: 19 desen, 12 karışım türü, katman başına renk, hız, boyut, opaklık ve yön. Her değişiklik cihazlarda hemen görünür; Kaydet'e basınca efekt Modlarım'a eklenir. Belirli cihazlarda denemek için sahnede onları seç.
- Zaman adımları: efekt sırayla farklı katmanlara geçer; her adımın süresini ve geçişini sen seçersin.
- Bir katman yalnızca seçtiğin cihaz türlerinde ya da gruplarda yanabilir.
- Yazıyla tarif et: "mor ve mavi yavaş dalga, üstünde beyaz parıltı" yaz, katmanlar kurulsun. İnternet gerekmez.
- Paylaşım kodu: efektini tek satırlık kodla arkadaşına gönder, o da Koddan aç ile açsın. Başlamak için 10 hazır şablon da var.
- Ses düzeyi deseni: ışık, bilgisayarda çalan sesin yüksekliği kadar uzar (Şarkı modları açıkken).

## 14.26
- Telefon kumandası çok daha az veri kullanıyor: yalnızca değişen bilgi gidiyor, sayfa dosyaları sıkıştırılıyor ve telefonda saklanıyor. En çok ev dışında, mobil internette fark eder.
- Telefonda PC sayfasında medya düğmeleri: önceki, oynat / duraklat, sonraki (evdeki ağda).
- Telefonda uyku zamanlayıcısı: PC > Bilgisayar > Zamanlayıcı ile bilgisayar 15 dakika - 2 saat sonra kendiliğinden uyur ya da kapanır.
- Telefonda işlemci ve ekran kartı sıcaklığı: PC > Fanlar başlığında, bölüm kapalıyken de görünür.
- Telefon uygulaması 2.4 (Android): bildirim paneline eklenebilen iki düğme (ışıklar ve telefondan son açtığın mod) ve isteğe bağlı olarak telefonun yan tuşlarıyla bilgisayarın sesi (PC > Ses, kapalı gelir).

## 14.25
- Sistem > Telefondan kontrol daha toplu: solda QR kod ve bağlantı adresi, sağda telefonun izinleri, altta eşleşmiş telefonlar. Uzun açıklamalar "?" içinde.
- Aynı panelde ev dışı bağlantısı kurulurken adres listesi kendiliğinden kapanmıyor.
- Telefon uygulaması 2.3: yeni logo telefonun simge biçimini tam dolduruyor. Yeni sürüm çıkınca "Uygulamayı güncelle" düğmesi artık her sayfanın üstünde.

## 14.24
- Telefondaki farede imleç artık sıçramadan kayıyor: her hareket bilgisayarda küçük adımlara yayılıyor. İmleç yavaş gelirse telefondaki "İmleç hızı"nı artır.

## 14.23
- Telefondaki fare artık akıcı: hareketler her seferinde yeni bağlantı açıp yanıt beklemek yerine açık kalan tek bağlantıdan akıyor.

## 14.22
- Duvar kağıdı: "Büyüyen görüntüyü netleştir" artık kenarları (dağ, bina, ağaç silueti) belirgin biçimde keskinleştiriyor ve sıkıştırılmış videolarda gökyüzündeki lekeleri, renk basamaklarını yok ediyor.
- Eskiden kaydettiğin duvar kağıdında açılması için onu kütüphaneden açıp yeniden "Masaüstüne uygula"ya tıkla.

## 14.21
- Duvar kağıdı: ekranları örtsün diye büyütülen fotoğraf ve videolar artık daha net. Kadraj değişmez; ekran kartı kenarları koruyarak büyütür (AMD FSR). Arka plan ayarlarındaki "Büyüyen görüntüyü netleştir" kutucuğuyla kapanır.
- Eskiden kaydettiğin duvar kağıdında açılması için onu kütüphaneden açıp yeniden "Masaüstüne uygula"ya tıkla.

## 14.20
- Telefondaki Ekran sayfası artık YouTube'u ve siteleri gerçekten seçili olan varsayılan tarayıcıda açıyor (Firefox seçiliyken Edge açılabiliyordu).
- Telefonun faresi ve klavyesi yönetici izni ekranında da çalışabiliyor: Sistem > Telefondan kontrol > "Yönetici izni ekranında da çalışsın" (kapalı gelir).

## 14.19
- "Masaüstüne kısayol oluştur" artık eski logoyla kısayol koymuyor: Windows'un sakladığı eski simge de yenileniyor.

## 14.18
- Pencere başlığında ve görev çubuğunda kalan eski logo düzeldi; Kurulum.bat'ı yeniden çalıştırmak gerekmez.
- Sistem sayfasından "kendi ikonunu seçme" kalktı; program her yerde kendi logosunu kullanır. Masaüstüne kısayol düğmesi "Kısayol" panelinde.

## 14.17
- Paneller artık başlığına tıklanınca kapanıp açılıyor; kapattığın panel programı yeniden açınca da kapalı kalır.
- Menüde "Ara" düğmesi var (Ctrl+K): sayfa ya da ayar adını yaz, seçince oraya gider ve paneli gösterir.

## 14.16
- Menü telefondakiyle aynı sırada: Modlar, Işıklar, Ses, Fanlar... Program yine Işıklar'da açılır.
- "Fan" sayfasının adı "Fanlar" oldu; her sayfanın üstünde artık adı yazıyor.
- Küçük pencerede menü taşmıyor: yalnızca sayfa listesi kayar, ışıkları açma düğmesi hep görünür.

## 14.15
- RGB Studio ve Finans Studio artık aynı görünüm dosyasını kullanıyor: düğmeler, girişler, kartlar ve kaydırıcılar iki programda aynı.
- Yan yana duran düğmeler her sayfada aynı boyda (Cihazlar, Ses, Fan, Sunucu, Tuşlar, Tema, Sistem).
- "Kaydet" ve mavi / mor ana düğmelerin yazısı açık temada da rahat okunuyor.

## 14.14
- Ses sayfasında artık her uygulamanın sesi ayrı ayrı kısılıp açılabiliyor ya da sessize alınabiliyor (telefondaki gibi).
- Işıklar sayfasında efekt arama kutusu var.
- Görev çubuğu sayfası sadeleşti: Masaüstü dışındaki durumlar tek listede; işaretlediğinin ayarları satırın altında açılıyor.
- Renk paletinde her renk tek kutu: köşesindeki ✓ rengin kullanıldığını gösterir, silme düğmesi üzerine gelince çıkar.
- Başlıklar renkli şerit yerine sade yazı; menü simgeleri tek renk çizgi. Temadaki "Başlık zemini" rengi kalktı.
- "Sil" düğmeleri kırmızı çerçeveli; dolu kırmızı yalnızca silme onayında. "Gizle" düğmeleri artık kırmızı değil.
- Tema sayfasındaki sıkışık "Wallpaper Engine klasörü" bölümü düzeldi; Sistem sayfasında "Hesap ve destek" en alta indi.

## 14.13
- Yeni logo: mavi zeminde çerçeveli beyaz pervane. Programın içinde, kısayollarda, saatin yanındaki simgede ve telefonda
- Görev çubuğundaki pencere simgesi eski kaldıysa `dosyalar` klasöründeki Kurulum.bat'ı bir kez daha çalıştır; ayarların silinmez
- Telefon uygulaması 2.2: yalnızca simgesi yenilendi. Telefonda PC sayfasındaki "Uygulamayı güncelle" ile alırsın

## 14.12
- RGB Studio artık Windows Ayarlar > Uygulamalar listesinde; oradan da kaldırabilirsin. Kurulum, Başlat menüsüne de kısayol koyar
- Kaldırırken bütün sorular başta sorulur, sonrası kendi başına biter
- Düzeltildi: program başka dosyalarının olduğu bir klasöre (ör. İndirilenler) çıkarıldıysa kaldırma o klasörün tamamını silebiliyordu. Artık yalnızca programın dosyaları silinir
- Düzeltildi: program açıkken kaldırınca fanlar son hızında kalabiliyordu. Artık önce düzgünce kapanır, fanlar BIOS ayarına döner
- Düzeltildi: program açıkken Kurulum.bat yeniden çalıştırılınca kurulum yarım kalabiliyordu
- Kurulum.bat zip'in içinden açılırsa pencere hemen kapanmak yerine önce zip'i çıkarmanı söyler

## 14.11
- Telefonda PC sayfasında yeni bölüm: Ses. Bilgisayarda sesi olan her uygulamanın sesini ayrı ayrı kısıp açar ya da sessize alırsın; en üstte bilgisayarın ana sesi durur
- Aynı bölümden bilgisayarın ses çıkışını seçersin (kulaklık, hoparlör, monitör). Bilgisayardaki Ses sayfasında gizlediklerin burada da çıkmaz
- Yalnızca evdeki ağda çalışır. İstemezsen Sistem > Özellikler'den ses çıkışını kapatınca telefondan da kalkar

## 14.10
- Telefonda Işıklar sayfası kısaldı: efekt listeleri kapalı gelir, başlıkta o anki efekt yazar, yeni arama kutusuyla efekt adından bulunur. Açıp kapattığın bölümler hatırlanır
- Telefonda PC sayfası: Uyut / Yeniden başlat / Kapat en üstte, fanlar altta ve kapalı gelir
- Düzeltildi: küçük telefonlarda Fare sayfasında klavye açılınca alttaki ayar menünün altında kalıyordu

## 14.9
- Tema sayfasında yeni bölüm: Renk uyumu. "Duvar kağıdı"nı seçersen programın vurgu renkleri ve Windows görev çubuğu, Wallpaper Engine duvar kağıdının rengine uyar; duvar kağıdını değiştirince yenilenir. "Tema"yı seçersen görev çubuğu temanın vurgu rengine uyar
- Renk uyumu kapalı gelir. Temaların ve görev çubuğu ayarların silinmez, kapatınca geri gelir. Belirgin rengi olmayan (siyah beyaz) duvar kağıdında kendi renklerin kalır

## 14.8
- PawnIO sürücüsü artık yalnızca gerekirse kuruluyor. İlk açılışta ışıklı RAM, anakart ışığı ve fan ayarı isteyip istemediğin sorulur; hiçbirini seçmezsen kurulmaz. Zaten kuruluysa soru çıkmaz
- RAM'ini değiştirirsen program fark eder ve yeni RAM'in ışıklı olup olmadığını bir kez sorar
- Sistem > Özellikler'de yeni kutucuk: RAM ışıkları. PawnIO'yu sonradan oradan ya da Fan sayfasından kurabilirsin

## 14.7
- Sistem sayfasında yeni kart: Özellikler. Kullanmadığın özelliği kapat: tuş tepkileri, şarkı modları, fan kontrolü, ses çıkışı, tuş atamaları, duvar kağıdı, görev çubuğu, modlar, telefondan kontrol. Kapanan özellik gerçekten durur ve menüden kalkar; ayarların silinmez, açınca kaldığı yerden sürer
- Ayarları anlatan yazılar artık başlıktaki soru işaretinin üzerine gelince açılıyor. İstersen eskisi gibi yazı olarak göster ya da tümden gizle (Sistem > Özellikler). Hata ve uyarılar her zaman görünür
- Wallpaper Engine kurulu değilse Duvar kağıdı sayfası ve Tema'daki Wallpaper Engine seçeneği görünmez. Sonradan kurarsan sayfa isteyip istemediğin bir kez sorulur

## 14.5
- Yeni sayfa: Modlar, hem bilgisayarda hem telefonda, aynı listeyle. Bir mod tek dokunuşla ışıkları (kapalı ya da bir şema), her ekranın duvar kağıdını (siyah ya da seçtiğin renk) ve açılacak uygulamaları / siteleri ayarlar. Açık moda yeniden dokununca önceki ışıklar ve duvar kağıdı döner
- Oyun modu hazır gelir: ışıklar kapanır, ekranlar siyah olur. Duvar kağıdı ayarın değişmez, Wallpaper Engine açıkken de çalışır
- Işıklar sayfasındaki ışık efektleri listesinin adı artık Efektler

## 14.4
- Telefonda yeni sayfa: Ekran. Önce ekranı seç, sonra bir kısayola dokun: site o ekranda tam ekran, uygulama ekranı kaplayarak açılır, imleç de oraya gider ve Fare sayfası gelir. YouTube'da arama telefondan yazılır, sonuçlar doğrudan o ekranda açılır
- Kısayollara bilgisayarda yüklü uygulamaları ya da istediğin siteyi ekleyebilirsin. Açık olan yeniden açılmaz, seçtiğin ekrana taşınır. Fareyle aynı izni kullanır, yalnızca evdeki ağda çalışır

## 14.3
- Yeni sayfa: Duvar kağıdı. Wallpaper Engine için kendi duvar kağıdını hazırla: fotoğraf ya da video seç (MP4 de olur), bütün ekranlarını tek şablonda gör, tek parça olarak kaydet ya da masaüstüne uygula. Ekranların sayısı, boyutu ve dizilişi kendiliğinden okunur
- Saat, tarih, müzik kartı, ses çubukları, yazı ve resim ekle; tutup büyüt, uzat, döndür. Hazır modeller, parlama ve ışıltı efektleri, rengi duvar kağıdından ya da çalan şarkının kapağından alma
- Kar, yağmur, ateş böcekleri, yıldızlar, sis; renk ve bulanıklık ayarları; fareyle kayma; saatin önünde duran katman (derinlik)
- Wallpaper Engine'den indirdiğin duvar kağıtları da açılıp düzenlenir; aslına dokunulmaz, sonuç yeni bir duvar kağıdı olur
- Başka sayfaya geçince tasarım açık kalır; kaydetmeden programdan çıkarken sorulur
- Düzeltildi: güncellemeden sonra pencere bir süre eski görünümü açabiliyordu

## 14.2
- Telefon artık bilgisayarın faresi ve klavyesi olur: parmağını gezdir, dokununca tıklar; iki parmak kaydırır, iki parmakla dokunmak sağ tıktır. "Sol tık"ı basılı tutup gezdirince sürükler. Ekran düğmeleri imleci o ekrana götürür, "Klavye" telefonda yazdığını bilgisayara yazar, "Oyuna dön" tam ekran oyunu yeniden öne getirir. İzin Sistem > Telefondan kontrol'dedir, varsayılan kapalıdır ve yalnızca evdeki ağda çalışır
- Telefon kumandası tek uzun sayfa yerine alttaki menüyle geçilen sayfalara ayrıldı: Fare, Işıklar, PC (fanlar, uyutma / kapatma, uygulama)

## 14.1
- Telefon kumandası artık bilgisayardaki temanın tamamını kullanır: renklerin yanında arka plan (Wallpaper Engine duvar kağıdı dahil), kart ve düğme görünümü, animasyonlar ve eklediğin yazı tipi. Tema sayfa açılırken gelir, bilgisayarda değiştirince telefonda da değişir; tarayıcıdan bağlanınca da aynıdır. Ev dışındayken duvar kağıdının videosu yerine önizleme resmi gelir
- Telefon uygulaması 2.1 (kumanda sayfasında "Uygulamayı güncelle"): telefonun üst ve alt çubuğu da temanın renginde

## 14.0
- Bilgisayar açılırken Windows yoğunsa saatin yanındaki simge eklenemiyor, program gizli açıldığı için hiç başlamamış gibi görünüyordu. Simge artık eklenene kadar denenir
- Program "Yeniden başlat" dendikten ya da sıfırlandıktan sonra bazen yeniden açılmıyordu; düzeltildi. Pencere beklenmedik şekilde kapanırsa program kendini yeniden açar
- Takılı kalan program yeniden açılınca eskisi gerçekten kapatılır, yenisi yerine geçer
- RGB Studio artık Windows'un kapanmasını ve yeniden başlamasını durdurmaz
- Programın ne zaman ve neden açılıp kapandığı loglar/calisma.log dosyasına yazılır
- Telefon uygulaması 2.0 (kumanda sayfasında "Uygulamayı güncelle"): bilgisayar kapanınca, uyuyunca ya da açılınca ekran çok daha çabuk güncellenir ve "kapandı" / "uyudu" / "yeniden başlıyor" yazar; uygulamaya geri dönünce eski durum ekranda kalmaz
- Telefon: Modlar, Fanlar ve Uygulama başlıkları da dokununca kapanıp açılır, son hâli hatırlanır
- Telefon mobil internetteyken "Bilgisayarı aç" artık boşuna beklemez; uyandırma paketinin eve ulaşamadığını ve modem uygulamasından nasıl açılacağını yazar

## 13.25
- Fan ayarı artık program açılır açılmaz uygulanır; Fan sayfasını açman gerekmez. Ayar arada bir yeniden yazılır, böylece uykudan sonra ya da BIOS araya girince de fanlar seçtiğin ayarda kalır. Fan bölümü beklenmedik şekilde kapanırsa kendiliğinden yeniden açılır
- Menünün altındaki durum yazısı bağlantı kurulduğu hâlde "Bağlanıyor…" olarak kalmıyor

## 13.24
- 12 yeni ışık modu: Ateş böcekleri, Çarpışan yıldızlar, Elektrik arkı, Fırtına, Havai fişek, İpek, Kar yağışı, Kesişen dalgalar, Kiraz çiçeği, Perde, Renk mozaiği, Yığılan ışıklar
- 6 yeni şarkı modu: Frekans karışımı, Ritim ateşi, Ritim havai fişeği, Ritim perdesi, Ses nehri, Tepe göstergesi
- Eski arayüz programdan çıkarıldı; program daha küçük. Ayarların, grupların ve şemaların aynen kalır
- Pencere için gereken paket eksikse program sorup kendisi kurar; pencere açılamazsa nedenini yazar
- Saatin yanındaki simgede "Sayfa aç" artık seçtiğin sayfayı açar
- Program açılırken zaten açık olan Caps / Num / Scroll Lock ilk basışta doğru izlenir

## 13.23
- Telefondan kontrol artık ev dışından da çalışır: Sistem > Telefondan kontrol > "Telefon başka ağdayken de bağlanabilsin" (varsayılan kapalı). Hesap ve modem ayarı gerekmez; Android uygulamasını güncelleyip evde bir kez açman yeter. Kapalı bilgisayar ev dışından açılamaz
- Medya tuşu ve öteki cihaza özel tuş atamaları (ör. farenin yan düğmeleri) RGB Studio'nun penceresi kapalıyken ya da arkadayken de çalışır. Aynı tuşu gönderebilen birden çok klavye / fare takılıysa atama yine çalışır ama tuşun kendisi de öndeki programa gider
- Kilit tuşları: Caps / Num / Scroll Lock açılırken geçiş rengi artık fiziksel klavyede de görünür; klavyenin kendi kilit göstergesi rengi eziyordu
- Telefon uygulaması bilgisayarın açıldığını ve kapandığını çok daha çabuk fark eder; bilgisayar açılınca dokunmadan bağlanır
- Telefondan kapatırken "30 saniye sonra kapansın mı?" diye sorulur, şeritte geri sayım ve "Vazgeç" görünür

## 13.22
- Kilit tuşları: Caps / Num / Scroll Lock açılırken kalıcı renk hemen gelmez; önce yanıp sönme rengi (ya da tuş ışığı) klavyenin "Işık süresi" kadar görünür, sönünce kalıcı renk yanar

## 13.21
- Telefondan kontrol düzeltildi: QR kod ve adres artık bilgisayar adı (pc.local) yerine IP adresini taşır; çoğu telefon adı çözemediği için sayfa açılmıyordu. Ev ağı Windows'ta "Genel" işaretliyken de bağlanır
- Android uygulaması: telefon sayfasındaki "Uygulamayı indir" ile kurulur (mağaza gerekmez), bilgisayarı ağda kendisi bulur ve kapalıyken açabilir (BIOS'ta ağdan uyandırma açık olmalı). iPhone'da sayfa ana ekrana eklenir
- Telefondan bilgisayarı uyutma, yeniden başlatma ve kapatma: Sistem > Telefondan kontrol'de izin verilince görünür (varsayılan kapalı)
- Telefon sayfası: fanlara sabit değer (tek tek ya da hepsine), satırında tek kalan düğme satırı doldurur, yeni renk seçici
- Tuşlar > Klavye: klavye düzeni seçimi (Türkçe Q / F, QWERTY ABD / İngiltere, QWERTZ, AZERTY); çizimdeki tuşlar, yazıları ve klavyedeki ışıkların yerleri düzene göre değişir
- Görev çubuğu: TranslucentTB programla birlikte gelir, Microsoft Store gerekmez; simgesi gizlidir, RGB Studio ile açılıp kapanır. Store sürümünün ayarları ilk açılışta alınır. Sayfadaki bütün düğmeler aynı boyda
- "Hap" yatay kaydırıcıda tutamağın beyaz noktası dolgunun dışına taşmaz

## 13.20
- Yeni "Görev çubuğu" sayfası: Windows görev çubuğu saydam, bulanık, akrilik ya da düz renk yapılabilir; masaüstü, açık pencere, tam ekran pencere, Başlat, arama, görev görünümü ve pil tasarrufu için ayrı ayrı. Programa özel kurallar ve yok sayılan pencereler de burada (arka planda TranslucentTB kullanılır, Microsoft Store'dan kurulur)
- "Ekrandan renk al" (💧) çalışıyor: ekranda büyüteçle istediğin noktanın rengini seçersin
- Türkçe Q klavyede Enter'ın solundaki virgül tuşu doğru ışığı yakar
- Farenin medya düğmeleri, müzik programı öndeyken olmasa da çalar / durdurur / şarkı geçer; Rival 5'in üst kanat düğmeleri açılışta yeniden tanıtılır
- Tepkiler: ışık süresi klavye ve fare için ayrı ayarlanır (0,2–10 sn)
- "Açılıp kapanınca yanıp sönsün": kilit açılırken de önce yanıp sönme rengi görünür
- Ses: aynı kulaklık iki kez listelenmez; "Yenile" düğmesi cihazları yeniden tarar
- Tema: değişiklikler önizlenir, "Kaydet" ile kalıcı olur, "Vazgeç" ile geri alınır; kaydırma çubuğu ve yüzde kaydırıcıları için 5 yeni biçim; Wallpaper Engine klasörü buradan değiştirilir
- Işıklar sayfasında düğmeler ve renk kutuları aynı boyda; reklam alanı artık her sayfada var
- Telefondan kontrol: telefonlara ad verilebilir, bağlantı adresi seçilebilir. Telefonun bilgisayar adını tanıyorsa sayfa kendiliğinden o adrese geçer; IP değişince yeniden eşleşmek gerekmez
- Telefon sayfası: yan yana iki eşit düğme, dokununca kapanan başlıklar, gruplar tek düğme, her fan için ayrı seçim, kare renk kutuları

## 13.19
- Yeni "Tema" sayfası (sol menü): bütün görünüm ayarları tek yerde. Sistem sayfasındaki Tema kartı ve ayrı tema penceresi kalktı; her değişiklik hemen uygulanır ve kaydedilir
- Her tema kendi köşelerini, animasyonlarını, yazı tipini ve arka planını taşır; kullandığın görünüm temalarına aktarıldı. Hazır bir temayı değiştirince "(benim)" kopyası oluşur
- 10 renk (yeni: İkinci vurgu, Başlık zemini) ve her renk için şeffaflık. "Kart" ve "Çizgi" renkleri artık kartlara ve kenarlara gerçekten uygulanır
- Köşeler yüzdeyle: düğmeler ve satırlar ayrı, kartlar ve başlıklar ayrı
- 10 üzerine gelme ve 10 tıklama animasyonu; parlama ve koyulaşma %0–100
- Yazı tipi seçimi ve dosyadan yazı tipi ekleme (.ttf, .otf, .woff, .woff2)
- "Yeni tema olarak düzenle" ve "Dışa aktar" düğmeleri

## 13.18
- Sistem > Tema > Arka plan'a iki kaydırıcı: "Görünürlük" (Wallpaper Engine arka planı ne kadar belirgin olsun) ve "Bulanıklık" (kartların arkası ne kadar bulansın; 0 = arka plan kartların içinden net görünür)

## 13.17
- Arka plan Wallpaper Engine'den seçilebilir: Sistem > Tema > Arka plan > Wallpaper Engine… ile Steam'deki kütüphanen önizlemeli listelenir. Video türündekiler hareketli oynar, scene türündekilerin önizleme resmi kullanılır; web türü desteklenmez

## 13.16
- Telefondan kontrol: Sistem kartında QR kod (telefonun kamerasıyla okutunca sayfa açılır; "Telefon ekle"den sonra okutulursa eşleşme kodu da kendiliğinden girilir)
- Telefon sayfasında cihaz seçimi: mod seçili cihazlara uygulanır (kendi modu olan cihazlarda mod değişmiyordu)

## 13.15
- Telefondan kontrol: Sistem sayfasından açılır, aynı Wi-Fi'daki telefonun tarayıcısından ışıklar ve fanlar yönetilir (Android uygulaması sonraki sürümde)

## 13.14
- Hareketli arka plan: Sistem > Tema > Arka plan'dan Aurora (süzülen ışık bulutları) ya da Spektrum (dönen renk çarkı, Işıklar sahnesinde RGB çerçeve) seçilebilir; bütün sayfalarda görünür, varsayılan Düz

## 13.13
- Fare tepkilerinin sırası: önce "sadece tuş", altında "tüm fare" (klavyedeki sırayla aynı)

## 13.12
- Tuş ışığı tepkileri (sadece tuş, dalga, yatay dalga), kısayol tuşları ve kısayol kaydı program penceresi açıkken de çalışır: fare düğmesi / cihaz tuşu ataması olan kurulumlarda Windows, pencere açıkken klavye basışlarını programa iletmiyordu (pencere tepsideyken iletiyordu); basışlar artık ikinci bir yoldan da alınır

## 13.11
- Tuş ışığı dalgaları gerçek klavyede görünür: dalga yarı hızda ilerler ve ardında yavaş sönen bir iz bırakır (ince, hızlı halka klavyenin yenileme hızında seçilmiyordu); yatay dalga yalnızca basılan tuşun satırında kalır
- Tuş ışığının rengi seçilebilir: klavye ve fare için ayrı renk (Tepkiler sekmesi); seçilmezse program tepki renklerinden modun renginden ayrışanı kullanır
- Basılı tutulan tuş her tekrarında yeni dalga başlatmaz
- Tepkiler sekmesinde kısayol tuşları tepki renklerinin önünde

## 13.10
- Tuş ışığı tepkileri görünür: tepki rengi modun kendi rengiyle neredeyse aynıysa (ör. beyaz renkli modda beyaz tepki) moddan en uzak tepki rengi kullanılır
- Farenin DPI düğmesine atanan iş DPI kademeleri değişince de çalışır (düğmenin raporu kademelere göre değişiyordu, eski kayıtla eşleşmiyordu); eski kayıtlar kendiliğinden taşınır. Düğmeye "DPI değiştir" atanmışsa fare kademeyi kendi değiştirir, program ikinci kez değiştirmez
- Klavye tepkilerinin sırası: önce "sadece tuş", altında "dalga" ve "yatay dalga"

## 13.9
- Farenin Windows'a hiç gelmeyen ek düğmeleri (SteelSeries Rival 5): DPI sekmesindeki "Ek düğmeleri aç" bu düğmeleri F13 / F14 / F15 tuşu yapıp farenin belleğine yazar; sonra "Tuş tanıla" görür ve istenen iş atanır
- Fareden gelen tuş (ör. F13) tanılanınca Fare sekmesine ve fare çizimine eklenir

## 13.8
- Yeni klavye tepkisi "Tuş ışığı (yatay dalga)": basılan tuşun satırında, tuştan iki yana yayılan dalga
- Tuş tepkileri ve tuş atamaları kendiliğinden durmaz: Windows'un sessizce kaldırdığı tuş kancası fark edilip yeniden kurulur
- Medya ve ses tuşu atamaları hangi program öndeyse olsun çalışır (Windows'un o anki medya oturumuna gider)
- DPI sekmesi (Tuşlar sayfası, şimdilik SteelSeries Rival 5): en çok 5 kademe, fareye yazılır; yeni tuş işlevi "DPI değiştir" sıradaki kademeye geçer
- Tuşlar sayfası: Tuş tanıla / Olay kaydı / Sıfırla yan yana ve eşit; Fare sekmesinde bilgi yazısı düğme listesinin hemen altında; her satırda ✕ var (yerleşik tuşlarda gri ve tıklanmaz); tanılamayla eklenen tuş işlevsiz eklenir, sonra "Değiştir" ile atanır
- Işıklar: "Sığdır" görünen cihazları tuvale sığdırır (üstte / altta boşluk kalmaz); "Yeni mod" penceresi kaydırıcıların açıklamasıyla büyüyüp küçülmez; LED yerleşimi penceresi sabit genişlikte, ızgarası 4×4'lük karelerle artıksız dolar

## 13.7
- Fare düğmesi atamaları: Windows'un tuş kancasına hiç gelmeyen düğmeler (bazı farelerin yan düğmeleri) artık cihazın ham girdisinden çalışır; bas / bırak için iki rapor gönderen cihaz düğmesi atamasını iki kez çalıştırmaz
- Klavye listesinde yalnızca klavyeler, fare listesinde yalnızca fareler (cihazın USB'de kendini ne olarak tanıttığına bakılır); türünde tek cihaz varsa ona özel atamalar genel atamalara katılır
- Tuş tanılamayla eklenen tuşlar eklendiği cihaza aittir: başka klavye / farede görünmez
- Eklenen tuşların klavye ve fare çiziminde karesi var: tıklayınca atama açılır, sürükleyince istediğin yere taşınır
- Olay kaydı (Tuşlar sayfası): son basışları ve programın onlarla ne yaptığını dosyaya yazar

## 13.6
- Tuş tanıla (Tuşlar sayfası): bir tuşa ya da fare düğmesine bas, hangi tuş olduğu ve hangi cihazdan geldiği görünsün, oradan ata. Çizimde olmayan tuşlar ve Windows'a tuş olarak gelmeyen cihaz düğmeleri (DPI, ek yan düğmeler) ad verilerek listeye eklenir ve onlara da iş atanır
- Birden çok klavye / fare takılıysa Klavye / Fare düğmesinden cihaz seçilir: atama yalnızca o cihazda geçerli olur ("Bütün klavyeler" atamalarının önüne geçer)
- Atama penceresi hangi tür seçilirse seçilsin aynı boyda; seçenekler pencereyi doldurur
- Renk seçici artık kendi penceremiz: "Tamam" ile onaylanır, "Vazgeç" ile eski renk kalır; renk kutuları kare
- Menüyü daralt / genişlet düğmesi menü genişliğinde

## 13.5
- Yeni sayfa: Tuşlar (Cihazlar ile Ses arasında). Klavye tuşuna ya da fare düğmesine başka bir tuş, medya tuşu (oynat / duraklat, sonraki, ses…), makro ya da program atarsın; tuşu tümden kapatabilirsin. RGB Studio açıkken (tepside de) çalışır
- Klavye çizimi kendi klavye düzenini gösterir (Türkçe Q / F); atanmış tuşlar vurgulu, kapatılanlar soluk kırmızı
- Makrolar: "Kaydı başlat" ile tuşlara basarak kaydet, adımları ve beklemeleri elle düzenle; bir kez çalışsın / basılı tuttukça tekrarlasın / basınca başlayıp yine basınca dursun
- Profiller: bir programa (ör. oyuna) özel atamalar; o program öndeyken kendiliğinden geçerli olur
- Cihazlar sayfasında gizlenen cihaz Işıklar sahnesinin hiçbir sekmesinde görünmez (Yerleşim'de görünüyordu)
- Menü: üstte simge ve ad, altında ☰; menüyü daraltınca düğmeler yerinden oynamaz
- "Işıklar açık / kapalı" düğmesinin simgesi açıkken düz, kapalıyken baş aşağı durur ve ikisi arasında döner
- Hız / parlaklık / yoğunluk açıklaması sabit boyda: yazı değişince panel oynamaz

## 13.4
- Sahne alanı büyür: çerçevenin sağ / alt kenarındaki (ya da köşesindeki) tutamağı sürükle; cihazlar yeni alanın her yerine taşınır
- Sahnenin üstünde ＋ / － düğmeleri: yakınlaş / uzaklaş (tekerlek ve orta tuş da çalışır)
- "%100 değerleri" artık "Kaydırıcı sınırları": hız, parlaklık ve yoğunluk için en küçük ve en büyük değeri girersin, kaydırıcı ikisinin arasını yüzdeler
- Gizlenen cihazlar / fanlar panelleri üç sayfada aynı: başlığa basınca açılır / kapanır, satırlar onay kutulu, "Tümünü seç", "Hiçbiri" ve "Gizlemeyi kaldır"
- Seçenek düğmeleri satırı eşit paylaşır (renk sırası, efekt akışı, LED konumu…); kilit tuşları bölümü yeniden dizildi
- Kaydırıcının tutamağı rayın içinde; renk listesindeki tik, renk ve sil kareleri aynı boyda
- Düğmeler üzerine gelince hafifçe kalkar ve vurgu renginde parlar; "Işıklar açık / kapalı" düğmesi yumuşak geçişle değişir
- Menüyü daralt / genişlet düğmesi (☰) hep aynı yerde durur
- "Eski arayüze dön" düğmesi kaldırıldı

## 13.3
- Program klasörü sadeleşti: klasörü açınca yalnızca `RGB Studio.exe` ve `dosyalar` klasörü görünür; kod, arayüz, ayarlar,
  loglar, kurulum ve kaldırma dosyaları `dosyalar` içinde
- Kurulu program ilk güncellemede kendini yeni düzene taşır: ayarların, logların ve kısayolların korunur, otomatik başlatma yeniden yazılır
- Eski sürümler artık klasörde tutulmuyor (`surumler` kalktı). Güncelleme kurulurken yalnızca o anki sürüm yedeklenir;
  yeni sürüm sorunsuz açılınca yedek silinir, açılamazsa program yedekteki sürüme kendisi döner

## 13.2
- Sahnede her cihazın zeminli bir başlık şeridi var: soldaki kutu cihazı seçer / bırakır, sağdaki ⚙ LED yerleşimini açar
- Sahne yakınlaşıp uzaklaşır: fare tekerleği imlecin olduğu yere yakınlaştırır, orta tuşla sürükleyince görünüm kayar, "Sığdır" eski hâline döndürür (cihazların taşınabildiği alan çizgiyle gösterilir)
- Sol menü daraltılıp genişletilebilir (☰), üstünde uygulama ikonu var; menü düğmelerinin üstüne gelince soldan sağa akan dolgu
- Sistem > Tema > Şekil: Köşeli / Hafif köşeli / Yassı seçilir (düğmeler, kartlar, satırlar)
- Başlıklar bütün sayfalarda daha büyük, kalın ve zeminli; panellerdeki açıklama yazıları zeminli
- Kaydırıcılar köşeli: dolu kısmı tema renginde, tutamak kare
- Tepkiler: seçenek düğmeleri eşit genişlikte ve tam boy; Gruplar'daki düğmeler alanı eşit doldurur; yazıyla düğmeler arasına boşluk
- Cihazlar: onay kutuları büyüdü, ilk satırın sağı öteki satırlarla hizalı, gizlenen cihazlar Ses sayfasındaki gibi ayrı kartta
- Fan: sıcaklık değerleri aynı hizadan başlar
- Düğme çerçeveleri inceldi

## 13.1
- Işıklar sahnesi: uzun cihaz başlıkları artık komşu cihazın üstüne binmiyor (kutunun genişliğinde "…" ile kısalır, üstüne gelince tamamı görünür); LED noktaları kutuya göre boyutlanır (klavye noktaları büyüdü, fare noktaları taşmıyor)
- Sahnede sağ tuş menüsü geri geldi: Seç açıkken mod ata / genel moda dön / grupla; Taşı açıkken yön, akış, döndür, ters çevir, büyüt, küçült, LED yerleşimi
- Görünüm yeniden köşeli: kartlar, düğmeler ve satırlar keskin köşeli, düğmeler biraz daha yüksek (yuvarlaklık `arayuz/stil.css` başındaki `--kose` ve `--kose-kucuk` değerlerinden değişir)
- "Yeni mod olarak kaydet" gibi tam genişlik düğmeler artık paneli boydan boya kaplıyor; kaydırma çubukları ince ve tema renginde

## 13.0
- Yeni arayüz artık bütün sayfalarıyla hazır ve yeni kurulumlarda varsayılan: Işıklar, Cihazlar, Ses, Fan, Sunucu ve Sistem HTML / CSS ile yazılmış cam görünümlü arayüzde. Eski arayüzü kullanıyorsan Sistem > Başlangıç > "Yeni arayüze geç" ile geçersin; yeni arayüzden Sistem > Başlangıç > "Eski arayüze dön" ile geri dönersin
- Önizleme, Yerleşim ve Ayarlar tek bir Işıklar sayfasında birleşti: solda Modlar / Yerleşim / Gruplar / Tepkiler sekmeleri, sağda canlı sahne. Sahnenin üstündeki Seç / Taşı ile cihaz seçer ya da gerçek yerine sürüklersin
- Canlı sahne ekranın yenileme hızında çizilir (motor kareleri arası yumuşatılır)
- Yeni arayüzde gruplar ve şemalar her zaman ortaktır (eski arayüzdeki "Önizleme ve Yerleşim'de ayrı" seçeneği yok)
- Yeni arayüzde güncelleme, tepsideki mod / parlaklık seçenekleri ve "Mod değiştir" kısayolu artık çalışıyor
- Yeni arayüzde henüz yok: sahnede sağ tuş menüleri (aynı işler soldaki panelde)
- Hesap / destek taslağının adı "Project Ads" oldu (eskiden "v13 taslağı")

## 12.20
- Yeni arayüz (deneme): Sistem > Başlangıç > "Yeni arayüzü dene" ile program HTML / CSS ile yazılmış yeni, cam görünümlü arayüzle açılır. Şimdilik yalnızca Ses sayfası hazır; diğer sayfalarda "Eski arayüze dön" düğmesi çıkar. Yeni arayüz açılamazsa program kendiliğinden eski arayüze döner. Görünümü `arayuz/stil.css` dosyasının başındaki değerlerden (köşe yuvarlaklığı, bulanıklık, boşluk…) kendin değiştirebilirsin. Yeni arayüzdeyken güncelleme kurulmaz, tepsideki mod / parlaklık seçenekleri ve "Mod değiştir" kısayolu çalışmaz; bunlar sonraki sürümlerde gelecek
- Yeni arayüz için `pywebview` paketi gerekir: yoksa Sistem > Paketler'den "Eksik paketleri kur"

## 12.19
- Işıklar artık çok daha akıcı: kare hızı Sistem > Kare hızı'ndan seçilir (30, 60, 144, 165, 244 FPS; varsayılan 144). Eskiden 50 FPS hedeflenirken Windows'un bekleme hassasiyeti yüzünden gerçekte yaklaşık 33 FPS'te kalıyordu; bu da düzeltildi
- Cihazlar sayfasında her cihazın yanında gerçekte ulaşılan kare hızı yazar (cihaz ya da OpenRGB yetişemezse seçilen değerin altında kalır)

## 12.18
- RGB Studio.exe ve masaüstü kısayolu artık çift tıklayınca açılıyor: exe yalnızca yöneticinin erişebileceği izinlerle oluşuyordu, tıklayınca "Windows belirtilen aygıta, yola veya dosyaya erişemedi" hatası çıkıyordu. Güncellemeden sonraki ilk açılışta exe kendiliğinden yeniden hazırlanır

## 12.17
- Yeni Ses sayfası (Fan'dan önce): ses çıkışlarını öncelik sırasına dizersin, ses listede kullanılabilir olan ilk cihazdan çıkar. Kulaklığı (Arctis Nova 4) en üste koyunca açtığında ses ona geçer, kapattığında sıradaki cihaza döner; SteelSeries GG'nin açık olması gerekmez. İstemediğin cihazları gizleyebilirsin, gizlenene geçilmez. Şarkı modları da yeni cihazı dinlemeye geçer

## 12.16
- Renk değiştir: tepki renkleri listesinde tek renk varsa palet kullanan modlar artık o renge (ör. beyaza) geçip kalmıyor; paletteki rengin tonu her basışta kayıyor. Listede iki ya da daha çok renk varsa eskisi gibi sıradaki renge geçilir

## 12.15
- Cihaz tuşu kısayolu (ör. SteelSeries Rival 5 DPI tuşu) artık her basışta çalışıyor: tuş her basışta iki farklı rapordan birini gönderiyordu, kısayol yalnızca birine bağlı kaldığı için basışların yarısı boşa gidiyordu
- Klavye / fare tepkisi olarak seçilen "Renk değiştir" de kısayolla aynı kurala uyuyor: tıklama fareyi, tuş klavyeyi kaynak sayar; cihaz bir gruptaysa yalnızca o grup, değilse bütün cihazlar değişir ve kendi renkli modlarda ton kayar

## 12.14
- Renk değiştir kısayolu: tuş hangi cihaza aitse (ör. farenin tuşu) ve o cihaz bir gruptaysa renk yalnızca o cihazda ve grubunda değişir; cihaz bir grupta değilse bütün cihazlarda değişir
- Renk değiştir artık kendi renklerini kullanan modlarda da (Şelale, Galaksi gibi, listede ● işareti olmayanlar) çalışır: modun renklerinin tonu kayar. Paleti elle değiştirince kayma sıfırlanır

## 12.13
- Renk seçici açılırken kendi kendine birkaç kez büyümüyor (kare pencereyi, pencere kareyi büyütüyordu)
- Renk seçicide köşeler seçilebiliyor: karenin çevresinde küçük bir pay var, halka tam köşeye oturuyor; paya tıklamak en yakın kenarı / köşeyi seçiyor

## 12.12
- Cihazlar sayfasında gidip gelme düzeltildi: Ayarla penceresi LED sayısını test için değiştirince cihazlar yeniden taranıyor ve bütün liste silinip baştan kuruluyordu. Artık yalnızca değişen yazı (LED sayısı, renk sırası) yerinde güncelleniyor; liste gerçekten değişirse (gizle / göster) yeni liste görünmeden hazırlanıp bir anda değiştiriliyor

## 12.11
- Fare tuşları: yan / ek düğmeler artık Windows Raw Input ile de okunuyor (bazı farelerde, ör. SteelSeries, genel kancaya gelmiyordu). Farenin kendi (üreticiye özel) raporları da dinleniyor: DPI gibi tuşlar Windows'a böyle ulaşıyorsa "Cihaz tuşu" olarak atanabiliyor
- Kısayol penceresinde "Gelen olaylar" kutusu: bastığın tuş Windows'a geliyor mu, nereden geliyor görünüyor. "Tanı kaydı" düğmesi bunları loglar klasörüne yazar
- Kısayol listesinde Sil'in solunda "Düzenle": tuşları ya da eylemi değiştirebilirsin
- Renk değiştir daha belirgin: bütün renkler birden değişiyor ve cihaza özel / kendi renkli modlar da değişiyor (eskiden yalnızca genel mod değişiyordu)

## 12.10
- Modlar listesinde her modun yanında kaç renk kullandığı yazıyor: ● 1 renk, ●● 2 renk, ●●● palet (paletteki bütün işaretli renkler). İşaretsiz modlar kendi renklerini kullanır, "Renk değiştir" onları değiştirmez
- "Renk değiştir" (tepki ya da kısayol) için seçim: Ayarlar > Klavye ve fare tepkileri > "Atadığım renkler" (tepki renkleri sırayla) ya da "Rastgele renk"
- Kısayol tuşları: F13–F24 tuşları da atanabiliyor. Farenin DPI tuşu gibi Windows'a ulaşmayan tuşlar için kısayol penceresinde ipucu var (fare yazılımında o tuşa bir klavye tuşu ata)

## 12.9
- Yeni: kısayol tuşları. Ayarlar > Klavye ve fare tepkileri altında "Kısayol ekle" ile bir tuş ya da aynı anda basılacak birkaç tuş (ör. Ctrl + Shift + M) atanıp mod ya da renk değiştirilebiliyor. Klavye tuşları ve fare düğmeleri (sağ, orta, yan geri / ileri) seçilebilir; program arka plandayken de çalışır. Renk değiştir, tepki renkleri arasında sırayla geçer

## 12.8
- Önizleme tuvali Yerleşim'le aynı görünüyor: ızgaralı arka plan ve dolu cihaz kutuları
- Kutularda LED noktaları kutunun çizgisine ve üstteki başlığa taşmıyor (kenardaki LED'ler çizimde içeri alınıyor)
- LED yerleşimi penceresinde arka plan ızgarası eşit: kare hücreler, kenarlarda yarım hücre yok, belirgin çizgiler merkezden sayılıyor
- Renk seçici: fare karenin dışına çıkınca seçim kenarda kalıyor; HEX kutusu yalnızca elle değiştirilince uygulanıyor, gri / siyahta ton kaybolmuyor (seçim artık "saçmalamıyor")
- Eski dagitim klasörü (v11.11 zip'i) kaldırıldı; sürümler GitHub Releases'ta

## 12.7
- Kaldırma sonrası dosyalar kalıyordu: program klasörü kaldırma penceresi kapanana kadar kullanımda olduğu için silinemiyordu; artık pencere kapanınca 60 sn boyunca tekrar deneniyor. Program GitHub'dan indirilen klasörden (rgb-studio-main gibi) çalışıyorsa o klasörün tamamı siliniyor

## 12.6
- Kilit tuşları: Caps / Num / Scroll Lock açıkken seçtiğin renk artık sürekli yanıyor (program arka plandayken Windows tuş durumunu eski veriyordu; renk yalnızca basış anında görünüyordu). Durum artık tuş basışlarından izleniyor, program öndeyken Windows'tan düzeltiliyor
- Yeni: kilit tuşu açılıp kapanınca o tuş kısa bir an yanıp sönüyor. Ayarlar > Kilit tuşları'nda açılıp kapatılabilir, rengi seçilebilir

## 12.5
- Önizleme ve Yerleşim aynı grupları ve şemaları kullanıyor: birinde kurduğun grup öbüründe de görünür, şema yerleşimi ve modları birlikte kaydeder / yükler. İstersen Ayarlar > "Önizleme ve Yerleşim grup / şemalarını ayır" ile ayrı tutabilirsin
- Kilit tuşları: aynı adlı bütün LED'ler yanıyor (tuşun LED'i ve ayrı gösterge LED'i), Ayarlar'da hangi LED'in kullanıldığı yazıyor, "Klavyede göster" bu LED'leri klavyede sırayla beyaz yakıyor, seçilen renk koyuysa uyarıyor
- Sistem > "Güncellemeleri şimdi denetle": program açıkken yeni sürüme bakar, varsa notlarını gösterip "Güncelle ve yeniden başlat" ile kurar
- Programı kaldırma: Kaldir.bat (ya da Sistem > Programı kaldır) kurulumun tersi sırayla kısayolları, Windows açılışında başlatmayı, RGB Studio.exe'yi, sorarak OpenRGB / PawnIO'yu, Python paketlerini, program klasörünü ve kurulumun yüklediği Python'u kaldırır. Yalnızca kurulumun yüklediklerine dokunur (kurulum_kaydi.json)
- RGB Studio.exe program klasöründe oluşmuyordu: Windows'un derleyicisi PNG'li ikonu okuyamıyordu; artık ayrı bir ikonla derleniyor (olmazsa ikonsuz), hata olursa loga yazılıyor. Kurulum da exe'yi hazırlayıp kısayolu ona bağlıyor
- Kurulumda masaüstü kısayolu hatası: Türkçe karakterli masaüstü yolu ("Masaüstü", OneDrive) bozuluyordu, düzeltildi; konamazsa nedeni yazılıyor

## 12.4
- Cihaz başlığının üzerine gelince program donuyordu (log oluşmuyordu, çünkü çökme değil sonsuz döngüydü): ipucu artık fare hareketiyle gösteriliyor, döngü yok
- Bir mod ekledikten sonra ikinci kez mod eklenemiyor / düzenlenemiyordu: cihaz seçiliyken Modlar listesi ve Yeni mod / Düzenle / Sil / Favori artık seçili cihazların moduyla çalışıyor (eskiden genel modu kullanıyordu, liste donmuş gibi görünüyordu)
- Kilit tuşları (Caps / Num / Scroll Lock): tuş durumu arayüz iş parçacığında okunuyor (her zaman güncel), "Caps_Lock", "CapsLock LED" gibi farklı LED adları da bulunuyor, klavye olarak tanınmayan cihazlarda da aranıyor. Ayarlar'da hangi cihazda kilit LED'i bulunduğu yazıyor; bulunamazsa klavyenin LED adları loglar klasörüne yazılıyor
- Yerleşim panelinin iç kutusu Önizleme'deki gibi panelin altına ve sağına kadar uzanıyor; kaydırma çubuğu yalnızca içerik sığmayınca görünüyor
- Kaydırıcının rayı üstündeki yazının en solundan başlıyor
- GİZLİ FANLAR / GİZLİ CİHAZLAR büyük harfle; panel başlıklarında Türkçe büyük harf (İ)
- Önizleme'de grup yokken Gruplar kutusunda bilgilendirme yazısı

## 12.3
- Önizleme ve Yerleşim tuvalinde her cihazın üstünde küçük bir başlık kartı: seçim kutucuğu, cihaz adı ve (Yerleşim'de) ⚙ LED yerleşimi düğmesi bir arada. Ad kutudan uzunsa … ile kısalır, fare başlığın üstüne gelince tamamı görünür. Başlık pencere boyuna göre ölçeklenir, grup çerçevesi başlığı da içine alır

## 12.2
- Onay kutularında yeni, çizilmiş tik işareti (her boyutta keskin)
- Bütün düğmelerde dış çerçeve (Tümünü seç / Hiçbiri gibi küçük düğmeler dahil); temalarda "Kullanılıyor" ile "Uygula" aynı boyda
- Düğmelere üzerine gelme, tıklama ve açma / kapama animasyonu; süre, açılma, koyulaşma ve çerçeve kalınlığı tema düzenleyiciden ayarlanıyor
- Temalar paylaşılabiliyor: Sistem > Tema > "Paylaş" ile dosyaya kaydet ya da tek satırlık paylaşım kodunu kopyala; "İçe aktar" ile dosyadan ya da koddan ekle
- Kaydırıcı tutamağı dolu kısmın içinde, maks değerin gerisinde kalıyor
- Önizleme ve Yerleşim panelinde sekmeler panelin başlığında, eşit genişlikte; yön, akış ve araç düğmeleri her satırda iki eşit düğme; Modlar altında "Yeni mod" tam genişlikte, Favori / Düzenle / Sil eşit (favori olunca vurgu renginde); panelin içi dış panele tam oturuyor
- Kaydırma çubukları yeni: ince, temanın renklerinde, ortasında farklı renkli kutu yok
- v13 taslağı: Sistem sayfasının başında "Hesap ve destek" ekranı (giriş, hesap oluştur, destek ol, reklamları kaldır, destekçi anahtarı; şimdilik yalnızca görünüm)
- Sistem > Geliştirici: "Reklam alanlarını göster" ile kenar menüde ve sayfanın altında örnek reklam kartları (canlıya çıkmadan test için; destekçi anahtarı girilince gizlenir)
- Önizleme ve Yerleşim sayfalarında panel solda; Yerleşim'de "Seçili cihazlar" artık "Seçim" sekmesinde (Önizleme gibi)
- Sağ tuşu basılı tutup alan seçebilir, sağ tıklayarak seçililer için hızlı menü açabilirsin: Yerleşim'de yön, akış, döndür, grupla; Önizleme'de mod ata, grup bağla / çöz, genel moda döndür
- Önizleme / Yerleşim tuvalinde cihaz adları birbirinin ve LED'lerin üstüne binmiyor (çakışırsa bir satır yukarı çıkıyor, zeminli)
- Mod düzenleyici: aynı anda tek pencere, renk seçiciden dönünce pencere kilitli kalmıyor, kaydedince mod pencere kapandıktan sonra uygulanıyor (mod oluşturduktan sonraki donmalara karşı)

## 12.1
- Ayarlar artık zamanlayıcıyla denetlenmiyor: yalnızca bir şey değiştirdiğinde (tıklama / tuş bırakıldıktan 2 sn sonra, bir kez) ve Windows kapanırken kaydediliyor; içerik aynıysa diske yazılmıyor
- Otomatik güncelleme klasörde .git olsa da çalışıyor (proje klasöründen açılan program da güncelleniyor); yalnızca testlerde kapalı

## 12.0
- Yeni sürüm bulununca sürüm notları gösteriliyor; "Güncelle ve yeniden başlat" ile kuruluyor. Güncellemeden sonraki ilk açılışta yenilikler bir kez gösteriliyor. Yayın notları CHANGELOG.md'den otomatik alınıyor
- Yeni mod: seçtiğin renkler, hız, parlaklık ve yoğunluk moda kaydediliyor ve uygulanıyor (önizlemede cihaz seçiliyken de: cihaza özel modlar artık kendi renk ve ayarlarıyla çalışıyor). Mod penceresinde "Renk ekle" ve "Sıfırla" renklerin altında sabit
- Önizleme ve Yerleşim: Ctrl+A hepsini seçer; boş yerden fareyle alan çizince alana değen bütün kutular seçilir (Ctrl ile seçime eklenir)
- Önizleme sayfası Yerleşim gibi: solda önizleme, sağda sekmeli panel (Modlar, Seçim, Şemalar)
- Hız, parlaklık ve yoğunluk için "⚙ %100 değerleri": %100 hızın kaç ms, %100 parlaklığın gerçekte yüzde kaç, %100 yoğunlukta sönme süresinin kaç ms olacağı seçilebiliyor
- Kaydırıcı tutamağı rayın içinde; bütün düğmelerde 3 px dış çizgi; palet ve tepki renklerinde "Renk ekle" / "Sıfırla" renk kareleriyle aynı yükseklikte
- Kilit tuşları: Caps / Num / Scroll Lock durumu artık doğru okunuyor (motor iş parçacığında güncellenmiyordu), farklı LED adları ve klavye olarak tanınmayan cihazlar da destekleniyor
- Renk sırası testinde kırmızı / yeşil / mavi kutuları kendi renginde, seçili olan ✓ ile belli
- Fan: özel eğriden BIOS'a geçince kutu eski boyuna dönüyor
- Sistem: kullanılan tema "✓ Kullanılıyor" kutusunda; "Bütün ayarları sıfırla" düğmesi; sistem simgesi (sağ tık) menüsüne neler konacağı seçilebiliyor (sonraki mod, favori modlar, parlaklık, sayfa aç, OpenRGB'yi / RGB Studio'yu yeniden başlat)
- Ayarlar artık birkaç saniyede bir ve Windows kapanırken kaydediliyor, dosya güvenli yazılıyor (bilgisayar yeniden başlayınca son değişiklikler kayboluyordu)
- Windows açılışında başlatma Görev Yöneticisi > Başlangıç uygulamaları listesinde "RGB Studio" olarak görünüyor (yine yönetici olarak, onay sormadan)
- Program klasöründe "RGB Studio.exe": çift tıklayınca program açılıyor (Windows'un kendi .NET derleyicisiyle program hazırlıyor; masaüstü kısayolu da buna gidiyor)
- LED yerleşimi penceresinde grafik kâğıdı arka plan; LED'ler çizgilerin kesiştiği yere yapışıyor (Shift ile serbest)
- Sol menü sırası: Önizleme, Yerleşim, Ayarlar, Cihazlar, Fan, Sunucu, Sistem. Menü daraltılınca üstteki bağlantı durumu sıfırlanmıyor
- surumler/ klasöründe en fazla son 3 eski sürüm kalıyor

## 11.12
- Önizleme: cihazları kutucukla seç, grupla; seçiliyken tıklanan mod yalnızca seçililere uygulanır (her cihaza / gruba ayrı mod). Önizleme şemaları: kaydet, uygula, sil. Cihazlar sayfasında gizlenen cihazlar önizlemede görünmez
- Renk paleti: her renk yan yana eşit kareler (sürükle - seç - renk - sil), "Sıfırla" düğmesi paleti tek beyaz renge indirir; tepki renkleri de aynı tasarımda
- Klavye / fare tepki düğmeleri eşit genişlikte
- Cihazlar > Ayarla: "Uygula" artık kaydedip LED sayısını donanıma yazıyor ve testi kapatıp gerçek efekti gösteriyor; renk sırası kırmızı / yeşil / mavi test renkleriyle deneniyor, sıra düğmeleri sabit dizilimde
- Yerleşim: yön düğmeleri sabit sırada (aşağıdan yukarı, yukarıdan aşağı, sağdan sola, soldan sağa, merkezden dışa, dıştan merkeze)
- Otomatik güncelleme: açılışta GitHub Releases'taki yeni sürüm indirilip kuruluyor, program yeniden başlıyor, indirilen dosyalar siliniyor (Sistem sayfasından kapatılabilir). main'e her birleştirmede sürüm numarası otomatik artıp yayınlanıyor
- Kod tek dosyadan `program/studio/` altında 25 modüle bölündü (davranış aynı, `rgb_studio.py` giriş noktası olarak kaldı)
- v14 / v15 testleri motorun sahneyi kurmasını bekliyor (ara sıra kalmıyorlar)
- Kod temizliği: kullanılmayan tkinter / openrgb importları, kullanılmayan `card()` ve `RING_ORDERS`/`RING_FIRST`, sahne.py'deki gereksiz `if True:` kaldırıldı (davranış aynı, 19/19 test geçiyor)
- Kurulum: Python, OpenRGB ve PawnIO sürücüsü yoksa Kurulum.bat winget ile kendisi kuruyor (winget yoksa indirme sayfalarını açıyor); kurulumun gösterdiği sürüm numarası düzeltildi
- Arayüz standardı: bütün düğmeler tek biçimde (iki boyut + menü, renk zeminden otomatik), seçili düğmelerin yazı rengi tutarlı, kaydırıcılar aynı uzunlukta; panel başlıklarının arka planı var (Cihazlar sayfasındaki grup başlıkları dahil)
- Arayüz düzeltmeleri: onay kutusu karesi yazının yüksekliğinde (Cihazlar sayfasında iki satıra hizalı), köşeli kaydırıcı, Cihazlar sayfasındaki gruplar başlıklı panel; temalara iki renk eklendi: sil / vazgeç / gizle düğmeleri kızıl, kaydet / onayla / uygula düğmeleri yeşil (eski kullanıcı temaları eksik renkleri Mor temadan alır)

## 11.11
- Fan kutularında da LED yerleşimi (⚙), fan çerçeveleri editörde görünür
- İç + dış halka için "Sıralı" / "Ardışık" LED sırası ve "ilk halka" seçimi

## 11.10
- Grup çökmesine karşı: sekmeler gizlenip gösterilmiyor (tkraise), "Grupla" ad sormadan oluşturur
- Çökme / donma kaydı: `loglar/cokme_*.log` (faulthandler), donma bekçisi, iş parçacığı hataları

## 11.9
- Elle yerleştirilen LED'lerde merkez = kutunun ortası, her LED'e ayrı sıra
- Kapanmış pencerelere geciken çağrılar korumaya alındı

## 11.8
- `auto_wrap` bağlantı sızıntısı (v11.7'de grup oluşturunca binlerce hata / donma) düzeltildi
- Aynı hata art arda gelirse kayıt şişmez (30 sn'de bir özet)

## 11.7
- Yerleşim: Ctrl / seçim kutucuğu ile çoklu seçim, birlikte taşıma
- Seçili cihazlara ayrı başlangıç ve yön, gruplar (Gruplar sekmesi, şemalara kayıt)
- LED yerleşimi penceresi (⚙): noktaları sürükleme, LED'i cihazda gösterme, fare / halka şablonu

## 11.6
- Düzenli aralıklar (8 px, eşit satır yüksekliği), kilit tuşları karo, tepki renklerinde sürükle-bırak

## 11.5
- `loglar/` klasörü, kurulum (`Kurulum.bat`, `kurulum.py`), RGB Studio.exe, kurulum rehberi, paylaşım zip'i

## 11.4
- Arayüzün açılmadan donması (v11.2/11.3 boşta-iş sonsuz döngüsü) düzeltildi

## 11.3
- Takılı kalan eski kopyayı kapatıp açılma, işlemin her çıkışta tamamen kapanması

## 11.2
- v11.1 açılış çökmesi (iç içe yerleşim, RecursionError) düzeltildi

## 11.1
- LED noktaları kutudan taşmıyor, tek LED'li fan ortada, fan karesi merkezli yön
- Renk seçici sabit HEX alanı ve oranlı büyüme, gizli cihazlar paneli
- Işık önceliği ve çakışan programlar (RGB Fusion, SteelSeries GG…) listesi / kapatma

## 11.0
- Temalar (Aydınlık / Karanlık / Mor + kendi temaların), daraltılabilir menü, beyaz tutamaklı kaydırıcılar
- Mod düzenleyici (kendi palet / hız / parlaklık / yoğunluk), palette sürükle-bırak
- Şarkı modlarının bas / tiz sürümleri, duyarlılık ve hassasiyet
- Klavye / fare tepkileri: sadece tuş, tüm fare; cihaz gizleme; fan halkası Uygula
- Yerleşim: sürüklenebilir merkez, döndürme etiketleri, fan kareleri; fan özel RPM eğrisi

## 10.0 ve öncesi
- v10: müzik modları genişledi, kendi modlar, favoriler, koyu renk seçici, yoğunluk, kilit tuşları,
  fan halkaları, sanal LED sayıları, disk sıcaklıkları, OpenRGB bekçisi ve Sunucu sayfası
- v9: hız optimizasyonu (cihaz başına şerit), fan sayfası ve GPU, yerleşim/yön, ikon, sayfalar
- v8 ve öncesi: 82 efekt, çoklu cihaz, mor arayüz, şarkı modu, fan kontrolü, otomatik OpenRGB
