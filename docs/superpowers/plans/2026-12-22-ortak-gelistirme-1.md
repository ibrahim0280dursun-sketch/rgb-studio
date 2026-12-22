# Ortak görünüm dosyası: uygulama planı (1. adım)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** İki programın ortak görünümü birebir aynı `ortak.css` dosyasından gelsin; ayrışınca test uyarsın.

**Mimari:** `ortak.css`, `stil.css`'ten önce yüklenir. `stil.css`'te yalnızca programa özgü kurallar kalır. Bir betik iki dosyayı ayrıştırır, testler aynı ayrıştırıcıyı kullanır.

**Araçlar:** Düz CSS, Python 3.11+ standart kitaplığı, Edge (ekran görüntüsü). Yeni paket yok.

**Tasarım:** `docs/superpowers/specs/2026-12-22-ortak-gelistirme-design.md`

## Başlama koşulu
İki depodaki `claude/arayuz-onerileri` dalı (İbrahim'in onayladığı 15 arayüz önerisi) `main`'e birleşmiş olmalı. Birleşmeden başlama: aynı kuralları değiştiriyorlar.
Kontrol: iki depoda `git fetch`, sonra `git branch -r --merged origin/main` çıktısında `origin/claude/arayuz-onerileri` görünür; `git status --short` boştur.
Sonra her depoda `origin/main`'den `claude/ortak-gorunum` dalı aç. RGB'de tasarım ve plan `main`'de değilse önce `claude/ortak-gelistirme` dalını bu dala birleştir.

## Genel kurallar
- Kopya klasör ya da worktree açma; `Desktop\Claude` altındaki iki klasörde çalış.
- Renk ve köşe yalnızca tema değişkeninden gelir. Tema renkleri ve kullanıcı ayarları değişmez.
- Arayüz yazıları, yorumlar ve commit mesajları Türkçe. Sürüm numarasına dokunma.
- Finans'ta commit kimliği: `git -c user.name="Claude" -c user.email="noreply@anthropic.com"`.
- Çalışan RGB Studio'yu İbrahim'e sormadan kapatma. Finans'ın gerçek verisine dokunma: örnek veri kullan.
- PR açmak serbest, birleştirmek İbrahim'in ayrı onayına bağlı.

## Review Focus
1. Açık temada ("Aydınlık") düğme yazıları okunur kalmalı: "Işıklar kapalı" düğmesi beyaz zeminde beyaz yazı olmamalı (Görev 3).
2. Telefon sayfası `ortak.css`'i alamazsa biçimsiz açılır: sunucu dosyayı anahtarsız vermeli (Görev 3).
3. Telefondaki arama ve yazı kutuları ortak giriş kuralıyla bozulmamalı (Görev 3).
4. Dar pencerede (1000 px) düğme satırı taşmamalı, tek kalan düğme satırı doldurmalı (Görev 5).
5. Güncellenen eski kurulumda yeni dosya inmeli: Finans güncelleyicisi `app/arayuz/ortak.css`'i istemeli (Görev 4).

## Dosyalar
| Dosya | Durum | Görevi |
|---|---|---|
| RGB `program/dosyalar/arayuz/ortak.css` | yeni | ortak görünüm ve tasarım kuralları |
| RGB `testler/ortak_test.py` | yeni | ayrıştırıcı + ayrışma testi |
| RGB `testler/arayuz_dene.py` | yeni | arayüzü sahte cihazlarla tarayıcıda açar |
| RGB `testler/arayuz_olc.py` | yeni | ekran görüntüsü ve çizim süresi; iki program için |
| Finans `app/arayuz/ortak.css` | yeni | RGB'dekinin birebir kopyası |
| Finans `tests/test_ortak.py` | yeni | aynı testin pytest hâli |

## Kural kararları
Bugün ekranda geçerli olan değer sayılır: aynı seçici bir dosyada iki kez varsa birleştir. `ortak.css`'e girenler:

| Seçici | Ortak değer |
|---|---|
| İki dosyada birebir aynı olan bütün kurallar ve `@keyframes` | olduğu gibi |
| `:root` | tema değişkenleri, `--bosluk`, `--cam`, `--parilti`, `--yazi-boyu`, `--menu-genislik` |
| `.kart > h2`, `.baslik-alt` | yeni sade başlık (Finans değeri: 1.12em / 1em, 700, zeminsiz) + `display:flex; align-items:center; justify-content:space-between; gap:8px` ("?" ve "Yenile" için) |
| `.dugme` | RGB: `padding: 9px 14px` + Finans'taki altı özellikli geçiş |
| `.dugme.kucuk` | RGB: `7px 11px`, `.9em` |
| `.dugme.ana`, `.dugme.onay` | Finans: `color: #fff`; onay dolgusu %75 |
| `.dugme.tehlike`, `:hover`, `.dolu` | Finans'ın yeni hâli: çerçeveli; dolu kırmızı yalnızca silme onayında |
| `.dugme.secili` / `.dugme:disabled` | RGB: %55 / `.35` ve gri |
| `.dizi.esit` | RGB seçicisi: `.dizi.esit:not(.iki):not(.uc)` |
| `.logo`, `.menu-oge` | RGB değeri + `flex: none` |
| `.menu-oge .ikon`, `.ikon svg` | Finans'ın 20 px çizgi simgesi; RGB de çizgi simgeye geçmediyse ikisi de `stil.css`'te kalır |
| `.satir .ad`, `.aciklama`, `dialog.pencere .alt` | RGB değeri (`.aciklama` boşluğu hariç, aşağıda) |
| `dialog.pencere` | boyutları hariç hepsi; zemin %92 |
| `input[type=range]` ve tutamağı | 16 px ray, 12 x 16 tutamak, `padding: 0`; `accent-color` kalkar |
| Yazı girişleri | `:where(input:not([type=range], [type=checkbox], [type=color]), select, textarea)` + Finans'taki ortak değerler; odakta `border-color: var(--vurgu)`. `:where` sayfaların kendi kuralını ezmez |
| `select`, `select option` | Finans değeri |

**Yalnızca `stil.css`'te kalanlar** (yerleşim, `ortak.css`'e hiç girmez): `#menu`, `#menu-liste`, `#sayfa`, `.sekmeler`, `.sekmeler .dugme`, `input[type=number]`, `textarea`, `dialog.pencere.genis`, `.metin`.

