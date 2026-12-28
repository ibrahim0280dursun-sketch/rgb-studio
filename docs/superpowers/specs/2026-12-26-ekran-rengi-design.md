# Ekran rengi (İbrahim 2026-12-26'da onayladı)

> 14.49'da değişti (İbrahim'in isteği): ekran seçilebilir, her cihaz ekranın tamamını birebir renkle gösterir. Aşağıdaki "Eşleme" ve
> "Kapsam dışı: ana ekran dışındaki ekranlar" bölümleri artık geçerli değil. Güncel hâli: `docs/harita.md` > `ekran_rengi.py`.

**Neden:** film ya da oyunda ekranın rengi masaya ve kasaya taşsın.

**Ne:** "Ekran rengi" adlı bir ışık modu. Sahnede seçilen bir ya da birden çok cihaza verilir; seçim yoksa hepsine (lambalar, yani
Yeelight dışında: o, paletin ilk renginde sabit yanar). Vitrinde örnek bir film sahnesiyle oynar.

**Eşleme:** modu gösteren cihazların sahnede kapladığı alan ekranın tamamına yayılır; her LED kendi yerindeki bölgenin rengini alır.
Tek LED'li cihaz ekranın genel rengini alır. Filmin üst / alt siyah şeritleri sayılmaz.

**Korumalı video** (Netflix vb.) siyah okunur; koruma aşılmaz. 1,5 sn tam siyahtan sonra son renkler bilgisayarın sesiyle dalgalanır,
görüntü gelince ekrana dönülür. Şarkı modları kapalıysa ses dinlenmez, son renkler kısık durur.

**Yaklaşımlar**
- Seçilen: GDI `StretchBlt` ile 64 x 36'ya küçültülmüş okuma, saniyede 10 (ölçüm: 21 ms, 6 ms işlemci). Ek paket yok.
- Pillow `ImageGrab`: 38 ms, tam boy kopya.
- Desktop Duplication (DXGI): daha hızlı ama yeni paket ya da çok kod; bugünkü hız yetiyor.

**Kapsam dışı:** ana ekran dışındaki ekranlar, HDR düzeltmesi.
