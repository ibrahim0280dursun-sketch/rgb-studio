# Yatay tuş ızgarasında kaydırıcılar: tasarım

Tarih: 2026-12-26 · Durum: İbrahim tıklanabilir örneği görüp A ve B'yi birlikte seçti ("ayarlardan seçebilelim")

## Amaç
Telefon yatayken ses ve parlaklık gibi değerler tuşa basa basa değil, kaydırarak ayarlansın; kaydırıcılar da tuşlar gibi özelleştirilsin.

## Kullanım
- Ayarlar > Kaydırıcılar: **Izgarada** (alt alta iki tuşluk yer kaplayan bir kare, istenen sayfada, sürüklenip taşınır) ya da
  **Sağda sabit** (iki kaydırıcı her sayfada sağda durur). Seçim değişince eldeki kaydırıcılar da taşınır.
- Ayarlananlar: ışık parlaklığı, efekt hızı, bilgisayarın sesi, bir uygulamanın sesi, fan hızı (bütün fanlar, sabit değer).
- Dikey sürüklenir (yatay kaydırma sayfa değiştirir). Değer dokunulan yere atlamaz, parmağın oynadığı kadar değişir.
- Simgeye dokununca ses susar / ışık kapanır, yeniden dokununca döner. Efekt hızında ve fanda simge bir şey yapmaz.
- İşi, adı, simgesi, rengi bugünkü tuş formundan.

## Kurallar
- Kaydırıcı, ızgaranın düz listesinde üstteki yerinde `kaydirici` işli tuştur; altındaki yer boş (None) kalır. Bozuk yerleşimi `deste.py` atar.
- Ayar `deste.yan`: None (ızgarada) ya da iki kaydırıcılık liste (sağda).
- Yeni bilgisayar komutu yok: `kaydirici`, `ses_ayar`, `fan_ayar`. Ev dışında ses kaydırıcıları soluk durur.

## Yaklaşımlar
| Yol | Sonuç |
|---|---|
| **A + B, ayardan (seçilen)** | Tuşlarla aynı düzen; isteyen sabit şeridi seçer |
| Yalnızca kaydırıcılardan oluşan ayrı sayfa | Sesi değiştirmek için sayfa değiştirmek gerekir |
