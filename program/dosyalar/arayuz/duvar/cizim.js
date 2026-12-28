// Çizim motoru: aynı dosya hem editörde hem Wallpaper Engine'de çalışır (proje klasörüne kopyalanır). Saat vb. öğeler ogeler.js'te.
// Şablon birimi: birinci ekranın pikseli. Ekran ölçüsü sabit değildir, hepsi tasarımdaki ekran listesinden gelir.

const PARALLAX_EN_COK = 120;
const SUZGEC_ILK = { parlaklik: 100, kontrast: 100, doygunluk: 100, ton: 0, bulanik: 0, karart: 0 };
const ON_ILK = { buyuk: 100, sx: 0, sy: 0, kayma: 0 };
const parallaxPayi = t => t.parallaxAcik === false ? 0 : t.parallax;

// Ekranların şablondaki yeri: [{x, y, w, h, k}] (k: bir şablon biriminin o ekrandaki piksel karşılığı).
// hizala: ekranlar gerçek boyutlarıyla dizilir; görüntü bir ekrandan ötekine geçerken büyüyüp küçülmez.
function sablon(ekranlar, hizala) {
  if (!hizala || ekranlar.some(e => !e.yogunluk)) return ekranlar.map(e => ({ x: e.x, y: e.y, w: e.w, h: e.h, k: 1 }));
  const yer = [], ref = ekranlar[0];
  const koy = (i, x, y) => {
    const e = ekranlar[i], k = e.yogunluk / ref.yogunluk;
    yer[i] = { x, y, w: e.w / k, h: e.h / k, k };
  };
  koy(0, ref.x, ref.y);
  const sira = [0];
  // Değen kenar değmeye devam eder; kenar boyunca kayma oranı korunur.
  // shortcut: ızgara düzeninde (2x2, farklı boylar) ekranlar şablonda üst üste binebilir, öyle bir düzen gelirse çözücü yazılır
  while (sira.length) {
    const pi = sira.shift(), p = ekranlar[pi], P = yer[pi];
    ekranlar.forEach((e, i) => {
      if (yer[i]) return;
      const k = e.yogunluk / ref.yogunluk, w = e.w / k, h = e.h / k;
      const yatay = e.y < p.y + p.h && p.y < e.y + e.h, dikey = e.x < p.x + p.w && p.x < e.x + e.w;
      const ox = P.x + (e.x + e.w / 2 - p.x) / p.w * P.w - w / 2, oy = P.y + (e.y + e.h / 2 - p.y) / p.h * P.h - h / 2;
      if (yatay && e.x === p.x + p.w) koy(i, P.x + P.w, oy);
      else if (yatay && e.x + e.w === p.x) koy(i, P.x - w, oy);
      else if (dikey && e.y === p.y + p.h) koy(i, ox, P.y + P.h);
      else if (dikey && e.y + e.h === p.y) koy(i, ox, P.y - h);
      else return;
      sira.push(i);
    });
  }
  ekranlar.forEach((e, i) => { if (!yer[i]) koy(i, e.x, e.y); });       // hiçbir ekrana değmiyor
  return yer;
}

function saran(d) {
  const x = Math.min(...d.map(e => e.x)), y = Math.min(...d.map(e => e.y));
  return { x, y, w: Math.max(...d.map(e => e.x + e.w)) - x, h: Math.max(...d.map(e => e.y + e.h)) - y };
}

// Arka planın yeri; ekranları (ve parallax payını) her zaman tam örter. x / y / olcek yoksa ortalar.
function ortu(arka, en, boy, yerler, pay) {
  const B = saran(yerler), enAz = Math.max((B.w + 2 * pay) / en, (B.h + 2 * pay) / boy);
  const olcek = Math.max(arka.olcek || 0, enAz), w = en * olcek, h = boy * olcek;
  const sinir = (v, bas, uz, l) => Math.min(bas - pay, Math.max(bas + uz + pay - l, v ?? bas + (uz - l) / 2));
  return { x: sinir(arka.x, B.x, B.w, w), y: sinir(arka.y, B.y, B.h, h), olcek, enAz };
}

