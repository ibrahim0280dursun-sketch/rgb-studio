# Özellikler 2. adım: PawnIO gerekince: uygulama planı

> **Uygulayan için:** superpowers:executing-plans ile görev görev uygulanır; her görevde önce test yazılır ve kaldığı görülür.

**Goal:** PawnIO sürücüsü yalnızca ışıklı RAM, anakart ışığı ya da fan kontrolü isteyen kullanıcıda, onayıyla kurulsun.

**Architecture:** Yeni `studio/pawnio.py` sürücüyü denetler ve kurar, RAM modelini okur. Ne zaman sorulacağına `Kopru.durum` karar verir, soru sayfadaki pencerede sorulur (1. adımdaki Wallpaper Engine sorusu gibi). "RAM ışıkları" yeni bir özellik kutucuğudur; kapalıyken RAM taramada elenir.

**Tech Stack:** Python (winreg, subprocess), winget, PowerShell (`Win32_PhysicalMemory`), pywebview sayfası.

**Spec:** `../specs/2026-12-22-ozellikler-design.md`, bölüm 2

## Global Constraints
- PawnIO kuruluysa soru sorulmaz ve sürücüye dokunulmaz.
- Onaysız kurulum yok. Kaldırma yalnızca `Kaldir.bat`ta ve yalnızca bizim kurduğumuz için sorulur (bugünkü gibi).
- winget paketi: `namazso.PawnIO`; elle indirme sayfası: `https://pawnio.eu/`.
- Telefondan kurulamaz (`telefon.IZINLI` değişmez).
- Testler gerçek winget, sürücü, kayıt defteri ve PowerShell kullanmaz.
- Metinler Türkçe. `APP_VERSION` elle artırılmaz. Yalnızca çalışma klasöründe, ayrı dalda.

## Review Focus
1. RAM modeli okunamadı (PowerShell engelli, zaman aşımı): "değişti" sayılmaz, saklanan model silinmez, soru çıkmaz (Görev 1, 3).
2. winget "yeniden başlatma gerekli" koduyla döner ama sürücü kuruludur: başarısız denmez, yeniden başlatma söylenir (Görev 1).
3. Kurulum sürerken düğmeye ikinci kez basılır ya da sayfa yenilenir: ikinci winget açılmaz (Görev 3).
4. RAM ışıkları kapalıyken RAM'in seçimi, yeri, grubu ve modu silinmez; açınca aynen döner (Görev 2).
5. Windows açılışında tepside başlayan programda soru kaybolmaz: pencere açılınca durur, yanıt verilmeden "soruldu" sayılmaz (Görev 3).

---

### Task 1: `pawnio.py`

**Files:**
- Create: `program/dosyalar/studio/pawnio.py`
- Modify: `studio/__init__.py` (`MODULES`: `kayit`tan sonra), `kurulum.py` (`_pawnio_installed` silinir)
- Test: `testler/pawnio_test.py` (`TESTS` listesine eklenir)

**Interfaces:**
- Produces: `kurulu() -> bool`; `kur() -> dict` (`{"kuruldu": bool, "yeniden": bool, "hata": str}`); `ram_modeli() -> list[str] | None`

- [ ] **Step 1: Testi yaz.** `pawnio._calistir` (tek alt süreç noktası) ve `pawnio.kurulu` sahtelenir:

```python
p._calistir = lambda k, sure: cp(0, '["B X2","A X1"]');  assert p.ram_modeli() == ["A X1", "B X2"]
p._calistir = lambda k, sure: cp(0, '"A X1"');           assert p.ram_modeli() == ["A X1"]      # tek modül
for bozuk in (cp(1, ""), cp(0, ""), cp(0, "{")):          # okunamadı ≠ değişti
    p._calistir = lambda k, sure: bozuk;                 assert p.ram_modeli() is None
# kur(): sonucu winget kodu değil sürücünün varlığı belirler
assert kur_dene(kod=0, sonra=True)            == {"kuruldu": True,  "yeniden": False, "hata": ""}
assert kur_dene(kod=0x8A150109, sonra=True)   == {"kuruldu": True,  "yeniden": True,  "hata": ""}
assert kur_dene(kod=1, sonra=False)["hata"] and not kur_dene(kod=1, sonra=False)["kuruldu"]
assert "winget" in kur_dene(winget=None)["hata"]
assert kayit == ["namazso.PawnIO"]            # yalnızca bizim kurduğumuz, bir kez: Kaldir.bat bunu okur
```
- [ ] **Step 2:** `python testler/testleri_calistir.py pawnio_test` → `ModuleNotFoundError` ile kalır.
- [ ] **Step 3: Uygula.**
  - `kurulu`: `kurulum._pawnio_installed` buraya taşınır (hizmet kaydı, yoksa `Program Files\PawnIO`).
  - `kur`: `winget install -e --id namazso.PawnIO --silent --accept-package-agreements --accept-source-agreements --disable-interactivity`, penceresiz, 10 dk sınır. Dönüş kodu işaretsiz sayıya çevrilir. Kurulunca `kurulum.record("winget", [...])` çağrılır.
  - `ram_modeli`: `Win32_PhysicalMemory` üretici + parça no, sıralı; 15 sn sınır.
