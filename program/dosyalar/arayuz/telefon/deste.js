// Telefon yan çevrilince açılan tuş ızgarası (düzeni bilgisayarda: studio/deste.py). telefon.js'ten sonra yüklenir, onun işlevlerini kullanır.
"use strict";
let deste = null, desteAcik = false;      // deste: {yatay, gecis_dikey, boy, boylar, yan, acik, karart, titre, tuslar}; desteAcik: ızgara ekranda
let desteDuzen = false;                   // düzenleniyor: dokununca form açılır, sürükleyince yer değişir
const DESTE_EN_COK = 120;                 // deste.py EN_COK
const EKRANLI = KABUK && !KABUK.ios && KABUK.surum() >= 9;      // uygulama ekranı açık tutabiliyor mu (2.6)
const IZIN_YOK = "Bilgisayarda izin ver: Telefon > Telefondan kontrol";
const SIMGELER = [..."💡🌙☀🔥❄🌈✨🎨🎮🕹🎬📺🎵🎧🎤🔊🔉🔇⏮⏯⏭⏹💻🖥⌨🖱🌐📁📷💬📞✉🔒💤⏻⚙⭐❤🏠☕🔵📶✈🔕"];

// bilgisayardaki tuşlar ve makrolar: {tuslar: [[kod, ad]] (ilk dördü Ctrl, Shift, Alt, Windows), makrolar: [ad] | null (özellik kapalı), calisan: [ad]}
let klavye = null;
async function klavyeOku() {
  if (!fareAcik) return;
  try { klavye = await py("tel_tuslar"); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
const kisayolAd = (d) => d && klavye ? d.split("+").map((k) => klavye.tuslar.find((t) => t[0] === k)?.[1] || k).join(" + ") : "";
const KLAVYELI = ["ac", "tus", "makro", "anahtar"];      // bilgisayarda fare ve klavye izni isteyenler
const MAKRO_KAPALI = "Tuş atamaları bilgisayarda kapatılmış: Sistem > Özellikler";

// Windows'un anahtarları (studio/anahtarlar.py): {ad: açık mı | null (bu bilgisayarda yok)}
let anahtarlar = null;
const ANAHTARLAR = { bluetooth: ["Bluetooth", "🔵"], rahatsiz: ["Rahatsız etme", "🔕"], ucak: ["Uçak modu", "✈"], wifi: ["Wi-Fi", "📶"] };
async function anahtarOku() {
  if (!fareAcik) return;
  try { anahtarlar = await py("tel_anahtarlar"); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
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

// kaydırıcının ayarladığı değer: {ad, simge, oku() -> {v, kisik, yazi} (yoksa null), yolla(v, bitti), bas(): simgeye dokununca, yok: neden çalışmaz}
const SES_KAPALI = "Ses çıkışı bilgisayarda kapatılmış: Sistem > Özellikler";
const KAYANLAR = {
  parlaklik: { ad: "Parlaklık", simge: "☀", oku: () => ({ v: isik.parlaklik ?? 0, kisik: !gucAcik, yazi: gucAcik ? "" : "Kapalı" }), bas: () => $("guc-dugme").onclick(),
    yolla: async (v, bitti) => { isik.parlaklik = v; await eylem("kaydirici", "parlaklik", v, bitti); if (bitti && !gucAcik) await $("guc-dugme").onclick(); } },
  hiz: { ad: "Efekt hızı", simge: "⚡", oku: () => ({ v: isik.hiz ?? 1 }), yolla: (v, bitti) => { isik.hiz = v; return eylem("kaydirici", "hiz", v, bitti); } },
  // bütün fanlar; sürerken değil bırakınca bir kez gider
  fan: { ad: "Fan hızı", simge: "🌀", yok: "Bu bilgisayarda ayarlanabilen fan bulunamadı.",
    oku: () => { const l = fanKontrol(); return fanGorunur ? { v: l[0].cfg?.pct ?? 60, yazi: l.every((f) => f.cfg?.mode === FAN_SABIT) ? "" : "Otomatik" } : null; },
    yolla: async (v, bitti) => {
      if (!bitti) return;
      for (const f of fanKontrol()) f.cfg = { ...f.cfg, mode: FAN_SABIT, pct: v };
      await fanHepsine({ mode: FAN_SABIT, pct: v });
    } },
};
function kayan(d) {
  if (!d.startsWith("ses:")) return KAYANLAR[d];
  const k = d.slice(4), bul = () => k === "ana" ? sesDurum?.ana : sesDurum?.uygulamalar.find((u) => u.k === k);
  return { ad: k === "ana" ? "Bilgisayar sesi" : bul()?.ad || "Ses", simge: k === "ana" ? "🔊" : "🎵", yok: "Bu uygulama şu an ses çıkarmıyor.",
    oku: () => { const s = bul(); return s ? { v: s.duzey, kisik: s.sessiz, yazi: s.sessiz ? "Sessiz" : "" } : null; },
    yolla: (v) => { const s = bul(); if (s) { s.duzey = v; s.sessiz = false; } return eylem("ses_ayar", k, v, false); },
    bas: async () => { const s = bul(); if (s && await eylem("ses_ayar", k, null, !s.sessiz) !== null) s.sessiz = !s.sessiz; } };
}
// widget: {ad, en: en az kaç sütun, ilk: ilk boyutu, ses: ses izni ister ve ev dışında çalışmaz, kur(t) -> {ic: [düğüm], yenile()}}
let calan;                                // çalan parça {ad, sanatci, caliyor, kapak: veri adresi ya da "", kapak_no, sure, konum: sn, an: konumun okunduğu an}; null: yok, undefined: henüz okunmadı
async function calanOku() {
  if ($("medya").hidden) return;
  const eski = calan;
  try {
    const y = await py("calan", eski?.kapak_no || "");
    if (y?.kapak === null) y.kapak = eski.kapak;      // aynı resim yeniden gelmez
    calan = y && { ...y, an: performance.now() };
  } catch (e) { /* sonraki yoklamada yeniden denenir */ }
  sozOku();
}
const calanYer = () => calan.konum + (calan.caliyor ? (performance.now() - calan.an) / 1000 : 0);
// çalan parçanın sözleri {k: parça, satirlar: [[sn | null, yazı]] | null, hata, tekrar: yeniden deneme anı}; yalnızca sözlü widget varken okunur
let soz = null;
async function sozOku() {
  if (!calan?.ad || !deste.tuslar.some((t) => t?.is === "widget" && t.soz)) return;
  const k = JSON.stringify([calan.ad, calan.sanatci, calan.sure]);
  if (soz?.k === k && performance.now() < soz.tekrar) return;
  const s = soz = { k, satirlar: null, hata: false, tekrar: Infinity };
  try { s.satirlar = await py("sozler", calan.ad, calan.sanatci, calan.sure); } catch (e) { s.hata = true; s.tekrar = performance.now() + 30000; }
}
// söylenen satır ortada durur; zamanı bilinmeyen sözler şarkının süresine yayılıp akar. Parmakla kaydırınca bir süre kendi kaymaz
function wSozler() {
  const d = el("div", { className: "w-soz" });
  let son = "", simdiki = -1, elle = -1e9;
  for (const o of ["pointerdown", "touchmove"]) d.addEventListener(o, () => { elle = performance.now(); }, { passive: true });
  d.yenile = () => {
    const l = calan && soz?.satirlar, bos = !calan ? "" : soz?.hata ? "Sözlere ulaşılamadı." : l ? "Bu şarkının sözleri bulunamadı." : "Sözler aranıyor…";
    const k = l?.length ? soz.k : bos;
    if (k !== son) {
      son = k; simdiki = -1; d.scrollTop = 0;
      d.replaceChildren(...(l?.length ? l.map(([sn, yazi]) => el("p", { textContent: yazi || (sn === null ? "" : "♪") })) : [el("p", { className: "bos", textContent: bos })]));
    }
    if (!l?.length || !calan.sure) return;
    const yer = calanYer(), birak = performance.now() - elle < 4000;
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
function wDugme(t, simge, ad, yap, tekrar) {
  const b = el("button", { className: "dugme", textContent: simge, ariaLabel: ad });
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
function wYay(n, w, h) {
  let iyi = [1, 0];
  for (let c = 1; c <= n; c++) {
    const r = Math.ceil(n / c), f = Math.min(((h - (r - 1) * 6) / r - 4) / 1.65, (w - (c - 1) * 6) / c / 3, 72);
    if (f > iyi[1]) iyi = [c, Math.floor(f)];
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
const WIDGETLAR = {
  muzik: { ad: "Müzik", en: 2, ilk: [2, 2], ses: true, kur: (t) => {
    const ad = el("b", { className: "w-ad" }), kim = el("span", { className: "w-alt" }), kapak = el("img", { alt: "", hidden: true }), sozler = t.soz ? wSozler() : null;
    const komut = (d) => async () => { const y = await eylem("medya", d); if (y !== null) setTimeout(() => calanOku().then(desteCiz), 400); return y; };      // uygulama parçayı biraz geç bildirir
    const oynat = wDugme(t, "⏯", "Oynat", async () => { const y = await komut("oynat")(); if (y !== null && calan) calan = { ...calan, konum: calanYer(), an: performance.now(), caliyor: !calan.caliyor }; return y; });
    return { ic: [el("div", { className: "w-parca" }, kapak, el("div", { className: "w-yazi" }, ad, kim, ...(sozler ? [sozler] : []))), el("div", { className: "w-dugmeler" }, wDugme(t, "⏮", "Önceki", komut("onceki")), oynat, wDugme(t, "⏭", "Sonraki", komut("sonraki")))],
      yenile: () => {
        ad.textContent = calan ? calan.ad || "Adsız parça" : calan === null ? "Çalan bir şey yok" : t.ad;
        kim.textContent = calan?.sanatci || "";
        kapak.hidden = t.kapak === false || !calan?.kapak;
        sozler?.yenile();
        if (!kapak.hidden && kapak.src !== calan.kapak) kapak.src = calan.kapak;
        oynat.textContent = calan?.caliyor ? "⏸\uFE0E" : "▶"; oynat.ariaLabel = calan?.caliyor ? "Duraklat" : "Oynat";
      } };
  } },
  isi: { ad: "Sıcaklık", en: 1, ilk: [2, 2], kur: (t) => {
    const [liste, yaz] = wListe(), sira = ["CPU", "Ekran kartı", "Anakart"], yer = (k) => sira.indexOf(k.ad) + 1 || 9;
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), liste], yenile: () => yaz((fan?.kaynaklar || []).filter((k) => k.derece != null)
      .sort((a, b) => yer(a) - yer(b)).map((k) => [k.ad === "CPU" ? "İşlemci" : k.ad.replace("💾 ", ""), Math.round(k.derece) + "°", sira.includes(k.ad) && k.derece >= fan.panik]), fanBos("Sıcaklık okunamadı.")) };
  } },
  fanlar: { ad: "Fanlar", en: 1, ilk: [2, 1], kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad + " (RPM)" }), liste], yenile: () => yaz((fan?.fanlar || []).filter((f) => parseInt(f.rpm) > 0).map((f) => [f.baslik, f.rpm.split(" ")[0]]), fanBos("Dönen fan yok.")) };      // boş fan girişleri 0 yazar
  } },
  yuk: { ad: "Sistem yükü", en: 1, ilk: [2, 1], kur: (t) => {
    const [liste, yaz] = wListe();
    return { ic: [el("span", { className: "w-baslik", textContent: t.ad }), liste], yenile: () => yaz(Object.entries(fan?.yuk || {}).sort().map(([k, v]) => [k === "CPU" ? "İşlemci" : k, "%" + v]), fanBos("Yük okunamadı.")) };
  } },
  saat: { ad: "Saat", en: 1, ilk: [2, 1], kur: () => {
    const saat = el("b"), tarih = el("span");
    return { ic: [saat, tarih], yenile: () => { saat.textContent = saatYazi(); tarih.textContent = new Date().toLocaleDateString("tr", { day: "numeric", month: "long", weekday: "long" }); } };
  } },
  ses: { ad: "Ses", en: 2, ilk: [2, 1], ses: true, kur: (t) => {
    const duzey = el("b"), cikis = el("span", { className: "w-alt" }), cubuk = el("i", { className: "w-cubuk" }), ana = () => sesDurum?.ana;
    const adim = (d, fark) => async () => { const y = await eylem("medya", d); if (y !== null && ana()) { ana().duzey = Math.max(0, Math.min(100, ana().duzey + fark)); sesYokla(); } return y; };
    const sustur = wDugme(t, "🔇", "Sessiz", async () => { const y = await eylem("ses_ayar", "ana", null, !ana()?.sessiz); if (y !== null && ana()) ana().sessiz = !ana().sessiz; return y; });
    return { ic: [el("div", { className: "w-ust" }, el("span", { className: "w-baslik", textContent: t.ad }), duzey), cubuk, cikis, el("div", { className: "w-dugmeler" }, wDugme(t, "−", "Ses kıs", adim("ses_kis", -2), true), wDugme(t, "+", "Ses aç", adim("ses_ac", 2), true), sustur)],
      yenile: () => {
        const a = ana();
        duzey.textContent = !a ? "–" : a.sessiz ? "Sessiz" : "%" + a.duzey;
        cubuk.style.setProperty("--d", (a && !a.sessiz ? a.duzey : 0) + "%");
        cikis.textContent = sesDurum?.cihazlar.find((c) => c.secili)?.ad || "";
        sustur.classList.toggle("secili", !!a?.sessiz); sustur.setAttribute("aria-pressed", !!a?.sessiz);
      } };
  } },
};
const kayMi = (t) => t?.is === "kaydirici", sesliKay = (t) => kayMi(t) && t.d.startsWith("ses:");
const yeniKay = (d) => ({ is: "kaydirici", d, ad: kayan(d).ad, simge: kayan(d).simge, renk: "" });

// iş -> {ad, simge, hedefler() -> [{d, ad}] (bilinmiyorsa null), acikMi(d): tuş yansın mı, yap(tuş),
// simdi(): şu anki seçim (yanan tuşa yeniden basınca öncekine dönülür), tekrar(d): basılı tutunca yinelensin mi}
const ISLER = {
  guc: { ad: "Işıkları aç / kapat", simge: "💡", acikMi: () => gucAcik, yap: () => $("guc-dugme").onclick() },
  efekt: { ad: "Işık efekti", simge: "🌈", hedefler: () => isik.bolumler?.flatMap((b) => b.modlar.map((m) => ({ d: m.k, ad: m.ad }))),
    acikMi: (d) => d === (isik.hedef ?? isik.mod), simdi: () => isik.hedef, yap: async (t) => { isik = (await eylem("mod_uygula", t.d)) || isik; ciz(); } },
  sema: { ad: "Işık şeması", simge: "🎨", hedefler: () => isik.semalar?.map((s) => ({ d: s.ad, ad: s.ad })), acikMi: (d) => d === isik.sema_acik,
    yap: async (t) => { isik = (await eylem("sema_degistir", t.d)) || isik; ciz(); } },
  parlaklik: { ad: "Parlaklık", simge: "☀", hedefler: () => [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((d) => ({ d, ad: "%" + d })),
    acikMi: (d) => gucAcik && d === isik.parlaklik, simdi: () => isik.parlaklik,
    yap: async (t) => { if (await eylem("kaydirici", "parlaklik", t.d, true) !== null) isik.parlaklik = t.d; ciz(); } },
  kip: { ad: "Mod", simge: "🎮", hedefler: () => kipler?.liste.map((k) => ({ d: k.id, ad: k.ad })), acikMi: (d) => d === kipler?.acik,
    yap: (t) => kipAc(kipler.liste.find((k) => k.id === t.d)) },
  medya: { ad: "Medya", simge: "⏯", hedefler: () => [["oynat", "Oynat / Duraklat"], ["onceki", "Önceki"], ["sonraki", "Sonraki"], ["ses_ac", "Ses aç"], ["ses_kis", "Ses kıs"]].map(([d, ad]) => ({ d, ad })),
    tekrar: (d) => d === "ses_ac" || d === "ses_kis", yap: (t) => eylem("medya", t.d) },
  sessiz: { ad: "Sessiz", simge: "🔇", acikMi: () => !!sesDurum?.ana?.sessiz, yap: async () => { await eylem("ses_ayar", "ana", null, !sesDurum?.ana?.sessiz); sesYokla(); } },
  cikis: { ad: "Ses çıkışı", simge: "🎧", hedefler: () => sesDurum?.cihazlar.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.cihazlar.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.cihazlar.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_cihaz", t.d)) },
  ac: { ad: "Uygulama ya da site", simge: "🌐", yap: async (t) => {
    if (await eylem("ekranda_ac", t.d, t.ekran < ekranlar.length ? t.ekran : 0, true) === false) uyar(new Error(`${t.ad} hâlâ açılıyor; penceresi gelince ekranına geçer.`));
  } },
  tus: { ad: "Klavye kısayolu", simge: "⌨", yap: (t) => eylem("tel_kisayol", t.d),
    tekrar: (d) => !d.includes("+") && !["sc:1D", "sc:2A", "sc:38", "sc:E05B"].includes(d) },      // Alt + F4 gibi birleşimler ve tek başına Ctrl, Shift, Alt, Windows yinelenmez
  makro: { ad: "Makro", simge: "🔁", hedefler: () => klavye?.makrolar?.map((d) => ({ d, ad: d })), acikMi: (d) => !!klavye?.calisan.includes(d),
    yap: async (t) => { await eylem("tel_makro", t.d); await klavyeOku(); } },
  bilgisayar: { ad: "Bilgisayar", simge: "💤", hedefler: () => [{ d: "uyut", ad: "Uyut" }, { d: "kapat", ad: "Kapat" }], yap: (t) => bilgisayar(t.d, t.d === "kapat" || UZAK) },
  anahtar: { ad: "Wi-Fi, Bluetooth…", simge: "📶", hedefler: () => Object.entries(ANAHTARLAR).map(([d, [ad]]) => ({ d, ad })), acikMi: (d) => !!anahtarlar?.[d], yap: (t) => anahtarBas(t.d) },
  kaydirici: { ad: "Kaydırıcı", simge: "🎚", hedefler: () => ["parlaklik", "hiz", ...(sesDurum && !$("medya").hidden ? [...(sesDurum.ana ? ["ses:ana"] : []), ...sesDurum.uygulamalar.map((u) => "ses:" + u.k)] : []),
    ...(fanGorunur ? ["fan"] : [])].map((d) => ({ d, ad: kayan(d).ad })) },
  widget: { ad: "Widget", simge: "📊", hedefler: () => Object.entries(WIDGETLAR).map(([d, w]) => ({ d, ad: w.ad })) },
};

// tuş şu an neden çalışmaz ("": çalışır)
function desteEngel(t) {
  const is = ISLER[t.is], hedefler = is.hedefler?.();
  const sesW = t.is === "widget" && WIDGETLAR[t.d].ses;
  if (!isik.bolumler) return "";                       // bilgisayarın durumu henüz okunmadı
  if (KLAVYELI.includes(t.is) && !fareAcik || t.is === "bilgisayar" && $("pc-bolum").hidden) return IZIN_YOK;
  if ((sesW || ["medya", "sessiz", "cikis"].includes(t.is)) && $("medya").hidden) return SES_KAPALI;
  if (kayMi(t)) {
    if (sesliKay(t) ? $("medya").hidden : false) return SES_KAPALI;
    return kayan(t.d).oku() || (sesliKay(t) ? !sesDurum : !fan) ? "" : kayan(t.d).yok;      // henüz okunmadıysa soluk değil
  }
  if (t.is === "kip" && !kipler) return "Modlar bilgisayarda kapatılmış: Sistem > Özellikler";
  if (t.is === "anahtar" && anahtarlar && anahtarlar[t.d] === null) return "Bu bilgisayarda yok";
  if (t.is === "makro" && klavye && !klavye.makrolar) return MAKRO_KAPALI;
  return hedefler && !hedefler.some((h) => h.d === t.d) ? "Artık yok" : "";
}

// yanan tuşa yeniden basınca dönülecek seçim: tuş (efektte seçili cihazlarla) -> basılmadan önceki
const oncekiler = JSON.parse(localStorage.getItem("deste-onceki")) || {};
function desteGeri(t) {
  const { simdi, acikMi, hedefler } = ISLER[t.is];
  if (!simdi) return t;
  const k = JSON.stringify([t.is, t.d, ...(t.is === "efekt" ? isik.secili : [])]);
  if (!acikMi(t.d)) {
    oncekiler[k] = simdi();
    localStorage.setItem("deste-onceki", JSON.stringify(oncekiler));
    return t;
  }
  const d = oncekiler[k];
  return d == null || d === t.d || t.is !== "parlaklik" && !hedefler().some((h) => h.d === d) ? null : { ...t, d };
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
  for (let no = 0, bas = 0; bas < DESTE_EN_COK; no++) {
    const [s, r] = (d.boylar?.[no] || d.boy).split("x").map(Number);
    y.push({ no, bas, s, r, n: s * r });
    bas += s * r;
  }
  return y;
}
const sayfasi = (i, d) => sayfalar(d).find((p) => i < p.bas + p.n);
// ---- düzen: kaydırıcı ve widget birden çok yer kaplar; listede sol üstteki yerdedir, kapladığı öteki yerler null ----
const olcu = (t) => t?.is === "kaydirici" ? [1, 2] : t?.is === "widget" ? [t.en, t.boy] : [1, 1];
const alan = (t) => { const [en, boy] = olcu(t); return en * boy; };
const doldur = (l) => Array.from(l, (t) => t ?? null);
const sayfaYerleri = ({ bas, n }) => Array.from({ length: n }, (_, k) => bas + k);
// sol üstü i'de olan en x boy karenin kapladığı yerler; sayfadan taşarsa null
function yerler(i, [en, boy], d) {
  const { bas, s, r } = sayfasi(i, d) || {};
  if (!(i >= 0) || !s || (i - bas) % s + en > s || Math.floor((i - bas) / s) + boy > r || i + (boy - 1) * s + en > DESTE_EN_COK) return null;
  return Array.from({ length: en * boy }, (_, k) => i + k % en + Math.floor(k / en) * s);
}
// yer -> orayı kaplayan tuşun sırası (boşsa undefined)
function sahipler(l, b) {
  const y = [];
  l.forEach((t, i) => { if (t) for (const k of yerler(i, olcu(t), b) || [i]) y[k] = i; });
  return y;
}
// adaylardan ilk boş yere koyar; yer yoksa null
function desteKoy(l, t, b, adaylar = Array.from({ length: DESTE_EN_COK }, (_, i) => i)) {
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
    if (t.is === "widget") t = { ...t, en: Math.min(t.en, p.s), boy: Math.min(t.boy, p.r) };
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
// i'deki tuşu j'ye taşır, yerler takas edilir; küçük tuş büyüğün üstüne bırakılınca büyük olan onun yerine geçer
function desteTasi(l, i, j, b) {
  const hedef = sahipler(l, b)[j];
  if (alan(l[hedef]) > alan(l[i])) [i, j] = [hedef, i];
  const y = [...l];
  y[i] = null;
  return desteYerlestir(y, j, l[i], b, yerler(i, olcu(l[i]), b) || []);
}
// sayfalar yan yana ya da (ayar gecis_dikey) alt alta; yön kabın sınıfından okunur
const desteDikey = () => $("deste-sayfalar").classList.contains("dikey");
const desteSayfa = () => { const k = $("deste-sayfalar"); return Math.round(desteDikey() ? k.scrollTop / (k.clientHeight || 1) : k.scrollLeft / (k.clientWidth || 1)); };
function desteCiz() {
  if (!desteAcik || surukle) return;
  degistiyse("deste", [deste.boy, deste.boylar, deste.gecis_dikey, deste.tuslar, deste.yan, desteDuzen, fareAcik], () => {
    const kap = $("deste-sayfalar"), acikSayfa = desteSayfa(), dolu = sahipler(deste.tuslar, deste);
    const son = deste.tuslar.length ? sayfasi(deste.tuslar.length - 1, deste).no + 1 : 0, liste = sayfalar(deste).slice(0, Math.max(3, son + (desteDuzen ? 1 : 0))), sayfa = liste.length;      // boş da olsa üç sayfa
    kap.replaceChildren(...liste.map((p) => {
      const kare = el("div", { className: "deste-sayfa" + (p.r > 3 ? " sik" : "") }, ...sayfaYerleri(p).filter((i) => i < DESTE_EN_COK && (dolu[i] ?? i) === i).map((i) => {
        const b = desteTusu(i), [en, boy] = olcu(deste.tuslar[i]);
        b.style.gridArea = `${Math.floor((i - p.bas) / p.s) + 1} / ${(i - p.bas) % p.s + 1} / span ${boy} / span ${en}`;
        return b;
      }));
      kare.style.setProperty("--s", p.s); kare.style.setProperty("--r", p.r);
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
    const acikMi = ISLER[t.is].acikMi, engel = !!desteEngel(t), yanik = !desteDuzen && !engel && !!acikMi?.(t.d);
    b.classList.toggle("secili", yanik); b.classList.toggle("soluk", engel); b.classList.toggle("bekliyor", desteMesgul.has(+b.dataset.yer));
    if (acikMi) b.setAttribute("aria-pressed", yanik);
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
  const h = kayan(t.d), ad = t.ad || h.ad, g = el("input", { type: "range", min: t.d === "hiz" ? 1 : 0, max: 100, ariaLabel: ad }), yazi = el("b");
  const simge = el(h.bas ? "button" : "span", { className: "kay-simge" }, el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
  const b = el("div", { className: "dugme tus deste-kay" }, el("i", { className: "dolgu" }), g, yazi, simge, el("span", { className: "ad", textContent: ad }));
  const goster = (metin) => { b.style.setProperty("--d", g.value + "%"); yazi.textContent = metin || "%" + g.value; };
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
    if (h.bas) { simge.ariaLabel = ad + (t.d === "parlaklik" ? ": ışıkları aç / kapat" : ": sessiz"); simge.setAttribute("aria-pressed", !!o?.kisik); }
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
  b.onpointerdown = (o) => { if (desteDuzen) surukleBasla(o, b, i); };
  return b;
}
function desteSayfaya(j, behavior = "smooth") { const k = $("deste-sayfalar"); k.scrollTo({ [desteDikey() ? "top" : "left"]: j * (desteDikey() ? k.clientHeight : k.clientWidth), behavior }); }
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
  [gecis, git] = desteGecisi(gecis, desteSayfa(), hedef < $("deste-sayfalar").children.length ? hedef : -1);
  if (git !== null) desteSayfaya(git);
}
let sonSayfa = -1;
function desteNokta() {
  const j = desteSayfa();
  if (j !== sonSayfa) { sonSayfa = j; if (deste) desteTazele(); }      // gelinen sayfanın verisi beklemeden okunur
  [...$("deste-noktalar").children].forEach((b, k) => b.toggleAttribute("aria-current", j === k));
}
$("deste-sayfalar").addEventListener("scroll", desteNokta, { passive: true });
$("deste-duzenle").onclick = () => { desteDuzen = !desteDuzen; desteCiz(); };

// yanıt beklenmeden çizilir; kaydedilemezse eski düzene döner
async function desteKaydet(yeni) {
  const eski = deste;
  deste = yeni; desteCiz();
  const d = await eylem("deste_kaydet", yeni);
  deste = d || eski;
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
    const k = $("deste-sayfalar").getBoundingClientRect(), [yer, bas, son] = desteDikey() ? [e.clientY, k.top + 24, k.bottom - 24] : [e.clientX, 36, innerWidth - 36];
    const yon = yer < bas ? -1 : yer > son ? 1 : 0;
    if (yon !== s.yon) { clearTimeout(s.kenar); s.yon = yon; if (yon) s.kenar = setTimeout(kenar, 600); }
  };
  const birak = (e) => {
    if (e.pointerId !== o.pointerId) return;
    b.onpointermove = b.onpointerup = b.onpointercancel = null;
    clearTimeout(s.kenar);
    if (!s.hayalet) return;
    s.hayalet.remove(); b.classList.remove("tasiniyor");
    surukle = null; surukleSon = performance.now();
    const yer = e.type === "pointerup" ? desteYeri(e.clientX, e.clientY) : -1;
    if (yer < 0 || yer === tutulan || yer >= DESTE_EN_COK) return;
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
// yan: sağdaki sabit şeridin i. yeri (yalnızca kaydırıcı)
function tusFormu(i, yan = false) {
  const eski = (yan ? deste.yan : deste.tuslar)[i], t = eski ? { ...eski } : yan ? { ...yeniKay("parlaklik"), d: "", ad: "", simge: ISLER.kaydirici.simge } : { is: "efekt", d: "", ad: "", simge: ISLER.efekt.simge, renk: "", ekran: 0 };
  const hedefAd = () => t.is === "ac" ? (t.d === eski?.d ? eski.ad : uygulamaAd) : t.is === "tus" ? kisayolAd(t.d) : (ISLER[t.is].hedefler?.() || []).find((h) => h.d === t.d)?.ad || (ISLER[t.is].hedefler ? "" : ISLER[t.is].ad);
  const secmeli = () => !!ISLER[t.is].hedefler || KLAVYELI.includes(t.is);
  let uygulamaAd = "", liste = null, klavyeTaze = false;
  const ad = el("input", { type: "text", maxLength: 40, value: eski && eski.ad !== hedefAd() ? eski.ad : "", ariaLabel: "Tuşun adı", autocomplete: "off" });
  const isler = el("div"), hedefKart = el("div", { className: "deste-sekme" }), simgeler = el("div"), boyutKart = el("div", { className: "deste-ikili" }), gorunen = el("div"), renk = el("div"), hata = el("p", { className: "hata", role: "alert" });
  const gorunenKart = el("div", { className: "deste-sekme" }, gorunen, el("p", { className: "ipucu", textContent: "Sözler lrclib.net sitesinden gelir: şarkının adı, sanatçısı oraya gönderilir. Her şarkının sözü bulunmaz." }));
  const ara = el("input", { type: "search", enterKeyHint: "search", autocomplete: "off", spellcheck: false });
  const sonuc = el("div", { className: "deste-sekme" }), ipucu = el("p", { className: "ipucu" });

  let adElle = false;                     // hedef değişince eski ad kalmasın; bu formda elle yazılan kalır
  ad.oninput = () => { adElle = true; };
  const hazirSimge = () => kayMi(t) && t.d ? kayan(t.d).simge : t.is === "anahtar" && t.d ? ANAHTARLAR[t.d][1] : ISLER[t.is].simge;
  const sec = (d) => {
    const hazir = t.simge === hazirSimge();
    if (d !== t.d && !adElle) ad.value = "";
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
    gorunenKart.hidden = t.is !== "widget" || t.d !== "muzik";
    gorunen.replaceChildren(desteIzgara(desteAnahtar("Şarkının resmi", t.kapak !== false, () => { t.kapak = t.kapak === false; boyutCiz(); }), desteAnahtar("Şarkı sözleri", !!t.soz, () => { t.soz = !t.soz; boyutCiz(); })));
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
    sonuc.replaceChildren(desteSira(bulunan, t.d, sec));
    ipucu.textContent = bulunan.length ? "" : hepsi.length ? "Bulunamadı." : t.is !== "makro" ? "Bilgisayarda henüz yok." : !klavye ? "" : klavye.makrolar ? "Makroları bilgisayarda Tuşlar sayfasından kaydet." : MAKRO_KAPALI;
  };
  const isCiz = () => {
    isler.replaceChildren(desteSira(Object.entries(ISLER).map(([k, v]) => [k, v.ad]), t.is, (k) => {
      if (k === t.is) return sekmeAc(secmeli() ? "secim" : "is");
      if (t.simge === hazirSimge() || t.simge === IKON) t.simge = ISLER[k].simge;
      if (!adElle) ad.value = "";
      t.is = k; t.d = ""; ara.value = ""; hata.textContent = "";
      isCiz(); simgeCiz(); sekmeAc(secmeli() ? "secim" : "is");
    }));
    const { hedefler } = ISLER[t.is], ac = t.is === "ac", klavyeli = t.is === "tus" || t.is === "makro";
    simgeler.hidden = t.is === "widget";
    boyutCiz();
    ara.placeholder = ara.ariaLabel = ac ? "Uygulama adı ya da site (netflix.com)" : "Ara";
    const engel = KLAVYELI.includes(t.is) && !fareAcik;
    hedefKart.replaceChildren(...(engel ? [el("p", { className: "ipucu", textContent: IZIN_YOK })] : [...(ac || t.is === "tus" || (hedefler?.() || []).length > 12 ? [ara] : []), sonuc, ipucu]));
    if (ac && !engel && !liste) eylem("uygulamalar").then((l) => { liste = l || []; if (t.is === "ac") hedefCiz(); });
    if (klavyeli && !engel && !klavyeTaze) klavyeOku().then(() => {
      if (t.is !== "tus" && t.is !== "makro") return;
      klavyeTaze = !!klavye;
      if (klavye) isCiz(); else ipucu.textContent = "Tuşlar bilgisayardan okunamadı. Başka bir iş seçip yeniden dene.";
    });
    if ((t.is === "cikis" || kayMi(t)) && !sesDurum) sesYokla(true).then(() => { if (t.is === "cikis" || kayMi(t)) hedefCiz(); });
    hedefCiz();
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
  const bolumler = { is: el("div", { className: "deste-sekme" }, isler), secim: el("div", { className: "deste-sekme" }, hedefKart, boyutKart, gorunenKart), gorunum: el("div", { className: "deste-sekme" }, el("div", { className: "deste-ikili" }, ad, renk), simgeler) };
  const sekmeler = [["is", "İş"], ["secim", "Seçim"], ["gorunum", "Görünüm"]].slice(yan ? 1 : 0).map(([k, yazi]) => { const b = tus(yazi, false, () => sekmeAc(k)); b.classList.add("sekme"); b.dataset.k = k; return b; });
  const sekmeAc = (k) => {
    for (const b of sekmeler) { b.hidden = b.dataset.k === "secim" && !secmeli(); b.setAttribute("aria-pressed", b.dataset.k === k); }
    for (const x in bolumler) bolumler[x].hidden = x !== k;
    $("deste-form").scrollTop = 0;
  };
  ara.oninput = hedefCiz;
  isCiz(); simgeCiz(); renkCiz(); sekmeAc((eski || yan) && secmeli() ? "secim" : "is");

  const kapat = () => { $("deste-form").hidden = true; $("deste-form").replaceChildren(); $("deste-govde").hidden = false; uyandir(); desteCiz(); };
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
    kapat();
  };
  const kaydet = () => {
    if (!t.d && t.d !== 0 && secmeli()) { hata.textContent = "Önce tuşun ne yapacağını seç."; return sekmeAc("secim"); }
    yaz({ ...t, ad: ad.value.trim() || hedefAd() });
  };
  $("deste-form").replaceChildren(el("div", { className: "deste-bas" }, el("div", {}, tus("Vazgeç", false, kapat), ...sekmeler, ...(eski ? [tus("Sil", false, () => yaz(null))] : []), tus("Kaydet", true, kaydet)), hata), ...Object.values(bolumler));
  $("deste-form").hidden = false; $("deste-govde").hidden = true;
  $("deste-form").scrollTop = 0;
  uyandir();
}

// ---- ayarlar ----
const desteAnahtar = (ad, acik, tikla) => { const b = tus(ad, acik, tikla, acik ? "Açık" : "Kapalı"); b.setAttribute("aria-pressed", acik); return b; };
$("deste-ayar").onclick = async () => {
  const no = desteSayfa(), eskiBoy = sayfalar(deste)[no], y = { ...SAAT, ...deste, boy: `${eskiBoy.s}x${eskiBoy.r}`, yan: !!deste.yan, programlar: [...(deste.programlar || [])] }, govde = el("div", { className: "deste-ayarlar" }), baslik = (ad) => el("b", { textContent: ad });
  const yaz = (k, d) => { y[k] = d; cizAyar(); };
  let acikOlan = null;                    // bilgisayarda açık programlar; null: henüz okunmadı
  const programlar = () => {
    const bagli = y.programlar[no] || [], l = [...new Set([...bagli, ...(acikOlan || [])])].sort();
    if (!l.length) return el("p", { className: "ipucu", textContent: !fareAcik ? IZIN_YOK : acikOlan ? "Bilgisayarda açık program yok. Önce programı aç." : "Okunuyor…" });
    return desteIzgara(...l.map((ad) => desteAnahtar(ad.replace(/\.exe$/, ""), bagli.includes(ad), () => {
      const secili = bagli.includes(ad);
      yaz("programlar", Array.from({ length: Math.max(no + 1, y.programlar.length) }, (_, j) => {      // bir program tek sayfayı açar
        const kalan = (y.programlar[j] || []).filter((x) => x !== ad);
        return j === no && !secili ? [...kalan, ad] : kalan;
      }));
    })));
  };
  const saatAyar = () => {
    const satir = (ad, k, l) => [baslik(ad), desteSira(l, y[k], (d) => yaz(k, d))];
    return [
      ...satir("Saatin hareketi", "saat_kay", [["sabit", "Sabit"], ["yatay", "Sağa sola"], ["dikey", "Yukarı aşağı"]]),
      el("p", { className: "ipucu", textContent: y.saat_kay === "sabit" ? "AMOLED ekranda saatlerce aynı yerde duran saat iz bırakabilir; sönük ışık bunu azaltır." : "Saat bir kenardan öteki kenara yavaşça gider, sonra döner." }),
      ...(y.saat_kay === "yatay" ? [] : satir("Saatin yatay yeri", "saat_x", [[0, "Sol"], [50, "Orta"], [100, "Sağ"]])),
      ...(y.saat_kay === "dikey" ? [] : satir("Saatin dikey yeri", "saat_y", [[0, "Üst"], [50, "Orta"], [100, "Alt"]])),
      ...satir("Saatin boyu", "saat_boy", [[14, "Küçük"], [22, "Orta"], [36, "Büyük"]]),
      ...satir("Saatin ışığı", "saat_isik", [[30, "Sönük"], [54, "Orta"], [85, "Parlak"]])];
  };
  const cizAyar = () => govde.replaceChildren(
    baslik(`Bu sayfanın tuş boyu (${no + 1}. sayfa)`), desteSira(["3x3", "4x2", "5x3", "6x3", "6x4"].map((b) => [b, b.replace("x", " × ")]), y.boy, (b) => yaz("boy", b)),
    el("p", { className: "ipucu", textContent: "Her sayfanın boyu ayrıdır: başka sayfanınkini değiştirmek için önce o sayfaya geç." }),
    baslik("Öndeyken bu sayfayı açan programlar"), programlar(),
    baslik("Sayfa geçişi"), desteSira([[false, "Yatay"], [true, "Dikey"]], !!y.gecis_dikey, (d) => yaz("gecis_dikey", d)),
    baslik("Kaydırıcılar"), desteSira([[false, "Izgarada"], [true, "Sağda sabit"]], y.yan, (d) => yaz("yan", d)),
    ...(y.yan ? [] : [el("p", { className: "ipucu", textContent: "Eklemek için boş bir yere dokun, Kaydırıcı'yı seç." })]),
    ...(EKRANLI ? [baslik("Dokunulmayınca ekran kararsın"), desteSira([[0, "Hiç"], [1, "1 dk"], [5, "5 dk"], [15, "15 dk"]], y.karart, (d) => yaz("karart", d)),
      ...(y.karart ? [desteIzgara(desteAnahtar("Kararınca saat görünsün", !!y.karanlik_saat, () => yaz("karanlik_saat", !y.karanlik_saat))), ...(y.karanlik_saat ? saatAyar() : [])] : [])] : []),
    desteIzgara(...(EKRANLI ? [desteAnahtar("Ekran açık kalsın", y.acik, () => yaz("acik", !y.acik))] : []),
      desteAnahtar("Titreşim", y.titre, () => yaz("titre", !y.titre)), desteAnahtar("Yatayda tuşlar açılsın", y.yatay, () => yaz("yatay", !y.yatay))),
    ...(EKRANLI ? [] : [el("p", { className: "ipucu", textContent: KABUK && !KABUK.ios ? "Ekranın açık kalması için telefon uygulamasını güncelle." : "Ekranın açık kalması yalnızca Android uygulamasında çalışır." })]));
  cizAyar();
  if (fareAcik) eylem("tel_programlar").then((l) => { acikOlan = l || []; cizAyar(); });
  if (!await pencere("Tuş ızgarası", "Kaydet", govde)) return;
  const boylar = Array.from({ length: Math.max(no + 1, deste.boylar?.length || 0) }, (_, j) => j === no ? y.boy : deste.boylar?.[j] || deste.boy);
  const yeni = { ...y, boy: deste.boy, boylar };
  let l = desteDiz(deste.tuslar, deste, yeni, no), yan = deste.yan || null;
  if (l && y.yan && !yan) {               // ızgaradaki ilk iki kaydırıcı şeride geçer
    yan = l.filter(kayMi).slice(0, 2);
    l = l.map((t) => yan.includes(t) ? null : t);
    if (!yan.length) yan = [yeniKay("parlaklik"), yeniKay("ses:ana")];
  } else if (!y.yan && yan) {
    for (const t of yan) if (t && l) l = desteKoy(l, t, yeni);
    yan = null;
  }
  if (l) desteKaydet({ ...yeni, tuslar: l, yan });
  else uyar(new Error("Bütün tuşlar bu düzene sığmıyor"));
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

// shortcut: düzen sayfa açılırken okunur; iki telefon aynı anda düzenlerse son kaydeden kalır, gerekirse yoklamaya eklenir
let desteOkunuyor = false;
async function desteOku() {
  if (deste || desteOkunuyor || !anahtar) return desteYon();
  desteOkunuyor = true;
  try { deste = await py("deste"); } catch (e) { /* sonraki yoklamada yeniden denenir */ } finally { desteOkunuyor = false; }
  desteYon();
}
function desteYokla() {
  if (!deste) return desteOku();
  desteCiz();
  desteVeri();
}
// ana yoklamada gelmeyen veri: yalnızca görünen sayfada onu kullanan tuş varken okunur
function desteVeri() {
  if (desteGorunur((t) => t.is === "makro")) klavyeOku().then(desteCiz);
  if (desteGorunur((t) => t.is === "anahtar")) anahtarOku().then(desteCiz);
  if (desteGorunen("muzik")) calanOku().then(desteCiz);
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
function desteSesli() { return desteGorunen("ses") || desteGorunur((t) => t.is === "sessiz" || t.is === "cikis" || sesliKay(t)); }

// ---- kararma: ekran açık kalırken bir süre dokunulmazsa ----
let karartSayac = 0, kabukHali = "";
function kabukEkran(kisik) {
  // formda tam ekran değil: Android tam ekranda sayfayı klavyenin üstüne sığdırmaz
  const hal = [desteAcik && $("deste-form").hidden, desteAcik && deste.acik, desteAcik && kisik];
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

desteOku();
