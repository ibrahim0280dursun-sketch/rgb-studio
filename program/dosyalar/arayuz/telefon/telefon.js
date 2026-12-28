// RGB Studio telefon kumandası: tek sayfa, yalnızca uzaktan kumanda (Kopru'nun beyaz listedeki yöntemleri)
"use strict";
const $ = (id) => document.getElementById(id);
const el = (etiket, ozellik = {}, ...cocuk) => {
  const e = Object.assign(document.createElement(etiket), ozellik);
  e.append(...cocuk);
  return e;
};
const FAN_MOD = "Sıcaklığa göre", FAN_SABIT = "Sabit";
const KABUK = window.Kabuk;          // uygulamanın içindeysek (android/…/MainActivity.java; iPhone: ios/Uygulama.swift, orada Kabuk.ios da var)
const KABUK_SURUM = 24;              // sunulan APK'nın sürümü: android/AndroidManifest.xml versionCode ile aynı

let anahtar = (KABUK && KABUK.oku("anahtar")) || localStorage.getItem("anahtar");
// uygulamada anahtar uygulamanın kendisinde de durur: bilgisayarın IP'si değişince yeniden eşleşmek gerekmez
function anahtarYaz(a) {
  anahtar = a;
  if (a) localStorage.setItem("anahtar", a); else localStorage.removeItem("anahtar");
  if (KABUK) KABUK.yaz("anahtar", a || "");
}
if (KABUK && anahtar && !KABUK.oku("anahtar")) KABUK.yaz("anahtar", anahtar);      // yalnızca sayfada kalmış eski eşleşme: bildirim düğmeleri ve tünel de kullansın
let bekleyen = 0, sonEylem = 0;      // kullanıcının yolladığı istekler: bunlardan eski yoklama yanıtı çizilmez
const EKRAN = () => document.documentElement;      // sayfa geçişinde değişen öğe (hareket.js: sayfaGecis)
let hataBitis = 0;                   // dokunuş hatası şeritte bu ana kadar okunabilir kalır (yoklama silmesin)
let surukleme = false;               // kaydırıcı sürüklenirken yoklama durur
const UZAK = location.protocol === "https:";      // ev dışından, tünel üzerinden (studio/uzak.py)
let geldi = false;                   // sayfa yeniden öne geldi: ekrandaki durum eski olabilir, ilk yanıtsız yoklama yeter
let kopuk = 0, kapanis = null;       // kopuk: art arda yanıtsız yoklama; kapanis: {is, an}: istenen kapatma ve olacağı an
let isik = {}, fan = null, fanGorunur = false, gucAcik = false;
const imza = {};                     // bölüm -> son çizilen verinin JSON'u: aynıysa yeniden çizilmez

function serit(yazi, kopuk) {
  $("serit-yazi").textContent = yazi;
  $("bilgisayari-ac").hidden = !(kopuk && KABUK);
  if ($("serit").hidden) gir($("serit"), "bildirim");
  $("serit").hidden = false;
}
// uygulamanın açılış ekranına döner; bilgisayar istenerek kapatıldıysa orada hemen "kapandı" yazar
function basaDon() {
  KABUK.yaz("kapanis", kapanis && Date.now() > kapanis.an - 1000 ? JSON.stringify(kapanis) : "");
  KABUK.basaDon();
}
$("bilgisayari-ac").onclick = basaDon;
// açılış ekranı bu kez kendiliğinden bağlanmaz, bilgisayarları listeler (2.5)
const PC_DEGISIR = KABUK && !KABUK.ios && KABUK.surum() >= 8;
function pcDegistir() { KABUK.yaz("sec", "1"); KABUK.basaDon(); }
for (const b of document.querySelectorAll("[data-pc-degistir]")) {
  b.hidden = !PC_DEGISIR;
  if (b.hidden) continue;
  b.append(el("small", { textContent: "Şimdiki: " + JSON.parse(KABUK.oku("pc") || "{}").ad }));
  b.onclick = pcDegistir;
}

const sonYanit = {};                 // yoklama -> [imza, yanıt metni]: değişmediyse bilgisayar boş yanıt (204) yollar
const ULASILMIYOR = "Bilgisayara ulaşılamıyor";
async function py(ad, ...args) {
  let yanit;
  try {
    // yoklama kısa sürer: kapanan bilgisayar hiç yanıt vermez, uzun beklemek kapandığını geç gösteriyordu
    const sure = !["tel_yokla", "girdi"].includes(ad) || UZAK ? 8000 : kapanis ? 1500 : 3000;
    yanit = await fetch("/api/" + ad, { method: "POST", headers: { "X-Anahtar": anahtar || "", ...(sonYanit[ad] && { "X-Imza": sonYanit[ad][0] }) }, body: JSON.stringify(args), signal: AbortSignal.timeout?.(sure) });
    if (yanit.status >= 502) throw new Error();          // tünel ayakta, bilgisayar değil
  } catch (e) {
    serit(kapanis && Date.now() > kapanis.an - 1000 ? PC[kapanis.is][3] : ULASILMIYOR, true);
    throw new Error(ULASILMIYOR);
  }
  if (Date.now() >= hataBitis && !kapanis) $("serit").hidden = true;
  if (yanit.status === 401) {
    anahtarYaz(null);
    kodEkrani();
    throw new Error("Eşleşme geçersiz");
  }
  if (yanit.status === 204) return JSON.parse(sonYanit[ad][1]);      // her seferinde taze nesne: sayfa eldekini değiştirebiliyor
  if (yanit.ok && ["tel_yokla", "fan", "ses_durum", "calan"].includes(ad)) {
    const metin = await yanit.text(), veri = JSON.parse(metin);
    sonYanit[ad] = [yanit.headers.get("X-Imza"), metin];
    return veri;
  }
  const veri = await yanit.json().catch(() => ({}));
  if (!yanit.ok) throw new Error(veri.hata || "İşlem başarısız");
  return veri;
}

// kullanıcının dokunuşu: sürerken gelen yoklama eski durumu geri yazmasın
// hata olursa şeritte gösterilir, null döner ve ekran sunucudaki duruma göre baştan çizilir
async function eylem(ad, ...args) {
  bekleyen++;
  let hata = false;
  try { return await py(ad, ...args); }
  catch (e) {
    hata = true;
    if (anahtar) { hataBitis = Date.now() + 4000; serit(e.message, e.message === ULASILMIYOR); }
    return null;
  } finally {
    bekleyen--;
    sonEylem = performance.now();
    if (hata) { for (const k in imza) delete imza[k]; yokla(); }
  }
}

// ---- eşleşme: 6 haneli kod (ev dışında yalnızca QR'daki uzun kod); her hane halkanın (halka.js) altıda birini yakar ----
let kod = "", kodHalka = null;
function kodEkrani() {
  if (kodHalka && !$("kod-ekran").hidden) return;      // zaten açık: yazılan haneler silinmesin
  $("ana").hidden = $("alt-menu").hidden = true;
  $("kod-ekran").hidden = false;
  $("kod-giris").hidden = UZAK;
  if (!kodHalka) {
    kodHalka = halkaKur($("kod-ekran"), $("kod-yer"));
    const dugme = (yazi, tikla, sinif = "") => el("button", { className: "dugme tus " + sinif, onclick: tikla }, yazi);
    $("kod-tuslar").append(...[..."123456789"].map((r) => dugme(r, () => kodBas(r))), ...(PC_DEGISIR ? [dugme("Geri", pcDegistir, "yazi")] : []),
      dugme("0", () => kodBas("0"), "sifir"), dugme("Sil", kodSil, "yazi"));
  }
  if (UZAK) kodYaz("", "kod", "QR kodu okut", "Bilgisayarda: Telefon > Telefondan kontrol > Ev dışından telefon ekle. Çıkan QR kodu telefonun kamerasıyla okut.");
  else kodYaz("", "kod", "Kodu gir", "Bilgisayarda: Telefon > Telefondan kontrol > Telefon ekle");
  desteYon();
}
function kodYaz(yeni, durum = "kod", baslik, yazi) {
  kod = yeni;
  if (baslik) { $("kod-baslik").textContent = baslik; $("kod-yazi").textContent = yazi; }
  $("haneler").className = durum;
  $("haneler").setAttribute("aria-label", `6 haneden ${kod.length} tanesi girildi`);
  $("haneler").replaceChildren(...Array.from({ length: 6 }, (_, i) => el("span", { className: i < kod.length ? "dolu" : i === kod.length ? "sira" : "" }, kod[i] || "")));
  kodHalka.yaz(durum, kod.length);
}
function kodBas(r) {
  if (kod.length === 6) return;        // yanıt bekleniyor
  kodYaz(kod + r);
  if (kod.length === 6) esles();
}
function kodSil() { if (kod.length < 6) kodYaz(kod.slice(0, -1)); }
document.addEventListener("keydown", (o) => {
  if ($("kod-ekran").hidden || $("kod-giris").hidden || o.ctrlKey || o.metaKey || o.altKey) return;
  if (/^\d$/.test(o.key)) kodBas(o.key); else if (o.key === "Backspace") kodSil();
});
async function esles() {
  try {
    const yanit = await fetch("/esles", { method: "POST", body: JSON.stringify({ kod, ad: "Telefon" }) });      // ad bilgisayardaki Telefon sayfasından değişir
    const veri = await yanit.json();
    if (!yanit.ok) return kodYaz("", "yanlis", UZAK ? "QR kodu yeniden okut" : "Kodu gir", (veri.hata || "Eşleşilemedi") + (UZAK ? ". Bilgisayarda yeni bir QR kod aç." : ". Bilgisayardaki kodu yaz."));
    anahtarYaz(veri.anahtar);
  } catch (e) {
    return kodYaz("", "yanlis", UZAK ? "QR kodu yeniden okut" : "Kodu gir", ULASILMIYOR + (UZAK ? "." : ". Kodu yeniden yaz."));
  }
  kodYaz(kod, "bagli", "Bağlandı", "Kumanda açılıyor.");
  $("kod-giris").hidden = true;
  setTimeout(baslat, 1800);            // halkanın renklenmesi görünsün
}
// ev dışında okutulan QR (tarayıcıda açılır): kod uygulamaya verilir; tünelin adresi her açılışta değiştiği için kalıcı bağlantı uygulamada olur
function davetEkrani(gizli) {
  const esle = () => { $("davet").hidden = true; kodYaz("", "ara", "Bağlanıyor", ""); kod = gizli; esles(); };
  kodEkrani();
  if (!android) return esle();
  kodYaz("", "bulundu", "Bilgisayarın bulundu", "Uygulama açılmazsa önce son sürümünü indir.");
  $("davet").hidden = false;
  $("davet-ac").href = `intent://${location.host}/${gizli}#Intent;scheme=rgbstudio;package=com.rgbstudio.kumanda;end`;
  $("davet-tarayici").onclick = esle;
}

