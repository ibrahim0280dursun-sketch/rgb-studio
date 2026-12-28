# RGB Studio – Proje notları (Claude ve geliştirici için)

Bu dosya, projeye sonradan dönen birinin (ya da yeni bir Claude sohbetinin) her şeyi baştan
sormadan devam edebilmesi için yazıldı. Yeni bir sohbette önce bu dosyayı oku / yükle.

## Ne bu proje
RGB ve fan kontrol programı. Python + HTML arayüz (pywebview), ışıklara OpenRGB
(SDK sunucusu, port 6742) üzerinden ulaşır. Fan hızı ve sıcaklıklar LibreHardwareMonitor
(`HardwareMonitor` paketi) ile, ayrı bir işlemde okunur/ayarlanır.

## Donanım (geliştirmenin yapıldığı bilgisayar)
- Anakart: Gigabyte B550 AORUS ELITE V2
- Kasa fanları: Asiahorse ARGB fanlar, anakarttaki **Digital LED (D_LED)** girişinde
  (LED_C1 değil). LED_C2 = sıvı soğutma (12V RGB). RGB Fusion'daki "Digital LED" = kasa fanları.
- Klavye: SteelSeries Apex 5, fare: SteelSeries Rival 5
- RAM: 2 adet ENE DRAM (OpenRGB'de ayrı ayrı görünmeli: konum/#n ile ayrılır)
- Ekran kartı: Gigabyte
- Denenen ikinci bilgisayar: Gigabyte AORUS RTX 4060 Ti ELITE → OpenRGB bu kartı tanımıyor
  (kimlik listesinde yok). Fanları iç+dış halkalı, LED'ler halkalar arasında dönüşümlü
  (v11.11'deki "Ardışık" seçeneği bunun için).

## Klasör yapısı
- `program/` – kullanıcının gördüğü klasör: yalnızca `RGB Studio.exe` (program kendisi derler, git'te yok) ve `dosyalar/` (13.3)
- `program/dosyalar/` – dağıtılan dosyalar, ayarlar, loglar, runtime: `rgb_studio.py` (giriş noktası) + `studio/` klasörü (kodun kendisi, 35 küçük
  dosya; hangi dosyada ne olduğu `docs/harita.md`'de),
  `rgb_studio.ico`, `kurulum.py` + `Kurulum.bat` (tek seferlik kurulum, RGB Studio.exe
  hazırlar), `KURULUM REHBERİ.txt` (son kullanıcı rehberi)
- `program/dosyalar/arayuz/` – HTML / CSS arayüzü (tek arayüz; eski Tkinter arayüzü 13.23'ten sonra kaldırıldı). Görünüm `ortak.css`'in başındaki
  değişkenlerden değişir; pencere `pywebview` ile açılır
- `testler/` – sahte OpenRGB (`fake_server.py`), sahte cihazlar (`sahte.py`),
  testler ve `testleri_calistir.py`
- Eski sürümler klasörde tutulmaz (git geçmişinde). Güncellemede yalnızca o anki sürüm `dosyalar/yedek/`e alınır, yeni sürüm açılınca silinir
- Dağıtım zip'i GitHub Releases'ta (`.github/workflows/surum.yml` her birleştirmede hazırlar; `dagitim/` klasörü 12.8'de kaldırıldı)
- `CHANGELOG.md` – sürüm geçmişi

## Çalışma kuralları (bu projede anlaştıklarımız)
- Arayüz ve bütün mesajlar **Türkçe**. Seçilebilir listeler Türkçe alfabeye göre sıralı (`tr_key`).
- Her sürümde `APP_VERSION` artar (tek kopya kilidi eski sürümü bununla değiştirir).
- Her sürümde: testler → `program/dosyalar/` güncelle → sürüm notu `notlar/<konu>.md` dosyasına (`CHANGELOG.md`'yi iş akışı yazar). Zip'i main'e birleştirince iş akışı hazırlar
  (`studio/` klasörü de girer, `__pycache__` girmez).
- Zip'e kişisel dosyalar girmez: `rgb_studio_ayarlar.json`, `loglar/`, `runtime/`.
- Hatalar `loglar/hata_TARİH_SAAT.log`, ani kapanma `loglar/cokme_TARİH_SAAT.log`.
- Kod değişince **önce test**: `python testler/testleri_calistir.py`.

## Mimari özeti (`program/dosyalar/studio/` içinde; dosya haritası `docs/harita.md`'de)
- Efektler: `Effect` sınıfları (`frame(t, dt, p)`), şarkı modları `MusicEffect` (`self.audio(p)`
  ile odak Tümü/Bas/Tiz, duyarlılık, hassasiyet).
- Motor (`_engine`): ayarlanabilir kare hızı (varsayılan 144 FPS), `threading.Event` ile uyanır. Her cihaz için ayrı `Lane`
  iş parçacığı (en yeni kare kazanır, OpenRGB kuyruğu birikmez).
- Yerleşim: sahne 1000×620. `led_positions`, `fan_layout`, `projector` (yön),
  `_build_targets` (cihaz başına yön, gruplar, elle yerleştirilen LED'ler).
- Arayüz: sayfalar `uygulama.PAGES` + `arayuz/sayfalar/`; Python köprüsü `kopru.py`, pencere `pencere.py`.
- Fan: ayrı işlemde `fan_worker`, modlar BIOS / Özel eğri / Sabit / Sıcaklığa göre.
- Tek kopya: 127.0.0.1:46769, sürüm devri; takılı kopya kapatılır.

## Öğrenilen dersler (tekrar düşmeyelim)
- (eski Tk arayüzü) Tk'de bir yerleşim sırasında `after_idle` ile kendini yeniden sıraya koymak
  `update_idletasks` içinde **sonsuz döngü** yapar (v11.2/11.3 donması). Zamanlayıcı kullan.
- Yeniden çizilen panellerde etikete `<Configure>` bağlantısı eklemek **sızıntı** yapar
  (v11.7: silinmiş etiketlere binlerce hata). `auto_wrap` kapsayıcı başına tek bağlantı kurar.
- Arayüz kodunu sadece ana iş parçacığından çağır; diğerleri `uiq` kuyruğuna yazar.
- Windows'ta tuvalde pencere taşıyan alanları sık gizleyip göstermek riskli: sekmeler `tkraise`.
- Sahte Tk her şeyi yakalamaz (gerçek geometri yok). Gerçek pencerede deneme şart.

## Açık işler / fikirler
- ~~`rgb_studio.py`'yi modüllere bölmek~~ (2026-12-06 yapıldı: `program/dosyalar/studio/`). Sırada: parça parça
  performans ve kod iyileştirmeleri.
- Kuzenin ekran kartı için OpenRGB'ye "New Device" talebi (kart kimliği lazım).
- v11.10 grup çökmesi: v11.10'dan sonra tekrar çökerse `loglar/cokme_*.log` incelenecek.
