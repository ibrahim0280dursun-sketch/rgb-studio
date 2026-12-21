// Temanın sayfaya uygulanması: programın penceresi (index.html) ve telefon kumandası (telefon/index.html) ortak kullanır.
// el() yükleyen sayfanındır (kopru.js / telefon.js).
"use strict";

// Temanın görünümü (Python: Kopru._gorunum): CSS değerleri, animasyon türleri, yazı tipi dosyası, arka plan.
function gorunumYaz(g) {
  temaYaz(g.tema);
  for (const k of ["ustune", "basinca", "cubuk", "surgu"]) document.body.dataset[k] = g[k];      // görünümleri stil.css sonunda: body[data-ustune=...] ...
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

// Hareketli arka plan (Tema sayfası): görünümü stil.css sonunda, body[data-arkaplan=...]
// "we": Wallpaper Engine'den seçilen duvar kağıdı (Python: _duvar); video oynar, scene'in yalnızca önizleme resmi var.
function arkaplanYaz(ad, duvar) {
  document.body.dataset.arkaplan = ad;
  const eski = document.getElementById("we-arka"), adres = ad === "we" && duvar ? duvar.dosya || duvar.onizleme : "";
  if (eski && eski.getAttribute("src") === adres) return;            // aynı duvar kağıdı: video baştan başlamasın
  eski?.remove();
  if (!adres) return;
  const e = el(duvar.dosya ? "video" : "img");
  e.id = "we-arka";
  if (duvar.dosya) { e.poster = duvar.onizleme || ""; e.muted = e.loop = e.playsInline = true; e.autoplay = !matchMedia("(prefers-reduced-motion: reduce)").matches; }
  else e.alt = "";
  e.src = adres;
  document.body.prepend(e);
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
