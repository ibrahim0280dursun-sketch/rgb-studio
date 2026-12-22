# Özellikler 3. adım: Renk uyumu: uygulama planı

> **Uygulayan için:** superpowers:executing-plans ile görev görev uygulanır; her görevde önce test yazılır ve kaldığı görülür.

**Goal:** Programın vurgu renkleri ve Windows görev çubuğu, kullanıcının seçtiği kaynağa (duvar kağıdı ya da tema) uysun.

**Architecture:** Yeni `studio/renk_uyumu.py` yalnızca hesap yapar: açık duvar kağıdını bulur, rengini çıkarır, okunur parlaklığa çeker. `Kopru` sonucu temanın üstüne bindirir (`_gorunum`) ve görev çubuğu dosyasını boyar. Duvar kağıdı değişimini 3 saniyede bir dosya tarihine bakan tek iş parçacığı yakalar.

**Tech Stack:** Python (Pillow, colorsys), Wallpaper Engine `config.json` (yalnızca okunur), TranslucentTB `settings.json`, pywebview sayfası.

**Spec:** `../specs/2026-12-22-ozellikler-design.md`, bölüm 3

**Taban:** 14.8 (`origin/main` 9d353ae). Dal: `claude/renk-uyumu`. Klasörde başka oturum çalışıyorsa bitmesi beklenir.

## Ölçümler (İbrahim'in bilgisayarı, yalnızca okundu)
- Önizlemesi olan 22 atölye duvar kağıdının yalnızca **3'ünde** `schemecolor` gerçek bir renk; ötekilerde siyah / gri ya da yok. Asıl kaynak önizleme resmi olacak.
- Önizleme kuralıyla 13'ünden renk çıkıyor. 9'u siyah beyaz: renk yok.
- Bir dosyada `schemecolor` bozuk: `"0.27450980392156865. …"`. Okuyucu buna dayanmalı.
- Ana ekrandaki duvar kağıdı bizim editörün yaptığı "Noire night": `schemecolor` ve önizleme yok, rengi `tasarim.js` > `arkaRenk`te (beyaz / gri, yani renksiz).
- Düzen `layout: 1` (tek duvar kağıdı bütün ekranlara): `Monitor0` geçerli.
- Görev çubuğunun bütün renkleri `#00000000`. Yalnızca rengi değiştirip saydamlığı korursak masaüstünde **hiçbir şey görünmez** (Karar 1).

## Kararlar
1. **Tam saydam görev çubuğu:** uyum açıkken saydamlığı `00` olan duruma `40` (%25) verilir, kapatınca `00` geri gelir. Saydamlığı `00` olmayanlarınki aynen kalır. Tasarımdaki "saydamlık korunur" sözünü bu tek durumda değiştirir: **İbrahim onaylamalı.**
2. **Varsayılan kapalı.** Güncelleme kimsenin görev çubuğunu kendiliğinden boyamasın. Kutucuk (Özellikler) açık gelir, kaynak "Kapalı"dır.
3. **Renksiz duvar kağıdında** tema kendi renginde, görev çubuğu kullanıcının kendi renginde kalır.
4. **Programa özel görev çubuğu kuralları** ve "Normal" türündeki durumlar boyanmaz.
5. **Seçim Tema sayfasında**, ayrı kartta: Kapalı / Duvar kağıdı / Tema.

## Global Constraints
- Yalnızca `accent`, `accent2`, `heading` değişir. Tema dosyasına ve `user_themes`e yazılmaz.
- Wallpaper Engine dosyalarına hiç yazılmaz.
- Görev çubuğunun eski renkleri, dosya boyanmadan **önce** ayar dosyasına kaydedilir.
- Telefondan değiştirilemez (`telefon.IZINLI` değişmez); telefon sayfası renkleri `_gorunum`dan kendiliğinden alır.
- RGB ışıklara dokunulmaz.
- Testler gerçek Wallpaper Engine'i, TranslucentTB'yi ve masaüstünü kullanmaz.
- Metinler Türkçe. `APP_VERSION` elle artırılmaz.

## Review Focus
1. WE `config.json`'ı yazarken okunur (yarım JSON): son renk kalır, sonraki turda yeniden denenir (Görev 1, 3).
2. Program uyum açıkken çöker ya da kapanır: eski görev çubuğu renkleri kaybolmaz, boyalı renk "eski" diye saklanmaz (Görev 2).
3. Uyum açıkken kullanıcı Görev çubuğu sayfasından ayar değiştirir: kendi değişikliği kalır, kapatınca o gelir (Görev 2).
4. Tema düzenlenirken duvar kağıdı değişir: kaydedilmemiş taslağın görünümü ezilmez (Görev 4).
5. Açık temada (Aydınlık) ve koyu temada vurgu okunur kalır (Görev 1).

