# Menü, sayfa adları, Tema ve kısayol: uygulama planı (2. adım)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** RGB Studio'nun menüsü telefondakiyle aynı sırada olsun ve her sayfa adını yazsın; Finans Studio'da Tema ile Sistem menüde ayrı dursun, Sistem'den masaüstü kısayolu oluşturulabilsin.

**Mimari:** Menüler zaten birer listeden kuruluyor (`uygulama.PAGES`, `kopru.EKRANLAR`): sıra ve adlar orada değişir. Sayfa başlığı RGB'de tek yerde, `sayfaAc` içinde eklenir; görünümü `ortak.css`'e taşınır. Kısayol, kurulumun `make_shortcut` işlevini kullanır.

**Araçlar:** Python 3.11+, düz HTML / CSS / JS. Yeni paket yok.

**Tasarım:** `docs/superpowers/specs/2026-12-22-ortak-gelistirme-design.md`, 2. bölüm

## Başlangıç
- RGB: `claude/ortak-menu` dalı açık (bu plan orada). Finans: güncel `main`'den aynı adla dal aç.
- İki depoda `git status --short` boş olmalı; doluysa dur ve nedenini bul.
- Hiçbir dosyayı değiştirmeden önce Görev 4'teki "önce" ölçümlerini al.

## Genel kurallar
- Kopya klasör ya da worktree açma; `Desktop\Claude` altındaki iki klasörde çalış.
- `ortak.css` iki depoda birebir aynı kalır: birinde değişince ötekine kopyala.
- Aynı satırdaki düğmeler eşit boyda; satırında tek kalan düğme dar ekranda satırı doldurur.
- Sayfa kimlikleri (`isiklar`, `fan`, `ayarlar`, `tema`...) ve kayıtlı ayarlar değişmez, yalnızca görünen ad ve sıra değişir.
- Arayüz yazıları, yorumlar ve commit mesajları Türkçe. Sürüm numarasına dokunma.
- Finans'ta commit kimliği: `git -c user.name="Claude" -c user.email="noreply@anthropic.com"`.
- Çalışan RGB Studio'yu İbrahim'e sormadan kapatma. Finans'ın gerçek verisine ve İbrahim'in masaüstüne dokunma.
- Kılavuz PDF'ini üretme (`tools/kilavuz.py`'yi çalıştırma).
- PR açmak serbest, birleştirmek İbrahim'in ayrı onayına bağlı.

## Review Focus
1. RGB'de menünün ilk sayfası (Modlar) kapatılsa da açılsa da program Işıklar'da açılmalı (Görev 1).
2. RGB'de menüden kalkmış sayfa yeniden çizilebilir (`pawnioSor`, fan kapatılınca `sayfaAc("fan")` çağırır): başlık bulunamayınca hata çıkmamalı (Görev 1).
3. Işıklar'da başlık sahneyi kısaltmalı, sayfa 1000 x 640'ta bile kaymamalı (Görev 1).
4. Finans'ta kaydedilmemiş tema varken menüden Sistem'e geçince soru çıkmalı; mail çekilince taslak silinmemeli (Görev 2).
5. Kısayol yapılamazsa (PowerShell kapalı, çalıştırıcı yok) kullanıcı "oluşturuldu" değil, hatayı görmeli (Görev 3).

---

### Görev 1: RGB Studio menüsü ve sayfa başlıkları

**Dosyalar:**
- Değişir: `program/dosyalar/studio/uygulama.py` (`PAGES`), `studio/kopru.py` (`Kopru.durum`), `arayuz/kopru.js` (`sayfaAc`), `arayuz/ortak.css`
- Değişir: `CLAUDE.md`, `PROJE NOTLARI.md`, `CHANGELOG.md`
- Test: `testler/arayuz_test.py`, `testler/gercek_pencere.py`

**Arayüzler:**
- Üretir: `ortak.css`'te `#sayfa > h1` kuralı (Görev 2 kopyalar).

- [ ] **1. Kalacak testi yaz.** `arayuz_test.py`'deki menü denetimini değiştir, kapalı özellik denetimini ekle:

```python
assert [(p["id"], p["ad"]) for p in d["sayfalar"]] == [("modlar", "Modlar"), ("isiklar", "Işıklar"), ("ses", "Ses"), ("fan", "Fanlar"),
    ("cihazlar", "Cihazlar"), ("tuslar", "Tuşlar"), ("sunucu", "Sunucu"), ("duvar", "Duvar kağıdı"), ("gorev", "Görev çubuğu"),
    ("tema", "Tema"), ("sistem", "Sistem")]
app.s["kapali"] = ["modlar"]; assert k.durum()["sayfa"] == "isiklar"; app.s["kapali"] = []
```

