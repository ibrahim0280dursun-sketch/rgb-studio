# Telefondan fare, ekran ve modlar: tasarım

Tarih: 2026-12-22 · Durum: İbrahim onayladı; 1. adım 14.2'de yayınlandı, 2. adım 14.4'te yayınlandı, 3. adım yazıldı

## Amaç
Yataktan kalkmadan: bilgisayarı aç, oyunu başlat, ışıkları kapat, ikinci ekranda YouTube videosu seç ve tam ekran yap. Hepsi telefondan.

## Adımlar (her biri ayrı güncelleme)
1. **Alt menü + Fare.** Telefon sayfası bölümlere ayrılır: Fare, Işıklar, PC (fanlar, uyut / kapat, uygulama). Fare: dokunmatik yüzey
   (1 parmak gezdirme / tıklama, 2 parmak kaydırma / sağ tık), Sol / Sağ tık (basılı tutup sürükleme), ekran düğmeleri (imleci o ekrana götürür),
   klavye, "Oyuna dön" (tam ekran oyunu öne getirir).
2. **Ekran.** Ekran seç, sonra uygulama ya da site: o ekranda tam ekran açılır. YouTube hazır gelir, arama yazınca sonuçlar açılır.
3. **Modlar.** PC'de ve telefonda ayrı sayfa, tek liste. Modda: ışıklar (kapalı / olduğu gibi / şema), duvar kağıdı (ekran + siyah ya da renk),
   açılacaklar (uygulama ya da site + ekran). Oyun modu hazır gelir; yeniden dokununca önceki ışık ve duvar kağıdı döner.
   Işık efektlerinin "Modlar" başlığı "Efektler" olur.

## Kurallar
- Fare ve klavye PC'nin tam kontrolüdür: ayrı izin (`phone_mouse`, varsayılan kapalı), ev dışındaki kapıdan hiç çalışmaz.
- Bağlantı koparsa basılı kalan fare düğmesi kendiliğinden bırakılır.
- Sayfalar PC'den gelir: APK değişmez. Sayfada yalnızca hazır olan bölümler görünür (Ekran ve Mod kendi adımında eklenir).

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Var olan `POST /api/girdi`, aynı anda tek istek, aradaki hareketler birleşir (seçilen)** | Yeni bağlantı türü yok, sıra bozulmaz; hız ağın gidiş dönüşüne bağlı |
| WebSocket | Gecikmesi daha düşük, elle yazılacak protokol ya da yeni bağımlılık. Gecikme rahatsız ederse geçilir |
| Hazır uzaktan masaüstü | Ayrı uygulama ister, tema ve modlarla birleşmez |

## Bilinenler
- Ekranlar: 2560×1440 ana, üstünde 1920×1080. Wallpaper Engine Windows duvar kağıdını örter (3. adım: `zemin.py`, WE'nin de çizdiği kabuk penceresine düz renkli pencere koyar; WE ayarına dokunulmaz).
- Tek imleç / tek odak: ikinci ekrana tıklayınca oyun arka plana düşer; oyun kenarlıksız pencerede olmalı.
- Denenmedi: hile koruması telefondan gelen fareyi kabul ediyor mu. UAC penceresi (güvenli masaüstü) telefondan tıklanamaz.
