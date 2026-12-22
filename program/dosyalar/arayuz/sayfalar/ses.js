// Ses sayfası: ses çıkışlarının öncelik sırası, gizleme, otomatik geçiş, uygulama sesleri. Python tarafı: Kopru.ses*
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
               dugme("Gizle", "kucuk", async () => ciz(await py("ses_gizle", d.id, true))));
      liste.append(s);
    });
    if (!v.shown.length) liste.append(el("div", "bos", "Listede cihaz yok."));
    gizliPanel(gizli, "ses", "Gizlenen cihazlar", v.hidden.map(d => ({ id: d.id, ad: d.name })),
      async idler => { let r; for (const id of idler) r = await py("ses_gizle", id, false); ciz(r); },
      "Gizlenen cihaz yok. Gizlenen cihaza otomatik geçilmez.");
  }

  // ---- uygulama sesleri: 2 saniyede bir okunur; dokunulan satırın üstüne eski değer yazılmaz ----
  let satirlar = {}, zaman = null, okunuyor = false, giden = 0, sonIs = 0;
  async function ayarla(...a) {
    giden++;
    try { await py("ses_ayar", ...a); } catch (e) { console.error(e); } finally { giden--; sonIs = performance.now(); }
  }
  function duzeySatiri(k) {
    const s = el("div", "satir ses-duzey"), ad = el("span", "ad");
    let bekleyen = null, gidiyor = false, sessiz = false;
    const yolla = async x => {                            // sürüklerken aynı anda tek istek; son değer kaçmaz
      bekleyen = x;
      if (gidiyor) return;
      gidiyor = true;
      while (bekleyen !== null) { const d = bekleyen; bekleyen = null; await ayarla(k, d, false); }      // sessizdeki uygulama, sesi ayarlanınca açılır
      gidiyor = false;
    };
    const kay = kaydirici("", 0, 100, 0, x => "%" + x, yolla), kis = dugme("Sessiz", "kucuk", async () => { await ayarla(k, null, !sessiz); duzeyOku(); });
    s.append(ad, kay, kis);
    s.yaz = v => {
      sessiz = v.sessiz;
      ad.textContent = ad.title = v.ad;
      kay.giris.setAttribute("aria-label", v.ad + " sesi"); kis.setAttribute("aria-label", v.ad + " sessiz"); kis.setAttribute("aria-pressed", sessiz);
      kis.classList.toggle("secili", sessiz); s.classList.toggle("sessiz", sessiz);
      kay.giris.value = v.duzey; kay.yazi.textContent = "%" + v.duzey; dolu(kay.giris);
    };
    return s;
  }
  async function duzeyOku() {
    const kok = document.getElementById("ses-duzeyler"), basla = performance.now();
    if (!kok || okunuyor || giden || kok.querySelector("input:active")) return;
    okunuyor = true;
    let d = null;
    try { d = await py("ses_durum"); } catch (e) { console.error(e); }
    okunuyor = false;
    if (!kok.isConnected || giden || basla < sonIs || kok.querySelector("input:active")) return;
    const liste = d ? [...(d.ana ? [{ k: "ana", ad: "Ana ses", ...d.ana }] : []), ...d.uygulamalar] : [];
    const dugumler = liste.map(v => { const s = satirlar[v.k] ??= duzeySatiri(v.k); s.yaz(v); return s; });
    if (!liste.length) kok.replaceChildren(el("div", "bos", d ? "Ses çıkışı bulunamadı." : "Ses düzeyleri okunamadı."));
    else if (dugumler.length !== kok.children.length || dugumler.some((s, i) => s !== kok.children[i])) kok.replaceChildren(...dugumler);
  }

  return {
    async ac() {
      satirlar = {};
      clearInterval(zaman);
      zaman = setInterval(duzeyOku, 2000);
      duzeyOku();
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
    kapat() { clearInterval(zaman); },
    async olay(ad) {                                      // cihaz takıldı / çıkarıldı / kulaklık açıldı
      if (ad === "ses") ciz(await py("ses"));
    },
  };
})();
