// Duvar kağıdına konan öğeler: saat, tarih, müzik kartı, ses çubukları, yazı, resim. cizim.js gibi hem editörde hem Wallpaper Engine'de çalışır.
// Bir modelin kur(e, o) işlevi içini hazırlar, yaz(e, o, an) her saniye günceller. Bütün ölçüler em: "boyut" her şeyi büyütür.

const ORTAK = { x: .5, renk: "#ffffff", renk2: "#8b5cf6", kart: "#1c1c22", ikirenk: false, font: "Segoe UI", gorunurluk: 100, kalin: false,
                golge: true, gx: 1, gy: 1, aci: 0, aralik: 0, otoRenk: "yok", arkada: true, efekt: "yok", guc: 50, efektRenk: "#8b5cf6" };
const OGE_ILK = {
  saat: { ...ORTAK, tur: "saat", model: "duz", boyut: 14, y: .45, saniye: false, saat12: false, yanson: false },
  tarih: { ...ORTAK, tur: "tarih", model: "duz", boyut: 4, y: .56, bicim: "uzun", buyuk: false },
  muzik: { ...ORTAK, tur: "muzik", model: "yatay", boyut: 2.6, y: .85, kose: 10, zemin: false },
  cubuk: { ...ORTAK, tur: "cubuk", model: "cubuk", boyut: 5, y: .7, golge: false, sayi: 32, bosluk: 30, kose: 30, duyar: 100, yumusak: 50, simetri: false },
  metin: { ...ORTAK, tur: "metin", model: "duz", boyut: 6, y: .3, metin: "Kendi yazın", isim: "", hiza: "center" },
  resim: { ...ORTAK, tur: "resim", model: "duz", boyut: 12, y: .5, kose: 0, golge: false },          // dosya: projede; kimlik ve adres: editörde
};
const EFEKT = { yok: "Yok", parlama: "Parlama", nabiz: "Nabız gibi parlama", isilti: "Işıltı geçişi", yildiz: "Yıldız ışıltısı",
                titreme: "Bozuk neon titremesi", gokkusagi: "Gökkuşağı" };
const EFEKT_RENKLI = ["parlama", "nabiz", "yildiz", "titreme"];
const TARIH_BICIM = {
  uzun: ["21 Aralık Pazartesi", { day: "numeric", month: "long", weekday: "long" }], tam: ["21 Aralık 2026 Pazartesi", { day: "numeric", month: "long", year: "numeric", weekday: "long" }],
  ay: ["21 Aralık", { day: "numeric", month: "long" }], gun: ["Pazartesi", { weekday: "long" }], kisa: ["21.12.2026", { day: "2-digit", month: "2-digit", year: "numeric" }],
};

function yeniEl(ad, sinif, metin) {
  const e = document.createElement(ad);
  if (sinif) e.className = sinif;
  if (metin !== undefined) e.textContent = metin;
  return e;
}
function svgEl(sinif, icerik) {                              // icerik: yalnızca bu dosyadaki sabit metinler
  const e = yeniEl("span", sinif);
  e.innerHTML = icerik;
  return e;
}

// ---- metin ----
const iki = n => String(n).padStart(2, "0");
function saatParca(o, n) {
  const h = o.saat12 ? n.getHours() % 12 || 12 : n.getHours();
  return [iki(h), iki(n.getMinutes()), ...(o.saniye ? [iki(n.getSeconds())] : [])];
}
const BIRLER = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"], ONLAR = ["", "on", "yirmi", "otuz", "kırk", "elli"];
const yaziyla = n => n ? [ONLAR[n / 10 | 0], BIRLER[n % 10]].filter(Boolean).join(" ") : "sıfır";
const gunAd = (n, secim) => n.toLocaleDateString("tr", secim), buyut_ = m => m.toLocaleUpperCase("tr");
const tarihParca = n => [String(n.getDate()), buyut_(gunAd(n, { month: "short" })), buyut_(gunAd(n, { weekday: "short" }))];