// ---- çizim ----
function degistiyse(bolum, veri, ciz) {
  const j = JSON.stringify(veri);
  if (imza[bolum] === j) return;
  imza[bolum] = j;
  ciz();
}

function tus(yazi, secili, tikla, alt) {
  const b = el("button", { className: "dugme tus" + (secili ? " secili" : "") }, yazi);
  if (alt) b.append(el("small", { textContent: alt }));
  b.onclick = tikla;
  return b;
}

// basılı tutulan düğme işini yineler; yap() false dönünce durur. Bırakınca gelen tıklama ayrıca saymasın: tutuldu()
let tutmaSon = -1e9;
const tutuldu = () => performance.now() - tutmaSon < 100;
function tekrarla(b, yap) {
  b.addEventListener("pointerdown", (o) => {
    if (!o.isPrimary) return;
    let basili = true, basladi = false;
    const sayac = setTimeout(async () => {
      basladi = true;
      while (basili && !document.hidden) {
        const an = performance.now();
        if (await yap() === false) return;
        await new Promise((bitti) => setTimeout(bitti, 120 - (performance.now() - an)));
      }
    }, 450);
    const birak = (e) => {                // pencerede dinlenir: düğme o arada yeniden çizilmiş olabilir
      if (e.pointerId !== o.pointerId) return;
      basili = false; clearTimeout(sayac);
      if (basladi) tutmaSon = performance.now();
      removeEventListener("pointerup", birak, true); removeEventListener("pointercancel", birak, true);
    };
    addEventListener("pointerup", birak, true); addEventListener("pointercancel", birak, true);
  });
  b.oncontextmenu = (o) => o.preventDefault();         // uzun basınca telefonun menüsü açılmasın
}

// ---- pencere: onay ve renk seçici (Android uygulamasındaki tarayıcı, sistemin renk seçicisini açmaz) ----
function pencere(yazi, evet, ...govde) {
  $("pencere-yazi").textContent = yazi; $("pencere-evet").textContent = evet;
  $("pencere-govde").replaceChildren(...govde);
  const d = $("pencere");
  d.returnValue = "";
  $("pencere-evet").onclick = () => pencereGitsin(d, "evet");
  $("pencere-hayir").onclick = () => pencereGitsin(d, "");
  d.showModal();
  gir(d, "pencere");
  return new Promise((bitti) => { d.onclose = () => bitti(d.returnValue === "evet"); });
}

function hsvHex(h, s, v) {
  return "#" + [5, 3, 1].map((n) => { const k = (n + h / 60) % 6; return Math.round((v - v * s * Math.max(0, Math.min(k, 4 - k, 1))) * 255).toString(16).padStart(2, "0"); }).join("");
}
function hexHsv(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255), v = Math.max(r, g, b), c = v - Math.min(r, g, b);
  const h = !c ? 0 : v === r ? ((g - b) / c + 6) % 6 : v === g ? (b - r) / c + 2 : (r - g) / c + 4;
  return [h * 60, v ? c / v : 0, v];
}
async function renkSec(hex) {
  const [h, s, v] = hexHsv(hex), onizle = el("div", { className: "onizle" });
  const cubuk = (ad, max, deger) => { const g = el("input", { type: "range", min: 0, max, step: "any", value: deger }); return [el("label", {}, ad, g), g]; };
  const [l1, ton] = cubuk("Renk", 359, h), [l2, doy] = cubuk("Doygunluk", 100, s * 100), [l3, par] = cubuk("Parlaklık", 100, v * 100), [l4, gor] = cubuk("Görünürlük", 100, parseInt(hex.slice(7) || "ff", 16) / 2.55);
  ton.className = "rs-ton";
  const renk = () => hsvHex(+ton.value, doy.value / 100, par.value / 100) + (gor.value < 100 ? Math.round(gor.value * 2.55).toString(16).padStart(2, "0") : "");
  const kod = el("input", { type: "text", spellcheck: false, autocapitalize: "off", autocomplete: "off" });
  const ciz = () => { onizle.style.background = renk(); dolu(doy); dolu(par); dolu(gor); if (document.activeElement !== kod) kod.value = renk(); };
  kod.oninput = () => {
    const c = hexOku(kod.value);
    if (!c) return;
    const [h, s, v] = hexHsv(c);
    if (s) ton.value = h;                // gri renkte ton yerinde kalır
    doy.value = s * 100; par.value = v * 100; gor.value = parseInt(c.slice(7) || "ff", 16) / 2.55;
    ciz();
  };
  kod.onblur = ciz;                      // yarım kalan kod seçili renge döner
  for (const g of [ton, doy, par, gor]) g.oninput = ciz;
  ciz();
  return (await pencere("Renk seç", "Tamam", el("div", { className: "onizle-zemin" }, onizle), l1, l2, l3, l4, el("label", {}, "Hex kodu", kod))) ? renk() : null;
}

// başlığa dokununca kapanan bölümler: kullanıcının seçimi hatırlanır; seçmediyse yalnızca bunlar açık gelir (uzun listeler kapalı)
const ACIK_GELEN = ["Cihazlar", "Efektler", "Favoriler", "Renkler", "Şemalar"];
const bolumler = JSON.parse(localStorage.getItem("bolumler")) || Object.fromEntries(JSON.parse(localStorage.getItem("kapali") || "[]").map((ad) => [ad, false]));      // "kapali": 14.8'e kadarki kayıt
function katlanir(d) {
  d.open = bolumler[d.dataset.ad] ?? ACIK_GELEN.includes(d.dataset.ad);
  d.querySelector("summary").addEventListener("click", () => {      // tıklama anında d.open henüz eski durum
    bolumler[d.dataset.ad] = !d.open;
    localStorage.setItem("bolumler", JSON.stringify(bolumler));
  });
  return d;
}
function bolum(ad, ...dugmeler) {
  const d = el("details", {}, el("summary", { textContent: ad }), el("div", { className: "satir" }, ...dugmeler));
  d.dataset.ad = ad;
  return katlanir(d);
}
document.querySelectorAll("details").forEach(katlanir);

// ---- ışık hedefleri (tuş ızgarası da kullanır); hedef biçimi: Kopru._isik_hedef; isik.hal: {bölge: [mod, parlaklık, kendi modunda kapatılmış mı]} ----
// hedefteki bölgeler; hedef artık yoksa null
function isikYerler(hedef = []) {
  const hal = isik.hal || {}, hepsi = Object.keys(hal), sema = hedef.find((h) => h.startsWith("s:"));
  if (!hepsi.length || !hedef.length) return hepsi;
  if (sema) return isik.semalar.some((s) => "s:" + s.ad === sema) ? hepsi : null;
  const l = hepsi.filter(hedef[0] === "sec" ? (z) => isik.secili.includes(z)
    : (z) => hedef.includes("z:" + z) || isik.gruplar.some((g) => hedef.includes("g:" + g.id) && g.uyeler.includes(z)));
  return l.length ? l : hedef[0] === "sec" ? hepsi : null;
}
const isikHepsi = (hedef = []) => isikYerler(hedef)?.length === Object.keys(isik.hal || {}).length && !hedef.some((h) => /^[zg]:/.test(h));
// parlaklığı sayılan bölgeler: bütün cihazlarda kapatılmış olan sayılmaz
const isikYananlar = (hedef) => (isikYerler(hedef) || []).filter((z) => !isikHepsi(hedef) || !isik.hal[z][2]);
const isikParlaklik = (hedef) => { const l = isikYananlar(hedef).map((z) => isik.hal[z][1]); return l.length ? Math.max(...l) : isik.parlaklik ?? 0; };
function isikParlaklikYaz(hedef, v) {
  for (const z of isikYananlar(hedef)) isik.hal[z] = [isik.hal[z][0], v, false];
  if (isikHepsi(hedef)) isik.parlaklik = v;
}
// hedefin tamamı i. değerde (0 mod, 1 parlaklık) d mi: tuş yansın mı
function isikOyle(hedef = [], i, d) {
  const l = i ? isikYananlar(hedef) : isikYerler(hedef) || [], sema = hedef.find((h) => h.startsWith("s:"));
  return gucAcik && (!sema || sema === "s:" + isik.yuklu_sema) && (l.length ? l.every((z) => isik.hal[z][i] === d) : d === (i ? isik.parlaklik : isik.mod));
}
const isikHedefAd = (hedef) => hedef.map((h) => h === "sec" ? "seçili" : h.startsWith("s:") ? h.slice(2) : (h.startsWith("g:") ? isik.gruplar : isik.bolgeler)?.find((x) => x.id === h.slice(2))?.ad || "?").join(", ");

