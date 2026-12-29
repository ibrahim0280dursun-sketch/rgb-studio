// Animasyonlar: sayfa geçişi, kartların, pencerelerin, menülerin, panellerin ve bildirimlerin gelişi ve gidişi, programın açılışı ve kapanışı.
// PC ve telefon birlikte kullanır. Seçilenler temadan gelir (Python: tema.ANIM, Kopru._gorunum): yer -> [hareket, tür, ms, eğri]; çizimleri hareket.css.
// Kural: animasyon beklenmez. Yeni tıklama süreni keser, süre dolunca öğe kendi hâline döner; hiçbiri sonsuz dönmez.
"use strict";

const GELIS = { yuksel: "Yükselerek", alcal: "Alçalarak", yandan: "Yandan", buyu: "Büyüyerek", cevir: "Çevrilerek", acil: "Açılarak", yerinde: "Yerinde", yok: "Yok" };
const PERDE = { tv: "Eski televizyon", buyu: "Büyüyerek", yuksel: "Alttan yüksel", perde: "Perde", daire: "Daire", kesik: "Çapraz kesik", tarama: "Tarama", bozulma: "Bozulma",
  netles: "Netleşerek", kapi: "Kapı", logo: "Logo çizimi", isik: "Işık dalgası", rastgele: "Rastgele", yok: "Yok" };
const HAREKET = {
  sayfa: { kay: "Kay", terskay: "Ters kay", alttan: "Alttan gel", ustten: "Üstten in", yakin: "Yakınlaş", uzak: "Uzaklaş", kup: "Küp", cevir: "Çevir", yaprak: "Yaprak", daire: "Daire",
    perde: "Perde", capraz: "Çapraz", jaluzi: "Jaluzi", bozulma: "Bozulma", yerinde: "Yerinde", elmas: "Elmas", yildiz: "Yıldız", saat: "Saat", noktalar: "Noktalar", girdap: "Girdap",
    sarkac: "Sarkaç", deste: "Deste", akordeon: "Akordeon", dusus: "Düşüş", kapak: "Kapak", rastgele: "Rastgele", yok: "Yok" },
  acilis: PERDE, kapanis: PERDE, kart: GELIS, pencere: GELIS, menu: GELIS, panel: GELIS, bildirim: GELIS,
};
const TUR = { yok: "Solma yok", gel: "Belirerek gel", git: "Solarak git", ikisi: "Belir ve sol", karar: "Karararak", beyaz: "Beyazlaşarak", bulanik: "Bulanıklaş", parla: "Parla", vurgu: "Vurgu renginden",
  gri: "Siyah beyaz", renk: "Renk kayması", negatif: "Negatif", film: "Eski film" };

let anim = {}, animSayfa = {}, sonGecis = null, sonNokta = null;
const azHareket = matchMedia("(prefers-reduced-motion: reduce)");
addEventListener("pointerdown", e => { sonNokta = [e.clientX, e.clientY]; }, true);
function hareketYaz(a, s) { anim = a || {}; animSayfa = s || {}; }

// Yerin seçimi, "Rastgele" çözülmüş; oynamayacaksa null
function hareketSec(yer, secim = anim[yer]) {
  if (!secim || secim[0] === "yok" || azHareket.matches) return null;
  let [h, t, ms, e] = secim;
  if (h === "rastgele") {
    const l = Object.keys(HAREKET[yer]).filter(x => x !== "rastgele" && x !== "yok");
    h = l[Math.floor(Math.random() * l.length)];
  }
  return { h, t, ms, e };
}

