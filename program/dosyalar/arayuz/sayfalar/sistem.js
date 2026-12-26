// Sistem sayfası: hesap (Project Ads taslağı), başlangıç, kısayol, kare hızı, paketler, tepsi, sıfırlama.
// Python: Kopru.sistem, otomatik_baslat / fps / ...
"use strict";

sayfalar.sistem = (() => {
  let guncelYazi = null, guncelMetin = "";

  const sira = (...d) => { const x = el("div", "dizi ust-bosluk"); x.append(...d); return x; };
  const tazele = async () => ciz(await py("sistem"));

  // ---- Özellikler: kullanılmayanlar kapatılır (Python: ozellikler, ozellik, ipucu; ozellikler.py) ----
  function ozellikKarti(tumu) {
    const k = kart("Özellikler", ipucu("Kullanmadıklarını kapat: özellik durur ve menüden kalkar. Ayarların silinmez, açınca kaldığı yerden sürer. RAM ışıkları kapanınca RAM son renginde kalır. Otomatik modlar, Modlar > Düzenle'de programını ya da saatini seçtiğin modu kendiliğinden açar; seçmediysen hiçbir şey değişmez."));
    const govde = el("div");
    k.id = "ozellikler";
    k.append(govde);
    async function ciz() {
      const v = await py("ozellikler"), izgara = el("div", "ozellik-izgara");
      for (const g of v.gruplar) {
        const d = el("div");
        d.append(el("div", "baslik-alt", g.ad));
        for (const o of g.ogeler) {
          const weYok = o.k === "duvar" && !v.we;
          const kutu = onayKutusu(o.ad + (weYok ? " (Wallpaper Engine bulunamadı)" : ""), o.acik && !weYok, async a => {
            izgara.querySelectorAll("input").forEach(i => { i.disabled = true; });
            const r = await py("ozellik", o.k, a);
            await ozellikYenile();
            tumu();                                   // Telefondan kontrol kartı da değişebilir
            if (r.uyari) bilgi(r.uyari);
          });
          kutu.dataset.k = o.k;
          kutu.querySelector("input").disabled = weYok;
          d.append(kutu);
          if (weYok) d.append(dugme("📁  Klasörü seç…", "kucuk", async () => {
            const r = await py("duvar_yolu_sec", false);
            if (!r || hataVarsa(r)) return;
            gorunumYaz(r.gorunum);
            await ozellikYenile();
            tumu();
            if (!durumu.we) bilgi("Duvar kağıtların bulundu, Tema sayfasında kullanabilirsin. Duvar kağıdı sayfası için Wallpaper Engine'in kendisi de kurulu olmalı.");
          }));
        }
        izgara.append(d);
      }
      const bicim = b => { document.body.dataset.ipucu = b; py("ipucu", b); secimCiz(); }, secim = el("div");
      const secimCiz = () => {
        const s = secenekler([{ k: "yazi", ad: "Yazı" }, { k: "soru", ad: "Soru işareti" }, { k: "gizli", ad: "Gizli" }], document.body.dataset.ipucu, bicim);
        [...s.children].forEach((b, i) => { b.dataset.ipucu = ["yazi", "soru", "gizli"][i]; });
        secim.replaceChildren(s);
      };
      secimCiz();
      const surucu = el("div", "dizi");
      if (!v.pawnio) surucu.append(pawnioDugmesi(tumu), el("span", null, "RAM ve anakart ışıkları ile anakarta takılı fanlar için PawnIO sürücüsü gerekir; kurulu değil."));
      govde.replaceChildren(izgara, surucu, el("div", "baslik-alt", "Görünüm: açıklamalar"),
        ipucu("Ayarları anlatan yazılar nasıl görünsün? Soru işareti: fareyle üzerine gelince açılır. Hata ve uyarılar her zaman görünür."), secim);
    }
    ciz();
    return k;
  }

  // ---- Project Ads taslağı: hesap / destek ekranı (henüz çalışmıyor, yalnızca görünüm) ----
  function hesapKarti(v) {
    const k = kart("Hesap ve destek"), h = k.querySelector("h2"), r = el("span", "rozet sag", "PROJECT ADS TASLAĞI · YAKINDA");
    h.append(r);
    const ust = el("div", "hesap"), yazi = el("div");
    yazi.append(el("div", "buyuk", "Misafir"), ipucu("Giriş yapınca ayarların, modların ve temaların bütün bilgisayarlarında aynı olur. Destekçiler reklam görmez."));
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

  // ---- Telefondan kontrol: aç / kapat, eşleşme kodu, eşleşmiş telefonlar (Python: telefon, telefon_ac / _kod / _unut) ----
  function telefonKarti() {
    const k = kart("Telefondan kontrol", ipucu("Telefondan ışıkları ve fanları yönet: evde aynı Wi-Fi'dan, istersen ev dışından da. Kapalıyken program ağa açılmaz."));
    const govde = el("div", "telefon-kart");
    k.append(govde);
    let kod = null, kodQr = null, cizili = "", bitis = 0, yoklama = null, uzakBekle = null;
    function qrCiz(satirlar) {       // Python: telefon.qr; 4 modül beyaz kenar, modül başına 5 px
      const n = satirlar.length + 8, c = el("canvas");
      c.width = c.height = n;
      const g = c.getContext("2d");
      g.fillStyle = "#fff"; g.fillRect(0, 0, n, n);
      g.fillStyle = "#000";
      satirlar.forEach((s, y) => [...s].forEach((h, x) => { if (h === "1") g.fillRect(x + 4, y + 4, 1, 1); }));
      c.style.cssText = `width:${n * 5}px;height:${n * 5}px`;
      return c;
    }
    const durdur = () => { clearInterval(yoklama); yoklama = null; };

    const imza = v => JSON.stringify([v, kod]);
    async function yenile() {        // değişmediyse yeniden çizilmez: açık adres listesi kapanmasın
      const v = await py("telefon");
      if (imza(v) !== cizili) ciz(v); else uzakBekleKur(v);
    }
    function uzakBekleKur(v) {
      clearTimeout(uzakBekle);
      if (v.acik && v.uzak && !v.uzak_hazir) uzakBekle = setTimeout(() => { if (k.isConnected) yenile(); }, 2000);
    }

    function ciz(v) {
      cizili = imza(v);
      const parca = [onayKutusu("Telefondan kontrole izin ver", v.acik, async a => {
        kod = null;
        const r = await py("telefon_ac", a);
        if (r.hata) bilgi(r.hata);
        ciz(r);
      })];
      if (v.hata) parca.push(aciklama(v.hata));
      if (v.acik) {
        const secim = el("select");
        for (const [k, ad] of [["", "Kendiliğinden (şu anki IP)"], ...v.adresler.map(a => [a, a])]) {
          const o = el("option", null, ad); o.value = k; secim.append(o);
        }
        secim.value = v.secili_adres; secim.setAttribute("aria-label", "Telefonun bağlanacağı adres");
        secim.addEventListener("change", async () => { kod = null; ciz(await py("telefon_adres", secim.value)); });
        const ekle = dugme("＋  Telefon ekle", "ana", async () => {
          const r = await py("telefon_kod");
          if (r.hata) return bilgi(r.hata);
          kod = r.kod; kodQr = r.qr;
          bitis = Date.now() + r.sure * 1000;
          durdur();
          yoklama = setInterval(yokla, 2000);       // yeni eşleşen telefon listeye düşsün
          ciz(await py("telefon"));
        });
        const bagla = el("div", "telefon-bagla"), yan = el("div"), izinler = el("div"), izgara = el("div", "telefon-izgara");
        yan.append(...(kod ? [el("div", "telefon-kod", kod), aciklama("2 dakika geçerli. QR kodu şimdi okutursan kod kendiliğinden girilir; ya da telefonda bu kodu elle gir.")]
            : [el("p", "metin", "Telefonun kamerasıyla QR kodu okut ya da tarayıcıya yaz:"), el("p", "metin buyuk", v.adres)]),
          el("div", "baslik-alt", "Bağlantı adresi"), secim,
          ipucu("Modem bu adresi değiştirirse tarayıcıda QR kodu yeniden okutman gerekir. Telefon uygulaması bilgisayarı kendisi bulur; istersen modeminde bu bilgisayara sabit IP ver."), ekle);
        bagla.append(qrCiz(kod && kodQr || v.qr), yan);
        izinler.append(
          onayKutusu("Telefon başka ağdayken de bağlanabilsin", v.uzak, async a => ciz(await py("telefon_uzak", a))),
          aciklama(v.uzak ? "Durum: " + v.uzak_durum : "Cloudflare ve ntfy.sh üzerinden geçer; ilk açılışta 56 MB indirilir."),
          ipucu("Bağlantı Cloudflare üzerinden şifreli geçer, adres ntfy.sh'a imzalı not olarak bırakılır; yalnızca eşleşmiş telefon komut verebilir.\n\nAndroid uygulaması gerekir. Açtıktan sonra uygulamayı evde bir kez aç; gerisini kendisi bulur. Kapalı bilgisayar ev dışından bu uygulamayla açılamaz; modeminin uygulamasında uzaktan uyandırma varsa (TP-Link Deco: Diğer > Gelişmiş > WOL) oradan açılır."),
          onayKutusu("Telefon bilgisayarı uyutabilsin ve kapatabilsin", v.kapatma, a => py("ayar", "phone_power", a)),
          ipucu("Kapalı bilgisayarı açmak için Android uygulaması gerekir: telefonda kumanda sayfasını açıp \"Uygulamayı indir\"e bas. BIOS'ta ağdan uyandırma (Wake on LAN) açık olmalı."),
          onayKutusu("Telefon fareyi ve klavyeyi kullanabilsin, uygulama açabilsin", v.fare, a => py("ayar", "phone_mouse", a)),
          aciklama("Eşleşmiş telefon bilgisayarı tamamen kontrol edebilir. Yalnızca evdeki ağda çalışır."),
          onayKutusu("Yönetici izni ekranında da çalışsın", v.uac, a => py("ayar", "phone_uac", a)),
          aciklama("Windows'un izin sorularını da o telefon onaylayabilir."));
        izgara.append(bagla, izinler);
        parca.push(izgara, el("div", "baslik-alt", "Telefonlar"));
        if (!v.telefonlar.length) parca.push(aciklama("Henüz eşleşmiş telefon yok."));
        for (const ad of v.telefonlar) {
          const satir = el("div", "satir");
          satir.append(el("span", "ad", ad), dugme("✎  Ad değiştir", "", async () => {
            const yeni = await sor("Telefonun adı", ad);
            if (yeni === null) return;
            const r = await py("telefon_ad", ad, yeni);
            if (r.uyari) bilgi(r.uyari);
            ciz(r);
          }), dugme("Unut", "tehlike", async () => {
            if (await onayla(`"${ad}" unutulsun mu? Bu telefon yeniden eşleşmeden kontrol edemez.`, "Unut", true)) ciz(await py("telefon_unut", ad));
          }));
          parca.push(satir);
        }
      }
      govde.replaceChildren(...parca);
      uzakBekleKur(v);
    }

    async function yokla() {
      if (!k.isConnected || Date.now() > bitis) { durdur(); kod = null; }       // süre doldu: kod kaybolur
      if (k.isConnected) await yenile();
    }

    py("telefon").then(ciz);
    return k;
  }

  // ---- Telefon kamerası (Python: kamera, kamera_kur, kamera_kes); yayını telefon başlatır, burada izlenir ----
  function kameraKarti() {
    const k = kart("Telefon kamerası", ipucu("Eşleşmiş Android telefon bilgisayarın kamerası olur: Discord gibi uygulamalarda \"RGB Studio Kamera\"yı seç. Yalnızca evdeki ağda ve RGB Studio açıkken çalışır; ses gelmez, görüntü kaydedilmez."));
    const govde = el("div");
    k.append(govde);
    let cizili = "", mesgul = false;
    const kur = (yazi, sinif, a) => dugme(yazi, sinif, async () => {
      mesgul = true;
      govde.replaceChildren(aciklama("Windows'un izin sorusunu yanıtla…"));
      const r = await py("kamera_kur", a);
      mesgul = false;
      if (r.uyari) bilgi(r.uyari);
      ciz(r, true);
    });
    function ciz(v, zorla) {
      const imza = JSON.stringify(v);
      if (!zorla && imza === cizili) return;
      cizili = imza;
      if (v.engel) return govde.replaceChildren(aciklama(v.engel));
      if (!v.kurulu) return govde.replaceChildren(aciklama("Kurarken Windows bir kez yönetici izni sorar."), sira(kur("Kamerayı kur", "ana", true)));
      const dugmeler = (v.yayin || v.eski ? esit : sira)(...(v.yayin ? [dugme("Yayını durdur", "", async () => ciz(await py("kamera_kes")))] : []),
        ...(v.eski ? [kur("Kamerayı yenile", "ana", true)] : []), kur("Kamerayı kaldır", "tehlike", false));
      dugmeler.classList.add("ust-bosluk");
      govde.replaceChildren(
        el("p", "metin", v.hata || (!v.acik ? "Kamera kapalı. Yukarıdan \"Telefondan kontrole izin ver\"i aç."
          : v.yayin ? `"${v.yayin}" şu an kamera.` : "Hazır. Telefondaki RGB Studio uygulamasında PC > Kamera'yı aç.")),
        dugmeler);
    }
    const bak = async () => { if (!mesgul) { const v = await py("kamera"); if (!mesgul) ciz(v); } };
    const yoklama = setInterval(() => { if (k.isConnected) bak(); else clearInterval(yoklama); }, 2000);
    bak();
    return k;
  }

  // ---- Ek ekran (Python: ek_ekran, ek_ekran_kur, ek_ekran_kes); telefon açar, burada kurulur ve izlenir ----
  function ekEkranKarti() {
    const k = kart("Ek ekran", ipucu("Eşleşmiş Android telefon bilgisayarın yeni bir monitörü olur: pencereleri ona sürükle, dokunarak kullan (fare izni gerekir). Yalnızca evdeki ağda çalışır, ses gitmez. Telefon çıkınca monitör kapanır, pencereler öteki ekranlara döner."));
    const govde = el("div");
    k.append(govde);
    let cizili = "", mesgul = false;
    const kur = (yazi, sinif, a) => dugme(yazi, sinif, async () => {
      mesgul = true;
      govde.replaceChildren(aciklama(a ? "FFmpeg indiriliyor (120 MB), sonra sürücü kuruluyor. Windows'un sorularını yanıtla; ekranlar bir an kararabilir…" : "Kaldırılıyor…"));
      const r = await py("ek_ekran_kur", a);
      mesgul = false;
      if (r.uyari) bilgi(r.uyari);
      ciz(r, true);
    });
    function ciz(v, zorla) {
      const imza = JSON.stringify(v);
      if (!zorla && imza === cizili) return;
      cizili = imza;
      if (v.engel) return govde.replaceChildren(aciklama(v.engel));
      if (!v.kurulu) return govde.replaceChildren(aciklama("Sanal monitör sürücüsü (Virtual Display Driver) ve FFmpeg kurulur. Windows, sürücünün yayıncısını (SignPath Foundation) sorar."),
        sira(kur("Ek ekranı kur", "ana", true)));
      const dugmeler = (v.yayin ? esit : sira)(...(v.yayin ? [dugme("Ekranı kapat", "", async () => ciz(await py("ek_ekran_kes")))] : []), kur("Ek ekranı kaldır", "tehlike", false));
      dugmeler.classList.add("ust-bosluk");
      govde.replaceChildren(el("p", "metin", !v.acik ? "Yukarıdan \"Telefondan kontrole izin ver\"i aç."
        : v.yayin ? `"${v.yayin}" şu an ek ekran.` : "Hazır. Telefondaki RGB Studio uygulamasında PC > Ek ekran'ı aç."), dugmeler);
    }
    const bak = async () => { if (!mesgul) { const v = await py("ek_ekran"); if (!mesgul) ciz(v); } };
    const yoklama = setInterval(() => { if (k.isConnected) bak(); else clearInterval(yoklama); }, 2000);
    bak();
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
      ozellikKarti(tazele), baslangic, ...(durumu.kapali.includes("telefon") ? [] : [telefonKarti(), kameraKarti(), ekEkranKarti()]),
      kart("Kısayol", aciklama("Varsa eskisinin üstüne yazılır."),
        sira(dugme("Masaüstüne kısayol oluştur", "ana", async () => bilgi(await py("kisayol_olustur"))))),
      kart("Kare hızı", ipucu("Işıkların saniyede kaç kez yenileneceği. Yüksek değer daha akıcıdır ama işlemciyi daha çok kullanır; cihaz ya da OpenRGB yetişemezse gerçek hız düşük kalır (Cihazlar sayfasında her cihazın yanında yazar)."),
        secenekler(v.fpsler.map(n => ({ k: n, ad: n + " FPS" })), v.fps, async n => ciz(await py("fps", n)))),
      paket,
      kart("Sistem simgesi menüsü", ipucu("Saatin yanındaki simgeye sağ tıklayınca görünecekler ('Göster' ve 'Çıkış' her zaman var):"), sira(tepsi)),
      kart("Sıfırlama", aciklama("Bütün ayarlar (renkler, modların, yerleşim, gruplar, fanlar, tema) ilk kurulumdaki hâline döner ve program yeniden başlar."),
        sira(dugme("⟲  Bütün ayarları sıfırla", "tehlike", async () => {
          if (await onayla("Bütün ayarlar silinip ilk hâline dönsün mü? Program yeniden başlayacak. Bu geri alınamaz.", "Sıfırla", true)) hataVarsa(await py("sifirla"));
        })),
        aciklama("Programı kaldır: RGB Studio kapanır ve kaldırma penceresi açılır. Kurulumun yüklediği her şey (kısayollar, Windows açılışında başlatma, RGB Studio.exe, istersen OpenRGB, PawnIO, Python paketleri ve program klasörü) kurulumun tersi sırayla kaldırılır. Windows Ayarlar > Uygulamalar'dan da kaldırabilirsin."),
        sira(dugme("🗑  Programı kaldır", "tehlike", async () => {
          if (!(await onayla("RGB Studio kaldırılsın mı? Program kapanacak ve kaldırma penceresi açılacak; neyin silineceğini başta sorar.", "Kaldır", true))) return;
          const hata = await py("kaldir");
          if (hata) bilgi(hata);
        }))),
      kart("Geliştirici", ipucu("Reklam alanlarını test etmek için: açınca örnek reklam kartları görünür (kenar menüde ve sayfanın altında; gerçek reklam yok, internete bağlanmaz)."),
        sira(dugme(v.reklam_test ? "🛠  Reklam alanlarını gizle" : "🛠  Reklam alanlarını göster", v.reklam_test ? "secili" : "", async () => { await py("reklam_test"); location.reload(); }))),
      ...(v.reklam_test ? [hesapKarti(v)] : []));         // taslak: yalnızca Geliştirici açıkken görünür
  }

  return {
    async ac() { guncelMetin = ""; await tazele(); },
    olay(ad, veri) {
      if (ad === "guncelleme" && guncelYazi) guncelYazi.textContent = guncelMetin = veri;
      else if (ad === "surum_notu" && veri.yeni && guncelYazi) guncelYazi.textContent = guncelMetin = `Yeni sürüm var: ${veri.surum}`;
    },
  };
})();
