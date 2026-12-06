# RGB Studio: Claude için çalışma kuralları ve kod haritası

> Bu dosya her oturumda otomatik okunur. Amaç: **kodun tamamını bir daha okumamak.**
> Ayrıntılı proje geçmişi, donanım bilgisi ve öğrenilen dersler için `PROJE NOTLARI.md` dosyasına bak.

## Kullanımı az tutma kuralları (önce bunlar)
1. `program/rgb_studio.py` dosyasını (~7.900 satır, ~345 KB) **asla baştan sona okuma.** Aşağıdaki haritadan
   ilgili bölümü bul, `grep -n "def _fonksiyon_adı"` ile yerini doğrula ve yalnızca o aralığı
   (`Read offset/limit`, genelde 50–150 satır) oku.
2. Satır numaraları yaklaşıktır, kod değiştikçe kayar. **Fonksiyon ve sınıf adları kesindir**, aramayı adla yap.
3. Testleri dosya dosya çalıştır: `python testler/testleri_calistir.py v15_fan` (bütün takım ~5–10 dk sürer).
   Hangi testin neye baktığı `testler/testleri_calistir.py` içindeki `TESTS` listesinde yazılı.
4. Bir değişiklikten sonra haritadaki bilgi bozulduysa (yeni fonksiyon, taşınan bölüm) bu dosyayı da güncelle.
5. Arayüz metinleri ve kullanıcı mesajları **Türkçe**. Seçenek listeleri `tr_key` ile Türkçe alfabeye göre sıralı.
6. Her sürümde `APP_VERSION` artar, `CHANGELOG.md` dosyasına satır eklenir (bkz. `PROJE NOTLARI.md`).

## Genel yapı
- Tek dosya: `program/rgb_studio.py`. Python + Tkinter, Windows hedefli. Işıklar OpenRGB SDK (TCP 6742) ile,
  fanlar LibreHardwareMonitor (`HardwareMonitor` paketi) ile **ayrı bir süreçte** yönetiliyor.
- İş parçacıkları: **ana (Tk arayüz)**, **motor** (`App._engine`, 50 FPS), her cihaz için bir **`Lane`**,
  **ses analizi** (`AudioAnalyzer._run`), **OpenRGB bekçisi** (`App._launcher`), **çakışma izleyici**
  (`App._conflict_watch`), **donma bekçisi** (`enable_crash_diagnostics`), tek kopya sunucusu.
