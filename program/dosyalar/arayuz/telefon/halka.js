// Bağlanma ekranının ışıklı fan halkası: uygulamanın açılış ekranı (android/assets/index.html; derle.sh bu dosyayı APK'ya koyar)
// ve kod ekranı (telefon.js) ortak kullanır. Renkler temanın değişkenlerinden gelir.
"use strict";

// kap: konumlu öğe, tuvaller onu kaplar; yer: halkanın ortalandığı boşluk.
// yaz(durum, hane): "ara" | "bulundu" | "kod" (hane: girilen rakam) | "yanlis" | "bagli" | "yok"; dur(): çizim biter, yaz yeniden başlatır.
// yavasla(true): saniyede en çok 5 kare (açılış ekranı, uzun süre bilgisayar bulunamayınca); çağrılmazsa hep tam hız.
function halkaKur(kap, yer) {
  const N = 24, TAM = Math.PI * 2, BEYAZ = [255, 255, 255];      // 24 LED: hane başına dört
  const az = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const tuval = () => {
    const c = document.createElement("canvas");
    c.setAttribute("aria-hidden", "true");
    c.style.cssText = "position:absolute;top:0;left:50%;width:100vw;height:100%;transform:translateX(-50%);z-index:-1;pointer-events:none";
    return c;
  };
  const isimaT = tuval(), halkaT = tuval(), isima = isimaT.getContext("2d"), cizim = halkaT.getContext("2d");
  kap.prepend(isimaT, halkaT);
  const karis = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
  const rgb = r => `rgb(${r.map(Math.round)})`;
  // [rengin tam parlak hali, parlaklığı]: sönük ışık koyu renk değil saydam çizilir, açık temada leke olmaz
  const ayir = c => { const g = Math.max(...c, 1) / 255; return [c.map(x => x / g), g]; };
  const led = Array.from({ length: N }, () => [0, 0, 0]);
  let renk = {}, durum = "", hane = 0, giris = 0, once = 0, istek = 0, saat = 0, yavas = false, aci = 0, hiz = 0, W = 0, H = 0, simdi = null, hedef = null;

  function renkOku() {
    const s = getComputedStyle(document.documentElement);
    for (const [ad, yedek] of [["zemin", "#0d0817"], ["vurgu", "#8b5cf6"], ["vurgu2", "#38bdf8"], ["yazi", "#f1ebff"], ["tehlike", "#d7434f"]]) {
      const d = s.getPropertyValue("--" + ad).trim(), h = /^#[0-9a-f]{6}/i.test(d) ? d : yedek;
      renk[ad] = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
    }
  }
  function olc() {
    const k = halkaT.getBoundingClientRect(), y = yer.getBoundingClientRect(), o = Math.min(devicePixelRatio || 1, 2);
    if (!k.width || !y.width) return;
    W = k.width; H = k.height;
    halkaT.width = Math.round(W * o); halkaT.height = Math.round(H * o);
    isimaT.width = Math.ceil(W / 2); isimaT.height = Math.ceil(H / 2);      // yumuşak ışık: yarı çözünürlük yeter
    hedef = { x: y.left - k.left + y.width / 2, y: y.top - k.top + y.height / 2, r: Math.min(y.width * .36, y.height * .36, 136) };
    simdi ||= { ...hedef };
    simdi.x = hedef.x;                 // telefon dönünce yandan süzülmesin
  }
  const ton = h => [0, 8, 4].map(n => { const k = (n + h * 12) % 12; return 255 * (.56 - .44 * Math.max(-1, Math.min(k - 3, 9 - k, 1))); });
  function ledRengi(i, s) {            // s: durumun kaçıncı saniyesi → [renk, parlaklık]
    const p = i / N, tepeden = Math.min(p, 1 - p) * 2, { vurgu, vurgu2, tehlike } = renk;
    const kuyruk = tur => Math.exp(-(((s * tur - p) % 1 + 1) % 1) * 5.5);
    if (durum === "ara") return az ? [vurgu, .5] : [karis(vurgu, vurgu2, kuyruk(.62)), .07 + .93 * kuyruk(.62)];
    if (durum === "bulundu") return [karis(vurgu2, vurgu, tepeden), s * 1.7 < tepeden ? .07 : az ? .85 : .85 + .14 * Math.sin(s * 2.2)];
    if (durum === "kod") return i < hane * 4 ? [karis(vurgu, vurgu2, p), 1] : [vurgu, i < hane * 4 + 4 && !az ? .2 + .12 * Math.sin(s * 5) : .07];
    if (durum === "yanlis") return [tehlike, s < .9 ? (az ? .7 : .45 + .55 * Math.cos(s * 14)) : .14];
    if (durum === "bagli") return [ton(((p - (az ? 0 : s * .32)) % 1 + 1) % 1), s * 2.4 < tepeden ? .3 : 1];
    return [vurgu, az ? .15 : .06 + .3 * kuyruk(.25)];      // yok: arama arkada sürüyor
  }
  function kanat(r) {
    cizim.beginPath();
    cizim.moveTo(0, -.03 * r);
    cizim.bezierCurveTo(-.2 * r, -.2 * r, -.42 * r, -.5 * r, -.14 * r, -.7 * r);
    cizim.bezierCurveTo(.08 * r, -.82 * r, .4 * r, -.66 * r, .34 * r, -.4 * r);
    cizim.bezierCurveTo(.3 * r, -.22 * r, .12 * r, -.16 * r, 0, -.03 * r);
    cizim.fill();
  }
  function kare(an) {
    if (yavas) saat = setTimeout(() => { istek = requestAnimationFrame(kare); }, 200);
    else istek = requestAnimationFrame(kare);
    if (!hedef || an - once < (durum === "yok" ? 30 : 12)) return;      // 120 Hz ekranda da en çok 60 kare; beklerken 30
    const dt = Math.min((an - once) / 1000, .05), s = Math.max(0, (an - giris) / 1000), y = 1 - Math.exp(-dt * 7);
    once = an;
    for (const k in simdi) simdi[k] += (hedef[k] - simdi[k]) * y;
    hiz += ((az ? 0 : { ara: 1.5, bulundu: .7, kod: .5 + hane * .5, yanlis: 0, bagli: 13, yok: .3 }[durum]) - hiz) * (1 - Math.exp(-dt * 2.4));
    aci += hiz * dt;
    led.forEach((r, i) => { const [c, guc] = ledRengi(i, s); led[i] = karis(r, c.map(x => x * guc), 1 - Math.exp(-dt * 16)); });

    // Işıma: her LED ekranı kendi renginde aydınlatır
    const { x: x0, y: y0, r } = simdi, cap = r * .95 * (durum === "bagli" ? 1 + 1.3 * Math.min(1, s * 1.4) : 1);
    isima.setTransform(.5, 0, 0, .5, 0, 0);
    isima.clearRect(0, 0, W, H);
    isima.globalCompositeOperation = "lighter";
    led.forEach((c, i) => {
      const a = (i + .5) / N * TAM - Math.PI / 2, x = x0 + Math.cos(a) * r, yy = y0 + Math.sin(a) * r;
      const g = isima.createRadialGradient(x, yy, 0, x, yy, cap), [tam, guc] = ayir(c), ic = tam.map(Math.round);
      g.addColorStop(0, `rgba(${ic},${.2 * guc})`); g.addColorStop(.35, `rgba(${ic},${.07 * guc})`); g.addColorStop(1, `rgba(${ic},0)`);
      isima.fillStyle = g;
      isima.fillRect(x - cap, yy - cap, cap * 2, cap * 2);
    });

    // Gövde, LED'ler, pervane
    const o = halkaT.width / W, sonuk = karis(renk.zemin, renk.yazi, .14);
    cizim.setTransform(o, 0, 0, o, 0, 0);
    cizim.clearRect(0, 0, W, H);
    cizim.translate(x0, y0);
    cizim.lineWidth = r * .2; cizim.strokeStyle = rgb(karis(renk.zemin, [0, 0, 0], .3));
    cizim.beginPath(); cizim.arc(0, 0, r, 0, TAM); cizim.stroke();
    cizim.lineWidth = r * .1;
    led.forEach((c, i) => {
      const a = i / N * TAM - Math.PI / 2, [tam, par] = ayir(c);
      cizim.strokeStyle = rgb(karis(karis(sonuk, tam, par), BEYAZ, Math.max(0, par - .55) * .5));
      cizim.beginPath(); cizim.arc(0, 0, r, a + .022, a + TAM / N - .022); cizim.stroke();
    });
    const [ort, ortGuc] = ayir(led.reduce((t, c) => t.map((v, j) => v + c[j] / N), [0, 0, 0]));
    cizim.fillStyle = rgb(karis(karis(renk.zemin, renk.yazi, .3), karis(ort, renk.yazi, .6), Math.min(1, ortGuc * 1.35)));
    for (let z = Math.min(4, 1 + Math.floor(hiz / 3)) - 1; z >= 0; z--) {      // hızlanınca kanatların izi kalır
      cizim.globalAlpha = z ? .2 : 1;
      for (let n = 0; n < 3; n++) { cizim.save(); cizim.rotate(aci - z * .13 + n * TAM / 3); kanat(r); cizim.restore(); }
    }
    cizim.globalAlpha = 1;
  }
  const izle = new ResizeObserver(olc);
  izle.observe(yer); izle.observe(kap);
  return {
    yaz(yeni, kac = 0) {
      if (yeni !== durum) giris = performance.now();
      durum = yeni; hane = kac;
      renkOku(); olc();
      if (!istek) istek = requestAnimationFrame(kare);
    },
    yavasla(acik) { yavas = acik; },
    dur() { clearTimeout(saat); cancelAnimationFrame(istek); istek = 0; },
  };
}