// Parçaları sırayla dizer; yalnızca değişen parça yeniden yazılır (flip böylece tek kartı çevirir).
function diz(e, parcalar, ayrac, yap, yaz) {
  const boy = ayrac === undefined ? parcalar.length : parcalar.length * 2 - 1;
  while (e.childElementCount > boy) e.lastChild.remove();
  while (e.childElementCount < boy) {
    const tek = ayrac !== undefined && e.childElementCount % 2;
    const c = tek ? (typeof ayrac === "string" ? yeniEl("span", "", ayrac) : ayrac()) : yap();
    if (tek) c.classList.add("ds-ayrac");
    e.append(c);
  }
  parcalar.forEach((p, i) => {
    const c = e.children[ayrac === undefined ? i : i * 2];
    if (c._m !== p) { yaz(c, p, c._m); c._m = p; }
  });
}
const selam = s => s >= 5 && s < 11 ? "Günaydın" : s >= 11 && s < 17 ? "İyi günler" : s >= 17 && s < 22 ? "İyi akşamlar" : "İyi geceler";
const metinYaz = (c, p) => { c.textContent = p; };

// ---- model parçaları ----
function flipYaz(c, yeni, eski) {
  const yari = (sinif, m) => { const d = yeniEl("i", sinif); d.append(yeniEl("s", "", m)); return d; };
  c.replaceChildren(yeniEl("em", "", yeni), yari("u", yeni), yari("a", eski ?? yeni),
    ...(eski === undefined ? [] : [yari("u k", eski), yari("a k", yeni)]));
}
const flip = (e, parcalar) => diz(e, parcalar, undefined, () => yeniEl("span", "ds-kart"), flipYaz);

const SEG = { 0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg", 6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg" };
const yatay_ = y => `M9 ${y + 6}l6-6h30l6 6-6 6h-30z`, dikey_ = (x, y) => `M${x + 6} ${y}l6 6v28l-6 6-6-6v-28z`;
const SEG_YOL = { a: yatay_(0), g: yatay_(44), d: yatay_(88), f: dikey_(0, 8), b: dikey_(48, 8), e: dikey_(0, 52), c: dikey_(48, 52) };
const ledHane = () => svgEl("ds-hane", `<svg viewBox="0 0 60 100">${Object.entries(SEG_YOL).map(([k, d]) => `<path data-s="${k}" d="${d}"/>`).join("")}</svg>`);
const ledYaz = (c, p) => c.querySelectorAll("path").forEach(y => y.classList.toggle("yanik", SEG[p].includes(y.dataset.s)));
const ledNokta = iki => () => svgEl("ds-nokta", `<svg viewBox="0 0 22 100"><circle class="yanik" cx="11" cy="${iki ? 30 : 93}" r="7"/>${iki ? '<circle class="yanik" cx="11" cy="70" r="7"/>' : ""}</svg>`);
function led(e, parcalar, ayrac) {                           // her parça bir grup: içinde haneler
  diz(e, parcalar, ayrac, () => yeniEl("span", "ds-grup"), (g, p) => diz(g, [...p], undefined, ledHane, ledYaz));
}

let ampulNo = 0;
function ampulYap() {
  const n = ++ampulNo;
  return svgEl("ds-ampul", `<svg viewBox="0 0 100 165"><defs>
    <radialGradient id="ds-a${n}" cx=".5" cy=".62" r=".6"><stop offset="0" stop-color="currentColor" stop-opacity=".5"/><stop offset=".55" stop-color="currentColor" stop-opacity=".16"/><stop offset="1" stop-color="currentColor" stop-opacity=".04"/></radialGradient>
    <pattern id="ds-l${n}" width="2.6" height="2.6" patternUnits="userSpaceOnUse"><circle cx="1.3" cy="1.3" r="1.08" fill="currentColor"/></pattern></defs>
    <path d="M50 0V22" stroke="#15151a" stroke-width="4"/><rect x="37" y="18" width="26" height="28" rx="4" fill="#33333a"/>
    <path d="M37 26H63M37 33H63M37 40H63" stroke="#0008" stroke-width="2.4"/><path d="M41 19V45" stroke="#fff3" stroke-width="3"/>
    <path d="M40 45C40 64 11 74 11 109A39 39 0 0 0 89 109C89 74 60 64 60 45Z" fill="url(#ds-a${n})" stroke="currentColor" stroke-opacity=".55" stroke-width="1.2"/>
    <path d="M22 104A29 29 0 0 1 38 80" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="3" stroke-linecap="round"/>
    <text class="hale" x="50" y="112" text-anchor="middle" dominant-baseline="middle" fill="currentColor"></text>
    <text x="50" y="112" text-anchor="middle" dominant-baseline="middle" fill="url(#ds-l${n})"></text></svg>`);
}
const ampulYaz = (c, p) => c.querySelectorAll("text").forEach(t => { t.textContent = p; t.setAttribute("font-size", { 1: 62, 2: 50, 3: 33 }[p.length] || 25); });
const ampul = (e, parcalar) => diz(e, parcalar, undefined, ampulYap, ampulYaz);

