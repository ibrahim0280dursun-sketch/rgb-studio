# Telefon kumandası (Android): tasarım

Tarih: 2026-12-08 · Durum: onaylandı (İbrahim, 2026-12-08); uygulama planı henüz yazılmadı · Boyut: proje (yaklaşık bir haftalık iş)

## Amaç
RGB Studio'yu aynı Wi-Fi'daki Android telefondan kumanda etmek: aç / kapat, mod, renk, parlaklık / hız, şema, fan ön ayarı.
Google Play yok; APK elden dağıtılır ama güncel kalabilmelidir.

## Hedefler
- Tek ekranlık, büyük düğmeli kumanda.
- Yeni kumanda özelliği eklemek için APK'yı yeniden dağıtmak gerekmesin.
- Açmayan kullanıcıda program ağa hiç açılmasın.

## Hedef olmayanlar
- Ev dışından erişim, bulut, hesap.
- Telefonda yerleşim / LED editörü / tema / cihaz bölgeleri / kısayol atama (bilgisayarda yapılır).
- Canlı LED önizlemesi (saniyede 60 kare) telefonda yok.
- iOS, birden çok bilgisayar arasında geçiş.
- Eski (Tkinter) arayüzle çalışma: kumanda yalnızca yeni arayüzde (`new_ui`) vardır, çünkü `Kopru` yalnızca orada kurulur.

## Olursa başarısızlık sayılacaklar
- Ağdaki eşleşmemiş bir cihazın ışıkları ya da programı yönetebilmesi.
- Telefondan kaldırma, güncelleme, sıfırlama, lisans, dosya seçme gibi işlerin çağrılabilmesi.
- Her küçük arayüz değişikliğinde kullanıcının yeni APK kurmak zorunda kalması.

## Yaklaşımlar
1. **İnce kabuk APK, arayüz bilgisayardan gelir (seçilen).** APK bir WebView'dir; sayfayı ve mantığı RGB Studio sunar.
   Arayüz bilgisayarın kendi güncellemesiyle yenilenir. Kabuk nadiren değişir.
2. **Tam yerel uygulama (Kotlin / Flutter).** Arayüz ikinci kez yazılır, her özellik iki yerde güncellenir. Elendi.
3. **Yalnızca tarayıcı, APK yok.** En ucuzu, ama bilgisayarı otomatik bulamaz, adres değişince kullanıcı elle yazar.
   Geliştirme sırasında ara adım olarak kullanılır (sayfa önce telefon tarayıcısında denenir).

İbrahim'in kararları: yalnızca aynı Wi-Fi; kapsam "kumanda" (tam arayüz değil). Geri kalan her şey Claude'un önerisidir.

## Tasarım

### Bilgisayar tarafı: `studio/telefon.py` (yeni, yalnızca `http.server` + `socket`, yeni paket yok)
- Ayar `phone_remote` (varsayılan kapalı), Sistem sayfasında "Telefondan kontrol" kartı: aç / kapat, eşleşme kodu,
  eşleşmiş telefonlar ve "unut" düğmesi.
- Açıkken `0.0.0.0:46771` üstünde HTTP dinler (46769 tek kopya, 46770 test portu). Yalnızca özel ağ adreslerinden
  (10/8, 172.16/12, 192.168/16) gelen isteği kabul eder.
- `GET /` ve altı: yalnızca `arayuz/telefon/` klasöründeki dosyalar (yol dışarı taşamaz).
- `POST /api/<yöntem>` gövde = JSON argüman listesi → `Kopru`'daki yöntemi çağırır, sonucu JSON döndürür.
  pywebview de `Kopru`'yu ana iş parçacığı dışından çağırdığı için ek kilit gerekmez.
- **Beyaz liste** (bunların dışındaki her ad 403): `durum`, `guc`, `isiklar`, `mod_uygula`, `palet`, `kaydirici`,
  `renk_gecis`, `sema_yukle`, `fan`, `fan_ayar`. Liste `telefon.py` içinde sabit bir küme; yeni kumanda özelliği = bir ad eklemek.
- **Bulma:** UDP 46771'de dinler; telefonun yayın paketi `rgbstudio?` gelince `rgbstudio!<bilgisayar adı>` yanıtlar.
- **Eşleşme:** Sistem sayfasındaki "Telefon ekle" 2 dakika geçerli 6 haneli kod gösterir. Telefon `POST /esles` ile kodu
  yollar, karşılığında uzun rastgele bir anahtar (`secrets.token_urlsafe`) alır. 5 yanlış denemede kod iptal olur.
  Anahtarlar ayarlarda `phone_tokens` içinde (ad + anahtarın özeti) durur; her `/api` isteği anahtarı başlıkta taşır,
  karşılaştırma `hmac.compare_digest` ile.
