// Hava efektleri: kar, yağmur, dolu, fırtına, yaprak, kum, kutup ışığı… (liste HAVA'da). Taneler şablon biriminde tek bir alandadır; her ekran kendi payını çizer,
// böylece efekt ekranlar arasında bölünmez. Bir tanenin yeri yalnızca sırasına ve geçen süreye bağlıdır (saklanan durum yok).

const HAVA_ILK = { tur: "yok", yogunluk: 50, hiz: 50, boyut: 50, renk: "#ffffff", onde: false, kare: 60, sehir: "" };       // sehir: gerçek hava ve hava öğesi (gercek-hava.js)
const HAVA = {                                               // adet: 1920×1080'lik alanda, yoğunluk 50 iken
  yok: { ad: "Yok", renk: "#ffffff" },
  gercek: { ad: "Gerçek hava", renk: "#ffffff" },             // çizilmez: gercekHava onu dışarıdaki havanın efektine çevirir
  kar: { ad: "Kar", renk: "#ffffff", adet: 260 },
  yagmur: { ad: "Yağmur", renk: "#b9d4ff", adet: 420 },
  ates: { ad: "Ateş böcekleri", renk: "#ffe27a", adet: 45 },
  yildiz: { ad: "Yıldızlar", renk: "#ffffff", adet: 240 },
  sis: { ad: "Sis", renk: "#dfe6f0", adet: 9 },
  yaprak: { ad: "Kiraz çiçeği yaprakları", renk: "#ffb7cf", adet: 90 },
  kivilcim: { ad: "Kıvılcımlar", renk: "#ff8a3d", adet: 130 },
  kabarcik: { ad: "Kabarcıklar", renk: "#bfe6ff", adet: 45 },
  kayan: { ad: "Kayan yıldızlar", renk: "#ffffff", adet: 14 },
  firtina: { ad: "Şimşekli fırtına", renk: "#b9d4ff", adet: 480 },
  cam: { ad: "Camda yağmur damlaları", renk: "#dcebff", adet: 190 },
  dolu: { ad: "Dolu", renk: "#eaf4ff", adet: 120 },
  kristal: { ad: "Kar kristalleri", renk: "#e6f3ff", adet: 80 },
  kum: { ad: "Kum fırtınası", renk: "#d9a866", adet: 330 },
  guz: { ad: "Sonbahar yaprakları", renk: "#e07b2a", adet: 55 },
  hindiba: { ad: "Karahindiba tohumları", renk: "#ffffff", adet: 34 },
  aurora: { ad: "Kutup ışığı", renk: "#3dffa2", adet: 150, isik: 1 },             // isik: üst üste binince parlar
  gunisigi: { ad: "Güneş huzmeleri", renk: "#ffe2a8", adet: 16, isik: 1 },
  konfeti: { ad: "Konfeti", renk: "#ff4d6d", adet: 130 },
};
// Çizilecek hava: "Gerçek hava" seçiliyse şehrin şu anki havasına uyan efekt; hava açıksa, bilinmiyorsa ya da bilgi çok eskiyse efekt yok.
function gercekHava(h) {
  if (h.tur !== "gercek") return h;
  const s = havaSimdi(h.sehir), tur = s ? havaKodu(s.kod)[0] : "yok";
  return { ...h, tur, renk: h.renk === HAVA.gercek.renk ? HAVA[tur].renk : h.renk };       // renk elle seçilmediyse efektin kendi rengi
}
const rast = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
const mod = (a, b) => (a % b + b) % b;

