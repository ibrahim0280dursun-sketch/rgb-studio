# Özellikler, açıklamalar ve renk uyumu: tasarım

Tarih: 2026-12-22 · Durum: İbrahim onayladı (renk kaynağı seçilebilir olacak)

## Amaç
RGB Studio başkasının bilgisayarında da o kişinin donanımına göre sade görünsün, gereksiz şey kurmasın.

## Adımlar (her biri ayrı güncelleme)
1. **Özellikler kartı, açıklamalar, Wallpaper Engine yoksa gizleme.** Planı: `../plans/2026-12-22-ozellikler-1.md`
2. **PawnIO gerekince.** Planı: `../plans/2026-12-22-ozellikler-2.md`. RAM ışıkları kutucuğu da bu adımda gelir.
3. **Renk uyumu.** Planı: `../plans/2026-12-22-ozellikler-3.md`. Kutucuğu da bu adımda gelir.

## 1. Özellikler (Sistem sayfası)
| Kategori | Kutucuklar |
|---|---|
| Işıklar | RAM ışıkları (2. adım), tuş tepkileri, şarkı modları |
| Donanım | Fan kontrolü, ses çıkışı, tuş atamaları |
| Masaüstü | Duvar kağıdı, görev çubuğu, renk uyumu (3. adım) |
| Kumanda | Modlar, telefon |
| Görünüm | Açıklamalar: Yazı / Soru işareti / Gizli |

- Kapatılan özellik gerçekten durur ve menüden, tepsiden, telefondan kalkar. Ayarları silinmez; açılınca kaldığı yerden sürer.
- Fan kontrolü kapanınca fanlar BIOS'a döner; dönemediyse kullanıcıya söylenir.
- Mevcut kullanıcıda ve yeni kurulumda bütün özellikler açıktır.
- Tuş tepkileri kapanınca kilit tuşu göstergesi ve kısayollar çalışmaya devam eder.
- Şarkı modu kullanılırken şarkı modları kapanırsa ışıklar Gökkuşağı dalgasına geçer; seçili mod silinmez.
- Işıklar, Cihazlar, Sunucu, Tema ve Sistem kapatılamaz.
- Kutucuk düzeyi özelliktir; tek tek küçük ayarlara kutucuk konmaz (Sistem sayfasını boğar).

**Açıklamalar:** varsayılan soru işareti (üzerine gelince ya da klavyeyle odaklanınca görünür). Hata, uyarı, durum yazısı ve alan etiketleri her zaman görünür.
Duvar kağıdı editörünün içi ve telefon sayfası kapsam dışıdır.

**Wallpaper Engine yoksa:** Duvar kağıdı sayfası ve Tema'daki Wallpaper Engine seçenekleri gizlenir. Özellikler'de "bulunamadı" yazar, klasör elle seçilebilir.
Sonradan kurulursa bir kez sorulur. Temaların geri kalanı ve Modlar'daki ekran karartma Wallpaper Engine istemez.

## 2. PawnIO
- PawnIO yalnızca RAM için değildir: bazı anakart ışıkları ve anakart fan kontrolü de kullanır.
- `kurulum.py` artık kendiliğinden kurmaz. İlk açılışta ışıklı RAM, anakart ışığı ve fan kontrolü sorulur; gerekiyorsa onayla (winget) kurulur.
- Kurulu olanlara dokunulmaz ve soru sorulmaz.
- RAM modeli (`Win32_PhysicalMemory`: üretici + parça no) saklanır; değişirse bir kez yeniden sorulur. Parça no ışık olup olmadığını söylemez, o yüzden tahmin edilmez.
- Özellikler'den ve PawnIO'yu bekleyen Fan sayfasından her zaman kurulabilir.

## 3. Renk uyumu
- Aç / kapa ve **kaynak seçimi**:
  - **Duvar kağıdı:** temanın vurgu renkleri ve görev çubuğu duvar kağıdına uyar.
  - **Tema:** görev çubuğu temanın vurgu rengine uyar. Duvar kağıdı değişmez: hazır videonun rengi değiştirilemez.
- Duvar kağıdının rengi: `project.json` > `schemecolor`, yoksa önizleme resmindeki baskın renk.
- İki ekranda farklı duvar kağıdı varsa ana ekranınki geçerlidir.
- Yalnızca `accent`, `accent2` ve `heading` değişir; yazı ve zemin rengine dokunulmaz, vurgu okunur parlaklığa çekilir.
- Tema dosyasına yazılmaz, gösterilirken üstüne bindirilir. Görev çubuğunun eski renkleri saklanır, kapatınca geri yazılır; saydamlık ve tür korunur (tam saydamsa uyum açıkken %25 renk verilir).
- RGB ışıklar kapsam dışıdır.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Tek "kapalı özellikler" listesi, her özelliğin kendi durdurma noktası (seçilen)** | Yeni özellik eski kullanıcıda kendiliğinden açık gelir; ayarlar korunur |
| Yalnızca sayfayı gizlemek | Az iş, ama özellik arkada çalışmayı sürdürür |
| Her ayara kutucuk | En ayrıntılısı, ama Sistem sayfası kullanılamaz hâle gelir |

## Bilinenler
- Açık duvar kağıdı WE'nin `config.json`'ında: `<kullanıcı>.general.wallpaperconfig.selectedwallpapers.Monitor0 / Monitor1.file`. İbrahim'in 22 duvar kağıdının 19'unda `schemecolor` var.
- RAM modeli İbrahim'in bilgisayarında PawnIO'suz okunabiliyor (denendi).
- Denenmedi: `Monitor0` her zaman ana ekran mı, WE dosyayı duvar kağıdı değişince hemen mi yazıyor, PawnIO kurulduktan sonra OpenRGB'yi yeniden başlatmak yetiyor mu.
