# RGB Studio: telefon kumandası, tuş ızgarası, Android uygulaması

> Bütününü okuma. Konular: `grep -n '^## ' docs/telefon.md`. Tek konu: `awk '/^#/{p=/başlıktan bir söz/}p' docs/telefon.md`.

## Telefon kumandası (13.15)
- `studio/telefon.py` + `arayuz/telefon/` (`index.html`, `telefon.js`, `telefon.css`, `halka.js`; `kopru.js` yüklemez, `ortak.css`, `stil.css`, `cizim.css`, `hareket.css` / `.js` ve `gorunum.js` ortaktır; elle denenir).
- Animasyonlar (`docs/arayuz.md`): sayfa, PC sekmesi ve tuş ızgarası değişince bütün ekran geçer (`sayfaGecis(EKRAN, ad, değiştir)`), alt menü yerinde durur. Bilgisayarda "PC + mobil" kapatılırsa telefonunkiler ayrıdır.
- Tema `GET /` yanıtında sayfaya yazılır (`/*GORUNUM*/`), sonra yoklamayla (`durum`) güncellenir.

## Yoklama (tek istek)
- Her turda tek istek: `telefon.js` `yokla` → `Kopru.tel_yokla(imzalar, elde)`. Parçalar bilgisayarda sabit liste (`KopruTelefon._PARCALAR`, hepsi `IZINLI`de), telefonda `PARCALAR` (`gerek` / `yaz` / `iste`; ızgaranınkileri `deste.js` ekler). Yeni parça ikisine de yazılır.
- Parça yanıtı: `[imza, veri]`, `null` (değişmedi: telefon `eldeki` kopyayı yeniden yazar), `{hata}` (kendi izin denetiminden) ya da `{gec}` (`GEC_SN` içinde yetişmedi: telefon onu `AYRI_TUR` tur boyunca ayrı ister).
- Isı uyarısı (`#isi-uyari`) `durum.isi_uyari`dan gelir; o anki derece yazılmaz, yoksa `durum` her turda yeniden giderdi. Kararmış ızgarada yoklama seyrek olduğu için 10 sn gecikebilir.
- Turun sonunda bir kez `yoklamaBitti`. `telefon.js` ızgaranın işlevlerini doğrudan çağırır; açılış bu yüzden `DOMContentLoaded`'dadır.
- `durum`, `isiklar`, `ses_durum`… tek başına da `IZINLI`de kalır: eski sayfası açık telefon ve dokunuştan sonraki okumalar kullanır.

## Evdeki HTTP bağlantısı
- Evde HTTP bağlantısı açık kalır (14.61, `_Istek.setup`; tünel kapısında kalmaz): gövdesi okunmadan verilen yanıt bağlantıyı kapatmalı (`_yanit` 400 ve üstünde kapatır), yoksa artan gövde sonraki istek sanılır.

