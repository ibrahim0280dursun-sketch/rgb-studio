# Ses motoru eklentisi (APO): tasarım ve aşamalar

Tarih: 2026-12-24 · Durum: İbrahim onayladı; 1-4. aşamalar bitti; 5. aşama (gerçek cihaz) büyük ölçüde denendi, açık kalanlar aşağıda.
Yerine geçeceği yol: `2026-12-24-ekolayzir-design.md` (boş çıkış).

## Amaç
Ekolayzır boş çıkış istemeden, gecikme eklemeden çalışsın. Kullanıcı yalnızca açar; ses hangi çıkıştaysa ona uygulanır.
Ek program yok: eklentiyi biz yazarız, RGB Studio kurar ve kaldırır.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Kendi ses eklentimiz (İbrahim seçti)** | Boş çıkış yok, gecikme neredeyse yok. Windows'un ses korumasını gevşetir, yönetici izni ister |
| Boş çıkışı program seçsin | Risksiz, ama boş çıkış ve ~80 ms gecikme kalır. Deneme başarısız olursa dönülecek yol |
| Sesi %1'e kısıp yakalamak | Çökünce bütün programlar kısık kalır |

## En büyük belirsizlik: Windows imzasız eklentiyi yükler mi?
- Eklentiler `audiodg.exe` içinde çalışır; Windows normalde yalnızca Microsoft imzalı olanı yükler.
  `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Audio\DisableProtectedAudioDG = 1` bu denetimi kapatır (Equalizer APO da bunu yapar).
- Kaynaklar çelişiyor: veyra 26200.8655'te artık çalışmadığını yazıyor; gibAudio (Aralık 2026) ve VolumeX bu ayarla dağıtılıyor;
  AuraDSP 24H2'de yüklenmediğini bildirmiş, sonra asıl nedenin kendi kodundaki hatalar olduğunu bulup çalıştırmış.
- Bu bilgisayar 26300. Cevabı ancak burada denemek verir: **1. aşama yalnızca bunu dener, öteki aşamalar ona bağlıdır.**

### 1. aşamanın sonucu (2026-12-24, 26300, LC27G5xT)
İmzasız eklenti `DisableProtectedAudioDG = 1` ve yeniden başlatmadan sonra **yüklendi**, deneme sesinin bütün blokları içinden geçti, audiodg çökmedi.
- `efx` (7. yuva): çalıştı, sürücünün 5 ve 6. yuvasına dokunmaz. Eski yuvalı çıkışlarda (Arctis, monitörler) bu kullanılacak.
- `mfx` (6. yuva): çalıştı ama sürücününkinin yerine geçer.
- `birlesik` (eski yuvalı çıkışa 13 / 14 eklemek): **yüklenmedi**. Realtek'te birleşik yuvalar zaten var; orada listeye eklemek 5. aşamada çalıştı.
- Geri alma: LC27'nin yuvaları birebir eski hâline döndü, kurulan kayıt ve klasörler silindi.

### 2. aşamanın sonucu (2026-12-24)
Bantlar, ön kısma, "Sesi yükselt", sınırlayıcı, ayar dosyası ve kendini kapatma yazıldı (`suzgec.h`, `eklenti.cpp`); GitHub'da sınandı; gerçek çıkıştaki sonuç 5. aşamada.
- Bantlar SVF süzgeç: biquad ile aynı eğri, ama ayar çalarken değişince cızırdamıyor.
- Örnek eğrilerde Python ile fark en çok 0,15 dB. Fark ön kısmadan: Python tepeyi pes seslerde seyrek noktalarla arıyor, bazı ayarlarda 0,28 dB'yi bulabilir; eklentininki gerçeğe daha yakın.
- 8 kanalda işlemcinin bir çekirdeğinin ~%2,4'ü, gecikme yok.
- Üç yarım kalan başlangıçtan sonra ses işlenmeden geçer. Yeniden denemek için sayaçlar sıfırlanır ve ses hizmeti yeniden başlar (3. aşama).
- Ses 1'in üstündeyken ekolayzır kapatılırsa sınırlayıcı seviye düşene kadar sürer.
- 3. aşama `ayar.bin`'i `durum.bin` gibi kurmalı ve `eklenti.h`'deki yazma kurallarına uymalı.

