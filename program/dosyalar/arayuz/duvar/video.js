// MP4 / MOV -> WebM. Wallpaper Engine sayfa içinde MP4 oynatmaz. Çözme ve sıkıştırma tarayıcının kendisinindir (WebCodecs,
// varsa ekran kartıyla); burada yalnızca MP4 kutuları okunur ve WebM yazılır. Ses alınmaz: arka plan videosu sessizdir.

const PARCA = 16 << 20, EN_COK_FPS = 60;

// ---- MP4 okuma ----
function kutular(v, bas, son) {
  const c = {};
  while (bas + 8 <= son) {
    let boy = v.getUint32(bas), i = bas + 8;
    const ad = String.fromCharCode(...new Uint8Array(v.buffer, bas + 4, 4));
    if (boy === 1) { boy = Number(v.getBigUint64(i)); i += 8; } else if (!boy) boy = son - bas;
    if (boy < i - bas || bas + boy > son) throw new Error("Video dosyası bozuk ya da yarım.");
    (c[ad] ||= []).push([i, bas + boy]);
    bas += boy;
  }
  return c;
}

function codecAdi(tur, b) {                                  // b: avcC / hvcC içeriği
  const onalti = n => n.toString(16).padStart(2, "0");
  if (tur.startsWith("avc")) return "avc1." + onalti(b[1]) + onalti(b[2]) + onalti(b[3]);
  let uyum = 0;
  for (let i = 0; i < 32; i++) if (b[2 + (i >> 3)] >> (7 - i % 8) & 1) uyum |= 1 << i;
  const kisit = [...b.slice(6, 12)];
  while (kisit.length && !kisit.at(-1)) kisit.pop();
  return [tur, ["", "A", "B", "C"][b[1] >> 6] + (b[1] & 31), (uyum >>> 0).toString(16), (b[1] & 32 ? "H" : "L") + b[12], ...kisit.map(k => k.toString(16).toUpperCase())].join(".");
}

// Dosyanın tamamı belleğe alınmaz: yalnızca "moov" kutusu bulunup okunur. al(bas, son) -> ArrayBuffer.
async function moovAl(al, boy) {
  for (let yer = 0; yer + 8 <= boy;) {
    const v = new DataView(await al(yer, Math.min(boy, yer + 16))), ad = String.fromCharCode(...new Uint8Array(v.buffer, 4, 4));
    let b = v.getUint32(0);
    if (b === 1 && v.byteLength === 16) b = Number(v.getBigUint64(8)); else if (!b) b = boy - yer;
    if (b < 8 || yer + b > boy) throw new Error(yer ? "Video dosyası bozuk ya da yarım." : "Bu dosya MP4 / MOV videosu değil.");
    if (ad === "moov") return al(yer, yer + b);
    yer += b;
  }
  throw new Error("Bu dosya MP4 / MOV videosu değil.");
}