function nixie(e, parcalar) {
  diz(e, parcalar, () => yeniEl("span", "ds-nixnokta"), () => yeniEl("span", "ds-grup"), (g, p) => diz(g, [...p], undefined,
    () => { const t = yeniEl("span", "ds-tup"); t.append(yeniEl("u", "", "8"), yeniEl("b")); return t; }, (c, r) => { c.lastChild.textContent = r; }));
}

const CENTIK = Array.from({ length: 60 }, (_, i) => `<path d="M100 8V${i % 5 ? 13 : 22}" stroke-width="${i % 5 ? 1.2 : 3.4}" transform="rotate(${i * 6} 100 100)"/>`).join("");
const sirala = (e, ...siniflar) => e.append(...siniflar.map(s => yeniEl("div", s)));
const yazSirayla = (e, ...metinler) => metinler.forEach((m, i) => { if (e.children[i].textContent !== m) e.children[i].textContent = m; });

// yazi: yazı tipi, harf aralığı ve iki renk ayarları anlamlı. kart: kart rengi kullanılır. renk: modelin yakışan ilk rengi.
const MODEL = {
  saat: {
    duz: { ad: "Düz", yazi: 1, yaz: (e, o, n) => diz(e, saatParca(o, n), ":", () => yeniEl("span"), metinYaz) },
    flip: { ad: "Flip", kart: 1, yazi: 1, sinif: "ds-flip", yaz: (e, o, n) => flip(e, saatParca(o, n)) },
    led: { ad: "Dijital", renk: "#ff3b30", sinif: "ds-led", yaz: (e, o, n) => led(e, saatParca(o, n), ledNokta(true)) },
    ampul: { ad: "Ampul", renk: "#ffb347", sinif: "ds-ampuller", yaz: (e, o, n) => ampul(e, saatParca(o, n)) },
    nixie: { ad: "Nixie tüp", renk: "#ff8a3d", sinif: "ds-nixie", yaz: (e, o, n) => nixie(e, saatParca(o, n)) },
    analog: {
      ad: "Analog", sinif: "ds-analog",
      kur(e) { e.append(svgEl("", `<svg viewBox="0 0 200 200" stroke="currentColor" stroke-linecap="round" fill="none"><g>${CENTIK}</g><path d="M100 100V52" stroke-width="7"/><path d="M100 100V26" stroke-width="4"/><path class="sn" d="M100 116V20" stroke-width="2"/><circle class="gobek" cx="100" cy="100" r="5"/></svg>`)); },
      yaz(e, o, n) {
        const [a, y, s] = e.querySelectorAll("svg > path"), dk = n.getMinutes() + n.getSeconds() / 60;
        a.style.transform = `rotate(${(n.getHours() % 12 + dk / 60) * 30}deg)`; y.style.transform = `rotate(${dk * 6}deg)`;
        s.style.transform = `rotate(${n.getSeconds() * 6}deg)`; s.style.display = o.saniye ? "" : "none";
      },
    },
    halka: {
      ad: "Halka", yazi: 1, sinif: "ds-halka",
      kur(e) { e.append(svgEl("", '<svg viewBox="0 0 100 100" fill="none" stroke-width="3.4" stroke-linecap="round"><circle cx="50" cy="50" r="46" stroke="currentColor" opacity=".18"/><circle class="dolan" cx="50" cy="50" r="46" pathLength="60" transform="rotate(-90 50 50)"/></svg>'), yeniEl("div")); },
      yaz(e, o, n) { e.querySelector(".dolan").style.strokeDasharray = `${n.getSeconds() || .01} 60`; e.lastChild.textContent = saatParca({ ...o, saniye: false }, n).join(":"); },
    },
    ikisatir: { ad: "İki satır", yazi: 1, sinif: "ds-ikisatir", yaz: (e, o, n) => diz(e, saatParca(o, n), undefined, () => yeniEl("div"), metinYaz) },
    yaziyla: {
      ad: "Yazıyla", yazi: 1, sinif: "ds-yaziyla", kur: e => sirala(e, "", ""),
      yaz: (e, o, n) => yazSirayla(e, yaziyla(o.saat12 ? n.getHours() % 12 || 12 : n.getHours()), (n.getMinutes() < 10 && n.getMinutes() ? "sıfır " : "") + yaziyla(n.getMinutes())),
    },
  },
  tarih: {
    duz: { ad: "Düz", yazi: 1, yaz(e, o, n) { const m = gunAd(n, (TARIH_BICIM[o.bicim] || TARIH_BICIM.uzun)[1]), s = o.buyuk ? buyut_(m) : m; if (e.textContent !== s) e.textContent = s; } },
    ampul: { ad: "Ampul", renk: "#ffb347", sinif: "ds-ampuller ds-iri", yaz: (e, o, n) => ampul(e, tarihParca(n)) },
    flip: { ad: "Flip", kart: 1, yazi: 1, sinif: "ds-flip", yaz: (e, o, n) => flip(e, tarihParca(n)) },
    led: { ad: "Dijital", renk: "#ff3b30", sinif: "ds-led", yaz: (e, o, n) => led(e, [iki(n.getDate()), iki(n.getMonth() + 1), String(n.getFullYear())], ledNokta(false)) },
    takvim: {
      ad: "Takvim", kart: 1, iki: 1, yazi: 1, sinif: "ds-takvim", kur: e => sirala(e, "ust", "gun", "alt"),
      yaz: (e, o, n) => yazSirayla(e, buyut_(gunAd(n, { month: "long" })), String(n.getDate()), gunAd(n, { weekday: "long" })),
    },
    hafta: {
      ad: "Hafta", kart: 1, sinif: "ds-hafta", kur: e => sirala(e, "", "", "", "", "", "", ""),
      yaz(e, o, n) { yazSirayla(e, ..."PSÇPCCP"); [...e.children].forEach((c, i) => c.classList.toggle("bugun", i === (n.getDay() + 6) % 7)); },
    },
    buyukgun: {
      ad: "Büyük gün", yazi: 1, sinif: "ds-buyukgun", kur(e) { sirala(e, "gun", "yan"); sirala(e.lastChild, "", ""); },
      yaz(e, o, n) { const g = String(n.getDate()); if (e.firstChild.textContent !== g) e.firstChild.textContent = g; yazSirayla(e.lastChild, gunAd(n, { month: "long" }), gunAd(n, { weekday: "long" })); },
    },
  },
  muzik: Object.fromEntries(Object.entries({ yatay: "Yatay", dikey: "Kapak üstte", yazi: "Yalnızca yazı" }).map(([k, ad]) => [k, {
    ad, yazi: 1, sinif: "ds-muzik ds-m-" + k,
    kur(e) { const y = yeniEl("div"), img = yeniEl("img"); img.alt = ""; y.append(yeniEl("b"), yeniEl("span")); e.append(img, y); },
  }])),
  cubuk: Object.fromEntries(Object.entries({ cubuk: "Çubuk", ayna: "Ayna", blok: "Bloklar", nokta: "Noktalar", dalga: "Dalga", halka: "Halka" })
    .map(([k, ad]) => [k, { ad, iki: 1, sinif: "ds-ses ds-s-" + k, kur: e => e.append(yeniEl("canvas")) }])),
  metin: {
    duz: { ad: "Kendi yazın", yazi: 1, sinif: "ds-metin", yaz(e, o) { if (e.textContent !== o.metin) e.textContent = o.metin; } },
    selam: { ad: "Selamlama", yazi: 1, sinif: "ds-metin", yaz(e, o, n) { const m = `${selam(n.getHours())} ${o.isim}`.trim(); if (e.textContent !== m) e.textContent = m; } },
  },
  resim: { duz: { ad: "Resim", sinif: "ds-resim", kur(e, o) { const g = yeniEl("img"); g.alt = ""; g.src = o.adres || o.dosya || ""; e.append(g); } } },
};
const modeli = o => MODEL[o.tur][o.model] || Object.values(MODEL[o.tur])[0];

