// Kabuk: Python ile konuşma, menü, sayfa açma, ortak parçalar (pencere, kaydırıcı, renk listesi). "?", kapanan paneller ve arama: ortak.js.
// Python tarafı: studio/kopru.py (yöntemler), studio/pencere.py (olaylar).
"use strict";

const sayfalar = {};        // her sayfa kendini buraya yazar: sayfalar.ses = { ac(kok), olay(ad, veri), kapat() }
let durumu = null;          // py("durum") cevabı
let acikSayfa = null;
// Menü simgeleri: 24×24 çizgi (SVG yolu), rengi yazıdan gelir (ortak.css: .ikon svg)
const IKONLAR = {
  isiklar: "M9 18h6M10 21h4M8.5 15c0-2-2.5-3-2.5-6.5a6 6 0 0 1 12 0c0 3.5-2.5 4.5-2.5 6.5z",
  modlar: "M7 7h10a5 5 0 0 1 5 5.5c0 3-1 5.5-3 5.5-1.7 0-2.3-2.5-4-2.5H9C7.3 15.5 6.7 18 5 18c-2 0-3-2.5-3-5.5A5 5 0 0 1 7 7M8 9.5v4M6 11.5h4M15.5 10h.01M18 12.5h.01",
  cihazlar: "M3 4h18v12H3zM8 20h8M12 16v4",
  tuslar: "M2.5 6h19v12h-19zM6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10",
  ses: "M4 9.5v5h3.5L12 19V5L7.5 9.5zM15.5 9a4 4 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11",
  fan: "M12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3M12 10.5C9.5 8 9.5 3 13 3s4 4.5-.2 7.700M13.3 12.700c3.4-.9 7.7 1.6 6 4.600s-5.9 1.2-6.6-3.800M10.7 12.700c-.9 3.4-5.2 5.9-7 2.900s2-5.7 6.8-3.8",
  sunucu: "M4 4h16v7H4zM4 13h16v7H4zM8 7.5h.01M8 16.5h.01M12 7.5h4M12 16.5h4",
  tema: "M12 3a9 9 0 0 0 0 18c1.6 0 2-1 1.6-2.1-.5-1.4.3-2.4 1.7-2.400H17a4 4 0 0 0 4-4C21 7 17 3 12 3M7.5 12h.01M9.5 7.5h.01M14.5 7.5h.01",
  duvar: "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 5M15.5 9h.01",
  gorev: "M3 4h18v16H3zM3 16h18M6.5 18h.01M9.5 18h.01",
  telefon: "M7 2.5h10v19H7zM11 18.5h2",
  sistem: "M4 7h9M19 7h1M4 17h1M11 17h9M16 4.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5M8 14.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5",
};

