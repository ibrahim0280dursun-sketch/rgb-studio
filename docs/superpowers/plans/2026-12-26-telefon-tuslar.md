# Telefonda yatay tuş ızgarası: uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Telefon yan çevrilince kumanda, düzenlenebilen Stream Deck benzeri bir tuş ızgarasına dönüşür.

**Architecture:** Düzen PC'de tek ayardır (`deste`), `studio/deste.py` doğrular. Izgara `arayuz/telefon/deste.js`'tedir ve işleri telefon sayfasının bugün kullandığı komutlarla yapar; yeni komut yalnızca düzeni okumak / kaydetmek (1. güncelleme) ile kısayol ve makro (2. güncelleme) içindir. Android kabuğu tam ekranı, ekranın açık kalmasını ve kararmasını sağlar.

**Tech Stack:** Python, düz JS ve CSS, Java (Gradle yok). Yeni bağımlılık yok.

**Spec:** `docs/superpowers/specs/2026-12-26-telefon-tuslar-design.md`

## Global Constraints
- Yollar `program/dosyalar/`a göredir; `testler/`, `android/` depo kökündedir.
- Dal `claude/telefon-tuslar`. **Proje klasöründe dal değiştirilmez**: orada başka oturumlar çalışıyor, program da oradan açılıyor. İş ayrı git çalışma alanında yapılır.
- Arayüz metinleri Türkçe, yazı `el()` / `textContent` ile. Renkler tema değişkenlerinden. Izgaradaki bütün tuşlar aynı boyda.
- Uygulama, kısayol ve makro `phone_mouse`; uyut / kapat `phone_power` ister. `EVDE` listesinden hiçbir ad çıkarılmaz.
- Tuş boyları tam olarak `4x2`, `5x3`, `6x3`.
- `APP_VERSION` elle değişmez; `CHANGELOG.md`'ye satır eklenir. Yeni modül `CLAUDE.md` tablosuna ve `testler/testleri_calistir.py` `TESTS` haritasına yazılır.
- Her güncelleme sonunda push + PR sormadan; birleştirme İbrahim'in onayıyla. Oyun öndeyken pencere açan deneme yapılmaz.

## Review Focus
1. Tuşun hedefi silinmiş (efekt, şema, mod, ses çıkışı): tuş soluk görünür, dokununca "Artık yok" yazar, başka iş yapmaz (Görev 3).
2. Dikeyde telefon klavyesi açılınca görünür alan yatıklaşır: ızgara açılmaz (Görev 3).
3. 6x3'ten 4x2'ye geçince tuşlar kaybolmaz, sonraki sayfaya kayar (Görev 1 ve 3).
4. Kararmış ekrana dokununca yalnızca ekran açılır, altındaki tuş çalışmaz (Görev 5).
5. "Basılı tuttukça" türündeki makro çalışırken telefon koparsa sonsuza kadar sürmez (Görev 6).

---

## 1. güncelleme

### Görev 1: Düzenin saklanması ve doğrulanması

**Files:** Create `studio/deste.py`. Modify `studio/ayarlar.py` (`DEFAULTS`), `studio/kopru_telefon.py`, `studio/telefon.py`. Test `testler/arayuz_test.py` (telefon izinleri bölümü), `testler/telefon_test.py`.

**Interfaces (üretir):**
- Tuş: `{"is": str, "d": str|int, "ad": str, "simge": str, "renk": str}`; `ac` işinde ayrıca `"ekran": int`. Boş yer `None`.
- Deste: `{"yatay": bool, "boy": "5x3", "acik": bool, "karart": int, "titre": bool, "tuslar": [tuş|None, …]}`. `tuslar` tek düz listedir; telefon onu boya göre sayfalara böler. `karart` dakikadır: 0, 1, 5, 15.
- `deste.ISLER = ("guc", "efekt", "sema", "parlaklik", "kip", "medya", "sessiz", "cikis", "ac", "bilgisayar")`
- `deste.temizle(d, uygulama_mi) -> dict`; `uygulama_mi(ac: str) -> bool` izinli uygulamayı söyler.
- `Kopru.deste() -> dict`, `Kopru.deste_kaydet(d) -> dict` (kaydedilen temiz hâl).

