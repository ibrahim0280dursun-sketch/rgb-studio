// Kabuk: Python ile konuşma, menü, sayfa açma, ortak parçalar (pencere, kaydırıcı, renk listesi).
// Python tarafı: studio/kopru.py (yöntemler), studio/pencere.py (olaylar).
"use strict";

const sayfalar = {};        // her sayfa kendini buraya yazar: sayfalar.ses = { ac(kok), olay(ad, veri), kapat() }
let durumu = null;          // py("durum") cevabı
let acikSayfa = null;
const IKONLAR = { isiklar: "💡", modlar: "🎮", cihazlar: "🖥", tuslar: "⌨", ses: "🔊", fan: "🌀", sunucu: "🔌", tema: "🎨", duvar: "🖼", gorev: "🪟", sistem: "⚙" };

// Python'daki Kopru yöntemini çağırır: await py("ses_gizle", id, true)
function py(ad, ...args) { return window.pywebview.api[ad](...args); }

// Öğe oluşturur. Yazı her zaman düz metin olarak yazılır (cihaz adları HTML sayılmaz).
function el(etiket, sinif, yazi) {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  if (yazi != null) e.textContent = yazi;
  return e;
}

// Sayfadaki kart (başlık + içerik) ve açıklama yazısı
function kart(baslik, ...icerik) {
  const k = el("section", "kart");
  k.append(el("h2", null, baslik), ...icerik);
  return k;
}
const aciklama = (yazi, sinif) => el("p", "aciklama " + (sinif || ""), yazi);

// Özelliği anlatan yazı: Sistem > Özellikler'deki seçime göre yazı, "?" ya da gizli (stil.css: body[data-ipucu]).
// Hata, durum ve alan etiketi buraya girmez: onlar aciklama() ile yazılır ve hep görünür. HTML'de: class="aciklama not".
const ipucu = yazi => aciklama(yazi, "not");

// "?" yazının üstündeki en yakın başlığa eklenir, ayrı satır kaplamaz; aynı başlığın yazıları tek "?"de toplanır.
const BASLIK = "h2, h3, .baslik-alt, label.onay";
function soruBagla(yazi) {
  yazi.dataset.bagli = "1";
  let yer = null;
  for (let o = yazi; o && !yer && o.id !== "sayfa"; o = o.parentElement) {
    for (let k = o.previousElementSibling; k && !yer; k = k.previousElementSibling) if (k.matches(BASLIK)) yer = k;
  }
  let b = yer?.querySelector(":scope > .soru");
  if (!b) {
    b = el("button", "soru", "?");
    b.type = "button"; b.yazilar = [];
    b.addEventListener("pointerenter", () => soruAc(b));
    b.addEventListener("focus", () => { if (b.matches(":focus-visible")) soruAc(b); });      // yalnızca klavyeyle: pencereye dönünce kendiliğinden açılmasın
    b.addEventListener("pointerleave", soruKapat);
    b.addEventListener("blur", soruKapat);
    b.addEventListener("click", e => { e.preventDefault(); soruAc(b); });      // kutucuğun içindeyse onu değiştirmesin
    b.addEventListener("keydown", e => { if (e.key === "Escape" && soruAcik) { e.preventDefault(); e.stopPropagation(); soruKapat(); } });
    if (!yer) yazi.before(b);
    else if (yer.querySelector(":scope > .sag")) yer.querySelector(":scope > .sag").before(b);
    else yer.append(b);
  }
  b.yazilar.push(yazi);
  b.setAttribute("aria-label", "Açıklama: " + soruMetni(b));
}
const soruMetni = b => b.yazilar.filter(y => y.isConnected).map(y => y.dataset.soru || y.textContent).join("\n\n");
let soruAcik = null;
function soruAc(b) {
  const k = document.getElementById("soru-kutu");
  soruKapat();
  k.textContent = soruMetni(b);
  k.showPopover();
  soruAcik = b;
  const r = b.getBoundingClientRect(), alt = r.bottom + 6;
  k.style.left = Math.max(8, Math.min(r.left, innerWidth - k.offsetWidth - 8)) + "px";
  k.style.top = Math.max(8, alt + k.offsetHeight > innerHeight - 8 ? r.top - k.offsetHeight - 6 : alt) + "px";
}
function soruKapat() {
  if (soruAcik) document.getElementById("soru-kutu").hidePopover();
  soruAcik = null;
}
addEventListener("scroll", soruKapat, true);
new MutationObserver(() => {
  if (soruAcik && !soruAcik.isConnected) soruKapat();
  document.querySelectorAll(".not:not([data-bagli])").forEach(soruBagla);
}).observe(document.body, { childList: true, subtree: true });

