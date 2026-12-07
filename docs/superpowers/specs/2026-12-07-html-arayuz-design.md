# RGB Studio: HTML/CSS arayüz tasarımı

Tarih: 2026-12-07 · Durum: bütün sayfalar taşındı (13.0); kalan: Tk arayüzünün kaldırılması

## Amaç ve neden
İbrahim arayüzün modern görünmesini ve görünüme **kendisinin** müdahale edebilmesini istiyor. Bugünkü
Tkinter arayüzünde görünümü değiştirmek Python kodu yazmak demek; ayrıca kaydırıcı, onay kutusu, renk
seçici gibi parçaları kendimiz yazmışız (`parcaciklar.py`, ~1.000 satır). HTML/CSS ile bunlar hazır gelir,
görünüm tek bir CSS dosyasından değişir.

## Hedefler
- Arayüz HTML + CSS + düz JavaScript; pencere `pywebview` (WebView2) ile açılır.
- Varsayılan görünüm "Cam": yarı saydam, yuvarlak köşeli paneller, renk geçişli zemin (onaylanan taslak:
  `.superpowers/brainstorm/1116-1796675056/content/gorunum.html`, A seçeneği).
- Görünüme müdahale için derleme adımı yok: dosyayı değiştir, programı yeniden aç.
- Önizleme + Yerleşim + Ayarlar tek sayfada birleşir: **Işıklar** (onaylanan taslak: `birlesik-sayfa.html`).
- Geçiş boyunca program her sürümde çalışır durumda kalır.

## Hedef olmayanlar
- Yeni özellik (sıcaklık grafiği, uygulama başına ses vb.): ayrı proje.
- Genel sağlamlaştırma (yutulan hatalar, uyum katmanı): ayrı proje; yalnızca dokunulan yerde düzeltilir.
- Cihazlar, Ses, Fan, Sunucu, Sistem sayfalarının içeriğini değiştirmek: birebir taşınır.
- Windows dışı platform.

## Olursa başarısızlık sayılacaklar
- Geçiş sırasında ışıkların, fanların ya da ses önceliğinin kesilmesi.
- `rgb_studio_ayarlar.json`'ın eski sürümle uyumsuz hâle gelmesi (kullanıcı ayarını kaybeder).
- CSS'te bir rengi değiştirmek için araç kurmak ya da komut çalıştırmak gerekmesi.
- Otomatik güncellemenin yeni arayüz yüzünden açılmayan bir program bırakması.

## Kısıtlar
- Kod `.py` olarak kalır, `RGB Studio.exe` ile açılır; otomatik güncelleme dosyaları yerinde değiştirir.
- Program yönetici olarak çalışır; WebView2'nin veri klasörü yazılabilir bir yerde olmalı
  (`runtime/webview/`, zip'e ve git'e girmez).
- Tk ve pywebview aynı süreçte aynı anda ana iş parçacığını paylaşamaz: geçişte ikisinden **biri** açılır.
- Arayüz metinleri Türkçe; listeler `tr_key` ile sıralı.
- Bellek artar (bugün ~55–80 MB, tahmin 150–250 MB). İbrahim'e söylendi, kabul etti.
- Yeni dağıtım klasörü (`program/arayuz/`) `surum.yml` zip listesine, `pywebview` kurulum ve
  eksik paket listelerine (`kurulum.py`, `sistem.PACKAGES`) eklenir.

## Değerlendirilen yollar
- **A) pywebview, kendi penceresinde HTML (seçildi).** Tek yeni paket; pencere bizim, tepsi ve tek kopya
  bugünkü gibi çalışır. Bedeli bellek ve sayfaların yeniden yazılması.
- **B) Yerel sunucu + Edge uygulama penceresi.** Yeni paket yok, ama pencere Edge'e ait: tepsiye küçültme,
  öne getirme ve görev çubuğu kimliği zorlaşır. A'daki ilk deneme başarısız olursa yedek yol.
- **C) Tkinter + customtkinter.** En az iş, ama HTML/CSS değil; "kendim müdahale edeyim" isteğini karşılamaz.

İbrahim A'yı seçti.

## Yapı

```
program/
  arayuz/
    index.html        kabuk: sol menü, sayfa alanı, ışık düğmesi
    stil.css          en üstte değişkenler (renkler, köşe, bulanıklık, boşluk), sonra parçalar
    kopru.js          Python çağrıları ve Python'dan gelen olaylar
    sayfalar/         isiklar.html/.js, cihazlar, ses, fan, sunucu, sistem
  studio/
    kopru.py          Kopru sınıfı: JS'in çağırdığı yöntemler (Tk'siz, testlenebilir)
    pencere.py        pywebview penceresi, uiq → JS olayları, göster / gizle
```

- **JS → Python:** `pywebview.api.<yöntem>(…)`. `Kopru` yöntemleri düz Python değerleri alır ve döndürür.
- **Python → JS:** motorun ve diğer iş parçacıklarının bugün yazdığı `uiq` kuyruğunu `pencere.py` boşaltır,
  her olayı `window.evaluate_js("olay(ad, veri)")` ile sayfaya iletir. Tk'deki `_tick`'in karşılığı.
