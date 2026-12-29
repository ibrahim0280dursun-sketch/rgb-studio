# RGB Studio: sık yapılan işler ve konuya özel tuzaklar

> Bütününü okuma. Konular: `grep -n '^## ' docs/isler.md`. Tek konu: `awk '/^#/{p=/başlıktan bir söz/}p' docs/isler.md`.

# Sık yapılan işler: nereye bakılır

## Yeni ışık efekti
- `efektler.py`: `Effect`'ten türet, `name` ver, `frame(t, dt, p)` yaz, `EFFECTS`'e ekle; p.c1 / p.c2 / palette(p) kullanıyorsa dosyanın sonundaki `_COLOR_COUNT`'a (şarkı modunda `sarki_modlari.py` sonundaki `colors` atamasına) ekle.

## Katmanlı efekt (Atölye)
- `atolye.py`: yeni desen / karışım hem `atolye.py` hem `tarif.py`'deki `DESENLER` / `KARISIMLAR`'a (biri çizim, öteki ad ve açıklama; test eşitliği denetler).
- Arayüzü `sayfalar/olustur.js` (Işıklar > Oluştur).
- Kaydedilmeden deneme: `App._dene` -> `App.deneme` (`c:_deneme`), ayarlara yazılmaz.
- Tarif `_mode_tarif` ile hazırlanıp `params.tarif` / `_mode_own`'dan motora gider; motorda `_katmanli_kareler` aynı modu gösteren cihazları tek seferde hesaplar.
- Hedefin `akis(yön)`'ü o yöndeki akış sırasını verir.
- Ölçüm: `python testler/atolye_test.py olc`.

## Yeni şarkı modu
- `sarki_modlari.py`: `MusicEffect`'ten türet, `a = self.audio(p)` (`level`, `bass`, `mid`, `treble`, `bands`, `beat`, `beats`), `MUSIC_EFFECTS`'e ekle.

## Yeni ayar
- `ayarlar.py` `DEFAULTS` → App alanında tutulacaksa `uygulama.py` `__init__`'te oku ve adını `App.FIELDS`'e ekle (değiştiren kod yalnızca alanı değiştirir, `_autosave` yazar); tutulmayacaksa `Kopru` yönteminde `self.s`'e yaz.
- Motor okuyacaksa `motor.py` `_frame_settings`'e ekle.
- Yedeğe girecekse `yedek.py` `BOLUMLER`'e doğrulayıcısıyla, girmeyecekse (gizli kayıt, izin, bu bilgisayarın durumu) `GIRMEZ`'e yaz; ikisinde de olmayan ayar `yedek_test`'i düşürür. Kaydın içine yeni alan eklenince doğrulayıcısına da eklenir: tanınmayan alan yedeğe girmez.

## Bir sayfaya kart / düğme
- `arayuz/sayfalar/<ad>.html` + `.js`; düğme `dugme()`, eşit düğme dizisi `secenekler()`; Python işi gerekiyorsa `Kopru`'ya yöntem.
- Yeni panelin adını `kopru.js` `ARAMA`'ya da yaz (`ortak_test` denetler).

## Yeni kart / başlık tasarımı, animasyon, hız eğrisi
- Anahtar `tema.py`'ye (`KARTLAR`, `BASLIKLAR`, `ANIM`, `TURLER`, `EGRILER`), Türkçe adı `sayfalar/tema.js`'e (hareket ve tür: `hareket.js`), çizimi `cizim.css`'e / `hareket.css`'e yazılır; biri eksikse `arayuz_test` düşer. Ayrıntı: `docs/arayuz.md`, "Animasyonlar".
- Tasarım renk yazmaz, temanın değişkenlerini kullanır: renkler kullanıcınındır.

## Duvar kağıdına model / hava efekti / yazı ve resim ayarı
- `ogeler.js` `MODEL` (müzik `MUZIK`, ses `SES` + `SES_CIZ`, yazı canlandırması `CANLI`, resim şekli `MASKE`), `hava.js` `HAVA` + `havaTane` + `SEKIL`. Kare hızı tasarımdaki `hava.kare` (60 / 30, ilk değer `HAVA_ILK`).
- Gerçek hava (`arayuz/gercek-hava.js`): `Sahne._havaBak` saniyede bir bakar, internete 20 dakikada bir çıkar (`HAVA_SURE`); 3 saatten eski veri yok sayılır. Şehir `hava.sehir`de, efekt ve hava öğesi ortak kullanır.
  Dışarıya yalnızca ilin yuvarlanmış konumu gider: şehir araması (geocoding) ekleme, yazılan adı yollar. Open-Meteo ticari olmayan kullanımda ücretsizdir ve kaynağın yazılmasını ister (`HAVA_KAYNAK`): programa reklam ya da abonelik gelirse yeniden bak.