function dugme(yazi, sinif, tikla) {
  const b = el("button", "dugme " + (sinif || ""), yazi);
  b.addEventListener("click", tikla);
  return b;
}

// Yan yana seçenek düğmeleri. liste: ["a", "b"] ya da [{k, ad}]; seçili olan vurgulu.
// Düğmeler satırı eşit paylaşır (stil.css: .dizi.esit); 6'dan çoksa dörderli satırlara bölünür.
function secenekler(liste, secili, tikla, sinif) {
  const d = el("div", "dizi esit");
  d.style.setProperty("--n", liste.length <= 6 ? liste.length : 4);
  for (const o of liste) {
    const k = o.k ?? o;
    d.append(dugme(o.ad ?? o, (sinif || "") + (k === secili ? " secili" : ""), () => tikla(k)));
  }
  return d;
}

function onayKutusu(yazi, acik, degis) {
  const l = el("label", "onay"), i = el("input");
  i.type = "checkbox";
  i.checked = !!acik;
  i.addEventListener("change", () => degis(i.checked));
  l.append(i, el("span", null, yazi));
  return l;
}

// Kaydırıcı satırı. yaz(değer) sağdaki yazıyı verir; degis sürüklerken, bitti bırakınca çağrılır.
function kaydirici(etiket, enAz, enCok, deger, yaz, degis, bitti) {
  const s = el("div", "kaydirici"), i = el("input"), d = el("span", "deger", yaz(deger));
  i.type = "range"; i.min = enAz; i.max = enCok; i.value = deger;
  dolu(i);
  i.addEventListener("input", () => { dolu(i); d.textContent = yaz(+i.value); degis && degis(+i.value); });
  i.addEventListener("change", () => bitti && bitti(+i.value));
  if (etiket) s.append(el("label", null, etiket));
  s.append(i, d);
  s.giris = i; s.yazi = d;
  return s;
}

// Kaydırıcının dolu kısmı (stil.css: --dolu)
function dolu(i) {
  const oran = (i.value - i.min) / ((i.max - i.min) || 1);
  i.style.setProperty("--dolu", oran * 100 + "%"); i.style.setProperty("--oran", oran);
}

// Renk karesi: tıklanınca renk seçici açılır; "Tamam" denince degis(#rrggbb).
function renkGirisi(deger, degis) {
  const c = el("button", "renk-kare");
  c.value = deger; c.style.background = deger; c.title = "Rengi değiştir";
  c.addEventListener("click", async () => {
    const yeni = await renkSec(c.value);
    if (yeni) { c.value = yeni; c.style.background = yeni; degis(yeni); }
  });
  return c;
}

const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) || 0);
const rgbHex = c => "#" + c.map(x => Math.round(x).toString(16).padStart(2, "0")).join("");
function rgbHsv([r, g, b]) {
  const mx = Math.max(r, g, b), d = mx - Math.min(r, g, b);
  const h = !d ? 0 : mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, mx ? d / mx : 0, mx / 255];
}
function hsvRgb(h, s, v) {
  const f = n => { const k = (n + h / 60) % 6; return 255 * (v - v * s * Math.max(0, Math.min(k, 4 - k, 1))); };
  return [f(5), f(3), f(1)];
}

