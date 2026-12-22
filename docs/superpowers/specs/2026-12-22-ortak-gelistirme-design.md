# RGB Studio ve Finans Studio ortak geliştirme: tasarım

Tarih: 2026-12-22 · Durum: İbrahim onayladı. Onaydan sonra düzeltilen yerler **(düzeltme)** diye işaretli

İki projeyi birden kapsar; tek kopyası buradadır. **(öneri)** işaretli kararlar Claude'undur, İbrahim ayrıca söylemedi.

## Amaç
İki program aynı elden çıkmış gibi dursun. Kullanıcı aradığını iki programda da aynı yerde bulsun, sayfalar sade olsun.
Arayüz düzeltmelerinde "bu diğerlerinden farklıymış" denecek parça çıkmasın.

**Hedef değil:** iki programı birleştirmek, yeni kitaplık eklemek, renkleri / temaları değiştirmek.
**Olursa başarısız sayılır:** veri kaybı, kayıtlı ayarın silinmesi, programın gözle görülür yavaşlaması.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **İki depoda birebir aynı `ortak.css` + `ortak.js` (seçilen)** | Fark testte yakalanır; ilk geçiş daha çok iş ister |
| Yalnızca yazılı tasarım kuralları | Hızlı, ama zamanla yine ayrışır |
| Ayrı üçüncü depo / paket | Güncelleme ve kurulum yolları karmaşıklaşır; iki program için fazla |

## Adımlar (her biri ayrı güncelleme, her depoda ayrı PR)
1. Ortak görünüm dosyası. Planı: `../plans/2026-12-22-ortak-gelistirme-1.md`
2. Menü, sayfa adları, Tema ve kısayol. Planı: `../plans/2026-12-22-ortak-gelistirme-2.md`
3. Finans Studio içerik düzeni. Planı Finans deposunda: `docs/plans/2026-12-22-ortak-gelistirme-3.md`
4. Kapanan paneller ve "?". Planı: `../plans/2026-12-22-ortak-gelistirme-4.md`
5. Ek fikirler: ayar arama, geri al, yol gösteren boş sayfalar