function ciz() {
  if (!isik.bolumler) return;
  const guc = gucAcik;
  $("guc-dugme").className = "dugme tus" + (guc ? " secili" : "");
  $("guc-dugme").textContent = guc ? "Işıklar açık" : "Işıklar kapalı";
  if (!surukleme) {
    $("parlaklik").value = isikParlaklik(["sec"]);
    $("hiz").value = isik.hiz;
    dolu($("parlaklik")); dolu($("hiz"));
  }
  degistiyse("cihazlar", [isik.bolgeler, isik.gruplar, isik.secili], () => {
    const hepsi = isik.bolgeler.map((b) => b.id), secili = new Set(isik.secili);
    const sec = async (idler) => { isik = (await eylem("sec", idler)) || isik; ciz(); };
    const tumu = hepsi.length > 0 && hepsi.every((id) => secili.has(id));
    $("tumu").className = "dugme tus" + (tumu ? " secili" : "");
    $("tumu").onclick = () => sec(tumu ? [] : hepsi);
    const dugmesi = (ad, idler, alt) => {
      const acik = idler.every((id) => secili.has(id));
      return tus(ad, acik, () => sec(acik ? isik.secili.filter((x) => !idler.includes(x)) : [...new Set([...isik.secili, ...idler])]), alt);
    };
    // gruptaki cihazlar tek düğme; gizlenen cihaz sayılmaz
    const gruplar = (isik.gruplar || []).map((g) => ({ ...g, uyeler: g.uyeler.filter((id) => hepsi.includes(id)) })).filter((g) => g.uyeler.length);
    const gruplu = new Set(gruplar.flatMap((g) => g.uyeler));
    $("cihazlar").replaceChildren(...gruplar.map((g) => dugmesi(g.ad, g.uyeler, g.adlar.join(", "))),
      ...isik.bolgeler.filter((b) => !gruplu.has(b.id)).map((b) => dugmesi(b.ad, [b.id])));
  });
  const modlar = new Set((isikYerler(["sec"]) || []).map((z) => isik.hal[z][0])), simdiki = !modlar.size ? isik.mod : modlar.size === 1 ? [...modlar][0] : null, aranan = $("efekt-ara").value.trim().toLocaleLowerCase("tr");
  degistiyse("modlar", [simdiki, isik.bolumler, aranan], () => {
    const kap = $("modlar"), hepsi = isik.bolumler.flatMap((b) => b.modlar);
    const dugmeler = (l) => l.map((m) => tus(m.ad, m.k === simdiki, async () => { isik = (await eylem("mod_uygula", m.k, ["sec"])) || isik; ciz(); }));
    $("simdiki").textContent = hepsi.find((m) => m.k === simdiki)?.ad || (modlar.size > 1 ? "Cihazlarda farklı" : "");
    if (aranan) {
      const bulunan = hepsi.filter((m) => m.ad.toLocaleLowerCase("tr").includes(aranan));
      return kap.replaceChildren(bulunan.length ? el("div", { className: "satir" }, ...dugmeler(bulunan)) : el("p", { className: "ipucu", textContent: "Bu adda efekt yok." }));
    }
    kap.replaceChildren(...[{ ad: "Favoriler", modlar: hepsi.filter((m) => m.fav) }, ...isik.bolumler].filter((b) => b.modlar.length).map((b) => bolum(b.ad, ...dugmeler(b.modlar))));
  });
  degistiyse("palet", isik.palet, () => {
    $("palet").replaceChildren(...isik.palet.map((r, i) => {
      const g = el("button", { className: "renk-kutu" + (r.on ? "" : " kapali"), ariaLabel: `${i + 1}. renk` });
      g.style.background = r.rgb;
      g.onclick = async () => {
        const yeni = isikRengi(await renkSec(r.rgb));
        if (!yeni) return;
        isik.palet = isik.palet.map((x, j) => (j === i ? { ...x, rgb: yeni } : x));
        isik.palet = (await eylem("palet", isik.palet)) || isik.palet;
        ciz();
      };
      return g;
    }));
  });
  degistiyse("semalar", isik.semalar, () => {
    const sirali = [...isik.semalar.filter((s) => s.fav), ...isik.semalar.filter((s) => !s.fav)];
    $("semalar").replaceChildren(...sirali.map((s) => tus(s.ad, false, () => eylem("sema_yukle", s.ad).then(yokla))));
    $("semalar").parentElement.hidden = !sirali.length;
  });
}

const fanKontrol = () => fan && !fan.hata ? (fan.fanlar || []).filter((f) => f.kontrol) : [];
async function fanHepsine(veri) { await Promise.all(fanKontrol().map((f) => eylem("fan_ayar", f.ad, veri))); fan = await py("fan"); fanCiz(); }
function fanCiz() {
  const kontrol = fanKontrol();
  fanGorunur = kontrol.length > 0 && (fan.hazirlar || []).length > 0;
  const isi = fan && !fan.hata ? (fan.kaynaklar || []).filter((k) => ["CPU", "Ekran kartı"].includes(k.ad) && k.derece != null) : [];
  $("isi").textContent = isi.map((k) => `${k.ad === "CPU" ? "İşlemci" : k.ad} ${Math.round(k.derece)}°`).join(" · ");
  $("isi").classList.toggle("sicak", !!fan?.sicak);
  $("fan-bolum").hidden = !fanGorunur && !isi.length;
  $("fan-on").hidden = $("tek-kart").hidden = !fanGorunur; $("fan-yok").hidden = fanGorunur;
  if (!fanGorunur) return;
  degistiyse("fan", [kontrol.map((f) => [f.ad, f.baslik, f.cfg]), fan.hazirlar], () => {
    const hepsiSabit = kontrol.every((f) => f.cfg && f.cfg.mode === FAN_SABIT);
    $("fanlar").replaceChildren(...fan.hazirlar.map((p) => {
      const secili = kontrol.every((f) => f.cfg && f.cfg.mode === FAN_MOD && f.cfg.preset === p);
      return tus(p, secili, () => fanHepsine({ mode: FAN_MOD, preset: p }));
    }), tus("Sabit değer", hepsiSabit, () => fanHepsine({ mode: FAN_SABIT })));
    $("fan-sabit").replaceChildren(...(hepsiSabit ? [yuzde(kontrol[0].cfg.pct ?? 60, (pct) => fanHepsine({ mode: FAN_SABIT, pct }))] : []));
    // her fan ayrı: BIOS, ön ayarlar, bilgisayarda çizildiyse özel eğri
    $("tek-fanlar").replaceChildren(...kontrol.map((f) => {
      const c = f.cfg || {}, ayar = async (veri) => { fan = (await eylem("fan_ayar", f.ad, veri)) || fan; fanCiz(); };
      const b = bolum(f.baslik, tus("BIOS", c.mode === "BIOS", () => ayar({ mode: "BIOS" })),
        ...fan.hazirlar.map((p) => tus(p, c.mode === FAN_MOD && c.preset === p, () => ayar({ mode: FAN_MOD, preset: p }))),
        ...(c.points ? [tus("Özel eğri", c.mode === "Özel eğri", () => ayar({ mode: "Özel eğri" }))] : []),
        tus("Sabit değer", c.mode === FAN_SABIT, () => ayar({ mode: FAN_SABIT })));
      if (c.mode === FAN_SABIT) b.append(yuzde(c.pct ?? 60, (pct) => ayar({ mode: FAN_SABIT, pct })));
      return b;
    }));
  });
}

// çubuğun dolu kısmı (stil.css --dolu / --oran)
function dolu(g) {
  const oran = (g.value - g.min) / (g.max - g.min);
  g.style.setProperty("--dolu", oran * 100 + "%"); g.style.setProperty("--oran", oran);
}

// sabit fan hızı: bırakınca bir kez gider
function yuzde(deger, bitti) {
  const g = el("input", { type: "range", min: 0, max: 100, value: deger, ariaLabel: "Sabit fan hızı" }), yazi = el("b", { textContent: "%" + deger });
  g.oninput = () => { surukleme = true; dolu(g); yazi.textContent = "%" + g.value; };
  g.onchange = () => { surukleme = false; bitti(+g.value); };
  for (const o of ["pointerup", "pointercancel", "touchend"]) g.addEventListener(o, () => { surukleme = false; });
  dolu(g);
  const l = el("label", { className: "yuzde" }, el("span", {}, "Fan hızı ", yazi), g);
  return l;
}

// ---- kaydırıcılar: sürerken önceki yanıt gelince ve en çok 40 ms'de bir, bırakınca son değer ----
// yanıt beklenir: yavaş ağda istekler birikmez, eski değer yenisinin üstüne yazılmaz
function kaydirici(g, gonder) {
  let son = -1e9, bekle = null, yolda = false, sira = null;      // sira: yanıt beklerken istenen sonraki gönderim ("ara" / "son")
  const yolla = async (bitti) => {
    son = performance.now(); yolda = true;
    await gonder(+g.value, bitti);
    yolda = false;
    const s = sira;
    sira = null;
    if (s === "son") yolla(true); else if (s) ara();
  };
  const ara = () => {
    if (yolda) sira ??= "ara";
    else bekle ??= setTimeout(() => { bekle = null; yolla(false); }, 40 - (performance.now() - son));
  };
  g.oninput = () => { dolu(g); surukleme = true; ara(); };
  // change değer değişmeden bırakınca / dokunuş iptalinde gelmez: bayrak takılmasın, son değer bir kez gitsin
  const bitir = () => { if (!surukleme) return; clearTimeout(bekle); bekle = null; surukleme = false; if (yolda) sira = "son"; else yolla(true); };
  for (const o of ["change", "pointerup", "pointercancel", "touchend"]) g.addEventListener(o, bitir);
}
for (const ad of ["parlaklik", "hiz"]) kaydirici($(ad), (deger, bitti) => { if (ad === "hiz") isik.hiz = deger; else isikParlaklikYaz(["sec"], deger); return eylem("kaydirici", ad, deger, bitti, ["sec"]); });
$("efekt-ara").oninput = ciz;

// ---- bilgisayarı uyut / kapat (bilgisayarda izin verildiyse) ----
// [soru, düğme, ne olacağı, bağlantı kopunca, süre dolunca]
const SURE = 30;                     // kopru.bilgisayar: shutdown /t 30
const PC = {
  uyut: ["Bilgisayar uyusun mu?", "Uyut", "uyuyacak", "Bilgisayar uyudu", "Bilgisayar uyuyor…"],
  yeniden: ["Bilgisayar yeniden başlasın mı?", "Yeniden başlat", "yeniden başlayacak", "Bilgisayar yeniden başlıyor", "Windows kapanıyor…"],
  kapat: ["Bilgisayar kapansın mı?", "Kapat", "kapanacak", "Bilgisayar kapandı", "Windows kapanıyor…"],
};
const UZAK_UYARI = " Ev dışındasın: bilgisayarı buradan yeniden açamazsın; modeminin uygulamasında uzaktan uyandırma (WOL) varsa oradan açılır.";
// kapatma istendi: şeritte geri sayım; Windows da o sırada "1 dakikadan kısa süre içinde kapatılacak" der
function kapanisCiz() {
  if (!kapanis || kopuk) return;
  const kalan = Math.ceil((kapanis.an - Date.now()) / 1000);
  if (kalan < -60) { kapanis = null; $("serit").hidden = true; $("vazgec").hidden = true; return; }     // olmadı (açık belge kapanmayı durdurmuş olabilir)
  serit(kalan > 0 ? `Bilgisayar ${kalan} sn sonra ${PC[kapanis.is][2]}` : PC[kapanis.is][4], false);
  $("vazgec").hidden = kalan <= 0;
}
setInterval(kapanisCiz, 500);
$("vazgec").onclick = async () => { if (await eylem("bilgisayar", "iptal")) { kapanis = null; $("serit").hidden = true; $("vazgec").hidden = true; } };
const PC_SURE = [[0, "Hemen"], [5, "5 dk"], [10, "10 dk"], [15, "15 dk"], [30, "30 dk"], [45, "45 dk"], [60, "1 saat"], [90, "1,5 saat"], [120, "2 saat"], [180, "3 saat"]];
let zaman = null;                    // kurulu zamanlayıcı {is, dk: kalan} ya da null (kopru.zamanla)
// zamanlayıcısı kuruluysa iptal eder; değilse (sor: pencerede süresi de seçilerek) dk dakika sonra, 0 ise hemen yapar
async function bilgisayar(is, sor = true, dk = 0) {
  if (zaman?.is === is) {
    if (!sor || await pencere(`Zamanlayıcı kurulu: bilgisayar ${zaman.dk} dk sonra ${PC[is][2]}. İptal edilsin mi?`, "İptal et")) await zamanIptal();
    return;
  }
  if (sor) {
    const govde = el("div", { className: "deste-ayarlar" }), cizSure = () => govde.replaceChildren(desteSira(PC_SURE, dk, (d) => { dk = d; cizSure(); }),
      el("p", { className: "ipucu", textContent: dk ? `${PC_SURE.find((x) => x[0] === dk)?.[1] ?? dk + " dk"} sonra ${PC[is][2]}. O zamana kadar aynı düğmeyle iptal edebilirsin.`
        : is === "uyut" ? "Hemen uyur." : `${SURE} saniye sonra ${PC[is][2]}; o sürede vazgeçebilirsin.` }));
    cizSure();
    if (!await pencere(PC[is][0] + (UZAK && is !== "yeniden" ? UZAK_UYARI : ""), PC[is][1], govde)) return;
  }
  if (dk) { const z = await eylem("zamanla", is, dk); if (z) zamanCiz(z); return; }
  if (await eylem("bilgisayar", is)) { kapanis = { is, an: Date.now() + (is === "uyut" ? 0 : SURE * 1000) }; kapanisCiz(); }
}
for (const b of document.querySelectorAll("[data-pc]")) b.onclick = () => bilgisayar(b.dataset.pc);