- Tahminli hava modeli: `ogeler.js` `HAVA_MODEL` (`ciz` HTML verir; `gerek`: `saatler` / `gunler` gelmeden çizilmez). Sınıf adı editörün `stil.css`'indekiyle aynı olmasın (`soluk`, `satir`): editörde bozuk görünür. Kaynak yazısını her modelde tut.
- Yeni ayarın `OGE_ILK`'teki ilk değeri eski görünümü vermeli: kayıtlı tasarım değişmez.

## Kapatılabilen yeni özellik
- `ozellikler.OZELLIKLER`'e satır, çalıştığı yerde `ozellikler.acik(s, "<ad>")`, durdurulacak iş varsa `Kopru._ozellik_<ad>(acik)`; anahtar sayfa kimliğiyle aynıysa menüden kendiliğinden kalkar.
- Sayfası olmayan özelliğin kartı ya da sekmesi elle gizlenir: masaüstünde `durumu.kapali`, telefonda `kapali`; arama satırının (`kopru.js` `ARAMA`) dördüncü alanı özelliğin anahtarıdır.
- Sistem'deki anahtar "özellik var mı" demektir: kapalıyken özellik kendi sayfasında hiç görünmez. Sayfasında ayrıca açılıp kapatılıyorsa ikinci anahtarın yeri `ozellikler.IC`'ye yazılır; iki anahtar birbirini değiştirmez, çalıştığı yerde `ozellikler.calisir` sorulur (İbrahim, 2026-12-29).
- `ozellik_test` ve `gercek_pencere`'deki sayıyı artır.

## Yeni sayfa
- `uygulama.PAGES`'e satır + `sayfalar/<ad>.html` ve `.js` (`sayfalar.<ad> = { ac(kok), olay(ad, veri), kapat() }`).
- Başlığı (`h1`) `kopru.js` `sayfaAc` menüdeki addan yazar.
- `PAGES` sırası telefonunkiyle aynıdır; program her zaman Işıklar'da açılır (`Kopru.durum` > `sayfa`).
- Menüde olmayan sayfa (Sürüm notları) `kopru.js` `MENUSUZ`'a yazılır.

## Renk değiştir (12.14)
- `motor.py` `_color_scope(targets, INPUT.hotkey_src)` (tuşun cihazı + grubu, yoksa None = hepsi) ve `self.hue_shift` {bölge: (kendi renkli modda, palet modunda)}; çıkan kare `temel.hue_rotate` ile döndürülür.
- Kapsam yokken palet modları eskisi gibi tepki renk listesinden renk alır.

## Cihaza özel mod
- `zone_ov[z] = (anahtar, sınıf, odak, duy., eşik, kendi ayarları)`; kendi modunun renk/hız/parlaklık/yoğunluğu motorda `ov_own`.

## Fan davranışı
- `fan.py` `fan_target` ve `fan_worker`; arayüzü `Kopru.fan*` ve `sayfalar/fan.js`.

## WLED / ağdaki şerit
- OpenRGB'nin E1.31'i kullanılır, DDP'si değil: DDP son rengi her saniye yineler ve bu kapatılamaz; RGB Studio kapanıp OpenRGB açık kalınca WLED kendi ayarına dönemezdi (OpenRGB 1.1 kaynağı).
- WLED 2,5 sn veri almazsa kendi efektine döner: sabit kare 1 sn'de bir yinelenir (`baglanti.send`), hız en çok 40 kare/sn. Evren boyu 510 (170 LED), en çok 9 evren = 1530 LED.
- OpenRGB ayarını yalnızca açılırken okur. IP değişirse cihaz yeniden eklenir (modemden sabit IP).
- Deneme: `testler/sahte_wled.py` (`openrgb_test`; tek başına çalıştırılınca gerçek OpenRGB'ye karşı 5568'i dinler). Gerçek WLED ile henüz denenmedi (2026-12-28).