- Bağlantı şifresiz HTTP: ev ağı + anahtar yeterli sayıldı. Kodda not: `shortcut: şifresiz HTTP, ağ dışı erişim istenirse TLS`.
- Windows Güvenlik Duvarı: ayar ilk açıldığında gelen bağlantı kuralı `netsh advfirewall` ile eklenir (program zaten yönetici),
  kapatılınca silinir.

### Telefon sayfası: `arayuz/telefon/` (`index.html`, `telefon.js`, `stil.css` değişkenlerini kullanır)
- `py(ad, ...args)` burada `fetch("/api/" + ad)` yapar; çağrı biçimi masaüstündeki `kopru.js` ile aynı kalır.
- Tek ekran: güç düğmesi, mod listesi (favoriler üstte), renk paleti, parlaklık ve hız kaydırıcıları, şemalar, fan ön ayarları.
- Durum 2 saniyede bir `durum` + `isiklar` ile yoklanır (bilgisayardan yapılan değişiklik telefona yansısın).
  Kodda not: `shortcut: yoklama, gecikme rahatsız ederse WebSocket`.
- Metinler Türkçe, yazı `textContent` ile yazılır.

### Android kabuğu: `android/` (Kotlin, tek Activity, ek kütüphane yok)
- Açılış: kayıtlı adres + anahtar varsa sayfayı yükler. Ulaşamazsa UDP yayınıyla bilgisayarı yeniden bulur (adres değişmiş
  olabilir). Hiç eşleşmemişse bulduğu bilgisayarı gösterir ve 6 haneli kodu sorar.
- Bilgisayar yoksa "Bilgisayar bulunamadı" + "Yeniden dene". Başka bir şey yapmaz.
- `usesCleartextTraffic` açık (yerel HTTP), izinler: `INTERNET`, `REQUEST_INSTALL_PACKAGES`.
- **Kendi güncellemesi:** açılışta GitHub Releases `latest` içinde `kumanda-<sayı>.apk` arar; sayı kendi `versionCode`'undan
  büyükse sorar, indirir, sistemin kurulum penceresini açar. Kullanıcı "Yükle"ye basar (Play dışı APK sessiz kurulamaz);
  ilk seferde "bu kaynaktan yükle" iznini verir.

### Derleme ve dağıtım
- `.github/workflows/surum.yml` her sürümde APK'yı da derler ve aynı Release'e `kumanda-<versionCode>.apk` olarak koyar.
  `guncelleme.check_latest` yalnızca `.zip` aradığı için masaüstü güncellemesi etkilenmez.
- `versionCode` yalnızca `android/` değiştiğinde elle artırılır; artmadıysa telefon bir şey sormaz.
- **İmza anahtarı tek ve kalıcıdır:** keystore GitHub Secrets'ta durur, bir kopyası İbrahim'de. Kaybolursa eski kurulumlar
  güncellenemez (kaldırıp yeniden kurmak gerekir).

### Test
- `testler/telefon_test.py`: sahte `Kopru` ile sunucu 127.0.0.1'de açılır. Anahtarsız istek 401, beyaz liste dışı ad 403,
  `arayuz/telefon/` dışına yol 404, yanlış kod 5 denemede iptal, doğru kodla alınan anahtarla beyaz listedeki çağrı geçer.
- Sayfa ve APK gerçek telefonda elle denenir (HTML tarafı testte görünmez).

## Yapım sırası
1. `telefon.py` + test + Sistem sayfası kartı.
2. Telefon sayfası; telefonun tarayıcısından denenir.
3. Android kabuğu (bulma, eşleşme, WebView).
4. Kabuk güncellemesi + workflow + imza.

## Yapana bırakılanlar
- Ekranın görsel düzeni (mevcut `stil.css` diline uyacak).
- `isiklar()` çıktısından telefona gereken alanların seçimi; gerekirse hafif bir `telefon_durum` yöntemi eklenir.
- Pencere tepsiye kapalıyken `Kopru`'nun çağrılabildiğinin doğrulanması (bekleniyor, okunarak doğrulanmadı).
- `CLAUDE.md` dosya haritası ve `CHANGELOG.md` satırı.