## Android uygulaması (13.21)
- `android/` (tek Activity'li WebView kabuğu, Gradle yok: `derle.sh`; `MainActivity.java` pencere, izinler ve köprü; `Bul.java` arama, tünel notu ve davetle eşleşme; `Istek.java` HTTP istekleri; `Denetim.java` adres, davet ve not imzası denetimi; `Nv21.java` kamera karesinin çevrimi; `window.Kabuk`: `oku` / `yaz` / `bul` (son IP ile ağ aynı anda, sonra tünel) / `uyandir` / `evde(ip)` (telefon bilgisayarla aynı ağda mı) / `git` / `davet` / `davetYanit` / `basaDon` / `surum` / `guncelle` (2.7, `Guncelleme.java`: bilgisayardaki APK'yı indirir, Android'in kurulum onayını açar; soran `telefon.js` `surumDenetle`)).

- Açılış ve kapanış animasyonu (3.00): `telefon.js` temanınkini `Kabuk.yaz("anim")` ile saklar; açılış ekranı `acilisOynat`, geri tuşu `MainActivity.onBackPressed` → `kapanisOynat`. Süreyi uygulama sayar (`Denetim.kapanisMs`), ikinci basış beklemez, geri dönülünce açılış yarı sürede oynar.
- Sürüm adı numaradan türetilir (`surumDenetle`): 23 → 2.20, 24 → 3.00, 25 → 3.01.

## Bağlanma ekranı (2.12)
- ışıklı fan halkası `arayuz/telefon/halka.js` (`halkaKur(kap, yer)` → `yaz(durum, hane)`); açılış ekranı (`assets/index.html` `goster`) ve kod ekranı (`telefon.js` `kodYaz`) ortak kullanır, `derle.sh` APK'ya kopyalar (`hareket.js`, `hareket.css` ve `ikon.png` ile): değişince APK da yeniden derlenir.
- Bilgisayar bulunamadıkça arama seyrekleşir (`bulundu`: ilk 1 dk 1 sn, sonraki 5 dk 5 sn, sonra 15 sn) ve halka yavaşlar (`yavasla`, yalnızca açılış ekranında); dokunmak ya da ekrana dönmek (`uyan`) sıfırlar.

## Android uygulamasını derleme ve yayınlama
- Push etmeden burada denemek için: `bash android/derle.sh <çıktı.apk>` (~7 sn, deneme anahtarıyla; Java ve SDK `~/android-araclari`'nda).
- Android'e bağlı olmayan işlevleri `android/test/DenetimTest.java` dener: `derle.sh` onu her derlemeden önce çalıştırır (GitHub'da da), tutmazsa APK çıkmaz.
- `.github/workflows/kumanda.yml` derler ve imzalar (Secrets `KUMANDA_KEYSTORE`, `KUMANDA_KEYSTORE_PASS`; asıl anahtar `android/imza.*`, git'te yok); çıkan APK elle `arayuz/telefon/rgb-studio.apk` yapılır.
- Uygulama değişince `versionCode` ile `telefon.js` `KABUK_SURUM` birlikte artar.

## Ev dışından ilk eşleşme (2.15)
- `kod_uret(uzak=True)` → tünel adresli QR → tarayıcı (`telefon.js` `davetEkrani`) → `rgbstudio://<tünel>/<kod>` → `MainActivity.davetAl` (`Denetim.davet`) → açılış ekranı onay sorar → `davetEsles` → `eslesti`.
- Bu bağlantıyı herkes yazabilir: onaysız bağlanma.
- `pcler` (öteki bilgisayarların anahtarları) yalnızca açılış ekranına açıktır (`basEk`).

## Birden fazla bilgisayar (2.5)
- son bağlanılanın kaydı (`pc`, `anahtar`, `uzak`, `son_kip`) doğrudan durur (Karo ve `uzakSor` onu okur), ötekiler `pcler`'de ada göre; değiş tokuş `assets/index.html` `gecis`.
- Bilgisayara ait yeni kayıt oradaki `KAYIT`'a eklenir.
- "Bilgisayar değiştir" `sec` bayrağıyla açılış ekranına döner.

## Tuş ızgarası (2.6, 14.54)
- telefon yatayken üç dosya; düz `<script>`, ortak ad alanı, `telefon.js`'ten sonra şu sırayla yüklenir (sırayı `telefon_test` denetler):
  - `deste-widget.js`: `WIDGETLAR`, çalan parça, sözler, liste widget'ları. Önce yüklenir: `deste.js` yüklenirken `calanOku` ve `calanGeldi`yi okur.
  - `deste.js`: `ISLER` (iş → ad, hedefler, yanma, yaptığı komut), `KAYANLAR`, yerleşim, çizim, sürükleme, kayıt, açılış, kararma.
  - `deste-form.js`: tuş formu, ızgara ayarları, sayfalar ve şemalar.
- Dosyanın en üst düzeyinde (işlev içinde değil) yalnızca daha önce yüklenen dosyanın adları okunabilir, yoksa ızgara hiç açılmaz.
- `simdi` olan işte yanan tuşa yeniden basınca `desteGeri` önceki seçime döner (telefonda `deste-onceki`; şemada `Kopru.sema_degistir`, ışık efekti ve parlaklıkta `Kopru.isik_tusu`), `tekrar(d)` basılı tutunca yineler (`telefon.js` `tekrarla`), `tut(tuş)` basılı tutunca bir kez yapılır (uygulama / site: sorup kapatır, `Ekranda.kapat`).
- Yatay oluş `screen.orientation`'dan okunur, görünür alandan değil: dikeyde klavye açılınca o yanılır.

## Yer hesabı (`deste.js`, eşi `deste.py` `temizle`)
- kaydırıcı 1 x 2, widget `en` x `boy` yer kaplar (`olcu`); listede sol üstteki yerdedir, ötekiler null.
- `yerler`, `sahipler`, `desteKoy`, `desteYerlestir` (yolundakileri kenara geçirir), `desteTasi`, `desteDiz` (bir sayfanın boyu değişince); `arayuz_test` node ile dener.
- Her sayfanın boyu ayrıdır (14.64, `deste.boylar`, yoksa `deste.boy`): sayfa sınırı `sayfalar(d)` / `sayfasi(i, d)`'den okunur, sütun x satırla bölünmez.
- Üst sınır yer değil 15 sayfadır (`DESTE_SAYFA` = `EN_COK_SAYFA`).
- Bilgisayarın sürümü değişince açık sayfa kendini yeniler (`telefon.js` `sayfaTazele`).

## Telefon başına ızgara
- ortak düzen ayar `deste`, senkronu kapalı telefonunki `phone_tokens` kaydındaki `deste`.
- Köprü isteği hangi telefonun yolladığını `Telefon.arayan.ad`'dan bilir (`_deste_al` / `_deste_yaz`); kutucuk `telefon_izgara`.
- Düzenin `imza`sı `durum`da da gider: telefon değişeni `desteYenile` ile alır, eski imzayla kaydedemez.

## Sayfa temizleme ve şemalar (14.68, düzenlerken "Sayfalar" düğmesi)
- `desteSayfaKoy(d, no, {boy, tuslar})` bir sayfanın yerine başkasını koyar (boş liste temizler); şemalar ayar `deste_semalar`, köprüde `deste_semalar` / `deste_sema_kaydet` / `deste_sema_sil`.

## Programa göre sayfa
- ayar `deste.programlar` (sayfa sırasıyla exe adları); `durum(True)["ondeki"]` yalnızca bağlı sayfa varken dolu, telefonda `desteProgram` / `desteGecisi`; seçilebilenler `tel_programlar`.

## Tuş formu ve ızgara ayarları (`deste-form.js`)
- Tuş formu (`tusFormu`) dört sekmedir (İş: Butonlar / Kaydırıcılar / Widgetlar, Seçim, Hedef, Görünüm; `sekmeAc`), hepsi üstteki tek satırda: küçük telefonda kaydırmadan iş görülsün.
- Her sekme ayrı işlevdir (`isSekmesi`, `secimSekmesi`, `hedefSekmesi`, `gorunumSekmesi`); ortak durum tek nesne `f`, onu `tusFormu` kurar. Bir sekme ötekini `f` üstünden çizdirir (`f.isCiz`, `f.secimCiz`, `f.nereyeCiz`, `f.simgeCiz`).
- Izgara ayarları (`deste-ayar`: Bu sayfa, Kullanım, Ekran, Saat) aynı formu kullanır: `formSekmeleri`, `formAc`, `formKapat`; sığdığını `arayuz_olc.py telefon` ölçer (`/telefon?kabuk`: Android uygulamasındaymış gibi).

## Eski WebView (İbrahim'in tableti): `dvh`, `color-mix`
- İbrahim'in tabletinin WebView'ı eski: `dvh` ve `color-mix` içinde `var()` ile yazılınca önceki satıra düşmez, kural boşa çıkar.
- Boy için `--tam-boy`, renk için `telefon.css` sonundaki `@supports not` bloğu.

## Dokunmatikte `:hover` ve kayan alanlar
- Dokunmatikte `:hover` bırakınca takılı kalır ve `basildi` sınıfı animasyonsuz temada silinmez: tuşu oynatan kural `telefon.css` başındaki dokunmatik bloğunda kapatılır.
- Sayfanın içinde kayan alana `overscroll-behavior: contain` verme: sayfa onun üstünden çevrilemez.

## PC sayfasının sekmeleri
- PC sayfası sekmelidir (14.68, `telefon.js` `pcSekme`): `index.html`'de `data-grup` içindeki kartlar; görünür kartı kalmayan sekme gizlenir, `ekranda(id)` bölüm şu an görünüyor mu.

## Yeni widget
- `deste.py` `WIDGET` (en az sütun) + `deste-widget.js` `WIDGETLAR` (`kur` → düğümler ve `yenile`) + `telefon.css` `.w-…`; verisi `desteGorunen(ad)` ile yalnızca sayfası ekrandayken sık okunur.
- Listeler (`wListe`) alanı `wYay` ile doldurur; müzikte `kapak` / `soz` seçimi, sözler `wSozler` (14.64); seçmeli görünümler `tema` / `sarki_renk` / `video`: `muzikHali`, `son_kapak`: `sonParca` (widget parçayı `calan`'dan değil `parcasi(t)`'den okur), `telefon.css` `.w-muzik…`.
- `hava` (şehir tuşta, `sehir`): `gercek-hava.js`, veri `Kopru.hava` üstünden; telefon siteye kendisi sormaz (tarayıcı `Origin`de tünel adresini yollardı).
- `yuk` verisi `fan` yanıtındadır (`FAN.loads`, fan süreci okur).
- Kararınca saat: `karanlikSaat` (yeri `saatYeri`), ayar `deste.karanlik_saat` ve `deste.py` `SAAT` (hareket, yer, boy, ışık).

## Hedefler (ışık, fan, ses tuşları)
- Hedefler: ışık tuşu ve kaydırıcısı `hedef` listesi taşır (`[]` bütün cihazlar, `sec`, `z:` cihaz, `g:` grup, `s:` şema; bilgisayarda `Kopru._isik_hedef`, telefonda `telefon.js` `isikYerler` / `isikOyle`), fan kaydırıcısında fan adları, ekran parlaklığında monitör anahtarları (`monitor.py`), seste uygulama anahtarları.
- Cihazların çoğu kendi modundadır: genel parlaklık / mod onları değiştirmez, telefon hep hedefli yolu kullanır (`isiklar()["hal"]`, `App.zone_bright`).
- Widget'ta `goster`: seçilen değerler, sırasıyla.

## Boş son sayfa ve sonsuz geçiş
- Son sayfanın arkasında hep bir boş sayfa durur.
- Sonsuz geçişte (`deste.dongu`) iki uçta kopya sayfa (`inert`) vardır: gerçek sayfa sırası `desteSayfa()` / `sayfaSayisi`'ndan okunur, `#deste-sayfalar`ın çocuklarından değil (`ekSayfa`, `desteSar`; asıl sayfaya ancak kaydırma bitince, `scrollend`, atlanır).

## Uyut / kapat tuşu
- `telefon.js` `bilgisayar(is, sor, dk)` (sor: ayar `deste.onay`; `dk`: `Kopru.zamanla`; kuruluysa iptal eder).

## Kaydırıcı (`kaydirici`)
- Kaydırıcı (14.59, iş `kaydirici`, `KAYANLAR` / `kayan(d, hedef)`: oku, yolla, bas): listede üstteki yerinde durur, altındaki null.
- Ayar `deste.yan`: null ızgarada, iki öğeli liste sağdaki sabit şerit.
- Dikey sürüklenir (`touch-action: pan-x`), yatay hareket sayfa değiştirir.

## Tam ekran, kararma, ek ekran (`Kabuk.ekran`)
- `Kabuk.ekran(tam, acik, kisik)`: tam ekran, açık kalan ekran, kararma; sayfa yüklenirken hepsi kapanır.
- Ek ekran telefonu yan çevirir: açıkken (`ekEkranAcik`, 14.67) `desteYon` ızgarayı açmaz.
- Izgaranın alt satırındaki `deste-ek-ekran` / `deste-kamera` düğmeleri aynı kartların işini yapar; kart gizliyse onlar da gizlidir.
- Bilgisayarda düzenin denetimi `deste.py`.

## Telefon kamerası (`Kabuk.kamera`)
- `Kabuk.kamera("on" / "arka" / "")` (2.8, `Kamera.java`): telefonun kamerasını bilgisayara yollar, durum sayfadaki `kameraDurum(yon, yazi)`'ye gelir; uygulama arkaya geçince ya da sayfa yenilenince durur. Yayın başlarken telefon dikse 960 x 540, değilse 1280 x 720; sonradan dönünce boy değişmez.
- Yayınlar (kamera, ek ekran) sürerken `MainActivity.wifiTut` Wi-Fi güç tasarrufunu kapatır (2.13).

## Pano ve dosya (`aktarim.py`)
- İzin `phone_files` (kapalı gelir); her yolda `KopruTelefon._aktarim_izni`. Aktarım sürerken izin her parçada yeniden sorulur.
- Telefondan dosya: `POST /dosya`, gövde dosyanın kendisi, ad `X-Dosya-Adi`nda. `telefon._Istek._dosya_al` `_govde`'yi kullanmaz (o 64 KB'ta keser). Dosya `.parca` olarak yazılır, sonunda `os.rename` ile adını alır: Windows'ta var olanın üstüne yazmaz.
- Telefona dosya: yalnızca bilgisayardaki sayfadan verilenler (`telefon_dosya_ver`, `IZINLI`'de yok). `tel_indir` süreli `/indir/<bilet>` adresi verir: tarayıcı anahtar başlığı yollayamaz, uygulama da indirmeyi tarayıcıya devrettiği için aynı adres iki kez istenir (tek kullanımlık yapma).
- Pano yoklamada okunmaz, yalnızca `tel_pano_al` okur. Telefonda `navigator.clipboard` evdeki http sayfasında yoktur: `execCommand("copy")`.
- Dosya seçici uygulamada `MainActivity.onShowFileChooser` (2.20); daha eskisinde "Dosya yolla" kapalıdır.
- Pano testi ayrı pencere istasyonunda çalışır: kullanıcının panosuna dokunma.

## Bildirim paneli düğmeleri ve ses tuşları (`Karo.java`)
- `Karo.java` (2.4): bildirim paneli düğmeleri (ışıklar, son açılan mod); ses tuşları `MainActivity.dispatchKeyEvent` → sayfada `sesTusu` (kayıt `ses_tusu`, kapalı gelir).
