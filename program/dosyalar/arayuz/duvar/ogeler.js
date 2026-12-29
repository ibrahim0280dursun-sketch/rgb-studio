// Duvar kağıdına konan öğeler: saat, tarih, müzik kartı, ses çubukları, hava durumu, yazı, resim. cizim.js gibi hem editörde hem Wallpaper Engine'de çalışır.
// Bir modelin kur(e, o) işlevi içini hazırlar, yaz(e, o, an) her saniye günceller. Bütün ölçüler em: "boyut" her şeyi büyütür.

const ORTAK = { x: .5, renk: "#ffffff", renk2: "#8b5cf6", kart: "#1c1c22", ikirenk: false, font: "Segoe UI", gorunurluk: 100, kalin: false,
                golge: true, gx: 1, gy: 1, aci: 0, aralik: 0, otoRenk: "yok", arkada: true, efekt: "yok", guc: 50, efektHiz: 50, efektRenk: "#8b5cf6" };
const SERBEST = { golgeX: 0, golgeY: 3, golgeB: 9, golgeRenk: "#000000", karisim: "normal", egimX: 0, egimY: 0 };       // yazıya ve resme özgü ortak ayarlar
const OGE_ILK = {
  saat: { ...ORTAK, tur: "saat", model: "duz", boyut: 14, y: .45, saniye: false, saat12: false, yanson: false },
  tarih: { ...ORTAK, tur: "tarih", model: "duz", boyut: 4, y: .56, bicim: "uzun", buyuk: false },
  muzik: { ...ORTAK, tur: "muzik", model: "yatay", boyut: 2.6, y: .85, kose: 10, zemin: false },
  cubuk: { ...ORTAK, tur: "cubuk", model: "cubuk", boyut: 5, y: .7, golge: false, sayi: 32, bosluk: 30, kose: 30, duyar: 100, yumusak: 50, simetri: false },
  hava: { ...ORTAK, tur: "hava", model: "duz", boyut: 5, y: .2 },
  metin: { ...ORTAK, ...SERBEST, tur: "metin", model: "duz", boyut: 6, y: .3, metin: "Kendi yazın", isim: "", hiza: "center",
           agirlik: 0, italik: false, harf: "yok", cizgi: "none", satir: 110, egri: 0, gecisAci: 180, kontur: 0, konturRenk: "#000000", bos: false,      // agirlik 0: "kalin" belirler
           kutu: false, kutuGuc: 60, kutuPay: 50, kutuKose: 30, kutuCizgi: 0, kutuCizgiRenk: "#8b5cf6", canli: "yok", canliHiz: 50 },
  resim: { ...ORTAK, ...SERBEST, tur: "resim", model: "duz", boyut: 12, y: .5, kose: 0, golge: false,          // dosya: projede; kimlik ve adres: editörde
           oran: "", sigdir: "cover", kx: 50, ky: 50, maske: "yok", ayna: false, takla: false, cer: 0, cerRenk: "#ffffff", erime: 0, yansima: 0,
           parlaklik: 100, kontrast: 100, doygunluk: 100, ton: 0, bulanik: 0, sepya: 0, ters: false },
};
// renk: efekt rengi seçilir, guc: gücü ayarlanır, isik: çevresi parlar, tane: üstünde uçuşan parçalar, sure: hız 50 iken bir turu (saniye).
const EFEKT = {
  yok: { ad: "Yok" }, parlama: { ad: "Parlama", renk: 1, guc: 1, isik: 1 }, nabiz: { ad: "Nabız gibi parlama", renk: 1, guc: 1, isik: 1, sure: 2.6 },
  neonakis: { ad: "Renk değiştiren neon", guc: 1, isik: 1, sure: 10 }, titreme: { ad: "Bozuk neon titremesi", renk: 1, guc: 1, isik: 1, sure: 5 },
  alev: { ad: "Alev", renk: 1, guc: 1, isik: 1, sure: 1.4 }, isilti: { ad: "Işıltı geçişi", guc: 1, sure: 4 }, yildiz: { ad: "Yıldız ışıltısı", renk: 1, tane: 1, sure: 2.8 },
  bocek: { ad: "Uçuşan ışıklar", renk: 1, tane: 1, sure: 6 }, kivilcim: { ad: "Yükselen kıvılcımlar", renk: 1, tane: 1, sure: 3 },
  gokkusagi: { ad: "Gökkuşağı", sure: 12, renkOynar: 1 }, glitch: { ad: "Glitch", guc: 1, sure: 3.5 }, nefes: { ad: "Yavaşça sönüp yanma", guc: 1, sure: 5 },
  suzul: { ad: "Havada süzülme", guc: 1, sure: 6 }, salin: { ad: "Sallanma", guc: 1, sure: 4 }, kalp: { ad: "Kalp atışı", guc: 1, sure: 1.5 },
  zipla: { ad: "Zıplama", guc: 1, sure: 1.8 }, donus: { ad: "Kendi çevresinde dönme", sure: 14 }, ucboyut: { ad: "3B sağa sola dönme", guc: 1, sure: 6 },
  yakinlas: { ad: "Yavaşça yakınlaşma", guc: 1, sure: 24, resim: 1 },
};
const KARISIM = { normal: "Normal", screen: "Aydınlat (ekran)", "color-dodge": "Parlat", multiply: "Koyulaştır (çarp)", overlay: "Kapla", "soft-light": "Yumuşak ışık", difference: "Fark", luminosity: "Yalnızca parlaklık" };
const kalpNokta = Array.from({ length: 40 }, (_, i) => { const a = i / 20 * Math.PI, x = 16 * Math.sin(a) ** 3, y = 13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a); return `${(50 + x * 3.125).toFixed(1)}% ${((12.1 - y) / 29.1 * 100).toFixed(1)}%`; }).join(",");
const MASKE = {
  yok: ["Yok", ""], daire: ["Daire", "circle(closest-side)"], oval: ["Oval", "ellipse(50% 50%)"], kemer: ["Kemerli kapı", "inset(0 round 50% 50% 0 0 / 40% 40% 0 0)"], altigen: ["Altıgen", "polygon(25% 0,75% 0,100% 50%,75% 100%,25% 100%,0 50%)"],
  sekizgen: ["Sekizgen", "polygon(30% 0,70% 0,100% 30%,100% 70%,70% 100%,30% 100%,0 70%,0 30%)"], ucgen: ["Üçgen", "polygon(50% 0,100% 100%,0 100%)"], baklava: ["Baklava", "polygon(50% 0,100% 50%,50% 100%,0 50%)"],
  yildiz: ["Yıldız", "polygon(50% 0,61.8% 36.2%,100% 38.2%,69.1% 61%,80.9% 100%,50% 76.4%,19.1% 100%,30.9% 61%,0 38.2%,38.2% 36.2%)"], kalp: ["Kalp", `polygon(${kalpNokta})`],
  egik: ["Eğik kenar", "polygon(18% 0,100% 0,82% 100%,0 100%)"], kalkan: ["Kalkan", "polygon(0 0,100% 0,100% 58%,50% 100%,0 58%)"], balon: ["Konuşma balonu", "polygon(0 0,100% 0,100% 78%,40% 78%,20% 100%,20% 78%,0 78%)"],
};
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
const kesir = v => v - Math.floor(v), yilGunu = n => Math.round((new Date(n.getFullYear(), n.getMonth(), n.getDate()) - new Date(n.getFullYear(), 0, 0)) / 864e5);
function haftaNo(n) { return 1 + Math.floor((yilGunu(new Date(n.getFullYear(), n.getMonth(), n.getDate() + 3 - (n.getDay() + 6) % 7)) - 1) / 7); }        // haftanın perşembesi hangi yıldaysa
const ayEvresi = n => kesir((n - Date.UTC(2000, 0, 6, 18, 14)) / 864e5 / 29.530588853);       // 0: yeni ay, .5: dolunay
const EVRE = ["Yeni ay", "Hilal", "İlk dördün", "Şişkin ay", "Dolunay", "Şişkin ay", "Son dördün", "Hilal"], evreAd = p => EVRE[Math.round(p * 8) % 8];

// Yazının içindeki {saat}, {gün}, {şarkı}, {kalan:2027-06-01}… canlı değerle değişir; bilinmeyen olduğu gibi kalır.
const JETON = {
  saat: n => iki(n.getHours()) + ":" + iki(n.getMinutes()), saniye: n => iki(n.getSeconds()), tarih: n => gunAd(n, TARIH_BICIM.ay[1]), "gün": n => gunAd(n, { weekday: "long" }), ay: n => gunAd(n, { month: "long" }),
  "yıl": n => String(n.getFullYear()), hafta: n => String(haftaNo(n)), "şarkı": (n, s) => s.ad || "", "sanatçı": (n, s) => s.sanatci || "", selam: n => selam(n.getHours()),
  kalan(n, s, ek) { const [y, a, g] = (ek || "").split("-").map(Number), k = Math.round((new Date(y, a - 1, g) - new Date(n.getFullYear(), n.getMonth(), n.getDate())) / 864e5); return Number.isNaN(k) ? null : String(Math.max(0, k)); },
};
const jetonlu = (m, n, s) => m.replace(/\{([^{}:]+)(?::([^{}]*))?\}/g, (tam, ad, ek) => { const k = ad.trim().toLocaleLowerCase("tr"); return (Object.hasOwn(JETON, k) ? JETON[k](n, s || {}, ek) : null) ?? tam; });
const HARF = { yok: m => m, buyuk: buyut_, kucuk: m => m.toLocaleLowerCase("tr"), bas: m => m.replace(/\S+/g, k => buyut_(k[0]) + k.slice(1)) };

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
function led(e, parcalar, ayrac, hane = ledHane, yaz = ledYaz) {      // her parça bir grup: içinde haneler
  diz(e, parcalar, ayrac, () => yeniEl("span", "ds-grup"), (g, p) => diz(g, [...p], undefined, hane, yaz));
}
// Nokta matris: rakam başına 7 satır, her satır 5 bit.
const MATRIS = ["0e11131519110e", "040c040404040e", "0e11010204081f", "1f02040201110e", "02060a121f0202", "1f101e0101110e", "0608101e11110e", "1f010204080808", "0e11110e11110e", "0e11110f01020c"];
const matrisNokta = r => Array.from({ length: 35 }, (_, i) => !!(parseInt(MATRIS[r].substr((i / 5 | 0) * 2, 2), 16) >> 4 - i % 5 & 1));
const matrisHane = () => svgEl("ds-hane", `<svg viewBox="0 0 50 70">${Array.from({ length: 35 }, (_, i) => `<circle cx="${i % 5 * 10 + 5}" cy="${(i / 5 | 0) * 10 + 5}" r="4"/>`).join("")}</svg>`);
const matrisYaz = (c, p) => { const n = matrisNokta(+p); c.querySelectorAll("circle").forEach((y, i) => y.classList.toggle("yanik", n[i])); };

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
const yaziKoy = (e, m) => { if (e.textContent !== m) e.textContent = m; };            // aynı yazıyı yeniden koymak da yerleşimi baştan hesaplatır
const yazSirayla = (e, ...metinler) => metinler.forEach((m, i) => yaziKoy(e.children[i], m));

// Ay takvimi: pazartesiyle başlayan haftalar; ayın dışında kalan kutular boştur.
function ayGunleri(n) {
  const bos = (new Date(n.getFullYear(), n.getMonth(), 1).getDay() + 6) % 7, son = new Date(n.getFullYear(), n.getMonth() + 1, 0).getDate();
  return [...Array(bos).fill(""), ...Array.from({ length: son }, (_, i) => String(i + 1))];
}
const yilOrani = n => (n - new Date(n.getFullYear(), 0, 1)) / (new Date(n.getFullYear() + 1, 0, 1) - new Date(n.getFullYear(), 0, 1));
const cubukKur = e => { sirala(e, "ust", "yol"); e.lastChild.append(yeniEl("i")); };
const cubukYaz = (e, metin, oran) => { if (e.firstChild.textContent !== metin) e.firstChild.textContent = metin; e.lastChild.firstChild.style.width = oran * 100 + "%"; };
const halkaSvg = (...r) => svgEl("", `<svg viewBox="0 0 100 100" fill="none" stroke-width="3.4" stroke-linecap="round">${r.map(y => `<circle cx="50" cy="50" r="${y}" stroke="currentColor" opacity=".18"/><circle class="dolan" cx="50" cy="50" r="${y}" pathLength="60" transform="rotate(-90 50 50)"/>`).join("")}</svg>`);

// Yazıyla saat ızgarası: ilk 5 satır saat, kalanı dakika. Yazıyla okunan her sayı kendi bölümünde bir kez geçer.
const KELIME = ["SAATLONYİRMİ", "SIFIRABİRİKİ", "ÜÇEDÖRTKBEŞA", "ALTIMENYEDİS", "SEKİZNDOKUZT", "ONRYİRMİOTUZ", "KIRKLAELLİVE", "SIFIRNBİRİKİ", "ÜÇADÖRTSBEŞK", "ALTIRUYEDİZE", "SEKİZTDOKUZA"];
function kelimeYanan(saat, dk) {                             // yanacak harflerin sırası
  const yanan = new Set([0, 1, 2, 3]);
  const yak = (m, bas, son) => { for (const k of buyut_(m).split(" ")) for (let r = bas; r < son; r++) { const i = KELIME[r].indexOf(k); if (i >= 0) { for (let j = 0; j < k.length; j++) yanan.add(r * 12 + i + j); break; } } };
  yak(yaziyla(saat), 0, 5); yak((dk < 10 && dk ? "sıfır " : "") + yaziyla(dk), 5, 11);
  return yanan;
}
const saatNo = (o, n) => o.saat12 ? n.getHours() % 12 || 12 : n.getHours();
function kolYaz(e, o, n) {
  const [a, y, s] = e.querySelectorAll("svg > path"), dk = n.getMinutes() + n.getSeconds() / 60;
  a.style.transform = `rotate(${(n.getHours() % 12 + dk / 60) * 30}deg)`; y.style.transform = `rotate(${dk * 6}deg)`;
  s.style.transform = `rotate(${n.getSeconds() * 6}deg)`; s.style.display = o.saniye ? "" : "none";
}
const ROMA = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"];
const romaRakam = ROMA.map((r, i) => `<text x="${(100 + 70 * Math.sin(i * Math.PI / 6)).toFixed(1)}" y="${(101 - 70 * Math.cos(i * Math.PI / 6)).toFixed(1)}">${r}</text>`).join("");
const dkIsaret = Array.from({ length: 60 }, (_, i) => `<path d="M100 5V${i % 5 ? 9 : 13}" stroke-width="${i % 5 ? 1 : 2.4}" transform="rotate(${i * 6} 100 100)"/>`).join("");
// Yay üstünde güneş (06-18) ya da ay (18-06); yayın geçilen bölümü ikinci renktedir.
const YAY = "M14 100A86 86 0 0 1 186 100";
const gunesSvg = `<svg viewBox="0 0 200 106" fill="none" stroke="currentColor" stroke-linecap="round"><path d="${YAY}" stroke-width="2" stroke-dasharray="1 6" opacity=".6"/><path class="gecen" d="${YAY}" pathLength="100" stroke-width="3"/>
  <path d="M2 100H198" stroke-width="1.5" opacity=".4"/><g class="gunes" fill="currentColor" stroke-width="2.4"><circle r="7"/>${Array.from({ length: 8 }, (_, i) => `<path d="M0-10.5V-14" transform="rotate(${i * 45})"/>`).join("")}</g><path class="aycik" d="M4-10A11 11 0 1 0 4 10A8.5 8.5 0 0 1 4-10Z" fill="currentColor" stroke="none"/></svg>`;

