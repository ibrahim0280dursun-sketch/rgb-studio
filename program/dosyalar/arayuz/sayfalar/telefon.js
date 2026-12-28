// Telefon sayfası: telefondan kontrol (eşleşme, izinler), telefondan açılacak programlar, telefon kamerası, ek ekran. Özellik kapalıysa menüde görünmez.
// Python: kopru_telefon.py (telefon*, program_*, kamera*, ek_ekran*).
"use strict";

sayfalar.telefon = (() => {
  const sira = (...d) => { const x = el("div", "dizi ust-bosluk"); x.append(...d); return x; };

  // ---- Telefondan kontrol: aç / kapat, eşleşme kodu, eşleşmiş telefonlar (Python: telefon, telefon_ac / _kod / _unut) ----
  function telefonKarti() {
    const k = kart("Telefondan kontrol", ipucu("Telefondan ışıkları ve fanları yönet: evde aynı Wi-Fi'dan, istersen ev dışından da. Kapalıyken program ağa açılmaz."));
    const govde = el("div", "telefon-kart");
    k.append(govde);
    let kod = null, kodQr = null, kodUzak = false, cizili = "", bitis = 0, yoklama = null, uzakBekle = null;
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

    // Python: telefon_izgara; ızgaralar farklıysa ("sor") hangisinin kalacağı sorulur
    async function izgaraSec(ad, ortak) {
      let r = await py("telefon_izgara", ad, ortak);
      if (r.sor) {
        const p = pencereAc("Hangi ızgara kalsın?", true), sec = el("div", "dizi esit"), liste = el("ul", "metin");
        sec.style.setProperty("--n", 3);
        liste.append(el("li", null, "Ortak ızgarayı kullan: bu telefonun ızgarası silinir."), el("li", null, "Bu telefonunkini ortak yap: yukarıdaki telefonların ızgarası da bununla değişir."));
        p.govde.append(el("p", "metin", `"${ad}" telefonunun yatay ızgarası ortak ızgaradan farklı.`), el("p", "metin", "Ortak ızgarayı kullananlar: " + r.sor.join(", ")), liste,
          aciklama("Silinen ızgara \"Önceki ızgara\" adıyla saklanır; telefonda Düzenle > Sayfalar > Tüm sayfalar'dan geri yüklenir."));
        sec.append(dugme("Vazgeç", "", () => p.kapat(null)), dugme("Bu telefonunkini ortak yap", "", () => p.kapat("telefon")), dugme("Ortak ızgarayı kullan", "onay", () => p.kapat("ortak")));
        p.alt.append(sec);
        const kalan = await p.bitti;
        if (kalan) r = await py("telefon_izgara", ad, true, kalan);
      }
      ciz(r);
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
        const ekle = async uzak => {
          const r = await py("telefon_kod", uzak);
          if (r.hata) return bilgi(r.hata);
          kod = r.kod; kodQr = r.qr; kodUzak = uzak;
          bitis = Date.now() + r.sure * 1000;
          durdur();
          yoklama = setInterval(yokla, 2000);       // yeni eşleşen telefon listeye düşsün
          ciz(await py("telefon"));
        };
        const ekler = el("div", "telefon-ekle");
        ekler.append(dugme("＋  Telefon ekle", "ana", () => ekle(false)));
        if (v.uzak_hazir) ekler.append(dugme("＋  Ev dışından telefon ekle", "", () => ekle(true)));
        const bagla = el("div", "telefon-bagla"), yan = el("div"), izinler = el("div"), izgara = el("div", "telefon-izgara");
        yan.append(...(kod && kodUzak ? [el("p", "metin", "Ev dışındaki telefonun kamerasıyla bu QR kodu okut, açılan sayfada \"Uygulamada aç\"a bas."), aciklama("10 dakika geçerli, tek telefon içindir. Kodu gören bilgisayarı kontrol edebilir: başkasıyla paylaşma.")]
            : kod ? [el("div", "telefon-kod", kod), aciklama("2 dakika geçerli. QR kodu şimdi okutursan kod kendiliğinden girilir; ya da telefonda bu kodu elle gir.")]
            : [el("p", "metin", "Telefonun kamerasıyla QR kodu okut ya da tarayıcıya yaz:"), el("p", "metin buyuk", v.adres)]),
          el("div", "baslik-alt", "Bağlantı adresi"), secim,
          ipucu("Modem bu adresi değiştirirse tarayıcıda QR kodu yeniden okutman gerekir. Telefon uygulaması bilgisayarı kendisi bulur; istersen modeminde bu bilgisayara sabit IP ver."), ekler);
        bagla.append(qrCiz(kod && kodQr || v.qr), yan);
        izinler.append(
          onayKutusu("Telefon başka ağdayken de bağlanabilsin", v.uzak, async a => ciz(await py("telefon_uzak", a))),
          aciklama(v.uzak ? "Durum: " + v.uzak_durum : "Cloudflare ve ntfy.sh üzerinden geçer; ilk açılışta 56 MB indirilir."),
          aciklama("Telefon bilgisayarla aynı Wi-Fi ağındayken performans daha iyidir."),
          ipucu("Bağlantı Cloudflare üzerinden şifreli geçer, adres ntfy.sh'a imzalı not olarak bırakılır; yalnızca eşleşmiş telefon komut verebilir.\n\nAndroid uygulaması gerekir. Önceden eşleşmiş telefonda uygulamayı evde bir kez aç; gerisini kendisi bulur. Yeni telefonu dışarıdayken \"Ev dışından telefon ekle\" ile ekle. Kapalı bilgisayar ev dışından bu uygulamayla açılamaz; modeminin uygulamasında uzaktan uyandırma varsa (TP-Link Deco: Diğer > Gelişmiş > WOL) oradan açılır."),
          onayKutusu("Telefon bilgisayarı uyutabilsin ve kapatabilsin", v.kapatma, a => py("ayar", "phone_power", a)),
          ipucu("Kapalı bilgisayarı açmak için Android uygulaması gerekir: telefonda kumanda sayfasını açıp PC > Telefon > \"Uygulamayı indir\"e bas. BIOS'ta ağdan uyandırma (Wake on LAN) açık olmalı."),
          onayKutusu("Telefon fareyi ve klavyeyi kullanabilsin, uygulama açabilsin", v.fare, a => py("ayar", "phone_mouse", a)),
          aciklama("Eşleşmiş telefon bilgisayarı tamamen kontrol edebilir; başka ağdan bağlanmaya izin verdiysen ev dışından da."),
          onayKutusu("Yönetici izni ekranında da çalışsın", v.uac, a => py("ayar", "phone_uac", a)),
          aciklama("Windows'un izin sorularını da o telefon onaylayabilir."),
          onayKutusu("Telefon pano ve dosya aktarabilsin", v.aktarim, async a => { await py("ayar", "phone_files", a); yenile(); }),
          ipucu("Telefonda PC > Telefon > Pano ve dosya. Gelen dosyalar İndirilenler > RGB Studio klasörüne konur ve açılmaz. Bilgisayarın panosu yalnızca telefonda düğmeye basınca okunur.\n\nEvdeki bağlantı şifresizdir: panodaki parola ev ağında açık gider."));
        izgara.append(bagla, izinler);
        parca.push(izgara);
        if (v.aktarim) {               // Python: telefon_dosya_ver, telefon_dosya_birak
          parca.push(el("div", "baslik-alt", "Telefona verilen dosyalar"));
          for (const d of v.verilen) {
            const satir = el("div", "satir");
            satir.append(el("span", "ad", d.ad), dugme("Kaldır", "", async () => ciz(await py("telefon_dosya_birak", d.id))));
            parca.push(satir);
          }
          parca.push(aciklama(v.verilen.length ? "Eşleşmiş bütün telefonlar indirebilir. RGB Studio kapanınca liste boşalır." : "Seçtiğin dosya telefonda PC > Telefon > Pano ve dosya'da çıkar."),
            sira(dugme("＋  Dosya ver", "ana", async () => {
              const r = await py("telefon_dosya_ver");
              if (r.uyari) bilgi(r.uyari);
              ciz(r);
            })));
        }
        const izgaraAcik = !durumu.kapali.includes("izgara");
        parca.push(el("div", "baslik-alt", "Telefonlar"));
        if (!v.telefonlar.length) parca.push(aciklama("Henüz eşleşmiş telefon yok."));
        else if (izgaraAcik) parca.push(ipucu("Yatay ızgarası senkronize edilen telefonlar aynı tuşları gösterir; birinde yapılan değişiklik hepsine geçer. İşareti kaldırılan telefon o anki ızgarasıyla ayrı devam eder."));
        for (const { ad, ortak } of v.telefonlar) {
          const satir = el("div", "satir");
          satir.append(el("span", "ad", ad), ...(izgaraAcik ? [onayKutusu("Yatay ızgara senkronize edilsin", ortak, a => izgaraSec(ad, a))] : []), dugme("✎  Ad değiştir", "", async () => {
            const yeni = await sor("Telefonun adı", ad);
            if (yeni === null) return;
            const r = await py("telefon_ad", ad, yeni);
            if (r.uyari) bilgi(r.uyari);
            ciz(r);
          }), dugme("Unut", "tehlike", async () => {
            if (await onayla(`"${ad}" unutulsun mu? Bu telefon yeniden eşleşmeden kontrol edemez.${ortak ? "" : " Bu telefona özel yatay ızgara da silinir."}`, "Unut", true)) ciz(await py("telefon_unut", ad));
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

  // ---- Telefondan açılacak programlar (Python: program_listesi, program_ekle, program_sil) ----
  function programKarti() {
    const k = kart("Telefondan açılacak programlar", ipucu("Telefonda tuşa ya da kısayola uygulama seçerken Başlat menüsündekiler, masaüstündekiler, kurulu programlar ve Steam, Epic oyunları kendiliğinden listelenir. Listede çıkmayanı (kurulmadan çalışan .exe gibi) buradan ekle."));
    const govde = el("div");
    k.append(govde);
    const ciz = l => govde.replaceChildren(...(l.length ? l.map(p => {
      const satir = el("div", "satir");
      satir.append(el("span", "ad", p.ad), dugme("Kaldır", "", async () => ciz(await py("program_sil", p.ac))));
      return satir;
    }) : [aciklama("Elle eklenmiş program yok.")]), sira(dugme("＋  Program ekle", "ana", async () => ciz(await py("program_ekle")))));
    py("program_listesi").then(ciz);
    return k;
  }

  // Kurulup kaldırılan eklentinin kartı (kamera, ek ekran): 2 saniyede bir sorulur, değişmediyse yeniden çizilmez.
  // ad: Python'daki yöntem (<ad>, <ad>_kur). bekleme(kuruluyor): Windows sorarken görünen yazı. icerik(v, kur, ciz): kartın içindekiler.
  function eklentiKarti(baslik, ipucuYazi, ad, bekleme, icerik) {
    const k = kart(baslik, ipucu(ipucuYazi)), govde = el("div");
    k.append(govde);
    let cizili = "", mesgul = false;
    const kur = (yazi, sinif, a) => dugme(yazi, sinif, async () => {
      mesgul = true;
      govde.replaceChildren(aciklama(bekleme(a)));
      const r = await py(ad + "_kur", a);
      mesgul = false;
      if (r.uyari) bilgi(r.uyari);
      ciz(r, true);
    });
    function ciz(v, zorla) {
      const imza = JSON.stringify(v);
      if (!zorla && imza === cizili) return;
      cizili = imza;
      govde.replaceChildren(...(v.engel ? [aciklama(v.engel)] : icerik(v, kur, ciz)));
    }
    const bak = async () => { if (!mesgul) { const v = await py(ad); if (!mesgul) ciz(v); } };
    const yoklama = setInterval(() => { if (k.isConnected) bak(); else clearInterval(yoklama); }, 2000);
    bak();
    return k;
  }

  // ---- Telefon kamerası (Python: kamera, kamera_kur, kamera_kes, kamera_ayar); yayını telefon başlatır, burada izlenir ----
  const kameraKarti = () => eklentiKarti("Telefon kamerası", "Eşleşmiş Android telefon bilgisayarın kamerası olur: Discord gibi uygulamalarda \"RGB Studio Kamera\"yı seç. Kamera listede hep durur, görüntü RGB Studio açıkken gelir; ses gelmez, görüntü kaydedilmez.",
    "kamera", () => "Windows'un izin sorusunu yanıtla…", (v, kur, ciz) => {
      if (!v.kurulu) return [aciklama("Kurarken Windows bir kez yönetici izni sorar."), sira(kur("Kamerayı kur", "ana", true))];
      const dugmeler = esit(dugme("Windows kamera ayarları", "", () => py("kamera_ayar")), ...(v.yayin ? [dugme("Yayını durdur", "", async () => ciz(await py("kamera_kes")))] : []),
        ...(v.eski ? [kur("Kamerayı yenile", "ana", true)] : []), kur("Kamerayı kaldır", "tehlike", false));
      dugmeler.classList.add("ust-bosluk");
      return [
        el("p", "metin", v.hata || (!v.acik ? "Kamera kapalı. Yukarıdan \"Telefondan kontrole izin ver\"i aç."
          : v.yayin ? `"${v.yayin}" şu an kamera.` : "Hazır. Telefondaki RGB Studio uygulamasında PC > Telefon > Kamera'yı aç.")),
        aciklama("Discord ve WhatsApp gibi uygulamalarda aynı anda kullanmak için bir kez: Windows kamera ayarları > RGB Studio Kamera > Düzenle > \"Çok uygulamalı kamera\"yı aç, Uygula'ya bas (Windows 11 24H2 ister). Kamerayı kaldırırsan ayar da silinir."),
        dugmeler];
    });

  // ---- Ek ekran (Python: ek_ekran, ek_ekran_kur, ek_ekran_kes); telefon açar, burada kurulur ve izlenir ----
  const ekEkranKarti = () => eklentiKarti("Ek ekran", "Eşleşmiş Android telefon bilgisayarın yeni bir monitörü olur: pencereleri ona sürükle, dokunarak kullan (fare izni gerekir). Ses gitmez. Telefon çıkınca monitör kapanır, pencereler öteki ekranlara döner.",
    "ek_ekran", a => a ? "Sürücü kuruluyor. Windows'un sorularını yanıtla; ekranlar bir an kararabilir…" : "Kaldırılıyor…", (v, kur, ciz) => {
      if (!v.kurulu) return [aciklama("Sanal monitör sürücüsü (Virtual Display Driver) kurulur. Windows, sürücünün yayıncısını (SignPath Foundation) sorar."), sira(kur("Ek ekranı kur", "ana", true))];
      const dugmeler = (v.yayin ? esit : sira)(...(v.yayin ? [dugme("Ekranı kapat", "", async () => ciz(await py("ek_ekran_kes")))] : []), kur("Ek ekranı kaldır", "tehlike", false));
      dugmeler.classList.add("ust-bosluk");
      return [el("p", "metin", !v.acik ? "Yukarıdan \"Telefondan kontrole izin ver\"i aç."
        : v.yayin ? `"${v.yayin}" şu an ek ekran.` : "Hazır. Telefondaki RGB Studio uygulamasında PC > Telefon > Ek ekran'ı aç."), dugmeler];
    });

  return { ac() { document.getElementById("tl-govde").replaceChildren(telefonKarti(), programKarti(), kameraKarti(), ekEkranKarti()); } };
})();
