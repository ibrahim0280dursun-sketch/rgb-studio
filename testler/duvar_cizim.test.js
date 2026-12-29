// Çalıştır: node --test testler/duvar_cizim.test.js
const { test } = require("node:test"), assert = require("node:assert"), fs = require("fs"), vm = require("vm"), path = require("path");
const c = vm.createContext({});
vm.runInContext(["../gercek-hava", "ogeler", "hava", "net", "cizim"].map(d => fs.readFileSync(path.join(__dirname, `../program/dosyalar/arayuz/duvar/${d}.js`), "utf8")).join("\n") + "\nglobalThis.OGE_ILK = OGE_ILK; globalThis.yaziyla = yaziyla; globalThis.selam = selam; globalThis.HAVA = HAVA; globalThis.HAVA_KODU = HAVA_KODU; globalThis.SEHIR = SEHIR; globalThis.havaKayit = havaKayit; Object.assign(globalThis, { kalanSaat, kalanGun, havaSimge, yonAd, der }); globalThis.HAVA_ILK = HAVA_ILK; globalThis.Hava = Hava; globalThis.MODEL = MODEL; globalThis.KELIME = KELIME; globalThis.evreAd = evreAd; globalThis.ayEvresi = ayEvresi; globalThis.yilGunu = yilGunu; globalThis.jetonlu = jetonlu; globalThis.CANLI = CANLI; globalThis.Sahne = Sahne; globalThis.yilOrani = yilOrani; globalThis.matrisNokta = matrisNokta;", c);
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
// ---- gerçek hava ----
// sahte saat, depo ve internet; yanit: gelen hava ya da null (internet yok)
function havaKur() {
  const d = { an: 1e12, yanit: { temperature_2m: 6.6, weather_code: 61, is_day: 1 }, tahmin: {}, istekler: [], depo: {} };
  c.Date = class extends Date { static now() { return d.an; } };
  c.localStorage = { getItem: k => d.depo[k] ?? null, setItem(k, v) { d.depo[k] = v; } };
  c.fetch = async adres => { d.istekler.push(adres); if (!d.yanit) throw new TypeError("internet yok"); return { ok: true, json: async () => ({ current: d.yanit, ...d.tahmin }) }; };
  c.havaKayit.clear();
  d.efekt = (ek = {}) => c.gercekHava({ ...c.HAVA_ILK, tur: "gercek", sehir: "Ankara", ...ek });
  return d;
}
const DK = 60e3;
test("gerçek hava: hava kodu -> efekt", async () => {
  const beklenen = { yok: [0, 1, 2, 3], sis: [45, 48], yagmur: [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82], kar: [71, 73, 75, 77, 85, 86], firtina: [95, 96, 97, 99] };
  assert.deepEqual(Object.keys(c.HAVA_KODU).map(Number), Object.values(beklenen).flat().sort((a, b) => a - b));
  for (const [tur, kodlar] of Object.entries(beklenen)) for (const kod of kodlar) {
    const d = havaKur(); d.yanit.weather_code = kod; await c.havaTazele("Ankara");
    assert.equal(d.efekt().tur, tur, "kod " + kod); assert.equal(d.efekt().renk, c.HAVA[tur].renk); assert.equal(d.efekt({ renk: "#123456" }).renk, "#123456");
  }
  const d = havaKur(); d.yanit.weather_code = 42; await c.havaTazele("Ankara"); assert.equal(d.efekt().tur, "yok");       // tanınmayan kod
});
test("gerçek hava: elle seçilen efekt ve kayıtlı tasarım değişmez, internete çıkılmaz", () => {
  const h = { ...c.HAVA_ILK, tur: "kar" };
  assert.equal(c.gercekHava(h), h); assert.equal(c.HAVA_ILK.tur, "yok"); assert.equal(c.HAVA_ILK.sehir, "");
  const d = havaKur(), s = Object.create(c.Sahne.prototype);
  Object.assign(s, { t: { hava: h, ogeler: [{ tur: "saat" }] }, hava: { ayar: h, kur: () => assert.fail() } }); s._havaBak();
  assert.equal(d.istekler.length, 0);
});
test("gerçek hava: siteye yalnızca yuvarlanmış konum gider, 20 dakikada bir sorulur", async () => {
  assert.equal(Object.keys(c.SEHIR).length, 81);
  for (const [ad, [e, b]] of Object.entries(c.SEHIR)) assert.ok(e >= 35.8 && e <= 42.1 && b >= 25.6 && b <= 44.8 && [e, b].every(x => +x.toFixed(1) === x), ad);
  const d = havaKur();
  for (let i = 0; i < 60; i++) { await c.havaTazele("Ankara"); d.an += DK; }
  assert.equal(d.istekler.length, 3);
  assert.equal(d.istekler[0], "https://api.open-meteo.com/v1/forecast?latitude=39.9&longitude=32.9&current=temperature_2m,weather_code,is_day,apparent_temperature,relative_humidity_2m,wind_speed_10m,wind_direction_10m"
    + "&hourly=temperature_2m,weather_code,is_day,precipitation_probability&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset&forecast_hours=28&forecast_days=7&timezone=auto");
  for (const sehir of ["", undefined, "constructor", "Atlantis"]) { await c.havaTazele(sehir); assert.equal(c.havaSimdi(sehir) || null, null); assert.equal(c.havaYazi(sehir).ad, "Şehir seç"); }
  assert.equal(d.istekler.length, 3);
});
test("gerçek hava: internet yokken son bilinen havayla sürer, çok eskiyince efekt kapanır, gelince döner", async () => {
  const d = havaKur(); await c.havaTazele("Ankara"); d.yanit = null;
  for (let dk = 0; dk < 175; dk++) { d.an += DK; await c.havaTazele("Ankara"); assert.equal(d.efekt().tur, "yagmur", dk + ". dakika"); }
  assert.ok(d.istekler.length <= 33, d.istekler.length);     // olmayan istek 5 dakikada bir yinelenir
  c.havaKayit.clear(); assert.equal(d.efekt().tur, "yagmur");       // bilgisayar internetsiz yeniden açıldı: depodan okunur
  d.an += 6 * DK; await c.havaTazele("Ankara"); assert.equal(d.efekt().tur, "yok"); assert.deepEqual({ ...c.havaYazi("Ankara") }, { derece: "–", ad: "Hava bilgisi yok", simge: "" });
  d.yanit = { temperature_2m: -3.4, weather_code: 73, is_day: 0 }; d.an += 6 * DK; await c.havaTazele("Ankara");
  assert.equal(d.efekt().tur, "kar"); assert.equal(c.havaYazi("Ankara").derece, "-3°");
  d.yanit = { temperature_2m: null }; d.an += 21 * DK; await c.havaTazele("Ankara"); assert.equal(d.efekt().tur, "kar");       // bozuk yanıt eldekini silmez
  const bos = havaKur(); bos.yanit = null; await c.havaTazele("Ankara"); assert.equal(bos.efekt().tur, "yok");       // hiç okunmadı
  bos.depo["hava2-Ankara"] = "{bozuk"; c.havaKayit.clear(); assert.equal(bos.efekt().tur, "yok");
  c.localStorage = { getItem() { throw new Error(); }, setItem() { throw new Error(); } }; bos.yanit = { temperature_2m: 1, weather_code: 95 }; c.havaKayit.clear(); await c.havaTazele("Ankara"); assert.equal(bos.efekt().tur, "firtina");
});
test("gerçek hava: tahmin saklanır, geçmiş saat ve gün atlanır; tahminsiz yanıt da çalışır", async () => {
  const d = havaKur(); await c.havaTazele("Ankara"); assert.equal(c.havaSimdi("Ankara").saatler.length, 0);       // telefon yalnızca şu anı ister
  d.an += 21 * DK; d.yanit.wind_direction_10m = 350;
  d.tahmin = { hourly: { time: ["2026-12-28T09:00", "2026-12-28T10:00", "2026-12-28T11:00"], temperature_2m: [1, 2, 3], weather_code: [0, 0, 61], is_day: [1, 0, 1], precipitation_probability: [0, 5, 80] },
    daily: { time: ["2026-12-27", "2026-12-28", "2026-12-29"], weather_code: [0, 3, 71], temperature_2m_max: [5, 6, 7], temperature_2m_min: [-1, null, -3], sunrise: [], sunset: [] } };
  await c.havaTazele("Ankara"); c.havaKayit.clear();         // depodan okununca da durur
  const h = c.havaSimdi("Ankara"), n = new Date(2026, 11, 28, 10, 30);
  assert.deepEqual(Array.from(c.kalanSaat(h, n, 9), s => s.derece), [2, 3]); assert.deepEqual(Array.from(c.kalanGun(h, n, 9), g => g.cok), [6, 7]);
  assert.equal(c.havaSimge(h.saatler[1]), "🌙"); assert.equal(c.yonAd(h.yon), "Kuzeyden"); assert.equal(c.der(h.gunler[1].az), "–");
});
test("gerçek hava: dışarıdaki hava değişince efekt kendiliğinden değişir", async () => {
  const d = havaKur(), kurulan = [], s = Object.create(c.Sahne.prototype), h = { ...c.HAVA_ILK, tur: "gercek", sehir: "Ankara" };
  Object.assign(s, { t: { hava: h, ogeler: [] }, hava: { ayar: { tur: "yok" }, kur(a) { this.ayar = a; kurulan.push(a.tur); } } });
  const tur = async () => { s._havaBak(); await new Promise(setImmediate); s._havaBak(); };
  await tur(); d.an += 21 * DK; d.yanit = { temperature_2m: 20, weather_code: 0, is_day: 1 }; await tur(); await tur();
  assert.deepEqual(kurulan, ["yagmur", "yok"]);
});
test("şimşek saniyede en çok birkaç kez parlar", () => {
  let gecis = 0, onceki = 0;
  for (let T = 0; T < 450; T += .02) { const g = c.simsek(T)?.g || 0; if (g > .5 && onceki <= .5) gecis++; onceki = g; }
  assert.ok(gecis > 90 && gecis <= 300, gecis);              // hız en çok 4 katına çıkar: 450 sn / 4'te bile saniyede 3'ün altı
});
