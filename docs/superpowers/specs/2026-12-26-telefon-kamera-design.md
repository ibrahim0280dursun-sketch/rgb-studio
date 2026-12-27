# Telefonu bilgisayar kamerası yapma: tasarım ve plan

Tarih: 2026-12-26 · Durum: İbrahim onayladı ("Android, başla"); tek PR, tek sürüm olarak çıkar

## Amaç
İki telefon bağlıyken biri kumanda kalsın, öteki Discord ve benzeri uygulamalarda kamera olarak seçilebilsin.

## Kullanım
- Telefondaki uygulamada PC > Kamera: ön ya da arka kamera seçilir, yayın başlar. Aynı anda tek telefon kamera olur.
- Discord'un kamera listesinde "RGB Studio Kamera" çıkar (Windows adın sonuna kendi ekini koyar).
- Bilgisayarda Sistem > Telefon kamerası: kur / kaldır, kamera olan telefonun adı, Durdur.
- Yayın yokken "Kamera kapalı" resmi görünür.

## Kurallar
- Yalnızca eşleşmiş telefon ve ev ağı (tünelden çalışmaz). Yayını yalnızca telefon başlatır; bilgisayar ancak durdurur.
- Kareler diske yazılmaz, yalnızca bellekten geçer.
- Hedef 1280 × 720, 30 kare. Dik tutulan telefonda yanlar siyah kalır. Yavaş ağda kare atlanır, gecikme birikmez.
- Kurulum bir kez yönetici izni ister. RGB Studio kapanınca kamera listede kalır, görüntü gelmez (bkz. Ek).

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **RGB Studio'nun kendi kamerası (seçilen)** | İkinci uygulama gerekmez; Windows 11 ister |
| Windows'un kendi "bağlı kamera"sı | Kod gerekmez, ama telefona Windows Bağlantısı uygulaması ve Microsoft hesabı ister |
| OBS sanal kamerası | Ayrı program kurdurur |

## Parçalar
1. `kamera-eklentisi/`: Windows kamera hizmetinin yüklediği DLL (Media Foundation kaynağı; NV12, YUY2). Paylaşılan belleği o açar, RGB Studio kareyi oraya yazar. Actions derler ve sınar.
2. `studio/kamera.py`: kurma / kaldırma (`kamera_eklentisi.ps1`), `MFCreateVirtualCamera`, JPEG kareyi NV12'ye çevirip yazma, "Kamera kapalı" resmi.
3. `studio/telefon.py` `POST /kamera`: açık kalan tek bağlantı. Telefon kare yollar (4 bayt boy, 1 bayt dönüş, JPEG), bilgisayar her karede 1 bayt onay verir.
4. Android `Kamera.java`: Camera2, JPEG, bağlantı. Sayfa `Kabuk.kamera(...)` ile açar.
5. Sayfalar, testler (`telefon_test`), kaldırma, sürüm notu.

Sıra: 1 ve 2'nin deneme görüntüsü Discord'da görülmeden 3–5'e geçilmez.

## Kapsam dışı
Telefonun mikrofonu, iPhone, zum ve efektler, ekran kapalıyken yayın.

## Ek (2026-12-27): aynı anda birden fazla uygulama
Windows kamerayı tek uygulamaya verir (ikincisi 0xC00D3704). İbrahim Windows'un "Çok uygulamalı kamera" ayarını denemeyi seçti: açıkken üç uygulama birden 25 kare/sn aldı.
| Yol | Sonuç |
|---|---|
| **Windows ayarı + kalıcı kamera kaydı (seçilen)** | Tek kamera, sınırsız uygulama; ayarı kullanıcı bir kez açar, 24H2 ister, kamera RGB Studio kapalıyken de listede durur |
| Ayarı programın yazması | Değer DPAPI ile mühürlü; taklit edilmez |
| İkinci kamera | Uygulama sayısı kamera sayısıyla sınırlı; DLL değişir |

Oturumluk kayıtta (eski hâl) ayar kamera her kapandığında siliniyordu.
