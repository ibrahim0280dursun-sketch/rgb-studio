// Cihazlar sayfası: bölge listesi, seçme / gizleme ve bölge ayarı penceresi. Üstte monitörlerin parlaklığı, altta WLED şeritleri.
// Python: Kopru.cihaz*, Kopru.bolge_*, Kopru.ekran_parlaklik*, Kopru.wled*
"use strict";

sayfalar.cihazlar = (() => {
  let zaman = null, imza = "", son = null, bilgiler = {};

  function ciz(v) {
    const liste = document.getElementById("ch-liste");
    if (!liste) return;
    son = v;
    // liste değişmediyse yalnızca sağdaki bilgi yazıları (LED sayısı, kare/sn) yenilenir
    const yeni = JSON.stringify([v.gruplar.map(g => [g.ad, g.bolgeler.map(b => [b.id, b.baslik, b.alt, b.secili])]), v.gizli.map(b => b.id)]);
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
        t.type = "checkbox"; t.checked = b.secili; t.className = "kutu-buyuk";
        t.addEventListener("change", async () => ciz(await py("cihaz_sec", [b.id], t.checked)));
        ad.append(el("div", null, b.baslik), el("div", "alt-yazi", b.alt));
        bilgiler[b.id] = bl;
        s.append(t, ad, bl, dugme("Ayarla", "kucuk", () => bolgePenceresi(b.id)),
          dugme("Gizle", "kucuk", async () => ciz(await py("cihaz_gizle", b.id, true))));
        k.append(s);
      }
      liste.append(k);
    }
    gizliPanel(document.getElementById("ch-gizli"), "cihazlar", "Gizlenen cihazlar",
      v.gizli.map(b => ({ id: b.id, ad: b.baslik, sag: el("span", "bilgi", b.bilgi) })),
      async idler => { let r; for (const id of idler) r = await py("cihaz_gizle", id, false); ciz(r); }, "Gizlenen cihaz yok.");
  }

  // Bölge ayarı: renk sırası testi, parlaklık, LED sayısı, ARGB fan halkası
  async function bolgePenceresi(id) {
    const b = await py("bolge_ac", id);
    if (!b) return;
    const p = pencereAc("Bölge ayarı", true), g = p.govde;
    const st = { fan: b.fan, ters: b.ters, parlaklik: b.parlaklik, led: b.led, gorunen: b.gorunen }, h = b.halka;
    const baslik = t => g.append(el("div", "baslik-alt", t)), not = t => g.append(ipucu(t));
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

  // ---- monitörlerin parlaklığı (studio/monitor.py); dokunulan satırın üstüne eski değer yazılmaz ----
  let ekranlar = "", ekranSatirlari = [], okunuyor = false, giden = 0, sonIs = 0;
  async function ekranYolla(k, v) {
    giden++;
    try { await py("ekran_parlaklik_ayar", [k], v); } catch (e) { console.error(e); } finally { giden--; sonIs = performance.now(); }
  }
  function ekranSatiri(e) {
    const s = el("div", "satir ekran-isik");
    s.append(el("span", "ad", e.ad));
    if (e.v === null) { s.append(el("span", "aciklama", EKRAN_ISIK_YOK)); return s; }
    const kay = kaydirici("", 0, 100, e.v, x => "%" + x, tekTek(x => ekranYolla(e.k, x)));
    kay.giris.setAttribute("aria-label", e.ad + " parlaklığı");
    s.append(kay);
    s.yaz = v => { kay.giris.value = v; kay.yazi.textContent = "%" + v; dolu(kay.giris); };
    return s;
  }
  async function ekranOku() {
    const kok = document.getElementById("ch-ekranlar"), basla = performance.now(), mesgul = () => giden || kok.querySelector("input:active");
    if (!kok || okunuyor || mesgul()) return;
    okunuyor = true;
    let l = null;
    try { l = await py("ekran_parlaklik"); } catch (e) { console.error(e); }
    okunuyor = false;
    if (!l || !kok.isConnected || basla < sonIs || mesgul()) return;
    const yeni = JSON.stringify(l.map(e => [e.k, e.ad, e.v === null]));
    if (yeni === ekranlar) return l.forEach((e, i) => ekranSatirlari[i].yaz?.(e.v));
    ekranlar = yeni;
    ekranSatirlari = l.map(ekranSatiri);
    kok.replaceChildren(...(l.length ? ekranSatirlari : [el("div", "bos", "Ekran bulunamadı.")]));
  }

  // ---- WLED şeritleri (studio/wled.py) ----
  let wledEkli = [], wledBulunan = [], wledIs = "";          // wledIs: süren işin yazısı; o sırada düğmeler kapalı
  function wledCiz() {
    const kok = document.getElementById("ch-wled");
    if (!kok) return;
    const satir = (w, yazi, sinif, is) => {
      const s = el("div", "satir"), ad = el("span", "ad");
      ad.append(el("div", null, w.ad), el("div", "alt-yazi", `${w.ip}  ·  ${w.led} LED`));
      s.append(ad, dugme(yazi, "kucuk " + sinif, () => is(w)));
      return s;
    };
    const yeni = wledBulunan.filter(w => !wledEkli.some(e => e.ip === w.ip));
    const durum = el("div", "bos", wledIs || (wledEkli.length || yeni.length ? "" : "Ağda WLED bulunamadı. Şerit açıksa IP adresini yazarak ekleyebilirsin."));
    durum.setAttribute("role", "status");
    kok.replaceChildren(...wledEkli.map(w => satir(w, "Sil", "tehlike", wledSil)), ...yeni.map(w => satir(w, "Ekle", "onay", w => wledEkle(w.ip))), durum,
      esit(dugme("Yeniden ara", "", wledAra), dugme("IP ile ekle", "", wledIp)));
    if (wledIs) for (const b of kok.querySelectorAll("button")) b.disabled = true;
  }
  async function wledCalis(yazi, is) {
    if (wledIs) return;
    wledIs = yazi; wledCiz();
    try { await is(); } finally { wledIs = ""; wledCiz(); }
  }
  const wledAra = () => wledCalis("WLED aranıyor…", async () => { wledEkli = await py("wled"); wledBulunan = await py("wled_bul"); });
  async function wledYaz(soru, evet, tehlikeli, yazi, ...cagri) {
    if (!(await onayla(soru + "\n\nOpenRGB yeniden başlar, bütün ışıklar birkaç saniye kesilir.", evet, tehlikeli))) return;
    await wledCalis(yazi, async () => { const r = await py(...cagri); if (!hataVarsa(r)) wledEkli = r; });
  }
  const wledEkle = ip => wledYaz(`${ip} adresindeki WLED eklensin mi?`, "Ekle", false, "Ekleniyor…", "wled_ekle", ip);
  const wledSil = w => wledYaz(`${w.ad} silinsin mi?`, "Sil", true, "Siliniyor…", "wled_sil", w.ip);
  async function wledIp() {
    const p = pencereAc("IP ile ekle"), ip = el("input");
    ip.type = "text"; ip.maxLength = 15; ip.placeholder = "ör. 192.168.1.50"; ip.style.width = "100%"; ip.setAttribute("aria-label", "WLED'in IP adresi");
    p.govde.append(aciklama("IP adresi WLED uygulamasında ve modeminin cihaz listesinde yazar."), ip);
    p.alt.append(dugme("Vazgeç", "", () => p.kapat(null)), dugme("Devam", "onay", () => { if (ip.value.trim()) p.kapat(ip.value.trim()); }));
    ip.focus();
    const v = await p.bitti;
    if (v) wledEkle(v);
  }

  async function yenile() {
    if (acikSayfa === "cihazlar") ciz(await py("cihazlar"));
  }

  return {
    async ac() {
      imza = ekranlar = "";
      const parlak = !durumu.kapali.includes("parlaklik"), wled = !durumu.kapali.includes("wled");      // Sistem > Özellikler
      document.getElementById("ch-ekran-kart").hidden = !parlak;
      document.getElementById("ch-wled-kart").hidden = !wled;
      if (parlak) ekranOku();
      if (wled) { wledCiz(); wledAra(); }
      await yenile();
      zaman = setInterval(() => { yenile(); if (parlak) ekranOku(); }, 1000);       // kare/sn yazıları
    },
    kapat() { clearInterval(zaman); },
    olay(ad) { if (ad === "cihazlar") yenile(); },
  };
})();