// tampon: moov kutusu; dosyaBoyu: karelerin sınırı.
// {codec, ayar, en, boy, donus, sure (µs), kareler: [{yer, boy, zaman (µs), uzun (µs), anahtar}]}
function mp4Oku(tampon, dosyaBoyu = tampon.byteLength) {
  const v = new DataView(tampon), ust = kutular(v, 0, v.byteLength);
  if (!ust.moov) throw new Error("Bu dosya MP4 / MOV videosu değil.");
  const moov = kutular(v, ...ust.moov[0]);
  if (moov.mvex) throw new Error("Parçalı MP4 desteklenmiyor.");
  for (const trak of moov.trak || []) {
    const t = kutular(v, ...trak), mdia = kutular(v, ...t.mdia[0]);
    if (v.getUint32(mdia.hdlr[0][0] + 8) !== 0x76696465) continue;                         // "vide"
    const stbl = kutular(v, ...kutular(v, ...mdia.minf[0]).stbl[0]);
    const md = mdia.mdhd[0][0], olcek = v.getUint32(md + (v.getUint8(md) ? 20 : 12));
    const s = stbl.stsd[0][0] + 8, tur = String.fromCharCode(...new Uint8Array(tampon, s + 4, 4));
    const ic = kutular(v, s + 86, s + v.getUint32(s)), ayarKutu = (ic.avcC || ic.hvcC)?.[0];
    if (!ayarKutu) throw new Error(`Bu video biçimi (${tur}) desteklenmiyor.`);
    const ayar = new Uint8Array(tampon, ayarKutu[0], ayarKutu[1] - ayarKutu[0]);

    const tablo = (ad, alan) => {                            // [sayı, sonra sabit genişlikte satırlar]
      if (!stbl[ad]) return [];
      const i = stbl[ad][0][0], n = v.getUint32(i + 4), c = [];
      for (let k = 0; k < n; k++) c.push(Array.from({ length: alan }, (_, a) => v.getUint32(i + 8 + (k * alan + a) * 4)));
      return c;
    };
    const sz = stbl.stsz[0][0], sabit = v.getUint32(sz + 4), adet = v.getUint32(sz + 8);
    const yerler = stbl.co64 ? tablo("co64", 2).map(([a, b]) => a * 2 ** 32 + b) : tablo("stco", 1).map(x => x[0]);
    const anahtar = stbl.stss && new Set(tablo("stss", 1).map(x => x[0] - 1));
    const stsc = tablo("stsc", 3), kareler = [];
    let n = 0;
    yerler.forEach((yer, p) => {
      while (stsc.length > 1 && stsc[1][0] <= p + 1) stsc.shift();
      for (let k = 0; k < stsc[0][1] && n < adet; k++, n++) {
        const boy = sabit || v.getUint32(sz + 12 + n * 4);
        if (yer + boy > dosyaBoyu) throw new Error("Video dosyası bozuk ya da yarım.");
        kareler.push({ yer, boy, anahtar: !anahtar || anahtar.has(n) });
        yer += boy;
      }
    });
    let i = 0, zaman = 0;
    for (const [say, uzun] of tablo("stts", 2)) for (let k = 0; k < say && i < kareler.length; k++, i++) { Object.assign(kareler[i], { zaman, uzun }); zaman += uzun; }
    i = 0;
    for (const [say, kay] of tablo("ctts", 2)) for (let k = 0; k < say && i < kareler.length; k++, i++) kareler[i].zaman += kay | 0;
    if (!kareler.length || kareler.at(-1).uzun === undefined) throw new Error("Videoda kare bulunamadı.");
    const ilk = kareler.reduce((e, k) => Math.min(e, k.zaman), Infinity), us = x => Math.round(x * 1e6 / olcek);
    for (const k of kareler) { k.zaman = us(k.zaman - ilk); k.uzun = us(k.uzun); }
    const tk = t.tkhd[0][0], m = tk + (v.getUint8(tk) ? 52 : 40), a = v.getInt32(m) / 65536, b = v.getInt32(m + 4) / 65536;
    return { codec: codecAdi(tur, ayar), ayar, en: v.getUint16(s + 32), boy: v.getUint16(s + 34), kareler, sure: us(zaman),
             donus: (Math.round(Math.atan2(b, a) / (Math.PI / 2)) + 4) % 4 };                // telefonla dik çekilen video: çeyrek dönüş sayısı
  }
  throw new Error("Dosyada video yok.");
}

// ---- WebM yazma ----
const sayi = (n, uzunluk) => { const b = []; do { b.unshift(n % 256); n = Math.floor(n / 256); } while (n || b.length < (uzunluk || 1)); return new Uint8Array(b); };
function oge(kimlik, ...icerik) {                            // EBML öğesi: [kimlik, 8 baytlık boy, içerik] parça listesi
  const ic = icerik.flat(Infinity).map(x => typeof x === "string" ? new TextEncoder().encode(x) : x);
  const boy = sayi(ic.reduce((t, x) => t + x.byteLength, 0), 8); boy[0] = 1;
  return [sayi(kimlik), boy, ...ic];
}
const uzunlugu = p => p.reduce((t, x) => t + x.byteLength, 0);

// [{veri, zaman (ms), anahtar}] -> {zaman, anahtar, blob}. Blob'lar diske taşabilir: uzun videoda bellek dolmaz.
function kumeYap(parcalar) {
  const zaman = parcalar[0].zaman;
  return { zaman, anahtar: parcalar[0].anahtar, blob: new Blob(oge(0x1F43B675, oge(0xE7, sayi(zaman)), parcalar.map(p => {
    const bas = new Uint8Array([0x81, 0, 0, p.anahtar ? 0x80 : 0]);
    new DataView(bas.buffer).setInt16(1, p.zaman - zaman);
    return oge(0xA3, bas, p.veri);
  }))) };
}

