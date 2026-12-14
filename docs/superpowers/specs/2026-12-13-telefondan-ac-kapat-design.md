# Bilgisayarı telefondan açıp kapatma ve sesle uyandırma: plan

Tarih: 2026-12-13 · Durum: 2. ve 3. adım 13.21'de yapıldı (ses kısayolu hariç); donanım denemesi (1. adım) bekliyor

## Kısa cevap
- **Kapatma / uyutma kolay:** RGB Studio açıkken telefon sayfasına düğme eklenir.
- **Açma, telefon sayfasından yapılamaz:** sayfayı bilgisayarın kendisi sunuyor, kapalıyken sayfa da yok. Üstelik tarayıcı,
  bilgisayarı uyandıran ağ paketini (Wake-on-LAN, UDP) gönderemez. Telefonda küçük bir uygulama gerekir.
- **Sesle uyandırma**, o uygulamanın üstüne gelir: "Hey Google" telefonda kısayolu çalıştırır, kısayol paketi gönderir.

## Bu bilgisayarda bakılanlar (2026-12-13)
- Bağlantı kablolu: Realtek Gaming 2.5GbE. Ağdan uyandırma için en uygun durum (Wi-Fi'da güvenilir değildir).
- S3 uyku ve hazırda bekletme var; hızlı başlatma kapalı (açık olsaydı tam kapalıyken uyandırmayı bozabilirdi).
- **Bakılmadı:** BIOS'ta ağdan uyandırma açık mı, sürücüde "Sihirli Paketle Uyandır" açık mı, paket gerçekten uyandırıyor mu.

## Yaklaşımlar (açma)
| Yol | Artısı | Eksisi |
|---|---|---|
| **1. Planlanan Android uygulaması paketi yollar (öneri)** | Ek cihaz yok; ses kısayolu da buraya eklenir | Yalnızca ev Wi-Fi'ında; uygulamanın yazılması gerek |
| 2. Hazır bir Wake-on-LAN uygulaması | Bugün denenebilir, kod yok | RGB Studio'dan ayrı ikinci uygulama |
| 3. Evde hep açık bir cihaz (Raspberry Pi, modem) | Sayfa hep açılır, dışarıdan da kurulabilir | Ek cihaz ve bakım |
| 4. Akıllı priz + BIOS "elektrik gelince aç" | Google Home ile sesle hazır çalışır | Priz gerekir; açık bilgisayarın elektriğini yanlışlıkla kesme riski. Önerilmez |

Öneri: önce 2 ile donanımı dene (yarım saat), çalışırsa 1'i yaz.

## Adımlar
### 1. Donanım denemesi (kod yok, İbrahim yapar)
1. BIOS (Gigabyte B550 AORUS ELITE V2): "Wake on LAN" / "PCIe ile uyandırma" açık, "ErP" kapalı.
2. Aygıt Yöneticisi > Realtek kartı > Güç Yönetimi: "Bu aygıt bilgisayarı uyandırabilsin" ve "yalnızca sihirli paket".
   Gelişmiş sekmesi: "Wake on Magic Packet" ve "Shutdown Wake-On-Lan" açık.
3. Hazır bir uygulamayla önce uykudan, sonra tam kapalıyken uyandırmayı dene. Yalnızca uykudan çalışırsa düğme "Uyut" olur, "Kapat" ikinci sırada kalır.

### 2. Kapat / uyut düğmeleri (küçük iş, RGB Studio)
- `Kopru.bilgisayar(eylem)`: `uyut`, `kapat`, `yeniden_baslat`, `iptal`; `telefon.IZINLI`'ye tek ad eklenir.
- Kapatma `shutdown /s /t 30`: telefonda 30 saniyelik geri sayım ve "İptal". Zorla kapatma (`/f`) yok: kaydedilmemiş belge Windows'u durdurur.
- Ayrı izin: Sistem sayfasında "Telefon bilgisayarı kapatabilsin", varsayılan **kapalı**. Bugün telefon anahtarını ele geçiren biri yalnızca ışıkları değiştirebilir; bu özellikle bilgisayarı da kapatabilir. Bağlantı şifresiz HTTP olduğu için izin bilerek açılmalı.
- Telefonda onay sorulur. Test: sahte komutla izin kapalıyken reddi, iptali ve zorla bayrağının olmadığını dener.

### 3. Android uygulaması (mevcut plana ek)
`2026-12-08-telefon-kumanda-design.md`'deki ince kabuğa eklenenler:
- Eşleşirken bilgisayarın ağ kartı adresini (MAC) ve yayın adresini saklar.
- Bilgisayara ulaşılamıyorsa "Bilgisayarı aç" düğmesi: sihirli paketi UDP 9'a üç kez yollar, 60 saniye boyunca bilgisayarı arar, bulunca kumandayı açar.
- Uygulama bilgisayarı UDP ile kendisi bulduğu için IP değişme sorunu da kalmaz.

### 4. Ses
- Uygulama iki kısayol sunar: "Bilgisayarı aç", "Bilgisayarı kapat".
- Google Asistan / Gemini'de kişisel rutin: "bilgisayarımı uyandır" → uygulama kısayolu. Bu eşlemenin Türkçede ve Gemini'de çalıştığı **doğrulanmadı**; 3. adımdan önce boş bir deneme uygulamasıyla bakılacak.
- Çalışmazsa yedek: ana ekran widget'ı ya da Hızlı Ayarlar kutucuğu (tek dokunuş).
- Bilgisayarın mikrofonunu dinleyen komut uyandırmada işe yaramaz: kapalı bilgisayar dinleyemez.

## Kapsam dışı
Ev dışından açma (VPN ya da hep açık cihaz ister), iOS, parola ekranını telefondan geçme.

## İbrahim'in kararı gerekenler
1. 1. adımdaki denemenin sonucu: uykudan mı, tam kapalıyken de mi uyanıyor?
2. Yalnızca evdeki Wi-Fi yeterli mi? (Plan bunu varsayar.)