const OGE_BICIM = `
.ds-oge { position: absolute; white-space: nowrap; line-height: 1.1; text-align: center; font-variant-numeric: tabular-nums; }
.ds-oge img { pointer-events: none; } .ds-oto { transition: color 1s; }
.ds-ic { padding: .5em; margin: -.5em; }
.ds-ic svg { display: block; overflow: visible; width: 100%; height: 100%; }
.ds-suz { filter: var(--golge) drop-shadow(0 0 var(--p) var(--parlak)) drop-shadow(0 0 calc(var(--p) * 2.5) var(--parlak)); }
.ds-iki { color: transparent !important; background: linear-gradient(var(--r1) 25%, var(--r2) 75%); -webkit-background-clip: text; background-clip: text; }
.ds-ayrac { transition: opacity .15s; } .ds-son .ds-ayrac { opacity: .15; }
.ds-ef-nabiz { animation: ds-nabiz 2.6s ease-in-out infinite alternate; }
@keyframes ds-nabiz { from { filter: var(--golge) drop-shadow(0 0 0 var(--parlak)) drop-shadow(0 0 0 var(--parlak)); } }
.ds-ef-isilti { -webkit-mask: linear-gradient(110deg, rgba(0,0,0,var(--sonuk)) 42%, #000 50%, rgba(0,0,0,var(--sonuk)) 58%) 100% 0 / 300% 100%; mask: linear-gradient(110deg, rgba(0,0,0,var(--sonuk)) 42%, #000 50%, rgba(0,0,0,var(--sonuk)) 58%) 100% 0 / 300% 100%; animation: ds-isilti 4s linear infinite; }
@keyframes ds-isilti { 70%, to { -webkit-mask-position: 0 0; mask-position: 0 0; } }
.ds-ef-titreme { animation: ds-titreme 5s steps(1) infinite; }
@keyframes ds-titreme { 0%, 100% { opacity: 1; } 41% { opacity: .35; } 42% { opacity: 1; } 43.5% { opacity: .2; } 45% { opacity: .9; } 46% { opacity: .4; } 47% { opacity: 1; } 78% { opacity: .55; } 79% { opacity: 1; } }
.ds-ef-gokkusagi { animation: ds-gokkusagi 12s linear infinite; }
@keyframes ds-gokkusagi { 0%, 100% { color: #ff5c5c; } 17% { color: #ffb84d; } 33% { color: #f4f45a; } 50% { color: #5cf08a; } 67% { color: #57b8ff; } 83% { color: #c07bff; } }
.ds-yildizlar { position: absolute; inset: -.1em; pointer-events: none; color: var(--yildiz); }
.ds-yildizlar u { position: absolute; width: max(.16em, 5px); aspect-ratio: 1; margin: -.08em; background: currentColor; clip-path: polygon(50% 0, 58% 42%, 100% 50%, 58% 58%, 50% 100%, 42% 58%, 0 50%, 42% 42%); transform: scale(0); animation: ds-yildiz 2.8s ease-in-out infinite; }
@keyframes ds-yildiz { 0%, 60%, 100% { transform: scale(0) rotate(0); } 30% { transform: scale(var(--b)) rotate(90deg); } }

.ds-flip { display: flex; gap: .14em; }
.ds-kart { position: relative; height: 1.5em; line-height: 1.5em; min-width: 1.6em; padding: 0 .2em; perspective: 5em; }
.ds-kart em { visibility: hidden; font-style: normal; }
.ds-kart i { position: absolute; left: 0; right: 0; height: 50%; overflow: hidden; background: var(--kart); font-style: normal; backface-visibility: hidden; }
.ds-kart s { position: absolute; left: 0; right: 0; height: 200%; text-decoration: none; }
.ds-kart .u { top: 0; border-radius: .14em .14em 0 0; transform-origin: 50% 100%; box-shadow: inset 0 -.012em #000b; }
.ds-kart .a { bottom: 0; border-radius: 0 0 .14em .14em; transform-origin: 50% 0; background-image: linear-gradient(#0005, #0000); }
.ds-kart .u s { top: 0; } .ds-kart .a s { bottom: 0; }
.ds-kart .u.k { animation: ds-katla .28s ease-in forwards; } .ds-kart .a.k { transform: rotateX(90deg); animation: ds-ac .28s .28s ease-out forwards; }
@keyframes ds-katla { to { transform: rotateX(-90deg); } } @keyframes ds-ac { to { transform: rotateX(0); } }

.ds-led, .ds-nixie, .ds-grup { display: flex; align-items: center; }
.ds-hane { width: .6em; height: 1em; margin: 0 .06em; } .ds-nokta { width: .22em; height: 1em; } .ds-led { transform: skewX(-5deg); }
.ds-led path, .ds-led circle { fill: currentColor; opacity: .09; } .ds-led .yanik { opacity: 1; }
.ds-ampuller { display: flex; gap: .1em; align-items: flex-start; } .ds-ampul { width: 1em; height: 1.65em; } .ds-iri .ds-ampul { width: 2.1em; height: 3.47em; }
.ds-ampul text { font-family: Bahnschrift, Arial, sans-serif; font-weight: 700; } .ds-ampul .hale { filter: blur(3px); opacity: .75; }
.ds-nixie { gap: .06em; } .ds-grup { gap: .06em; }
.ds-tup { position: relative; width: .82em; height: 1.36em; line-height: 1.42em; border-radius: .38em .38em .1em .1em; box-shadow: inset 0 0 0 .012em #fff4, inset .05em 0 .08em #fff2, inset 0 -.12em #111; background: linear-gradient(#2a1408aa, #120a06dd); font-family: "Segoe UI Light", "Segoe UI", sans-serif; }
.ds-tup u { position: absolute; inset: 0; text-decoration: none; opacity: .1; } .ds-tup b { position: relative; font-weight: 400; text-shadow: 0 0 .06em currentColor, 0 0 .22em currentColor; }
.ds-nixnokta { width: .1em; height: .1em; border-radius: 50%; background: currentColor; box-shadow: 0 0 .15em currentColor; }
.ds-analog { width: 3.2em; height: 3.2em; } .ds-analog > span { display: block; height: 100%; } .ds-analog svg > path { transform-origin: 100px 100px; }
.ds-analog .sn { stroke: var(--r2); } .ds-analog .gobek { fill: var(--r2); stroke: none; }
.ds-halka { position: relative; width: 3.4em; height: 3.4em; } .ds-halka > div { position: absolute; inset: 0; display: grid; place-content: center; } .ds-halka .dolan { stroke: var(--r2); }
.ds-ikisatir { line-height: .92; } .ds-yaziyla { font-size: .55em; line-height: 1.12; text-align: left; }
.ds-takvim { width: 4em; padding: 0; margin: 0; background: var(--kart); border-radius: .35em; overflow: hidden; line-height: 1.2; }
.ds-takvim .ust { background: var(--r2); font-size: .62em; line-height: 1.9; letter-spacing: .06em; } .ds-takvim .gun { font-size: 2.3em; line-height: 1.15; } .ds-takvim .alt { font-size: .56em; padding-bottom: .8em; opacity: .75; }
.ds-hafta { display: flex; gap: .3em; } .ds-hafta div { width: 1.7em; line-height: 1.7em; border-radius: 50%; opacity: .6; } .ds-hafta .bugun { background: currentColor; opacity: 1; } .ds-hafta .bugun::first-letter { color: var(--kart); }
.ds-buyukgun { display: flex; align-items: center; gap: .3em; text-align: left; } .ds-buyukgun .gun { font-size: 2.6em; line-height: 1; } .ds-buyukgun .yan { line-height: 1.25; }

.ds-muzik { display: flex; align-items: center; gap: .7em; text-align: left; }
.ds-muzik img { width: 3.4em; height: 3.4em; object-fit: cover; border-radius: calc(var(--kose) * 3.4em); background: #0006; }
.ds-muzik > div { width: calc(14em * var(--gx)); } .ds-muzik b, .ds-muzik div span { display: block; overflow: hidden; text-overflow: ellipsis; line-height: 1.35; font-weight: inherit; }
.ds-muzik div span { opacity: .75; font-size: .8em; }
.ds-m-dikey { flex-direction: column; text-align: center; } .ds-m-dikey img { width: calc(14em * var(--gx)); height: calc(14em * var(--gx)); border-radius: calc(var(--kose) * 14em * var(--gx)); } .ds-m-yazi img { display: none !important; }
.ds-zemin { margin: 0; padding: .8em; background: color-mix(in srgb, var(--kart) 70%, transparent); border-radius: calc(var(--kose) * 3.4em + .5em); }
.ds-metin { white-space: pre; min-width: .5em; min-height: 1.1em; }
.ds-resim img { display: block; height: 3em; width: auto; border-radius: calc(var(--kose) * 100%); }
.ds-ses { padding: 0; margin: 0; } .ds-ses canvas { display: block; }`;