// i. tanenin T anındaki yeri. B: alan, u: birim (1080 satırlık ekranda 1). g: büyüklük çarpanı.
// r: yarıçap (yağmurda çizginin boyu), a: görünürlük, aci: dönüklük, yassi: enine göre boyu. m: tane alanın öbür ucuna ancak bütünüyle görünmezken geçer.
function havaTane(tur, i, T, B, u, g = 1) {
  if (tur === "firtina") tur = "yagmur";
  const z = .35 + .65 * rast(i, 3), m = ({ kar: 7, yagmur: 60, ates: 22, yildiz: 4, sis: 1300, yaprak: 16, kivilcim: 8, kabarcik: 26, dolu: 34, kristal: 24, kum: i % 20 ? 30 : 780, guz: 26, hindiba: 34, konfeti: 12 }[tur] || 0) * u * Math.max(1, g), W = B.w + 2 * m, H = B.h + 2 * m;
  const yer = (x, y) => ({ x: B.x - m + mod(x, W), y: B.y - m + mod(y, H) });
  if (tur === "kar") return { ...yer(rast(i, 1) * W + (Math.sin(T * (.4 + z * .5) + i) * 34 + T * 9) * z * u, rast(i, 2) * H + T * 75 * z * u), r: (1.5 + 5 * z * z) * u, a: .3 + .65 * z };
  if (tur === "yagmur") {
    const d = rast(i, 2) * H + T * 1250 * z * u;
    return { ...yer(rast(i + Math.floor(d / H) * 977, 1) * W - mod(d, H) * .12, d), r: (14 + 34 * z) * u, a: .15 + .45 * z, z };
  }
  if (tur === "ates") return { ...yer(rast(i, 1) * W + (Math.sin(T * .31 + i) * 90 + Math.sin(T * .17 + i * 2.3) * 140) * u, rast(i, 2) * H + (Math.cos(T * .23 + i * 1.7) * 80 + Math.sin(T * .4 + i) * 40) * u),
                               r: (9 + 12 * z) * u, a: Math.max(0, Math.sin(T * (.5 + rast(i, 4)) + i * 2.1)) ** 1.5 };
  if (tur === "yildiz") return { ...yer(rast(i, 1) * W, rast(i, 2) * H), r: (1 + 3 * z ** 3) * u, a: z * (.3 + .7 * (.5 + .5 * Math.sin(T * (.7 + 1.8 * rast(i, 4)) + i * 1.3))) };
  if (tur === "yaprak") return { ...yer(rast(i, 1) * W + (Math.sin(T * (.5 + z * .4) + i) * 60 + T * 38) * z * u, rast(i, 2) * H + T * 62 * z * u),
                                 r: (5 + 9 * z) * u, a: .45 + .5 * z, aci: i + T * (rast(i, 4) - .5) * 2.4, yassi: .55 + .25 * Math.sin(T * (1 + z) + i * 1.7) };
  if (tur === "kivilcim") return { ...yer(rast(i, 1) * W + (Math.sin(T * (.8 + z) + i) * 30 + T * 12) * z * u, rast(i, 2) * H - T * 120 * z * u),
                                   r: (2 + 5 * z * z) * u, a: z * (.45 + .55 * Math.sin(T * (3 + 4 * rast(i, 4)) + i * 2.1) ** 2) };
  if (tur === "kabarcik") return { ...yer(rast(i, 1) * W + Math.sin(T * (.5 + z * .4) + i) * 26 * u, rast(i, 2) * H - T * 48 * z * u), r: (6 + 18 * rast(i, 4)) * u, a: .25 + .45 * z };
  if (tur === "kayan") {                                     // her biri kendi süresinin yalnızca başında görünür, sonra başka yerden geçer
    const d = T * (.06 + .06 * rast(i, 4)) + rast(i, 5), n = Math.floor(d), f = Math.min(1, (d - n) / .12);
    return { x: B.x + rast(i + n * 977, 1) * B.w + f * 620 * u, y: B.y + rast(i + n * 977, 2) * B.h * .6 + f * 310 * u, r: (70 + 90 * z) * u, a: Math.sin(Math.PI * f) * z, aci: .4636, yassi: .018 };
  }
  if (tur === "dolu") return { ...yer(rast(i, 1) * W - T * 210 * z * u, rast(i, 2) * H + T * 1150 * z * u), r: (12 + 20 * z * z) * u, a: .45 + .5 * z, aci: 1.7514 };
  if (tur === "kristal") return { ...yer(rast(i, 1) * W + (Math.sin(T * (.3 + z * .3) + i) * 46 + T * 7) * z * u, rast(i, 2) * H + T * 42 * z * u), r: (5 + 17 * z * z) * u, a: .3 + .65 * z, aci: i + T * (rast(i, 4) - .5) * .9, s: i % 3 };
  if (tur === "kum") {                                       // yirmide biri toz bulutu, gerisi savrulan kum
    const bulut = i % 20 === 0, eser = T * (bulut ? 240 : 900 * z) + Math.sin(T * .7) * 90 * z;
    return { ...yer(rast(i, 1) * W + eser * u, rast(i, 2) * H + (T * (bulut ? 6 : 70 * z) + Math.sin(T * 1.3 + i) * 16) * u), ...(bulut ? { r: (520 + 240 * rast(i, 4)) * u, a: .32 + .08 * Math.sin(T * .5 + i), yassi: .42, s: 1 } : { r: (8 + 20 * z) * u, a: .25 + .7 * z * z, aci: .078, yassi: .11, s: 0 }) };
  }
  if (tur === "guz") return { ...yer(rast(i, 1) * W + (Math.sin(T * (.6 + z * .4) + i) * 85 + T * 46) * z * u, rast(i, 2) * H + (T * 74 + Math.cos(T * (1.2 + z * .8) + i * 2) * 14) * z * u),
                              r: (9 + 16 * z) * u, a: .6 + .4 * z, aci: i + Math.sin(T * (.6 + z * .4) + i) * 1.1 + T * (rast(i, 4) - .5) * 1.4, yassi: .3 + .7 * Math.abs(Math.cos(T * (.7 + z * .6) + i * 1.7)), s: i % 6 };
  if (tur === "hindiba") return { ...yer(rast(i, 1) * W + (T * 30 + Math.sin(T * .4 + i) * 50) * z * u, rast(i, 2) * H + (Math.sin(T * .55 + i * 2) * 36 - T * 9) * z * u), r: (12 + 20 * z) * u, a: .35 + .6 * z, aci: .35 + .3 * Math.sin(T * .7 + i * 1.3) };
  if (tur === "konfeti") return { ...yer(rast(i, 1) * W + (Math.sin(T * (1 + z) + i) * 34 + T * 8) * z * u, rast(i, 2) * H + T * 115 * z * u), r: (4 + 6 * z) * u, a: .7 + .3 * z, aci: i + T * (rast(i, 4) - .5) * 4, yassi: .12 + .55 * Math.abs(Math.cos(T * (1.6 + 1.6 * z) + i * 1.7)), s: i % 6 };
  if (tur === "cam") {                                       // her damla bir süre durur, silinip başka yerde belirir; dokuzda biri iz bırakarak akar
    const akan = i % 9 === 0, d = T * (akan ? .05 + .06 * rast(i, 4) : .025 + .035 * rast(i, 4)) + rast(i, 5), n = Math.floor(d), f = d - n, x = B.x + rast(i + n * 977, 1) * B.w;
    if (akan) return { x: x + Math.sin(f * 13 + i) * 7 * u, y: B.y + B.h * (f + .021 * Math.sin(f * 44 + i)) * .98, r: (7 + 6 * z) * u, a: Math.min(1, f * 14, (1 - f) * 14) * .95, yassi: 8, s: 1 };
    return { x, y: B.y + rast(i + n * 977, 2) * B.h, r: (3 + 15 * rast(i, 6) ** 3) * u * (.6 + .4 * Math.min(1, f * 5)), a: Math.min(1, f * 25, (1 - f) * 8) * .95, yassi: 1.12, s: 0 };
  }
  if (tur === "aurora") {                                    // dikey ışık şeritleri altın oranla dağılır: her sayıda perde kesintisiz kalır
    const p = i % 3, x = Math.floor(i / 3) * .6180339887 + p * .37, f = x - Math.floor(x), g = f * B.w / (1920 * u) * 6.283;
    return { x: B.x + f * B.w, y: B.y + B.h * (.24 + .09 * p) + (Math.sin(g * .8 + T * .16 + p * 2.1) * 95 + Math.sin(g * 2.3 - T * .23 + p) * 34) * u, r: (42 + 16 * rast(i, 4)) * u, yassi: 5.6,
             a: (.13 + .11 * Math.sin(g * 1.7 + T * .5 + p * 1.9) + .07 * Math.sin(g * 5.1 - T * .8 + i % 5)) * (1 - p * .22) + .07, s: p };
  }
  if (tur === "gunisigi") {                                  // sol üstten yayılan ışık
    const x = i * .6180339887, f = x - Math.floor(x);
    return { x: B.x + (f * 1.25 - .05) * B.w, y: B.y + B.h * .38, r: B.h * .72, a: Math.max(0, .2 + .16 * Math.sin(T * (.18 + .2 * rast(i, 4)) + i * 2.4)), aci: 1.93 + .1 * Math.sin(i * 5.3) + .02 * Math.sin(T * .15 + i), yassi: .07 + .13 * rast(i, 6) };
  }
  return { ...yer(rast(i, 1) * W + T * (18 + 26 * z) * u, rast(i, 2) * H), r: (330 + 260 * z) * u, a: .16 + .07 * Math.sin(T * .2 + i) };
}
function havaAdet(h, B, u) { return Math.min(4000, Math.round(HAVA[h.tur].adet * h.yogunluk / 50 * B.w * B.h / (1920 * 1080 * u * u))); }