const MUZIK = {                                              // kosesiz: köşe ayarı yalnızca kart zemininde anlamlı
  yatay: { ad: "Yatay" }, dikey: { ad: "Kapak üstte" }, sag: { ad: "Kapak sağda" }, kapak: { ad: "Kapak üstünde yazı" }, plak: { ad: "Dönen plak", kosesiz: 1 }, mini: { ad: "Mini", kart: 1, kosesiz: 1 },
  baslik: { ad: "Büyük başlık", kosesiz: 1 }, yazi: { ad: "Yalnızca yazı", kosesiz: 1 },
  sure: { ad: "Süre çubuğu", kart: 1, iki: 1, sure: 1, ek: `<u class="yol"><i></i></u><u class="sureler"><s></s><s></s></u>` },
  kilif: { ad: "Kılıfından çıkan plak", iki: 1, on: `<u class="kilif"><i></i></u>` },
  kaset: { ad: "Kaset", kart: 1, iki: 1, kosesiz: 1, ek: `<u class="pencere"><i></i><i></i></u><u class="taban"></u>` },
  polaroid: { ad: "Şipşak fotoğraf", kart: 1, kosesiz: 1 },
  bilet: { ad: "Konser bileti", kart: 1, iki: 1, kosesiz: 1, ek: `<u class="barkod"></u>` },
  bulanik: { ad: "Bulanık kapak", ek: `<u class="keskin"></u>` },
  gosterge: { ad: "Oynayan çubuklar", iki: 1, kosesiz: 1, on: `<u class="gosterge">${"<i></i>".repeat(5)}</u>` },
  kayan: { ad: "Kayan yazı", iki: 1, kosesiz: 1 },
};
const sureYaz = sn => `${sn / 60 | 0}:${iki(Math.floor(sn % 60))}`;
function sureCubugu(e, s) {                                  // çalar süre vermiyorsa çubuk hiç görünmez
  const k = Math.min(s.sure, s.konum + (s.caliyor === false ? 0 : (performance.now() - s.sureAn) / 1000)), var_ = s.sure > 0;
  e.classList.toggle("ds-suresiz", !var_);
  if (!var_) return;
  e.querySelector(".yol i").style.width = k / s.sure * 100 + "%";
  yazSirayla(e.querySelector(".sureler"), sureYaz(k), sureYaz(s.sure));
}
const muzikYaz = {
  sure: (e, o, n, s) => sureCubugu(e, s),
  bulanik(e, o, n, s) { const k = e.querySelector(".keskin"); if (k._k !== s.kapak) { k._k = s.kapak; k.style.backgroundImage = s.kapak ? `url("${s.kapak}")` : ""; } },
  kayan(e, o, n, s) {                                        // iki eş yarı: biri çıkarken öteki girer
    const p = e.querySelector("p"), m = [s.ad || "", s.sanatci || ""];
    if (p._m !== m.join("\n")) { p._m = m.join("\n"); p.style.setProperty("--ks", Math.max(9, m.join("").length * .32) + "s"); [...p.children].forEach(y => { y.children[0].textContent = m[0]; y.children[1].textContent = m[1]; }); }
  },
};

// Hava öğesi: derece, hava, şehir ve verinin kaynağı (Open-Meteo kaynağının yazılmasını şart koşar)
const havaKur = e => { sirala(e, "gun", "yan"); sirala(e.lastChild, "", "", "kaynak"); };
const havaYaz_ = (e, o, n, s) => { const h = havaYazi(s.sehir); yaziKoy(e.firstChild, h.derece); yazSirayla(e.lastChild, h.ad, s.sehir || "", HAVA_KAYNAK); };
// Tahminli modeller: ciz(h, şehir, şimdi) içini HTML verir. İçine yalnızca sayı, bu dosyadaki sabit metin ve SEHIR'deki ad girer.
// kart: zeminli. renkli: ikinci renk kullanılır. gerek: bu liste boşsa (tahmin gelmediyse) model çizilmez.
const der = v => Number.isFinite(v) ? Math.round(v) + "°" : "–", tam_ = (v, birim) => Number.isFinite(v) ? birim.replace("#", Math.round(v)) : "–";
const saatYaz = d => iki(d.getHours()) + ":" + iki(d.getMinutes());
const kalanSaat = (h, n, kac) => h.saatler.filter(s => +new Date(s.z) + 3600e3 > +n).slice(0, kac), kalanGun = (h, n, kac) => h.gunler.filter(g => +new Date(g.z + "T23:59:59") >= +n).slice(0, kac);
const havaGun = (g, n, bicim) => { const d = new Date(g.z + "T12:00"); return d.toDateString() === n.toDateString() ? "Bugün" : gunAd(d, { weekday: bicim }); };
const YON = ["Kuzeyden", "Kuzeydoğudan", "Doğudan", "Güneydoğudan", "Güneyden", "Güneybatıdan", "Batıdan", "Kuzeybatıdan"];
const yonAd = yon => Number.isFinite(yon) ? YON[mod(Math.round(yon / 45), 8)] : "";
const kutuHava = (ust, orta, alt) => `<div><small>${ust}</small><span>${orta}</span><b>${alt}</b></div>`;
const HAVA_MODEL = {
  simge: { ad: "Simgeli", ciz: (h, sehir) => `<div class="simge">${havaSimge(h)}</div><div class="buyuk">${der(h.derece)}</div><div>${havaKodu(h.kod)[1]}</div><div class="silik">${sehir}</div>` },
  rozet: { ad: "Küçük rozet", kart: 1, ciz: (h, sehir) => `<span>${havaSimge(h)}</span> <b>${der(h.derece)}</b> ${sehir}` },
  ayrinti: { ad: "Ayrıntılı kart", kart: 1, gerek: "gunler", ciz(h, sehir, n) {
    const g = kalanGun(h, n, 1)[0] || {};
    return `<div class="ust"><span class="simge">${havaSimge(h)}</span><span class="buyuk">${der(h.derece)}</span><div>${havaKodu(h.kod)[1]}<div class="silik">${sehir}</div></div></div><div class="dizi">`
      + [["Hissedilen", der(h.hissedilen)], ["Nem", tam_(h.nem, "%#")], ["Rüzgâr", tam_(h.ruzgar, "# km/sa")], ["Gündüz / gece", `${der(g.cok)} / ${der(g.az)}`]].map(([a, b]) => `<div><small>${a}</small><b>${b}</b></div>`).join("") + "</div>";
  } },
  saatlik: { ad: "Saat saat", kart: 1, gerek: "saatler", ciz: (h, sehir, n) => `<div class="baslik">${sehir}</div><div class="dizi">${kalanSaat(h, n, 7).map((s, i) => kutuHava(i ? iki(new Date(s.z).getHours()) : "Şimdi", havaSimge(s), der(s.derece))).join("")}</div>` },
  gunluk: { ad: "5 günlük", kart: 1, gerek: "gunler", ciz: (h, sehir, n) => `<div class="baslik">${sehir}</div><div class="dizi">${kalanGun(h, n, 5).map(g => kutuHava(havaGun(g, n, "short"), havaKodu(g.kod)[2], `${der(g.cok)} <s>${der(g.az)}</s>`)).join("")}</div>` },
  hafta: { ad: "Haftalık liste", kart: 1, iki: 1, gerek: "gunler", ciz(h, sehir, n) {
    const L = kalanGun(h, n, 7).filter(g => Number.isFinite(g.az) && Number.isFinite(g.cok)), a = Math.min(...L.map(g => g.az)), en = Math.max(...L.map(g => g.cok)) - a || 1, yuzde_ = v => ((v - a) / en * 100).toFixed(1);
    return `<div class="baslik">${sehir}</div>` + L.map(g => `<div class="hgun"><span>${havaGun(g, n, "long")}</span><span>${havaKodu(g.kod)[2]}</span><span class="silik">${der(g.az)}</span><i><u style="left:${yuzde_(g.az)}%;right:${(100 - yuzde_(g.cok)).toFixed(1)}%"></u></i><b>${der(g.cok)}</b></div>`).join("");
  } },
  egri: { ad: "Sıcaklık eğrisi", iki: 1, gerek: "saatler", ciz(h, sehir, n) {
    const L = kalanSaat(h, n, 24).filter(s => Number.isFinite(s.derece)), a = Math.min(...L.map(s => s.derece)), en = Math.max(...L.map(s => s.derece)) - a || 1;
    const P = L.map((s, i) => [12 + i / Math.max(1, L.length - 1) * 276, 72 - (s.derece - a) / en * 46]), yol = P.map(p => p.map(v => v.toFixed(1)).join(" ")).join("L");
    return `<div class="ust"><span class="buyuk">${der(h.derece)}</span><div>${havaKodu(h.kod)[1]}<div class="silik">${sehir}</div></div></div><svg viewBox="0 0 300 100" fill="none"><path class="dolgu" d="M12 80L${yol}L288 80Z"/><path class="cizgi" d="M${yol}"/>`
      + L.map((s, i) => i % 6 && i !== L.length - 1 ? "" : `<text x="${P[i][0].toFixed(1)}" y="${(P[i][1] - 8).toFixed(1)}">${der(s.derece)}</text><text class="silik" x="${P[i][0].toFixed(1)}" y="96">${iki(new Date(s.z).getHours())}</text>`).join("") + "</svg>";
  } },
  yagis: { ad: "Yağış olasılığı", iki: 1, gerek: "saatler", ciz(h, sehir, n) {
    const L = kalanSaat(h, n, 12), en = L.reduce((x, s) => (s.yagis || 0) > (x.yagis || 0) ? s : x, {});
    return `<div class="baslik">${en.yagis ? `Yağış en çok %${Math.round(en.yagis)}, saat ${saatYaz(new Date(en.z))}` : "12 saat yağış beklenmiyor"}</div><div class="cubuklar">${L.map((s, i) => `<div><i style="height:${(Math.max(3, Math.min(100, +s.yagis || 0)) * .035).toFixed(2)}em"></i><small>${i % 3 ? "&nbsp;" : iki(new Date(s.z).getHours())}</small></div>`).join("")}</div><div class="silik">${sehir}</div>`;
  } },
  gunes: { ad: "Gün ışığı", iki: 1, gerek: "gunler", ciz(h, sehir, n) {
    const g = kalanGun(h, n, 1)[0] || {}, a = new Date(g.dogus), b = new Date(g.batis), dk = Math.round((b - a) / 60e3);
    if (!(dk > 0)) return sehir;
    const f = Math.max(0, Math.min(1, (n - a) / (b - a))), x = 100 - 88 * Math.cos(Math.PI * f), y = 96 - 84 * Math.sin(Math.PI * f), yay = 'd="M12 96A88 84 0 0 1 188 96" pathLength="100"';
    return `<svg viewBox="0 0 200 106" fill="none"><path class="iz" ${yay}/><path class="cizgi" ${yay} stroke-dasharray="${(f * 100).toFixed(1)} 200"/><path class="iz" d="M2 96H198"/><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="8"${f > 0 && f < 1 ? "" : ' opacity=".45"'}/><text x="100" y="66">${dk / 60 | 0} sa ${dk % 60} dk</text><text class="silik" x="100" y="84">gündüz</text></svg>
      <div class="uclar"><span>↑ ${saatYaz(a)}</span><span class="silik">${sehir}</span><span>↓ ${saatYaz(b)}</span></div>`;
  } },
  ruzgar: { ad: "Rüzgâr pusulası", iki: 1, gerek: "gunler", ciz: (h, sehir) => `<svg viewBox="0 0 120 120" fill="none"><circle class="iz" cx="60" cy="60" r="56"/>${[["K", 60, 21], ["D", 104, 65], ["G", 60, 109], ["B", 16, 65]].map(([m, x, y]) => `<text x="${x}" y="${y}">${m}</text>`).join("")}
      ${Number.isFinite(h.yon) ? `<path class="ok" transform="rotate(${Math.round(h.yon + 180)} 60 60)" d="M60 28L74 84L60 74L46 84Z"/>` : ""}</svg><div><b class="hiz">${tam_(h.ruzgar, "# km/sa")}</b><div>${yonAd(h.yon)}</div><div class="silik">${sehir}</div></div>` },
};
// Şehir seçilmediyse model önizlemeleri örnek havayla çizilir (editor.js)
function ornekHava(n = new Date()) {
  const gun = i => { const d = new Date(n); d.setDate(d.getDate() + i); return [d.getFullYear(), iki(d.getMonth() + 1), iki(d.getDate())].join("-"); }, bas = new Date(n).setMinutes(0, 0, 0);
  return { an: 1, derece: 18, kod: 2, gunduz: true, hissedilen: 17, nem: 55, ruzgar: 12, yon: 315, saatler: Array.from({ length: 24 }, (_, i) => ({ z: bas + i * 3600e3, derece: 16 + 6 * Math.sin(i / 4), kod: [2, 1, 3, 61][i >> 1 & 3], gunduz: true, yagis: Math.round(35 + 35 * Math.sin(i / 2)) })),
    gunler: Array.from({ length: 7 }, (_, i) => ({ z: gun(i), kod: [2, 0, 61, 3, 1, 80, 0][i], cok: 18 + i % 4 * 2, az: 8 + i % 3 * 2, dogus: gun(i) + "T06:30", batis: gun(i) + "T19:45" })) };
}
const havaModelleri = Object.fromEntries(Object.entries(HAVA_MODEL).map(([k, m]) => [k, {
  ad: m.ad, kart: m.kart, iki: m.iki, yazi: 1, gecissiz: 1, sinif: `ds-tahmin ds-t-${k}` + (m.kart ? " ds-tkart" : ""), kur: e => sirala(e, "ic", "kaynak"),
  yaz(e, o, n, s) {
    const h = havaSimdi(s.sehir) || s.ornek, var_ = h && (!m.gerek || h[m.gerek]?.length), k = var_ ? `${s.sehir} ${h.an} ${n.getDate()} ${saatYaz(n)}` : h ? "Tahmin bekleniyor" : havaYazi(s.sehir).ad;
    if (e._k === k) return;                                  // dakikada bir ya da yeni hava gelince yeniden çizilir
    e._k = k; e.lastChild.textContent = HAVA_KAYNAK;
    if (var_) e.firstChild.innerHTML = m.ciz(h, sehirVar(s.sehir) ? s.sehir : "Şehir", n); else e.firstChild.textContent = k;
  },
}]));

