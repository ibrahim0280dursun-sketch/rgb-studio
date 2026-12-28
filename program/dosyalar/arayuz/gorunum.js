// Temanın sayfaya uygulanması: programın penceresi (index.html) ve telefon kumandası (telefon/index.html) ortak kullanır.
// el() yükleyen sayfanındır (kopru.js / telefon.js).
"use strict";

// Temanın görünümü (Python: Kopru._gorunum): CSS değerleri, animasyon türleri, yazı tipi dosyası, arka plan.
function gorunumYaz(g) {
  temaYaz(g.tema);
  const kendi = kendiYaz(document.body, "kendi", g.kendi, g) && g.kendi_hareket === "tasarim";
  for (const k of ["ustune", "basinca", "cubuk", "surgu", "kart_tasarim", "baslik_tasarim", "baslik_yer"]) document.body.dataset[k] = kendi && k.endsWith("a") ? "yok" : g[k];      // görünümleri ortak.css sonunda: body[data-ustune=...] ...
  surguYaz("yatay", g.kendi_yatay);
  if (document.body.classList.toggle("kendi-dikey", surguYaz("dikey", g.kendi_dikey))) document.body.dataset.cubuk = "yok";
  fontlariYukle(g.font_dosyalari);
  hareketYaz(g.anim, g.anim_sayfa);
  arkaplanYaz(g.arkaplan, g.duvar);
}

function temaYaz(tema) {
  for (const [ad, deger] of Object.entries(tema)) document.documentElement.style.setProperty(ad, deger);
  document.querySelector("meta[name=theme-color]")?.setAttribute("content", tema["--zemin"].slice(0, 7));      // telefon tarayıcısının çubuğu
}

// Panel ve pencere başlığının yazısı kendi öğesine alınır: yeri ve çizimi (cizim.css) yanındaki "?" ve düğmelerden ayrı ayarlanır.
function basliklariSar() {
  for (const h of document.querySelectorAll(".kart:not(.tema-ust) > :is(h2, summary):not(.basli), dialog.pencere > h3:not(.basli)")) {
    const n = [...h.childNodes].find(x => x.nodeType === Node.TEXT_NODE && x.data.trim());
    if (!n) continue;
    const yer = document.createElement("span"), yazi = document.createElement("span");
    yer.className = "bas-yer"; yazi.className = "bas-yazi"; h.classList.add("basli");
    n.replaceWith(yer); yer.append(yazi); yazi.append(n);
  }
}
document.addEventListener("DOMContentLoaded", () => {
  basliklariSar();
  new MutationObserver(basliklariSar).observe(document.body, { childList: true, subtree: true });
});

// Programa eklenmiş yazı tipi dosyasını sayfaya tanıtır (arayuz/fontlar/; bozuk dosyada Segoe UI kalır).
const yukluFontlar = new Set();
function fontlariYukle(liste, kok = "") {
  for (const [ad, adres, degisken] of liste) {
    if (yukluFontlar.has(ad)) continue;
    yukluFontlar.add(ad);
    const f = new FontFace(ad, `url("${kok + adres}")`, degisken ? { weight: "100 900" } : {});      // tek kalınlıklıyı tarayıcı kendisi kalınlaştırır
    document.fonts.add(f);
    f.load().catch(() => {});
  }
}
const yaziTipi = () => getComputedStyle(document.documentElement).getPropertyValue("--yazi-tipi");      // tuvale (canvas) yazılanlar için

// Hareketli arka plan (Tema sayfası): görünümü ortak.css sonunda, body[data-arkaplan=...]
// "we": Wallpaper Engine'den seçilen duvar kağıdı (Python: _duvar); video oynar; scene'in ana görseli gelene kadar
// (ya da çıkarılamıyorsa hep) bulanık önizleme resmi durur.
function arkaplanYaz(ad, duvar) {
  document.body.dataset.arkaplan = ad;
  const eski = document.getElementById("we-arka"), adres = ad === "we" && duvar ? duvar.dosya || duvar.onizleme : "";
  if (eski && eski.dataset.adres === adres) return;            // aynı duvar kağıdı: video baştan başlamasın
  eski?.remove();
  if (!adres) return;
  const e = el(duvar.dosya ? "video" : "img");
  e.id = "we-arka";
  if (duvar.dosya) { e.poster = duvar.onizleme || ""; e.muted = e.loop = e.playsInline = true; e.autoplay = !matchMedia("(prefers-reduced-motion: reduce)").matches; }
  else e.alt = "";
  e.dataset.adres = e.src = adres;
  document.body.prepend(e);
  if (duvar.dosya || !duvar.gorsel) return;
  const net = el("img");
  net.id = "we-arka"; net.className = "net"; net.alt = ""; net.dataset.adres = adres;
  net.onload = () => e.replaceWith(net);             // bu arada başka arka plan seçildiyse e sayfada değildir, bir şey olmaz
  net.src = duvar.gorsel;
}

// Tıklama animasyonu: :active kısa tıklamada yarım kalacağı için animasyon biten kadar sınıfla oynar.
document.addEventListener("pointerdown", e => {
  const b = e.target.closest?.(".dugme");
  if (!b || b.id === "guc") return;                  // güç düğmesinin kendi animasyonu var
  const r = b.getBoundingClientRect();
  b.style.setProperty("--tx", e.clientX - r.left + "px"); b.style.setProperty("--ty", e.clientY - r.top + "px");
  b.classList.remove("basildi"); void b.offsetWidth;      // art arda tıklamada baştan başlasın
  b.classList.add("basildi");
});
document.addEventListener("animationend", e => e.target.classList.remove("basildi"));