// Şimşek: süre pencerelerinin her birinde bir kez, rastgele bir anda çakar (saniyede en çok birkaç parlama).
function simsek(T) { const n = Math.floor(T / 4.5), f = T - n * 4.5 - rast(n, 9) * 3.4; return f < 0 || f > .75 ? null : { n, g: f < .1 ? 1 : f < .17 ? .25 : Math.max(0, 1 - (f - .17) / .58) ** 1.6 * .85 }; }
function simsekYolu(n, B, u) {                               // ana kol ve iki dal: [[x, y], …]
  const kol = (x, y, son, k, yon) => { const L = [[x, y]]; for (let i = 1; y < son; i++) { x += ((rast(n * 31 + i, k) - .5) * 105 + yon) * u; y += (24 + 34 * rast(n * 31 + i, k + 1)) * u; L.push([x, y]); } return L; };
  const ana = kol(B.x + B.w * (.08 + .84 * rast(n, 10)), B.y - 10 * u, B.y + B.h * (.5 + .35 * rast(n, 11)), 12, 0), dal = (o, k, yon) => { const [x, y] = ana[Math.floor(ana.length * o)]; return kol(x, y, y + 210 * u, k, yon); };
  return [ana, dal(.3, 14, 34), dal(.55, 16, -34)];
}

