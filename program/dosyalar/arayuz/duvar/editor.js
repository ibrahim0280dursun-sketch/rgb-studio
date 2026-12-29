// Editör: tasarımı değiştirir, çizimi cizim.js'teki Sahne yapar. Python tarafı: studio/duvar_studio/ (Kopru.duvar).
// RGB Studio'nun içinde kendi çerçevesinde çalışır (sayfalar/duvar.js); adları ve biçimleri kabuğunkilerle karışmaz.

const $ = id => document.getElementById(id), py = (ad, ...a) => parent.pywebview.api.duvar[ad](...a);
const OGE = { saat: "Saat", tarih: "Tarih", muzik: "Müzik kartı", cubuk: "Ses çubukları", hava: "Hava durumu", metin: "Yazı", resim: "Resim" };
let fontlar = ["Segoe UI"];      // Python: Duvar.fontlar (Tema sayfasında eklenenler ve bilgisayarda kurulu olanlar)
const TUR = { scene: "İndirilen: ana görseli açılır", video: "İndirilen: video", web: "İndirilen: web" };
const VARSAYILAN_AD = "Duvar kağıdım";

const alan = $("alan"), sahne = new Sahne($("sahne"), true);
const oran = v => Math.max(0, Math.min(1, v));
const ornekSes = an => Array.from({ length: 128 }, (_, i) => Math.abs(Math.sin(an / 500 + (i % 64) / 5)) * (1 - (i % 64) / 90));
const bosArka = tur => ({ tur, x: null, y: null, olcek: 0 });
const bosTasarim = ekranlar => ({ surum: 1, ekranlar, hizala: true, parallaxAcik: true, parallax: 30, net: true, ogeler: [], arka: null, on: null });
let t = bosTasarim([]), arkaKimlik = null, secili = -1, gor = { x: 0, y: 0, o: 1 }, kirli = false, surukle = null, cevirme = null, kaydediyor = false, gizli = false;

function mesaj(metin, hata) { $("mesaj").textContent = metin; $("mesaj").className = hata ? "hata" : ""; }
function kirlet(v = true) { if (v !== kirli) { kirli = v; py("degisti", v); } if (v) { mesaj(""); izle(); } }
// ---- geri al: her değişiklikten kısa süre sonra tasarımın kopyası saklanır; arka plan dosyası değişince liste sıfırlanır ----
let gecmis = [], ileride = [], simdi = "", izleyen = 0;
function gecmisDugme() { $("geri").disabled = !gecmis.length; $("ileri").disabled = !ileride.length; }
function gecmisSifirla() { clearTimeout(izleyen); gecmis = []; ileride = []; simdi = JSON.stringify(t); gecmisDugme(); }
function gecmiseYaz() {
  clearTimeout(izleyen);
  const yeni = JSON.stringify(t);
  if (!t.arka || yeni === simdi) return;
  gecmis.push(simdi); if (gecmis.length > 100) gecmis.shift();
  ileride = []; simdi = yeni; gecmisDugme();
}
function izle() { clearTimeout(izleyen); izleyen = setTimeout(() => surukle ? izle() : gecmiseYaz(), 350); }
function geriGit(al, koy) {
  if (surukle || !t.arka) return;
  gecmiseYaz();
  if (!al().length) return;
  koy().push(simdi); simdi = al().pop();
  t = ekranKoy(JSON.parse(simdi), t.ekranlar); sahne.t = t;
  if (t.arka.tur === "web") sahne._ilet({ ayar: sahne.webAyar() });
  kirlet(); clearTimeout(izleyen); simdi = JSON.stringify(t);
  sahne.kur(); ekranBilgi(); sec(Math.min(secili, t.ogeler.length - 1)); gecmisDugme();
}
const geriAl = () => geriGit(() => gecmis, () => ileride), ileriAl = () => geriGit(() => ileride, () => gecmis);
$("geri").onclick = geriAl; $("ileri").onclick = ileriAl;

function vazgecildi() { return kirli && !confirm("Kaydedilmemiş değişiklikler kaybolacak. Devam edilsin mi?"); }
async function dene(is) { try { await is(); } catch (e) { mesaj(e.message || String(e), true); } }
function sonuc(r) { if (r?.hata) throw new Error(r.hata); return r; }

function pencereAc(baslik, govde, dar) {
  const p = $("pencere");
  p.querySelector("h2").textContent = baslik; p.querySelector(".govde").replaceChildren(govde);
  p.className = dar ? "dar" : ""; p.showModal();
}
$("kapat").onclick = () => $("pencere").close();

// Öğenin alandaki (ekran pikseli) ortası ve döndürülmemiş ölçüsü.
function olcu(i) {
  const o = t.ogeler[i], el = sahne.ogeler[i], a = alan.getBoundingClientRect(), r = el.getBoundingClientRect(), q = gor.o / sahne.yerler[o.ekran].k, g = gercekOlcu(o);
  return { x: r.left - a.left + r.width / 2, y: r.top - a.top + r.height / 2, w: el.offsetWidth * q * (g ? 1 : o.gx), h: el.offsetHeight * q * (g ? 1 : o.gy) };
}
const IMLEC = ["ew-resize", "nwse-resize", "ns-resize", "nesw-resize"];