- [ ] **Adım 1: Kalan testi yaz** (`arayuz_test.py`, "seçilen ekranda aç" satırlarının ardına; `_ek._liste` ve `_ac` oradan gelir)

```python
_o = {"is": "ac", "d": "C:\\Oyun Yeri\\o.exe", "ad": "Oyun", "ekran": 1}
v = k.deste_kaydet({"boy": "9x9", "karart": 7, "tuslar": [_o, None, {"is": "ac", "d": "calc.exe"}, {"is": "yok"}, "çöp",
                    {"is": "parlaklik", "d": 500}, {"is": "medya", "d": "sil"}, {"is": "bilgisayar", "d": "yeniden"},
                    {"is": "guc", "ad": "x" * 99, "renk": "red"}, None, None]})
assert (v["boy"], v["karart"]) == ("5x3", 5)
assert [t and t["is"] for t in v["tuslar"]] == ["ac", None, None, None, None, "parlaklik", None, None, "guc"]     # yerler kaymaz, sondaki boşlar atılır
assert v["tuslar"][5]["d"] == 100 and len(v["tuslar"][8]["ad"]) == 40 and v["tuslar"][8]["renk"] == ""
assert k.deste() == v == app.s["deste"] and len(k.deste_kaydet({"tuslar": [{"is": "guc"}] * 200})["tuslar"]) == 90
k.deste_kaydet({"tuslar": [_o]}); _ac.clear()
assert k.ekranda_ac(_o["d"], 1) and _ac                       # kısayollarda olmasa da destede: açılır
k.deste_kaydet({"tuslar": []})
try: k.ekranda_ac(_o["d"], 1); assert False
except ValueError: pass
assert k.deste_kaydet(None)["tuslar"] == [] and r.DEFAULTS["deste"]["tuslar"]
```

`telefon_test.py`'de: `assert "deste" in IZINLI and "deste" not in EVDE and "deste_kaydet" in EVDE and "deste" in OKUMA` (modül adıyla).

- [ ] **Adım 2:** `python testler/testleri_calistir.py arayuz_test telefon_test`. Beklenen: `deste_kaydet` / `IZINLI` hatasıyla kalır.
- [ ] **Adım 3: Yaz.** `temizle`: sözlük olmayan girdi boş deste sayılır; tanınmayan `boy` → `5x3`, `karart` → 5; `yatay` / `acik` / `titre` yoksa `True`; en çok 90 tuş. Geçersiz tuş `None` olur. `ad` 40, `simge` 8 karakter; `renk` `#rrggbb` ya da `""`. `d` kuralları: `parlaklik` 0–100 tam sayı; `medya` `onceki oynat sonraki ses_ac ses_kis`; `bilgisayar` `uyut kapat`; `ac` `ekranda.ADRES` ya da `uygulama_mi`; `guc` / `sessiz` `""`; ötekiler boş olmayan en çok 200 karakterlik metin (silinmiş hedef burada elenmez, telefon soluk gösterir).
  Köprüde `uygulama_mi`: `ekranda.uygulamalar()`, `screen_items` ya da şu anki destede olan. `phone_mouse` kapalıyken yeni uygulama eklenemez, destedeki kalır. `ekranda_ac` denetimi destedeki uygulamayı da kabul eder. `deste` `IZINLI` ve `OKUMA`'ya, `deste_kaydet` `IZINLI` ve `EVDE`'ye.
  `DEFAULTS["deste"]`: `yatay: True, boy: "5x3", acik: True, karart: 5, titre: True` ve sırayla: ışık aç / kapat, Oyun modu (`kip` `oyun`), YouTube (ekran 1), parlaklık 30, parlaklık 100, önceki, oynat, sonraki, ses kıs, ses aç, sessiz, uyut.
- [ ] **Adım 4:** Aynı komut geçer; ardından `python testler/testleri_calistir.py deste`.
- [ ] **Adım 5: Commit** `Telefon tuşları: düzen PC'de saklanır`

### Görev 2: Android kabuğu 2.5

**Files:** Modify `android/src/com/rgbstudio/kumanda/MainActivity.java`, `android/AndroidManifest.xml`, `arayuz/telefon/telefon.js` (`KABUK_SURUM = 8`), `arayuz/telefon/rgb-studio.apk`.

