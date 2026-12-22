# Özellikler 1. adım: uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kullanıcı istemediği özellikleri Sistem sayfasından kapatır, açıklamaların görünüşünü seçer; Wallpaper Engine yoksa ona ait yerler görünmez.

**Architecture:** Tek ayar listesi (`kapali`) ve bağımlılığı olmayan `ozellikler.py`. Kullanıcının asıl ayarına dokunulmaz; her özellik kendi çalıştığı yerde `acik(s, k)` sorar. Açıklama biçimi `body[data-ipucu]` ile CSS'ten değişir.

**Tech Stack:** Python, pywebview / WebView2, düz JS ve CSS. Yeni bağımlılık yok.

**Spec:** `docs/superpowers/specs/2026-12-22-ozellikler-design.md` (1. bölüm)

## Global Constraints
- Yollar `program/dosyalar/`a göredir; testler depo kökündeki `testler/`dedir.
- Arayüz metinleri Türkçe. Yazı `el()` / `textContent` ile yazılır.
- Aynı gruptaki düğmeler eşit boyda (`secenekler()`).
- Kapatmak hiçbir ayarı silmez. Varsayılan: `kapali: []`, `ipucu: "soru"`.
- Hata, uyarı, durum yazısı ve alan etiketi her zaman görünür.
- `APP_VERSION` elle değişmez; `CHANGELOG.md`'ye satır eklenir.
- Başka yere kopya / worktree açılmaz. Çalışma dalı: `claude/ozellikler`.
- Elle denemeden önce program tepsiden kapatılır; İbrahim oyundayken pencere açılmaz.

## Review Focus
1. Fan süreci 3 sn'de kapanmazsa zorla sonlanır ve fanlar BIOS'a dönmemiş olabilir: kullanıcı uyarılır (Görev 2).
2. Şarkı modu seçiliyken şarkı modları kapanır: ışık donmaz ya da kararmaz, mod seçimi korunur (Görev 2).
3. Ayar dosyasında bilinmeyen ya da bozuk `kapali` değeri: program açılır, bilinmeyen anahtar yok sayılır (Görev 1).
4. Telefon eski sayfada açıkken Modlar ya da Fan kapanır: istek reddedilir, özellik geri açılmaz (Görev 3).
5. Bir Modlar kipi açıkken Modlar kapanır: önceki ışık ve duvar kağıdı döner (Görev 3).

---

### Task 1: Özellik listesi

**Files:**
- Create: `studio/ozellikler.py`
- Modify: `studio/__init__.py` (`MODULES`), `studio/ayarlar.py` (`DEFAULTS`)
- Test: `testler/ozellik_test.py`, `testler/testleri_calistir.py` (`TESTS`)

**Interfaces:**
- Produces:
  - `OZELLIKLER: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]` (kategori, ((anahtar, ad), ...))
  - `acik(s: dict, k: str) -> bool`
  - `ayarla(s: dict, k: str, deger: bool) -> None` (bilinmeyen anahtarda `KeyError`)

Anahtarlar ve adlar, sırayla:

| Kategori | Anahtar: ad |
|---|---|
| Işıklar | `tepki`: Tuş tepkileri · `sarki`: Şarkı modları |
| Donanım | `fan`: Fan kontrolü · `ses`: Ses çıkışı · `tuslar`: Tuş atamaları |
| Masaüstü | `duvar`: Duvar kağıdı · `gorev`: Görev çubuğu |
| Kumanda | `modlar`: Modlar · `telefon`: Telefondan kontrol |

- [ ] **Step 1: Testi yaz**

```python
from studio import ozellikler as o
from studio.ayarlar import DEFAULTS
s = {"kapali": []}
assert DEFAULTS["kapali"] == [] and DEFAULTS["ipucu"] == "soru" and DEFAULTS["we_var"] is None
assert all(o.acik(s, k) for _, l in o.OZELLIKLER for k, _ in l)
o.ayarla(s, "fan", False); o.ayarla(s, "fan", False)
assert s["kapali"] == ["fan"] and not o.acik(s, "fan") and o.acik(s, "ses")
o.ayarla(s, "fan", True); assert s["kapali"] == []
assert DEFAULTS["kapali"] == []                      # ortak varsayılan liste değişmedi
assert o.acik({}, "fan") and o.acik({"kapali": None}, "fan") and o.acik({"kapali": ["eski", 3]}, "fan")
try: o.ayarla(s, "yok", False); assert False
except KeyError: pass
```