### 3 ve 4. aşamanın sonucu (2026-12-24)
Kurma, takma, geri alma, bekçi ve kart yazıldı; boş çıkış, dinleme ve yardımcı süreç koddan çıktı. Sahte kayıt defterinde sınandı, **gerçek ses ayarına hiç dokunulmadı**.
- İşi yönetici izniyle tek betik yapar: `program/dosyalar/ses_eklentisi/ses_eklentisi.ps1` (`kur`, `cikar`, `onar`). "Sesi onar" da onu kullanır, geri alma tek yerde.
- Kurarken bağlı ve gizli olmayan bütün çıkışlara takılır: çıkış değişince yeniden izin istenmez. Sonradan bağlanan çıkışta kart "Çıkışa tak" der.
- Birleşik yuvalı çıkışta (Realtek) `,15` listesinin sonuna eklenir. Gerçek cihazda 5. aşamada çalıştı.
- Yeniden başlatma gerekip gerekmediği, bilgisayar kapanınca silinen (volatile) `Bekliyor` anahtarından anlaşılır.
- Bekçi yalnızca eklenti kendini kapattıysa ya da ses motoru bir dakikada dörtten çok yeniden açıldıysa çıkarır. Ses çalarken nabız gelmiyorsa çıkarmaz, kart söyler: o durumda ses zaten olduğu gibi çalıyordur.
- Ayrı denetimden geçti. 5. aşamada bakılacaklar: hizmet durdurma dalları ilk kez çalışacak; kurulumla yeniden başlatma arasında ses sürüyor mu; Realtek'te eklenti yüklenmezse sürücününkiler çalışıyor mu; SteelSeries Sonar'ın sanal çıkışlarında 7. yuva dolu olduğundan takılmaz.

### 5. aşamanın sonucu (2026-12-24, 26300)
Eklenti Realtek Digital Output'a (`,15` listesinin sonu) ve Arctis Nova 4'e (7. yuva) RGB Studio'nun kendi koduyla kuruldu (`calistir("kur")`, karttan değil), bilgisayar yeniden başlatıldı. Kısık test sesiyle (125 Hz, 1 kHz, 8 kHz) çıkışın geri dinlemesinden ölçüldü.

| Deneme | Realtek | Arctis |
|---|---|---|
| Yeniden başlatınca yüklenme | Yüklendi, ses motoru çökmedi | Yüklendi, ses motoru çökmedi |
| 125 Hz −12, 8 kHz +6, "Sesi yükselt" açık | −12,0 / +5,9 dB | −12,0 / +6,0 dB |
| "Sesi yükselt" kapalı | Hepsi ~6 dB daha kısık (beklenen) | Aynı |
| Kapatınca | İlk hâline döndü | Ses olduğu gibi geçti |
| Sürücünün ekolayzırıyla birlikte | Sürücünün işlemesi sürüyor (kısık sesi ~32 dB yükseltti), bizimki üstüne ekleniyor. İbrahim: Realtek ekolayzırı yalnızca Digital Output'ta etkili (beklenen) | Realtek'inki bu çıkışa uygulanmaz |
| Uykudan sonra (birkaç saniyelik uyku) | Müzik çalarken bloklar kesintisiz işlendi; **bantlar ölçülmedi** | −12,0 / +6,0 dB, öncekiyle aynı |

- Bulunan ve düzeltilen hata: RGB Studio yönetici değilken kurulum başarılı olsa da "tamamlanamadı" diyordu, yöneticinin açtığı sonuç dosyası okunamıyordu (53eafc7).

**Doğrulanmadı:**
- Çalarken açma / kapama ve çıkış değiştirme sırasında cızırtı ya da kesilme (kulakla bakılacak; sonuç bildirilmedi).
- İki çıkışta farklı ayar varken geçiş: ayarlar çıkış başına saklanıyor, gerçek sesle dinlenmedi.
- "Eklentiyi kaldır" ve `Sesi onar.bat` bu kurulumda; geri alma gerçek cihazda yalnızca 1. aşamada, LC27'de denendi.
- Realtek'te uykudan sonra bant ölçümü, uzun uyku, kurulumla yeniden başlatma arasında sesin sürmesi, ses hizmetini durdurup açma dalları (kurulumdan sonra hizmetler çalışıyordu, ayrıca izlenmedi), eklenti yüklenmezse sürücününkilerin çalışması.
- Hile korumalı oyunlar (EasyAntiCheat) ve telif korumalı yayınlar.

## Bu bilgisayarda görülenler (2026-12-24, yalnızca okundu)
- `DisableProtectedAudioDG` kurulumdan önce yoktu (koruma açıktı; 5. aşamadan beri 1). Bellek bütünlüğü ve Akıllı Uygulama Denetimi kapalı.
- Çıkışların `FxProperties` anahtarına yöneticiler yazabiliyor: sahiplik almak gerekmiyor.
- Realtek Digital Output birleşik (composite) yuvaları kullanıyor (13, 14, 15); Arctis ve monitörler eski yuvaları (5, 6). İkisi de desteklenmeli.
- C++ derleyicisi yok: DLL GitHub Actions'ta derlenir (`kumanda.yml` gibi).

