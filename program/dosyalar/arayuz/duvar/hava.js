// Hava efektleri: kar, yağmur, ateş böceği, yıldız, sis, yaprak, kıvılcım, kabarcık, kayan yıldız. Taneler şablon biriminde tek bir alandadır; her ekran kendi payını çizer,
// böylece efekt ekranlar arasında bölünmez. Bir tanenin yeri yalnızca sırasına ve geçen süreye bağlıdır (saklanan durum yok).

const HAVA_ILK = { tur: "yok", yogunluk: 50, hiz: 50, boyut: 50, renk: "#ffffff", onde: false };
const HAVA = {                                               // adet: 1920×1080'lik alanda, yoğunluk 50 iken
  yok: { ad: "Yok", renk: "#ffffff" },
  kar: { ad: "Kar", renk: "#ffffff", adet: 260 },
  yagmur: { ad: "Yağmur", renk: "#b9d4ff", adet: 420 },
  ates: { ad: "Ateş böcekleri", renk: "#ffe27a", adet: 45 },
  yildiz: { ad: "Yıldızlar", renk: "#ffffff", adet: 240 },
  sis: { ad: "Sis", renk: "#dfe6f0", adet: 9 },
  yaprak: { ad: "Kiraz çiçeği yaprakları", renk: "#ffb7cf", adet: 90 },
  kivilcim: { ad: "Kıvılcımlar", renk: "#ff8a3d", adet: 130 },
  kabarcik: { ad: "Kabarcıklar", renk: "#bfe6ff", adet: 45 },
  kayan: { ad: "Kayan yıldızlar", renk: "#ffffff", adet: 14 },
};
const rast = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); };
const mod = (a, b) => (a % b + b) % b;

// i. tanenin T anındaki yeri. B: alan, u: birim (1080 satırlık ekranda 1). g: büyüklük çarpanı.
// r: yarıçap (yağmurda çizginin boyu), a: görünürlük, aci: dönüklük, yassi: enine göre boyu. m: tane alanın öbür ucuna ancak bütünüyle görünmezken geçer.
function havaTane(tur, i, T, B, u, g = 1) {
  const z = .35 + .65 * rast(i, 3), m = { kar: 7, yagmur: 60, ates: 22, yildiz: 4, sis: 1300, yaprak: 16, kivilcim: 8, kabarcik: 26, kayan: 0 }[tur] * u * Math.max(1, g), W = B.w + 2 * m, H = B.h + 2 * m;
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
  return { ...yer(rast(i, 1) * W + T * (18 + 26 * z) * u, rast(i, 2) * H), r: (330 + 260 * z) * u, a: .16 + .07 * Math.sin(T * .2 + i) };
}
function havaAdet(h, B, u) { return Math.min(4000, Math.round(HAVA[h.tur].adet * h.yogunluk / 50 * B.w * B.h / (1920 * 1080 * u * u))); }

class Hava {
  constructor() { this.T = 0; this.tuval = []; }

  // ayar: tasarımdaki hava. ekranlar: ekran kutuları, yerler: şablondaki yerleri, olculer: pikselleri.
  kur(ayar, ekranlar, yerler, olculer) {
    this.ayar = ayar; this.yerler = yerler;
    const acik = HAVA[ayar.tur]?.adet ? ekranlar : [];
    for (const c of this.tuval.splice(acik.length)) c.remove();
    acik.forEach((d, n) => {
      let c = this.tuval[n];
      if (c?.parentNode !== d) { c?.remove(); c = this.tuval[n] = yeniEl("canvas", "ds-hava"); d.append(c); }
      const { w, h } = olculer[n], q = Math.min(1, 1920 / Math.max(w, h)), W = Math.round(w * q), H = Math.round(h * q);    // 4K'da ekran kartı boşa yorulmasın
      if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
      c.style.zIndex = ayar.onde ? 5 : 1; c._q = W / w;
    });
    this._basla();
  }

  dur(durdu) { this.durdu = durdu; if (!durdu && this.ayar) this._basla(); }
  _basla() { if (this.tuval.length && !this._akis && !this.durdu) { this._son = performance.now(); this._akis = requestAnimationFrame(an => this._adim(an)); } }

  _adim(an) {
    if (this.durdu || !this.tuval[0]?.isConnected) return void (this._akis = 0);
    this._akis = requestAnimationFrame(a => this._adim(a));
    const gecen = an - this._son;
    if (gecen < 14) return;                                  // 144 Hz ekranda da en çok 60 kare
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

  ciz() {
    const h = this.ayar, S = this.yerler, B = saran(S), u = Math.min(...S.map(s => Math.min(s.w, s.h))) / 1080, buyuk = h.boyut / 50, sis = h.tur === "sis";
    const taneler = Array.from({ length: havaAdet(h, B, u) }, (_, i) => havaTane(h.tur, i, this.T, B, u, buyuk));
    const leke = this._leke(h.renk, { kar: .45, yildiz: .3, ates: .12, yaprak: .85, kivilcim: .25, kayan: .1 }[h.tur] || 0, h.tur === "kabarcik");
    this.tuval.forEach((c, n) => {
      const x = c.getContext("2d"), s = S[n], k = s.k * c._q;
      x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, c.width, c.height); x.setTransform(k, 0, 0, k, -s.x * k, -s.y * k);
      const burada = (p, a, b) => p.x + a > s.x && p.x - a < s.x + s.w && p.y + b > s.y && p.y - b < s.y + s.h;
      if (h.tur === "yagmur") {
        x.strokeStyle = h.renk; x.lineCap = "round";
        for (let g = 0; g < 3; g++) {                        // üç derinlik: tek tek çizmekten çok daha ucuz
          x.beginPath(); x.lineWidth = (1 + g * .7) * u * buyuk; x.globalAlpha = .2 + g * .2;
          for (const p of taneler) if (Math.min(2, Math.floor((p.z - .35) / .65 * 3)) === g && burada(p, p.r, p.r)) { x.moveTo(p.x, p.y); x.lineTo(p.x + p.r * .12, p.y - p.r); }
          x.stroke();
        }
      } else for (const p of taneler) {
        const a = p.r * buyuk * (sis ? 2.2 : 1), b = p.r * buyuk * (sis ? .8 : p.yassi || 1);
        if (p.a < .01 || !burada(p, a, p.aci === undefined ? b : a)) continue;
        x.globalAlpha = Math.min(1, p.a);
        if (p.aci === undefined) { x.drawImage(leke, p.x - a, p.y - b, 2 * a, 2 * b); continue; }
        const C = Math.cos(p.aci) * k, Z = Math.sin(p.aci) * k;
        x.setTransform(C, Z, -Z, C, (p.x - s.x) * k, (p.y - s.y) * k); x.drawImage(leke, -a, -b, 2 * a, 2 * b);
      }
      x.globalAlpha = 1;
    });
  }
}