- [ ] **Step 2:** `python testler/testleri_calistir.py ozellik_test` → `ozellikler` bulunamadı hatası.
- [ ] **Step 3:** Modülü ve üç varsayılanı ekle. `ayarla` yeni liste atar, var olanı yerinde değiştirmez.
- [ ] **Step 4:** Aynı komut → `1 geçti, 0 kaldı`.
- [ ] **Step 5:** Commit: `Özellikler: kapatılabilen özelliklerin listesi`

### Task 2: Özellik kapanınca gerçekten durur

**Files:**
- Modify: `studio/motor.py`, `studio/modlar.py`, `studio/fan.py`, `studio/ses_cikis.py`, `studio/tuslar.py`, `studio/uygulama.py`
- Test: `testler/ozellik_test.py`, `testler/fan_test2.py`, `testler/ses_cikis_test.py`, `testler/tuslar_test.py`

**Interfaces:**
- Consumes: `ozellikler.acik`
- Produces:
  - `KEYS.izin: bool = True`, `FAN.izin: bool = True`
  - `FanManager.stop(wait=3.0) -> bool` (False: süreç zorla sonlandırıldı)
  - `App.sayfalar() -> list[tuple[str, str]]` (`PAGES`'in açık olanları)

- [ ] **Step 1: Testleri yaz**

`ozellik_test.py` (`sahte.kur("ozellik")`):
```python
c = app._frame_settings(None)                        # önce app.react_kb = r.KB_KEY, lock_keys caps açık
o.ayarla(app.s, "tepki", False); c = app._frame_settings(None)
assert c.react_kb == c.react_ms == "Kapalı" and c.lock_cfg["caps"] and app.react_kb == r.KB_KEY
sarki = "b:" + r.MUSIC_EFFECTS[0].name; app._apply_mode(sarki)
o.ayarla(app.s, "sarki", False); c = app._frame_settings(None)
assert c.cls is r.RainbowWave and app.mode_key == sarki
assert not any(getattr(x[1], "needs_audio", False) for x in c.zone_ov.values())
assert not any(getattr(app._mode_cls(k), "needs_audio", False) for _, l in app._mode_sections() for k in l)
app._next_mode(); assert not getattr(app._mode_cls(app.mode_key), "needs_audio", False)
assert ("fan", "Fan") in app.sayfalar()
o.ayarla(app.s, "fan", False); assert "fan" not in dict(app.sayfalar()) and "sistem" in dict(app.sayfalar())
```
`_apply_mode` farklı imza istiyorsa testte `Kopru.mod_uygula(sarki)` kullan.

`tuslar_test.py`:
```python
KEYS.izin = False; cfg = KEYS.configure(acik_ayar)   # "on": True olan ayar
assert cfg["on"] and not KEYS.on and not KEYS.needed()
KEYS.izin = True; KEYS.configure(cfg); assert KEYS.on
```
`ses_cikis_test.py`: `audio_auto` açık ve `kapali == ["ses"]` iken `step(forced=True)` varsayılan çıkışı değiştirmez.
`fan_test2.py`: çalışan süreçte `stop()` `True` döner ve günlükte `CPU Fan=default` vardır; `FAN.izin = False` iken `start()` süreç açmaz; bitmeyen sahte süreçte `stop(wait=0.1)` `False` döner.

- [ ] **Step 2:** `python testler/testleri_calistir.py ozellik_test fan_test2 ses_cikis_test tuslar_test` → dördü de kalır.
- [ ] **Step 3: Uygula**
  - `_frame_settings`: tepki kapalıysa `react_kb = react_ms = "Kapalı"`; şarkı kapalıysa ses isteyen `cls` yerine `RainbowWave`, `zone_ov`'dan ses isteyenler çıkar. Yalnızca kopya `c` değişir.
  - `_mode_sections`: şarkı kapalıysa favorilerden, MODLARIM'dan ve ŞARKI MODLARI'ndan ses isteyenler çıkar. `_next_mode` şu anki mod listede yoksa ışık modlarının ilkine geçer.
  - `ses_cikis.py`: `audio_auto` okuyan iki yer `ozellikler.acik(s, "ses")` da ister.
  - `KeyMap.configure`: `self.on = cfg["on"] and self.izin`; dönen `cfg` değişmez.
  - `FanManager.start`: `izin` yoksa hemen döner.
  - `App.__init__` / `_start_background`: `KEYS.izin` ve `FAN.izin` ayardan, `KEYS.configure` ve `FAN.follow`'dan **önce** yazılır; `ttb_auto` ile açma `gorev` açıksa yapılır.
  - `_tray_menu` "Sayfa aç" `self.sayfalar()` kullanır.
- [ ] **Step 4:** Aynı komut ve `motor_test` → hepsi geçer.
- [ ] **Step 5:** Commit: `Kapatılan özellik arkada da çalışmaz`

### Task 3: Köprü, Wallpaper Engine ve telefon

**Files:**
- Modify: `studio/kopru.py`, `studio/kipler.py`, `studio/pencere.py`, `arayuz/telefon/telefon.js`
- Test: `testler/ozellik_test.py`, `testler/telefon_test.py`

**Interfaces:**
- Consumes: Görev 1 ve 2'nin adları
- Produces (sayfanın çağırdığı):
  - `ozellikler() -> {"gruplar": [{"ad", "ogeler": [{"k", "ad", "acik"}]}], "ipucu": str, "we": bool}`
  - `ozellik(k: str, acik: bool) -> {"uyari": str}` (sorun yoksa boş yazı)
  - `ipucu(bicim: str) -> None` (`yazi` / `soru` / `gizli`; başkası yok sayılır)
  - `we_yanit(acik: bool) -> None`
  - `durum()` ekleri: `ipucu`, `kapali`, `we` (Wallpaper Engine kurulu mu), `we_sor`
  - `Kipler.kapat() -> None`

- [ ] **Step 1: Testleri yaz**

```python
from studio.duvar_studio import kutuphane
kutuphane.we_klasoru = lambda: ""
d = k.durum(); assert "duvar" not in [p["id"] for p in d["sayfalar"]] and not d["we"] and not d["we_sor"]
assert app.s["we_var"] is False
kutuphane.we_klasoru = lambda: "C:\\we"
d = k.durum(); assert d["we"] and d["we_sor"] and "duvar" in [p["id"] for p in d["sayfalar"]]
k.we_yanit(False); d = k.durum(); assert not d["we_sor"] and "duvar" in d["kapali"] and "duvar" not in [p["id"] for p in d["sayfalar"]]
k.ipucu("gizli"); k.ipucu("bozuk"); assert k.durum()["ipucu"] == "gizli"
k.kip_ac("oyun"); k.ozellik("modlar", False)
assert k.kipler()["acik"] is None and app.power       # açık kip geri alındı
assert "hata" in k.kip_ac("oyun") and app.power
r.FAN.stop = lambda wait=3.0: False
assert "BIOS" in k.ozellik("fan", False)["uyari"] and "hata" in k.fan() and "hata" in k.fan_ayar("CPU Fan", {"mode": "BIOS"})
json.dumps(k.ozellikler())
```
Kip denemesinden önce `kip_test.py`'deki `SahteZemin` ve sahte `_ekranda.ac` bağlanır. Test gerçek TranslucentTB'yi ve güvenlik duvarını çalıştırmaz: `gorev_cubugu.baslat` / `kapat` ve `guvenlik_duvari` sayan sahtelerle değişir. Ayrıca doğrula: `ttb_auto`, `phone_remote`, `phone_tokens` ve `keys["on"]` kapat / aç sonrasında aynıdır; `we_var` `None` iken Wallpaper Engine bulunursa soru sorulmaz.
`telefon_test.py`: `kapali == ["modlar"]` iken `tel_kip_ac` hata verir; telefona giden `durum` içinde `kipler` yoktur.

- [ ] **Step 2:** `python testler/testleri_calistir.py ozellik_test telefon_test` → kalır.
- [ ] **Step 3: Uygula.** `ozellik` önce ayarı yazar, sonra işi yapar, kaydeder ve tepsiyi yeniler:

| Anahtar | Kapanınca | Açılınca |
|---|---|---|
| `fan` | `izin = False`, `FAN.stop()` | `izin = True`; `follow` gerekirse başlatır |
| `tuslar` | `izin = False`, `configure(s["keys"])` | `izin = True`, `configure`, gereken kancalar (`tuslar_kaydet`'teki gibi) |
| `gorev` | `ttb_auto` ise `kapat()` | `ttb_auto` ise `baslat()` |
| `modlar` | `Kipler.kapat()` (`_kilit` altında `_kapat`) | yok |
| `telefon` | sunucu durur, güvenlik duvarı kuralı kalkar | `phone_remote` ise kural ve `_telefon_kur()` |
| `ses` | yok | `OUTPUTS.refresh()` |
| ötekiler | `wake.set()` | `wake.set()` |

  - Fan uyarısı: `Fanlar BIOS'a dönmemiş olabilir. Bilgisayarı yeniden başlat.`
  - Kapalı özelliğin hatası: `Bu özellik kapalı: Sistem > Özellikler`. `fan`, `fan_ayar`, `kip_ac`, `kip_kaydet`, `tel_kip_ac`, `tel_kip_kaydet`, `gorev_calistir`, `telefon_ac` bunu döndürür.
  - `_telefon_kur` ve `pencere.py`'deki güvenlik duvarı yenilemesi `telefon` açıksa çalışır.
  - `durum()["sayfalar"]` = `app.sayfalar()`; Wallpaper Engine yoksa `duvar` da çıkar. `we_klasoru` modül üzerinden çağrılır (`kutuphane.we_klasoru()`).
  - `we_sor`: saklanan `we_var` `False` iken şimdi bulunduysa. `we_yanit` `we_var = True` yazar; "hayır" `duvar`'ı kapatır. Telefonun `durum` isteği `we_var`'a dokunmaz.
  - `telefon.js`: `durum.kapali` içinde `modlar` varsa Mod düğmesi ve sayfası gizlenir; açık sayfa oysa Işıklar'a geçilir. Fan bölümü `hata` gelince zaten gizleniyor.
- [ ] **Step 4:** Aynı komut, `kopru_test`, `kip_test` → geçer.
- [ ] **Step 5:** Commit: `Özellik açma / kapama köprüsü; Wallpaper Engine yoksa sayfası görünmez`

### Task 4: Özellikler kartı

**Files:**
- Modify: `arayuz/sayfalar/sistem.js`, `arayuz/sayfalar/tema.js`, `arayuz/sayfalar/isiklar.js`, `arayuz/kopru.js`, `arayuz/stil.css`
- Test: `testler/gercek_pencere.py`

**Interfaces:**
- Consumes: Görev 3'ün köprü yöntemleri ve `durumu.kapali` / `durumu.we` / `durumu.we_sor`

- [ ] **Step 1: Testi yaz.** `gercek_pencere.py`: başta `kutuphane.we_klasoru` sahte klasör döndürür (editör WE'siz bilgisayarda da denensin). Sayfa gezisinden sonra Sistem sayfasında:

```python
bekle("document.querySelectorAll('#ozellikler .onay').length==9", "Özellikler kartı")
js("document.querySelector('#ozellikler [data-k=ses] input').click()")
bekle("typeof sayfaAc=='function'&&document.querySelectorAll('.menu-oge').length==%d&&acikSayfa=='sistem'" % (len(r.PAGES)-1), "Ses menüden kalkmadı")
```
- [ ] **Step 2:** `python testler/testleri_calistir.py gercek_pencere` → "Özellikler kartı" ile kalır.
- [ ] **Step 3: Uygula**
  - Sistem'de hesap kartından sonra `Özellikler` kartı (`id="ozellikler"`): kategori başlığı, altında eşit sütunlu kutucuklar (`data-k`), en altta Görünüm > `Açıklamalar` üç eşit düğme: `Yazı`, `Soru işareti`, `Gizli`.
  - Kutucuk: `py("ozellik", ...)`, `uyari` varsa göster, menüyü yeniden kur. Menü kurulumu `pywebviewready` içinden `menuKur()` adıyla ayrılır; sayfa yenilenmez, Sistem'de kalınır.
  - `we` yoksa Duvar kağıdı kutucuğu devre dışı: `Duvar kağıdı (Wallpaper Engine bulunamadı)`, altında `Klasörü seç…` (`duvar_yolu_sec`).
  - `telefon` kapalıysa Telefondan kontrol kartı çizilmez.
  - Tema: `we` yoksa Wallpaper Engine arka plan seçeneği ve klasör bölümü çizilmez.
  - Işıklar > Tepkiler: `tepki` kapalıysa klavye / fare tepkisi bölümleri çizilmez; kısayollar ve kilit tuşları kalır.
  - `we_sor`: açılışta bir kez `onayla("Wallpaper Engine bulundu. Duvar kağıdı sayfası menüde görünsün mü?")` → `we_yanit`.
- [ ] **Step 4:** Aynı komut → geçer.
- [ ] **Step 5:** Commit: `Sistem: Özellikler kartı`

### Task 5: Açıklamalar

**Files:**
- Modify: `arayuz/kopru.js`, `arayuz/stil.css`, açıklama yazısı olan bütün `arayuz/sayfalar/*.js` ve `*.html`
- Test: `testler/gercek_pencere.py`

**Interfaces:**
- Produces: `ipucu(hedef: Element, yazi: string): Element` (hedefi döndürür); HTML'de `<p class="aciklama" data-ipucu>` (`sayfaAc` onu kartının `h2`'sine taşır)

- [ ] **Step 1: Testi yaz.** Sistem sayfasında:

```python
bekle("document.querySelectorAll('.ipucu').length>3", "açıklamalar")
js("document.body.dataset.ipucu='gizli'")
assert js("[...document.querySelectorAll('.ipucu')].every(e=>!e.getClientRects().length)")
js("document.body.dataset.ipucu='soru';document.querySelector('.ipucu button').focus()")
bekle("document.getElementById('ipucu-kutu').matches(':popover-open')", "soru işareti açılmadı")
js("document.body.dataset.ipucu='yazi'")
assert js("document.querySelector('.ipucu span').getClientRects().length>0")
```
- [ ] **Step 2:** `gercek_pencere` → "açıklamalar" ile kalır.
- [ ] **Step 3: Uygula**
  - `ipucu` hedefin **içine** `span.ipucu > button("?") + span(yazı)` koyar: soru biçiminde ayrı satır kaplamaz. Yazı biçiminde metin hedefin altında, başlığın büyük harf ve soluk biçimini almadan durur.
  - Soru kutusu tektir: `#ipucu-kutu`, `popover="manual"` (pencere ve kaydırılan panel kesmesin). Fare ve odakla açılır; ayrılınca, Esc ile ve sayfa değişince kapanır; ekrandan taşmaz.
  - `?` bir kutucuğun içindeyse tıklamak kutucuğu değiştirmez. Düğmenin `aria-label`'ı açıklamanın kendisidir.
  - **`ipucu` olur:** bir özelliğin ne yaptığını anlatan sabit cümleler (kart açıklamaları, "Üzerine gelince değişir" türü notlar).
  - **`aciklama` kalır:** `v.hata`, durum ve sürüm yazısı, cihaz adı, alan etiketi ("Modun adı", "LED sırası"), boş liste yazısı, eşleşme kodunun süresi, onay penceresindeki yazı, `.sabit` canlı kaydırıcı bilgisi, `fn-guvenlik`, `is-secim`, `sn-ayrinti`, "Eşleşmiş telefon bilgisayarı tamamen kontrol edebilir" ile Sıfırlama ve Kaldırma uyarıları.
- [ ] **Step 4:** `gercek_pencere` → geçer. Kontrol: `grep -rn "aciklama(" arayuz/sayfalar` çıktısındaki her satır "kalır" listesine uyar.
- [ ] **Step 5:** Commit: `Açıklamalar: yazı, soru işareti ya da gizli`

### Task 6: Belgeler ve son deneme

**Files:**
- Modify: `CHANGELOG.md`, `CLAUDE.md` (dosya haritası, "Yeni özellik kutucuğu" tarifi, test sayısı), değişen modüllerin baş notları

- [ ] **Step 1:** Belgeleri güncelle.
- [ ] **Step 2:** `python testler/testleri_calistir.py` → `0 kaldı`.
- [ ] **Step 3:** Gerçek pencerede dene: üç açıklama biçimi; Mor ve Aydınlık tema; dar pencere; her kutucuğu kapat / aç. Fan'da hızların BIOS'a döndüğünü, Görev çubuğu'nda görünümün eski hâline geldiğini gör.
- [ ] **Step 4:** Commit, push, PR. Birleştirme için İbrahim'e sorulur (birleştirme herkese güncelleme gönderir).