## Sıcaklığı kullanan ışık (`isi.py`)
- İkinci okuyucu açma: derece `FAN.sicaklik(kaynak)`, süreci açık tutan `FAN.tut`. Motor `FAN.start()` çağırmaz (süreç kapanırken 3 sn bekletir); açmayı fan bekçisi yapar.
- `FAN.temps` süreç ölünce ya da takılınca son değerinde kalır: doğrudan okuma, `sicaklik()` `SICAKLIK_ESKI` sonra None verir.
- Denemek için: `arayuz_dene.py` açıkken `POST /api/dene_isi [{"CPU": 90}]`.

## Seçili cihaza özel mod
- seçim `App.layout_multi` (`Kopru.sec`), `zone_modes` → `_sync_zone_ov` → motor `zone_ov` (her mod kendi örneğiyle hesaplanır).

## Cihaz yerleşimi / yön
- `yerlesim.py` ve `motor.py` `_build_targets`.

## Sahnedeki ekran / kasa / LED şekli
- çizim ve boyutlar `sayfalar/sahne_cizim.js`, pencereler `isiklar.js` (`esyaPenceresi`, `sekilPenceresi`), kayıt `duzen.py` (`_set_items`: ayar `sahne_esya`; `_set_shape`: yerleşim kutusunda `sekil`).
- Sahne yalnızca `kirli` ise çizilir (`isiklar.js` `sahneCiz`): çizimi etkileyen yeni bir durum eklersen değiştiği yerde `kirli = true` yaz, yoksa ekranda eski görüntü kalır.
- Yalnızca görünüm: motor bunları bilmez.
- Aynı penceredeki kutu biçimi (`kutu_boyu` → `_resize_boxes`) ise kutunun `w` / `h` / `vertical` değeridir: LED konumlarını değiştirir.

## Sağ tuş menüsü (sahnede)
- `sayfalar/isiklar.js`, `menuAc`.

## Mod sekmesi ve cihazların altındaki şerit (ısı uyarısı, oyun, bildirim)
- Üçü de `isiklar.js` `MODLAR`'da: yeni mod oraya, `kipler`e, `KopruTepki._mod_olaylari` ile `mod_cihaz`a ve motorun hedef döngüsüne yazılır; şerit ile sağ tuş menüsü (`modMenusu`) listeden kendiliğinden çizilir.
- Cihazlar moda değil **olaya** bağlıdır (ısıda kaynak, oyunda tepki, bildirimde uygulama): sayfaya `olaylar` {mod: [{k, ad, acik, cihazlar}]} olarak gider, `mod_cihaz(mod, idler, ekle, olay)` yazar. Olay verilmezse (şerit, sağ tuş) modun bütün olaylarına.
- Isı ve oyunda **çıkarılanlar** saklanır (`haric`): yeni takılan cihaz da yanar. Bildirimde seçilenler saklanır (seçilmediyse klavyeler).
- 14.127'ye kadar cihaz listesi mod başına tekti: `isi.temizle`, `oyun_ayari` ve `bildirim.temizle` eski ayarı (ve yedeği) olaylara dağıtır.
- Modun işaret rengi (başlıktaki nokta, şerit) `mod_renk` ayarı; seçilmediyse `MODLAR`'daki. Işığın kendi rengi değildir.
- Sekmenin iç adı `kip`; `mod` Efektler sekmesidir.
- Panel genişliği `isik_panel` (normali 800); sınırları `stil.css` `.isiklar` koyar, sahneye en az 420 piksel kalır. İçerik pencereye değil panele göre dizilir: `@media` yerine `@container` yaz.

# Konuya özel tuzaklar