// ---- Sayfa geçişi (View Transitions; bilmeyen tarayıcıda sayfa bir anda açılır) ----
// hedef(): ekrandaki sayfanın öğesi (değişince başkası olabilir); degistir(): yeni sayfayı kurar. Söz, yeni sayfa kurulunca biter.
async function sayfaGecis(hedef, id, degistir) {
  const s = document.startViewTransition && !document.hidden && !document.documentElement.classList.contains("perdeli") && hareketSec("sayfa", animSayfa[id] || anim.sayfa);
  if (!s) return degistir();
  const d = document.documentElement, r = hedef() === d ? new DOMRect(0, 0, innerWidth, innerHeight) : hedef().getBoundingClientRect();      // telefonda bütün ekran değişir
  const [x, y] = sonNokta || [r.left + r.width / 2, r.top + r.height / 2];
  for (const [k, v] of [["--g-ms", s.ms + "ms"], ["--g-egri", s.e], ["--g-x", x - r.left + "px"], ["--g-y", y - r.top + "px"], ["--g-yari", Math.hypot(r.width, r.height) + "px"]]) d.style.setProperty(k, v);
  d.dataset.gecis = s.h; d.dataset.gecisTur = s.t; d.classList.remove("gecti");
  // ad yalnızca geçiş boyunca durur: durdukça kartların arkasındaki bulanıklık çizilmez
  let adli = hedef();
  const adla = o => { adli.style.viewTransitionName = ""; adli = o; o.style.viewTransitionName = "sayfa"; };
  adla(adli);
  const g = sonGecis = document.startViewTransition(async () => { await degistir(); if (sonGecis === g) adla(hedef()); });
  g.ready.catch(() => {});                       // kesilen geçiş hata sayılmaz
  g.finished.catch(() => {}).then(() => {
    if (sonGecis !== g) return;                  // yenisi başladı: ad ve ayarlar artık onun
    sonGecis = null;
    adli.style.viewTransitionName = "";
    delete d.dataset.gecis; delete d.dataset.gecisTur;
    d.classList.add("gecti");                    // bulanıklık yumuşak döner
    setTimeout(() => d.classList.remove("gecti"), 200);
  });
  return g.updateCallbackDone;
}

// Geçiş sürerken ekran bir görüntüdür: tıklama düğmeye değil köke düşer. Geçiş kesilir, tıklama o noktadaki asıl öğeye verilir.
addEventListener("click", e => {
  const g = sonGecis, kok = document.documentElement;
  if (!g || e.target !== kok) return;
  g.skipTransition();
  g.finished.catch(() => {}).then(() => {
    const o = document.elementFromPoint(e.clientX, e.clientY);
    if (o && o !== kok) o.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, clientX: e.clientX, clientY: e.clientY }));
  });
}, true);

// Menüdeki seçili işareti eskisinden yenisine kayar
function menuKay(eski, yeni) {
  const s = eski && yeni && eski !== yeni && hareketSec("sayfa", animSayfa[yeni.dataset.id] || anim.sayfa);
  if (!s) return;
  const i = document.createElement("i");
  i.className = "menu-isaret";
  i.style.cssText = `left:${yeni.offsetLeft}px;top:${yeni.offsetTop}px;width:${yeni.offsetWidth}px;height:${yeni.offsetHeight}px`;
  yeni.parentElement.querySelectorAll(".menu-isaret").forEach(x => x.remove());
  yeni.parentElement.append(i);
  i.animate([{ transform: `translate(${eski.offsetLeft - yeni.offsetLeft}px, ${eski.offsetTop - yeni.offsetTop}px)` }, { transform: "none" }], { duration: s.ms, easing: s.e });
  setTimeout(() => i.remove(), s.ms);
}

// ---- Tek öğenin gelişi ve gidişi ----
const oynayan = new WeakMap();
function oyna(oge, s, gidis, gecikme, on) {
  const tur = s.t === "yok" || s.t === (gidis ? "gel" : "git") ? "" : s.t === "gel" || s.t === "git" || s.t === "ikisi" ? "belir" : s.t;
  const yon = gidis ? "reverse" : "normal", sira = {};
  oynayan.set(oge, sira);
  oge.style.animation = [`${on}-${s.h} ${s.ms}ms ${s.e} ${gecikme}ms ${yon} both`, tur && `gt-${tur} ${s.ms}ms ease ${gecikme}ms ${yon} both`].filter(Boolean).join(", ");
  return new Promise(r => setTimeout(() => {      // olay beklenmez: öğe gizlense ya da sayfa donsa da kendi hâline döner
    if (oynayan.get(oge) === sira && !gidis) oge.style.animation = "";
    r();
  }, s.ms + gecikme));
}
function gir(oge, yer, gecikme = 0) { const s = hareketSec(yer); return s ? oyna(oge, s, false, gecikme, "gi") : Promise.resolve(); }
function cik(oge, yer) { const s = hareketSec(yer); return s ? oyna(oge, s, true, 0, "gi") : Promise.resolve(); }

