// Sistem sayfası: hesap (Project Ads taslağı), temalar, başlangıç, ikon, kare hızı, paketler, tepsi, sıfırlama.
// Python: Kopru.sistem ve tema_* / otomatik_baslat / fps / ...
"use strict";

sayfalar.sistem = (() => {
  let guncelYazi = null, guncelMetin = "";

  function kart(baslik, ...icerik) {
    const k = el("section", "kart");
    k.append(el("h2", null, baslik), ...icerik);
    return k;
  }
  const aciklama = t => el("p", "aciklama", t);
  const sira = (...d) => { const x = el("div", "dizi ust-bosluk"); x.append(...d); return x; };
  const tazele = async () => ciz(await py("sistem"));

  // ---- Project Ads taslağı: hesap / destek ekranı (henüz çalışmıyor, yalnızca görünüm) ----
  function hesapKarti(v) {
    const k = kart("Hesap ve destek"), h = k.querySelector("h2"), r = el("span", "rozet sag", "PROJECT ADS TASLAĞI · YAKINDA");
    h.append(r);
    const ust = el("div", "hesap"), yazi = el("div");
    yazi.append(el("div", "buyuk", "Misafir"), aciklama("Giriş yapınca ayarların, modların ve temaların bütün bilgisayarlarında aynı olur. Destekçiler reklam görmez."));
    ust.append(el("div", "avatar", "M"), yazi);
    const sayilar = el("div", "sayilar");
    for (const [buyuk, kucuk] of [[v.hesap.modlar, "kendi modun"], [v.hesap.temalar, "kendi teman"], ["Ücretsiz", "sürüm"]]) {
      const d = el("div");
      d.append(el("b", null, buyuk), el("span", "aciklama", kucuk));
      sayilar.append(d);
    }
    const yakinda = ne => bilgi(`${ne} Project Ads ile gelecek. Bu ekran şimdilik taslak.`);
    const giris = el("input");
    giris.type = "text"; giris.value = v.hesap.anahtar; giris.style.flex = "1";
    const var_ = !!v.hesap.anahtar;
    const dugmeler = el("div", "dizi iki ust-bosluk");
    dugmeler.append(dugme("Giriş yap", "ana", () => yakinda("Giriş")), dugme("Hesap oluştur", "", () => yakinda("Hesap oluşturma")),
      dugme("♥  Destek ol", "onay", async () => {
        if (await onayla("Destek sayfası (GitHub Sponsors) açılsın mı?\n\nTaslak: henüz RGB Studio'nun kendi destek sayfası yok, genel sayfa açılır.")) py("destek");
      }),
      dugme("Reklamları kaldır", "", () => giris.focus()));
    k.append(ust, sayilar, dugmeler,
      sira(el("span", null, "Destekçi anahtarı"), giris,
        dugme(var_ ? "Kaldır" : "Uygula", "kucuk " + (var_ ? "tehlike" : "onay"), async () => { await py("anahtar", var_ ? "" : giris.value); location.reload(); })),
      el("p", "aciklama" + (var_ ? " iyi" : ""), var_ ? "✓ Destekçi anahtarı girildi: reklamlar gizli."
        : "Destek olanlara gönderilen anahtarı buraya yapıştır; reklamlar kalkar. (Taslak: şimdilik her anahtar kabul edilir, doğrulama Project Ads'te.)"));
    return k;
  }

  // ---- temalar ----
  async function temaDuzenle(ad) {
    const b = await py("tema_bilgi", ad), c = b.renkler;
    const p = pencereAc(ad ? "Temayı düzenle" : "Tema oluştur", true), g = p.govde;
    const isim = el("input");
    isim.type = "text"; isim.value = b.ad;
    const izgara = el("div", "tema-duzen ust-bosluk"), onizleme = el("div", "tema-kutu ust-bosluk");
    const onizle = () => {
      onizleme.style.cssText = `background:${c.card};border-color:${c.line};color:${c.text}`;
      onizleme.replaceChildren(el("div", null, "Önizleme: örnek yazı"));
      const d = el("div", "dizi ust-bosluk");
      for (const k of ["accent", "success", "danger"]) {
        const x = el("span", null, " Düğme ");
        x.style.cssText = `background:${c[k]};color:#fff;padding:5px 12px;border-radius:8px;border:${c.outline}px solid rgba(255,255,255,.35)`;
        d.append(x);
      }
      const y = el("span", null, "Cihaz satırı");
      y.style.cssText = `background:${c.surface};padding:5px 12px;border-radius:8px`;
      d.append(y);
      onizleme.append(d);
      onizleme.style.boxShadow = `0 0 0 12px ${c.bg}`;
      onizleme.style.margin = "24px 12px 12px";
    };
    for (const [k, etiket] of b.anahtarlar) izgara.append(el("span", null, etiket), renkGirisi(c[k], v => { c[k] = v; onizle(); }));
    g.append(el("div", "aciklama", "Temanın adı"), isim, izgara, el("div", "baslik-alt", "Düğme animasyonu ve çerçevesi"));
    for (const [k, etiket, enAz, enCok] of b.secenekler) {
      const s = kaydirici("", enAz, enCok, c[k], x => x, x => { c[k] = x; onizle(); });
      g.append(el("div", "aciklama", etiket), s);
    }
    g.append(onizleme);
    onizle();
    const kaydet = async uygula => {
      const hata = await py("tema_kaydet", ad, isim.value, c, uygula);
      if (hata) return bilgi(hata);
      p.kapat(true);
    };
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => kaydet(false)),
      dugme("Kaydet ve uygula", "onay", () => kaydet(true)));
    if (await p.bitti) { temaYaz((await py("durum")).tema); tazele(); }
  }

  async function temaPaylas(ad) {
    const kod = await py("tema_kod", ad), p = pencereAc(`“${ad}” temasını paylaş`, true), t = el("textarea");
    t.value = kod; t.readOnly = true;
    p.govde.append(aciklama("Paylaşım kodu. Arkadaşın Sistem > Tema > İçe aktar ile ekleyebilir."), t);
    p.alt.append(dugme("Dosyaya kaydet…", "sol", async () => { const r = await py("tema_dosyaya", ad); if (!hataVarsa(r) && r) bilgi("Kaydedildi: " + r.yol); }),
      dugme("Kodu kopyala", "onay", () => { t.select(); document.execCommand("copy"); }), dugme("Kapat", "", () => p.kapat(null)));
  }

  async function temaIceAktar() {
    const p = pencereAc("Tema içe aktar", true), t = el("textarea");
    t.placeholder = "Paylaşım kodunu buraya yapıştır";
    p.govde.append(t);
    const bitir = r => { if (r && !hataVarsa(r)) p.kapat(true); };
    p.alt.append(dugme("Dosyadan…", "sol", async () => bitir(await py("tema_dosyadan"))), dugme("Vazgeç", "tehlike", () => p.kapat(null)),
      dugme("Ekle", "onay", async () => bitir(await py("tema_ice", t.value))));
    if (await p.bitti) tazele();
  }

  function temaKarti(v) {
    const kutular = el("div", "temalar");
    for (const t of v.temalar) {
      const c = t.renkler, k = el("div", "tema-kutu"), ornek = el("div", "ornekler"), d = el("div", "dizi");
      const secili = t.ad === v.tema;
      k.style.cssText = `background:${c.card};color:${c.text};border-color:${secili ? c.accent : c.line}`;
      for (const renk of Object.values(c)) { const s = el("span"); s.style.background = renk; ornek.append(s); }
      const uygula = dugme(secili ? "Kullanılıyor" : "Uygula", "kucuk", async () => { if (!secili) { temaYaz(await py("tema_uygula", t.ad)); tazele(); } });
      uygula.style.cssText = secili ? `color:${c.accent};border-color:${c.accent};background:none` : `background:${c.accent};color:#fff;border-color:${c.accent}`;
      d.append(uygula);
      if (t.benim) d.append(dugme("✎", "kucuk", () => temaDuzenle(t.ad)),
        dugme("🗑", "kucuk", async () => { if (await onayla(`'${t.ad}' teması silinsin mi?`, "Sil", true)) { temaYaz(await py("tema_sil", t.ad)); tazele(); } }));
      d.append(dugme("⇪", "kucuk", () => temaPaylas(t.ad)));
      k.append(el("b", null, t.ad), ornek, d);
      kutular.append(k);
    }
    const sekil = el("div");
    const sekilCiz = () => sekil.replaceChildren(secenekler([{ k: "koseli", ad: "Köşeli" }, { k: "hafif", ad: "Hafif köşeli" }, { k: "yassi", ad: "Yassı" }],
      durumu.sekil, k => { sekilYaz(k); py("ayar", "ui_shape", k); sekilCiz(); }));
    sekilCiz();
    const arka = el("div");
    // Wallpaper Engine (Steam) kütüphanesinden seçim: önizlemeli liste; tıklanan hemen arka plan olur.
    async function duvarSec() {
      const liste = await py("duvar_kagitlari"), p = pencereAc("Wallpaper Engine'den arka plan seç", true), kutular = el("div", "we-liste");
      for (const d of liste) {
        const k = el("button", "we-kutu" + (durumu.arkaplan === "we" && durumu.duvar?.id === d.id ? " secili" : "")), r = el("img");
        r.src = d.onizleme || ""; r.alt = ""; r.loading = "lazy";
        k.append(r, el("b", null, d.ad), el("span", null, d.dosya ? "Hareketli" : "Durağan resim"));
        k.addEventListener("click", async () => { const s = await py("duvar_sec", d.id); if (!hataVarsa(s)) { arkaplanYaz("we", s); p.kapat(true); } });
        kutular.append(k);
      }
      p.govde.append(liste.length ? kutular : aciklama("Wallpaper Engine bulunamadı ya da kütüphanende kullanılabilir duvar kağıdı yok."),
        aciklama("Video türündekiler hareketli oynar. Scene türündekileri yalnızca Wallpaper Engine çizebildiği için durağan önizleme resmi kullanılır; web türündekiler listelenmez."));
      p.alt.append(dugme("Kapat", "", () => p.kapat(null)));
      await p.bitti;
      arkaCiz();
    }
    const arkaCiz = () => arka.replaceChildren(secenekler([{ k: "duz", ad: "Düz" }, { k: "aurora", ad: "Aurora" }, { k: "spektrum", ad: "Spektrum" }, { k: "we", ad: "Wallpaper Engine…" }],
      durumu.arkaplan, k => { if (k === "we") return duvarSec(); arkaplanYaz(k); py("ayar", "ui_bg", k); arkaCiz(); }),
      ...(durumu.arkaplan === "we" ? [kaydirici("Görünürlük", 10, 100, durumu.gorunurluk, v => "%" + v, v => camYaz(v, durumu.bulaniklik), v => py("ayar", "ui_bg_alpha", v))] : []),
      kaydirici("Bulanıklık", 0, 30, durumu.bulaniklik, v => v + " px", v => camYaz(durumu.gorunurluk, v), v => py("ayar", "ui_blur", v)));
    arkaCiz();
    return kart("Tema", kutular, sira(dugme("＋  Yeni tema oluştur", "", () => temaDuzenle(null)), dugme("⇩  İçe aktar", "", temaIceAktar)),
      el("div", "baslik-alt", "Şekil (düğmeler, kartlar, satırlar)"), sekil,
      el("div", "baslik-alt", "Arka plan (bütün sayfalarda)"), arka,
      aciklama("Boşluk, yazı boyu gibi öteki görünüm ayarları program klasöründeki arayuz/stil.css dosyasının başından değiştirilir."));
  }

  // ---- Telefondan kontrol: aç / kapat, eşleşme kodu, eşleşmiş telefonlar (Python: telefon, telefon_ac / _kod / _unut) ----
  function telefonKarti() {
    const k = kart("Telefondan kontrol", aciklama("Aynı Wi-Fi'daki telefondan ışıkları ve fanları yönet. Kapalıyken program ağa açılmaz."));
    const govde = el("div");
    k.append(govde);
    let kod = null, kodQr = null, bitis = 0, yoklama = null;
    function qrCiz(satirlar) {       // Python: telefon.qr; 4 modül beyaz kenar, modül başına 5 px
      const n = satirlar.length + 8, c = el("canvas");
      c.width = c.height = n;
      const g = c.getContext("2d");
      g.fillStyle = "#fff"; g.fillRect(0, 0, n, n);
      g.fillStyle = "#000";
      satirlar.forEach((s, y) => [...s].forEach((h, x) => { if (h === "1") g.fillRect(x + 4, y + 4, 1, 1); }));
      c.style.cssText = `width:${n * 5}px;height:${n * 5}px;image-rendering:pixelated;display:block;margin:10px 0;border-radius:6px`;
      return c;
    }
    const durdur = () => { clearInterval(yoklama); yoklama = null; };

    function ciz(v) {
      const parca = [onayKutusu("Telefondan kontrole izin ver", v.acik, async a => {
        kod = null;
        const r = await py("telefon_ac", a);
        if (r.hata) bilgi(r.hata);
        ciz(r);
      })];
      if (v.hata) parca.push(aciklama(v.hata));
      if (v.acik) {
        parca.push(qrCiz(kod && kodQr || v.qr), el("p", "metin", "Telefonun kamerasıyla QR kodu okut ya da tarayıcıya yaz: " + v.adres));
        parca.push(sira(dugme("＋  Telefon ekle", "ana", async () => {
          const r = await py("telefon_kod");
          if (r.hata) return bilgi(r.hata);
          kod = r.kod; kodQr = r.qr;
          bitis = Date.now() + r.sure * 1000;
          durdur();
          yoklama = setInterval(yokla, 2000);       // yeni eşleşen telefon listeye düşsün
          ciz(await py("telefon"));
        })));
        if (kod) {
          const b = el("div", "metin", kod);
          b.style.cssText = "font-size:32px;letter-spacing:6px;font-weight:700;margin:10px 0 2px";
          parca.push(b, aciklama("2 dakika geçerli. QR kodu şimdi okutursan kod kendiliğinden girilir; ya da telefonda bu kodu elle gir."));
        }
        for (const ad of v.telefonlar) {
          const satir = el("div", "dizi ust-bosluk");
          satir.append(el("span", "metin", ad), dugme("Unut", "tehlike", async () => {
            if (await onayla(`"${ad}" unutulsun mu? Bu telefon yeniden eşleşmeden kontrol edemez.`, "Unut", true)) ciz(await py("telefon_unut", ad));
          }));
          parca.push(satir);
        }
      }
      govde.replaceChildren(...parca);
    }

    async function yokla() {
      if (!k.isConnected || Date.now() > bitis) { durdur(); kod = null; }       // süre doldu: kod kaybolur
      if (k.isConnected) ciz(await py("telefon"));
    }

    py("telefon").then(ciz);
    return k;
  }

  function ciz(v) {
    const kok = document.getElementById("ss-govde");
    if (!kok) return;
    guncelYazi = el("span", "aciklama", guncelMetin || `Şu anki sürüm: ${v.surum}`);
    guncelYazi.style.margin = "0";
    const oto = onayKutusu("Windows açılınca otomatik başlat (Görev Yöneticisi > Başlangıç uygulamaları listesinde 'RGB Studio' olarak görünür)", v.otomatik, async a => {
      const r = await py("otomatik_baslat", a);
      hataVarsa(r);
      oto.querySelector("input").checked = r.acik;
    });
    const baslangic = kart("Başlangıç", oto,
      onayKutusu("Pencereyi kapatınca arka planda (sistem tepsisinde) çalışsın", v.tepside, a => py("ayar", "keep_in_tray", a)),
      onayKutusu(`Açılışta yeni sürümü denetle, varsa kendiliğinden kur (şu anki sürüm ${v.surum})`, v.guncelle, a => py("ayar", "auto_update", a)),
      sira(dugme("⟳  Güncellemeleri şimdi denetle", "", () => { guncelYazi.textContent = "Denetleniyor…"; py("guncelleme_denetle"); }), guncelYazi));
    if (!v.tepsi_var) baslangic.append(el("p", "kotu", "Sistem tepsisi için pystray ve pillow paketleri gerekli."));
    for (const o of baslangic.querySelectorAll(".onay")) o.style.marginBottom = "6px";

    const paket = v.eksik.length
      ? kart("Paketler", el("p", "kotu metin", "Eksik: " + v.eksik.join(", ")), sira(dugme("Eksik paketleri kur", "ana", () => py("paket_kur"))))
      : kart("Paketler", el("div", "iyi", "Hepsi kurulu ✓"));

    const tepsi = el("div", "dizi");
    for (const t of v.tepsi) tepsi.append(onayKutusu(t.ad, t.acik, a => py("tepsi_ogesi", t.k, a)));

    kok.replaceChildren(
      hesapKarti(v), temaKarti(v), baslangic, telefonKarti(),
      kart("İkon ve kısayol", el("p", "metin", v.ikon ? "Özel ikon: " + v.ikon : "Yerleşik RGB Studio ikonu"),
        sira(dugme("İkonu değiştir", "", async () => ciz(await py("ikon", true))), dugme("Varsayılan ikon", "", async () => ciz(await py("ikon", false))),
          dugme("Masaüstüne kısayol oluştur", "", async () => bilgi(await py("kisayol_olustur")))),
        aciklama("İkon tepsi simgesinde ve kısayolda kullanılır.")),
      kart("Kare hızı", aciklama("Işıkların saniyede kaç kez yenileneceği. Yüksek değer daha akıcıdır ama işlemciyi daha çok kullanır; cihaz ya da OpenRGB yetişemezse gerçek hız düşük kalır (Cihazlar sayfasında her cihazın yanında yazar)."),
        sira(secenekler(v.fpsler.map(n => ({ k: n, ad: n + " FPS" })), v.fps, async n => ciz(await py("fps", n))))),
      paket,
      kart("Sistem simgesi menüsü", aciklama("Saatin yanındaki simgeye sağ tıklayınca görünecekler ('Göster' ve 'Çıkış' her zaman var):"), sira(tepsi)),
      kart("Sıfırlama", aciklama("Bütün ayarlar (renkler, modların, yerleşim, gruplar, fanlar, tema) ilk kurulumdaki hâline döner ve program yeniden başlar."),
        sira(dugme("⟲  Bütün ayarları sıfırla", "tehlike", async () => {
          if (await onayla("Bütün ayarlar silinip ilk hâline dönsün mü? Program yeniden başlayacak. Bu geri alınamaz.", "Sıfırla", true)) py("sifirla");
        })),
        aciklama("Programı kaldır: RGB Studio kapanır ve kaldırma penceresi açılır. Kurulumun yüklediği her şey (kısayollar, Windows açılışında başlatma, RGB Studio.exe, istersen OpenRGB, PawnIO, Python paketleri ve program klasörü) kurulumun tersi sırayla kaldırılır."),
        sira(dugme("🗑  Programı kaldır", "tehlike", async () => {
          if (!(await onayla("RGB Studio kaldırılsın mı? Program kapanacak ve kaldırma penceresi açılacak; orada her adımı tek tek sorar.", "Kaldır", true))) return;
          const hata = await py("kaldir");
          if (hata) bilgi(hata);
        }))),
      kart("Geliştirici", aciklama("Reklam alanlarını test etmek için: açınca örnek reklam kartları görünür (kenar menüde ve sayfanın altında; gerçek reklam yok, internete bağlanmaz)."),
        sira(dugme(v.reklam_test ? "🛠  Reklam alanlarını gizle" : "🛠  Reklam alanlarını göster", v.reklam_test ? "secili" : "", async () => { await py("reklam_test"); location.reload(); }))));
  }

  return {
    async ac() { guncelMetin = ""; await tazele(); },
    olay(ad, veri) {
      if (ad === "guncelleme" && guncelYazi) guncelYazi.textContent = guncelMetin = veri;
      else if (ad === "surum_notu" && veri.yeni && guncelYazi) guncelYazi.textContent = guncelMetin = `Yeni sürüm var: ${veri.surum}`;
    },
  };
})();
