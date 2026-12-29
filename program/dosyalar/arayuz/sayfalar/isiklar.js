// Işıklar sayfası (eski Önizleme + Yerleşim + Ayarlar): modlar, efekt oluşturma (olustur.js), palet, yerleşim, gruplar, şemalar, tepkiler, modlar (ısı uyarısı, oyun, bildirim) ve canlı sahne.
// Ekran, kasa, ampul ve LED şekli çizimleri sahne_cizim.js'te.
// Python: Kopru.isiklar (durum), Kopru.sahne (kutular ve LED konumları), pencere.py renkler değiştikçe (saniyede en çok 60) kare({k, y}) çağırır.
"use strict";

sayfalar.isiklar = (() => {
  const SEKMELER = [["mod", "Efektler"], ["olustur", "Oluştur"], ["yer", "Yerleşim"], ["grup", "Gruplar"], ["tepki", "Tepkiler"], ["kip", "Mod"]];
  const sekmeVar = k => k === "olustur" ? atolyeAcik() : k !== "kip" || acikModlar().length > 0;
  const atolyeAcik = () => !durumu.kapali.includes("atolye");      // Sistem > Özellikler
  let v = null;                 // py("isiklar") cevabı
  let sekme = "mod", arac = "sec", arama = "";
  let geo = null, renk = {};    // sahne ve çizim renkleri
  let onceki = null, sonraki = null, tSon = 0, aralik = 16;     // son iki kare: aradaki kareler buradan üretilir
  let surukle = null;           // {tur: "kutu" | "bant" | "merkez", ...}
  let bekleyen = null;          // bırakılan taşıma: motor yeni konumları verene kadar kutular kaydırılmış çizilir
  let raf = 0, zaman = null, tuval = null;
  let kirli = true, sonCizim = 0, sonKare = "";       // kirli: sahnede bir şey değişti, yeniden çizilecek. Çizimi etkileyen her yer bunu yazmalı, yoksa görüntü donar
  let gor = { z: 1, x: 0, y: 0 };       // sahne görünümü: yakınlaştırma ve kaydırma (ekran pikseli)
  const BAS = 20;                       // cihaz başlık şeridinin yüksekliği (ekran pikseli)
  const SERIT = 16;                     // altındaki mod şeridinin yüksekliği: cihaz hangi modlara tepki veriyor, tıklayınca değişir
  let oto = true, sigan = "";           // elle yakınlaştırılıp kaydırılana kadar cihazlar sahneye kendiliğinden sığdırılır; sigan: son sığdırılan boy
  const ikili = d => (d.classList.add("iki"), d);
  let fare = null;              // imlecin sahnedeki yeri (kısalmış başlığın tamamını göstermek için)
  const kisaltma = new Map();
  function kisalt(c, yazi, px) {        // başlık kutunun genişliğine sığmazsa sonu "…" olur (komşunun üstüne taşmaz)
    const a = yazi + "|" + Math.round(px) + "|" + c.font;
    let s = kisaltma.get(a);
    if (s === undefined) {
      s = yazi;
      while (s.length > 1 && c.measureText(s === yazi ? s : s + "…").width > px) s = s.slice(0, -1);
      if (s !== yazi) s = s.trimEnd() + "…";
      if (kisaltma.size > 500) kisaltma.clear();
      kisaltma.set(a, s);
    }
    return s;
  }

  // ---- efekt vitrini: kartların önizleme döngüleri (Kopru.vitrin) önce görünenler, sonra kalanlar olmak üzere alınır, burada oynatılır ----
  const DURGUN = matchMedia("(prefers-reduced-motion: reduce)");
  const donguler = new Map();           // mod anahtarı -> kareler (r g b, art arda); yeniden çizince kart boş kalmasın
  const taze = new Set();               // döngüsü şimdiki palet ve hızla alınmış modlar
  const gorunen = new Set();            // ekranda görünen kartların tuvalleri
  let vit = { led: 1, fps: 1 }, gozcu = null, istek = 0, vitSon = 0, imza = "";
  function vitrinKur(liste) {
    gozcu?.disconnect(); clearTimeout(istek);
    const tuvaller = [...liste.querySelectorAll("canvas")], yeni = new Set(), im = JSON.stringify([v.palet, v.hiz]);
    if (im !== imza) { imza = im; taze.clear(); }
    const al = async l => {
      for (const t of l) t.dataset.istendi = 1;
      const r = await py("vitrin", l.map(t => t.dataset.k));
      if (!r || im !== imza) return;      // bu sırada palet / hız değişti: yenisi istendi
      vit = r;
      for (const [k, b] of Object.entries(r.kareler)) { donguler.set(k, Uint8Array.from(atob(b), h => h.charCodeAt(0))); taze.add(k); }
      vitSon = 0;
    };
    let doldu = false;
    const doldur = async orta => {       // kalan kartlar, görünene yakın olandan başlayarak: kaydırınca hazır olsunlar
      if (doldu) return;
      doldu = true;
      const sira = tuvaller.map((t, i) => [Math.abs(i - orta), t]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
      while (sira.length && gozcu === bu) {
        const l = sira.splice(0, 8).filter(t => !t.dataset.istendi && !taze.has(t.dataset.k));
        if (l.length) await al(l);
      }
    };
    const bu = gozcu = new IntersectionObserver(kayit => {
      for (const { target: t, isIntersecting: var_ } of kayit) {
        if (!var_) { gorunen.delete(t); continue; }
        gorunen.add(t);
        if (!t.dataset.istendi) yeni.add(t);
      }
      clearTimeout(istek);
      istek = setTimeout(async () => {   // hızlı kaydırırken geçilen kartlar istenmez
        const iste = [...yeni].filter(t => gorunen.has(t) && !t.dataset.istendi);
        yeni.clear();
        if (iste.length) await al(iste);
        doldur(tuvaller.indexOf(iste[0]));
      }, 60);
    }, { root: liste, rootMargin: "60px 0px" });
    gorunen.clear();
    for (const t of tuvaller) { delete t.dataset.istendi; gorunen.add(t); bu.observe(t); }
    vitSon = 0;
    vitrinCiz(performance.now());       // eldeki döngüler hemen çizilir: yeniden kurulan liste bir an boş görünmesin
  }
  const vitrinTazele = () => { const l = document.querySelector("#is-govde .modlar"); if (l && sekme === "mod") vitrinKur(l); };      // palet / hız değişti
  function vitrinCiz(simdi) {            // saniyede 15, fare listedeyken 30: tuval LED başına bir piksel, aradaki geçişi tarayıcı yumuşatır
    if (simdi - vitSon < 33 || simdi - vitSon < 66 && !document.querySelector("#is-govde .modlar:hover")) return;
    vitSon = simdi;
    const n = vit.led * 3, f = DURGUN.matches ? 0 : simdi / 1000 * vit.fps, o = f % 1;
    for (const t of gorunen) {
      const d = donguler.get(t.dataset.k);
      if (!d) continue;
      const son = d.length / n, a = Math.floor(f) % son * n, b = (Math.floor(f) + 1) % son * n;
      if (t.width !== vit.led) t.width = vit.led;
      const c = t.getContext("2d"), r = c.createImageData(vit.led, 1);
      for (let i = 0, j = 0; i < n; i++) {
        r.data[j++] = d[a + i] + (d[b + i] - d[a + i]) * o;
        if (i % 3 === 2) r.data[j++] = 255;
      }
      c.putImageData(r, 0, 0);
    }
  }

  const baslik = t => el("div", "baslik-alt", t);
  const not = t => el("p", "aciklama", t);
  const uygula = async (ad, ...a) => { const r = await py(ad, ...a); if (!hataVarsa(r)) ciz(r); };

  const atolye = olusturSekmesi({ v: () => v, ciz: r => ciz(r), bitti: () => sekmeSec("mod") });
  function sekmeSec(k) {
    if (k !== "olustur") atolye.birak();
    sekme = k; arac = k === "yer" ? "tasi" : "sec";
    ciz();
    if (k === "olustur") atolye.gir();
  }

  // ================= sol panel =================
  function ciz(yeni) {
    if (yeni) v = yeni;
    kirli = true;
    const govde = document.getElementById("is-govde");
    if (!govde || !v) return;
    const liste = govde.querySelector(".modlar"), kayma = liste ? liste.scrollTop : null, ust = govde.scrollTop;
    document.getElementById("is-sekmeler").replaceChildren(...SEKMELER.filter(([k]) => sekmeVar(k)).map(([k, ad]) => {
      const say = k === "grup" && v.gruplar.length;
      return dugme(say ? `${ad} (${say})` : ad, "kucuk" + (k === sekme ? " secili" : ""), () => { if (k !== sekme) sekmeSec(k); });
    }));
    const araclar = secenekler([{ k: "sec", ad: "Seç" }, { k: "tasi", ad: "Taşı" }], arac, k => { arac = k; ciz(); }, "kucuk");
    araclar.style.setProperty("--n", 7);
    araclar.append(dugme("＋ Ekran", "kucuk", () => esyaPenceresi("ekran")), dugme("＋ Kasa", "kucuk", () => esyaPenceresi("kasa")),
      dugme("⤢ Sığdır", "kucuk", sigdir),
      Object.assign(dugme("－", "kucuk", () => yakin(1 / 1.25)), { title: "Uzaklaş" }),
      Object.assign(dugme("＋", "kucuk", () => yakin(1.25)), { title: "Yakınlaş" }));
    document.getElementById("is-arac").replaceChildren(araclar);
    const n = v.secili.length;
    document.getElementById("is-secim").textContent = arac === "sec"
      ? (n ? `${n} cihaz seçili  ·  Esc: seçimi kaldır` : "Cihaza tıkla ya da alan çiz  ·  Ctrl+A: hepsi  ·  tekerlek: yakınlaş / uzaklaş  ·  orta tuş: kaydır")
      : "Sürükle: taşı  ·  ekranın / kasanın köşesi: boyut  ·  çerçevenin sağ / alt kenarı: alan  ·  orta tuş: kaydır" + (v.akis === "Birleşik" ? "  ·  MERKEZ de sürüklenir" : "");
    ipucuYaz();
    const odak = govde.contains(document.activeElement) && document.activeElement.id;       // yeniden çizince odak kaybolmasın
    govde.replaceChildren(...{ mod: modlar, olustur: atolye.ciz, yer: yerlesim, grup: gruplar, tepki: tepkiler, kip: kipler }[sekme]());
    govde.parentNode.querySelector(":scope > .olustur-alt")?.remove();
    const alt = govde.querySelector(".olustur-alt");       // kaydırılan içeriğin dışında durur: üstünden yazı geçmediği için zemine gerek kalmaz
    if (alt) govde.after(alt);
    for (const k of govde.querySelectorAll(".dolu")) k.doldur();
    govde.scrollTop = ust;
    if (odak) document.getElementById(odak)?.focus({ preventScroll: true });
    const yeniListe = govde.querySelector(".modlar");
    if (yeniListe) {
      if (kayma !== null) yeniListe.scrollTop = kayma;
      else { const e = yeniListe.querySelector(".etkin"); if (e) e.scrollIntoView({ block: "center" }); }
    }
  }

  function ipucuYaz() {
    const i = document.getElementById("is-ipucu");
    if (!i) return;
    i.textContent = v.ipucu;
    i.classList.toggle("kotu", !!v.ses_hata);
  }

  // ---- Modlar ----
  function modlar() {
    const n = v.secili.length, liste = el("div", "modlar");
    for (const b of v.bolumler) {
      const anahtar = "isiklar:" + b.ad, bas = el("button", "bolum ac", b.ad);      // kapalı bölümler panellerle aynı ayarda (ortak.js: katli)
      bas.dataset.anahtar = anahtar;
      bas.addEventListener("click", () => {
        if (!katli.delete(anahtar)) katli.add(anahtar);
        suz();
        py("katla", anahtar, katli.has(anahtar)).catch(() => {});
      });
      liste.append(bas);
      for (const m of b.modlar) {
        const d = el("button", "mod" + (m.k === v.hedef ? " etkin" : "")), t = el("canvas"), alt = el("span", "alt"), [nokta, ...tur] = m.rozet.split("  ");
        t.width = t.height = 1; t.dataset.k = m.k;
        d.title = m.ad + (tur.length ? `  ·  ${tur.join(" ")}` : "");
        d.setAttribute("aria-pressed", m.k === v.hedef);
        alt.append(el("span", "ad", m.ad), el("span", "rozet-yazi", (m.fav ? "★ " : "") + nokta));
        d.append(t, alt);
        d.addEventListener("click", () => uygula("mod_uygula", m.k));
        liste.append(d);
      }
    }
    doldur(liste, 146, 2);
    const ara = el("input", "mod-ara"), yok = el("div", "bolum", "Bu adda efekt yok.");
    ara.type = "search"; ara.id = "is-ara"; ara.value = arama; ara.placeholder = "Efekt ara…";
    ara.setAttribute("aria-label", "Efekt ara");
    liste.append(yok);
    vitrinKur(liste);
    const suz = () => {
      const a = ara.value.trim().toLocaleLowerCase("tr");
      let bolum = null;
      arama = ara.value; yok.hidden = true;
      for (const o of liste.children) {
        if (o === yok) continue;
        if (!o.matches(".mod")) { bolum = o; o.hidden = true; o.setAttribute("aria-expanded", !!a || !katli.has(o.dataset.anahtar)); continue; }
        o.hidden = !o.querySelector(".ad").textContent.toLocaleLowerCase("tr").includes(a);
        if (!o.hidden) bolum.hidden = false;
        if (bolum.ariaExpanded === "false") o.hidden = true;      // arama kapalı bölümde de bulur
      }
      yok.hidden = !!liste.querySelector(".ac:not([hidden])");
      liste.doldur();
    };
    ara.addEventListener("input", suz);
    suz();
    const fav = v.bolumler.some(b => b.modlar.some(m => m.k === v.hedef && m.fav));
    const araclar = el("div", "dizi iki ust-bosluk");
    araclar.append(dugme(fav ? "★  Favori" : "☆  Favori", "kucuk" + (fav ? " secili" : ""), () => uygula("mod_favori")),
      dugme("✎  Düzenle", "kucuk" + (v.hedef_benim ? "" : " soluk"), async () => { if (v.hedef_atolye && !atolyeAcik()) bilgi("Bu efekti düzenlemek için Sistem > Özellikler'den Efekt Atölyesi'ni aç."); else if (v.hedef_atolye && await atolye.duzenle()) sekmeSec("olustur"); else modPenceresi(true); }),
      dugme("🗑  Sil", "kucuk" + (v.hedef_benim ? " tehlike" : " soluk"), async () => {
        if (!v.hedef_benim) return bilgi("Sadece kendi oluşturduğun modlar silinebilir.");
        if (await onayla("Bu mod silinsin mi?", "Sil", true)) { await uygula("mod_sil"); atolye.silindi(); }
      }));
    if (n) araclar.append(dugme("⟲  Genel efekte dönsün", "kucuk", () => uygula("genel_moda")));
    const yeni = dugme("＋  Yeni mod olarak kaydet", "onay tam ust-bosluk", () => modPenceresi(false));
    const bilgiYazi = ipucu(v.kaydirici_bilgi.speed);      // yazıyken üzerine gelinen kaydırıcıyı, "?"de üçünü anlatır
    bilgiYazi.classList.add("sabit");
    bilgiYazi.dataset.soru = Object.values(v.kaydirici_bilgi).join("\n\n");
    const kay = (ad, anahtar, etiket, enAz) => {
      const s = kaydirici(etiket, enAz, 100, v[ad], x => "%" + x, x => { v[ad] = x; py("kaydirici", ad, x, false); }, async x => { await py("kaydirici", ad, x, true); if (ad === "hiz") vitrinTazele(); });
      s.addEventListener("mouseenter", () => { bilgiYazi.textContent = v.kaydirici_bilgi[anahtar]; });
      return s;
    };
    return [
      el("p", "aciklama", (n ? `${n} cihaz seçili: seçtiğin mod yalnızca onlara uygulanır.` : "Seçili cihaz yok: mod bütün cihazlara uygulanır.")
        + (v.ozel ? `  Kendi modu olan cihaz: ${v.ozel}.` : "")),
      ara, liste, yeni, araclar, ...(v.goruntu ? goruntu(v.goruntu) : []), ...(v.isi_efekt ? isiEfekti() : []),
      ...(v.hedef_atolye ? [] : [baslik("Renk paleti"),
      ipucu("● 1 renk / ●● 2 renk / ●●● palet: mod renklerini bu paletten alır ve 'Renk değiştir' ile değişir. İşaretsiz modlar kendi renklerini kullanır."),
      renkListesi(v.palet, async l => { await py("palet", l); vitrinTazele(); })]),      // katmanlı efektin renkleri katmanlarındadır
      baslik("Hız, parlaklık ve yoğunluk"),
      kay("hiz", "speed", "Hız", 1), kay("parlaklik", "bright", "Parlaklık", 0), kay("yogunluk", "intensity", "Yoğunluk", 1),
      bilgiYazi,
      dugme("⚙  Kaydırıcı sınırları", "kucuk tam ust-bosluk", yuzde100Penceresi),
    ];
  }

  // ---- Ekran rengi / Animasyondan ışıklara: neyin izleneceği ----
  function goruntu(g) {
    const ekranSec = g.ekranlar.length > 1 && (!g.animasyon || g.secim === "duvar")
      ? [baslik("Hangi ekran?"), secenekler(g.ekranlar.map((ad, k) => ({ k, ad })), g.ekran < g.ekranlar.length ? g.ekran : 0, k => uygula("isik_ekran", k), "kucuk")] : [];
    if (!g.animasyon) return ekranSec;
    const girdi = el("input"), durum = not(g.secim === "dosya" ? g.dosya || "Bir GIF ya da video seç." : "");
    durum.hidden = !durum.textContent;
    girdi.type = "file"; girdi.accept = "image/gif,image/webp,video/*"; girdi.hidden = true;
    girdi.addEventListener("change", async () => {
      const d = girdi.files[0];
      if (!d) return;
      durum.hidden = false;
      try {
        durum.textContent = "Okunuyor…";
        const kareler = await animasyonCoz(d, g, y => { durum.textContent = `Okunuyor… %${y}`; });
        await uygula("isik_dosya", d.name, kareler);
      } catch (e) { durum.textContent = "Bu dosya okunamadı. Başka bir GIF ya da video dene."; }
    });
    const secim = [...g.hazir.map(k => ({ k, ad: k })), { k: "duvar", ad: "Duvar kağıdım" }, { k: "dosya", ad: "GIF / video…" }];
    return [baslik("Hangi animasyon?"),
      ipucu(`Hazır animasyonlar bütün cihazlara tek bir ekranmış gibi yayılır. Duvar kağıdın pencerelerin arkasındayken de ışıklara gelir. GIF ya da videonun ilk ${g.sn} saniyesi döner; dosya sonradan silinse de çalışır.`),
      secenekler(secim, g.secim, k => k === "dosya" ? girdi.click() : uygula("isik_animasyon", k), "kucuk"), girdi, durum,
      ...(g.dosya && g.secim !== "dosya" ? [dugme(`▶  ${g.dosya}`, "kucuk tam", () => uygula("isik_animasyon", "dosya"))] : []), ...ekranSec];
  }

  // ---- Sıcaklık efekti (isi.py); o anki derece ya da neden okunamadığı sahnenin altında yazar (ipucuYaz) ----
  const isiDerece = (etiket, ad) => kaydirici(etiket, ...v.isi_sinir[ad], v.isi[ad], x => x + "°C", null, x => uygula("isi_ayar", ad, x));
  const isiEfekti = () => [baslik("Hangi sıcaklık?"),
    ipucu("Alt derecede ve altında mavi, üst derecede ve üstünde kırmızı; arası yumuşak geçer. Sıcaklık okunamazsa ışıklar beyaz yanar."),
    secenekler(v.isi_kaynaklar, v.isi.kaynak, k => uygula("isi_ayar", "kaynak", k), "kucuk ust-bosluk"), isiDerece("Mavi (alt)", "alt"), isiDerece("Kırmızı (üst)", "ust")];

  // GIF / video -> g.en x g.boy'luk r g b kareler (base64), saniyede g.fps kare, en çok g.sn saniye. Çözme tarayıcınındır.
  async function animasyonCoz(dosya, g, ilerle) {
    const t = el("canvas"), kareler = [];
    t.width = g.en; t.height = g.boy;
    const c = t.getContext("2d", { willReadFrequently: true });
    c.imageSmoothingQuality = "high";
    const ekle = (resim, sayi) => {
      c.fillRect(0, 0, g.en, g.boy);                  // saydam yerler siyah
      c.drawImage(resim, 0, 0, g.en, g.boy);
      const k = c.getImageData(0, 0, g.en, g.boy).data.filter((_, i) => i % 4 !== 3);
      while (sayi-- > 0) kareler.push(k);
    };
    const enCok = g.fps * g.sn;
    if (dosya.type.startsWith("image/")) {
      const coz = new ImageDecoder({ data: await dosya.arrayBuffer(), type: dosya.type });
      await coz.tracks.ready;
      const n = coz.tracks.selectedTrack.frameCount;
      for (let i = 0, sn = 0; i < n && kareler.length < enCok; i++) {
        const { image } = await coz.decode({ frameIndex: i });
        sn += (image.duration || 1e5) / 1e6;
        ekle(image, Math.min(enCok, Math.max(i ? 0 : 1, Math.round(sn * g.fps))) - kareler.length);
        image.close();
        ilerle(Math.round((i + 1) / n * 100));
      }
      coz.close();
    } else {
      const video = el("video"), adres = URL.createObjectURL(dosya);
      const bekle = olay => new Promise((tamam, hata) => {
        video.addEventListener(olay, tamam, { once: true });
        video.addEventListener("error", hata, { once: true });
      });
      try {
        video.muted = true; video.preload = "auto";
        const hazir = bekle("loadeddata");
        video.src = adres;
        await hazir;
        const n = Math.min(enCok, Math.max(1, Math.floor((Number.isFinite(video.duration) ? video.duration : g.sn) * g.fps)));
        for (let i = 0; i < n; i++) {
          const geldi = bekle("seeked");
          video.currentTime = (i + .5) / g.fps;       // karenin ortası: sınırda öncekine düşmesin
          await geldi;
          ekle(video, 1);
          ilerle(Math.round((i + 1) / n * 100));
        }
      } finally { video.removeAttribute("src"); video.load(); URL.revokeObjectURL(adres); }
    }
    let yazi = "";
    for (const k of kareler) yazi += String.fromCharCode(...k);
    return btoa(yazi);
  }

  async function modPenceresi(duzenle) {
    const b = await py("mod_bilgi", duzenle);
    if (hataVarsa(b)) return;
    const p = pencereAc(duzenle ? "Modu düzenle" : "Yeni mod", true), g = p.govde;
    const ad = el("input"), aciklama = el("p", "aciklama sabit", "Bu ayarlar sadece bu moda aittir; yukarıdaki genel değerleri değiştirmez.");      // sabit yükseklik: yazı değişince pencere oynamaz
    ad.type = "text"; ad.value = b.ad;
    const kay = (alan, etiket, enAz, enCok, yaz, yazi) => {
      const s = kaydirici(etiket, enAz, enCok, b[alan], yaz, x => { b[alan] = x; aciklama.textContent = yazi; });
      s.addEventListener("mouseenter", () => { aciklama.textContent = yazi; });
      return s;
    };
    const yuzde = x => "%" + x;
    g.append(not((b.sarki ? "♪  " : "●  ") + "Temel mod: " + b.temel), el("div", "aciklama", "Modun adı"), ad,
      baslik("Renk paleti (sürükleyerek sırala)"), renkListesi(b.palet, () => {}),
      baslik("Ayarlar"),
      kay("hiz", "Hız", 1, 100, yuzde, b.bilgi.speed), kay("parlaklik", "Parlaklık", 0, 100, yuzde, b.bilgi.bright),
      kay("yogunluk", "Yoğunluk", 1, 100, yuzde, b.bilgi.intensity));
    if (b.sarki) {
      const odak = el("div", "ust-bosluk");
      const odakCiz = () => odak.replaceChildren(secenekler(b.odaklar, b.odak, o => {
        b.odak = o; odakCiz();
        aciklama.textContent = "Tümü: bütün ses.  Bas: davul ve bas (vuruşlar).  Tiz: zil, vokal ve yüksek sesler.";
      }));
      odakCiz();
      g.append(
        kay("duyarlilik", "Duyarlılık", 25, 300, yuzde, "Duyarlılık: sesin ışığa ne kadar güçlü yansıdığı. Sessiz çalan şarkıda artır, ışıklar hep tavanda kalıyorsa azalt. %100 = normal."),
        kay("hassasiyet", "Hassasiyet", 1, b.hassasiyet_ust, x => `${x}/${b.hassasiyet_ust}`, "Hassasiyet: vuruşun ne kadar kolay yakalandığı. Yüksek değer küçük vuruşları da yakalar (daha çok yanıp söner), düşük değer yalnızca belirgin vuruşlarda tepki verir."),
        el("div", "aciklama", "Tepki veren ses"), odak);
    }
    g.append(aciklama);
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => { if (ad.value.trim()) p.kapat(true); }));
    if (await p.bitti) uygula("mod_kaydet", { ...b, ad: ad.value });
  }

  async function yuzde100Penceresi() {
    // [en küçük anahtar, en büyük anahtar, ad, birim, açıklama]
    const SATIR = [["speed_min_ms", "speed_ms", "Hız", "ms", "Efektin bir turu kaç milisaniye sürsün. Küçük sayı = daha hızlı; bu yüzden %1'deki sayı %100'dekinden büyük olur."],
      ["bright_min", "bright", "Parlaklık", "%", "LED'lerin gerçek gücünün yüzde kaçı. Işıklar çok parlaksa %100'deki değeri düşür; kaydırıcı en alttayken de hafif yansın istersen %0'daki değeri yükselt."],
      ["intensity_min_ms", "intensity_ms", "Yoğunluk", "ms", "LED'in sönme süresi (iz). 0 = anında geçiş; %1'deki sayı en uzun iz, %100'deki en kısa izdir."]];
    const p = pencereAc("Kaydırıcı sınırları", true), giris = {};
    p.govde.append(ipucu("Her kaydırıcının en küçük ve en büyük ucunda kullanılacak değeri gir; kaydırıcı ikisinin arasını yüzde olarak verir."));
    const kutu = (k, etiket) => {
      const d = el("label", "sinir"), g = el("input"), [enAz, enCok] = v.yuzde100_sinir[k];
      g.type = "number"; g.min = enAz; g.max = enCok; g.value = v.yuzde100[k];
      g.title = `${enAz} - ${enCok}  (varsayılan ${v.yuzde100_varsayilan[k]})`;
      giris[k] = g;
      d.append(el("span", "alt-yazi", etiket), g);
      return d;
    };
    for (const [kAz, kCok, ad, birim, yazi] of SATIR) {
      const s = el("div", "satir dik"), bas = el("div", "bas");
      bas.append(el("b", "ad", ad), kutu(kAz, kAz === "bright_min" ? "%0'da" : "%1'de"), kutu(kCok, "%100'de"), el("span", "alt-yazi", birim));
      s.append(bas, el("div", "alt-yazi", `${yazi}  Varsayılan: ${v.yuzde100_varsayilan[kAz]} → ${v.yuzde100_varsayilan[kCok]} ${birim}.`));
      p.govde.append(s);
    }
    p.alt.append(dugme("⟲  Varsayılan", "sol", () => p.kapat("varsayilan")), dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => p.kapat("kaydet")));
    const r = await p.bitti;
    if (r === "varsayilan") uygula("yuzde100", null);
    else if (r) uygula("yuzde100", Object.fromEntries(Object.entries(giris).map(([k, g]) => [k, isNaN(parseFloat(g.value)) ? v.yuzde100[k] : parseFloat(g.value)])));
  }

  // ---- Yerleşim ----
  function yerlesim() {
    const n = v.yon_secili;
    const yonBaslik = n ? `Başlangıç ve yön  —  seçili ${n} cihaz` + (v.yon ? "" : "  (farklı yönler)") : "Başlangıç ve yön  —  bütün cihazlar";
    const cikti = [baslik("Efekt akışı"), ikili(secenekler(v.akislar, v.akis, f => uygula("akis", f))), baslik(yonBaslik)];
    if (n && v.akis === "Birleşik") cikti.push(not("Birleşik akışta bütün cihazlar tek şerittir; cihaz yönleri 'Ayrı ayrı'da geçerli."));
    const yonler = secenekler(v.yonler, v.yon, d => uygula("yon", d), "kucuk");
    yonler.classList.add("iki");
    cikti.push(yonler);
    if (v.yon_ozel) cikti.push(dugme("⟲  Seçililer genel yöne dönsün", "kucuk tam ust-bosluk", () => uygula("yon_sifirla")));
    cikti.push(ipucu("Ayrı ayrı: her cihaz efekti kendi içinde, seçtiğin yönde oynatır (tek sıra LED'lerde merkez = LED sayısının yarısı). Cihaz seçiliyken başlangıç ve yön sadece seçili cihazlara (ya da gruplarına) uygulanır.\nBirleşik: bütün cihazlar tek şerit gibidir; merkez, sahnedeki MERKEZ noktasıdır (Taşı açıkken sürükleyebilirsin; ışık merkeze en yakın LED'den başlar)."));
    const araclar = el("div", "dizi iki");
    const gerek = fn => () => v.secili.length ? fn() : bilgi("Önce sahnede bir cihaz seç.");
    for (const [yazi, eylem] of [["↕  Döndür", "rotate"], ["⇄  Ters çevir", "reverse"], ["＋  Büyüt", "grow"], ["－  Küçült", "shrink"]])
      araclar.append(dugme(yazi, "kucuk", gerek(() => uygula("arac", eylem))));
    araclar.append(dugme("⚙  LED yerleşimi", "kucuk", () => ledPenceresi(v.secili.length === 1 ? v.secili[0] : null)),
      dugme("⟲  Varsayılan yerleşim", "kucuk", async () => {
        if (await onayla("Bütün cihazlar varsayılan yerlerine dönsün mü?", "Döndür", true)) uygula("arac", "reset");
      }), dugme("◼  Şekil", "kucuk", gerek(() => sekilPenceresi(v.secili[0]))));
    cikti.push(baslik(v.secili.length ? `Seçili ${v.secili.length} cihaz` : "Seçili cihazlar"), araclar,
      ipucu("Sahnenin üstünde Taşı açıkken cihazları sürükleyebilirsin; seçili birden fazla cihaz birlikte taşınır. Bir cihaza tıklamak onu (grubuyla birlikte) seçer.\nÜstteki ＋ Ekran ve ＋ Kasa ışığı olmayan eşya ekler: cihazları onlara göre dizersin, kasa içindekilerle birlikte taşınır."));
    return cikti;
  }

  // ---- Şekil (kutunun ve LED'in): seçimdeyse bütün seçili cihazlara; sahnede hemen görünür ----
  const DURUSLAR = [{ k: 180, ad: "Duy yukarıda" }, { k: 0, ad: "Duy aşağıda" }, { k: 90, ad: "Duy solda" }, { k: 270, ad: "Duy sağda" }];
  const ORANLAR = { kare: 1, dikdortgen: 1.8, yatay: 8, dikey: 1 / 8 };       // kutunun eni / boyu
  function sekilPenceresi(id) {
    const idler = v.secili.includes(id) ? v.secili : [id], bul = () => geo.kutular.filter(k => idler.includes(k.id)), ilk = bul().find(k => k.id === id);
    if (!ilk) return;
    const p = pencereAc("Şekil  ·  " + (idler.length > 1 ? `${idler.length} cihaz` : ilk.ad)), tek = bul().every(k => k.pos.length === 1);
    p.d.classList.add("yanda");
    // dikdörtgenin ilk ölçüsü: tek sıra LED'de (şerit) sıra boyunca birleşir
    const yatay = ilk.pos.length > 1 && ilk.pos.every(q => q[1] === ilk.pos[0][1]), dikey = ilk.pos.length > 1 && ilk.pos.every(q => q[0] === ilk.pos[0][0]);
    const [en0, boy0] = yatay ? [120, 60] : dikey ? [60, 120] : [110, 70];
    let s = { tur: "daire", en: en0, boy: boy0, yon: 180, ...ilk.sekil };
    const goster = () => { for (const k of bul()) k.sekil = { ...s }; kirli = true; };
    const kaydet = async () => { goster(); const b = await py("sekil", idler, s); for (const k of kutular()) if (b[k.id]) k.kutu = b[k.id]; kirli = true; };
    const yaz = async yeni => { s = { ...s, ...yeni }; await kaydet(); ciz(); };
    const olcu = (alan, etiket) => kaydirici(etiket, 20, 600, s[alan], x => "%" + x, x => { s[alan] = x; goster(); }, kaydet);
    const kutular = () => bul().filter(k => !k.daire.length);                   // fan kutusu halkaları sarar
    const boyutla = (k, w, h) => {      // ortası yerinde; LED'ler kutuyla birlikte ölçeklenir, kesin yerleri motordan gelir (kare)
      w = Math.max(20, Math.min(geo.en, w)); h = Math.max(20, Math.min(geo.boy, h));
      const [x, y, w0, h0] = k.kutu, x1 = x + (w0 - w) / 2, y1 = y + (h0 - h) / 2;
      k.pos = k.pos.map(([a, b]) => [x1 + (a - x) / w0 * w, y1 + (b - y) / h0 * h]);
      k.kutu = [x1, y1, w, h];
      kirli = true;
    };
    const kutuKaydet = () => { ciz(); return py("kutu_boyu", Object.fromEntries(kutular().map(k => [k.id, k.kutu.slice(2)]))); };
    const kutuKenari = (i, etiket) => kaydirici(etiket, 20, i === 2 ? geo.en : geo.boy, Math.round(kutular()[0].kutu[i]), x => x, x => {
      for (const k of kutular()) boyutla(k, i === 2 ? x : k.kutu[2], i === 3 ? x : k.kutu[3]);
    }, () => { kutuKaydet(); p.govde.querySelectorAll("input")[i - 2].focus(); });      // çizim yenilenince ok tuşları çalışmayı sürdürsün
    const kutuBolumu = () => {
      if (s.tur === "ampul" || !kutular().length) return [];
      const [, , w, h] = kutular()[0].kutu, o = w / h;
      return [baslik("Kutunun biçimi"), ikili(secenekler([{ k: "kare", ad: "Kare" }, { k: "dikdortgen", ad: "Dikdörtgen" }, { k: "yatay", ad: "Yatay şerit" }, { k: "dikey", ad: "Dikey şerit" }],
        Math.abs(o - 1) < .03 ? "kare" : o >= 4 ? "yatay" : o <= .25 ? "dikey" : "dikdortgen", b => {      // kapladığı alan aynı kalır
          for (const k of kutular()) { const a = k.kutu[2] * k.kutu[3]; boyutla(k, Math.sqrt(a * ORANLAR[b]), Math.sqrt(a / ORANLAR[b])); }
          return kutuKaydet();
        })), kutuKenari(2, "En"), kutuKenari(3, "Boy")];
    };
    const ciz = () => p.govde.replaceChildren(...kutuBolumu(), baslik("LED'in şekli"),
      ikili(secenekler([{ k: "daire", ad: "Daire" }, { k: "kare", ad: "Kare" }, { k: "dikdortgen", ad: "Dikdörtgen" }, ...(tek ? [{ k: "ampul", ad: "LED ampul" }] : [])], s.tur, tur => yaz({ tur }))),
      ...(s.tur === "dikdortgen" ? [baslik("Dikdörtgenin ölçüsü"), olcu("en", "En"), olcu("boy", "Boy"),
        el("p", "aciklama", "%100 dairenin çapıdır. LED şeritte LED'ler birbirine değene kadar büyüt: tek bir bant olur.")] : []),
      ...(s.tur === "ampul" ? [baslik("Ampulün duruşu"), ikili(secenekler(DURUSLAR, s.yon, yon => yaz({ yon })))] : []),
      el("p", "aciklama", "LED'in şekli yalnızca sahnedeki çizimi değiştirir, ışık aynı kalır."));
    ciz();
    p.alt.append(altSatir(dugme("⚙  LED yerleşimi", "", () => { p.kapat(); ledPenceresi(id); }), dugme("Tamam", "onay", () => p.kapat())));
  }

  // ---- Işıksız eşyalar: ekran ve kasa ----
  const altSatir = (...d) => { const s = esit(...d); s.style.flex = 1; return s; };      // pencerenin altında eşit genişlikte düğmeler
  async function esyaPenceresi(tur, i = null) {
    if (!geo) return;
    const e = i === null ? null : geo.esyalar[i], kasa = tur === "kasa", boyutlar = sahneCizim.BOYUTLAR[tur], ayni = geo.esyalar.filter(x => x.tur === tur);
    const ad = el("input"), secim = el("div"), tamam = kasa ? "Kasa" : "Ekran";
    let boyut = e ? e.boyut : kasa ? "Orta kule" : "27″", dik = !!(e && e.dik), degisti = !e;
    const p = pencereAc(e ? (kasa ? "Kasayı düzenle" : "Ekranı düzenle") : tamam + " ekle");
    ad.type = "text"; ad.maxLength = 30; ad.style.width = "100%"; ad.setAttribute("aria-label", "Adı");
    ad.value = e ? e.ad : ayni.length || !kasa ? `${tamam} ${ayni.length + 1}` : tamam;
    const secimCiz = () => {
      const boylar = secenekler(Object.keys(boyutlar), boyut, k => { boyut = k; degisti = true; secimCiz(); });
      boylar.style.setProperty("--n", 3);
      secim.replaceChildren(baslik("Boyut"), boylar, ...(kasa ? [] : [baslik("Duruş"), secenekler([{ k: false, ad: "Yatay" }, { k: true, ad: "Dikey" }], dik, k => { dik = k; degisti = true; secimCiz(); })]));
    };
    secimCiz();
    p.govde.append(el("div", "aciklama", "Adı"), ad, secim, el("p", "aciklama", kasa
      ? "Parçaları içine sürükle: kasayı taşıyınca içindekiler de onunla gelir. Taşı açıkken köşesinden çekip boyutunu değiştirebilirsin."
      : "Ekranlar gerçek boyutlarıyla orantılı gelir. Taşı açıkken köşesinden çekip boyutunu değiştirebilirsin."));
    p.alt.append(altSatir(...(e ? [dugme("Kaldır", "tehlike", () => p.kapat("sil"))] : []),
      dugme("Vazgeç", "", () => p.kapat(null)), dugme(e ? "Kaydet" : "Ekle", "onay", () => p.kapat("kaydet"))));
    const r = await p.bitti;
    if (!r) return;
    const liste = [...geo.esyalar];
    if (r === "sil") liste.splice(i, 1);
    else {
      const [w, h] = dik ? [...boyutlar[boyut]].reverse() : boyutlar[boyut] || e.kutu.slice(2);
      let yer = e && e.kutu;
      if (!e) {                         // aynı türden sonuncunun sağına (altları hizalı); ilkse her şeyin sağına
        const son = ayni.at(-1), l = son ? ayni : [...geo.kutular, ...geo.esyalar];
        yer = [Math.max(0, ...l.map(o => o.kutu[0] + o.kutu[2])) + 20, son ? Math.max(30, son.kutu[1] + son.kutu[3] - h) : 40];
      }
      const yeni = { tur, ad: ad.value, boyut, dik, kutu: degisti ? [yer[0], yer[1], w, h] : e.kutu };
      if (e) liste[i] = yeni; else liste.push(yeni);
    }
    geo = await py("esyalar", liste);
    kirli = true;
    if (!e) { arac = "tasi"; ciz(); sigdir(); }
  }

  async function ledPenceresi(id) {
    const b = await py("led_bilgi", id);
    if (hataVarsa(b)) return;
    id = b.id;
    const p = pencereAc("LED yerleşimi  ·  " + b.baslik, true);
    p.d.style.width = "720px";          // sabit: tuval solda ortalı, LED listesi sağda (eskiden pencere içeriğe göre yayılıyordu)
    // ızgara: uzun kenar 32 hücre, kısa kenar 8'in katı: 4×4'lük kalın kareler alanı artıksız doldurur
    const HUCRE = 13, kisa = o => Math.max(8, Math.min(32, 8 * Math.round(4 * o)));
    const gx = b.en >= b.boy ? 32 : kisa(b.en / b.boy), gy = b.boy >= b.en ? 32 : kisa(b.boy / b.en);
    const cw = gx * HUCRE, ch = gy * HUCRE, X0 = 20, Y0 = 20;
    const t = el("canvas"), c = t.getContext("2d"), liste = el("div", "led-liste");
    t.width = cw + 40; t.height = ch + 40;
    let frac = b.frac, secili = null, tutulan = null, yapistir = b.yapistir;
    const cizgi = (x0, y0, x1, y1) => { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke(); };
    const ciz = () => {
      c.clearRect(0, 0, t.width, t.height);
      c.fillStyle = "rgba(255,255,255,.04)"; c.fillRect(X0, Y0, cw, ch);
      c.lineWidth = 1;
      for (let k = 1; k < gx; k++) { c.strokeStyle = (k - gx / 2) % 4 === 0 ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.07)"; cizgi(X0 + k * HUCRE, Y0, X0 + k * HUCRE, Y0 + ch); }
      for (let k = 1; k < gy; k++) { c.strokeStyle = (k - gy / 2) % 4 === 0 ? "rgba(255,255,255,.16)" : "rgba(255,255,255,.07)"; cizgi(X0, Y0 + k * HUCRE, X0 + cw, Y0 + k * HUCRE); }
      c.strokeStyle = "rgba(255,255,255,.3)"; c.lineWidth = 2; c.strokeRect(X0, Y0, cw, ch);
      for (const [fx, fy, rx, ry] of b.daire) { c.beginPath(); c.ellipse(X0 + fx * cw, Y0 + fy * ch, rx * 1.12 * cw, ry * 1.12 * ch, 0, 0, 7); c.stroke(); }
      c.lineWidth = 1; c.setLineDash([4, 4]);
      cizgi(X0 + cw / 2, Y0, X0 + cw / 2, Y0 + ch); cizgi(X0, Y0 + ch / 2, X0 + cw, Y0 + ch / 2);
      c.setLineDash([]);
      c.font = "600 10px " + renk.tip; c.textAlign = "center"; c.textBaseline = "middle";
      frac.forEach(([fx, fy], i) => {
        const x = X0 + fx * cw, y = Y0 + fy * ch, r = frac.length > 40 ? 8 : 11;
        c.beginPath(); c.arc(x, y, r, 0, 7);
        c.fillStyle = i === secili ? "#fff" : renk.vurgu; c.fill();
        c.fillStyle = i === secili ? "#000" : "#fff"; c.fillText(i + 1, x, y + 1);
      });
      for (const s of liste.children) s.classList.toggle("etkin", +s.dataset.i === secili);
    };
    const sec = i => { secili = i; py("led_sec", id, i); ciz(); };
    b.adlar.forEach((ad, i) => {
      const s = el("button", "mod", `${i + 1}  ·  ${ad}`);
      s.dataset.i = i;
      s.addEventListener("click", () => sec(i));
      liste.append(s);
    });
    const yer = e => { const k = t.getBoundingClientRect(); return [e.clientX - k.left, e.clientY - k.top]; };
    t.addEventListener("mousedown", e => {
      const [ex, ey] = yer(e);
      let en = null, uzak = 22;
      frac.forEach(([fx, fy], i) => { const d = Math.hypot(ex - X0 - fx * cw, ey - Y0 - fy * ch); if (d <= uzak) { en = i; uzak = d; } });
      if (en !== null) { sec(en); tutulan = en; }
    });
    t.addEventListener("mousemove", e => {
      if (tutulan === null) return;
      const [ex, ey] = yer(e);
      let fx = Math.max(0, Math.min(1, (ex - X0) / cw)), fy = Math.max(0, Math.min(1, (ey - Y0) / ch));
      if (yapistir && !e.shiftKey) { fx = Math.round(fx * gx) / gx; fy = Math.round(fy * gy) / gy; }
      frac[tutulan] = [fx, fy];
      ciz();
    });
    const birak = () => { if (tutulan !== null) { tutulan = null; py("led_konum", id, frac); } };
    t.addEventListener("mouseup", birak);
    t.addEventListener("mouseleave", birak);
    const sablon = async tur => { frac = await py("led_sablon", id, tur); ciz(); };
    const yan = el("div"), duzen = el("div", "led-duzen"), sablonlar = el("div", "dizi ust-bosluk");
    yan.append(liste, el("div", "ust-bosluk"), onayKutusu("Çizgilere yapıştır (Shift: serbest)", yapistir, a => { yapistir = a; py("ayar", "led_snap", a); }));
    duzen.append(t, yan);
    sablonlar.append(el("span", "aciklama", "Şablon:"), dugme(b.daire.length ? "Fan ayarına göre (varsayılan)" : "Tek sıra (varsayılan)", "kucuk", () => sablon("line")),
      dugme("Fare: üst · sağ · alt · sol", "kucuk", () => sablon("mouse")), dugme("Halka", "kucuk", () => sablon("ring")));
    p.govde.append(ipucu("Noktaları cihazdaki gerçek yerlerine sürükle. Bir LED'e tıklayınca cihazda o LED beyaz yanar (hangisi olduğunu görürsün), diğerleri söner."), duzen, sablonlar);
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => p.kapat(true)));
    ciz();
    await py("led_bitir", id, !!(await p.bitti));
    sahneAl();
  }

  // ---- Gruplar ve şemalar ----
  function gruplar() {
    const n = v.secili.length, dugmeler = el("div", "dizi iki");
    dugmeler.append(dugme("Tümünü seç", "kucuk", () => sec(gorunenler().map(k => k.id))), dugme("Seçimi kaldır", "kucuk", () => sec([])),
      dugme("▣  Grupla", "kucuk onay", () => uygula("grupla")), dugme("Gruptan çıkar", "kucuk tehlike", () => uygula("gruptan_cikar")));
    const cikti = [baslik("Seçili cihazlar"),
      not(n ? `${n} cihaz seçili. Efektler sekmesinde bir moda tıklarsan yalnızca seçili cihazlara uygulanır.` : "Sahnede cihaza tıkla, fareyle alan çiz ya da Ctrl+A ile hepsini seç."),
      dugmeler, baslik("Gruplar")];
    if (!v.gruplar.length) cikti.push(not("Henüz grup yok. Sahnede birden fazla cihaz seçip 'Grupla'ya bas. Gruptaki cihazlar birlikte seçilir, aynı modu alır ve efekt onlarda tek şerit gibi, grubun başlangıç ve yönüyle akar."));
    for (const g of v.gruplar) {
      const s = el("div", "satir dik"), d = el("div", "dizi uc");
      d.append(dugme("Seç", "kucuk onay", () => sec(g.uyeler)),
        dugme("Ad değiştir", "kucuk", async () => { const ad = await sor("Grubun adı", g.ad); if (ad) uygula("grup_ad", g.id, ad); }),
        dugme("Dağıt", "kucuk tehlike", () => uygula("grup_dagit", g.id)));
      s.append(el("b", null, `▣  ${g.ad}  ·  ${g.mod}`), el("div", "alt-yazi metin", g.adlar.map(a => "•  " + a).join("\n") + `\nYön: ${g.yon}`), d);
      cikti.push(s);
    }
    cikti.push(baslik("Kayıtlı şemalar"),
      dugme("＋  Şu anki düzeni kaydet", "onay tam", async () => { const ad = await sor("Şemanın adı (yerleşim, akış, yön, gruplar ve modlar kaydedilir)", `Şema ${v.semalar.length + 1}`); if (ad) uygula("sema_kaydet", ad); }));
    if (!v.semalar.length) cikti.push(not("Henüz şema yok."));
    for (const sm of v.semalar) {
      const s = el("div", "satir");
      s.append(el("span", "ad", (sm.fav ? "★  " : "") + sm.ad), dugme("Yükle", "kucuk onay", () => uygula("sema_yukle", sm.ad).then(sahneAl)),
        dugme(sm.fav ? "★" : "☆", "kucuk", () => uygula("sema_fav", sm.ad)),
        dugme("✎", "kucuk", async () => { const ad = await sor("Şemanın adı", sm.ad); if (ad) uygula("sema_ad", sm.ad, ad); }),
        dugme("Sil", "kucuk tehlike", async () => { if (await onayla(`'${sm.ad}' şeması silinsin mi?`, "Sil", true)) uygula("sema_sil", sm.ad); }));
      cikti.push(s);
    }
    return cikti;
  }

  // ---- Akordiyon (Tepkiler ve Mod): aynı anda tek bölüm açık, başlığında seçilenlerin özeti ----
  const acikBolum = { tepki: "klavye", kip: "isi" };
  // m: {k, ad, renk (başlıktaki nokta), acik, ac: verilirse başlıkta "Açık" kutusu, ust: bir bölümün içindeyse onun anahtarı}
  function bolme(m, ozet, ...ic) {
    const kok = el("div", "bolme"), d = el("details"), s = el("summary"), govde = el("div", "ic"), yer = m.ust || sekme;
    d.name = "is-" + yer; d.open = acikBolum[yer] === m.k;
    d.addEventListener("toggle", () => { if (d.open) acikBolum[yer] = m.k; else if (acikBolum[yer] === m.k) acikBolum[yer] = null; });
    if (m.renk) s.append(modNoktasi(m.renk));
    const yazi = el("span", "ozet");
    yazi.append(...[ozet].flat());
    s.append(Object.assign(el("b", null, m.ad), { title: m.ad }), yazi);
    govde.append(...ic);
    d.append(s, govde);
    kok.append(d);
    if (m.ac) kok.append(onayKutusu("Açık", m.acik, a => { if (a) acikBolum[yer] = m.k; m.ac(a); }));
    return kok;
  }
  const modNoktasi = r => { const n = el("i", "mod-nokta"); n.style.background = r; return n; };
  const blok = (yazi, ...ic) => { const b = el("div", "blok"); b.append(baslik(yazi), ...ic); return b; };
  const satir = (...o) => { const s = el("div", "satir"); s.append(...o); return s; };
  // renk satırı: seçilmişse yanında ilk hâline döndüren düğme; degis("") ilk hâline döndürür
  const renkSatiri = (yazi, renk, secilmis, ipucu_, degis) => {
    const s = satir(el("span", "ad", yazi), renkGirisi(renk, degis));
    if (secilmis) s.append(Object.assign(dugme("⟲", "kucuk", () => degis("")), { title: ipucu_ }));
    return s;
  };
  const satirKutusu = (yazi, acik, degis) => Object.assign(onayKutusu(yazi, acik, degis), { className: "onay ad", title: yazi });

  // ---- Tepkiler: klavye, fare, kısayollar, ortak renkler ----
  // seçeneğin küçük çizimi: tuşların hangisi yanar (0-1); x: ortadaki tuşa uzaklık, y: satır
  const DESENLER = { "Mod değiştir": (x, y) => (Math.ceil(x) + y) % 2 ? 0 : 1, "Renk değiştir": () => 1, "Sadece tuş": (x, y) => !x && !y, "Altıgen": (x, y) => Math.abs(x) + Math.abs(y) / 2 <= 1,
    "Dalga": (x, y) => 1 - Math.hypot(x, y) / 4, "Yatay satır": (x, y) => !y, "Dikey satır": x => Math.abs(x) < 1 && x >= 0, "Tüm fare": () => 1 };
  // farenin çizimi: ışıklar gövdenin üstünde üç sütun (x: -1 sol, 0 orta, 1 sağ), üç sıra (y: 0 düğmeler ve tekerlek); tıklanan sol düğmedir
  const FARE = [[10, 12], [17, 10], [24, 12], [9, 25], [17, 25], [25, 25], [11, 35], [17, 37], [23, 35]];
  const FARE_DESENLERI = { "Mod değiştir": (x, y) => (x + y) % 2 ? 0 : 1, "Renk değiştir": () => 1, "Sadece tuş": (x, y) => x < 0 && !y, "Altıgen": (x, y) => x < 1 && y < 2,
    "Dikey satır": (x, y) => x < 0 && 1 - y * .3, "Tüm fare": () => 1 };
  const FARE_GOVDESI = '<path d="M17 1C8 1 3 7 3 17v10c0 10 5 16 14 16s14-6 14-16V17C31 7 26 1 17 1ZM3 18.5h28M17 1v4M17 15v3.5" fill="none" stroke="currentColor" stroke-width="1.5" opacity=".5"/>';
  const tepkiAdi = s => { const a = s.replace(/^Tuş ışığı \((.+)\)$/, "$1"); return a[0].toLocaleUpperCase("tr") + a.slice(1); };
  function tepkiSecimi(tur, liste, secili, isik) {
    const d = secenekler(liste.map(k => ({ k, ad: tepkiAdi(k) })), secili, o => uygula("tepki", tur, o)), fare = tur === "ms";
    d.classList.add("desenler", tur);
    liste.forEach((k, i) => {
      const ad = tepkiAdi(k), yanar = (fare ? FARE_DESENLERI : DESENLER)[ad] || (() => 0), c = el("span");
      const nokta = (cx, cy, g, ton) => `<circle cx="${cx}" cy="${cy}" r="2.8" fill="${!g ? "currentColor" : ad === "Renk değiştir" ? `hsl(${ton} 90% 62%)` : isik}" opacity="${g > 0 ? .15 + .85 * g : .18}"/>`;
      c.innerHTML = fare ? `<svg viewBox="0 0 34 44" aria-hidden="true">${FARE_GOVDESI}${FARE.map(([cx, cy], n) => nokta(cx, cy, +yanar(n % 3 - 1, Math.floor(n / 3)), n * 38)).join("")}</svg>`
        : `<svg viewBox="0 0 56 24" aria-hidden="true">${[-1, 0, 1].flatMap(y => [-3, -2, -1, 0, 1, 2, 3].map(x => {
          const px = x + (y ? .5 : 0);
          return nokta(26 + px * 8, 12 + y * 8, Math.max(0, +yanar(px, y)), (x + 3) * 48);
        })).join("")}</svg>`;
      d.children[i].prepend(c.firstChild);
    });
    return doldur(d, 92, 3);
  }
  function tepkiler() {
    const t = v.tepki, k = v.kilit, kapali = durumu.kapali.includes("tepki"), cikti = [];
    // tuş ışığının rengi: seçilmediyse program tepki renklerinden modun renginden ayrışanı kullanır
    const isik = tur => {
      const r = t.isik[tur];
      return renkSatiri("Renk" + (r ? "" : "  (kendisi seçer)"), r || t.renkler[0].rgb, r, "Rengi program seçsin", x => uygula("tepki_isik", tur, x));
    };
    // süre saniyenin onda biri adımlarla; dalgalarda aynı yol o sürede alınır
    const sure = tur => {
      const [sn, ozel] = t.sure[tur], yaz = x => (x / 10).toLocaleString("tr") + " sn";
      const s = kaydirici("Süre", t.sure.sinir[0] * 10, t.sure.sinir[1] * 10, Math.round(sn * 10), yaz, null, x => uygula("tepki_sure", tur, x / 10));
      s.classList.add("satir");
      if (ozel) s.append(Object.assign(dugme("⟲", "kucuk", () => uygula("tepki_sure", tur, 0)), { title: "Varsayılan süre" }));
      return s;
    };
    const secim = (tur, yazi, liste, not_) => {
      const b = blok(yazi, ipucu(not_), tepkiSecimi(tur, liste, t[tur], t.isik[tur] || t.renkler[0].rgb));
      b.classList.add("genis");
      return b;
    };
    if (t.hata) cikti.push(el("p", "kotu", t.hata));

    const tuslar = el("div", "dizi uc kilit-tuslar"), kilitli = [["caps", "Caps Lock"], ["num", "Num Lock"], ["scroll", "Scroll Lock"]];
    for (const [a, ad] of kilitli) tuslar.append(Object.assign(onayKutusu(ad.split(" ")[0], k[a], x => uygula("kilit", a, x)), { title: ad }));
    const kilit = blok("Kilit tuşları", ipucu("Açıkken o tuş seçtiğin renkte yanık kalsın (program arka plandayken de):"), tuslar,
      satir(el("span", "ad", "Açıkken yanacağı renk"), renkGirisi(k.renk, x => uygula("kilit_renk", x, false))),
      satir(satirKutusu("Açılıp kapanınca yanıp sönsün", k.yanip, x => uygula("kilit", "yanip", x)), renkGirisi(k.yanip_renk, x => uygula("kilit_renk", x, true))),
      el("p", "aciklama metin", k.bilgi),
      dugme("Klavyede göster", "kucuk tam ust-bosluk", async () => { if (!(await py("kilit_goster"))) bilgi("Cihazlarında kilit tuşu LED'i bulunamadı."); }));
    const acikKilit = kilitli.filter(([a]) => k[a]).map(x => x[1]).join(", ");
    cikti.push(bolme({ k: "klavye", ad: "Klavye" }, [!kapali && t.kb !== "Kapalı" && tepkiAdi(t.kb), acikKilit].filter(Boolean).join("  ·  ") || "Kapalı",
      ...(kapali ? [] : [secim("kb", "Tuşa basınca", t.kb_sec, "Sadece tuş: yalnızca basılan tuş yanıp söner.\nAltıgen: basılan tuşla birlikte çevresindeki altı tuş da yanıp söner.\nDalga: basılan tuştan bir ışık dalgası çıkar ve sahnedeki gerçek mesafelere göre kasa fanlarına, fareye, bütün cihazlara yayılır.\nYatay satır: ışık yalnızca basılan tuşun satırında iki yana yayılır."),
        blok("Tuş ışığı", isik("kb"), sure("kb"))]), kilit));
    if (!kapali) cikti.push(bolme({ k: "fare", ad: "Fare" }, tepkiAdi(t.ms),
      secim("ms", "Tıklayınca", t.ms_sec, "Sadece tuş: yalnızca tıklanan düğme yanıp söner.\nAltıgen: tıklanan düğmenin ışığıyla birlikte yakınındaki ışıklar (en çok altı).\nDikey satır: ışık yalnızca tıklanan düğmenin sütununda öne ve arkaya yayılır.\nTüm fare: farenin bütün ışıkları yanıp söner."),
      blok("Tıklama ışığı", isik("ms"), sure("ms"))));

    const kisayollar = v.kisayollar.map((h, i) => {
      const ad = el("span", "ad");
      ad.append(el("span", null, h.tuslar), el("span", "alt-yazi", "  →  " + h.eylem));
      return satir(ad, dugme("✎", "kucuk", () => kisayolPenceresi(i)), dugme("Sil", "kucuk tehlike", () => uygula("kisayol_sil", i)));
    });
    const kisa = blok("Kısayollar", ipucu("Bir ya da aynı anda birkaç klavye tuşu / fare düğmesi; program arka plandayken de çalışır."),
      ...(kisayollar.length ? kisayollar : [not("Henüz kısayol yok.")]), dugme("＋  Kısayol ekle", "onay tam ust-bosluk", () => kisayolPenceresi(null)));
    kisa.classList.add("genis");
    cikti.push(bolme({ k: "kisayol", ad: "Kısayol tuşları" }, kisayollar.length ? `${kisayollar.length} kısayol` : "Yok", kisa));

    // yalnızca "Renk değiştir" bir tuşa ya da tepkiye atanmışken
    if (v.kisayollar.some(h => h.k === "color") || !kapali && [t.kb, t.ms].includes("Renk değiştir")) cikti.push(bolme({ k: "renk", ad: "Tepki renkleri" }, t.gecis === "random" ? "Rastgele" : t.renkler.map(r => modNoktasi(r.rgb)),
      blok("'Renk değiştir' neye geçsin", secenekler([{ k: "list", ad: "Atadığım renkler" }, { k: "random", ad: "Rastgele renk" }], t.gecis, o => uygula("renk_gecis", o))),
      blok("Atadığım renkler", renkListesi(t.renkler, l => py("tepki_renkleri", l), { tik: false, ekle: "＋  Renk" }),
        ipucu("'Atadığım renkler' seçiliyse 'Renk değiştir' sırayla bunlara geçer. Tuş ışığının rengi seçilmediyse o da bunlardan, modun renginden en çok ayrışanı olur."))));
    return cikti;
  }

  // ---- Mod sekmesi: bir olay olunca efektin üstüne çıkan ışıklar; hangi cihazlarda yanacakları burada ve sahnede cihazın altındaki şeritten seçilir ----
  const MODLAR = [{ k: "isi", oz: "isi_uyari", ad: "Isı uyarısı", kisa: "Isı", renk: "#ff6b4a" }, { k: "oyun", oz: "oyun", ad: "Oyun (CS2)", kisa: "Oyun", renk: "#ffc233" }, { k: "bildirim", oz: "bildirim", ad: "Bildirim ışığı", kisa: "Bildirim", renk: "#35c3ff" }];
  const acikModlar = () => MODLAR.filter(m => !durumu.kapali.includes(m.oz));      // Sistem > Özellikler'de kapalı olan hiçbir yerde görünmez
  const modRengi = m => v.mod_renk[m.k] || m.renk;
  const modAcik = k => (k === "isi" ? v.isi.uyari : v[k].acik) && v.olaylar[k].some(o => o.acik);
  const modda = (k, id) => v.olaylar[k].some(o => o.acik && o.cihazlar.includes(id));
  const cihazinModlari = id => acikModlar().filter(m => modAcik(m.k) && modda(m.k, id));
  function modAyari(k) { acikBolum.kip = k; if (sekme === "kip") ciz(); else sekmeSec("kip"); }
  // sağ tuş menüsünde ve şeride tıklayınca: cihazları modun bütün olaylarına ekle / hepsinden çıkar
  const modMenusu = idler => acikModlar().map(m => !modAcik(m.k) ? [`○  ${m.ad} kapalı, ayarını aç`, () => modAyari(m.k)]
    : idler.every(z => modda(m.k, z)) ? [`－  ${m.ad} modundan çıkar`, () => uygula("mod_cihaz", m.k, idler, false)]
      : [`＋  ${m.ad} moduna ekle`, () => uygula("mod_cihaz", m.k, idler, true)]);
  function kipler() {
    const hepsi = v.bolgeler.map(c => c.id), b = v.bildirim, o = v.oyun;
    const cihazlar = (m, x) => {
      const l = el("div", "kutular");
      for (const c of v.bolgeler) l.append(Object.assign(onayKutusu(c.ad, x.cihazlar.includes(c.id), a => uygula("mod_cihaz", m, [c.id], a, x.k)), { title: c.ad }));
      return blok("Hangi cihazlar yansın", l, esit(dugme("Tümünü ekle", "kucuk", () => uygula("mod_cihaz", m, hepsi, true, x.k)), dugme("Tümünü çıkar", "kucuk", () => uygula("mod_cihaz", m, hepsi, false, x.k))));
    };
    const cihazOzeti = x => {
      const l = v.bolgeler.filter(c => x.cihazlar.includes(c.id));
      return !l.length ? "cihaz seçilmedi" : l.length === hepsi.length ? "bütün cihazlar" : l.length === 1 ? l[0].ad.split(" › ")[0] : `${l.length} cihaz`;
    };
    // modun bir olayı (kaynak, tepki, uygulama): kendi "Açık" kutusu, kendi cihazları
    const olay = (m, x, ac, ozet, ...ic) => bolme({ k: x.k, ad: x.ad, ust: m, acik: x.acik, ac }, ozet, ...ic, cihazlar(m, x));
    const mod = (m, acik, ac, yazi, aciklama, ...ic) => {
      const b = blok(yazi, ipucu(aciklama), ...ic);
      b.classList.add("genis");
      return bolme({ ...m, renk: modRengi(m), acik, ac }, acik ? v.olaylar[m.k].filter(x => x.acik).map(x => x.ad).join(", ") || "Hiçbiri seçilmedi" : "", b,
        blok("Modun rengi", renkSatiri("Başlıkta ve cihazların altında", modRengi(m), v.mod_renk[m.k], "İlk rengine dön", x => uygula("mod_rengi", m.k, x))));
    };
    const [isi, oyun, bildirim] = MODLAR;
    return [
      mod(isi, v.isi.uyari, x => uygula("isi_ayar", "uyari", x), "Ne zaman yansın",
        "Seçilen derece aşılınca seçtiğin cihazlar kırmızı yanıp söner: hangi efekt açık olursa olsun, ışıklar kapalıyken de. 5 derece soğuyunca biter. Ekran kartının ve işlemcinin derecesi de cihazları da ayrıdır. Telefon sayfası açıksa orada da yazar.",
        ...v.olaylar.isi.map(x => {
          const derece = kaydirici("Derece", ...v.isi_sinir.derece, x.derece, y => y + "°C", null, y => uygula("isi_kaynak", x.k, x.acik, y));
          derece.classList.add("satir");
          return olay("isi", x, a => uygula("isi_kaynak", x.k, a, x.derece), `${x.derece}°C  ·  ${cihazOzeti(x)}`, blok("Kaç derecede", derece));
        })),
      mod(oyun, o.acik, x => uygula("oyun_isik", "acik", x), "Neye tepki versin",
        "Her olay kendi cihazlarında yanar: can klavyede, öldürme farede gibi. Can azaldıkça ışık kırmızıya döner; ölünce beyaz, öldürünce mavi, bombada turuncu, raunt kazanılınca yeşil, kaybedilince mor yanıp söner. Oyun kapanınca ışıkların eski hâline döner.\nVeriyi CS2 kendisi gönderir. Bunun için oyunun cfg klasörüne küçük bir dosya konur, kapatınca silinir.",
        ...v.olaylar.oyun.map(x => olay("oyun", x, a => uygula("oyun_isik", x.k, a), cihazOzeti(x))),
        ...(o.hata ? [el("p", "kotu", o.hata)] : o.acik ? [not("CS2 açıksa bir kez yeniden başlat: ayarı yalnızca açılırken okur.")] : [])),
      mod(bildirim, b.acik, x => uygula("bildirim_ac", x), "Hangi uygulamalar",
        "Seçtiğin uygulamadan Windows bildirimi gelince o uygulamanın cihazları üç saniye yanıp söner, sonra önceki görünüm sürer. Art arda gelen bildirimlerde en çok 20 saniyede bir yanar; Windows'ta rahatsız etme açıkken (tam ekran oyunda kendiliğinden açılması da dahil) ve ışıklar kapalıyken yanmaz. Yalnızca bildirimin hangi uygulamadan geldiğine bakılır, içeriği okunmaz.",
        ...(b.acik && b.hata ? [el("p", "kotu", b.hata)] : []),
        ...v.olaylar.bildirim.map(x => olay("bildirim", x, a => uygula("bildirim_uygulama", x.k, a, x.renk), [el("span", null, cihazOzeti(x)), modNoktasi(x.renk)],
          blok("Işığın rengi", renkSatiri("Bildirim gelince", x.renk, false, "", y => uygula("bildirim_uygulama", x.k, x.acik, y))))),
        el("p", "aciklama metin", "Uygulama, ilk bildirimi gelince bu listeye kapalı olarak eklenir.")),
    ].filter((_, i) => acikModlar().includes(MODLAR[i]));
  }

  async function kisayolPenceresi(index) {
    const eski = index === null ? null : v.kisayollar[index];
    const p = pencereAc(eski ? "Kısayolu düzenle" : "Kısayol ekle", true), g = p.govde;
    let eylem = eski ? eski.k : v.eylemler[0][0], tuslar = [], kaydedildi = "";
    const eylemler = el("div"), kutu = el("div", "tus-kutu", eski ? eski.tuslar + "   (değiştirmek için yeni tuşlara bas)" : "Bekleniyor…"), tani = el("div", "tani"), hata = el("p", "kotu");
    const eylemCiz = () => eylemler.replaceChildren(secenekler(v.eylemler.map(([k, ad]) => ({ k, ad })), eylem, k => { eylem = k; eylemCiz(); }, "kucuk"));
    eylemCiz();
    g.append(el("div", "aciklama", "Ne yapsın?"), eylemler, el("div", "aciklama ust-bosluk", "Tuşlara aynı anda bas ve bırak (klavye ya da fare düğmesi; sol tık olmaz):"), kutu, hata,
      ipucu("Farenin yan / ek tuşları burada görünmüyorsa: farenin DPI tuşu gibi bazı tuşları Windows'a hiç ulaşmaz, fare kendi içinde işler. Farenin yazılımında (ör. SteelSeries GG > fare > Düğmeler) o tuşa kullanmadığın bir klavye tuşu ya da birleşimi ata (ör. F13 ya da Ctrl + Alt + F12), sonra burada o tuşa bas."),
      el("div", "aciklama", "Gelen olaylar (tuşa basınca hiçbir şey çıkmıyorsa o tuş Windows'a ulaşmıyor):"), tani);
    await py("kisayol_basla");
    const yokla = setInterval(async () => {
      const d = await py("kisayol_durum");
      if (d.tuslar.length) { tuslar = d.tuslar; kutu.textContent = d.etiket + (d.bitti ? "" : "  …"); }
      hata.textContent = d.hata || "";
      tani.textContent = kaydedildi || d.olaylar.join("\n");
    }, 100);
    p.alt.append(dugme("⟲  Yeniden kaydet", "sol", () => { tuslar = []; kutu.textContent = "Bekleniyor…"; py("kisayol_basla"); }),
      dugme("Tanı kaydı", "", async () => { kaydedildi = "Kaydedildi: " + await py("kisayol_tani"); }),
      dugme("Vazgeç", "tehlike", () => p.kapat(null)),
      dugme("Kaydet", "onay", async () => {
        const r = await py("kisayol_kaydet", tuslar, eylem, index);
        if (r.hata) kutu.textContent = r.hata; else p.kapat(r);
      }));
    const r = await p.bitti;
    clearInterval(yokla);
    if (r) ciz(r); else py("kisayol_bitir");
  }

  // ================= sahne =================
  async function sahneAl() {
    const g = await py("sahne");
    geo = g;
    bekleyen = null;
    kirli = true;
    if (v && g.kutular.some(k => !(k.id in v.hal))) ciz(await py("isiklar"));      // sonradan takılan cihaz: modları ve adı gelsin
  }

  const gorunenler = () => !geo ? [] : geo.kutular.filter(k => !geo.gizli.includes(k.id));     // Cihazlar'da gizlenen hiçbir sekmede çizilmez
  const grubu = id => { const g = v.gruplar.find(g => g.uyeler.includes(id)); return g ? g.uyeler : [id]; };
  const sec = idler => uygula("sec", idler);

  function olcu() {                     // dünya (1000×620) -> tuval pikseli
    const W = tuval.clientWidth, H = tuval.clientHeight, s = Math.min(W / geo.en, H / geo.boy) * gor.z;
    return { s, ox: (W - geo.en * s) / 2 + gor.x, oy: (H - geo.boy * s) / 2 + gor.y, W, H };
  }
  function dunya(e) {
    const k = tuval.getBoundingClientRect(), o = olcu();
    return [(e.clientX - k.left - o.ox) / o.s, (e.clientY - k.top - o.oy) / o.s];
  }
  function basliktaki(x, y) {           // başlık şeridi: {k, yer: "kutu" (seçim) | "disli" (LED yerleşimi) | "ad"}
    const l = gorunenler(), s = olcu().s;
    for (let i = l.length - 1; i >= 0; i--) {
      const [bx, by, bw] = l[i].kutu;
      if (x >= bx && x <= bx + bw && y >= by - BAS / s && y < by)
        return { k: l[i], yer: x < bx + 20 / s ? "kutu" : (bw * s >= 70 && x > bx + bw - 20 / s ? "disli" : "ad") };
    }
    return null;
  }
  function seritYeri(k, [x, y, w, h], hepsi, p) {      // mod şeridi: kutunun altında; orada başka bir cihaz varsa kutunun içinde, onun başlığının üstünde. p: bir ekran pikseli
    if (!acikModlar().length) return [x, y + h, w, 0];
    const alt = y + h, ustler = hepsi.filter(({ id, kutu: [a, b, c, e] }) => id !== k.id && a < x + w && a + c > x && b - BAS * p < alt + SERIT * p && b + e > alt).map(z => z.kutu[1] - BAS * p);
    return [x, ustler.length ? Math.max(y, Math.min(alt, ...ustler) - SERIT * p) : alt, w, SERIT * p];
  }
  function seritteki(x, y) {
    const l = gorunenler(), p = 1 / olcu().s;
    return l.findLast(k => { const [a, b, w, h] = seritYeri(k, k.kutu, l, p); return x >= a && x <= a + w && y >= b && y < b + h; }) || null;
  }
  function degistir(k) {                // seçimi (grubuyla birlikte) açar / kapatır
    const g = grubu(k.id), kume = new Set(v.secili);
    if (kume.has(k.id)) g.forEach(z => kume.delete(z)); else g.forEach(z => kume.add(z));
    return sec([...kume]);
  }
  function tekerlek(e) {                // imlecin altındaki nokta yerinde kalarak yakınlaşır / uzaklaşır
    if (!geo) return;
    e.preventDefault();
    const k = tuval.getBoundingClientRect(), [wx, wy] = dunya(e);
    gor.z = Math.max(.4, Math.min(6, gor.z * (e.deltaY < 0 ? 1.15 : 1 / 1.15)));
    oto = false;
    const o = olcu();
    gor.x += e.clientX - k.left - (o.ox + wx * o.s);
    gor.y += e.clientY - k.top - (o.oy + wy * o.s);
    kirli = true;
  }
  function sigdir() {                   // görünen cihazlar ve eşyalar tuvali doldursun (eskiden bütün alan sığardı: üstte / altta boşluk kalırdı)
    const l = [...gorunenler(), ...geo.esyalar].map(k => k.kutu), W = tuval.clientWidth, H = tuval.clientHeight, pay = 26;
    gor = { z: 1, x: 0, y: 0 };
    kirli = oto = true;
    if (!l.length || !W || !H) return;
    const x0 = Math.min(...l.map(b => b[0])) - pay, y0 = Math.min(...l.map(b => b[1])) - pay * 2,      // üstte başlık şeridi var
      x1 = Math.max(...l.map(b => b[0] + b[2])) + pay, y1 = Math.max(...l.map(b => b[1] + b[3])) + pay;
    const s = Math.min(W / (x1 - x0), H / (y1 - y0)), z = Math.max(.4, Math.min(6, s / Math.min(W / geo.en, H / geo.boy)));
    const s1 = Math.min(W / geo.en, H / geo.boy) * z;
    gor = { z, x: (geo.en / 2 - (x0 + x1) / 2) * s1, y: (geo.boy / 2 - (y0 + y1) / 2) * s1 };
  }
  function yakin(k) {                   // ＋ / － düğmeleri: sahnenin ortası yerinde kalır
    const z = Math.max(.4, Math.min(6, gor.z * k)), r = z / gor.z;
    gor = { z, x: gor.x * r, y: gor.y * r };
    kirli = true; oto = false;
  }
  function kenar(x, y) {                // çerçevenin sürüklenebilen sağ / alt kenarı: {x, y} ya da null
    const t = 7 / olcu().s;
    const kx = Math.abs(x - geo.en) < t && y > -t && y < geo.boy + t, ky = Math.abs(y - geo.boy) < t && x > -t && x < geo.en + t;
    return kx || ky ? { x: kx, y: ky } : null;
  }
  function altindaki(x, y) {
    const l = gorunenler();
    for (let i = l.length - 1; i >= 0; i--) { const [bx, by, bw, bh] = l[i].kutu; if (x >= bx && x <= bx + bw && y >= by && y <= by + bh) return l[i]; }
    return null;
  }

  function esyadaki(x, y) {              // {i, yer: "kose" | "disli" | "ad" | "ic"}; Seç'te içi boş alan sayılır (üstünden alan çizilir)
    const s = olcu().s, t = 9 / s;
    for (let i = geo.esyalar.length - 1; i >= 0; i--) {
      const [bx, by, bw, bh] = geo.esyalar[i].kutu, ic = x >= bx && x <= bx + bw;
      if (arac === "tasi" && Math.abs(x - bx - bw) < t && Math.abs(y - by - bh) < t) return { i, yer: "kose" };
      if (ic && y >= by - BAS / s && y < by) return { i, yer: x > bx + bw - 20 / s ? "disli" : "ad" };
      if (ic && arac === "tasi" && y >= by && y <= by + bh) return { i, yer: "ic" };
    }
    return null;
  }

  function fareBas(e) {
    if (!geo || !v) return;
    kirli = true;
    if (e.button === 1) { e.preventDefault(); surukle = { tur: "kay", sx: e.clientX, sy: e.clientY, gx: gor.x, gy: gor.y }; return; }
    if (e.button !== 0) return;
    const [x, y] = dunya(e), serit = seritteki(x, y);
    if (serit) {
      const idler = v.secili.includes(serit.id) ? v.secili : [serit.id];
      menuAc(e.clientX, e.clientY, [idler.length > 1 ? `${idler.length} cihaz seçili` : serit.ad, ...modMenusu(idler)]);
      return;
    }
    const bas = basliktaki(x, y), k = bas ? bas.k : altindaki(x, y);
    const es = !k && esyadaki(x, y), kn = !k && es?.yer !== "kose" && kenar(x, y);
    if (kn) {                           // alan, cihazların ve MERKEZ'in kapladığı yerden küçülemez
      const l = [...geo.kutular, ...geo.esyalar].map(b => b.kutu);
      surukle = { tur: "alan", kn, enAz: Math.max(1000, geo.merkez[0], ...l.map(b => b[0] + b[2])), boyAz: Math.max(620, geo.merkez[1], ...l.map(b => b[1] + b[3])) };
      return;
    }
    if (bas && bas.yer === "disli") { sekilPenceresi(k.id); return; }
    if (bas && bas.yer === "kutu") { degistir(k); return; }
    if (arac === "tasi" && v.akis === "Birleşik" && Math.hypot(x - geo.merkez[0], y - geo.merkez[1]) < 16) { surukle = { tur: "merkez" }; return; }
    if (es && es.yer === "disli") { esyaPenceresi(geo.esyalar[es.i].tur, es.i); return; }
    if (es && es.yer === "kose") { const o = geo.esyalar[es.i]; surukle = { tur: "boyut", i: es.i, oran: o.tur === "ekran" ? o.kutu[3] / o.kutu[2] : 0 }; return; }
    if (es && arac === "tasi") {        // kasa, ortası içinde kalan cihazlarla birlikte taşınır
      const { tur, kutu: [ex, ey, ew, eh] } = geo.esyalar[es.i];
      const icinde = ({ kutu: [bx, by, bw, bh] }) => bx + bw / 2 >= ex && bx + bw / 2 <= ex + ew && by + bh / 2 >= ey && by + bh / 2 <= ey + eh;
      surukle = { tur: "kutu", esya: es.i, idler: tur === "kasa" ? geo.kutular.filter(icinde).map(z => z.id) : [], x0: x, y0: y, dx: 0, dy: 0 };
      return;
    }
    if (!k) { surukle = { tur: "bant", x0: x, y0: y, x1: x, y1: y, ekle: e.ctrlKey }; return; }
    const g = grubu(k.id);
    if (arac === "sec") {
      degistir(k);
      return;
    }
    let idler = v.secili;
    if (!idler.includes(k.id)) { idler = e.ctrlKey ? [...new Set([...idler, ...g])] : g; sec(idler); }
    surukle = { tur: "kutu", idler, x0: x, y0: y, dx: 0, dy: 0 };
  }
  function fareOyna(e) {
    const eski = fare;
    fare = geo && e.target === tuval ? dunya(e) : null;
    if (fare || eski || surukle) kirli = true;
    if (fare && !surukle) {
      const kn = kenar(fare[0], fare[1]), kose = !altindaki(fare[0], fare[1]) && esyadaki(fare[0], fare[1])?.yer === "kose";
      tuval.style.cursor = seritteki(fare[0], fare[1]) ? "pointer" : kose ? "nwse-resize" : !kn ? "" : kn.x && kn.y ? "nwse-resize" : kn.x ? "ew-resize" : "ns-resize";
    }
    if (!surukle || !geo) return;
    if (surukle.tur === "kay") { oto = false; gor.x = surukle.gx + e.clientX - surukle.sx; gor.y = surukle.gy + e.clientY - surukle.sy; return; }
    const [x, y] = dunya(e);
    if (surukle.tur === "alan") {
      if (surukle.kn.x) geo.en = Math.max(surukle.enAz, Math.min(8000, Math.round(x / 10) * 10));
      if (surukle.kn.y) geo.boy = Math.max(surukle.boyAz, Math.min(5000, Math.round(y / 10) * 10));
    } else if (surukle.tur === "boyut") {      // ekran oranını korur, kasanın eni ve boyu ayrı ayrı
      const b = geo.esyalar[surukle.i].kutu, o = surukle.oran;
      b[2] = Math.max(120, Math.min(geo.en - b[0], o ? (geo.boy - b[1]) / o : Infinity, x - b[0]));
      b[3] = o ? b[2] * o : Math.max(120, Math.min(geo.boy - b[1], y - b[1]));
    } else if (surukle.tur === "merkez") geo.merkez = [Math.max(0, Math.min(geo.en, x)), Math.max(0, Math.min(geo.boy, y))];
    else if (surukle.tur === "bant") { surukle.x1 = x; surukle.y1 = y; }
    else if (surukle.tur === "kutu") {                              // hep birlikte taşınır; alan dışına taşan olmasın
      const l = geo.kutular.filter(k => surukle.idler.includes(k.id)).map(k => k.kutu);
      if (surukle.esya !== undefined) l.push(geo.esyalar[surukle.esya].kutu);
      surukle.dx = Math.max(Math.max(...l.map(b => -b[0])), Math.min(Math.min(...l.map(b => geo.en - b[2] - b[0])), x - surukle.x0));
      surukle.dy = Math.max(Math.max(...l.map(b => -b[1])), Math.min(Math.min(...l.map(b => geo.boy - b[3] - b[1])), y - surukle.y0));
    }
  }
  function fareBirak() {
    const s = surukle;
    surukle = null;
    if (!s || !geo) return;
    kirli = true;
    if (s.tur === "alan") py("alan", geo.en, geo.boy).then(g => { geo = g; kirli = true; });
    else if (s.tur === "boyut") py("esyalar", geo.esyalar).then(g => { geo = g; kirli = true; });
    else if (s.tur === "merkez") py("merkez", geo.merkez[0], geo.merkez[1]);
    else if (s.tur === "bant") {
      const x0 = Math.min(s.x0, s.x1), x1 = Math.max(s.x0, s.x1), y0 = Math.min(s.y0, s.y1), y1 = Math.max(s.y0, s.y1);
      if (x1 - x0 < 4 && y1 - y0 < 4) { if (!s.ekle && v.secili.length) sec([]); return; }      // boşluğa tıklama: seçimi kaldır
      const ic = gorunenler().filter(k => k.kutu[0] < x1 && k.kutu[0] + k.kutu[2] > x0 && k.kutu[1] < y1 && k.kutu[1] + k.kutu[3] > y0).flatMap(k => grubu(k.id));
      sec([...new Set([...(s.ekle ? v.secili : []), ...ic])]);
    } else if (s.dx || s.dy) {
      bekleyen = s;
      py("tasi", s.idler, s.dx, s.dy, s.esya).then(sahneAl);
    }
  }
  // Sağ tuş: Seç'te efekt / grup işleri, Taşı'da yön / akış / yerleşim işleri; ikisinde de moda ekle / moddan çıkar.
  async function sagTik(e) {
    e.preventDefault();
    if (!geo || !v) return;
    const [wx, wy] = dunya(e), bas = basliktaki(wx, wy), k = seritteki(wx, wy) || (bas ? bas.k : altindaki(wx, wy));
    if (k && !v.secili.includes(k.id)) await sec(grubu(k.id));
    const n = v.secili.length, varsa = f => n ? f : null, tik = (a, yazi) => (a ? "✓  " : "      ") + yazi;
    const gruplu = v.secili.some(z => v.gruplar.some(g => g.uyeler.includes(z)));
    const grup = [null, ["▣  Grupla", n >= 2 ? () => uygula("grupla") : null], ["Gruptan çıkar", gruplu ? () => uygula("gruptan_cikar") : null]];
    const temizle = ["Seçimi temizle", varsa(() => sec([]))], modlari = modMenusu(n ? v.secili : gorunenler().map(z => z.id)), modIsleri = [null, ...(modlari.length ? [...modlari, null] : [])];
    const ogeler = arac === "sec" ? [
      [n ? `${n} cihaz seçili` : "Cihaz seçili değil (bütün cihazlar)", null], null,
      ["Efekt ata", v.bolumler.flatMap(b => [b.ad, ...b.modlar.map(m => [tik(m.k === v.hedef, m.ad), () => uygula("mod_uygula", m.k)])])],
      ["⟲  Genel efekte dönsün", varsa(() => uygula("genel_moda"))], ...grup, ...modIsleri, temizle,
    ] : [
      [n ? `${n} cihaz seçili` : "Cihaz seçili değil (genel ayar)", null], null,
      ["Başlangıç ve yön", v.yonler.map(d => [tik((d.k ?? d) === v.yon, d.ad ?? d), () => uygula("yon", d.k ?? d)])],
      ["⟲  Genel yöne dönsün", v.yon_ozel ? () => uygula("yon_sifirla") : null],
      ["Efekt akışı", v.akislar.map(f => [tik((f.k ?? f) === v.akis, f.ad ?? f), () => uygula("akis", f.k ?? f)])], null,
      ...[["↕  Döndür", "rotate"], ["⇄  Ters çevir", "reverse"], ["＋  Büyüt", "grow"], ["－  Küçült", "shrink"]].map(([yazi, is]) => [yazi, varsa(() => uygula("arac", is))]),
      ...grup, ["◼  Şekil", varsa(() => sekilPenceresi(v.secili[0]))], ["⚙  LED yerleşimi", n === 1 ? () => ledPenceresi(v.secili[0]) : null], ...modIsleri, temizle,
    ];
    menuAc(e.clientX, e.clientY, ogeler);
  }
  function tus(e) {
    if (acikSayfa !== "isiklar" || document.querySelector("dialog[open]") || (/INPUT|TEXTAREA/.test(e.target.tagName) && e.target.type !== "range")) return;
    atolye.tus(e);
    if (e.ctrlKey && e.key.toLowerCase() === "a") { e.preventDefault(); sec(gorunenler().map(k => k.id)); }
    else if (e.key === "Escape" && v && v.secili.length) sec([]);
  }

  function coz(k) {                     // {bölge: "rrggbb…"} -> {bölge: Uint8Array}
    const c = {};
    for (const [id, h] of Object.entries(k)) {
      const d = new Uint8Array(h.length / 2);
      for (let i = 0; i < d.length; i++) d[i] = parseInt(h.substr(i * 2, 2), 16);
      c[id] = d;
    }
    return c;
  }

  // Bir şey değiştikçe pencerenin yenileme hızında çizer (144 Hz ekranda 144 kez); motor kareleri arasını yumuşatır.
  function sahneCiz() {
    raf = requestAnimationFrame(sahneCiz);
    const simdi = performance.now();
    if (sekme === "mod") vitrinCiz(simdi);
    if (!geo || !tuval.isConnected || !v) return;
    const boyut = `${tuval.clientWidth}x${tuval.clientHeight}x${geo.kutular.length}`;
    if (oto && !surukle && boyut !== sigan) { sigan = boyut; sigdir(); }
    const dpr = window.devicePixelRatio || 1, o = olcu(), c = tuval.getContext("2d"), en = Math.round(o.W * dpr), boy = Math.round(o.H * dpr);
    if (!kirli && tuval.width === en && tuval.height === boy) return;
    if (simdi - sonCizim < 100 && document.querySelector("dialog[open]:not(.yanda)")) return;      // pencerenin arkasında 10 kare yeter; Şekil penceresi (yanda) sahneyle birlikte kullanılır
    const t = Math.max(0, Math.min(1, (simdi - tSon) / aralik));
    kirli = t < 1; sonCizim = simdi;      // renk geçişi sürüyorsa sıradaki karede yine çizilir
    if (tuval.width !== en || tuval.height !== boy) { tuval.width = en; tuval.height = boy; }
    c.setTransform(dpr * o.s, 0, 0, dpr * o.s, dpr * o.ox, dpr * o.oy);
    c.clearRect(-o.ox / o.s, -o.oy / o.s, o.W / o.s, o.H / o.s);
    c.lineWidth = 1 / o.s; c.strokeStyle = "rgba(255,255,255,.05)";
    c.beginPath();
    const gx0 = Math.floor(-o.ox / o.s / 50) * 50, gx1 = (o.W - o.ox) / o.s, gy0 = Math.floor(-o.oy / o.s / 50) * 50, gy1 = (o.H - o.oy) / o.s;
    for (let x = gx0; x <= gx1; x += 50) { c.moveTo(x, gy0); c.lineTo(x, gy1); }
    for (let y = gy0; y <= gy1; y += 50) { c.moveTo(gx0, y); c.lineTo(gx1, y); }
    c.stroke();
    // cihazların taşınabildiği alan: sağ / alt kenarından (tutamaklar) sürüklenip büyütülür
    const alan = surukle && surukle.tur === "alan";
    c.strokeStyle = alan ? renk.vurgu : "rgba(255,255,255,.22)"; c.lineWidth = (alan ? 2 : 1) / o.s; c.strokeRect(0, 0, geo.en, geo.boy);
    c.fillStyle = renk.vurgu;
    const tk = 5 / o.s, tu = 22 / o.s;
    c.fillRect(geo.en - tk / 2, geo.boy / 2 - tu, tk, 2 * tu); c.fillRect(geo.en / 2 - tu, geo.boy - tk / 2, 2 * tu, tk);
    c.fillRect(geo.en - 1.5 * tk, geo.boy - 1.5 * tk, 3 * tk, 3 * tk);
    if (alan) { c.font = `600 ${12 / o.s}px ${renk.tip}`; c.textBaseline = "top"; c.fillStyle = renk.yazi; c.fillText(`${Math.round(geo.en)} × ${Math.round(geo.boy)}`, geo.en + 8 / o.s, geo.boy + 8 / o.s); }
    const kayan = surukle && surukle.tur === "kutu" ? surukle : bekleyen;
    const kutular = gorunenler(), yer = {};
    let tamAd = null;
    c.font = `600 ${11 / o.s}px ${renk.tip}`; c.textBaseline = "bottom";
    geo.esyalar.forEach((e, i) => {       // ekranlar ve kasalar cihazların arkasında
      const kay = kayan && kayan.esya === i, [, , w, h] = e.kutu, x = e.kutu[0] + (kay ? kayan.dx : 0), y = e.kutu[1] + (kay ? kayan.dy : 0), p = 1 / o.s;
      sahneCizim[e.tur](c, o.s, [x, y, w, h], e.boyut);
      c.fillStyle = "rgba(38,41,48,.95)"; c.fillRect(x, y - BAS * p, w, BAS * p);
      c.fillStyle = "rgba(255,255,255,.8)";
      c.fillText(kisalt(c, e.ad, w - 28 * p), x + 6 * p, y - 5 * p); c.fillText("⚙", x + w - 16 * p, y - 5 * p);
      if (arac === "tasi") { c.fillStyle = renk.vurgu; c.fillRect(x + w - 4.5 * p, y + h - 4.5 * p, 9 * p, 9 * p); }
    });
    for (const k of kutular) {
      const kay = kayan && kayan.idler.includes(k.id), dx = kay ? kayan.dx : 0, dy = kay ? kayan.dy : 0;
      const [bx, by, bw, bh] = k.kutu, secili = v.secili.includes(k.id), sekil = k.sekil || { tur: "daire" };
      yer[k.id] = [bx + dx, by + dy, bw, bh];
      if (geo.esyalar.length) { c.fillStyle = "rgba(24,26,31,.88)"; c.fillRect(bx + dx, by + dy - BAS / o.s, bw, bh + BAS / o.s); }      // arkadaki kasanın çizgileri LED'lere karışmasın
      c.fillStyle = secili ? "rgba(255,255,255,.07)" : "rgba(255,255,255,.03)";
      c.strokeStyle = secili ? renk.vurgu : "rgba(255,255,255,.16)";
      c.lineWidth = (secili ? 2 : 1) / o.s;
      c.beginPath(); c.roundRect(bx + dx, by + dy, bw, bh, 3); c.fill(); c.stroke();
      // başlık şeridi: seçim kutusu, ad (sığmazsa …), ⚙ LED yerleşimi
      const sh = BAS / o.s, hy = by + dy - sh, kt = 11 / o.s, bo = 4.5 / o.s, disli = bw * o.s >= 70;
      c.fillStyle = "rgba(255,255,255,.10)"; c.fillRect(bx + dx, hy, bw, sh);
      if (secili) { c.globalAlpha = .45; c.fillStyle = renk.vurgu; c.fillRect(bx + dx, hy, bw, sh); c.globalAlpha = 1; }
      c.strokeStyle = secili ? renk.yazi : "rgba(255,255,255,.55)"; c.lineWidth = 1.5 / o.s;
      c.strokeRect(bx + dx + bo, hy + bo, kt, kt);
      c.fillStyle = secili ? renk.yazi : "rgba(255,255,255,.8)";
      if (secili) c.fillRect(bx + dx + bo + 2.5 / o.s, hy + bo + 2.5 / o.s, kt - 5 / o.s, kt - 5 / o.s);
      const kisa = kisalt(c, k.ad, bw - kt - 3 * bo - (disli ? 18 / o.s : 0));
      c.fillText(kisa, bx + dx + kt + 2 * bo, hy + sh - 5 / o.s);
      if (disli) c.fillText("⚙", bx + dx + bw - 16 / o.s, hy + sh - 5 / o.s);
      if (kisa !== k.ad && fare && !surukle && fare[0] >= bx && fare[0] <= bx + bw && fare[1] >= by - sh && fare[1] <= by + bh) tamAd = k;
      const sy = seritYeri(k, yer[k.id], kutular, 1 / o.s), kucuk = Math.max(.2, Math.min(1, (sy[1] - by - dy) / bh));      // şerit kutunun içindeyse LED'ler onun üstünde kalacak kadar küçülür
      c.save();
      c.translate(bx + dx + bw / 2, by + dy); c.scale(kucuk, kucuk); c.translate(-bx - dx - bw / 2, -by - dy);
      c.strokeStyle = "rgba(255,255,255,.12)"; c.lineWidth = 1 / o.s;
      if (sekil.tur !== "ampul") for (const [cx, cy, r] of k.daire) { c.beginPath(); c.arc(cx + dx, cy + dy, r * 1.12, 0, 7); c.stroke(); }
      const a = onceki && onceki[k.id], b = sonraki && sonraki[k.id];
      const [lw, lh] = sekil.tur === "kare" || sekil.tur === "dikdortgen" ? sahneCizim.ledOlcu(sekil, k.r, bw, bh) : [0, 0];
      for (let i = 0; i < k.pos.length; i++) {
        let r = 60, g = 60, m = 70;
        if (b && b.length >= i * 3 + 3) {
          r = b[i * 3]; g = b[i * 3 + 1]; m = b[i * 3 + 2];
          if (a && a.length === b.length) { r = a[i * 3] + (r - a[i * 3]) * t; g = a[i * 3 + 1] + (g - a[i * 3 + 1]) * t; m = a[i * 3 + 2] + (m - a[i * 3 + 2]) * t; }
        }
        if (sekil.tur === "ampul") { sahneCizim.ampul(c, yer[k.id], `${r | 0},${g | 0},${m | 0}`, sekil.yon); continue; }
        c.fillStyle = `rgb(${r | 0},${g | 0},${m | 0})`;
        if (lw) {                         // uçtaki LED kutudan taşmaz
          c.fillRect(Math.max(bx, Math.min(bx + bw - lw, k.pos[i][0] - lw / 2)) + dx, Math.max(by, Math.min(by + bh - lh, k.pos[i][1] - lh / 2)) + dy, lw, lh);
          continue;
        }
        c.beginPath(); c.arc(k.pos[i][0] + dx, k.pos[i][1] + dy, k.r, 0, 7); c.fill();
      }
      c.restore();
    }
    // cihazın tepki verdiği modlar: sığarsa adıyla, sığmazsa yalnızca rengiyle (tamamı üstüne gelince yazar)
    const px = 1 / o.s;
    let seritYazisi = null;
    c.font = `600 ${10 * px}px ${renk.tip}`; c.textBaseline = "middle";
    for (const k of acikModlar().length ? kutular : []) {
      const [x, y, w, h] = seritYeri(k, yer[k.id], kutular, px), l = cihazinModlari(k.id), orta = y + h / 2;
      const uzeri = fare && !surukle && fare[0] >= x && fare[0] <= x + w && fare[1] >= y && fare[1] < y + h;
      c.fillStyle = "rgba(24,26,31,.88)"; c.fillRect(x, y, w, h);
      c.fillStyle = uzeri ? "rgba(255,255,255,.2)" : "rgba(255,255,255,.07)"; c.fillRect(x, y, w, h);
      if (uzeri) seritYazisi = [l.map(m => m.ad).join(", ") || "Hiçbir moda tepki vermiyor", x, y + h + 3 * px];
      if (!l.length) {
        c.fillStyle = `rgba(255,255,255,${uzeri ? .9 : .45})`;
        c.fillText(w > 44 * px ? "＋ Mod" : "＋", x + 5 * px, orta);
        continue;
      }
      const enler = l.map(m => c.measureText(m.kisa).width + 19 * px), adli = enler.reduce((a, b) => a + b, 0) <= w;
      let sx = x + 8 * px;
      l.forEach((m, i) => {
        c.fillStyle = modRengi(m); c.beginPath(); c.arc(sx, orta, 3 * px, 0, 7); c.fill();
        if (adli) { c.fillStyle = "rgba(255,255,255,.85)"; c.fillText(m.kisa, sx + 6 * px, orta); }
        sx += adli ? enler[i] : Math.min(9 * px, (w - 12 * px) / l.length);
      });
    }
    c.font = `600 ${11 * px}px ${renk.tip}`; c.textBaseline = "bottom";
    c.setLineDash([6 / o.s, 4 / o.s]); c.strokeStyle = "rgba(255,255,255,.3)"; c.lineWidth = 1 / o.s; c.fillStyle = "rgba(255,255,255,.5)";
    for (const g of v.gruplar) {          // grup çerçevesi
      const l = g.uyeler.map(z => yer[z]).filter(Boolean);
      if (l.length < 2) continue;
      const x0 = Math.min(...l.map(b => b[0])) - 8, y0 = Math.min(...l.map(b => b[1])) - (BAS + 6) / o.s, x1 = Math.max(...l.map(b => b[0] + b[2])) + 8, y1 = Math.max(...l.map(b => b[1] + b[3])) + (SERIT + 6) / o.s;
      c.strokeRect(x0, y0, x1 - x0, y1 - y0);
      c.fillText("▣ " + g.ad, x0 + 4, y0 - 2);
    }
    c.setLineDash([]);
    if (v.akis === "Birleşik") {
      const [mx, my] = geo.merkez;
      c.strokeStyle = renk.vurgu; c.lineWidth = 2 / o.s;
      c.beginPath(); c.arc(mx, my, 9, 0, 7); c.moveTo(mx - 15, my); c.lineTo(mx + 15, my); c.moveTo(mx, my - 15); c.lineTo(mx, my + 15); c.stroke();
      c.fillStyle = renk.yazi; c.fillText("MERKEZ", mx + 12, my - 10);
    }
    const kutucuk = seritYazisi || tamAd && [tamAd.ad, yer[tamAd.id][0], yer[tamAd.id][1] - (BAS + 22) / o.s];      // üstüne gelinen şeridin modları ya da kısalmış başlığın tamamı
    if (kutucuk) {
      const [yazi, x, y] = kutucuk, w = c.measureText(yazi).width + 12 / o.s, h = 20 / o.s;
      c.fillStyle = "rgba(12, 9, 24, .96)"; c.strokeStyle = renk.vurgu; c.lineWidth = 1 / o.s;
      c.fillRect(x, y, w, h); c.strokeRect(x, y, w, h);
      c.fillStyle = renk.yazi; c.fillText(yazi, x + 6 / o.s, y + h - 5 / o.s);
    }
    if (surukle && surukle.tur === "bant") {
      c.strokeStyle = renk.vurgu; c.lineWidth = 1 / o.s; c.fillStyle = "rgba(255,255,255,.06)";
      c.fillRect(surukle.x0, surukle.y0, surukle.x1 - surukle.x0, surukle.y1 - surukle.y0);
      c.strokeRect(surukle.x0, surukle.y0, surukle.x1 - surukle.x0, surukle.y1 - surukle.y0);
    }
  }

  window.kare = d => {                  // pencere.py çağırır
    if (d.y && !surukle) sahneAl();
    const yazi = JSON.stringify(d.k);
    if (yazi === sonKare) return;
    sonKare = yazi; kirli = true;
    onceki = sonraki; sonraki = coz(d.k);
    const simdi = performance.now();
    if (simdi - tSon < 100) aralik = Math.max(6, simdi - tSon);      // daha uzunu kare aralığı değil, renklerin durduğu süredir
    tSon = simdi;
  };

  function renkAl() {
    const st = getComputedStyle(document.documentElement);
    renk = { vurgu: st.getPropertyValue("--vurgu").trim(), yazi: st.getPropertyValue("--yazi").trim(), tip: yaziTipi() };
    kirli = true;
  }

  // ---- panelin genişliği: arasındaki kenar sürüklenir (stil.css: .isiklar sınırları koyar) ----
  const PANEL = 800;                    // normal genişlik (ayarlar.py: isik_panel)
  const panelVer = px => document.querySelector("#sayfa .isiklar").style.setProperty("--panel-genislik", px + "px");
  function panelKur() {
    const tut = document.getElementById("is-tut"), panel = tut.previousElementSibling, en = () => Math.round(panel.offsetWidth);
    const kaydet = px => { v.panel = px; tut.setAttribute("aria-valuenow", px); py("panel_genisligi", px); };
    let fark = null;
    tut.addEventListener("pointerdown", e => { if (e.button) return; fark = en() - e.clientX; tut.setPointerCapture(e.pointerId); });
    tut.addEventListener("pointermove", e => { if (fark !== null) panelVer(e.clientX + fark); });
    tut.addEventListener("lostpointercapture", () => { fark = null; if (en() !== v.panel) kaydet(en()); });
    tut.addEventListener("dblclick", () => { panelVer(PANEL); kaydet(PANEL); });
    tut.addEventListener("keydown", e => {
      const yon = { ArrowLeft: -40, ArrowRight: 40 }[e.key];
      if (yon) { e.preventDefault(); panelVer(en() + yon); kaydet(en()); }
    });
    if (v) panelVer(v.panel);
  }

  async function yenile() {
    if (acikSayfa !== "isiklar") return;
    const y = await py("isiklar");
    if (!v) panelVer(y.panel);
    ciz(y);
    sahneAl();
  }

  return {
    async ac() {
      if (!sekmeVar(sekme)) sekme = "mod";
      renkAl();
      tuval = document.getElementById("is-sahne");
      tuval.addEventListener("contextrestored", () => { kirli = true; });      // ekran kartı sürücüsü sıfırlanınca tuval boşalır
      tuval.addEventListener("mousedown", fareBas);
      tuval.addEventListener("contextmenu", sagTik);
      tuval.addEventListener("wheel", tekerlek, { passive: false });
      window.addEventListener("mousemove", fareOyna);
      window.addEventListener("mouseup", fareBirak);
      window.addEventListener("keydown", tus);
      panelKur();
      await yenile();
      if (sekme === "olustur") atolye.gir();
      py("sahne_ac", true);
      raf = requestAnimationFrame(sahneCiz);
      zaman = setInterval(async () => {         // ses ipucu, sahnenin ilk gelişi
        if (document.querySelector("dialog[open]")) return;
        Object.assign(v, await py("isik_ipucu"));
        ipucuYaz();
        if (!geo || !geo.kutular.length) sahneAl();
      }, 2000);
    },
    kapat() {
      atolye.birak();
      py("sahne_ac", false);
      cancelAnimationFrame(raf);
      clearInterval(zaman); clearTimeout(istek);
      gozcu?.disconnect(); gozcu = null; gorunen.clear();
      window.removeEventListener("mousemove", fareOyna);
      window.removeEventListener("mouseup", fareBirak);
      window.removeEventListener("keydown", tus);
    },
    olay(ad) {
      if (ad === "yenile" || ad === "cihazlar") yenile();
      else if (ad === "gorunum") renkAl();
    },
    hazir: () => taze.size,             // önizlemesi yüklenen kart sayısı (gercek_pencere testi)
  };
})();
