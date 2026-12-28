// Telefon yan çevrilince açılan tuş ızgarası (düzeni bilgisayarda: studio/deste.py). telefon.js'ten sonra yüklenir, onun işlevlerini kullanır.
"use strict";
let deste = null, desteAcik = false;      // deste: {yatay, gecis_dikey, boy, boylar, yan, acik, karart, titre, tuslar}; desteAcik: ızgara ekranda
let desteDuzen = false;                   // düzenleniyor: dokununca form açılır, sürükleyince yer değişir
const DESTE_SAYFA = 15;                   // deste.py EN_COK_SAYFA: yer değil sayfa sayılır, yoksa bir sayfa büyüyünce sondaki düşer
const EKRANLI = KABUK && !KABUK.ios && KABUK.surum() >= 9;      // uygulama ekranı açık tutabiliyor mu (2.6)
const IZIN_YOK = "Bilgisayarda izin ver: Telefon > Telefondan kontrol";
const SIMGELER = [..."💡🌙☀🔥❄🌈✨🎨🎮🕹🎬📺🎵🎧🎤🔊🔉🔇⏮⏯⏭⏹💻🖥⌨🖱🌐📁📷💬📞✉🔒💤⏻⚙⭐❤🏠☕🔵📶✈🔕"];

// bilgisayardaki tuşlar ve makrolar: {tuslar: [[kod, ad]] (ilk dördü Ctrl, Shift, Alt, Windows), makrolar: [ad] | null (özellik kapalı), calisan: [ad]}
let klavye = null;
async function klavyeOku() {
  if (!fareAcik) return;
  try { PARCALAR.tel_tuslar.yaz(await py("tel_tuslar")); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
const kisayolAd = (d) => d && klavye ? d.split("+").map((k) => klavye.tuslar.find((t) => t[0] === k)?.[1] || k).join(" + ") : "";
const KLAVYELI = ["ac", "tus", "makro", "anahtar"];      // bilgisayarda fare ve klavye izni isteyenler
const MAKRO_KAPALI = "Tuş atamaları bilgisayarda kapatılmış: Sistem > Özellikler";

// Windows'un anahtarları (studio/anahtarlar.py): {ad: açık mı | null (bu bilgisayarda yok)}
let anahtarlar = null;
const ANAHTARLAR = { bluetooth: ["Bluetooth", "🔵"], rahatsiz: ["Rahatsız etme", "🔕"], ucak: ["Uçak modu", "✈"], wifi: ["Wi-Fi", "📶"] };
async function anahtarOku() {
  if (!fareAcik) return;
  try { PARCALAR.tel_anahtarlar.yaz(await py("tel_anahtarlar")); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
async function anahtarBas(d) {
  const acik = !anahtarlar?.[d];
  if (d === "wifi" && !acik || d === "ucak" && acik) {
    const is = acik ? "uçak modu açılsın" : "Wi-Fi kapatılsın";
    if (!await pencere(`Bilgisayarda ${is} mı? Bilgisayar internete Wi-Fi ile bağlıysa telefonla bağlantısı kesilir; geri almak için bilgisayarın başına geçmen gerekir.`, acik ? "Aç" : "Kapat")) return;
  }
  anahtarlar = await eylem("tel_anahtar", d, acik) || anahtarlar;
}

// uygulamanın / sitenin kendi simgesi: tuşta simge "ikon" yazar, resim bilgisayardan bir kez gelir
const IKON = "ikon", siteMi = (ac) => /^https?:/.test(ac), ikonlar = new Map();      // ikonlar: ac -> veri adresi ("": yok)
const ikonMu = (t) => t.is === "ac" && (t.simge === IKON || t.simge === ISLER.ac.simge && siteMi(t.d));      // 14.62 ve öncesinde sitelere hep 🌐 yazılırdı
function ikonResmi(ac) {
  const k = el("span", { className: "simge", ariaHidden: "true" }), koy = (v) => k.replaceChildren(v ? el("img", { src: v, alt: "" }) : ISLER.ac.simge);
  if (ikonlar.has(ac)) koy(ikonlar.get(ac));
  else {
    koy("");
    if (fareAcik) py("uygulama_simge", ac).then((v) => { ikonlar.set(ac, v); koy(v); }).catch(() => { /* sonraki çizimde yeniden denenir */ });
  }
  return k;
}

// kaydırıcının ayarladığı değer (hedef: hangi cihaz / fan / uygulama; boşsa hepsi):
// {ad, simge, oku() -> {v, kisik, yazi} (yoksa null), yolla(v, bitti), bas(): simgeye dokununca, basAd: onun adı, yok: neden çalışmaz}
const SES_KAPALI = "Ses çıkışı bilgisayarda kapatılmış: Sistem > Özellikler";
const ISIK_YOK = "Seçilen cihaz, grup ya da şema artık yok";
const oncekiDeger = new Map();            // simgesine dokunup sıfırlanan parlaklık / fan -> eski hâli (yeniden dokununca döner)
const KAYANLAR = {
  parlaklik: { ad: "Parlaklık", kur: (hedef) => {
    const k = "parlaklik" + hedef, tek = hedef.some((h) => /^[zg]:/.test(h));      // birkaç cihazınkinde bütün ışıklar kapanmasın
    const h = { ad: hedef.length ? "Parlaklık: " + isikHedefAd(hedef) : "Parlaklık", simge: "☀", yok: ISIK_YOK, basAd: tek ? "sıfırla" : "ışıkları aç / kapat",
      oku: () => isikYerler(hedef) && { v: isikParlaklik(hedef), kisik: !gucAcik, yazi: gucAcik ? "" : "Kapalı" },
      yolla: async (v, bitti) => { isikParlaklikYaz(hedef, v); await eylem("kaydirici", "parlaklik", v, bitti, hedef); if (bitti && !gucAcik) await $("guc-dugme").onclick(); },
      bas: () => {
        if (!tek) return $("guc-dugme").onclick();
        const v = isikParlaklik(hedef);
        if (v) oncekiDeger.set(k, v);
        return h.yolla(v ? 0 : oncekiDeger.get(k) || 100, true);
      } };
    return h;
  } },
  hiz: { ad: "Efekt hızı", kur: () => ({ ad: "Efekt hızı", simge: "⚡", oku: () => ({ v: isik.hiz ?? 1 }), yolla: (v, bitti) => { isik.hiz = v; return eylem("kaydirici", "hiz", v, bitti, []); } }) },
  ses: { ad: "Ses", kur: (hedef) => {
    const bul = (k) => k === "ana" ? sesDurum?.ana : sesDurum?.uygulamalar.find((u) => u.k === k), hepsi = () => hedef.map(bul).filter(Boolean);
    const sustu = () => hepsi().every((s) => s.sessiz);
    return { ad: hedef.length === 1 ? sesAd(hedef[0]) : "Ses", simge: hedef.includes("ana") ? "🔊" : "🎵", yok: "Seçilen uygulama şu an ses çıkarmıyor.", basAd: "sessiz",
      oku: () => { const l = hepsi(); return l.length ? { v: Math.max(...l.map((s) => s.duzey)), kisik: sustu(), yazi: sustu() ? "Sessiz" : "" } : null; },
      yolla: (v) => { for (const s of hepsi()) { s.duzey = v; s.sessiz = false; } return eylem("ses_ayar", hedef, v, false); },
      bas: async () => { const y = !sustu(); if (await eylem("ses_ayar", hedef, null, y) !== null) for (const s of hepsi()) s.sessiz = y; } };
  } },
  // sürerken değil bırakınca bir kez gider
  fan: { ad: "Fan hızı", kur: (hedef) => {
    const fanlar = () => fanKontrol().filter((f) => !hedef.length || hedef.includes(f.ad)), k = "fan" + hedef;
    const yaz = async (veri) => {
      const l = fanlar();
      for (const f of l) f.cfg = { ...f.cfg, ...veri(f) };
      await Promise.all(l.map((f) => eylem("fan_ayar", f.ad, veri(f))));
      await fanYokla();
    };
    const sifir = () => fanlar().every((f) => f.cfg?.mode === FAN_SABIT && f.cfg.pct === 0);
    return { ad: hedef.length === 1 && fanlar()[0]?.baslik || "Fan hızı", simge: "🌀", yok: hedef.length ? "Seçilen fan artık yok" : "Bu bilgisayarda ayarlanabilen fan bulunamadı.", basAd: "sıfırla",
      oku: () => { const l = fanlar(); return fanGorunur && l.length ? { v: l[0].cfg?.pct ?? 60, yazi: l.every((f) => f.cfg?.mode === FAN_SABIT) ? "" : "Otomatik" } : null; },
      yolla: (v, bitti) => bitti ? yaz(() => ({ mode: FAN_SABIT, pct: v })) : undefined,
      bas: () => {
        if (!sifir()) { oncekiDeger.set(k, Object.fromEntries(fanlar().map((f) => [f.ad, f.cfg]))); return yaz(() => ({ mode: FAN_SABIT, pct: 0 })); }
        const eski = oncekiDeger.get(k) || {};          // sayfa yenilendiyse bilinmez: anakartın kendi ayarı
        return yaz((f) => ({ mode: "BIOS", ...eski[f.ad] }));
      } };
  } },
};
const kayan = (d, hedef = []) => KAYANLAR[d].kur(hedef);
const sesAd = (k) => k === "ana" ? "Bilgisayar sesi" : sesDurum?.uygulamalar.find((u) => u.k === k)?.ad || k.replace(/\.exe$/, "") || "Sistem sesleri";
// aynı yazı yeniden yazılınca da tarayıcı yerleşimi baştan hesaplar: ızgara her turda bütün sayfalarıyla çizildiği için yalnızca değişen yazılır
const yaziKoy = (d, yazi) => { if (d.textContent !== yazi) d.textContent = yazi; };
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
setInterval(() => { if (!document.hidden && desteAcik && desteGorunen("muzik")) for (const d of $("deste-sayfalar").querySelectorAll(".w-soz")) d.yenile(); }, 400);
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
  saat: { ad: "Saat", en: 1, ilk: [2, 1], kur: () => {
    const saat = el("b"), tarih = el("span");
    return { ic: [saat, tarih], yenile: () => { yaziKoy(saat, saatYazi()); yaziKoy(tarih, new Date().toLocaleDateString("tr", { day: "numeric", month: "long", weekday: "long" })); } };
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
const kayMi = (t) => t?.is === "kaydirici", sesliKay = (t) => kayMi(t) && t.d === "ses";
const yeniKay = (d) => { const hedef = d === "ses" ? ["ana"] : [], { ad, simge } = kayan(d, hedef); return { is: "kaydirici", d, ad, simge, renk: "", hedef }; };

// iş -> {ad, simge, hedefler() -> [{d, ad}] (bilinmiyorsa null), acikMi(d, tuş): tuş yansın mı, yap(tuş),
// simdi(): şu anki seçim (yanan tuşa yeniden basınca öncekine dönülür), tekrar(d): basılı tutunca yinelensin mi, tut(tuş): basılı tutunca bir kez yapılan}
const ISLER = {
  guc: { ad: "Işıkları aç / kapat", simge: "💡", acikMi: () => gucAcik, yap: () => $("guc-dugme").onclick() },
  efekt: { ad: "Işık efekti", simge: "🌈", hedefler: () => isik.bolumler?.flatMap((b) => b.modlar.map((m) => ({ d: m.k, ad: m.ad }))),
    acikMi: (d, t) => isikOyle(t.hedef, 0, d), yap: isikTusu },
  sema: { ad: "Işık şeması", simge: "🎨", hedefler: () => isik.semalar?.map((s) => ({ d: s.ad, ad: s.ad })), acikMi: (d) => d === isik.sema_acik,
    yap: async (t) => { isik = (await eylem("sema_degistir", t.d)) || isik; ciz(); } },
  parlaklik: { ad: "Parlaklık", simge: "☀", hedefler: () => [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((d) => ({ d, ad: "%" + d })),
    acikMi: (d, t) => isikOyle(t.hedef, 1, d), yap: isikTusu },
  kip: { ad: "Mod", simge: "🎮", hedefler: () => kipler?.liste.map((k) => ({ d: k.id, ad: k.ad })), acikMi: (d) => d === kipler?.acik,
    yap: (t) => kipAc(kipler.liste.find((k) => k.id === t.d)) },
  medya: { ad: "Medya", simge: "⏯", hedefler: () => [["oynat", "Oynat / Duraklat"], ["onceki", "Önceki"], ["sonraki", "Sonraki"], ["ses_ac", "Ses aç"], ["ses_kis", "Ses kıs"]].map(([d, ad]) => ({ d, ad })),
    tekrar: (d) => d === "ses_ac" || d === "ses_kis", yap: (t) => eylem("medya", t.d) },
  sessiz: { ad: "Sessiz", simge: "🔇", acikMi: () => !!sesDurum?.ana?.sessiz, yap: async () => { await eylem("ses_ayar", "ana", null, !sesDurum?.ana?.sessiz); sesYokla(); } },
  cikis: { ad: "Ses çıkışı", simge: "🎧", hedefler: () => sesDurum?.cihazlar.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.cihazlar.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.cihazlar.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_cihaz", t.d)) },
  giris: { ad: "Ses girişi", simge: "🎤", hedefler: () => sesDurum?.girisler?.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.girisler?.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.girisler?.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_giris", t.d)) },
  ac: { ad: "Uygulama ya da site", simge: "🌐", yap: async (t) => {
    if (await eylem("ekranda_ac", t.d, t.ekran < ekranlar.length ? t.ekran : 0, true) === false) uyar(new Error(`${t.ad} hâlâ açılıyor; penceresi gelince ekranına geçer.`));
  }, tut: async (t) => {
    if (await pencere(`${t.ad} kapatılsın mı?`, "Kapat") && await eylem("ekranda_kapat", t.d) === false) uyar(new Error(`${t.ad} hâlâ açık; bilgisayarda bir şey soruyor olabilir.`));
  } },
  tus: { ad: "Klavye kısayolu", simge: "⌨", yap: (t) => eylem("tel_kisayol", t.d),
    tekrar: (d) => !d.includes("+") && !["sc:1D", "sc:2A", "sc:38", "sc:E05B"].includes(d) },      // Alt + F4 gibi birleşimler ve tek başına Ctrl, Shift, Alt, Windows yinelenmez
  makro: { ad: "Makro", simge: "🔁", hedefler: () => klavye?.makrolar?.map((d) => ({ d, ad: d })), acikMi: (d) => !!klavye?.calisan.includes(d),
    yap: async (t) => { await eylem("tel_makro", t.d); await klavyeOku(); } },
  bilgisayar: { ad: "Bilgisayar", simge: "💤", hedefler: () => Object.entries(PC).map(([d, [, ad]]) => ({ d, ad })), acikMi: (d) => zaman?.is === d,
    yap: (t) => bilgisayar(t.d, deste.onay !== false || UZAK, t.dk) },
  anahtar: { ad: "Wi-Fi, Bluetooth…", simge: "📶", hedefler: () => Object.entries(ANAHTARLAR).map(([d, [ad]]) => ({ d, ad })), acikMi: (d) => !!anahtarlar?.[d], yap: (t) => anahtarBas(t.d) },
  kaydirici: { ad: "Kaydırıcı", simge: "🎚", hedefler: () => Object.entries(KAYANLAR).filter(([d]) => d === "ses" ? !$("medya").hidden : d !== "fan" || fanGorunur).map(([d, k]) => ({ d, ad: k.ad })) },
  widget: { ad: "Widget", simge: "📊", hedefler: () => Object.entries(WIDGETLAR).map(([d, w]) => ({ d, ad: w.ad })) },
};

async function isikTusu(t) {               // ikinci basışta öncekine dönmeyi bilgisayar yapar
  const y = await eylem("isik_tusu", t.is, t.d, t.hedef || []);
  if (y) { isik = y; gucAcik ||= t.d !== 0; }
  ciz();
}

// tuş şu an neden çalışmaz ("": çalışır)
function desteEngel(t) {
  const is = ISLER[t.is], hedefler = is.hedefler?.();
  const sesW = t.is === "widget" && WIDGETLAR[t.d].ses;
  if (!isik.bolumler) return "";                       // bilgisayarın durumu henüz okunmadı
  if (KLAVYELI.includes(t.is) && !fareAcik || t.is === "bilgisayar" && $("pc-bolum").hidden) return IZIN_YOK;
  if ((sesW || ["medya", "sessiz", "cikis", "giris"].includes(t.is)) && $("medya").hidden) return SES_KAPALI;
  if (kayMi(t)) {
    if (sesliKay(t) ? $("medya").hidden : false) return SES_KAPALI;
    const k = kayan(t.d, t.hedef);
    return k.oku() || (sesliKay(t) ? !sesDurum : t.d === "fan" && !fan) ? "" : k.yok;      // henüz okunmadıysa soluk değil
  }
  if ((t.is === "efekt" || t.is === "parlaklik") && !isikYerler(t.hedef)) return ISIK_YOK;
  if (t.is === "kip" && !kipler) return "Modlar bilgisayarda kapatılmış: Sistem > Özellikler";
  if (t.is === "anahtar" && anahtarlar && anahtarlar[t.d] === null) return "Bu bilgisayarda yok";
  if (t.is === "makro" && klavye && !klavye.makrolar) return MAKRO_KAPALI;
  return hedefler && !hedefler.some((h) => h.d === t.d) ? "Artık yok" : "";
}

// yanan tuşa yeniden basınca dönülecek seçim: tuş -> basılmadan önceki (ışıklarda ve şemada bilgisayar hatırlar)
const oncekiler = JSON.parse(localStorage.getItem("deste-onceki")) || {};
function desteGeri(t) {
  const { simdi, acikMi, hedefler } = ISLER[t.is];
  if (!simdi) return t;
  const k = JSON.stringify([t.is, t.d]);
  if (!acikMi(t.d)) {
    oncekiler[k] = simdi();
    localStorage.setItem("deste-onceki", JSON.stringify(oncekiler));
    return t;
  }
  const d = oncekiler[k];
  return d == null || d === t.d || !hedefler().some((h) => h.d === d) ? null : { ...t, d };
}

const desteMesgul = new Set();            // yanıtı beklenen tuşlar: çift dokunuş iki kez çalışmasın
// false: çalışmadı (basılı tutma dursun)
async function desteBas(i) {
  const t = deste.tuslar[i], engel = desteEngel(t);
  if (engel) { uyar(new Error(engel)); return false; }
  if (desteMesgul.has(i)) return false;
  const yapilacak = desteGeri(t);
  if (!yapilacak) { uyar(new Error("Zaten açık; dönülecek önceki seçim yok")); return false; }
  if (deste.titre) navigator.vibrate?.(15);
  desteMesgul.add(i); desteCiz();
  try { return await ISLER[t.is].yap(yapilacak) !== null; } finally { desteMesgul.delete(i); desteCiz(); }
}

// ---- çizim ----
// her sayfanın tuş boyu ayrı (d.boylar; orada yoksa d.boy) -> [{no, bas: sayfanın ilk yeri, s: sütun, r: satır, n: yer sayısı}]
function sayfalar(d) {
  const y = [];
  for (let no = 0, bas = 0; no < DESTE_SAYFA; no++) {
    const [s, r] = (d.boylar?.[no] || d.boy).split("x").map(Number);
    y.push({ no, bas, s, r, n: s * r });
    bas += s * r;
  }
  return y;
}
const sayfasi = (i, d) => sayfalar(d).find((p) => i < p.bas + p.n);
// ---- düzen: kaydırıcı ve widget birden çok yer kaplar; listede sol üstteki yerdedir, kapladığı öteki yerler null ----
const olcu = (t) => t?.is === "kaydirici" ? [1, 2] : t?.is === "widget" ? [t.en, t.boy] : [1, 1];
const sigdir = (t, s, r) => t.is === "widget" ? { ...t, en: Math.min(t.en, s), boy: Math.min(t.boy, r) } : t;
const alan = (t) => { const [en, boy] = olcu(t); return en * boy; };
const doldur = (l) => Array.from(l, (t) => t ?? null);
const sayfaYerleri = ({ bas, n }) => Array.from({ length: n }, (_, k) => bas + k);
// sol üstü i'de olan en x boy karenin kapladığı yerler; sayfadan taşarsa null
function yerler(i, [en, boy], d) {
  const { bas, s, r } = sayfasi(i, d) || {};
  if (!(i >= 0) || !s || (i - bas) % s + en > s || Math.floor((i - bas) / s) + boy > r) return null;
  return Array.from({ length: en * boy }, (_, k) => i + k % en + Math.floor(k / en) * s);
}
// yer -> orayı kaplayan tuşun sırası (boşsa undefined)
function sahipler(l, b) {
  const y = [];
  l.forEach((t, i) => { if (t) for (const k of yerler(i, olcu(t), b) || [i]) y[k] = i; });
  return y;
}
// adaylardan ilk boş yere koyar; yer yoksa null
function desteKoy(l, t, b, adaylar = sayfalar(b).flatMap(sayfaYerleri)) {
  const dolu = sahipler(l, b), i = adaylar.find((x) => yerler(x, olcu(t), b)?.every((k) => dolu[k] === undefined));
  if (i === undefined) return null;
  const y = [...l]; y[i] = t;
  return doldur(y);
}
// t'yi i'ye (taşarsa sayfanın içine çekerek) koyar; yolundakiler önce `bosalan`a, sonra aynı sayfadaki boş yerlere geçer; sığmazlarsa null
function desteYerlestir(l, i, t, b, bosalan = []) {
  const [en, boy] = olcu(t), p = sayfasi(i, b), { bas, s, r } = p;
  i -= Math.max(0, (i - bas) % s + en - s) + s * Math.max(0, Math.floor((i - bas) / s) + boy - r);
  if (i < bas) return null;               // sayfanın tamamından büyük
  const h = yerler(i, [en, boy], b), dolu = sahipler(l, b);
  if (!h) return null;
  const giden = [...new Set(h.map((k) => dolu[k]))].filter((k) => k !== undefined).sort((x, z) => alan(l[z]) - alan(l[x]) || x - z);
  let y = [...l];
  for (const g of giden) y[g] = null;
  y[i] = t;
  for (const g of giden) y = y && desteKoy(y, l[g], b, [...bosalan, ...sayfaYerleri(p)]);
  return y && doldur(y);
}
// no. sayfanın boyu değişti (b0 -> b): tuşlar satırında ve sütununda kalır, sığmayan widget küçülür, yeri kalmayanlar önce bu sayfadaki,
// sonra öteki sayfalardaki boş yerlere geçer; hepsi sığmazsa null
function desteDiz(l, b0, b, no) {
  const p0 = sayfalar(b0)[no], p = sayfalar(b)[no], kalan = [];
  let y = Array.from({ length: p0.bas }, (_, i) => l[i]).concat(Array(p.n).fill(null), l.slice(p0.bas + p0.n));
  l.slice(p0.bas, p0.bas + p0.n).forEach((t, k) => {
    if (!t) return;
    t = sigdir(t, p.s, p.r);
    const x = k % p0.s, yer = x < p.s ? [p.bas + Math.floor(k / p0.s) * p.s + x].filter((i) => i < p.bas + p.n) : [];
    const z = desteKoy(y, t, b, yer);
    if (z) y = z; else kalan.push(t);
  });
  for (const t of kalan.sort((a, z) => alan(z) - alan(a))) y = y && (desteKoy(y, t, b, sayfaYerleri(p)) || desteKoy(y, t, b));
  if (!y || y.some((t, i) => t && !yerler(i, olcu(t), b))) return null;      // öteki sayfalar da sona kaymış olabilir
  while (y.length && !y.at(-1)) y.pop();
  return doldur(y);
}
// no. sayfanın yerine {boy, tuslar} koyar (boş liste: sayfayı temizler); öteki sayfalar yerinde kalır, sona sığmazlarsa null
function desteSayfaKoy(d, no, { boy, tuslar }) {
  const p = sayfalar(d)[no], boylar = Array.from({ length: Math.max(no + 1, d.boylar?.length || 0) }, (_, j) => j === no ? boy : d.boylar?.[j] || d.boy);
  const yeni = { ...d, boylar }, n = sayfalar(yeni)[no].n;
  const l = [...Array.from({ length: p.bas }, (_, i) => d.tuslar[i]), ...Array.from({ length: n }, (_, i) => tuslar[i]), ...d.tuslar.slice(p.bas + p.n)];
  if (l.some((t, i) => t && !yerler(i, olcu(t), yeni))) return null;
  while (l.length && !l.at(-1)) l.pop();
  return { ...yeni, tuslar: doldur(l) };
}
// i'deki tuşu j'ye taşır, yerler takas edilir; küçük tuş büyüğün üstüne bırakılınca büyük olan onun yerine geçer. Sayfadan büyük widget küçülür
function desteTasi(l, i, j, b) {
  const hedef = sahipler(l, b)[j];
  if (alan(l[hedef]) > alan(l[i])) [i, j] = [hedef, i];
  const y = [...l], { s, r } = sayfasi(j, b);
  y[i] = null;
  return desteYerlestir(y, j, sigdir(l[i], s, r), b, yerler(i, olcu(l[i]), b) || []);
}
// sayfalar yan yana ya da (ayar gecis_dikey) alt alta; yön kabın sınıfından okunur
const desteDikey = () => $("deste-sayfalar").classList.contains("dikey");
// sonsuz geçişte (ayar dongu) baştan önce son sayfanın, sondan sonra ilk sayfanın kopyası durur; kaydırma kopyada bitince asıl sayfaya atlanır (desteSar)
let ekSayfa = 0, sayfaSayisi = 1;         // ekSayfa: baştaki kopya sayısı (0 / 1)
const desteKonum = () => { const k = $("deste-sayfalar"); return desteDikey() ? k.scrollTop / k.clientHeight : k.scrollLeft / k.clientWidth; };
const desteSayfa = () => $("deste-sayfalar").clientWidth ? (Math.round(desteKonum()) - ekSayfa + sayfaSayisi) % sayfaSayisi : Math.max(0, sonSayfa);      // gizliyken son görülen
// yalnızca kaydırma bitince çağrılır: sürerken atlanırsa tarayıcının animasyonu eski yere geri çeker, iki sayfa birbirine karışır
function desteSar() {
  const j = desteSayfa();
  if (Math.abs(desteKonum() - ekSayfa - j) > .01) desteSayfaya(j, "instant");
}
function desteCiz() {
  if (!desteAcik || surukle) return;
  degistiyse("deste", [deste.boy, deste.boylar, deste.gecis_dikey, deste.dongu, deste.tuslar, deste.yan, desteDuzen, fareAcik], () => {
    const kap = $("deste-sayfalar"), acikSayfa = desteSayfa(), dolu = sahipler(deste.tuslar, deste);
    const son = deste.tuslar.length ? sayfasi(deste.tuslar.length - 1, deste).no + 1 : 0, liste = sayfalar(deste).slice(0, son + 1), sayfa = liste.length;      // sonda hep bir boş sayfa durur
    const dongu = deste.dongu !== false && !desteDuzen && sayfa > 1, cizilen = dongu ? [liste.at(-1), ...liste, liste[0]] : liste;
    ekSayfa = +dongu; sayfaSayisi = sayfa;
    kap.replaceChildren(...cizilen.map((p, no) => {
      const kare = el("div", { className: "deste-sayfa" + (p.r > 3 ? " sik" : "") }, ...sayfaYerleri(p).filter((i) => (dolu[i] ?? i) === i).map((i) => {
        const b = desteTusu(i), [en, boy] = olcu(deste.tuslar[i]);
        b.style.gridArea = `${Math.floor((i - p.bas) / p.s) + 1} / ${(i - p.bas) % p.s + 1} / span ${boy} / span ${en}`;
        return b;
      }));
      kare.style.setProperty("--s", p.s); kare.style.setProperty("--r", p.r);
      kare.inert = dongu && (!no || no > sayfa);
      return kare;
    }));
    $("deste-yan").hidden = !deste.yan;
    $("deste-yan").replaceChildren(...(deste.yan || []).map((t, i) => t ? desteKay(t, () => tusFormu(i, true)) : bosYer(() => tusFormu(i, true))));
    kap.classList.toggle("dikey", !!deste.gecis_dikey);
    desteSayfaya(acikSayfa, "instant");
    $("deste-noktalar").replaceChildren(...(sayfa < 2 ? [] : Array.from({ length: sayfa }, (_, j) => el("button", { ariaLabel: `${j + 1}. sayfa`, onclick: () => desteSayfaya(j) }))));
    desteNokta();
    $("deste").classList.toggle("duzen", desteDuzen);
    $("deste-duzenle").textContent = desteDuzen ? "Bitti" : "Düzenle";
    $("deste-duzenle").classList.toggle("secili", desteDuzen);
    $("deste-ayar").hidden = desteDuzen;
    $("deste-sayfa-is").hidden = !desteDuzen;
    $("deste-ek-ekran").hidden = desteDuzen || $("ek-ekran-bolum").hidden;
    $("deste-kamera").hidden = desteDuzen || $("kamera-bolum").hidden;
  });
  for (const b of $("deste-sayfalar").querySelectorAll(".deste-tus")) {
    const t = deste.tuslar[b.dataset.yer];
    if (!t) continue;
    const acikMi = ISLER[t.is].acikMi, engel = !!desteEngel(t), yanik = !desteDuzen && !engel && !!acikMi?.(t.d, t);
    b.classList.toggle("secili", yanik); b.classList.toggle("soluk", engel); b.classList.toggle("bekliyor", desteMesgul.has(+b.dataset.yer));
    if (acikMi) b.setAttribute("aria-pressed", yanik);
    if (t.is === "bilgisayar") yaziKoy(b.querySelector(".ad"), yanik ? `${zaman.dk} dk kaldı` : t.ad);
  }
  for (const b of $("deste-orta").querySelectorAll(".deste-kay, .deste-widget")) b.yenile();
}
function bosYer(ekle) {
  const b = el("button", { className: "dugme tus deste-tus bos-yer", textContent: "+", ariaLabel: "Tuş ekle" });
  b.onclick = ekle;
  return b;
}
// içindeki görünmez çubuk gerçektir: klavye, ekran okuyucu ve telefon.js kaydirici() onunla çalışır. Değer parmağın oynadığı kadar değişir
function desteKay(t, duzenle) {
  const h = kayan(t.d, t.hedef), ad = t.ad || h.ad, g = el("input", { type: "range", min: t.d === "hiz" ? 1 : 0, max: 100, ariaLabel: ad }), yazi = el("b");
  const simge = el(h.bas ? "button" : "span", { className: "kay-simge" }, el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
  const b = el("div", { className: "dugme tus deste-kay" }, el("i", { className: "dolgu" }), g, yazi, simge, el("span", { className: "ad", textContent: ad }));
  const goster = (metin) => { b.style.setProperty("--d", g.value + "%"); dolu(g); yaziKoy(yazi, metin || "%" + g.value); };
  if (t.renk) b.style.setProperty("--renk", t.renk);
  g.disabled = desteDuzen;
  if (desteDuzen) { b.tabIndex = 0; b.role = "button"; b.ariaLabel = ad; b.onkeydown = (o) => { if (o.key === "Enter" || o.key === " ") { o.preventDefault(); duzenle(); } }; }
  kaydirici(g, async (v, bitti) => { await h.yolla(v, bitti); if (bitti) desteCiz(); });
  g.addEventListener("input", () => goster());
  b.yenile = () => {
    if (surukleme) return;
    const engel = desteEngel(t), o = h.oku();
    b.classList.toggle("soluk", !!engel); b.classList.toggle("kisik", !!o?.kisik);
    if (!desteDuzen) g.disabled = !!engel || !o;
    if (o) g.value = o.v;
    goster(o ? o.yazi : "–");
    if (h.bas) { simge.ariaLabel = `${ad}: ${h.basAd}`; simge.setAttribute("aria-pressed", !!o?.kisik); }
  };
  if (h.bas) simge.onclick = async () => {
    if (desteDuzen || desteEngel(t)) return;            // tıklama kareye geçer: form ya da açıklama
    if (deste.titre) navigator.vibrate?.(15);
    await h.bas(); desteCiz();
  };
  b.onclick = () => {
    if (desteDuzen) { if (!surukleBitti()) duzenle(); return; }
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel));
  };
  b.addEventListener("pointerdown", (o) => {
    if (desteDuzen || !o.isPrimary || g.disabled) return;
    let y = o.clientY, v = +g.value, oynadi = false;
    b.onpointermove = (e) => {
      if (e.pointerId !== o.pointerId) return;
      if (!oynadi) {
        if (Math.abs(e.clientY - y) < DOKUNMA_PX) return;
        oynadi = true; y += Math.sign(e.clientY - y) * DOKUNMA_PX;      // eşik kadar sıçramasın
        b.setPointerCapture(o.pointerId);               // baştan alınsa simgenin tıklaması gelmezdi
      }
      const yeni = Math.round(Math.max(+g.min, Math.min(100, v + (y - e.clientY) / b.clientHeight * 100)));
      if (yeni !== +g.value) { g.value = yeni; g.dispatchEvent(new Event("input")); }
    };
    const birak = (e) => {
      if (e.pointerId !== o.pointerId) return;
      b.onpointermove = b.onpointerup = b.onpointercancel = b.onlostpointercapture = null;
      if (oynadi) g.dispatchEvent(new Event("change"));
    };
    b.onpointerup = b.onpointercancel = birak;
    b.onlostpointercapture = (e) => { if (oynadi && e.target === b) birak(e); };
  });
  return b;
}
function desteWidget(t, i) {
  const { ic, yenile } = WIDGETLAR[t.d].kur(t);
  const b = el("div", { className: `dugme tus deste-tus deste-widget w-${t.d}${t.boy > 1 ? " uzun" : WIDGETLAR[t.d].ses && sayfasi(i, deste).r > 3 ? " basik" : ""}`, role: desteDuzen ? "button" : "group", ariaLabel: t.ad }, ...ic);
  b.dataset.yer = i; b.yenile = yenile;
  if (t.renk) { b.classList.add("renkli"); b.style.setProperty("--renk", t.renk); }
  if (desteDuzen) {
    for (const d of ic) d.inert = true;   // düzenlerken içindeki düğmeler değil, widget'ın kendisi tutulur
    b.tabIndex = 0;
    b.onkeydown = (o) => { if (o.key === "Enter" || o.key === " ") { o.preventDefault(); tusFormu(i); } };
    b.onpointerdown = (o) => surukleBasla(o, b, i);
  }
  b.onclick = () => {
    if (desteDuzen) { if (!surukleBitti()) tusFormu(i); return; }
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel));
  };
  return b;
}
function desteTusu(i) {
  if (kayMi(deste.tuslar[i])) {
    const k = desteKay(deste.tuslar[i], () => tusFormu(i));
    k.classList.add("deste-tus"); k.dataset.yer = i;
    k.addEventListener("pointerdown", (o) => { if (desteDuzen) surukleBasla(o, k, i); });
    return k;
  }
  if (deste.tuslar[i]?.is === "widget") return desteWidget(deste.tuslar[i], i);
  if (!deste.tuslar[i]) { const k = bosYer(() => { if (!surukleBitti()) tusFormu(i); }); k.dataset.yer = i; return k; }
  const t = deste.tuslar[i], b = el("button", { className: "dugme tus deste-tus" });
  b.dataset.yer = i;
  if (ikonMu(t)) b.append(ikonResmi(t.d));
  else if (t.simge) b.append(el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
  b.append(el("span", { className: "ad", textContent: t.ad || ISLER[t.is].ad }));
  if (t.renk) { b.classList.add("renkli"); b.style.setProperty("--renk", t.renk); }
  b.onclick = () => { if (!surukleBitti() && !tutuldu()) (desteDuzen ? tusFormu : desteBas)(i); };
  if (!desteDuzen && ISLER[t.is].tekrar?.(t.d)) tekrarla(b, () => desteBas(i));
  if (!desteDuzen && ISLER[t.is].tut) tekrarla(b, () => {
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel)); else { if (deste.titre) navigator.vibrate?.(15); ISLER[t.is].tut(t); }
    return false;                         // yinelenmez
  });
  b.onpointerdown = (o) => { if (desteDuzen) surukleBasla(o, b, i); };
  return b;
}
function desteSayfaya(j, behavior = "smooth") { const k = $("deste-sayfalar"); k.scrollTo({ [desteDikey() ? "top" : "left"]: (j + ekSayfa) * (desteDikey() ? k.clientHeight : k.clientWidth), behavior }); }
// öndeki programın sayfası: gecis {no: programın açtığı sayfa, geri: önceki sayfa} | null; hedef: programın sayfası, bağlı değilse -1 -> [yeni gecis, gidilecek sayfa | null]
function desteGecisi(gecis, simdi, hedef) {
  if (hedef >= 0) return simdi === hedef ? [gecis?.no === hedef ? gecis : null, null] : [{ no: hedef, geri: gecis?.no === simdi ? gecis.geri : simdi }, hedef];
  return [null, gecis?.no === simdi ? gecis.geri : null];      // sayfa bu arada elle değiştiyse orada kalır
}
let ondeki = null, gecis = null;
function desteProgram(ad) {
  if (ad === ondeki || !desteAcik || desteDuzen || surukle || !$("deste-form").hidden || $("pencere").open) return;      // iş bitince sonraki yoklamada geçer
  ondeki = ad;
  const hedef = ad ? (deste.programlar || []).findIndex((l) => l.includes(ad)) : -1;
  let git;
  [gecis, git] = desteGecisi(gecis, desteSayfa(), hedef < sayfaSayisi ? hedef : -1);
  if (git !== null) desteSayfaya(git);
}
let sonSayfa = -1;
function desteNokta() {
  if (!$("deste-sayfalar").clientWidth) return;
  const j = desteSayfa();
  if (j !== sonSayfa) { sonSayfa = j; if (deste) desteTazele(); }      // gelinen sayfanın verisi beklemeden okunur
  [...$("deste-noktalar").children].forEach((b, k) => b.toggleAttribute("aria-current", j === k));
}
let sarBekle = 0;
$("deste-sayfalar").addEventListener("scroll", () => {
  desteNokta();
  if (!("onscrollend" in window)) { clearTimeout(sarBekle); sarBekle = setTimeout(desteSar, 150); }      // eski iPhone
}, { passive: true });
$("deste-sayfalar").addEventListener("scrollend", (o) => { if (o.target === o.currentTarget) desteSar(); });      // sayfadaki listelerinki değil
new ResizeObserver(() => { if ($("deste-sayfalar").clientWidth) desteSayfaya(Math.max(0, sonSayfa), "instant"); }).observe($("deste-sayfalar"));      // form kapanınca, telefon dönünce aynı sayfa
$("deste-duzenle").onclick = () => { desteDuzen = !desteDuzen; desteCiz(); };

// yanıt beklenmeden çizilir; kaydedilemezse eski düzene döner
// art arda kayıtlar sırayla gider: her biri öncekinin imzasını taşımalı, yoksa kendi değişikliği başka telefonunki sanılır
let desteImza = "", desteSon = Promise.resolve(), kayitNo = 0;
async function desteKaydet(yeni) {
  const eski = deste, no = ++kayitNo;
  deste = yeni; desteCiz();
  const is = desteSon = desteSon.then(() => eylem("deste_kaydet", { ...yeni, imza: desteImza })).then((d) => { if (d) desteImza = d.imza; return d; });
  const d = await is;
  if (no !== kayitNo) return !!d;         // arkasından yeni kayıt geldi: düzeni o yazar
  const guncel = d || await py("deste").catch(() => null);
  if (no !== kayitNo) return !!d;
  deste = guncel || eski;
  if (!d && guncel && guncel.imza !== desteImza) {      // başka telefonda değişmiş: açık form eski düzene göre
    desteImza = guncel.imza;
    if (!$("deste-form").hidden) formKapat();
  }
  desteYon();
  return !!d;
}

// ---- sürükleyip taşıma ----
let surukle = null, surukleSon = -1e9;    // surukle: {i, x, y, hayalet, kenar}
// ekrandaki noktanın ızgaradaki yeri; ızgaranın dışındaysa -1
function desteYeri(x, y) {
  const k = $("deste-sayfalar").getBoundingClientRect(), { bas, s, r } = sayfalar(deste)[desteSayfa()], sut = Math.floor((x - k.left) / k.width * s), sat = Math.floor((y - k.top) / k.height * r);
  return sut < 0 || sut >= s || sat < 0 || sat >= r ? -1 : bas + sat * s + sut;
}
// tuş bu kadar yaklaşınca komşu sayfaya geçilir; o kenar ışıldar
const kenarPayi = (k) => desteDikey() ? Math.max(48, k.height * .15) : Math.max(72, k.width * .11);
function kenarIsik(yon, k, pay) {
  const b = $("deste-kenar"), dikey = desteDikey(), var_ = !!yon && desteSayfa() + yon >= 0 && desteSayfa() + yon < sayfaSayisi;
  b.hidden = !var_;
  if (var_) Object.assign(b.style, { left: (dikey || yon < 0 ? k.left : k.right - pay) + "px", top: (!dikey || yon < 0 ? k.top : k.bottom - pay) + "px",
    width: (dikey ? k.width : pay) + "px", height: (dikey ? pay : k.height) + "px" });
  if (var_) b.style.setProperty("--yon", dikey ? yon < 0 ? "to top" : "to bottom" : yon < 0 ? "to left" : "to right");
}
const surukleBitti = () => performance.now() - surukleSon < 100;      // bırakınca gelen tıklama formu açmasın
function surukleBasla(o, b, i) {
  if (surukle || !o.isPrimary) return;    // ikinci parmak
  const tutulan = desteYeri(o.clientX, o.clientY);
  const s = { i, x: o.clientX, y: o.clientY, hayalet: null, kenar: 0 };
  b.setPointerCapture(o.pointerId);
  const kenar = () => {                   // kenarda bekleyince komşu sayfa
    const k = $("deste-sayfalar"), j = desteSayfa() + s.yon;
    if (j >= 0 && j < k.children.length) desteSayfaya(j);
    s.kenar = setTimeout(kenar, 900);
  };
  b.onpointermove = (e) => {
    if (e.pointerId !== o.pointerId) return;
    if (!s.hayalet) {
      if (Math.hypot(e.clientX - s.x, e.clientY - s.y) < DOKUNMA_PX) return;
      const k = b.getBoundingClientRect();
      surukle = s;
      s.hayalet = b.cloneNode(true);
      s.hayalet.classList.add("hayalet");
      Object.assign(s.hayalet.style, { left: k.left + "px", top: k.top + "px", width: k.width + "px", height: k.height + "px" });
      document.body.append(s.hayalet);
      b.classList.add("tasiniyor");
    }
    s.hayalet.style.transform = `translate(${e.clientX - s.x}px, ${e.clientY - s.y}px)`;
    const k = $("deste-sayfalar").getBoundingClientRect(), pay = kenarPayi(k), [yer, bas, son] = desteDikey() ? [e.clientY, k.top + pay, k.bottom - pay] : [e.clientX, k.left + pay, k.right - pay];
    const yon = yer < bas ? -1 : yer > son ? 1 : 0;
    if (yon !== s.yon) { clearTimeout(s.kenar); s.yon = yon; kenarIsik(yon, k, pay); if (yon) s.kenar = setTimeout(kenar, 600); }
  };
  const birak = (e) => {
    if (e.pointerId !== o.pointerId) return;
    b.onpointermove = b.onpointerup = b.onpointercancel = null;
    clearTimeout(s.kenar);
    if (!s.hayalet) return;
    s.hayalet.remove(); b.classList.remove("tasiniyor"); kenarIsik(0);
    surukle = null; surukleSon = performance.now();
    const yer = e.type === "pointerup" ? desteYeri(e.clientX, e.clientY) : -1;
    if (yer < 0 || yer === tutulan) return;
    // büyük kare neresinden tutulduysa oradan bırakılır: sol üst yeri bulunur, sayfanın soluna / üstüne taşmaz
    const kare = (k) => { const p = sayfasi(k, deste); return [(k - p.bas) % p.s, Math.floor((k - p.bas) / p.s), p]; };
    const [tx, ty] = kare(tutulan), [ix, iy] = kare(i), [hx, hy, p] = kare(yer);
    const j = p.bas + Math.max(0, hy - (ty - iy)) * p.s + Math.max(0, hx - (tx - ix));
    if (j === i) return;
    const l = desteTasi(deste.tuslar, i, j, deste);
    if (l) desteKaydet({ ...deste, tuslar: l });
    else uyar(new Error("Buraya sığmıyor: sayfada yeterince boş yer yok"));
  };
  b.onpointerup = b.onpointercancel = birak;
}

// ---- tuş formu ----
// eşit sütunlar (en çok 5); satırında tek kalan düğme satırı doldurur
function desteIzgara(...dugmeler) {
  const n = Math.min(5, dugmeler.length), d = el("div", { className: "deste-secim" }, ...dugmeler);
  d.style.setProperty("--n", n);
  if (dugmeler.length > 5 && dugmeler.length % 5 === 1) d.lastChild.style.gridColumn = "1 / -1";
  return d;
}
const desteSira = (l, secili, sec) => desteIzgara(...l.map(([d, ad]) => {
  const b = tus(ad, d === secili, () => sec(d));
  b.setAttribute("aria-pressed", d === secili);
  return b;
}));
// birden çok seçilebilen düğmeler: [[d, ad, alt yazı]]
const desteCoklu = (l, secili, cevir) => desteIzgara(...l.map(([d, ad, alt]) => { const b = tus(ad, secili.includes(d), () => cevir(d), alt); b.setAttribute("aria-pressed", secili.includes(d)); return b; }));
const cevrik = (l, d) => l.includes(d) ? l.filter((x) => x !== d) : [...l, d];
// tuşun / kaydırıcının işleyeceği cihazlar, fanlar ya da uygulamalar; yaz(yeni hedef)
function hedefSecimi(t, yaz) {
  const h = t.hedef || [], b = (yazi) => el("b", { textContent: yazi }), p = (yazi) => el("p", { className: "ipucu", textContent: yazi });
  if (t.d === "ses" && kayMi(t)) {
    const l = ["ana", ...new Set([...(sesDurum?.uygulamalar || []).map((u) => u.k), ...h.filter((k) => k !== "ana")])];
    return [b("Hangi sesleri ayarlasın?"), desteCoklu(l.map((k) => [k, sesAd(k)]), h, (k) => yaz(cevrik(h, k))), p("Birden çok seçebilirsin. Listede şu an ses çıkaran uygulamalar var; görünmüyorsa önce uygulamada bir ses çal.")];
  }
  if (t.d === "fan" && kayMi(t)) {
    return [b("Hangi fanları ayarlasın?"), desteSira([["", "Bütün fanlar"]], h.length ? null : "", () => yaz([])), desteCoklu(fanKontrol().map((f) => [f.ad, f.baslik]), h, (k) => yaz(cevrik(h, k))),
      p("Birden çok seçebilirsin. Izgarada simgesine dokununca fan sıfıra iner, yeniden dokununca eski ayarına döner.")];
  }
  const parca = h.filter((x) => /^[zg]:/.test(x)), bolum = (ad, l) => l?.length ? [b(ad), desteCoklu(l, h, (k) => yaz(cevrik(parca, k)))] : [];
  return [desteSira([["", "Bütün cihazlar"], ["sec", "Seçili cihazlar"]], !h.length ? "" : h[0], (d) => yaz(d ? [d] : [])),
    ...(h[0] === "sec" ? [p("Işıklar sayfasında o an seçili olan cihazlar; hiçbiri seçili değilse hepsi.")] : []),
    ...bolum("Gruplar", isik.gruplar?.map((g) => ["g:" + g.id, g.ad])), ...bolum("Cihazlar", isik.bolgeler?.map((z) => ["z:" + z.id, z.ad])),
    ...(isik.semalar?.length ? [b("Şemalar"), desteSira(isik.semalar.map((x) => ["s:" + x.ad, x.ad]), h[0], (d) => yaz([d])), p("Şema yüklü değilse önce o yüklenir.")] : [])];
}
// tam ekran form: üstte sabit duran Vazgeç, sekmeler ve Kaydet; altta seçili bölüm. gizli(k): o sekme şu an yok
function formSekmeleri(adlar, bolumler, gizli) {
  const sekmeler = adlar.map(([k, yazi]) => { const b = tus(yazi, false, () => sekmeAc(k)); b.classList.add("sekme"); b.dataset.k = k; return b; });
  const sekmeAc = (k) => {
    for (const b of sekmeler) { b.hidden = gizli(b.dataset.k); b.setAttribute("aria-pressed", b.dataset.k === k); }
    for (const x in bolumler) bolumler[x].hidden = x !== k;
    $("deste-form").scrollTop = 0;
  };
  return [sekmeler, sekmeAc];
}
function formAc(dugmeler, hata, bolumler) {
  $("deste-form").replaceChildren(el("div", { className: "deste-bas" }, el("div", {}, ...dugmeler), hata), ...Object.values(bolumler));
  $("deste-form").hidden = false; $("deste-govde").hidden = true;
  $("deste-form").scrollTop = 0;
  uyandir();
}
function formKapat() { $("deste-form").hidden = true; $("deste-form").replaceChildren(); $("deste-govde").hidden = false; uyandir(); desteCiz(); }
const TURLER = [["tus", "Butonlar"], ["kaydirici", "Kaydırıcılar"], ["widget", "Widgetlar"]];
// yan: sağdaki sabit şeridin i. yeri (yalnızca kaydırıcı)
function tusFormu(i, yan = false) {
  const eski = (yan ? deste.yan : deste.tuslar)[i], t = eski ? { ...eski } : yan ? { ...yeniKay("parlaklik"), d: "", ad: "", simge: ISLER.kaydirici.simge } : { is: "efekt", d: "", ad: "", simge: ISLER.efekt.simge, renk: "", ekran: 0 };
  let tur = ["kaydirici", "widget"].includes(t.is) ? t.is : "tus";
  const hedefAd = () => kayMi(t) ? t.d && kayan(t.d, t.hedef).ad : t.is === "bilgisayar" && t.d ? PC[t.d][1] + (t.dk ? ` (${t.dk} dk)` : "") : t.is === "ac" ? (t.d === eski?.d ? eski.ad : uygulamaAd) : t.is === "tus" ? kisayolAd(t.d) : (ISLER[t.is].hedefler?.() || []).find((h) => h.d === t.d)?.ad || (ISLER[t.is].hedefler ? "" : ISLER[t.is].ad);
  const secmeli = () => t.is === "widget" ? !!t.d : !kayMi(t) && (!!ISLER[t.is].hedefler || KLAVYELI.includes(t.is));
  const hedefli = () => t.is === "efekt" || t.is === "parlaklik" || kayMi(t) && !!t.d && t.d !== "hiz";
  let uygulamaAd = "", liste = null, klavyeTaze = false;
  const ad = el("input", { type: "text", maxLength: 40, value: eski && eski.ad !== hedefAd() ? eski.ad : "", ariaLabel: "Tuşun adı", autocomplete: "off" });
  const isler = el("div", { className: "deste-sekme" }), hedefKart = el("div", { className: "deste-sekme" }), simgeler = el("div"), boyutKart = el("div", { className: "deste-ikili" }), gorunen = el("div", { className: "deste-sekme" }), nerede = el("div", { className: "deste-sekme" }), renk = el("div"), hata = el("p", { className: "hata", role: "alert" });
  const ara = el("input", { type: "search", enterKeyHint: "search", autocomplete: "off", spellcheck: false });
  const sonuc = el("div", { className: "deste-sekme" }), ipucu = el("p", { className: "ipucu" });

  let adElle = false;                     // hedef değişince eski ad kalmasın; bu formda elle yazılan kalır
  ad.oninput = () => { adElle = true; };
  const hazirSimge = () => kayMi(t) && t.d ? kayan(t.d, t.hedef).simge : t.is === "anahtar" && t.d ? ANAHTARLAR[t.d][1] : ISLER[t.is].simge;
  const nereyeCiz = () => nerede.replaceChildren(...(hedefli() ? hedefSecimi(t, (h) => {
    const hazir = t.simge === hazirSimge();
    t.hedef = h; hata.textContent = "";
    if (kayMi(t) && hazir) { t.simge = hazirSimge(); simgeCiz(); }
    nereyeCiz(); ad.placeholder = hedefAd() || "Tuşun adı";
  }) : []));
  const sec = (d) => {
    const hazir = t.simge === hazirSimge();
    if (d !== t.d && !adElle) ad.value = "";
    if (d !== t.d && (kayMi(t) || t.is === "widget")) { t.hedef = d === "ses" ? ["ana"] : []; t.goster = []; }
    t.d = d; hata.textContent = "";
    if (t.is === "widget") {
      const w = WIDGETLAR[d], { s, r } = sayfasi(i, deste);
      t.en = Math.max(w.en, Math.min(s, t.en || w.ilk[0])); t.boy = Math.min(r, t.boy || w.ilk[1]);
      boyutCiz();
    }
    if ((kayMi(t) || t.is === "anahtar") && hazir) { t.simge = hazirSimge(); simgeCiz(); }      // simge elle seçilmediyse ayarladığı değerinki
    hedefCiz();
  };
  const boyutCiz = () => {
    const degerler = t.is === "widget" && t.d ? WIDGETLAR[t.d].degerler?.() : null, g = t.goster || [];
    gorunen.hidden = !degerler && t.d !== "muzik";
    if (degerler) {
      const l = [...degerler, ...g.filter((d) => !degerler.some((x) => x.d === d)).map((d) => ({ d, ad: d }))];
      gorunen.replaceChildren(el("b", { textContent: "Gösterilecekler" }), desteSira([["", "Hepsi"]], g.length ? null : "", () => { t.goster = []; boyutCiz(); }),
        desteCoklu(l.map((x) => [x.d, x.ad, g.includes(x.d) ? `${g.indexOf(x.d) + 1}. sırada` : "–"]), g, (d) => { t.goster = cevrik(g, d); boyutCiz(); }),
        el("p", { className: "ipucu", textContent: "Dokunduğun sırayla dizilir. Sırayı değiştirmek için çıkarıp yeniden dokun." }));
    } else if (t.d === "muzik") {
      const l = desteIzgara(desteAnahtar("Şarkının resmi", t.kapak !== false, () => { t.kapak = t.kapak === false; boyutCiz(); }), ...[["Şarkı sözleri", "soz"], ["Uygulama teması", "tema"], ["Şarkı rengi", "sarki_renk"], ["Video kapağı", "video"], ["Son kapak kalsın", "son_kapak"]].map(([yazi, k]) => desteAnahtar(yazi, !!t[k], () => { t[k] = !t[k]; boyutCiz(); })));
      l.style.setProperty("--n", 3); l.lastChild.style.gridColumn = "";      // altı eşit düğme: 3 x 2
      gorunen.replaceChildren(l,
      el("p", { className: "ipucu", textContent: "Uygulama teması Spotify, YouTube Music ve YouTube'da, şarkı rengi ilk ikisinde görünür; ikisi açıksa üst üste biner. Video kapağı, YouTube videosunda bütün widget'ı kaplar. Son kapak kalsın: şarkı ya da video kapanınca, yenisi çalana dek son görünüm durur." }),
      el("p", { className: "ipucu", textContent: "Sözler lrclib.net sitesinden gelir: şarkının adı, sanatçısı oraya gönderilir. Her şarkının sözü bulunmaz." }));
    }
    boyutKart.hidden = t.is !== "widget" || !t.d;
    if (boyutKart.hidden) return;
    const { s, r } = sayfasi(i, deste);
    boyutKart.replaceChildren(...[["En", "en", WIDGETLAR[t.d].en, s], ["Boy", "boy", 1, r]].map(([yazi, k, ilk, son]) => {
      const d = desteSira(Array.from({ length: son - ilk + 1 }, (_, j) => [ilk + j, ilk + j]), t[k], (x) => { t[k] = x; hata.textContent = ""; boyutCiz(); });
      d.style.setProperty("--n", son - ilk + 1); d.lastChild.style.gridColumn = "";
      for (const b of d.children) b.ariaLabel = `${yazi} ${b.textContent}`;
      return el("div", { className: "deste-satir" }, el("b", { textContent: yazi }), d);
    }));
  };
  const hedefCiz = () => {
    ad.placeholder = hedefAd() || "Tuşun adı";
    const y = kucuk(ara.value.trim());
    if (t.is === "ac") {
      const b = y ? adayBul(ara.value, liste, () => false) : { liste: [], ipucu: "" };
      const secilen = t.d ? [[t.d, hedefAd()]] : [];
      sonuc.replaceChildren(...(ekranlar.length > 1 ? [desteSira(ekranlar.map((e, j) => [j, e]), t.ekran ?? 0, (e) => { t.ekran = e; hedefCiz(); })] : []), desteSira([...secilen, ...b.liste.filter((u) => u.ac !== t.d).map((u) => [u.ac, u.ad])], t.d, (d) => {
        uygulamaAd = b.liste.find((u) => u.ac === d)?.ad || uygulamaAd;
        if (t.simge === ISLER.ac.simge) t.simge = IKON;      // simge elle seçilmediyse uygulamanınki
        sec(d); simgeCiz();
      }));
      ipucu.textContent = b.ipucu;
      return;
    }
    if (t.is === "tus") {                 // Ctrl, Shift, Alt, Windows açılıp kapanır, yanına bir tuş seçilir
      const [ekler, tuslar] = [klavye?.tuslar.slice(0, 4) || [], klavye?.tuslar.slice(4) || []], secili = t.d ? t.d.split("+") : [];
      const tek = secili.find((k) => !ekler.some((e) => e[0] === k)) || "";
      const yaz = (ek, k) => sec([...ekler.map((e) => e[0]).filter((e) => ek(e)), k].filter(Boolean).join("+"));
      const bulunan = tuslar.filter(([, a]) => kucuk(a).includes(y));
      sonuc.replaceChildren(desteIzgara(...ekler.map(([k, a]) => desteAnahtar(a, secili.includes(k), () => yaz((e) => secili.includes(e) !== (e === k), tek)))),
        el("b", { textContent: "Tuş" }), desteSira(bulunan, tek, (k) => yaz((e) => secili.includes(e), k === tek ? "" : k)));
      ipucu.textContent = klavye && !bulunan.length ? "Bulunamadı." : "";
      return;
    }
    const hepsi = (ISLER[t.is].hedefler?.() || []).map((h) => [h.d, h.ad]), bulunan = hepsi.filter(([, a]) => kucuk(a).includes(y));
    sonuc.replaceChildren(desteSira(bulunan, t.d, sec), ...(t.is === "bilgisayar" ? [el("b", { textContent: "Ne kadar sonra?" }), desteSira(PC_SURE, t.dk || 0, (dk) => { t.dk = dk; hedefCiz(); }),
      el("p", { className: "ipucu", textContent: "Zamanlayıcı kuruluyken tuşta kalan süre yazar; yeniden basınca iptal olur." })] : []));
    ipucu.textContent = bulunan.length ? "" : hepsi.length ? "Bulunamadı." : t.is !== "makro" ? "Bilgisayarda henüz yok." : !klavye ? "" : klavye.makrolar ? "Makroları bilgisayarda Tuşlar sayfasından kaydet." : MAKRO_KAPALI;
  };
  const sonrakiSekme = () => sekmeAc(secmeli() ? "secim" : hedefli() ? "nerede" : "is");
  const isDegis = (k) => {
    if (t.simge === hazirSimge() || t.simge === IKON) t.simge = ISLER[k].simge;
    if (!adElle) ad.value = "";
    t.is = k; t.d = ""; t.hedef = []; ara.value = ""; hata.textContent = "";
  };
  const isCiz = () => {
    isler.replaceChildren(...(yan ? [] : [desteSira(TURLER, tur, (k) => { tur = k; isCiz(); })]), tur === "tus"
      ? desteSira(Object.entries(ISLER).filter(([k]) => k !== "kaydirici" && k !== "widget").map(([k, v]) => [k, v.ad]), t.is, (k) => {
        if (k !== t.is) { isDegis(k); isCiz(); simgeCiz(); }
        sonrakiSekme();
      })
      : desteSira(ISLER[tur].hedefler().map((h) => [h.d, h.ad]), t.is === tur ? t.d : null, (d) => {
        if (t.is !== tur) isDegis(tur);
        sec(d); isCiz(); simgeCiz(); sonrakiSekme();
      }));
    nereyeCiz();
    const { hedefler } = ISLER[t.is], ac = t.is === "ac", klavyeli = t.is === "tus" || t.is === "makro";
    simgeler.hidden = t.is === "widget";
    boyutCiz();
    ara.placeholder = ara.ariaLabel = ac ? "Uygulama adı ya da site (netflix.com)" : "Ara";
    const engel = KLAVYELI.includes(t.is) && !fareAcik;
    hedefKart.hidden = kayMi(t) || t.is === "widget";
    if (hedefKart.hidden) ad.placeholder = hedefAd() || "Tuşun adı"; else hedefKart.replaceChildren(...(engel ? [el("p", { className: "ipucu", textContent: IZIN_YOK })] : [...(ac || t.is === "tus" || (hedefler?.() || []).length > 12 ? [ara] : []), sonuc, ipucu]));
    if (ac && !engel && !liste) eylem("uygulamalar").then((l) => { liste = l || []; if (t.is === "ac") hedefCiz(); });
    if (klavyeli && !engel && !klavyeTaze) klavyeOku().then(() => {
      if (t.is !== "tus" && t.is !== "makro") return;
      klavyeTaze = !!klavye;
      if (klavye) isCiz(); else ipucu.textContent = "Tuşlar bilgisayardan okunamadı. Başka bir iş seçip yeniden dene.";
    });
    if ((t.is === "cikis" || t.is === "giris" || tur !== "tus") && !sesDurum) sesYokla(true).then(() => { if (sesDurum) isCiz(); });
    if (!hedefKart.hidden) hedefCiz();
  };
  const simgeCiz = () => {
    const ikonlu = t.is === "ac" && t.d;
    if (ikonMu(t)) t.simge = IKON;
    simgeler.replaceChildren(desteSira([["", "Yok"], ...(ikonlu ? [[IKON, ikonResmi(t.d)]] : []), ...[...new Set([t.simge, ...SIMGELER])].filter((x) => x && x !== IKON && !(ikonlu && siteMi(t.d) && x === ISLER.ac.simge)).map((x) => [x, x])], t.simge, (x) => { t.simge = x; simgeCiz(); }));
    simgeler.firstChild.classList.add("simgeler");
    if (ikonlu) simgeler.firstChild.children[1].ariaLabel = siteMi(t.d) ? "Sitenin simgesi" : "Uygulamanın simgesi";
  };
  const renkCiz = () => {
    const d = desteSira([["", "Temanın rengi"], ["sec", "Renk seç"]], t.renk ? "sec" : "", async (x) => {
      const yeni = x ? await renkSec(t.renk || "#8b5cf6") : "";
      if (yeni !== null) { t.renk = yeni; renkCiz(); }
    });
    if (t.renk) { const kare = el("i", { className: "kip-renk" }); kare.style.background = t.renk; d.lastChild.prepend(kare); }
    renk.replaceChildren(d);
  };
  // sekmeler: iş seçilince Seçim'e geçilir; ad, simge ve renk hazır gelir, isteyen Görünüm'den değiştirir
  const bolumler = { is: el("div", { className: "deste-sekme" }, isler), secim: el("div", { className: "deste-sekme" }, hedefKart, boyutKart, gorunen), nerede, gorunum: el("div", { className: "deste-sekme" }, el("div", { className: "deste-ikili" }, ad, renk), simgeler) };
  const [sekmeler, sekmeAc] = formSekmeleri([["is", "İş"], ["secim", "Seçim"], ["nerede", "Hedef"], ["gorunum", "Görünüm"]], bolumler, (k) => k === "secim" && !secmeli() || k === "nerede" && !hedefli());
  ara.oninput = hedefCiz;
  for (const g of [ara, ad]) g.onkeydown = (o) => { if (o.key === "Enter") g.blur(); };      // klavye kapansın
  isCiz(); simgeCiz(); renkCiz();
  if (eski) sonrakiSekme(); else sekmeAc("is");

  const yaz = async (yeni) => {
    const nerede = yan ? "yan" : "tuslar";
    let l = [...deste[nerede]];
    l[i] = yan || alan(yeni) === 1 ? yeni : null;
    if (!l[i] && yeni) {                  // önce i'yi içine alan boş bir yer; yoksa yolundaki tuşlar kenara geçer
      const b = deste, [en, boy] = olcu(yeni), { s } = sayfasi(i, b);
      const adaylar = Array.from({ length: en * boy }, (_, k) => i - Math.floor(k / en) * s - k % en).filter((x) => yerler(x, [en, boy], b)?.includes(i));
      l = desteKoy(l, yeni, b, adaylar) || desteYerlestir(l, i, yeni, b);
      if (!l) { hata.textContent = `${en} × ${boy} yer gerekiyor: bu sayfada yeterince boş yer yok.`; return; }
    }
    const j = l.indexOf(yeni);
    if (!await desteKaydet({ ...deste, [nerede]: doldur(l) })) return;
    if (yeni && !deste[nerede][j]) { hata.textContent = "Bu tuş kaydedilemedi: seçimi değiştirip yeniden dene."; return; }
    formKapat();
  };
  const kaydet = () => {
    if (!t.d && t.d !== 0 && (ISLER[t.is].hedefler || KLAVYELI.includes(t.is))) { hata.textContent = "Önce tuşun ne yapacağını seç."; return sekmeAc(secmeli() ? "secim" : "is"); }
    if (sesliKay(t) && !t.hedef.length) { hata.textContent = "En az bir ses seç."; return sekmeAc("nerede"); }
    yaz({ ...t, ad: ad.value.trim() || hedefAd() });
  };
  formAc([tus("Vazgeç", false, formKapat), ...sekmeler, ...(eski ? [tus("Sil", false, () => yaz(null))] : []), tus("Kaydet", true, kaydet)], hata, bolumler);
}

// ---- ayarlar ----
const desteAnahtar = (ad, acik, tikla) => { const b = tus(ad, acik, tikla, acik ? "Açık" : "Kapalı"); b.setAttribute("aria-pressed", acik); return b; };
$("deste-ayar").onclick = () => {
  const no = desteSayfa(), eskiBoy = sayfalar(deste)[no], y = { ...SAAT, ...deste, boy: `${eskiBoy.s}x${eskiBoy.r}`, yan: !!deste.yan, gecis_dikey: !!deste.gecis_dikey, programlar: [...(deste.programlar || [])] };
  const baslik = (ad) => el("b", { textContent: ad }), ipucu = (yazi) => el("p", { className: "ipucu", textContent: yazi }), hata = el("p", { className: "hata", role: "alert" });
  const yaz = (k, d) => { y[k] = d; hata.textContent = ""; cizAyar(); };
  let acikOlan = null;                    // bilgisayarda açık programlar; null: henüz okunmadı
  const programlar = () => {
    const bagli = y.programlar[no] || [], l = [...new Set([...bagli, ...(acikOlan || [])])].sort();
    if (!l.length) return ipucu(!fareAcik ? IZIN_YOK : acikOlan ? "Bilgisayarda açık program yok. Önce programı aç." : "Okunuyor…");
    return desteIzgara(...l.map((ad) => desteAnahtar(ad.replace(/\.exe$/, ""), bagli.includes(ad), () => {
      const secili = bagli.includes(ad);
      yaz("programlar", Array.from({ length: Math.max(no + 1, y.programlar.length) }, (_, j) => {      // bir program tek sayfayı açar
        const kalan = (y.programlar[j] || []).filter((x) => x !== ad);
        return j === no && !secili ? [...kalan, ad] : kalan;
      }));
    })));
  };
  const satir = (ad, k, l) => el("div", { className: "deste-sekme" }, baslik(ad), desteSira(l, y[k], (d) => yaz(k, d)));
  const anahtar = (ad, k, acik = !!y[k]) => desteAnahtar(ad, acik, () => yaz(k, !acik));
  const bolumler = Object.fromEntries(["sayfa", "kullanim", "ekran", "saat"].map((k) => [k, el("div", { className: "deste-sekme" })]));
  const [sekmeler, sekmeAc] = formSekmeleri([["sayfa", "Bu sayfa"], ["kullanim", "Kullanım"], ["ekran", "Ekran"], ["saat", "Saat"]], bolumler,
    (k) => k === "ekran" && !EKRANLI || k === "saat" && !(EKRANLI && y.karart && y.karanlik_saat));
  const cizAyar = () => {
    const kaydi = $("deste-form").scrollTop;      // seçim yapınca liste başa atlamasın
    bolumler.sayfa.replaceChildren(
      baslik(`Tuş boyu (${no + 1}. sayfa)`), desteSira(["3x3", "4x2", "5x3", "6x3", "6x4"].map((b) => [b, b.replace("x", " × ")]), y.boy, (b) => yaz("boy", b)),
      baslik("Öndeyken bu sayfayı açan programlar"), programlar(),
      ipucu("Her sayfanın boyu ve programları ayrıdır: başka sayfa için önce o sayfaya geç."));
    bolumler.kullanim.replaceChildren(
      el("div", { className: "deste-ikili" }, satir("Sayfa geçişi", "gecis_dikey", [[false, "Yatay"], [true, "Dikey"]]), satir("Kaydırıcılar", "yan", [[false, "Izgarada"], [true, "Sağda sabit"]])),
      desteIzgara(anahtar("Sonsuz geçiş", "dongu", y.dongu !== false), anahtar("Kapatmadan önce sor", "onay", y.onay !== false)),
      desteIzgara(anahtar("Titreşim", "titre"), anahtar("Yatayda tuşlar açılsın", "yatay")),
      ipucu("Uyut ve kapat tuşları önce sorarken süreyi de seçtirir; zamanlayıcı kuruluyken aynı tuş iptal eder." + (y.yan ? "" : " Kaydırıcı eklemek için ızgarada boş bir yere dokun.")),
      ...(EKRANLI ? [] : [ipucu(KABUK && !KABUK.ios ? "Ekranın açık kalması için telefon uygulamasını güncelle." : "Ekranın açık kalması yalnızca Android uygulamasında çalışır.")]));
    bolumler.ekran.replaceChildren(
      baslik("Dokunulmayınca ekran kararsın"), desteSira([[0, "Hiç"], [1, "1 dk"], [5, "5 dk"], [15, "15 dk"]], y.karart, (d) => yaz("karart", d)),
      desteIzgara(...(y.karart ? [anahtar("Kararınca saat görünsün", "karanlik_saat")] : []), anahtar("Ekran açık kalsın", "acik")));
    bolumler.saat.replaceChildren(el("div", { className: "deste-ikili" },
      satir("Hareketi", "saat_kay", [["sabit", "Sabit"], ["yatay", "Sağa sola"], ["dikey", "Yukarı aşağı"]]),
      ...(y.saat_kay === "yatay" ? [] : [satir("Yatay yeri", "saat_x", [[0, "Sol"], [50, "Orta"], [100, "Sağ"]])]),
      ...(y.saat_kay === "dikey" ? [] : [satir("Dikey yeri", "saat_y", [[0, "Üst"], [50, "Orta"], [100, "Alt"]])]),
      satir("Boyu", "saat_boy", [[14, "Küçük"], [22, "Orta"], [36, "Büyük"]]),
      satir("Işığı", "saat_isik", [[30, "Sönük"], [54, "Orta"], [85, "Parlak"]]),
      ipucu(y.saat_kay === "sabit" ? "AMOLED ekranda saatlerce aynı yerde duran saat iz bırakabilir; sönük ışık bunu azaltır." : "Saat bir kenardan öteki kenara yavaşça gider, sonra döner.")));
    sekmeAc(sekmeler.find((b) => b.getAttribute("aria-pressed") === "true")?.dataset.k || "sayfa");
    $("deste-form").scrollTop = kaydi;
  };
  cizAyar();
  if (fareAcik) eylem("tel_programlar").then((l) => { acikOlan = l || []; cizAyar(); });
  const kaydet = async () => {
    const boylar = Array.from({ length: Math.max(no + 1, deste.boylar?.length || 0) }, (_, j) => j === no ? y.boy : deste.boylar?.[j] || deste.boy);
    const yeni = { ...y, boy: deste.boy, boylar };
    let l = desteDiz(deste.tuslar, deste, yeni, no), yan = deste.yan || null;
    if (l && y.yan && !yan) {               // ızgaradaki ilk iki kaydırıcı şeride geçer
      yan = l.filter(kayMi).slice(0, 2);
      l = l.map((t) => yan.includes(t) ? null : t);
      if (!yan.length) yan = [yeniKay("parlaklik"), yeniKay("ses")];
    } else if (!y.yan && yan) {
      for (const t of yan) if (t && l) l = desteKoy(l, t, yeni);
      yan = null;
    }
    if (!l) { hata.textContent = "Bütün tuşlar bu düzene sığmıyor."; return; }
    if (await desteKaydet({ ...yeni, tuslar: l, yan })) formKapat();
  };
  formAc([tus("Vazgeç", false, formKapat), ...sekmeler, tus("Kaydet", true, kaydet)], hata, bolumler);
};
// ---- alt satırdaki geçişler: ek ekran ve kamera (telefon.js'teki kartların yaptığı) ----
$("deste-ek-ekran").onclick = () => $("ek-ekran-ac").onclick();
$("deste-kamera").onclick = async () => {
  if ($("deste-kamera").classList.contains("secili")) return KABUK.kamera("");
  let yon = localStorage.getItem("kamera-yon") || "on";
  const govde = el("div"), cizYon = () => govde.replaceChildren(desteSira([["on", "Ön kamera"], ["arka", "Arka kamera"]], yon, (d) => { yon = d; cizYon(); }));
  cizYon();
  if (!await pencere("Bu telefon bilgisayarın kamerası olsun", "Başlat", govde)) return;
  localStorage.setItem("kamera-yon", yon);
  KABUK.kamera(yon);
};
// ---- sayfalar: temizleme ve şemalar (adla saklanan düzen; bilgisayarda durur) ----
$("deste-sayfa-is").onclick = async () => {
  let semalar = await eylem("deste_semalar"), tum = false, sil = false;
  if (!semalar) return;
  const no = desteSayfa(), p = sayfalar(deste)[no], buSayfa = { ...deste, boy: `${p.s}x${p.r}`, boylar: [], yan: null, tuslar: deste.tuslar.slice(p.bas, p.bas + p.n) };
  const dolu = () => (tum ? deste : buSayfa).tuslar.some(Boolean), neresi = () => tum ? "Bütün sayfalar" : `${no + 1}. sayfa`;
  const ad = el("input", { type: "text", maxLength: 40, ariaLabel: "Yeni şemanın adı", autocomplete: "off" }), govde = el("div", { className: "deste-ayarlar" });
  ad.onkeydown = (o) => { if (o.key === "Enter" && !o.repeat) { o.preventDefault(); $("pencere-evet").click(); } };
  let is = null;                          // seçilen iş, pencere kapanınca yapılır
  const sec = (f) => { is = f; $("pencere").close(""); };
  const bizim = () => semalar.filter((x) => x.tum === tum);
  const temizle = async () => {
    if (!await pencere(tum ? "Bütün sayfalardaki tuşlar silinsin mi?" + (deste.yan ? " Sağdaki sabit kaydırıcılar kalır." : "") : `${no + 1}. sayfadaki tuşlar silinsin mi?`, "Temizle")) return;
    desteKaydet(tum ? { ...deste, tuslar: [] } : desteSayfaKoy(deste, no, { ...buSayfa, tuslar: [] }));
  };
  const yukle = async (x) => {
    if (dolu() && !await pencere(`${neresi()} silinip yerine "${x.ad}" gelsin mi?`, "Yükle")) return;
    const yeni = tum ? { ...deste, boy: x.boy, boylar: x.boylar, yan: x.yan, tuslar: x.tuslar } : desteSayfaKoy(deste, no, x);
    if (yeni) desteKaydet(yeni); else uyar(new Error("Sığmıyor: sonraki sayfalarda yer kalmıyor"));
  };
  const cizGovde = () => {
    const l = bizim();
    let n = l.length + 1;
    while (l.some((x) => x.ad === `Şema ${n}`)) n++;
    ad.placeholder = `Şema ${n}`;
    const temiz = tus("Tuşları temizle", false, () => sec(temizle));
    temiz.disabled = !dolu();
    govde.replaceChildren(
      desteSira([[false, `Bu sayfa (${no + 1}.)`], [true, "Tüm sayfalar"]], tum, (x) => { tum = x; sil = false; cizGovde(); }), temiz,
      el("b", { textContent: tum ? "Tüm sayfalar şemaları" : "Sayfa şemaları" }),
      ...(l.length ? [desteIzgara(...l.map((x) => tus((sil ? "✕  " : "") + x.ad, false, async () => {
        if (!sil) return sec(() => yukle(x));
        semalar = await eylem("deste_sema_sil", x.ad, x.tum) || semalar;
        sil = bizim().length > 0; cizGovde();
      }))), desteAnahtar("Şema sil", sil, () => { sil = !sil; cizGovde(); })] : [el("p", { className: "ipucu", textContent: "Henüz yok. Aşağıdan şu anki tuşları kaydedersen burada görünür, dokununca yüklenir." })]),
      el("b", { textContent: `Şu anki tuşları kaydet (${neresi().toLocaleLowerCase("tr")})` }), ad);
  };
  cizGovde();
  if (!await pencere("Sayfalar ve şemalar", "Şemayı kaydet", govde)) return is?.();
  const yeniAd = ad.value.trim() || ad.placeholder;
  if (bizim().some((x) => x.ad === yeniAd) && !await pencere(`"${yeniAd}" şemasının üstüne yazılsın mı?`, "Üstüne yaz")) return;
  if (await eylem("deste_sema_kaydet", yeniAd, tum, tum ? deste : buSayfa)) $("deste-sayfa-is").onclick();      // listede görünsün
};
$("deste-yatay").onclick = () => { if (deste) desteKaydet({ ...deste, yatay: !deste.yatay }); };

// ---- açılış: telefon yatayken ----
const DOKUNMATIK = matchMedia("(pointer: coarse)"), YATAY = matchMedia("(orientation: landscape)");
// görünür alana bakılmaz: dikeyde telefonun klavyesi açılınca o da "yatay" olur
const yatayMi = () => screen.orientation ? screen.orientation.type.startsWith("landscape") : YATAY.matches;
function desteYon() {
  const bagli = $("kod-ekran").hidden && !!anahtar;
  desteAcik = !!deste && deste.yatay && bagli && !ekEkranAcik && DOKUNMATIK.matches && yatayMi();
  $("deste").hidden = !desteAcik;
  document.body.classList.toggle("deste-acik", desteAcik);
  if (bagli) $("ana").hidden = $("alt-menu").hidden = desteAcik;
  $("deste-bolum").hidden = !deste || !DOKUNMATIK.matches;
  if (deste) {
    $("deste-yatay").classList.toggle("secili", deste.yatay); $("deste-yatay").setAttribute("aria-pressed", deste.yatay);
    $("deste-yatay-durum").textContent = deste.yatay ? "Açık" : "Kapalı";
  }
  uyandir();
  desteCiz();
  if (desteAcik) sesYokla();
}
screen.orientation?.addEventListener("change", desteYon);
YATAY.addEventListener("change", desteYon);

let desteOkunuyor = false;
async function desteOku() {
  if (deste || desteOkunuyor || !anahtar) return desteYon();
  desteOkunuyor = true;
  try { deste = await py("deste"); desteImza = deste.imza; } catch (e) { /* sonraki yoklamada yeniden denenir */ } finally { desteOkunuyor = false; }
  desteYon();
}
// başka telefonda ya da bilgisayarda değişen düzen: yarım iş bitince ve kararmış ekran uyanınca gelir
const desteYarim = () => desteDuzen || surukle || !$("deste-form").hidden || $("pencere").open || desteKaranlik();
async function desteYenile() {
  const no = kayitNo, d = await py("deste").catch(() => null);
  if (!d || no !== kayitNo || desteYarim()) return;
  deste = d; desteImza = d.imza;
  desteYon();
}
function desteYokla(imza) {
  if (!deste) return desteOku();
  if (imza && imza !== desteImza && !desteYarim()) desteYenile();
  desteCiz();
}
// yalnızca görünen sayfada onu kullanan tuş varken okunanlar
Object.assign(PARCALAR, {
  calan: { gerek: () => !$("medya").hidden && desteGorunen("muzik"), yaz: calanGeldi, iste: calanOku },
  tel_tuslar: { gerek: () => !!fareAcik && desteGorunur((t) => t.is === "makro"), yaz: (k) => { klavye = k; }, iste: klavyeOku },
  tel_anahtarlar: { gerek: () => !!fareAcik && desteGorunur((t) => t.is === "anahtar"), yaz: (a) => { anahtarlar = a; }, iste: anahtarOku },
});
// beklemeden okur (açılışta, sayfa değişince)
function desteVeri() {
  for (const ad of ["calan", "tel_tuslar", "tel_anahtarlar"]) if (PARCALAR[ad].gerek()) PARCALAR[ad].iste().then(desteCiz);
}
function desteTazele() {
  desteVeri(); sesYokla();
  if (desteFanli()) fanYokla();
}
function desteKaranlik() { return !$("deste-karanlik").hidden; }
// şu an ekrandaki sayfada (sağdaki sabit şerit her sayfadadır) f'ye uyan tuş var mı
const desteGorunur = (f) => desteAcik && $("deste-form").hidden && !desteKaranlik()
  && (deste.tuslar.some((t, i) => t && f(t) && sayfasi(i, deste).no === desteSayfa()) || !!deste.yan?.some((t) => t && f(t)));
const desteGorunen = (...d) => desteGorunur((t) => t.is === "widget" && d.includes(t.d));
function desteFanli() { return desteGorunen("isi", "fanlar", "yuk"); }
function desteSesli() { return desteGorunen("ses", "cikislar", "girisler", "birlikte") || desteGorunur((t) => ["sessiz", "cikis", "giris"].includes(t.is) || sesliKay(t)); }

// ---- kararma: ekran açık kalırken bir süre dokunulmazsa ----
let karartSayac = 0, kabukHali = "";
function kabukEkran(kisik) {
  // formda da tam ekran: geri tuşları çıkıp düzeni kaydırmasın (klavyenin yerini uygulama açar, 2.18)
  const hal = [desteAcik, desteAcik && deste.acik, desteAcik && kisik];
  if (!EKRANLI || kabukHali === String(hal)) return;
  kabukHali = String(hal);
  KABUK.ekran(...hal);
}
function uyandir() {
  clearTimeout(karartSayac);
  kabukEkran(false);
  if (!desteAcik) $("deste-karanlik").hidden = true;
  if (desteAcik && EKRANLI && deste.acik && deste.karart) karartSayac = setTimeout(karart, deste.karart * 60000);
}
// kararan ekranda loş saat; kayarsa AMOLED ekranda iz bırakmaz
const SAAT = { saat_kay: "yatay", saat_x: 50, saat_y: 50, saat_boy: 22, saat_isik: 54 };      // eski kayıtta olmayan ayarlar (deste.py `SAAT`)
const SAAT_TUR = 180000;                  // bir kenardan ötekine (ms)
// saatin yeri, % [x, y]: 0 bir kenara, 100 öteki kenara dayalı
function saatYeri(d, an) {
  const g = an / SAAT_TUR % 2, yol = 100 * (g > 1 ? 2 - g : g);
  return [d.saat_kay === "yatay" ? yol : d.saat_x, d.saat_kay === "dikey" ? yol : d.saat_y];
}
function karanlikSaat() {
  if (!desteKaranlik()) return;
  const t = $("deste-karanlik").firstChild, d = { ...SAAT, ...deste }, [x, y] = saatYeri(d, Date.now());
  t.textContent = d.karanlik_saat ? saatYazi() : "";
  Object.assign(t.style, { left: x + "%", top: y + "%", transform: `translate(${-x}%, ${-y}%)`, fontSize: d.saat_boy + "vh", color: `hsl(0 0% ${d.saat_isik}%)` });
}
setInterval(karanlikSaat, 1000);
function karart() {
  if ($("pencere").open || desteDuzen || !$("deste-form").hidden) return uyandir();
  $("deste-karanlik").hidden = false;
  karanlikSaat();
  kabukEkran(true);
}
document.addEventListener("pointerdown", () => { if (desteAcik) uyandir(); }, true);
// arkadayken sayaç durur, dönünce ekran aydınlık gelir
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return clearTimeout(karartSayac);
  $("deste-karanlik").hidden = true;
  uyandir();
});
// katman biraz geç kalkar: karanlıktaki dokunuşun tıklaması alttaki tuşa düşmesin
$("deste-karanlik").onpointerup = $("deste-karanlik").onpointercancel = () => setTimeout(() => {
  $("deste-karanlik").hidden = true;
  yokla(); if (deste) desteTazele();      // karanlıkta seyrek okunuyordu
}, 350);