- [ ] **Step 4:** Test geçer.
- [ ] **Step 5:** Commit: `PawnIO: denetleme, kurma ve RAM modeli`

### Task 2: RAM ışıkları kutucuğu

**Files:**
- Modify: `studio/ozellikler.py`, `studio/baglanti.py` (`rescan`), `studio/kopru.py` (`_ozellik_ram`)
- Test: `testler/ozellik_test.py`, `testler/gercek_pencere.py` (kutucuk sayısı 10)

**Interfaces:**
- Produces: özellik anahtarı `ram` ("RAM ışıkları", Işıklar kategorisinin ilki); `Kopru._ozellik_ram(acik)` → `app.cmds.put(("rescan",))`

- [ ] **Step 1: Testi yaz.** Sahte OpenRGB'deki DRAM cihazıyla:

```python
once = json.dumps([sorted(app.sel), app.layout, app.zone_modes, app.layout_groups], default=str)
k.ozellik("ram", False); assert bekle(app, lambda: not any(z["dtype"] == "DRAM" for z in app.zone_info))
assert app.zone_info                                   # öteki cihazlar durur
n = yazilan(srv, ram); time.sleep(0.5); assert yazilan(srv, ram) == n        # RAM'e artık yazılmaz
k.ozellik("ram", True); assert bekle(app, lambda: any(z["dtype"] == "DRAM" for z in app.zone_info))
assert once == json.dumps([sorted(app.sel), app.layout, app.zone_modes, app.layout_groups], default=str)
```
- [ ] **Step 2:** Test `KeyError: 'ram'` ile kalır.
- [ ] **Step 3: Uygula.** `Baglanti.rescan`, `scan_devices` sonucundan kapalıyken `dtype == "DRAM"` olanları çıkarır (iki tarama yerinde de). RAM son renginde kalır; kartın açıklamasında yazar.
- [ ] **Step 4:** `ozellik_test`, `motor_test`, `gercek_pencere` geçer.
- [ ] **Step 5:** Commit: `RAM ışıkları kapatılabilir`

### Task 3: Soru ve kurulum köprüsü

**Files:**
- Modify: `studio/ayarlar.py` (`"pawnio_ram": None`), `studio/kopru.py`, `studio/uygulama.py` (`_start_background`: RAM modeli arka planda okunur)
- Test: `testler/pawnio_test.py`

**Interfaces:**
- Consumes: Görev 1'in üç işlevi, `Kopru.ozellik`
- Produces: `durum()["pawnio_sor"]: "" | "ilk" | "ram"`; `Kopru.pawnio() -> {"kurulu", "kuruluyor"}`; `Kopru.pawnio_yanit(ram, anakart, fan) -> dict`; `Kopru.pawnio_kur() -> dict` (`kur()` sonucu)

`pawnio_ram` ayarı: `None` = hiç sorulmadı; liste = son yanıt verildiğindeki RAM modeli.

| Sürücü | `pawnio_ram` | RAM modeli | Sonuç |
|---|---|---|---|
| kurulu | `None` | okundu | sorulmaz, model saklanır |
| yok | `None` | fark etmez | `"ilk"` |
| fark etmez | liste | aynı ya da okunamadı | sorulmaz |
| yok, ya da `ram` kapalı | liste | farklı | `"ram"` |
| kurulu ve `ram` açık | liste | farklı | sorulmaz, yeni model saklanır |

- [ ] **Step 1: Testi yaz.** Tablonun her satırı için bir `assert`; ayrıca:

```python
assert k.durum(True)["pawnio_sor"] == ""                       # telefona sorulmaz
k.durum(); assert k.durum()["pawnio_sor"] == "ilk"            # yanıtlanmadan soru kaybolmaz
k.pawnio_yanit(False, False, False); assert not kuruldu and {"ram", "fan"} <= set(app.s["kapali"])
k.pawnio_yanit(False, True, False);  assert kuruldu == 1 and "ram" in app.s["kapali"]
k.pawnio_yanit(True, False, True);   assert not {"ram", "fan"} & set(app.s["kapali"])
# iki istek aynı anda: winget bir kez çalışır
# kurulunca: açıksa fan süreci ve OpenRGB bir kez yeniden başlar; kurulamadıysa ikisine de dokunulmaz
```
- [ ] **Step 2:** `KeyError: 'pawnio_sor'` ile kalır.
- [ ] **Step 3: Uygula.** `pawnio_yanit` önce özellikleri ve modeli yazar, en az biri seçiliyse ve sürücü yoksa `pawnio_kur` çağırır. Kurulamazsa seçimler durur ve `{"hata"}` döner. Tek kilit ikinci kurulumu engeller.
- [ ] **Step 4:** `pawnio_test`, `ozellik_test`, `kopru_test` geçer.
- [ ] **Step 5:** Commit: `PawnIO gerekince sorulur ve kurulur`

