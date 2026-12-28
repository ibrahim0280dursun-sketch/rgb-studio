// Tuş ızgarasının widget'ları (deste.js çizer ve yerleştirir). deste.js'ten önce yüklenir: o, yüklenirken buradaki `calanOku` ve `calanGeldi`yi okur.
"use strict";
// widget: {ad, en: en az kaç sütun, ilk: ilk boyutu, ses: ses izni ister ve ev dışında çalışmaz, kur(t) -> {ic: [düğüm], yenile()}}
let calan;                                // çalan parça {ad, sanatci, caliyor, kapak: veri adresi ya da "", kapak_no, kaynak: "spotify" | "ytmusic" | "youtube" | "", renk: resmin rengi ya da "", sure, konum: sn, an: konumun okunduğu an}; null: yok, undefined: henüz okunmadı
let calanIstek = null;                   // süren istek: yavaş ağda birikmesin, ikinci çağrı aynısını beklesin
function calanOku() { return calanIstek ??= calanIste().finally(() => { calanIstek = null; }); }
async function calanIste() {
  if ($("medya").hidden) return;
  let y;
  try { y = await py("calan", calan?.kapak_no || ""); } catch (e) { return; }      // sonraki yoklamada yeniden denenir
  calanGeldi(y);
}
function calanGeldi(y) {
  if (y?.kapak === null) {               // aynı resim yeniden gelmez
    if (calan?.kapak_no !== y.kapak_no) return;      // eldeki parça bu arada değişti: sonraki yoklama resmiyle getirir
    y.kapak = calan.kapak;
  }
  calanYaz(y && { ...y, an: performance.now() });
  sozOku();
}
const calanYer = (c) => c.konum + (c.caliyor ? (performance.now() - c.an) / 1000 : 0);
// kapanınca da görünen son parça ("Son kapak kalsın"): başka uygulamadaki duraklatılmış parça onun yerine geçmez (video kapanınca Windows onu bildirir)
function sonParca(son, c) {
  if (c && (c.caliyor || !son || (c.ad === son.ad && c.sanatci === son.sanatci) || (c.kaynak && c.kaynak === son.kaynak))) return c;
  return son?.caliyor ? { ...son, konum: calanYer(son), caliyor: false } : son;
}
let sonCalan = null;                      // sayfa yenilenince de kalsın diye telefonda saklanır
try { sonCalan = JSON.parse(localStorage.getItem("son-parca")); } catch (e) { /* bozuk kayıt */ }
let sakli = "";                           // telefonda saklanan parça
function calanYaz(c) {
  calan = c; sonCalan = sonParca(sonCalan, c);
  const k = sonCalan ? sonCalan.ad + sonCalan.kapak_no : sakli;
  if (k !== sakli && deste.tuslar.some((t) => t?.son_kapak))
    try { sakli = k; localStorage.setItem("son-parca", JSON.stringify({ ...sonCalan, caliyor: false })); } catch (e) { /* yer yok: yalnızca bellekte kalır */ }
}
const parcasi = (t) => t.son_kapak ? sonCalan || calan : calan;      // widget'ın göstereceği parça
// son birkaç parçanın sözleri: parça -> {satirlar: [[sn | null, yazı]] | null, hata, tekrar: yeniden deneme anı}; yalnızca sözlü widget varken okunur
const sozleri = new Map(), sozK = (c) => JSON.stringify([c.ad, c.sanatci, c.sure]);
async function sozOku() {
  for (const t of deste.tuslar) {
    const c = t?.is === "widget" && t.soz && parcasi(t);
    if (!c?.ad || muzikHali(t, c).video || performance.now() < sozleri.get(sozK(c))?.tekrar) continue;
    const s = { satirlar: null, hata: false, tekrar: Infinity };
    sozleri.delete(sozK(c)); sozleri.set(sozK(c), s);
    if (sozleri.size > 4) sozleri.delete(sozleri.keys().next().value);
    try { s.satirlar = await py("sozler", c.ad, c.sanatci, c.sure); } catch (e) { s.hata = true; s.tekrar = performance.now() + 30000; }
  }
}
// müzik widget'ının seçilen görünümü, çalan parçaya göre {tema: kaynak | "", renk | "", video: kapak bütün widget'ı kaplasın mı}
const muzikHali = (t, c) => ({ tema: t.tema && c?.kaynak || "", renk: t.sarki_renk && ["spotify", "ytmusic"].includes(c?.kaynak) && c.renk || "", video: !!(t.video && c?.kaynak === "youtube" && c.kapak) });
// söylenen satır ortada durur; zamanı bilinmeyen sözler şarkının süresine yayılıp akar. Parmakla kaydırınca bir süre kendi kaymaz
function wSozler(t) {
  const d = el("div", { className: "w-soz" });
  let son = "", simdiki = -1, elle = -1e9;
  for (const o of ["pointerdown", "touchmove"]) d.addEventListener(o, () => { elle = performance.now(); }, { passive: true });
  d.yenile = () => {
    const calan = parcasi(t), soz = calan && sozleri.get(sozK(calan)), l = soz?.satirlar, bos = !calan ? "" : soz?.hata ? "Sözlere ulaşılamadı." : l ? "Bu şarkının sözleri bulunamadı." : "Sözler aranıyor…";
    const k = l?.length ? sozK(calan) : bos;
    if (k !== son) {
      son = k; simdiki = -1; d.scrollTop = 0;
      d.replaceChildren(...(l?.length ? l.map(([sn, yazi]) => el("p", { textContent: yazi || (sn === null ? "" : "♪") })) : [el("p", { className: "bos", textContent: bos })]));
    }
    if (!l?.length || !calan.sure) return;
    const yer = calanYer(calan), birak = performance.now() - elle < 4000;
    if (l[0][0] === null) {
      if (!birak) d.scrollTop = Math.min(1, yer / calan.sure) * (d.scrollHeight - d.clientHeight);
      return;
    }
    const i = l.findLastIndex(([sn]) => sn <= yer + .3);
    if (i === simdiki) return;
    d.children[simdiki]?.classList.remove("simdi");
    simdiki = i;
    const p = d.children[Math.max(0, i)];
    if (i >= 0) p.classList.add("simdi");
    if (!birak) d.scrollTop = p.offsetTop - (d.clientHeight - p.offsetHeight) / 2;
  };
  return d;
}
// müzik düğmelerinin çizimleri: ⏸ ⏮ ⏭ yazı karakterleri her telefonda başka durur (emoji kutusu, ince çizgi)
const MEDYA_CIZIM = { oynat: "M8.5 6v12l9.5-6z", duraklat: "M7.5 6h2v12h-2zM14.5 6h2v12h-2z", onceki: "M6.5 6.5v11M17.5 6.5v11L10 12z", sonraki: "M17.5 6.5v11M6.5 6.5v11L14 12z" };
const medyaCiz = (d) => {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), yol = document.createElementNS(s.namespaceURI, "path");
  s.setAttribute("viewBox", "3 3 18 18"); s.setAttribute("aria-hidden", "true"); s.setAttribute("class", "w-ikon"); yol.setAttribute("d", MEDYA_CIZIM[d]);
  s.append(yol);
  return s;
};
function wDugme(t, simge, ad, yap, tekrar) {
  const b = el("button", { className: "dugme", ariaLabel: ad }, simge);
  const bas = async () => {
    const engel = desteEngel(t);
    if (engel) { uyar(new Error(engel)); return false; }
    if (deste.titre) navigator.vibrate?.(15);
    const tamam = await yap() !== null;
    desteCiz();
    return tamam;
  };
  b.onclick = (o) => { o.stopPropagation(); if (!tutuldu()) bas(); };
  if (tekrar) tekrarla(b, bas);
  return b;
}
// n değer w x h alana eşit karelerle yayılırken en büyük yazıyı veren düzen: [sütun, yazı boyu px]
// yer yettikçe ikişerli iner (tek kalan ortada durur); yetmezse yazısı en büyük olan düzen
function wYay(n, w, h) {
  let iyi = [1, 0];
  for (const c of [2, ...Array.from({ length: n }, (_, i) => i + 1)]) {
    if (c > n) continue;
    const r = Math.ceil(n / c), f = Math.floor(Math.min(((h - (r - 1) * 6) / r - 4) / 1.65, (w - (c - 1) * 6) / c / 3, 72));
    if (f > iyi[1]) iyi = [c, f];
    if (c === 2 && iyi[1] >= 16) break;
  }
  return iyi;
}
// satırlar: [[ad, değer, vurgulu mu]]; bos: hiç satır yokken yazı. Değerler alanı doldurur, sığmazsa kaydırılan sıkışık liste olur
function wListe() {
  const d = el("div", { className: "w-liste" });
  let son = "";
  return [d, (satirlar, bos) => {
    const [c, f] = wYay(satirlar.length, d.clientWidth, d.clientHeight), j = JSON.stringify([satirlar, bos, c, f]);
    if (j === son) return;                // kaydırılan liste başa dönmesin
    son = j;
    d.classList.toggle("yay", f >= 16);
    d.style.setProperty("--c", c); d.style.setProperty("--f", f + "px");
    d.replaceChildren(...(satirlar.length ? satirlar.map(([ad, deger, sicak]) => el("div", { className: sicak ? "sicak" : "" }, el("span", { textContent: ad }), el("b", { textContent: deger }))) : [el("p", { textContent: bos })]));
    // telefonun yazı boyutu ayarı yazıyı hesaplanandan büyük çizebilir: sığana kadar küçülür, küçülemezse sıkışık liste olur
    const tasar = () => d.scrollHeight > d.clientHeight + 1 || [...d.children].some((k) => k.scrollWidth > k.clientWidth + 1);
    for (let y = f; d.classList.contains("yay") && tasar();) {
      y = Math.floor(y * .9);
      d.style.setProperty("--f", y + "px"); d.classList.toggle("yay", y >= 16);
    }
  }];
}
const fanBos = (yok) => !fan || !fan.hata && fan.bos && !fan.kaynaklar?.some((k) => k.derece != null) ? "Okunuyor…" : fan.hata || yok;
const saatYazi = () => new Date().toLocaleTimeString("tr", { hour: "2-digit", minute: "2-digit" });
// widget'ta seçilen değerler, seçildikleri sırayla (seçim yoksa hepsi); l: [{d: anahtar, ad, ...}]
const gosterilen = (t, l) => t.goster?.length ? t.goster.map((d) => l.find((x) => x.d === d)).filter(Boolean) : l;
const ISI_SIRA = ["CPU", "Ekran kartı", "Anakart"];
const isiListe = () => { const yer = (k) => ISI_SIRA.indexOf(k.d) + 1 || 9;
  return (fan?.kaynaklar || []).filter((k) => k.derece != null).map((k) => ({ d: k.ad, ad: k.ad === "CPU" ? "İşlemci" : k.ad.replace("💾 ", ""), derece: k.derece })).sort((a, b) => yer(a) - yer(b)); };