function zamanCiz(z) {
  zaman = z;
  $("zaman-iptal").hidden = !z;
  $("zaman-yazi").textContent = z ? `${z.dk} dk sonra ${PC[z.is][2]}` : "";
}
async function zamanIptal() { await eylem("zamanla", ""); zamanCiz(null); yokla(); }
$("zaman-iptal").onclick = zamanIptal;

for (const b of document.querySelectorAll("[data-medya]")) b.onclick = () => eylem("medya", b.dataset.medya);

// yan (ses) tuşları: isteğe bağlı, kapalı gelir; tuşu Android uygulaması yakalar (2.4)
const sesTuslu = KABUK && !KABUK.ios && KABUK.surum() >= 7;
let sesTusuGidiyor = false;
window.sesTusu = async (ac) => {
  if (sesTusuGidiyor) return;          // basılı tutulunca istekler birikmesin
  sesTusuGidiyor = true;
  await eylem("medya", ac ? "ses_ac" : "ses_kis");
  sesTusuGidiyor = false;
  sesYokla();
};
function sesTusuCiz() {
  const acik = KABUK.oku("ses_tusu") === "1";
  $("ses-tusu").classList.toggle("secili", acik); $("ses-tusu").setAttribute("aria-pressed", acik);
  $("ses-tusu-durum").textContent = acik ? "Açık" : "Kapalı";
}
$("ses-tusu").hidden = !sesTuslu;
if (sesTuslu) { sesTusuCiz(); $("ses-tusu").onclick = () => { KABUK.yaz("ses_tusu", KABUK.oku("ses_tusu") === "1" ? "" : "1"); sesTusuCiz(); }; }

$("guc-dugme").onclick = async () => { gucAcik = (await eylem("guc", !gucAcik)) ?? gucAcik; ciz(); };

// ---- telefonu bilgisayarın kamerası yap (uygulama 2.8, Kamera.java; ev dışında 2.14) ----
$("kamera-bolum").hidden = !KABUK || !!KABUK.ios || KABUK.surum() < (UZAK ? 17 : 11);
window.kameraDurum = (yon, yazi) => {      // uygulamadan: yayındaki kamera ("" yok) ve bittiyse nedeni
  for (const b of document.querySelectorAll("[data-kamera]")) {
    const secili = !!yon && b.dataset.kamera === yon;
    if (b.dataset.kamera) { b.classList.toggle("secili", secili); b.setAttribute("aria-pressed", secili); } else b.hidden = !yon;
  }
  $("deste-kamera").classList.toggle("secili", !!yon);      // yanarken aynı düğme yayını kapatır (deste.js)
  $("deste-kamera").textContent = yon ? "Kamera ✕" : "Kamera"; $("deste-kamera").setAttribute("aria-label", yon ? "Kamera yayınını kapat" : "Kamera");
  $("kamera-adi").textContent = yon ? "Yayında" : "";
  $("kamera-yazi").textContent = yazi || (yon ? "Uygulama açık kalsın: başka uygulamaya geçince ya da ekran kapanınca yayın durur." : "");
  $("kamera-yazi").hidden = !$("kamera-yazi").textContent;
  if (yazi && desteAcik) { hataBitis = Date.now() + 6000; serit(yazi); }      // kart ızgaranın altında kaldı
};
for (const b of document.querySelectorAll("[data-kamera]")) b.onclick = () => KABUK.kamera(b.dataset.kamera);

// ---- telefonu bilgisayarın ek ekranı yap (uygulama 2.9, EkEkran.java; ev dışında 2.14) ----
$("ek-ekran-bolum").hidden = !KABUK || !!KABUK.ios || KABUK.surum() < (UZAK ? 17 : 12);
let ekEkranAcik = false;                  // ek ekran telefonu yan çevirir: tuş ızgarası altında açılmasın (desteYon)
window.ekEkranBitti = (yazi) => {         // uygulamadan: kapandı ve (kullanıcı kapatmadıysa) nedeni
  $("ek-ekran-yazi").textContent = yazi;
  $("ek-ekran-yazi").hidden = !yazi;
  ekEkranAcik = false;
  desteYon();
  if (yazi && desteAcik) { hataBitis = Date.now() + 6000; serit(yazi); }      // kart ızgaranın altında kaldı
};
$("ek-ekran-ac").onclick = () => { ekEkranBitti(""); ekEkranAcik = true; desteYon(); KABUK.ekEkran(); };

// ---- pano ve dosya (studio/aktarim.py); pano yalnızca düğmeye basınca okunur ----
const DOSYA_OLUR = !KABUK || !!KABUK.ios || KABUK.surum() >= 23;      // daha eski uygulamada dosya seçici yok
const boyYaz = (b) => b < 1e6 ? `${Math.ceil(b / 1e3)} KB` : b < 1e9 ? `${(b / 1e6).toLocaleString("tr", { maximumFractionDigits: 1 })} MB` : `${(b / 1e9).toLocaleString("tr", { maximumFractionDigits: 1 })} GB`;
let dosyaSinir = 0, dosyaGidiyor = false;
function aktarimCiz(a) {             // a: {dosyalar, sinir: [evde, ev dışında]}; izin yoksa null
  $("aktarim-izin").hidden = !!a; $("aktarim-ic").hidden = !a;
  if (!a) return;
  dosyaSinir = a.sinir[+UZAK];
  if (!$("dosya-yazi").textContent) $("dosya-yazi").textContent = DOSYA_OLUR ? `Bilgisayarda İndirilenler > RGB Studio klasörüne gider. En çok ${boyYaz(dosyaSinir)}.` : "Dosya yollamak için uygulamayı güncelle.";
  $("dosya-yok").hidden = !!a.dosyalar.length;
  degistiyse("dosyalar", a.dosyalar, () => $("dosyalar").replaceChildren(...a.dosyalar.map((d) => {
    const buyuk = d.boy > dosyaSinir, b = tus(d.ad, false, async () => { const yol = await eylem("tel_indir", d.id); if (yol) location.href = yol; });
    b.append(el("small", { textContent: buyuk ? `${boyYaz(d.boy)} · ev dışından inmez` : `İndir · ${boyYaz(d.boy)}` })); b.disabled = buyuk;
    return b;
  })));
}
const panoYaz = (yazi) => { $("pano-durum").textContent = yazi; $("pano-durum").hidden = false; };
$("pano-yolla").onclick = async () => {
  if (!$("pano").value) return panoYaz("Önce yazıyı kutuya yapıştır.");
  if (await eylem("tel_pano_yolla", $("pano").value)) panoYaz("Bilgisayarın panosuna kondu.");
};
$("pano-al").onclick = async () => {
  const yazi = await eylem("tel_pano_al");
  if (yazi === null) return;
  if (yazi) $("pano").value = yazi;
  panoYaz(yazi ? "Alındı. Telefona almak için Kopyala'ya bas." : "Bilgisayarın panosunda yazı yok.");
};
$("pano-kopyala").onclick = () => {
  if (!$("pano").value) return panoYaz("Kopyalanacak yazı yok.");
  $("pano").select();                // navigator.clipboard evdeki http sayfasında yoktur
  panoYaz(document.execCommand("copy") ? "Telefonun panosuna kopyalandı." : "Kopyalanamadı: yazıya uzun basıp kopyala.");
};
$("dosya-yolla").disabled = !DOSYA_OLUR;
$("dosya-yolla").onclick = () => { if (!dosyaGidiyor) $("dosya-sec").click(); };
$("dosya-sec").onchange = async () => {
  const dosyalar = [...$("dosya-sec").files], sonuc = [];
  $("dosya-sec").value = "";         // aynı dosya yeniden seçilebilsin
  if (!dosyalar.length) return;
  dosyaGidiyor = $("dosya-yolla").disabled = true;
  for (const [i, d] of dosyalar.entries()) sonuc.push(await dosyaYolla(d, dosyalar.length > 1 ? `${i + 1} / ${dosyalar.length} · ` : ""));
  dosyaGidiyor = $("dosya-yolla").disabled = false;
  const hatalar = sonuc.filter(Boolean);
  $("dosya-yazi").textContent = [dosyalar.length > hatalar.length && `${dosyalar.length - hatalar.length} dosya gitti.`, ...hatalar].filter(Boolean).join(" ");
};
// XMLHttpRequest: fetch yüklemenin ilerlemesini vermez; dosya telefonun belleğine alınmaz. Dönüş: hata yazısı ya da ""
function dosyaYolla(d, bas) {
  if (d.size > dosyaSinir) return `${d.name}: en çok ${boyYaz(dosyaSinir)} olabilir.`;
  return new Promise((bitti) => {
    const x = new XMLHttpRequest(), yaz = (o) => { $("dosya-yazi").textContent = `${bas}${d.name} · %${o}`; };
    yaz(0);
    x.upload.onprogress = (o) => yaz(Math.floor(o.loaded / Math.max(1, o.total) * 100));
    x.onload = () => {
      let hata = "yollanamadı";
      try { hata = JSON.parse(x.responseText).hata || hata; } catch (e) { /* yanıt bizim sunucudan değil */ }
      bitti(x.status === 200 ? "" : `${d.name}: ${x.status === 413 ? "çok büyük" : hata}.`);
    };
    x.onerror = x.onabort = () => bitti(`${d.name}: bağlantı koptu.`);
    x.open("POST", "/dosya");
    x.setRequestHeader("X-Anahtar", anahtar || "");
    x.setRequestHeader("X-Dosya-Adi", encodeURIComponent(d.name.replace(/[\ud800-\udfff]/gu, "_")));
    x.send(d);
  });
}

