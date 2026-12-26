# Yatay tuş ızgarasında widget'lar: tasarım

Tarih: 2026-12-26 · Durum: İbrahim tuşların arasında olmasını seçti, yer ve boyutun değiştirilebilmesini istedi

## Amaç
Telefon yatayken çalan şarkı, sıcaklıklar, fanlar ve ses tuşların yanında bir bakışta görünsün.

## Kullanım
- Boş yere dokun > Widget: **Müzik** (şarkı, sanatçı, önceki / oynat / sonraki), **Sıcaklık**, **Fanlar**, **Ses** (düzey, − / +, sessiz).
- Yeri: Düzenle'de sürüklenir. Boyutu: Düzenle'de dokununca açılan formdan, en × boy (ızgaraya sığanlar).
- Yolundaki tuşlar kaybolmaz, aynı sayfadaki boş yerlere geçer; yer yoksa değişiklik yapılmaz ve nedeni yazar.
- Adı ve rengi öteki tuşlar gibi değişir.

## Kurallar
- Widget, düz listede sol üst yerindeki `widget` işli tuştur (`en`, `boy`); kapladığı öteki yerler None kalır. Kaydırıcı aynı düzende 1 × 2'dir. Bozuk yerleşimi `deste.py` atar.
- Tuş boyu değişince ızgaraya sığmayan widget küçülür.
- Veriler yalnızca widget'ın sayfası ekrandayken sık okunur.
- Yeni komut yalnızca `calan` (okur; ses izni ister, ev dışında çalışmaz). Ev dışında müzik ve ses soluk, sıcaklık ve fanlar çalışır.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Tuşların arasında (seçilen)** | Tuş ve bilgi aynı ekranda |
| Ayrı widget sayfası | Daha büyük yazı, ama tuşlara geçmek için kaydırmak gerekir |

## Kapsam dışı
Albüm kapağı, şarkının ilerleme çubuğu.
