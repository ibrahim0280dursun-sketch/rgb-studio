// Fan sayfası: sıcaklıklar, fan satırları, modlar (BIOS / Sabit / Sıcaklığa göre / Özel eğri). Python: Kopru.fan*
"use strict";

sayfalar.fan = (() => {
  let zaman = null, imza = "", son = null, gizliAcik = false;
  let rpm = {}, grafik = [];           // ad -> RPM yazısının öğesi; her kareyle yeniden çizilen eğriler

  const ayar = async (ad, veri) => ciz(await py("fan_ayar", ad, veri));

  function egriCiz(tuval, cfg, derece) {
    const c = tuval.getContext("2d"), W = 280, H = 130, P = 26;
    const st = getComputedStyle(document.documentElement);
    const vurgu = st.getPropertyValue("--vurgu"), yazi = st.getPropertyValue("--yazi");
    const veri = [...cfg.points].sort((a, b) => a[0] - b[0]);
    const vmax = Math.max(1000, Math.max(...veri.map(p => p[1])) * 1.1);
    const X = t => P + (W - P - 8) * (Math.max(20, Math.min(100, t)) - 20) / 80, Y = v => H - 16 - (H - 26) * v / vmax;
    c.clearRect(0, 0, W, H);
    c.font = "10px Segoe UI"; c.fillStyle = yazi; c.globalAlpha = .5; c.strokeStyle = yazi; c.lineWidth = 1;
    for (let t = 20; t <= 100; t += 20) {
      c.globalAlpha = .12; c.beginPath(); c.moveTo(X(t), 8); c.lineTo(X(t), H - 16); c.stroke();
      c.globalAlpha = .5; c.fillText(t + "°", X(t) - 8, H - 4);
    }
    c.fillText(Math.round(vmax), 2, 10);
    c.globalAlpha = 1; c.strokeStyle = vurgu; c.lineWidth = 2; c.beginPath();
    c.moveTo(X(20), Y(veri[0][1]));
    for (const [t, v] of veri) c.lineTo(X(t), Y(v));
    c.lineTo(X(100), Y(veri[veri.length - 1][1])); c.stroke();
    c.fillStyle = "#fff";
    for (const [t, v] of veri) { c.beginPath(); c.arc(X(t), Y(v), 3, 0, 7); c.fill(); c.stroke(); }
    if (derece != null) {             // şu anki sıcaklık
      c.strokeStyle = st.getPropertyValue("--tehlike"); c.lineWidth = 1; c.setLineDash([4, 3]);
      c.beginPath(); c.moveTo(X(derece), 8); c.lineTo(X(derece), H - 16); c.stroke(); c.setLineDash([]);
    }
  }

  function ozelEgri(kutu, f, v) {
    const cfg = f.cfg;
    kutu.append(el("div", "aciklama", "Sıcaklık kaynağı"),
      secenekler(v.kaynaklar.map(k => ({ k: k.ad, ad: k.yazi })), cfg.source, s => ayar(f.ad, { source: s }), "kucuk"));
    const govde = el("div", "egri"), tablo = el("table"), tuval = el("canvas");
    tuval.width = 280; tuval.height = 130;
    const nokta = [...cfg.points].sort((a, b) => a[0] - b[0]);
    const yaz = () => ayar(f.ad, { points: nokta });
    tablo.append(el("caption", "aciklama", "Sıcaklık (°C)  →  Fan hızı (RPM)"));
    nokta.forEach((p, i) => {
      const tr = el("tr");
      [0, 1].forEach(j => {
        const g = el("input"), td = el("td");
        g.type = "number"; g.value = p[j];
        g.addEventListener("change", () => { p[j] = parseFloat(String(g.value).replace(",", ".")) || 0; yaz(); });
        td.append(g); tr.append(td);
      });
      const td = el("td");
      if (nokta.length > 2) td.append(dugme("✕", "kucuk tehlike", () => { nokta.splice(i, 1); yaz(); }));
      tr.append(td); tablo.append(tr);
    });
    const sol = el("div");
    sol.append(tablo);
    if (nokta.length < 10) {
      const b = dugme("＋  Nokta ekle", "kucuk", () => {
        const s = nokta[nokta.length - 1];
        nokta.push([Math.min(110, s[0] + 5), s[1]]); yaz();
      });
      b.style.display = "inline-block"; b.style.marginTop = "6px";
      sol.append(b);
    }
    govde.append(sol, tuval);
    kutu.append(govde);
    grafik.push({ tuval, cfg });
  }

  function satir(f, v) {
    const s = el("div", "satir dik"), bas = el("div", "bas");
    const r = el("span", "bilgi", f.rpm);
    r.style.color = "var(--vurgu)";
    rpm[f.ad] = r;
    bas.append(el("span", "ad", f.baslik + (f.baslik === f.ad ? "" : `   (${f.ad})`)), r,
      dugme("✎  Adlandır", "kucuk", async () => {
        const yeni = await sor(`${f.ad} için yeni ad (ör. Asiahorse hub, Ön fanlar)`, f.baslik);
        if (yeni !== null) ciz(await py("fan_ad", f.ad, yeni));
      }),
      dugme("Gizle", "kucuk tehlike", async () => ciz(await py("fan_gizle", f.ad, true))));
    s.append(bas);
    if (!f.kontrol) { s.append(el("div", "aciklama", "Bu fan sadece okunabiliyor")); return s; }
    s.append(secenekler(v.modlar, f.cfg.mode, m => ayar(f.ad, { mode: m }), "kucuk"));
    if (f.cfg.mode === "Sabit") {
      s.append(kaydirici("", 0, 100, f.cfg.pct, x => "%" + x, x => py("fan_ayar", f.ad, { pct: x, kaydet: false }), x => py("fan_ayar", f.ad, { pct: x })));
    } else if (f.cfg.mode === "Sıcaklığa göre") {
      s.append(secenekler(v.hazirlar, f.cfg.preset, p => ayar(f.ad, { preset: p }), "kucuk"));
    } else if (f.cfg.mode === "Özel eğri") {
      ozelEgri(s, f, v);
    }
    return s;
  }

  function ciz(v) {
    const liste = document.getElementById("fn-liste");
    if (!liste) return;
    son = v;
    const t = document.getElementById("fn-sicaklik");
    if (v.sicaklik.length) {            // simge | ad | derece: üç sütun, dereceler aynı çizgide
      t.replaceChildren(...v.sicaklik.flatMap(s => {
        const m = s.match(/^(\S+)\s+(.*?)\s+(-?\d+°C)$/) || [0, "", s, ""];
        return [el("span", null, m[1]), el("span", null, m[2]), el("b", null, m[3])];
      }));
      t.classList.add("izgara");
      t.classList.toggle("kotu", v.sicak);
    }
    document.getElementById("fn-guvenlik").textContent = `Güvenlik: ${v.panik}°C'de ilgili fanlar %100 olur; kasa fanı %20, CPU ve ekran kartı fanı %30, pompa %50 altına inmez. Program kapanınca fanlar BIOS'a geri döner.`;
    // yapı (fanlar, adlar, modlar) değişmediyse yalnızca RPM yazıları ve grafikler yenilenir: kaydırıcı / giriş kopmaz
    const yeni = JSON.stringify([v.hata, v.fanlar.map(f => [f.ad, f.baslik, f.kontrol, { ...f.cfg, pct: 0 }]), v.gizli.map(f => [f.ad, f.baslik]), v.kaynaklar.map(k => k.ad), gizliAcik]);
    if (yeni === imza) {
      for (const f of [...v.fanlar, ...v.gizli]) if (rpm[f.ad]) rpm[f.ad].textContent = f.rpm;
    } else {
      imza = yeni; rpm = {}; grafik = [];
      const h = document.getElementById("fn-hata");
      h.replaceChildren();
      if (v.hata === "admin") {
        h.append(el("p", "kotu", "Fan hızını değiştirmek için program yönetici olarak çalışmalı."),
          dugme("Yönetici olarak yeniden başlat", "ana", async () => {
            if (!(await py("yonetici"))) bilgi("Yönetici olarak başlatılamadı (onay verilmedi).");
          }));
      } else if (v.hata) h.append(el("p", "kotu metin", v.hata));
      liste.replaceChildren(...v.fanlar.map(f => satir(f, v)));
      if (!v.fanlar.length && !v.bos) liste.append(el("div", "bos", "Bütün fanlar gizli. Aşağıdaki panelden geri gösterebilirsin."));
      const g = document.getElementById("fn-gizli");
      g.hidden = !gizliAcik;
      g.replaceChildren(...v.gizli.map(f => {
        const s = el("div", "satir"), r = el("span", "bilgi", f.rpm);
        rpm[f.ad] = r;
        s.append(el("span", "ad soluk", f.baslik), r, dugme("👁  Göster", "kucuk", async () => ciz(await py("fan_gizle", f.ad, false))));
        return s;
      }));
      document.getElementById("fn-gizli-dugme").textContent = `${gizliAcik ? "▾" : "▸"}  GİZLİ FANLAR (${v.gizli.length})`;
    }
    const derece = Object.fromEntries(v.kaynaklar.map(k => [k.ad, k.derece]));
    for (const g of grafik) egriCiz(g.tuval, g.cfg, derece[g.cfg.source]);
  }

  async function yenile() {
    if (acikSayfa === "fan") ciz(await py("fan"));
  }

  return {
    async ac() {
      imza = "";
      document.getElementById("fn-gizli-dugme").addEventListener("click", () => { gizliAcik = !gizliAcik; if (son) ciz(son); });
      await yenile();
      zaman = setInterval(yenile, 1000);
    },
    kapat() { clearInterval(zaman); },
  };
})();