---

### Task 1: `renk_uyumu.py`: duvar kağıdından okunur renk

**Files:**
- Create: `program/dosyalar/studio/renk_uyumu.py`
- Modify: `studio/__init__.py` (`MODULES`), `duvar_studio/proje.py` (`duzen`in config okuması ortak yardımcıya ayrılır)
- Test: `testler/renk_test.py` (`TESTS` listesine eklenir)

**Interfaces:**
- Produces:
  - `proje.we_ayari(we=None) -> dict | None`: kullanıcının `general.wallpaperconfig` bölümü; okunamazsa None. `duzen` bunu kullanır.
  - `renk_uyumu.acik_duvar(ayar, ana: int) -> str`: ana ekranın duvar kağıdı klasörü ya da "".
  - `renk_uyumu.duvar_rengi(klasor) -> tuple[str, str] | None`: iki ham renk; renksizse None.
  - `renk_uyumu.uyarla(tema: dict, renkler) -> dict`: üç rengi değişmiş **yeni** tema.

- [ ] **Step 1: Testi yaz.** Geçici klasörde sahte `project.json`, `tasarim.js` ve Pillow ile üretilmiş önizlemeler:

```python
# hangi duvar kağıdı
s = {"Monitor0": {"file": "C:/a/x.mp4"}, "Monitor1": {"file": "C:/b/y.mp4"}}
assert acik_duvar({"layout": 1, "selectedwallpapers": s}, ana=1) == "C:/a"      # uzat / kopyala: Monitor0
assert acik_duvar({"layout": 0, "selectedwallpapers": s}, ana=1) == "C:/b"
assert acik_duvar({"layout": 0, "selectedwallpapers": {"Monitor0": s["Monitor0"]}}, ana=1) == "C:/a"
for bozuk in (None, {}, {"selectedwallpapers": None}, {"selectedwallpapers": {"Monitor0": {}}}):
    assert acik_duvar(bozuk, 0) == ""
# sıra: schemecolor -> arkaRenk -> önizleme -> yok
assert ton(duvar_rengi(proje(scheme="0.13 0.27 0.37")))  ~ mavi
assert ton(duvar_rengi(proje(scheme="0.9 0.1 0.1.")))    ~ kırmızı              # sondaki nokta
assert ton(duvar_rengi(proje(scheme="0 0 0", onizleme=kirmizi))) ~ kırmızı      # siyah = belirtilmemiş
assert ton(duvar_rengi(proje(arkaRenk=["#ff0000", "#00ff00"])))  ~ kırmızı
for renksiz in (proje(), proje(scheme="0 0 0", onizleme=siyah_beyaz), proje(scheme="x"), "yok"):
    assert duvar_rengi(renksiz) is None
# okunurluk: hazır üç temada da, 24 tonun hepsinde
u = uyarla(tema, (renk, renk2))
assert karsitlik(u["accent"], tema["bg"]) >= 3 and karsitlik(u["accent"], "#ffffff") >= 3
assert {k for k in tema if u[k] != tema[k]} <= {"accent", "accent2", "heading"}
assert u["heading"][:7] == u["accent"][:7] and u["heading"][7:] == tema["heading"][7:]
assert uyarla(tema, None) == tema
```
- [ ] **Step 2:** `python testler/testleri_calistir.py renk_test` → `ModuleNotFoundError` ile kalır.
- [ ] **Step 3: Uygula.**
  - Renkli sayılma: `schemecolor` ve `arkaRenk` için en büyük − en küçük kanal ≥ 0,1.
  - Önizleme: `cizim.js` > `palet` kuralının Python karşılığı (64×36, 24 ton kovası, ağırlık c², eşik 0,0002). Eşik gerçek 22 önizlemede denendi. GIF'in ilk karesi alınır.
  - `accent2`: ikinci renk; yoksa aynı tonun açığı.
  - Okunurluk: ton korunur, doygunluk 0,75, parlaklık ikili aramayla seçilir: zemine ve beyaza karşı en az 3:1. İkisi birden olmuyorsa zemin kazanır.
- [ ] **Step 4:** `renk_test` ve `duvar_test` geçer.
- [ ] **Step 5:** Commit: `Renk uyumu: duvar kağıdından okunur renk`

---

### Task 2: Görev çubuğunu boyama ve geri alma

**Files:**
- Modify: `studio/gorev_cubugu.py`, `studio/ayarlar.py` (`DEFAULTS`)
- Test: `testler/renk_test.py`