// Öndeki katman (şeffaf resim) arka planla aynı orandaysa tam üstüne oturur; değilse içine sığar, altta ortalanır.
// R: arka planın yeri. g: arka plandan fazla kaydığı pay; kenarda boşluk açılmasın diye o kadar büyür.
function onYer(on, en, boy, R, g) {
  const olcek = Math.min(R.w / en, R.h / boy) * on.buyuk / 100 * (1 + 2 * g / Math.min(R.w, R.h));
  return { x: R.x + (R.w - en * olcek) / 2 + on.sx / 100 * R.w, y: R.y + R.h + g - boy * olcek + on.sy / 100 * R.h, olcek };
}

const suzgecRenk = s => [["parlaklik", "brightness"], ["kontrast", "contrast"], ["doygunluk", "saturate"]].filter(([k]) => s[k] !== 100).map(([k, f]) => `${f}(${s[k]}%)`)
  .concat(s.ton ? [`hue-rotate(${s.ton}deg)`] : []).join(" ");

// Resmin en baskın iki canlı rengi, koyu zeminde okunacak açıklıkta. d: RGBA baytları. Renksiz resimde beyaz ve gri.
function palet(d) {
  const N = 24, kova = Array.from({ length: N }, () => 0);
  let toplam = 0;
  for (let i = 0; i < d.length; i += 4) {
    const [r, g, b] = [d[i], d[i + 1], d[i + 2]].map(v => v / 255), enCok = Math.max(r, g, b), c = enCok - Math.min(r, g, b);
    if (d[i + 3] < 128 || c < .05) continue;
    const t = enCok === r ? (g - b) / c + 6 : enCok === g ? (b - r) / c + 2 : (r - g) / c + 4;
    kova[Math.floor(t % 6 / 6 * N) % N] += c * c; toplam += c * c;
  }
  if (toplam < d.length / 4 * .0002) return ["#ffffff", "#c9ced6"];
  const hex = (ton, a) => "#" + [0, 8, 4].map(n => { const k = (n + ton * 12) % 12, y = .85 * Math.min(a, 1 - a); return Math.round((a - y * Math.max(-1, Math.min(k - 3, 9 - k, 1))) * 255).toString(16).padStart(2, "0"); }).join("");
  const bir = kova.indexOf(Math.max(...kova)), uzak = kova.map((v, i) => Math.min(Math.abs(i - bir), N - Math.abs(i - bir)) >= 3 ? v : 0), iki = uzak.indexOf(Math.max(...uzak));
  return [hex((bir + .5) / N, .68), uzak[iki] > kova[bir] * .12 ? hex((iki + .5) / N, .68) : hex((bir + .5) / N, .87)];
}
function resimPaleti(kaynak) {
  const c = yeniEl("canvas"), x = c.getContext("2d", { willReadFrequently: true });
  c.width = 64; c.height = 36; x.drawImage(kaynak, 0, 0, 64, 36);
  return palet(x.getImageData(0, 0, 64, 36).data);
}

// Bir ekranın içindeki sıra: arka plan, karartma 0, hava 1 (öndeyse 5), öğeler 2, öndeki katman 3, onun önündeki öğeler 4.
const BICIM = `
.ds-ekran { position: absolute; overflow: hidden; transform-origin: 0 0; background: #000; }
.ds-arka { position: absolute; left: 0; top: 0; transform-origin: 0 0; max-width: none; border: 0; pointer-events: none; will-change: transform; }
.ds-net, .ds-karart, .ds-hava { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
.ds-on { position: absolute; left: 0; top: 0; z-index: 3; transform-origin: 0 0; max-width: none; pointer-events: none; will-change: transform; }` + OGE_BICIM;

class Sahne {
  // kok: boş div. editor: ekranlar şablondaki yerlerinde; değilse gerçek piksel yerlerinde çizilir.
  constructor(kok, editor) {
    this.kok = kok; this.editor = editor; this.par = { x: 0, y: 0 }; this.hedef = { x: 0, y: 0 };
    this.sarki = {}; this.arkalar = []; this.onler = []; this.sonOlay = {}; this.hava = new Hava();
    document.head.append(yeniEl("style", "", BICIM));
    addEventListener("message", e => {                       // web duvar kağıdı açıldı: ayarlarını ve son şarkıyı ver
      const c = e.data?.duvarStudio === "hazir" && this.arkalar.find(a => a.e.contentWindow === e.source);
      if (!c) return;
      this._ilet({ ayar: this.webAyar() }, c);
      for (const [olay, veri] of Object.entries(this.sonOlay)) this._ilet({ olay, veri }, c);
    });
  }

