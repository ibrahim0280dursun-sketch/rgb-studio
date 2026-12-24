# Ekolayzır: tasarım

> **Ses yolu değişti:** boş çıkış, dinleme ve yardımcı süreç kaldırıldı, yerine `2026-12-24-ses-eklentisi-design.md` geçti. Ayar ve kart bölümleri geçerli.

Tarih: 2026-12-24 · Durum: 1. adım yapıldı ve gerçek cihazda denendi (14.29); telefon ve modlara bağlama 2. adımda. Plan: `../plans/2026-12-24-ekolayzir-1.md`

## Amaç
Ses sayfasından, ek program kurmadan sesin tınısını ayarlamak: hazır ayarlar, 10 bant ve her ses çıkışına kendi ayarı.
İbrahim'in şartları: RGB Studio başka programlara bağlanmasın; sesi RGB Studio işlesin; dinleme denemesi yapılmadan tasarlansın.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Sesi RGB Studio işler (İbrahim seçti)** | İmza ve ek program istemez. Boş bir ses çıkışı ister, sese biraz gecikme ekler |
| Equalizer APO | Ayrı program. Dayandığı Windows ayarının 26200'de artık çalışmadığı bildirildi (veyra sürüm notları) |
| Kendi ses eklentimiz (APO) | Gecikmesi en az. İmzasızı aynı engele takılır |
| Kulaklığın kendi ekolayzırı | Yalnızca Arctis Nova 4; komutu bilinmiyor |

## Ses yolu
`uygulamalar -> boş çıkış (Windows varsayılanı) -> dinleme (loopback) -> süzgeç -> hedef çıkış`

- **Kartta:** "Çıkış" satırı hedefi kendiliğinden yazar (seçilmez). Boş çıkış listesinde, hedef dışında etkin gizli çıkış varsa yalnızca gizliler (ve kayıtlı boş çıkış) görünür.
- **Boş çıkış:** sesi duyulmayan etkin bir çıkış. İlk açılışta gizlenen etkin çıkışlardan ilki önerilir, kullanıcı değiştirebilir. Seçilen çıkış
  öncelik listesinde yer almaz ve hedef olamaz. Aday yoksa anahtar açılmaz, kart nedenini söyler.
