// RGB Studio telefon kumandası: tek sayfa, yalnızca uzaktan kumanda (Kopru'nun beyaz listedeki yöntemleri)
"use strict";
const $ = (id) => document.getElementById(id);
const el = (etiket, ozellik = {}, ...cocuk) => {
  const e = Object.assign(document.createElement(etiket), ozellik);
  e.append(...cocuk);
  return e;
};
const FAN_MOD = "Sıcaklığa göre";

let anahtar = localStorage.getItem("anahtar");
let bekleyen = 0, sonEylem = 0;      // kullanıcının yolladığı istekler: bunlardan eski yoklama yanıtı çizilmez
let hataBitis = 0;                   // dokunuş hatası şeritte bu ana kadar okunabilir kalır (yoklama silmesin)
let surukleme = false;               // kaydırıcı sürüklenirken yoklama durur
let isik = {}, fan = null, fanGorunur = false, gucAcik = false;
const imza = {};                     // bölüm -> son çizilen verinin JSON'u: aynıysa yeniden çizilmez

async function py(ad, ...args) {
  let yanit;
  try {
    yanit = await fetch("/api/" + ad, { method: "POST", headers: { "X-Anahtar": anahtar || "" }, body: JSON.stringify(args) });
  } catch (e) {
    $("serit").textContent = "Bilgisayara ulaşılamıyor";
    $("serit").hidden = false;
    throw new Error("Bilgisayara ulaşılamıyor");
  }
  if (Date.now() >= hataBitis) $("serit").hidden = true;
  if (yanit.status === 401) {
    localStorage.removeItem("anahtar");
    anahtar = null;
    kodEkrani();
    throw new Error("Eşleşme geçersiz");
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
    if (anahtar) { hataBitis = Date.now() + 4000; $("serit").textContent = e.message; $("serit").hidden = false; }
    return null;
  } finally {
    bekleyen--;
    sonEylem = performance.now();
    if (hata) { for (const k in imza) delete imza[k]; yokla(); }
  }
}

function kodEkrani() {
  $("ana").hidden = true;
  $("kod-ekran").hidden = false;
}

$("esles").onclick = async () => {
  $("kod-hata").textContent = "";
  try {
    const yanit = await fetch("/esles", { method: "POST", body: JSON.stringify({ kod: $("kod").value.trim(), ad: $("ad").value }) });
    const veri = await yanit.json();
    if (!yanit.ok) { $("kod-hata").textContent = veri.hata || "Eşleşilemedi"; return; }
    anahtar = veri.anahtar;
    localStorage.setItem("anahtar", anahtar);
    baslat();
  } catch (e) {
    $("kod-hata").textContent = "Bilgisayara ulaşılamıyor";
  }
};

// ---- çizim ----
function degistiyse(bolum, veri, ciz) {
  const j = JSON.stringify(veri);
  if (imza[bolum] === j) return;
  imza[bolum] = j;
  ciz();
}

function tus(yazi, secili, tikla) {
  const b = el("button", { className: "tus" + (secili ? " secili" : ""), textContent: yazi });
  b.onclick = tikla;
  return b;
}