// Taneye özgü şekiller: her biri bir ya da birkaç küçük tuval verir (havaTane'nin s'si hangisi olduğunu seçer).
const sekilCiz = (ciz, ton = 0, w = 128, h = 128) => { const c = yeniEl("canvas"), x = c.getContext("2d"); c.width = w; c.height = h; if (ton) x.filter = `hue-rotate(${ton}deg)`; ciz(x); return c; };
const gecis = (g, ...d) => { d.forEach(([o, r]) => g.addColorStop(o, r)); return g; };
const kristalCiz = (renk, dal) => x => {
  x.strokeStyle = renk; x.lineCap = "round"; x.translate(64, 64);
  for (let k = 0; k < 6; k++) { x.beginPath(); x.lineWidth = 5; x.moveTo(0, 0); x.lineTo(0, -56); for (const [y, u] of dal) for (const s of [-1, 1]) { x.moveTo(0, -y); x.lineTo(s * u * .87, -y - u * .5); } x.stroke(); x.rotate(Math.PI / 3); }
};
const mese = [[0, 58], [6, 34], [30, 30], [22, 16], [48, 4], [32, -8], [38, -30], [17, -24], [0, -58]];
const YAPRAK = [x => { x.moveTo(0, -56); x.bezierCurveTo(40, -30, 40, 16, 0, 42); x.bezierCurveTo(-40, 16, -40, -30, 0, -56); },
  x => { x.moveTo(...mese[0]); for (const [a, b] of mese) x.lineTo(a, b); for (const [a, b] of mese.slice(0, -1).reverse()) x.lineTo(-a, b); x.closePath(); }];
