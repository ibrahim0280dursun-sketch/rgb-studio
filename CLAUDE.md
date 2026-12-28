# RGB Studio: Claude için çalışma kuralları ve kod haritası

> Bu dosya her oturumda otomatik okunur. Amaç: **kodun tamamını bir daha okumamak.** Ayrıntı `docs/` belgelerindedir; onların da bütününü okuma.
> Ayrıntılı proje geçmişi, donanım bilgisi ve öğrenilen dersler için `PROJE NOTLARI.md` dosyasına bak.

## Hangi iş için nereye bakılır
| İş | Belge |
|---|---|
| Hangi dosya, hangi işlev (`studio/` modülleri, önemli adlar) | `docs/harita.md` |
| Telefon sayfası, tuş ızgarası (`deste`), widget, Android uygulaması, eşleşme, tünel | `docs/telefon.md` |
| Masaüstü arayüzü: ortak parçalar (`ortak.js`, `kopru.js`, `gorunum.js`), ilk açılış, pencere / WebView2 | `docs/arayuz.md` |
| Yeni efekt, mod, ayar, kart, sayfa, özellik; motor, kilit ve kısayol tuşları; kurulum, kaldırma, zip, sürüm; test ayrıntısı | `docs/isler.md` |

- Dosyayı bul: `grep -n "kelime" docs/harita.md` (tek dosya: `grep -n '^| `fan.py`' docs/harita.md`). Bulamazsan: `grep -rn "kelime" docs/*.md`.
- Konuyu oku: `grep -n '^## ' docs/isler.md` başlıkları verir, `awk '/^#/{p=/Yeni ayar/}p' docs/isler.md` yalnızca o konuyu.
- İşe başlamadan önce o işin başlığına bak: tuzaklar orada yazar. Yeni bilgi de bu dosyaya değil, konusunun belgesine yazılır.

## Kullanımı az tutma kuralları (önce bunlar)
1. Kod `program/dosyalar/studio/` içinde 60 küçük dosyada. **Sadece işle ilgili dosyayı (ya da dosyaları) oku.**
   Dosyayı `docs/harita.md`'de `grep` ile bul. Dosya büyükse `grep -n "def _fonksiyon_adı"` ile yeri bulup yalnızca o aralığı oku.
2. Her dosyanın başındaki not, dosyanın ne yaptığını ve **hangi modüllere bağlı olduğunu** söyler. Başka dosyayı
   açmadan önce o notla ve `from .x import ...` satırlarıyla yetinmeyi dene.
