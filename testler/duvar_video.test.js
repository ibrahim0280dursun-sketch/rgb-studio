// Çalıştır: node --test testler/duvar_video.test.js   (dönüştürmenin kendisi tarayıcı ister; burada okuma ve yazma denenir)
const { test } = require("node:test"), assert = require("node:assert"), fs = require("fs"), vm = require("vm"), path = require("path");
const c = vm.createContext({ Blob, TextEncoder, DataView, Uint8Array, ArrayBuffer, Error });
vm.runInContext(fs.readFileSync(path.join(__dirname, "../program/dosyalar/arayuz/duvar/video.js"), "utf8"), c);

const u32 = (...n) => Buffer.concat(n.map(x => { const b = Buffer.alloc(4); b.writeInt32BE(x | 0); return b; }));
const kutu = (ad, ...ic) => { const d = Buffer.concat(ic); return Buffer.concat([u32(d.length + 8), Buffer.from(ad), d]); };
const tampon = b => b.buffer.slice(b.byteOffset, b.byteOffset + b.length);

function mp4({ matris = [65536, 0], ek = [] } = {}) {
  const giris = Buffer.alloc(78); giris.writeUInt16BE(640, 24); giris.writeUInt16BE(360, 26);
  const stbl = kutu("stbl", kutu("stsd", u32(0, 1), kutu("avc1", giris, kutu("avcC", Buffer.from([1, 0x64, 0, 0x28, 255])))),
    kutu("stts", u32(0, 1, 4, 512)), kutu("ctts", u32(0, 3, 1, 512, 1, 1536, 2, 0)), kutu("stss", u32(0, 1, 1)),
    kutu("stsc", u32(0, 2, 1, 3, 1, 2, 1, 1)), kutu("stsz", u32(0, 0, 4, 10, 20, 30, 40)), kutu("stco", u32(0, 2, 8, 100)));
  return Buffer.concat([kutu("mdat", Buffer.alloc(200)), kutu("moov", ...ek,
    kutu("trak", kutu("mdia", kutu("hdlr", u32(0, 0), Buffer.from("soun")))),
    kutu("trak", kutu("tkhd", Buffer.alloc(40), u32(...matris)), kutu("mdia", kutu("mdhd", u32(0, 0, 0, 15360, 2048)),
      kutu("hdlr", u32(0, 0), Buffer.from("vide")), kutu("minf", stbl))))]);
}

test("mp4: kareler, zamanlar ve biçim okunur; ses izi atlanır", () => {
  const m = c.mp4Oku(tampon(mp4()));
  assert.equal(m.codec, "avc1.640028"); assert.deepEqual([m.en, m.boy, m.donus], [640, 360, 0]);
  assert.deepEqual(Array.from(m.kareler, k => [k.yer, k.boy, k.anahtar]), [[8, 10, true], [18, 20, false], [38, 30, false], [100, 40, false]]);
  assert.deepEqual(Array.from(m.kareler, k => k.zaman), [0, 100000, 33333, 66667]);       // B kareleri: gösterim sırası farklı
  assert.equal(m.sure, 133333);
});
test("mp4: telefonla dik çekilen videonun dönüşü", () => assert.equal(c.mp4Oku(tampon(mp4({ matris: [0, 65536] }))).donus, 1));
test("mp4: bozuk, yarım, parçalı ve başka dosyalar anlaşılır hata verir", () => {
  const d = mp4();
  for (const b of [Buffer.alloc(0), Buffer.from("merhaba dünya, video değilim"), d.subarray(0, d.length - 50), mp4({ ek: [kutu("mvex")] })])
    assert.throws(() => c.mp4Oku(tampon(b)), /bozuk|değil|Parçalı/);
});
test("mp4: büyük dosyanın yalnızca başlıkları ve moov kutusu okunur", async () => {
  const d = mp4(), buyuk = 5e9, okunan = [];                  // 5 GB'lık mdat, 64 bit boy; moov en sonda
  const bas = Buffer.concat([u32(1), Buffer.from("mdat"), Buffer.alloc(8)]); bas.writeBigUInt64BE(BigInt(buyuk), 8);
  const moov = d.subarray(208), al = async (b, s) => { okunan.push(s - b); return tampon(Buffer.from(b < 16 ? bas.subarray(b, s) : moov.subarray(b - buyuk, s - buyuk))); };
  const m = c.mp4Oku(await c.moovAl(al, buyuk + moov.length), buyuk + moov.length);
  assert.equal(m.kareler.length, 4); assert.deepEqual(okunan, [16, 16, moov.length]);
  await assert.rejects(c.moovAl(async (b, s) => tampon(Buffer.from("merhaba dunya, degilim".slice(b, s))), 22), /değil/);
});
test("webm: dizindeki konumlar kümelerin gerçek yeridir", async () => {
  const p = (zaman, anahtar) => ({ veri: new Uint8Array(300), zaman, anahtar });
  const b = Buffer.from(await c.webmYaz({ codec: "V_VP9", en: 4, boy: 2, sure: 3000, kumeler: [[p(0, true), p(1000, false)], [p(2000, true)]].map(c.kumeYap) }).arrayBuffer());
  const bolum = b.indexOf(Buffer.from([0x18, 0x53, 0x80, 0x67])) + 12, konumlar = [];
  assert.equal(b.length - bolum, Number(b.readBigUInt64BE(bolum - 8) & 0xFFFFFFFFFFFFFFn));
  for (let i = bolum; (i = b.indexOf(Buffer.from([0xF1, 1, 0, 0, 0, 0, 0, 0, 8]), i)) > 0; i += 17) konumlar.push(Number(b.readBigUInt64BE(i + 9)));
  assert.equal(konumlar.length, 2);
  for (const k of konumlar) assert.equal(b.readUInt32BE(bolum + k), 0x1F43B675);
});