  // Tasarımı ve arka planı yükler; dosya açılamazsa hata verir ve eldeki sahne bozulmaz.
  async yukle(tasarim, adres) {
    const tur = tasarim.arka.tur, video = tur === "video", web = tur === "web";
    const kaynak = web ? { adres } : document.createElement(video ? "video" : "img");
    if (!web) await new Promise((tamam, olmadi) => {
      if (this.editor) kaynak.crossOrigin = "anonymous";     // renkleri okunabilsin
      kaynak.onerror = () => olmadi(new Error("Arka plan açılamadı."));
      if (video) { kaynak.muted = kaynak.loop = kaynak.playsInline = true; kaynak.onloadeddata = tamam; }
      else kaynak.onload = tamam;
      kaynak.src = adres;
    });
    this.kaynak?.pause?.();
    this.kaynak = kaynak; this.video = video; this.web = web; this.t = tasarim; this.netYok = false;
    tasarim.suzgec = { ...SUZGEC_ILK, ...tasarim.suzgec }; tasarim.hava = { ...HAVA_ILK, ...tasarim.hava };
    tasarim.ogeler = tasarim.ogeler.map(o => ({ ...OGE_ILK[o.tur], ...o }));       // eski kayıtta olmayan ayarlar
    this.en = kaynak.videoWidth || kaynak.naturalWidth; this.boy = kaynak.videoHeight || kaynak.naturalHeight;
    this.kur();
    if (video) { kaynak.play(); this._kare(kaynak); }
  }

  // Tek video çözülür, her ekranın tuvaline kopyalanır (ekranlar aynı karede kalsın).
  _kare(v) {
    if (v !== this.kaynak) return;
    this._kareYaz();
    v.requestVideoFrameCallback(() => this._kare(v));
  }

  _kareYaz() {
    for (const { e, net } of this.arkalar)
      if (net?.acik) { net.yukle(this.kaynak); net.ciz(); } else if (this.video) e.getContext("2d").drawImage(this.kaynak, 0, 0);
  }

  // Büyütülen arka planın yerine netleştirilmiş tuvali koyar. Bulanıklaştırılan, hareketli (GIF) ya da küçültülen görüntüde ve
  // ekran kartı yapamıyorsa düz görüntü kalır.
  _netKur() {
    const t = this.t, uygun = t.net !== false && !this.web && !t.arka.hareketli && !t.suzgec.bulanik && !this.netYok;
    let yeni = false;
    for (const a of this.arkalar) {
      if (a.n < 0) continue;
      const acik = uygun && this.arkaYer.olcek * this.yerler[a.n].k > 1.02;
      try {
        if (acik && !a.net) {
          const c = yeniEl("canvas", "ds-net");
          a.net = new Net(c, () => { if (a.net) { this.netYok = true; this._netKur(); } });      // sürücü sıfırlandı: masaüstü siyah kalmasın
          a.e.after(c);
        }
        if (acik) { const e = t.ekranlar[a.n]; a.net.boyutla(e.w, e.h); }
        if (acik && !a.net.acik) a.net.yukle(this.kaynak);
      } catch { this.netYok = true; return this._netKur(); }
      if (a.net) {
        yeni ||= a.net.acik && !acik;
        a.net.acik = acik; a.net.tuval.style.display = acik ? "" : "none";
        a.net.tuval.style.filter = suzgecRenk(t.suzgec);
      }
      a.e.style.visibility = acik ? "hidden" : "";
    }
    if (yeni && this.video) for (const { e, net } of this.arkalar) if (!net?.acik) e.getContext("2d").drawImage(this.kaynak, 0, 0);
  }

  // n: ekran sırası; -1: editörde ekranların dışında kalan soluk bölüm.
  _arka(n) {
    const e = this.video ? yeniEl("canvas") : this.web ? yeniEl("iframe") : this.kaynak.cloneNode();
    e.className = "ds-arka"; e.alt = "";
    if (this.video) { e.width = this.en; e.height = this.boy; }
    if (this.web) { if (this.editor) { e.setAttribute("sandbox", "allow-scripts allow-same-origin"); e.src = this.kaynak.adres; } }
    this.arkalar.push({ e, n });
    return e;
  }

  // Wallpaper Engine çerçevede yerel dosya açmaz (src ve srcdoc boş kalır); sayfanın metni (web.js) çerçeveye yazılır.
  _sayfaYaz(e) {
    const d = e.contentDocument, kok = new URL(this.kaynak.adres, location.href).href;
    d.open(); d.write(window.WEB_SAYFA.replace(/<script src="[./]*ds-kopru\.js">/, m => `<base href="${kok}">` + m)); d.close();
  }

