# Kapanan paneller ve "?": uygulama planı (4. adım)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Amaç:** İki programda da panel, başlığına tıklayınca kapansın ve öyle hatırlansın; Finans Studio'daki açıklamalar RGB Studio'daki gibi "?" altına girsin.

**Mimari:** RGB'nin "?" kodu ve kuralları yeni `ortak.js` ile `ortak.css`'e taşınır, kapanma da oraya yazılır. Tek bir `MutationObserver` sayfaya sonradan eklenen panelleri de hazırlar; sayfa kodları değişmez. Her program yalnızca iki şey sağlar: açık sayfanın adı (`#sayfa[data-sayfa]`) ve Python'daki `katla(ad, kapali)`.

**Araçlar:** Python 3.11+, düz HTML / CSS / JS. Yeni paket yok.

**Tasarım:** `docs/superpowers/specs/2026-12-22-ortak-gelistirme-design.md`, 4. bölüm

## Başlangıç
- RGB: `claude/kapanan-paneller` dalı açık (bu plan orada). Finans: güncel `main`'den aynı adla dal aç. İki depoda `git status --short` boş olmalı.
- Kod değişmeden Görev 5'teki "önce" ölçümlerini ve ekran görüntülerini al.

## Genel kurallar
- Kopya klasör ya da worktree açma. `ortak.css` ve `ortak.js` iki depoda birebir aynıdır: birinde değişince ötekine kopyala.
- Tarayıcı deposu (`localStorage`) kullanılmaz. RGB ayarının adı `katli_paneller`'dir (`kapali` özellikler için dolu); Finans'ta da aynı ad.
- İlk açılışta bütün paneller açıktır. Hesaplara (`app/data`) dokunulmaz.
- Arayüz yazıları, yorumlar ve commit mesajları Türkçe; commit sonunda `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Sürüm numarasına dokunma.
- Finans'ta commit kimliği: `git -c user.name="Claude" -c user.email="noreply@anthropic.com"`.
- Çalışan RGB Studio'yu İbrahim'e sormadan kapatma; FC27 öndeyken pencere açma. Gerçek veriye dokunma. `tools/kilavuz.py`'yi çalıştırma.
- PR açmak serbest, birleştirmek İbrahim'in ayrı onayına bağlı.

## Review Focus
1. Finans sayfası her işlemden sonra yeniden çizilir: kapalı panel kapalı, kaydırma yeri aynı kalmalı (Görev 3).
2. Başlıktaki "?", "Yenile", "Tümünü seç" paneli kapatmamalı; Enter ve boşluk bir kez çalışmalı, iki kez değil (Görev 2).
3. Elle uzatılmış panel kapanınca boş kutu kalmamalı, açılınca eski boyuna dönmeli; yan yana iki panelden kapalı olan öteki kadar uzun boş kutu olmamalı (Görev 2 ve 3).
4. Bozuk ayar (`null`, sayı, düz yazı, bozuk JSON) iki programın da açılışını durdurmamalı (Görev 2 ve 3).
5. "Gizli" seçiliyken hiçbir rakam, hata, durum ya da sınır yazısı kaybolmamalı (Görev 4).

---

### Görev 1: "?" ortak dosyaya taşınır (RGB)

**Dosyalar:**
- Yeni: `program/dosyalar/arayuz/ortak.js`
- Değişir: `arayuz/kopru.js` (42-93: `ipucu` … `MutationObserver`), `arayuz/index.html`, `arayuz/stil.css` (26-39), `arayuz/ortak.css`
- Test: `testler/ortak_test.py`

**Sağladığı:** `ipucu(yazi) -> <p class="aciklama not">`, `ortakHazirla()` (gözlemcinin çağırdığı işlev; sayfayı kendisi çizen program da çağırabilir). Kullandığı: `el` (iki `kopru.js`'te de var), `#soru-kutu`.