function webmYaz({ codec, ozel, en, boy, sure, kumeler }) {
  const f = new Uint8Array(8); new DataView(f.buffer).setFloat64(0, sure);
  const bilgi = oge(0x1549A966, oge(0x2AD7B1, sayi(1e6)), oge(0x4489, f), oge(0x4D80, "Duvar Studio"), oge(0x5741, "Duvar Studio"));
  const iz = oge(0x1654AE6B, oge(0xAE, oge(0xD7, sayi(1)), oge(0x73C5, sayi(1)), oge(0x83, sayi(1)), oge(0x86, codec),
    ozel ? oge(0x63A2, ozel) : [], oge(0xE0, oge(0xB0, sayi(en)), oge(0xBA, sayi(boy)))));
  const dizin = konum => oge(0x1C53BB6B, kumeler.map(k => {
    const o = !k.anahtar ? [] : oge(0xBB, oge(0xB3, sayi(k.zaman)), oge(0xB7, oge(0xF7, sayi(1)), oge(0xF1, sayi(konum, 8))));
    konum += k.blob.size;
    return o;
  }));
  const bas = uzunlugu(bilgi) + uzunlugu(iz) + uzunlugu(dizin(0));           // konumlar 8 bayt: dizinin boyu değişmez
  const basi = [...bilgi, ...iz, ...dizin(bas)], tum = sayi(uzunlugu(basi) + kumeler.reduce((t, k) => t + k.blob.size, 0), 8); tum[0] = 1;
  const bolum = new Blob([sayi(0x18538067), tum, ...basi, ...kumeler.map(k => k.blob)]);
  return new Blob([...oge(0x1A45DFA3, oge(0x4286, sayi(1)), oge(0x42F7, sayi(1)), oge(0x42F2, sayi(4)), oge(0x42F3, sayi(8)),
    oge(0x4282, "webm"), oge(0x4287, sayi(4)), oge(0x4285, sayi(2))), bolum], { type: "video/webm" });
}

// ---- dönüştürme ----
async function sikistirici(en, boy, fps, bitrate) {
  // Ekran kartı büyük videoda 30'dan çok kareyi "desteklemem" der ama işler: hız en çok 30 bildirilir, bit hızı ona göre küçültülür
  // (kare başına düşen veri aynı kalır), karelerin gerçek zamanı değişmez.
  const framerate = Math.min(30, fps), seviye = en * boy > 4096 * 2304 ? 16 : 13;
  for (const [codec, hardwareAcceleration] of [[`av01.0.${seviye}M.08`, "prefer-hardware"], ["vp09.00.51.08", "no-preference"], ["vp8", "no-preference"]]) {
    const c = { codec, width: en, height: boy, framerate, bitrate: Math.round(bitrate * framerate / fps), hardwareAcceleration, latencyMode: "quality" };
    if ((await VideoEncoder.isConfigSupported(c).catch(() => ({}))).supported) return c;
  }
  throw new Error("Bu bilgisayarda video dönüştürülemiyor.");
}