`d["sayfa"] == "isiklar"` denetimi olduğu gibi kalır. `app.s["kapali"]`'nin testteki eski değeri boş değilse onu geri koy.

- [ ] **2. Çalıştır:** `python testler/testleri_calistir.py arayuz_test` → KALIR, sayfa listesi farklı.
- [ ] **3. Uygula:** `PAGES`'i testteki sıraya ve adlara getir. `Kopru.durum` içinde `"sayfa": "isiklar"` (Işıklar kapatılabilen bir özellik değildir).
- [ ] **4. Çalıştır:** aynı komut → GEÇER.
- [ ] **5. Başlık testini yaz.** `gercek_pencere.py`'de `for k, _ in r.PAGES` döngüsünü `for k, ad in r.PAGES` yap; duvar kağıdı dışındaki her sayfada:

```python
assert js("[...document.querySelectorAll('#sayfa > h1')].map(h=>h.textContent).join('|')") == ad, k + ": sayfa başlığı"
```

Döngüden sonra, menüde olmayan sayfanın hatasız çizildiğini denetle: `ozellikler`'le `fan`'ı kapat, `ozellikYenile()` çağır, `sayfaAc('fan')` aç; `#sayfa > h1` sayısı 0 ve `window._h` boş olmalı; sonra `fan`'ı geri aç ve menünün döndüğünü bekle.

- [ ] **6. Çalıştır** (gerçek pencere açar; FC27.exe açıksa bekle): `python testler/testleri_calistir.py gercek_pencere` → KALIR, "sayfa başlığı".
- [ ] **7. Uygula:** `sayfaAc`'ta `kok.innerHTML` satırından sonra menüdeki kayıt bulunursa `kok.prepend(el("h1", null, <ad>))`; `duvar` için ve kayıt yoksa eklenmez. `ortak.css`'in "Başlıklar" bölümüne Finans'taki kural aynen gelir:

```css
#sayfa > h1 { margin: 0 0 var(--bosluk); font-size: 1.5em; font-weight: 600; }
```

