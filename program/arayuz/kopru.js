// Kabuk: Python ile konuşma, menü, sayfa açma. Python tarafı: studio/kopru.py (yöntemler), studio/pencere.py (olaylar).
"use strict";

const sayfalar = {};        // her sayfa kendini buraya yazar: sayfalar.ses = { ac(kok), olay(ad, veri) }
let durumu = null;          // py("durum") cevabı
let acikSayfa = null;

// Python'daki Kopru yöntemini çağırır: await py("ses_gizle", id, true)
function py(ad, ...args) { return window.pywebview.api[ad](...args); }

// Öğe oluşturur. Yazı her zaman düz metin olarak yazılır (cihaz adları HTML sayılmaz).
function el(etiket, sinif, yazi) {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  if (yazi != null) e.textContent = yazi;
  return e;
}

function dugme(yazi, sinif, tikla) {
  const b = el("button", "dugme " + (sinif || ""), yazi);
  b.addEventListener("click", tikla);
  return b;
}

// Python'dan gelen olaylar (pencere.py çağırır)
window.olay = (ad, veri) => {
  if (ad === "durum") durumYaz(veri.metin, veri.durum);
  else if (ad === "guc") gucYaz(veri);
  const s = sayfalar[acikSayfa];
  if (s && s.olay) s.olay(ad, veri);
};

function durumYaz(metin, tur) {
  const d = document.getElementById("durum");
  d.textContent = metin;
  d.className = "durum " + (tur || "");
}

function gucYaz(acik) {
  durumu.guc = acik;
  const b = document.getElementById("guc");
  b.textContent = acik ? "Işıklar açık" : "Işıklar kapalı";
  b.classList.toggle("kapali", !acik);
}

async function sayfaAc(id) {
  acikSayfa = id;
  for (const b of document.querySelectorAll(".menu-oge")) b.classList.toggle("secili", b.dataset.id === id);
  const kok = document.getElementById("sayfa");
  kok.replaceChildren();
  const bilgi = durumu.sayfalar.find(p => p.id === id);
  if (!bilgi.hazir) {
    const k = el("section", "kart");
    k.append(el("h2", null, bilgi.ad), el("p", null, "Bu sayfa henüz eski arayüzde."),
             el("p", "aciklama", "Yeni arayüz deneme aşamasında; sayfalar sırayla taşınıyor."));
    const b = dugme("Eski arayüze dön", "ana", () => py("eski_arayuz"));
    b.style.marginTop = "14px";
    b.style.display = "inline-block";
    k.append(b);
    kok.append(k);
    return;
  }
  kok.innerHTML = await (await fetch(`sayfalar/${id}.html`)).text();     // kendi dosyamız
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

window.addEventListener("pywebviewready", async () => {
  durumu = await py("durum");
  for (const [ad, deger] of Object.entries(durumu.tema)) document.documentElement.style.setProperty(ad, deger);
  document.getElementById("surum").textContent = "Sürüm " + durumu.surum + " · yeni arayüz (deneme)";
  const liste = document.getElementById("menu-liste");
  for (const p of durumu.sayfalar) {
    const b = el("button", "menu-oge", p.ad);
    b.dataset.id = p.id;
    b.addEventListener("click", () => sayfaAc(p.id));
    liste.append(b);
  }
  document.getElementById("guc").addEventListener("click", async () => gucYaz(await py("guc", !durumu.guc)));
  gucYaz(durumu.guc);
  sayfaAc(durumu.sayfa);
});