// ---- ses: çıkış cihazı, ana ses, uygulamalar (studio/ses_duzey.py) ----
const sesSatirlari = new Map();      // anahtar -> satır: kaydırıcı sürüklenirken ya da odaktayken yeniden kurulmaz
function sesSatiri(k) {
  const ad = el("span"), yuz = el("b"), g = el("input", { type: "range", min: 0, max: 100 });
  const kis = tus("Sessiz", false, async () => { await eylem("ses_ayar", k, null, !s.sessiz); sesYokla(); });
  const s = { sessiz: false, dugum: el("div", { className: "ses-satir" }, el("label", {}, el("span", {}, ad, yuz), g), kis) };
  s.yaz = (v) => {
    s.sessiz = v.sessiz;
    ad.textContent = v.ad; kis.ariaLabel = v.ad + " sessiz";
    kis.classList.toggle("secili", v.sessiz); kis.setAttribute("aria-pressed", v.sessiz);
    s.dugum.classList.toggle("kisik", v.sessiz);
    if (!surukleme) { g.value = v.duzey; yuz.textContent = "%" + v.duzey; dolu(g); }
  };
  g.addEventListener("input", () => { yuz.textContent = "%" + g.value; });
  kaydirici(g, (deger) => eylem("ses_ayar", k, deger, false));      // kısık uygulamanın sesi ayarlanınca açılır
  return s;
}
// aynı anda çalabilen çıkışlar: yananların hepsinden ses gelir (studio/coklu_cikis.py)
const birlikteListe = () => (sesDurum?.cihazlar || []).filter((c) => c.eklenir || c.birlikte).map((c) => ({ d: c.id, ad: c.ad, secili: c.birlikte }));
let sesDurum = null;                 // son okunan: tuş ızgarası da kullanır (deste.js)
function sesCiz(d) {
  if (!d) return;
  sesDurum = d;
  for (const [bolum, liste, komut] of [["cikis", d.cihazlar, "ses_cihaz"], ["giris", d.girisler || [], "ses_giris"]]) {
    $(bolum + "-adi").textContent = liste.find((c) => c.secili)?.ad || "";
    degistiyse(bolum, liste, () => $(bolum + "ler").replaceChildren(...liste.map((c) => {
      const b = tus(c.ad + (c.pil ? ` · 🔋 ${c.pil}` : ""), c.secili, async () => sesCiz(await eylem(komut, c.id)));
      b.setAttribute("aria-pressed", c.secili);
      return b;
    })));
    $(bolum + "-bolum").hidden = !liste.length;
  }
  const birlikte = birlikteListe();
  degistiyse("birlikte", birlikte, () => $("birlikteler").replaceChildren(...birlikte.map((c) => {
    const b = tus(c.ad, c.secili, async () => sesCiz(await eylem("tel_birlikte", c.d, !c.secili)));
    b.setAttribute("aria-pressed", c.secili);
    return b;
  })));
  $("birlikte-bolum").hidden = birlikte.length < 2;
  $("tel-eq").hidden = !d.eq;
  if (d.eq) degistiyse("eq", d.eq, () => {
    const { acik, secili, ayarlar, yazi } = d.eq;
    $("eq-adi").textContent = acik ? secili || "Kendi ayarın" : "Kapalı";
    $("eqler").replaceChildren(...[null, ...ayarlar].map((ad) => {
      const b = tus(ad ?? "Kapalı", ad === secili, async () => sesCiz(await eylem("tel_eq", ad)));
      b.setAttribute("aria-pressed", ad === secili);
      return b;
    }));
    $("eq-yazi").textContent = yazi; $("eq-yazi").hidden = !yazi;
  });
  const liste = [...(d.ana ? [{ k: "ana", ad: "Ana ses", ...d.ana }] : []), ...d.uygulamalar];
  for (const v of liste) {
    if (!sesSatirlari.has(v.k)) sesSatirlari.set(v.k, sesSatiri(v.k));
    sesSatirlari.get(v.k).yaz(v);
  }
  degistiyse("sesler", liste.map((v) => v.k), () => $("sesler").replaceChildren(...(liste.length ? liste.map((v) => sesSatirlari.get(v.k).dugum)
    : [el("p", { className: "ipucu", textContent: "Ses çıkışı bulunamadı." })])));
}
let sesOkunuyor = false;
const sesGerek = () => !$("ses-bolum").hidden && (desteSesli() || ekranda("ses-bolum"));
async function sesYokla(zorla = false) {
  if (sesOkunuyor || surukleme || bekleyen || document.hidden || $("ses-bolum").hidden || !(zorla === true || sesGerek())) return;
  const basla = performance.now();
  sesOkunuyor = true;
  try {
    const d = await py("ses_durum");
    if (!surukleme && !bekleyen && basla >= sonEylem) sesCiz(d);      // bu arada dokunulduysa eski veri
  } catch (e) { /* şeridi py / yokla gösterir */ } finally { sesOkunuyor = false; }
}

// ---- ekran parlaklığı (studio/monitor.py): Ekran sayfasındaki kart; ızgaradaki kaydırıcı da kullanır (deste.js) ----
let ekranIsik = null, ekranIsikYaz = [];      // ekranIsik: son okunan [{k, ad, v: % | null (ayarlanamıyor)}]
function ekranIsikSatiri(e) {
  if (e.v === null) return el("div", {}, el("b", { textContent: e.ad }), el("p", { className: "ipucu", textContent: EKRAN_ISIK_YOK }));
  const yuz = el("b"), g = el("input", { type: "range", min: 0, max: 100 });
  g.addEventListener("input", () => { yuz.textContent = "%" + g.value; });
  kaydirici(g, (v) => eylem("ekran_parlaklik_ayar", [e.k], v));
  ekranIsikYaz.push((l) => { g.value = l.find((x) => x.k === e.k).v; yuz.textContent = "%" + g.value; dolu(g); });
  return el("div", { className: "ses-satir tek" }, el("label", {}, el("span", {}, el("span", { textContent: e.ad }), yuz), g));
}
function ekranIsikCiz(l) {
  if (!l) return;
  ekranIsik = l;
  degistiyse("ekran-isik", l.map((e) => [e.k, e.ad, e.v === null]), () => {
    ekranIsikYaz = [];
    $("ekran-isiklar").replaceChildren(...(l.length ? l.map(ekranIsikSatiri) : [el("p", { className: "ipucu", textContent: "Ekran bulunamadı." })]));
  });
  if (!surukleme) for (const yaz of ekranIsikYaz) yaz(l);
}
async function ekranIsikOku() {
  const basla = performance.now();
  try {
    const l = await py("ekran_parlaklik");
    if (!surukleme && !bekleyen && basla >= sonEylem) ekranIsikCiz(l);      // bu arada dokunulduysa eski veri
  } catch (e) { /* şeridi py / yokla gösterir */ }
}

// ---- PC sayfasının sekmeleri: içinde görünür kart olmayan sekme gizlenir, seçilen sonra görünürse ona dönülür ----
const ekranda = (id) => $(id).offsetParent !== null;
function pcSekme(secilen) {
  if (secilen) localStorage.setItem("pc-sekme", secilen);
  const gruplar = [...document.querySelectorAll("[data-grup]")], olur = gruplar.filter((g) => [...g.children].some((k) => !k.hidden)).map((g) => g.dataset.grup);
  const ad = [localStorage.getItem("pc-sekme"), ...olur].find((x) => olur.includes(x));
  for (const g of gruplar) g.hidden = g.dataset.grup !== ad;
  for (const b of document.querySelectorAll("[data-sekme]")) {
    b.hidden = !olur.includes(b.dataset.sekme);
    b.classList.toggle("secili", b.dataset.sekme === ad); b.setAttribute("aria-pressed", b.dataset.sekme === ad);
  }
}
for (const b of document.querySelectorAll("[data-sekme]")) b.onclick = async () => { await sayfaGecis(EKRAN, "", () => pcSekme(b.dataset.sekme)); sesYokla(); if (ekranda("fan-bolum")) fanYokla(); };

// ---- alt menü: sayfalar ----
function sayfaAc(ad) {
  for (const s of document.querySelectorAll(".sayfa")) s.hidden = s.dataset.sayfa !== ad;
  for (const b of document.querySelectorAll("[data-git]")) b.toggleAttribute("aria-current", b.dataset.git === ad);
  document.body.classList.toggle("sabit", ad === "fare");      // Fare sayfası ekranı doldurur, kaymaz
  localStorage.setItem("sayfa", ad);
  scrollTo(0, 0);
}
const sayfaGec = (ad) => sayfaGecis(EKRAN, ad, () => { sayfaAc(ad); kartlarGelsin(); });      // animasyonuyla (hareket.js)
for (const b of document.querySelectorAll("[data-git]")) b.onclick = async () => { await sayfaGec(b.dataset.git); sesYokla(); if (ekranda("ekran-isik")) ekranIsikOku(); };
sayfaAc(["fare", "ekran", "kip", "isik", "pc"].find((s) => s === localStorage.getItem("sayfa")) || "isik");

// ---- fare ve klavye (studio/fare.py) ----
let girdiler = [], kanal = null, fareAcik = null;      // kanal: olayların aktığı açık bağlantı (telefon.py _girdi_kanali)
const basili = new Set();            // basılı tutulan Sol / Sağ tık
function girdi(...olay) {
  const son = girdiler[girdiler.length - 1];
  if (son && son[0] === olay[0] && (olay[0] === "g" || olay[0] === "t")) for (let i = 1; i < olay.length; i++) son[i] += olay[i];     // bağlantı açılırken biriken hareket tek olay olur
  else girdiler.push(olay);
  girdiYolla();
}
function girdiYolla(zorla) {
  if (!(girdiler.length || zorla)) return;
  if (!kanal) return kanalAc();
  if (kanal.readyState !== WebSocket.OPEN) return;     // açılınca gider
  kanal.send(JSON.stringify(girdiler));
  girdiler = [];
}
function kanalAc() {
  const k = kanal = new WebSocket(`${UZAK ? "wss" : "ws"}://${location.host}/girdi`);
  let acildi = false;
  const sure = setTimeout(() => { if (!acildi) kanalKapat(k); }, UZAK ? 8000 : 3000);
  k.onopen = () => { acildi = true; k.send(JSON.stringify(anahtar)); girdiYolla(); };
  k.onmessage = (o) => uyar(new Error(JSON.parse(o.data).hata));
  k.onclose = () => { clearTimeout(sure); kanalKapat(k, !acildi); };
}
// bekleyen olaylar atılır: eski tıklama sonradan gitmesin
function kanalKapat(k, hata = true) {
  if (!k || k !== kanal) return;
  kanal = null;
  girdiler = [];
  k.close();
  if (hata && anahtar) uyar(new Error(ULASILMIYOR));
}
function uyar(e) { hataBitis = Date.now() + 4000; serit(e.message, e.message === ULASILMIYOR); }
setInterval(() => { if (basili.size) girdiYolla(true); }, 1000);     // "hâlâ basılı": susarsak bilgisayar düğmeyi bırakır