- [ ] **8. Çalıştır:** `python testler/testleri_calistir.py gercek_pencere arayuz_test` → 2 geçti. (`ortak_test`, Finans'a kopyalanana kadar kalır; bu beklenir.)
- [ ] **9. Belgeler:** `CLAUDE.md` "Yeni sayfa" satırı: sayfa başlığı `sayfaAc`'tan gelir, açılış sayfası `Kopru.durum`'da `isiklar`'dır. `PROJE NOTLARI.md`'de menü sırası ya da "Fan sayfası" yazıyorsa düzelt. `CHANGELOG.md`'nin başına `## 14.16`: menü telefondakiyle aynı sırada, "Fan" artık "Fanlar", her sayfanın üstünde adı yazıyor.
- [ ] **10. Commit:** `Menü telefondakiyle aynı sırada, her sayfanın başlığı var`

### Görev 2: Finans Studio menüsünde Tema ve Sistem

**Dosyalar:**
- Değişir: `app/kopru.py` (`EKRANLAR`, yazılar), `app/arayuz/kopru.js` (`IKONLAR`, `git`), `app/arayuz/stil.css`, `app/arayuz/ortak.css`, `app/data/analiz.py`, `tools/kilavuz.py`, `kurulum.py`, `kaldirma.py`, `README.md`, `CLAUDE.md`, `docs/specs/2026-12-07-finans-studio-design.md`
- Test: `tests/test_tek_tanim.py`

**Arayüzler:**
- Kullanır: Görev 1'in `ortak.css`'i.
- Üretir: menüde `("tema", "Tema")` ve `("ayarlar", "Sistem")` ekranları.

- [ ] **1. Kalacak testleri yaz.** `test_her_sayfa_menude_bir_ekranda` içindeki ad listesini değiştir, yazı testini ekle:

```python
    assert [e[1] for e in EKRANLAR] == ["Bu Ay", "Kayıtlar", "Kişiler", "Borçlar", "Plan", "Varlıklar", "Analiz", "Tema", "Sistem"]
    assert dict(SAYFALAR)["ayarlar"] == "Sistem"          # kimlik değişmedi

def test_eski_ayarlar_adi_kalmadi():          # dosyanın başına: import re, from pathlib import Path
    kok = Path(__file__).resolve().parents[1] / "app"
    kalan = [f"{p.name}:{i}" for p in kok.rglob("*") if p.suffix in (".py", ".js", ".html")
             for i, s in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if re.search(r"\bAyarlar\b", s)]
    assert not kalan, f"sayfanın adı artık Sistem: {kalan}"
```

- [ ] **2. Çalıştır:** `.venv/Scripts/python.exe -m pytest -q tests/test_tek_tanim.py` → 2 kalır.
- [ ] **3. Menü:** `EKRANLAR`'ın son satırı ikiye ayrılır; tek sekmeli ekranda sekme çubuğu kendiliğinden çıkmaz.

```python
            ("tema", "Tema", (("tema", "Tema"),)),
            ("ayarlar", "Sistem", (("ayarlar", "Sistem"),)))
```

`IKONLAR.tema`: RGB `arayuz/kopru.js`'teki `tema` yolu aynen. `git()`'te ay çubuğu hem `tema` hem `ayarlar`'da gizlenir.

- [ ] **4. Yazılar.** Ekler sesli uyumuna göre değişir: Ayarlar'dan → Sistem'den, Ayarlar'daki → Sistem'deki, Ayarlar'da → Sistem'de.
  - `app/kopru.py` (kullanıcıya görünen 6 yazı ve bir docstring), `app/data/analiz.py` (sağlık puanı mesajı), `app/arayuz/kopru.js` (yorum)
  - `tools/kilavuz.py`: `METIN` başlıkları "Ayarlar" → "Sistem", "Ayarlar: Tema" → "Tema"; `tema`, `ayarlar`'dan önceye alınır; "Ayarlar'dan kapatılırsa" cümlesi
  - `kurulum.py`: "uygulamada Ayarlar > Programı kaldır"; `kaldirma.py` baştaki not
  - `README.md`, `CLAUDE.md` ("8 ekran" → "9 ekran" da), tasarım belgesinin "Ekranlar" ve "Ayarlar:" satırları
  - **Değişmez:** Windows'un kendi ayarları ("Windows'ta Ayarlar > Uygulamalar") ve küçük harfli "ayarlar"
- [ ] **5. Başlık kuralı:** RGB'deki `ortak.css`'i kopyala, `app/arayuz/stil.css`'teki `#sayfa > h1` satırını sil.
- [ ] **6. Çalıştır:** `.venv/Scripts/python.exe -m pytest -q` → hepsi geçer; RGB'de `python testler/testleri_calistir.py ortak_test` → geçer.
- [ ] **7. Tema uyarısını tarayıcıda dene** (`tools/arayuz_dene.py`): Tema'da bir rengi değiştir, sonra sırayla
  - Sistem'e geç → soru çıkar; "Burada kal" taslağı ve seçili menüyü korur, "Değişiklikleri at" Sistem'i açar
  - `yenile()` çağır (mail çekilince olan budur) → taslak ve "Kaydedilmemiş değişiklik var" yazısı durur
- [ ] **8. Commit:** `Tema menüde ayrı, Ayarlar'ın adı Sistem`

### Görev 3: Finans Studio masaüstü kısayolu

**Dosyalar:**
- Değişir: `kurulum.py` (`make_shortcut`, `calistirici`), `app/kopru.py`, `app/arayuz/sayfalar.js` (`SAYFA.ayarlar`), `tools/arayuz_dene.py`, `tools/web_prototip.py`, `tools/kilavuz.py` (`METIN`), `README.md`, `CLAUDE.md`
- Test: `tests/test_arayuz.py`

**Arayüzler:**
- `kurulum.calistirici() -> str`: `RUNTIME/EXE_NAME` varsa o, yoksa `PYW` varsa o, ikisi de yoksa `""`.
- `Kopru.masaustu_kisayolu() -> dict`: `{"mesaj": ...}`; olmazsa `raise Hata(...)`.

- [ ] **1. Kalacak testleri yaz:**
  - `test_masaustu_kisayolu`: `kurulum.calistirici` ve `kurulum.make_shortcut` sahtelenir. Çağrı `("Finans Studio.lnk", <sahte exe>, special="Desktop")` olmalı, dönen mesaj `"Masaüstüne 'Finans Studio' kısayolu oluşturuldu."`
  - `test_kisayol_olmazsa_hata_soylenir`: `make_shortcut` `False` dönünce ve `calistirici` `""` dönünce yanıtta `hata` vardır, `mesaj` yoktur; çalıştırıcı yokken `make_shortcut` hiç çağrılmaz
  - `test_calistirici_sirasi`: `tmp_path` içinde önce ikisi, sonra yalnız `pythonw.exe`, sonra hiçbiri varken dönen değer
  - `test_kisayol_dosyasi_uzerine_yazilir` (yalnızca Windows): gerçek `make_shortcut`, `tmp_path` içine iki kez, iki ayrı hedefle yazar; dosyada ikinci hedef, `run.py` ve `simge.ico` okunur. Masaüstüne dokunmaz.
- [ ] **2. Çalıştır:** `.venv/Scripts/python.exe -m pytest -q tests/test_arayuz.py` → yeni testler kalır.
- [ ] **3. Uygula:**
  - `kurulum.calistirici()` yukarıdaki sırayla; kurulumun kendi akışı değişmez.
  - `make_shortcut` içindeki `subprocess.run`'a `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)`: uygulamadan basınca siyah pencere yanıp sönmesin.
  - `Kopru.masaustu_kisayolu`: `import kurulum` yöntemin içinde. Çalıştırıcı yoksa `Hata("Programın çalıştırıcısı bulunamadı. Kurulum.bat'ı bir kez çalıştır.")`, kısayol yapılamazsa `Hata("Kısayol oluşturulamadı. Kurulum.bat'ı yeniden çalıştırarak da kısayol koyabilirsin.")`.
  - `SAYFA.ayarlar`: "Kullanım kılavuzu" panelinden sonra `kart("Kısayol", ...)`: "Varsa eskisinin üstüne yazılır." açıklaması ve **"Masaüstüne kısayol oluştur"** düğmesi (`yap("masaustu_kisayolu")`). RGB'deki düğmenin adıyla harfi harfine aynı.
  - `tools/web_prototip.py`: `masaustu_kisayolu` kapalı işler listesine girer. `tools/arayuz_dene.py`: yöntem sahtelenir, deneme sırasında gerçek masaüstüne kısayol konmaz.
  - `tools/kilavuz.py` `METIN["ayarlar"]`'a "Kısayol" açıklaması (yoksa kılavuz bir sonraki üretimde durur).
- [ ] **4. Çalıştır:** `.venv/Scripts/python.exe -m pytest -q` → hepsi geçer.
- [ ] **5. Belgeler:** `README.md` Sistem satırına kısayol; `CLAUDE.md` kurulum satırına `calistirici` ve `masaustu_kisayolu`.
- [ ] **6. Commit:** `Sistem'e masaüstü kısayolu düğmesi`

### Görev 4: Karşılaştır, ölç, PR'ları aç

- [ ] **1. Önce / sonra ölçümü**, aynı bilgisayarda beşer ölçümün ortancası:

| Ölçüm | Nasıl |
|---|---|
| Sayfa çizimi | `testler/arayuz_olc.py`: RGB Sistem, Finans Bu Ay |
| Finans açılış süresi ve boştaki bellek | gerçek pencere, `FINANS_STUDIO_HOME` ve `STUDIO_TEMALARI` geçici klasörde; pencere hazır olana kadar geçen süre ve süreç ağacının belleği |
| RGB açılış süresi ve boştaki bellek | çalışan programın kapanması gerekir: önce İbrahim'e sor, izin yoksa PR'a "ölçülmedi" yaz |

%10'dan çok kötüleşen değer olursa birleştirmeden önce nedenini bul ve İbrahim'e söyle.

- [ ] **2. Görüntüler:** iki programın bütün sayfaları 1320 x 860 ve 1000 x 640'ta. Bakılacaklar:
  - RGB: her sayfada başlık bir kez; Işıklar'da dikey kaydırma yok (`#sayfa` için `scrollHeight <= clientHeight`), alttaki araçlar görünür; Tema'da soldaki panelin düğmelerine ulaşılır
  - Finans: dokuz menü öğesi ve "Mailleri çek" 640 px yükseklikte sığar; Tema ve Sistem'de sekme ve ay çubuğu yok
  - Yeni "Kısayol" düğmesi aynı sayfadaki tek düğmelerle aynı boyda
- [ ] **3. Bütün testler:** RGB `python testler/testleri_calistir.py` (24 test), Finans `.venv/Scripts/python.exe -m pytest -q`. Birbirine bağlı olmayan parçaları aynı anda çalıştır.
- [ ] **4. Son denetim:** iki dalın tamamını ayrı bir denetçi inceler; Review Focus tek tek bakılır. Önemli bulgular düzeltilir, testler yeniden çalışır.
- [ ] **5. PR'lar:** iki dalı gönder, iki PR aç; önce / sonra tablosu ve denenmeyenler yazılır. Birlikte birleştirmek için İbrahim'e sor.

## Bu adımda yok
- Kılavuz PDF'i yenilenmez: içindeki "Ayarlar" adı, İbrahim yeni kılavuz isteyene kadar eski kalır.
- Telefonun menüsü değişmez. Excel ve rapor panellerinin taşınması 3. adımda, kapanan paneller 4. adımdadır.
