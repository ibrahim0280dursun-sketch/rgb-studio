// Çalıştır: node --test testler/duvar_cizim.test.js
const { test } = require("node:test"), assert = require("node:assert"), fs = require("fs"), vm = require("vm"), path = require("path");
const c = vm.createContext({});
vm.runInContext(["ogeler", "hava", "net", "cizim"].map(d => fs.readFileSync(path.join(__dirname, `../program/dosyalar/arayuz/duvar/${d}.js`), "utf8")).join("\n") + "\nglobalThis.OGE_ILK = OGE_ILK; globalThis.yaziyla = yaziyla; globalThis.selam = selam; globalThis.HAVA = HAVA; globalThis.HAVA_ILK = HAVA_ILK; globalThis.Hava = Hava; globalThis.MODEL = MODEL; globalThis.KELIME = KELIME; globalThis.evreAd = evreAd; globalThis.ayEvresi = ayEvresi; globalThis.yilGunu = yilGunu; globalThis.jetonlu = jetonlu; globalThis.CANLI = CANLI; globalThis.Sahne = Sahne; globalThis.yilOrani = yilOrani; globalThis.matrisNokta = matrisNokta;", c);
const E = (x, y, w, h, yogunluk = 4) => ({ x, y, w, h, yogunluk });
const yakin = (a, b) => assert.ok(Math.abs(a - b) < .01, `${a} != ${b}`);