// Renk seçici penceresi: doygunluk / parlaklık alanı, ton çubuğu, R G B; seçilen "#rrggbb", vazgeçilirse null.
// baslik verilirse (tema renkleri) şeffaflık da seçilir: tam görünür değilse "#rrggbbaa" döner.
function renkSec(ilk, baslik) {
  const p = pencereAc(baslik || "Renk seç"), kare = el("div", "rs-kare"), nokta = el("i"), ton = el("input", "rs-ton"), alt = el("div", "dizi rs-alt"), onizle = el("span", "damali rs-onizle"), boya = onizle.appendChild(el("i"));
  const kutular = ["R", "G", "B"].map(a => { const i = el("input"); i.type = "number"; i.min = 0; i.max = 255; i.title = a; return i; });
  let [h, s, v] = rgbHsv(hexRgb(ilk)), gorunur = ilk.length === 9 ? Math.round(parseInt(ilk.slice(7), 16) / 2.55) : 100;
  const sonuc = () => rgbHex(hsvRgb(h, s, v)) + (gorunur < 100 ? Math.round(gorunur * 2.55).toString(16).padStart(2, "0") : "");
  const yaz = () => {
    const c = hsvRgb(h, s, v);
    kare.style.setProperty("--ton", `hsl(${h} 100% 50%)`);
    nokta.style.left = s * 100 + "%"; nokta.style.top = (1 - v) * 100 + "%";
    boya.style.background = sonuc();
    ton.value = h;
    kutular.forEach((k, i) => { if (document.activeElement !== k) k.value = Math.round(c[i]); });
  };
  const al = c => { const t = h; [h, s, v] = rgbHsv(c); if (!s) h = t; yaz(); };      // gri renkte ton yerinde kalır
  const sur = e => {
    const r = kare.getBoundingClientRect(), oran = (x, n) => Math.max(0, Math.min(1, x / n));
    s = oran(e.clientX - r.left, r.width); v = 1 - oran(e.clientY - r.top, r.height);
    yaz();
  };
  kare.addEventListener("pointerdown", e => { kare.setPointerCapture(e.pointerId); sur(e); });
  kare.addEventListener("pointermove", e => { if (e.buttons & 1) sur(e); });
  ton.type = "range"; ton.min = 0; ton.max = 360;
  ton.addEventListener("input", () => { h = +ton.value; yaz(); });
  for (const k of kutular) k.addEventListener("input", () => al(kutular.map(x => Math.max(0, Math.min(255, +x.value || 0)))));
  kare.append(nokta);
  alt.append(onizle, ...kutular.flatMap((k, i) => [el("span", "bilgi", "RGB"[i]), k]));
  alt.append(Object.assign(dugme("💧", "kucuk", async () => { const r = await py("ekran_rengi"); if (r) al(hexRgb(r)); }), { title: "Ekrandan renk al (tıkla: seç, Esc: vazgeç)" }));
  p.govde.append(kare, ton, alt);
  if (baslik) p.govde.append(kaydirici("Görünürlük", 0, 100, gorunur, x => "%" + x, x => { gorunur = x; yaz(); }));
  p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme(baslik ? "Onayla" : "Tamam", "onay", () => p.kapat(sonuc())));
  yaz();
  return p.bitti;
}

// Renk listesi: tik (kullanılsın mı), renk, sil, ekle; sürükleyip bırakarak sıralanır. Her değişiklikte degis(liste).
function renkListesi(renkler, degis, sec = {}) {
  const kok = el("div", "renkler");
  let suruklenen = null;
  function ciz() {
    kok.replaceChildren();
    renkler.forEach((r, i) => {
      const k = el("div", "renk");
      k.draggable = true;
      k.title = "Sırayı değiştirmek için sürükle";
      k.addEventListener("dragstart", () => { suruklenen = i; });
      k.addEventListener("dragover", e => e.preventDefault());
      k.addEventListener("drop", e => {
        e.preventDefault();
        if (suruklenen === null || suruklenen === i) return;
        renkler.splice(i, 0, renkler.splice(suruklenen, 1)[0]);
        suruklenen = null; ciz(); degis(renkler);
      });
      if (sec.tik !== false) {
        const t = el("input");
        t.type = "checkbox"; t.checked = r.on;
        t.addEventListener("change", () => {
          r.on = t.checked;
          if (!renkler.some(x => x.on)) { renkler[0].on = true; ciz(); }      // en az bir renk açık kalır
          degis(renkler);
        });
        k.append(t);
      }
      k.append(renkGirisi(r.rgb, v => { r.rgb = v; degis(renkler); }));
      if (renkler.length > 1) k.append(dugme("✕", "kucuk", () => { renkler.splice(i, 1); ciz(); degis(renkler); }));
      kok.append(k);
    });
    kok.append(dugme(sec.ekle || "＋  Renk ekle", "kucuk", () => { renkler.push({ rgb: "#8b5cf6", on: true }); ciz(); degis(renkler); }));
  }
  ciz();
  return kok;
}