const yaprakCiz = (renk, yol) => x => {
  x.translate(64, 64); x.fillStyle = x.strokeStyle = renk; x.lineJoin = "round"; x.lineWidth = 4; x.beginPath(); yol(x); x.fill(); x.stroke();
  x.strokeStyle = "#0004"; x.lineWidth = 3; x.lineCap = "round"; x.beginPath(); x.moveTo(0, -44); x.lineTo(0, 60); for (const y of [-22, -2, 18]) for (const s of [-1, 1]) { x.moveTo(0, y); x.lineTo(s * 18, y - 13); } x.stroke();
};
const damlaCiz = (renk, x, y, r) => c => {                   // kırılan ışık: üstü koyu, altı ve sol üst noktası parlak
  c.beginPath(); c.arc(x, y, r, 0, 7); c.fillStyle = gecis(c.createLinearGradient(0, y - r, 0, y + r), [0, "#0a0f1a66"], [.45, renk + "22"], [1, renk + "cc"]); c.fill();
  c.lineWidth = r * .07; c.strokeStyle = renk + "88"; c.stroke(); c.beginPath(); c.ellipse(x - r * .34, y - r * .42, r * .2, r * .13, -.7, 0, 7); c.fillStyle = "#ffffffdd"; c.fill();
};
const SEKIL = {
  dolu: r => [sekilCiz(x => {
    x.fillStyle = gecis(x.createLinearGradient(0, 0, 100, 0), [0, r + "00"], [1, r + "70"]); x.beginPath(); x.moveTo(0, 64); x.lineTo(104, 46); x.lineTo(104, 82); x.fill();
    x.fillStyle = gecis(x.createRadialGradient(100, 57, 2, 104, 64, 20), [0, "#ffffff"], [.5, r], [1, r + "aa"]); x.beginPath(); x.arc(104, 64, 20, 0, 7); x.fill();
  })],
  kristal: r => [[[20, 16], [38, 14]], [[30, 24]], [[14, 12], [28, 18], [44, 10]]].map(dal => sekilCiz(kristalCiz(r, dal))),
  guz: r => [0, -18, 16].flatMap(t => YAPRAK.map(y => sekilCiz(yaprakCiz(r, y), t))),
  hindiba: r => [sekilCiz(x => {
    x.strokeStyle = r; x.fillStyle = r; x.lineCap = "round"; x.lineWidth = 1.8; x.beginPath();
    for (let k = -6; k <= 6; k++) { const a = k * .2; x.moveTo(64, 62); x.lineTo(64 + Math.sin(a) * 54, 62 - Math.cos(a) * 54); } x.stroke();
    for (let k = -6; k <= 6; k++) { const a = k * .2; x.beginPath(); x.arc(64 + Math.sin(a) * 54, 62 - Math.cos(a) * 54, 2.6, 0, 7); x.fill(); }
    x.lineWidth = 2.4; x.beginPath(); x.moveTo(64, 62); x.lineTo(64, 106); x.stroke(); x.beginPath(); x.ellipse(64, 114, 4.5, 11, 0, 0, 7); x.fill();
  })],
  konfeti: r => [0, 55, 110, 170, 220, 285].map(t => sekilCiz(x => { x.fillStyle = r; x.fillRect(0, 0, 128, 128); }, t)),
  kum: r => [sekilCiz(x => { x.fillStyle = gecis(x.createRadialGradient(64, 64, 0, 64, 64, 64), [0, r], [.4, r + "99"], [1, r + "00"]); x.fillRect(0, 0, 128, 128); }),
    sekilCiz(x => { x.fillStyle = gecis(x.createRadialGradient(64, 64, 0, 64, 64, 64), [0, r], [.5, r + "66"], [1, r + "00"]); x.fillRect(0, 0, 128, 128); })],
  cam: r => [sekilCiz(damlaCiz(r, 64, 64, 58)), sekilCiz(x => {
    x.fillStyle = gecis(x.createLinearGradient(0, 0, 0, 480), [0, r + "00"], [1, r + "44"]); x.beginPath(); x.moveTo(26, 0); x.lineTo(38, 0); x.lineTo(50, 482); x.lineTo(14, 482); x.fill(); damlaCiz(r, 32, 480, 29)(x);
  }, 0, 64, 512)],
  aurora: r => [0, 28, 95].map(t => sekilCiz(x => {          // altı parlak ve keskin, yukarı doğru söner; yanları yumuşak
    x.fillStyle = gecis(x.createLinearGradient(0, 0, 0, 256), [0, r + "00"], [.45, r + "40"], [.86, r], [.93, r + "90"], [1, r + "00"]); x.fillRect(0, 0, 64, 256);
    x.filter = "none"; x.globalCompositeOperation = "destination-in"; x.fillStyle = gecis(x.createLinearGradient(0, 0, 64, 0), [0, "#0000"], [.5, "#000"], [1, "#0000"]); x.fillRect(0, 0, 64, 256);
  }, t, 64, 256)),
  gunisigi: r => [sekilCiz(x => {
    x.fillStyle = gecis(x.createLinearGradient(0, 0, 256, 0), [0, r], [.35, r + "99"], [1, r + "00"]); x.fillRect(0, 0, 256, 64);
    x.globalCompositeOperation = "destination-in"; x.fillStyle = gecis(x.createLinearGradient(0, 0, 0, 64), [0, "#0000"], [.3, "#0008"], [.5, "#000"], [.7, "#0008"], [1, "#0000"]); x.fillRect(0, 0, 256, 64);
  }, 0, 256, 64)],
};

