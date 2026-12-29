// Sistem sayfası: hesap (Project Ads taslağı), başlangıç, kısayol, kare hızı, paketler, tepsi, yedek, sıfırlama.
// Python: Kopru.sistem, otomatik_baslat / fps / ...
"use strict";

sayfalar.sistem = (() => {
  let guncelYazi = null, guncelMetin = "";

  const sira = (...d) => { const x = el("div", "dizi ust-bosluk"); x.append(...d); return x; };
  const tazele = async () => ciz(await py("sistem"));

  // ---- Özellikler: kullanılmayanlar kapatılır (Python: ozellikler, ozellik, ipucu; ozellikler.py) ----
  function ozellikKarti(tumu) {
    const k = kart("Özellikler", ipucu("Kullanmadıklarını kapat: özellik durur ve menüden kalkar. Ayarların silinmez, açınca kaldığı yerden sürer. RAM ışıkları kapanınca RAM son renginde kalır. Otomatik modlar, Modlar > Düzenle'de programını ya da saatini seçtiğin modu kendiliğinden açar; seçmediysen hiçbir şey değişmez. Bilgisayar başında yokken'i açınca süresi ve ne yapacağı aşağıda çıkar. Isı uyarısı, oyun ve bildirim ışığı burada açılınca Işıklar > Mod'da görünür; ne zaman yanacaklarını oradan ayrıca açıp kapatırsın. Efekt Atölyesi ya da WLED şeritleri kapanınca kayıtlı efektlerin ve eklediğin şeritler çalışmayı sürdürür."));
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
            tumu();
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

  // ---- Yedek (Python: yedekle, yedek_sec, yedek_geri; yedek.py) ----
  async function yedekle() {
    const r = await py("yedekle");
    if (!r || hataVarsa(r)) return;
    bilgi(`Yedek alındı:\n${r.yol}` + (r.bozuk.length ? `\n\nŞu ayarlar bozuk olduğu için yedeğe girmedi: ${r.bozuk.join(", ")}` : ""));
  }

  async function geriYukle() {
    const r = await py("yedek_sec");
    if (!r || hataVarsa(r)) return;
    const baslik = `Yedek: ${r.tarih}, sürüm ${r.surum}`, madde = l => l.map(x => "•  " + x).join("\n");
    if (!r.degisen.length) return bilgi(`${baslik}\n\nBu yedek şu anki ayarlarınla aynı, değişecek bir şey yok.`);
    const parca = [baslik, `Şunlar yedektekiyle değişecek:\n${madde(r.degisen)}`];
    if (r.yeni_acilacak.length) parca.push(`Yedekte, şu anki ayarlarında olmayan program ve siteler var. Tuşlar, modlar ve telefon ızgarası bunları açabilir; tanımadığın varsa vazgeç:\n${madde(r.yeni_acilacak)}`);
    parca.push(`Önce şu anki ayarların kendiliğinden yedeklenir:\n${r.klasor}`, "Program yeniden başlayacak. Eşleşmiş telefonların ve telefon izinlerin olduğu gibi kalır.");
    if (await onayla(parca.join("\n\n"), "Geri yükle", true)) hataVarsa(await py("yedek_geri"));
  }

  function ciz(v) {
    const kok = document.getElementById("ss-govde");
    if (!kok) return;
    guncelYazi = el("p", "aciklama", guncelMetin || `Şu anki sürüm: ${v.surum}`);
    guncelYazi.style.margin = "8px 0 0";
    const oto = onayKutusu("Windows açılınca otomatik başlat (Görev Yöneticisi > Başlangıç uygulamaları listesinde 'RGB Studio' olarak görünür)", v.otomatik, async a => {
      const r = await py("otomatik_baslat", a);
      hataVarsa(r);
      oto.querySelector("input").checked = r.acik;
    });
    const baslangic = kart("Başlangıç", oto,
      onayKutusu("Pencereyi kapatınca arka planda (sistem tepsisinde) çalışsın", v.tepside, a => py("ayar", "keep_in_tray", a)),
      onayKutusu(`Açılışta yeni sürümü denetle, varsa kendiliğinden kur (şu anki sürüm ${v.surum})`, v.guncelle, a => py("ayar", "auto_update", a)),
      Object.assign(esit(dugme("⟳  Güncellemeleri şimdi denetle", "", () => { guncelYazi.textContent = "Denetleniyor…"; py("guncelleme_denetle"); }),
        dugme("Sürüm notları", "", () => sayfaAc("notlar"))), { className: "dizi esit ust-bosluk" }), guncelYazi);
    if (!v.tepsi_var) baslangic.append(el("p", "kotu", "Tepsi simgesi açılamadı; nedeni loglar/calisma.log dosyasında."));
    for (const o of baslangic.querySelectorAll(".onay")) o.style.marginBottom = "6px";

    const paket = v.eksik.length
      ? kart("Paketler", el("p", "kotu metin", "Eksik: " + v.eksik.join(", ")), sira(dugme("Eksik paketleri kur", "ana", () => py("paket_kur"))))
      : kart("Paketler", el("div", "iyi", "Hepsi kurulu ✓"));

    const tepsi = el("div", "dizi");
    for (const t of v.tepsi) tepsi.append(onayKutusu(t.ad, t.acik, a => py("tepsi_ogesi", t.k, a)));

    kok.replaceChildren(
      ozellikKarti(tazele),
      ...(v.yokluk ? [kart("Bilgisayar başında yokken", ipucu("Seçtiğin süre boyunca klavyeye, fareye ya da oyun koluna dokunulmazsa veya Windows kilitlenirse (süre beklenmez) ışıklar geçici olarak kısılır ya da söner; dönünce eski hâline gelir. Film izlerken, tam ekran oyunda ve telefondan kullanırken devreye girmez. Seçili modun ve parlaklığın değişmez."),
        el("div", "baslik-alt", "Süre"), secenekler(v.yokluk.dkler.map(n => ({ k: n, ad: n + " dk" })), v.yokluk.dk, async n => ciz(await py("yokluk_ayar", "dk", n))),
        el("div", "baslik-alt", "Işıklar"), secenekler([{ k: "kis", ad: "Kısılsın" }, { k: "sondur", ad: "Sönsün" }], v.yokluk.isik, async i => ciz(await py("yokluk_ayar", "isik", i))))] : []),
      baslangic,
      kart("Kısayol", aciklama("Varsa eskisinin üstüne yazılır."),
        sira(dugme("Masaüstüne kısayol oluştur", "ana", async () => bilgi(await py("kisayol_olustur"))))),
      kart("Kare hızı", ipucu("Işıkların saniyede kaç kez yenileneceği. Yüksek değer daha akıcıdır ama işlemciyi daha çok kullanır; cihaz ya da OpenRGB yetişemezse gerçek hız düşük kalır (Cihazlar sayfasında her cihazın yanında yazar)."),
        secenekler(v.fpsler.map(n => ({ k: n, ad: n + " FPS" })), v.fps, async n => ciz(await py("fps", n)))),
      paket,
      kart("Sistem simgesi menüsü", ipucu("Saatin yanındaki simgeye sağ tıklayınca görünecekler ('Göster' ve 'Çıkış' her zaman var):"), sira(tepsi)),
      kart("Yedek", aciklama("Işık yerleşimi, şemalar, modlar, temalar, tuş atamaları, makrolar, fan ve ses ayarları, telefon ızgarası ve eklediğin yazı tipleri tek dosyaya yedeklenir. Geri yüklemeden önce neyin değişeceği sorulur."),
        aciklama("Yedeğe girmeyenler: eşleşmiş telefonların anahtarları (ortak ızgarayı kullanmayan telefonun kendi ızgarası da), ev dışından erişimin tünel / adres notu, telefon izinleri ve destekçi anahtarı. Yeni bilgisayarda telefonunu yeniden eşleştirirsin. Duvar kağıtları ve görev çubuğu görünümü de girmez."),
        aciklama("Dosya şifreli değildir: makroya parola yazdıysan yedekte okunur. Yalnızca kendi yedeğini geri yükle.", "uyari"),
        esit(dugme("Yedekle", "ana", yedekle), dugme("Geri yükle", "", geriYukle))),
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