**Interfaces (üretir):** `Kabuk.ekran(boolean tam, boolean acik, boolean kisik)`. `tam`: durum ve gezinme çubukları gizli, kenardan kaydırınca geçici görünür. `acik`: `FLAG_KEEP_SCREEN_ON`. `kisik`: pencere parlaklığı 0.01, değilse sistemin değeri.

- [ ] **Adım 1:** `versionCode="8"`, `versionName="2.5"`, `VIBRATE` izni. `KABUK_SURUM` henüz 7: `python testler/testleri_calistir.py telefon_test` sürüm eşitliğinde kalmalı.
- [ ] **Adım 2:** `KABUK_SURUM = 8`, `Kabuk.ekran` (arayüz iş parçacığında). `renkle()` da aynı `setSystemUiVisibility` değerini yazdığı için `tam` alanda tutulur ve ikisi tek yerde birleşir: tema değişince tam ekran bozulmaz. `BAS` sayfasına dönünce üçü de `false` olur (bağlantı ekranı karanlık kalmasın).
- [ ] **Adım 3:** Test geçer. Commit `Telefon uygulaması 2.5: tam ekran ve açık kalan ekran`, push; Actions "Telefon uygulaması" yeşil olmalı.
- [ ] **Adım 4:** `gh run download` ile imzalı APK'yı al (günlükte "İmza anahtarı yok" uyarısı olmamalı), `arayuz/telefon/rgb-studio.apk` yerine koy, commit et.

### Görev 3: Izgara