**Başlama koşulu (düzeltme):** iki depodaki `claude/arayuz-onerileri` dalı (İbrahim'in ayrı oturumda onayladığı 15 arayüz önerisi) önce birleşir. Aynı dosyaları değiştiriyor; sonraki adımlar da onun getirdiği hâle göre planlanır.

## 1. Ortak görünüm dosyası
**Bugün:** iki `stil.css`'te 137 kural birebir aynı, 34 kural aynı adla farklı.

- `ortak.css`: tema değişkenleri, menü, kart, başlık, düğme, giriş, kaydırıcı, pencere, Tema sayfası, animasyonlar. `stil.css`'ten önce yüklenir.
- `stil.css`: yalnızca o programa özgü parçalar (RGB: sahne; Finans: tablo, takvim, grafik).
- `ortak.js`: bu adımda yoktur, 4. adımda gelir.
- Yer: RGB `program/dosyalar/arayuz/`, Finans `app/arayuz/`. İkisi de güncellemeyle kendiliğinden dağıtılır.
- **(düzeltme)** Telefon sayfası da `stil.css`'i yükler, bu yüzden `ortak.css`'i de yükler; kendine özgü görünümü `telefon.css`'te kalır. Duvar kağıdı editörünün ayrı bir `stil.css`'i vardır, ona dokunulmaz.

**Farklı 34 kural (düzeltme):** başlıklar ve "Sil" düğmesi, onaylanan 15 önerideki yeni hâlini alır: zeminsiz sade başlık, çerçeveli "Sil"; dolu kırmızı yalnızca silme onayında. "Kaydet" Finans'taki okunur hâlini alır. Kalanlarda ekranda geçerli olan RGB değeri esas alınır; tek tek kararlar plandadır. Programın yerleşimine bağlı kurallar (`#menu`, `#sayfa` gibi) kendi `stil.css`'inde kalır.

**Tasarım kuralları** (`ortak.css`'in başına yazılır):
- Bir satırdaki düğmeler aynı yükseklik ve genişliktedir; dar ekranda satırında tek kalan düğme satırı doldurur.
- Satırda en çok bir ana düğme olur. Silen ve kaldıran düğme kırmızı çerçeveli, silme onayındaki dolu kırmızı, kaydeden yeşildir.
- Her panelin başlığı vardır. Alt bölüm başlığı `baslik-alt`'tır.
- Özelliği anlatan yazı "?" altındadır; hata, durum ve alan etiketi hep görünür.
- Renk ve köşe her zaman tema değişkeninden gelir.

**Testler:**
- Her depoda: `stil.css`, `ortak.css`'teki bir seçiciyi yeniden tanımlayamaz. İzinli istisnalar testte adıyla yazılır.
- Yan klasörde öteki proje varsa ortak dosyalar byte byte aynı mı bakılır; yoksa test atlanır. **GitHub'da öteki depo olmadığı için bu denetim yalnızca İbrahim'in bilgisayarında çalışır.** Satır sonu farkı sayılmaz.

**Değişmesi gereken yerler:** iki `index.html`; RGB telefon sayfası ve `studio/telefon.py` (dosya izin listesi); RGB `testler/arayuz_test.py` (tema seçeneklerini `stil.css`'te arıyor); Finans `tools/web_prototip.py` (dosya listesi); iki `CLAUDE.md`.

## 2. Menü, sayfa adları, Tema ve kısayol
**RGB Studio, PC menüsü:** Modlar, Işıklar, Ses, Fanlar, Cihazlar, Tuşlar, Sunucu, Duvar kağıdı, Görev çubuğu, Tema, Sistem.
- Telefonun menüsü değişmez: Fare, Ekran, Modlar, Işıklar, PC. PC sekmesinde Ses, Fanlar'dan önce gelir. Fare ve Ekran'ın bilgisayarda karşılığı yoktur.
- Program yine Işıklar'da açılır. Bugün açılış sayfası menünün ilk sayfasıdır; bu bağ koparılır (`Kopru.durum` > `sayfa`).
- Her sayfanın üstünde menüdeki adı büyük başlık olarak yazar. Işıklar'da sahnenin yüksekliği başlık kadar kısalır, sayfa kaymaz. Duvar kağıdı editöründe başlık yoktur, alanın tamamını kullanır (öneri).

**Finans Studio menüsü:** Bu Ay, Kayıtlar, Kişiler, Borçlar, Plan, Varlıklar, Analiz, Tema, Sistem.
- "Ayarlar" adı "Sistem" olur; içindeki tek sayfa kaldığı için sekmeler kalkar. İç kimlik `ayarlar` kalır.
- Uygulama içindeki "Ayarlar'dan ..." yazıları ve README güncellenir. Windows'un kendi "Ayarlar"ından söz edenler kalır.
- `tools/kilavuz.py` içindeki adlar güncellenir, PDF yeniden üretilmez.
- Kaydedilmemiş tema uyarısı ay değişse ya da mail çekilse de bugünkü gibi çalışır.

**Kısayol:** Finans Studio > Sistem'e "Masaüstüne kısayol oluştur" düğmesi gelir. Kurulumdaki kısayol koduyla aynı hedefi ve simgeyi kullanır; varsa üstüne yazar. Başarı ve hata kullanıcıya söylenir. RGB'deki düğme aynı adla yerinde kalır.

## 3. Finans Studio içerik düzeni
| Panel | Bugün | Yeni yeri / adı |
|---|---|---|
| Taksitlerde tarih ve tutarlar | Plan > Takvim | Borçlar > Genel |
| Kart ekstreleri geçmişi | Borçlar > Genel | Borçlar > Kredi kartları |
| Excel (ay aktarma, otomatik aktarma) | Üst çubuk ve Ayarlar | Analiz > Rapor |
| Kesintiler ve rapor (sekme) | Analiz | Adı "Rapor": Rapor, Excel, Vergi ve kesintiler |
| Başlıksız ana listeler | Borçlar, Krediler, Kişiler, Kayıtlar | "Taksitler ve krediler", "Krediler", "Kişiler", "Kayıtlar" |

- Üst çubuktaki "Excel'e aktar" kalkar, böylece tek yer kalır (öneri).
- Hesaplar değişmez, yalnızca paneller taşınır. Taşınan panelin verisi yeni sayfasının sorgusuna geçer; eski sayfa onu artık hesaplamaz.
- Başlık alan dört listenin hatırlanan yüksekliği korunur: panelin kayıt adı `liste` kalır.

## 4. Kapanan paneller ve "?"
- Panel başlığına tıklayınca (ya da klavyeyle Enter / boşluk) içi kapanır, yalnızca başlığı kalır. Başlıkta küçük bir ok durumu gösterir.
- Başlığın içindeki "?" ve "Yenile" gibi düğmeler paneli kapatmaz.
- Durum sayfa + panel adıyla programın kendi ayarında saklanır; yeniden açılınca aynı kalır. Tarayıcı deposu kullanılmaz: Finans Studio özel modda çalışır, orada saklanan kaybolur. RGB'de ayarın adı `katli_paneller` olur (`kapali` zaten kapatılan özellikler için kullanılıyor).
- İlk açılışta bütün paneller açıktır; hiçbir şey kendiliğinden gizlenmez.
- **Kapanmayanlar:** Finans'taki "Dikkat" ve "Başlayalım", özet kutuları, Tema sayfası, RGB'de Işıklar ve başlıksız paneller. Uyarı gözden kaçmasın, çalışma alanı bozulmasın.
- Yan yana iki panelden biri kapanınca öteki boyunu korur. Finans'ta elle uzatılmış panel açılınca eski yüksekliğine döner.
- "?" kodu RGB'den `ortak.js`'e taşınır. Finans'ta Sistem > "Görünüm: açıklamalar" ile Yazı / Soru işareti / Gizli seçilir, varsayılan Soru işareti (RGB ile aynı).
- Finans'taki açıklamalar tek tek ayrılır: **rakam, hata ya da durum söyleyen yazı hep görünür**, yalnızca özelliği anlatan yazı "?" altına girer. "Tahminidir" ve "Hiçbir şey kaydedilmez" gibi sınır bildirenler de görünür kalır.

## 5. Ek fikirler
**Ayar arama (iki program):** menünün üstünde "Ara" kutusu, `Ctrl+K` ile açılır.
- Sayfa ve panel adlarında, birkaç eş anlamlı kelimede arar ("kısayol", "ikon", "yedek"). Büyük / küçük harf ve Türkçe karakter farkı önemsizdir.
- Seçince sayfaya gider, panel kapalıysa açar ve kısaca vurgular. Kapatılmış özelliğin sayfası çıkmaz.
- Kayıtları (işlem, kişi) aramaz; onun yeri Kayıtlar sayfasıdır.
- Liste elle yazılır; test, listedeki her panelin kodda gerçekten bulunduğuna bakar.

**Geri al (öneri: önce yalnızca Finans Studio):** silmeden sonra 8 saniye "Silindi · Geri al" bildirimi çıkar.
- Silmeden hemen önce veritabanının bellekte bir kopyası alınır; geri alınca o kopya yüklenir. Böylece bölmeler, "silinenler" kaydı ve mail işaretleri de eski hâline döner.
- Arada başka bir kayıt yazılırsa (mail çekme, yeni işlem) kopya atılır ve düğme kalkar: geri alma yeni veriyi asla silmez.
- Görünüm ayarları da (panel boyu, kapalı panel) aynı veritabanındadır: 8 saniye içinde biri değişirse düğme yine kalkar. Basit ve güvenli olan bu, ayrıca ayıklanmaz.
- "Emin misin?" sorusu kalır. Program kapanınca geri alma hakkı biter.
- RGB'de silinenler (şema, grup, kısayol) küçük ve soruları var; gerekirse sonra eklenir.

**Yol gösteren boş sayfalar:** boş listede ne yapılacağını söyleyen kısa yazı ve ilk adımın düğmesi durur (ör. "Henüz kart yok" + "+ Kart"). Aynı düğme panelde zaten görünüyorsa ikincisi konmaz.

## Kod ve performans denetimi (her adımda)
- Adımdan önce ve sonra aynı bilgisayarda, beşer ölçümün ortancası: açılış süresi, en ağır sayfanın çizilme süresi (RGB: Sistem, Finans: Bu Ay), boştaki bellek.
- Bir değer %10'dan çok kötüleşirse birleştirmeden önce nedeni bulunur ve İbrahim'e söylenir.
- Ölü kural ve tekrar eden kod o adımda silinir; `stil.css` + `ortak.css` toplamı bugünkünden uzun olmaz (1. adım).
- PR'da kısa bir önce / sonra tablosu bulunur.

## Deneme
- İki deponun bütün testleri geçer. RGB'de menü sırasını (`arayuz_test.py`), Finans'ta menü adlarını (`test_tek_tanim.py`) denetleyen testler yeni sıraya göre güncellenir.
- Yeni test: açılış sayfası Işıklar; kapalı panelin saklanması; geri almanın bölünmüş ve mailden gelmiş işlemi tam döndürmesi; arada yazma olunca geri almanın reddedilmesi.
- 1. adımda her sayfanın önce / sonra ekran görüntüsü karşılaştırılır; pencere dar ve geniş denenir. Finans örnek veriyle denenir, gerçek veriye dokunulmaz.
- RGB'nin gerçek pencerede denenmesi için çalışan programın kapanması gerekir; önce İbrahim'e sorulur.

## Uygulayana bırakılan
Ok simgesi, animasyon süresi, arama kutusunun görünümü, eş anlamlı kelimeler, dosya içi düzen.

## Kapsam dışı
Telefon arayüzünün düzeltilmesi, logo, kurulum / kaldırma. Bunlar ayrı işlerdir.