- **Canlı sahne:** pencere ve sahne ekranın yenileme hızında çizilir (144 Hz ekranda 144 FPS). Motorun
  kareleri pencereye gönderilir, `<canvas>` aradaki kareleri yumuşatarak çizer. LED'lerin kare hızı
  ayardan gelir (`fps`: 30 / 60 / 144 / 165 / 244, varsayılan 144). Pencere gizliyken sahne karesi gönderilmez.
  Ölçüm (2026-12-07): saniyede 144 kare `evaluate_js` eksiksiz ulaşıyor, Python tarafında bir çekirdeğin ~%25'i.
- **Mantığın ayrılması:** bugün sayfa dosyalarında Tk parçalarıyla iç içe duran mantık (mod uygulama,
  grup / şema kaydı, tepki ayarları…) taşınan her sayfada Tk'siz işlevlere çıkarılır; eski ve yeni arayüz
  aynı işlevi çağırır. Toplu bir ön yeniden yazım yok, sayfa sayfa.
- **Temalar:** bugünkü 8 renk + düğme ayarları aynen kalır; `Kopru` temayı CSS değişkenleri olarak verir.
  Kullanıcının `stil.css`'te elle değiştirdiği değişkenler temanın doldurmadıklarıdır (köşe, bulanıklık, boşluk…).
- **Hazır öğeler:** kaydırıcı `<input type=range>`, onay kutusu, `<select>`, `<dialog>`, kaydırma çubuğu
  CSS ile. Renk seçici ilk aşamada `<input type=color>`. Dosya seçme pywebview'un kendi penceresi.
- **JavaScript çatısı yok** (React vb.): derleme gerektirir, elle müdahaleyi zorlaştırır.

## Işıklar sayfası
- Sağda tek sahne; üstünde **Seç / Taşı** ve "Tümünü seç". Seç: tıklama / alan seçimi, soldaki mod yalnızca
  seçililere uygulanır (seçim yoksa hepsine). Taşı: cihazlar sürüklenir.
- Solda dört sekme:
  - **Modlar:** mod listesi (favori, düzenle, sil, yeni mod), renk paleti, hız / parlaklık / yoğunluk.
  - **Yerleşim:** efekt akışı, yön, hizalama araçları, LED yerleşimi, varsayılan yerleşim. Açılınca sahne Taşı'ya geçer.
  - **Gruplar:** grupla / çıkar, grup listesi, kayıtlı şemalar.
  - **Tepkiler:** klavye / fare tepkileri, tepki renkleri, kısayol tuşları, kilit tuşları.
- "Grupları sayfalara göre ayır" (`split_groups`) seçeneği kalkar; ayar dosyasında ayrık kayıt varsa
  bugünkü `_merge_shared` mantığıyla birleştirilir.
- **Benim kararım (İbrahim yanıtlamadı):** şemalar iki ayrı liste olarak kalır (mod şemaları, yerleşim
  şemaları), aynı sekmede alt alta. Ayar dosyası değişmez; birleştirmek sonra yapılabilir.

## Aşamalar (her biri ayrı plan ve ayrı PR; her PR'dan sonra program çalışır)
1. **İskelet + Ses sayfası.** Önce kısa deneme: pywebview bu bilgisayarda (Python 3.15, yönetici,
   `runtime/RGB Studio.exe`) pencere açıyor mu. Sonra kabuk, menü, tema değişkenleri, tepsi / tek kopya /
   kapanış bağlantıları, Ses sayfası. Yeni arayüz Sistem sayfasındaki "Yeni arayüzü dene" ayarıyla açılır
   (`new_ui`, varsayılan kapalı); taşınmamış sayfalar yeni arayüzde "henüz eski arayüzde" notu gösterir.
2. **Sunucu, Sistem, Cihazlar, Fan.** Birebir.
3. **Işıklar.** Sahne, dört sekme, pencereler (mod düzenleyici, LED yerleşimi, kısayol kaydı).
4. **Geçiş.** `new_ui` varsayılan açık olur. Bir sürüm sonra Tk arayüzü silinir: `parcaciklar.py`,
   `sahne.py`, `sayfa_*.py`, `stricttk` ve ona bağlı testler, `runtime` içindeki Tcl ayarı.

## Test
- `Kopru` Tk'siz olduğu için pencere açmadan testlenir: yöntemi çağır, ayarı / motor alanını denetle.
  Her taşınan sayfa için bir test dosyası; `testleri_calistir.py` listesine eklenir.
- Mevcut 24 test 4. aşamaya kadar kalır ve geçmeye devam eder.
- HTML tarafı gerçek pencerede elle denenir (sahte Tk dersinin aynısı: görünüm hatası testte görünmez).

## Riskler
- **pywebview + Python 3.15 + yönetici yetkisi denenmedi.** 1. aşamanın ilk işi bu deneme; olmazsa B yoluna
  dönülür ve bu belge güncellenir.
- Bulanıklık (`backdrop-filter`) zayıf ekran kartında yük yapabilir: `stil.css`'te tek değişkenle kapatılır.
- Sahneye her motor karesini göndermek işlemciyi yorar (144'te bir çekirdeğin ~%25'i): gönderim hızı sınırlanır, ara kareler pencerede üretilir.

## Uygulayana bırakılanlar
- `Kopru` yöntem adları ve olay adları.
- CSS değişkenlerinin tam listesi ve adları (Türkçe, açıklamalı).
- 2. aşamadaki dört sayfanın sırası.
- Renk seçicinin `<input type=color>` ile yetinip yetinmeyeceği (yetersizse 3. aşamada özel seçici).
