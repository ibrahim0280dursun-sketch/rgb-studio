// Temanın sayfaya uygulanması: programın penceresi (index.html) ve telefon kumandası (telefon/index.html) ortak kullanır.
// el() yükleyen sayfanındır (kopru.js / telefon.js).
"use strict";

// Temanın görünümü (Python: Kopru._gorunum): CSS değerleri, animasyon türleri, yazı tipi dosyası, arka plan.
function gorunumYaz(g) {
  temaYaz(g.tema);
  for (const k of ["ustune", "basinca", "cubuk", "surgu"]) document.body.dataset[k] = g[k];      // görünümleri ortak.css sonunda: body[data-ustune=...] ...
  if (g.font_dosya) fontYukle(g.font, g.font_dosya);
  arkaplanYaz(g.arkaplan, g.duvar);
}

function temaYaz(tema) {
  for (const [ad, deger] of Object.entries(tema)) document.documentElement.style.setProperty(ad, deger);
  document.querySelector("meta[name=theme-color]")?.setAttribute("content", tema["--zemin"].slice(0, 7));      // telefon tarayıcısının çubuğu
}

// Programa eklenmiş yazı tipi dosyasını sayfaya tanıtır (arayuz/fontlar/; bozuk dosyada Segoe UI kalır).
const yukluFontlar = new Set();
function fontYukle(ad, adres) {
  if (yukluFontlar.has(ad)) return;
  yukluFontlar.add(ad);
  const f = new FontFace(ad, `url("${adres}")`);
  document.fonts.add(f);
  f.load().catch(() => {});
}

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
const kipEkran = (ekranlar, i) => ekranlar[i] || `${i + 1}. ekran (takılı değil)`;
// Modun ne yaptığı, tek satır: "Işıklar kapalı · Ana ekran siyah · YouTube: 2. ekran"
// acikOto: açık olan otomatik özellikler (Kopru.kipler "oto")
function kipOzeti(k, ekranlar, acikOto) {
  const s = k.isik === "kapali" ? ["Işıklar kapalı"] : k.isik === "kisik" ? ["Işıklar kısık"] : k.isik === "ayni" ? [] : [k.isik.slice(5) + " şeması"];
  const boyali = k.duvar.map((r, i) => [r, i]).filter(([r, i]) => r && i < ekranlar.length);
  if (boyali.length > 1 && boyali.length === ekranlar.length && boyali.every(([r]) => r === "#000000")) s.push("Bütün ekranlar siyah");
  else s.push(...boyali.map(([r, i]) => `${kipEkran(ekranlar, i)} ${r === "#000000" ? "siyah" : "renkli"}`));
  s.push(...k.ac.map(x => `${x.ad}: ${kipEkran(ekranlar, x.ekran)}`));
  if (k.eq) s.push(`Ekolayzır: ${k.eq}`);
  const o = k.oto || {}, oto = [...(acikOto.includes("oto_program") && o.exe || []), ...(acikOto.includes("oto_saat") && o.bas ? [`${o.bas} - ${o.bit}`] : [])];
  if (oto.length) s.push("Otomatik: " + oto.join(", "));
  return s.join("  ·  ") || "Henüz bir şey seçilmedi";
}