  // Öğeleri baştan kurar (liste ya da model değişince); arka plan yalnızca kendisi ya da ekran sayısı değişince kurulur.
  kur() {
    const ekran = this.t.ekranlar.length;
    if (this._kurulu !== this.kaynak || this.ekranlar.length !== ekran) {
      for (const a of this.arkalar) { const n = a.net; a.net = null; n?.birak(); }
      this.kok.replaceChildren(); this.arkalar = []; this._kurulu = this.kaynak;
      if (this.editor && !this.web) { const e = this._arka(-1); e.classList.add("ds-tasan"); this.kok.append(e); }
      this.ekranlar = this.t.ekranlar.map((_, n) => {
        const d = yeniEl("div", "ds-ekran");
        d.append(this._arka(n), yeniEl("div", "ds-karart")); this.kok.append(d);
        return d;
      });
      if (this.web && !this.editor) for (const { e } of this.arkalar) this._sayfaYaz(e);
      if (this.video) for (const { e } of this.arkalar) e.getContext("2d").drawImage(this.kaynak, 0, 0);
    }
    this._onKur();
    this.kok.querySelectorAll(".ds-oge").forEach(e => e.remove());
    this.ogeler = this.t.ogeler.map((o, i) => { const e = ogeKur(o); e.dataset.oge = i; return e; });
    this.yerlestir();
  }

  _onKur() {
    const adres = this.t.on ? this.t.on.adres || this.t.on.dosya : "";
    if (this._onAdres === adres && this.onler.length === (adres ? this.ekranlar.length : 0) && this.onler.every((e, n) => e.parentNode === this.ekranlar[n])) return;
    for (const e of this.onler) e.remove();
    this._onAdres = adres;
    this.onler = adres ? this.ekranlar.map(d => { const e = yeniEl("img", "ds-on"); e.alt = ""; e.onload = () => this._arkaYaz(); e.src = adres; d.append(e); return e; }) : [];
  }

  // Öğenin çizilecek hali: otomatik renkte rengi arka plandan ya da çalan şarkının kapağından gelir.
  _renkli(o) {
    const p = o.otoRenk === "arka" ? this.t.arkaRenk : o.otoRenk === "sarki" ? this.sarkiRenk : null, m = modeli(o);
    if (!p || m.kart && m.iki && p[0] === "#ffffff") return o;       // takvimin başlığı beyaz üstüne beyaz olmasın
    return m.kart && m.iki ? { ...o, renk2: p[0], efektRenk: p[0] } : { ...o, renk: p[0], renk2: p[1], efektRenk: p[0] };
  }

  yerlestir() {
    const t = this.t, z = t.suzgec, S = this.yerler = sablon(t.ekranlar, t.hizala), P = saran(t.ekranlar);
    const pay = this.pay = parallaxPayi(t) + 2 * z.bulanik;  // bulanık görüntünün soluk kenarı ekranın dışında kalır
    if (this.web) { const B = saran(S); this.en = B.w + 2 * pay; this.boy = B.h + 2 * pay; }
    this.arkaYer = ortu(t.arka, this.en, this.boy, S, pay);
    this.ekranlar.forEach((d, i) => {
      const e = t.ekranlar[i];
      d.style.width = e.w + "px"; d.style.height = e.h + "px";
      d.style.transform = this.editor ? `translate(${S[i].x}px, ${S[i].y}px) scale(${1 / S[i].k})` : `translate(${e.x - P.x}px, ${e.y - P.y}px)`;
    });
    if (this.web) for (const { e, n } of this.arkalar) {
      e.style.width = (t.arka.yay ? this.en : t.ekranlar[n].w + 2 * pay * S[n].k) + "px";
      e.style.height = (t.arka.yay ? this.boy : t.ekranlar[n].h + 2 * pay * S[n].k) + "px";
    }
    t.ogeler.forEach((o, i) => {
      const e = this.ogeler[i], n = Math.min(o.ekran, t.ekranlar.length - 1), d = this.ekranlar[n];
      if (e.parentNode !== d) d.append(e);
      e.style.left = o.x * 100 + "%"; e.style.top = o.y * 100 + "%";
      ogeBicimle(e, this._renkli(o), o.boyut / 100 * t.ekranlar[n].h);
    });
    const renk = suzgecRenk(z);
    for (const { e, n } of this.arkalar)                     // süzgeç büyütmeden önce uygulanır: bulanıklık ona göre küçültülür
      e.style.filter = renk + (z.bulanik ? ` blur(${z.bulanik * (this.web && !t.arka.yay ? S[n].k : 1 / this.arkaYer.olcek)}px)` : "");
    for (const e of this.onler) e.style.filter = renk;
    for (const d of this.ekranlar) d.querySelector(".ds-karart").style.background = z.karart ? `radial-gradient(ellipse at center, transparent 35%, rgba(0,0,0,${z.karart / 100}) 110%)` : "";
    this.hava.kur(gercekHava(t.hava), this.ekranlar, S, t.ekranlar); this.sarki.sehir = t.hava.sehir;       // öğeler canlı bilgiyi sarki'dan okur
    this._netKur();
    this._arkaYaz(); this._saat(); this._yaz(o => o.tur === "muzik");
  }