// Gizlenenler paneli (Cihazlar, Ses, Fan): başlığa basınca açılır / kapanır; satırlar onay kutulu,
// "Gizlemeyi kaldır" işaretlileri geri getirir. ogeler: [{id, ad, sag (isteğe bağlı öğe)}]; goster(idler).
const gizliDurum = {};      // panel anahtarı -> {acik, secili: Set}
function gizliPanel(kok, anahtar, baslik, ogeler, goster, bosYazi) {
  const d = gizliDurum[anahtar] || (gizliDurum[anahtar] = { acik: false, secili: new Set() });
  const idler = ogeler.map(o => o.id);
  for (const id of [...d.secili]) if (!idler.includes(id)) d.secili.delete(id);
  const ciz = () => {
    const bas = el("button", "ac-kapa", `${d.acik ? "▾" : "▸"}  ${baslik} (${ogeler.length})`);
    bas.addEventListener("click", () => { d.acik = !d.acik; ciz(); });
    kok.replaceChildren(bas);
    kok.classList.add("gizli-panel");
    kok.classList.toggle("acik", d.acik);
    if (!d.acik) return;
    if (!ogeler.length) { kok.append(el("div", "bos", bosYazi || "Gizlenen yok.")); return; }
    const ust = el("div", "dizi");
    ust.append(dugme("Tümünü seç", "kucuk", () => { idler.forEach(i => d.secili.add(i)); ciz(); }),
      dugme("Hiçbiri", "kucuk", () => { d.secili.clear(); ciz(); }),
      dugme(`👁  Gizlemeyi kaldır (${d.secili.size})`, "kucuk onay" + (d.secili.size ? "" : " soluk"), () => {
        const l = [...d.secili];
        if (!l.length) return;
        d.secili.clear();
        goster(l);
      }));
    kok.append(ust);
    for (const o of ogeler) {
      const s = el("label", "satir"), t = el("input");
      t.type = "checkbox"; t.className = "kutu-buyuk"; t.checked = d.secili.has(o.id);
      t.addEventListener("change", () => { if (t.checked) d.secili.add(o.id); else d.secili.delete(o.id); ciz(); });
      s.append(t, el("span", "ad soluk", o.ad));
      if (o.sag) s.append(o.sag);
      kok.append(s);
    }
  };
  ciz();
}

// ---- Pencereler ----
// p = pencereAc("Başlık"); p.govde ve p.alt doldurulur; p.kapat(sonuç); await p.bitti (Esc: null).
function pencereAc(baslik, genis) {
  const d = el("dialog", "pencere" + (genis ? " genis" : ""));
  const govde = el("div", "govde"), alt = el("div", "alt");
  d.append(el("h3", null, baslik), govde, alt);
  document.body.append(d);
  let coz;
  const bitti = new Promise(r => { coz = r; });
  const kapat = s => { if (!d.isConnected) return; d.close(); d.remove(); coz(s); };
  d.addEventListener("cancel", e => { e.preventDefault(); kapat(null); });
  d.showModal();
  return { d, govde, alt, kapat, bitti };
}

function bilgi(metin, baslik) {
  const p = pencereAc(baslik || "RGB Studio");
  p.govde.append(el("p", "metin", metin));
  p.alt.append(dugme("Tamam", "onay", () => p.kapat(true)));
  return p.bitti;
}

async function onayla(metin, evet, tehlikeli, hayir) {
  const p = pencereAc("RGB Studio");
  p.govde.append(el("p", "metin", metin));
  p.alt.append(dugme(hayir || "Vazgeç", "", () => p.kapat(false)), dugme(evet || "Evet", tehlikeli ? "tehlike" : "onay", () => p.kapat(true)));
  return !!(await p.bitti);
}