// Aramada (Ctrl+K) çıkanlar: [sayfa, panel, eş anlamlılar, kapatılınca aramadan da çıkan özellik]. Panel "": sayfanın kendisi. Denetleyen: testler/ortak_test.py
const ARAMA = [
  ["modlar", "", "oyun sinema kip uygulama aç duvar kağıdı otomatik saat zamanlama gece kısık"],
  ["isiklar", "", "renk palet efekt parlaklık hız yoğunluk oluştur katman efekt atölyesi paylaşım kodu şablon yerleşim grup şema tepki kısayol caps lock kilit tuşu şarkı müzik bildirim discord whatsapp oyun cs2 counter-strike can ölüm bomba sıcaklık ısı uyarısı"],
  ["ses", "Otomatik geçiş", "kulaklık hoparlör çıkış"],
  ["ses", "Ses çıkışları (öncelik sırası)", "kulaklık hoparlör varsayılan cihaz"],
  ["ses", "Kulaklık pili uyarısı", "arctis nova şarj batarya düşük"],
  ["ses", "Ekolayzır", "eq bas tiz bant hazır ayar vokal oyun film gece ses gücü yükselt"],
  ["ses", "Uygulama sesleri", "ses düzeyi karıştırıcı sessiz kıs"],
  ["ses", "", "ses düzeyi"],
  ["fan", "", "soğutma"],
  ["fan", "Sıcaklıklar", "derece cpu gpu işlemci ekran kartı"],
  ["fan", "Bilgi", "hub bios yardım"],
  ["fan", "Fanlar", "hız devir rpm eğri"],
  ["cihazlar", "", "klavye fare ram anakart gizle ad led sayısı"],
  ["cihazlar", "Ekran parlaklığı", "monitör ışık kıs ddc", "parlaklik"],
  ["cihazlar", "WLED şeritleri", "led ağ wifi ip ekle", "wled"],
  ["tuslar", "", "klavye fare dpi"],
  ["tuslar", "Tuş atamaları", "makro profil dpi klavye düzeni"],
  ["sunucu", "", "openrgb bağlantı"],
  ["sunucu", "Durum", "openrgb bağlantı yeniden başlat"],
  ["sunucu", "Işık önceliği ve çakışan programlar", "rgb fusion steelseries çakışma"],
  ["sunucu", "Başlatma", "openrgb görünmez mod"],
  ["sunucu", "OpenRGB konumu", "klasör yol exe"],
  ["sunucu", "OpenRGB'nin bulduğu cihazlar", "liste"],
  ["sunucu", "OpenRGB neden ayrı bir program", "yardım bilgi"],
  ["duvar", "", "wallpaper engine arka plan masaüstü saat"],
  ["gorev", "", "taskbar"],
  ["gorev", "Windows görev çubuğu", "saydam bulanık taskbar translucenttb"],
  ["gorev", "Duruma göre görünüm", "başlat menüsü büyütülmüş pencere"],
  ["gorev", "Yok sayılan pencereler", "istisna"],
  ["gorev", "Lisans", "translucenttb"],
  ["tema", "", "görünüm"],
  ["tema", "Temalar", "açık koyu karanlık aydınlık görünüm içe dışa aktar"],
  ["tema", "Seçili tema", "görünüm"],
  ["tema", "Renkler", "vurgu zemin"],
  ["tema", "Başlıklar", "yazı tipi, font, büyüklük, kalınlık, italik"],
  ["tema", "Yazılar", "yazı tipi, font, büyüklük, kalınlık, italik"],
  ["tema", "Kart tasarımı", "panel cam fütüristik minimal neon çizim"],
  ["tema", "Başlık tasarımı", "yeri solda ortada sağda çizim"],
  ["tema", "Köşeler", "yuvarlak çerçeve"],
  ["tema", "Üzerine gelince", "düğme animasyonları hareket parlama"],
  ["tema", "Tıklayınca", "düğme animasyonları hareket koyulaşma"],
  ["tema", "Dene", "örnek düğme"],
  ["tema", "Kendi düğmelerim", "html css buton tasarım ekle uiverse"],
  ["tema", "Yatay kaydırıcılar", "yüzde çubuk tasarım ekle html css"],
  ["tema", "Dikey kaydırıcılar", "kaydırma çubuğu ekolayzır tasarım ekle html css"],
  ["tema", "Animasyonlar", "geçiş, hareket, efekt, açılış, kapanış, solma, fade, hız eğrisi, süre"],
  ["tema", "Sayfaya özel geçişler", "animasyon, sayfa geçişi"],
  ["tema", "Arka plan", "aurora spektrum wallpaper engine"],
  ["telefon", "", "mobil android kumanda"],
  ["telefon", "Telefondan kontrol", "mobil qr android kumanda uzaktan ev dışı fare klavye uyut"],
  ["telefon", "Telefondan açılacak programlar", "exe oyun uygulama ekle taşınabilir occt"],
  ["telefon", "Telefon kamerası", "webcam discord görüntü yayın"],
  ["telefon", "Ek ekran", "ikinci monitör telefon tablet sanal"],
  ["sistem", "", "ayarlar"],
  ["sistem", "Özellikler", "kapat aç menü pawnio sürücü ram bilgisayar başında yokken"],
  ["sistem", "Bilgisayar başında yokken", "ışık kıs söndür kilit boşta süre uzakta", "yokluk"],
  ["sistem", "Görünüm: açıklamalar", "soru işareti yardım yazı ipucu"],
  ["sistem", "Başlangıç", "otomatik başlat windows tepsi güncelleme sürüm notları"],
  ["sistem", "Kısayol", "ikon simge masaüstü"],
  ["sistem", "Kare hızı", "fps performans hız"],
  ["sistem", "Paketler", "python eksik kur"],
  ["sistem", "Sistem simgesi menüsü", "tepsi sağ tık"],
  ["sistem", "Yedek", "yedekle geri yükle ayarları taşı dışa aktar içe aktar"],
  ["sistem", "Sıfırlama", "fabrika ayarları sil kaldır programı kaldır"],
  ["sistem", "Geliştirici", "reklam test"],
  ["sistem", "Hesap ve destek", "giriş bağış anahtar", "taslak"],
];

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