## Zamanlı döngü (motor hızı)
- Windows'ta `Event.wait` / `sleep` ~15,6 ms adımlarla uyanır: motor `timeBeginPeriod(1)` çağırır ve kare son tarihini (`next_frame`) biriktirerek bekler.
- Yeni bir zamanlı döngü yazarsan aynısını yap, yoksa hedef hızın çok altında kalır (12.19: 50 isteyen döngü 33'teydi).

## Motoru uyandırma (kare değişmiyorken)
- Kare değişmiyorken (`Static` ya da ışık kapalı) motor `BOS_ARALIK` ile döner (14.44): motorun hemen görmesi gereken yeni bir girdi `self.wake`'i (tepkide `INPUT._olay`) çağırmalı.

## Bilgisayar başında yokken (`yokluk.py`)
- Işığı geçici değiştiren her şey gibi yalnızca karenin kopyasına uygulanır (`c.yok`); `self.power` / `self.brightness`'a yazma, yoksa kaydedilir.
- `GetLastInputInfo` oyun kolunu, `SetCursorPos`'u ve kilit ekranını görmez: telefondan yeni bir girdi yolu eklenirse `yokluk.basinda()` çağırmalı, ışık komutu eklenirse `telefon.ISIK`'a yazılmalı.
- Yalnızca "ekran açık kalsın" isteği film sayılmaz: bunu sürekli isteyen araçlar özelliği hiç çalıştırmazdı; ses çalan program da aranır.

## Seçili cihazların modu
- Sahnede cihaz seçiliyken Modlar listesi seçililerin modunu hedefler: `_target_key()` (karışıksa None).

## Grup değiştirme
- Grup değiştiren kod `_save_groups` üzerinden geçmeli.

## Oyun ışıkları (CS2)
- Yalnızca oyunun resmî verisi: bellek, süreç ya da ekran okunmaz (hile koruması). FC 27'nin resmî canlı verisi yok (2026-12-28'de bakıldı).
- Oyun cfg dosyasını yalnızca açılırken okur: port ve anahtar bu yüzden sabittir, değişirse CS2'yi yeniden başlatmak gerekir.
- Kapanış haberi gelmez: `heartbeat` 2 sn, `OYUN_SUS` (6 sn) sessizlik kapanma sayılır. Kullanıcının modu hiç değişmediği için geri alınacak bir şey yoktur.
- Ölünce izlenen oyuncunun verisi gelir: `player.steamid` ile `provider.steamid` aynı değilse can sayılmaz.

## Kilit tuşu durumu
- `INPUT.lock_key_press/_release` (`kanca.py`) izler, `INPUT.locks(okunan)` motorun kullandığı değer; `read_lock_keys` yalnızca henüz basılmamış tuşun ilk durumunu verir (`INPUT.lock_base`).
- Yanıp sönme `INPUT.lock_flash`.

## Klavyenin kendi kilit göstergesi
- Klavye, kilit açıkken kendi göstergesiyle rengimizi ezer (Apex 5; uygulamada doğru, klavyede yanlış görünür): `tepkiler.LOCK_LIGHTS` (motor her karede `update`) `ham_girdi.set_indicators` ile göstergeyi söndürür, kapanışta geri verir (13.23).

## Kilit LED'leri
- `scan_devices` her bölgeye `lock_leds` ({"caps": [sıra, ...]}) koyar (`tepkiler.lock_led_map`).

## Kısayol tuşları
- ayar `hotkeys` = [{"keys": [...], "action": "mode"|"color"}]; INPUT tetikleyince `("hotkey", eylem)` olayı motorda "Mod değiştir" / "Renk değiştir" tepkisi gibi işlenir.
- Sol fare tuşu atanamaz.
- `color_switch` ("list" / "random") Renk değiştir'in tepki renklerinden mi rastgele mi geçeceğini seçer (motor, `react_idx`).
- Renk değiştir `color_seq`'i (8 renk) yazar; cihaza özel kendi renkli modlar da onu kullanır, `_sync_palette` sıfırlar.
- Fare düğmeleri hem kancadan hem Raw Input'tan gelir; `down` kümesi çifti engeller.
- Raw Input yalnızca kısayol penceresinde ya da kısayolda fare / HID tuşu varken açılır (fare hareketi başına ileti).

# Kurulum, zip, sürüm

## Kurulum / kaldırma
- `program/dosyalar/kurulum.py` (Kurulum.bat) kurduklarını `kurulum_kaydi.json`'a yazar; paket sürümleri `paketler.txt`'te sabit (yeni paket oraya da yazılır) (`record`: python, winget, packages); `program/dosyalar/kaldirma.py` (Kaldir.bat, Sistem > Programı kaldır, Ayarlar > Uygulamalar: `sistem.kaldirma_kaydi` her açılışta yazar) tersi sırayla kaldırır.

## Kaldırırken silinecek klasör (`install_root`)
- `install_root` yalnızca bize ait klasörü seçer (yabancı dosya varsa yalnızca `dosyalar/`; `.git` varsa hiçbiri): depo köküne ya da ana klasöre yeni ad eklenirse `DEPO_BIZIM` / `KOK_BIZIM` güncellenir.

## Exe ikonu
- `rgb_studio_exe.ico` BMP biçimli ikondur: csc.exe PNG'li `rgb_studio.ico`'yu okuyamaz (`ensure_launcher_exe`).