async function sor(baslik, deger) {
  const p = pencereAc(baslik), g = el("input");
  g.type = "text"; g.value = deger || "";
  g.addEventListener("keydown", e => { if (e.key === "Enter") p.kapat(g.value.trim()); });
  p.govde.append(g);
  p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => p.kapat(g.value.trim())));
  g.select();
  return (await p.bitti) || null;
}

// Sağ tuş menüsü. ogeler: [yazı, işlev] | [yazı, null] (soluk) | [yazı, [alt öğeler]] | null (çizgi) | "BÖLÜM BAŞLIĞI"
function menuAc(x, y, ogeler) {
  const eski = document.querySelector(".acilir");
  if (eski) eski.remove();
  const m = el("div", "acilir");
  const kapat = () => { m.remove(); removeEventListener("mousedown", dis, true); removeEventListener("keydown", tus, true); };
  const dis = e => { if (!m.contains(e.target)) kapat(); };
  const tus = e => { if (e.key === "Escape") { e.stopPropagation(); kapat(); } };
  const yerlestir = () => {         // pencereden taşmasın
    m.style.left = Math.max(4, Math.min(x, innerWidth - m.offsetWidth - 4)) + "px";
    m.style.top = Math.max(4, Math.min(y, innerHeight - m.offsetHeight - 4)) + "px";
  };
  const doldur = liste => m.replaceChildren(...liste.map(o => {
    if (o === null) return el("hr");
    if (typeof o === "string") return el("div", "bolum", o);
    const [yazi, is] = o, alt = Array.isArray(is), b = el("button", is ? null : "pasif", yazi + (alt ? "    ›" : ""));
    b.addEventListener("click", () => { if (alt) { doldur(is); yerlestir(); } else { kapat(); is(); } });
    return b;
  }));
  doldur(ogeler);
  document.body.append(m);
  yerlestir();
  addEventListener("mousedown", dis, true);
  addEventListener("keydown", tus, true);
}

// Python {hata: "..."} döndürdüyse gösterir ve true döner.
function hataVarsa(v) {
  if (v && v.hata) { bilgi(v.hata); return true; }
  return false;
}