function fareIzni(acik) {
  if (acik === fareAcik) return;
  fareAcik = acik;
  $("fare-kutu").hidden = !acik;
  $("fare-izin").hidden = acik;
  $("ekran-kutu").hidden = !acik;
  $("ekran-izin").hidden = acik;
  $("fare-izin").textContent = $("ekran-izin").textContent =
    "Bu sayfa için bilgisayarda izin ver: Telefon > Telefondan kontrol > \"Telefon fareyi ve klavyeyi kullanabilsin, uygulama açabilsin\".";
  if (acik) ekranOku();
}
// her yoklamada: ekran sonradan takılıp çıkarılabilir
function ekranListesi(l) {
  degistiyse("ekranlar", l, () => {
    ekranlar = l;
    $("ekranlar").hidden = l.length < 2;
    $("ekranlar").replaceChildren(...l.map((ad, i) => tus(ad, false, () => girdi("e", i))));
    ekranCiz();
  });
}

const hiz = $("imlec-hizi");
hiz.value = localStorage.getItem("imlec") || 20;
dolu(hiz);
hiz.oninput = () => { dolu(hiz); localStorage.setItem("imlec", hiz.value); };

const DOKUNMA_MS = 250, DOKUNMA_PX = 10;      // bundan kısa ve kıpırtısız dokunuş tıklamadır
const parmak = new Map();            // yüzeydeki parmaklar: pointerId -> [x, y]
let hareket = null;                  // süren dokunuş: {an, yol, cok: en çok kaç parmak, kx, ky, kt: gönderilmeyen küsurat}
const yuzey = $("yuzey");
yuzey.onpointerdown = (o) => {
  yuzey.setPointerCapture(o.pointerId);
  if (!parmak.size) hareket = { an: performance.now(), yol: 0, cok: 0, kx: 0, ky: 0, kt: 0 };
  parmak.set(o.pointerId, [o.clientX, o.clientY]);
  hareket.cok = Math.max(hareket.cok, parmak.size);
};
yuzey.onpointermove = (o) => {
  const p = parmak.get(o.pointerId);
  if (!p) return;
  const dx = o.clientX - p[0], dy = o.clientY - p[1], h = hareket;
  parmak.set(o.pointerId, [o.clientX, o.clientY]);
  h.yol += Math.hypot(dx, dy);
  if (h.yol < DOKUNMA_PX) return;                      // parmağın titremesi imleci kaydırmasın
  if (h.cok > 1) {
    h.kt += dy * 4 / parmak.size;                      // içerik parmağı izler
    const t = Math.trunc(h.kt);
    if (t) { h.kt -= t; girdi("t", t); }
    return;
  }
  h.kx += dx * hiz.value / 10; h.ky += dy * hiz.value / 10;
  const x = Math.trunc(h.kx), y = Math.trunc(h.ky);
  if (x || y) { h.kx -= x; h.ky -= y; girdi("g", x, y); }
};
yuzey.onpointerup = yuzey.onpointercancel = (o) => {
  if (!parmak.delete(o.pointerId) || parmak.size) return;
  if (o.type === "pointerup" && hareket.yol < DOKUNMA_PX && performance.now() - hareket.an < DOKUNMA_MS) tikla(hareket.cok > 1 ? "mouse:right" : "mouse:left");
};
function tikla(d) { girdi("b", d, true); girdi("b", d, false); }

for (const b of document.querySelectorAll("[data-fare]")) {
  const d = b.dataset.fare;
  const birak = () => { if (basili.delete(d)) { b.classList.remove("secili"); girdi("b", d, false); } };
  b.onpointerdown = (o) => { b.setPointerCapture(o.pointerId); basili.add(d); b.classList.add("secili"); girdi("b", d, true); };
  b.onpointerup = b.onpointercancel = b.onlostpointercapture = birak;
  b.oncontextmenu = (o) => o.preventDefault();         // uzun basınca telefonun menüsü açılmasın
  b.onclick = (o) => { if (!o.detail) tikla(d); };     // ekran okuyucu / klavye: işaretçi olayı gelmez
}

$("klavye-ac").onclick = () => {
  const ac = $("klavye").hidden;
  $("klavye").hidden = !ac;
  $("klavye-ac").classList.toggle("secili", ac);
  $("klavye-ac").setAttribute("aria-expanded", ac);
  if (ac) $("yazi").focus();
};
$("oyuna-don").onclick = async () => {
  if (await eylem("oyuna_don") === false) uyar(new Error("Ana ekranda tam ekran bir oyun bulunamadı"));
};
$("tuslar").append(...[["Esc", "esc"], ["↑", "yukari"], ["Sil", "sil"], ["←", "sol"], ["Enter", "enter"], ["→", "sag"], ["Tab", "tab"], ["↓", "asagi"], ["Windows", "win"]].map(([ad, k]) => {
  const bas = () => { girdi("k", k); if (k !== "sil") yaziSil(); else if ($("yazi").value) yaziSil([...$("yazi").value].slice(0, -1).join("")); };
  const b = tus(ad, false, () => { if (!tutuldu()) bas(); });
  if (["sil", "yukari", "asagi", "sol", "sag"].includes(k)) tekrarla(b, bas);
  b.onpointerdown = (o) => o.preventDefault();         // telefonun klavyesi kapanmasın
  return b;
}));
let yazilan = "";                    // kutuda bilgisayara yollanmış yazı
function yaziSil(kalan = "") { $("yazi").value = yazilan = kalan; }
// telefon klavyesi sözcüğü sonradan düzeltebilir: ortak baş kalır, fazlası silinir, yenisi yazılır
$("yazi").oninput = () => {
  const eski = [...yazilan], yeni = [...$("yazi").value];
  let n = 0;
  while (n < eski.length && eski[n] === yeni[n]) n++;
  for (let i = n; i < eski.length; i++) girdi("k", "sil");
  if (n < yeni.length) girdi("y", yeni.slice(n).join(""));
  yazilan = $("yazi").value;
};
$("yazi").onkeydown = (o) => {
  if (o.key === "Enter") { o.preventDefault(); girdi("k", "enter"); yaziSil(); }
  else if (o.key === "Backspace" && !$("yazi").value) girdi("k", "sil");
};