- [ ] **1. Testi yaz** (`ortak_test.py`, `print`'ten önce; var olan `oteki` denetimi iki dosyayı gezecek biçimde değişir):

```python
h = oku("index.html")
assert 0 < h.find("ortak.js") < h.find("kopru.js"), "ortak.js, kopru.js'ten önce yüklenmeli"
for parca in ("function soruBagla", "function ortakHazirla", "const ipucu"):
    assert parca in oku("ortak.js") and parca not in oku("kopru.js"), parca
assert not [k for k in stil if "soru" in k or "data-ipucu" in k], "'?' kuralları ortak.css'te olmalı"

for ad in ("ortak.css", "ortak.js"):
    oteki = os.path.join(_KOK, "..", "finans-studio-main", "app", "arayuz", ad)
    if os.path.exists(oteki):       # yalnızca iki proje yan yanayken (GitHub'da atlanır)
        with open(oteki, encoding="utf-8") as f:
            assert f.read() == oku(ad), f"iki programın {ad} dosyası farklı: değişikliği ötekine de kopyala"
```

- [ ] **2. Çalıştır:** `python testler/ortak_test.py` → `FileNotFoundError` ya da "ortak.js, kopru.js'ten önce yüklenmeli".
- [ ] **3. Taşı.** `kopru.js`'teki blok olduğu gibi `ortak.js`'e geçer (`"use strict";` ve ne işe yaradığını söyleyen iki satır yorumla). Gözlemcinin gövdesi `ortakHazirla` adını alır: `new MutationObserver(ortakHazirla).observe(...)`. `ipucu`, RGB'nin iki değişkenli `aciklama`'sına bağlı kalmasın: `el("p", "aciklama not", yazi)`.
  `stil.css`'ten `body[data-ipucu]`, `.soru`, `#soru-kutu` kuralları `ortak.css`'e taşınır; `#ozellikler .not + div` RGB'de kalır. `index.html`: `gorunum.js`, `ortak.js`, `kopru.js`.
- [ ] **4. Çalıştır:** `python testler/ortak_test.py` → bu adımda yalnızca `ortak.css` farkı için durur (Finans kopyası Görev 3'te). `ortak.css`'i şimdi Finans dalına kopyala → `ortak test OK`.
- [ ] **5. Commit:** `"?" açıklamaları ortak.js'te`

### Görev 2: Kapanan paneller (ortak kod + RGB)

**Dosyalar:**
- Değişir: `arayuz/ortak.js`, `arayuz/ortak.css`, `arayuz/kopru.js` (`sayfaAc`, `pywebviewready`), `studio/ayarlar.py` (`DEFAULTS`), `studio/kopru.py` (`durum`, yeni `katla`)
- Test: `testler/ozellik_test.py`, `testler/gercek_pencere.py`

**Sağladığı:**
- `const katli = new Set()` (`"sayfa:panel"`), `durum()["katli"]` ile dolar.
- `katBagla(kart)`: başlığın başına `<button class="kat" type="button" aria-expanded>` koyar; kapalıyken `.kart`'ta `katli` sınıfı.
- `Kopru.katla(ad: str, kapali: bool)`: ayarı yazar, `_kaydet()` çağırır.
- Panelin adı: `kart.dataset.ad`, yoksa başlığın ilk yazısı (`h2.firstChild.textContent.trim()`, ok eklenmeden önce okunur).

- [ ] **1. Python testini yaz** (`ozellik_test.py`, `k.ipucu(...)` satırının altına):

```python
# kapanan paneller: hatırlanır, iki kez yazılmaz, bozuk ayar açılışı durdurmaz
assert D["katli_paneller"] == [] and k.durum()["katli"] == []
k.katla("ses:Uygulama sesleri", True); k.katla("ses:Uygulama sesleri", True); k.katla("fan:Fanlar", True)
assert k.durum()["katli"] == ["ses:Uygulama sesleri", "fan:Fanlar"] and D["katli_paneller"] == []
k.katla("fan:Fanlar", False); assert k.durum()["katli"] == ["ses:Uygulama sesleri"]
for bozuk in (None, 5, "ses", {"a": 1}):
    app.s["katli_paneller"] = bozuk; assert k.durum()["katli"] == [], bozuk
```

- [ ] **2. Çalıştır:** `python testler/ozellik_test.py` → `KeyError: 'katli_paneller'`.
- [ ] **3. Python'u yaz.** `DEFAULTS`: `"katli_paneller": [],` (yorum: kapatılan paneller, "sayfa:panel"). Okuma tek yerde (`_katli`): liste değilse `[]`, içinden yalnızca `str` olanlar. `katla` her seferinde yeni liste yazar (ortak varsayılan değişmesin). Telefonun `IZINLI` listesine eklenmez. → test geçer.
- [ ] **4. Pencere testini yaz** (`gercek_pencere.py`, açıklamalar bölümünden sonra, "Sistem" açıkken):

```python
        # kapanan paneller: başlığa tıklayınca içi gizlenir, "?" kapatmaz, sayfa yeniden açılınca öyle kalır
        P="[...document.querySelectorAll('#ss-govde .kart')].find(k=>k.querySelector('h2')?.textContent.includes('Kare hızı'))"
        js(P+".querySelector('.soru').click()")
        assert js("!"+P+".classList.contains('katli')"), "'?' paneli kapattı"
        js(P+".querySelector('h2').click()")
        bekle(P+".classList.contains('katli')&&"+P+".querySelector('.kat').getAttribute('aria-expanded')=='false'", "panel kapanmadı")
        assert js("[...%s.children].filter(e=>e.getClientRects().length).length" % P)==1, "kapalı panelde başlıktan başka şey görünüyor"
        assert app.s["katli_paneller"]==["sistem:Kare hızı"]
        js("sayfaAc('sistem').then(()=>0)")
        bekle(P+"?.classList.contains('katli')", "kapalı panel unutuldu")
        js(P+".querySelector('.kat').click()")
        bekle("!"+P+".classList.contains('katli')", "ok paneli açmadı")
        assert app.s["katli_paneller"]==[]
        for s in ("isiklar", "tema"):
            js("sayfaAc(%r).then(()=>0)" % s); time.sleep(0.4)
            assert js("document.querySelectorAll('#sayfa .kat').length")==0, s+": bu sayfada panel kapanmaz"
```

- [ ] **5. Çalıştır:** `python testler/gercek_pencere.py` → "panel kapanmadı".
- [ ] **6. JS'i yaz.** `ortakHazirla`, `#sayfa .kart > h2:not(:has(> .kat))` olan panelleri `katBagla`'ya verir.
  - Atlanan: `.tema-sayfa`, `.isiklar`, `.ozet` içindekiler ve `.hep-acik` sınıflı panel. Başlıksız panel zaten seçilmez (RGB'nin "Gizlenenler" panelinin kendi oku vardır).
  - Tek dinleyici başlıktadır: `e.target.closest("button:not(.kat), a, input, select, label")` ise bir şey yapmaz. `.kat` gerçek düğme olduğu için Enter / boşluk tarayıcıdan tıklama olarak gelir, ayrıca tuş dinlenmez.
  - `aria-label`: `Paneli aç ya da kapat: <ad>`. Ok, CSS ile çizilir (`.kat::before`), başlığın `textContent`'i değişmez.
  - Kayıt: `py("katla", anahtar, kapali).catch(() => {})`.
  - RGB `sayfaAc`: `kok.innerHTML = …`'den hemen önce `kok.dataset.sayfa = id`. Açılışta `durumu.katli.forEach(a => katli.add(a))`, `sayfaAc`'tan önce.
- [ ] **7. CSS'i yaz** (`ortak.css`, başlıklar bölümü):

```css
.kart > h2:has(> .kat) { justify-content: flex-start; cursor: pointer; }
.kart > h2 > .kat + * { margin-left: auto; }          /* "?" ve düğmeler sağda kalır */
.kart.katli { height: auto !important; align-self: start; padding-bottom: 18px !important; }      /* uzatılmış boy saklı kalır; yanındaki kadar uzamaz */
.kart.katli > h2 { margin-bottom: 0; }
.kart.katli > :not(h2) { display: none !important; }
body:not([data-ipucu=yazi]) .kart:not(:has(> :not(h2, .not))) > h2 > .kat { display: none; }      /* yalnızca "?"den oluşan panelde kapanacak bir şey yok */
```

  Ok, "Gizlenenler" panelindeki gibi solda durur: açıkken aşağı, kapalıyken sağa bakar. `.kat:focus-visible` çerçevesi `.soru`'nunkiyle aynı. `align-self: start` dikey esnek kutudaki paneli daraltıyorsa (Modlar, Tuşlar) kural yalnızca ızgaralara (`.yan`, `.gc-izgara`) yazılır.
- [ ] **8. Çalıştır:** `python testler/gercek_pencere.py`, `ozellik_test.py`, `arayuz_test.py`, `telefon_test.py` geçer. `ortak.css`'i Finans'a kopyala, `ortak_test.py` geçer.
- [ ] **9. `CLAUDE.md`:** Arayüz satırına `ortak.js` (Finans ile birebir aynı: "?" ve kapanan paneller; `hep-acik` sınıfı kapanmayı engeller), ayar listesine `katli_paneller`. `ortak.css`'in tasarım kurallarına "Başlığı olan panel başlığından kapanır; uyarı paneli `hep-acik`'tır" (iki kopyaya da). **Commit:** `Paneller başlığından kapanır`

### Görev 3: Finans Studio'da kapanan paneller ve "?" seçimi

**Dosyalar:**
- Yeni: `app/arayuz/ortak.js` (RGB'dekinin kopyası)
- Değişir: `app/arayuz/index.html`, `kopru.js` (`kart`, `yenile`, `basla`), `sayfalar.js` ("Dikkat", "Başlayalım", `SAYFA.ayarlar`), `stil.css`, `app/kopru.py` (`durum`, `katla`, `ayar`), `tools/web_prototip.py:171`, `tools/kilavuz.py` ("Genel" metni), `CLAUDE.md`, `README.md`
- Test: `tests/test_arayuz.py`, `tests/test_ortak.py`

**Kullandığı:** Görev 1 ve 2'nin `ortakHazirla`, `ipucu`, `katli`, `.hep-acik`, `#sayfa[data-sayfa]` ve `py("katla", ad, kapali)` sözleşmesi.

- [ ] **1. Testleri yaz:**

```python
# test_arayuz.py
def test_kapali_panel_hatirlanir(k):
    assert k.durum()["katli"] == [] and k.durum()["ipucu"] == "soru"
    k.katla("borclar:liste", True); k.katla("borclar:liste", True); k.katla("analiz:Net servet", True)
    assert k.durum()["katli"] == ["borclar:liste", "analiz:Net servet"]
    k.panel("borclar:liste", 300)
    k.katla("borclar:liste", False)
    assert k.durum()["katli"] == ["analiz:Net servet"] and k.durum()["paneller"] == {"borclar:liste": 300}
    for bozuk in ("5", "null", "{", '{"a": 1}'):
        k._db.set_setting("katli_paneller", bozuk)
        assert k.durum()["katli"] == []


def test_aciklama_bicimi(k):
    k.ayar("ipucu", "gizli")
    assert k.durum()["ipucu"] == "gizli"
    with pytest.raises(Hata):
        k.ayar("ipucu", "bozuk")
    k._db.set_setting("ipucu", "eski")
    assert k.durum()["ipucu"] == "soru"


def test_uyari_panelleri_kapanmaz():
    js = (Path(__file__).resolve().parents[1] / "app" / "arayuz" / "sayfalar.js").read_text(encoding="utf-8")
    for ad in ("Dikkat", "Başlayalım"):
        assert f'kart({{ baslik: "{ad}", ad: "{ad}", hepAcik: true }}' in js, ad
```

  `test_ortak.py`: `test_sayfa_once_ortagi_yukler`'e `0 < index.find("ortak.js") < index.find("kopru.js")` eklenir; `test_guncelleyici_ortagi_indirir` ve `test_rgb_studio_ile_ayni` iki dosya için `@pytest.mark.parametrize("ad", ("ortak.css", "ortak.js"))` ile çalışır; `web_prototip.py`'nin dosya listesinde `"ortak.js"` aranır.
- [ ] **2. Çalıştır:** `.venv/Scripts/python.exe -m pytest -q tests/test_arayuz.py tests/test_ortak.py` → yeni testler kalır (`KeyError: 'katli'` ve eksik dosya).
- [ ] **3. Python'u yaz.** `katla(self, ad, kapali)` listeyi JSON olarak `katli_paneller` ayarında tutar; okuma RGB'deki gibi savunmalıdır. `IPUCU = ("yazi", "soru", "gizli")`; `ayar("ipucu", x)` listede yoksa `Hata`; `durum()` geçersiz değerde `"soru"` döner.
- [ ] **4. JS'i yaz.**
  - `index.html`: `<div id="soru-kutu" popover="manual" role="tooltip"></div>` ve `ortak.js`, `kopru.js`'ten önce.
  - `kart()`: `baslik.hepAcik` varsa `hep-acik` sınıfı.
  - `yenile()`: `kok.dataset.sayfa = acik` çizimden önce; `ortakHazirla()` `panelleriHazirla(kok)`'tan sonra, **`kok.scrollTop = y`'den önce** elle çağrılır. Gözlemciye bırakılırsa kaydırma, paneller daha kapanmadan geri yüklenir ve sayfa zıplar.
  - `basla()`: `D.katli` ile `katli` dolar, `document.body.dataset.ipucu = D.ipucu`; ikisi de `git("buay")`'dan önce.
  - `SAYFA.ayarlar` > "Genel" sonuna RGB'deki aynı bölüm: `baslik-alt` "Görünüm: açıklamalar", `ipucu("Özellikleri anlatan yazılar nasıl görünsün? Soru işareti: fareyle üzerine gelince açılır. Rakamlar, hata ve uyarılar her zaman görünür.")`, `esit(...)` içinde "Yazı", "Soru işareti", "Gizli" düğmeleri; seçili olan `secili`. Tıklayınca `document.body.dataset.ipucu` değişir ve `yap("ayar", "ipucu", b)`.
- [ ] **5. CSS (`stil.css`):** gizli açıklamadan sonra gelen öğe fazladan boşluk almasın: `body:not([data-ipucu=yazi]) .kart > h2 + .not + * { margin-top: 0; }`.
- [ ] **6. Çalıştır:** `node --check` (üç dosya) ve bütün testler → hepsi geçer (176 + yeniler).
- [ ] **7. Belgeler:** `CLAUDE.md` (ortak.js, `ipucu` / `aciklama` ayrımı, `hepAcik`), `README.md`'de panel uzatma cümlesinin yanına "başlığa tıklayınca kapanır ve hatırlanır", `METIN` "Genel" metnine açıklama seçimi. **Commit:** `Paneller başlığından kapanır, açıklamalar için görünüm seçimi`

### Görev 4: Finans Studio açıklamalarının ayrılması

**Dosyalar:** `app/arayuz/sayfalar.js`, `app/arayuz/tema.js`; test: `tests/test_tek_tanim.py`

**"?" altına girer (`ipucu`):**

| Panel | Yazı |
|---|---|
| Finansal takvim | "Kartla yapılan harcama ve taksitin parası … o günün net para hareketidir." |
| Nakit nereye gitti? | tamamı |
| İncelenecek mailler | tamamı |
| Kontrol edilecek kayıtlar | "Aynı mail iki kez gelirse zaten kaydedilmez." |
| Takvim: gün gün harcama; Harcamalar nereye gitti? | tamamı |
| Maaş yeterliliği | "Yalnızca senin payın sayılır; …" |
| Hesaplar | tamamı |
| Hedef birikim | "Hedefler sırayla bu paradan karşılanır." |
| Rapor; Excel | tamamı |
| Kendi grafiklerin | tamamı |
| Önümüzdeki 12 ay; Borcun azalışı | tamamı |
| Taksitlerde tarih ve tutarlar | "Hesap kesim ve son ödeme günü … gider sayılmaz." |
| Borç kapatma | "Ara ödeme yaparsan kredinin kaç ay erken biteceği." |
| Açık avans hesabı | "'Otomatik' yazan hesabın borcu …" |
| Kişiler | "Harcama: kartımdan yaptığı … kalemleri." |
| Otomatik etiket kuralları | tamamı |
| Otomatik kategori öğrenme | "Öğrenilen kurallar yukarıdaki listede durur, oradan silebilirsin." |
| Sistem > Genel | başı değişir: "Aylık geliri değiştirirsen bu aydan itibaren geçerli olur, …" ("?" başlıkta duracağı için neyin değiştiği yazılmalı) |
| Sistem > Kullanım kılavuzu; Kısayol | tamamı |
| Sistem > Güncelleme ve yedek | "Güncelleme zip indirmez: …"; ikinci klasör seçilmemişken "Alınan her yedek …" |
| Tema pencereleri | paylaşım kodu ve video / scene açıklaması (RGB'de de "?") |

**Görünür kalır (`aciklama`):** yukarıda bölünen yazıların geri kalanı ("Bu ay para girişi …", "Aralık 2026 ayına göre.", "Tahminidir; kesin tutarı …", "Sürüm …", "Bekleyen öneri yok."); bütün rakamlı özetler; "Hiçbir şey kaydedilmez …"; "Seçili ayın değil, bugünün durumu."; "Ben satırının toplam borcu …"; hesaba katılmayan bilgiler (maaş, bakiye, faiz); kur zamanı; grafiklerin dönem yazıları; "Başlayalım"; boş liste yazıları; form pencerelerindeki notlar.

- [ ] **1. Testi yaz:**

```python
def test_durum_ve_sinir_yazilari_soru_isaretinde_degil():
    """Gizli seçilince rakam, durum ve sınır yazısı kaybolmasın: ipucu() yalnızca sabit yazı alır."""
    arayuz = Path(__file__).resolve().parents[1] / "app" / "arayuz"
    js = "".join((arayuz / ad).read_text(encoding="utf-8") for ad in ("sayfalar.js", "tema.js"))
    ipuclari = re.findall(r'(?<![\w.])ipucu\((.{0,600}?)\)(?=[,;\]\s)])', js, re.S)
    assert len(ipuclari) >= 24
    assert not [i for i in ipuclari if "${" in i or "v." in i.split('"')[0]]
    for gorunur in ("Tahminidir", "Hiçbir şey kaydedilmez", "bugünün durumu", "hesaba katılmadı", "ayına göre", "henüz bitmedi", "kur girilmedi"):
        assert gorunur in js and not [i for i in ipuclari if gorunur in i], gorunur
```

- [ ] **2. Çalıştır:** → `assert len(ipuclari) >= 24` kalır.
- [ ] **3. Tabloya göre ayır.** Bölünen yazıda görünür kısım önce, `ipucu` hemen sonra gelir. Görünür kısım eksik cümleyle bitmez.
- [ ] **4. Çalıştır:** bütün testler geçer; `node --check` iki dosyada temiz.
- [ ] **5. Commit:** `Özelliği anlatan yazılar "?" altında`

### Görev 5: Karşılaştırma, deneme ve PR

- [ ] **Ölçüm** (aynı bilgisayar, 5'er ölçümün ortancası; önce kod değişmeden, sonra bitince): RGB Sistem ve Finans Bu Ay ile Borçlar çizimi (`testler/arayuz_olc.py`), iki programın açılışı ve boştaki belleği. %10'dan çok kötüleşen değerin nedeni bulunur ve İbrahim'e söylenir. RGB açılış ve bellek ölçümü çalışan programın kapanmasını gerektiriyorsa önce sorulur; yapılamazsa PR'da "ölçülmedi" yazar.
- [ ] **Tarayıcıda / pencerede** (1320 x 860 ve 1000 x 640; Finans örnek veriyle, `os.startfile` etkisizken):
  - Finans: Borçlar'da paneli uzat, kapat, sayfa değiştir, aç: boyu aynı. Yan yana "Önümüzdeki 12 ay" ve "Hesaplayıcı"dan birini kapat: öteki kendi boyunda, kapalı olan yalnızca başlık.
  - Finans: sayfanın ortasına kaydır, üstte bir panel kapalıyken bir kutuyu işaretle: kaydırma yeri kaymıyor.
  - Klavye: Tab ile oka gel, Enter ve boşluk birer kez aç / kapa. "?" tıklaması paneli kapatmıyor.
  - Üç açıklama biçiminde bütün Finans sayfalarının görüntüsü: "Gizli"de rakam ve durum yazıları yerinde. Önce / sonra kolajı.
  - Tema (açık ve koyu) ile ok ve "?" okunuyor; yatay taşma yok.
- [ ] **Bütün testler:** RGB `python testler/testleri_calistir.py`, Finans `pytest -q`. Telefon sayfası `ortak.css`'i de yüklediği için telefon genişliğinde bir kez bakılır.
- [ ] **Son denetim:** iki dalı bu plan, tasarımın 4. bölümü ve Review Focus ile yeni bir gözden geçiren (en güçlü model) okur; önemli bulgular tek turda, önce testi yazılarak düzeltilir.
- [ ] **PR:** iki depoda ayrı PR, önce / sonra tablosu ve denenmeyenlerle. Birleştirme İbrahim'in onayına kalır; ortak dosyalar aynı kaldığı için sırası önemli değildir.

## Tasarımdan ayrılan / netleşen yerler
- "Yan yana iki panelden biri kapanınca öteki boyunu korur": elle uzatılmışsa o boyda, uzatılmamışsa kendi içeriğinin boyunda kalır. Bugün kısa olan panel uzun olanla eş boya gerilir; uzun olan kapanınca bu gerilme biter.
- Yalnızca açıklamadan oluşan RGB panellerinde ("OpenRGB neden ayrı bir program" gibi) "Soru işareti" seçiliyken ok çıkmaz: kapanacak bir şey görünmüyor.
- Finans'ta açıklama seçimi RGB'deki gibi alt başlıktır, "Genel" panelinin içinde durur; ayrı panel açılmaz.
