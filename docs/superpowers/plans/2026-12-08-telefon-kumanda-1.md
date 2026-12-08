# Telefon kumandası, 1. plan: bilgisayar tarafı + telefon sayfası — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** RGB Studio, "Telefondan kontrol" ayarı açıkken aynı Wi-Fi'daki telefonun tarayıcısından (eşleşme koduyla) kumanda edilebilsin: aç / kapat, mod, renk, parlaklık / hız, şema, fan ön ayarı.

**Architecture:** `studio/telefon.py` içindeki `Telefon` sınıfı `http.server` ile 46771'de dinler; `arayuz/telefon/` dosyalarını sunar ve `POST /api/<ad>` isteklerini, ad beyaz listedeyse, aynen `Kopru` yöntemine iletir. `Kopru` sunucuyu kurar / durdurur ve Sistem sayfasındaki karta durum verir. Telefon sayfası masaüstüyle aynı `py(ad, ...args)` biçimini `fetch` üstünden kullanır.

**Tech Stack:** Python standart kitaplığı (`http.server`, `socket`, `secrets`, `hmac`, `hashlib`, `ipaddress`), düz HTML / CSS / JS. Yeni paket yok.

**Spec:** `docs/superpowers/specs/2026-12-08-telefon-kumanda-design.md` (yapım sırasının 1. ve 2. adımı).

**Kapsam dışı (2. plan, ayrı PR):** Android kabuğu, kabuğun kendi güncellemesi, workflow'da APK derleme ve imza (yapım sırası 3–4). Bu plan bitince kumanda telefonun tarayıcısından adres yazılarak tam çalışır; 2. plan yalnızca bulma + kabuk ekler.

## Global Constraints
- Ayar `phone_remote` varsayılan `False`; kapalıyken hiçbir soket açılmaz, güvenlik duvarı kuralı eklenmez.
- Port: TCP ve UDP `46771` (46769 tek kopya, 46770 test). Testler `port=0`, `host="127.0.0.1"` kullanır.
- Kabul edilen kaynak adresleri: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8` (yerel deneme ve test). Diğeri 403.
- Beyaz liste tam olarak: `durum`, `guc`, `isiklar`, `mod_uygula`, `palet`, `kaydirici`, `renk_gecis`, `sema_yukle`, `fan`, `fan_ayar`.
- Eşleşme kodu 6 hane, 120 sn geçerli, 5 yanlış denemede iptal, tek kullanımlık. Anahtar `secrets.token_urlsafe(32)`; ayarda yalnızca SHA-256 özeti durur; karşılaştırma `hmac.compare_digest`.
- İstek gövdesi en çok 65536 bayt. Anahtar başlığı `X-Anahtar`.
- Kumanda yalnızca yeni arayüzde (`new_ui`) vardır; Tk arayüzüne kart eklenmez.
- Metinler Türkçe; sayfaya yazı `textContent` ile. `APP_VERSION` elle artırılmaz; `CHANGELOG.md` satırı elle eklenir.
- Kodda iki not aynen durur: `# shortcut: şifresiz HTTP, ağ dışı erişim istenirse TLS` ve `// shortcut: yoklama, gecikme rahatsız ederse WebSocket`.
- Dal `claude/telefon-kumanda-1`, commit'ler `git -c user.name="Claude" -c user.email="noreply@anthropic.com"`. Tasarım belgesi ve bu plan ilk commit'e girer.
- **Ön koşul:** main'de commit edilmemiş "Hareketli arka plan (13.14)" değişiklikleri var (`kopru.py`, `sistem.js`, `ayarlar.py`, `CHANGELOG.md`… bu planın dokunduğu dosyalar). Dal açılmadan önce o iş kendi PR'ıyla main'e girmiş olmalı; bu planın commit'lerine karışmaz.