// ---- öğe: kur → bicimle → yaz ----
function ogeKur(o) {
  const e = yeniEl("div", "ds-oge"), ic = yeniEl("div", "ds-ic " + (modeli(o).sinif || ""));
  modeli(o).kur?.(ic, o); e.append(ic);
  return e;
}

// Genişlik / yükseklik uzatması müzikte ve ses çubuğunda gerçek ölçüdür; ötekilerde yazıyı uzatır.
const gercekOlcu = o => o.tur === "cubuk" || o.tur === "muzik";

function ogeBicimle(e, o, em) {
  const ic = e.firstChild, m = modeli(o), s = e.style, p = o.guc / 100, isik = ["parlama", "nabiz", "titreme"].includes(o.efekt);
  s.fontSize = em + "px"; s.color = o.renk; s.opacity = o.gorunurluk / 100;
  s.fontFamily = `"${o.font}", "Segoe UI", sans-serif`; s.fontWeight = o.kalin ? 700 : 400; s.letterSpacing = m.yazi ? o.aralik / 100 + "em" : "";
  s.transform = `translate(-50%, -50%) rotate(${o.aci}deg)` + (gercekOlcu(o) ? "" : ` scale(${o.gx}, ${o.gy})`);
  for (const [k, v] of Object.entries({ r1: o.renk, r2: o.renk2, kart: o.kart, gx: o.gx, kose: (o.kose || 0) / 100, parlak: isik ? o.efektRenk : "transparent", yildiz: o.efektRenk, p: (isik ? p * .22 : 0) + "em",
                                        sonuk: 1 - p * .9, golge: o.golge ? "drop-shadow(0 .03em .09em #000b)" : "drop-shadow(0 0 0 #0000)" })) s.setProperty("--" + k, v);
  ic.style.textAlign = o.hiza || ""; s.zIndex = o.arkada ? 2 : 4;                    // 3: öndeki katman (cizim.js)
  e.classList.toggle("ds-oto", o.otoRenk !== "yok");
  ic.classList.toggle("ds-suz", o.golge || isik);
  ic.classList.toggle("ds-iki", !!(o.ikirenk && m.yazi && !m.kart && o.tur !== "muzik"));
  ic.classList.toggle("ds-zemin", !!o.zemin);
  for (const k of Object.keys(EFEKT)) ic.classList.toggle("ds-ef-" + k, k !== "yok" && k === o.efekt);
  const y = e.querySelector(".ds-yildizlar");
  if (o.efekt !== "yildiz") y?.remove();
  else if (!y) {
    const d = yeniEl("div", "ds-yildizlar");
    for (let i = 0; i < 14; i++) {                           // sabit ama dağınık yerler
      const u = yeniEl("u"); u.style.cssText = `left:${(i * 61.8 + 7) % 100}%;top:${(i * 37.3 + 11) % 100}%;animation-delay:${-(i * 1.37) % 2.8}s;--b:${.6 + i * 7 % 5 / 4}`; d.append(u);
    }
    e.append(d);
  }
  if (o.tur === "cubuk") {
    const c = ic.firstChild, [w, h] = o.model === "halka" ? [8, 8] : [12.8, 3], W = Math.max(8, Math.round(w * em * o.gx)), H = Math.max(8, Math.round(h * em * o.gy));
    c.style.width = W + "px"; c.style.height = H + "px";
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    c._bos = false;
  }
}