class Hava {
  constructor() { this.T = 0; this.tuval = []; }

  // ayar: tasarımdaki hava. ekranlar: ekran kutuları, yerler: şablondaki yerleri, olculer: pikselleri.
  kur(ayar, ekranlar, yerler, olculer) {
    this.ayar = { ...ayar, renk: ayar.renk.slice(0, 7) }; this.yerler = yerler;      // rengin görünürlüğü çizime değil tuvalin bütününe uygulanır
    const acik = HAVA[ayar.tur]?.adet ? ekranlar : [];
    for (const c of this.tuval.splice(acik.length)) c.remove();
    acik.forEach((d, n) => {
      let c = this.tuval[n];
      if (c?.parentNode !== d) { c?.remove(); c = this.tuval[n] = yeniEl("canvas", "ds-hava"); d.append(c); }
      const { w, h } = olculer[n], q = Math.min(1, 1920 / Math.max(w, h)), W = Math.round(w * q), H = Math.round(h * q);    // 4K'da ekran kartı boşa yorulmasın
      if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
      c.style.zIndex = ayar.onde ? 5 : 1; c.style.opacity = parseInt(ayar.renk.slice(7) || "ff", 16) / 255; c._q = W / w;
    });
    this._basla();
  }

  dur(durdu) { this.durdu = durdu; if (!durdu && this.ayar) this._basla(); }
  _basla() { if (this.tuval.length && !this._akis && !this.durdu) { this._son = performance.now(); this._akis = requestAnimationFrame(an => this._adim(an)); } }

  _adim(an) {
    if (this.durdu || !this.tuval[0]?.isConnected) return void (this._akis = 0);
    this._akis = requestAnimationFrame(a => this._adim(a));
    const gecen = an - this._son;
    if (gecen < 840 / this.ayar.kare) return;                // 60'ta 14 ms: 144 Hz ekranda da en çok 60 kare
    this._son = an; this.T += Math.min(.1, gecen / 1000) * this.ayar.hiz / 50;
    this.ciz();
  }

  _leke(renk, sert, halka) {                                 // kenarı yumuşak daire (kabarcıkta halka); her tane bunun büyütülmüşüdür
    if (this._lekeAd === renk + sert + halka) return this._lekeC;
    const c = yeniEl("canvas"), x = c.getContext("2d"), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    c.width = c.height = 128;
    if (halka) { g.addColorStop(0, renk + "10"); g.addColorStop(.75, renk + "30"); g.addColorStop(.93, renk); }
    else { g.addColorStop(0, renk); if (sert) g.addColorStop(sert, renk + "cc"); else g.addColorStop(.5, renk + "55"); }
    g.addColorStop(1, renk + "00");
    x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    this._lekeAd = renk + sert + halka;
    return this._lekeC = c;
  }

