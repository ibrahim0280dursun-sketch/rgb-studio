# RGB Studio: arayüz (HTML, pencere)

> Bütününü okuma. Konular: `grep -n '^## ' docs/arayuz.md`. Tek konu: `awk '/^#/{p=/başlıktan bir söz/}p' docs/arayuz.md`.

## Arayüz dosyaları
- `program/dosyalar/arayuz/`: `index.html`,
- `ortak.css` (Finans Studio ile birebir aynı ortak görünüm: renkler, düğmeler, girişler, kartlar; başında tasarım kuralları. Birinde değişince ötekine kopyala: `finans-studio/app/arayuz/`; `ortak_test` denetler),
- `stil.css` (yalnızca RGB Studio'ya özgü kurallar),
- `ortak.js` (yine Finans Studio ile birebir aynı: "?" açıklamaları `ipucu`, başlığından kapanan paneller `katBagla` (ayar `katli_paneller`, köprüde `katla`; kapanmasın istenen panel `hep-acik` sınıfı alır), arama `aramaKur` / `panelAc`),
- `gorunum.js` (temayı sayfaya uygular: `gorunumYaz`; kullanıcının yapıştırdığı düğme tasarımını ayıklar ve giydirir: `dugmeAyikla` (CSS süzgeci), `kendiKur` (düğmeyi izinli öğelerle yeniden kurar), `kendiYaz`, `.kendisiz` içi hiç değişmez; telefon sayfası da kullanır),
- `kopru.js` (kabuk, aramada çıkanların listesi `ARAMA` ve ortak parçalar:
  - `el`, `kart`, `aciklama` (hep görünür: hata, durum, alan etiketi), `ipucu` (özelliği anlatan yazı: ayar `ipucu`ya göre yazı / "?" / gizli; "?" en yakın başlığa kendiliğinden eklenir; HTML'de `class="aciklama not"`),
  - `dugme`, `secenekler` ve `esit` (eşit genişlikte), `doldur` (sayısı değişen eşit kutular: her satır genişliği doldurur, sağda boşluk kalmaz), `pencereAc`, `kaydirici`, `renkListesi`, `renkGirisi` (renk karesi) / `renkSec` (onaylı renk seçici penceresi, görünürlük de seçilir: `#rrggbbaa` dönebilir; ışık rengi `isikRengi` ile parlaklığa çevrilir; duvar kağıdı editörü de `parent.renkSec` ile bunu açar),
  - `gizliPanel` (gizlenenler)...),
- `sayfalar/<ad>.html` + `.js`.

## İlk açılış
- `karsilama.js` (hiç ayar dosyası yokken `load_settings` ayar `karsilama`yı açar; `Kopru.karsilama_bitti` kapatır).
- Denemek için `arayuz_dene.py` sayfasında konsoldan `await betikYukle("karsilama.js"); karsilama()`.

## Eski Tkinter arayüzü
- Eski Tkinter arayüzü kaldırıldı (git geçmişinde: v13.23 ve öncesi).
- tkinter yalnızca pencere açılmadan önceki soru / hata kutularında (`baslat._kutu`, `kayit.report_crash`) ve `damlalik.py`'de kalır; `kurulum.py`'deki Tcl ayarı bu yüzden gerekli.

## pywebview / WebView2 yoksa
- Güncelleme zip'i paket kurmaz: pywebview yoksa `baslat._paket_kur` sorup kurar; pencere açılamazsa (`WebView2`) neden kutuda yazılır.

## Pencerenin portu ve önbellek
- Pencere her açılışta yeni bir porttan açılır (`pencere.run`): sabit adreste WebView2 güncellemeden önceki `stil.css` / `kopru.js`'i önbellekten gösteriyordu.
- Eski portların önbelleği açılışta silinir.

## Gizli pencere
- Gizli pencerede (14.44) `evaluate_js` çağırma: uyuyan sayfa uyanana kadar bekler, olay döngüsü durur; `yolla(tür, js)` kullan.
- WinForms, pencere gizlenince WebView2 denetimine haber vermez: denetim pencereden önce gizlenmezse sayfa çizmeyi sürdürür ve `TrySuspendAsync` hata verir.
