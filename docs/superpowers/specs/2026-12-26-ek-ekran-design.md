# Ek ekran: telefon bilgisayarın üçüncü monitörü

İbrahim 2026-12-26'da istedi, tasarımı sohbette onayladı, sürücü denemesinden sonra "yazmaya başla" dedi.

## Amaç
Android uygulamasında "Ek ekran"a basınca Windows'ta gerçek bir monitör açılır; ona sürüklenen pencere telefonda görünür.

## Kararlar
- Ekranı Windows'a [Virtual Display Driver](https://github.com/VirtualDrivers/Virtual-Display-Driver) 26.12.3 (MIT, imzalı) gösterir.
  Dosyaları `dosyalar/ek_ekran/` ile gelir; Sistem > Ek ekran kartından, onayla kurulur. Program kaldırılınca kalkar.
- Görüntüyü `studio/ekran_yayin.py` yakalar ve ekran kartında H.264'e çevirir (2026-12-27; öncesinde inen FFmpeg yapıyordu, İbrahim kaldırmamızı istedi).
  Aynı 1560 x 720 kayan yazı denemesinde FFmpeg ile eş kalite ve boyut (SSIM 0,944 / 0,941), kodlama ~2 ms.
- Dokunmak tıklama, sürüklemek fareyle sürükleme, iki parmak kaydırma, uzun basmak sağ tıklama. İzin: var olan `phone_mouse`.
- Telefon çıkınca ya da bağlantı kopunca ekran kapanır, pencereler öteki ekranlara döner. Program çökerse bir sonraki açılışta kapatılır.
- Aynı anda tek telefon. Yalnızca ev ağı ve Android uygulaması. Ses gitmez.
- Kısa kenar 720 (benim kararım): telefonun küçük ekranında yazılar okunsun. En-boy oranı telefonunkidir.

## Yaklaşımlar
1. **FFmpeg + yeni APK (seçildi):** akıcı, işlemci yükü az; ~120 MB indirme ister.
2. Art arda JPEG: tarayıcıda da çalışır; takılır, ağı ve işlemciyi yorar.
3. spacedesk gibi hazır uygulama: telefonda ikinci uygulama istenmiyor.

## Deneme sonucu (2026-12-26, RTX 4060 Ti, iki monitör)
Kurulum yeniden başlatma istemedi; 60 kare/sn, atlanan yok, tek çekirdeğin ~%4'ü; ekran kapanınca düzen birebir geri geldi.

## Bağlantı (`POST /ekran?en=..&boy=..`, `X-Anahtar`)
- Bilgisayar → telefon: 4 bayt boy, 1 bayt tür (0 video: Annex B H.264 karesi, 1 yazı: gösterilecek hata), veri.
- Telefon → bilgisayar: 2 bayt boy, `fare.py` olaylarının JSON listesi; boy 0 = bir kare alındı.
  `["p", x, y]` (0..65535, ekranın kesri) bilgisayarda o monitörün pikseline çevrilir.
- `SINIR` kareden çoğu onaysızsa telefon yetişene kadar beklenir ve yakalama baştan başlar (ilk kare anahtar karedir): yavaş ağda gecikme birikmez.

## Klavye (İbrahim aynı gün istedi: "bir buton olsun, klavye açılsın, süzülebilsin, büyütüp küçültebileyim")
- Uygulamanın kendi klavyesi (`Klavye.java`). Android'in klavyesi seçilmedi: süzülmesi ve boyu telefona bağlı, Ctrl / Alt / F tuşları yok.
- Tuş tarama koduyla gider (`["c", "sc:1D+sc:2E"]`), yazıları bilgisayar yanıtın `X-Tuslar` başlığında yollar; başlık yoksa (eski program) düğme çıkmaz.
- Altta yapışık açılır, çubuğundan sürüklenince süzülür; yeri ve boyu telefonda saklanır.

## Yapılmayacaklar
Ses, ev dışından kullanım, iPhone, dik kullanım, ekran yansıtma, HDR.

# Plan
Yürütme: bu oturumda, sırayla.

1. `studio/ek_ekran.py` (sürücüyü aç / kapat, `flv_kareler`, `EkEkran.ac / kareler / onay / kapat / kes / durdur`), `ek_ekran/ek_ekran.ps1`
   (`kur` / `kaldir`), `telefon.py` `_ekran_kanali`, `fare.py` `["m", x, y]`. Test: `telefon_test.py` (kare ayırma, geride kalınca atlama,
   anahtar, ikinci telefon 409, tünelde 403, dokunuş çevirme, izin yoksa yazı).
2. `android/…/EkEkran.java`, `MainActivity` `Kabuk.ekEkran()`, sürüm 2.9 / 12. Derleme: GitHub `kumanda.yml`.
3. `kopru_telefon.py` `ek_ekran / ek_ekran_kur / ek_ekran_kes`, Sistem kartı, telefonda PC > Ek ekran, `kaldirma.py`. Test: `kurulum_test.py`.
4. Gerçek sürücüyle uçtan uca deneme (telefon yerine Python istemcisi), bütün testler, `CLAUDE.md`, `CHANGELOG.md`, PR.

## Gözden kaçabilecekler
Aynı telefonun hemen yeniden bağlanması; program yayın sırasında kapanması; izin ekranında (UAC) yakalamanın düşmesi; sürücünün
başka bir programla kurulu olması; telefon dokunmayı bırakmadan bağlantının kopması (`BIRAK_SN` düğmeyi bırakır).