// ---- Ekran sayfası: seçilen ekranda uygulama / site aç (studio/ekranda.py) ----
let ekranlar = [], kisayollar = [], hedef = +(localStorage.getItem("hedef") ?? 1), silme = false, uygulamalar = null;
async function ekranOku() {
  try { ekranYaz(await py("ekran_durum")); } catch (e) { fareAcik = null; }      // sonraki yoklamada yeniden denenir
}
function ekranYaz(d) {
  if (!d) return;
  ekranlar = d.ekranlar; kisayollar = d.kisayollar;
  ekranCiz();
}
function ekranCiz() {
  const secili = hedef < ekranlar.length ? hedef : 0;
  $("hedefler").replaceChildren(...ekranlar.map((ad, i) => {
    const b = tus(ad, i === secili, () => { hedef = i; localStorage.setItem("hedef", i); ekranCiz(); });
    b.setAttribute("aria-pressed", i === secili);
    return b;
  }));
  $("kisayollar").replaceChildren(...kisayollar.map((k) => tus(silme ? "✕  " + k.ad : k.ad, false, async () => {
    if (!silme) return ekrandaAc(k.ad, k.ac);
    if (await pencere(`"${k.ad}" kısayollardan kaldırılsın mı? Uygulamanın kendisi silinmez.`, "Kaldır")) ekranYaz(await eylem("ekran_sil", k.ac));
  })));
  $("kisayol-sil").classList.toggle("secili", silme);
  $("kisayol-sil").setAttribute("aria-pressed", silme);
}
let aciliyor = false;
async function ekrandaAc(ad, ac) {
  if (aciliyor) return;                  // çift dokunuş iki pencere açmasın
  aciliyor = true;
  const yaz = (y) => { $("ekran-yazi").textContent = y; $("ekran-yazi").hidden = !y; };
  yaz(`${ad} açılıyor…`);
  const r = await eylem("ekranda_ac", ac, hedef < ekranlar.length ? hedef : 0);
  aciliyor = false;
  yaz(r === false ? `${ad} hâlâ açılıyor; penceresi gelince seçtiğin ekrana geçer.` : "");
  if (r) sayfaGec("fare");                // açıldı: imleç o ekranda, sıradaki iş fareyle
}
$("yt").onsubmit = (o) => {
  o.preventDefault();
  const y = $("yt-yazi").value.trim();
  if (!y) return $("yt-yazi").focus();
  $("yt-yazi").blur();
  ekrandaAc("YouTube", "https://www.youtube.com/results?search_query=" + encodeURIComponent(y).replace(/'/g, "%27"));
};
$("kisayol-sil").onclick = () => { silme = !silme; ekranCiz(); };
$("kisayol-ekle").onclick = async () => {
  const ac = $("ekleme").hidden;
  $("ekleme").hidden = !ac;
  $("kisayol-ekle").classList.toggle("secili", ac);
  $("kisayol-ekle").setAttribute("aria-expanded", ac);
  if (!ac) return;
  $("ekle-yazi").focus();
  uygulamalar = null; adayCiz();
  uygulamalar = await eylem("uygulamalar") || [];
  adayCiz();
};
function adayCiz() {
  const b = adayBul($("ekle-yazi").value, uygulamalar, (ac) => kisayollar.some((k) => k.ac === ac)), l = b.liste;
  $("adaylar").replaceChildren(...l.map((u) => tus(u.ad, false, async () => {
    const d = await eylem("ekran_ekle", u.ad, u.ac);
    if (!d) return;
    ekranYaz(d); $("ekle-yazi").value = ""; $("kisayol-ekle").click();
  }, u.alt)));
  $("ekle-ipucu").textContent = b.ipucu;
}
$("ekle-yazi").oninput = adayCiz;

// ---- Modlar sayfası (studio/kipler.py; kodda "kip": "mod" ışık efektidir) ----
let kapali = [];                         // bilgisayarda kapatılan özellikler (Sistem > Özellikler)
let kipler = null, kipDuzen = false;      // kipler: {liste, acik, ekranlar, semalar, oto}; kipDuzen: dokununca düzenlensin
$("uzak-uyari").hidden = !UZAK;
function kipYaz(d) {
  if (!d) return;
  kipler = d; gucAcik = d.guc;
  degistiyse("kipler", [d.liste, d.acik, d.ekranlar, d.oto, d.eqler, kapali], kipCiz);
}
// Modlar bilgisayarda kapatıldıysa (Sistem > Özellikler) alt menüden de kalkar
function kipGoster(var_) {
  document.querySelector('[data-git="kip"]').hidden = !var_;
  if (!var_ && !document.querySelector('[data-sayfa="kip"]').hidden) sayfaAc("isik");
}
async function kipAc(k) {
  const d = await eylem("tel_kip_ac", k.id);
  if (d && KABUK) KABUK.yaz("son_kip", JSON.stringify({ id: k.id, ad: k.ad }));      // bildirim panelindeki "Mod" düğmesi (Karo.java)
  kipYaz(d); ciz();
}
function kipCiz() {
  $("kipler").replaceChildren(...kipler.liste.map((k) => {
    const acik = k.id === kipler.acik;
    const b = tus((kipDuzen ? "✎  " : "") + k.ad, acik && !kipDuzen, async () => {
      if (kipDuzen) return kipFormu(k);
      b.disabled = true;
      await kipAc(k);
      b.disabled = false;
    }, kipOzeti(k, kipler.ekranlar, kipler.oto, kapali));
    b.setAttribute("aria-pressed", acik);
    return b;
  }));
  $("kip-duzenle").classList.toggle("secili", kipDuzen);
  $("kip-duzenle").setAttribute("aria-pressed", kipDuzen);
}
$("kip-duzenle").onclick = () => { kipDuzen = !kipDuzen; if (kipler) kipCiz(); };
$("kip-yeni").onclick = () => { if (kipler) kipFormu(null); };
function kipFormu(eski) {
  const k = eski ? structuredClone(eski) : { ad: "", isik: "ayni", duvar: [], ac: [] }, { ekranlar, semalar } = kipler;
  const kart = (ad, ...ic) => el("section", { className: "kart" }, el("h2", { textContent: ad }), ...ic);
  const sira = (l, secili, sec) => el("div", { className: l.length > 2 ? "satir uc" : "satir" }, ...l.map(([d, ad]) => { const b = tus(ad, d === secili, () => sec(d)); b.setAttribute("aria-pressed", d === secili); return b; }));
  const kapat = () => { $("kip-form").hidden = true; $("kip-form").replaceChildren(); $("kip-liste").hidden = false; kipDuzen = false; kipCiz(); scrollTo(0, 0); };
  const ad = el("input", { type: "text", maxLength: 40, value: k.ad, placeholder: "Modun adı", ariaLabel: "Modun adı", autocomplete: "off" });

  const isik = el("div", { className: "kip-bolum" }), isikCiz = () => {
    const tur = k.isik.startsWith("sema:") ? "sema" : k.isik, sema = k.isik.slice(5);
    isik.replaceChildren(sira([["ayni", "Olduğu gibi"], ["kisik", "Kısık"], ["kapali", "Kapalı"], ...(semalar.length || tur === "sema" ? [["sema", "Şema"]] : [])], tur, (t) => { k.isik = t === "sema" ? "sema:" + (semalar[0] ?? sema) : t; isikCiz(); }));
    if (tur === "sema") isik.append(el("div", { className: "satir" }, ...[...new Set([...semalar, sema])].map((s) => tus(s, s === sema, () => { k.isik = "sema:" + s; isikCiz(); }))));
  };
  const duvar = el("div", { className: "kip-bolum" }), duvarCiz = () => duvar.replaceChildren(...ekranlar.flatMap((e, i) => {
    const r = k.duvar[i] || null, yaz = (x) => { while (k.duvar.length < i) k.duvar.push(null); k.duvar[i] = x; duvarCiz(); };
    const d = sira([["ayni", "Olduğu gibi"], ["siyah", "Siyah"], ["renk", "Renk seç"]], !r ? "ayni" : r === "#000000" ? "siyah" : "renk", async (t) => {
      if (t !== "renk") return yaz(t === "siyah" ? "#000000" : null);
      const yeni = await renkSec(r || "#1a1030");
      if (yeni) yaz(yeni);
    });
    if (r && r !== "#000000") { const kare = el("i", { className: "kip-renk" }); kare.style.background = r; d.lastChild.prepend(kare); }
    return [el("b", { textContent: e }), d];
  }));

  const parlak = k.parlak = k.parlak || {}, parlaklik = el("div", { className: "kip-bolum" });
  let isikli = null;
  const parlakCiz = () => parlaklik.replaceChildren(...(!isikli ? [el("p", { className: "ipucu", textContent: "Ekranlar okunuyor…" })] : kipIsikli(isikli, parlak).flatMap((e) => {
    const baslik = el("b", { textContent: e.ad });
    if (e.v === null) return [baslik, el("p", { className: "ipucu", textContent: EKRAN_ISIK_YOK })];
    const acik = e.k in parlak, secim = sira([[false, "Olduğu gibi"], [true, "Ayarla"]], acik, (a) => { if (a) parlak[e.k] = e.v; else delete parlak[e.k]; parlakCiz(); });
    if (!acik) return [baslik, secim];
    const g = el("input", { type: "range", min: 0, max: 100, value: parlak[e.k], ariaLabel: e.ad + " parlaklığı" }), yuz = el("b", { textContent: "%" + parlak[e.k] });
    g.oninput = () => { parlak[e.k] = +g.value; yuz.textContent = "%" + g.value; dolu(g); };
    dolu(g);
    return [baslik, secim, el("div", { className: "ses-satir tek" }, el("label", {}, el("span", {}, "Parlaklık ", yuz), g))];
  })));
  if (!kapali.includes("parlaklik")) eylem("ekran_parlaklik").then((l) => { isikli = l || []; parlakCiz(); });

  const eqler = [...new Set([...kipler.eqler, ...(k.eq ? [k.eq] : [])])];
  const eq = el("div", { className: "kip-bolum" }), eqCiz = () => eq.replaceChildren(sira([["", "Olduğu gibi"], ...eqler.map((a) => [a, a])], k.eq || "", (a) => { k.eq = a; eqCiz(); }));

  const acilacak = el("div", { className: "kip-bolum" }), acCiz = () => acilacak.replaceChildren(...k.ac.flatMap((x, i) => [el("b", { textContent: x.ad }),
    sira([...ekranlar.map((e, j) => [j, e]), ["cikar", "Çıkar"]], x.ekran, (e) => { if (e === "cikar") k.ac.splice(i, 1); else x.ekran = e; acCiz(); adayYaz(); })]));
  const ara = el("input", { type: "text", placeholder: "Uygulama adı ya da site (netflix.com)", ariaLabel: "Uygulama adı ya da site adresi", autocomplete: "off", autocapitalize: "off", spellcheck: false });
  const adaylar = el("div", { className: "satir" }), ipucu = el("p", { className: "ipucu" });
  let liste = null;
  const adayYaz = () => {
    if (!ara.value.trim()) { adaylar.replaceChildren(); ipucu.textContent = ""; return; }
    const b = adayBul(ara.value, liste, (ac) => k.ac.some((x) => x.ac === ac));
    adaylar.replaceChildren(...b.liste.map((u) => tus(u.ad, false, () => { k.ac.push({ ad: u.ad, ac: u.ac, ekran: Math.min(hedef, ekranlar.length - 1) }); ara.value = ""; acCiz(); adayYaz(); }, u.alt)));
    ipucu.textContent = b.ipucu;
  };
  ara.oninput = adayYaz;
  if (fareAcik) eylem("uygulamalar").then((l) => { liste = l || []; adayYaz(); });

  isikCiz(); duvarCiz(); parlakCiz(); eqCiz(); acCiz();
  const kaydet = tus("Kaydet", true, async () => {
    k.ad = ad.value.trim();
    if (!k.ad) { scrollTo(0, 0); return ad.focus(); }
    const d = await eylem("tel_kip_kaydet", k);
    if (d) { kipYaz(d); kapat(); }
  });
  const sil = tus("Modu sil", false, async () => {
    if (!(await pencere(`"${eski.ad}" modu silinsin mi?`, "Sil"))) return;
    const d = await eylem("kip_sil", eski.id);
    if (d) { kipYaz(d); kapat(); }
  });
  $("kip-form").replaceChildren(kart(eski ? "Modu düzenle" : "Yeni mod", ad), kart("Işıklar", isik), kart("Duvar kağıdı", duvar), ...(kapali.includes("parlaklik") ? [] : [kart("Ekran parlaklığı", parlaklik, el("p", { className: "ipucu", textContent: "Mod kapanınca ekran önceki parlaklığına döner." }))]), ...(kipler.eqler.length ? [kart("Ekolayzır", eq)] : []),
    kart("Açılacaklar", ...(fareAcik ? [el("p", { className: "ipucu", textContent: "Sırayla açılır, sonuncusu önde kalır." }), acilacak, ara, adaylar, ipucu]
      : [el("p", { className: "ipucu", textContent: "Uygulama ve site açmak için bilgisayarda izin ver: Telefon > Telefondan kontrol." }), acilacak])),
    el("div", { className: "satir" }, tus("Vazgeç", false, kapat), kaydet, ...(eski ? [sil] : [])));
  $("kip-liste").hidden = true; $("kip-form").hidden = false;
  scrollTo(0, 0);
}

// ---- yoklama ----
let yoklaniyor = false;
// bilgisayar güncellendi: hep açık duran tablet eski kodla kalmasın. Yarım iş (açık pencere, tuş formu, düzenleme, yazı) ve yayın (kamera, ek ekran) bitince
let sayfaSurum = null;
function sayfaTazele(surum) {
  sayfaSurum = sayfaSurum || surum;
  if (surum === sayfaSurum || ekEkranAcik || document.querySelector("dialog[open], #deste-form:not([hidden]), #deste.duzen, #deste-kamera.secili, input:focus, textarea:focus")) return;
  location.reload();
}
function durumYaz(d) {
  sayfaTazele(d.surum);
  if (UZAK && d.duvar) d.duvar.dosya = d.duvar.gorsel = null;         // ev dışında video ve büyük görsel indirilmez: önizleme resmi
  degistiyse("gorunum", [d.tema, d.ustune, d.basinca, d.cubuk, d.surgu, d.kart_tasarim, d.baslik_tasarim, d.baslik_yer, d.font_dosyalari, d.arkaplan, d.duvar, d.anim, d.anim_sayfa], () => {
    gorunumYaz(d);
    if (KABUK) { KABUK.yaz("tema", JSON.stringify(d.tema)); KABUK.yaz("anim", JSON.stringify(d.anim)); }      // uygulamanın çubukları ve bilgisayar kapalıyken açılan ekran da aynı temada olsun
  });
  if (KABUK) degistiyse("uzak", d.uzak || null, () => KABUK.yaz("uzak", JSON.stringify(d.uzak || null)));    // ev dışındayken bilgisayarın bulunacağı not
  $("pc-bolum").hidden = !d.kapatma;
  $("pc-izin").hidden = !!d.kapatma;
  aktarimCiz(d.aktarim);
  zamanCiz(d.zaman);
  degistiyse("isi", d.isi_uyari || "", () => { $("isi-uyari").hidden = !d.isi_uyari; $("isi-uyari").textContent = "⚠ " + d.isi_uyari; if (d.isi_uyari) gir($("isi-uyari"), "bildirim"); });      // ekran okuyucu her yoklamada yeniden okumasın
  $("medya").hidden = $("ses-bolum").hidden = !d.ses;             // bilgisayarda Sistem > Özellikler'den kapatılabilir
  kapali = d.kapali;
  $("ekran-isik").hidden = kapali.includes("parlaklik");
  fareIzni(!!d.fare);
  ekranListesi(d.ekranlar);
  gucAcik = d.guc;
  kipYaz(d.kipler);
  if (!d.kipler) kipler = null;
  kipGoster(!!d.kipler);
}

let tur = 0, fanTur = 0;               // fanTur: fanın son istendiği tur
async function fanYokla() {
  fanTur = tur;
  let f;
  try { f = await py("fan"); } catch (e) { return; }      // şeridi py gösterir
  PARCALAR.fan.yaz(f); desteCiz();
}
// bir turda tek istekle okunanlar (kopru_telefon.py `tel_yokla`; ızgaranınkileri deste.js ekler): {gerek(): bu turda istensin mi, yaz(veri), iste(): tek başına}
const PARCALAR = {
  durum: { gerek: () => true, yaz: durumYaz },
  isiklar: { gerek: () => true, yaz: (i) => { isik = i; ciz(); } },
  ses_durum: { gerek: sesGerek, yaz: sesCiz, iste: sesYokla },
  ekran_parlaklik: { gerek: () => desteEkranli() || ekranda("ekran-isik"), yaz: ekranIsikCiz, iste: ekranIsikOku },
  // bölüm gizliyken de: fan süreci ilk yanıtta boş olabilir
  fan: { gerek: () => tur - fanTur >= (desteFanli() || ekranda("fan-bolum") ? 2 : 10), yaz: (f) => { fan = f; fanCiz(); }, iste: fanYokla },
};
const eldeki = {};                     // parça -> [imzası, JSON'u]: ikisi hep birlikte değişir, "değişmedi" yanıtı eldeki veriyi yeniden yazar
const ayri = {};                       // parça -> şu tura kadar ayrı istenir: bilgisayarda gecikti, ötekileri her turda bekletmesin
const AYRI_TUR = 30;
const ayriIste = (ad) => PARCALAR[ad].iste().then(desteCiz);
async function yokla() {
  if (!anahtar || document.hidden || surukleme || bekleyen || yoklaniyor || parmak.size) return;      // parmak yüzeydeyken çizim imleci takmasın
  const basla = performance.now(), imzalar = {};
  for (const [ad, p] of Object.entries(PARCALAR)) {
    if (!p.gerek()) continue;
    if (ayri[ad] > tur) ayriIste(ad); else imzalar[ad] = eldeki[ad]?.[0] || "";
  }
  if ("fan" in imzalar) fanTur = tur;
  let yanit;
  yoklaniyor = true;
  try { yanit = await py("tel_yokla", imzalar, calan?.kapak_no || ""); }
  catch (e) {                        // şerit ya da kod ekranı py içinde açıldı
    if (e.message !== ULASILMIYOR) return;
    kanalKapat(kanal, false);        // ağ değişmiş olabilir: ölü bağlantıya yazmayı sürdürmesin
    kopuk++;
    $("vazgec").hidden = true;
    // uygulamada açılış ekranı devralır: evdeyken / dışarıdayken doğru adresi bulur, bilgisayar açılınca bağlanır
    if (KABUK && kopuk >= (geldi ? 1 : !kapanis ? 3 : Date.now() > kapanis.an ? 2 : 4)) basaDon();
    return;
  } finally { yoklaniyor = false; }
  if (kopuk && kapanis && Date.now() > kapanis.an) { kapanis = null; $("serit").hidden = true; $("vazgec").hidden = true; }      // yeniden açıldı
  kopuk = 0; geldi = false;
  const veri = {};
  for (const [ad, p] of Object.entries(yanit)) {
    if (p?.gec) { ayri[ad] = tur + AYRI_TUR; ayriIste(ad); }
    if (p && !Array.isArray(p)) continue;          // gecikti ya da hata verdi (izin yok): ötekiler yine yazılır
    if (p) eldeki[ad] = [p[0], JSON.stringify(p[1])];
    veri[ad] = JSON.parse(eldeki[ad][1]);          // her seferinde taze nesne: sayfa eldekini değiştirebiliyor
  }
  if (bekleyen || surukleme || basla < sonEylem) return;      // yoklama sürerken kullanıcı bir şey yaptı: eski veri
  for (const ad in veri) PARCALAR[ad].yaz(veri[ad]);
  yoklamaBitti(veri.durum);
}
// turun bütün verisi yazıldıktan sonra bir kez
function yoklamaBitti(durum) {
  if (durum) desteProgram(durum.ondeki);
  desteYokla(durum?.deste);
  pcSekme();
}

function baslat() {
  kodHalka?.dur();
  $("kod-ekran").hidden = true;
  $("ana").hidden = $("alt-menu").hidden = false;
  acilisOynat();
  desteOku();
  surumDenetle();
  yokla().then(() => { sesYokla(); fanYokla(); desteVeri(); });
}

// shortcut: yoklama, gecikme rahatsız ederse WebSocket
const KARANLIK_TUR = UZAK ? 5 : 10;     // ızgara kararmışken 10 saniyede bir: telefon masada bütün gün açık durabilir
document.addEventListener("visibilitychange", () => { if (!document.hidden) { geldi = true; yokla(); if (anahtar) surumDenetle(); } });

// ---- uygulama: Android'de APK, iPhone'da ana ekran kısayolu; uygulamanın içindeyken yenisi varsa her sayfanın üstünde düğme ----
const android = /Android/i.test(navigator.userAgent), iphone = /iPhone|iPad|iPod/i.test(navigator.userAgent);
$("surum-denetle").hidden = !KABUK || !!KABUK.ios;
$("surum-denetle").onclick = () => surumDenetle(true);
// 2.7'den eskisi kendini kuramaz: bağlantı APK'yı tarayıcıda indirir
$("yeni-surum").onclick = (o) => { if (KABUK.surum() >= 10) { o.preventDefault(); KABUK.guncelle(); } };
window.guncelleHata = (yazi) => { hataBitis = Date.now() + 6000; serit(yazi, false); };      // Kabuk.guncelle'den

// uygulamanın yeni sürümü var mı? Kendiliğinden her sürümü bir kez sorar, düğmeyle (elle) her seferinde
async function surumDenetle(elle) {
  if (!KABUK || KABUK.ios) return;
  // ad numaradan türetilir: 23 → 2.20, 24 → 3.00
  const yazi = $("surum-yazi"), ad = (no) => no < 24 ? `2.${no - 3}` : `3.${String(no - 24).padStart(2, "0")}`, yuklu = `Sürüm ${ad(KABUK.surum())}`;
  if (elle) yazi.textContent = "Denetleniyor…"; else yazi.textContent ||= yuklu;
  let son;
  try {                              // sayfa açıkken bilgisayar güncellenmiş olabilir: numara dosyadan taze okunur
    son = +(await (await fetch("/telefon.js", { cache: "no-cache", signal: AbortSignal.timeout?.(8000) })).text()).match(/KABUK_SURUM = (\d+)/)[1];
  } catch (e) {
    if (elle) yazi.textContent = ULASILMIYOR;
    return;
  }
  const yeni = KABUK.surum() < son;
  $("yeni-surum").hidden = !yeni;
  yazi.textContent = `${yuklu} · ${yeni ? `yeni sürüm: ${ad(son)}` : "güncel"}`;
  if (!yeni || (!elle && KABUK.oku("guncelle_sor") === String(son)) || $("pencere").open) return;
  KABUK.yaz("guncelle_sor", String(son));
  if (await pencere("Telefon uygulamasının yeni sürümü var. Şimdi yüklensin mi?", "Yükle")) $("yeni-surum").click();
}
$("uygulama").hidden = !(!KABUK && (android || (iphone && !navigator.standalone)));
$("apk").hidden = iphone;
$("uygulama-yazi").textContent = iphone
  ? "iPhone'da: Safari'de Paylaş > Ana Ekrana Ekle. Simgeden açınca bir kez yeniden kod istenir. Kapalı bilgisayarı açmak için App Store'dan bir \"Wake on LAN\" uygulaması kullan."
  : "Bilgisayarı kendisi bulur ve kapalıyken açabilir. İlk kurulumda telefon \"bilinmeyen kaynak\" izni ister.";

// QR'dan gelen adres: http://…/#123456 → kod kendiliğinden girilir; adres çubuğunda ve geçmişte kalmasın
const qrKod = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
document.addEventListener("DOMContentLoaded", () => {      // deste.js de yüklenince: açılış onun işlevlerini çağırır
  setInterval(() => {
    tur++;
    if (anahtar && !(desteKaranlik() && tur % KARANLIK_TUR)) yokla();
  }, UZAK ? 2000 : 1000);
  if (UZAK && !KABUK && /^[\w-]{16}$/.test(qrKod)) davetEkrani(qrKod);      // telefon.kod_uret(uzak=True)
  else if (anahtar) baslat(); else { kodEkrani(); if (/^\d{6}$/.test(qrKod)) { kodYaz(qrKod); esles(); } }
});