function dugme(yazi, sinif, tikla) {
  const b = el("button", "dugme " + (sinif || ""), yazi);
  b.addEventListener("click", tikla);
  return b;
}

// Yan yana seçenek düğmeleri. liste: ["a", "b"] ya da [{k, ad}]; seçili olan vurgulu.
// Düğmeler satırı eşit paylaşır (ortak.css: .dizi.esit); 6'dan çoksa dörderli satırlara bölünür.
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

// Sürüklerken aynı anda tek istek gider (köprü her çağrıyı ayrı iş parçacığında çalıştırır); son değer kaçmaz
function tekTek(gonder) {
  let bekleyen = null, suren = null;
  return x => {
    bekleyen = x;
    return suren ??= (async () => {
      while (bekleyen !== null) { const d = bekleyen; bekleyen = null; await gonder(d); }
      suren = null;
    })();
  };
}

// Kaydırıcının dolu kısmı (ortak.css: --dolu)
function dolu(i) {
  const oran = (i.value - i.min) / ((i.max - i.min) || 1);
  i.style.setProperty("--dolu", oran * 100 + "%"); i.style.setProperty("--oran", oran);
}

// Işık rengi karesi: tıklanınca renk seçici açılır; "Tamam" denince degis(#rrggbb): görünürlük parlaklık olur (isikRengi).
function renkGirisi(deger, degis, canli) {
  const c = el("button", "renk-kare");
  c.value = deger; c.style.background = deger; c.title = "Rengi değiştir";
  c.addEventListener("click", async () => {
    const yeni = isikRengi(await renkSec(c.value, null, canli));
    if (canli && !yeni) canli(null);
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

// Renk seçici penceresi: doygunluk / parlaklık alanı, ton çubuğu, R G B, hex kodu, görünürlük; seçilen "#rrggbb", tam görünür değilse "#rrggbbaa", vazgeçilirse null.
// canli(renk): seçerken her değişiklikte.
function renkSec(ilk, baslik, canli) {
  const p = pencereAc(baslik || "Renk seç"), kare = el("div", "rs-kare"), nokta = el("i"), ton = el("input", "rs-ton"), alt = el("div", "dizi rs-alt"), onizle = el("span", "damali rs-onizle"), boya = onizle.appendChild(el("i"));
  const kutular = ["R", "G", "B"].map(a => { const i = el("input"); i.type = "number"; i.min = 0; i.max = 255; i.title = a; return i; });
  const hexSatir = el("div", "kaydirici"), hex = el("input");
  let [h, s, v] = rgbHsv(hexRgb(ilk)), a = parseInt(ilk.slice(7) || "ff", 16);      // a: görünürlük, 0-255 (yazılan kod yüzdeye yuvarlanmasın)
  const sonuc = () => rgbHex(hsvRgb(h, s, v)) + (a < 255 ? rgbHex([a]).slice(1) : "");
  const yaz = () => {
    const c = hsvRgb(h, s, v);
    kare.style.setProperty("--ton", `hsl(${h} 100% 50%)`);
    nokta.style.left = s * 100 + "%"; nokta.style.top = (1 - v) * 100 + "%";
    boya.style.background = sonuc();
    if (canli) canli(sonuc());
    ton.value = h;
    kutular.forEach((k, i) => { if (document.activeElement !== k) k.value = Math.round(c[i]); });
    if (document.activeElement !== hex) hex.value = sonuc();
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
  const gorunurluk = kaydirici("Görünürlük", 0, 100, Math.round(a / 2.55), x => "%" + x, x => { a = x * 255 / 100; yaz(); });
  hex.type = "text"; hex.title = "Hex kodu"; hex.spellcheck = false; hex.style.flex = 1;
  hex.addEventListener("input", () => {
    const c = hexOku(hex.value);
    if (!c) return;
    const g = parseInt(c.slice(7) || "ff", 16);
    gorunurluk.giris.value = g / 2.55; gorunurluk.giris.dispatchEvent(new Event("input"));
    a = g; al(hexRgb(c));
  });
  hex.addEventListener("blur", yaz);      // yarım kalan kod seçili renge döner
  hexSatir.append(el("label", null, "Hex kodu"), hex);
  kare.append(nokta);
  alt.append(onizle, ...kutular.flatMap((k, i) => [el("span", "bilgi", "RGB"[i]), k]));
  alt.append(Object.assign(dugme("💧", "kucuk", async () => { const r = await py("ekran_rengi"); if (r) al(hexRgb(r)); }), { title: "Ekrandan renk al (tıkla: seç, Esc: vazgeç)" }));
  p.govde.append(kare, ton, alt, hexSatir, gorunurluk);
  p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme(baslik ? "Onayla" : "Tamam", "onay", () => p.kapat(sonuc())));
  yaz();
  return p.bitti;
}

// Renk listesi: her renk tek kutu; ✓ (kullanılsın mı), üzerine gelince ✕, ekle; sürükleyip bırakarak sıralanır. Her değişiklikte degis(liste).
// sec: tik (✓ olsun mu), ekle (düğmenin yazısı), azami (en çok kaç renk), sor (eklerken renk seçtir), canli(liste): seçerken, vazgeçilince null.
function renkListesi(renkler, degis, sec = {}) {
  const kok = el("div", "renkler");
  let suruklenen = null;
  const dene = i => sec.canli && (rgb => sec.canli(rgb && Object.assign([...renkler], { [i]: { rgb: isikRengi(rgb), on: true } })));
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
        t.type = "checkbox"; t.checked = r.on; t.className = "renk-tik"; t.title = "Bu renk kullanılsın";
        t.addEventListener("change", () => {
          r.on = t.checked;
          if (!renkler.some(x => x.on)) { renkler[0].on = true; ciz(); }      // en az bir renk açık kalır
          degis(renkler);
        });
        k.append(t);
      }
      k.append(renkGirisi(r.rgb, v => { r.rgb = v; degis(renkler); }, dene(i)));
      if (renkler.length > 1) {
        const sil = el("button", "renk-sil", "✕");
        sil.title = "Rengi sil";
        sil.addEventListener("click", () => { renkler.splice(i, 1); ciz(); degis(renkler); });
        k.append(sil);
      }
      kok.append(k);
    });
    if (renkler.length >= sec.azami) return;
    kok.append(dugme(sec.ekle || "＋  Renk ekle", "kucuk", async () => {
      const canli = dene(renkler.length), rgb = sec.sor ? isikRengi(await renkSec("#8b5cf6", null, canli)) : "#8b5cf6";
      if (!rgb) { if (canli) canli(null); return; }
      renkler.push({ rgb, on: true }); ciz(); degis(renkler);
    }));
  }
  ciz();
  return kok;
}

