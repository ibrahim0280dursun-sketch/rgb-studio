// Cihazlar sayfası: bölge listesi, seçme / gizleme ve bölge ayarı penceresi. Python: Kopru.cihaz*, Kopru.bolge_*
"use strict";

sayfalar.cihazlar = (() => {
  let zaman = null, imza = "", son = null, gizliAcik = false, bilgiler = {};

  function ciz(v) {
    const liste = document.getElementById("ch-liste");
    if (!liste) return;
    son = v;
    // liste değişmediyse yalnızca sağdaki bilgi yazıları (LED sayısı, kare/sn) yenilenir
    const yeni = JSON.stringify([v.gruplar.map(g => [g.ad, g.bolgeler.map(b => [b.id, b.baslik, b.alt, b.secili])]), v.gizli.map(b => b.id), gizliAcik]);
    if (yeni === imza) {
      for (const g of v.gruplar) for (const b of g.bolgeler) if (bilgiler[b.id]) bilgiler[b.id].textContent = b.bilgi;
      return;
    }
    imza = yeni; bilgiler = {};
    liste.replaceChildren();
    if (v.bos) liste.append(el("div", "bos", "Cihaz yok. OpenRGB açılıyor olabilir; birkaç saniye bekle."));
    for (const g of v.gruplar) {
      const k = el("section", "kart"), h = el("h2", null, g.ad), sag = el("span", "sag dizi");
      const idler = g.bolgeler.map(b => b.id);
      sag.append(dugme("Tümünü seç", "kucuk", async () => ciz(await py("cihaz_sec", idler, true))),
        dugme("Hiçbiri", "kucuk", async () => ciz(await py("cihaz_sec", idler, false))));
      h.append(sag);
      k.append(h);
      for (const b of g.bolgeler) {
        const s = el("div", "satir"), ad = el("span", "ad"), t = el("input"), bl = el("span", "bilgi", b.bilgi);
        t.type = "checkbox"; t.checked = b.secili;
        t.style.cssText = "width:20px;height:20px;accent-color:var(--vurgu)";
        t.addEventListener("change", async () => ciz(await py("cihaz_sec", [b.id], t.checked)));
        ad.append(el("div", null, b.baslik), el("div", "alt-yazi", b.alt));
        bilgiler[b.id] = bl;
        s.append(t, ad, bl, dugme("Ayarla", "kucuk", () => bolgePenceresi(b.id)),
          dugme("Gizle", "kucuk tehlike", async () => ciz(await py("cihaz_gizle", b.id, true))));
        k.append(s);
      }
      liste.append(k);
    }
    const g = document.getElementById("ch-gizli");
    g.hidden = !gizliAcik;
    g.replaceChildren(...v.gizli.map(b => {
      const s = el("div", "satir");
      s.append(el("span", "ad soluk", b.baslik), el("span", "bilgi", b.bilgi),
        dugme("👁  Göster", "kucuk", async () => ciz(await py("cihaz_gizle", b.id, false))));
      return s;
    }));
    if (gizliAcik && !v.gizli.length) g.append(el("div", "bos", "Gizli cihaz yok."));
    document.getElementById("ch-gizli-dugme").textContent = `${gizliAcik ? "▾" : "▸"}  GİZLİ CİHAZLAR (${v.gizli.length})`;
  }

  // Bölge ayarı: renk sırası testi, parlaklık, LED sayısı, ARGB fan halkası
  async function bolgePenceresi(id) {
    const b = await py("bolge_ac", id);
    if (!b) return;
    const p = pencereAc("Bölge ayarı", true), g = p.govde;
    const st = { fan: b.fan, ters: b.ters, parlaklik: b.parlaklik, led: b.led, gorunen: b.gorunen }, h = b.halka;
    const baslik = t => g.append(el("div", "baslik-alt", t)), not = t => g.append(el("p", "aciklama", t));
    const toplam = () => Math.max(1, b.boyutlanir ? st.led : (b.matris ? b.sabit : st.gorunen));
    let halkaYenile = () => {};
    g.append(el("div", "buyuk", b.baslik), el("div", "aciklama", b.cihaz));
    if (b.fan_ok) g.append(onayKutusu("Bu girişe fan bağlı", st.fan, a => { st.fan = a; }));
    g.append(onayKutusu("Işık yönünü ters çevir", st.ters, a => { st.ters = a; }));

    baslik("Renk sırası");
    not("Aşağıdan bir test rengi seç: bölge o renkte yanmalı. Başka renk görüyorsan sırayı değiştir; kırmızı, yeşil ve mavinin üçü de doğru görünene kadar dene.");
    const testKutu = el("div"), siraKutu = el("div", "ust-bosluk");
    const testCiz = secili => testKutu.replaceChildren(secenekler(b.test_renkleri, secili, r => { py("bolge_test", id, r, st.led); testCiz(r); }));
    const siraCiz = secili => siraKutu.replaceChildren(secenekler(b.siralar, secili, o => { py("bolge_sira", id, o); siraCiz(o); }));
    testCiz("Kırmızı"); siraCiz(b.sira);
    g.append(testKutu, siraKutu);

    baslik("Bu bölgenin parlaklığı");
    g.append(kaydirici("", 0, 100, st.parlaklik, x => "%" + x, x => { st.parlaklik = x; }));

    if (b.boyutlanir) {
      baslik("LED sayısı");
      not("Kaydırıcıyı son fanın son LED'i de kırmızı yanana kadar çek. Fazlası zarar vermez.");
      g.append(kaydirici("", 1, b.led_ust, st.led, x => x, x => { st.led = x; py("bolge_test", id, null, x); halkaYenile(); }));
    } else if (!b.matris) {
      baslik("LED sayısı (görünen)");
      not(`Bu bölgenin LED sayısı donanımda sabit (${b.sabit}). Buradaki sayı, efektin kaç LED üzerinden hesaplanacağını ve sahnede kaç nokta görüneceğini belirler. Tek renkli 12V girişlerde (LED_C) fan halkası çizmek için kullanışlıdır.`);
      g.append(kaydirici("", 1, 120, st.gorunen, x => x, x => { st.gorunen = x; py("bolge_canli", id, { vleds: x }); halkaYenile(); }));
    }

    if (b.fan_ok && !b.matris) {
      baslik("ARGB fan şekli");
      not("Açıkken bu girişin LED'leri düz şerit yerine fan halkaları olarak yerleşir (sahnede yuvarlak görünür). Efektler halkaların gerçek konumuna göre akar.");
      const gonder = () => { py("bolge_canli", id, { halka: h, toplam: toplam() }); halkaYenile(); };
      const fanBasi = () => Math.max(2, Math.floor(toplam() / Math.max(1, h.count)));
      if (!h.inner_leds) h.inner_leds = Math.max(1, Math.min(fanBasi() - 1, Math.round(fanBasi() * h.inner)));
      g.append(onayKutusu("ARGB fan halkası olarak göster", h.on, a => { h.on = a; gonder(); }),
        kaydirici("Fan sayısı", 1, 8, h.count, x => x, x => { h.count = x; gonder(); }));
      const kutu = el("div");
      g.append(kutu);
      halkaYenile = () => {             // 'İç + dış' seçili değilken iç halka ayarları kapalı
        const ikili = h.ring === "İç + dış", per = fanBasi();
        h.inner_leds = Math.max(1, Math.min(per - 1, h.inner_leds));
        const ic = kaydirici("İç halka", 1, per - 1, h.inner_leds, x => ikili ? `${x} / ${per} LED` : "—", x => { h.inner_leds = x; gonder(); });
        const sira = secenekler([{ k: "Sıralı", ad: "Sıralı  (önce bir halka, sonra öteki)" }, { k: "Ardışık", ad: "Ardışık  (1-3-5 bir halka, 2-4-6 öteki)" }], h.order, x => { h.order = x; gonder(); });
        const ilk = secenekler([{ k: "İç", ad: "İç halka" }, { k: "Dış", ad: "Dış halka" }], h.first, x => { h.first = x; gonder(); });
        for (const x of [ic, sira, ilk]) x.classList.toggle("kapali", !ikili);
        sira.style.opacity = ilk.style.opacity = ikili ? "" : ".35";
        sira.style.pointerEvents = ilk.style.pointerEvents = ikili ? "" : "none";
        kutu.replaceChildren(
          el("div", "aciklama", "LED'lerin konumu"), secenekler(b.halkalar, h.ring, x => { h.ring = x; gonder(); }),
          el("div", "aciklama", "İç halkadaki LED sayısı (fan başına, sadece 'İç + dış' seçiliyken)"), ic,
          el("div", "aciklama", "İç ve dış halkadaki LED sırası"), sira,
          el("div", "aciklama", "İlk LED hangi halkada"), ilk,
          el("div", "aciklama", "İlk LED'in yeri (0° = üst, saat yönünde)"),
          kaydirici("", 0, 359, ((h.start + 90) % 360 + 360) % 360, x => x + "°", x => { h.start = x - 90; }, () => gonder()),
          el("div", "aciklama", "LED sırası"),
          secenekler([{ k: true, ad: "Saat yönünde" }, { k: false, ad: "Saat yönünün tersine" }], h.cw, x => { h.cw = x; gonder(); }));
      };
      halkaYenile();
    }

    const uygulandi = el("span", "iyi sol");
    const kaydet = () => py("bolge_kaydet", id, st);
    p.alt.append(uygulandi, dugme("Vazgeç", "tehlike", () => p.kapat(null)),
      dugme("Uygula", "onay", async () => {
        await kaydet(); testCiz(null);
        uygulandi.textContent = "✓ Uygulandı (test rengi için bir renge bas)";
        setTimeout(() => { uygulandi.textContent = ""; }, 1800);
      }),
      dugme("Kaydet", "onay", async () => { await kaydet(); p.kapat(true); }));
    if (!(await p.bitti)) await py("bolge_vazgec", id);
    imza = "";
    yenile();
  }

  async function yenile() {
    if (acikSayfa === "cihazlar") ciz(await py("cihazlar"));
  }

  return {
    async ac() {
      imza = "";
      document.getElementById("ch-gizli-dugme").addEventListener("click", () => { gizliAcik = !gizliAcik; if (son) ciz(son); });
      await yenile();
      zaman = setInterval(yenile, 1000);       // kare/sn yazıları
    },
    kapat() { clearInterval(zaman); },
    olay(ad) { if (ad === "cihazlar") yenile(); },
  };
})();
