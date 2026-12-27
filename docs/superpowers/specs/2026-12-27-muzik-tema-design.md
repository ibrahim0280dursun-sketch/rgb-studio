# Müzik widget'ı: uygulama teması, şarkı rengi, video kapağı

İbrahim 2026-12-27'de çizimler üzerinden onayladı.

**Amaç:** Yatay ızgaradaki müzik widget'ı çalan uygulamaya benzesin, şarkı değişirken başlık kaymasın.

**Kararlar (İbrahim):**
- Hepsi seçmeli, widget eklenirken seçilir, kapalı gelir: `tema`, `sarki_renk`, `video`.
- Tema ve şarkı rengi üst üste biner: üstte şarkı rengi, aşağı doğru uygulamanın siyahı.
- Oynat düğmesi: Spotify yeşil, YouTube Music kırmızı, YouTube videosu beyaz (kırmızı ilerleme çizgisiyle).
- Normal YouTube videosunda kapak bütün widget'ı kaplar, söz gösterilmez (`video` açıksa).
- `son_kapak` (seçmeli): şarkı ya da video kapanınca, yenisi çalana dek son kapak ve görünüm kalır; başka uygulamadaki duraklatılmış parça yerine geçmez.
- Sözler ortalı. Başlık kayması hata olduğu için ayara bağlı değil: resmin yeri hep ayrılır.

**Yaklaşımlar:** Spotify / YouTube API'si (kesin renk, ama hesap ve anahtar ister) yerine Windows'un medya oturumu seçildi: Spotify uygulama
kimliğinden, YouTube ile YouTube Music pencere başlığı ve albüm bilgisinden ayrılır; renk şarkının resminden çıkar.

**Sınır:** Tarayıcıda sekme arkadayken site görünmez; o tarayıcının son bilinen kaynağı sürer.