**İki dosyada da bulunabilenler** (`ISTISNA`, her biri yalnızca farklı satırları yazar):
- `:root`: programa özgü değişkenler
- `.kart`: Finans'ta `min-width:0; display:flex; flex-direction:column`
- `.durum`: Finans'ta `margin-top:auto; white-space:pre-wrap`
- `.aciklama`: RGB'de `margin: 8px 0 0`, Finans'ta `margin: 0`
- `dialog.pencere`: genişlik ve en büyük / en küçük boyutlar
- `.tema-sayfa > .kart:first-child`: RGB'de `display:flex; flex-direction:column`

Başlama koşulundan sonra tabloda olmayan yeni bir fark çıkarsa: `arayuz-onerileri` ile gelen değer kazanır; ikisi de o daldan geldiyse RGB değeri alınır. Kararı PR'a yaz.

---

### Görev 1: Önceki hâli ölç
**Dosyalar:** Yeni: RGB `testler/arayuz_dene.py`, `testler/arayuz_olc.py`

**Arayüz:**
- `python testler/arayuz_dene.py [port=8766]`: `sahte.kur` ile `Kopru` kurar, `arayuz/`'u sunar. `index.html`'e `window.pywebview.api` yerine `POST /api/<ad>` çağıran küçük bir betik ekler; `?s=<sayfa>` o sayfayı açar. Yalnızca `127.0.0.1` dinler.
- `python testler/arayuz_olc.py <rgb|finans> <port> <çıktı klasörü>`: her sayfayı 1320x860 ve 1000x640'ta PNG olarak çeker, dört tarayıcıyı birlikte çalıştırır. RGB'de Sistem, Finans'ta Bu Ay sayfasını beş kez açıp çizim süresinin ortancasını (ms) yazar.

