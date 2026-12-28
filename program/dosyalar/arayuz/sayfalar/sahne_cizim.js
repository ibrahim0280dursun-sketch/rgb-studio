// Işıklar sahnesinin çizimleri: ışıksız eşyalar (ekran, kasa) ve LED şekilleri (kare, dikdörtgen, ampul). isiklar.js kullanır.
// c: tuval (sahne birimiyle), k: sahne biriminin ekrandaki piksel karşılığı.
"use strict";

const sahneCizim = (() => {
  // en ve boy, sahne birimi: 1 birim yaklaşık 1 mm
  const BOYUTLAR = {
    ekran: { "24″": [531, 299], "27″": [598, 336], "32″": [708, 399], "34″ geniş": [797, 334], "49″ süper": [1193, 336], "Laptop 16″": [345, 215] },
    kasa: { "Mini": [360, 400], "Orta kule": [470, 490], "Tam kule": [560, 600] },
  };
  const kutu = (c, x, y, w, h, r, renk) => { c.fillStyle = renk; c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };

  function ekran(c, k, [x, y, w, h], boyut) {
    if (boyut.startsWith("Laptop")) kutu(c, x - 14, y + h, w + 28, 10, [0, 0, 8, 8], "#30333a");
    else { kutu(c, x + w / 2 - 22, y + h, 44, 24, 0, "#24262c"); kutu(c, x + w / 2 - 75, y + h + 22, 150, 8, 4, "#30333a"); }
    c.fillStyle = "#0b0c0f"; c.fillRect(x, y, w, h);
    const g = c.createLinearGradient(x, y, x + w, y + h);
    g.addColorStop(0, "#252d3c"); g.addColorStop(1, "#171b25");
    c.fillStyle = g; c.fillRect(x + 7, y + 7, w - 14, h - 14);
    c.strokeStyle = "#4a4e59"; c.lineWidth = 1 / k; c.strokeRect(x, y, w, h);
    c.save();
    c.textAlign = "center"; c.textBaseline = "middle"; c.fillStyle = "#8d97ab"; c.font = `600 ${Math.min(w, h) * .12}px ${yaziTipi()}`;
    c.fillText(boyut.replace("Laptop ", ""), x + w / 2, y + h / 2);
    c.restore();
  }

  function kasa(c, k, [x, y, w, h]) {      // yandan, cam kapaklı: anakart, kart yuvaları, altta güç kaynağı bölmesi
    const p = 12, on = 26, ix = x + p, iy = y + p, iw = w - p - on, ih = h - 2 * p, alt = h * .19;
    const ax = ix + iw * .05, ay = iy + ih * .04, aw = iw * .78, ah = ih - alt - ih * .09;
    kutu(c, x + w * .08, y + h, w * .18, 10, [0, 0, 4, 4], "#24262c"); kutu(c, x + w * .74, y + h, w * .18, 10, [0, 0, 4, 4], "#24262c");
    kutu(c, x, y, w, h, 6, "#33353d");
    kutu(c, ix, iy, iw, ih, 3, "#111318");
    kutu(c, ax, ay, aw, ah, 4, "#1a1f29");
    c.strokeStyle = "#323a49"; c.lineWidth = 1; c.stroke();
    for (let i = 0; i < 4; i++) kutu(c, ix + 2, ay + ah * (.52 + i * .11), iw * .035, ah * .07, 1, "#3a3f4a");
    for (let i = 0; i < 3; i++) kutu(c, ax + aw * .08, ay + ah * (.6 + i * .13), aw * .62, 5, 2, "#2b3341");
    c.strokeStyle = "#2b2f38"; c.lineWidth = 3;
    for (let i = 0; i < 3; i++) c.strokeRect(ix + iw * .9, ay + ah * i * .34, iw * .07, ah * .31);      // ön fanlar, yandan
    kutu(c, ix, iy + ih - alt, iw, alt, [0, 0, 3, 3], "#24272e");
    for (let i = 0; i < 7; i++) kutu(c, ix + iw * (.06 + i * .035), iy + ih - alt * .72, iw * .016, alt * .44, 2, "#15171c");
    kutu(c, x + w - on / 2 - 2, y + h * .1, 4, h * .8, 2, "#1b1d22"); kutu(c, x + w - on / 2 - 4, y + p, 8, 8, 4, "#8d97ab");
    c.fillStyle = "rgba(255,255,255,.027)";      // camın yansıması
    c.beginPath(); c.moveTo(ix + iw * .55, iy); c.lineTo(ix + iw * .8, iy); c.lineTo(ix + iw * .35, iy + ih); c.lineTo(ix + iw * .1, iy + ih); c.fill();
    c.strokeStyle = "#5a5f6b"; c.lineWidth = 1 / k; c.strokeRect(ix, iy, iw, ih);
  }

  // renk: "r,g,b"; yon: derece, 0 = duy aşağıda
  function ampul(c, [kx, ky, kw, kh], renk, yon) {
    const a0 = yon * Math.PI / 180, [w, h] = yon % 180 ? [kh, kw] : [kw, kh];
    const R = Math.min(w * .4, h * .3), cy = h * -.13, a = R * .42, by = cy + R * 1.38, bh = R * .62;
    const px = -.25 * Math.cos(a0) - .3 * Math.sin(a0), py = .25 * Math.sin(a0) - .3 * Math.cos(a0);      // parlama her duruşta sol üstte kalır
    c.save(); c.translate(kx + kw / 2, ky + kh / 2); c.rotate(a0);
    let g = c.createRadialGradient(0, cy, R * .5, 0, cy, R * 2.6);
    g.addColorStop(0, `rgba(${renk},.5)`); g.addColorStop(1, `rgba(${renk},0)`);
    c.fillStyle = g; c.beginPath(); c.arc(0, cy, R * 2.6, 0, 7); c.fill();
    c.beginPath(); c.arc(0, cy, R, 2.45, .69);
    c.bezierCurveTo(R * .55, cy + R * .95, a, cy + R, a, by); c.lineTo(-a, by);
    c.bezierCurveTo(-a, cy + R, -R * .55, cy + R * .95, R * Math.cos(2.45), cy + R * Math.sin(2.45)); c.closePath();
    c.fillStyle = `rgb(${renk})`; c.fill();
    g = c.createRadialGradient(R * px, cy + R * py, 0, 0, cy, R * 1.1);
    g.addColorStop(0, "rgba(255,255,255,.55)"); g.addColorStop(1, "rgba(255,255,255,0)"); c.fillStyle = g; c.fill();
    g = c.createLinearGradient(-a, 0, a, 0);
    g.addColorStop(0, "#6d727c"); g.addColorStop(.35, "#d5d9e0"); g.addColorStop(1, "#565a63");
    for (let i = 0; i < 3; i++) kutu(c, -a, by + 1 + i * bh / 3, 2 * a, bh / 3 - 1.4, 2, g);
    kutu(c, -a * .5, by + bh, a, R * .14, [0, 0, 4, 4], "#3b3e46");
    c.restore();
  }

  // Kare / dikdörtgen LED'in eni ve boyu: dairenin çapına göre yüzde, cihaz kutusundan büyük olamaz
  const ledOlcu = (s, r, w, h) => s.tur === "kare" ? [2 * r, 2 * r] : [Math.min(w, 2 * r * s.en / 100), Math.min(h, 2 * r * s.boy / 100)];

  return { BOYUTLAR, ekran, kasa, ampul, ledOlcu };
})();