## Zip'in düzeni
- Zip: `RGB Studio/dosyalar/` (= `program/dosyalar/`) + ana klasörde `Kurulum.bat` (dosyalar'dakini çağırır) ve `rgb_studio.py` (= `eski_duzen.py`: 13.3 öncesi kurulumun güncelleyicisi / exe'si / görevi onu açar; ayarları taşır, asıl programı açar).
- İkisini de program açılınca siler (`sistem.startup_setup` → `guncelleme.clean_old_layout`; exe ve görev yenilendiyse).

## Sürüm zip'i ve imza
- Zip'e `program/dosyalar/`ın tamamı, `LICENSE` ve `CHANGELOG.md` girer (Sistem > Sürüm notları: `guncelleme.tum_notlar`).
- Zip `GUNCELLEME_ANAHTARI` (GitHub Secrets) ile imzalanır (`.zip.imza`); program `guncelleme.ACIK_ANAHTAR` ile doğrulamadan kurmaz.

## Sürüm akışı yarışırsa
- Yalnızca testten geçen commit yayınlanır. Test sürerken main ilerlediyse çalıştırma sürüm çıkarmadan başarıyla biter; yeni birleştirmenin kendi çalıştırması (`concurrency: surum` kuyruğunda) ikisini birlikte test edip tek sürümde yayınlar. `notlar/*.md` ve sürüm numarası yalnızca sürüm commit'iyle değişir, atlanınca kaybolmaz.
- Eskiden akış güncel main'e geçip baştan deniyordu: test edilmemiş birleşim yayınlandı (2026-12-28, 14.120: 203 + 205, `yedek_test` düşüyordu). O döngüyü geri koyma.
- GitHub kuyrukta tek çalıştırma bekletir, yenisi gelince eskisini iptal eder ("cancelled" görünür): sorun değil, en yenisi öncekilerin kodunu da içerir. Son çalıştırmanın testi düşerse düzeltme birleşene kadar sürüm çıkmaz.
- Yayın "Sürüm X" commit'inden sonra yarıda kaldıysa aynı çalıştırmayı yeniden başlat: main başka ilerlemediyse X'i yayınlar. Kuyrukta çalıştırma beklerken eskisini yeniden başlatma (bekleyeni iptal eder). Sürüm hiç çıkmadıysa Actions > Sürüm yayınla > Run workflow güncel main'i test edip yayınlar.
- Senaryoların testi: `klasor_duzeni_test` (akıştaki betiği yerel git deposunda çalıştırır).

## Tek dosyalık kurucu
- Aynı akış sürüme tek dosyalık `RGB-Studio-Kurulum.exe`'yi de ekler: `kurucu/Kurucu.cs` (gömülü zip'i açar, `Kurulum.bat`'ı çalıştırır), `kurucu/yap.py` (csc ile derler).

# Testler

## Test durumu (2026-12-25: Windows'ta 22 testin hepsi geçiyor, ~90 sn)

## Ölçüm (önce / sonra)
- `python testler/olc.py motor|satir|kopru`: motorun yükü, bir karenin en pahalı satırları, `Kopru` yöntemleri ve ayar yazma; sahte cihaz ve ayarla. Başka klasörün kodu: `RGB_DIR=<...>/program/dosyalar`.
- `arayuz_dene.py` açıkken `node testler/sayfa_yuku.mjs telefon|masaustu <tarayıcı portu> <sayfa portu>`: sayfaların boştaki yükü ve istek sayısı.
- Tarayıcı açan her betik Edge'e `--inprivate --enable-automation --disable-extensions` verir ve profili (tarayıcının `TEMP`'i de orası) kapanınca siler: yoksa Edge kullanıcının kayıtlı parolalarını, geçmişini ve yer imlerini profile kopyalar, 730 MB eklenti indirir (2026-12-28: disk doldu). Örnek: `sayfa_yuku.mjs`.

## `motor_test`
- `motor_test` içinde basışları art arda doğrudan `INPUT.key_down` ile veriyorsan motorun işlemesini bekle (yoksa sayaçlar bir adım kayar).

## `klasor_duzeni_test`
- eski düzenden taşıma, temizlik (başkasının aynı adlı dosyasına dokunmaz), güncelleme yedeği, yedeğe geri dönüş.
- Gerçek exe / görev / kısayol yenilemesi testte yok.