const fanListe = () => (fan?.fanlar || []).map((f) => ({ d: f.ad, ad: f.baslik, rpm: parseInt(f.rpm) || 0 }));
const yukListe = () => Object.entries(fan?.yuk || {}).sort().map(([k, v]) => ({ d: k, ad: k === "CPU" ? "İşlemci" : k, v }));
const sesListe = (k) => (sesDurum?.[k] || []).map((c) => ({ d: c.id, ad: c.ad, secili: c.secili }));
const pilListe = () => (sesDurum?.piller || []).map((p) => ({ d: p.ad, ad: p.ad.replace("Arctis ", ""), yazi: p.yazi, az: p.yuzde !== null && p.yuzde <= 25 && !p.sarj }));
// ses çıkışı / girişi: cihazlar düğme olarak durur, dokununca ona geçilir; birlikte: dokunulan çıkış çalanlara eklenir ya da çıkar
const cihazWidget = (ad, liste, yap) => ({ ad, en: 1, ilk: [2, 2], ses: true, degerler: liste, kur: (t) => {
  const kap = el("div", { className: "w-cihazlar" });
  let son = "";
  return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), kap], yenile: () => {
    const l = gosterilen(t, liste()), j = JSON.stringify(l);
    if (j === son) return;
    son = j;
    kap.replaceChildren(...(l.length ? l.map((c) => {
      const b = wDugme(t, c.ad, c.ad, async () => { const y = await yap(c); sesCiz(y); return y; });
      b.classList.toggle("secili", c.secili); b.setAttribute("aria-pressed", c.secili);
      return b;
    }) : [el("p", { className: "w-alt", textContent: sesDurum ? "Cihaz bulunamadı." : "Okunuyor…" })]));
  } };
} });
const WIDGETLAR = {
  muzik: { ad: "Müzik", en: 2, ilk: [2, 2], ses: true, kur: (t) => {
    const ad = el("b", { className: "w-ad" }), kim = el("span", { className: "w-alt" }), kapak = el("img", { alt: "", hidden: true }), sozler = t.soz ? wSozler(t) : null;
    const yer = el("div", { className: "w-kapak", hidden: t.kapak === false }, kapak);      // resmin yeri hep ayrılır: şarkı değişirken yazı kaymaz
    const komut = (d) => async () => { const y = await eylem("medya", d); if (y !== null) setTimeout(() => calanOku().then(desteCiz), 400); return y; };      // uygulama parçayı biraz geç bildirir
    const oynat = wDugme(t, medyaCiz("oynat"), "Oynat", async () => { const y = await komut("oynat")(); if (y !== null && calan) calanYaz({ ...calan, konum: calanYer(calan), an: performance.now(), caliyor: !calan.caliyor }); return y; });
    oynat.classList.add("w-oynat");
    const geri = wDugme(t, medyaCiz("onceki"), "Önceki", komut("onceki")), ileri = wDugme(t, medyaCiz("sonraki"), "Sonraki", komut("sonraki")), parca = el("div", { className: "w-parca" }, yer, el("div", { className: "w-yazi" }, ad, kim, ...(sozler ? [sozler] : [])));
    let son = "||false";
    const gorunum = (calan) => {
      const h = muzikHali(t, calan), k = [h.tema, h.renk, h.video].join("|"), w = parca.closest(".deste-widget");
      if (h.video && w.dataset.kapak !== calan.kapak_no) { w.dataset.kapak = calan.kapak_no; w.style.setProperty("--video", `url("${calan.kapak}")`); }
      if (h.tema === "youtube") w.style.setProperty("--yer", (calan.sure ? Math.min(100, calanYer(calan) / calan.sure * 100) : 0) + "%");
      if (k === son) return;
      son = k;
      if (h.tema) w.dataset.tema = h.tema; else delete w.dataset.tema;
      w.style.setProperty("--sarki", h.renk || "transparent");
      w.classList.toggle("sarki-renk", !!h.renk); w.classList.toggle("video-kapak", h.video);
      w.classList.toggle("boyali", k !== "||false"); w.lastChild.classList.toggle("kendisiz", k !== "||false");      // kullanıcının düğme tasarımı temanın rengini örtmesin
      for (const b of [geri, oynat, ileri]) b.replaceChildren(b.querySelector(".w-ikon"));      // tasarımın süsleri de gitsin / gelsin (gorunum.js gözcüsü)
    };
    return { ic: [parca, el("div", { className: "w-dugmeler" }, geri, oynat, ileri)],
      yenile: () => {
        const calan = parcasi(t);
        gorunum(calan);
        yaziKoy(ad, calan ? calan.ad || "Adsız parça" : calan === null ? "Çalan bir şey yok" : t.ad);
        yaziKoy(kim, calan?.sanatci || "");
        kapak.hidden = !calan?.kapak;
        sozler?.yenile();
        if (!kapak.hidden && kapak.src !== calan.kapak) kapak.src = calan.kapak;
        const yol = oynat.querySelector(".w-ikon path"), cizim = MEDYA_CIZIM[calan?.caliyor ? "duraklat" : "oynat"];
        if (yol.getAttribute("d") !== cizim) yol.setAttribute("d", cizim);
        oynat.ariaLabel = calan?.caliyor ? "Duraklat" : "Oynat";
      } };
  } },
  isi: { ad: "Sıcaklık", en: 1, ilk: [2, 2], degerler: isiListe, kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), liste],
      yenile: () => yaz(gosterilen(t, isiListe()).map((k) => [k.ad, Math.round(k.derece) + "°", ISI_SIRA.includes(k.d) && k.derece >= fan.panik]), fanBos("Sıcaklık okunamadı.")) };
  } },
  fanlar: { ad: "Fanlar", en: 1, ilk: [2, 1], degerler: fanListe, kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad + " (RPM)" }), liste],
      yenile: () => yaz((t.goster?.length ? gosterilen(t, fanListe()) : fanListe().filter((f) => f.rpm > 0)).map((f) => [f.ad, f.rpm]), fanBos("Dönen fan yok.")) };      // boş fan girişleri 0 yazar
  } },
  yuk: { ad: "Sistem yükü", en: 1, ilk: [2, 1], degerler: yukListe, kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), liste], yenile: () => yaz(gosterilen(t, yukListe()).map((k) => [k.ad, "%" + k.v]), fanBos("Yük okunamadı.")) };
  } },
  cikislar: cihazWidget("Ses çıkışı", () => sesListe("cihazlar"), (c) => eylem("ses_cihaz", c.d)),
  girisler: cihazWidget("Ses girişi", () => sesListe("girisler"), (c) => eylem("ses_giris", c.d)),
  birlikte: cihazWidget("Aynı anda çalanlar", birlikteListe, (c) => eylem("tel_birlikte", c.d, !c.secili)),
  pil: { ad: "Kulaklık pili", en: 1, ilk: [2, 1], ses: true, degerler: pilListe, kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), liste],
      yenile: () => yaz(gosterilen(t, pilListe()).map((p) => [p.ad, p.yazi, p.az]), sesDurum ? "Kulaklık bulunamadı." : "Okunuyor…") };
  } },
  saat: { ad: "Saat", en: 1, ilk: [2, 1], kur: () => {
    const saat = el("b"), tarih = el("span");
    return { ic: [saat, tarih], yenile: () => { yaziKoy(saat, saatYazi()); yaziKoy(tarih, new Date().toLocaleDateString("tr", { day: "numeric", month: "long", weekday: "long" })); } };
  } },
  hava: { ad: "Hava durumu", en: 1, ilk: [2, 1], kur: (t) => {
    const derece = el("b"), durum = el("span"), kaynak = el("span", { className: "w-kaynak" });
    return { ic: [derece, durum, kaynak], yenile: () => {
      if (desteGorunen("hava")) havaTazele(t.sehir, (enlem, boylam) => py("hava", enlem, boylam));
      const h = havaYazi(t.sehir);
      yaziKoy(derece, `${h.simge} ${h.derece}`.trim()); yaziKoy(durum, [h.ad, t.sehir].filter(Boolean).join(" · "));
      yaziKoy(kaynak, HAVA_KAYNAK + (h.an ? " " + new Date(h.an).toLocaleTimeString("tr", { hour: "2-digit", minute: "2-digit" }) : ""));
    } };
  } },
  ses: { ad: "Ses", en: 2, ilk: [2, 1], ses: true, kur: (t) => {
    const duzey = el("b"), cikis = el("span", { className: "w-alt" }), cubuk = el("i", { className: "w-cubuk" }), ana = () => sesDurum?.ana;
    const adim = (d, fark) => async () => { const y = await eylem("medya", d); if (y !== null && ana()) { ana().duzey = Math.max(0, Math.min(100, ana().duzey + fark)); sesYokla(); } return y; };
    const sustur = wDugme(t, "🔇", "Sessiz", async () => { const y = await eylem("ses_ayar", "ana", null, !ana()?.sessiz); if (y !== null && ana()) ana().sessiz = !ana().sessiz; return y; });
    return { ic: [el("div", { className: "w-ust" }, el("span", { className: "w-baslik", textContent: t.ad }), duzey), cubuk, cikis, el("div", { className: "w-dugmeler" }, wDugme(t, "−", "Ses kıs", adim("ses_kis", -2), true), wDugme(t, "+", "Ses aç", adim("ses_ac", 2), true), sustur)],
      yenile: () => {
        const a = ana();
        yaziKoy(duzey, !a ? "–" : a.sessiz ? "Sessiz" : "%" + a.duzey);
        cubuk.style.setProperty("--d", (a && !a.sessiz ? a.duzey : 0) + "%");
        yaziKoy(cikis, sesDurum?.cihazlar.find((c) => c.secili)?.ad || "");
        sustur.classList.toggle("secili", !!a?.sessiz); sustur.setAttribute("aria-pressed", !!a?.sessiz);
      } };
  } },
};
