# Canlı efekt vitrini (İbrahim 2026-12-26'da onayladı)

**Neden:** 100'den fazla efekt adından anlaşılmıyor; denemeden ne yaptığı görülsün.

**Ne:** Işıklar > Efektler'deki yazı listesi, hareketli önizlemeli kartlar olur. Gruplar: Sakin, Enerjik, Oyun, Müzik; Favoriler ve
Modlarım üstte kalır. Arama, favori, cihaza özel mod ve bölüm katlama aynen çalışır. Müzik kartları örnek bir ritimle oynar.

**Yaklaşımlar**
- Seçilen: Python efektin kendi koduyla 5 saniyelik döngüyü bir kez hesaplar, sayfa oynatır. Işıktaki görüntüyle aynı, boşta yük yok.
- Efektleri JavaScript'te yeniden yazmak: iki kopya kod, zamanla ayrışır.
- Her kareyi Python'dan canlı almak: sayfa açıkken sürekli işlemci.
- Hazır GIF / video: paletini ve hızını göstermez, dosyayı büyütür.

**Kurallar:** yalnızca görünen kartlar istenir ve oynar; sayfa kapanınca / uyuyunca durur; Windows'ta animasyonlar kapalıysa kart
durağandır. Palet, hız ve kendi modun ayarı önizlemeye yansır. Kartlar aynı boydadır. Yeni efekt gruba yazılmazsa test düşer.

**Kapsam dışı:** topluluk galerisi, telefonda önizleme (telefon yalnızca yeni grup adlarını görür).
