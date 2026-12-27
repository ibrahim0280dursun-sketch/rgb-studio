# Tuş ızgarasında programa göre sayfa: tasarım

Tarih: 2026-12-27 · Durum: İbrahim onayladı

## Amaç
Oyun açılınca oyun sayfası, Spotify öne gelince müzik sayfası kendiliğinden gelsin.

## Kurallar
- Sayfa Ayarlar penceresinden programlara bağlanır; bir program tek sayfayı açar. Seçilebilenler o an penceresi açık programlardır, bağlı olan kapalıyken de listede kalır.
- Program arkaya geçince ya da kapanınca önceki sayfaya dönülür (İbrahim'in seçimi). Sayfa arada elle değiştiyse dokunulmaz.
- Düzenlerken, tuş formu ya da pencere açıkken geçilmez; iş bitince geçer.
- Hiçbir sayfa bağlı değilse öndeki programın adı telefona gitmez.
- Ayar `deste.programlar`: sayfa sırasıyla program adları. Şemalar bunu saklamaz.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Saniyelik yoklamaya eklemek (seçilen)** | Yeni bağlantı yok, geçiş en çok 1-2 saniye |
| Modlar'a (kip) bağlamak | Kip program çalıştıkça açıktır, öndekini bilmez |