**Interfaces:**
- Produces:
  - `gorev_cubugu.renkler(ayar) -> dict[str, str]`: durum → renk.
  - `gorev_cubugu.boya(ayar, renk, asil) -> dict`: yeni ayar. `renk` None: yalnızca `asil` renkler geri yazılır.
  - `DEFAULTS["renk_kaynak"] = ""` (`""` | `"duvar"` | `"tema"`), `DEFAULTS["renk_son"] = None`, `DEFAULTS["renk_gorev"] = None` (kullanıcının asıl renkleri; None = boyalı değil).

- [ ] **Step 1: Testi yaz:**

```python
b = boya(ayar, "#8b5cf6", renkler(ayar))
assert b["desktop_appearance"]["color"] == "#8B5CF640"             # 00 -> 40 (Karar 1)
assert b["maximized_window_appearance"]["color"] == "#8B5CF680"    # 80 korunur
assert b["search_opened_appearance"] == ayar["search_opened_appearance"]       # "normal": dokunulmaz
assert b["maximized_window_appearance"]["rules"] == ayar["maximized_window_appearance"]["rules"]
assert boya(b, None, renkler(ayar)) == ayar                        # tam geri dönüş; accent, blur, bilinmeyen alanlar aynı
assert boya(b, "#ff0000", renkler(ayar))["maximized_window_appearance"]["color"] == "#FF000080"   # ikinci boyama asıldan hesaplanır
```
- [ ] **Step 2:** Test `AttributeError` ile kalır.
- [ ] **Step 3: Uygula.** Yazma `_dosyaya` ile; içerik değişmediyse dosyaya dokunulmaz (TranslucentTB izliyor).
- [ ] **Step 4:** `renk_test`, `arayuz_test` geçer.
- [ ] **Step 5:** Commit: `Görev çubuğu: rengi boyama ve geri alma`

---

### Task 3: Köprü: kaynak seçimi, bindirme, izleme

**Files:**
- Modify: `studio/ozellikler.py` (Masaüstü: `("renk", "Renk uyumu")`), `studio/kopru.py`, `studio/pencere.py`
- Test: `testler/renk_test.py`, `testler/ozellik_test.py` (özellik sayısı 10 → 11)

**Interfaces:**
- Consumes: Görev 1 ve 2.
- Produces:
  - `Kopru.renk_uyumu() -> {"kaynak", "acik", "we", "renk"}`: `renk` o an uygulanan vurgu ya da "".
  - `Kopru.renk_kaynak(k) -> {"gorunum", **renk_uyumu()}` ya da `{"hata"}`.
  - `Kopru._renk_uygula()`: rengi hesaplar, görev çubuğunu boyar ya da geri alır; vurgu değiştiyse True.
  - `Kopru.renk_izle()`: iş parçacığının döngüsü; `pencere.run` başlatır.
  - uiq olayı `"gorunum"` → sayfada `olay("gorunum")`.

- [ ] **Step 1: Testi yaz** (`gorev_cubugu.yol`, `kutuphane.we_klasoru`, `ekranlar` sahte):
  - Varsayılan: `_gorunum()` ve görev çubuğu dosyası baytı baytına değişmez.
  - `"duvar"`: `--vurgu` duvar kağıdının tonu, `user_themes` aynı; dosya boyalı; `renk_gorev` asıl renkler.
  - `_renk_uygula()` iki kez: `renk_gorev` hâlâ asıl renkler (boyalı renk "eski" olmaz).
  - Yeniden açılış: aynı ayarla yeni `Kopru`, sonra `renk_kaynak("")` → dosya asıl hâline döner.
  - Yazma sırası: `gorev_cubugu._dosyaya` hata verirse `renk_gorev` ayar dosyasına yazılmış olur, sayfaya hata döner.
  - `gorev()` kullanıcının asıl renklerini gösterir. `gorev_yaz` ile değişen renk `renk_gorev`e girer, dosya boyalı kalır; kapatınca yeni renk gelir.
  - `"tema"`: `_gorunum` değişmez, görev çubuğu temanın `accent` renginde; `tema_uygula` sonrası yeni renge döner.
  - Renksiz duvar kağıdı: tema ve görev çubuğu asıl renginde.
  - Yarım `config.json`: renk aynı kalır, istisna yok; düzelince değişir.
  - `tema_onizle(taslak)`: bindirme uygulanmaz; `tema_onizle(None)`: uygulanır.
  - `ozellik("renk", False)`: ikisi de geri döner, `renk_kaynak` ayarı silinmez; açınca sürer.
  - Görev çubuğu dosyası yoksa (sayfa hiç açılmadı): hata yok, dosya oluşturulmaz.
  - `sifirla` ayarları silmeden önce görev çubuğunu geri alır.