// ---- görünüm: şablon alana sığdırılır; çerçeveler ve seçim ekran pikselinde çizilir ----
function goster() {
  if (!t.arka || !alan.clientWidth) return;                  // sayfa gizliyken ölçü yok
  const B = saran(sahne.yerler), W = alan.clientWidth, H = alan.clientHeight, o = Math.min(W * .84 / B.w, H * .84 / B.h);
  gor = { o, x: (W - B.w * o) / 2 - B.x * o, y: (H - B.h * o) / 2 - B.y * o };
  $("sahne").style.transform = `translate(${gor.x}px, ${gor.y}px) scale(${o})`;
  const kutu = (sinif, x, y, w, h) => {
    const c = yeniEl("div", sinif);
    Object.assign(c.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
    return c;
  };
  const kutular = sahne.yerler.map((s, i) => {
    const c = kutu("cerceve", gor.x + s.x * o, gor.y + s.y * o, s.w * o, s.h * o);
    c.append(yeniEl("span", "", `Ekran ${i + 1}: ${t.ekranlar[i].w}×${t.ekranlar[i].h}`));
    return c;
  });
  if (secili >= 0) {
    const r = olcu(secili), { tur, aci } = t.ogeler[secili], s = kutu("secim", r.x - r.w / 2 - 4, r.y - r.h / 2 - 4, r.w + 8, r.h + 8), muzik = tur === "muzik", don = yeniEl("i", "don");
    s.style.transform = `rotate(${aci}deg)`; don.dataset.don = 1; don.title = "Döndür"; s.append(don);
    for (const y of [-1, 0, 1]) for (const x of [-1, 0, 1]) {
      if (!x && !y || muzik && !x) continue;                 // müzik kartının boyu içeriğinden gelir
      const h = yeniEl("i", x && y ? "kose" : x ? "yan" : "dik");
      Object.assign(h.style, { left: (x + 1) * 50 + "%", top: (y + 1) * 50 + "%", cursor: IMLEC[mod(Math.round((Math.atan2(y, x) * 180 / Math.PI + aci) / 45), 4)] });
      h.dataset.x = x; h.dataset.y = y; s.append(h);
    }
    kutular.push(s);
    if (surukle?.i === secili && surukle.dx !== undefined) {               // sürüklerken ortaya denk geldi
      const { ekran, x, y } = t.ogeler[secili], e = sahne.yerler[ekran], X = gor.x + e.x * o, Y = gor.y + e.y * o;
      if (x === .5) kutular.push(kutu("kilavuz", X + e.w * o / 2, Y, 1, e.h * o));
      if (y === .5) kutular.push(kutu("kilavuz", X, Y + e.h * o / 2, e.w * o, 1));
    }
  }
  $("cerceveler").replaceChildren(...kutular);
}
function yenile() { sahne.yerlestir(); goster(); }
new ResizeObserver(goster).observe(alan);
$("sahne").addEventListener("load", goster, true);          // resim açılınca ölçüsü belli olur
setInterval(() => secili >= 0 && goster(), 1000);           // saat değişince seçim çerçevesi yazıya uysun

function ekranBilgi() {
  $("ekran-bilgi").textContent = t.ekranlar.map((e, i) => `Ekran ${i + 1}: ${e.w}×${e.h}`).join("\n");
  const fark = t.ekranlar.every(e => e.yogunluk) && t.ekranlar.some(e => e.yogunluk !== t.ekranlar[0].yogunluk);
  $("hizala").disabled = !fark;                             // aynı ekranlarda ya da boyut bilinmiyorsa etkisi yok
  $("hizala").checked = fark && t.hizala;
}

// ---- ayar paneli ----
function ayar(ad, giris, deger = "") {
  const l = yeniEl("label", "ayar"), s = yeniEl("span"), d = yeniEl("span", "soluk", deger);
  s.append(yeniEl("span", "", ad), d); l.append(s, giris);
  return [l, d];
}
function kaydirici(ad, nesne, alanAdi, enAz, enCok, adim, birim, yaz = yenile) {
  const g = yeniEl("input"); Object.assign(g, { type: "range", min: enAz, max: enCok, step: adim, value: nesne[alanAdi] });
  const [l, d] = ayar(ad, g, nesne[alanAdi] + birim);
  g.oninput = () => { nesne[alanAdi] = +g.value; d.textContent = g.value + birim; kirlet(); yaz(); };
  return l;
}
function kutucuk(ad, nesne, alanAdi, yaz = yenile) {
  const l = yeniEl("label", "satir"), g = yeniEl("input"); g.type = "checkbox"; g.checked = nesne[alanAdi];
  g.onchange = () => { nesne[alanAdi] = g.checked; kirlet(); yaz(); };
  l.append(g, yeniEl("span", "", ad));
  return l;
}
// Renk karesi: ışıklardaki renk penceresini (kabuğun kopru.js'i) açar; seçerken önizlemede görünür, vazgeçilirse eski renk döner.
function renkSec(ad, nesne, alanAdi, yaz = yenile) {
  const g = yeniEl("button", "renk-kare"), koy = renk => { nesne[alanAdi] = renk; g.style.setProperty("--renk", renk); yaz(); };
  g.style.setProperty("--renk", nesne[alanAdi]); g.title = "Rengi değiştir";
  g.onclick = async () => {
    const eski = nesne[alanAdi];
    gecmiseYaz();                                            // denenen renkler geri al listesine girmesin
    const yeni = await parent.renkSec(eski, null, koy);
    koy(yeni || eski);
    if (yeni && yeni !== eski) kirlet();
  };
  return ayar(ad, g)[0];
}
function secim(ad, nesne, alanAdi, secenek, yaz = yenile) {  // secenek: [[değer, yazı], …]
  const g = yeniEl("select"); g.append(...secenek.map(([v, m]) => new Option(m, v, false, String(v) === String(nesne[alanAdi]))));
  g.onchange = () => { nesne[alanAdi] = secenek[g.selectedIndex][0]; kirlet(); yaz(); };
  return ayar(ad, g)[0];
}
function yaziGir(ad, nesne, alanAdi, cok) {
  const g = yeniEl(cok ? "textarea" : "input"); if (!cok) g.type = "text";
  g.maxLength = 500; g.value = nesne[alanAdi]; g.oninput = () => { nesne[alanAdi] = g.value; kirlet(); yenile(); };
  return ayar(ad, g)[0];
}
const baslik = ad => yeniEl("h3", "", ad);
const acikGrup = new Set();                                  // panel yeniden kurulunca açık bölüm açık kalsın
function grup(ad, ...icerik) {
  const g = yeniEl("details", "grup"); g.open = acikGrup.has(ad);
  g.ontoggle = () => acikGrup[g.open ? "add" : "delete"](ad);
  g.append(yeniEl("summary", "", ad), ...icerik);
  return g;
}
function dugme(ad, sinif, is) { const d = yeniEl("button", "dugme " + sinif, ad); d.onclick = is; return d; }

function panel() {
  const k = $("ayarlar"), o = t.ogeler[secili];
  $("ayar-baslik").textContent = o ? OGE[o.tur] : "Arka plan";
  document.querySelectorAll("#ekle .dugme, #kaydet, #uygula").forEach(d => { d.disabled = !t.arka || kaydediyor && !d.closest("#ekle"); });
  if (!t.arka) return k.replaceChildren(yeniEl("p", "soluk", "Önce bir fotoğraf seç."));
  if (o) return k.replaceChildren(...ogeAyar(o));
  k.replaceChildren(...arkaAyar());
}

// Modellerin küçük canlı önizlemesi; tıklanınca seçilen öğe o modele geçer.
function modelSec(o) {
  const k = yeniEl("div", "modeller");
  for (const [ad, m] of Object.entries(MODEL[o.tur])) {
    const b = yeniEl("button", "model"), kap = yeniEl("div"), ornek = { ...OGE_ILK[o.tur], renk: m.renk || "#ffffff", model: ad, golge: false, sayi: 16 }, el = ogeKur(ornek);
    b.setAttribute("aria-pressed", ad === o.model); kap.append(el); b.append(kap, yeniEl("span", "", m.ad));
    ogeBicimle(el, ornek, 20); ogeYaz(el, ornek, new Date(), { ...sahne.sarki, ornek: ornekHava() });
    b.onclick = () => {
      const eski = modeli(o).renk || OGE_ILK[o.tur].renk;
      if (o.renk === eski) o.renk = m.renk || OGE_ILK[o.tur].renk;       // renk elle seçilmediyse modele yakışanı gelir
      o.model = ad; kirlet(); sahne.kur(); panel(); goster();
    };
    k.append(b);
    if (ad === o.model) requestAnimationFrame(() => { k.scrollTop = b.offsetTop - k.offsetTop - (k.clientHeight - b.offsetHeight) / 2; });
    requestAnimationFrame(() => {                            // ölçü ve renk ancak sayfaya konunca bilinir
      if (o.tur === "cubuk") for (let i = 0; i < 12; i++) sesCiz(el, ornek, ornekSes(700));
      const r = Math.min(1.6, 96 / el.offsetWidth, 42 / el.offsetHeight); el.style.transform += ` scale(${r})`;
    });
  }
  return k;
}

// Şehir tasarımda bir kez durur: efekt ve hava öğesi aynı şehri kullanır.
function sehirAyar() {
  const d = yeniEl("p", "soluk"), yaz = () => { const h = havaYazi(t.hava?.sehir); yaziKoy(d, h.an ? `Şu an: ${h.derece}, ${h.ad}` : h.ad); };
  yaz(); const z = setInterval(() => d.isConnected ? yaz() : clearInterval(z), 1000);
  return [secim("Şehir", t.hava, "sehir", [["", "Seç…"], ...sehirler().map(s => [s, s])], () => { yenile(); yaz(); }), d,
    yeniEl("p", "soluk", `Hava ${HAVA_KAYNAK} sitesinden gelir (CC BY 4.0), 20 dakikada bir sorulur. Siteye yalnızca ilin yaklaşık konumu gider.`)];
}

function ogeAyar(o) {
  const m = modeli(o), ef = EFEKT[o.efekt] || EFEKT.yok, yaz2 = () => { yenile(); panel(); }, ses = o.tur === "cubuk", resim = o.tur === "resim", oto = o.otoRenk !== "yok", kartIki = m.kart && m.iki, ciftRenk = m.yazi && !m.kart && !m.gecissiz && o.tur !== "muzik" || ses;
  return [
    ...(resim ? [] : [baslik("Model"), modelSec(o)]),
    ...(o.tur === "metin" ? [baslik("İçerik"), ...(o.model === "selam" ? [yaziGir("İsim", o, "isim"), yeniEl("p", "soluk", "Saate göre değişir: Günaydın, İyi günler, İyi akşamlar, İyi geceler.")]
      : [yaziGir("Yazı", o, "metin", true), secim("Satırları hizala", o, "hiza", [["left", "Sola"], ["center", "Ortaya"], ["right", "Sağa"]]),
        yeniEl("p", "soluk", "Canlı bilgi: {saat} {tarih} {gün} {ay} {yıl} {hafta} {selam} {şarkı} {sanatçı}\nGeri sayım (gün): {kalan:2027-06-01}")])] : []),
    ...(resim ? resimAyar(o, yaz2) : []),
    ...(o.tur === "hava" ? [baslik("Şehir"), ...sehirAyar()] : []),
    ...(o.tur === "saat" ? [...(m.snsiz ? [] : [kutucuk("Saniyeyi göster", o, "saniye")]), ...(m.on2siz ? [] : [kutucuk("12 saatlik", o, "saat12")]),
      ...(m.yanar ? [kutucuk("Ayraç yanıp sönsün", o, "yanson")] : [])] : []),
    ...(o.tur === "tarih" && o.model === "duz" ? [secim("Biçim", o, "bicim", Object.entries(TARIH_BICIM).map(([k, v]) => [k, v[0]])), kutucuk("Büyük harf", o, "buyuk")] : []),
    ...(ses ? [...(m.sayisiz ? [] : [kaydirici("Çubuk sayısı", o, "sayi", 8, 96, 2, "")]), kaydirici("Duyarlılık", o, "duyar", 20, 300, 5, "%"), kaydirici("Yumuşaklık", o, "yumusak", 0, 95, 5, "%"),
      ...(m.cizgi ? [] : [kaydirici("Aralık", o, "bosluk", 0, 85, 5, "%"), kaydirici("Köşe yuvarlaklığı", o, "kose", 0, 100, 5, "%")]), kutucuk("Bas ortada, iki yana açılsın", o, "simetri")] : []),
    ...(o.tur === "muzik" ? [...(m.kosesiz && !o.zemin ? [] : [kaydirici("Köşe yuvarlaklığı", o, "kose", 0, 50, 1, "%")]), ...(m.kart ? [] : [kutucuk("Kart zemini", o, "zemin", yaz2)])] : []),
    baslik(resim ? "Görünüm" : "Renk"),
    ...(resim ? [] : [secim("Rengi nereden alsın", o, "otoRenk", [["yok", "Ben seçerim"], ...(t.arkaRenk ? [["arka", "Duvar kağıdından"]] : []), ["sarki", "Çalan şarkının kapağından"]], yaz2)]),
    ...(!resim && (!oto || kartIki) ? [renkSec("Renk", o, "renk")] : []),
    ...(ciftRenk ? [kutucuk("İki renk geçişli", o, "ikirenk", yaz2)] : []),
    ...(oto ? [] : ciftRenk && (o.ikirenk || o.canli === "akis") || m.iki && !ses ? [renkSec("İkinci renk", o, "renk2")] : []),
    ...(m.kart || o.zemin ? [renkSec("Kart rengi", o, "kart")] : []),
    kaydirici("Görünürlük", o, "gorunurluk", 5, 100, 1, "%"),
    ...(m.yazi ? [baslik("Yazı"), secim("Yazı tipi", o, "font", (fontlar.includes(o.font) ? fontlar : [o.font, ...fontlar]).map(f => [f, f])), kaydirici("Harf aralığı", o, "aralik", -10, 60, 1, ""), ...(o.tur === "metin" ? yaziAyar(o) : [kutucuk("Kalın", o, "kalin")])] : []),
    ...(o.tur === "metin" ? yaziGruplari(o, yaz2) : []),
    baslik("Efekt"), secim("Efekt", o, "efekt", Object.entries(EFEKT).filter(([k, v]) => resim ? k !== "gokkusagi" : !v.resim).map(([k, v]) => [k, v.ad]), yaz2),
    ...(ef.renk && !oto ? [renkSec("Efekt rengi", o, "efektRenk")] : []),
    ...(ef.guc ? [kaydirici("Efekt gücü", o, "guc", 10, 100, 5, "%")] : []), ...(ef.sure ? [kaydirici("Efekt hızı", o, "efektHiz", 5, 200, 5, "%")] : []),
    kutucuk("Gölge", o, "golge", yaz2), ...(o.golgeRenk && o.golge ? [grup("Gölge ayarları", renkSec("Gölge rengi", o, "golgeRenk"), kaydirici("Sağa kayma", o, "golgeX", -60, 60, 1, ""), kaydirici("Aşağı kayma", o, "golgeY", -60, 60, 1, ""), kaydirici("Yumuşaklık", o, "golgeB", 0, 80, 1, ""))] : []),
    ...(o.karisim ? [grup("Karışım ve eğim", secim("Arka planla karışım", o, "karisim", Object.entries(KARISIM)), kaydirici("Yana eğ (3B)", o, "egimY", -70, 70, 1, "°"), kaydirici("Öne / arkaya eğ (3B)", o, "egimX", -70, 70, 1, "°"))] : []),
    baslik("Boyut ve yer"), kaydirici("Boyut", o, "boyut", .5, 60, .1, ""), kaydirici("Döndürme", o, "aci", -180, 180, 1, "°"),
    ...(t.on ? [kutucuk("Öndeki katmanın arkasında kalsın", o, "arkada")] : []),
    dugme("Yatay ortala", "", () => { o.x = .5; kirlet(); yenile(); }), dugme("Dikey ortala", "", () => { o.y = .5; kirlet(); yenile(); }),
    dugme("Öne al", "", () => siraDegis(1)), dugme("Arkaya al", "", () => siraDegis(-1)),
    dugme("Uzatma ve dönmeyi sıfırla", "", () => { o.gx = o.gy = 1; o.aci = 0; kirlet(); yaz2(); }), dugme("Çoğalt", "", cogalt), dugme("Sil", "tehlike", sil),
  ];
}

const ORAN = [["", "Özgün"], ["1 / 1", "Kare 1:1"], ["16 / 9", "Geniş 16:9"], ["21 / 9", "Çok geniş 21:9"], ["4 / 3", "4:3"], ["3 / 4", "Dikey 3:4"], ["9 / 16", "Dikey 9:16"]];
function resimAyar(o, yaz2) {
  const maske = () => { if (o.maske !== "yok" && !o.oran && !["oval", "egik", "kemer", "balon"].includes(o.maske)) o.oran = "1 / 1"; yaz2(); };       // daire, yıldız… kare resimde düzgün durur
  return [baslik("Resim"), secim("Şekil", o, "maske", Object.entries(MASKE).map(([k, v]) => [k, v[0]]), maske), ...(o.maske === "yok" ? [kaydirici("Köşe yuvarlaklığı", o, "kose", 0, 50, 1, "%")] : []),
    secim("En boy oranı", o, "oran", ORAN, yaz2),
    ...(o.oran ? [secim("Sığdırma", o, "sigdir", [["cover", "Kırparak doldur"], ["contain", "Tamamını göster"], ["fill", "Esnet"]], yaz2), ...(o.sigdir === "cover" ? [kaydirici("Kırpma: yatay", o, "kx", 0, 100, 1, "%"), kaydirici("Kırpma: dikey", o, "ky", 0, 100, 1, "%")] : [])] : []),
    kutucuk("Sağdan sola çevir", o, "ayna"), kutucuk("Baş aşağı çevir", o, "takla"),
    grup("Çerçeve ve kenar", kaydirici("Çerçeve kalınlığı", o, "cer", 0, 40, 1, "", yenile), renkSec("Çerçeve rengi", o, "cerRenk"), kaydirici("Kenarları erit", o, "erime", 0, 100, 5, "%"), kaydirici("Yansıma", o, "yansima", 0, 100, 5, "%")),
    grup("Renk ayarları", ...[["Parlaklık", "parlaklik", 0, 200, "%"], ["Kontrast", "kontrast", 0, 200, "%"], ["Renk canlılığı", "doygunluk", 0, 300, "%"], ["Renk tonu", "ton", -180, 180, "°"], ["Bulanıklık", "bulanik", 0, 40, ""], ["Eskitme (sepya)", "sepya", 0, 100, "%"]]
      .map(([ad, k, a, b, birim]) => kaydirici(ad, o, k, a, b, 1, birim)), kutucuk("Renkleri tersine çevir", o, "ters"),
      dugme("Renkleri sıfırla", "", () => { for (const k of ["parlaklik", "kontrast", "doygunluk", "ton", "bulanik", "sepya", "ters"]) o[k] = OGE_ILK.resim[k]; kirlet(); yaz2(); }))];
}
function yaziAyar(o) {
  const agirlik = { v: o.agirlik || (o.kalin ? 700 : 400) };
  return [kaydirici("Satır aralığı", o, "satir", 70, 250, 5, "%"), secim("Kalınlık", agirlik, "v", [[200, "Çok ince"], [300, "İnce"], [400, "Normal"], [600, "Yarı kalın"], [700, "Kalın"], [900, "Çok kalın"]], () => { o.agirlik = agirlik.v; yenile(); }),
    secim("Harfler", o, "harf", [["yok", "Yazıldığı gibi"], ["buyuk", "BÜYÜK HARF"], ["kucuk", "küçük harf"], ["bas", "Baş Harfler Büyük"]]),
    secim("Çizgi", o, "cizgi", [["none", "Yok"], ["underline", "Altı çizili"], ["line-through", "Üstü çizili"], ["overline", "Üstünde çizgi"]]), kutucuk("Eğik (italik)", o, "italik")];
}
function yaziGruplari(o, yaz2) {
  return [...(o.ikirenk && o.canli !== "akis" ? [kaydirici("Renk geçişinin yönü", o, "gecisAci", 0, 360, 5, "°")] : []),
    grup("Canlandırma ve kavis", secim("Canlandırma", o, "canli", Object.entries(CANLI).map(([k, v]) => [k, v.ad]), yaz2), ...(o.canli === "yok" ? [] : [kaydirici("Canlandırma hızı", o, "canliHiz", 5, 200, 5, "%")]), kaydirici("Kavis", o, "egri", -100, 100, 1, "")),
    grup("Kenar çizgisi", kaydirici("Kalınlık", o, "kontur", 0, 20, 1, ""), renkSec("Çizgi rengi", o, "konturRenk"), kutucuk("İçi boş olsun", o, "bos")),
    grup("Arkasındaki kutu", kutucuk("Kutu göster", o, "kutu", yaz2), ...(o.kutu ? [renkSec("Kutu rengi", o, "kart"), kaydirici("Kutu görünürlüğü", o, "kutuGuc", 0, 100, 5, "%"), kaydirici("İç boşluk", o, "kutuPay", 0, 200, 5, "%"), kaydirici("Köşe yuvarlaklığı", o, "kutuKose", 0, 150, 5, ""),
      kaydirici("Çerçeve kalınlığı", o, "kutuCizgi", 0, 20, 1, ""), renkSec("Çerçeve rengi", o, "kutuCizgiRenk")] : []))];
}

const webEtiket = (ad, d) => ad === "schemecolor" ? "Ana renk" : new DOMParser().parseFromString(String(d.text || ad), "text/html").body.textContent.trim() || ad;
function webAyarlari() {
  const { tanim = {}, ozellik } = t.arka, cikti = [];
  for (const [ad, d] of Object.entries(tanim).sort((a, b) => (a[1].order ?? 0) - (b[1].order ?? 0))) {
    const yer = { v: ozellik[ad] ?? d.value }, yaz = () => { ozellik[ad] = yer.v; sahne._ilet({ ayar: sahne.webAyar(ad) }); }, m = webEtiket(ad, d);
    if (d.type === "bool") cikti.push(kutucuk(m, yer, "v", yaz));
    else if (d.type === "slider") cikti.push(kaydirici(m, yer, "v", d.min ?? 0, d.max ?? 100, d.step || (d.fraction ? .01 : 1), "", yaz));
    else if (d.type === "combo") cikti.push(secim(m, yer, "v", (d.options || []).map(s => [s.value, s.label]), yaz));
    else if (d.type === "color") {                           // Wallpaper Engine rengi: "0.2 0.4 1"; şeffaflığı yoktur, koyulaşır
      const r = { v: "#" + String(yer.v).split(" ").slice(0, 3).map(x => Math.round(oran(+x || 0) * 255).toString(16).padStart(2, "0")).join("") };
      cikti.push(renkSec(m, r, "v", () => { yer.v = [1, 3, 5].map(i => +(parseInt(isikRengi(r.v).slice(i, i + 2), 16) / 255).toFixed(4)).join(" "); yaz(); }));
    } else if (d.type === "textinput") {
      const g = yeniEl("input"); g.type = "text"; g.value = yer.v ?? ""; g.oninput = () => { yer.v = g.value; kirlet(); yaz(); };
      cikti.push(ayar(m, g)[0]);
    }
  }
  return cikti.length ? [baslik("Duvar kağıdının kendi ayarları"), ...cikti] : [];
}

function arkaAyar() {
  const web = t.arka.tur === "web", yaz2 = () => { yenile(); panel(); }, yakin = { v: Math.round(sahne.arkaYer.olcek / sahne.arkaYer.enAz * 100) };
  return [
    ...(web ? [kutucuk("Tek parça olarak bütün ekranlara yay", t.arka, "yay", yaz2)] : []),
    ...(!web || t.arka.yay ? [kaydirici("Büyütme", yakin, "v", 100, 400, 1, "%", () => buyut(sahne.arkaYer.enAz * yakin.v / 100)),
      dugme("Ortala", "", () => { t.arka.x = t.arka.y = null; kirlet(); yenile(); })] : []),
    ...(web || t.arka.hareketli ? [] : [kutucuk("Büyüyen görüntüyü netleştir", t, "net")]),
    ...gorunumAyar(yaz2), ...havaAyar(yaz2), ...onAyar(yaz2),
    baslik("Fare"), kutucuk("Fareyle kaysın (parallax)", t, "parallaxAcik", () => { sahne.fare(0, 0); yaz2(); }),
    ...(t.parallaxAcik ? [kaydirici("Kayma miktarı", t, "parallax", 5, PARALLAX_EN_COK, 5, "")] : []),
    ...(web ? webAyarlari() : [yeniEl("p", "soluk", "Arka planı sürükleyerek kaydır, tekerlekle büyüt. Soluk bölüm ekranların dışında kalır.")]),
  ];
}
const SUZGEC = [["Parlaklık", "parlaklik", 20, 180, "%"], ["Kontrast", "kontrast", 40, 180, "%"], ["Renk canlılığı", "doygunluk", 0, 250, "%"], ["Renk tonu", "ton", -180, 180, "°"],
  ["Bulanıklık", "bulanik", 0, 40, ""], ["Kenarları karart", "karart", 0, 100, "%"]];
function gorunumAyar(yaz2) {
  return [baslik("Görünüm"), ...SUZGEC.map(([ad, k, a, b, birim]) => kaydirici(ad, t.suzgec, k, a, b, 1, birim)),
    dugme("Görünümü sıfırla", "", () => { t.suzgec = { ...SUZGEC_ILK }; kirlet(); yaz2(); })];
}
function havaAyar(yaz2) {
  const h = t.hava, tur = { v: h.tur };
  return [baslik("Hava efekti"), secim("Efekt", tur, "v", Object.entries(HAVA).map(([k, v]) => [k, v.ad]), () => {
    if (h.renk === HAVA[h.tur].renk) h.renk = HAVA[tur.v].renk;           // renk elle seçilmediyse efekte yakışanı gelir
    h.tur = tur.v; kirlet(); yaz2();
  }), ...(h.tur === "gercek" ? [...sehirAyar(), yeniEl("p", "soluk", "Yağmurda yağmur, karda kar, fırtınada fırtına, siste sis görünür. Hava açık ya da bulutluysa efekt olmaz.")] : []),
    ...(h.tur === "yok" ? [] : [kaydirici("Yoğunluk", h, "yogunluk", 5, 200, 5, "%"), kaydirici("Hız", h, "hiz", 5, 200, 5, "%"), kaydirici("Büyüklük", h, "boyut", 10, 200, 5, "%"),
    renkSec("Renk", h, "renk"), secim("Kare hızı", h, "kare", [[60, "60 kare/sn (daha akıcı)"], [30, "30 kare/sn (daha az yük)"]]), kutucuk("Saatin ve yazıların önünde olsun", h, "onde")])];
}
// Derinlik: arka plandan kesilmiş şeffaf resim, öğelerin önünde durur.
function onAyar(yaz2) {
  const koy = () => dene(async () => { const r = sonuc(await py("resim_sec")); if (r) { t.on = { ...ON_ILK, ...r }; kirlet(); sahne.kur(); panel(); } });
  if (!t.on) return [baslik("Derinlik"), yeniEl("p", "soluk", "Arka plandan kesilmiş şeffaf bir PNG ekle (dağ, karakter). Saat ve yazılar onun arkasında kalır."), dugme("Öndeki katmanı seç", "", koy)];
  return [baslik("Derinlik: öndeki katman"), kaydirici("Büyüklük", t.on, "buyuk", 10, 200, 1, "%"), kaydirici("Yatay yer", t.on, "sx", -100, 100, .5, "%"), kaydirici("Dikey yer", t.on, "sy", -100, 100, .5, "%"),
    ...(t.parallaxAcik ? [kaydirici("Fareyle fazladan kayma", t.on, "kayma", 0, 200, 5, "%")] : []),
    dugme("Başka katman seç", "", koy), dugme("Katmanı kaldır", "tehlike", () => { t.on = null; kirlet(); sahne.kur(); yaz2(); })];
}
function sec(i) { secili = i; panel(); goster(); }
function sil() { t.ogeler.splice(secili, 1); secili = -1; kirlet(); sahne.kur(); sec(-1); }

function cogalt() {
  const o = t.ogeler[secili];
  t.ogeler.push({ ...o, x: oran(o.x + .03), y: oran(o.y + .03) }); kirlet(); sahne.kur(); sec(t.ogeler.length - 1);
}
// Sağ tık: öğenin hızlı işleri, Işıklar sayfasındaki menüyle (kabuğun kopru.js'i). Klavyenin menü tuşu seçili öğede açar.
alan.addEventListener("contextmenu", e => {
  e.preventDefault();
  if (!t.arka || surukle) return;
  const el = e.target.closest(".ds-oge"), i = el ? +el.dataset.oge : e.button !== 2 || e.target.closest(".secim") ? secili : -1, o = t.ogeler[i];
  if (!o) return;
  sec(i);
  const c = frameElement.getBoundingClientRect(), a = alan.getBoundingClientRect(), r = olcu(i), [x, y] = e.button === 2 ? [e.clientX, e.clientY] : [a.left + r.x, a.top + r.y];
  const varsa = (yon, is) => t.ogeler.some((z, j) => z.ekran === o.ekran && (j - i) * yon > 0) ? is : null, ortala = eksen => () => { o[eksen] = .5; kirlet(); yenile(); };
  parent.menuAc(c.left + x, c.top + y, [OGE[o.tur], ["Öne al", varsa(1, () => siraDegis(1))], ["Arkaya al", varsa(-1, () => siraDegis(-1))], null,
    ["Çoğalt", cogalt], ["Yatay ortala", ortala("x")], ["Dikey ortala", ortala("y")], null, ["Sil", sil]]);
});
// Menü kabuğun sayfasındadır: çerçevenin içindeki tıklama ve Esc ona kendiliğinden ulaşmaz.
function menuKapat(olay) { const m = parent.document.querySelector(".acilir"); if (m) parent.document.body.dispatchEvent(olay); return !!m; }
addEventListener("pointerdown", () => menuKapat(new parent.MouseEvent("mousedown")), true);
addEventListener("keydown", e => { if (e.key === "Escape" && menuKapat(new parent.KeyboardEvent("keydown", { key: "Escape" }))) e.stopPropagation(); }, true);

function siraDegis(yon) {                                    // aynı ekrandaki bir sonraki / önceki öğeyle yer değiştirir
  const L = t.ogeler, o = L[secili];
  let j = secili + yon;
  while (L[j] && L[j].ekran !== o.ekran) j += yon;
  if (!L[j]) return mesaj(yon > 0 ? "Zaten en önde." : "Zaten en arkada.");
  L.splice(secili, 1); L.splice(j, 0, o); kirlet(); sahne.kur(); sec(j);
}

for (const [tur, ad] of Object.entries(OGE)) $("ekle").append(dugme(ad, "", () => dene(async () => {
  const ek = tur === "resim" ? sonuc(await py("resim_sec")) : {};
  if (!ek) return;
  const ekran = t.ogeler.filter(x => x.tur === tur).length % t.ekranlar.length;      // ikincisi sonraki ekrana
  t.ogeler.push({ ...OGE_ILK[tur], ...ek, ekran });
  kirlet(); sahne.kur(); sec(t.ogeler.length - 1);
})));

// ---- arka planı büyütme: (mx, my) şablon noktası yerinde kalır ----
function buyut(olcek, mx, my) {
  const a = sahne.arkaYer, B = saran(sahne.yerler);
  mx ??= B.x + B.w / 2; my ??= B.y + B.h / 2;
  olcek = Math.min(a.enAz * 4, Math.max(a.enAz, olcek));
  Object.assign(t.arka, { olcek, x: mx - (mx - a.x) * olcek / a.olcek, y: my - (my - a.y) * olcek / a.olcek });
  kirlet(); yenile();
}

// ---- fare ve klavye ----
function nokta(e) { const r = alan.getBoundingClientRect(); return { x: (e.clientX - r.left - gor.x) / gor.o, y: (e.clientY - r.top - gor.y) / gor.o }; }

// Tutulan kenar fareyi izler, karşı kenar yerinde kalır. Köşe: oranı bozmadan büyütür; kenar: yalnızca o yönde uzatır.
function tutamac(e) {
  const o = t.ogeler[secili], el = sahne.ogeler[secili], r = olcu(secili), m = el.querySelector(".ds-muzik > div"), a = o.aci * Math.PI / 180;
  surukle = e.target.dataset.don ? { i: secili, don: true, ...r }
    : { i: secili, tx: +e.target.dataset.x, ty: +e.target.dataset.y, o0: { ...o }, ...r, c: Math.cos(a), s: Math.sin(a),
        fx: e.clientX, fy: e.clientY, sabit: m ? r.w * (1 - m.offsetWidth / el.offsetWidth) : 0 };
  alan.setPointerCapture(e.pointerId);
}
function dondur(e) {
  const a = alan.getBoundingClientRect(), o = t.ogeler[surukle.i];
  let d = Math.atan2(e.clientY - a.top - surukle.y, e.clientX - a.left - surukle.x) * 180 / Math.PI + 90;
  const adim = e.shiftKey ? 15 : 45, yakin = Math.round(d / adim) * adim;
  if (e.shiftKey || Math.abs(d - yakin) < 3) d = yakin;     // düz ve çapraz açılara yapışır
  o.aci = Math.round(mod(d + 180, 360) - 180); kirlet(); yenile();
}
function uzat(e) {
  const { tx, ty, o0, w, h, x, y, fx, fy, sabit, c, s: sn } = surukle, o = t.ogeler[surukle.i], s = sahne.yerler[o.ekran], dx = e.clientX - fx, dy = e.clientY - fy;
  const sinirla = (v, a, b) => Math.min(b, Math.max(a, v)), W = w + tx * (dx * c + dy * sn), H = h + ty * (dy * c - dx * sn);      // farenin yolu öğenin kendi yönünde
  if (tx && ty) o.boyut = +sinirla(o0.boyut * Math.max(W / w, H / h), .5, 60).toFixed(2);
  else if (tx) o.gx = sinirla(o0.gx * (W - sabit) / (w - sabit), .2, 8);
  else o.gy = sinirla(o0.gy * H / h, .2, 8);
  yenile();
  const r = olcu(surukle.i), ax = tx * (r.w - w) / 2, ay = ty * (r.h - h) / 2;          // sınıra dayanmış olabilir: gerçek ölçüyle yerleştirilir
  o.x = oran((x + ax * c - ay * sn - gor.x - s.x * gor.o) / (s.w * gor.o)); o.y = oran((y + ax * sn + ay * c - gor.y - s.y * gor.o) / (s.h * gor.o));
  kirlet(); yenile();
}

alan.onpointerdown = e => {
  if (!t.arka || e.button) return;
  if (e.target.dataset.x || e.target.dataset.don) return tutamac(e);
  const el = e.target.closest(".ds-oge"), i = el ? +el.dataset.oge : -1, n = nokta(e);
  sec(i);
  if (i >= 0) {
    const o = t.ogeler[i], s = sahne.yerler[o.ekran];
    surukle = { i, ekran: o.ekran, dx: s.x + o.x * s.w - n.x, dy: s.y + o.y * s.h - n.y };
  } else { sahne.fare(0, 0); surukle = { i, dx: sahne.arkaYer.x - n.x, dy: sahne.arkaYer.y - n.y }; }
  alan.setPointerCapture(e.pointerId); alan.classList.add("suruklenen");
};
alan.onpointermove = e => {
  if (!t.arka) return;
  const n = nokta(e);
  if (!surukle) {
    const B = saran(sahne.yerler);
    return sahne.fare(oran((n.x - B.x) / B.w) * 2 - 1, oran((n.y - B.y) / B.h) * 2 - 1);
  }
  if (surukle.don) return dondur(e);
  if (surukle.tx !== undefined) return uzat(e);
  const x = n.x + surukle.dx, y = n.y + surukle.dy;
  if (surukle.i < 0) {
    t.arka.x = x; t.arka.y = y; yenile();
    t.arka.x = sahne.arkaYer.x; t.arka.y = sahne.arkaYer.y;       // sınıra dayanmış yer saklanır
  } else {
    const o = t.ogeler[surukle.i], icinde = sahne.yerler.findIndex(s => n.x >= s.x && n.x < s.x + s.w && n.y >= s.y && n.y < s.y + s.h);
    if (icinde >= 0) o.ekran = icinde;
    const s = sahne.yerler[o.ekran];
    o.x = oran((x - s.x) / s.w); o.y = oran((y - s.y) / s.h);
    if (!e.altKey) {                                         // ekranın ortasına yapışır; Alt basılıyken serbest
      if (Math.abs(o.x - .5) * s.w * gor.o < 6) o.x = .5;
      if (Math.abs(o.y - .5) * s.h * gor.o < 6) o.y = .5;
    }
    yenile();
  }
  kirlet();
};
alan.onpointerup = alan.onpointercancel = () => {
  const s = surukle;
  surukle = null; alan.classList.remove("suruklenen");
  if (!s || !t.arka) return;
  if (s.ekran !== undefined && s.ekran !== t.ogeler[s.i].ekran) sahne.kur();       // yeni ekranda sırası listedeki gibi olsun
  if (s.tx !== undefined || s.don) panel();
  goster();
};
addEventListener("keydown", e => {
  if (!e.ctrlKey || e.altKey || $("pencere").open || e.target.matches("textarea, input[type=text]")) return;
  const is = { z: e.shiftKey ? ileriAl : geriAl, y: ileriAl, d: () => t.ogeler[secili] && cogalt() }[e.key.toLowerCase()];
  if (is) { e.preventDefault(); is(); }
});
alan.addEventListener("wheel", e => {
  if (!t.arka) return;
  e.preventDefault();
  const n = nokta(e); buyut(sahne.arkaYer.olcek * Math.exp(-e.deltaY * .001), n.x, n.y);
  if (secili < 0) panel();
}, { passive: false });
alan.onkeydown = e => {
  const o = t.ogeler[secili], yon = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
  if (!o) return;
  if (e.key === "Delete") return sil();
  if (e.key === "Escape") return sec(-1);
  if (!yon) return;
  e.preventDefault();
  const n = e.shiftKey ? .02 : .002;
  o.x = oran(o.x + yon[0] * n); o.y = oran(o.y + yon[1] * n); kirlet(); yenile();
};

// ---- açma ve kaydetme ----
function ekranKoy(tasarim, ekranlar) {                      // öğeler var olan bir ekranda kalsın (ekran sayısı azalmış olabilir)
  return { ...tasarim, ekranlar, ogeler: tasarim.ogeler.map(o => ({ ...o, ekran: Math.min(o.ekran, ekranlar.length - 1) })) };
}
// MP4 / MOV: editör aslını oynatır, WebM çevirisi arkada sürer; kaydetme bitmesini bekler.
function cevirmeDurdur() { if (cevirme) cevirme.iptal = true; cevirme = null; $("cevirme").hidden = true; }
function cevirmeBaslat(arka) {
  const c = cevirme = { iptal: false }, kutu = $("cevirme"), bas = performance.now();
  const yaz = o => {
    if (cevirme !== c) return;
    const kalan = (performance.now() - bas) / 1000 * (1 - o) / o;
    kutu.lastElementChild.value = o;
    kutu.firstElementChild.textContent = `Video arkada hazırlanıyor: %${Math.round(o * 100)}` + (o > .03 ? kalan > 90 ? `, yaklaşık ${Math.round(kalan / 60)} dk` : `, yaklaşık ${Math.ceil(kalan)} sn` : "");
  };
  kutu.hidden = false; yaz(.0001); sahne.kaynak?.pause?.();                // önizleme de çözücüyü kullanır, durunca çevirme hızlanır
  const al = async (b, s) => {
    const y = await fetch(arka.adres, { headers: { Range: `bytes=${b}-${s - 1}` } });
    if (!y.ok) throw new Error("Video dosyası okunamadı.");
    return y.arrayBuffer();
  };
  c.soz = (async () => {
    const webm = await webmeCevir(al, arka.boyut, yaz, () => c.iptal);
    if (!webm) return null;
    const yer = await py("cevrilen_yeri");
    const g = await fetch(yer.adres, { method: "POST", body: webm.slice() });      // türsüz: tür başlığı olsa tarayıcı önce izin sorar (CORS)
    if (!g.ok) throw new Error("Çevrilen video yazılamadı (disk dolu olabilir).");
    return yer.kimlik;
  })();
  c.soz.catch(h => { if (cevirme === c) mesaj(h.message, true); }).then(() => { if (cevirme === c) { kutu.hidden = true; if (!gizli) sahne.kaynak?.play?.(); } });
}
async function arkaKoy(arka, tasarim) {
  const cevir = arka.tur === "cevir";
  tasarim.arka.tur = cevir ? "video" : arka.tur; tasarim.arka.hareketli = !!arka.hareketli;
  if (arka.tur === "web") Object.assign(tasarim.arka, { sayfa: arka.sayfa, tanim: arka.tanim, ozellik: tasarim.arka.ozellik || {}, yay: !!tasarim.arka.yay });
  await sahne.yukle(tasarim, arka.adres);                   // açılamazsa eldeki tasarım bozulmaz
  t = tasarim; t.parallaxAcik ??= true; t.net ??= true; arkaKimlik = arka.kimlik;
  secili = -1;
  if (sahne.video) await new Promise(r => { sahne.kaynak.requestVideoFrameCallback(r); setTimeout(r, 1500); });      // ilk kare gösterilmeden okunursa siyah gelir
  try { t.arkaRenk = arka.tur === "web" ? null : resimPaleti(sahne.kaynak); } catch { t.arkaRenk = null; }
  sahne.yerlestir(); surukle = null; gecmisSifirla();
  cevirmeDurdur(); if (cevir) cevirmeBaslat(arka);
  document.body.classList.add("dolu"); ekranBilgi(); sec(-1);
}

$("yeni").onclick = () => dene(async () => {
  if (vazgecildi()) return;
  await py("yeni"); cevirmeDurdur(); sahne.kaynak?.pause?.();
  t = bosTasarim(t.ekranlar); secili = -1; arkaKimlik = null;
  document.body.classList.remove("dolu"); $("sahne").replaceChildren(); $("cerceveler").replaceChildren();
  $("ad").value = VARSAYILAN_AD; kirlet(false); mesaj(""); ekranBilgi(); panel(); gecmisSifirla();
});

$("dosya").onclick = () => dene(async () => {
  const a = sonuc(await py("dosya_sec"));
  if (a) { await arkaKoy(a, { ...t, arka: bosArka(a.tur), on: null }); kirlet(); }      // eklenmiş saat vb. yerinde kalır
});

// Önizleme: Python videodan kare okuyamaz, kareyi sayfa çeker.
function kareAl(k) {
  const en = k.videoWidth || k.naturalWidth, boy = k.videoHeight || k.naturalHeight, o = Math.min(1, 512 / Math.max(en, boy)), c = yeniEl("canvas");
  c.width = Math.round(en * o); c.height = Math.round(boy * o); c.getContext("2d").drawImage(k, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", .88);
}
async function dosyadanKare({ adres, video }) {
  const k = yeniEl(video ? "video" : "img"), bekle = olay => new Promise((tamam, olmadi) => { k.addEventListener(olay, tamam, { once: true }); k.onerror = olmadi; setTimeout(olmadi, 8000); });
  k.crossOrigin = "anonymous"; k.muted = true;
  try {
    let hazir = bekle(video ? "loadeddata" : "load"); k.src = adres; await hazir;
    if (video) { hazir = bekle("seeked"); k.currentTime = Math.min(1, k.duration / 2 || 0); await hazir; }       // ilk kare çoğu videoda siyahtır
    return kareAl(k);
  } finally { k.removeAttribute("src"); k.load?.(); }
}
// Önizlemesiz kaydedilmiş olanlar: pencere açıkken sırayla çekilir ve projeye yazılır (bir kez olur).
async function eksikOnizleme(liste) {
  for (const [d, yer] of liste) {
    if (!$("pencere").open) return;
    try {
      const img = yeniEl("img", "resim"); img.alt = ""; img.src = await dosyadanKare(d.kare);
      yer.replaceWith(img); await py("onizleme", d.kimlik, img.src);
    } catch { /* dosya açılamıyor: kutu resimsiz kalır */ }
  }
}

$("kutuphane").onclick = () => dene(async () => {
  const liste = await py("kutuphane"), bizim = yeniEl("div", "kutular"), inen = yeniEl("div", "kutular"), eksik = [];
  for (const d of liste) {
    const b = yeniEl("button", "kutu"), img = yeniEl(d.onizleme ? "img" : "div", "resim");
    b.title = d.ad;
    if (d.onizleme) { img.loading = "lazy"; img.alt = ""; img.src = d.onizleme; }
    b.append(img, yeniEl("b", "", d.ad), yeniEl("span", "", TUR[d.tur] || (d.ekran ? d.ekran + " ekranlı" : "Tasarım dosyası bozuk")));
    if (d.kare) eksik.push([d, img]);
    b.onclick = () => {
      if (vazgecildi()) return;
      $("pencere").close();
      dene(async () => {
        mesaj("Açılıyor…");
        const r = sonuc(await py("ac", d.kimlik)), arka = r.arka;
        await arkaKoy(arka, r.tasarim ? ekranKoy(r.tasarim, t.ekranlar) : { ...bosTasarim(t.ekranlar), parallaxAcik: arka.tur !== "web", arka: bosArka(arka.tur) });
        $("ad").value = r.tasarim?.ad || d.ad; kirlet(!r.tasarim || r.eksik); mesaj(r.eksik ? "Bir resim dosyası bulunamadı, tasarımdan çıkarıldı." : "", r.eksik);
      });
    };
    if (d.tur !== "bizim") { inen.append(b); continue; }
    const yer = yeniEl("div", "kutu-yer"), sil = yeniEl("button", "kutu-sil", "✕");
    sil.title = "Sil"; sil.setAttribute("aria-label", d.ad + ": sil");
    sil.onclick = async () => {
      if (!await parent.onayla(`"${d.ad}" silinsin mi?\n\nGeri Dönüşüm Kutusu'na taşınır.`, "Sil", true)) return;
      sil.disabled = true;                                   // silinirken ikinci kez basılmasın
      try { sonuc(await py("sil", d.kimlik)); } catch (e) { sil.disabled = false; return parent.bilgi(e.message || String(e)); }
      yer.remove(); if (!bizim.children.length) goster(bizim);
    };
    yer.append(b, sil); bizim.append(yer);
  }
  const govde = yeniEl("div"), sekmeler = yeniEl("div", "dugmeler sekmeler");
  const goster = k => { [...sekmeler.children].forEach((s, i) => s.setAttribute("aria-pressed", k === [bizim, inen][i]));
    govde.replaceChildren(sekmeler, k.children.length ? k : yeniEl("p", "soluk", k === bizim ? "Burada kaydettiğin duvar kağıtları bu sekmede durur." : "Wallpaper Engine'de indirilmiş duvar kağıdı bulunamadı.")); };
  sekmeler.append(dugme("RGB Studio ile yaptıklarım", "", () => goster(bizim)), dugme("İndirdiklerim", "", () => goster(inen)));
  goster(bizim.children.length ? bizim : inen);
  pencereAc("Kütüphaneden aç", govde); eksikOnizleme(eksik);
});

$("hizala").onchange = () => { t.hizala = $("hizala").checked; if (t.arka) { kirlet(); yenile(); } };
// Windows'ta ekran düzeni değiştiyse editör ona uyar; değişmediyse false döner.
async function ekranOku() {
  const yeni = await py("ekranlar");
  if (!yeni.length || surukle || JSON.stringify(yeni) === JSON.stringify(t.ekranlar)) return false;
  t = ekranKoy(t, yeni); ekranBilgi();
  if (t.arka) { kirlet(); sahne.t = t; sahne.kur(); sec(secili); }
  mesaj("Ekran düzeni değişti, önizleme yenilendi." + (t.arka ? " Masaüstünde de değişmesi için yeniden uygula." : ""));
  return true;
}
$("ekran-oku").onclick = () => dene(async () => { if (!await ekranOku()) mesaj("Ekran düzeni Windows'takiyle aynı."); });
setInterval(() => !gizli && !kaydediyor && ekranOku().catch(() => {}), 2000);
$("ad").oninput = () => t.arka && kirlet();

const kaydet = uygula => dene(async () => {
  if (kaydediyor) return;
  kaydediyor = true; panel();
  try {
    const c = cevirme;
    if (c) {
      if (!$("cevirme").hidden) mesaj("Video hazır olunca kaydedilecek. Bu arada düzenlemeye devam edebilirsin.");
      const kimlik = await c.soz;
      if (!kimlik || cevirme !== c) return;                  // bu arada başka bir arka plan açıldı
      arkaKimlik = kimlik;
    }
    mesaj("Kaydediliyor…");
    let kare = ""; try { if (!sahne.web) kare = kareAl(sahne.kaynak); } catch { /* önizleme olmadan da kaydedilir */ }
    const r = sonuc(await py("kaydet", { ...t, ad: $("ad").value.trim() || VARSAYILAN_AD }, arkaKimlik, uygula, kare));
    kirli = false; mesaj(r.mesaj || "Kaydedildi.");
    if (r.uyari) pencereAc("Son bir adım", yeniEl("p", "", r.uyari), true);
  } finally { kaydediyor = false; panel(); }
});
$("kaydet").onclick = () => kaydet(false);
$("uygula").onclick = () => kaydet(true);

// önizlemede örnek şarkı ve ses
sahne.sarkiYaz({ ad: "Şarkı adı", sanatci: "Sanatçı", konum: 74, sure: 215, sureAn: performance.now(), kapak: "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 10 10"><path fill="#8b5cf6" d="M0 0h10v10H0z"/><circle cx="5" cy="5" r="2.4" fill="#fff"/></svg>') });
setInterval(() => t.arka && !gizli && sahne.olay("Audio", ornekSes(performance.now())), 60);

panel();
dene(async () => { t = bosTasarim(await py("ekranlar")); ekranBilgi(); $("oto-duzen").checked = await py("oto_duzen"); });
$("oto-duzen").onchange = () => dene(async () => { await py("oto_duzen", $("oto-duzen").checked); });

// ---- kabuğun çağırdıkları (sayfalar/duvar.js) ----
// Başka sayfaya geçince tasarım açık kalır, önizleme durur; video çevirme arkada sürer.
window.sayfaGorunur = acik => {
  gizli = !acik;
  if (!acik) sahne.kaynak?.pause?.(); else if (!cevirme || $("cevirme").hidden) sahne.kaynak?.play?.();
  sahne.hava.dur(gizli); goster();
};
window.temaAl = g => {
  temaYaz(g.tema); surguYaz("dikey", g.kendi_dikey);
  dene(async () => { const f = await py("fontlar"); fontlar = f.adlar; fontlariYukle(f.dosyalar, "../"); });
};

window.kaydedilmemis = () => kirli;
