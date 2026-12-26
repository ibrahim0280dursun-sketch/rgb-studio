# Telefonda yatay tuş ızgarası (Stream Deck gibi): tasarım

Tarih: 2026-12-26 · Durum: İbrahim onayladı · Plan: `docs/superpowers/plans/2026-12-26-telefon-tuslar.md`

## Amaç
Telefon yan çevrilince kumanda, Stream Deck gibi bir tuş ızgarasına dönsün. Varsayım (Claude'un okuması, İbrahim itiraz etmedi):
telefon masada, klavyenin yanında sürekli açık durur.

## Kullanım
- Yatayda ızgara tam ekran açılır, alt menü gizlenir; dikeyde bugünkü sayfa döner.
- Bütün tuşlar aynı boyda, renkler PC'deki temadan. Açık olan ışık, mod ya da sessiz tuşu yanar.
- Birden çok tuş sayfası; sağa sola kaydırınca değişir, altta noktalar. İlk açılışta hazır bir düzen gelir.

## Tuşa atanabilenler
- Işık: aç / kapat, efekt, şema, parlaklık
- Mod: Modlar sayfasındakiler (kip)
- Ses ve medya: oynat, önceki / sonraki, ses aç / kıs, sessiz, ses çıkışı
- Bilgisayar: uygulama ya da site aç, uyut, kapat (kapatmadan önce sorar)
- Klavye: kısayol (Ctrl+Shift+M gibi), kayıtlı makrolar (2. adım)

## Ayarlar
- Yatayda ne açılsın: tuşlar / normal sayfa
- Tuş boyu: 4x2, 5x3, 6x3
- Ekran açık kalsın; bir süre dokunulmayınca kararsın
- Dokununca titreşim
- Düzenle: tuşun işi, adı, simgesi, rengi; sürükleyip yer değiştirme

## Kurallar
- Tuş düzeni PC'de saklanır, telefon değişince kaybolmaz.
- Uygulama, kısayol ve makro tuşları var olan `phone_mouse` iznini, uyut / kapat `phone_power` iznini ister.
- Ev dışında (tünel) yalnızca ışık ve bilgisayar tuşları çalışır, ötekiler soluk görünür. `EVDE` listesi gevşetilmez.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **Var olan telefon sayfasının içinde (seçilen)** | Eşleşme, tema, izin ve komutlar hazır; sayfa PC'den gelir |
| Ayrı Android uygulaması | Aynı işin ikinci kez yazılması, ikinci kurulum |
| Hazır Stream Deck uygulaması | RGB Studio'nun ışıklarını ve modlarını tanımaz |

## Adımlar (her biri ayrı güncelleme)
1. Izgara, ayarlar, düzenleme ve bugün telefondan çalışan işler. Ekranın açık kalması için Android uygulaması da güncellenir.
2. Klavye kısayolları ve makrolar.

## Kapsam dışı
Klasör, tuşa özel resim, PC'den düzenleme (düzenleme yalnızca telefonda).