test("üç aynı ekran yan yana: hizalama hiçbir şeyi değiştirmez", () => {
  const u = [E(1920, 0, 1920, 1080), E(0, 0, 1920, 1080), E(3840, 0, 1920, 1080)];
  c.sablon(u, true).forEach((s, i) => assert.deepEqual([s.x, s.y, s.w, s.h, s.k], [u[i].x, 0, 1920, 1080, 1]));
  assert.deepEqual({ ...c.saran(u) }, { x: 0, y: 0, w: 5760, h: 1080 });
});
test("farklı yoğunluk: ekranlar değmeye devam eder, gerçek boyut oranı tutar", () => {
  const [a, b] = c.sablon([E(0, 0, 2560, 1440, 4), E(344, -1080, 1920, 1080, 3)], true);
  yakin(b.y + b.h, a.y); yakin(b.w, 2560); yakin(b.k, .75); yakin((b.x + b.w / 2) / 2560, 1304 / 2560);
});
test("zincir: ortadaki üzerinden bağlanan ekran da değer", () => {
  const [, b, d] = c.sablon([E(0, 0, 1000, 1000, 4), E(1000, 0, 1000, 1000, 2), E(2000, 0, 1000, 1000, 4)], true);
  yakin(b.x, 1000); yakin(b.w, 2000); yakin(d.x, 3000);
});
test("yoğunluğu bilinmeyen ekran varsa piksel düzeni", () => {
  assert.equal(c.sablon([E(0, 0, 100, 100), E(100, 0, 100, 100, 0)], true)[1].x, 100);
});
test("arka plan her durumda ekranları ve parallax payını örter", () => {
  for (const ek of [[E(0, 0, 1920, 1080)], [E(0, 0, 5760, 1080)], [E(0, 0, 2560, 1440), E(344, -1080, 1920, 1080, 3)]])
    for (const [w, h] of [[1920, 1080], [500, 3000], [8000, 400]])
      for (const a of [{}, { x: 9999, y: -9999, olcek: .01 }, { x: -9999, y: 9999, olcek: 7 }]) {
        const S = c.sablon(ek, true), B = c.saran(S), o = c.ortu(a, w, h, S, 40), p = 39.99;
        assert.ok(o.x <= B.x - p && o.y <= B.y - p && o.x + w * o.olcek >= B.x + B.w + p && o.y + h * o.olcek >= B.y + B.h + p);
      }
});
test("netleştirme: ekranda düz görüntüyle aynı parça görünür, kaynağın dışına taşmaz", () => {
  const ek = [E(0, 0, 2560, 1440, 4.2875), E(344, -1080, 1920, 1080, 3.6446)], S = c.sablon(ek, true), a = c.ortu({}, 3440, 1440, S, 0);
  ek.forEach((e, i) => {
    const s = S[i], [x, y, w, h] = c.netKutu(a, s, e.w, e.h);
    yakin((x * a.olcek + a.x - s.x) * s.k, 0); yakin(((y + h) * a.olcek + a.y - s.y) * s.k, e.h); yakin(w / h, e.w / e.h);
    assert.ok(x >= -.01 && y >= -.01 && x + w <= 3440.01 && y + h <= 1440.01);
  });
});
test("netleştirme: yalnızca büyüyen görüntüde açılır, ekran kartı yapamazsa düz görüntü kalır", () => {
  const kur = (ek = {}, olcek = 1.9) => {
    const e = { style: {}, after() {} }, s = Object.create(c.Sahne.prototype);
    Object.assign(s, { t: { ekranlar: [E(0, 0, 100, 100)], arka: {}, suzgec: {}, ...ek }, arkaYer: { olcek }, yerler: [{ k: 1 }], arkalar: [{ e, n: 0 }] });
    return [s, e];
  };
  let olmadi = false;
  c.sahteNet = function (tuval) { if (olmadi) throw new Error(); Object.assign(this, { tuval, boyutla() {}, yukle() {} }); };
  vm.runInContext("Net = sahteNet; yeniEl = () => ({ style: {} });", c);
  const acik = (...a) => { const [s, e] = kur(...a); s._netKur(); return e.style.visibility === "hidden"; };
  assert.equal(acik(), true); assert.equal(acik({}, 1), false); assert.equal(acik({ net: false }), false);
  assert.equal(acik({ arka: { hareketli: true } }), false); assert.equal(acik({ suzgec: { bulanik: 5 } }), false);
  const [s, e] = kur(); s._netKur(); s.netYok = true; s._netKur();
  assert.equal(e.style.visibility, ""); assert.equal(s.arkalar[0].net.tuval.style.display, "none");
  olmadi = true; assert.equal(acik(), false);
});
test("ses: her çubuk sayısında bütün bantlar kullanılır, simetride bas ortada", () => {
  const ses = new Array(128).fill(0); ses[63] = .5; ses[0] = ses[64] = .8;
  for (const sayi of [8, 32, 50, 96]) {
    const v = c.sesBol(ses, { ...c.OGE_ILK.cubuk, sayi });
    assert.equal(v.length, sayi); assert.equal(v[0], .8); assert.equal(v[sayi - 1], .5);
    const s = c.sesBol(ses, { ...c.OGE_ILK.cubuk, sayi, simetri: true });
    assert.deepEqual([s[sayi / 2 - 1], s[sayi / 2], s[0], s[sayi - 1]], [.8, .8, .5, 0]);
  }
  assert.equal(c.sesBol(ses, { ...c.OGE_ILK.cubuk, duyar: 300 })[0], 1);
});
test("öndeki katman: aynı orandaki kesim arka planın tam üstüne oturur, kaydıkça kenarı açılmaz", () => {
  const R = { x: -100, y: -50, w: 1920, h: 1080 }, on = { buyuk: 100, sx: 0, sy: 0 };
  assert.deepEqual({ ...c.onYer(on, 3840, 2160, R, 0) }, { x: -100, y: -50, olcek: .5 });
  const g = 40, y = c.onYer(on, 3840, 2160, R, g);
  assert.ok(y.x <= R.x - g && y.x + 3840 * y.olcek >= R.x + R.w + g && y.y + 2160 * y.olcek >= R.y + R.h + g);
});
test("palet: baskın renk, ikinci renk ve renksiz resim", () => {
  const resim = (...r) => Uint8ClampedArray.from(r.flatMap(([n, ...p]) => Array(n).fill([...p, 255]).flat())), ton = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const [a, b] = c.palet(resim([60, 20, 40, 200], [30, 220, 60, 20], [10, 128, 128, 128])).map(ton);
  assert.ok(a[2] > a[0] && a[2] > a[1]); assert.ok(b[0] > b[1] && b[0] > b[2]);
  const [az] = c.palet(resim([97, 20, 20, 20], [3, 200, 20, 30])).map(ton); assert.ok(az[0] > az[1] && az[0] > az[2]);     // karanlıkta küçük kırmızı
  assert.deepEqual([...c.palet(resim([100, 90, 90, 90]))], ["#ffffff", "#c9ced6"]);
});
test("hava: her tane alanın içinde kalır, geri sarılmaz", () => {
  const B = { x: 344, y: -1080, w: 2560, h: 2520 };
  for (const tur of Object.keys(c.HAVA).filter(k => k !== "yok")) for (const T of [0, 3.7, 9e5]) for (let i = 0; i < 300; i++) {
    const p = c.havaTane(tur, i, T, B, 1), m = 1301;
    assert.ok(p.x >= B.x - m && p.x <= B.x + B.w + m && p.y >= B.y - m && p.y <= B.y + B.h + m && p.r > 0 && p.a >= 0 && p.a <= 1, tur);
  }
  assert.equal(c.havaAdet({ tur: "yagmur", yogunluk: 200 }, { w: 1e5, h: 1e5 }, 1), 4000);
});
test("hava: kare hızı ayarı", () => {
  c.requestAnimationFrame = () => 1;
  const say = (ayar, hz) => {                                 // 1 sn'de çizilen kare
    const h = new c.Hava(); let n = 0; h.ciz = () => n++; h.tuval = [{ isConnected: true }]; h.ayar = { ...c.HAVA_ILK, ...ayar }; h._son = 0;
    for (let i = 1; i <= hz; i++) h._adim(i * 1000 / hz);
    yakin(h.T, h._son / 1000); return n;                      // seyrek çizim akışı yavaşlatmaz
  };
  assert.deepEqual([say({}, 60), say({}, 144), say({ kare: 30 }, 60), say({ kare: 30 }, 144)], [60, 48, 30, 28]);
});
test("selamlama saate göre", () => assert.deepEqual([4, 5, 11, 17, 22].map(c.selam), ["İyi geceler", "Günaydın", "İyi günler", "İyi akşamlar", "İyi geceler"]));
test("saat yazıyla", () => assert.deepEqual([0, 5, 10, 21, 45].map(c.yaziyla), ["sıfır", "beş", "on", "yirmi bir", "kırk beş"]));
test("ay takvimi: pazartesiyle başlar, artık yılda 29 gün", () => {
  const al = (y, a) => { const g = c.ayGunleri(new Date(y, a, 15)); return [g.filter(d => !d).length, g.at(-1)]; };
  assert.deepEqual([al(2026, 11), al(2026, 1), al(2028, 1), al(2027, 7)], [[1, "31"], [6, "28"], [1, "29"], [6, "31"]]);
  assert.equal(c.yilOrani(new Date(2026, 0, 1)), 0); assert.ok(c.yilOrani(new Date(2026, 11, 31, 23, 59)) > .999);
});
test("nokta matris: her rakam başka, 5×7 nokta", () => {
  const r = Array.from({ length: 10 }, (_, i) => c.matrisNokta(i).map(Number).join(""));
  assert.ok(r.every(x => x.length === 35)); assert.equal(new Set(r).size, 10); assert.equal(r[1].slice(0, 10), "0010001100");
});
test("kelime ızgarası: her saat ve dakika doğru okunur", () => {
  assert.ok(c.KELIME.every(r => r.length === 12));
  const oku = (s, d) => { const y = c.kelimeYanan(s, d); return c.KELIME.map((r, i) => [...r].map((h, j) => y.has(i * 12 + j) ? h : " ").join("")).join(" ").trim().split(/ +/).join(" "); };
  for (let s = 0; s < 24; s++) for (let d = 0; d < 60; d++)
    assert.equal(oku(s, d), `SAAT ${c.yaziyla(s)}${d && d < 10 ? " sıfır" : ""} ${c.yaziyla(d)}`.toLocaleUpperCase("tr"));
});
test("ayın evresi, yılın günü ve haftası", () => {
  const ev = (...a) => c.evreAd(c.ayEvresi(new Date(Date.UTC(...a))));
  assert.deepEqual([ev(2024, 3, 8, 18), ev(2024, 3, 23, 23), ev(2024, 3, 15, 19), ev(2024, 4, 1, 11)], ["Yeni ay", "Dolunay", "İlk dördün", "Son dördün"]);
  assert.deepEqual([[2026, 0, 1], [2026, 11, 27], [2027, 0, 3], [2024, 11, 31]].map(t => [c.yilGunu(new Date(...t)), c.haftaNo(new Date(...t))]), [[1, 1], [361, 52], [3, 53], [366, 1]]);
});
test("yazıda canlı bilgi: bilinmeyen ayraç olduğu gibi kalır", () => {
  const n = new Date(2026, 11, 27, 9, 5), y = m => c.jetonlu(m, n, { ad: "$& A" });
  assert.equal(y("{saat} {Gün} {şarkı}|{sanatçı}|{kalan:2027-01-01}"), "09:05 Pazar $& A||5");
  assert.equal(y("{yok} {} {kalan} {toString} { a"), "{yok} {} {kalan} {toString} { a"); assert.equal(y("{kalan:2020-01-01}"), "0");
});
test("harf canlandırması: en uzun yazıda da süreler sıralı", () => {
  for (const v of Object.values(c.CANLI)) if (v.kare) for (const [i, n] of [[0, 1], [499, 500], [60, 120]]) {
    const o = v.kare(i, n).map(k => k.offset).filter(x => x !== undefined);
    assert.ok(o.every((x, j) => x >= 0 && x <= 1 && (!j || x >= o[j - 1])) && v.sure(n) > 0);
  }
});
test("şimşek saniyede en çok birkaç kez parlar", () => {
  let gecis = 0, onceki = 0;
  for (let T = 0; T < 450; T += .02) { const g = c.simsek(T)?.g || 0; if (g > .5 && onceki <= .5) gecis++; onceki = g; }
  assert.ok(gecis > 90 && gecis <= 300, gecis);              // hız en çok 4 katına çıkar: 450 sn / 4'te bile saniyede 3'ün altı
});