- İletişim: arayüz → motor `self.cmds` kuyruğu + ortak alanlar `self.lock` altında; motor → arayüz
  `self.uiq` kuyruğu (`App._tick` 40 ms'de bir boşaltır). `self.wake` (Event) motoru hemen uyandırır.
- **Kural:** Tk'ye yalnızca ana iş parçacığından dokunulur. Diğerleri `uiq`'ya yazar.
- Ayarlar: `rgb_studio_ayarlar.json` (`load_settings` / `save_settings`, `DEFAULTS` sözlüğü, `SETTINGS_VERSION = 5`).

## Kod haritası (`program/rgb_studio.py`)
| Satır (yakl.) | Bölüm | Önemli adlar |
|---|---|---|
| 1–76 | İçe aktarmalar, renk yardımcıları | `clamp`, `hsv`, `mix`, `scale`, `add`, `FPS`, `SETTINGS_FILE` |
| 78–516 | Işık efektleri (1. grup) | `Effect` (taban: `setup(n)`, `frame(t, dt, p)` → n adet (r,g,b)), `palette(p)`, `EFFECTS` listesi |
| 519–948 | Ek ışık modları | `pal(stops, x)`, `Plasma` … `PaletteWave` (EFFECTS'e sonradan eklenir) |
| 950–1279 | Ses yakalama ve analiz | `patch_audio_libs`, `SoundcardCapture`, `PyAudioCapture`, `open_capture`, `AudioAnalyzer` (FFT, bas/tiz vuruşu, `THR_STEPS`, `FOCUS`), tekil `AUDIO` |
| 1282–1675 | Şarkı modları | `MusicEffect` (`self.audio(p)`), `MusicPulse` … `MusicMirror`, `MUSIC_EFFECTS`; 1636–1674 üç ek ışık efekti, `ALL_EFFECTS` |
| 1678–1835 | Klavye/fare tepkileri | `KB_REACTIONS`, `MOUSE_REACTIONS`, `key_candidates`, `mouse_led_for`, `InputHooks` (pynput), tekil `INPUT`, `read_lock_keys`, `ripple_overlay` |
| 1837–2024 | Ayarlar ve cihaz tarama | `DEFAULTS`, `load_settings`, `save_settings`, `tr_key`, `to_hex`, `reorder`, `matrix_columns`, `scan_devices` (bölge bilgi sözlükleri), `signature` |
| 2026–2088 | Temalar | `BUILTIN_THEMES`, `apply_theme` (**modül genel değişkenlerini** değiştirir: `BG, CARD, CARD2, LINE, ACC, ACC_H, PINK, GREEN, TXT, MUTED, CANVAS_BG, GRID1-3`), fontlar |
| 2090–2715 | Arayüz parçacıkları | `flat_button`, `make_card`, `ModernScale`, `TickCheck`, `ScrollFrame`, `FlowFrame` (sarmalanan düğme dizisi, dikkat: sonsuz döngü dersi), `auto_wrap`, `ColorPicker`/`pick_color`, `ask_text`, `PaletteEditor` |
| 2716–3033 | Fan kontrolü | `FAN_MODES`, `FAN_PRESETS`, `PANIC_TEMP`, `FAN_MIN`, `curve_value`, `fan_kind`, `fan_target` (hedef % hesabı), `read_hardware`, `fan_worker` (**ayrı süreçte**), `FanManager`, tekil `FAN` |
| 3036–3377 | Sistem otomasyonu | `missing_packages`, `app_launcher`, `pip_install`, `relaunch`, `server_up`, `find_openrgb`, `CONFLICT_APPS`, `find_conflicts`, `close_processes`, `raise_priority`, `launch_openrgb`, `stop_openrgb`, `set_autostart` (schtasks), `APP_VERSION`, `claim_single_instance` (127.0.0.1:46769, sürüm devri) |
| 3379–3548 | İkon ve kısayol | `ICON_B64` (gömülü PNG), `set_app_id`, `load_icon_image`, `apply_window_icon`, `create_shortcut` |
| 3550–3781 | Yerleşim (sahne 1000×620) | `FLOWS`, `DIRECTIONS`, `SCENE_W/H`, `VIRTUAL`, `default_layout`, `linear_u`, `fan_layout` (ARGB halkaları, İç+dış, Sıralı/Ardışık), `custom_positions`, `mouse_template`, `ring_template`, `led_positions`, `projector` (konum → 0..1 akış sırası) |
| 3783–3881 | OpenRGB cihaz kanalları | ham SDK paketleri (`_send_pkt`, `_ping`, `pack_leds`), `Lane` (cihaz başına iş parçacığı, en yeni kare kazanır), `rgb_of` |
| 3883–3929 | Kaydırıcı yardımcıları | `SLIDER_INFO`, `intensity_tau`, `speed_from_pct`, `pct_from_speed`, `dot_radius` |
| 3931–4143 | `SceneView` | Önizleme ve Yerleşim tuvali (çizim, seçim, sürükleme, merkez işareti) |
| 4145–7667 | **`App` sınıfı** | aşağıdaki tabloya bak |
| 7670–7835 | Başlatma | `kill_other_instances`, `replace_old_version`, `enable_crash_diagnostics`, `shutdown_process`, `main` (yönetici olarak yeniden aç → tek kopya → Tk) |
| 7838–7879 | Loglar | `LOG_DIR` (`loglar/`), `write_log`, `report_crash`, `__main__` |

### `App` sınıfı içi
| Satır (yakl.) | Sayfa / iş | Yöntemler |
|---|---|---|
| 4149–4276 | Kurulum, hata yakalama | `__init__` (ayarları belleğe alır, iş parçacıklarını başlatır), `_on_ui_error` |
| 4277–4420 | İskelet, tema, sayfa geçişi | `_build_ui`, `_rebuild_ui`, `_toggle_sidebar`, `_theme_colors`, `_apply_theme_name`, `_show_page`, `_set_status` |
| 4421–4799 | **Önizleme** sayfası, modlar | `_build_preview_page`, mod anahtarları `b:<ad>[|Bas/Tiz]` / `c:<id>`: `_mode_cls`, `_mode_name`, `_mode_audio`, `_mode_sections`, `_fill_mode_list`, `_apply_mode`, `_next_mode`, `_toggle_favorite`, `_mode_editor`, `_add/_update/_remove_custom_mode` |
| 4800–5116 | **Ayarlar** sayfası | `_build_settings_page`, palet (`_sync_palette`, `_palette_*`), tepki renkleri (`_react_*`), kilit tuşları (`_set_lock`), kaydırıcılar (`_on_sliders`), akış/yön (`_set_flow`, `_set_direction`, `_effective_dir`, `_paint_flow`), `_set_reaction`, `_toggle_power` |
| 5117–5550 | **Cihazlar** sayfası | `_build_devices_page`, `_render_devices`, `_device_row`, `_toggle_zone`, `_on_devices` (yeni cihaz otomatik seçilir), `_zone_dialog` (renk sırası, parlaklık, LED sayısı testi, ARGB fan halkası), `_zone_live` |
| 5551–6133 | **Yerleşim** sayfası | `_build_layout_page`, sekmeler `_lay_tab`, gruplar (`_make_group`, `_render_groups` …), `_led_editor` (LED'leri elle yerleştirme), şemalar (`_store_preset`, `_load_preset` …), seçim (`_layout_select`, `_layout_toggle`), `_move_boxes`, `_layout_tool` (döndür, ters, büyüt), `_move_center` |
| 6134–6467 | **Fan** sayfası | `_build_fan_page`, `_build_fan_rows`, `_paint_fan_row`, `_paint_custom_curve` (°C→RPM eğrisi + grafik), `_set_fan`, `_update_fan_page`, `_restart_admin` |
| 6468–6597 | **Sunucu** sayfası | `_build_server_page`, öncelik ve çakışmalar, OpenRGB başlatma modu, `_update_server_page` |
| 6598–6822 | **Sistem** sayfası | `_render_system` (tema, açılışta başlat, tepsi, ikon, paketler), `_theme_editor`, `_save_user_theme`, `_set_icon`, `_make_shortcut` |
| 6823–6999 | Motor yardımcıları | `_instance` (efekt örneği önbelleği), `_build_targets` (aktif bölgeler + LED konumları + akış sırası `uidx`), `_render` |
| 7001–7318 | **Motor döngüsü** | `_engine`: bağlan/yeniden tara → komutlar → ayar kopyası → hedefler → tepkiler → kare hesabı (parlaklık, yoğunluk izi, dalga, kilit tuşları) → cihaz tamponu → `Lane`'lere gönder → bekle |
| 7320–7381 | Ekran yenileme | `_tick` (uiq'yu boşaltır, tuvali ve şeridi çizer) |
| 7384–7667 | Tepsi, OpenRGB, paketler, çıkış | `_start_tray`, `_tray_action`, `_on_window_close`, `_launcher` (OpenRGB bekçisi), `_conflict_watch`, `_restart_openrgb`, `_locate_openrgb`, `_check_deps`, `_install_deps`, `_quit` (ayarları kaydeder) |

## Sık yapılan işler: nereye bakılır
- **Yeni ışık efekti:** `Effect`'ten türet, `name` ver, `frame(t, dt, p)` yaz, `EFFECTS`'e ekle. Renkler `palette(p)`, hız `p.speed`.
- **Yeni şarkı modu:** `MusicEffect`'ten türet, `a = self.audio(p)` (`level`, `bass`, `mid`, `treble`, `bands`, `beat`, `beats`), `MUSIC_EFFECTS`'e ekle.
- **Yeni ayar:** `DEFAULTS`'a ekle → `App.__init__`'te oku → `_quit`'te ve değiştiği yerde `self.s`'e yaz. Motor okuyacaksa `self.lock` altında oku.
- **Yeni sayfa / kart:** `PAGES` + `_build_*_page`; kart için `make_card`, düğme dizisi için `FlowFrame`, kaydırma için `ScrollFrame`.
- **Fan davranışı:** `fan_target` (saf fonksiyon, test edilebilir) ve `fan_worker`.
- **Cihaz yerleşimi / yön:** `fan_layout`, `led_positions`, `projector`, `App._build_targets`.

## Bilinmesi gerekenler (tuzaklar)
- Tema renkleri modül genel değişkeni; `apply_theme` sonrası arayüz `_rebuild_ui` ile baştan kurulur.
  Parçacıklar renkleri **çağrı anında** okur (`bg or CARD`).
- `FlowFrame` içinde `after_idle` ile kendini yeniden kuyruğa koyma: **sonsuz döngü** (v11.2/11.3 donması).
- Yeniden çizilen etiketlere `<Configure>` bağlamak sızıntı yapar; `auto_wrap` kullan.
- Sekmeleri gizleyip göstermek yerine `tkraise` (Windows'ta çökme).
- Testler modülü `import rgb_studio as r` ile yükler ve `r.SETTINGS_FILE`, `r.FAN`, `r.AUDIO`, `r.LOG_DIR`,
  `r.CAPTURE_BACKENDS` gibi adları **değiştirerek** sahte hâle getirir. Kod taşınırken bu adlar ve testler birlikte güncellenmeli.
- `FPS` iki kez tanımlı (40, sonra 50). Geçerli olan 50.
- `fan_worker` Windows'ta `spawn` ile ayrı süreçte açılır: alt süreç bütün `rgb_studio.py`'yi yeniden içe aktarır.

## Test durumu (2026-12-06, Linux bulut ortamında, v11.11)
- 19 testten 16'sı geçiyor.
- `v14_layout` ve `v15_fan` **ara sıra** kalıyor: `tgt()` motor sahneyi kurmadan çağrılınca `IndexError` veriyor
  (`wait_for` istisnayı yakalamıyor). Program hatası değil, testteki zamanlama yarışı.
- `stuck_test` bu ortamda kalıyor (bu ortamda `psutil` kurulu olmadığı için `kill_other_instances` sahte "zombi" kopyayı kapatamıyor)
  ve geride kalan zombi süreç çıktı borusunu açık tuttuğu için `testleri_calistir.py` bekleyip kalabiliyor.