  _arkaYaz() {
    const a = this.arkaYer, x = a.x + this.par.x, y = a.y + this.par.y, pay = this.pay;
    for (const { e, n, net } of this.arkalar) {
      const s = n < 0 ? { x: 0, y: 0, k: 1 } : this.yerler[n];
      if (net?.acik) net.ciz(netKutu({ x, y, olcek: a.olcek }, s, this.t.ekranlar[n].w, this.t.ekranlar[n].h));
      e.style.transform = this.web && !this.t.arka.yay                                   // web: her ekranda kendi başına, tam ekran
        ? `translate(${(this.par.x - pay) * s.k}px, ${(this.par.y - pay) * s.k}px)`
        : `translate(${(x - s.x) * s.k}px, ${(y - s.y) * s.k}px) scale(${a.olcek * s.k})`;
    }
    const on = this.t.on;
    this.onler.forEach((e, n) => {
      if (!e.naturalWidth) return;
      const s = this.yerler[n], f = on.kayma / 100, y = onYer(on, e.naturalWidth, e.naturalHeight, { x: a.x, y: a.y, w: this.en * a.olcek, h: this.boy * a.olcek }, parallaxPayi(this.t) * f);
      e.style.transform = `translate(${(y.x + this.par.x * (1 + f) - s.x) * s.k}px, ${(y.y + this.par.y * (1 + f) - s.y) * s.k}px) scale(${y.olcek * s.k})`;
    });
  }

  _yaz(hangi) { const n = new Date(); this.t.ogeler.forEach((o, i) => { if (hangi(o)) ogeYaz(this.ogeler[i], o, n, this.sarki); }); }
  // Saniyede bir bakılır, internete yalnızca süresi gelince çıkılır (havaTazele). Dışarıdaki hava değişince efekt de değişir.
  _havaBak() {
    const t = this.t, h = gercekHava(t.hava);
    if (t.hava.tur === "gercek" || t.ogeler.some(o => o.tur === "hava")) havaTazele(t.hava.sehir);
    if (h.tur !== this.hava.ayar.tur) this.hava.kur(h, this.ekranlar, this.yerler, t.ekranlar);
  }
  _saat() {
    this._havaBak();
    this._yaz(o => o.tur !== "cubuk" && (o.tur !== "muzik" || modeli(o).sure));
    clearTimeout(this._zaman);
    this._zaman = setTimeout(() => this._saat(), 1005 - new Date().getMilliseconds());
  }

  sarkiYaz(yeni) {
    const kapak = this.sarki.kapak;
    Object.assign(this.sarki, yeni);
    if (this.ogeler) this._yaz(o => o.tur === "muzik");
    if (this.sarki.kapak === kapak) return;
    const g = new Image(), bitti = p => { if (g._kapak !== this.sarki.kapak) return; this.sarkiRenk = p; if (this.t?.ogeler.some(o => o.otoRenk === "sarki") && this.ogeler) this.yerlestir(); };
    g._kapak = this.sarki.kapak;
    g.onload = () => { try { bitti(resimPaleti(g)); } catch { bitti(null); } }; g.onerror = () => bitti(null);
    if (g._kapak) g.src = g._kapak; else bitti(null);
  }
  sesYaz(ses) { this.t?.ogeler.forEach((o, i) => { if (o.tur === "cubuk" && this.ogeler) sesCiz(this.ogeler[i], this._renkli(o), ses); }); }