3. Klasör düzeni (13.3): `program/` içinde yalnızca `RGB Studio.exe` (derlenir, git'te yok) ve `dosyalar/` durur; kod, ayarlar,
   loglar, runtime hep `program/dosyalar/` içinde (`APP_DIR`; exe'nin klasörü `ROOT_DIR`). Eski sürümler yalnızca git geçmişinde.
4. Testleri dosya dosya çalıştır: `python testler/testleri_calistir.py motor_test` (bütün takım ~90 sn: dördü aynı anda, süre ölçenler tek tek)
   ya da modül adıyla: `... tepkiler`, o modülü deneyen testleri çalıştırır.
   **Test haritası** `testler/testleri_calistir.py` içindeki `TESTS`: hangi test hangi konuya ve modüle bakar. Yeni test **konusu en yakın dosyaya** yazılır,
   en son eklenene değil: aynı davranışı deneyen satır varsa ona eklenir, yoksa o konunun bölümüne. Yeni test dosyası yalnızca hiçbir satıra
   uymayan yeni konu için açılır. Yeni modülü de haritaya yaz; haritada olmayan dosya ya da modül takımı düşürür (`harita_eksigi`).
   Motor / App denetimi için `testler/sahte.py` (`kur`, `bekle`) kullan. HTML tarafını yalnızca `gercek_pencere` görür (gerçek pencere açar;
   sayfaların açıldığına ve JavaScript hatası olmadığına bakar): görünüş ve tıklamayı gerçek pencerede dene.
   Görünüşü pencere açmadan denemek için `testler/arayuz_dene.py` (sahte cihazlarla tarayıcıda; telefon sayfası `/telefon`), bütün sayfaların görüntüsü ve çizim süresi için `testler/arayuz_olc.py` (`telefon`: yatay tuş ızgarası dört ekran boyunda; taşan ya da eşit olmayan tuşu bulur).
   Elle denemeden önce program tepsiden **tamamen kapatılmalı** (tek kopya: açık kalan eski kod bellekte çalışır).
5. Yeni dosya, taşınan fonksiyon ya da yeni bağımlılık olursa `docs/harita.md`'yi ve dosyanın başındaki notu güncelle.
6. Arayüz metinleri ve kullanıcı mesajları **Türkçe**. Seçenek listeleri `tr_key` ile Türkçe alfabeye göre sıralı.
7. Sürüm numarasını elle artırma: main'e her birleştirmede `.github/workflows/surum.yml` `APP_VERSION`'ı (`studio/ayarlar.py`) gerekirse bir artırır, zip'i hazırlayıp GitHub Releases'a koyar; program açılışta oradan kendini günceller (`guncelleme.py`). Önce `testler.yml` çalışır (PR'da da): test geçmezse sürüm çıkmaz. Sürüm notunu `CHANGELOG.md`'ye değil, dalının kendi dosyasına yaz: `notlar/<konu>.md` (yalnızca `- ` satırları, başlık ve sürüm numarası yok); akış onları doğru numarayla `CHANGELOG.md`'ye taşır ve siler (`.github/notlari_topla.py`).

## Dal ve çalışma klasörü (oturumlar birbirine karışmasın)
- Ana klasör hep `main`'de kalır: orada dal değiştirme, dosya düzenleme. Her iş kendi klasöründe yapılır (ana klasörden):
  `git fetch origin` → `git worktree add --no-track -b claude/<konu> .agaclar/<konu> origin/main`. Başka yere kopya açma.
- Başlamadan `gh pr list` ve `git worktree list` ile bak: açık bir iş aynı dosyalara dokunuyorsa (en çok `telefon.js`, `kopru.py`, `docs/harita.md`) aynı anda
  başlama, onun birleşmesini bekle ya da o oturumda sürdür. Ayrı dosyalara dokunan işler yan yana yürür.
- `main` ilerledi diye dalı güncelleme: yalnızca PR çakışıyorsa ya da değişiklik yeni koda dayanıyorsa `origin/main`'i birleştir (her itiş testleri yeniden çalıştırır).
- PR birleşince ana klasörden: `git worktree remove .agaclar/<konu>`, `git branch -d claude/<konu>`, `git pull --ff-only`. Başka oturumun klasörünü silme.

## Genel yapı
- Python + HTML arayüz (pywebview / WebView2), Windows hedefli. Işıklar OpenRGB SDK (TCP 6742) ile, fanlar LibreHardwareMonitor
  (`HardwareMonitor` paketi) ile **ayrı bir süreçte** yönetiliyor.
- `program/dosyalar/rgb_studio.py` yalnızca **giriş noktası** (kurulum, kısayol ve otomatik başlatma bu dosyayı çalıştırır).
  Ayrıca eski tek dosya düzeniyle uyumu sağlar: `import rgb_studio as r` ile bütün adlara ulaşılır ve
  `r.AD = değer` o adı kullanan bütün `studio` modüllerine yazılır (testler buna güvenir).
- **Arayüz:** `program/dosyalar/arayuz/` (`sayfalar/<ad>.html` + `.js`), telefon sayfası `arayuz/telefon/`.
  Sayfa → `Kopru` (kopru.py) → `App` (uygulama.py; pencereyi bilmez) → motor. Olaylar `uiq` → `pencere.run` → sayfadaki `olay(ad, veri)`. Sol alttaki durum yazısı: kalıcı durum `App._set_status`, birkaç saniyelik ileti `App._bildir`.
- İş parçacıkları: **ana (pencere)**, **olay döngüsü** (`Pencere.dongu`), **motor** (`Motor._engine`, ayar `fps`: 30 / 60 / 144 / 165 / 244, varsayılan 144; `self.engine_fps` ve `self.dev_fps` gerçek hız), her cihaz için bir **`Lane`**,
  **ses analizi** (`AudioAnalyzer._run`), **OpenRGB bekçisi** (`App._launcher`), **çakışma izleyici**
  (`App._conflict_watch`), **ses çıkışı + kulaklık dinleyici** (`OUTPUTS._watch` / `_listen`), **ses eklentisi bekçisi** (`ses_eklenti.izle`), **donma bekçisi** (`enable_crash_diagnostics`), tek kopya sunucusu.
- İletişim: arayüz → motor `self.cmds` kuyruğu + ortak alanlar `self.lock` altında; motor → arayüz
  `self.uiq` kuyruğu (`pencere.run` boşaltır). `self.wake` (Event) motoru hemen uyandırır.
- Ayarlar: `program/dosyalar/rgb_studio_ayarlar.json` (`load_settings` / `save_settings`, `DEFAULTS`, `SETTINGS_VERSION = 5`).

## Bilinmesi gerekenler (tuzaklar)
- Testler `import rgb_studio as r` ile yükler ve `r.SETTINGS_FILE`, `r.FAN`, `r.AUDIO`, `r.LOG_DIR`,
  `r._force_exit_later` gibi adları değiştirerek sahte hâle getirir. Bu, `rgb_studio.py`'deki uyum katmanı
  sayesinde çalışır. Bir adı yeniden adlandırırken testlerde de ara.
- `fan_worker` Windows'ta `spawn` ile ayrı süreçte açılır.
- `App` ve `Kopru` mixin'lerden oluşur: yöntemi `grep -n "def _yöntem" program/dosyalar/studio/*.py` ile bul.
- Sayfaya yazı `el()` / `textContent` ile yazılır (cihaz adı HTML sayılmaz). HTML tarafı testte görünmez, gerçek pencerede dene.
- `sahte.py` korumaları: gerçek Başlangıç kaydı / görev / exe, tepsi simgesi ve fan süreci devre dışı, hata olunca süreç hemen kapanır, ayar ve loglar geçici klasörde.
  Yeni test App'i başka yoldan başlatıyorsa `_startup_setup`'ı kapat: yoksa test kopyası kendini Windows başlangıcına yazar.
- Tek kopya testleri (`surec_test`) 46770 test portunu kullanır; gerçek port (46769) açık duran programa aittir. Portu kullanan yeni test de oraya yazılır: iki dosya aynı anda çalışırsa çakışır.
- Süre / hız ölçen test dosyası `testleri_calistir.py`'de `TEK`'te durur; ötekiler aynı anda çalışır.
- Deneme ve ölçümün geçici dosyaları iş bitince silinir. Edge açan betik (geçici olan da) `--inprivate --enable-automation --disable-extensions` verir: yoksa bilgisayardaki tarayıcının kayıtlı parolaları profile kopyalanır (`docs/isler.md`, "Ölçüm").