function ogeYaz(e, o, an, sarki) {
  const ic = e.firstChild;
  if (o.tur === "muzik") {
    const { ad, sanatci, kapak } = sarki, img = ic.querySelector("img");
    e.style.visibility = ad ? "" : "hidden";                 // çalan bir şey yoksa kart görünmez
    ic.querySelector("b").textContent = ad || ""; ic.querySelector("div span").textContent = sanatci || "";
    img.style.display = kapak ? "" : "none";
    if (kapak && img.src !== kapak) img.src = kapak;
  } else if (o.tur !== "cubuk") {
    modeli(o).yaz?.(ic, o, an);
    ic.classList.toggle("ds-son", !!o.yanson && an.getSeconds() % 2 === 1);
  }
}

// ---- ses ----
// ses: 128 değer (64 sol, 64 sağ; 1'i aşabilir) -> o.sayi çubuk (0..1). simetri: bas ortada, sol ve sağ kanal iki yanda.
function sesBol(ses, o) {
  const n = o.sayi, N = o.simetri ? Math.ceil(n / 2) : n, k = o.duyar / 100;
  const al = (j, kanallar) => {
    let v = 0;
    const bas = Math.floor(j * 64 / N), son = Math.max(bas + 1, Math.floor((j + 1) * 64 / N));
    for (let i = bas; i < son; i++) for (const c of kanallar) v = Math.max(v, ses[i + c] || 0);
    return Math.min(1, v * k);
  };
  if (!o.simetri) return Array.from({ length: n }, (_, j) => al(j, [0, 64]));
  return Array.from({ length: n }, (_, j) => j < n / 2 ? al(Math.ceil(n / 2) - 1 - j, [0]) : al(j - Math.floor(n / 2), [64]));
}

