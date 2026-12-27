// Sürüm notları sayfası: bütün sürümler, en yeni üstte; kapalı sürümün içi çizilmez. Python: Kopru.surum_notlari
"use strict";

sayfalar.notlar = {
  async ac(kok) {
    const liste = kok.querySelector("#notlar-liste"), ara = kok.querySelector("#notlar-ara");
    kok.querySelector("#notlar-geri").addEventListener("click", () => sayfaAc("sistem"));
    const surumler = (await py("surum_notlari")).map(({ surum, notlar }, i) => {
      const d = el("details", "kart"), ul = el("ul"), satirlar = notlar.map(n => [ul.appendChild(el("li", null, n)), sade(n)]);
      d.append(el("summary", null, "Sürüm " + surum), ul);
      d.open = !i;
      return { d, ad: sade("Sürüm " + surum), satirlar };
    });
    const bos = el("div", "bos", surumler.length ? "Bu aramaya uyan not yok." : "Sürüm notları bulunamadı.");
    ara.addEventListener("input", () => {
      const a = sade(ara.value.trim());
      surumler.forEach(({ d, ad, satirlar }, i) => {
        const hepsi = ad.includes(a);                      // sürüm numarası arandı ya da arama boş: bütün notları
        for (const [li, yazi] of satirlar) li.hidden = !hepsi && !yazi.includes(a);
        d.hidden = !hepsi && satirlar.every(([li]) => li.hidden);
        d.open = a ? !d.hidden : !i;
      });
      bos.hidden = surumler.some(s => !s.d.hidden);
    });
    bos.hidden = !!surumler.length;
    liste.append(...surumler.map(s => s.d), bos);
  },
};