// ---- Kullanıcının kendi düğme tasarımı (Tema sayfası > Kendi düğmelerim; Python: tema.dugme_temizle) ----
// Tasarım yapıştırılmış HTML ve CSS'tir, paylaşılan temayla başkasından da gelir: GÜVENİLMEZ. Her kullanımda baştan ayıklanır:
// - HTML hiç sayfaya konmaz: ayrı belgede okunur, düğme createElement ile yeniden kurulur (span/div/i/b ve çizim; yalnızca çizim ölçüleri kalır).
// - CSS ayrı bir CSSStyleSheet'te okunur; yalnızca bilinen özellikler, yalnızca .dugme.<sınıf> ve bizim kurduğumuz .kd öğeleri için yeniden yazılır.
// - Boyu, yeri ve yazı boyunu programın düzeni verir. .kendisiz içindeki düğmeler hiç değişmez: tasarım ne olursa olsun geri dönülebilsin.
const KENDISIZ = ".kendisiz *, .deste-widget, .deste-kay, .renkli, .bos-yer, .sekme, .katmanlar *, .atmosferler *";
const KD_CIZIM = new Set(["svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon"]);
const KD_OZNITELIK = ["viewBox", "d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "points", "transform", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "fill-rule", "opacity"];
const KD_DURUM = /^:(?:not\()?(hover|active|focus|focus-visible|focus-within|disabled|enabled)(, :(hover|active|focus|focus-visible|focus-within|disabled|enabled))*\)?$/;
const KD_ORTAK = /^(--[\w-]+|color|background(-.+)?|border(-.+)?|outline(-.+)?|box-shadow|text-shadow|text-decoration(-.+)?|filter|backdrop-filter|mix-blend-mode|clip-path|(-webkit-)?mask(-.+)?|-webkit-background-clip|-webkit-text-(fill-color|stroke.*)|fill|stroke(-.+)?|transition(-.+)?|animation(-.+)?|transform|transform-origin|font-weight|font-style|overflow)$/;
const KD_SUS = /^(content|display|position|inset(-.+)?|top|left|right|bottom|((min|max)-)?(width|height)|aspect-ratio|margin(-.+)?|padding(-.+)?|flex(-.+)?|(align|justify|place)-.+|gap|z-index|visibility|opacity|translate|scale|rotate|white-space|line-height|font-size|letter-spacing|box-sizing|text-align)$/;      // yalnızca süslerde
const KD_YAZI = /^(--.+|color|text-.+|-webkit-text-.+|font-.+|transition.*|animation.*|transform.*|z-index)$/;        // yazının kendisinde; ötekiler (zemin, çerçeve) yazının arkasındaki katmana
const KD_ISLEV = new Set(["rgb", "rgba", "hsl", "hsla", "var", "color-mix", "drop-shadow", "blur", "brightness", "contrast", "saturate", "hue-rotate", "grayscale", "invert", "sepia", "opacity",
  "linear-gradient", "radial-gradient", "conic-gradient", "repeating-linear-gradient", "repeating-radial-gradient", "cubic-bezier", "steps", "translate", "translatex", "translatey", "scale", "scalex", "scaley", "rotate", "skew", "skewx", "skewy"]);

const KD_HARFLI = /[\p{L}\p{N}]/u;
const KD_YASAK = /["'{}\\;<>@]|\/\*|url|src\(|image\(|image-set|cross-fade|element\(|paint\(|expression/i;

// Metni ayraçtan böler; parantez ve tırnak içindekiler ayraç sayılmaz
function kdBol(s, ayrac) {
  const l = [""]; let derin = 0, tirnak = "";
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === "\\") { l[l.length - 1] += c + (s[++i] ?? ""); continue; }
    if (tirnak) { if (c === tirnak) tirnak = ""; } else if (c === '"' || c === "'") tirnak = c;
    else if ("([{".includes(c)) derin++; else if (")]}".includes(c)) derin--;
    else if (c === ayrac && derin === 0) { l.push(""); continue; }
    l[l.length - 1] += c;
  }
  return l.map(x => x.trim()).filter(Boolean);
}
// Düğmenin dışına taşabilecek değerler (gölge, çerçeve, değişken): uzunluk en çok enCok piksel; bilinmeyen birim ya da işlevde null
function kdKis(v, enCok) {
  if (/\d-\d/.test(v) || [...v.matchAll(/([\w-]+)\(/g)].some(m => !KD_ISLEV.has(m[1].toLowerCase()))) return null;
  let gecerli = true;
  const y = v.replace(/(?<![\w#.-])([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)([a-z%]*)/gi, (tum, sayi, birim) => {
    const b = birim.toLowerCase(), sinir = b === "px" ? enCok : b === "em" || b === "rem" ? enCok / 16 : 0;
    if (!sinir) { if (!["", "%", "s", "ms", "deg", "turn", "rad"].includes(b)) gecerli = false; return tum; }
    return Math.max(-sinir, Math.min(sinir, +sayi)) + b;
  });
  return gecerli ? y : null;
}
// Düğmenin ve yazısının dönüşümü: küçülüp kaybolmasın, sayfayı kaplamasın, yerinden kaçmasın
function kdDonusum(v) {
  if (v === "none") return true;
  try { const m = new DOMMatrix(v), alan = Math.abs(m.a * m.d - m.b * m.c); return alan > .5 && alan < 2 && Math.max(...[m.a, m.b, m.c, m.d].map(Math.abs)) < 1.6 && Math.abs(m.e) <= 30 && Math.abs(m.f) <= 30; }
  catch (e) { return false; }        // birimi sayfaya bağlı (em, %) ya da değişkenli
}
// Rengin tonunu hedefe çevirir, algılanan aydınlığını ona yaklaştırır (tasarımın açık / koyu düzeni kalır). Griler değişmez. renk: hedef "#rrggbb"
let kdTuval = null;
function kdOklch(renk) {
  kdTuval ??= document.createElement("canvas").getContext("2d");
  kdTuval.fillStyle = "#000"; kdTuval.fillStyle = renk;
  const h = kdTuval.fillStyle, n = h[0] === "#" ? [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) : (h.match(/[\d.]+/g) || [0, 0, 0]).map(Number);
  const [r, g, b] = n.map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
  const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
  const x = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, y = .0259040371 * l + .7827717662 * m - .808675766 * s;
  return [.2104542553 * l + .793617785 * m - .0040720468 * s, Math.hypot(x, y), Math.atan2(y, x) * 180 / Math.PI, h[0] === "#" ? 1 : n[3] ?? 1];
}
function kdBoya(v, hedef) {
  const [hl, hc, hh] = kdOklch(hedef);
  return v.replace(/(?<![\w-])#[0-9a-f]{3,8}\b|\b(?:rgb|hsl)a?\([^()]*\)|(?<![\w#-])[a-z]{3,20}(?![\w(-])/gi, x => {
    const [l, c, , a] = kdOklch(x);
    return c < .04 ? x : `oklch(${((l + hl) / 2).toFixed(3)} ${Math.min(c, Math.max(hc, .03)).toFixed(3)} ${hh.toFixed(1)} / ${a})`;
  });
}

// Güvenlik süzgeci: yapıştırılan yazıyı ayıklar, sayfaya dokunmaz. HTML'de düğme yoksa null; dönüş: {kurallar: [temiz CSS kuralı], ayrı belgede okunan ağaç:
// kok (düğme), dugumler (içindekiler), ana (yazının metni), etiket (yazıyı saranlar), mutlak (mutlak yerleşenler)}. AĞAÇ TEMİZ DEĞİLDİR, sayfaya konmaz: kendiKur
// izinli öğe ve özniteliklerle yeniden kurar. g: kendi_renk / kendi_kose / kendi_hareket / ustune / basinca ve tema (gorunumYaz'a gelen)
function dugmeAyikla(tasarim, sinif, g) {
  const belge = new DOMParser().parseFromString(String(tasarim.html).slice(0, 4000), "text/html");
  for (const e of belge.querySelectorAll("script, style, template, noscript, iframe, object, embed, link, meta")) e.remove();
  const kok = belge.body.querySelector("button, a, [role=button]") || belge.body.firstElementChild;
  if (!kok) return null;
  const dugumler = [...kok.querySelectorAll("*")].slice(0, 60);
  // yazı: düğmenin kendi metni, yoksa ilk harfli metin; programın yazısı onun yerine geçer
  const metinler = [], gez = belge.createTreeWalker(kok, NodeFilter.SHOW_TEXT);
  while (gez.nextNode()) if (KD_HARFLI.test(gez.currentNode.data)) metinler.push(gez.currentNode);
  const ana = metinler.find(m => m.parentNode === kok) || metinler[0], etiket = new Set();
  for (let e = ana?.parentElement; e && e !== kok; e = e.parentElement) etiket.add(e);
  const K = `body .dugme.${sinif}`, no = n => ".kd" + dugumler.indexOf(n), mutlak = new Set(), kurallar = [];
  const sayfa = new CSSStyleSheet();              // hiçbir belgeye takılmaz: içindeki adresler yüklenmez, @import atılır
  sayfa.replaceSync(String(tasarim.css).slice(0, 20000));
  const degiskenler = new Set(String(tasarim.css).match(/--[\w-]+(?=\s*:)/g));      // programın değişkenlerini ezmesin; tanımlamadığını (var(--vurgu) gibi) temadan okur
  const kareler = new Map(), yaziZemin = /background-clip:\s*text/.test(tasarim.css);
  const topla = l => { for (const r of l) if (r instanceof CSSKeyframesRule) kareler.set(r.name, r); else if (r instanceof CSSGroupingRule) topla(r.cssRules); };
  topla(sayfa.cssRules);

  // tur: "kok" (düğmenin kendisi), "yazi" (yazıyı taşıyanlar), "sus" (ötekiler), "sahte" (::before, ::after)
  function bildirim(style, tur, renk, kare) {
    const l = [];
    for (const d of kdBol(style.cssText, ";")) {
      const i = d.indexOf(":"), serbest = tur === "sus" || tur === "sahte", ozel = x => degiskenler.has(x) ? "--kd-" + x.slice(2) : x;
      const ad = ozel(d.slice(0, i).trim());
      let v = d.slice(i + 1).replace(/\s*!important\s*$/i, "").trim().replace(/--[\w-]+/g, ozel);
      if (!KD_ORTAK.test(ad) && !(serbest && KD_SUS.test(ad)) && !(tur === "yazi" && ad === "z-index")) continue;
      if (ad === "content") {                     // yazı yazdıramaz: harf varsa düğmenin kendi yazısı
        const ic = v.match(/^"([^"\\]*)"$/)?.[1];
        l.push("content: " + (["none", "normal"].includes(v) ? v : v.startsWith("attr(") || KD_HARFLI.test(ic || "") ? "attr(data-yazi)" : ic && [...ic].length <= 3 && !/[<>{}]/.test(ic) ? `"${ic}"` : '""'));
        continue;
      }
      const resimler = [];                        // adres yalnızca gömülü resim olabilir
      v = v.replace(/url\("(data:image\/(?:png|jpeg|gif|webp|svg\+xml)[;,][^"\\]*)"\)/gi, (_, r) => `var(--kdr${resimler.push(r) - 1})`);
      if (KD_YASAK.test(v) || v.split("(").length !== v.split(")").length) continue;
      if (ad.startsWith("--")) { if (resimler.length || (v = kdKis(v, 60)) === null) continue; }
      else if (/^animation(-name)?$/.test(ad)) v = v.replace(/[\w-]+/g, x => kareler.has(x) ? kareAdi(x, tur, renk) : x);
      if (ad === "position" && (tur === "sahte" || !["absolute", "relative", "static"].includes(v))) continue;
      if (ad === "z-index" && !(+v <= 9 && +v >= (serbest ? -9 : 0))) continue;
      if (!serbest) {
        if (ad === "overflow" && (tur !== "kok" || !["hidden", "clip"].includes(v))) continue;
        if (ad === "transform" && !kdDonusum(v)) continue;
        if (ad === "transform-origin" && !/^((left|right|top|bottom|center|0px|\d\d?%|100%)\s*)+$/.test(v)) continue;
        if (ad.startsWith("background")) v = v.replace(/content-box/g, "padding-box");      // iç boşluk programın: tasarımda sıfır olabilirdi
        if (ad.includes("radius")) { if (tur === "kok" && g.kendi_kose === "tema") continue; }
        else if (/^(border|outline|box-shadow|text-shadow|filter|backdrop-filter)/.test(ad) && (v = kdKis(v, /^(border|outline)/.test(ad) ? 4 : 40)) === null) continue;
      }
      if (renk && !/^(animation|transition|transform)/.test(ad)) v = kdBoya(v, renk);
      l.push(`${ad}: ${v.replace(/var\(--kdr(\d+)\)/g, (t, n) => resimler[n] === undefined ? t : `url("${resimler[n]}")`)}`);
      if (tur === "sus" && !kare && ad === "position" && v === "absolute") l.mutlak = true;
    }
    return l;
  }
  const kareSira = new Map();
  function kareAdi(ad, tur, renk) {
    const t = tur === "yazi" ? "kok" : tur, anahtar = [ad, t, renk].join(), var_ = kareSira.get(anahtar);
    if (var_) return var_;
    const yeni = `${sinif}-kare-${kareSira.size}`;
    kareSira.set(anahtar, yeni);
    kurallar.push(`@keyframes ${yeni} { ${[...kareler.get(ad).cssRules].filter(k => /^[\d.%,\s]+$/.test(k.keyText)).map(k => `${k.keyText} { ${bildirim(k.style, t, renk, true).filter(x => !x.startsWith("animation")).join("; ")} }`).join(" ")} }`);
    return yeni;
  }

  // "a.b:hover::before" -> {sabit: "a.b", durum: ":hover", sahte: "::before"}; bilinmeyen parçada null
  function parcala(p) {
    const s = { sabit: "", durum: "", sahte: "" };
    for (const x of p.match(/::?[\w-]+(?:\((?:[^()]|\([^()]*\))*\))?|\[[^\]]*\]|[^:\[]+/g) || []) {
      if (s.sahte) return null;
      if (/^::?(before|after)$/.test(x)) s.sahte = "::" + x.replace(/:/g, "");
      else if (KD_DURUM.test(x)) s.durum += x;
      else if (x.startsWith("::") || /:(hover|active|focus|disabled|enabled|checked|target|visited|has|host|state)/.test(x)) return null;
      else s.sabit += x;
    }
    return s;
  }
  // Seçicinin neye denk geldiği yapıştırılan HTML'de bulunur, yerine yalnızca bizim sınıflarımız yazılır
  function secici(s, yaz) {
    const p = [];
    let bag = " ";
    for (const x of kdBol(s, " ")) {
      if (/^[>+~]$/.test(x)) { bag = x; continue; }
      const q = parcala(x);
      if (!q) return;
      p.push({ ...q, sabit: q.sabit || "*", bag }); bag = " ";
    }
    const dene = (kp, ic) => {
      const durum = kp.durum + ic.map(q => q.durum).join("");      // süsler tıklanmaz: üzerine gelinen hep düğmedir
      if (kp.sahte && ic.length || ic.slice(0, -1).some(q => q.sahte)) return;
      if (g.kendi_hareket === "tema" && /hover|active|focus/.test(durum)) return;
      if (!ic.length) return yaz(K, durum, kp.sahte, kp.sahte ? "sahte" : "kok", []);
      const bulunan = ic.map(q => dugumler.filter(n => n.matches(q.sabit)));
      if (bulunan.some(b => !b.length)) return;
      const yol = ic.slice(0, -1).map((q, i) => `${i ? q.bag : kp.bag || " "} :is(${bulunan[i].map(no)}) `).join(""), son = bulunan.at(-1), bagi = ic.length > 1 ? ic.at(-1).bag : kp.bag || " ", sahte = ic.at(-1).sahte;
      for (const [tur, l] of [["yazi", son.filter(n => etiket.has(n))], ["sus", son.filter(n => !etiket.has(n))]])
        if (l.length) yaz(K, durum, sahte, sahte ? "sahte" : tur, l, ` ${yol}${bagi} `);
    };
    for (let i = 0; i < p.length; i++) {
      if (kok.matches(p[i].sabit)) dene({ ...p[i], bag: p[i + 1]?.bag }, p.slice(i + 1));
      dene({ durum: "", sahte: "" }, p.slice(i));
      if (p[i].durum || p[i].sahte || !kok.parentElement?.closest(p[i].sabit)) break;       // solda yalnızca düğmeyi saran öğeler olabilir
    }
  }

  let sayac = 0;
  function gezin(l, ust, sarma, ek, renk) {
    for (const r of l) {
      if (r instanceof CSSMediaRule) { if (/^[\w\s():.,<>=%-]*$/.test(r.conditionText)) gezin(r.cssRules, ust, [...sarma, r.conditionText], ek, renk); continue; }
      if (r instanceof CSSSupportsRule) { if (CSS.supports(r.conditionText)) gezin(r.cssRules, ust, sarma, ek, renk); continue; }
      const kural = r instanceof CSSStyleRule;
      if (!kural && !(ust && r.style && r.constructor.name === "CSSNestedDeclarations")) continue;
      if (kural && r.selectorText.includes("\\")) continue;
      const seciciler = !kural ? ust : kdBol(r.selectorText, ",").flatMap(c => ust ? ust.map(u => c.includes("&") ? c.replaceAll("&", u) : `${u} ${c}`) : [c]).slice(0, 40);
      for (const s of seciciler) {
        if (++sayac > 2000) return;
        try {
          secici(s, (kk, durum, sahte, tur, hedefler, yol = "") => {
            if (tur === "sahte" && !hedefler.length && g.kendi_hareket === "tema" && (sahte === "::after" ? g.ustune === "supur" : ["dalga", "tara"].includes(g.basinca))) return;      // temanın hareketi bu öğeyi kullanıyor
            const d = bildirim(r.style, tur, renk), hazir = (govde, son) => {
              if (!govde.length) return;
              let k = `${kk}${ek}${durum}${yol}${son} { ${govde.join("; ")} }`;
              if (/hover/.test(durum)) k = `@media (hover: hover) and (pointer: fine) { ${k} }`;      // dokunmatikte üzerine gelme takılı kalır
              for (const m of sarma) k = `@media ${m} { ${k} }`;
              kurallar.push(k);
            };
            if (d.mutlak && !durum && !sarma.length) hedefler.forEach(n => mutlak.add(n));
            const adlar = sonek => hedefler.length ? `:is(${hedefler.map(n => no(n) + sonek)})` : "";
            if (tur === "sahte" && hedefler.length) {      // yazınınki arkadaki katmana bağlanır
              hazir(d, `:is(${hedefler.map(n => no(n) + (etiket.has(n) ? "z" : ""))})${sahte}`);
            } else if (tur === "yazi") {
              const yazida = x => yaziZemin || KD_YAZI.test(x.slice(0, x.indexOf(":")));
              hazir(d.filter(yazida), adlar(""));
              if (!yaziZemin) hazir(d.filter(x => !/^(color|text-|font-|z-index)/.test(x)), adlar("z"));
            } else hazir(d, adlar("") + sahte);
          });
        } catch (e) { /* geçersiz seçici: atlanır */ }
      }
      if (kural && r.cssRules?.length) gezin(r.cssRules, seciciler, sarma, ek, renk);
    }
  }
  const HER = `${K}, ${K} .kd, ${K}::before, ${K}::after, ${K} .kd::before, ${K} .kd::after`;
  kurallar.push(`${K} { position: relative; isolation: isolate; overflow: clip; overflow-clip-margin: 12px }`,
    `:where(${K}) > :where(:not(.kd)) { position: relative; z-index: 1 }`,
    `${K}::before, ${K}::after, ${K} .kd::before, ${K} .kd::after { position: absolute; pointer-events: none }`,
    `${K} .kd { pointer-events: none }`, `${K} > .kd-alt { z-index: -1 !important }`, `${K} .kd-ic { display: contents }`, `${K} .kd-z { position: absolute; inset: 0; border-radius: inherit }`,
    `${K} .kd-yazi { position: relative; z-index: 1; display: inline-block; max-width: 100% }`);
  const renk = ad => (g.tema[ad] || "").slice(0, 7);
  for (const [ek, hedef] of [["", g.kendi_renk === "tema" ? renk("--vurgu") : ""], [":where(.ana)", renk("--vurgu")], [":where(.onay)", renk("--onay")], [":where(.tehlike)", renk("--tehlike")]]) gezin(sayfa.cssRules, null, [], ek, hedef);
  // düğmenin işi her tasarımda belli olsun: ana, kaydet, sil, seçili; kullanılamayan gri
  for (const [ek, r] of [[".ana", "--vurgu"], [".onay", "--onay"], [".tehlike", "--tehlike"], [".secili", "--yazi"]])
    kurallar.push(`${K}${ek}:not(:focus-visible, :has(.kd-z)), ${K}${ek} .kd-z { outline: 2px solid var(${r}) !important; outline-offset: -2px !important${ek === ".secili" ? "; box-shadow: inset 0 0 0 4px var(--zemin) !important" : ""} }`);      // seçili çift halkalı: açık da koyu da olsa her tasarımda görünür
  if (g.kendi_kose === "tema") kurallar.push(`${K} { border-width: var(--dugme-cerceve) !important }`);
  kurallar.push(`${K}:focus-visible { outline: 2px solid var(--vurgu) !important; outline-offset: 2px !important }`,
    `${K}:disabled { filter: grayscale(1) !important; animation: none !important }`,
    `@media (prefers-reduced-motion: reduce) { ${HER} { animation: none !important; transition: none !important } }`);

  return { kurallar, kok, dugumler, ana, etiket, mutlak };
}

