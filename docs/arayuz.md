# RGB Studio: arayüz (HTML, pencere)

> Bütününü okuma. Konular: `grep -n '^## ' docs/arayuz.md`. Tek konu: `awk '/^#/{p=/başlıktan bir söz/}p' docs/arayuz.md`.

## Arayüz dosyaları
- `program/dosyalar/arayuz/`: `index.html`,
- `ortak.css` (Finans Studio ile birebir aynı ortak görünüm: renkler, düğmeler, girişler, kartlar; başında tasarım kuralları. Birinde değişince ötekine kopyala: `finans-studio/app/arayuz/`; `ortak_test` denetler),
- `stil.css` (yalnızca RGB Studio'ya özgü kurallar),
- `cizim.css` (temadan seçilen kart ve başlık çizimleri, başlığın yeri, yazı büyüklüğü / kalınlığı / italik; renk yazılmaz, telefon da kullanır),
- `hareket.css` + `hareket.js` (bütün animasyonlar; telefon sayfası ve Android uygulamasının açılış ekranı da kullanır: "Animasyonlar" konusu),
- `ortak.js` (yine Finans Studio ile birebir aynı: "?" açıklamaları `ipucu`, başlığından kapanan paneller `katBagla` (ayar `katli_paneller`, köprüde `katla`; kapanmasın istenen panel `hep-acik` sınıfı alır), arama `aramaKur` / `panelAc`),
- `gorunum.js` (temayı sayfaya uygular: `gorunumYaz`; kullanıcının yapıştırdığı düğme tasarımını ayıklar ve giydirir: `dugmeAyikla` (CSS süzgeci), `kendiKur` (düğmeyi izinli öğelerle yeniden kurar), `kendiYaz`, `.kendisiz` içi hiç değişmez; telefon sayfası da kullanır),
- `kopru.js` (kabuk, aramada çıkanların listesi `ARAMA` ve ortak parçalar:
  - `el`, `kart`, `aciklama` (hep görünür: hata, durum, alan etiketi), `ipucu` (özelliği anlatan yazı: ayar `ipucu`ya göre yazı / "?" / gizli; "?" en yakın başlığa kendiliğinden eklenir; HTML'de `class="aciklama not"`),
  - `dugme`, `secenekler` ve `esit` (eşit genişlikte), `doldur` (sayısı değişen eşit kutular: her satır genişliği doldurur, sağda boşluk kalmaz), `pencereAc`, `kaydirici`, `renkListesi`, `renkGirisi` (renk karesi) / `renkSec` (onaylı renk seçici penceresi, görünürlük de seçilir: `#rrggbbaa` dönebilir; ışık rengi `isikRengi` ile parlaklığa çevrilir; duvar kağıdı editörü de `parent.renkSec` ile bunu açar),
  - `gizliPanel` (gizlenenler)...),
- `sayfalar/<ad>.html` + `.js`.

## Animasyonlar (15.00)
- Seçimler temada: `tema.ANIM` (8 yer: hareketler ve varsayılan `{h, t, ms, e}`), `TURLER`, `EGRILER`; sayfaya özel olanlar `anim_sayfa`. `Kopru._gorunum` sayfaya `[hareket, tür, ms, eğri CSS'i]` yollar, `hareketYaz` saklar.
- Adları `hareket.js`'te (`HAREKET`, `TUR`), çizimleri `hareket.css`'te: `gs-` sayfa geçişi (`-y` yeni, `-e` eski sayfa), `gi-` tek öğe, `ga-` / `gp-` program açılışı (gövde / üstteki katman), `gt-` tür. Yeni hareket üçüne birden yazılır; eksik kalırsa `arayuz_test` düşer.
- Sayfa geçişi `sayfaGecis` (View Transitions). Sayfanın zemini saydamdır, arka plan yerinde durur: yeni sayfayı kesen her hareket eskisini de tersinden keser, yoksa yazılar üst üste biner. `view-transition-name` yalnızca geçiş boyunca verilir: durdukça kartların bulanıklığı çizilmez. Geçiş sürerken ekran bir görüntüdür, tıklama köke (`html`) düşer (`pointer-events: none` yetmez): `hareket.js` geçişi kesip tıklamayı o noktadaki öğeye verir.
- Tek öğe `gir(öğe, yer)` / `cik(öğe, yer)`; pencere kapanışı `pencereGitsin`. Animasyon hiçbir işi bekletmez: sonuç hemen döner, süre dolunca öğe kendi hâline döner.
- Program açılışı / kapanışı `acilisOynat(oran)` / `kapanisOynat()`; çerçeveyi `Pencere._solma` (`Form.Opacity`) belirtir ve soldurur. Süreyi Python sayar (`_kapanis`): takılan sayfa pencereyi açık tutamaz. Windows kapanırken ve güncelleme yeniden başlatırken oynamaz.
- Animasyondan sonra `AllowTransparency` kapatılır: katmanlı pencere yavaş çizilir.
- Tarayıcıda yarı yolda durdurup bakmak için: `document.getAnimations().forEach(a => { a.pause(); a.currentTime = ... })`.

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
