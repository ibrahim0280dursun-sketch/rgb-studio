# Izgara, ses girişi, duvar kağıdı ve tema (İbrahim, 2026-12-27)

Hepsi tek PR ve tek sürümde çıkar. Her satır İbrahim'in isteği; bitince kutusu işaretlenir.
Kollar yan yana yürür, `claude/izgara-ve-tasarimlar` dalında birleşir.

## Kol 1: telefon tuş ızgarası (`claude/izgara-ve-tasarimlar`)
- [ ] 1. "Işık efekti" tuşu (ör. Ekran rengi) gerçekten efekti değiştirsin
- [ ] 2. "Parlaklık" tuşları (ör. 30 ve 80) parlaklığı değiştirsin
- [ ] 3. Uyut / Kapat tuşunda onay (ayardan açılıp kapanır), zamanlayıcı, zamanlayıcının iptali
- [ ] 4. Sayfalar arasında sonsuz kaydırma (ayardan açılıp kapanır)
- [ ] 5. Son sayfa her zaman boş (n + 1): bir şey eklenince n'e katılır, arkasına yeni boş sayfa gelir
- [ ] 6. Ekleme penceresinin ilk adımı: Butonlar, Kaydırıcılar, Widgetlar
- [ ] 7. Parlaklık kaydırıcısı çalışsın; tuş ve kaydırıcıda hangi cihaz / grup / şemayı yönettiği seçilsin
- [ ] 8. Uygulama sesi tek kaydırıcı olsun, hangi uygulama olduğu içinden seçilsin
- [ ] 9. Fan kaydırıcısı: dokununca sıfıra alsın; bir, birden fazla ya da bütün fanlar seçilebilsin
- [ ] 10. Tuş / widget eklerken Android'in geri / anasayfa düğmeleri hiç çıkmasın, düzen kaymasın
- [ ] 11. Sıcaklık widget'ı: değerler ve sıraları seçilsin; tek sayıda ortalansın, çiftte eşli insin
- [ ] 12. Fan widget'ı: 11 ile aynı
- [ ] 13. Sistem yükü widget'ı: 11 ile aynı
- [ ] 14. Tuşu yan sayfaya taşırken ekran kenarındaki alan daha geniş olsun
- [ ] 15. Ses çıkışı gibi ses girişi de telefondan değişsin; tuşları olsun
- [ ] 16. Ses girişi ve ses çıkışı widget'ları: doğrudan widget'tan değişsin
- [ ] 17. Güç panelindeki zamanlayıcı üstteki düğmeleri yinelemesin, sayfa sadeleşsin

## Kol 2: bilgisayarda ses girişi, durum yazısı, sürüm notları (`claude/ses-girisi`)
- [ ] 18. Kulaklık açılınca ses çıkışıyla birlikte ses girişi de değişsin
- [ ] 27. Sol alttaki "şeması yüklendi" yazısı bir süre sonra bağlı cihaz sayısına dönsün
- [ ] 28. Sürüm notları sayfası; yalnızca Sistem sayfasındaki "Sürüm notları" düğmesiyle açılsın

## Kol 3: duvar kağıdı düzeni (`claude/duvar-duzen`)
- [ ] 19. Ek ekran takılınca en yakın üç ekranlı düzene, çıkınca iki ekranlıya geçsin
- [ ] 20. "Kütüphaneden seç"te RGB Studio'da yapılanlar ayrı sekmede; önizlemeleri oluşsun

## Kol 4: duvar kağıdı modelleri (`claude/duvar-modeller`)
- [ ] 21. Daha çok saat, tarih, müzik kartı ve ses çubuğu modeli
- [ ] 22. Yazı ve eklenen resim için daha çok özellik
- [ ] 23. Daha çok hava efekti

## Kol 5: tema (`claude/tema-tasarimlar`)
- [ ] 24. Düğmede üzerine gelince 5, tıklayınca 5 yeni tasarım
- [ ] 25. Kaydırıcı için 6 yeni tasarım
- [ ] 26. Kullanıcı HTML / CSS ile kendi düğmesini eklesin, seçsin, ayarlardan özelleştirsin

## Durum (kaldığı yer)
- Kol 1: telefon sayfası, sunucu tarafı ve Android değişikliği (2.18, versionCode 21) yazıldı; bu dalda. Kol 2 ve Kol 3 bu dala birleştirildi.
- Kalan, Kol 1: zamanlayıcı kurulunca tuşun yanması ve "Ses girişi" tuşu tarayıcıda yeniden denenecek (deneme sunucusunun ses_giris'i sahte, seçimi değiştirmiyor); widget ölçümü (`arayuz_olc.py telefon`) son CSS'ten sonra yeniden; kenar sürükleme gözle; `isik_tusu` / hedef / `_parlaklik_ver` için kalıcı test; imzalı APK (kumanda.yml).
- Kalan, hepsi: `claude/duvar-modeller` ve `claude/tema-tasarimlar` birleştirme, bütün testler, CLAUDE.md + `notlar/izgara-ve-tasarimlar.md`, ortak.css / ortak.js Finans Studio'ya, PR, yayın, klasör temizliği.