  _sekiller(h) {                                             // renk ya da efekt değişince yeniden çizilir
    if (this._sekilAd !== h.tur + h.renk) { this._sekilAd = h.tur + h.renk; this._sekil = SEKIL[h.tur] ? SEKIL[h.tur](h.renk) : null; }
    return this._sekil;
  }

  _simsek(x, s, h, u) {
    const c = simsek(this.T);
    if (!c) return;
    x.globalAlpha = c.g * .16; x.fillStyle = h.renk; x.fillRect(s.x, s.y, s.w, s.h);
    x.lineJoin = x.lineCap = "round";
    for (const [kalin, a, renk] of [[22, .1, h.renk], [9, .28, h.renk], [2.6, 1, "#ffffff"]])
      simsekYolu(c.n, saran(this.yerler), u).forEach((L, i) => { x.globalAlpha = c.g * a * (i ? .6 : 1); x.strokeStyle = renk; x.lineWidth = kalin * u * h.boyut / 50 * (i ? .55 : 1); x.beginPath(); L.forEach(p => x.lineTo(...p)); x.stroke(); });
  }

  ciz() {
    const h = this.ayar, S = this.yerler, B = saran(S), u = Math.min(...S.map(s => Math.min(s.w, s.h))) / 1080, buyuk = h.boyut / 50, isik = HAVA[h.tur].isik ? (50 / Math.max(50, h.yogunluk)) ** .6 : 1, sis = h.tur === "sis";
    const taneler = Array.from({ length: havaAdet(h, B, u) }, (_, i) => havaTane(h.tur, i, this.T, B, u, buyuk));
    const sekiller = this._sekiller(h), leke = sekiller ? null : this._leke(h.renk, { kar: .45, yildiz: .3, ates: .12, yaprak: .85, kivilcim: .25, kayan: .1 }[h.tur] || 0, h.tur === "kabarcik");
    this.tuval.forEach((c, n) => {
      const x = c.getContext("2d"), s = S[n], k = s.k * c._q;
      x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); x.setTransform(k, 0, 0, k, -s.x * k, -s.y * k);
      const burada = (p, a, b) => p.x + a > s.x && p.x - a < s.x + s.w && p.y + b > s.y && p.y - b < s.y + s.h;
      x.globalCompositeOperation = HAVA[h.tur].isik ? "lighter" : "source-over";
      if (h.tur === "yagmur" || h.tur === "firtina") {
        if (h.tur === "firtina") this._simsek(x, s, h, u);
        x.strokeStyle = h.renk; x.lineCap = "round";
        for (let g = 0; g < 3; g++) {                        // üç derinlik: tek tek çizmekten çok daha ucuz
          x.beginPath(); x.lineWidth = (1 + g * .7) * u * buyuk; x.globalAlpha = .2 + g * .2;
          for (const p of taneler) if (Math.min(2, Math.floor((p.z - .35) / .65 * 3)) === g && burada(p, p.r, p.r)) { x.moveTo(p.x, p.y); x.lineTo(p.x + p.r * .12, p.y - p.r); }
          x.stroke();
        }
      } else for (const p of taneler) {
        const a = p.r * buyuk * (sis ? 2.2 : 1), b = p.r * buyuk * (sis ? .8 : p.yassi || 1);
        if (p.a < .01 || !burada(p, a, p.aci === undefined ? b : a)) continue;
        const resim = leke || sekiller[p.s || 0];
        x.globalAlpha = Math.min(1, p.a * isik);
        if (p.aci === undefined) { x.drawImage(resim, p.x - a, p.y - b, 2 * a, 2 * b); continue; }
        const C = Math.cos(p.aci) * k, Z = Math.sin(p.aci) * k;
        x.setTransform(C, Z, -Z, C, (p.x - s.x) * k, (p.y - s.y) * k); x.drawImage(resim, -a, -b, 2 * a, 2 * b);
      }
      x.globalAlpha = 1;
    });
  }
}
