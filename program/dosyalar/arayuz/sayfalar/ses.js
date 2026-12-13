// Ses sayfası: ses çıkışlarının öncelik sırası, gizleme, otomatik geçiş. Python tarafı: Kopru.ses*
"use strict";

sayfalar.ses = (() => {
  const HAL = { current: "●  Şu an kullanılan", missing: "Bağlı değil", off: "Kapalı", ready: "Hazır" };

  function ciz(v) {
    const liste = document.getElementById("ses-liste"), gizli = document.getElementById("ses-gizli");
    if (!liste) return;                                   // sayfa değişmiş
    liste.replaceChildren();
    if (v === null) {                                     // cihazlar henüz okunmadı
      liste.append(el("div", "bos", "Ses cihazları okunuyor…"));
      return;
    }
    document.getElementById("ses-otomatik").checked = v.otomatik;
    v.shown.forEach((d, i) => {
      const s = el("div", "satir");
      s.append(el("span", "sira", (i + 1) + "."),
               el("span", "ad" + (d.active ? "" : " soluk"), d.name),
               el("span", "hal" + (d.state === "current" ? " kullanilan" : d.state === "ready" ? "" : " soluk"), HAL[d.state]),
               dugme("▲", "kucuk", async () => ciz(await py("ses_tasi", d.id, -1))),
               dugme("▼", "kucuk", async () => ciz(await py("ses_tasi", d.id, 1))),
               dugme("Gizle", "kucuk tehlike", async () => ciz(await py("ses_gizle", d.id, true))));
      liste.append(s);
    });
    if (!v.shown.length) liste.append(el("div", "bos", "Listede cihaz yok."));
    gizliPanel(gizli, "ses", "Gizlenen cihazlar", v.hidden.map(d => ({ id: d.id, ad: d.name })),
      async idler => { let r; for (const id of idler) r = await py("ses_gizle", id, false); ciz(r); },
      "Gizlenen cihaz yok. Gizlenen cihaza otomatik geçilmez.");
  }

  return {
    async ac() {
      document.getElementById("ses-otomatik").addEventListener("change", async e => ciz(await py("ses_otomatik", e.target.checked)));
      document.getElementById("ses-tara").addEventListener("click", async e => {
        const b = e.currentTarget;
        b.disabled = true;
        const v = await py("ses_tara");
        b.disabled = false;
        if (!hataVarsa(v)) ciz(v);
      });
      ciz(await py("ses"));
    },
    async olay(ad) {                                      // cihaz takıldı / çıkarıldı / kulaklık açıldı
      if (ad === "ses") ciz(await py("ses"));
    },
  };
})();