function ciz() {
  if (!isik.bolumler) return;
  const guc = gucAcik;
  $("guc-dugme").className = "tus" + (guc ? " secili" : "");
  $("guc-dugme").textContent = guc ? "Açık" : "Kapalı";
  if (!surukleme) {
    $("parlaklik").value = isik.parlaklik;
    $("hiz").value = isik.hiz;
  }
  degistiyse("cihazlar", [isik.bolgeler, isik.secili], () => {
    const hepsi = isik.bolgeler.map((b) => b.id), secili = new Set(isik.secili);
    const sec = async (idler) => { isik = (await eylem("sec", idler)) || isik; ciz(); };
    const tumu = hepsi.length > 0 && hepsi.every((id) => secili.has(id));
    $("cihazlar").replaceChildren(tus("Tümü", tumu, () => sec(tumu ? [] : hepsi)),
      ...isik.bolgeler.map((b) => tus(b.ad, secili.has(b.id), () => sec(secili.has(b.id) ? isik.secili.filter((x) => x !== b.id) : [...isik.secili, b.id]))));
  });
  degistiyse("modlar", [isik.hedef ?? isik.mod, isik.bolumler], () => {
    const kap = $("modlar");
    kap.replaceChildren();
    const favler = isik.bolumler.flatMap((b) => b.modlar.filter((m) => m.fav));
    const gruplar = [{ ad: "Favoriler", modlar: favler }, ...isik.bolumler];
    for (const b of gruplar) {
      if (!b.modlar.length) continue;
      kap.append(el("h3", { textContent: b.ad }), el("div", { className: "satir" },
        ...b.modlar.map((m) => tus(m.ad, m.k === (isik.hedef ?? isik.mod), async () => { isik = (await eylem("mod_uygula", m.k)) || isik; ciz(); }))));
    }
  });
  degistiyse("palet", isik.palet, () => {
    $("palet").replaceChildren(...isik.palet.map((r, i) => {
      const g = el("input", { type: "color", value: r.rgb, className: r.on ? "" : "kapali" });
      g.onchange = async () => {      // seçici kapanınca bir kez gider
        isik.palet = isik.palet.map((x, j) => (j === i ? { ...x, rgb: g.value } : x));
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

function fanCiz() {
  const kontrol = fan && !fan.hata ? (fan.fanlar || []).filter((f) => f.kontrol) : [];
  fanGorunur = kontrol.length > 0 && (fan.hazirlar || []).length > 0;
  $("fan-bolum").hidden = !fanGorunur;
  if (!fanGorunur) return;
  degistiyse("fan", [kontrol.map((f) => f.cfg), fan.hazirlar], () => {
    $("fanlar").replaceChildren(...fan.hazirlar.map((p) => {
      const secili = kontrol.every((f) => f.cfg && f.cfg.mode === FAN_MOD && f.cfg.preset === p);
      return tus(p, secili, async () => {
        await Promise.all(kontrol.map((f) => eylem("fan_ayar", f.ad, { mode: FAN_MOD, preset: p })));
        fan = await py("fan");
        fanCiz();
      });
    }));
  });
}

// ---- kaydırıcılar: sürerken en çok 100 ms'de bir, bırakınca son değer ----
function kaydirici(id, ad) {
  const g = $(id);
  let son = 0, bekle = null;
  const yolla = (bitti) => { son = performance.now(); eylem("kaydirici", ad, +g.value, bitti).catch(() => {}); };
  g.oninput = () => {
    surukleme = true;
    const kalan = 100 - (performance.now() - son);
    if (kalan <= 0) yolla(false);
    else if (!bekle) bekle = setTimeout(() => { bekle = null; yolla(false); }, kalan);
  };
  // change değer değişmeden bırakınca / dokunuş iptalinde gelmez: bayrak takılmasın, son değer bir kez gitsin
  const bitir = () => { if (!surukleme) return; clearTimeout(bekle); bekle = null; surukleme = false; yolla(true); };
  for (const o of ["change", "pointerup", "pointercancel", "touchend"]) g.addEventListener(o, bitir);
}
kaydirici("parlaklik", "parlaklik");
kaydirici("hiz", "hiz");

$("guc-dugme").onclick = async () => { gucAcik = (await eylem("guc", !gucAcik)) ?? gucAcik; ciz(); };

// ---- yoklama ----
async function yokla() {
  if (!anahtar || document.hidden || surukleme || bekleyen) return;
  const basla = performance.now();
  try {
    const [d, i] = await Promise.all([py("durum"), py("isiklar")]);
    if (bekleyen || surukleme || basla < sonEylem) return;      // yoklama sürerken kullanıcı bir şey yaptı: eski veri
    for (const [k, v] of Object.entries(d.tema || {})) document.documentElement.style.setProperty(k, v);
    gucAcik = d.guc;
    isik = i;
    ciz();
  } catch (e) { /* şerit ya da kod ekranı py içinde açıldı */ }
}

let tur = 0;
async function fanYokla() {
  try { fan = await py("fan"); fanCiz(); } catch (e) { /* aynı */ }
}

function baslat() {
  $("kod-ekran").hidden = true;
  $("ana").hidden = false;
  yokla().then(fanYokla);
}

// shortcut: yoklama, gecikme rahatsız ederse WebSocket
setInterval(() => {
  if (!anahtar) return;
  yokla();
  if (++tur % 5 === 0) fanYokla();      // bölüm gizliyken de: fan süreci ilk yanıtta boş olabilir
}, 2000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) yokla(); });

// QR'dan gelen adres: http://…/#123456 → kod kendiliğinden girilir; adres çubuğunda ve geçmişte kalmasın
const qrKod = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
if (/^\d{6}$/.test(qrKod)) $("kod").value = qrKod;
if (anahtar) baslat(); else { kodEkrani(); if ($("kod").value) $("esles").click(); }