- [ ] İki betiği yaz. Finans sunucusu olarak var olan `tools/arayuz_dene.py` kullanılır (`?dev`); sayfa, açıldıktan sonra `git('<sayfa>')` ile seçilir. Çizim süresi: `sayfaAc` / `git` çağrısından iki `requestAnimationFrame` sonrasına kadar.
- [ ] İki sunucuyu aç, iki ölçümü aynı anda çalıştır; çıktıları proje dışındaki geçici klasörde `once/rgb` ve `once/finans`'a koy. Beklenen: RGB'de `PAGES`'teki, Finans'ta `SAYFALAR`'daki her sayfa için iki PNG ve bir ortanca. Duvar kağıdı editörü kendi `duvar/stil.css`'ini kullanır; görüntüsü boş çıkarsa sorun değildir.
- [ ] RGB telefon sayfasını `testler/telefon_test.py`'deki sunucu kurulumuyla açıp 390x844'te beş sekmesini çek (`once/telefon`).
- [ ] Gerçek açılış süresi ve boştaki bellek: Finans'ı `APPDATA` geçici bir klasöre yönlendirilmiş olarak beş kez aç (içine örnek veri konur). RGB için İbrahim'e "programı kapatabilir miyim?" diye sor; izin yoksa ölçme ve PR'a "ölçülmedi" yaz.
- [ ] Yalnızca iki betiği commit et: `Arayüzü tarayıcıda deneme ve ölçme betikleri`.

### Görev 2: Ayrışma testi (RGB)
**Dosyalar:** Yeni: `testler/ortak_test.py`. Değişen: `testler/testleri_calistir.py` (`TESTS` listesi)

**Arayüz:** `kurallar(metin: str) -> dict[str, list[str]]`: seçici -> gövdeler. Yorumları atar; `@media` içindekileri `"@media ... >> seçici"` adıyla verir; `@keyframes`'i tek kural sayar.

- [ ] Testi yaz:

```python
ISTISNA = {":root", ".kart", ".durum", ".aciklama", "dialog.pencere", ".tema-sayfa > .kart:first-child"}
o, s = kurallar(oku("ortak.css")), kurallar(oku("stil.css"))
assert set(o) & set(s) <= ISTISNA, sorted(set(o) & set(s) - ISTISNA)
assert not [k for k, v in o.items() if len(v) > 1]                 # ortak dosyada tekrar yok
for k in ISTISNA & set(o) & set(s):                               # istisna yalnızca farklı satırı yazar
    assert not satirlar(o[k]) & satirlar(s[k]), k
for sayfa in ("index.html", "telefon/index.html"):
    h = oku(sayfa); assert 0 < h.index("ortak.css") < h.index("stil.css"), sayfa
oteki = os.path.join(_KOK, "..", "finans-studio-main", "app", "arayuz", "ortak.css")
if os.path.exists(oteki): assert oku("ortak.css") == open(oteki, encoding="utf-8").read(), "iki programın ortak.css'i farklı"
```

  `satirlar(gövdeler) -> set[str]`: `özellik: değer` parçaları. Python metin okuması satır sonu farkını kendiliğinden yok sayar.
- [ ] `kurallar` için küçük bir öz denetim ekle: yorum içindeki `{`, iç içe `@media` ve iki kez yazılmış seçici.
- [ ] `python testler/ortak_test.py` çalıştır. Beklenen: `ortak.css` bulunamadığı için kalır.

### Görev 3: RGB Studio'yu ortak dosyaya geçir
**Dosyalar:** Yeni: `arayuz/ortak.css`. Değişen: `arayuz/stil.css`, `arayuz/index.html`, `arayuz/telefon/index.html`, `studio/telefon.py` (216. satırdaki izin listesi), `testler/arayuz_test.py` (136. satır), `testler/telefon_test.py`, `CLAUDE.md`, `PROJE NOTLARI.md`, `CHANGELOG.md`

- [ ] `telefon_test.py`'de 200 dönen anahtarsız yollara `/ortak.css`'i, `index.html`'de aranan parçalara `ortak.css`'i ekle. Çalıştır; beklenen: kalır.
- [ ] `ortak.css`'i karar tablosuna göre yaz, taşınan ve ezilen eski kuralları `stil.css`'ten sil. Dosyanın başına tasarımdaki beş tasarım kuralını ve "iki projede birebir aynı olmalı" notunu koy. Sıra korunur: animasyon ve `data-ustune` / `data-basinca` kuralları düğme kurallarından sonra gelir.
- [ ] İki `index.html`'e `ortak.css`'i `stil.css`'ten önce ekle; `telefon.py`'de `/ortak.css`'e izin ver.
- [ ] `.dugme.ana.kapali`'ya `color: var(--yazi)` ekle (açık temada beyaz üstüne beyaz olmasın).
- [ ] Silme onayındaki düğme `tehlike dolu` sınıfını almalı; `onayla(..., tehlikeli)` bunu zaten yapıyorsa dokunma.
- [ ] `arayuz_test.py`'deki `_css`, iki dosyanın birleşimini okusun.
- [ ] `ortak_test`, `arayuz_test`, `telefon_test`, `kopru_test`'i aynı anda ayrı süreçlerde çalıştır. Beklenen: hepsi geçer. (Finans'ta `ortak.css` henüz olmadığı için karşılaştırma atlanır.)
- [ ] `CLAUDE.md`'ye: ortak görünüm `ortak.css`'te değişir, sonra ötekine kopyalanır. `CHANGELOG.md`'nin en üstüne bu sürümün bölümünü ekle.
- [ ] Commit: `Ortak görünüm dosyası: ortak.css`.