  // ---- web duvar kağıdına iletilenler (kopru.js alır) ----
  _ilet(ileti, hedef) { if (this.web) for (const { e } of hedef ? [hedef] : this.arkalar) e.contentWindow?.postMessage({ duvarStudio: ileti }, "*"); }
  webAyar(yalniz) {
    const { tanim = {}, ozellik = {} } = this.t.arka;
    return Object.fromEntries(Object.entries(tanim).filter(([k]) => !yalniz || k === yalniz).map(([k, d]) => [k, { ...d, value: ozellik[k] ?? d.value }]));
  }
  olay(ad, veri) {
    if (ad === "Audio") this.sesYaz(veri);
    else { veri = { ...veri }; this.sonOlay[ad] = veri; }
    if (ad === "MediaProperties") this.sarkiYaz({ ad: veri.title, sanatci: veri.artist });
    if (ad === "MediaThumbnail") this.sarkiYaz({ kapak: veri.thumbnail });
    if (ad === "MediaTimeline") this.sarkiYaz({ konum: veri.position, sure: veri.duration, sureAn: performance.now() });
    if (ad === "MediaPlayback") {                            // duraklayınca süre olduğu yerde kalsın
      const s = this.sarki, simdi = performance.now(), caliyor = veri.state === 1;
      if (s.sure && s.caliyor !== false) s.konum += (simdi - s.sureAn) / 1000;
      Object.assign(s, { caliyor, sureAn: simdi });
    }
    if (ad === "MediaPlayback") this.kok.classList.toggle("ds-durdu", veri.state !== 1);      // 1: çalıyor
    this._ilet({ olay: ad, veri });
  }
  webFare(tur, x, y) {                                       // pencere pikseli -> her çerçevenin kendi pikseli
    if (this.web) for (const a of this.arkalar) {
      const r = a.e.getBoundingClientRect(), k = a.e.offsetWidth / r.width;
      this._ilet({ fare: tur, x: (x - r.left) * k, y: (y - r.top) * k }, a);
    }
  }

  // fare: -1..1. Arka plan ters yöne kayar; hedefe varınca döngü durur (boşta işlemci harcamaz).
  fare(x, y) {
    if (!this.t) return;
    const p = parallaxPayi(this.t);
    this.hedef = { x: -x * p, y: -y * p };
    if (this._akis) return;
    const adim = () => {
      const dx = this.hedef.x - this.par.x, dy = this.hedef.y - this.par.y, bitti = Math.abs(dx) + Math.abs(dy) < .1;
      this.par = bitti ? { ...this.hedef } : { x: this.par.x + dx * .08, y: this.par.y + dy * .08 };
      this._arkaYaz();
      this._akis = bitti ? 0 : requestAnimationFrame(adim);
    };
    this._akis = requestAnimationFrame(adim);
  }
}

// Wallpaper Engine'deki giriş noktası (projenin index.html'i çağırır).
async function duvarKagidi() {
  const kok = document.getElementById("sahne"), t = window.TASARIM, s = new Sahne(kok, false), B = saran(t.ekranlar);
  const sigdir = () => {                                          // ekran düzeni sonradan değiştiyse boş yer kalmasın
    const o = Math.max(innerWidth / B.w, innerHeight / B.h);
    kok.style.cssText = `position:absolute;transform-origin:0 0;transform:translate(${(innerWidth - B.w * o) / 2}px,${(innerHeight - B.h * o) / 2}px) scale(${o})`;
  };
  sigdir(); addEventListener("resize", sigdir);
  await Promise.allSettled((t.fontlar || []).map(([ad, dosya, degisken]) => {      // yazılar ölçülmeden önce
    const f = new FontFace(ad, `url("${dosya}")`, degisken ? { weight: "100 900" } : {});
    document.fonts.add(f);
    return f.load();
  }));
  await s.yukle(t, t.arka.dosya);
  addEventListener("mousemove", e => { s.fare(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1); s.webFare("mousemove", e.clientX, e.clientY); });
  for (const tur of ["mousedown", "mouseup", "click"]) addEventListener(tur, e => s.webFare(tur, e.clientX, e.clientY));
  for (const ad of ["Audio", "MediaStatus", "MediaProperties", "MediaThumbnail", "MediaPlayback", "MediaTimeline"])
    window[`wallpaperRegister${ad}Listener`]?.(v => s.olay(ad, v));
}
