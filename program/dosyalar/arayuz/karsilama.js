// İlk açılış: yeni kullanıcıyı karşılar (kopru.js, ayar "karsilama" açıkken yükler; bitince ya da atlanınca bir daha çıkmaz).
// Python: cihazlar, bolge_test / bolge_vazgec, isiklar, mod_uygula, sistem, karsilama_bitti
"use strict";

// Bir adımın penceresi. Dönüş: true = devam, null = Atla / Esc, başka = tıklanan öneri.
function karsilamaAdimi(no, baslik, ileri, icerik) {
  const p = pencereAc(baslik, true), dugmeler = esit(dugme("Atla", "", () => p.kapat(null)), dugme(ileri, "onay", () => p.kapat(true)));
  p.d.classList.add("karsilama");
  p.d.querySelector("h3").before(el("div", "bilgi", `${no} / 5`));
  if (no === 5) dugmeler.replaceChildren(dugme(ileri, "onay", () => p.kapat(true)));
  dugmeler.style.setProperty("--n", dugmeler.children.length);
  p.alt.append(dugmeler);
  p.govde.append(...icerik(p));
  dugmeler.lastChild.focus();
  return p.bitti;
}

async function karsilamaCihazlar() {
  const liste = el("div", "karsilama-liste"), durum = aciklama("");
  let son = "", yanan = null, saat = null;
  const sondur = async () => {
    clearTimeout(saat);
    const id = yanan;
    yanan = null;
    if (id !== null) await py("bolge_vazgec", id);
  };
  const yak = async z => {
    await sondur();
    yanan = z.id;
    await py("bolge_test", z.id, "Kırmızı", z.led);
    saat = setTimeout(sondur, 2000);
  };
  const ciz = async () => {
    const { gruplar } = await py("cihazlar"), hepsi = gruplar.flatMap(g => g.bolgeler);
    durum.textContent = hepsi.length ? "Yak düğmesine bas: o cihaz iki saniye kırmızı yanarsa hazır demektir."
      : "Cihazların aranıyor. İlk açılışta biraz sürebilir; beklemeden devam edebilirsin, bulununca kendiliğinden eklenir.";
    if (JSON.stringify(hepsi) === son) return;
    son = JSON.stringify(hepsi);
    liste.replaceChildren(...hepsi.map(z => {
      const s = el("div", "satir"), ad = el("span", "ad", z.baslik);
      ad.append(el("div", "alt-yazi", z.led ? z.alt : "LED sayısını Cihazlar sayfasından ayarla."));
      s.append(ad);
      if (z.led) s.append(dugme("Yak", "kucuk", () => yak(z)));
      return s;
    }));
  };
  await ciz();
  const yokla = setInterval(ciz, 1500);
  const r = await karsilamaAdimi(2, "Cihazların", "Devam", () => [durum, liste,
    aciklama("Eksik cihaz varsa: başka bir ışık programı (Armoury Crate, iCUE gibi) açık olabilir. Sunucu sayfası bunları gösterir.")]);
  clearInterval(yokla);
  await sondur();
  return r;
}

const ATMOSFERLER = [["Kutup ışıkları", "#17d9a0, #2f7bff, #9b5cff"], ["Gün batımı", "#ff5a2a, #ff2d6f, #7a2bd6"], ["Okyanus", "#003c8f, #0090d0, #30e0d0"],
  ["Kiraz çiçeği", "#ff4682, #ffb0d0, #ff2364"], ["Gökkuşağı dalgası", "#f33, #fb0, #3d5, #0bf, #a4f"], ["Mum ışığı", "#ff7a18, #ffb347, #ff5a00"]];

async function karsilamaAtmosfer() {
  let secili = (await py("isiklar")).mod;
  return karsilamaAdimi(3, "Bir atmosfer seç", "Devam", () => {
    const izgara = el("div", "atmosferler");
    izgara.append(...ATMOSFERLER.map(([ad, renkler]) => {
      const b = dugme("", "", async () => { secili = (await py("mod_uygula", k)).mod; isaretle(); }), k = "b:" + ad, serit = el("i");
      serit.style.background = `linear-gradient(90deg, ${renkler})`;
      b.append(serit, el("span", null, ad));
      b.dataset.k = k;
      return b;
    }));
    const isaretle = () => izgara.childNodes.forEach(b => { b.classList.toggle("secili", b.dataset.k === secili); b.setAttribute("aria-pressed", b.dataset.k === secili); });
    isaretle();
    return [aciklama("Tıkladığın hemen cihazlarında görünür. Işıklar sayfasında çok daha fazlası var."), izgara];
  });
}

async function karsilamaTercihler() {
  const v = await py("sistem");
  return karsilamaAdimi(4, "Nasıl çalışsın?", "Devam", () => {
    const oto = onayKutusu("Windows açılınca otomatik başlat", v.otomatik, async a => {
      const r = await py("otomatik_baslat", a);
      hataVarsa(r);
      oto.querySelector("input").checked = r.acik;
    });
    return [oto, onayKutusu("Pencereyi kapatınca arka planda çalışsın, ışıklar sürsün", v.tepside, a => py("ayar", "keep_in_tray", a)),
      onayKutusu("Yeni sürümü açılışta kendiliğinden kur", v.guncelle, a => py("ayar", "auto_update", a)),
      aciklama("Hepsini sonra Sistem sayfasından değiştirebilirsin.")];
  });
}

const karsilamaBitis = () => karsilamaAdimi(5, "Hazırsın", "Bitir", p => {
  const oneri = [["isiklar", "Işıkları düzenle", "Renkleri, hızı ve cihaz yerleşimini değiştir."], ["modlar", "Modları kur", "Oyun ya da film için ışığı, sesi ve fanları birlikte değiştir."],
    ["tema", "Görünümü seç", "Programın renklerini ve arka planını değiştir."]].filter(([id]) => durumu.sayfalar.some(s => s.id === id));
  return [aciklama("Sırada bunlar var. Aradığın her şeyi Ctrl+K ile bulursun."), ...oneri.map(([id, ad, yazi]) => {
    const s = el("div", "satir"), a = el("span", "ad", ad);
    a.append(el("div", "alt-yazi", yazi));
    s.append(a, dugme("Aç", "kucuk", () => p.kapat(id)));
    return s;
  })];
});

async function karsilama() {
  let r = await karsilamaAdimi(1, "RGB Studio'ya hoş geldin", "Başla", () => [
    el("p", "metin", "Cihazlarını bulalım, bir atmosfer seçelim ve bitirelim. İstediğin an atlayabilirsin.")]);
  await pawnioSor();                // RAM ve anakart ışıkları sürücüsüz listeye giremez; atlansa da sorulur
  for (const adim of [karsilamaCihazlar, karsilamaAtmosfer, karsilamaTercihler, karsilamaBitis]) if (r) r = await adim();
  await py("karsilama_bitti");
  sayfaAc(typeof r === "string" ? r : "isiklar");       // seçilen atmosfer Işıklar sayfasında da görünsün
}
