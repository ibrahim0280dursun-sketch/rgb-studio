// Sunucu (OpenRGB) sayfası: durum, başlat / durdur, öncelik, çakışan programlar, başlatma modu. Python: Kopru.sunucu*
"use strict";

sayfalar.sunucu = (() => {
  let zaman = null, imza = "";

  async function konum() {
    if (await py("sunucu_konum")) yenile();
  }

  function ciz(v) {
    const d = document.getElementById("sn-durum");
    if (!d) return;
    d.textContent = v.durum;
    d.className = "buyuk " + ({ ok: "iyi", bad: "kotu", warn: "uyari" }[v.tur] || "");
    document.getElementById("sn-ayrinti").textContent = v.ayrinti;
    document.getElementById("sn-konum").textContent = v.konum || "Henüz bulunamadı. 'Konumu değiştir' ile OpenRGB.exe'yi seç.";
    document.getElementById("sn-cihazlar").textContent = v.cihazlar.map(c => "•  " + c).join("\n") || "Cihaz yok.";
    const yeni = JSON.stringify([v.cakisan, v.oncelik, v.otokapat, v.izleme, v.mod]);
    if (yeni === imza) return;                // seçenekler değişmediyse düğmeler yeniden kurulmaz
    imza = yeni;
    document.getElementById("sn-onay").replaceChildren(
      onayKutusu("Işıkta öncelik RGB Studio'da olsun (başka program renk yazarsa hemen geri al)", v.oncelik, a => py("ayar", "priority_mode", a)),
      onayKutusu("Çakışan ışık programlarını otomatik kapat (açılır açılmaz)", v.otokapat, a => py("ayar", "auto_close_conflicts", a)));
    document.getElementById("sn-izleme").replaceChildren(
      onayKutusu("Kapanırsa, cevap vermezse ya da hiç cihaz bulamazsa otomatik yeniden başlat", v.izleme, a => py("ayar", "orgb_watch", a)));
    document.getElementById("sn-mod").replaceChildren(secenekler(v.modlar, v.mod, async m => {
      const acik = await py("sunucu_mod", m);
      if (acik && await onayla("Yeni başlatma şekli için OpenRGB şimdi yeniden başlatılsın mı?")) py("sunucu_yeniden");
      yenile();
    }));
    const c = document.getElementById("sn-cakisan");
    c.replaceChildren();
    if (!v.cakisan.length) { c.append(el("div", "iyi", "✓  Işıkları etkileyen başka bir program açık değil.")); return; }
    c.append(el("div", "kotu", "Bu programlar da ışıklara yazıyor; açık kaldıkça renkler arada değişebilir:"));
    const kapat = async ad => {
      const hedef = ad || v.cakisan.map(x => x.ad).join(", ");
      const not = (ad ? ad === "SteelSeries GG" : v.cakisan.some(x => x.ad === "SteelSeries GG"))
        ? "\n\nNot: SteelSeries GG kapanınca Sonar ses ayarları ve GG'deki makrolar da kapanır." : "";
      if (await onayla(`${hedef} kapatılsın mı?${not}`, "Kapat", true)) py("cakisan_kapat", ad);
    };
    for (const p of v.cakisan) {
      const s = el("div", "satir"), ad = el("span", "ad");
      ad.append(el("div", null, p.ad), el("div", "alt-yazi", p.surecler));
      s.append(ad, dugme("Kapat", "kucuk tehlike", () => kapat(p.ad)));
      c.append(s);
    }
    if (v.cakisan.length > 1) c.append(dugme("Hepsini kapat", "tehlike", () => kapat(null)));
  }

  async function yenile() {
    if (acikSayfa === "sunucu") ciz(await py("sunucu"));
  }

  return {
    async ac() {
      imza = "";
      document.getElementById("sn-dugmeler").append(
        dugme("▶  Başlat", "ana", async () => { if (!(await py("sunucu_baslat"))) konum(); }),
        dugme("■  Durdur", "tehlike", () => py("sunucu_durdur")),
        dugme("⟲  Yeniden başlat", "", () => py("sunucu_yeniden")));
      document.getElementById("sn-konum-dugme").append(dugme("Konumu değiştir", "", konum));
      await yenile();
      zaman = setInterval(yenile, 1000);
    },
    kapat() { clearInterval(zaman); },
    olay(ad) { if (ad === "cihazlar") yenile(); },
  };
})();
