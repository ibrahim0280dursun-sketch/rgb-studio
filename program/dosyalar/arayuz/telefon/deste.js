// Telefon yan çevrilince açılan tuş ızgarası (düzeni bilgisayarda: studio/deste.py). telefon.js'ten sonra yüklenir, onun işlevlerini kullanır.
"use strict";
let deste = null, desteAcik = false;      // deste: {yatay, gecis_dikey, boy, acik, karart, titre, tuslar}; desteAcik: ızgara ekranda
let desteDuzen = false;                   // düzenleniyor: dokununca form açılır, sürükleyince yer değişir
const DESTE_EN_COK = 90;                  // deste.py EN_COK
const EKRANLI = KABUK && !KABUK.ios && KABUK.surum() >= 9;      // uygulama ekranı açık tutabiliyor mu (2.6)
const IZIN_YOK = "Bilgisayarda izin ver: Sistem > Telefondan kontrol";
const SIMGELER = [..."💡🌙☀🔥❄🌈✨🎨🎮🕹🎬📺🎵🎧🎤🔊🔉🔇⏮⏯⏭⏹💻🖥⌨🖱🌐📁📷💬📞✉🔒💤⏻⚙⭐❤🏠☕"];

// bilgisayardaki tuşlar ve makrolar: {tuslar: [[kod, ad]] (ilk dördü Ctrl, Shift, Alt, Windows), makrolar: [ad] | null (özellik kapalı), calisan: [ad]}
let klavye = null;
async function klavyeOku() {
  if (!fareAcik || UZAK) return;
  try { klavye = await py("tel_tuslar"); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
const kisayolAd = (d) => d && klavye ? d.split("+").map((k) => klavye.tuslar.find((t) => t[0] === k)?.[1] || k).join(" + ") : "";
const KLAVYELI = ["ac", "tus", "makro"];      // bilgisayarda fare ve klavye izni isteyenler
const MAKRO_KAPALI = "Tuş atamaları bilgisayarda kapatılmış: Sistem > Özellikler";

// uygulamanın kendi simgesi: tuşta simge "ikon" yazar, resim bilgisayardan bir kez gelir
const IKON = "ikon", siteMi = (ac) => /^https?:/.test(ac), ikonlar = new Map();      // ikonlar: ac -> veri adresi ("": yok)
function ikonResmi(ac) {
  const k = el("span", { className: "simge", ariaHidden: "true" }), koy = (v) => k.replaceChildren(v ? el("img", { src: v, alt: "" }) : ISLER.ac.simge);
  if (ikonlar.has(ac)) koy(ikonlar.get(ac));
  else {
    koy("");
    if (fareAcik) py("uygulama_simge", ac).then((v) => { ikonlar.set(ac, v); koy(v); }).catch(() => { /* sonraki çizimde yeniden denenir */ });
  }
  return k;
}

// iş -> {ad, simge, evde: ev dışında çalışmaz, hedefler() -> [{d, ad}] (bilinmiyorsa null), acikMi(d): tuş yansın mı, yap(tuş),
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
  kip: { ad: "Mod", simge: "🎮", evde: true, hedefler: () => kipler?.liste.map((k) => ({ d: k.id, ad: k.ad })), acikMi: (d) => d === kipler?.acik,
    yap: (t) => kipAc(kipler.liste.find((k) => k.id === t.d)) },
  medya: { ad: "Medya", simge: "⏯", evde: true, hedefler: () => [["oynat", "Oynat / Duraklat"], ["onceki", "Önceki"], ["sonraki", "Sonraki"], ["ses_ac", "Ses aç"], ["ses_kis", "Ses kıs"]].map(([d, ad]) => ({ d, ad })),
    tekrar: (d) => d === "ses_ac" || d === "ses_kis", yap: (t) => eylem("medya", t.d) },
  sessiz: { ad: "Sessiz", simge: "🔇", evde: true, acikMi: () => !!sesDurum?.ana?.sessiz, yap: async () => { await eylem("ses_ayar", "ana", null, !sesDurum?.ana?.sessiz); sesYokla(); } },
  cikis: { ad: "Ses çıkışı", simge: "🎧", evde: true, hedefler: () => sesDurum?.cihazlar.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.cihazlar.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.cihazlar.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_cihaz", t.d)) },
  ac: { ad: "Uygulama ya da site", simge: "🌐", evde: true, yap: async (t) => {
    if (await eylem("ekranda_ac", t.d, t.ekran < ekranlar.length ? t.ekran : 0, true) === false) uyar(new Error(`${t.ad} hâlâ açılıyor; penceresi gelince ekranına geçer.`));
  } },
  tus: { ad: "Klavye kısayolu", simge: "⌨", evde: true, yap: (t) => eylem("tel_kisayol", t.d),
    tekrar: (d) => !d.includes("+") && !["sc:1D", "sc:2A", "sc:38", "sc:E05B"].includes(d) },      // Alt + F4 gibi birleşimler ve tek başına Ctrl, Shift, Alt, Windows yinelenmez
  makro: { ad: "Makro", simge: "🔁", evde: true, hedefler: () => klavye?.makrolar?.map((d) => ({ d, ad: d })), acikMi: (d) => !!klavye?.calisan.includes(d),
    yap: async (t) => { await eylem("tel_makro", t.d); await klavyeOku(); } },
  bilgisayar: { ad: "Bilgisayar", simge: "💤", hedefler: () => [{ d: "uyut", ad: "Uyut" }, { d: "kapat", ad: "Kapat" }], yap: (t) => bilgisayar(t.d, t.d === "kapat" || UZAK) },
};

// tuş şu an neden çalışmaz ("": çalışır)
function desteEngel(t) {
  const is = ISLER[t.is], hedefler = is.hedefler?.();
  if (UZAK && is.evde) return "Yalnızca evdeki ağda çalışır";
  if (!isik.bolumler) return "";                       // bilgisayarın durumu henüz okunmadı
  if (KLAVYELI.includes(t.is) && !fareAcik || t.is === "bilgisayar" && $("pc-bolum").hidden) return IZIN_YOK;
  if (["medya", "sessiz", "cikis"].includes(t.is) && $("medya").hidden) return "Ses çıkışı bilgisayarda kapatılmış: Sistem > Özellikler";
  if (t.is === "kip" && !kipler) return "Modlar bilgisayarda kapatılmış: Sistem > Özellikler";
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
  desteMesgul.add(i);
  try { return await ISLER[t.is].yap(yapilacak) !== null; } finally { desteMesgul.delete(i); desteCiz(); }
}

// ---- çizim ----
const desteBoy = () => deste.boy.split("x").map(Number);
// sayfalar yan yana ya da (ayar gecis_dikey) alt alta; yön kabın sınıfından okunur
const desteDikey = () => $("deste-sayfalar").classList.contains("dikey");
const desteSayfa = () => { const k = $("deste-sayfalar"); return Math.round(desteDikey() ? k.scrollTop / (k.clientHeight || 1) : k.scrollLeft / (k.clientWidth || 1)); };
function desteCiz() {
  if (!desteAcik || surukle) return;
  const [s, r] = desteBoy(), n = s * r;
  degistiyse("deste", [deste.boy, deste.gecis_dikey, deste.tuslar, desteDuzen, fareAcik], () => {
    const kap = $("deste-sayfalar"), acikSayfa = desteSayfa();
    const sayfa = Math.min(Math.ceil(DESTE_EN_COK / n), Math.max(3, Math.ceil(deste.tuslar.length / n) + (desteDuzen ? 1 : 0)));      // boş da olsa üç sayfa
    kap.style.setProperty("--s", s); kap.style.setProperty("--r", r);
    kap.replaceChildren(...Array.from({ length: sayfa }, (_, j) => el("div", { className: "deste-sayfa" },
      ...Array.from({ length: Math.min(n, DESTE_EN_COK - j * n) }, (_, k) => desteTusu(j * n + k)))));
    kap.classList.toggle("dikey", !!deste.gecis_dikey);
    desteSayfaya(acikSayfa, "instant");
    $("deste-noktalar").replaceChildren(...(sayfa < 2 ? [] : Array.from({ length: sayfa }, (_, j) => el("button", { ariaLabel: `${j + 1}. sayfa`, onclick: () => desteSayfaya(j) }))));
    desteNokta();
    $("deste").classList.toggle("duzen", desteDuzen);
    $("deste-duzenle").textContent = desteDuzen ? "Bitti" : "Düzenle";
    $("deste-duzenle").classList.toggle("secili", desteDuzen);
    $("deste-ayar").hidden = UZAK || desteDuzen;
  });
  for (const b of $("deste-sayfalar").querySelectorAll(".deste-tus")) {
    const t = deste.tuslar[b.dataset.yer];
    if (!t) continue;
    const acikMi = ISLER[t.is].acikMi, engel = !!desteEngel(t), yanik = !desteDuzen && !engel && !!acikMi?.(t.d);
    b.classList.toggle("secili", yanik); b.classList.toggle("soluk", engel);
    if (acikMi) b.setAttribute("aria-pressed", yanik);
  }
}
function desteTusu(i) {
  const t = deste.tuslar[i], b = el("button", { className: "dugme tus deste-tus" });
  b.dataset.yer = i;
  if (t) {
    if (t.simge === IKON) b.append(ikonResmi(t.d));
    else if (t.simge) b.append(el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
    b.append(el("span", { className: "ad", textContent: t.ad || ISLER[t.is].ad }));
    if (t.renk) { b.classList.add("renkli"); b.style.setProperty("--renk", t.renk); }
  } else { b.classList.add("bos-yer"); b.textContent = "+"; b.ariaLabel = "Tuş ekle"; b.disabled = UZAK; }
  b.onclick = () => { if (!surukleBitti() && !tutuldu()) (t && !desteDuzen ? desteBas : tusFormu)(i); };
  if (t && !desteDuzen && ISLER[t.is].tekrar?.(t.d)) tekrarla(b, () => desteBas(i));
  if (t) b.onpointerdown = (o) => { if (desteDuzen) surukleBasla(o, b, i); };
  return b;
}
function desteSayfaya(j, behavior = "smooth") { const k = $("deste-sayfalar"); k.scrollTo({ [desteDikey() ? "top" : "left"]: j * (desteDikey() ? k.clientHeight : k.clientWidth), behavior }); }
function desteNokta() { const j = desteSayfa(); [...$("deste-noktalar").children].forEach((b, k) => b.toggleAttribute("aria-current", j === k)); }
$("deste-sayfalar").addEventListener("scroll", desteNokta, { passive: true });
$("deste-duzenle").hidden = UZAK;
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
const surukleBitti = () => performance.now() - surukleSon < 100;      // bırakınca gelen tıklama formu açmasın
function surukleBasla(o, b, i) {
  if (surukle || !o.isPrimary) return;    // ikinci parmak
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
    const j = e.type === "pointerup" ? +(document.elementFromPoint(e.clientX, e.clientY)?.closest(".deste-tus")?.dataset.yer ?? i) : i;
    if (j === i) return;
    const l = [...deste.tuslar];
    while (l.length <= j) l.push(null);
    [l[i], l[j]] = [l[j], l[i]];
    desteKaydet({ ...deste, tuslar: l });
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
function tusFormu(i) {
  const eski = deste.tuslar[i], t = eski ? { ...eski } : { is: "efekt", d: "", ad: "", simge: ISLER.efekt.simge, renk: "", ekran: 0 };
  const kart = (ad, ...ic) => el("section", { className: "kart" }, el("h2", { textContent: ad }), ...ic);
  const hedefAd = () => t.is === "ac" ? (t.d === eski?.d ? eski.ad : uygulamaAd) : t.is === "tus" ? kisayolAd(t.d) : (ISLER[t.is].hedefler?.() || []).find((h) => h.d === t.d)?.ad || (ISLER[t.is].hedefler ? "" : ISLER[t.is].ad);
  const secmeli = () => !!ISLER[t.is].hedefler || KLAVYELI.includes(t.is);
  let uygulamaAd = "", liste = null, klavyeTaze = false;
  const ad = el("input", { type: "text", maxLength: 40, value: eski && eski.ad !== hedefAd() ? eski.ad : "", ariaLabel: "Tuşun adı", autocomplete: "off" });
  const isler = el("div"), hedefKart = kart("Ne yapsın?"), simgeler = el("div"), renk = el("div"), hata = el("p", { className: "hata", role: "alert" });
  const ara = el("input", { type: "search", enterKeyHint: "search", autocomplete: "off", spellcheck: false });
  const sonuc = el("div"), ipucu = el("p", { className: "ipucu" });

  let adElle = false;                     // hedef değişince eski ad kalmasın; bu formda elle yazılan kalır
  ad.oninput = () => { adElle = true; };
  const sec = (d) => { if (d !== t.d && !adElle) ad.value = ""; t.d = d; hata.textContent = ""; hedefCiz(); };
  const hedefCiz = () => {
    ad.placeholder = hedefAd() || "Tuşun adı";
    const y = kucuk(ara.value.trim());
    if (t.is === "ac") {
      const b = y ? adayBul(ara.value, liste, () => false) : { liste: [], ipucu: "" };
      const secilen = t.d ? [[t.d, hedefAd()]] : [];
      sonuc.replaceChildren(desteSira([...secilen, ...b.liste.filter((u) => u.ac !== t.d).map((u) => [u.ac, u.ad])], t.d, (d) => {
        uygulamaAd = b.liste.find((u) => u.ac === d)?.ad || uygulamaAd;
        if (t.simge === (siteMi(d) ? IKON : ISLER.ac.simge)) t.simge = siteMi(d) ? ISLER.ac.simge : IKON;      // simge elle seçilmediyse uygulamanınki
        sec(d); simgeCiz();
      }), ...(ekranlar.length > 1 ? [el("b", { textContent: "Hangi ekranda?" }), desteSira(ekranlar.map((e, j) => [j, e]), t.ekran ?? 0, (e) => { t.ekran = e; hedefCiz(); })] : []));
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
      if (k === t.is) return;
      if (t.simge === ISLER[t.is].simge || t.simge === IKON) t.simge = ISLER[k].simge;
      if (!adElle) ad.value = "";
      t.is = k; t.d = ""; ara.value = ""; hata.textContent = "";
      isCiz(); simgeCiz();
    }));
    const { hedefler } = ISLER[t.is], ac = t.is === "ac", klavyeli = t.is === "tus" || t.is === "makro";
    hedefKart.hidden = !secmeli();
    ara.placeholder = ara.ariaLabel = ac ? "Uygulama adı ya da site (netflix.com)" : "Ara";
    const engel = KLAVYELI.includes(t.is) && !fareAcik;
    hedefKart.replaceChildren(hedefKart.firstChild, ...(engel ? [el("p", { className: "ipucu", textContent: IZIN_YOK })] : [...(ac || t.is === "tus" || (hedefler?.() || []).length > 12 ? [ara] : []), sonuc, ipucu]));
    if (ac && !engel && !liste) eylem("uygulamalar").then((l) => { liste = l || []; if (t.is === "ac") hedefCiz(); });
    if (klavyeli && !engel && !klavyeTaze) klavyeOku().then(() => {
      if (t.is !== "tus" && t.is !== "makro") return;
      klavyeTaze = !!klavye;
      if (klavye) isCiz(); else ipucu.textContent = "Tuşlar bilgisayardan okunamadı. Başka bir iş seçip yeniden dene.";
    });
    if (t.is === "cikis" && !sesDurum) sesYokla(true).then(() => { if (t.is === "cikis") hedefCiz(); });
    hedefCiz();
  };
  const simgeCiz = () => {
    const ikonlu = t.is === "ac" && t.d && !siteMi(t.d);
    simgeler.replaceChildren(desteSira([["", "Yok"], ...(ikonlu ? [[IKON, ikonResmi(t.d)]] : []), ...[...new Set([t.simge, ...SIMGELER])].filter((x) => x && x !== IKON).map((x) => [x, x])], t.simge, (x) => { t.simge = x; simgeCiz(); }));
    simgeler.firstChild.classList.add("simgeler");
    if (ikonlu) simgeler.firstChild.children[1].ariaLabel = "Uygulamanın simgesi";
  };
  const renkCiz = () => {
    const d = desteSira([["", "Temanın rengi"], ["sec", "Renk seç"]], t.renk ? "sec" : "", async (x) => {
      const yeni = x ? await renkSec(t.renk || "#8b5cf6") : "";
      if (yeni !== null) { t.renk = yeni; renkCiz(); }
    });
    if (t.renk) { const kare = el("i", { className: "kip-renk" }); kare.style.background = t.renk; d.lastChild.prepend(kare); }
    renk.replaceChildren(d);
  };
  ara.oninput = hedefCiz;
  isCiz(); simgeCiz(); renkCiz();

  const kapat = () => { $("deste-form").hidden = true; $("deste-form").replaceChildren(); $("deste-govde").hidden = false; uyandir(); desteCiz(); };
  const yaz = async (yeni) => {
    const l = [...deste.tuslar];
    while (l.length <= i) l.push(null);
    l[i] = yeni;
    if (!await desteKaydet({ ...deste, tuslar: l })) return;
    if (yeni && !deste.tuslar[i]) { hata.textContent = "Bu tuş kaydedilemedi: seçimi değiştirip yeniden dene."; return; }
    kapat();
  };
  $("deste-form").replaceChildren(kart(eski ? "Tuşu düzenle" : "Yeni tuş", isler), hedefKart, kart("Adı", ad), kart("Simgesi", simgeler), kart("Rengi", renk), el("div", { className: "deste-son" }, hata, desteSira([["vazgec", "Vazgeç"], ...(eski ? [["sil", "Tuşu sil"]] : []), ["kaydet", "Kaydet"]], "kaydet", (x) => {
      if (x === "vazgec") return kapat();
      if (x === "sil") return yaz(null);
      if (!t.d && t.d !== 0 && secmeli()) { hata.textContent = "Önce tuşun ne yapacağını seç."; return hedefKart.scrollIntoView({ block: "center" }); }
      yaz({ ...t, ad: ad.value.trim() || hedefAd() });
    })));
  $("deste-form").hidden = false; $("deste-govde").hidden = true;
  $("deste-form").scrollTop = 0;
  uyandir();
}

// ---- ayarlar ----
const desteAnahtar = (ad, acik, tikla) => { const b = tus(ad, acik, tikla, acik ? "Açık" : "Kapalı"); b.setAttribute("aria-pressed", acik); return b; };
$("deste-ayar").onclick = async () => {
  const y = { ...deste }, govde = el("div", { className: "deste-ayarlar" }), baslik = (ad) => el("b", { textContent: ad });
  const yaz = (k, d) => { y[k] = d; cizAyar(); };
  const cizAyar = () => govde.replaceChildren(
    baslik("Tuş boyu"), desteSira(["4x2", "5x3", "6x3"].map((b) => [b, b.replace("x", " × ")]), y.boy, (b) => yaz("boy", b)),
    baslik("Sayfa geçişi"), desteSira([[false, "Yatay"], [true, "Dikey"]], !!y.gecis_dikey, (d) => yaz("gecis_dikey", d)),
    ...(EKRANLI ? [baslik("Dokunulmayınca ekran kararsın"), desteSira([[0, "Hiç"], [1, "1 dk"], [5, "5 dk"], [15, "15 dk"]], y.karart, (d) => yaz("karart", d))] : []),
    desteIzgara(...(EKRANLI ? [desteAnahtar("Ekran açık kalsın", y.acik, () => yaz("acik", !y.acik))] : []),
      desteAnahtar("Titreşim", y.titre, () => yaz("titre", !y.titre)), desteAnahtar("Yatayda tuşlar açılsın", y.yatay, () => yaz("yatay", !y.yatay))),
    ...(EKRANLI ? [] : [el("p", { className: "ipucu", textContent: KABUK && !KABUK.ios ? "Ekranın açık kalması için telefon uygulamasını güncelle." : "Ekranın açık kalması yalnızca Android uygulamasında çalışır." })]));
  cizAyar();
  if (await pencere("Tuş ızgarası", "Kaydet", govde)) desteKaydet({ ...y, tuslar: deste.tuslar });
};
$("deste-yatay").onclick = () => { if (deste) desteKaydet({ ...deste, yatay: !deste.yatay }); };

// ---- açılış: telefon yatayken ----
const DOKUNMATIK = matchMedia("(pointer: coarse)"), YATAY = matchMedia("(orientation: landscape)");
// görünür alana bakılmaz: dikeyde telefonun klavyesi açılınca o da "yatay" olur
const yatayMi = () => screen.orientation ? screen.orientation.type.startsWith("landscape") : YATAY.matches;
function desteYon() {
  const bagli = $("kod-ekran").hidden && !!anahtar;
  desteAcik = !!deste && deste.yatay && bagli && DOKUNMATIK.matches && yatayMi();
  $("deste").hidden = !desteAcik;
  document.body.classList.toggle("deste-acik", desteAcik);
  if (bagli) $("ana").hidden = $("alt-menu").hidden = desteAcik;
  $("deste-bolum").hidden = UZAK || !deste || !DOKUNMATIK.matches;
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
  if (desteAcik && deste.tuslar.some((t) => t?.is === "makro")) klavyeOku().then(desteCiz);
}
function desteSesli() { return desteAcik && deste.tuslar.some((t) => t && (t.is === "sessiz" || t.is === "cikis")); }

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
function karart() {
  if ($("pencere").open || desteDuzen || !$("deste-form").hidden) return uyandir();
  $("deste-karanlik").hidden = false;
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
$("deste-karanlik").onpointerup = $("deste-karanlik").onpointercancel = () => setTimeout(() => { $("deste-karanlik").hidden = true; }, 350);

desteOku();