**Files:** Create `arayuz/telefon/deste.js`. Modify `arayuz/telefon/index.html` (`<div id="deste" hidden>`; `telefon.js`'ten sonra `deste.js`), `telefon.css`, `telefon.js`. Test `testler/telefon_test.py`.

**Interfaces:**
- Kullanır: Görev 1 `deste` biçimi, Görev 2 `Kabuk.ekran`; `telefon.js`'ten `py eylem tus pencere el uyar isik kipler gucAcik fareAcik UZAK KABUK sesYokla`.
- Üretir: `desteOku()`, `desteYon()` (yön ya da ayar değişince), `desteCiz()`, `desteBas(t)`, `desteAcik` (bool), `desteKaydet(d)`, `ISLER[is] = {ad, simge, evde, hedefler(), acikMi(d), varMi(d), yap(t)}`. Görev 4 ve 6 `ISLER`'i kullanır.

- [ ] **Adım 1:** `telefon_test.py`'de sunulan dosyalar ve `innerHTML` denetimi listelerine `deste.js` ekle; dosya yokken kalmalı.
- [ ] **Adım 2: Yön.** Izgara şu üçü birden doğruysa açılır: `deste.yatay`, `(pointer: coarse)`, `screen.orientation.type` `landscape` ile başlıyor. Görünür alanın en / boy oranı kullanılmaz (klavye açılınca yanılır). `screen.orientation` yoksa `(orientation: landscape)`. Açılınca `#ana` ve `#alt-menu` gizlenir; eşleşme ekranı açıkken ızgara açılmaz; bağlantı şeridi üstte görünür kalır.
- [ ] **Adım 3: Çizim.** Boy `s x r`: her sayfa CSS ızgarası, `repeat(s, minmax(0, 1fr))` / `repeat(r, minmax(0, 1fr))`, alanı doldurur, çentik için `env(safe-area-inset-*)`. Sayfalar yatay `scroll-snap`, altta noktalar ve ⚙. Boş yer soluk "+". Yanma: güç, `isik.hedef ?? isik.mod`, `kipler.acik`, ana sesin sessizi, seçili çıkış; `aria-pressed` ile. Yalnızca veri değişince yeniden çizilir (`degistiyse`).
- [ ] **Adım 4: İşler.**

| `is` | Komut |
|---|---|
| `guc` | `guc(!gucAcik)` |
| `efekt` / `sema` | `mod_uygula(d)` / `sema_yukle(d)` |
| `parlaklik` | `kaydirici("parlaklik", d, true)` |
| `kip` | `tel_kip_ac(d)` |
| `medya` | `medya(d)` |
| `sessiz` | `ses_ayar("ana", null, !sessiz)` |
| `cikis` | `ses_cihaz(d)` |
| `ac` | `ekranda_ac(d, ekran)` (Ekran sayfasına ya da Fare'ye geçmez) |
| `bilgisayar` | `kapat`: onay penceresi, sonra bugünkü geri sayım; `uyut`: hemen |

  `UZAK` iken yalnızca `guc efekt sema parlaklik bilgisayar` çalışır. Soluk tuşun yazıları: "Yalnızca evdeki ağda çalışır", "Artık yok", "Bilgisayarda izin ver: Sistem > Telefondan kontrol". Yanıt gelene kadar aynı tuş ikinci kez çalışmaz. `titre` açıksa `navigator.vibrate(15)`.
- [ ] **Adım 5:** `sesYokla` koşulu: Ses bölümü açık **ya da** ızgara açık ve destede `sessiz` / `cikis` var. `yokla` sonunda `desteCiz`, `baslat`'ta `desteOku`.
- [ ] **Adım 6:** `python testler/testleri_calistir.py telefon_test` geçer. `arayuz_dene.py` ile sahte sunucuda, dokunmatik 844x390 ve 740x360 görünümde: üç boyda tuşlar eşit, yazı taşmıyor, sayfa kaymıyor, açık ve koyu tema okunuyor. Review Focus 1–3 tek tek denenir. İbrahim'in gerçek ışıkları ve sesi bu denemede değiştirilmez.
- [ ] **Adım 7: Commit** `Telefon yan çevrilince tuş ızgarası`

### Görev 4: Düzenleme

**Files:** Modify `arayuz/telefon/deste.js`, `telefon.css`.

**Interfaces:** Kullanır `ISLER`, `desteKaydet`. Üretir `tusFormu(i)`, `duzenle(acik)`.

- [ ] **Adım 1: Tuş formu.** "+" ya da düzenlerken tuşa dokununca açılır: iş türü, hedef (`hedefler()`; uygulamada `adayBul` ve ekran seçimi), ad (boşsa hedefin adı), simge (yaklaşık 40'lık hazır liste ya da yok), renk (`renkSec` ya da temanın rengi), Vazgeç / Kaydet / Tuşu sil. Form açıkken telefon dikey çevrilirse yazılanlar durur, yatayda kaldığı yerden sürer. Evin dışında düzenleme kapalıdır.
- [ ] **Adım 2: Taşıma.** Düzenlerken tuş sürüklenip başka yere bırakılınca ikisi yer değiştirir; sayfa kaydırması o sırada kapalıdır, kenarda 600 ms durunca komşu sayfaya geçer. Kaydetme bırakınca bir kez. Hata olursa eski düzen geri çizilir.
- [ ] **Adım 3:** Sonda boş sayfa yalnızca düzenlerken görünür (en çok 90 tuş).
- [ ] **Adım 4:** Sahte sunucuda ekle, değiştir, sayfalar arası taşı, sil, yenile: düzen aynı gelir. Commit `Telefon tuşları düzenlenebilir`

### Görev 5: Ayarlar ve kararma

**Files:** Modify `arayuz/telefon/deste.js`, `index.html`, `telefon.css`, `CHANGELOG.md`, `CLAUDE.md`, `testler/testleri_calistir.py`.

- [ ] **Adım 1: ⚙ penceresi:** Tuş boyu (4x2 / 5x3 / 6x3), Ekran açık kalsın, Kararsın (Hiç / 1 / 5 / 15 dakika), Titreşim, Yatayda tuşlar açılsın, Düzenle. Uygulama eskiyse (`KABUK.surum() < 8`) ya da tarayıcıdaysa "Ekran açık kalsın" yerine: "Bunun için telefon uygulamasını güncelle" / "Yalnızca telefon uygulamasında çalışır".
- [ ] **Adım 2:** PC sayfasına "Tuş ızgarası" bölümü: aynı "Yatayda tuşlar açılsın" düğmesi. Izgara kapatılınca geri açmanın yolu budur.
- [ ] **Adım 3: Kararma.** Süre dolunca tam ekran siyah katman ve `Kabuk.ekran(true, acik, true)`. İlk dokunuşu katman yutar, yalnızca ekran açılır. Izgaradan çıkınca `Kabuk.ekran(false, false, false)`.
- [ ] **Adım 4:** Sahte sunucuda süreyi kısaltıp dene: karanlıktaki dokunuş komut göndermiyor (ağ listesinde yok).
- [ ] **Adım 5:** `CHANGELOG.md`, `CLAUDE.md` (telefon paragrafı ve `deste.py` satırı), test haritası. Bütün takım: `python testler/testleri_calistir.py`.
- [ ] **Adım 6:** Commit, push, PR. İbrahim gerçek telefonda dener: çevirme, ekranın açık kalması, kararma, titreşim. Birleştirme onayı istenir.

---

## 2. güncelleme (1. birleştikten sonra, yeni dal `claude/telefon-kisayol`)

### Görev 6: Klavye kısayolu ve makro

**Files:** Modify `studio/tuslar.py`, `studio/deste.py`, `studio/kopru_telefon.py`, `studio/telefon.py`, `arayuz/telefon/deste.js`, `CHANGELOG.md`, `CLAUDE.md`. Test `testler/tuslar_test.py`, `arayuz_test.py`, `telefon_test.py`.

**Interfaces (üretir):**
- `ISLER`'e `"tus"` (`d`: `"sc:1D+sc:2A+sc:32"`, 1–5 kod, hepsi `tuslar._CODE`'a uyar, fare ve tekerlek hariç) ve `"makro"` (`d`: makronun adı).
- `KeyMap.combo(kodlar: list[str])`: sırayla basar, ters sırayla bırakır; hata olsa da bırakır.
- `KeyMap.play(name: str) -> bool`: çalışmıyorsa başlatır (`True`), `hold` / `toggle` çalışıyorsa durdurur (`False`), `once` çalışıyorsa dokunmaz (`True`). Tuş atamaları kapalı (`on=False`) olsa da çalışır; bilinmeyen ad `ValueError`.
- `Kopru.tel_tuslar() -> {"tuslar": [[kod, ad], …], "makrolar": [ad, …]}`, `tel_kisayol(d)`, `tel_makro(ad)`; üçü de `_fare_izni()` ister ve `IZINLI` + `EVDE`'dedir. "Tuş atamaları" özelliği kapalıysa makro `PermissionError(KAPALI)` verir.

- [ ] **Adım 1: Kalan testi yaz** (`tuslar_test.py`; `K.send` kayda bağlı, `gelen` listesi `(kod, bas)` tutar)

```python
gelen.clear(); K.combo(["sc:1D", "sc:2A", "sc:32"])
assert gelen == [("sc:1D", True), ("sc:2A", True), ("sc:32", True), ("sc:32", False), ("sc:2A", False), ("sc:1D", False)]
K.configure({"on": False, "macros": [{"name": "tut", "mode": "hold", "steps": [{"k": A, "d": True, "w": 5}, {"k": A, "d": False, "w": 5}]}]})
gelen.clear(); assert K.play("tut") is True; time.sleep(.1); assert K.play("tut") is False
time.sleep(.1); n = len(gelen); assert n and gelen[-1] == (A, False); time.sleep(.1); assert len(gelen) == n and not K.playing
try: K.play("yok"); assert False
except ValueError: pass
```

  `arayuz_test.py`: `phone_mouse` kapalıyken üç yöntem `PermissionError`; `deste_kaydet` `"mouse:left"`, `"sc:1D+çöp"` ve 6 kodlu `tus`'u atar. `telefon_test.py`: üç ad `EVDE`'de.
- [ ] **Adım 2:** `python testler/testleri_calistir.py tuslar_test arayuz_test telefon_test` kalır.
- [ ] **Adım 3: Yaz.** `hold` türü makro telefonda bas / bırak yerine dokun / yine dokun ile çalışır. Telefon koparsa makro sürmesin diye telefondan başlatılan `hold` ve `toggle` 60 sn sonra kendiliğinden durur; testte süre değiştirilebilir olsun (`KeyMap.TEL_SN = 60`) ve kısaltılıp denensin.
- [ ] **Adım 4:** Testler geçer. Tuş formuna "Klavye kısayolu" (Ctrl, Shift, Alt, Windows düğmeleri + tuş listesi) ve "Makro" (listeden; makro yoksa "Makroları bilgisayarda Tuşlar sayfasından kaydet") eklenir.
- [ ] **Adım 5:** Bütün takım, Not Defteri'nde Ctrl+A ve bir makro denemesi. `CHANGELOG.md`, `CLAUDE.md`, commit, push, PR; birleştirme onayı.