## Review Focus
1. **Port 46771 dolu** (başka program ya da kapanmamış eski kopya): ayar açılmaz, kartta "46771 numaralı port kullanımda" yazar, program çökmez. → Görev 2 testi.
2. **Telefondan yapılan değişiklik açık masaüstü sayfasına yansımıyor:** okuma dışı her başarılı `/api` çağrısından sonra masaüstü sayfası güç düğmesini ve Işıklar'ı yeniler. → Görev 2 testi (`uiq`'da `("telefon", …)`).
3. **Sayfa henüz yüklenmeden telefonun `durum` çağrısı** `Kopru._loaded`'ı işaretleyip "sayfa açılmadı" korumasını (LOAD_TIMEOUT) köreltir: sunucu ancak masaüstü sayfası yüklendikten sonra başlar. → Görev 2, `pencere.py` adımı + elle deneme.
4. **"Unut"tan sonra eski telefon:** isteği 401 alır, sayfa anahtarı silip kod ekranına döner. → Görev 1 testi + Görev 3 elle deneme.
5. **Bozuk istek** (JSON değil, liste değil, çok büyük gövde, yanlış sayıda argüman, `Kopru` içinde istisna): 400 / 413 / 500 ve `{"hata": …}`; sunucu iş parçacığı ölmez, sonraki istek çalışır. → Görev 1 testi.

Elle denemede ayrıca: bilgisayar uykuya geçince telefon "Bilgisayara ulaşılamıyor" gösterir ve uyanınca kendiliğinden toparlar; pencere tepsiye kapalıyken kumanda çalışır (tasarımın "yapana bırakılanlar" maddesi).

---

### Task 1: `telefon.py` sunucu çekirdeği

**Files:**
- Create: `program/dosyalar/studio/telefon.py`, `program/dosyalar/arayuz/telefon/index.html` (şimdilik tek satırlık yer tutucu; Görev 3 doldurur)
- Modify: `program/dosyalar/rgb_studio.py` (uyum katmanı yeni modülü de dışa açıyorsa; var olan modül listesine `telefon` eklenir), `testler/testleri_calistir.py` (`TESTS`)
- Test: `testler/telefon_test.py` (yeni; başlık kalıbı `testler/yeni_arayuz_test.py` ilk 6 satır)