- [ ] **Step 2:** Test kalır.
- [ ] **Step 3: Uygula.**
  - `renk_son`: son bulunan iki renk; açılışta temanın bir an eski renkte görünmesini önler.
  - Tek kilit: `_renk_uygula`, `gorev_yaz` ve `renk_kaynak` aynı anda dosyaya yazmaz.
  - `renk_gorev` yazılınca `App._save_now()` çağrılır, sonra dosya boyanır.
  - `renk_izle`: 3 sn'de bir; kaynak `"duvar"` ve özellik açıksa `config.json` ile duvar kağıdının `project.json` tarihine bakar, değiştiyse `_renk_uygula`. Ana ekranın sırası `ekran.ekranlar()`dan değil `EnumDisplayMonitors` sırasından alınır (o liste birincili başa koyuyor).
  - Yeniden boyayan yerler: `tema_uygula`, `tema_sil`, `duvar_yolu_sec`, `gorev_calistir(True)`, `ozellik("gorev", True)`, `_ozellik_renk`, açılış.
- [ ] **Step 4:** `renk_test`, `ozellik_test`, `arayuz_test` geçer.
- [ ] **Step 5:** Commit: `Renk uyumu: kaynak seçimi, duvar kağıdını izleme`

---

### Task 4: Sayfalar

**Files:**
- Modify: `arayuz/sayfalar/tema.js`, `arayuz/sayfalar/gorev.js`, `arayuz/kopru.js`
- Test: `testler/gercek_pencere.py`

**Interfaces:**
- Consumes: `renk_uyumu`, `renk_kaynak`, `olay("gorunum")`, `tema_onizle(null)`.

- [ ] **Step 1: Testi yaz:** Tema sayfasında üç düğme eşit genişlikte; "Tema" seçilince seçili görünür; özellik kapalıyken kart yok; taslak varken `olay("gorunum")` `--vurgu`yu değiştirmez, taslak yokken değiştirir; JavaScript hatası yok.
- [ ] **Step 2:** Test kalır.
- [ ] **Step 3: Uygula.**

| Yer | Metin |
|---|---|
| Kart başlığı | Renk uyumu |
| Düğmeler | Kapalı / Duvar kağıdı / Tema (WE yoksa "Duvar kağıdı" düğmesi yok) |
| Açıklama | Duvar kağıdı: programın vurgu renkleri ve görev çubuğu duvar kağıdına uyar. Tema: görev çubuğu temanın vurgu rengine uyar. Temaların ve görev çubuğu ayarların silinmez, kapatınca geri gelir. |
| Renksizse (uyarı) | Bu duvar kağıdında belirgin bir renk yok; temanın kendi renkleri kullanılıyor. |
| Seçili tema kartı, kaynak duvar kağıdıyken | Vurgu, İkinci vurgu ve Başlık zemini şu an duvar kağıdından geliyor. Burada seçtiklerin renk uyumu kapanınca görünür. |
| Görev çubuğu sayfası, uyum açıkken | Renkler şu an renk uyumundan geliyor (Tema sayfası). Burada seçtiğin renk, uyum kapanınca kullanılır. |
| Görev çubuğu kapalıyken karta ek | Görev çubuğunun da uyması için Görev çubuğu sayfasından aç. |

  - `vazgec` taslak yerine `tema_onizle(null)` ister (yoksa bindirme kaybolur).
- [ ] **Step 4:** `gercek_pencere` geçer. Üç hazır temada, dar ve geniş pencerede ekran görüntüsüne bakılır.
- [ ] **Step 5:** Commit: `Tema sayfasında renk uyumu kartı`

---

### Task 5: Belgeler, gerçek deneme, yayın

- [ ] `CHANGELOG.md` (yayındaki sürümün bir üstü), `CLAUDE.md` (dosya tablosu, dosya ve test sayısı).
- [ ] Bütün testler, üç grup aynı anda.
- [ ] Bağımsız inceleme (tek, taze bağlam); önemli bulgular tek turda düzeltilir.
- [ ] Gönder, PR aç. Birleştirme ayrı onay ister.
- [ ] İbrahim'in bilgisayarında, onunla birlikte: duvar kağıdını değiştir → renk birkaç saniyede değişiyor mu; kapat → görev çubuğu eski hâline dönüyor mu.

## Bilinmeyenler
- WE `config.json`'ı değişiklikte hemen mi yazıyor, oynatma listesi ilerleyince `file` güncelleniyor mu.
- `layout: 0`da `MonitorN` sırası Windows'unkiyle aynı mı.
- `40` saydamlık her görev çubuğu türünde beklenen gibi görünüyor mu.

Üçü de gerçek denemede görülür. Yanlış çıkarsa en kötü sonuç rengin geç ya da öteki ekrandan gelmesidir; kullanıcının ayarı bozulmaz.

## Kapsam dışı
RGB ışıkları duvar kağıdına uydurmak, duvar kağıdının rengini değiştirmek, telefondan seçmek, geçiş animasyonu, ekran başına ayrı renk.
