# RGB Studio: Claude için çalışma kuralları ve kod haritası

> Bu dosya her oturumda otomatik okunur. Amaç: **kodun tamamını bir daha okumamak.**
> Ayrıntılı proje geçmişi, donanım bilgisi ve öğrenilen dersler için `PROJE NOTLARI.md` dosyasına bak.

## Kullanımı az tutma kuralları (önce bunlar)
1. Kod `program/dosyalar/studio/` içinde 30 küçük dosyada. **Sadece işle ilgili dosyayı (ya da dosyaları) oku.**
   Aşağıdaki tablodan dosyayı bul. Dosya büyükse `grep -n "def _fonksiyon_adı"` ile yeri bulup yalnızca o aralığı oku.
2. Her dosyanın başındaki not, dosyanın ne yaptığını ve **hangi modüllere bağlı olduğunu** söyler. Başka dosyayı
   açmadan önce o notla ve `from .x import ...` satırlarıyla yetinmeyi dene.
3. Klasör düzeni (13.3): `program/` içinde yalnızca `RGB Studio.exe` (derlenir, git'te yok) ve `dosyalar/` durur; kod, ayarlar,
   loglar, runtime hep `program/dosyalar/` içinde (`APP_DIR`; exe'nin klasörü `ROOT_DIR`). Eski sürümler yalnızca git geçmişinde.
4. Testleri dosya dosya çalıştır: `python testler/testleri_calistir.py v15_fan` (bütün takım ~2 dk).
   Hangi testin neye baktığı `testler/testleri_calistir.py` içindeki `TESTS` listesinde yazılı.
   Boyut / yerleşim / tıklama hatası sahte Tk'de (`stricttk`) GÖRÜNMEZ: `testler/gercek_*.py` gibi gerçek pencereli,
   doğrudan o parçayı açan bir test yaz (örnek `gercek_renk_secici.py`), önce eski kodla kaldığını gör.
   Elle denemeden önce program tepsiden **tamamen kapatılmalı** (tek kopya: açık kalan eski kod bellekte çalışır).
5. Yeni dosya, taşınan fonksiyon ya da yeni bağımlılık olursa bu dosyayı ve dosyanın başındaki notu güncelle.
6. Arayüz metinleri ve kullanıcı mesajları **Türkçe**. Seçenek listeleri `tr_key` ile Türkçe alfabeye göre sıralı.
7. Sürüm numarasını elle artırma: main'e her birleştirmede `.github/workflows/surum.yml` `APP_VERSION`'ı
   (`studio/ayarlar.py`) gerekirse bir artırır, zip'i hazırlayıp GitHub Releases'a koyar; program açılışta oradan
   kendini günceller (`guncelleme.py`). `CHANGELOG.md` dosyasına satırı yine sen ekle. Zip'e `program/dosyalar/`ın tamamı girer.

## Genel yapı
- Python + Tkinter, Windows hedefli. Işıklar OpenRGB SDK (TCP 6742) ile, fanlar LibreHardwareMonitor
  (`HardwareMonitor` paketi) ile **ayrı bir süreçte** yönetiliyor.
- `program/dosyalar/rgb_studio.py` yalnızca **giriş noktası** (kurulum, kısayol ve otomatik başlatma bu dosyayı çalıştırır).
- **İki arayüz var (tasarım: `docs/superpowers/specs/2026-12-07-html-arayuz-design.md`):** yeni HTML arayüzü (13.0'dan beri
  varsayılan; `program/dosyalar/arayuz/`: `index.html`, `stil.css` (en üstte kullanıcının değiştirdiği değişkenler), `kopru.js` (kabuk ve
  ortak parçalar: `el`, `dugme`, `secenekler` (eşit genişlikte), `pencereAc`, `kaydirici`, `renkListesi`, `renkGirisi` (renk karesi) / `renkSec` (onaylı renk seçici penceresi; başlık verilirse şeffaflık da), `gizliPanel` (gizlenenler)...), `sayfalar/<ad>.html` + `.js`) ve eski Tkinter arayüzü
  (`sayfa_*.py`, ayar `new_ui` kapalıysa). Aynı anda yalnızca biri açılır: `baslat.use_new_ui`. Yeni arayüzde `App.headless()`
  bir `TksizApp` kurar (`uygulama.py` sonu): sayfa mixin'lerinin MANTIĞI aynen kullanılır, çizim yöntemleri (`_render_*`, `_pv_refresh`...)
  boştur, widget'lar `_Yok` (her çağrıyı yutan boş nesne), `root.after` bir zamanlayıcıdır. Yeni bir `_render_x` / widget özniteliği
  eklersen `TksizApp`'e de ekle (yoksa yeni arayüzde AttributeError; `yeni_arayuz_motor_test` Kopru'yu sahte cihazlarla dener).
  `Motor._tick` çalışmaz; olayları `pencere.run` iletir. Açılamazsa `baslat._run_new_ui` ayarı kapatıp eski arayüzle yeniden açar.
  Yeni arayüzde gruplar / şemalar hep ortaktır (`split_groups` kapatılır), Önizleme + Yerleşim + Ayarlar tek "Işıklar" sayfasıdır.
  Telefon kumandası (13.15): `studio/telefon.py` + `arayuz/telefon/` (`index.html`, `telefon.js`, `telefon.css`; `kopru.js` yüklemez, yalnızca `stil.css` değişkenleri; elle denenir).
  Android uygulaması (13.21): `android/` (tek Activity'li WebView kabuğu, Gradle yok: `derle.sh`; `window.Kabuk`: `oku` / `yaz` / `bul` (son IP, ağ, sonra tünel) / `uyandir` / `git` / `basaDon` / `surum`).
  `.github/workflows/kumanda.yml` derler ve imzalar (Secrets `KUMANDA_KEYSTORE`, `KUMANDA_KEYSTORE_PASS`; asıl anahtar `android/imza.*`, git'te yok); çıkan APK elle
  `arayuz/telefon/rgb-studio.apk` yapılır. Uygulama değişince `versionCode` ile `telefon.js` `KABUK_SURUM` birlikte artar.
  Sayfaya yazı `el()` / `textContent` ile yazılır (cihaz adı HTML sayılmaz). HTML tarafı testte görünmez, gerçek pencerede dene.
  Ayrıca eski tek dosya düzeniyle uyumu sağlar: `import rgb_studio as r` ile bütün adlara ulaşılır ve
  `r.AD = değer` o adı kullanan bütün `studio` modüllerine yazılır (testler buna güvenir).
- İş parçacıkları: **ana (Tk arayüz)**, **motor** (`Motor._engine`, ayar `fps`: 30 / 60 / 144 / 165 / 244, varsayılan 144; `self.engine_fps` ve `self.dev_fps` gerçek hız), her cihaz için bir **`Lane`**,
  **ses analizi** (`AudioAnalyzer._run`), **OpenRGB bekçisi** (`App._launcher`), **çakışma izleyici**
  (`App._conflict_watch`), **ses çıkışı + kulaklık dinleyici** (`OUTPUTS._watch` / `_listen`), **donma bekçisi** (`enable_crash_diagnostics`), tek kopya sunucusu.
- İletişim: arayüz → motor `self.cmds` kuyruğu + ortak alanlar `self.lock` altında; motor → arayüz
  `self.uiq` kuyruğu (`_tick` 40 ms'de bir boşaltır). `self.wake` (Event) motoru hemen uyandırır.
- **Kural:** Tk'ye yalnızca ana iş parçacığından dokunulur. Diğerleri `uiq`'ya yazar.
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
| `efektler.py` | 955 | Işık efektleri | `Effect` (`setup(n)`, `frame(t, dt, p)` → n adet (r,g,b); `colors` = kaç renk: 0 / 1 / 2 / `PALET`), `palette`, `pal`, `EFFECTS`, `color_badge` (Modlar listesindeki işaret) |
| `ses.py` | 342 | Ses yakalama ve analiz | `open_capture`, `AudioAnalyzer` (FFT, bas/tiz vuruşu), `THR_STEPS`, `FOCUS`, tekil `AUDIO` |
| `sarki_modlari.py` | 370 | Şarkı modları | `MusicEffect` (`self.audio(p)`), `MUSIC_EFFECTS`, `ALL_EFFECTS` |
| `ham_girdi.py` | 397 | Windows Raw Input (ayrı iş parçacığı, ileti penceresi) | `RAW` (`start(on_down, on_up, on_diag)`, `devices`, `on_dev(cihaz, kimlik, basıldı)`: klavye / fare olayının cihazı, `on_key(vk, basıldı)`: her klavye olayı), `input_devices` (takılı klavyeler / fareler, ürün adıyla), `path_id` (cihaz kimliği "VVVV:PPPP"), `boot_kinds` (cihaz gerçekte klavye mi fare mi: USB açılış protokolü, kayıt defterinden), `HidFilter` (HID raporu → basış, gürültülü cihazı atlar), `hid_name` / `hid_label` ("hid:VID:PID:SAYFA:rapor") |
| `dpi.py` | 141 | Fare DPI kademeleri (13.8; yalnızca ctypes, protokol rivalcfg'den) | `MICE` (desteklenen fareler: komut, bayt tablosu, en çok kademe; şimdilik Rival 5), `clean_dpi` (ayar `dpi`), `packet`, `write(cihaz, kademeler, seçili, save)` (üretici HID arayüzüne çıkış raporu), `open_buttons(cihaz)` / `buttons_packet` (13.9: kapalı ek düğmeler F13–F15 olur; köprüde `fare_dugme_ac`), `_send`, `next_level(ayarlar)` (`KEYS.dpi`: "DPI değiştir" tuş eylemi `{"t": "dpi"}`); köprüde `dpi_kaydet`, sayfada Tuşlar > DPI sekmesi |
| `medya.py` | 98 | Medya komutu (13.20; yalnızca ctypes, WinRT): odakta olmayan çalara da gider | `session`, `status`, `send(code, native)` (`native`: aygıt tuşu Windows'a zaten iletmişse ikinci kez basmaz); `tuslar._media` kullanır, olmazsa WM_APPCOMMAND |
| `tuslar.py` | 525 | Tuş atamaları ve makrolar (13.5; yalnızca ctypes) | tekil `KEYS` (`KeyMap`: `configure(ayar)`, `needed()`, kanca süzgeçleri `keyboard(msg, data)` / `mouse(msg, data)` → True = basışı yut, `event(kimlik, basıldı)`, `pick_profile`, `record_start` / `record_stop`; testler `send` / `launch` / `app` alanlarını değiştirir), `clean_keys` (ayar doğrulama), `canon_key` (durum raporu gönderen düğmenin sabit kimliği: Rival 5 DPI düğmesi, `_STATUS`), `send_key` (SendInput; medya / ses tuşları kabuğa WM_APPCOMMAND olarak: `_APPCMD`), `key_id`, `key_labels`, `LAYOUTS` / `set_layout` / `layout_iso` (13.21: klavye düzeni, ayar `kb_layout`; köprüde `klavye_duzeni`, ışık yerleri `ayarlar.matrix_columns`, LED adı `tepkiler.led_label`), `foreground_exe`, `KEY_MEDIA`, `MACRO_MODES`. Kimlikler: `sc:1E` (tarama kodu), `vk:B3`, `mouse:x1`, `wheel:up`, `hid:…` (cihaz düğmesi: yutulamaz, `KEYS.hid`). Ayar `keys`. 13.6: cihaza özel atama (profilde `dev`; **yutulan basışın Raw Input iletisi hiç gelmez**, cihaz oradan öğrenilemez: `owner` F13–F24'te atamanın cihazını, ötekilerde türünün takılı tek cihazını verir; belli değilse tuş yutulmaz, atama `KEYS.raw`'dan çalışır, 13.23), tanılamayla eklenen tuşlar (`extra`), `detect_start` / `detect_stop` / `seen`, `need_raw()`; köprüde `tus_tani` / `tus_tani_durum`. 13.7: kancaya gelmeyen düğme Raw Input'tan çalışır (`{"t": "raw"}`, `hook_at`), `HID_GAP`, `trace` / köprüde `tus_kayit` (loglar/tus_atama_*.txt), eklenen tuşta `dev` / `x` / `y` (sayfada `ekKareleri`: çizimde sürüklenen kare). Kanca `tepkiler.InputHooks.start` içinde `win32_event_filter` ile bağlanır; yeni arayüzde `Kopru.tuslar` / `tuslar_kaydet` / `makro_kayit` / `program_sec`, sayfa `arayuz/sayfalar/tuslar.js` |
| `tepkiler.py` | 561 | Klavye/fare tepkileri | `KB_REACTIONS`, `MOUSE_REACTIONS`, `key_candidates`, `mouse_led_for`, `InputHooks`, tekil `INPUT`, `read_lock_keys`, `ripple_overlay`, `row_overlay` (yatay dalga, `KB_ROW`), `react_color` (tepki rengi modun renginden ayrışır, 13.10), `_wave` (cephe + iz, 13.11), `REPEAT_GAP` / `react_held` (otomatik tekrar yeni tepki saymaz), ayar `react_light` (klavye / fare tuş ışığı rengi; köprüde `tepki_isik`), `INPUT._watch` (duran dinleyiciyi yeniden kurar; `drain` çağırır), `INPUT._raw_key` (klavye Raw Input'a kayıtlı + pencere görünürken Windows klavye kancasını çağırmaz: kancanın görmediği basış `RAW.on_key`'den aynı `on_press` / `on_release` yoluna girer, 13.12), kısayollar: `HOTKEY_ACTIONS`, `hotkey_name`, `hotkey_label`, `INPUT.key_down/key_up` (`set_hotkeys`, `start_capture`, `start_raw` / `need_raw`, tanı `note` / `diag`) |
| `ayarlar.py` | 272 | Ayarlar, sürüm, cihaz tarama | `APP_DIR` (dosyalar/), `ROOT_DIR` (exe'nin klasörü), `SETTINGS_FILE`, `DEFAULTS`, `load_settings` (bozuksa `.yedek`), `save_settings` (geçici dosya + `os.replace`), `APP_VERSION`, `tr_key`, `to_hex`, `reorder`, `scan_devices`, `signature` |
| `tema.py` | 208 | Temalar (13.19: HTML arayüzün bütün görünümü temada saklanır) | `BUILTIN_THEMES`, `THEME_KEYS` (10 renk, `#rrggbb` / `#rrggbbaa`), `THEME_OPTS`, `UI_NUMS` (köşe, görünürlük, bulanıklık), `UI_CHOICES` (animasyonlar, arka plan; görünümleri `stil.css` sonunda, yazıları `sayfalar/tema.js`'te), `theme_full` (doğrular, tamamlar, eski temayı çevirir), `theme_solid` (Tk için şeffaflıksız), `upgrade_settings` (eski `ui_*` ayarları → tema), `apply_theme`, renk adları `BG, CARD, CARD2, LINE, ACC, ACC_H, DANGER, SUCCESS, PINK, GREEN, TXT, MUTED, CANVAS_BG, GRID1-3`, fontlar |
| `yazitipi.py` | 81 | Yazı tipleri (13.19; `ayarlar`, `tema`'ya bağlı) | `liste`, `kurulu` (GDI), `ekle` (dosyayı `arayuz/fontlar/`a kopyalar; git'te yok), `eklenenler` ({ad: sayfa adresi}) |
| `parcaciklar.py` | 1065 | Arayüz parçacıkları | `flat_button` / `set_button_bg` / `fade_bg`, `modal`, `popup_menu`, `draw_tick`, `ButtonGrid` (eşit sütunlu düğmeler), `tab_panel` (sekmeli yan panel), `BUTTON_SIZES`, `SLIDER_LENGTH`, `make_card` / `panel_header` / `tr_upper`, `ModernScale`, `ModernScrollbar` (temalı dikey çubuk, ttk yerine), `TickCheck`, `ScrollFrame`, `FlowFrame`, `auto_wrap`, `ColorPicker`/`pick_color`, `ask_text`, `PaletteEditor` |
| `fan.py` | 322 | Fan kontrolü | `FAN_MODES`, `FAN_PRESETS`, `PANIC_TEMP`, `fan_target` (hedef %), `read_hardware`, `fan_worker` (**ayrı süreç**), `FanManager`, tekil `FAN`, `is_admin` |
| `kayit.py` | 147 | Loglar, çökme kaydı, kapanış | `LOG_DIR`, `write_log`, `report_crash`, `enable_crash_diagnostics`, `shutdown_process`, `APP_HOLDER` |
| `uzak.py` | 205 | Ev dışından erişim (13.23; `ayarlar`, `kayit`'a bağlı): Cloudflare quick tunnel | `Tunel(port, not)` (`adres`, `durum`, `kapat`; `cloudflared`'ı `runtime/`a indirir: `SURUM` + `OZET` birlikte değişir, düşen tüneli yeniden kurar), `imzala` (ntfy.sh'a bırakılan "adres\|zaman\|HMAC" notu; telefonda `MainActivity.notuCoz`), `yeni_not`; ayarlar `phone_tunnel`, `phone_note`; köprüde `telefon_uzak` |
| `telefon.py` | 405 | Telefon kumandası (13.15): LAN'daki telefonun tarayıcısı için küçük HTTP sunucusu (`ayarlar`, `kayit`'a bağlı) | `Telefon` (`baslat`, `durdur`, `kod_uret`: 6 haneli tek kullanımlık kod, `unut`, `ad_degistir`), `adresler` (yalnızca IP'ler, ayar `phone_host`; `pc.local` 13.21'de kaldırıldı: telefonlar çözemiyor), `mac_adresi` (`GET /adres`: uygulama bilgisayarı tanır ve uyandırır), `PORT` (46771), `IZINLI` (beyaz liste: `durum guc isiklar mod_uygula palet kaydirici renk_gecis sema_yukle fan fan_ayar sec bilgisayar`; cihaz listesi `isiklar()["bolgeler"]`), `ozel_ag`, `yerel_ip`, `guvenlik_duvari`, `qr` (13.16: kitaplıksız QR, sürüm 3-L, en çok 53 bayt; Sistem kartı tuvale çizer, adres sonundaki `#kod` telefonda kendiliğinden eşleşir); `GET /` + `arayuz/telefon/*` + `/stil.css`, `POST /esles`, `POST /api/<ad>` (başlık `X-Anahtar`; ayarda `phone_tokens` yalnızca SHA-256 özeti), UDP "rgbstudio?" ile bulma; 13.23 `uzak_ac` / `uzak_kapat`: yalnızca 127.0.0.1'e açık ikinci sunucu (`server.uzak`: eşleşme yok, `/adres` anahtar ister), tünel ona bağlanır |
| `gorev_cubugu.py` | 147 | Görev çubuğu sayfası: TranslucentTB'nin taşınabilir zip'i `dosyalar/translucenttb/`da (GPL: LICENSE.md + KAYNAK.txt; sürüm değişince `SURUM` ve KAYNAK.txt), `hazirla` onu `runtime/TranslucentTB`ye açar; `settings.json`'ı (BOM + ilk satır yorumu ve bilinmeyen anahtarlar korunur, program dosyayı izler) | `durum`, `yaz`, `temizle` (sayfadan gelen ayarı doğrular), `baslat` (Store kopyası açıksa kapatır), `kapat`; ayar `ttb_auto` (açıkken RGB Studio ile açılıp kapanır) |
| `damlalik.py` | 69 | Ekrandan renk alma (13.20): ayrı süreç, seçilen rengi yazdırır; `sistem.ekrandan_renk` çalıştırır | (tek başına çalışır) |
| `duvar.py` | 158 | Wallpaper Engine arka planı (13.17; bağımlılığı yok) | `steam_klasorleri` (kayıt defteri + `libraryfolders.vdf` → `workshop/content/431960`), `liste` ({kimlik: ad, tur, dosya, onizleme}; yalnızca video + scene, dosya adı klasörün dışına çıkamaz), `adres(kimlik, "dosya" \| "onizleme")` (127.0.0.1'e açık Range destekli sunucu: sayfa http'den açıldığı için file:// yükleyemez); köprüde `duvar_kagitlari`, temada `arkaplan = "we"` + `duvar`, sayfada `arkaplanYaz(ad, duvar)` (`#we-arka`) ve Tema sayfası `duvarSec` |
| `ses_cikis.py` | 289 | Ses çıkışı önceliği: varsayılan Windows ses çıkışını sıradaki ilk kullanılabilir cihaza alır | tekil `OUTPUTS` (`start(get_s, on_change)`, `refresh`, `step`, `view` = arayüz için son durum, `head_on`), arayüz için Tk'siz `audio_rows(s, view)` / `audio_move` / `audio_hide` (iki arayüz de kullanır), `pick_speaker`, `list_speakers` (kayıt defteri), `default_speaker_id`, `set_default_speaker` (IPolicyConfig), `headset_path`, `HEADSET_ON` / `HEADSET_OFF` (Arctis Nova 4 alıcısı dinlenir; açılışta `_ask` tek bir `HEADSET_ASK` durum sorgusu yazar); ayarlar `audio_auto`, `audio_order`, `audio_hidden`, `audio_names`; iş parçacıkları ayarları yalnızca okur, geçişten sonra `AUDIO.rebind` |
| `guncelleme.py` | 247 | Otomatik güncelleme | `check_latest` → (sürüm, zip, notlar), `find` (bulunca `update_found`, App notları gösterir), `install_async`, `whats_new` (güncellemeden sonra notlar), `install`, `is_dev_copy` (rgb_studio.py ile açılmadıysa, ör. testlerde, güncellemez); `install` o anki sürümü `yedek/`e alır, `drop_backup` açılışta siler (yüklenemezse `rgb_studio.py` yedeği geri koyar); `migrate_old_layout` / `clean_old_layout` (13.3 öncesi düzenden taşıma, `OLD_STATE` / `OLD_CODE` / `STUBS`) |
| `sistem.py` | 641 | Sistem otomasyonu | `missing_packages`, `pip_install`, `relaunch`, `MAIN_SCRIPT`, `server_up`, `find_openrgb`, `launch_openrgb`, `stop_openrgb`, `CONFLICT_APPS`, `find_conflicts`, `close_processes`, `raise_priority`, `set_autostart` (HKCU Run "RGB Studio" + tetikleyicisiz yönetici görevi), `migrate_autostart`, `ensure_launcher_exe` (csc.exe ile `ROOT_DIR`'e `RGB Studio.exe`; `dosyalar/rgb_studio.py`'yi açar), `startup_setup`, `restart_as_admin`, `claim_single_instance` |
| `ikon.py` | 189 | İkon ve kısayol | `ICON_B64`, `set_app_id`, `load_icon_image`, `apply_window_icon`, `create_shortcut` |
| `yerlesim.py` | 250 | Yerleşim hesapları (sahne en az 1000×620; `SCENE` = şu anki boyut, `set_scene_size`, ayar `scene_size`, yeni arayüzde `Kopru.alan`) | `FPS`, `FLOWS`, `DIRECTIONS`, `default_layout`, `linear_u`, `fan_layout`, `custom_positions`, `led_positions`, `projector` |
| `kanal.py` | 109 | OpenRGB cihaz kanalları | `_send_pkt`, `_ping`, `pack_leds`, `Lane`, `rgb_of` |
| `sahne.py` | 571 | Önizleme/Yerleşim tuvali | `SLIDER_INFO`, `SLIDER_MAX` / `set_slider_max` (kaydırıcıların en büyük `speed_ms` / `bright` / `intensity_ms` ve en küçük `speed_min_ms` / `bright_min` / `intensity_min_ms` ucu), `intensity_tau`, `speed_from_pct`, `bright_from_pct`, `dot_radius`, `fit_dots` (çizimde noktaları kutuya sığdırır), `SceneView` (Ctrl+A, alan seçimi `_band_*`) |
| `sayfa_onizleme.py` | 753 | Önizleme sayfası, modlar | `OnizlemeSayfasi`: sağ panel sekmeleri `_pv_tab`, `_mode_cls`, `_fill_mode_list`, `_apply_mode`, `_next_mode`, `_mode_editor`, kendi modların, `_mode_own` |
| `sayfa_ayarlar.py` | 683 | Ayarlar sayfası | `AyarlarSayfasi`: palet, kaydırıcılar, tepkiler, kilit tuşları, kısayol tuşları (`_render_hotkeys`, `_hotkey_dialog(index)` ekle / düzenle, `_add_hotkey(keys, action, index)`, `_save_key_diag` → loglar/tus_tani_*.txt), akış/yön, `_toggle_power` |
| `sayfa_cihazlar.py` | 543 | Cihazlar sayfası | `CihazlarSayfasi`: `_render_devices` (anahtar aynıysa yalnızca `_dev_info` yazıları güncellenir, yoksa `_fill_devices` yeni çerçeveye kurar), `_dev_info_text`, `_on_devices`, `_zone_dialog`, `_zone_live` |
| `sayfa_yerlesim.py` | 741 | Yerleşim sayfası | `YerlesimSayfasi`: gruplar, `_led_editor`, şemalar, `_layout_select`, `_move_boxes`, `_layout_tool`, `_move_center` |
| `sayfa_ses.py` | 114 | Ses sayfası | `SesSayfasi`: `_render_audio` (yeni cihazı sıraya ekler, `("audio", None)` olayında ve sayfa açılınca çağrılır), `_audio_move`, `_audio_hide`, `_set_audio_auto` |
| `sayfa_fan.py` | 352 | Fan sayfası | `FanSayfasi`: `_build_fan_rows`, `_paint_fan_row`, `_paint_custom_curve`, `_update_fan_page` |
| `sayfa_sunucu.py` | 144 | Sunucu (OpenRGB) sayfası | `SunucuSayfasi`: `_update_server_page`, öncelik, başlatma modu |
| `reklam.py` | 65 | Reklam alanları (Project Ads, şimdilik test) | `TEST_ADS` (kart: title/text/image/link), `ads_enabled` (`dev_ads` açık ve `license_key` yok), `ad_card` |
| `sayfa_sistem.py` | 606 | Sistem sayfası | `SistemSayfasi`: `_check_updates_now` / `_update_checked`, `_uninstall`, `_account_card` (Project Ads taslağı), `_developer_card` / `_toggle_dev_ads`, `_set_license_key`, `_render_system`, `_theme_editor`, `_set_icon`, `_make_shortcut`, `_set_tray_item`, `_reset_all_settings` |
| `motor.py` | 790 | Motor | `Motor`: `_instance`, `_build_targets`, `_render`, `_engine` (bağlan → hesapla → gönder), `_tick` |
| `uygulama.py` | 944 | `App` sınıfı, sonda `TksizApp` (yeni arayüz) | `App(OnizlemeSayfasi, …, Motor)`: `__init__`, `_build_ui`, `_rebuild_ui`, `_show_page`, tepsi, `_launcher`, `_conflict_watch`, OpenRGB yeniden başlatma, paketler, `_tray_menu` (`TRAY_ITEMS`), `_show_release_notes`, `_collect_settings` / `_save_now` / `_schedule_save` (tıklama / tuştan 2 sn sonra) / `_autosave`, `_quit` |
| `baslat.py` | 117 | Başlatma | `main` (yönetici → tek kopya → `use_new_ui` ise `_run_new_ui`, değilse Tk), `kill_other_instances`, `replace_old_version` |
| `kopru.py` | 1365 | Yeni (HTML) arayüzün Python tarafı | `Kopru(app)`: sayfadaki JS'in çağırdığı yöntemler, sayfa sayfa bölümlü (kabuk `durum` / `guc` / `ayar`; `ses*`, `sunucu*`, `fan*`, `cihaz*` / `bolge_*`, `sistem`, Tema sayfası: `temalar` / `tema_*` / `font_ekle` (`_gorunum`: kullanılan temanın CSS değerleri + arka plan, `kopru.js` `gorunumYaz`), Işıklar: `isiklar` (bütün durum), `sahne` + `_kare` (canlı renkler), `mod_*`, `grup*`, `sema_*`, `kisayol_*`, `kilit*`, `led_*`); yalnızca JSON değer alır / döndürür, çoğu Işıklar işi yeni `isiklar()` durumunu döndürür, hata `{"hata": metin}`; `telefon*` (Sistem kartı: aç / kapat, kod, unut; olay `pencere.olay_js("telefon")`); alt çizgisiz her yöntem sayfaya açıktır. `messagebox` / `filedialog` / `ask_text` açan App yöntemini ÇAĞIRMAZ (onay sayfadaki pencerede sorulur). `CSS_VARS`, `PAGES`, `READY` |
| `pencere.py` | 169 | Yeni arayüzün penceresi (pywebview / WebView2) | `run(app)` (ana iş parçacığı; `uiq`'yu boşaltır: cihazlar, güncelleme, tepsi; Işıklar açıkken saniyede en çok 60 kez `kare(...)` yollar; `LOAD_TIMEOUT`), `olay_js(kind, data)` (uiq olayı → sayfadaki `olay(ad, veri)`) |

`App` sayfa sınıflarından (mixin) oluşur. Bir sayfa yöntemi `self` üzerinden başka sayfanın yöntemini çağırabilir
(ör. `self._render_groups()`); bu çağrılar içe aktarmada görünmez, gerekirse `grep -n "def _yöntem" program/dosyalar/studio/*.py`.

## Sık yapılan işler: nereye bakılır
- **Yeni ışık efekti:** `efektler.py`: `Effect`'ten türet, `name` ver, `frame(t, dt, p)` yaz, `EFFECTS`'e ekle; p.c1 / p.c2 / palette(p) kullanıyorsa dosyanın sonundaki `_COLOR_COUNT`'a (şarkı modunda `sarki_modlari.py` sonundaki `colors` atamasına) ekle.
- **Yeni şarkı modu:** `sarki_modlari.py`: `MusicEffect`'ten türet, `a = self.audio(p)`
  (`level`, `bass`, `mid`, `treble`, `bands`, `beat`, `beats`), `MUSIC_EFFECTS`'e ekle.
- **Yeni ayar:** `ayarlar.py` `DEFAULTS` → `uygulama.py` `__init__`'te oku → `_quit`'te ve değiştiği sayfada
  `self.s`'e yaz. Motor okuyacaksa `self.lock` altında oku (`motor.py` "ayarların kopyası" bölümü).
- **Bir sayfaya kart / düğme:** ilgili `sayfa_*.py`; kart `make_card`, düğme dizisi `FlowFrame`, kaydırma `ScrollFrame`.
- **Arayüz standardı (değiştirme):** düğme yalnızca `flat_button` ile; `padx/pady/fg/hover` VERME. Boyut `size="normal"|"small"|"menu"`,
  ana düğme bg vermeden (vurgu rengi), ikincil `bg=CARD2` (CARD2 zemin üstünde `bg=LINE`), soluk yazı `muted=True`,
  sil / vazgeç / gizle / kapat `bg=DANGER`, kaydet / onayla / uygula `bg=SUCCESS` (temanın 'danger' / 'success' renkleri).
  Seçili / seçili değil için `set_button_bg(b, ACC if sel else CARD2)` (yazı rengini de ayarlar). Onay kutusu `purple_check` (kare yazı yüksekliğinde; iki satırlık yazıda `set_size`),
  kaydırıcı `purple_scale` (uzunluk `SLIDER_LENGTH`), panel `make_card` (başlık şeridi `panel_header`).
  `flat_button` bir `_BoxButton` döndürür: düğme, dış çerçeve olan bir Frame'in (`b._box`) içindedir; pack/grid/place/forget
  çerçeveye gider, yani `b.master` çerçevedir (FlowFrame `b.master.master`). Çerçeve kalınlığı, hover / tıklama yüzdesi ve
  animasyon süresi temadan gelir (`tema.THEME_OPTS`, `_tema.OUTLINE_PX` vb.; menü düğmelerinde çerçeve yok). Renk geçişi `fade_bg`
  (`set_button_bg` de geçişlidir; testlerde `run_after` ile bitir). Renk karesi yanındaki düğme `PaletteEditor._button_tile`.
  Kalıcı pencere `modal(win)` (iç içe pencerede yakalamayı geri verir). Sağ tuş menüsü `popup_menu(root, items, x, y)`.
- **Renk değiştir (12.14):** `motor.py` `_color_scope(targets, INPUT.hotkey_src)` (tuşun cihazı + grubu, yoksa None = hepsi) ve
  `self.hue_shift` {bölge: (kendi renkli modda, palet modunda)}; çıkan kare `temel.hue_rotate` ile döndürülür. Kapsam yokken palet modları eskisi gibi tepki renk listesinden renk alır.
- **Cihaza özel mod:** `zone_ov[z] = (anahtar, sınıf, odak, duy., eşik, kendi ayarları)`; kendi modunun renk/hız/parlaklık/yoğunluğu motorda `ov_own`.
- **Fan davranışı:** `fan.py` `fan_target` ve `fan_worker`; arayüzü `sayfa_fan.py`.
- **Önizlemede cihaza özel mod:** `sayfa_onizleme.py` `_pv_*` (seçim `preview_multi`, `preview_groups`, `preview_presets`),
  `zone_modes` → `_sync_zone_ov` → motor `zone_ov` (her mod kendi örneğiyle hesaplanır; `SceneView(selectable=True)`).
- **Cihaz yerleşimi / yön:** `yerlesim.py` ve `motor.py` `_build_targets`.
- **Sağ tuş menüsü (tuvalde):** `SceneView._press3/_release3` → `_pv_menu_items` (Önizleme) / `_layout_menu_items` (Yerleşim).
- **Tema paylaşma:** `tema.theme_to_code` / `theme_from_text`; Sistem sayfasında `_theme_share_menu`, `_import_theme_*`.
- Önizleme ve Yerleşim: panel solda (sütun 0, `tab_panel`: sekmeler panelin başlık şeridinde), tuval sağda; Yerleşim sekmeleri
  Ayarlar / Seçim / Şemalar. Düğme dizileri `ButtonGrid` (her satırda iki eşit düğme; `auto_wrap` payı 44 px).

## Bilinmesi gerekenler (tuzaklar)
- Windows'ta `Event.wait` / `sleep` ~15,6 ms adımlarla uyanır: motor `timeBeginPeriod(1)` çağırır ve kare son tarihini (`next_frame`) biriktirerek bekler. Yeni bir zamanlı döngü yazarsan aynısını yap, yoksa hedef hızın çok altında kalır (12.19: 50 isteyen döngü 33'teydi).
- **Tema renkleri:** modüller renkleri `from .tema import CARD` ile alır. `apply_theme` yeni renkleri bu kopyaların
  hepsine de yazar (`tema._temayi_yay`). Yeni bir modül renk kullanıyorsa yine `from .tema import ...` yeterli.
  Tema değişince arayüz `_rebuild_ui` ile baştan kurulur. Parçacıklar renkleri çağrı anında okur (`bg or CARD`).
- `FlowFrame` içinde `after_idle` ile kendini yeniden kuyruğa koyma: **sonsuz döngü** (v11.2/11.3 donması).
- Yeniden çizilen etiketlere `<Configure>` bağlamak sızıntı yapar; `auto_wrap` kullan.
- Sekmeleri gizleyip göstermek yerine `tkraise` (Windows'ta çökme).
- Testler `import rgb_studio as r` ile yükler ve `r.SETTINGS_FILE`, `r.FAN`, `r.AUDIO`, `r.LOG_DIR`,
  `r._force_exit_later` gibi adları değiştirerek sahte hâle getirir. Bu, `rgb_studio.py`'deki uyum katmanı
  sayesinde çalışır. Bir adı yeniden adlandırırken testlerde de ara.
- `fan_worker` Windows'ta `spawn` ile ayrı süreçte açılır.
- Tuvalde `tag_bind("<Enter>/<Leave>")` ile imlecin altına yeni öğe çizme: Tk "current" öğeyi yeniden seçer, Enter/Leave
  sonsuz döngüye girer ve program log bırakmadan donar (12.3). İpucu `SceneView._hover_motion` ile (`<Motion>` + `_heads`).
- Önizlemede cihaz seçiliyken Modlar listesi seçililerin modunu hedefler: `_target_key()` (karışıksa None).
- `ScrollFrame(fill=True)`: içerik kısaysa ağırlıklı satırdaki kart alta kadar uzar; çubuk yalnızca taşınca görünür.
- Grup / şemalar varsayılan olarak iki sayfada ortak (`split_groups` False): `_mirror_groups`, `_mirror_presets`,
  `_merge_shared` (sayfa_yerlesim). Grup ya da şema değiştiren yeni kod `_save_groups` / `_pv_store` / `_save_presets` üzerinden geçmeli.
- Kilit tuşu durumu: `INPUT.lock_key_press/_release` (pynput kancası) izler, `INPUT.locks(okunan)` motorun kullandığı değer;
  `read_lock_keys` yalnızca program öndeyken (`lock_seen(..., reliable=True)`) düzeltir. Yanıp sönme `INPUT.lock_flash`.
- Klavye, kilit açıkken kendi göstergesiyle rengimizi ezer (Apex 5; uygulamada doğru, klavyede yanlış görünür): `tepkiler.LOCK_LIGHTS` (motor her karede `update`) `ham_girdi.set_indicators` ile göstergeyi söndürür, kapanışta geri verir (13.23).
- Kilit LED'leri: `scan_devices` her bölgeye `lock_leds` ({"caps": [sıra, ...]}) koyar (`tepkiler.lock_led_map`).
- Kısayol tuşları: ayar `hotkeys` = [{"keys": [...], "action": "mode"|"color"}]; INPUT tetikleyince `("hotkey", eylem)` olayı motorda "Mod değiştir" / "Renk değiştir" tepkisi gibi işlenir. Sol fare tuşu atanamaz. `color_switch` ("list" / "random") Renk değiştir'in tepki renklerinden mi rastgele mi geçeceğini seçer (motor, `react_idx`). Renk değiştir `color_seq`'i (8 renk) yazar; cihaza özel kendi renkli modlar da onu kullanır, `_sync_palette` sıfırlar. Fare düğmeleri hem pynput hem Raw Input'tan gelir; `down` kümesi çifti engeller. Raw Input yalnızca kısayol penceresinde ya da kısayolda fare / HID tuşu varken açılır (fare hareketi başına ileti).
- Büyük harf için `str.upper()` değil `tr_upper` (parcaciklar): "i" → "İ".
- Sistem sayfasındaki tema kutusunda `flat_button(cmd=None)` ve `cursor="arrow"` Tk'yi döndürdü (donma); komutu hep bir lambda ver, cursor verme.

## Test durumu (2026-12-08: Windows'ta 28 testten 27'si geçiyor, ~1,5 dk; `v12_fixes`'in 1 sn'lik yazım sayımı (satır 169) bu makinede main'de de kalıyor)
- Windows için `stricttk` başında üç koruma var: fan alt süreci test dosyasını yeniden çalıştırmaz, gerçek tepsi simgesi (pystray) açılmaz, hata olunca süreç hemen kapanır. Testler `program/dosyalar/loglar`'a yazmaz.
- `klasor_duzeni_test`: eski düzenden taşıma, temizlik (başkasının aynı adlı dosyasına dokunmaz), güncelleme yedeği, yedeğe geri dönüş. Gerçek exe / görev / kısayol yenilemesi testte yok.
- Tek kopya testleri (`stuck_test`, `sys_test`, `instance_old_test`, `rgb_studio_zombi.py`) 46770 test portunu kullanır; gerçek port (46769) açık duran programa aittir.
- 21 testin hepsi geçiyor (`v17_v12`: 12.0, 12.1 ve 12.2 özellikleri) (bölmeden önce ve sonra aynı). `stuck_test` için `psutil` kurulu olmalı.
- `v14_layout` ve `v15_fan` eskiden ara sıra kalıyordu (motor sahneyi kurmadan kontrol ediliyordu); testler artık bekliyor.
