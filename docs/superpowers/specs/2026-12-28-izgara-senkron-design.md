# Tuş ızgarası telefon başına senkron: tasarım

Tarih: 2026-12-28 · Durum: İbrahim onayladı

## Amaç
Birden çok telefonda aynı yatay ızgara kullanılabilsin, istenen telefon da kendi ızgarasını tutabilsin.

## Kurallar
Bilgisayarda Telefon sayfasında her telefonun satırında "Yatay ızgara senkronize edilsin" kutucuğu durur.

| # | Ne olur | Sonuç | Uyarı |
|---|---|---|---|
| 1 | Güncelleme gelir / yeni telefon eşleşir | Kutucuk işaretli, ortak ızgara | - |
| 2 | İşaretli telefonda düzenleme | İşaretli olanların hepsinde değişir | - |
| 3 | İşaretsiz telefonda düzenleme | Yalnızca o telefonda değişir | - |
| 4 | İşaret kalkar | O anki ızgaranın kopyasıyla sürer | - |
| 5 | İşaretlenir, ızgarası ortaktan farklı | Kullanıcı seçer | "Ortak ızgarayı kullan" / "Bu telefonunkini ortak yap" / "Vazgeç" |
| 6 | İşaretlenir, ızgaralar aynı | Bir şey değişmez | - |
| 7 | İşaretlenir, başka işaretli telefon yok | Kendi ızgarası ortak olur | - |
| 8 | İki işaretli telefon aynı anda düzenler | İlk kaydeden kalır | İkinci telefonda; yeni hâli yüklenir |
| 9 | Kendi ızgarası olan telefon unutulur | Izgarası da silinir | "Unut" sorusunda |
| 10 | Telefon kapalıdır | Bağlanınca uygulanır | - |

- 5'te silinen ızgara "Önceki ızgara" şemasına (bütün sayfalar) kaydedilir; tek yedek vardır. Şemalar gibi program bağlarını ve ekran ayarlarını saklamaz.
- Kararma, saat, titreşim gibi ayarlar ızgarayla birlikte ortak ya da özeldir. Şemalar hep ortaktır.
- Açık telefon değişikliği yoklamayla alır; düzenleme, form, pencere ya da kararmış ekran varken bekler.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Özel ızgarayı telefonun kaydında (`phone_tokens`) tutmak (seçilen)** | Ad değişince izler, unutulunca silinir; kaydı olmayan telefon ortaktır, eski ayar dosyası olduğu gibi çalışır |
| Ayrı `deste_ozel` sözlüğü | Ad değişikliği ve silme iki yerde yürütülür |
| Izgarayı telefonda saklamak | Bilgisayardaki kutucuk kapalı telefona uygulanamaz |
