# Ekolayzır 2: ara bantlar, modlar, telefon

Tarih: 2026-12-24 · Durum: İbrahim onayladı ("hepsini ekleyelim", dinleme denemesi istemedi).
Öncesi: `2026-12-24-ekolayzir-design.md`, `2026-12-24-ses-eklentisi-design.md`

## Amaç
- SteelSeries Sonar'da bütün bantlar açılınca gelen dolgun bas RGB Studio'da da olsun: bizde 31 ile 62 Hz'in arası geride kalıyordu.
- Oyuna / filme geçince ekolayzır elle değiştirilmesin; telefondan da değişsin.

## Yaklaşımlar (ara bantlar)
| Yol | Sonuç |
|---|---|
| **10 bant aynen, aralarına 0'dan başlayan 9 dar bant (seçildi)** | Kayıtlı ayarların sesi hiç değişmez; Sonar eğrisine ortalama 0,4, en çok 1,2 dB yaklaşır |
| 19 bandı eşit genişlikte yeniden dizmek | Kayıtlı "full" 7 dB'ye kadar değişir, hepsi +12'de tepe 14 yerine 20 dB olur |
| Kullanıcının frekans seçtiği bantlar | Sonar'a en yakını, ama kart ve eklenti baştan yazılır |

## Ara bantlar
- 44, 88, 177, 354, 707, 1414, 2828, 5657, 11314 Hz; Q 2,0 (ana bantlar Q 1,41). Aralık ve adım aynı: ±12 dB, 1 dB.
- Ayarda bant listesi 19 sayı (frekans sırasıyla); eski 10'lu liste okunurken aralarına 0 konur.
- `ayar.bin`: ilk 1040 bayt aynen, `bos` alanı `ara` oldu (1: arkasından 16 × 9 ara bant geliyor). Yenilenmemiş eklenti ana bantları işlemeyi
  sürdürür, kart "Yenile" der.
- Kart: 19 dikey kaydırıcı; ara bantların tutamağı küçük ve soluk. Çizgi artık tutamakları değil, bantların birlikte verdiği eğrinin biçimini gösterir (en yüksek ve en alçak kaydırıcının dışına çıkmaz).
- Yeni hazır ayar "Dolgun bas": Sonar'ın bütün bantları +12'deki eğrisi (35, 120, 1000, 6000, 18000 Hz, Q 0,707). Ses de yükselsin diye "Sesi yükselt" açık olmalı.

## Modlar
- Kipte `eq`: "" (olduğu gibi) ya da hazır / kendi ayarının adı. Bilgisayardaki ve telefondaki mod formunda satır; eklenti kurulu değilse seçilemez.
- Mod açılınca o anki çıkışa uygulanır, ekolayzır kapalıysa açılır. Kapanınca bantlar ve açık / kapalı durumu döner.
- Mod açıkken bantlara elle dokunulduysa ya da ekolayzır kapatıldıysa kullanıcının yaptığı kalır.
- Önceki ayar `kip_eq`'te saklanır: program mod açıkken kapanırsa açılışta geri yüklenir (`kip_onceki` gibi).
- Silinen ayar onu kullanan modlardan da çıkar.
- Sınır: mod açıkken ses başka çıkışa geçerse o çıkışın kendi ayarı çalar.

## Telefon
- PC > Ses'te "Ekolayzır": aç / kapat ve hazır ayarlar (`tel_eq`, yalnızca ev ağında). Kurma ve bantlar bilgisayarda.

## Kapsam dışı
Canlı çubuklar, kulaklığa özel eğriler, uygulama başına ekolayzır.