const KARE_SES = ["halka", "daire", "nabiz", "sarmal"];         // kare çizilen ses modelleri
const SES = {                                                // cizgi: aralık ve köşe ayarı yok. sayisiz: çubuk sayısı da yok
  cubuk: { ad: "Çubuk" }, ayna: { ad: "Ayna" }, blok: { ad: "Bloklar" }, nokta: { ad: "Noktalar" }, dalga: { ad: "Dalga", cizgi: 1 }, ikiz: { ad: "İkiz dalga", cizgi: 1 }, yansima: { ad: "Yansıma" }, halka: { ad: "Halka" },
  daire: { ad: "Dalgalı daire", cizgi: 1 }, tepe: { ad: "Düşen tepeler" }, yay: { ad: "Yarım halka" }, titresim: { ad: "Titreşim", cizgi: 1 }, katman: { ad: "Katmanlı dalga", cizgi: 1 }, dag: { ad: "Sivri dağlar", cizgi: 1 },
  izgara: { ad: "Nokta ızgarası", cizgi: 1 }, nabiz: { ad: "Nabız halkaları", cizgi: 1, sayisiz: 1 }, sarmal: { ad: "Sarmal", cizgi: 1 },
};

// yazi: yazı tipi, harf aralığı ve iki renk ayarları anlamlı. kart: kart rengi kullanılır. iki: ikinci renk kullanılır. renk: modelin yakışan ilk rengi.
// gecissiz: harfleri iki renk geçişli olamaz. snsiz / on2siz: saniye / 12 saat seçeneği yok. yanar: ayracı yanıp sönebilir.
const MODEL = {
  saat: {
    duz: { yanar: 1, ad: "Düz", yazi: 1, yaz: (e, o, n) => diz(e, saatParca(o, n), ":", () => yeniEl("span"), metinYaz) },
    kontur: { yanar: 1, ad: "Kontur", yazi: 1, sinif: "ds-kontur", yaz: (e, o, n) => diz(e, saatParca(o, n), ":", () => yeniEl("span"), metinYaz) },
    ikiton: { ad: "İki ton", iki: 1, yazi: 1, sinif: "ds-ikiton", yaz: (e, o, n) => diz(e, saatParca(o, n), undefined, () => yeniEl("span"), metinYaz) },
    flip: { ad: "Flip", kart: 1, yazi: 1, sinif: "ds-flip", yaz: (e, o, n) => flip(e, saatParca(o, n)) },
    kutu: { ad: "Kutulu", kart: 1, yazi: 1, sinif: "ds-kutular", yaz: (e, o, n) => diz(e, saatParca(o, n), undefined, () => yeniEl("span"), metinYaz) },
    led: { yanar: 1, ad: "Dijital", renk: "#ff3b30", sinif: "ds-led", yaz: (e, o, n) => led(e, saatParca(o, n), ledNokta(true)) },
    matris: { yanar: 1, ad: "Nokta matris", renk: "#ffb020", sinif: "ds-led ds-matris", yaz: (e, o, n) => led(e, saatParca(o, n), ledNokta(true), matrisHane, matrisYaz) },
    terminal: { ad: "Terminal", renk: "#4ade80", sinif: "ds-terminal", yaz(e, o, n) { const m = "> " + saatParca(o, n).join(":"); if (e.textContent !== m) e.textContent = m; } },
    ikili: {
      ad: "İkili (binary)", sinif: "ds-ikili", yaz: (e, o, n) => diz(e, [...saatParca(o, n).join("")], undefined, () => { const c = yeniEl("span"); sirala(c, "", "", "", ""); return c; },
        (c, p) => [...c.children].forEach((y, i) => y.classList.toggle("yanik", !!(+p >> 3 - i & 1)))),
    },
    ampul: { ad: "Ampul", renk: "#ffb347", sinif: "ds-ampuller", yaz: (e, o, n) => ampul(e, saatParca(o, n)) },
    nixie: { yanar: 1, ad: "Nixie tüp", renk: "#ff8a3d", sinif: "ds-nixie", yaz: (e, o, n) => nixie(e, saatParca(o, n)) },
    analog: {
      ad: "Analog", iki: 1, on2siz: 1, sinif: "ds-analog",
      kur(e) { e.append(svgEl("", `<svg viewBox="0 0 200 200" stroke="currentColor" stroke-linecap="round" fill="none"><g>${CENTIK}</g><path d="M100 100V52" stroke-width="7"/><path d="M100 100V26" stroke-width="4"/><path class="sn" d="M100 116V20" stroke-width="2"/><circle class="gobek" cx="100" cy="100" r="5"/></svg>`)); },
      yaz: kolYaz,
    },
    halka: {
      ad: "Halka", iki: 1, yazi: 1, snsiz: 1, sinif: "ds-halka", kur: e => e.append(halkaSvg(46), yeniEl("div")),
      yaz(e, o, n) { e.querySelector(".dolan").style.strokeDasharray = `${n.getSeconds() || .01} 60`; yaziKoy(e.lastChild, saatParca({ ...o, saniye: false }, n).join(":")); },
    },
    yorunge: {
      ad: "Yörünge", iki: 1, yazi: 1, snsiz: 1, sinif: "ds-halka ds-yorunge", kur: e => e.append(halkaSvg(46, 39, 32), yeniEl("div")),
      yaz(e, o, n) {
        const sn = n.getSeconds(), dk = n.getMinutes() + sn / 60;
        e.querySelectorAll(".dolan").forEach((c, i) => { c.style.strokeDasharray = `${[(n.getHours() % 12 + dk / 60) * 5, dk, sn][i] || .01} 60`; });
        yaziKoy(e.lastChild, saatParca({ ...o, saniye: false }, n).join(":"));
      },
    },
    gunyolu: { ad: "Gün çubuğu", iki: 1, yazi: 1, sinif: "ds-yol", kur: cubukKur, yaz: (e, o, n) => cubukYaz(e, saatParca(o, n).join(":"), (n.getHours() * 60 + n.getMinutes()) / 1440) },
    ikisatir: { ad: "İki satır", yazi: 1, sinif: "ds-ikisatir", yaz: (e, o, n) => diz(e, saatParca(o, n), undefined, () => yeniEl("div"), metinYaz) },
    yaziyla: {
      ad: "Yazıyla", yazi: 1, snsiz: 1, sinif: "ds-yaziyla", kur: e => sirala(e, "", ""),
      yaz: (e, o, n) => yazSirayla(e, yaziyla(o.saat12 ? n.getHours() % 12 || 12 : n.getHours()), (n.getMinutes() < 10 && n.getMinutes() ? "sıfır " : "") + yaziyla(n.getMinutes())),
    },
    kelime: {
      ad: "Kelime ızgarası", yazi: 1, gecissiz: 1, snsiz: 1, sinif: "ds-kelime", kur: e => e.append(...[...KELIME.join("")].map(h => yeniEl("span", "", h))),
      yaz(e, o, n) { const k = saatNo(o, n) * 60 + n.getMinutes(); if (e._k === k) return; e._k = k; const y = kelimeYanan(saatNo(o, n), n.getMinutes()); [...e.children].forEach((c, i) => c.classList.toggle("yanik", y.has(i))); },
    },
    gunes: {
      ad: "Güneş yolu", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-gunes", kur: e => e.append(svgEl("", gunesSvg), yeniEl("div")),
      yaz(e, o, n) {
        const s = n.getHours() + n.getMinutes() / 60, gunduz = s >= 6 && s < 18, f = (s + 18) % 12 / 12, a = Math.PI * (1 - f), m = saatParca(o, n).join(":");
        e.querySelector(".gecen").style.strokeDasharray = `${f * 100 || .01} 200`;
        for (const [k, v] of [["gunes", gunduz], ["aycik", !gunduz]]) { const g = e.querySelector("." + k); g.style.display = v ? "" : "none"; g.setAttribute("transform", `translate(${100 + 86 * Math.cos(a)} ${100 - 86 * Math.sin(a)})`); }
        e.lastChild.style.fontSize = o.saniye ? ".66em" : "";
        if (e.lastChild.textContent !== m) e.lastChild.textContent = m;
      },
    },
    makara: {
      ad: "Dönen makara", yazi: 1, gecissiz: 1, sinif: "ds-makara",
      yaz: (e, o, n) => diz(e, saatParca(o, n).map((p, i) => { const N = i ? 60 : o.saat12 ? 12 : 24, ilk = !i && o.saat12 ? 1 : 0; return [-1, 0, 1].map(k => iki((+p - ilk + k + N) % N + ilk)).join(" "); }), undefined,
        () => yeniEl("div"), (c, p, eski) => { const k = yeniEl("p", eski ? "don" : ""); k.append(...p.split(" ").map(m => yeniEl("span", "", m))); c.replaceChildren(k); }),
    },
    roma: {
      ad: "Roma rakamlı", iki: 1, on2siz: 1, sinif: "ds-analog ds-roma", yaz: kolYaz,
      kur(e) { e.append(svgEl("", `<svg viewBox="0 0 200 200" stroke="currentColor" stroke-linecap="round" fill="none"><g><circle cx="100" cy="100" r="97" stroke-width="2.5"/><circle cx="100" cy="100" r="52" stroke-width="1" opacity=".35"/>${dkIsaret}</g><g class="rakam">${romaRakam}</g><path d="M100 112L95.5 96L100 54L104.5 96Z" fill="currentColor" stroke-width="1"/><path d="M100 114L97 96L100 24L103 96Z" fill="currentColor" stroke-width="1"/><path class="sn" d="M100 120V20" stroke-width="1.6"/><circle class="gobek" cx="100" cy="100" r="5"/></svg>`)); },
    },
    dergi: {
      ad: "Dergi kapağı", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-dergi", kur(e) { sirala(e, "sa", "yan"); sirala(e.lastChild, "dk", "gun", "gun"); },
      yaz(e, o, n) { const p = saatParca(o, n), t = p.slice(1).join(" "); if (e.firstChild.textContent !== p[0]) e.firstChild.textContent = p[0]; yazSirayla(e.lastChild, t, buyut_(gunAd(n, { weekday: "long" })), gunAd(n, TARIH_BICIM.ay[1])); },
    },
    dolan: {
      ad: "Dolan rakamlar", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-dolan", kur: e => sirala(e, "", "su"),                      // dakika ilerledikçe alttan dolar
      yaz(e, o, n) { const m = saatParca(o, n).join(":"); yazSirayla(e, m, m); e.lastChild.style.clipPath = `inset(${(82 - n.getSeconds() / 59 * 66).toFixed(1)}% -1em 0 -1em)`; },
    },
    katli: { ad: "3B kabartma", iki: 1, yazi: 1, gecissiz: 1, yanar: 1, sinif: "ds-katli", yaz: (e, o, n) => diz(e, saatParca(o, n), ":", () => yeniEl("span"), metinYaz) },
    cetvel: {
      ad: "Kayan cetvel", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-cetvel", kur(e) { sirala(e, "", "serit"); e.lastChild.append(svgEl("", ""), yeniEl("i")); },
      yaz(e, o, n) {
        const m = saatParca(o, n).join(":"), dk = n.getHours() * 60 + n.getMinutes(), k = dk + (o.saat12 ? .5 : 0);
        if (e.firstChild.textContent !== m) e.firstChild.textContent = m;
        if (e._k === k) return;                              // cetvel dakikada bir kayar; ibre hep ortada
        e._k = k;
        let c = "";
        for (let t = Math.ceil((dk - 100) / 10) * 10; t <= dk + 100; t += 10) { const x = 150 + (t - dk) * 1.5, bas = t % 60 === 0, s = ((t / 60) % 24 + 24) % 24; c += `<path d="M${x} 0V${bas ? 20 : t % 30 ? 9 : 14}"/>${bas ? `<text x="${x}" y="40">${iki(o.saat12 ? s % 12 || 12 : s)}</text>` : ""}`; }
        e.querySelector("span").innerHTML = `<svg viewBox="0 0 300 44" stroke="currentColor" stroke-width="2">${c}</svg>`;
      },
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
    ay: {
      ad: "Ay takvimi", kart: 1, iki: 1, yazi: 1, sinif: "ds-ay", kur: e => sirala(e, "ust", "gunler"),
      yaz(e, o, n) {
        const g = n.toDateString();
        if (e._g === g) return;                              // günde bir kez kurulur
        e._g = g; e.firstChild.textContent = gunAd(n, { month: "long", year: "numeric" });
        e.lastChild.replaceChildren(...[..."PSÇPCCP"].map(h => yeniEl("b", "", h)), ...ayGunleri(n).map(d => yeniEl("span", d === String(n.getDate()) ? "bugun" : "", d)));
      },
    },
    serit: {
      ad: "Gün şeridi", kart: 1, iki: 1, yazi: 1, sinif: "ds-serit",             // bugün ortada
      yaz: (e, o, n) => diz(e, [-3, -2, -1, 0, 1, 2, 3].map(k => { const d = new Date(n.getFullYear(), n.getMonth(), n.getDate() + k); return gunAd(d, { weekday: "short" }) + " " + d.getDate(); }), undefined,
        () => yeniEl("div"), (c, p) => c.replaceChildren(...p.split(" ").map(m => yeniEl("span", "", m)))),
    },
    rozet: { ad: "Rozet", kart: 1, yazi: 1, sinif: "ds-rozet", yaz(e, o, n) { const m = gunAd(n, TARIH_BICIM.uzun[1]); if (e.textContent !== m) e.textContent = m; } },
    egik: { ad: "Gün / ay", iki: 1, yazi: 1, sinif: "ds-egik", yaz: (e, o, n) => diz(e, [iki(n.getDate()), iki(n.getMonth() + 1)], "/", () => yeniEl("span"), metinYaz) },
    yil: { ad: "Yıl çubuğu", iki: 1, yazi: 1, sinif: "ds-yol", kur: cubukKur, yaz: (e, o, n) => cubukYaz(e, `${n.getFullYear()} · %${Math.floor(yilOrani(n) * 100)}`, yilOrani(n)) },
    hafta: {
      ad: "Hafta", kart: 1, sinif: "ds-hafta", kur: e => sirala(e, "", "", "", "", "", "", ""),
      yaz(e, o, n) { yazSirayla(e, ..."PSÇPCCP"); [...e.children].forEach((c, i) => c.classList.toggle("bugun", i === (n.getDay() + 6) % 7)); },
    },
    buyukgun: {
      ad: "Büyük gün", yazi: 1, sinif: "ds-buyukgun", kur(e) { sirala(e, "gun", "yan"); sirala(e.lastChild, "", ""); },
      yaz(e, o, n) { const g = String(n.getDate()); if (e.firstChild.textContent !== g) e.firstChild.textContent = g; yazSirayla(e.lastChild, gunAd(n, { month: "long" }), gunAd(n, { weekday: "long" })); },
    },
    baslik: {
      ad: "Gün başlığı", iki: 1, yazi: 1, sinif: "ds-gunbaslik", kur: e => sirala(e, "gun", "alt"),
      yaz: (e, o, n) => yazSirayla(e, buyut_(gunAd(n, { weekday: "long" })), buyut_(gunAd(n, { day: "numeric", month: "long", year: "numeric" }))),
    },
    dikserit: {
      ad: "Dikey şerit", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-dikserit", kur: e => sirala(e, "yan", "gun", "yan"),
      yaz: (e, o, n) => yazSirayla(e, buyut_(gunAd(n, { weekday: "long" })), String(n.getDate()), buyut_(gunAd(n, { month: "long" }))),
    },
    cumle: {
      ad: "Cümle", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-cumle", kur: e => sirala(e, "", "gun", "alt"),
      yaz: (e, o, n) => yazSirayla(e, "Bugün günlerden", gunAd(n, { weekday: "long" }), `${gunAd(n, TARIH_BICIM.ay[1])}, yılın ${yilGunu(n)}. günü`),
    },
    ayhalka: {
      ad: "Ay halkası", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-ayhalka", kur(e) { e.append(svgEl("", ""), yeniEl("div")); sirala(e.lastChild, "gun", ""); },
      yaz(e, o, n) {
        const g = n.toDateString();
        if (e._g === g) return;
        e._g = g; yazSirayla(e.lastChild, String(n.getDate()), gunAd(n, { month: "long" }));
        const son = ayGunleri(n).filter(Boolean).length;
        e.firstChild.innerHTML = `<svg viewBox="0 0 100 100" stroke="currentColor" stroke-width="4.6" stroke-linecap="round">${Array.from({ length: son }, (_, i) => `<path class="${i + 1 === n.getDate() ? "bugun" : i < n.getDate() ? "gecen" : ""}" d="M50 ${i + 1 === n.getDate() ? 2 : 5}V11" transform="rotate(${i * 360 / son} 50 50)"/>`).join("")}</svg>`;
      },
    },
    yilharita: {
      ad: "Yıl haritası", iki: 1, yazi: 1, gecissiz: 1, sinif: "ds-yilharita", kur: e => sirala(e, "", "alt"),                         // her satır bir ay, her nokta bir gün
      yaz(e, o, n) {
        const g = n.toDateString(), y = n.getFullYear(), a = n.getMonth(), d = n.getDate();
        if (e._g === g) return;
        e._g = g; e.lastChild.textContent = `${gunAd(n, TARIH_BICIM.uzun[1])}, kalan ${yilGunu(new Date(y, 11, 31)) - yilGunu(n)} gün`;
        let c = "";
        for (let i = 0; i < 12; i++) for (let j = 1, son = new Date(y, i + 1, 0).getDate(); j <= son; j++) { const bu = i === a && j === d; c += `<circle cx="${j * 10 - 5}" cy="${i * 10 + 5}" r="${bu ? 4.6 : 3}"${bu ? ' class="bugun"' : i < a || i === a && j < d ? "" : ' opacity=".22"'}/>`; }
        e.firstChild.innerHTML = `<svg viewBox="0 0 310 120" fill="currentColor">${c}</svg>`;
      },
    },
    evre: {
      ad: "Ayın evresi", yazi: 1, gecissiz: 1, sinif: "ds-evre", kur(e) { e.append(svgEl("", ""), yeniEl("div")); sirala(e.lastChild, "", "alt"); },
      yaz(e, o, n) {
        const g = n.toDateString();
        if (e._g === g) return;
        const p = ayEvresi(n), k = Math.cos(2 * Math.PI * p);
        e._g = g; yazSirayla(e.lastChild, gunAd(n, TARIH_BICIM.uzun[1]), evreAd(p));
        e.firstChild.innerHTML = `<svg viewBox="0 0 100 100" fill="currentColor"><circle cx="50" cy="50" r="47" opacity=".14"/><path d="M50 3A47 47 0 0 1 50 97A${(Math.abs(k) * 47).toFixed(2)} 47 0 0 ${k > 0 ? 0 : 1} 50 3Z"${p > .5 ? ' transform="rotate(180 50 50)"' : ""}/><g fill="#000" opacity=".1"><circle cx="38" cy="36" r="10"/><circle cx="62" cy="60" r="13"/><circle cx="60" cy="27" r="6"/><circle cx="33" cy="66" r="7"/></g></svg>`;
      },
    },
    damga: {
      ad: "Posta damgası", yazi: 1, gecissiz: 1, sinif: "ds-damga",
      yaz(e, o, n) {
        const g = n.toDateString();
        if (e._g === g) return;
        e._g = g; e._no ??= ++ampulNo;
        e.innerHTML = `<svg viewBox="0 0 176 120" fill="none" stroke="currentColor"><defs><path id="ds-d${e._no}" d="M18 60A42 42 0 0 1 102 60"/><path id="ds-e${e._no}" d="M9.5 60A50.5 50.5 0 0 0 110.500 60"/></defs>
          <circle cx="60" cy="60" r="57" stroke-width="2.6"/><circle cx="60" cy="60" r="36" stroke-width="1.6"/>${[0, 1, 2, 3].map(i => `<path d="M118 ${39 + i * 14}q7-7 14 0t14 0t14 0t14 0" stroke-width="2.4"/>`).join("")}
          <g fill="currentColor" stroke="none" text-anchor="middle"><text font-size="12"><textPath href="#ds-d${e._no}" startOffset="50%"></textPath></text><text font-size="12"><textPath href="#ds-e${e._no}" startOffset="50%"></textPath></text><text class="gun" x="60" y="61" font-size="42" dominant-baseline="central"></text></g></svg>`;
        const [a, b] = e.querySelectorAll("textPath"); a.textContent = buyut_(gunAd(n, { weekday: "long" })); b.textContent = buyut_(gunAd(n, { month: "long", year: "numeric" })); e.querySelector(".gun").textContent = n.getDate();
      },
    },
  },
  muzik: Object.fromEntries(Object.entries(MUZIK).map(([k, m]) => [k, {
    ...m, yazi: 1, sinif: "ds-muzik ds-m-" + k, yaz: muzikYaz[k],
    kur(e) {
      const y = yeniEl("div"), img = yeniEl("img"); img.alt = "";
      if (k === "kayan") { const p = yeniEl("p"); for (let i = 0; i < 2; i++) { const s = yeniEl("s"); s.append(yeniEl("b"), yeniEl("span")); p.append(s); } y.append(p); } else y.append(yeniEl("b"), yeniEl("span"));
      if (m.ek) y.insertAdjacentHTML("beforeend", m.ek);     // yalnızca bu dosyadaki sabit parçalar
      if (["kaset", "polaroid", "bilet", "bulanik", "sure"].includes(k)) { y.prepend(img); e.append(y); } else e.append(img, y);
      if (m.on) { e.insertAdjacentHTML("afterbegin", m.on); if (k === "kilif") e.firstChild.append(img); }
    },
  }])),
  cubuk: Object.fromEntries(Object.entries(SES).map(([k, m]) => [k, { ...m, iki: 1, sinif: "ds-ses ds-s-" + k, kur: e => e.append(yeniEl("canvas")) }])),
  hava: {
    duz: { ad: "Düz", yazi: 1, sinif: "ds-buyukgun ds-havadurumu", kur: havaKur, yaz: havaYaz_ },
    kart: { ad: "Kart", kart: 1, yazi: 1, sinif: "ds-buyukgun ds-havadurumu ds-havakart", kur: havaKur, yaz: havaYaz_ },
    ...havaModelleri,
  },
  metin: {
    duz: { ad: "Kendi yazın", yazi: 1, sinif: "ds-metin", yaz: (e, o, n, s) => yaziYaz(e, o, jetonlu(o.metin, n, s)) },
    selam: { ad: "Selamlama", yazi: 1, sinif: "ds-metin", yaz: (e, o, n) => yaziYaz(e, o, `${selam(n.getHours())} ${o.isim}`.trim()) },
  },
  resim: { duz: { ad: "Resim", sinif: "ds-resim", kur(e, o) { const g = yeniEl("img"), dis = yeniEl("div"), ic = yeniEl("div"); g.alt = ""; g.src = o.adres || o.dosya || ""; ic.append(g); dis.append(ic); e.append(dis); } } },
};
const modeli = o => MODEL[o.tur][o.model] || Object.values(MODEL[o.tur])[0];

// ---- yazı: kavis ve harf harf canlandırma ----
// kare: harfin (i / n) hareketi, sure: bir turu (saniye, hız 50 iken). harfsiz: yazı harflere bölünmeden CSS ile uygulanır.
const belirt = (i, n, adim, T, yumusak) => { const a = Math.min(.9, i * adim / T); return [{ opacity: 0, offset: 0 }, { opacity: 0, offset: a }, { opacity: 1, offset: Math.min(.93, a + yumusak / T) }, { opacity: 1, offset: .94 }, { opacity: 0, offset: .97 }, { opacity: 0, offset: 1 }]; };
const CANLI = {
  yok: { ad: "Yok", harfsiz: 1 }, akis: { ad: "Renk akışı", harfsiz: 1, sure: () => 4, kayma: .15, kare: () => [{ color: "var(--r1)" }, { color: "var(--r2)" }, { color: "var(--r1)" }] },        // kare: yalnızca kavisli yazıda
  daktilo: { ad: "Daktilo", sure: n => n * .12 + 4, kare: (i, n) => belirt(i, n, .12, n * .12 + 4, .001) },
  belir: { ad: "Harf harf belirme", sure: n => n * .08 + 6, kare: (i, n) => belirt(i, n, .08, n * .08 + 6, .9) },
  dalga: { ad: "Dalgalanma", sure: () => 2.4, kayma: .12, kare: () => [{ translate: "0 .1em", easing: "ease-in-out" }, { translate: "0 -.1em", easing: "ease-in-out" }, { translate: "0 .1em" }] },
  hop: { ad: "Sırayla zıplama", sure: n => n * .1 + 2, kayma: -.1, kare: (i, n) => { const o = .5 / (n * .1 + 2); return [{ translate: "0 0", offset: 0, easing: "ease-out" }, { translate: "0 -.3em", offset: o / 2, easing: "ease-in" }, { translate: "0 0", offset: o }, { translate: "0 0", offset: 1 }]; } },
  titre: { ad: "Titreme", sure: () => .9, kare: i => Array.from({ length: 7 }, (_, j) => ({ translate: j % 6 ? `${(Math.sin(i * 7 + j * 5) * .025).toFixed(3)}em ${(Math.cos(i * 3 + j * 11) * .03).toFixed(3)}em` : "0 0", easing: "steps(1)" })) },
};
const harfAyir = m => [...new Intl.Segmenter("tr").segment(m)].map(h => h.segment);

function yaziYaz(ic, o, ham) {
  const m = HARF[o.harf](ham), canli = CANLI[o.canli] || CANLI.yok, harfli = !!(o.egri || !canli.harfsiz);
  ic.classList.toggle("ds-harfli", harfli);
  if (!harfli) { ic.classList.remove("ds-kavisli"); if (ic._harf || ic.textContent !== m) ic.textContent = m; ic._harf = ""; ic.style.width = ic.style.height = ""; return; }
  const d = ic.parentNode.style, k = [m, o.egri, o.gecisAci, o.canli, o.canliHiz, o.hiza, o.satir, d.fontSize, d.fontFamily, d.fontWeight, d.fontStyle, d.letterSpacing].join("|");
  if (ic._harf === k) return;
  // shortcut: 120 harften uzun yazı kelime kelime oynar (her harf ayrı katman olur), gerekirse tuvale çizilir
  const uzun = m.length > 120 && !o.egri, satirlar = m.split("\n").map(s => { const d = yeniEl("div"); d.append(...(uzun ? s.match(/\s+|\S+/g) || [] : harfAyir(s)).map(h => yeniEl("u", "ds-harf", h))); return d; });
  ic.style.width = ic.style.height = ""; ic.replaceChildren(...satirlar);
  if (!ic.offsetWidth) return;                               // henüz sayfada değil: ölçü yok, sonraki saniyede yeniden denenir
  ic._harf = k;
  if (o.egri) kavisle(ic, o, satirlar);
  ic.classList.toggle("ds-kavisli", !!o.egri);
  const W = ic.offsetWidth, H = ic.offsetHeight, harfler = [...ic.querySelectorAll("u")], n = harfler.length, hiz = o.canliHiz / 50;
  harfler.forEach((h, i) => {
    h.style.backgroundSize = `${W}px ${H}px`; h.style.backgroundPosition = `${-h.offsetLeft}px ${-h.offsetTop}px`;       // renk geçişi harf harf değil, yazının bütününe
    if (!canli.kare) return;
    const sure = canli.sure(n) * 1000 / hiz;
    h.animate(canli.kare(i, n), { duration: sure, iterations: Infinity, delay: canli.kayma ? canli.kayma > 0 ? i * canli.kayma * 1000 / hiz - sure * 9 : -i * canli.kayma * 1000 / hiz : 0 });
  });
}
// Satırlar iç içe yaylara dizilir. egri: -100..100; ±100'de yazı neredeyse tam bir daire olur, eksi değerde aşağı kıvrılır.
function kavisle(ic, o, satirlar) {
  const en = satirlar.map(s => s.lastChild ? s.lastChild.offsetLeft + s.lastChild.offsetWidth - s.firstChild.offsetLeft : 0), uz = Math.max(1, ...en), boy = satirlar[0].offsetHeight || 1;
  const yon = Math.sign(o.egri), aci = Math.abs(o.egri) / 100 * Math.PI * 1.9, R = uz / aci, F = aci / 2, cukur = R * (1 - Math.cos(F)), pay = boy * Math.sin(Math.min(F, Math.PI / 2));
  const W = 2 * (R * Math.sin(Math.min(F, Math.PI / 2)) + pay), H = cukur + boy * (satirlar.length + (F > Math.PI / 2 ? 1 : 0)), yer = [];
  satirlar.forEach((s, j) => [...s.children].forEach(h => {
    const r = Math.max(boy * .6, R - yon * j * boy), f = (h.offsetLeft - s.firstChild.offsetLeft + h.offsetWidth / 2 - en[j] / 2) / r;
    yer.push([h, W / 2 + r * Math.sin(f) - h.offsetWidth / 2, yon > 0 ? R - r * Math.cos(f) : r * Math.cos(f) - R * Math.cos(F) + (F > Math.PI / 2 ? boy : 0), f * yon]);
  }));
  const p = parseFloat(getComputedStyle(ic).paddingTop);
  ic.style.width = W + 2 * p + "px"; ic.style.height = H + 2 * p + "px";
  // Döndürülen harfte background-clip: text bazı açılarda kaybolur: kavisli yazıda her harf geçişteki yerinin tek rengini alır (--t).
  const g = o.gecisAci * Math.PI / 180, S = Math.sin(g), C = Math.cos(g), L = Math.abs(W * S) + Math.abs(H * C);
  for (const [h, x, y, f] of yer) {
    const t = .5 + ((x + h.offsetWidth / 2 - W / 2) * S - (y + boy / 2 - H / 2) * C) / L;
    h.style.cssText = `position:absolute;left:${x + p}px;top:${y + p}px;transform:rotate(${f}rad);--t:${Math.min(100, Math.max(0, (t * 2 - .5) * 100)).toFixed(1)}%`;
  }
}

const OGE_BICIM = `
.ds-oge { position: absolute; white-space: nowrap; line-height: 1.1; text-align: center; font-variant-numeric: tabular-nums; }
.ds-oge img { pointer-events: none; } .ds-oto { transition: color 1s; }
.ds-ic { padding: .5em; margin: -.5em; }
.ds-ic svg { display: block; overflow: visible; width: 100%; height: 100%; }
.ds-suz { filter: var(--golge) drop-shadow(0 0 var(--p) var(--parlak)) drop-shadow(0 0 calc(var(--p) * 2.5) var(--parlak)); }
.ds-iki { color: transparent !important; background: linear-gradient(var(--r1) 25%, var(--r2) 75%); -webkit-background-clip: text; background-clip: text; }
.ds-ayrac { transition: opacity .15s; } .ds-son .ds-ayrac { opacity: .15; }
.ds-ef-nabiz { animation: ds-nabiz var(--sure) ease-in-out infinite alternate; }
@keyframes ds-nabiz { from { filter: var(--golge) drop-shadow(0 0 0 var(--parlak)) drop-shadow(0 0 0 var(--parlak)); } }
.ds-ef-isilti { -webkit-mask: linear-gradient(110deg, rgba(0,0,0,var(--sonuk)) 42%, #000 50%, rgba(0,0,0,var(--sonuk)) 58%) 100% 0 / 300% 100%; mask: linear-gradient(110deg, rgba(0,0,0,var(--sonuk)) 42%, #000 50%, rgba(0,0,0,var(--sonuk)) 58%) 100% 0 / 300% 100%; animation: ds-isilti var(--sure) linear infinite; }
@keyframes ds-isilti { 70%, to { -webkit-mask-position: 0 0; mask-position: 0 0; } }
.ds-ef-titreme { animation: ds-titreme var(--sure) steps(1) infinite; }
@keyframes ds-titreme { 0%, 100% { opacity: 1; } 41% { opacity: .35; } 42% { opacity: 1; } 43.5% { opacity: .2; } 45% { opacity: .9; } 46% { opacity: .4; } 47% { opacity: 1; } 78% { opacity: .55; } 79% { opacity: 1; } }
.ds-ef-gokkusagi { animation: ds-gokkusagi var(--sure) linear infinite; }
@keyframes ds-gokkusagi { 0%, 100% { color: #ff5c5c; } 17% { color: #ffb84d; } 33% { color: #f4f45a; } 50% { color: #5cf08a; } 67% { color: #57b8ff; } 83% { color: #c07bff; } }
.ds-yildizlar { position: absolute; inset: -.1em; pointer-events: none; color: var(--yildiz); }
.ds-yildizlar u { position: absolute; width: max(.16em, 5px); aspect-ratio: 1; margin: -.08em; background: currentColor; clip-path: polygon(50% 0, 58% 42%, 100% 50%, 58% 58%, 50% 100%, 42% 58%, 0 50%, 42% 42%); transform: scale(0); animation: ds-yildiz var(--sure) ease-in-out infinite; }
@keyframes ds-yildiz { 0%, 60%, 100% { transform: scale(0) rotate(0); } 30% { transform: scale(var(--b)) rotate(90deg); } }
.ds-yd-bocek u { border-radius: 50%; clip-path: none; box-shadow: 0 0 .3em currentColor; transform: none; opacity: 0; animation-name: ds-bocek; }
@keyframes ds-bocek { 0%, 100% { opacity: 0; translate: 0 0; } 25% { opacity: .9; translate: .5em -.35em; } 50% { opacity: .25; translate: .15em -.7em; } 75% { opacity: 1; translate: -.4em -.3em; } }
.ds-yd-kivilcim u { width: max(.07em, 3px); border-radius: 50%; clip-path: none; box-shadow: 0 0 .15em currentColor; transform: none; opacity: 0; animation-name: ds-kivilcim; animation-timing-function: ease-out; }
@keyframes ds-kivilcim { 0% { opacity: 0; translate: 0 .3em; } 20% { opacity: 1; } 100% { opacity: 0; translate: calc((var(--b) - 1) * .8em) -1.3em; } }
.ds-ef-neonakis { animation: ds-neonakis var(--sure) linear infinite; }
@keyframes ds-neonakis { ${["#ff3b5c", "#ffa63b", "#f2f24a", "#3bf08a", "#3bb2ff", "#b45cff", "#ff3b5c"].map((r, i) => `${(i * 100 / 6).toFixed(1)}% { filter: var(--golge) drop-shadow(0 0 var(--p) ${r}) drop-shadow(0 0 calc(var(--p) * 2.5) ${r}); }`).join(" ")} }
.ds-ef-alev { animation: ds-alev var(--sure) ease-in-out infinite; }
@keyframes ds-alev { ${[[0, .5, .3, 1], [22, .3, .6, 1.5], [45, .6, .4, .9], [68, .35, .7, 1.7], [100, .5, .3, 1]].map(([y, a, b, c]) => `${y}% { filter: var(--golge) drop-shadow(0 calc(var(--p) * -${b}) calc(var(--p) * ${a}) var(--parlak)) drop-shadow(0 calc(var(--p) * -${c}) calc(var(--p) * 1.3) var(--parlak)); }`).join(" ")} }
.ds-ef-glitch { animation: ds-glitch var(--sure) steps(1) infinite; }
@keyframes ds-glitch { ${[[0, 0, 0], [62, 1, 0], [64, -1.6, .5], [66, .7, -.4], [68, 0, 0], [86, -1, .3], [88, 1.8, 0], [90, 0, 0]].map(([y, x, k]) => `${y}% { translate: calc(var(--guc) * ${x * .06}em) calc(var(--guc) * ${k * .06}em); filter: var(--golge)${x ? ` drop-shadow(calc(var(--guc) * ${x * .09}em) 0 0 #ff2d6faa) drop-shadow(calc(var(--guc) * ${x * -.12}em) 0 0 #22e6ffaa)` : ""}; }`).join(" ")} }
.ds-ef-nefes { animation: ds-nefes var(--sure) ease-in-out infinite; } @keyframes ds-nefes { 50% { opacity: var(--sonuk); } }
.ds-ef-suzul { animation: ds-suzul var(--sure) ease-in-out infinite; } @keyframes ds-suzul { 50% { translate: 0 calc(var(--guc) * -.4em); } }
.ds-ef-salin { transform-origin: 50% 0; animation: ds-salin var(--sure) ease-in-out infinite; } @keyframes ds-salin { 0%, 100% { rotate: calc(var(--guc) * -8deg); } 50% { rotate: calc(var(--guc) * 8deg); } }
.ds-ef-kalp { animation: ds-kalp var(--sure) ease-in-out infinite; } @keyframes ds-kalp { 0%, 45%, 100% { scale: 1; } 12%, 32% { scale: calc(1 + var(--guc) * .14); } 22% { scale: 1.01; } }
.ds-ef-zipla { transform-origin: 50% 100%; animation: ds-zipla var(--sure) infinite; } @keyframes ds-zipla { 0%, 100% { translate: 0 0; animation-timing-function: ease-out; } 30% { translate: 0 calc(var(--guc) * -.7em); animation-timing-function: ease-in; } 60% { translate: 0 0; animation-timing-function: ease-out; } 74% { translate: 0 calc(var(--guc) * -.18em); animation-timing-function: ease-in; } 86% { translate: 0 0; } }
.ds-ef-donus { animation: ds-donus var(--sure) linear infinite; } @keyframes ds-donus { to { rotate: 1turn; } }
.ds-oge:has(> .ds-ef-ucboyut) { perspective: 9em; } .ds-ef-ucboyut { animation: ds-ucboyut var(--sure) ease-in-out infinite; } @keyframes ds-ucboyut { 0%, 100% { rotate: y calc(var(--guc) * -50deg); } 50% { rotate: y calc(var(--guc) * 50deg); } }
.ds-ef-yakinlas > div > div { overflow: hidden; } .ds-ef-yakinlas img { animation: ds-yakinlas var(--sure) ease-in-out infinite; } @keyframes ds-yakinlas { 50% { scale: calc(1 + var(--guc) * .5); } }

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
.ds-havadurumu .kaynak { font-size: .42em; opacity: .65; } .ds-havakart { padding: .5em .8em; margin: 0; background: var(--kart); border-radius: .6em; }
.ds-tahmin { line-height: 1.25; } .ds-tahmin .kaynak { font-size: .42em; opacity: .65; padding-top: .3em; } .ds-tahmin .silik, .ds-tahmin small, .ds-tahmin s { opacity: .65; text-decoration: none; } .ds-tahmin small { font-size: .6em; } .ds-tahmin b { font-weight: 600; }
.ds-tahmin .simge { font-size: 2.4em; line-height: 1.15; } .ds-tahmin .buyuk { font-size: 2.2em; line-height: 1.1; } .ds-tahmin .baslik { font-weight: 600; padding-bottom: .4em; } .ds-tahmin .ust { display: flex; align-items: center; justify-content: center; gap: .5em; text-align: left; }
.ds-tkart { padding: .7em .9em; margin: 0; background: var(--kart); border-radius: .6em; } .ds-t-rozet { display: flex; align-items: baseline; gap: .6em; padding: .4em 1em; border-radius: 2em; }
.ds-tahmin .dizi { display: flex; justify-content: center; gap: 1em; } .ds-tahmin .dizi > div { display: grid; min-width: 2em; } .ds-tahmin .dizi span { font-size: 1.4em; } .ds-t-ayrinti .dizi { padding-top: .6em; } .ds-t-ayrinti .dizi b { font-size: .8em; }
.ds-t-hafta .hgun { display: grid; grid-template-columns: 6em 1.6em 2.2em 7em 2.2em; align-items: center; gap: .4em; line-height: 1.7; } .ds-t-hafta .hgun > :first-child { text-align: left; } .ds-t-hafta i { position: relative; height: .3em; border-radius: 1em; background: color-mix(in srgb, currentColor 20%, transparent); } .ds-t-hafta u { position: absolute; top: 0; bottom: 0; min-width: .3em; border-radius: 1em; background: var(--r2); }
.ds-tahmin svg { display: block; margin: 0 auto; overflow: visible; } .ds-tahmin svg text { fill: currentColor; font-size: 12px; text-anchor: middle; letter-spacing: 0; } .ds-tahmin svg .iz { stroke: currentColor; stroke-width: 1.5; opacity: .35; } .ds-tahmin svg .cizgi { stroke: var(--r2); stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; } .ds-tahmin svg .dolgu { fill: var(--r2); opacity: .25; } .ds-tahmin svg circle:not(.iz), .ds-tahmin svg .ok { fill: var(--r2); }
.ds-t-egri svg { width: 15em; } .ds-t-gunes svg { width: 11em; } .ds-t-gunes .uclar { display: flex; justify-content: space-between; gap: 1em; } .ds-t-ruzgar { text-align: left; } .ds-t-ruzgar .ic:has(svg) { display: flex; align-items: center; gap: .8em; } .ds-t-ruzgar svg { width: 5.4em; margin: 0; } .ds-t-ruzgar .hiz { font-size: 1.5em; }
.ds-t-yagis .cubuklar { display: flex; gap: .25em; } .ds-t-yagis .cubuklar > div { display: flex; flex-direction: column; justify-content: flex-end; width: .9em; height: 4.4em; } .ds-t-yagis .cubuklar i { border-radius: .2em; background: var(--r2); } .ds-t-yagis small { line-height: 1.5; }
.ds-kontur { -webkit-text-stroke: .022em currentColor; -webkit-text-fill-color: transparent; }
.ds-ikiton span:first-child { font-weight: 700; } .ds-ikiton span + span { color: var(--r2); margin-left: .08em; }
.ds-kutular { display: flex; gap: .18em; } .ds-kutular span { min-width: 1.7em; padding: .16em .2em .12em; background: var(--kart); border-radius: .16em; }
.ds-kutular span::after { display: block; font-size: .17em; line-height: 1.6; letter-spacing: .12em; opacity: .65; content: "SAAT"; } .ds-kutular span:nth-child(2)::after { content: "DAKİKA"; } .ds-kutular span:nth-child(3)::after { content: "SANİYE"; }
.ds-matris { transform: none; } .ds-matris .ds-hane { width: .72em; }
.ds-terminal { font-family: Consolas, monospace; } .ds-terminal::after { content: ""; display: inline-block; width: .5em; height: .85em; margin-left: .15em; vertical-align: -.1em; background: currentColor; animation: ds-imlec 1.1s steps(1) infinite; }
@keyframes ds-imlec { 50% { opacity: 0; } }
.ds-ikili { display: flex; gap: .12em; } .ds-ikili span:nth-child(2n+3) { margin-left: .14em; } .ds-ikili div { width: .24em; height: .24em; margin: .06em; border-radius: 50%; background: currentColor; opacity: .14; } .ds-ikili .yanik { opacity: 1; box-shadow: 0 0 .12em currentColor; }
.ds-yorunge > div { font-size: .62em; } .ds-yorunge .dolan:nth-of-type(4) { opacity: .75; } .ds-yorunge .dolan:nth-of-type(6) { opacity: .5; }
.ds-yol .yol { height: .09em; min-width: 2.6em; margin-top: .12em; border-radius: 1em; background: color-mix(in srgb, currentColor 22%, transparent); overflow: hidden; } .ds-yol .yol i { display: block; height: 100%; border-radius: 1em; background: var(--r2); }
.ds-ay { padding: .7em .8em; margin: 0; background: var(--kart); border-radius: .5em; font-size: .6em; } .ds-ay .ust { font-size: 1.15em; font-weight: 700; padding-bottom: .5em; }
.ds-ay .gunler { display: grid; grid-template-columns: repeat(7, 1.9em); line-height: 1.9em; } .ds-ay b { font-weight: 400; opacity: .5; } .ds-ay .bugun { background: var(--r2); border-radius: 50%; }
.ds-serit { display: flex; gap: .2em; padding: .35em; margin: 0; background: var(--kart); border-radius: .5em; } .ds-serit div { width: 2em; padding: .3em 0; border-radius: .35em; opacity: .55; } .ds-serit div:nth-child(4) { background: var(--r2); opacity: 1; }
.ds-serit span { display: block; } .ds-serit span:first-child { font-size: .55em; }
.ds-rozet { padding: .35em 1em; margin: 0; background: var(--kart); border-radius: 2em; }
.ds-egik .ds-ayrac { color: var(--r2); margin: 0 .08em; font-weight: 300; }
/* editörün sayfasında kutu ölçüsü border-box, duvar kağıdında content-box: yeni modeller ikisinde de aynı dursun */
:is(.ds-kelime, .ds-gunes, .ds-cetvel, .ds-ayhalka, .ds-yilharita, .ds-damga, .ds-m-kaset .pencere) { box-sizing: content-box; } :is(.ds-m-sure, .ds-m-kaset, .ds-m-polaroid, .ds-m-bilet, .ds-m-bulanik, .ds-m-kayan) > div, .ds-m-kayan s { box-sizing: border-box; }
.ds-kelime { display: grid; grid-template-columns: repeat(12, 1.35em); font-size: .19em; line-height: 1.3; letter-spacing: 0; padding: 1em; margin: -1em; } .ds-kelime span { opacity: .16; transition: opacity .6s; } .ds-kelime .yanik { opacity: 1; font-weight: 700; }
.ds-gunes { width: 4.6em; } .ds-gunes > span { display: block; } .ds-gunes > div { margin-top: -1.36em; line-height: 1.2; font-size: .9em; } .ds-gunes .gecen { stroke: var(--r2); } .ds-gunes > span { position: relative; }
.ds-makara { display: flex; gap: .24em; } .ds-makara div { height: 2.3em; overflow: hidden; -webkit-mask: linear-gradient(#0000, #000 38%, #000 62%, #0000); mask: linear-gradient(#0000, #000 38%, #000 62%, #0000); } .ds-makara span { display: block; line-height: 1; opacity: .5; scale: .62; } .ds-makara span:nth-child(2) { opacity: 1; scale: 1; line-height: 1.15; margin: -.09em 0; } .ds-makara p { padding: .17em .04em; margin-top: -.5em; }
.ds-makara .don { animation: ds-makara .5s cubic-bezier(.3, 1.3, .5, 1); } @keyframes ds-makara { from { translate: 0 .85em; } }
.ds-roma .rakam { fill: currentColor; stroke: none; font: 17px Cambria, Georgia, serif; letter-spacing: 0; text-anchor: middle; dominant-baseline: central; }
.ds-dergi { display: flex; align-items: center; gap: .1em; text-align: left; } .ds-dergi .sa { font-size: 1.5em; font-weight: 800; line-height: .95; letter-spacing: -.04em; } .ds-dergi .dk { font-size: .72em; line-height: 1; color: var(--r2); word-spacing: -.05em; } .ds-dergi .gun { font-size: .19em; line-height: 1.35; opacity: .8; } .ds-dergi .dk + .gun { margin-top: .5em; font-weight: 700; opacity: 1; }
.ds-dolan { position: relative; font-weight: 800; } .ds-dolan > div { -webkit-text-stroke: .018em currentColor; -webkit-text-fill-color: color-mix(in srgb, currentColor 8%, transparent); } .ds-dolan .su { position: absolute; inset: .5em; color: var(--r2); -webkit-text-stroke-color: transparent; -webkit-text-fill-color: var(--r2); }
.ds-katli { font-weight: 800; text-shadow: ${Array.from({ length: 9 }, (_, i) => `${((i + 1) * .011).toFixed(3)}em ${((i + 1) * .011).toFixed(3)}em var(--r2)`).join(", ")}; }
.ds-cetvel { width: 5em; } .ds-cetvel .serit { position: relative; margin-top: .06em; -webkit-mask: linear-gradient(90deg, #0000, #000 22%, #000 78%, #0000); mask: linear-gradient(90deg, #0000, #000 22%, #000 78%, #0000); } .ds-cetvel span { display: block; height: .733em; } .ds-cetvel text { font-size: 18px; letter-spacing: 0; fill: currentColor; stroke: none; text-anchor: middle; }
.ds-cetvel i { position: absolute; left: 50%; top: -.03em; width: .045em; height: .42em; margin-left: -.0225em; border-radius: 1em; background: var(--r2); }
.ds-gunbaslik .gun { font-size: 2.1em; font-weight: 700; line-height: 1.05; letter-spacing: .16em; margin-right: -.16em; } .ds-gunbaslik .alt { display: flex; align-items: center; justify-content: center; gap: .8em; font-size: .72em; margin-top: .35em; letter-spacing: .14em; } .ds-gunbaslik .alt::before, .ds-gunbaslik .alt::after { content: ""; flex: 1; min-width: 1.2em; height: .09em; background: var(--r2); }
.ds-dikserit { display: flex; flex-direction: column; align-items: center; gap: .35em; } .ds-dikserit .yan { writing-mode: vertical-rl; rotate: 180deg; line-height: 1.1; letter-spacing: .22em; margin-top: -.22em; font-size: .8em; } .ds-dikserit .gun { font-size: 1.9em; line-height: 1.25; font-weight: 700; padding: 0 .12em; border: solid var(--r2); border-width: .05em 0; }
.ds-cumle { text-align: left; line-height: 1.15; } .ds-cumle .gun { font-size: 2.4em; font-weight: 700; color: var(--r2); margin-left: -.04em; } .ds-cumle .alt { opacity: .85; }
.ds-ayhalka { position: relative; width: 5.4em; height: 5.4em; } .ds-ayhalka > span { display: block; height: 100%; } .ds-ayhalka path { opacity: .22; } .ds-ayhalka .gecen, .ds-ayhalka .bugun { stroke: var(--r2); opacity: 1; } .ds-ayhalka .gecen { opacity: .7; } .ds-ayhalka > div { position: absolute; inset: 0; display: grid; place-content: center; } .ds-ayhalka .gun { font-size: 2em; line-height: 1; } .ds-ayhalka .gun + div { font-size: .72em; line-height: 1.3; }
.ds-yilharita { width: 8.2em; } .ds-yilharita .bugun { fill: var(--r2); } .ds-yilharita .alt { display: flex; justify-content: center; font-size: .5em; margin-top: .7em; }
.ds-evre { display: flex; align-items: center; gap: .7em; text-align: left; } .ds-evre > span { width: 3em; height: 3em; } .ds-evre .alt { opacity: .7; font-size: .8em; margin-top: .15em; }
.ds-damga { width: 7em; } .ds-damga svg { rotate: -8deg; } .ds-damga text { letter-spacing: .08em; font-weight: 700; } .ds-damga .gun { letter-spacing: 0; }

.ds-muzik { display: flex; align-items: center; gap: .7em; text-align: left; }
.ds-muzik img { width: 3.4em; height: 3.4em; object-fit: cover; border-radius: calc(var(--kose) * 3.4em); background: #0006; }
.ds-muzik > div { width: calc(14em * var(--gx)); } .ds-muzik b, .ds-muzik div span { display: block; overflow: hidden; text-overflow: ellipsis; line-height: 1.35; font-weight: inherit; }
.ds-muzik div span { opacity: .75; font-size: .8em; }
.ds-m-dikey { flex-direction: column; text-align: center; } .ds-m-dikey img { width: calc(14em * var(--gx)); height: calc(14em * var(--gx)); border-radius: calc(var(--kose) * 14em * var(--gx)); } .ds-m-yazi img, .ds-m-baslik img { display: none !important; }
.ds-m-sag { flex-direction: row-reverse; text-align: right; }
.ds-m-kapak { display: block; position: relative; width: calc(14em * var(--gx)); height: calc(14em * var(--gx)); padding: 0; margin: 0; overflow: hidden; background: #0006; border-radius: calc(var(--kose) * 14em * var(--gx)); } .ds-m-kapak img { width: 100%; height: 100%; border-radius: 0; }
.ds-m-kapak > div { position: absolute; left: 0; bottom: 0; width: 100%; padding: 2.4em .9em .7em; background: linear-gradient(#0000, #000c); }
.ds-m-plak img { width: 6em; height: 6em; border-radius: 50%; border: 1.3em solid transparent; background: repeating-radial-gradient(circle, #0c0c0e 0 .06em, #2a2a30 .09em .13em) border-box; -webkit-mask: radial-gradient(circle, #0000 .2em, #000 .23em); mask: radial-gradient(circle, #0000 .2em, #000 .23em); animation: ds-plak 6s linear infinite; }
.ds-durdu .ds-m-plak img { animation-play-state: paused; } @keyframes ds-plak { to { rotate: 1turn; } }
.ds-m-mini { padding: .35em 1.2em .35em .35em; margin: 0; background: var(--kart); border-radius: 5em; } .ds-m-mini img { width: 2.6em; height: 2.6em; border-radius: 50%; } .ds-m-mini > div { width: calc(9em * var(--gx)); }
.ds-m-baslik > div { width: calc(18em * var(--gx)); } .ds-m-baslik b { font-size: 2.2em; font-weight: 800; line-height: 1.15; } .ds-m-baslik div span { letter-spacing: .12em; }
.ds-muzik u, .ds-muzik s { text-decoration: none; }
.ds-m-sure { padding: 1em; margin: 0; background: var(--kart); border-radius: calc(var(--kose) * 3.4em + .5em); } .ds-m-sure > div { position: relative; width: calc(21em * var(--gx)); min-height: 3.4em; padding-left: 4.3em; } .ds-m-sure img { position: absolute; left: 0; top: 50%; translate: 0 -50%; } .ds-kapaksiz.ds-m-sure > div { padding-left: 0; }
.ds-m-sure .yol { display: block; height: .22em; margin-top: .55em; border-radius: 1em; background: color-mix(in srgb, currentColor 22%, transparent); } .ds-m-sure .yol i { display: block; height: 100%; border-radius: 1em; background: var(--r2); } .ds-m-sure .sureler { display: flex; justify-content: space-between; font-size: .68em; opacity: .75; margin-top: .2em; } .ds-suresiz .yol, .ds-suresiz .sureler { display: none; } .ds-suresiz.ds-m-sure > div { display: grid; align-content: center; }
.ds-m-kilif { gap: 1em; } .ds-m-kilif .kilif { position: relative; flex: none; width: 7.4em; height: 5em; border-radius: calc(var(--kose) * 5em); } .ds-m-kilif .kilif::before { content: ""; position: absolute; left: 0; top: 0; width: 5em; height: 5em; z-index: 1; border-radius: inherit; background: linear-gradient(135deg, #3a3a44, #17171c); box-shadow: .1em 0 .5em #0008; } .ds-m-kilif img { position: relative; z-index: 2; width: 5em; height: 5em; border-radius: inherit; }
.ds-m-kilif i { position: absolute; right: 0; top: .15em; width: 4.7em; height: 4.7em; border-radius: 50%; background: radial-gradient(circle, #111 0 .14em, var(--r2) .17em .85em, #0000 .88em), conic-gradient(from 20deg, #fff0 0 8%, #fff3 14%, #fff0 20% 58%, #fff3 64%, #fff0 70%), repeating-radial-gradient(circle, #0c0c0e 0 .06em, #26262c .09em .13em); animation: ds-plak 5s linear infinite; } .ds-durdu .ds-m-kilif i, .ds-durdu .ds-m-kaset i, .ds-durdu .ds-m-gosterge i, .ds-durdu .ds-m-kayan p { animation-play-state: paused; }
.ds-m-kaset > div { position: relative; width: calc(17.7em * var(--gx)); height: 11.4em; padding: 1em 1.35em; background: linear-gradient(#fff2, #0000 12%), var(--kart); border-radius: .7em; box-shadow: inset 0 0 0 .1em #fff2; overflow: hidden; }
.ds-m-kaset > div::before { content: ""; position: absolute; left: .8em; right: .8em; top: .7em; height: 6em; border-radius: .4em; background: linear-gradient(var(--r2), var(--r2)) 0 100% / 100% 1.1em no-repeat, linear-gradient(#0000 calc(100% - .08em), #0003 0) 0 .25em / 100% 1.25em, #f2ede2; } .ds-m-kaset > div > b, .ds-m-kaset > div > span { position: relative; color: #1d1a17; line-height: 1.25em; font-size: 1em; } .ds-m-kaset > div > span { opacity: .75; }
.ds-m-kaset img { position: absolute; right: 1.2em; top: 1.05em; z-index: 1; width: 2em; height: 2em; border-radius: .15em; } .ds-m-kaset:not(.ds-kapaksiz) > div > b, .ds-m-kaset:not(.ds-kapaksiz) > div > span { margin-right: 2.4em; }
.ds-m-kaset .pencere { position: absolute; left: 50%; top: 3.75em; width: 8em; height: 2.3em; margin-left: -4em; border-radius: .5em; background: #15151a; display: flex; justify-content: space-between; align-items: center; padding: 0 .3em; } .ds-m-kaset .pencere::before { content: ""; position: absolute; left: 2.5em; right: 2.5em; top: .55em; bottom: .55em; background: linear-gradient(90deg, #4a3527 45%, #2a2a32 45%); }
.ds-m-kaset i { width: 1.8em; height: 1.8em; border-radius: 50%; background: radial-gradient(circle, #15151a 34%, #0000 36%), conic-gradient(#e9e9ee 0 9%, #8a8a94 0 16.67%, #e9e9ee 0 25.7%, #8a8a94 0 33.3%, #e9e9ee 0 42.3%, #8a8a94 0 50%, #e9e9ee 0 59%, #8a8a94 0 66.67%, #e9e9ee 0 75.7%, #8a8a94 0 83.3%, #e9e9ee 0 92.3%, #8a8a94 0); animation: ds-plak 4s linear infinite; }
.ds-m-kaset .taban { position: absolute; left: 50%; bottom: 0; width: 9em; height: 1.7em; margin-left: -4.5em; background: #ffffff1f; clip-path: polygon(6% 0, 94% 0, 100% 100%, 0 100%); }
.ds-m-polaroid > div { width: calc(11.4em * var(--gx)); padding: .7em .7em .8em; background: currentColor; border-radius: .15em; text-align: center; rotate: -3deg; } .ds-m-polaroid img { display: block; width: 100%; height: auto; aspect-ratio: 1; border-radius: .08em; margin-bottom: .6em; } .ds-m-polaroid b, .ds-m-polaroid div span { color: var(--kart); } .ds-kapaksiz.ds-m-polaroid > div::before { content: "♪"; display: grid; place-content: center; aspect-ratio: 1; margin-bottom: .15em; font-size: 4em; color: #fff9; background: linear-gradient(135deg, #3a3a44, #17171c); }
.ds-m-bilet > div { position: relative; width: calc(25em * var(--gx)); min-height: 6.6em; padding: .9em 4.6em .9em 6.4em; background: var(--kart); border-radius: .4em; --cen: calc(100% - 3.8em); -webkit-mask: radial-gradient(circle .5em at var(--cen) 0, #0000 97%, #000) top / 100% 51% no-repeat, radial-gradient(circle .5em at var(--cen) 100%, #0000 97%, #000) bottom / 100% 51% no-repeat; mask: radial-gradient(circle .5em at var(--cen) 0, #0000 97%, #000) top / 100% 51% no-repeat, radial-gradient(circle .5em at var(--cen) 100%, #0000 97%, #000) bottom / 100% 51% no-repeat; }
.ds-m-bilet img { position: absolute; left: 0; top: 0; width: 5.4em; height: 100%; border-radius: 0; } .ds-kapaksiz.ds-m-bilet > div { padding-left: 1.2em; } .ds-m-bilet > div::before { content: "ŞU AN ÇALIYOR"; display: block; font-size: .6em; letter-spacing: .14em; color: var(--r2); font-weight: 700; line-height: 1.5; margin-bottom: .3em; overflow: hidden; } .ds-m-bilet > div::after { content: ""; position: absolute; left: var(--cen); top: .8em; bottom: .8em; border-left: .1em dashed #fff5; }
.ds-m-bilet b { font-size: 1.15em; } .ds-m-bilet .barkod { position: absolute; right: .9em; top: .9em; bottom: .9em; width: 1.9em; opacity: .85; background: linear-gradient(currentColor 0 4%, #0000 0 7%, currentColor 0 9%, #0000 0 13%, currentColor 0 20%, #0000 0 23%, currentColor 0 25%, #0000 0 30%, currentColor 0 34%, #0000 0 36%, currentColor 0 44%, #0000 0 48%, currentColor 0 50%, #0000 0 53%, currentColor 0 60%, #0000 0 64%, currentColor 0 67%, #0000 0 69%, currentColor 0 78%, #0000 0 82%, currentColor 0 84%, #0000 0 88%, currentColor 0 93%, #0000 0 96%, currentColor 0); }
.ds-m-bulanik > div { position: relative; width: calc(26em * var(--gx)); min-height: 8em; padding: 1.2em 1.4em 1.2em 7em; display: grid; align-content: center; overflow: hidden; background: linear-gradient(135deg, #3a3a44, #17171c); border-radius: calc(var(--kose) * 7em); } .ds-m-bulanik img { position: absolute; inset: 0; width: 100%; height: 100%; border-radius: 0; scale: 1.25; filter: blur(1.1em) brightness(.55) saturate(1.3); } .ds-m-bulanik b, .ds-m-bulanik div span { position: relative; } .ds-m-bulanik b { font-size: 1.35em; }
.ds-m-bulanik .keskin { position: absolute; left: 1.2em; top: 50%; width: 4.6em; height: 4.6em; translate: 0 -50%; border-radius: calc(var(--kose) * 4.6em); background: center / cover; box-shadow: 0 .2em .8em #0008; } .ds-kapaksiz.ds-m-bulanik > div { padding-left: 1.4em; } .ds-kapaksiz .keskin { display: none; }
.ds-m-gosterge img, .ds-m-kayan img { display: none !important; } .ds-m-gosterge .gosterge { display: flex; align-items: flex-end; gap: .22em; height: 2.6em; } .ds-m-gosterge i { width: .36em; height: 100%; border-radius: .2em; background: var(--r2); transform-origin: 50% 100%; animation: ds-oyna .9s ease-in-out infinite alternate; } .ds-m-gosterge i:nth-child(2) { animation-duration: .62s; animation-delay: -.3s; } .ds-m-gosterge i:nth-child(3) { animation-duration: 1.1s; animation-delay: -.7s; } .ds-m-gosterge i:nth-child(4) { animation-duration: .7s; animation-delay: -.2s; } .ds-m-gosterge i:nth-child(5) { animation-duration: .83s; animation-delay: -.5s; }
@keyframes ds-oyna { from { scale: 1 .18; } to { scale: 1 1; } }
.ds-m-kayan > div { width: calc(18em * var(--gx)); overflow: hidden; padding: .3em 0; border: solid var(--r2); border-width: .08em 0; -webkit-mask: linear-gradient(90deg, #0000, #000 8%, #000 92%, #0000); mask: linear-gradient(90deg, #0000, #000 8%, #000 92%, #0000); } .ds-m-kayan p { display: flex; width: max-content; margin: 0; animation: ds-kayan var(--ks, 12s) linear infinite; } @keyframes ds-kayan { to { translate: -50% 0; } }
.ds-m-kayan s { display: flex; align-items: baseline; gap: .7em; flex: none; min-width: calc(18em * var(--gx)); padding-right: 3em; } .ds-m-kayan b { font-size: 1.5em; } .ds-m-kayan b, .ds-m-kayan div span { overflow: visible; } .ds-m-kayan div span { font-size: 1em; }
.ds-zemin { margin: 0; padding: .8em; background: color-mix(in srgb, var(--kart) 70%, transparent); border-radius: calc(var(--kose) * 3.4em + .5em); }
.ds-metin { white-space: pre; min-width: .5em; min-height: 1.1em; }
.ds-resim img { display: block; height: 3em; width: auto; border-radius: calc(var(--kose) * 100%); } .ds-resim div { border-radius: calc(var(--kose) * 100%); }
.ds-harf { display: inline-block; white-space: pre; text-decoration: inherit; } .ds-harfli { position: relative; box-sizing: border-box; } .ds-harfli div { text-decoration: inherit; }
.ds-iki.ds-metin { background-image: linear-gradient(var(--ga), var(--r1) 25%, var(--r2) 75%); } .ds-iki.ds-harfli { background-image: none; } .ds-iki .ds-harf { background: linear-gradient(var(--ga), var(--r1) 25%, var(--r2) 75%); -webkit-background-clip: text; background-clip: text; } .ds-iki.ds-kavisli .ds-harf { background: none !important; color: color-mix(in srgb, var(--r2) var(--t), var(--r1)); }
.ds-iki.ds-akis:not(.ds-harfli) { background: linear-gradient(90deg, var(--r1), var(--r2), var(--r1)) 0 0 / 200% 100%; -webkit-background-clip: text; background-clip: text; animation: ds-akis var(--as) linear infinite; } @keyframes ds-akis { to { background-position: -200% 0; } }
.ds-ses { padding: 0; margin: 0; } .ds-ses canvas { display: block; }`;

// ---- öğe: kur → bicimle → yaz ----
function ogeKur(o) {
  const e = yeniEl("div", "ds-oge"), ic = yeniEl("div", "ds-ic " + (modeli(o).sinif || ""));
  modeli(o).kur?.(ic, o); e.append(ic);
  return e;
}

const golge_ = o => o.golgeRenk ? `drop-shadow(${o.golgeX / 100}em ${o.golgeY / 100}em ${o.golgeB / 100}em ${o.golgeRenk.slice(0, 7)}${Math.round(parseInt(o.golgeRenk.slice(7) || "ff", 16) * .7333).toString(16).padStart(2, "0")})` : "drop-shadow(0 .03em .09em #000b)";

function metinBicimle(ic, o, s) {                            // s: dış kutunun biçimi; yazının arkasındaki kutu ona çizilir (renk geçişi ic'in zeminini kullanır)
  const i = ic.style, akis = o.canli === "akis";
  if (o.agirlik) s.fontWeight = o.agirlik;
  s.fontStyle = o.italik ? "italic" : ""; s.lineHeight = o.satir / 100; i.textDecoration = o.cizgi === "none" ? "" : o.cizgi + " .06em"; i.setProperty("--ga", o.gecisAci + "deg"); i.setProperty("--as", 400 / o.canliHiz + "s");
  i.webkitTextStroke = o.kontur ? `${o.kontur / 100}em ${o.konturRenk}` : ""; i.paintOrder = o.kontur ? "stroke fill" : ""; i.webkitTextFillColor = o.kontur && o.bos ? "transparent" : "";
  s.background = o.kutu ? `color-mix(in srgb, ${o.kart} ${o.kutuGuc}%, transparent)` : ""; s.padding = o.kutu ? `${o.kutuPay / 100 * .6}em ${o.kutuPay / 100}em` : "";
  s.borderRadius = o.kutu ? o.kutuKose / 100 + "em" : ""; s.border = o.kutu && o.kutuCizgi ? `${o.kutuCizgi / 100}em solid ${o.kutuCizgiRenk}` : "";
  if (akis) ic.classList.add("ds-iki");
  ic.classList.toggle("ds-akis", akis);
}

// Resmin dışındaki iki kutu: dıştaki çerçeveyi, içteki şeklin içini keser. Çerçeve rengi ikisinin arasında görünür.
function resimBicimle(ic, o) {
  const dis = ic.firstChild, orta = dis.firstChild, g = orta.firstChild.style, sekil = (MASKE[o.maske] || MASKE.yok)[1], b = o.cer / 100;
  dis.style.clipPath = orta.style.clipPath = sekil; dis.style.padding = b ? b + "em" : ""; dis.style.background = b ? o.cerRenk : "";
  g.aspectRatio = o.oran; g.objectFit = o.oran ? o.sigdir : ""; g.objectPosition = o.oran ? `${o.kx}% ${o.ky}%` : ""; g.transform = o.ayna || o.takla ? `scale(${o.ayna ? -1 : 1}, ${o.takla ? -1 : 1})` : "";
  g.filter = [suzgecRenk(o), o.sepya ? `sepia(${o.sepya}%)` : "", o.ters ? "invert(1)" : "", o.bulanik ? `blur(${o.bulanik / 100}em)` : ""].filter(Boolean).join(" ");
  const e = o.erime / 2, m = e ? ["to right", "to bottom"].map(y => `linear-gradient(${y}, #0000, #000 ${e}%, #000 ${100 - e}%, #0000)`).join(", ") : "";
  dis.style.webkitMaskImage = dis.style.maskImage = m; dis.style.webkitMaskRepeat = m ? "no-repeat" : ""; dis.style.webkitMaskComposite = m ? "source-in" : ""; if (m) dis.style.maskComposite = "intersect";
  dis.style.webkitBoxReflect = o.yansima ? `below .06em linear-gradient(#0000 ${100 - o.yansima}%, #0009)` : "";
}

// Genişlik / yükseklik uzatması müzikte ve ses çubuğunda gerçek ölçüdür; ötekilerde yazıyı uzatır.
const gercekOlcu = o => o.tur === "cubuk" || o.tur === "muzik";

function ogeBicimle(e, o, em) {
  const ic = e.firstChild, m = modeli(o), s = e.style, p = o.guc / 100, ef = EFEKT[o.efekt] || EFEKT.yok, isik = ef.isik;
  s.fontSize = em + "px"; s.color = o.renk; s.opacity = o.gorunurluk / 100;
  s.fontFamily = `"${o.font}", "Segoe UI", sans-serif`; s.fontWeight = o.kalin ? 700 : 400; s.letterSpacing = m.yazi ? o.aralik / 100 + "em" : "";
  s.transform = `translate(-50%, -50%) rotate(${o.aci}deg)` + (gercekOlcu(o) ? "" : ` scale(${o.gx}, ${o.gy})`);
  for (const [k, v] of Object.entries({ r1: o.renk, r2: o.renk2, kart: o.kart, gx: o.gx, kose: (o.kose || 0) / 100, parlak: isik ? o.efektRenk : "transparent", yildiz: o.efektRenk, p: (isik ? p * .22 : 0) + "em",
                                        sonuk: 1 - p * .9, guc: p, sure: (ef.sure || 0) * 50 / o.efektHiz + "s", golge: o.golge ? golge_(o) : "drop-shadow(0 0 0 #0000)" })) s.setProperty("--" + k, v);
  ic.style.textAlign = o.hiza || ""; s.zIndex = o.arkada ? 2 : 4;                    // 3: öndeki katman (cizim.js)
  e.classList.toggle("ds-oto", o.otoRenk !== "yok");
  ic.classList.toggle("ds-suz", o.golge || isik);
  ic.classList.toggle("ds-iki", !!(o.ikirenk && m.yazi && !m.kart && !m.gecissiz && o.tur !== "muzik"));
  ic.classList.toggle("ds-zemin", !!o.zemin);
  for (const k of Object.keys(EFEKT)) ic.classList.toggle("ds-ef-" + k, k !== "yok" && k === o.efekt);
  if (o.tur === "metin") metinBicimle(ic, o, s);
  if (o.tur === "resim") resimBicimle(ic, o);
  if (o.tur === "metin" || o.tur === "resim") { s.mixBlendMode = o.karisim; ic.style.transform = o.egimX || o.egimY ? `perspective(9em) rotateX(${o.egimX}deg) rotateY(${o.egimY}deg)` : ""; }
  const y = e.querySelector(".ds-yildizlar"), taneler = "ds-yildizlar ds-yd-" + o.efekt;
  if (y && y.className !== taneler) y.remove();
  if (ef.tane && y?.className !== taneler) {
    const d = yeniEl("div", taneler);
    for (let i = 0; i < 14; i++) {                           // sabit ama dağınık yerler
      const u = yeniEl("u"); u.style.cssText = `left:${(i * 61.8 + 7) % 100}%;top:${(i * 37.3 + 11) % 100}%;animation-delay:calc(var(--sure) * ${-(i * .489) % 1});--b:${.6 + i * 7 % 5 / 4}`; d.append(u);
    }
    e.append(d);
  }
  if (o.tur === "cubuk") {
    const c = ic.firstChild, [w, h] = KARE_SES.includes(o.model) ? [8, 8] : [12.8, o.model === "yay" ? 6.4 : 3], W = Math.max(8, Math.round(w * em * o.gx)), H = Math.max(8, Math.round(h * em * o.gy));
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
    yaziKoy(ic.querySelector("b"), ad || ""); yaziKoy(ic.querySelector("div span"), sanatci || "");
    img.style.display = kapak ? "" : "none"; ic.classList.toggle("ds-kapaksiz", !kapak);
    if (kapak && img.src !== kapak) img.src = kapak;
    modeli(o).yaz?.(ic, o, an, sarki);
  } else if (o.tur !== "cubuk") {
    modeli(o).yaz?.(ic, o, an, sarki);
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

const egriCiz = (x, L) => { x.moveTo(...L[0]); for (let i = 1; i < L.length; i++) { const [a, b] = L[i - 1], [c, d] = L[i]; x.quadraticCurveTo(a, b, (a + c) / 2, (b + d) / 2); } x.lineTo(...L.at(-1)); };
const SES_CIZ = {
  tepe({ H, n, v, adim, gen, enAz, kutu, c }) {              // tepe çizgisi yavaşça geri düşer
    const t = Math.max(2, H * .03), u = H - t * 2;
    for (let i = 0; i < n; i++) { const X = i * adim + (adim - gen) / 2, h = Math.max(enAz, v[i] * u); kutu(X, H - h, gen, h); kutu(X, u - Math.max(enAz, c._tepe[i] * u), gen, t); }
  },
  yay({ x, W, H, n, v, o, enAz }) {
    const r = H * .42, w = Math.max(1, Math.PI * r / n * (1 - o.bosluk / 100)), k = W / 2 / H, hepsi = new Path2D();
    for (let i = 0; i < n; i++) {                            // tuval döndürülmez: renk geçişi yayın bütününe uygulanır
      const a = Math.PI * (1 + (i + .5) / n), b = Math.max(enAz, v[i] * H * .56), p = new Path2D(); p.roundRect(r, -w / 2, b, w, Math.min(w, b) / 2 * o.kose / 100);
      hepsi.addPath(p, new DOMMatrix([k * Math.cos(a), Math.sin(a), -k * Math.sin(a), Math.cos(a), W / 2, H]));
    }
    x.fill(hepsi);
  },
  titresim({ x, W, H, n, v }) {                              // ses teli gibi: komşu bantlar ters yöne
    x.lineJoin = x.lineCap = "round";
    for (const [k, kalin, a] of [[-.6, .014, .4], [1, .028, 1]]) { x.globalAlpha = a; x.lineWidth = Math.max(1, H * kalin); x.beginPath(); egriCiz(x, [[0, H / 2], ...v.map((d, i) => [(i + 1) / (n + 1) * W, H / 2 + (i % 2 ? k : -k) * d * H * .94]), [W, H / 2]]); x.stroke(); }
    x.globalAlpha = 1;
  },
  katman({ x, W, H, n, v }) {
    [[.95, .28, 0], [.72, .4, 5], [.46, .75, 11]].forEach(([k, a, kay], j) => {
      x.globalAlpha = a; x.beginPath(); egriCiz(x, v.map((_, i) => [i / (n - 1) * W, H - 2 - (v[(i + kay) % n] + v[(i + kay + 1) % n]) / 2 * k * (H - 4) * (1 + .12 * Math.sin(i * .9 + j))])); x.lineTo(W, H); x.lineTo(0, H); x.closePath(); x.fill();
    });
    x.globalAlpha = 1;
  },
  dag({ x, W, H, n, v, adim, enAz }) {
    x.globalAlpha = .5;
    for (let i = 0; i < n; i++) { const X = (i + .5) * adim, g = adim * (i % 2 ? 1.5 : 2.3), h = Math.max(enAz, v[i] * H); x.beginPath(); x.moveTo(Math.max(0, X - g), H); x.lineTo(X, H - h); x.lineTo(Math.min(W, X + g), H); x.fill(); }
    x.globalAlpha = 1;
  },
  izgara({ x, H, n, v, adim }) {                             // ortadan yukarı ve aşağı büyüyen noktalar
    const K = 9, y = H / K, r = Math.min(adim, y) * .46;
    x.beginPath();
    for (let i = 0; i < n; i++) for (let b = 0; b < K; b++) { const s = r * Math.min(1, Math.max(.16, (v[i] * 1.15 - Math.abs(b - 4) / 5) * 3)), X = (i + .5) * adim, Y = (b + .5) * y; x.moveTo(X + s, Y); x.arc(X, Y, s, 0, 7); }
    x.fill();
  },
  nabiz({ x, W, H, v: hepsi, o }) {                          // içteki halka bas, dıştaki tiz
    const m = Math.min(W, H) / 2, v = o.simetri ? hepsi.slice(hepsi.length >> 1) : hepsi, n = v.length, bant = Array.from({ length: 6 }, (_, k) => { const d = v.slice(k * n / 6 | 0, Math.max((k * n / 6 | 0) + 1, (k + 1) * n / 6 | 0)); return Math.max(...d); });
    bant.forEach((d, k) => { const g = m * (.014 + .075 * d); x.globalAlpha = .22 + .78 * d; x.lineWidth = g; x.beginPath(); const r = k ? .2 + .145 * k + .04 * d - g / 2 / m : .12 + .1 * d; x.ellipse(W / 2, H / 2, r * W / 2, r * H / 2, 0, 0, 7); if (k) x.stroke(); else x.fill(); });
    x.globalAlpha = 1;
  },
  sarmal({ x, W, H, n, v }) {
    const tur = Math.sqrt(n) / 2.4;
    for (let i = 0; i < n; i++) { const f = Math.sqrt((i + .6) / n), a = f * tur * 2 * Math.PI, r = .87 * f + .05 * v[i], s = .016 + .065 * v[i]; x.globalAlpha = .4 + .6 * Math.min(1, v[i] * 1.5); x.beginPath(); x.ellipse(W / 2 * (1 + r * Math.cos(a)), H / 2 * (1 + r * Math.sin(a)), s * W / 2, s * H / 2, 0, 0, 7); x.fill(); }
    x.globalAlpha = 1;
  },
};
function sesCiz(e, o, ses) {
  const c = e.querySelector("canvas"), x = c.getContext("2d"), W = c.width, H = c.height, hedef = sesBol(ses, o), n = hedef.length;
  const v = c._v?.length === n ? c._v : new Array(n).fill(0), yavas = o.yumusak / 100 * .92;
  let enCok = 0;
  for (let i = 0; i < n; i++) { v[i] = hedef[i] > v[i] ? v[i] + (hedef[i] - v[i]) * (1 - yavas * .6) : v[i] * yavas + hedef[i] * (1 - yavas); enCok = Math.max(enCok, v[i]); }
  c._v = v;
  if (o.model === "tepe") { c._tepe = v.map((d, i) => Math.max(d, (c._tepe?.[i] || 0) - .012)); enCok = Math.max(enCok, ...c._tepe); }
  if (enCok < .002 && c._bos) return;                        // sessizken yeniden çizmez
  c._bos = enCok < .002;
  // hesaplanmış rengi okumak bekleyen biçim işini hemen yaptırır: yalnızca renk kendi kendine değişiyorsa sorulur
  const renk = o.otoRenk !== "yok" || EFEKT[o.efekt]?.renkOynar ? getComputedStyle(c).color : o.renk, adim = W / n, gen = Math.max(1, adim * (1 - o.bosluk / 100)), kose = w => w / 2 * o.kose / 100, enAz = Math.max(2, H * .02);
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
  } else if (SES_CIZ[o.model]) SES_CIZ[o.model]({ x, W, H, n, v, adim, gen, enAz, kutu, c, o });
  else if (["dalga", "ikiz", "daire"].includes(o.model)) {
    const egri = L => { for (let i = 1; i < L.length; i++) { const [a, b] = L[i - 1], [c, d] = L[i]; x.quadraticCurveTo(a, b, (a + c) / 2, (b + d) / 2); } x.lineTo(...L.at(-1)); };
    const doldur = () => { x.globalAlpha = .3; x.fill(); x.globalAlpha = 1; };
    x.lineWidth = Math.max(2, H * .025); x.lineJoin = "round"; x.beginPath();
    if (o.model === "daire") {
      const L = v.map((d, i) => { const a = i / n * 2 * Math.PI + (o.simetri ? Math.PI / 2 : -Math.PI / 2), r = .28 + d * .2; return [W / 2 + Math.cos(a) * r * W, H / 2 + Math.sin(a) * r * H]; });
      const [a, b] = [L[n - 1], L[0]]; x.moveTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2);       // başı ve sonu aynı yumuşaklıkta birleşir
      L.forEach((p, i) => { const s = L[(i + 1) % n]; x.quadraticCurveTo(...p, (p[0] + s[0]) / 2, (p[1] + s[1]) / 2); });
      x.closePath(); x.stroke(); doldur();
    } else if (o.model === "ikiz") {
      const L = y => v.map((d, i) => [i / (n - 1) * W, H / 2 + y * Math.max(1, d * (H / 2 - 3))]), ust = L(-1), alt_ = L(1).reverse();
      x.moveTo(...ust[0]); egri(ust); x.lineTo(...alt_[0]); egri(alt_); x.closePath(); x.stroke(); doldur();
    } else {
      const L = v.map((d, i) => [i / (n - 1) * W, H - 2 - d * (H - 4)]);
      x.moveTo(...L[0]); egri(L); x.stroke(); x.lineTo(W, H); x.lineTo(0, H); doldur();
    }
  } else for (let i = 0; i < n; i++) {
    const X = i * adim + (adim - gen) / 2, h = Math.max(enAz, v[i] * H);
    if (o.model === "ayna") kutu(X, (H - h) / 2, gen, h);
    else if (o.model === "yansima") { const u = H * .68, y = Math.max(enAz, v[i] * u); kutu(X, u - y, gen, y); x.globalAlpha = .25; kutu(X, u + H * .02, gen, y * .45); x.globalAlpha = 1; }
    else if (o.model === "nokta") { const g = Math.min(gen, H / 4); kutu(X + (gen - g) / 2, (H - g) * (1 - v[i]), g, g); }
    else if (o.model === "blok") {
      const K = 14, bh = H / K;
      for (let b = 0; b < K; b++) { x.globalAlpha = b < Math.max(1, Math.round(v[i] * K)) ? 1 : .1; kutu(X, H - (b + 1) * bh + bh * .12, gen, bh * .76); }
      x.globalAlpha = 1;
    } else kutu(X, H - h, gen, h);
  }
}