### Görev 4: Finans Studio'yu ortak dosyaya geçir
**Dosyalar:** Yeni: `app/arayuz/ortak.css`, `tests/test_ortak.py`. Değişen: `app/arayuz/stil.css`, `app/arayuz/index.html`, `tools/web_prototip.py` (22-23, 171 ve 174. satırlar), `tests/test_arayuz.py`, `CLAUDE.md`

- [ ] `test_ortak.py`: Görev 2'nin aynısı, pytest işlevleri olarak; sayfa listesi yalnızca `index.html`, öteki dosya `../rgb-studio-main/program/dosyalar/arayuz/ortak.css`. Ek olarak `updater._wanted("app/arayuz/ortak.css")` doğru olmalı. Çalıştır; beklenen: kalır.
- [ ] RGB'deki `ortak.css`'i bayt bayt kopyala; `stil.css`'ten taşınanları sil; `index.html`'e ekle.
- [ ] `web_prototip.py`: kopyalanan dosyalara `ortak.css`'i, `BAS` parçasına bağlantısını ekle. `build/` elle değiştirilmez.
- [ ] `.venv/Scripts/python.exe -m pytest -q` çalıştır. Beklenen: hepsi geçer. RGB'de `ortak_test`'i yeniden çalıştır: karşılaştırma artık yapılır ve geçer.
- [ ] Denetim gerçekten yakalıyor mu: Finans `ortak.css`'e geçici bir boşluk ekle, iki test de kalmalı; geri al.
- [ ] `CLAUDE.md`'nin `app/arayuz/` satırına `ortak.css`'i ekle. Commit: `Ortak görünüm dosyası: ortak.css`.

### Görev 5: Karşılaştır ve teslim et
- [ ] Görev 1'in ölçümlerini `sonra/` klasörüne tekrarla; iki programı ve telefonu aynı anda çek.
- [ ] Her sayfanın önce / sonra görüntüsüne bak. Beklenen farklar yalnızca karar tablosundakilerdir: birkaç piksellik düğme ve başlık boyu, Finans'ta seçili ve kapalı düğme tonu. Taşan yazı, kayan kart ya da kesik düğme varsa düzelt.
- [ ] Düğme satırları: 1320 ve 1000 px'te bir satırdaki düğmeler eşit mi, tek kalan satırı dolduruyor mu? Uymayan satıra var olan `.dizi.esit`'i ver; yeni sınıf ekleme. Telefonda sekmeler ve giriş kutuları önceki gibi kalmalı.
- [ ] "Aydınlık" ve "Karanlık" temalarda iki programın Tema sayfasını çek: Ana, Düğme, Seçili, Kaydet, Sil ve kapalı düğme yazıları okunur olmalı.
- [ ] Ölçüm farkı %10'dan kötüyse nedenini bul. `stil.css` + `ortak.css` satır toplamı iki depoda da eski `stil.css`'ten uzun olmamalı (baştaki kural notu hariç).
- [ ] Bütün testler: RGB takımını, ağır `gercek_pencere` ve `motor_test` ayrı süreçte olmak üzere üç gruba bölüp aynı anda çalıştır; zamana duyarlı bir test (`beat_test`, `fps_test`) kalırsa tek başına yinele. Finans'ta `pytest -q`.
- [ ] İzin alındıysa RGB'yi gerçek pencerede aç; değilse PR'da "gerçek pencerede denenmedi" yaz.
- [ ] İki depoda push et ve PR aç; açıklamada önce / sonra tablosu, birkaç görüntü farkı ve denenmeyenler bulunsun. İbrahim'e tek seferde sor: ikisi birlikte birleşsin mi?