// Sürüm notları: güncellemeden sonra "yenilikler", yeni sürüm bulununca "Güncelle" düğmesiyle.
async function surumNotu(v) {
  const p = pencereAc(v.yeni ? `Yeni sürüm bulundu: ${v.surum}  (şu an ${durumu.surum})` : `RGB Studio ${v.surum} sürümüne güncellendi. Yenilikler:`, true);
  const satirlar = String(v.notlar || "Not yazılmamış.").split("\n").map(s => {
    s = s.trim();
    return /^[-*] /.test(s) ? "•  " + s.slice(2) : s.replace(/#/g, "").trim();
  });
  p.govde.append(el("p", "metin", satirlar.join("\n").trim()));
  if (v.yeni) p.alt.append(dugme("Sonra", "tehlike", () => p.kapat(false)), dugme("Güncelle ve yeniden başlat", "onay", () => p.kapat(true)));
  else p.alt.append(dugme("Tamam", "onay", () => p.kapat(false)));
  if (await p.bitti && (!sayfalar.duvar?.kirli() || await onayla("Duvar kağıdı sayfasında kaydedilmemiş değişiklikler var, güncelleyince kaybolur. Devam edilsin mi?", "Güncelle", true))) py("guncelle");
}

// Python'dan gelen olaylar (pencere.py çağırır)
window.olay = async (ad, veri) => {
  if (ad === "durum") durumYaz(veri.metin, veri.durum);
  else if (ad === "guc") gucYaz(veri);
  else if (ad === "hata") bilgi(veri);
  else if (ad === "gorunum") { if (!sayfalar.tema?.taslak()) gorunumYaz(await py("tema_onizle", null)); }      // renk uyumu: duvar kağıdı değişti
  else if (ad === "surum_notu") surumNotu(veri);
  else if (ad === "konum_sor") {
    await bilgi("OpenRGB.exe bulunamadı. Sunucu sayfasındaki 'Konumu değiştir' ile OpenRGB.exe dosyasını seç; konumu kaydedilir ve bir daha sorulmaz.");
    sayfaAc("sunucu");
  } else if (ad === "paketler") {
    if (!veri.tamam) bilgi("Kurulum başarısız oldu:\n\n" + veri.cikti);
    else if (await onayla("Paketler kuruldu. Program yeniden başlatılsın mı?")) py("yeniden_baslat");
  }
  const s = sayfalar[acikSayfa];
  if (s && s.olay) s.olay(ad, veri);
};

function durumYaz(metin, tur) {
  const d = document.getElementById("durum");
  d.replaceChildren(el("span", null, "●"), el("span", "ad", "  " + metin));
  d.title = metin;
  d.className = "durum " + (tur || "");
}

function gucYaz(acik) {
  durumu.guc = acik;
  const b = document.getElementById("guc");
  b.replaceChildren(el("span", null, "⏻"), el("span", "ad", acik ? "  Işıklar açık" : "  Işıklar kapalı"));
  b.title = acik ? "Işıklar açık" : "Işıklar kapalı";
  b.classList.toggle("kapali", !acik);
}

function reklamKarti(i) {
  const r = durumu.reklam[i], k = el("div", "reklam");
  k.append(el("div", "etiket", "REKLAM · TEST"), el("b", null, r.baslik), el("div", "aciklama", r.yazi));
  const b = dugme("Aç", "kucuk", () => py("reklam_ac", i));
  b.style.display = "inline-block"; b.style.marginTop = "6px";
  k.append(b);
  return k;
}

async function sayfaAc(id) {
  const eski = sayfalar[acikSayfa];
  if (eski && eski.ayril && !(await eski.ayril())) return;        // kaydedilmemiş değişiklik: kullanıcı sayfada kaldı
  if (eski && eski.kapat) eski.kapat();
  acikSayfa = id;
  for (const b of document.querySelectorAll(".menu-oge")) b.classList.toggle("secili", b.dataset.id === id);
  const kok = document.getElementById("sayfa");
  kok.innerHTML = await (await fetch(`sayfalar/${id}.html`)).text();     // kendi dosyamız
  if (durumu.reklam.length) kok.append(reklamKarti(0));
  if (!sayfalar[id]) {
    await new Promise((tamam, hata) => {
      const s = document.createElement("script");
      s.src = `sayfalar/${id}.js`;
      s.onload = tamam;
      s.onerror = hata;
      document.head.append(s);
    });
  }
  if (acikSayfa === id) sayfalar[id].ac(kok);
}

// Sol menü; özellik açılıp kapanınca yeniden kurulur
function menuKur() {
  document.getElementById("menu-liste").replaceChildren(...durumu.sayfalar.map(p => {
    const b = el("button", "menu-oge" + (p.id === acikSayfa ? " secili" : ""));
    b.title = p.ad;
    b.append(el("span", "ikon", IKONLAR[p.id] || "•"), el("span", "ad", p.ad));
    b.dataset.id = p.id;
    b.addEventListener("click", () => sayfaAc(p.id));
    return b;
  }));
}
// Kapatılan özellikler, menü ve Wallpaper Engine bilgisi Python'dan yeniden okunur
async function ozellikYenile() {
  const { sayfalar: s, kapali, we, we_tema } = await py("durum");
  Object.assign(durumu, { sayfalar: s, kapali, we, we_tema });
  menuKur();
}

// ---- PawnIO sürücüsü (Python: pawnio_*; pawnio.py) ----
// is: kurulumu başlatan söz (pawnio_kur ya da pawnio_yanit)
async function pawnioKur(is) {
  const p = pencereAc("PawnIO");
  p.govde.append(el("p", "metin", "Kuruluyor… Birkaç dakika sürebilir. Windows izin sorarsa \"Evet\" de."));
  let v;
  try { v = await is; } catch (e) { v = { hata: "Kurulum tamamlanamadı: " + (e.message || e) }; }
  p.kapat();
  if (v.hata) {
    const h = pencereAc("PawnIO");
    h.govde.append(el("p", "metin", v.hata));
    h.alt.append(dugme("Kapat", "", () => h.kapat()), dugme("İndirme sayfasını aç", "onay", () => { py("pawnio_sayfa"); h.kapat(); }));
    await h.bitti;
  } else if (v.kuruldu) {
    await bilgi(v.yeniden ? "PawnIO kuruldu. Çalışması için bilgisayarı yeniden başlat."
      : "PawnIO kuruldu. Işıklar ya da fanlar birazdan görünmezse bilgisayarı yeniden başlat.", "PawnIO");
  }
}
const pawnioDugmesi = sonra => {
  const b = dugme("⬇  PawnIO'yu kur", "kucuk", async () => { await pawnioKur(py("pawnio_kur")); sonra(); });
  b.dataset.pawnio = "";
  return b;
};
// Açılışta: sürücü yoksa bir kez, sonra yalnızca RAM değişince. "Sonra sor" / Esc: sonraki açılışta yeniden sorulur
async function pawnioSor() {
  const tur = await py("pawnio_sor");
  if (!tur) return;
  const secili = tur === "ilk" ? await py("pawnio_secili") : [];
  const p = pencereAc(tur === "ilk" ? "Bilgisayarında hangileri var?" : "RAM'in değişmiş"), sec = [];
  if (tur === "ilk") {
    for (const ad of ["Işıklı RAM", "Anakart ışıkları ya da anakarta takılı ışıklı fanlar", "Fan hızlarını buradan ayarlamak istiyorum"]) {
      const k = onayKutusu(ad, secili[sec.length], () => {});
      sec.push(k.querySelector("input"));
      p.govde.append(k);
    }
    p.govde.append(aciklama("Bunlar için PawnIO adlı küçük, ücretsiz bir sürücü kurulur. Hiçbirini seçmezsen kurulmaz. Seçmediğin RAM ve fan özellikleri kapalı başlar; hepsini sonradan Sistem > Özellikler'den açabilirsin."));
    p.alt.append(dugme("Sonra sor", "", () => p.kapat(null)), dugme("Devam et", "onay", () => p.kapat(sec.map(i => i.checked))));
  } else {
    p.govde.append(el("p", "metin", "Yeni RAM'in ışıklı mı? Işıklıysa ve kurulu değilse PawnIO sürücüsü kurulur."));
    p.alt.append(dugme("Sonra sor", "", () => p.kapat(null)), dugme("Işıksız", "", () => p.kapat([false])), dugme("Işıklı", "onay", () => p.kapat([true])));
  }
  const y = await p.bitti;
  if (!y) return;
  const is = py("pawnio_yanit", ...y);
  if (y.some(Boolean)) await pawnioKur(is);
  const { uyari } = await is.catch(() => ({}));
  if (uyari) await bilgi(uyari);
  await ozellikYenile();
  if (["sistem", "fan"].includes(acikSayfa)) sayfaAc(acikSayfa);
}

window.addEventListener("pywebviewready", async () => {
  durumu = await py("durum");
  gorunumYaz(durumu);
  document.getElementById("logo-ikon").src = durumu.ikon;
  document.body.classList.toggle("dar", durumu.menu_dar);
  document.getElementById("menu-dar").addEventListener("click", () => py("ayar", "menu_dar", document.body.classList.toggle("dar")));
  document.getElementById("surum").textContent = "Sürüm " + durumu.surum;
  document.body.dataset.ipucu = durumu.ipucu;
  menuKur();
  if (durumu.reklam.length > 1) document.getElementById("menu-reklam").append(reklamKarti(1));
  document.getElementById("guc").addEventListener("click", async () => gucYaz(await py("guc", !durumu.guc)));
  gucYaz(durumu.guc);
  if (!document.getElementById("durum").textContent) durumYaz(durumu.durum[0], durumu.durum[1]);   // bu arada gelen olay daha yenidir
  await sayfaAc(durumu.sayfa);
  await pawnioSor();
  if (durumu.we_sor) {                              // Wallpaper Engine sonradan kuruldu
    await py("we_yanit", await onayla("Wallpaper Engine bulundu. Duvar kağıdı sayfası menüde görünsün mü?\n\nSonradan Sistem > Özellikler'den değiştirebilirsin.", "Görünsün", false, "Görünmesin"));
    ozellikYenile();
  }
});