**Interfaces:**
- Produces (`studio/telefon.py`; yalnızca `ayarlar` ve `kayit`'a bağlı, dosya başı notuna yazılır):
  - `PORT = 46771`, `IZINLI: frozenset[str]` (yukarıdaki 10 ad), `OKUMA = frozenset({"durum", "isiklar", "fan"})`, `KOD_SURE = 120`, `KOD_DENEME = 5`, `GOVDE_SINIR = 65536`, `SAYFA_DIR = <APP_DIR>/arayuz/telefon`.
  - `ozel_ag(ip: str) -> bool`.
  - `class Telefon(kopru, s: dict, kaydet: Callable[[], None], degisti: Callable[[], None] = lambda: None, host="0.0.0.0", port=PORT)`
    - `baslat() -> str | None` — hata metni (ör. port dolu) ya da `None`; `ThreadingHTTPServer`, daemon iş parçacığı; sonra `self.port` gerçek port.
    - `durdur() -> None` (iki kez çağrılabilir), `acik: bool`.
    - `kod_uret() -> str` — yeni 6 haneli kod (`secrets.randbelow`), öncekini geçersiz kılar.
    - `telefonlar() -> list[str]`, `unut(ad: str) -> None` — `s["phone_tokens"] = [{"ad": str, "ozet": sha256 hex}]`; değişince `kaydet()`.
- HTTP sözleşmesi:
  - Her istek önce `ozel_ag(istemci ip)`; değilse 403.
  - `GET /` → `index.html`; `GET /stil.css` → `arayuz/stil.css` (tek istisna: telefon sayfası aynı değişkenleri kullanır); diğer yollar `SAYFA_DIR` altında, `os.path.realpath` sonucu `SAYFA_DIR` içinde değilse ya da dosya yoksa 404. Anahtar gerekmez.
  - `POST /esles`, gövde `{"kod": "123456", "ad": "Telefon"}` → 200 `{"anahtar": "<token>"}`; kod yok / süresi dolmuş / yanlış → 403 `{"hata": "Kod yanlış ya da süresi dolmuş"}`. Ad 40 karaktere kırpılır, boşsa "Telefon"; aynı ad varsa sonuna " 2", " 3"… eklenir.
  - `POST /api/<ad>`, gövde JSON liste (boş gövde = `[]`). Sıra: anahtar yok / tanınmıyor → 401; `ad not in IZINLI` → 403; gövde > `GOVDE_SINIR` → 413; JSON değil ya da liste değil → 400; `getattr(kopru, ad)(*args)` istisna atarsa 500 `{"hata": str(e)}` ve `write_log`; yoksa 200 + `json.dumps(sonuç, ensure_ascii=False)`. `ad not in OKUMA` ve 200 ise `degisti()` çağrılır.
  - Yanıtlar `Content-Type: application/json; charset=utf-8`; `log_message` boş (konsola yazmaz).

- [ ] **Step 1: Kalan testi yaz** — `telefon_test.py`. Sahte köprü: `class K: guc=lambda s,a: bool(a); durum=lambda s: {"guc": True}; mod_uygula=lambda s,k: 1/0; sistem=lambda s: "gizli"; _cik=lambda s: "gizli"`. `t = r.Telefon(K(), s, kaydet, degisti, host="127.0.0.1", port=0)`; `urllib.request` ile yardımcı `ist(yol, govde=None, anahtar=None) -> (kod, json)`. Savlar:
  - `r.ozel_ag` : `"192.168.1.5"`, `"10.0.0.1"`, `"172.16.3.3"`, `"127.0.0.1"` True; `"172.32.0.1"`, `"8.8.8.8"`, `"169.254.1.1"`, `"abc"` False.
  - `GET /` 200; `GET /stil.css` 200; `GET /../kopru.js`, `GET /..%2f..%2fstudio/telefon.py`, `GET /yok.js` 404.
  - `POST /api/guc` anahtarsız 401; uydurma anahtarla 401.
  - Kod üretilmeden `/esles` 403. `kod_uret()` sonrası 5 yanlış kod 403, ardından DOĞRU kod da 403 (iptal).
  - Yeni kod + doğru kod → 200, `anahtar` en az 40 karakter; `s["phone_tokens"] == [{"ad": "Telefon", "ozet": sha256(anahtar)}]`, anahtarın kendisi `json.dumps(s)` içinde geçmez; `kaydet` çağrıldı; aynı kod ikinci kez 403.
  - Süre: `t._kod_bitis = 0` yapılınca doğru kod 403.
  - Anahtarla: `/api/guc` gövde `[false]` → 200 `false`, `degisti` 1 kez; `/api/durum` → 200, `degisti` hâlâ 1; `/api/sistem` 403; `/api/_cik` 403; `/api/mod_uygula` `["x"]` → 500 ve `"hata"` var, hemen ardından `/api/durum` 200; gövde `{"a":1}` → 400; gövde `b"x" * 70000` → 413; `/api/guc` gövde `[1,2,3]` → 500.
  - `t.unut("Telefon")` → aynı anahtar 401, `t.telefonlar() == []`.
  - İkinci `Telefon(..., port=t.port).baslat()` bir metin döndürür (None değil). `t.durdur(); t.durdur()` hata vermez.
  - Sonda `print("TELEFON TESTİ OK")`.
- [ ] **Step 2:** `python -I testler/telefon_test.py` → `AttributeError: … 'Telefon'` ile kalır.
- [ ] **Step 3:** `telefon.py`'yi yukarıdaki arayüzle yaz. Dosya başı notu: ne yaptığı, bağlı modüller, `# shortcut: şifresiz HTTP, ağ dışı erişim istenirse TLS`. İşleyici sınıfı `BaseHTTPRequestHandler`; `Telefon` örneği sunucu nesnesine özellik olarak takılır. Kod durumu (`_kod`, `_kod_bitis`, `_kod_deneme`) bir `threading.Lock` altında.
- [ ] **Step 4:** Test geçer. `TESTS`'e `("telefon_test", "telefon kumandası sunucusu: anahtar, beyaz liste, yol, eşleşme kodu")` ekle; `python testler/testleri_calistir.py telefon_test` geçer.
- [ ] **Step 5:** Commit: "Telefon kumandası: sunucu çekirdeği" (tasarım belgesi + bu plan dahil).

### Task 2: Bulma, güvenlik duvarı, köprü ve Sistem kartı

**Files:**
- Modify: `program/dosyalar/studio/telefon.py`, `studio/ayarlar.py` (`DEFAULTS`), `studio/kopru.py`, `studio/pencere.py`, `arayuz/sayfalar/sistem.js`
- Test: `testler/telefon_test.py`, `testler/yeni_arayuz_test.py`

**Interfaces:**
- Consumes: Görev 1'deki `Telefon`.
- Produces:
  - `DEFAULTS["phone_remote"] = False`, `DEFAULTS["phone_tokens"] = []`.
  - `telefon.yerel_ip() -> str` (UDP soketini `10.255.255.255:1`'e `connect` edip `getsockname`; hata olursa `"127.0.0.1"`).
  - `telefon.guvenlik_duvari(ac: bool) -> None` — `netsh advfirewall firewall add|delete rule name="RGB Studio Telefon"`; eklerken `dir=in action=allow profile=private localport=46771`, TCP ve UDP için birer kural; önce sil sonra ekle (çift kural olmasın); `win32` dışında boş; hata loglanır, yükseltilmez; `CREATE_NO_WINDOW`.
  - `Telefon.baslat` UDP `("", port)` dinleyicisini de açar (daemon): gelen paket `b"rgbstudio?"` ve `ozel_ag(kaynak)` ise `b"rgbstudio!" + socket.gethostname().encode()` yanıtlar; `durdur` ikisini de kapatır. `host="127.0.0.1"` verilmişse UDP de oraya bağlanır.
  - `Kopru._telefon: Telefon | None`; `Kopru._telefon_kur() -> str | None` (ayar açıksa ve kurulu değilse kurar + başlatır; hata metni döner).
  - Sayfaya açık yöntemler (beyaz listede DEĞİL): `telefon() -> {"acik": bool, "adres": "http://<ip>:46771", "telefonlar": [str], "hata": str}`; `telefon_ac(acik) -> telefon()` (açarken `guvenlik_duvari(True)` + `_telefon_kur`; başlamazsa ayar `False` kalır ve `hata` dolar; kapatırken `durdur` + `guvenlik_duvari(False)`; `_kaydet`); `telefon_kod() -> {"kod": str, "sure": 120}`; `telefon_unut(ad) -> telefon()`.
  - `degisti` geri çağrısı: `app.uiq.put(("telefon", bool(app.power)))`. `pencere.olay_js("telefon", guc)` → `olay("guc", guc);window.olay&&olay("yenile")` (tepsi eyleminden sonraki JS ile aynı).
  - `pencere.run` döngüsü: `api._loaded` ilk kez True görüldüğünde bir kez `api._telefon_kur()`.

- [ ] **Step 1: Kalan testleri yaz.**
  - `telefon_test.py`: sunucu açıkken UDP ile `127.0.0.1:t.port`'a `b"rgbstudio?"` → 2 sn içinde `b"rgbstudio!"` ile başlayan yanıt; `b"baska"` → yanıt yok (0,3 sn zaman aşımı). `r.yerel_ip()` bir IPv4 metni.
  - `yeni_arayuz_test.py` (Kopru bölümüne): `r.DEFAULTS["phone_remote"] is False`; `r.guvenlik_duvari = lambda ac: cagri.append(ac)`; test portu için `r.PORT = 0` ata (uyum katmanı adı bütün modüllere yazar; bu yüzden `Kopru._telefon_kur` portu çağrı anında modülden okuyup `port=` ile verir, varsayılan argümana güvenmez; ayrı bir test kancası ekleme). `k.telefon()["acik"] is False`; `k.telefon_ac(True)` → `acik True`, `cagri == [True]`, `app.s["phone_remote"] is True`; `len(k.telefon_kod()["kod"]) == 6`; `k._telefon.kod_uret()` + elle `/esles` yerine doğrudan `app.s["phone_tokens"]`'a bir kayıt koyup `k.telefon()["telefonlar"]` ve `k.telefon_unut(ad)` sonucu boş liste; `degisti` çağrısı: `k._telefon.degisti()` sonrası `app.uiq` içinde `("telefon", True)`; `r.olay_js("telefon", False)` metninde hem `"guc"` hem `"yenile"` geçer; port doluyken (`socket` ile elle bağlanmış bir port, `r.PORT` ona eşit) `k.telefon_ac(True)["hata"]` içinde "port" geçer ve `app.s["phone_remote"] is False`; `k.telefon_ac(False)` → `cagri[-1] is False`, `k._telefon.acik is False`. `"telefon" not in r.IZINLI` ve `"telefon_ac" not in r.IZINLI`.
- [ ] **Step 2:** İki test de beklenen yerde kalır (`KeyError: 'phone_remote'`, UDP zaman aşımı).
- [ ] **Step 3:** Python tarafını yaz (yukarıdaki arayüz). `kopru.py` başındaki "bağlı olduğu modüller" notuna `telefon` ekle.
- [ ] **Step 4:** Testler geçer: `python testler/testleri_calistir.py telefon_test yeni_arayuz_test yeni_arayuz_motor_test`.
- [ ] **Step 5: Sistem sayfası kartı** — `sistem.js`'te mevcut `kart` / `sira` / `dugme` / `aciklama` ile "Telefondan kontrol" kartı, `py("telefon")` ile çizilir:
  - Açıklama: "Aynı Wi-Fi'daki telefondan ışıkları ve fanları yönet. Kapalıyken program ağa açılmaz."
  - Aç / kapat anahtarı (sayfadaki diğer aç / kapa ayarlarının parçasıyla) → `telefon_ac`; `hata` varsa `bilgi(hata)`.
  - Açıkken: adres satırı ("Telefonun tarayıcısına yaz: http://…"), "Telefon ekle" (`ana`) → `telefon_kod`; kod büyük yazıyla ve "2 dakika geçerli" notuyla kartta görünür, süre dolunca kaybolur.
  - Eşleşmiş telefonlar listesi; her satırda ad + "Unut" (`tehlike`, `onayla` ile sorar) → `telefon_unut`. Kod görünürken kart 2 sn'de bir `telefon()` ile yenilenir (yeni eşleşen telefon listeye düşsün), kod kaybolunca yoklama durur.
- [ ] **Step 6: Elle dene** (program tepsiden tamamen kapatılıp yeniden açılır): kart açılır; `netsh advfirewall firewall show rule name="RGB Studio Telefon"` iki kural gösterir; bilgisayarın tarayıcısında `http://127.0.0.1:46771/` yer tutucuyu gösterir; ayar kapatılınca kural silinir ve adres yanıt vermez; ayar açık bırakılıp program yeniden başlatılınca sunucu yine açıktır.
- [ ] **Step 7:** Commit: "Telefon kumandası: bulma, güvenlik duvarı, Sistem kartı".

### Task 3: Telefon sayfası

**Files:**
- Create: `program/dosyalar/arayuz/telefon/telefon.js`, `program/dosyalar/arayuz/telefon/telefon.css`
- Modify: `program/dosyalar/arayuz/telefon/index.html`, `CLAUDE.md` (dosya haritası: `telefon.py` satırı, genel yapıya telefon sayfası cümlesi, test sayısı), `CHANGELOG.md`
- Test: `testler/telefon_test.py` (yalnızca dosyaların sunulduğu); gerisi gerçek telefonda elle

**Interfaces:**
- Consumes: Görev 1 HTTP sözleşmesi; `Kopru.durum()` (`tema`, `guc`), `isiklar()` (`mod`, `bolumler[].modlar[] {k, ad, fav}`, `palet`, `hiz`, `parlaklik`, `semalar[] {ad, fav}`), `fan()` (`fanlar[] {ad, kontrol, cfg}`, `hazirlar`), `guc(bool)`, `mod_uygula(k)`, `palet([{rgb, on}])`, `kaydirici(ad, deger, bitti)`, `sema_yukle(ad)`, `fan_ayar(ad, {mode: "Sıcaklığa göre", preset})`.
- Produces: `py(ad, ...args): Promise` — `fetch("/api/" + ad, {method: "POST", headers: {"X-Anahtar": …}, body: JSON.stringify(args)})`; 401'de `localStorage`'daki anahtarı siler ve kod ekranını açar; ağ hatasında "Bilgisayara ulaşılamıyor" şeridini gösterir ve reddeder.

- [ ] **Step 1:** `telefon_test.py`'ye ekle: `GET /telefon.js` ve `GET /telefon.css` 200; `index.html` içinde `telefon.js`, `stil.css` ve `<meta name="viewport"` geçer; `telefon.js` içinde `innerHTML` geçmez. Kalır (dosyalar yok).
- [ ] **Step 2: Sayfayı yaz.** Tek ekran, dikey, başparmakla basılacak boyutta (düğme yüksekliği en az 48 px), `stil.css` değişkenleri + `durum().tema` değerleri `document.documentElement.style.setProperty` ile. Bölümler yukarıdan aşağıya:
  1. Güç düğmesi (büyük, açıkken vurgu rengi).
  2. Parlaklık ve hız kaydırıcıları: sürüklerken en çok 100 ms'de bir `kaydirici(ad, v, false)`, bırakınca `kaydirici(ad, v, true)`.
  3. Modlar: favoriler üstte, sonra `bolumler` sırasıyla; etkin mod işaretli; dokununca `mod_uygula`.
  4. Renk paleti: her renk bir kare (`<input type="color">`), dokununca aç / kapa yerine renk seçimi; değişince bütün liste `palet(...)` ile gider (`on` alanı korunur).
  5. Şemalar (favoriler üstte) → `sema_yukle`.
  6. Fan ön ayarları: `hazirlar` düğmeleri; dokununca `kontrol` True olan her fana `fan_ayar(ad, {mode: "Sıcaklığa göre", preset})`. Kontrol edilebilir fan yoksa bölüm gizli.
  - Kod ekranı (anahtar yokken): 6 haneli sayı girişi (`inputmode="numeric"`), ad alanı (varsayılan "Telefon"), "Eşleş" → `POST /esles`; hata metni altında gösterilir. Altında yol tarifi: "Bilgisayarda: Sistem > Telefondan kontrol > Telefon ekle".
  - Yoklama: 2 sn'de bir `durum` + `isiklar` (fan bölümü görünürse 10 sn'de bir `fan`); `document.hidden` iken ve bir kaydırıcı sürüklenirken durur. Yanına `// shortcut: yoklama, gecikme rahatsız ederse WebSocket`.
  - Liste yeniden çizimi yalnızca gelen veri öncekinden farklıysa (JSON metni karşılaştırması): kaydırma konumu ve basılı düğme bozulmasın.
- [ ] **Step 3:** Test geçer; bütün takım: `python testler/testleri_calistir.py` (bilinen `v12_fixes` satır 169 dışında hepsi geçer).
- [ ] **Step 4: Gerçek telefonda dene** (Sistem kartındaki adres telefonun tarayıcısına yazılır): kodla eşleşme; güç, mod, renk, parlaklık, hız, şema, fan ön ayarı ışıklarda / fanda görünür; bilgisayardan mod değişince telefon 2 sn içinde gösterir, telefondan değişince masaüstü Işıklar sayfası yenilenir; pencere tepsiye kapalıyken çalışır; "Unut" sonrası telefon kod ekranına döner; yanlış kod 5 kez → doğru kod da reddedilir; program kapatılınca "Bilgisayara ulaşılamıyor", açılınca kendiliğinden toparlar; aynı ağdaki eşleşmemiş ikinci cihaz `/api/guc`'tan 401 alır.
- [ ] **Step 5:** `CLAUDE.md` ve `CHANGELOG.md` ("Telefondan kontrol: Sistem sayfasından açılır, aynı Wi-Fi'daki telefonun tarayıcısından ışıklar ve fanlar yönetilir (Android uygulaması sonraki sürümde)").
- [ ] **Step 6:** Commit: "Telefon kumandası: telefon sayfası"; dal itilir, PR açılır.