### Task 4: Sayfalar

**Files:**
- Modify: `arayuz/kopru.js` (açılış sorusu, Wallpaper Engine sorusundan önce), `arayuz/sayfalar/sistem.js`, `arayuz/sayfalar/fan.js`, `studio/kopru.py` (`fan()` yanıtına `pawnio`)
- Test: `testler/gercek_pencere.py`

Soru penceresi (`"ilk"`):

> **Bilgisayarında bunlardan hangileri var?**
> ☐ Işıklı RAM  ☐ Anakart ışıkları ya da anakarta takılı ışıklı fanlar  ☐ Fan hızlarını buradan ayarlamak istiyorum
> Bunlar için PawnIO adlı küçük bir sürücü gerekir. Hiçbirini seçmezsen kurulmaz; sonradan Sistem > Özellikler'den kurabilirsin.
> [Sonra sor]  [Devam et]

`"ram"`: "RAM'in değişmiş. Yeni RAM'in ışıklı mı?" · [Sonra sor] [Işıksız] [Işıklı]. "Sonra sor" ve Esc hiçbir şey yazmaz, sonraki açılışta yeniden sorulur.

- [ ] **Step 1: Testi yaz.** Sahte `kurulu = False`: pencere çıkar, üç kutu işaretsizdir; "Devam et" sonrası pencere kapanır ve RAM ile Fan kutucukları kapalıdır. Özellikler kartında `[data-pawnio]` düğmesi vardır; `kurulu = True` olunca yoktur.
- [ ] **Step 2:** `gercek_pencere` kalır.
- [ ] **Step 3: Uygula.**
  - Kurulurken düğmeler kapalıdır ve "Kuruluyor…" yazar. Sonuç penceresi: kuruldu / bilgisayarı yeniden başlat / kurulamadı + [İndirme sayfasını aç].
  - Özellikler: RAM ışıkları ve Fan kontrolü satırlarının altında, sürücü yoksa ve özellik açıksa "PawnIO'yu kur".
  - Fan sayfası: fan çipi okunamadı hatasında, sürücü yoksa aynı düğme.
- [ ] **Step 4:** `gercek_pencere` geçer; soru penceresi Mor ve Aydınlık temada, dar pencerede ekran görüntüsüyle bakılır.
- [ ] **Step 5:** Commit: `PawnIO sorusu ve kur düğmeleri`

### Task 5: Kurulum ve belgeler

**Files:**
- Modify: `program/dosyalar/kurulum.py`, `program/dosyalar/KURULUM REHBERİ.txt`, `CHANGELOG.md`, `CLAUDE.md`

- [ ] **Step 1: Testi yaz** (`pawnio_test.py`): `kurulum._openrgb_path` ve `kurulum._winget_install` sahteyken `kurulum.install_openrgb()` yalnızca `OpenRGB.OpenRGB` ister.
- [ ] **Step 2:** `AttributeError: install_openrgb` ile kalır.
- [ ] **Step 3: Uygula.** `install_openrgb_pawnio` → `install_openrgb`; PawnIO satırları çıkar. `kaldirma.py` değişmez (kayıttaki kimliği zaten tanır). Rehberde PawnIO "gerekirse program sorup kurar" olur.
- [ ] **Step 4:** Bütün testler (üç grup aynı anda) → 0 kaldı.
- [ ] **Step 5:** Commit; bağımsız inceleme; push ve PR. Birleştirme İbrahim'e sorulur.

## Gerçek bilgisayarda bakılacak
PawnIO kurulduktan sonra OpenRGB'yi ve fan sürecini yeniden başlatmak yetiyor mu, testle anlaşılmaz. İbrahim'in bilgisayarında PawnIO 2.x çalışıyor; denemek için kaldırıp yeniden kurmak gerekir ve bu sırada RAM ışıkları ile fan kontrolü durur. **Yalnızca İbrahim onaylarsa** yapılır. Yapılmazsa kurulum sonrası pencerede "Işıklar ya da fanlar görünmezse bilgisayarı yeniden başlat" yazar.