// al(bas, son): MP4 / MOV dosyasının baytları. ilerle(0..1). durdu(): true dönerse iptal (null döner). Sonuç: WebM Blob.
async function webmeCevir(al, dosyaBoyu, ilerle, durdu) {
  const m = mp4Oku(await moovAl(al, dosyaBoyu), dosyaBoyu), yan = m.donus % 2, sn = m.sure / 1e6, asilFps = m.kareler.length / sn;
  const seyrek = asilFps > EN_COK_FPS + 1, fps = seyrek ? EN_COK_FPS : asilFps;              // 120 kare: gözle fark az, iş iki katı
  const en = (yan ? m.boy : m.en) & ~1, boy = (yan ? m.en : m.boy) & ~1;                    // sıkıştırıcı çift sayı ister
  const kaynakHizi = uzunluk => uzunluk * 8 / sn;
  const bitrate = Math.round(Math.max(1e6, Math.min(en * boy * fps * .07, kaynakHizi(m.kareler.reduce((t, k) => t + k.boy, 0)) * 1.1)));
  const ayar = { codec: m.codec, description: m.ayar, codedWidth: m.en, codedHeight: m.boy };
  if (!(await VideoDecoder.isConfigSupported(ayar).catch(() => ({}))).supported) throw new Error(`Bu videonun biçimi (${m.codec}) bu bilgisayarda açılamıyor.`);
  const c = await sikistirici(en, boy, fps, bitrate), kumeler = [];
  let parcalar = [], ilk = true, hata = null, ozel = null, sonKare = -Infinity, uyandir = () => {};
  const olmadi = e => { hata = e; uyandir(); };
  const kodla = new VideoEncoder({
    error: olmadi,
    output(p, bilgi) {
      const veri = new Uint8Array(p.byteLength); p.copyTo(veri);
      if (parcalar.length && p.timestamp / 1000 - parcalar[0].zaman >= 2000) { kumeler.push(kumeYap(parcalar)); parcalar = []; }
      parcalar.push({ veri, zaman: Math.round(p.timestamp / 1000), anahtar: p.type === "key" });
      const d = bilgi?.decoderConfig?.description;
      if (d) ozel = new Uint8Array(ArrayBuffer.isView(d) ? d.buffer.slice(d.byteOffset, d.byteOffset + d.byteLength) : d.slice(0));
    },
  });
  kodla.configure(c);
  const tuval = m.donus || en !== m.en || boy !== m.boy ? new OffscreenCanvas(en, boy) : null, ctx = tuval?.getContext("2d");
  const coz = new VideoDecoder({
    error: olmadi,
    output(k) {
      if (seyrek && k.timestamp - sonKare < 1e6 / EN_COK_FPS - 2000) return k.close();
      sonKare = k.timestamp;
      let kare = k;
      if (tuval) {
        ctx.setTransform(1, 0, 0, 1, en / 2, boy / 2); ctx.rotate(m.donus * Math.PI / 2);
        ctx.drawImage(k, -m.en / 2, -m.boy / 2);
        kare = new VideoFrame(tuval, { timestamp: k.timestamp, duration: k.duration ?? undefined }); k.close();
      }
      // Anahtar kare yalnızca başta: ekran kartı onu soluk çıkarıyor, her 2 saniyede bir olsa görüntü nabız gibi atardı.
      // Duvar kağıdı yalnızca başa sarılır, ortasına atlanmaz.
      if (!hata && kodla.state === "configured") kodla.encode(kare, { keyFrame: ilk });
      ilk = false;
      kare.close();
    },
  });
  coz.configure(ayar);
  coz.ondequeue = kodla.ondequeue = () => uyandir();
  let dilim = new ArrayBuffer(0), dilimBas = 0;
  try {
    for (const [i, k] of m.kareler.entries()) {
      while (!hata && (coz.decodeQueueSize > 8 || kodla.encodeQueueSize > 8)) await new Promise(r => { uyandir = r; });
      if (hata) throw hata;
      if (durdu()) return null;
      if (k.yer < dilimBas || k.yer + k.boy > dilimBas + dilim.byteLength) {
        dilimBas = k.yer; dilim = await al(dilimBas, Math.min(dosyaBoyu, dilimBas + Math.max(PARCA, k.boy)));
      }
      coz.decode(new EncodedVideoChunk({ type: k.anahtar ? "key" : "delta", timestamp: k.zaman, duration: k.uzun, data: new Uint8Array(dilim, k.yer - dilimBas, k.boy) }));
      if (i % 10 === 0) ilerle(i / m.kareler.length);
    }
    await coz.flush(); await kodla.flush();
    if (hata) throw hata;
    if (parcalar.length) kumeler.push(kumeYap(parcalar));
    if (!kumeler.length) throw new Error("Videodan kare çıkarılamadı.");
    if (durdu()) return null;
  } finally {
    for (const x of [coz, kodla]) if (x.state !== "closed") x.close();
  }
  const av1 = c.codec.startsWith("av01");
  return webmYaz({ codec: av1 ? "V_AV1" : c.codec === "vp8" ? "V_VP8" : "V_VP9", ozel: ozel || (av1 ? new Uint8Array([0x81, 13, 0x0C, 0]) : null),
                   en, boy, sure: m.sure / 1000, kumeler });
}
