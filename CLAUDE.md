# RGB Studio: Claude için çalışma kuralları ve kod haritası

> Bu dosya her oturumda otomatik okunur. Amaç: **kodun tamamını bir daha okumamak.**
> Ayrıntılı proje geçmişi, donanım bilgisi ve öğrenilen dersler için `PROJE NOTLARI.md` dosyasına bak.

## Kullanımı az tutma kuralları (önce bunlar)
1. Kod `program/dosyalar/studio/` içinde 37 küçük dosyada. **Sadece işle ilgili dosyayı (ya da dosyaları) oku.**
   Aşağıdaki tablodan dosyayı bul. Dosya büyükse `grep -n "def _fonksiyon_adı"` ile yeri bulup yalnızca o aralığı oku.
2. Her dosyanın başındaki not, dosyanın ne yaptığını ve **hangi modüllere bağlı olduğunu** söyler. Başka dosyayı
   açmadan önce o notla ve `from .x import ...` satırlarıyla yetinmeyi dene.
3. Klasör düzeni (13.3): `program/` içinde yalnızca `RGB Studio.exe` (derlenir, git'te yok) ve `dosyalar/` durur; kod, ayarlar,
   loglar, runtime hep `program/dosyalar/` içinde (`APP_DIR`; exe'nin klasörü `ROOT_DIR`). Eski sürümler yalnızca git geçmişinde.
4. Testleri dosya dosya çalıştır: `python testler/testleri_calistir.py motor_test` (bütün takım ~1,5 dk).
   Hangi testin neye baktığı `testler/testleri_calistir.py` içindeki `TESTS` listesinde yazılı.
   Motor / App denetimi için `testler/sahte.py` (`kur`, `bekle`) kullan. HTML tarafını yalnızca `gercek_pencere` görür (gerçek pencere açar;
   sayfaların açıldığına ve JavaScript hatası olmadığına bakar): görünüş ve tıklamayı gerçek pencerede dene.
   Elle denemeden önce program tepsiden **tamamen kapatılmalı** (tek kopya: açık kalan eski kod bellekte çalışır).
5. Yeni dosya, taşınan fonksiyon ya da yeni bağımlılık olursa bu dosyayı ve dosyanın başındaki notu güncelle.
6. Arayüz metinleri ve kullanıcı mesajları **Türkçe**. Seçenek listeleri `tr_key` ile Türkçe alfabeye göre sıralı.
7. Sürüm numarasını elle artırma: main'e her birleştirmede `.github/workflows/surum.yml` `APP_VERSION`'ı
   (`studio/ayarlar.py`) gerekirse bir artırır, zip'i hazırlayıp GitHub Releases'a koyar; program açılışta oradan
   kendini günceller (`guncelleme.py`). `CHANGELOG.md` dosyasına satırı yine sen ekle. Zip'e `program/dosyalar/`ın tamamı girer.

## Genel yapı
- Python + HTML arayüz (pywebview / WebView2), Windows hedefli. Işıklar OpenRGB SDK (TCP 6742) ile, fanlar LibreHardwareMonitor
  (`HardwareMonitor` paketi) ile **ayrı bir süreçte** yönetiliyor.
- `program/dosyalar/rgb_studio.py` yalnızca **giriş noktası** (kurulum, kısayol ve otomatik başlatma bu dosyayı çalıştırır).
- **Arayüz:** `program/dosyalar/arayuz/`: `index.html`, `stil.css` (en üstte kullanıcının değiştirdiği değişkenler), `gorunum.js` (temayı sayfaya uygular: `gorunumYaz`; telefon sayfası da kullanır), `kopru.js` (kabuk ve
  ortak parçalar: `el`, `kart`, `aciklama`, `dugme`, `secenekler` (eşit genişlikte), `pencereAc`, `kaydirici`, `renkListesi`, `renkGirisi` (renk karesi) / `renkSec` (onaylı renk seçici penceresi; başlık verilirse şeffaflık da), `gizliPanel` (gizlenenler)...), `sayfalar/<ad>.html` + `.js`.
  Sayfa → `Kopru` (kopru.py) → `App` (uygulama.py; pencereyi bilmez) → motor. Olaylar `uiq` → `pencere.run` → sayfadaki `olay(ad, veri)`.
  Eski Tkinter arayüzü kaldırıldı (git geçmişinde: v13.23 ve öncesi). tkinter yalnızca pencere açılmadan önceki soru / hata kutularında
  (`baslat._kutu`, `kayit.report_crash`) ve `damlalik.py`'de kalır; `kurulum.py`'deki Tcl ayarı bu yüzden gerekli.
  Güncelleme zip'i paket kurmaz: pywebview yoksa `baslat._paket_kur` sorup kurar; pencere açılamazsa (`WebView2`) neden kutuda yazılır.
  Telefon kumandası (13.15): `studio/telefon.py` + `arayuz/telefon/` (`index.html`, `telefon.js`, `telefon.css`; `kopru.js` yüklemez, `stil.css` ve `gorunum.js` ortaktır; elle denenir). Tema `GET /` yanıtında sayfaya yazılır (`/*GORUNUM*/`), sonra yoklamayla (`durum`) güncellenir.
  Android uygulaması (13.21): `android/` (tek Activity'li WebView kabuğu, Gradle yok: `derle.sh`; `window.Kabuk`: `oku` / `yaz` / `bul` (son IP, ağ, sonra tünel) / `uyandir` / `evde(ip)` (telefon bilgisayarla aynı ağda mı) / `git` / `basaDon` / `surum`).
  `.github/workflows/kumanda.yml` derler ve imzalar (Secrets `KUMANDA_KEYSTORE`, `KUMANDA_KEYSTORE_PASS`; asıl anahtar `android/imza.*`, git'te yok); çıkan APK elle
  `arayuz/telefon/rgb-studio.apk` yapılır. Uygulama değişince `versionCode` ile `telefon.js` `KABUK_SURUM` birlikte artar.
  Sayfaya yazı `el()` / `textContent` ile yazılır (cihaz adı HTML sayılmaz). HTML tarafı testte görünmez, gerçek pencerede dene.
  Ayrıca eski tek dosya düzeniyle uyumu sağlar: `import rgb_studio as r` ile bütün adlara ulaşılır ve
  `r.AD = değer` o adı kullanan bütün `studio` modüllerine yazılır (testler buna güvenir).
- İş parçacıkları: **ana (pencere)**, **olay döngüsü** (`pencere.run` içindeki `loop`), **motor** (`Motor._engine`, ayar `fps`: 30 / 60 / 144 / 165 / 244, varsayılan 144; `self.engine_fps` ve `self.dev_fps` gerçek hız), her cihaz için bir **`Lane`**,
  **ses analizi** (`AudioAnalyzer._run`), **OpenRGB bekçisi** (`App._launcher`), **çakışma izleyici**
  (`App._conflict_watch`), **ses çıkışı + kulaklık dinleyici** (`OUTPUTS._watch` / `_listen`), **donma bekçisi** (`enable_crash_diagnostics`), tek kopya sunucusu.
- İletişim: arayüz → motor `self.cmds` kuyruğu + ortak alanlar `self.lock` altında; motor → arayüz
  `self.uiq` kuyruğu (`pencere.run` boşaltır). `self.wake` (Event) motoru hemen uyandırır.
- Kurulum / kaldırma: `program/dosyalar/kurulum.py` (Kurulum.bat) kurduklarını `kurulum_kaydi.json`'a yazar
  (`record`: python, winget, packages); `program/dosyalar/kaldirma.py` (Kaldir.bat, Sistem > Programı kaldır) tersi sırayla kaldırır.
  `rgb_studio_exe.ico` BMP biçimli ikondur: csc.exe PNG'li `rgb_studio.ico`'yu okuyamaz (`ensure_launcher_exe`).
  Zip: `RGB Studio/dosyalar/` (= `program/dosyalar/`) + ana klasörde `Kurulum.bat` (dosyalar'dakini çağırır) ve `rgb_studio.py`
  (= `eski_duzen.py`: 13.3 öncesi kurulumun güncelleyicisi / exe'si / görevi onu açar; ayarları taşır, asıl programı açar).
  İkisini de program açılınca siler (`sistem.startup_setup` → `guncelleme.clean_old_layout`; exe ve görev yenilendiyse).
- Ayarlar: `program/dosyalar/rgb_studio_ayarlar.json` (`load_settings` / `save_settings`, `DEFAULTS`, `SETTINGS_VERSION = 5`).

## Dosya haritası (`program/dosyalar/studio/`)
Bağımlılık sırası yukarıdan aşağıya: bir dosya yalnızca tabloda kendinden önce gelenleri içe aktarır.

| Dosya | Satır | İçerik | Önemli adlar |
|---|---|---|---|
| `temel.py` | 41 | Renk yardımcıları | `clamp`, `hsv`, `mix`, `scale`, `add`, `BLACK`, `WHITE` |
| `efektler.py` | 1200 | Işık efektleri | `Effect` (`setup(n)`, `frame(t, dt, p)` → n adet (r,g,b); `colors` = kaç renk: 0 / 1 / 2 / `PALET`), `palette`, `pal`, `EFFECTS`, `color_badge` (Modlar listesindeki işaret) |
| `ses.py` | 342 | Ses yakalama ve analiz | `open_capture`, `AudioAnalyzer` (FFT, bas/tiz vuruşu), `THR_STEPS`, `FOCUS`, tekil `AUDIO` |
| `sarki_modlari.py` | 495 | Şarkı modları | `MusicEffect` (`self.audio(p)`), `MUSIC_EFFECTS`, `ALL_EFFECTS` |
| `ham_girdi.py` | 429 | Windows Raw Input (ayrı iş parçacığı, ileti penceresi) | `RAW` (`start(on_down, on_up, on_diag)`, `devices`, `on_dev(cihaz, kimlik, basıldı)`: klavye / fare olayının cihazı, `on_key(vk, basıldı)`: her klavye olayı), `input_devices` (takılı klavyeler / fareler, ürün adıyla), `path_id` (cihaz kimliği "VVVV:PPPP"), `boot_kinds` (cihaz gerçekte klavye mi fare mi: USB açılış protokolü, kayıt defterinden), `HidFilter` (HID raporu → basış, gürültülü cihazı atlar), `hid_name` / `hid_label` ("hid:VID:PID:SAYFA:rapor") |
| `dpi.py` | 142 | Fare DPI kademeleri (13.8; yalnızca ctypes, protokol rivalcfg'den) | `MICE` (desteklenen fareler: komut, bayt tablosu, en çok kademe; şimdilik Rival 5), `clean_dpi` (ayar `dpi`), `packet`, `write(cihaz, kademeler, seçili, save)` (üretici HID arayüzüne çıkış raporu), `open_buttons(cihaz)` / `buttons_packet` (13.9: kapalı ek düğmeler F13–F15 olur; köprüde `fare_dugme_ac`), `hid_path(parça)` (HID aygıtının yolu; `ses_cikis` de kullanır), `_send`, `next_level(ayarlar)` (`KEYS.dpi`: "DPI değiştir" tuş eylemi `{"t": "dpi"}`); köprüde `dpi_kaydet`, sayfada Tuşlar > DPI sekmesi |
| `medya.py` | 98 | Medya komutu (13.20; yalnızca ctypes, WinRT): odakta olmayan çalara da gider | `session`, `status`, `send(code, native)` (`native`: aygıt tuşu Windows'a zaten iletmişse ikinci kez basmaz); `tuslar._media` kullanır, olmazsa WM_APPCOMMAND |
| `tuslar.py` | 570 | Tuş atamaları ve makrolar (13.5; yalnızca ctypes) | tekil `KEYS` (`KeyMap`: `configure(ayar)`, `needed()`, kanca süzgeçleri `keyboard(msg, data)` / `mouse(msg, data)` → True = basışı yut, `event(kimlik, basıldı)`, `pick_profile`, `record_start` / `record_stop`; testler `send` / `launch` / `app` alanlarını değiştirir), `clean_keys` (ayar doğrulama), `canon_key` (durum raporu gönderen düğmenin sabit kimliği: Rival 5 DPI düğmesi, `_STATUS`), `girdi_turleri` (SendInput yapıları), `send_key` (SendInput; medya / ses tuşları kabuğa WM_APPCOMMAND olarak: `_APPCMD`), `key_id`, `key_labels`, `LAYOUTS` / `set_layout` / `layout_iso` (13.21: klavye düzeni, ayar `kb_layout`; köprüde `klavye_duzeni`, ışık yerleri `ayarlar.matrix_columns`, LED adı `tepkiler.led_label`), `foreground_exe`, `KEY_MEDIA`, `MACRO_MODES`. Kimlikler: `sc:1E` (tarama kodu), `vk:B3`, `mouse:x1`, `wheel:up`, `hid:…` (cihaz düğmesi: yutulamaz, `KEYS.hid`). Ayar `keys`. 13.6: cihaza özel atama (profilde `dev`; **yutulan basışın Raw Input iletisi hiç gelmez**, cihaz oradan öğrenilemez: `owner` F13–F24'te atamanın cihazını, ötekilerde türünün takılı tek cihazını verir; belli değilse tuş yutulmaz, atama `KEYS.raw`'dan çalışır, 13.23), tanılamayla eklenen tuşlar (`extra`), `detect_start` / `detect_stop` / `seen`, `need_raw()`; köprüde `tus_tani` / `tus_tani_durum`. 13.7: kancaya gelmeyen düğme Raw Input'tan çalışır (`{"t": "raw"}`, `hook_at`), `HID_GAP`, `trace` / köprüde `tus_kayit` (loglar/tus_atama_*.txt), eklenen tuşta `dev` / `x` / `y` (sayfada `ekKareleri`: çizimde sürüklenen kare). Kanca `tepkiler.InputHooks.start` içinde `win32_event_filter` ile bağlanır; köprüde `Kopru.tuslar` / `tuslar_kaydet` / `makro_kayit` / `program_sec`, sayfa `arayuz/sayfalar/tuslar.js` |
| `tepkiler.py` | 610 | Klavye/fare tepkileri | `KB_REACTIONS`, `MOUSE_REACTIONS`, `key_candidates`, `mouse_led_for`, `InputHooks`, tekil `INPUT`, `read_lock_keys`, `ripple_overlay`, `row_overlay` (yatay dalga, `KB_ROW`), `react_color` (tepki rengi modun renginden ayrışır, 13.10), `_wave` (cephe + iz, 13.11), `REPEAT_GAP` / `react_held` (otomatik tekrar yeni tepki saymaz), ayar `react_light` (klavye / fare tuş ışığı rengi; köprüde `tepki_isik`), `INPUT._watch` (duran dinleyiciyi yeniden kurar; `drain` çağırır), `INPUT._raw_key` (klavye Raw Input'a kayıtlı + pencere görünürken Windows klavye kancasını çağırmaz: kancanın görmediği basış `RAW.on_key`'den aynı `on_press` / `on_release` yoluna girer, 13.12), kısayollar: `HOTKEY_ACTIONS`, `hotkey_name`, `hotkey_label`, `INPUT.key_down/key_up` (`set_hotkeys`, `start_capture`, `start_raw` / `need_raw`, tanı `note` / `diag`) |
| `ayarlar.py` | 275 | Ayarlar, sürüm, cihaz tarama | `APP_DIR` (dosyalar/), `ROOT_DIR` (exe'nin klasörü), `SETTINGS_FILE`, `DEFAULTS`, `load_settings` (bozuksa `.yedek`), `save_settings` (geçici dosya + `os.replace`), `APP_VERSION`, `tr_key`, `to_hex`, `reorder`, `scan_devices`, `signature` |
| `tema.py` | 132 | Temalar (13.19: HTML arayüzün bütün görünümü temada saklanır) | `BUILTIN_THEMES`, `THEME_KEYS` (10 renk, `#rrggbb` / `#rrggbbaa`), `THEME_OPTS`, `UI_NUMS` (köşe, görünürlük, bulanıklık), `UI_CHOICES` (animasyonlar, arka plan; görünümleri `stil.css` sonunda, yazıları `sayfalar/tema.js`'te), `theme_full` (doğrular, tamamlar, eski temayı çevirir), `upgrade_settings` (eski `ui_*` ayarları → tema), `theme_to_code` / `theme_from_text` (paylaşma) |
| `yazitipi.py` | 81 | Yazı tipleri (13.19; `ayarlar`, `tema`'ya bağlı) | `liste`, `kurulu` (GDI), `ekle` (dosyayı `arayuz/fontlar/`a kopyalar; git'te yok), `eklenenler` ({ad: sayfa adresi}) |
| `fan.py` | 351 | Fan kontrolü | `FAN_MODES`, `FAN_PRESETS`, `PANIC_TEMP`, `fan_target` (hedef %), `read_hardware`, `fan_worker` (**ayrı süreç**), `FanManager` (`follow`: açılışta kayıtlı ayarı uygular, süreci açık tutar), tekil `FAN`, `is_admin` |
| `kayit.py` | 162 | Loglar, çökme kaydı, kapanış | `LOG_DIR`, `write_log`, `gunluk` (14.0: loglar/calisma.log, ne zaman / neden açılıp kapandı), `report_crash`, `enable_crash_diagnostics`, `shutdown_process`, `APP_HOLDER` |
| `duvar.py` | 158 | Wallpaper Engine arka planı (13.17; bağımlılığı yok) | `steam_klasorleri` (kayıt defteri + `libraryfolders.vdf` → `workshop/content/431960`), `liste` ({kimlik: ad, tur, dosya, onizleme}; yalnızca video + scene, dosya adı klasörün dışına çıkamaz), `adres(kimlik, "dosya" \| "onizleme")` (127.0.0.1'e açık Range destekli sunucu: sayfa http'den açıldığı için file:// yükleyemez); köprüde `duvar_kagitlari`, temada `arkaplan = "we"` + `duvar`, sayfada `arkaplanYaz(ad, duvar)` (`#we-arka`) ve Tema sayfası `duvarSec` |
| `uzak.py` | 187 | Ev dışından erişim (13.23; `ayarlar`, `kayit`'a bağlı): Cloudflare quick tunnel | `Tunel(port, not)` (`adres`, `durum`, `kapat`; `cloudflared`'ı `runtime/`a indirir: `SURUM` + `OZET` birlikte değişir, düşen tüneli yeniden kurar), `imzala` (ntfy.sh'a bırakılan "adres\|zaman\|HMAC" notu; telefonda `MainActivity.notuCoz`), `yeni_not`; ayarlar `phone_tunnel`, `phone_note`; köprüde `telefon_uzak` |
| `telefon.py` | 407 | Telefon kumandası (13.15): LAN'daki telefonun tarayıcısı için küçük HTTP sunucusu (`ayarlar`, `duvar`, `kayit`, `uzak`, `yazitipi`'ne bağlı) | `Telefon` (`baslat`, `durdur`, `kod_uret`: 6 haneli tek kullanımlık kod, `unut`, `ad_degistir`), `adresler` (yalnızca IP'ler, ayar `phone_host`; `pc.local` 13.21'de kaldırıldı: telefonlar çözemiyor), `mac_adresi` (`GET /adres`: uygulama bilgisayarı tanır ve uyandırır), `PORT` (46771), `IZINLI` (beyaz liste: `durum guc isiklar mod_uygula palet kaydirici renk_gecis sema_yukle fan fan_ayar sec bilgisayar girdi ekranlar oyuna_don`; `EVDE`: tünelden çalışmayanlar; cihaz listesi `isiklar()["bolgeler"]`), `ozel_ag`, `yerel_ip`, `guvenlik_duvari`, `qr` (13.16: kitaplıksız QR, sürüm 3-L, en çok 53 bayt; Sistem kartı tuvale çizer, adres sonundaki `#kod` telefonda kendiliğinden eşleşir); `GET /` + `arayuz/telefon/*` + `/stil.css`, `/gorunum.js`, `/fontlar/*`, `/duvar/<anahtar>/…` (`duvar.DosyaIstegi`), `POST /esles`, `POST /api/<ad>` (başlık `X-Anahtar`; ayarda `phone_tokens` yalnızca SHA-256 özeti), UDP "rgbstudio?" ile bulma; 13.23 `uzak_ac` / `uzak_kapat`: yalnızca 127.0.0.1'e açık ikinci sunucu (`server.uzak`: eşleşme yok, `/adres` anahtar ister), tünel ona bağlanır |
| `fare.py` | 190 | Telefondan fare ve klavye (14.2; `tuslar`'a bağlı, yalnızca ctypes) | `Fare` (`isle(olaylar)`: olay biçimleri dosyanın başında; telefon `BIRAK_SN` susarsa basılı düğme bırakılır, `oyuna_don`), `ekranlar` (önce ana ekran), `tam_ekran_mi`, `one_getir`, `TUSLAR`; köprüde `girdi` / `oyuna_don` / `ekranlar`, izin ayarı `phone_mouse`; telefonda `telefon.js` `girdi()` (aynı anda tek istek, hareketler birleşir), sayfalar `sayfaAc` |
| `gorev_cubugu.py` | 180 | Görev çubuğu sayfası: TranslucentTB'nin taşınabilir zip'i `dosyalar/translucenttb/`da (GPL: LICENSE.md + KAYNAK.txt; sürüm değişince `SURUM` ve KAYNAK.txt), `hazirla` onu `runtime/TranslucentTB`ye açar; `settings.json`'ı (BOM + ilk satır yorumu ve bilinmeyen anahtarlar korunur, program dosyayı izler) | `durum`, `yaz`, `temizle` (sayfadan gelen ayarı doğrular), `baslat` (Store kopyası açıksa kapatır), `kapat`; ayar `ttb_auto` (açıkken RGB Studio ile açılıp kapanır) |
| `damlalik.py` | 69 | Ekrandan renk alma (13.20): ayrı süreç, seçilen rengi yazdırır; `sistem.ekrandan_renk` çalıştırır | (tek başına çalışır) |
| `ses_cikis.py` | 275 | Ses çıkışı önceliği: varsayılan Windows ses çıkışını sıradaki ilk kullanılabilir cihaza alır | tekil `OUTPUTS` (`start(get_s, on_change)`, `refresh`, `step`, `view` = arayüz için son durum, `head_on`), arayüz için `audio_rows(s, view)` / `audio_move` / `audio_hide`, `pick_speaker`, `list_speakers` (kayıt defteri), `default_speaker_id`, `set_default_speaker` (IPolicyConfig), `headset_path`, `HEADSET_ON` / `HEADSET_OFF` (Arctis Nova 4 alıcısı dinlenir; açılışta `_ask` tek bir `HEADSET_ASK` durum sorgusu yazar); ayarlar `audio_auto`, `audio_order`, `audio_hidden`, `audio_names`; iş parçacıkları ayarları yalnızca okur, geçişten sonra `AUDIO.rebind` |
| `guncelleme.py` | 247 | Otomatik güncelleme | `check_latest` → (sürüm, zip, notlar), `find` (bulunca `update_found`, App notları gösterir), `install_async`, `whats_new` (güncellemeden sonra notlar), `install`, `is_dev_copy` (rgb_studio.py ile açılmadıysa, ör. testlerde, güncellemez); `install` o anki sürümü `yedek/`e alır, `drop_backup` açılışta siler (yüklenemezse `rgb_studio.py` yedeği geri koyar); `migrate_old_layout` / `clean_old_layout` (13.3 öncesi düzenden taşıma, `OLD_STATE` / `OLD_CODE` / `STUBS`) |
| `sistem.py` | 647 | Sistem otomasyonu | `missing_packages`, `pip_install`, `relaunch`, `MAIN_SCRIPT`, `server_up`, `find_openrgb`, `launch_openrgb`, `stop_openrgb`, `CONFLICT_APPS`, `find_conflicts`, `close_processes`, `raise_priority`, `set_autostart` (HKCU Run "RGB Studio" + tetikleyicisiz yönetici görevi), `migrate_autostart`, `ensure_launcher_exe` (csc.exe ile `ROOT_DIR`'e `RGB Studio.exe`; `dosyalar/rgb_studio.py`'yi açar), `startup_setup`, `restart_as_admin`, `claim_single_instance` |
| `ikon.py` | 205 | İkon ve kısayol | `ICON_B64`, `set_app_id`, `load_icon_image`, `tepsiyi_goster` (14.0: simge eklenene kadar dener; pystray hatayı yok sayar), `create_shortcut` |
| `yerlesim.py` | 250 | Yerleşim hesapları (sahne en az 1000×620; `SCENE` = şu anki boyut, `set_scene_size`, ayar `scene_size`, `Kopru.alan`) | `FPS`, `FLOWS`, `DIRECTIONS`, `default_layout`, `linear_u`, `fan_layout`, `custom_positions`, `led_positions`, `projector` |
| `kanal.py` | 109 | OpenRGB cihaz kanalları | `_send_pkt`, `_ping`, `pack_leds`, `Lane`, `rgb_of` |
| `sahne.py` | 119 | Kaydırıcı hesapları, sahnedeki noktalar | `SLIDER_INFO`, `SLIDER_MAX` / `set_slider_max` (kaydırıcıların en büyük `speed_ms` / `bright` / `intensity_ms` ve en küçük `speed_min_ms` / `bright_min` / `intensity_min_ms` ucu), `intensity_tau`, `speed_from_pct`, `bright_from_pct`, `dot_radius`, `fit_dots` (noktaları kutuya sığdırır) |
| `modlar.py` | 205 | Mod yönetimi (App mixin'i) | `Modlar`: anahtar `b:<ad>[\|Bas/Tiz]` / `c:<id>`, `_mode_cls`, `_apply_mode`, `_next_mode`, `_target_key`, kendi modların `_add/_update/_remove_custom_mode`, `_mode_own`, `_sync_zone_ov` |
| `isik_ayar.py` | 148 | Palet, kaydırıcılar, tepkiler, kısayollar, kilit tuşları (App mixin'i) | `IsikAyarlari`: `_sync_palette`, `_set_sliders(speed, bright, intensity)` (%), `_set_slider_max`, `_set_reaction`, `_add_hotkey(keys, action, index)`, `_save_key_diag` → loglar/tus_tani_*.txt, `_update_lock_info`, `_show_lock_leds` |
| `duzen.py` | 214 | Akış / yön, gruplar, şemalar, taşıma (App mixin'i) | `Duzen`: `_set_flow`, `_set_direction`, `_make_group`, `_save_groups`, `_store_preset` / `_load_preset`, `_move_boxes`, `_layout_tool`, `_move_center`, `_set_custom_pos`, `_merge_old_presets` (12.5 öncesi ayrı Önizleme listeleri) |
| `reklam.py` | 19 | Reklam alanları (Project Ads, şimdilik test) | `TEST_ADS` (kart: title/text/image/link), `ads_enabled` (`dev_ads` açık ve `license_key` yok) |
| `baglanti.py` | 150 | Motorun OpenRGB bağlantısı (yalnızca motor iş parçacığı) | `Baglanti`: `step` (bağlan, komutlar, tarama, kopma), `rescan`, `load` (cihaz arabelleği), `send` (kanallara yollar), `ver` (artınca hedefler yeniden kurulur) |
| `motor.py` | 552 | Motor | `Motor`: `_build_targets`, `_engine` (döngü); adımları `_frame_settings` (ayar kopyası `c`), `_zone_params`, `_read_inputs` / `_change_colors`, `_shared_frames`, `_render`, `_draw_reactions`, `_draw_locks` |
| `uygulama.py` | 518 | `App` sınıfı | `App(Modlar, IsikAyarlari, Duzen, Motor)`: `__init__` (ayarları okur), `_start_background`, cihaz listesi (`_on_devices`, `_select_many`, `_zone_live`), tepsi (`TRAY_ITEMS`, `_tray_menu`, `_tray_action`), `_launcher`, `_conflict_watch`, OpenRGB yeniden başlatma, kullanıcı temaları, `FIELDS` + `_collect_settings` (bellekteki ayarların tek yazıldığı yer) / `_save_now` / `_autosave`, `_quit`, `PAGES` (sayfa listesi) |
| `baslat.py` | 131 | Başlatma | `main` (yönetici → tek kopya → `_run`: App + pencere), `_paket_kur`, `kill_other_instances` (tek kopya portunu tutan süreci kapatır; ada bakılmaz ki testler gerçek programı kapatmasın), `replace_old_version` |
| `kopru.py` | 1394 | Arayüzün Python tarafı | `Kopru(app)`: sayfadaki JS'in çağırdığı yöntemler, sayfa sayfa bölümlü (kabuk `durum` / `guc` / `ayar`; `ses*`, `sunucu*`, `fan*`, `cihaz*` / `bolge_*`, `sistem`, Tema sayfası: `temalar` / `tema_*` / `font_ekle` (`_gorunum`: kullanılan temanın CSS değerleri + arka plan, `gorunum.js` `gorunumYaz`), Işıklar: `isiklar` (bütün durum), `sahne` + `_kare` (canlı renkler), `mod_*`, `grup*`, `sema_*`, `kisayol_*`, `kilit*`, `led_*`); yalnızca JSON değer alır / döndürür, çoğu Işıklar işi yeni `isiklar()` durumunu döndürür, hata `{"hata": metin}`; `telefon*` (Sistem kartı: aç / kapat, kod, unut; olay `pencere.olay_js("telefon")`); alt çizgisiz her yöntem sayfaya açıktır. Onay sayfadaki pencerede sorulur (`onayla`). `CSS_VARS` |
| `pencere.py` | 177 | Programın penceresi (pywebview / WebView2) | `run(app)` (ana iş parçacığı; `uiq`'yu boşaltır: cihazlar, güncelleme, tepsi; Işıklar açıkken saniyede en çok 60 kez `kare(...)` yollar; `LOAD_TIMEOUT`), `olay_js(kind, data)` (uiq olayı → sayfadaki `olay(ad, veri)`) |

`App` mixin'lerden oluşur: bir yöntem `self` üzerinden ötekinin yöntemini çağırır; bu içe aktarmada görünmez, `grep -n "def _yöntem" program/dosyalar/studio/*.py`.

## Sık yapılan işler: nereye bakılır
- **Yeni ışık efekti:** `efektler.py`: `Effect`'ten türet, `name` ver, `frame(t, dt, p)` yaz, `EFFECTS`'e ekle; p.c1 / p.c2 / palette(p) kullanıyorsa dosyanın sonundaki `_COLOR_COUNT`'a (şarkı modunda `sarki_modlari.py` sonundaki `colors` atamasına) ekle.
- **Yeni şarkı modu:** `sarki_modlari.py`: `MusicEffect`'ten türet, `a = self.audio(p)`
  (`level`, `bass`, `mid`, `treble`, `bands`, `beat`, `beats`), `MUSIC_EFFECTS`'e ekle.
- **Yeni ayar:** `ayarlar.py` `DEFAULTS` → App alanında tutulacaksa `uygulama.py` `__init__`'te oku ve adını `App.FIELDS`'e ekle
  (değiştiren kod yalnızca alanı değiştirir, `_autosave` yazar); tutulmayacaksa `Kopru` yönteminde `self.s`'e yaz. Motor okuyacaksa `motor.py` `_frame_settings`'e ekle.
- **Bir sayfaya kart / düğme:** `arayuz/sayfalar/<ad>.html` + `.js`; düğme `dugme()`, eşit düğme dizisi `secenekler()`; Python işi gerekiyorsa `Kopru`'ya yöntem.
- **Yeni sayfa:** `uygulama.PAGES`'e satır + `sayfalar/<ad>.html` ve `.js` (`sayfalar.<ad> = { ac(kok), olay(ad, veri), kapat() }`).
- **Renk değiştir (12.14):** `motor.py` `_color_scope(targets, INPUT.hotkey_src)` (tuşun cihazı + grubu, yoksa None = hepsi) ve
  `self.hue_shift` {bölge: (kendi renkli modda, palet modunda)}; çıkan kare `temel.hue_rotate` ile döndürülür. Kapsam yokken palet modları eskisi gibi tepki renk listesinden renk alır.
- **Cihaza özel mod:** `zone_ov[z] = (anahtar, sınıf, odak, duy., eşik, kendi ayarları)`; kendi modunun renk/hız/parlaklık/yoğunluğu motorda `ov_own`.
- **Fan davranışı:** `fan.py` `fan_target` ve `fan_worker`; arayüzü `Kopru.fan*` ve `sayfalar/fan.js`.
- **Seçili cihaza özel mod:** seçim `App.layout_multi` (`Kopru.sec`), `zone_modes` → `_sync_zone_ov` → motor `zone_ov` (her mod kendi örneğiyle hesaplanır).
- **Cihaz yerleşimi / yön:** `yerlesim.py` ve `motor.py` `_build_targets`.
- **Sağ tuş menüsü (sahnede):** `sayfalar/isiklar.js`, `menuAc`.

## Bilinmesi gerekenler (tuzaklar)
- Windows'ta `Event.wait` / `sleep` ~15,6 ms adımlarla uyanır: motor `timeBeginPeriod(1)` çağırır ve kare son tarihini (`next_frame`) biriktirerek bekler. Yeni bir zamanlı döngü yazarsan aynısını yap, yoksa hedef hızın çok altında kalır (12.19: 50 isteyen döngü 33'teydi).
- Testler `import rgb_studio as r` ile yükler ve `r.SETTINGS_FILE`, `r.FAN`, `r.AUDIO`, `r.LOG_DIR`,
  `r._force_exit_later` gibi adları değiştirerek sahte hâle getirir. Bu, `rgb_studio.py`'deki uyum katmanı
  sayesinde çalışır. Bir adı yeniden adlandırırken testlerde de ara.
- `fan_worker` Windows'ta `spawn` ile ayrı süreçte açılır.
- Sahnede cihaz seçiliyken Modlar listesi seçililerin modunu hedefler: `_target_key()` (karışıksa None).
- Grup değiştiren kod `_save_groups` üzerinden geçmeli.
- Kilit tuşu durumu: `INPUT.lock_key_press/_release` (pynput kancası) izler, `INPUT.locks(okunan)` motorun kullandığı değer;
  `read_lock_keys` yalnızca henüz basılmamış tuşun ilk durumunu verir (`INPUT.lock_base`). Yanıp sönme `INPUT.lock_flash`.
- Klavye, kilit açıkken kendi göstergesiyle rengimizi ezer (Apex 5; uygulamada doğru, klavyede yanlış görünür): `tepkiler.LOCK_LIGHTS` (motor her karede `update`) `ham_girdi.set_indicators` ile göstergeyi söndürür, kapanışta geri verir (13.23).
- Kilit LED'leri: `scan_devices` her bölgeye `lock_leds` ({"caps": [sıra, ...]}) koyar (`tepkiler.lock_led_map`).
- Kısayol tuşları: ayar `hotkeys` = [{"keys": [...], "action": "mode"|"color"}]; INPUT tetikleyince `("hotkey", eylem)` olayı motorda "Mod değiştir" / "Renk değiştir" tepkisi gibi işlenir. Sol fare tuşu atanamaz. `color_switch` ("list" / "random") Renk değiştir'in tepki renklerinden mi rastgele mi geçeceğini seçer (motor, `react_idx`). Renk değiştir `color_seq`'i (8 renk) yazar; cihaza özel kendi renkli modlar da onu kullanır, `_sync_palette` sıfırlar. Fare düğmeleri hem pynput hem Raw Input'tan gelir; `down` kümesi çifti engeller. Raw Input yalnızca kısayol penceresinde ya da kısayolda fare / HID tuşu varken açılır (fare hareketi başına ileti).

## Test durumu (2026-12-19: Windows'ta 17 testin hepsi geçiyor, ~1,5 dk)
- `sahte.py` korumaları: gerçek Başlangıç kaydı / görev / exe, tepsi simgesi ve fan süreci devre dışı, hata olunca süreç hemen kapanır, ayar ve loglar geçici klasörde.
  Yeni test App'i başka yoldan başlatıyorsa `_startup_setup`'ı kapat: yoksa test kopyası kendini Windows başlangıcına yazar.
- `motor_test` içinde basışları art arda doğrudan `INPUT.key_down` ile veriyorsan motorun işlemesini bekle (yoksa sayaçlar bir adım kayar).
- `klasor_duzeni_test`: eski düzenden taşıma, temizlik (başkasının aynı adlı dosyasına dokunmaz), güncelleme yedeği, yedeğe geri dönüş. Gerçek exe / görev / kısayol yenilemesi testte yok.
- Tek kopya testleri (`stuck_test`, `sys_test`, `instance_old_test`, `rgb_studio_zombi.py`) 46770 test portunu kullanır; gerçek port (46769) açık duran programa aittir. `stuck_test` için `psutil` kurulu olmalı.