// Eylem düğmeleri satırı eşit paylaşır; 5'ten çoksa son satırda tek düğme kalmayacak sayıya bölünür.
function esit(...dugmeler) {
  const d = el("div", "dizi esit"), n = dugmeler.length;
  d.style.setProperty("--n", n <= 5 ? n : [4, 3, 5].find(x => n % x !== 1) || 4);
  d.append(...dugmeler);
  return d;
}

// Eşit kutular (stil.css .dolu): satırlara dengeli dağılır ve her satır genişliği doldurur, sağda boşluk kalmaz.
// en: kutunun istenen en dar hâli (piksel); satırda dar panelde de en az enAz, en çok enCok kutu. ".bolum" başlıklarının arası ayrı bölünür. Kutular gizlenip açılınca kap.doldur()
const doldurGozcu = new ResizeObserver(l => requestAnimationFrame(() => l.forEach(x => x.target.doldur())));      // ertelenir: boyu değiştirdiği için gözcü döngüye girerdi
function doldur(kap, en, enAz, enCok = Infinity) {
  kap.doldur = () => {
    if (!kap.clientWidth) return;
    const b = getComputedStyle(kap), ara = parseFloat(b.columnGap), yer = kap.clientWidth - parseFloat(b.paddingLeft) - parseFloat(b.paddingRight);
    const sigan = Math.max(enAz, Math.min(enCok, Math.floor((yer + ara) / (en + ara))));
    let grup = [];
    const bol = () => {
      const n = grup.length, satir = Math.ceil(n / sigan), az = Math.floor(n / satir), uzun = n % satir * (az + 1);      // ilk satırlarda birer kutu fazla
      grup.forEach((o, i) => o.style.setProperty("--s", i < uzun ? az + 1 : az));
      grup = [];
    };
    for (const o of kap.children) if (o.matches(".bolum")) bol(); else if (!o.hidden) grup.push(o);
    bol();
  };
  kap.classList.add("dolu");
  doldurGozcu.observe(kap);
  return kap;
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
    const ust = esit(dugme("Tümünü seç", "kucuk", () => { idler.forEach(i => d.secili.add(i)); ciz(); }),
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
// p = pencereAc("Başlık"); p.govde ve p.alt doldurulur; p.kapat(sonuç); await p.bitti (Esc: null). Alandayken Enter, alttaki son onay düğmesine basar.
function pencereAc(baslik, genis) {
  const d = el("dialog", "pencere" + (genis ? " genis" : ""));
  const govde = el("div", "govde"), alt = el("div", "alt");
  d.append(el("h3", null, baslik), govde, alt);
  document.body.append(d);
  let coz;
  const bitti = new Promise(r => { coz = r; });
  const kapat = s => { if (!d.open) return; pencereGitsin(d); coz(s); };
  d.addEventListener("cancel", e => { e.preventDefault(); kapat(null); });
  d.addEventListener("keydown", e => {
    const ana = [...alt.querySelectorAll(".dugme.onay")].pop();
    if (e.key !== "Enter" || e.repeat || !ana || !e.target.matches("input")) return;
    e.preventDefault();                      // açılan uyarının düğmesine de basılmasın
    e.target.blur(); e.target.focus();       // alanın "change" olayı kaydetmeden önce çalışsın
    ana.click();
  });
  d.showModal();
  return { d, govde, alt, kapat, bitti };
}

function bilgi(metin, baslik) {
  const p = pencereAc(baslik || "RGB Studio");
  p.govde.append(el("p", "metin", metin));
  p.alt.append(dugme("Tamam", "onay", () => p.kapat(true)));
  p.alt.lastChild.focus();                 // Enter kapatsın
  return p.bitti;
}

async function onayla(metin, evet, tehlikeli, hayir) {
  const p = pencereAc("RGB Studio");
  p.govde.append(el("p", "metin", metin));
  p.alt.append(dugme(hayir || "Vazgeç", "", () => p.kapat(false)), dugme(evet || "Evet", tehlikeli ? "tehlike dolu" : "onay", () => p.kapat(true)));
  return !!(await p.bitti);
}

async function sor(baslik, deger) {
  const p = pencereAc(baslik), g = el("input");
  g.type = "text"; g.value = deger || "";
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
  const kapat = () => { m.style.pointerEvents = "none"; cik(m, "menu").then(() => m.remove()); removeEventListener("mousedown", dis, true); removeEventListener("keydown", tus, true); };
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
  else if (ad === "bildiri") bildir(veri.metin, veri.durum, veri.sn);
  else if (ad === "guc") gucYaz(veri);
  else if (ad === "hata") bilgi(veri);
  else if (ad === "gorunum") { if (!sayfalar.tema?.taslak()) gorunumYaz(await py("tema_onizle", null)); }      // renk uyumu: duvar kağıdı değişti
  else if (ad === "surum_notu") surumNotu(veri);
  else if (ad === "konum_sor") {
    await bilgi("OpenRGB.exe bulunamadı. Sunucu sayfasındaki 'Konumu değiştir' ile OpenRGB.exe dosyasını seç; konumu kaydedilir ve bir daha sorulmaz.");
    sayfaAc("sunucu");
  } else if (ad === "paketler") {
    durumDon();
    if (!veri.tamam) bilgi("Kurulum başarısız oldu:\n\n" + veri.cikti);
    else if (await onayla("Paketler kuruldu. Program yeniden başlatılsın mı?")) py("yeniden_baslat");
  }
  const s = sayfalar[acikSayfa];
  if (s && s.olay) s.olay(ad, veri);
};

// Sol alttaki yazı: asıl durum (kaç cihaz bağlı, bağlantı koptu…) kalıcıdır; bildiri sn saniye sonra (0: sıradakine kadar) ona döner
let asilDurum = null, durumZaman = null;
function durumYaz(metin, tur) { asilDurum = [metin, tur]; durumDon(); }
function durumDon() { clearTimeout(durumZaman); if (asilDurum) durumCiz(...asilDurum); }
function bildir(metin, tur, sn) {
  clearTimeout(durumZaman);
  durumCiz(metin, tur);
  gir(document.getElementById("durum"), "bildirim");
  if (sn) durumZaman = setTimeout(durumDon, sn * 1000);
}
function durumCiz(metin, tur) {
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

const betikYukle = yol => new Promise((tamam, hata) => {
  const s = document.createElement("script");
  s.src = yol;
  s.onload = tamam;
  s.onerror = hata;
  document.head.append(s);
});

const MENUSUZ = { notlar: { id: "notlar", ad: "Sürüm notları", ust: "sistem" } };      // menüde, aramada ve telefonda olmayan sayfa; menüde üstündeki seçili kalır
let gorunenSayfa = null;                      // ekranda duran; acikSayfa: istenen (html'i gelene ve geçiş başlayana kadar ayrıdırlar)
async function sayfaAc(istenen) {
  const sayfa = MENUSUZ[istenen] || durumu.sayfalar.find(p => p.id === istenen) || durumu.sayfalar.find(p => p.id === "sistem"), id = sayfa.id;      // kapatılan özelliğin sayfası menüde yoktur
  const eski = sayfalar[acikSayfa];
  if (eski && eski.ayril && !(await eski.ayril())) return;        // kaydedilmemiş değişiklik: kullanıcı sayfada kaldı
  acikSayfa = id;
  const isaret = () => document.querySelector(".menu-oge.secili"), isaretli = isaret();
  for (const b of document.querySelectorAll(".menu-oge")) b.classList.toggle("secili", b.dataset.id === (sayfa.ust || id));
  menuKay(isaretli, isaret());
  const kok = document.getElementById("sayfa");
  const html = await (await fetch(`sayfalar/${id}.html`)).text();     // kendi dosyamız
  if (!sayfalar[id]) await betikYukle(`sayfalar/${id}.js`);              // geçişten önce: yüklenirken ekran donuk kalmasın
  if (acikSayfa !== id) return;                                          // bu arada başka sayfa açıldı
  const kur = async () => {
    if (acikSayfa !== id) return;
    sayfalar[gorunenSayfa]?.kapat?.();
    kok.dataset.sayfa = gorunenSayfa = id;
    kok.innerHTML = html;
    if (id !== "duvar") kok.prepend(el("h1", null, sayfa.ad));           // editör bütün alanı kullanır
    if (durumu.reklam.length) kok.append(reklamKarti(0));
    const acildi = sayfalar[id].ac(kok);
    if (id === "duvar") await Promise.race([acildi, new Promise(r => setTimeout(r, 400))]);      // editörün çerçevesi yeni görüntüye yetişsin
    kartlarGelsin();
  };
  await (gorunenSayfa ? sayfaGecis(() => document.querySelector("#duvar-cerceve.acik") || kok, id, kur) : kur());      // ilk sayfa: programın açılış animasyonu oynar
}

// Sol menü; özellik açılıp kapanınca yeniden kurulur
function menuKur() {
  document.getElementById("menu-liste").replaceChildren(...durumu.sayfalar.map(p => {
    const b = el("button", "menu-oge" + (p.id === acikSayfa ? " secili" : "")), ikon = el("span", "ikon");
    ikon.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${IKONLAR[p.id]}"/></svg>`;
    b.title = p.ad;
    b.append(ikon, el("span", "ad", p.ad));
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
  durumu.katli.forEach(a => katli.add(a));
  aramaKur(() => durumu.sayfalar.map(p => [p.id, p.ad]), () => ARAMA.filter(p => !durumu.kapali.includes(p[3]) && (p[3] !== "taslak" || durumu.reklam.length)), sayfaAc);
  menuKur();
  if (durumu.reklam.length > 1) document.getElementById("menu-reklam").append(reklamKarti(1));
  document.getElementById("guc").addEventListener("click", async () => gucYaz(await py("guc", !durumu.guc)));
  gucYaz(durumu.guc);
  if (!asilDurum) durumYaz(durumu.durum[0], durumu.durum[1]);   // bu arada gelen olay daha yenidir
  try { await sayfaAc(durumu.sayfa); }
  finally { document.documentElement.classList.remove("acilmadi"); acilisOynat(); }
  if (durumu.karsilama) { await betikYukle("karsilama.js"); await karsilama(); }
  else await pawnioSor();
  if (durumu.we_sor) {                              // Wallpaper Engine sonradan kuruldu
    await py("we_yanit", await onayla("Wallpaper Engine bulundu. Duvar kağıdı sayfası menüde görünsün mü?\n\nSonradan Sistem > Özellikler'den değiştirebilirsin.", "Görünsün", false, "Görünmesin"));
    ozellikYenile();
  }
});
