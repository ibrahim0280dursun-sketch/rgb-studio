# Ekolayzır 3: doğru bantlar, Ses gücü, canlı çubuklar

Tarih: 2026-12-26 · Durum: İbrahim onayladı ("a b c yapalım d kalsın"). D (Arctis Nova 4'e özel hazır ayar) yapılmadı.
Öncesi: `2026-12-24-ekolayzir-2-design.md`, `2026-12-24-ses-eklentisi-design.md`

## Sorun
- Komşu süzgeçler birbirini yükseltiyordu: bütün kaydırıcılar +12'deyken ses bantlarda +15 ile +31 dB arası artıyordu (hesap).
- Fazlalık, tepeyi bir anda kısan sınırlayıcıya yükleniyordu. Sesin miktarı ayrıca seçilemiyordu.

## Yaklaşımlar (bantlar)
| Yol | Sonuç |
|---|---|
| **Süzgeç kazançlarını Python'da çözmek (seçildi)** | Süzgeçler aynı kalır; her bant tam kaydırıcı kadar. Kazanç sınırı ±24 olduğundan eklenti yenilenir |
| Dar süzgeçler | Üst üste binme azalır ama bitmez, bantların arası dalgalanır |
| Bütün kaydırıcıları kısmak | Basit, ama tek bant açıkken yanlış olur |

## Bantlar
- `ekolayzir.filtre`: kaydırıcı -> süzgeç kazancı, 20 adımlık yineleme. Hazır ayarlarda fark 0,1 dB'nin altında.
- Sınır: komşuları tam ters uçta (+12 / -12) olan bant ~6 dB eksik kalabilir. Hesap 48 kHz varsayar.
- "Dolgun bas" aynı biçimi yeni ölçüyle verir.

## Ses gücü
- Çıkış başına -12..+12 dB (`eq.guc`), "Sesi yükselt"in yerine. Bantlar kendiliğinden kısılmaz.
- Eski ayar: bantlar aynen kalır, eski sesin fazlası ya da eksiği Ses gücü'ne geçer (`_eski_guc`, ±12'ye sığdığı kadar).
- Sınırlayıcı 1,5 ms ileriye bakar, tek vuruştan 0,1 sn'de, sürekli yüksek sesten 0,4 sn'de bırakır. Prototipte +12 dB'de bozulma ~30 dB azaldı.
- Ekolayzır düzken ses bit bit aynı ve gecikmesiz geçer; açılıp kapanırken gecikme 50 ms'de karışarak girer / çıkar.

## `ayar.bin`
- Eski alanlar aynen yazılır: yenilenmemiş eklenti sesi değiştirmez, kart "Yenile" der. Arkasına `yeni`, `guc[16]`, `suzgec[16][19]` eklendi.

## Canlı çubuklar
- `AUDIO.canli`: ses çıkışını dinler (ekolayzırdan sonraki ses), yalnızca kart açıkken; son sorudan 1,5 sn sonra durur. "Hareketi azalt" açıksa çubuk yok.
