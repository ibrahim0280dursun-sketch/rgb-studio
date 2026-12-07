# HTML arayüz, 1. aşama: iskelet + Ses sayfası — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** RGB Studio, "Yeni arayüzü dene" ayarı açıkken Tkinter yerine pywebview penceresinde açılsın; kabuk (menü, tema, ışık düğmesi) ve Ses sayfası HTML/CSS ile çalışsın.

**Architecture:** `App` Tk'siz de kurulabilir hâle gelir (`App.headless()`); motor ve arka plan iş parçacıkları aynen çalışır. `studio/kopru.py` içindeki `Kopru` sınıfı JS'in çağırdığı Tk'siz yöntemleri taşır; `studio/pencere.py` pywebview penceresini açar ve `uiq` kuyruğunu boşaltıp olayları `window.olay(ad, veri)` ile sayfaya iletir. Yeni arayüz açılamazsa program kendiliğinden eski arayüze döner.

**Tech Stack:** Python 3.10+, pywebview 6 (WebView2), düz HTML / CSS / JavaScript (çatı ve derleme yok), mevcut `pystray` tepsisi.

**Spec:** `docs/superpowers/specs/2026-12-07-html-arayuz-design.md`

## Global Constraints
- Arayüz metinleri ve kullanıcı mesajları Türkçe; listeler `tr_key` ile sıralı.
- `rgb_studio_ayarlar.json` eski sürümle uyumlu kalır: yalnızca yeni anahtar eklenir (`new_ui`, varsayılan `False`), var olan anahtarların biçimi değişmez.
- CSS'te bir değeri değiştirmek için araç ya da komut gerekmez: dosya değişir, program yeniden açılır.
- JavaScript çatısı (React vb.) ve derleme adımı yok.
- Tk ve pywebview aynı süreçte aynı anda açılmaz; açılışta ikisinden biri seçilir.
- WebView2 veri klasörü `program/runtime/webview/` (git'e ve zip'e girmez; `runtime/` zaten `.gitignore`'da).
- Yeni arayüz hiçbir koşulda açılmayan bir program bırakmaz: hata olursa `new_ui` kapatılır, Tk arayüzü açılır.
- Mevcut 25 test geçmeye devam eder. `APP_VERSION` elle artırılmaz; `CHANGELOG.md` satırı elle eklenir.
- Sayfaya yazılan her metin `textContent` ile yazılır (cihaz adları HTML olarak yorumlanmaz).
- Commit'ler `git -c user.name="Claude" -c user.email="noreply@anthropic.com"` ile, dal `claude/html-arayuz-1`.

## Review Focus
1. **pywebview kurulu değil** (otomatik güncelleme zip'i paket kurmaz; kuzenin bilgisayarı): `new_ui` açık olsa bile program Tk ile açılır ve eksik paket uyarısı çıkar. → Görev 6 testi.
2. **Pencere açılırken hata** (WebView2 yok / veri klasörü yazılamıyor / yönetici yetkisinde açılmıyor): hata loglanır, `new_ui` `False` yazılır, Tk açılır. → Görev 6 testi.
3. **Ses cihazları henüz okunmadı** (`OUTPUTS.view is None`) ya da Windows dışı: sayfa çökmez, "Ses cihazları okunuyor…" gösterir. → Görev 2 testi.
4. **Cihaz adında `<`, `&`, tırnak**: ad olduğu gibi görünür, sayfa bozulmaz. → Görev 4 testi (JSON gidiş-dönüş) + Görev 5 elle deneme.
5. **Pencere tepsideyken kapanış / ikinci kopya**: tepsiden "Çıkış" ayarları kaydeder; ikinci kez açılınca pencere öne gelir. → Görev 5 elle deneme adımları.

---

### Task 1: Paket ve dağıtım hazırlığı

**Files:**
- Modify: `program/kurulum.py` (`PACKAGES`), `program/studio/sistem.py` (`PACKAGES`), `program/studio/ayarlar.py` (`DEFAULTS`), `.github/workflows/surum.yml` (zip listesi), `.gitignore`
- Create: `program/arayuz/.gitkeep` (Görev 5'te dosyalar gelince silinir)
- Test: `testler/yeni_arayuz_test.py` (yeni; sonraki görevler aynı dosyaya ekler), `testler/testleri_calistir.py` (`TESTS` listesine ekle)

**Interfaces:**
- Produces: ayar anahtarı `new_ui: bool` (varsayılan `False`); `sistem.PACKAGES["webview"] == "pywebview"`.

- [ ] **Step 1: Kalan testi yaz** — `yeni_arayuz_test.py`: `import rgb_studio as r` (başlık kalıbı `testler/ses_cikis_test.py`'den); `assert r.DEFAULTS["new_ui"] is False`; `assert r.PACKAGES.get("webview") == "pywebview"`; `surum.yml` metninde `program/arayuz` geçtiğini doğrula; sonunda `print("YENİ ARAYÜZ TESTİ OK")`.
- [ ] **Step 2:** `python -I testler/yeni_arayuz_test.py` → `KeyError: 'new_ui'` ile kalır.
- [ ] **Step 3:** `DEFAULTS`'a `"new_ui": False`; iki `PACKAGES` listesine pywebview (kurulum açıklaması: "yeni arayüz penceresi"); `surum.yml` `cp -r` satırına `program/arayuz`; `.gitignore`'a `.superpowers/`.
- [ ] **Step 4:** Test geçer; `python testler/testleri_calistir.py sys_test` geçer.
- [ ] **Step 5:** Commit: "Yeni arayüz: paket ve dağıtım hazırlığı". Tasarım belgesi, bu plan ve `.gitignore` de bu commit'e girer.

### Task 2: Ses sayfası mantığını Tk'den ayır

**Files:**
- Modify: `program/studio/ses_cikis.py`, `program/studio/sayfa_ses.py`
- Test: `testler/ses_cikis_test.py`

**Interfaces:**
- Produces (`ses_cikis.py`, hepsi Tk'siz, `s` ayar sözlüğü):
  - `audio_rows(s, view) -> dict | None` — `view` `OUTPUTS.view`; `None` ise `None`. Yan etki: yeni görülen cihazları `s["audio_order"]`'a, adları `s["audio_names"]`'e ekler (bugünkü `_render_audio` davranışı). Dönüş: `{"shown": [{"id", "name", "state", "active": bool}], "hidden": [{"id", "name"}]}`; `state` ∈ `"current" | "missing" | "off" | "ready"` (bugünkü dört durum).
  - `audio_move(s, dev: str, step: int) -> bool`, `audio_hide(s, dev: str, hide: bool) -> None` — bugünkü `_audio_move` / `_audio_hide` gövdeleri, `OUTPUTS.refresh()` çağrısı dahil.

- [ ] **Step 1: Kalan testi yaz** — `ses_cikis_test.py`'ye: iki etkin cihaz + biri gizli bir `s` ve sahte `view` ile `audio_rows` beklenen `shown` / `hidden` listesini ve `state` değerlerini döndürür; `audio_rows(s, None) is None`; `audio_move` sırayı değiştirir, en üstteki için `-1` `False` döner; `audio_hide` gizler / geri getirir; adında `<b>&"` olan cihaz adı aynen döner.
- [ ] **Step 2:** Test `AttributeError: audio_rows` ile kalır.
- [ ] **Step 3:** Üç işlevi yaz; `SesSayfasi._render_audio`, `_audio_move`, `_audio_hide` bunları çağıracak biçimde sadeleşir (durum yazıları ve renkleri `state`'ten türetilir; görünüm değişmez).
- [ ] **Step 4:** `python testler/testleri_calistir.py ses_cikis_test strict_extra v17_v12` geçer.
- [ ] **Step 5:** Commit: "Ses sayfası mantığı Tk'siz işlevlere ayrıldı".

### Task 3: `App` Tk'siz kurulabilsin

**Files:**
- Modify: `program/studio/uygulama.py`
- Test: `testler/yeni_arayuz_test.py`

**Interfaces:**
- Produces:
  - `App._init_state(self) -> None` — bugünkü `__init__`'in Tk'ye dokunmayan bölümü (ayarların okunması, `lock` / `cmds` / `uiq` / `wake`, motorla paylaşılan alanlar). `__init__(root)` bunu çağırır, davranışı değişmez.
  - `App._start_background(self) -> None` — motor, tepsi, `_launcher`, `_conflict_watch`, `OUTPUTS.start`, güncelleme denetimi, `startup_setup` iş parçacıkları (bugün `__init__`'in sonunda). İkisi de çağırır.
  - `App.headless() -> App` (classmethod) — `root = None`; `_init_state()` çağırır; Tk penceresi, `_build_ui` ve `_tick` yok. Arka planı **başlatmaz** (çağıran `_start_background()` der).
  - `App._quit` ve `_save_now` `self.root is None` iken de çalışır (Tk çağrıları atlanır).

- [ ] **Step 1: Kalan testi yaz** — geçici `SETTINGS_FILE`; `r.tk.Tk = lambda *a, **k: (_ for _ in ()).throw(AssertionError("Tk açıldı"))`; `app = r.App.headless()`; `assert app.root is None and app.mode_key and app.fps == 144`; `app.s["audio_auto"] = True; app._save_now()`; dosyada `audio_auto` `true`.
- [ ] **Step 2:** `AttributeError: headless` ile kalır.
- [ ] **Step 3:** `__init__`'i üç parçaya böl; `_init_state`'te çağrılan sayfa yöntemleri (`_merge_shared`, `_sync_zone_ov`, `_sync_palette(save=False)`) zaten arayüz kurulmadan çalışıyor, dokunma. `_quit` / `_save_now` içindeki `self.root.…` çağrılarını `if self.root is not None` ile koru.
- [ ] **Step 4:** Yeni test + bütün takım (`python testler/testleri_calistir.py`) geçer.
- [ ] **Step 5:** Commit: "App Tk'siz kurulabilir (headless)".

### Task 4: `Kopru`

**Files:**
- Create: `program/studio/kopru.py`; `program/studio/__init__.py` `MODULES`'a `"kopru"` (`uygulama`'dan sonra, `baslat`'tan önce)
- Test: `testler/yeni_arayuz_test.py`

**Interfaces:**
- Consumes: `App.headless()`, `audio_rows`, `audio_move`, `audio_hide`, `tema.theme_full`, `App._theme_colors`, `App._toggle_power`'ın Tk'siz karşılığı.
- Produces: `class Kopru` (`__init__(self, app)`); bütün yöntemler JSON'a çevrilebilir değer alır / döndürür:
  - `durum() -> {"surum": str, "tema": {css_değişkeni: değer}, "sayfalar": [{"id", "ad", "hazir": bool}], "guc": bool, "sayfa": "ses"}` — `sayfalar` sırası: `isiklar, cihazlar, ses, fan, sunucu, sistem`; bu aşamada yalnızca `ses` `hazir: True`.
  - Tema eşlemesi (tam liste): `bg→--zemin`, `card→--kart`, `surface→--yuzey`, `line→--cizgi`, `accent→--vurgu`, `text→--yazi`, `danger→--tehlike`, `success→--onay`.
  - `ses() -> dict | None` (`audio_rows` çıktısı + `"otomatik": bool`), `ses_tasi(dev, adim) -> dict`, `ses_gizle(dev, gizle) -> dict`, `ses_otomatik(acik) -> dict` — her biri güncel `ses()`'i döndürür ve `app._schedule_save`'in Tk'siz karşılığıyla ayarı kaydeder.
  - `guc(acik: bool) -> bool` — ışıkları açar / kapatır (`app.power`, `app.wake.set()`).
  - `eski_arayuz() -> None` — `new_ui = False` yazar, kaydeder, `sistem.relaunch()` ve çıkış.

- [ ] **Step 1: Kalan testi yaz** — `k = r.Kopru(r.App.headless())`; `json.dumps(k.durum())` hata vermez; `durum()["tema"]["--vurgu"]` Mor temanın `accent`'i (`#8b5cf6`); `[p["id"] for p in durum()["sayfalar"]] == ["isiklar","cihazlar","ses","fan","sunucu","sistem"]`; `r.OUTPUTS.view = None` iken `k.ses() is None`; sahte `view` ile `k.ses_gizle(dev, True)` sonrası cihaz `hidden`'da ve `app.s["audio_hidden"]`'da; `k.guc(False)` sonrası `app.power is False`.
- [ ] **Step 2:** `AttributeError: Kopru` ile kalır.
- [ ] **Step 3:** `kopru.py`'yi yaz. Dosya başı notu: ne yaptığı ve bağlı modüller (CLAUDE.md kuralı 2).
- [ ] **Step 4:** Test geçer.
- [ ] **Step 5:** Commit: "Kopru: yeni arayüzün Python tarafı".

### Task 5: Pencere ve HTML kabuğu

**Files:**
- Create: `program/studio/pencere.py`, `program/arayuz/index.html`, `program/arayuz/stil.css`, `program/arayuz/kopru.js`, `program/arayuz/sayfalar/ses.html`, `program/arayuz/sayfalar/ses.js`
- Delete: `program/arayuz/.gitkeep`
- Test: elle (aşağıdaki adımlar); `pencere.py`'nin olay eşlemesi `yeni_arayuz_test.py`'de

**Interfaces:**
- Consumes: `Kopru`, `App.headless()`, `App._start_background()`, `App._quit()`.
- Produces:
  - `pencere.olay_js(kind, data) -> str | None` — `uiq` olayını JS çağrısına çevirir (Tk'siz, testlenir): `("audio", _) → 'olay("ses", null)'`, `("status", (metin, durum)) → 'olay("durum", {...})'`; tanımadığı olay için `None`. `("update_found", …)` → `olay("durum", {"metin": "Yeni sürüm var; kurmak için eski arayüze dön", "durum": "warn"})`.
  - `pencere.run(app) -> None` — `webview.create_window("RGB Studio", url=arayuz/index.html, js_api=Kopru(app), width=1400, height=900, min_size=(980, 660), hidden="--tray" in sys.argv)`; `webview.start(…, storage_path=RUNTIME_DIR/webview)`. Ayrı iş parçacığı `uiq`'yu 25 ms'de bir boşaltır: `("tray", "show" | "quit" | diğer)` pencereyi gösterir / çıkar; gerisi `olay_js` → `evaluate_js`. `app.ui_beat` her turda güncellenir (tek kopya kilidi buna bakar). Pencere kapatılınca: tepsi varsa gizlenir, yoksa `app._quit()`.
  - JS: `kopru.js` → `py(ad, ...args)` (`pywebview.api[ad]` sarmalayıcı), `window.olay(ad, veri)` (kayıtlı sayfa işleyicisine iletir), `sayfaAc(id)`.
  - `stil.css` en üst blok (kullanıcının değiştireceği yer, her satır Türkçe açıklamalı): temadan gelen sekiz değişken (Görev 4) + `--kose: 18px; --kose-kucuk: 12px; --bulaniklik: 14px; --bosluk: 14px; --cam: rgba(255,255,255,.06); --cam-cizgi: rgba(255,255,255,.12); --yazi-tipi: "Segoe UI", sans-serif;`. Görünüm ölçütü: `.superpowers/brainstorm/1116-1796675056/content/gorunum.html` A seçeneği.
  - Ses sayfası içeriği birebir: "Otomatik geçiş" kartı (onay kutusu + bugünkü açıklama metni, `sayfa_ses.py:31-35`'ten aynen), "Ses çıkışları (öncelik sırası)" (sıra no, ad, durum yazısı, ▲ ▼ Gizle), "Gizlenen cihazlar" (ad, Göster). Durum yazıları: `current → "●  Şu an kullanılan"`, `missing → "Bağlı değil"`, `off → "Kapalı"`, `ready → "Hazır"`. Boş durum metinleri bugünkülerle aynı.
  - Kabuk: sol menü altı sayfa; `hazir: false` olanlar tıklanınca "Bu sayfa henüz eski arayüzde." notu ve "Eski arayüze dön" düğmesi. Altta ışık düğmesi ("Işıklar açık / kapalı").

- [ ] **Step 1: Kalan testi yaz** — `r.olay_js("audio", None) == 'olay("ses", null)'`; `r.olay_js("bilinmeyen", 1) is None`; `r.olay_js("status", ("a\"b", "ok"))` geçerli JS (içindeki JSON `json.loads` ile açılır).
- [ ] **Step 2:** Kalır (`olay_js` yok).
- [ ] **Step 3:** `pencere.py`'yi yaz (`MODULES`'a `"pencere"`, `kopru`'dan sonra). `webview` içe aktarması `run` içinde (paket yokken modül yine yüklenir).
- [ ] **Step 4:** Test geçer.
- [ ] **Step 5:** HTML / CSS / JS dosyalarını yaz. Ses listesi `("ses", null)` olayında ve sayfa açılınca `py("ses")` ile yeniden çizilir; her metin `textContent` ile.
- [ ] **Step 6: Elle deneme** (program tepsiden tamamen kapalıyken; ayarda `new_ui: true` geçici olarak elle yazılır, Görev 6 bağlar):
  `python program/rgb_studio.py` → pencere Cam görünümünde açılır; Ses sayfasında cihazlar listelenir; ▲ / ▼ / Gizle / Göster çalışır ve yeniden açınca kalıcıdır; kulaklığı aç-kapa → liste kendiliğinden güncellenir; pencereyi kapat → tepsiye iner, tepsiden "Göster" geri getirir; ikinci kez çalıştır → açık pencere öne gelir; tepsiden "Çıkış" → süreç biter, ayar dosyası güncel; `stil.css`'te `--kose`'yi `4px` yap, yeniden aç → köşeler keskinleşir (sonra geri al); cihaz adını ayar dosyasında `<b>x</b>` yap → ad düz metin görünür (sonra geri al).
  Aynısı `program/RGB Studio.exe` ile (yönetici yetkisi, `runtime` exe) bir kez.
- [ ] **Step 7:** Commit: "Yeni arayüz: pencere, kabuk ve Ses sayfası".

### Task 6: Açılışta seçim, geri dönüş, Sistem sayfası ayarı

**Files:**
- Modify: `program/studio/baslat.py`, `program/studio/sayfa_sistem.py`
- Test: `testler/yeni_arayuz_test.py`

**Interfaces:**
- Consumes: `pencere.run(app)`, `App.headless()`, `App._start_background()`.
- Produces:
  - `baslat.use_new_ui(s: dict) -> bool` — `s.get("new_ui")` açık **ve** `"webview"` `missing_packages()` içinde değilse `True`.
  - `baslat.main()` (tek kopya ve yönetici adımlarından sonra): `use_new_ui` ise `app = App.headless(); holder["app"] = app; app._start_background(); pencere.run(app)`. `pencere.run` hata fırlatırsa: `write_log(iz, "yeni arayüz")`, `new_ui = False` kaydedilir, arka plan durdurulur (`app.running = False; app.wake.set()`), `relaunch()` ile program yeniden açılır (Tk ile gelir).
  - Sistem sayfası (Tk), "Başlangıç" kartının altına onay kutusu: "Yeni arayüzü dene (deneme aşamasında; yalnızca Ses sayfası hazır)". Değişince `new_ui` yazılır, kaydedilir, `relaunch()` ve `_quit()`.

- [ ] **Step 1: Kalan testleri yaz** — `use_new_ui({"new_ui": False}) is False`; `r.missing_packages = lambda: ["pywebview"]` iken `use_new_ui({"new_ui": True}) is False` (Review Focus 1); `r.missing_packages = lambda: []` iken `True`. Geri dönüş (Review Focus 2): `r.pencere.run`'ı hata fırlatan işlevle, `r.relaunch`'ı kaydeden sahteyle değiştir; `main`'in yeni arayüz dalını çalıştır; `relaunch` bir kez çağrılmış, ayar dosyasında `new_ui` `false`, `loglar` (sahte `LOG_DIR`) içinde "yeni arayüz" kaydı var.
- [ ] **Step 2:** Kalır (`use_new_ui` yok).
- [ ] **Step 3:** `baslat.py` ve `sayfa_sistem.py` değişikliklerini yap. `main`'in yeni dalını test edilebilsin diye `_run_new_ui(holder) -> None` adlı ayrı işleve çıkar.
- [ ] **Step 4:** Yeni testler + bütün takım geçer.
- [ ] **Step 5: Elle deneme:** Tk arayüzünde Sistem > "Yeni arayüzü dene" işaretle → program yeni arayüzle yeniden açılır; menüde Fan'a tıkla → "henüz eski arayüzde" notu; "Eski arayüze dön" → Tk ile açılır, kutu işaretsiz.
- [ ] **Step 6:** Commit: "Yeni arayüz Sistem sayfasından açılır; açılamazsa eski arayüze döner".

### Task 7: Belgeler ve PR

**Files:**
- Modify: `CLAUDE.md` (dosya haritasına `kopru.py`, `pencere.py`, `arayuz/`; "Genel yapı"ya iki arayüz ve `new_ui`; test sayısı), `PROJE NOTLARI.md` (klasör yapısı), `CHANGELOG.md`, `program/KURULUM REHBERİ.txt` (pywebview satırı)

- [ ] **Step 1:** Belgeleri güncelle. CHANGELOG satırı: yeni arayüzün deneme olarak Sistem sayfasından açılabildiği, yalnızca Ses sayfasının hazır olduğu, sorun olursa kendiliğinden eski arayüze dönüldüğü.
- [ ] **Step 2:** `python testler/testleri_calistir.py` → hepsi geçer.
- [ ] **Step 3:** Commit, `git push -u origin claude/html-arayuz-1`, PR'ı tarayıcıdan aç (`compare/main...claude/html-arayuz-1?expand=1`); birleştirmeyi İbrahim'e sor.