function sesCiz(e, o, ses) {
  const c = e.querySelector("canvas"), x = c.getContext("2d"), W = c.width, H = c.height, hedef = sesBol(ses, o), n = hedef.length;
  const v = c._v?.length === n ? c._v : new Array(n).fill(0), yavas = o.yumusak / 100 * .92;
  let enCok = 0;
  for (let i = 0; i < n; i++) { v[i] = hedef[i] > v[i] ? v[i] + (hedef[i] - v[i]) * (1 - yavas * .6) : v[i] * yavas + hedef[i] * (1 - yavas); enCok = Math.max(enCok, v[i]); }
  c._v = v;
  if (enCok < .002 && c._bos) return;                        // sessizken yeniden çizmez
  c._bos = enCok < .002;
  const renk = getComputedStyle(c).color, adim = W / n, gen = Math.max(1, adim * (1 - o.bosluk / 100)), kose = w => w / 2 * o.kose / 100, enAz = Math.max(2, H * .02);
  x.clearRect(0, 0, W, H); x.fillStyle = x.strokeStyle = renk;
  if (o.ikirenk) { const g = x.createLinearGradient(0, H, 0, 0); g.addColorStop(0, renk); g.addColorStop(1, o.renk2); x.fillStyle = x.strokeStyle = g; }
  const kutu = (X, Y, w, h) => { x.beginPath(); x.roundRect(X, Y, w, h, Math.min(kose(w), h / 2)); x.fill(); };
  if (o.model === "halka") {
    const r = Math.min(W, H) * .3, uz = Math.min(W, H) * .2, w = Math.max(1, 2 * Math.PI * r / n * (1 - o.bosluk / 100));
    for (let i = 0; i < n; i++) {
      const a = i / n * 2 * Math.PI + (o.simetri ? Math.PI / 2 : -Math.PI / 2);
      x.setTransform(W / Math.min(W, H) * Math.cos(a), H / Math.min(W, H) * Math.sin(a), -Math.sin(a), Math.cos(a), W / 2, H / 2);
      kutu(r, -w / 2, Math.max(enAz, v[i] * uz), w);
    }
    x.setTransform(1, 0, 0, 1, 0, 0);
  } else if (o.model === "dalga") {
    const Y = i => H - 2 - v[i] * (H - 4), X = i => i / (n - 1) * W;
    x.beginPath(); x.moveTo(0, Y(0));
    for (let i = 1; i < n; i++) x.quadraticCurveTo(X(i - 1), Y(i - 1), (X(i - 1) + X(i)) / 2, (Y(i - 1) + Y(i)) / 2);
    x.lineTo(W, Y(n - 1)); x.lineWidth = Math.max(2, H * .025); x.lineJoin = "round"; x.stroke();
    x.lineTo(W, H); x.lineTo(0, H); x.globalAlpha = .3; x.fill(); x.globalAlpha = 1;
  } else for (let i = 0; i < n; i++) {
    const X = i * adim + (adim - gen) / 2, h = Math.max(enAz, v[i] * H);
    if (o.model === "ayna") kutu(X, (H - h) / 2, gen, h);
    else if (o.model === "nokta") { const g = Math.min(gen, H / 4); kutu(X + (gen - g) / 2, (H - g) * (1 - v[i]), g, g); }
    else if (o.model === "blok") {
      const K = 14, bh = H / K;
      for (let b = 0; b < K; b++) { x.globalAlpha = b < Math.max(1, Math.round(v[i] * K)) ? 1 : .1; kutu(X, H - (b + 1) * bh + bh * .12, gen, bh * .76); }
      x.globalAlpha = 1;
    } else kutu(X, H - h, gen, h);
  }
}