// Kartlar: sayfa açıldıktan sonra gelenler sırayla. Sayfa içini yeniden çizerse aynı sıradakiler baştan oynamaz.
let kartBitis = 0, gelenKart = 0;
function kartlarGelsin() { kartBitis = performance.now() + 900; gelenKart = 0; kartBak(); }
function kartBak() {
  if (performance.now() > kartBitis) return;
  const l = [...document.querySelectorAll(".kart:not(.kart .kart)")].filter(k => k.offsetParent);
  for (; gelenKart < Math.min(l.length, 12); gelenKart++) gir(l[gelenKart], "kart", gelenKart * 40);
}
document.addEventListener("DOMContentLoaded", () => {
  new MutationObserver(kayit => {
    kartBak();
    for (const k of kayit) for (const n of k.addedNodes) if (n.matches?.("dialog.pencere[open], .acilir")) gir(n, n.matches(".acilir") ? "menu" : "pencere");
  }).observe(document.body, { childList: true, subtree: true });
  document.getElementById("soru-kutu")?.addEventListener("beforetoggle", e => { if (e.newState === "open") gir(e.target, "menu"); });
});

// Kapanan pencere (dialog): sonuç beklemez, kutu tıklama almadan animasyonunu bitirip gider. sonuc verilirse pencere sayfada kalır (telefon), yerine kopyası gider
function pencereGitsin(d, sonuc) {
  const s = hareketSec("pencere"), r = d.getBoundingClientRect(), kalir = sonuc !== undefined, kopya = kalir && s && d.cloneNode(true);
  d.close(sonuc);
  if (kalir) { if (!s) return; d = kopya; d.open = false; }
  if (!s) return d.remove();
  d.style.cssText += `;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px`;
  d.classList.add("gidiyor"); d.inert = true;
  document.body.append(d);
  oyna(d, s, true, 0, "gi").then(() => d.remove());
}

// Paneller (başlığından kapanan kart, details): içi gelir, boyu yumuşak değişir. Tıklama daha işlenmeden önceki hâl okunur.
addEventListener("click", e => {
  const h = e.target.closest?.(".kart > h2, summary"), s = h && hareketSec("panel");
  if (!s) return;
  const k = h.parentElement, acik = () => k.matches("details") ? k.open : !k.classList.contains("katli"), onceki = acik(), boy = k.offsetHeight;
  requestAnimationFrame(() => {
    if (acik() === onceki || !k.isConnected) return;
    if (!onceki) for (const c of k.children) if (c !== h) oyna(c, s, false, 0, "gi");
    k.animate([{ height: boy + "px", overflow: "clip" }, { height: k.offsetHeight + "px", overflow: "clip" }], { duration: s.ms, easing: s.e });
  });
}, true);

// ---- Programın açılışı ve kapanışı ----
// Bütün pencere (body) oynar; Logo çizimi ve Işık dalgası üstüne bir katman ekler. oran: tepsiden dönüşte yarı süre.
function perdeOyna(yer, gidis, oran = 1) {
  const s = hareketSec(yer), d = document.documentElement;
  perdeKaldir();
  if (!s) { perdeKaldir(); return Promise.resolve(); }
  s.ms = Math.round(s.ms * oran);
  const y = scrollY;                             // telefonda sayfanın kendisi kayar: ekranda duran yer oynasın
  d.classList.add("perdeli");
  document.body.scrollTop = y;
  let p = null;
  if (s.h === "logo" || s.h === "isik") {
    p = document.createElement("div");
    p.id = "perde"; p.dataset.h = s.h;
    const logo = document.getElementById("logo-ikon")?.src || document.querySelector("link[rel=icon]")?.href;
    if (s.h === "logo" && logo) p.append(Object.assign(new Image(), { src: logo }));
    p.style.animation = `gp-${s.h} ${s.ms}ms ${s.h === "logo" ? "ease" : s.e} ${gidis ? "reverse" : "normal"} both`;
    p.style.setProperty("--g-ms", s.ms + "ms");
    p.classList.toggle("ters", gidis);
    d.append(p);
  }
  return oyna(document.body, s, gidis, 0, "ga").then(() => {
    if (gidis) return;                           // kapanınca son kare kalır; pencere yeniden açılırken acilisOynat temizler
    if (!document.body.style.animation) perdeKaldir();      // bu arada başkası başladıysa dokunma
  });
}
function perdeKaldir() {
  document.getElementById("perde")?.remove();
  document.body.style.animation = "";
  const y = document.body.scrollTop, d = document.documentElement;
  if (!d.classList.contains("perdeli")) return;
  d.classList.remove("perdeli");
  scrollTo(0, y);
}
const acilisOynat = oran => perdeOyna("acilis", false, oran);
const kapanisOynat = () => perdeOyna("kapanis", true);