- **Hedef:** öncelik sırasının bugün seçtiği cihaz. Otomatik geçiş kapalıysa ekolayzır açılırkenki varsayılan çıkış.
- **Elle seçim:** ekolayzır açıkken Windows'tan ya da telefondan başka çıkış seçilirse o çıkış yeni hedef olur, varsayılan yeniden boş çıkışa alınır.
- **Roller:** konsol ve multimedya rolleri boş çıkışa, iletişim rolü hedefe verilir. İletişim rolünü kullanan aramalar gecikmez ve ekolayzırdan geçmez.
- **Ses düzeyi:** Windows'un ses tuşları boş çıkışı değiştirir; düzey ve sessizlik hedefe aktarılır. Açılırken hedefin düzeyi önce boş çıkışa yazılır:
  ses birden yükselmez. Boş çıkışın düzeyi dinlenen sesi de kısıyor (ölçüldü, LC27G5xT); bu yüzden dinlenen ses o kısma kadar (dB) yükseltilir ve
  hedef hep kullanıcının düzeyinde durur: program çökerse ses yüksek dönmez. Ölçüm: %100 ile %2 arasında fark en çok 0,8 dB. Düzeyi donanımda olan boş
  çıkışta yükseltilmez (Arctis Nova 4'te ölçüldü: dinlenen ses kısılmıyor). Ekolayzır kapanınca boş çıkışın kendi düzeyi ve sessizi geri yazılır.
- **Biçim:** 48 kHz, stereo.

## Süreç
- Ses işi ayrı bir süreçte çalışır (`izin_ekrani.py` gibi: programın kendi Python'u, küçük bir başlatma kodu). Işık motoru sesi, ses de motoru bekletmez.
- Ana süreç ayarları stdin'den satır satır JSON yollar; yardımcı durumunu stdout'tan bildirir (çalışıyor, takılma sayısı, hata).
- **Ses kaybolmasın:**
  - Yardımcı ölürse ana süreç varsayılanı hemen hedefe alır, bir kez yeniden dener; yine ölürse ekolayzırı kapatıp kartta nedenini yazar.
  - Ana süreç ölürse (stdin kapanır) yardımcı varsayılanı hedefe alıp çıkar.
  - İkisi birden giderse (elektrik kesintisi) RGB Studio açılışta varsayılanı boş çıkışta bulur ve düzeltir. O ana kadar ses gelmez.
  - Yeni kopya eskisini devralırken eski yardımcının bitmesini bekler; yoksa eski yardımcı, yeninin kurduğu varsayılanı geri alabilir.
  - Normal çıkış, güncelleme, yeniden başlatma ve kaldırmada varsayılan önce hedefe alınır.
  - Hedef çıkarılırsa öncelik sıradaki cihaza geçer. Boş çıkış kaybolursa ekolayzır durur, ses hedeften doğrudan sürer, kart bildirir.
- Blok 10 ms. Tampon hedefi 20 ms: iki cihazın saat farkı, blok hafifçe yeniden örneklenerek kapatılır; tampon boşalırsa sessizlik yazılır ve sayılır.
- Uzun sessizlikte hedefe yazmak durur (kulaklık uyuyabilsin), ses gelince sürer.

## Süzgeç
- 10 bant: 31, 62, 125, 250, 500 Hz, 1, 2, 4, 8, 16 kHz. Her biri -12 ile +12 dB, 1 dB adım.
- Bant eğrileri tek bir en küçük fazlı FIR'da birleşir (4096 katsayı, yalnızca numpy, 8192'lik FFT). Süzgecin kendisi blok gecikmesi eklemez.
- **Sesi yükselt (İbrahim'in kararı, 2026-12-24):** kartta seçenek, kapalı gelir, bütün çıkışlar için tek (`eq["yukselt"]`). Kapalıyken eğrinin en yüksek noktası kadar otomatik ön kısma (yalnızca ton değişir); açıkken ön kısma yoktur, bant kaç dB ise ses o kadar yükselir.
- **Patlama önleme:** iki durumda da çıkışta sınırlayıcı (iki kanala aynı kazanç, ek gecikme yok, anında kısar, 0,3 sn'de bırakır); süzgece giren ses ±1'e kırpılır. Çok yükseltilirse ses ezilebilir.
- Ayar değişince eski ve yeni süzgeç bir blok boyunca karıştırılır: tık sesi çıkmaz.

## Hazır ayarlar (başlangıç değerleri, dB; kulakla düzeltilecek)
| Ad | 31 | 62 | 125 | 250 | 500 | 1k | 2k | 4k | 8k | 16k |
|---|---|---|---|---|---|---|---|---|---|---|
| Düz | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Bas | 6 | 5 | 4 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Film | 4 | 3 | 1 | 0 | 1 | 2 | 2 | 2 | 1 | 1 |
| Gece | -6 | -5 | -3 | -1 | 1 | 2 | 2 | 1 | -1 | -2 |
| Oyun | -4 | -3 | -2 | 0 | 1 | 3 | 5 | 5 | 3 | 1 |
| Vokal | -3 | -2 | -1 | 1 | 3 | 4 | 3 | 2 | 0 | -1 |

## Arayüz: Ses sayfasında "Ekolayzır" kartı
```
Ekolayzır                                        [ ] Açık
Kulaklıklar (Arctis Nova 4) için
[ Düz ] [ Bas ] [ Film ] [ Gece ] [ Oyun ] [ Vokal ] [ Benim 1 ]
31 Hz    ────────●────  +3 dB
...
16 kHz   ──────●──────   0 dB
[ Kaydet ] [ Sil ] [ Sıfırla ]
Boş çıkış: [ LC27G5xT  v ]
```
- Var olan parçalar kullanılır: `kaydirici`, `dugme`, `el`, `stil.css` sınıfları. Düğmeler eşit boyda; satırında tek kalan mobil genişlikte satırı doldurur.
- Kaydırıcılar yatay satırdır: ortak tasarım dili, klavye ve ekran okuyucu kendiliğinden çalışır.
- Kart, o anki hedefin ayarını gösterir; hedef değişince kart da değişir. Bant oynatılınca seçili hazır ayarın işareti kalkar, değer hemen duyulur ve saklanır.
- "Kaydet" ad sorar, kendi ayarlarına ekler. "Sil" yalnızca kendi ayarı seçiliyken etkindir. "Sıfırla" Düz'e döner.
- "Açık" anahtarı düz sesle karşılaştırmaya da yarar.
- Hata kart içinde Türkçe yazar; ekolayzır sessizce kapanmaz.
- Kısa not: sese yaklaşık 20-30 ms gecikme ekler (hedef; ölçülecek).

## Ayarlar
`eq`: `{"acik": false, "bos": kimlik ya da null, "hedef": kimlik ya da null, "cihaz": {kimlik: [10 sayı]}, "benim": [{"ad", "bant": [10 sayı]}]}`.
Dosyadan ve köprüden gelen değerler denetlenir (10 sayı, -12..12). `hedef`, açılıştaki onarım için saklanır.

## Dokunulacak yerler
- **Yeni `studio/ekolayzir.py`:** süzgeç hesabı, yardımcı süreç, tekil yönetici. `studio/__init__.py` MODULES ve `CLAUDE.md` haritası.
- **`ses_cikis.py`:** `step` hedefi seçer, ekolayzır açıksa varsayılanı boş çıkışa alır; `view["cur"]` boş çıkışı değil hedefi gösterir. `set_default_speaker` rol
  seçebilir. `audio_rows` cihaz kimliği değişince `eq` kayıtlarını da taşır.
- **`ses_duzey.py`:** yardımcının kendi ses oturumu uygulama listesinde görünmez.
- **`kopru.py`:** `ses_durum` ve `ses_cihaz` (telefon) hedefle çalışır; yeni `eq*` işlemleri. `_ozellik_ses`: "Ses çıkışı" özelliği kapanınca ekolayzır da durur.
- **`uygulama.py`:** açılışta onarım, `_quit` içinde geri alma. **`kaldirma.py`:** kaldırırken geri alma.
- **`ayarlar.py`** DEFAULTS; **`arayuz/sayfalar/ses.html`, `ses.js`, `stil.css`**; `kopru.js` arama listesi; `CHANGELOG.md`.
- `ozellikler.ISTEGE_BAGLI`'ya eklenmez: `kipler.oto_bak` orada tam iki öğe bekler. Kartın kendi anahtarı yeterli, varsayılanı kapalı.
- Şarkı modu değişmez: varsayılanı, yani boş çıkışı, ekolayzırdan önce dinler.

## Sınırlar
- Uygulama başına ayar yok; çevresel ses stereoya iner.
- Sesi doğrudan aygıta veren (ASIO, özel kullanım) ya da çıkışı elle seçilmiş programlar ekolayzırdan geçmez.
- Korumalı bazı yayınlar dinlemeye kapalı olabilir: ses gelmezse anahtar kapatılır.
- SteelSeries Sonar da açıksa iki ekolayzır üst üste biner.

## Bilinenler ve denenmeyenler
- Ölçüldü (İbrahim'in bilgisayarı, 10 ms blok, Realtek dijital çıkıştan LS24AG32x monitörüne): eklenen gecikme ortanca 9 ms, süzgeç hesabı 10 ms'lik blok başına 0,19 ms.
- Denenmedi: Arctis Nova 4'e çıkış, oyun yükü altında takılma, uzun süreli saat farkı, monitör uyuyunca boş çıkışın kaybolması, sanal Sonar çıkışının boş çıkış olması.

## Test
- Yeni `ekolayzir_test` (gerçek ses cihazı istemez): eğri doğru frekansta doğru dB verir; yükseltme kapalıyken ön kısma tepeyi 0 dB'de tutar, açıkken ses yükselir ve sınırlayıcı ±1'i aşırmaz; bozuk ayar reddedilir; saat farkında tampon
  sınırda kalır; hedef / boş çıkış seçimi; yardımcı ya da ana süreç ölünce varsayılan geri alınır.
- `ses_cikis_test`: ekolayzır kapalıyken bugünkü davranış aynen; açıkken sıra, elle seçim ve kimlik taşıma.
- Birleştirmeden önce İbrahim'in bilgisayarında oyun ve müzikle dinlenir (gecikme, cızırtı, ses tuşları, kulaklığı açıp kapatma).

## Adımlar (her biri ayrı güncelleme)
1. Ses yolu + kart: bu belgedeki her şey.
2. Telefondan hazır ayar seçme; moda bağlama (oyun modu "Oyun" ayarını açar).

İstenirse sonra: hızlı bas / tiz, denge, canlı çubuklar, AutoEq, gelişmiş bantlar, mikrofon. Bu tasarımın dışında.