// Tasarımı okur. Dönüş: {kurallar: [CSS kuralı], kur(yazi): düğmenin yeni içeriği ya da null; yazı boşsa yalnızca süsler}; HTML'de düğme yoksa null.
function kendiKur(tasarim, sinif, g) {
  const temiz = dugmeAyikla(tasarim, sinif, g);
  if (!temiz) return null;
  const { kurallar, kok, dugumler, ana, etiket, mutlak } = temiz;
  // süs: kendisi ya da bir üstü mutlak yerleşmiş olmalı; akışta duran simge düğmenin boyunu bozardı, alınmaz
  const altta = n => { for (let e = n; e && e !== kok; e = e.parentElement) if (mutlak.has(e)) return true; return false; };
  const kalir = n => etiket.has(n) || altta(n) || [...mutlak].some(m => n.contains(m));
  const govdeli = [...kok.children].some(kalir);
  function kur(kaynak, hedef, yazi) {
    for (const n of kaynak.childNodes) {
      if (n.nodeType === Node.TEXT_NODE) {
        const m = n.data.trim(), sus = kaynak !== kok && !etiket.has(kaynak);
        if (n === ana || sus && ana && m === ana.data.trim()) hedef.append(yazi);
        else if (sus && m && !KD_HARFLI.test(m) && [...m].length <= 3) hedef.append(m);
        continue;
      }
      if (!dugumler.includes(n) || !kalir(n)) continue;
      const ad = n.localName, cizim = KD_CIZIM.has(ad) && n instanceof SVGElement, sira = dugumler.indexOf(n);
      const e = cizim ? document.createElementNS("http://www.w3.org/2000/svg", ad) : document.createElement(["div", "i", "b"].includes(ad) && !etiket.has(n) ? ad : "span");
      e.setAttribute("class", `kd kd${sira}` + (!etiket.has(n) && !altta(n) ? " kd-ic" : "") + (ana?.parentNode === n ? " kd-yazi" : ""));
      e.dataset.yazi = yazi;
      if (cizim) for (const o of KD_OZNITELIK) { const v = n.getAttribute(o); if (v && v.length < 3000 && /^[\w\s.,#%()+-]*$/.test(v) && !/url/i.test(v)) e.setAttribute(o, v); }
      if (etiket.has(n)) {
        const z = document.createElement("span");
        z.className = `kd kd-z kd${sira}z`; z.dataset.yazi = yazi;
        hedef.append(z);
      } else if (n.parentNode === kok || etiket.has(n.parentNode)) e.setAttribute("aria-hidden", "true");
      kur(n, e, yazi);
      if (yazi || !etiket.has(n)) hedef.append(e);
    }
  }
  return { kurallar, kur(yazi) { if (!govdeli) return null; const f = document.createDocumentFragment(); kur(kok, f, yazi); if (!ana && yazi) f.append(yazi); return f; } };
}

// Tasarımı kok içindeki düğmelere giydirir; sonradan eklenen ve yazısı değişenleri de izler. tasarim boşsa düğmeler eski hâline döner. Dönüş: giyildi mi
const kendiler = {};          // sınıf -> {anahtar, oldu, sayfa, gozcu, kok}
function kendiYaz(kok, sinif, tasarim, g) {
  const anahtar = tasarim ? JSON.stringify([tasarim, g.kendi_renk, g.kendi_kose, g.kendi_hareket, g.ustune, g.basinca, g.tema["--vurgu"], g.tema["--onay"], g.tema["--tehlike"]]) : "";
  const eski = kendiler[sinif];
  if (eski?.anahtar === anahtar && eski.kok === kok || !eski && !tasarim) return !!eski?.oldu;
  if (eski) {
    eski.gozcu?.disconnect();
    document.adoptedStyleSheets = document.adoptedStyleSheets.filter(s => s !== eski.sayfa);
    for (const b of eski.kok.querySelectorAll(".dugme." + sinif)) {
      if (b.querySelector(":scope > .kd-alt")) b.querySelectorAll(":scope > .kd-alt").forEach(e => e.remove());
      else if (b.querySelector(":scope > .kd")) b.textContent = b.dataset.yazi;
      b.classList.remove(sinif); delete b.dataset.yazi;
    }
    delete kendiler[sinif];
  }
  if (!tasarim) return false;
  const yeni = kendiler[sinif] = { anahtar, kok, oldu: false };
  try {
    const t = kendiKur(tasarim, sinif, g);
    if (!t) return false;
    yeni.sayfa = new CSSStyleSheet();
    for (const k of t.kurallar) try { yeni.sayfa.insertRule(k, yeni.sayfa.cssRules.length); } catch (e) { /* tek kural olmayan ya da bozuk: atlanır */ }
    const giydir = b => {
      if (sinif === "kendi" && b.matches(KENDISIZ)) { if (b.classList.contains(sinif)) b.classList.remove(sinif); return; }
      if (!b.classList.contains(sinif)) b.classList.add(sinif);          // değişmediyse yazılmaz: gözcü kendini uyandırmasın
      if (b.childNodes.length !== 1 || b.firstChild.nodeType !== Node.TEXT_NODE) {      // kendi içeriği olan düğme (simge, iki satır): süsler içeriğin arkasına girer
        const arka = b.childNodes.length && !b.querySelector(":scope > .kd") && t.kur("");
        if (arka) { for (const e of arka.children) e.classList.add("kd-alt"); b.prepend(...arka.children); }
        return;
      }
      const yazi = b.textContent, ic = t.kur(yazi);
      b.dataset.yazi = yazi;
      if (ic) b.replaceChildren(ic);
    };
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, yeni.sayfa];
    kok.querySelectorAll(".dugme").forEach(giydir);
    yeni.gozcu = new MutationObserver(l => {
      const d = new Set();
      for (const m of l) {
        const b = m.target.closest?.(".dugme");
        if (b) d.add(b);
        for (const n of m.addedNodes) if (n.nodeType === Node.ELEMENT_NODE) { if (n.matches(".dugme")) d.add(n); n.querySelectorAll(".dugme").forEach(x => d.add(x)); }
      }
      d.forEach(giydir);
    });
    yeni.gozcu.observe(kok, { childList: true, subtree: true, attributes: true, attributeFilter: ["class"] });
    return yeni.oldu = true;
  } catch (e) { console.error("Düğme tasarımı uygulanamadı:", e); return false; }
}

// ---- Kullanıcının kendi kaydırıcısı (Tema sayfası > Kendi kaydırıcılarım) ----
// Düğme tasarımı gibi GÜVENİLMEZ. HTML'den yalnızca hangi kuralın <input type="range">'e uyduğu öğrenilir; kurallar bilinen özelliklerle
// bizim seçicimize yeniden yazılır. Uzunluğu ve yönü program verir; --dolu (yüzde) ve --oran (0-1) çubuğun kendisinde hazırdır.
// Dikey tasarım ekolayzır bantlarında sütuna sığdırılır (stil.css: body.kendi-dikey). :not(#_) temanın hazır kaydırıcılarını ezmek içindir.
const SURGU_YER = { yatay: "input[type=range]:not(.rs-ton, .ses-eq-bant *, .deste-kay *, .surgu-ornek *, #_)", dikey: ":is(.deste-kay, .ses-eq-bant) input[type=range]:not(#_)" };
const SG_DURUM = /:(hover|active|focus-visible|focus-within|focus|disabled)(?![\w-])/g;
function surguKur(tasarim, K, dikey) {
  const giris = new DOMParser().parseFromString(String(tasarim.html).slice(0, 4000), "text/html").querySelector("input[type=range]");
  if (!giris) return null;
  const css = String(tasarim.css).slice(0, 20000), sayfa = new CSSStyleSheet(), kalinlik = dikey ? "width" : "height", TUTAMAK = "::-webkit-slider-thumb";
  sayfa.replaceSync(css);
  const kirpik = /overflow(-[xy])?:\s*(hidden|clip)/.test(css);      // dolu kısmı tutamağın dev gölgesiyle çizen tasarım: gölge çubuğun dışına çıkamaz
  const kurallar = [`${K} { -webkit-appearance: none; appearance: none; ${kalinlik}: 16px; border: 0; border-radius: 0; outline: none; box-shadow: none; background: none${dikey ? "; writing-mode: vertical-lr; direction: rtl; min-width: 0" : ""}${kirpik ? "; overflow: hidden" : ""} }`,
    `${K}${TUTAMAK} { -webkit-appearance: none; appearance: none; width: 16px; height: 16px; border: 0; border-radius: 0; box-shadow: none; background: var(--vurgu) }`];
  function bildirim(style, tam, sozde) {
    const l = [];
    for (const d of kdBol(style.cssText, ";")) {
      const i = d.indexOf(":"), ad = d.slice(0, i).trim();
      let v = d.slice(i + 1).replace(/\s*!important\s*$/i, "").trim();
      const olcu = sozde === TUTAMAK ? /^(width|height|margin(-.+)?|opacity)$/.test(ad) : ad === kalinlik && !v.includes("%") || sozde && /^margin(-.+)?$/.test(ad);
      if (KD_YASAK.test(v) || v.split("(").length !== v.split(")").length) continue;
      if (!ad.startsWith("--") && (!tam || !olcu && !KD_ORTAK.test(ad) || /^(animation|overflow|clip-path)/.test(ad))) continue;
      if (/^transform/.test(ad) && !(sozde === TUTAMAK && ad === "transform" && kdDonusum(v))) continue;
      if (!/^background|color$/.test(ad) && (v = kdKis(v, kirpik && (ad === "box-shadow" || ad.startsWith("--")) ? 2000 : 40)) === null) continue;
      l.push(`${ad}: ${v}`);
    }
    return l.join("; ");
  }
  for (const r of sayfa.cssRules) {
    if (!(r instanceof CSSStyleRule)) continue;
    for (const s of kdBol(r.selectorText, ",")) {
      const [, once, sozde = "", sonra = ""] = s.match(/^(.*?)(?:(::-webkit-slider-(?:thumb|runnable-track))((?::(?:hover|active))*))?$/);
      let durum = "", uyan, tam;
      const sabit = once.replace(SG_DURUM, d => { durum += d; return ""; }).trim() || "*";
      try { tam = giris.matches(sabit); uyan = tam || !sozde && giris.closest(sabit); } catch (e) { continue; }
      const govde = uyan && bildirim(r.style, tam, sozde);      // çubuğu saran öğeden (:root da) yalnızca değişkenler alınır
      if (!govde) continue;
      const k = `${K}${durum}${sozde}${sonra} { ${govde} }`;
      kurallar.push(/:hover/.test(durum + sonra) ? `@media (hover: hover) and (pointer: fine) { ${k} }` : k);
    }
  }
  kurallar.push(`${K}:focus-visible { outline: 2px solid var(--vurgu); outline-offset: 3px }`, `${K}:disabled { filter: grayscale(1) }`);
  return kurallar;
}
// Dikey tasarımın listelerin ve sayfaların kaydırma çubuğundaki hâli; surguKur'un ayıkladığı kurallardan çıkar. Çubuk yer kaplar: en çok 14px.
// Dolu kısım yoktur (--dolu: 0%), tutamağın boyunu tarayıcı verir; yüzdeli köşe uzun tutamağı elipse çevirirdi, hap olur.
function kaydirmaCubugu(kurallar, K) {
  const l = [], degisken = ["--dolu: 0%", "--oran: 0"], CUBUK = "::-webkit-scrollbar";
  for (const r of kurallar) {
    const [, secici, govde] = r.replace(/^@media [^{]*\{ (.*) \}$/s, "$1").match(/^(.*?) \{ (.*) \}$/s), ek = secici.slice(K.length);
    const tutamak = ek.includes("-thumb"), durum = ek.match(/:(hover|active)/g) || [];
    if (/:(focus|disabled)/.test(ek) || !tutamak && durum.length) continue;
    const b = [];
    for (const x of kdBol(govde, ";").map(x => x.trim())) {
      const ad = x.slice(0, x.indexOf(":")), v = x.slice(ad.length + 1).trim();
      if (ad.startsWith("--")) { if (!tutamak) degisken.push(x); else b.push(x); }
      else if (ad === "width" && !tutamak) l.push([CUBUK, `width: clamp(4px, ${v}, 14px); height: clamp(4px, ${v}, 14px)`]);
      else if (/^(background|border)/.test(ad) || ad === "box-shadow" && v.includes("inset")) b.push(/radius/.test(ad) ? `${ad}: ${v.replace(/[\d.]+%/g, "99px")}` : x);
    }
    if (b.length) l.push([CUBUK + (tutamak ? "-thumb" + durum.join("") : "-track"), b.join("; ")]);
  }
  return l.map(([s, b]) => `${s} { ${degisken.join("; ")}; ${b} }`);
}
// yer: önizlemede başka seçici. Dönüş: giyildi mi
const surguler = {};          // seçici -> {anahtar, sayfa}
function surguYaz(yon, tasarim, yer = SURGU_YER[yon]) {
  const anahtar = tasarim ? JSON.stringify([yon, tasarim]) : "", eski = surguler[yer];
  if ((eski?.anahtar || "") === anahtar) return !!eski?.sayfa;
  if (eski?.sayfa) document.adoptedStyleSheets = document.adoptedStyleSheets.filter(s => s !== eski.sayfa);
  delete surguler[yer];
  if (!tasarim) return false;
  const yeni = surguler[yer] = { anahtar, sayfa: null };
  try {
    const kurallar = surguKur(tasarim, yer, yon === "dikey");
    if (!kurallar) return false;
    if (yer === SURGU_YER.dikey) kurallar.push(...kaydirmaCubugu(kurallar, yer));
    const sayfa = new CSSStyleSheet();
    for (const k of kurallar) try { sayfa.insertRule(k, sayfa.cssRules.length); } catch (e) { /* bozuk kural: atlanır */ }
    document.adoptedStyleSheets = [...document.adoptedStyleSheets, sayfa];
    yeni.sayfa = sayfa;
    return true;
  } catch (e) { console.error("Kaydırıcı tasarımı uygulanamadı:", e); return false; }
}

// ---- Modlar sayfası (bilgisayar ve telefon; Python: kipler.py) ----
const kucuk = s => s.toLocaleLowerCase("tr").replace(/ı/g, "i");      // "disc" ve "DISC" aynı sonucu bulsun
const aramaMetni = s => kucuk(s).replace(/[^\p{L}\p{N}]+/gu, "");      // "counter strike", "Counter-Strike 2"yi bulsun
// Yazılana uyan uygulamalar ve (adres yazıldıysa) site: {liste: [{ad, ac, alt}], ipucu}. varMi(ac): zaten ekli
function adayBul(yazi, uygulamalar, varMi) {
  const y = yazi.trim(), liste = [];
  if (/^(https?:\/\/)?[\w-]+(\.[\w-]+)+([\/?#]\S*)?$/i.test(y)) {
    try { const u = new URL(/^https?:/i.test(y) ? y : "https://" + y); liste.push({ ad: u.hostname.replace(/^www\./, ""), ac: u.href.replace(/'/g, "%27"), alt: "Site" }); } catch (e) { /* adres değil */ }
  }
  const bulunan = (uygulamalar || []).filter(u => aramaMetni(u.ad).includes(aramaMetni(y)) && !varMi(u.ac));
  liste.push(...bulunan.slice(0, 10));
  return { liste, ipucu: !uygulamalar ? "Uygulamalar okunuyor…" : bulunan.length > 10 ? `${bulunan.length - 10} uygulama daha var; adını yazarak daralt.` : liste.length ? "" : "Bulunamadı." };
}
// Monitör parlaklığı (Kopru.ekran_parlaklik: [{k, ad, v}]); v null ise kaydırıcı yerine bu yazar
const EKRAN_ISIK_YOK = "Bu ekranın parlaklığı buradan ayarlanamıyor. Monitörün kendi menüsünde DDC/CI ayarı varsa aç; dizüstü ekranını Windows'tan ayarla.";
// Mod formundaki satırlar: bağlı ekranlar, sonra modda kayıtlı olup şu an bağlı olmayanlar
const kipIsikli = (ekranlar, parlak) => [...ekranlar, ...Object.keys(parlak).filter(k => !ekranlar.some(e => e.k === k)).map(k => ({ k, ad: "Bağlı olmayan ekran", v: parlak[k] }))];
const kipEkran = (ekranlar, i) => ekranlar[i] || `${i + 1}. ekran (takılı değil)`;
// Modun ne yaptığı, tek satır: "Işıklar kapalı · Ana ekran siyah · YouTube: 2. ekran"
// acikOto: açık olan otomatik özellikler (Kopru.kipler "oto"); kapali: kapatılan özellikler (Kopru.durum "kapali")
function kipOzeti(k, ekranlar, acikOto, kapali) {
  const s = k.isik === "kapali" ? ["Işıklar kapalı"] : k.isik === "kisik" ? ["Işıklar kısık"] : k.isik === "ayni" ? [] : [k.isik.slice(5) + " şeması"];
  const boyali = k.duvar.map((r, i) => [r, i]).filter(([r, i]) => r && i < ekranlar.length);
  if (boyali.length > 1 && boyali.length === ekranlar.length && boyali.every(([r]) => r === "#000000")) s.push("Bütün ekranlar siyah");
  else s.push(...boyali.map(([r, i]) => `${kipEkran(ekranlar, i)} ${r === "#000000" ? "siyah" : "renkli"}`));
  const parlak = [...new Set(Object.values(k.parlak || {}))];
  if (parlak.length && !kapali.includes("parlaklik")) s.push("Ekran parlaklığı " + parlak.map(v => "%" + v).join(", "));
  s.push(...k.ac.map(x => `${x.ad}: ${kipEkran(ekranlar, x.ekran)}`));
  if (k.eq) s.push(`Ekolayzır: ${k.eq}`);
  const o = k.oto || {}, oto = [...(acikOto.includes("oto_program") && o.exe || []), ...(acikOto.includes("oto_saat") && o.bas ? [`${o.bas} - ${o.bit}`] : [])];
  if (oto.length) s.push("Otomatik: " + oto.join(", "));
  return s.join("  ·  ") || "Henüz bir şey seçilmedi";
}

// elle yazılan hex kodu → "#rrggbb" ya da görünürlüğüyle "#rrggbbaa": "#" olmasa da olur, "f80" = "#ff8800"; eksik ya da yanlışsa null
function hexOku(yazi) {
  const m = /^#?([\da-f]{3,4}|[\da-f]{6}|[\da-f]{8})$/i.exec(yazi.trim());
  return m && "#" + (m[1].length < 6 ? m[1].replace(/./g, "$&$&") : m[1]).toLowerCase();
}
// Işığın şeffafı olmaz: görünürlük parlaklığa çevrilir ("#0000ff80" → "#000080", %0 = söner). null olduğu gibi döner.
const isikRengi = h => h && "#" + [1, 3, 5].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * parseInt(h.slice(7) || "ff", 16) / 255).toString(16).padStart(2, "0")).join("");