## Parçalar
1. **`ses-eklentisi/`** (C++, tek DLL, yalnızca Windows SDK): sesi işler.
   - 10 biquad + ön kısma + sınırlayıcı. Bugünkü eğriyle aynı (Q 1,41), her örnek hızında çalışır, gecikme eklemez.
   - Ses iş parçacığında dosya, kilit ve bellek ayırma yok. Ayar değişince kısa geçiş: tık çıkmaz.
   - Ayarı bir bellek eşlemeli dosyadan okur; aynı dosyaya "yüklendi, işliyor, son nabız" yazar.
   - COM birleştirme (aggregation) doğru yapılır ve sınanır: AuraDSP'de audiodg'yi çökerten buydu. CRT içine gömülür (`/MT`).
2. **`studio/ses_eklenti.py`**: kur, kaldır, çıkışa tak / çıkar, ayar yaz, durum oku.
   - DLL `C:\Program Files\RGB Studio Ses\` içinde durur: sistem hizmeti yüklediği için yalnızca yöneticinin yazabildiği yerde olmalı.
   - Ayar dosyası `C:\ProgramData\RGB Studio Ses\`: yalnızca sayılar taşır, eklenti hepsini sınırlar.
   - Çıkışın yuvasındaki eklentiler (Realtek, Windows) **silinmez**. Birleşik yuvada listeye eklenir, eski yuvada boş olan 7. yuvaya (`efx`) takılır.
3. **Ses kartı**: "Açık", çıkışın adı, bantlar, "Sesi yükselt", hazır ayarlar. "Boş çıkış" satırı yok.
   İlk açışta bir pencere ne değişeceğini söyler ve onay ister.

## Ses gitmesin
- Kurmadan önce değişecek her kayıt değeri yedeklenir; kaldırınca birebir geri yazılır.
- **Kendini kapatma:** eklenti her yüklenişte sayaç artırır, 10 sn sorunsuz çalışınca sıfırlar. Üst üste 3 yarım kalan yüklenişte sesi hiç dokunmadan geçirir.
- **Bekçi:** RGB Studio taktıktan sonra nabız gelmezse ya da ses hizmeti art arda düşerse eklentiyi çıkarır ve nedenini kartta yazar.
- **Elle kurtarma:** RGB Studio açılmasa da çalışan `Sesi onar.bat` her şeyi geri alır ve ses hizmetini yeniden başlatır.
- Program kaldırılırken eklenti de kaldırılır, `DisableProtectedAudioDG` eski hâline döner (başka bir program zaten 1 yapmışsa ona dokunulmaz).
- Sürücü ya da Windows güncellemesi eklentiyi silerse açılışta fark edilir, kart "yeniden tak" der.

## Kabul edilen bedeller
- Koruma kapalıyken bilgisayardaki **her** imzasız ses eklentisi yüklenebilir; korumalı ses isteyen bazı DRM'li içerikler çalmayabilir.
- Hile koruması: ekolayzır eklentisi yüzünden ceza bildirimi bulunamadı, garantisi de yok. Bu bilgisayarda EasyAntiCheat kurulu.
- Kurulum yönetici izni, büyük olasılıkla bir kez bilgisayarı yeniden başlatma ister.
- Sesi doğrudan aygıta veren programlar (özel kip, ASIO) etkilenmez.
- Akıllı Uygulama Denetimi açık bilgisayarlarda çalışmaz; kart bunu yazar.

## Aşamalar
| | İş | Biter sayılır |
|---|---|---|
| **1. Deneme** | Sese dokunmayan en küçük eklenti. Yalnızca **LC27G5xT**'ye takılır (sesi kullanılmıyor); Arctis ve Realtek'e dokunulmaz. Yedek ve `Sesi onar.bat` önce hazırlanır ve denenir | audiodg eklentiyi yükler, ses blokları içinden geçer, kaldırınca kayıtlar birebir eski hâline döner |
| **Karar** | Yüklenmezse bu yol kapanır, boş çıkışı programın seçtiği hâl bitirilir | |
| **2. Ses işleme** | Bantlar, ön kısma, sınırlayıcı, ayar dosyası, kendini kapatma; bilgisayarda ses çalmadan sınanır | Eğri bugünkü Python süzgeciyle 0,2 dB içinde aynı; çökme sayacı çalışır |
| **3. Kurma / takma** | `ses_eklenti.py`, iki yuva türü, yedek, bekçi, program kaldırma | Sahte kayıt defteriyle bütün geri alma yolları |
| **4. Kart** | Yeni yola bağlanır; boş çıkış, dinleme ve yardımcı süreç koddan çıkar | 26 test + ekran görüntüleri |
| **5. Gerçek cihaz** | Realtek ve Arctis: açma / kapama, geçiş, uyku, sürücünün kendi ekolayzırıyla birlikte | İbrahim dinler |

Ayrıntılı iş planı (dosya, imza, test) 1. aşamanın sonucuna göre yazılır.

## PR 87
Birleştirilmez. Dikey bantlar, hazır ayarlar, "Sesi yükselt" ve ayar biçimi korunur; ses yolu 4. aşamada bu dalda değişti. Birleştirme, 5. aşamada açık kalanlara bakıldıktan ve İbrahim onayladıktan sonra.
