// Duvar Kağıdı sayfası: editör (duvar/index.html) kendi çerçevesinde çalışır. Çerçeve bir kez kurulur, sayfa değişince
// gizlenir: kaydedilmemiş tasarım ve arkada süren video çevirme kaybolmaz. Görünümü stil.css: #duvar-cerceve
sayfalar.duvar = (() => {
  let c = null;
  return {
    kirli: () => !!c?.contentWindow.kaydedilmemis?.(),
    async ac() {
      const tema = py("durum");
      if (!c) {
        c = el("iframe"); c.id = "duvar-cerceve"; c.title = "Duvar kağıdı editörü"; c.src = "duvar/index.html";
        const yuklendi = new Promise(r => c.addEventListener("load", r, { once: true }));
        document.body.append(c);
        await yuklendi;
      }
      c.contentWindow.temaAl(await tema);
      if (acikSayfa !== "duvar") return;                     // yüklenirken başka sayfaya geçildi
      c.classList.add("acik"); c.contentWindow.sayfaGorunur(true);
    },
    kapat() { if (c?.classList.contains("acik")) { c.classList.remove("acik"); c.contentWindow.sayfaGorunur(false); } },
  };
})();
