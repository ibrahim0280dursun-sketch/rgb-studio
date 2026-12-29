// Tema sayfası: solda temalar, sağda seçili temanın görünümü: sekmeler (SEKMELER), her sekmede yan yana paneller.
// Değişiklikler taslaktır: ekranda hemen görünür, "Kaydet"e basınca yazılır, "Vazgeç" kayıtlı hâline döner.
// Hazır tema değişmez, kaydedince kendi kopyası oluşur.
// Python: Kopru.temalar, tema_onizle / _kaydet / _uygula / _sil / _ice ..., font_ekle, duvar_kagitlari
"use strict";

sayfalar.tema = (() => {
  const USTUNE = { yuksel: "Yüksel", buyu: "Büyü", isilda: "Işılda", supur: "Süpür", dol: "Dol", cerceve: "Çerçeve", nabiz: "Nabız", salla: "Salla", egil: "Eğil", altcizgi: "Alt çizgi", golge: "Sert gölge", ucboyut: "Üç boyut", zipla: "Zıpla", gokkusagi: "Gökkuşağı", yok: "Yok" };
  const BASINCA = { kucul: "Küçül", bas: "Bas", sisir: "Şişir", cevir: "Çevir", halka: "Halka", dalga: "Dalga", yaylan: "Yaylan", titre: "Titre", flas: "Flaş", gom: "Göm", don: "Dön", sek: "Sek", negatif: "Negatif", tara: "Tara", yok: "Yok" };
  const SEKIL = { kendi: "Kendi hâli", duz: "Düz", yumusak: "Yumuşak", hizlanan: "Hızlanan", yavaslayan: "Yavaşlayan", keskin: "Keskin", yayli: "Yaylı", gerilen: "Gerilen", esnek: "Esnek", adimli: "Adımlı",
    sekerek: "Sekerek", salinarak: "Salınarak", inis: "Yumuşak iniş", ani: "Ani", agir: "Ağır kalkış", ipeksi: "İpeksi", cokadimli: "Çok adımlı" };
  const YERLER = { sayfa: "Sayfa geçişi", acilis: "Program açılışı", kapanis: "Program kapanışı", kart: "Kartların gelişi", pencere: "Pencereler", menu: "Menüler, balonlar", panel: "Paneller", bildirim: "Bildirimler" };
  const TEK = { fare: "Fare", ekran: "Ekran", kip: "Modlar", isik: "Işıklar", pc: "PC" };      // telefonun sayfaları
  const arka = () => ({ duz: "Düz", aurora: "Aurora", spektrum: "Spektrum", ...(durumu.we_tema ? { we: "Wallpaper Engine…" } : {}) });
  let kok = null, v = null;                   // v: Python'daki liste (temalar, secili, fontlar)
  let ad = "", benim = false, t = null;       // düzenlenen tema; t: bütün ayarları (tema.theme_full)
  const SURGU = { klasik: "Klasik", neon: "Neon", hap: "Hap", ince: "İnce", cam: "Cam", cizgili: "Çizgili", noktali: "Noktalı", basamak: "Basamak", kabartma: "Kabartma", halka: "Halka", elmas: "Elmas", isi: "Isı" };
  const KART = { klasik: "Klasik", cam: "Cam", minimal: "Minimal", futuristik: "Fütüristik", neon: "Neon", kosebent: "Köşebent", piksel: "Piksel", kabartma: "Kabartma", katmanli: "Katmanlı", cift: "Çift çizgi", gecisli: "Geçişli", bilet: "Bilet", bant: "Yan bant", kesikli: "Kesikli", teknik: "Teknik" };
  const BASLIKTA = { sade: "Sade", altcizgi: "Alt çizgi", serit: "Şerit", cubuk: "Çubuk", etiket: "Etiket", parantez: "Parantez", neon: "Neon", gecisli: "Geçişli", gosterge: "Gösterge", kanatli: "Kanatlı", kesik: "Kesik", noktali: "Noktalı", cerceveli: "Çerçeveli", fosforlu: "Fosforlu", golgeli: "Gölgeli" };
  const YER = { sol: "Solda", orta: "Ortada", sag: "Sağda" };
  const KIMDEN = { tasarim: "Tasarımınki", tema: "Temanınki" };        // kendi düğmesinin rengi, köşesi, hareketi
  const yuzde = x => "%" + x;
  let acikSekme = "Renkler";                  // sayfa yeniden çizilince ve sonraki gelişte aynı sekme açılır
  let liste, uyumKutu, uyumNot, adGirisi, not, kaydetDugme, vazgecDugme, kirli = false;

  function renkKare(renk) {
    const k = el("span", "damali"), i = k.appendChild(el("i"));
    i.style.background = renk;
    return k;
  }
  function bosAd(istenen) {
    const temel = istenen.slice(0, 34);
    let a = temel;
    for (let n = 2; v.temalar.some(x => x.ad === a); n++) a = `${temel} ${n}`;
    return a;
  }

  // ---- kaydetme: sırayla (hızlı iki tıklama iki kopya çıkarmasın) ----
  let sira = Promise.resolve();
  const sirala = is => (sira = sira.then(is).catch(h => console.error(h)));
  async function yaz(yeniAd, tema, eski) {
    const r = await py("tema_kaydet", eski, yeniAd, tema);
    if (hataVarsa(r)) return false;
    gorunumYaz(r);
    v = await py("temalar");
    return true;
  }
  // Dönüş: kaydedildi mi (ad başka temada varsa kaydedilmez, taslak durur)
  async function kaydet() {
    let oldu = false;
    await sirala(async () => { oldu = !kirli || await yaz(benim ? adGirisi.value.trim() || ad : bosAd(ad + " (benim)"), t, benim ? ad : null); });
    if (oldu) ciz();
    return oldu;
  }
  async function vazgec() {
    kirli = false;                              // ciz() kayıtlı değerleri geri yükler
    ciz();
    gorunumYaz(await py("tema_onizle", null));      // kayıtlı görünüm; renk uyumu açıksa onunla birlikte
  }
  function kirlet(k = true) {
    kirli = k;
    kaydetDugme.disabled = vazgecDugme.disabled = !k;
    kalinliklar.forEach(f => f());
    not.textContent = k ? "Kaydedilmemiş değişiklik var: solda Kaydet ya da Vazgeç."
      : benim ? "Değişiklikler ekranda hemen görünür; kalıcı olması için Kaydet'e bas." : "Hazır tema: kaydedersen kendi kopyan oluşur.";
  }
  // h: yazılacağı yer; t bilgisayarın (ve ayrılmadıysa telefonun), t.mobil yalnızca telefonun ayarları
  const degis = (k, deger, h = t) => { h[k] = deger; kirlet(); return onizle(); };

  // Taslak varken başka temaya / sayfaya geçiliyor: kaydet, at ya da kal. Dönüş: devam edilsin mi.
  async function ayril() {
    if (!kirli || !kok.isConnected) return true;
    const p = pencereAc("Kaydedilmemiş değişiklik");
    p.govde.append(el("p", "metin", `"${ad}" temasında kaydetmediğin değişiklikler var.`));
    p.alt.append(dugme("Burada kal", "", () => p.kapat(null)), dugme("Değişiklikleri at", "tehlike", () => p.kapat("at")), dugme("Kaydet", "onay", () => p.kapat("kaydet")));
    const r = await p.bitti;
    if (r === "kaydet") return kaydet();
    if (r === "at") await vazgec();
    return r === "at";
  }

  // sürüklerken de gösterilir; cevap gelmeden yeni istek gönderilmez, son değer kaçmaz
  let soruluyor = false, bekleyen = false;
  async function onizle() {
    if (soruluyor) { bekleyen = true; return; }
    soruluyor = true;
    do { bekleyen = false; gorunumYaz(await py("tema_onizle", t)); } while (bekleyen);
    soruluyor = false;
  }
  const ayar = (etiket, k, enAz, enCok, goster, h = t) => {
    const s = kaydirici(etiket, enAz, enCok, h[k], goster, x => degis(k, x, h));
    if (k.endsWith("_kalin")) {
      s.giris.step = 100;
      const goster = () => { s.giris.value = h[k]; s.yazi.textContent = h[k]; dolu(s.giris); };
      kalinliklar.add(goster);
      goster();
    }
    // değere tıklayınca klavyeyle yazılır: Enter ya da dışarı tıklama uygular, Esc vazgeçer
    const y = s.yazi, ad = (h === t ? "" : "Mobil: ") + etiket;
    const duzenle = () => {
      const g = el("input");
      g.type = "number"; g.min = enAz; g.max = enCok; g.value = s.giris.value;
      g.setAttribute("aria-label", ad);
      let bitti = false;                          // yazıyı geri koymak blur'u bir daha tetikler
      const bitir = yeni => {
        if (bitti) return;
        bitti = true;
        y.textContent = goster(+s.giris.value);
        if (!yeni || yeni === s.giris.value) return;
        s.giris.value = yeni;                     // sınır dışını kaydırıcı kendisi sınıra çeker
        s.giris.dispatchEvent(new Event("input"));
      };
      g.addEventListener("keydown", e => {
        if (e.key !== "Escape" && e.key !== "Enter") return;
        e.preventDefault(); e.stopPropagation();
        bitir(e.key === "Enter" && g.value);
        y.focus();
      });
      g.addEventListener("blur", () => bitir(g.value));
      y.replaceChildren(g);
      g.select();
    };
    y.tabIndex = 0; y.title = `Tıklayıp yaz: ${enAz} - ${enCok}`;
    y.setAttribute("role", "button"); y.setAttribute("aria-label", ad + ": değeri yaz");
    y.addEventListener("click", () => y.firstElementChild || duzenle());
    y.addEventListener("keydown", e => { if (e.target === y && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); duzenle(); } });
    return s;
  };

  // "PC + mobil" kutucuğu: açıkken ayar ikisine de uygulanır, kapanınca altında telefonun kendi ayarı açılır.
  // kur(h, ciz): h'nin denetimi; bas (öğe ya da bas(ciz)) verilirse kutucuk onun yanında durur, denetimler alta tam genişlikte dizilir
  function ikili(isim, anahtarlar, kur, bas) {
    const kutu = el("div", "ikili"), ayri = () => anahtarlar[0] in t.mobil;
    const kutucuk = onayKutusu("PC + mobil", !ayri(), ortak => {
      for (const k of anahtarlar) if (ortak) delete t.mobil[k]; else t.mobil[k] = t[k];
      kirlet();
      ciz();
    });
    kutucuk.title = "PC + mobil";
    kutucuk.querySelector("input").setAttribute("aria-label", isim + ": PC + mobil");
    kutu.append(typeof bas === "function" ? bas(ciz) : bas || kur(t), kutucuk);
    function ciz() {
      while (kutucuk.nextSibling) kutucuk.nextSibling.remove();
      if (bas) kutu.append(kur(t, ciz));
      if (!ayri()) return;
      if (bas) kutu.append(aciklama("↳ Mobil", "etiket"));
      kutu.append(kur(t.mobil, ciz));
    }
    if (bas) kutu.classList.add("genis");
    ciz();
    return kutu;
  }
  const ikiliAyar = (etiket, k, ...ek) => ikili(etiket, [k], h => ayar(h === t ? etiket : "↳ Mobil", k, ...ek, h));
  const ikiliSecim = (etiket, secenek, k) => ikili(etiket, [k], h => {
    const s = secim(secenek, k, x => { degis(k, x, h); s.goster(); }, h);
    return s;
  }, aciklama(etiket, "etiket"));

  // seçenek düğmeleri yeniden çizilmez (tıklama animasyonu yarıda kesilmesin), yalnızca seçili olan değişir
  function secim(secenek, k, tikla, h = t) {
    const anahtarlar = Object.keys(secenek);
    const d = secenekler(anahtarlar.map(x => ({ k: x, ad: secenek[x] })), h[k], x => tikla(x));
    d.goster = () => [...d.children].forEach((b, i) => b.classList.toggle("secili", anahtarlar[i] === h[k]));
    return d;
  }

  // uzun liste: düğme yerine açılır liste
  const ikiliListe = (etiket, secenek, k) => ikili(etiket, [k], h => {
    const s = el("div", "kaydirici"), l = el("select");
    l.append(...Object.entries(secenek).map(([x, yazi]) => new Option(yazi, x, false, x === h[k])));
    l.setAttribute("aria-label", h === t ? etiket : "Mobil: " + etiket);
    l.addEventListener("change", () => degis(k, l.value, h));
    s.append(el("label", null, h === t ? etiket : "↳ Mobil"), l);
    return s;
  });

  // ---- sol: renk uyumu (Python: renk_uyumu, renk_kaynak; renk_uyumu.py). Taslaktan ayrıdır, hemen uygulanır ----
  function uyumCiz(kutu, u) {
    const d = [];
    if (u.acik) {
      const sec = secenekler([{ k: "", ad: "Kapalı" }, ...(u.we ? [{ k: "duvar", ad: "Duvar kağıdı" }] : []), { k: "tema", ad: "Tema" }], u.kaynak, async k => {
        const r = await py("renk_kaynak", k);
        if (!kirli) gorunumYaz(r.gorunum);
        uyumCiz(kutu, r);
        hataVarsa(r);
      });
      sec.style.setProperty("--n", 1);                // dar sütun: alt alta, eşit
      d.push(el("div", "baslik-alt", "Renk uyumu"),
        ipucu("Duvar kağıdı: programın vurgu renkleri ve görev çubuğu, Wallpaper Engine duvar kağıdına uyar. Tema: görev çubuğu temanın vurgu rengine uyar. Temaların ve görev çubuğu ayarların silinmez, kapatınca geri gelir."),
        sec);
      if (u.kaynak === "duvar" && !u.renk) d.push(el("p", "uyari", u.we ? "Bu duvar kağıdında belirgin bir renk yok; temanın ve görev çubuğunun kendi renkleri kullanılıyor." : "Wallpaper Engine bulunamadı; temanın ve görev çubuğunun kendi renkleri kullanılıyor."));
      if (u.kaynak && !u.gorev) d.push(aciklama(durumu.kapali.includes("gorev") ? "Görev çubuğunun da uyması için Sistem > Özellikler'den Görev çubuğu'nu aç." : "Görev çubuğunun da uyması için Görev çubuğu sayfasından aç."));
    }
    kutu.replaceChildren(...d);
    uyumNot.hidden = !(u.acik && u.renk);
  }

  // ---- sol: temalar ----
  function listeCiz() {
    liste.replaceChildren(...v.temalar.map(x => {
      const c = x.t, b = el("button", "tema-oge"), ust = el("div", "ust"), ornek = el("div", "ornekler"), secili = x.ad === v.secili;
      b.style.cssText = `background:${c.card.slice(0, 7)};color:${c.text};border-color:${secili ? c.accent : c.line};font-family:"${c.font}","Segoe UI",sans-serif`;
      b.title = x.ad;
      ust.append(el("b", null, x.ad), el("span", null, secili ? "✓ Kullanılıyor" : x.benim ? "" : "Hazır"));
      ornek.append(...v.anahtarlar.map(([k]) => renkKare(c[k])));
      b.append(ust, ornek);
      b.addEventListener("click", async () => { if (await ayril()) sirala(async () => { gorunumYaz(await py("tema_uygula", x.ad)); await tazele(); }); });
      return b;
    }));
  }
  const yeniTema = (isim, kaynak) => sirala(async () => { if (await yaz(bosAd(isim), kaynak, null)) ciz(); });
  // Wallpaper Engine klasörü: yol ve değiştirme düğmeleri alt alta
  async function weYolu(kutu) {
    const d = await py("duvar_yolu"), yol = el("div", "metin yol", d.yol || "Bulunamadı: Steam'de Wallpaper Engine kurulu değil.");
    const sec = async varsayilan => {
      const r = await py("duvar_yolu_sec", varsayilan);
      if (!r || hataVarsa(r)) return;
      if (!kirli) gorunumYaz(r.gorunum);
      weYolu(kutu);
    };
    kutu.replaceChildren(el("div", "baslik-alt", "Wallpaper Engine klasörü"), yol, dugme("📁  Klasörü değiştir…", "", () => sec(false)));
    if (d.ozel) kutu.append(dugme("⟲  Kendisi bulsun", "", () => sec(true)));
  }

  async function disaAktar() {
    const kod = await py("tema_kod", ad), p = pencereAc(`“${ad}” temasını dışa aktar`, true), y = el("textarea");
    y.value = kod; y.readOnly = true;
    p.govde.append(ipucu("Paylaşım kodu. Arkadaşın Tema > İçe aktar ile ekleyebilir. Duvar kağıdı ve eklediğin yazı tipi dosyası koda girmez: onda yoksa düz arka plan ve Segoe UI kullanılır."), y);
    p.alt.append(dugme("Dosyaya kaydet…", "sol", async () => { const r = await py("tema_dosyaya", ad); if (!hataVarsa(r) && r) bilgi("Kaydedildi: " + r.yol); }),
      dugme("Kodu kopyala", "onay", () => { y.select(); document.execCommand("copy"); }), dugme("Kapat", "", () => p.kapat(null)));
  }
  async function iceAktar() {
    if (!(await ayril())) return;
    const p = pencereAc("Tema içe aktar", true), y = el("textarea");
    y.placeholder = "Paylaşım kodunu buraya yapıştır";
    p.govde.append(y);
    const bitir = r => { if (r && !hataVarsa(r)) p.kapat(r.ad); };
    p.alt.append(dugme("Dosyadan…", "sol", async () => bitir(await py("tema_dosyadan"))), dugme("Vazgeç", "tehlike", () => p.kapat(null)),
      dugme("Ekle", "onay", async () => bitir(await py("tema_ice", y.value))));
    const eklenen = await p.bitti;
    if (eklenen) sirala(async () => { gorunumYaz(await py("tema_uygula", eklenen)); await tazele(); });
  }

  // ---- Wallpaper Engine (Steam) kütüphanesinden seçim: önizlemeli liste; tıklanan hemen arka plan olur ----
  async function duvarSec(bitince) {
    const kagitlar = await py("duvar_kagitlari"), p = pencereAc("Wallpaper Engine'den arka plan seç", true), kutular = el("div", "we-liste");
    for (const d of kagitlar) {
      const k = el("button", "we-kutu" + (t.arkaplan === "we" && t.duvar === d.id ? " secili" : "")), r = el("img");
      r.src = d.onizleme || ""; r.alt = ""; r.loading = "lazy";
      k.append(r, el("b", null, d.ad), el("span", null, d.dosya ? "Hareketli" : "Durağan resim"));
      k.addEventListener("click", () => { t.arkaplan = "we"; degis("duvar", d.id); p.kapat(true); });
      kutular.append(k);
    }
    p.govde.append(kagitlar.length ? kutular : aciklama("Wallpaper Engine bulunamadı ya da kütüphanende kullanılabilir duvar kağıdı yok."),
      ipucu("Video türündekiler hareketli oynar. Scene türündekileri yalnızca Wallpaper Engine oynatabildiği için ana görseli hareketsiz kullanılır, görseli çıkarılamayanın önizleme resmi bulanık gösterilir; web türündekiler listelenmez."));
    p.alt.append(dugme("Kapat", "", () => p.kapat(null)));
    await p.bitti;
    bitince();
  }

  // ---- sağ: seçili temanın ayarları ----
  function renkler() {
    const d = el("div", "tema-renkler");
    for (const [k, etiket] of v.anahtarlar) {
      const b = el("button", "tema-renk"), kare = renkKare(t[k]), yazi = el("span"), kod = el("small", null, t[k].toUpperCase());
      yazi.append(el("b", null, etiket), kod);
      b.append(kare, yazi);
      b.addEventListener("click", async () => {
        const yeni = await renkSec(t[k], etiket);
        if (!yeni) return;
        kare.firstChild.style.background = yeni; kod.textContent = yeni.toUpperCase();
        degis(k, yeni);
      });
      d.append(b);
    }
    return d;
  }
  // Yazı tipi listesi ve "Font ekle"; k: "font" ya da "baslik_font" (onda boş değer: yazılarla aynı)
  const fontListeleri = new Set();
  const kalinliklar = new Set();                 // "Kalınlık" satırlarını yazı tipine göre yazan, gösterip gizleyenler (kirlet çağırır)
  const tekKalin = (h, k) => v.tek_kalinlik.includes(h[k] || h.font);
  // tek kalınlıklı yazı tipi seçilince kalınlığı kendi hâline döner: ayarı gizli, eski değer yazıyı kalınlaştırıp kalmasın
  function fontYaz(k, deger, h) {
    h[k] = deger;
    const hepsi = { ...t, ...h };
    for (const [f, kalin] of [["font", "yazi_kalin"], ["baslik_font", "baslik_kalin"]])
      if ((f === k || !hepsi[f]) && kalin in h && tekKalin(hepsi, f)) h[kalin] = 400;
    return degis(k, deger, h);
  }
  function fontSec(k, isim, h) {
    const d = el("div", "dizi tema-font"), s = el("select");
    s.setAttribute("aria-label", h === t ? isim : "Mobil: " + isim);
    const doldur = () => {
      const adlar = !h[k] || v.fontlar.includes(h[k]) ? v.fontlar : [h[k], ...v.fontlar];
      s.replaceChildren(...(k === "baslik_font" ? [new Option("Yazılarla aynı", "")] : []), ...adlar.map(f => {
        const o = el("option", null, v.fontlar.includes(f) ? f : f + " (bu bilgisayarda yok)");
        o.value = f; o.style.fontFamily = `"${f}"`;
        return o;
      }));
      s.value = h[k];
    };
    doldur();
    fontListeleri.add(doldur);
    s.addEventListener("change", () => fontYaz(k, s.value, h));
    d.append(s, dugme("＋  Font ekle…", "", async () => {
      const r = await py("font_ekle");
      if (!r || hataVarsa(r)) return;
      yukluFontlar.delete(r.ad);                // aynı adla yeni dosya eklendiyse yeniden yüklensin
      if (!v.fontlar.includes(r.ad)) v.fontlar.push(r.ad);
      v.tek_kalinlik = r.tek_kalinlik;
      await fontYaz(k, r.ad, h);
      fontListeleri.forEach(f => f());          // iki panelin ve mobilin listesine de gelir
    }));
    if (h !== t && k === "font") d.prepend(aciklama("↳ Mobil: telefon, Font ekle ile eklediklerini ve kendisinde kurulu olanları gösterebilir."));
    return d;
  }
  // Büyüklük: temada 14 px'in yüzdesi (tema.py yazi_boy), burada piksel; kaydırıcının yanındaki sayı klavyeyle de yazılır
  function boyAyar(k, enCok, h) {
    const s = kaydirici(h === t ? "Büyüklük" : "↳ Mobil", 10, enCok, Math.round(h[k] * .14), String, x => { sayi.value = x; degis(k, Math.round(x / .14), h); });
    const sayi = el("input"), deger = el("span", "deger");
    sayi.type = "number"; sayi.min = 10; sayi.max = enCok; sayi.value = s.giris.value;
    sayi.title = `10 - ${enCok} px`;
    sayi.setAttribute("aria-label", (h === t ? "" : "Mobil: ") + "Büyüklük (piksel)");
    sayi.addEventListener("click", () => sayi.select());
    sayi.addEventListener("change", () => {
      if (!sayi.value) { sayi.value = s.giris.value; return; }
      s.giris.value = sayi.value;                 // sınır dışını kaydırıcı kendisi sınıra çeker
      s.giris.dispatchEvent(new Event("input"));
    });
    deger.append(sayi, "px");
    s.yazi.replaceWith(deger);
    return s;
  }
  function yaziPaneli(baslik, on, fontK, enCok, ...ek) {
    const boy = on + "_boy", kalin = ikiliAyar("Kalınlık", on + "_kalin", 100, 900, String), italik = on + "_italik";
    const goster = () => { kalin.hidden = tekKalin(t, fontK) && tekKalin({ ...t, ...t.mobil }, fontK); };
    kalinliklar.add(goster);
    goster();
    return kart(baslik, ...ek,
      ikili(baslik + ": yazı tipi", [fontK], h => fontSec(fontK, baslik + ": yazı tipi", h)), ikili("Büyüklük", [boy], h => boyAyar(boy, enCok, h)), kalin,
      ikili("İtalik", [italik], h => {
        const d = el("div", "italik");
        d.append(onayKutusu(h === t ? "İtalik" : "↳ Mobil: italik", h[italik] === "italic", x => degis(italik, x ? "italic" : "normal", h)));
        return d;
      }));
  }
  // ---- kendi düğmelerim ve kaydırıcılarım (Python: dugme_kaydet, dugme_sil; ayıklayan ve giydiren: gorunum.js kendiKur, surguKur) ----
  // ornek: kullanıcının üstünde oynayacağı çalışan tasarım; rehber: pencerede hep görünen "ne neyi değiştirir" listesi
  const surguOrnek = (yon, kalin, uzun, gecis) => `.ornek {
  ${kalin}: 12px;            /* çubuğun kalınlığı (en çok 40px) */
  border-radius: 6px;     /* çubuğun köşesi */
  /* dolu kısım, sonra boş kısım */
  background: linear-gradient(${gecis}, ${yon === "dikey" ? "var(--renk, var(--vurgu))" : "var(--vurgu)"} var(--dolu), #00000066 var(--dolu));
}
.ornek::-webkit-slider-thumb {
  ${kalin}: 22px;            /* tutamağın çubuğa göre eni */
  ${uzun}: 22px;             /* tutamağın çubuk boyunca uzunluğu */
  border-radius: 50%;     /* %50 = yuvarlak, 0 = köşeli */
  background: #ffffff;    /* tutamağın rengi */
  border: 3px solid var(--vurgu);
}
.ornek:hover::-webkit-slider-thumb {
  box-shadow: 0 0 10px var(--vurgu);   /* üzerine gelince parıltı */
}`;
  const TEMA_RENK = ["var(--vurgu)", "Sabit renk yerine temanın rengi; tema değişince o da değişir. Ötekiler: --vurgu2, --dugme, --dugme-ustune, --yazi, --onay, --tehlike"];
  const surguRehber = (yon, kalin) => [
    [`${kalin}`, "Çubuğun kalınlığı, en çok 40px"], ["background", "Çubuğun rengi; dolu ve boş kısmı burada ayrılır"],
    ["var(--dolu)", "Kaydırıcının yüzdesi: dolu kısım burada biter"], ["border-radius", "Köşelerin yuvarlaklığı"],
    ["::-webkit-slider-thumb", "Tutamak: eni, boyu, rengi, çerçevesi, gölgesi"], [":hover  :active", "Üzerine gelince ve tutunca"], TEMA_RENK,
    ...(yon === "dikey" ? [["var(--renk)", "Izgarada o tuşa seçtiğin renk"], ["Ekolayzırda", "Kalın tasarım sütuna sığacak kadar daralır, ara bantlar küçük görünür"], ["Kaydırma çubuğunda", "Boş kısmın rengi ve tutamak görünür; kalınlık en çok 14px, tutamağın boyu listenin uzunluğuna göredir"]] : []),
    ["Değişmeyenler", "Uzunluğu, yeri ve yönü program verir; animasyon (@keyframes) ve internetten resim kullanılmaz"]];
  const surgu = (yon, kalin, uzun, gecis) => ({ baslik: "Kendi kaydırıcılarım", bos: "Programın kaydırıcısı", yeni: "Kaydırıcı ekle", duzenle: "Kaydırıcıyı düzenle", ad: "Benim kaydırıcım", yon, bulunamadi: 'Bu HTML\'de kaydırıcı yok: <input type="range"> olmalı.',
    html: '<input type="range" class="ornek">', css: surguOrnek(yon, kalin, uzun, gecis), rehber: surguRehber(yon, kalin) });
  const TASARIM = {
    kendi: { baslik: "Kendi düğmelerim", bos: "Programın düğmesi", yeni: "Düğme ekle", duzenle: "Düğmeyi düzenle", ad: "Benim düğmem", bulunamadi: "Bu HTML'de düğme bulunamadı.",
      html: '<button class="ornek">Düğme</button>', css: `.ornek {
  background: linear-gradient(135deg, #7c3aed, #2563eb);   /* zemin: tek renk de olur */
  color: #ffffff;                      /* yazının rengi */
  border: 1px solid #a78bfa;           /* çerçeve: kalınlık, biçim, renk */
  border-radius: 10px;                 /* köşe */
  box-shadow: 0 4px 12px #7c3aed66;    /* gölge */
  transition: .2s;                     /* geçişin süresi */
}
.ornek:hover {                         /* üzerine gelince */
  background: linear-gradient(135deg, #9333ea, #3b82f6);
  box-shadow: 0 6px 18px #7c3aedaa;
}
.ornek:active {                        /* tıklayınca */
  transform: scale(.96);
}`, rehber: [["background", "Düğmenin zemini"], ["color", "Yazının rengi"], ["border", "Çerçevesi"], ["border-radius", "Köşelerin yuvarlaklığı"], ["box-shadow", "Gölge ya da parıltı"],
        [":hover  :active", "Üzerine gelince ve tıklayınca"], ["@keyframes", "Sürekli oynayan animasyon"], TEMA_RENK,
        ["Değişmeyenler", "Yazısını, boyunu, yerini ve yazı boyutunu program verir; internetten resim kullanılmaz"]] },
    kendi_yatay: surgu("yatay", "height", "width", "to right"),
    kendi_dikey: surgu("dikey", "width", "height", "to top"),
  };
  // Bölüm ve penceresi .kendisiz: yapıştırılan tasarım ne olursa olsun buradaki düğmeler hep programınki
  function kendiBolum(tur, h, ciz) {
    const kutu = el("div", "kendisiz"), T = TASARIM[tur];
    const eklenen = v.tasarimlar[tur], liste = [...eklenen, ...(h[tur] && !eklenen.some(d => d.ad === h[tur].ad) ? [h[tur]] : [])];
    const satir = (yazi, d, ...ek) => {
      const s = el("div", "satir"), secili = (h[tur]?.ad || null) === (d?.ad || null);
      s.append(el("span", "ad", yazi), ...ek, dugme(secili ? "✓ Seçili" : "Seç", "kucuk" + (secili ? " secili" : ""), () => { degis(tur, d, h); ciz(); }));
      return s;
    };
    kutu.append(satir(T.bos, null), ...liste.map(d => satir(d.ad, d, dugme("Düzenle", "kucuk", () => tasarimDuzenle(tur, d, ciz, h)), dugme("Sil", "kucuk tehlike", async () => {
        if (!(await onayla(`'${d.ad}' tasarımı silinsin mi? Onu kullanan temalar programınkine döner.`, "Sil", true))) return;
        await py("dugme_sil", d.ad, tur);
        v = await py("temalar");
        tasarimDegis(tur, d.ad, null);
        ciz();
      }))));
    if (tur === "kendi" && h.kendi) for (const [k, yazi] of [["kendi_renk", "Renkleri"], ["kendi_kose", "Köşesi ve çerçevesi"], ["kendi_hareket", "Üzerine gelince ve tıklayınca"]]) {
      const s = secim(KIMDEN, k, x => { degis(k, x, h); s.goster(); }, h);
      kutu.append(aciklama(yazi, "etiket"), s);
    }
    return kutu;
  }
  // listede değişen / silinen (yeni: null) tasarım taslakta da değişir
  function tasarimDegis(tur, eski, yeni) {
    for (const h of [t, t.mobil]) if (h[tur]?.ad === eski) h[tur] = yeni;
    onizle();
  }
  async function tasarimDuzenle(tur, d, bitince, h) {
    const T = TASARIM[tur], p = pencereAc(d ? T.duzenle : T.yeni, true), hata = el("p", "uyari"), bos = () => {};
    p.d.classList.add("kendisiz");
    const rehber = el("dl", "kendi-rehber");
    for (const [kod, anlam] of T.rehber) rehber.append(el("dt", null, kod), el("dd", null, anlam));
    const ornekle = dugme("Örneği yükle", "", () => { isim.value ||= T.ad; html.value = T.html; css.value = T.css; goster(); });
    p.govde.append(aciklama("Örneği yükle, renkleri ve sayıları değiştir; sonucu önizlemede hemen görürsün. Bir siteden (örneğin uiverse.io) kopyaladığın HTML ve CSS'i de yapıştırabilirsin."), esit(ornekle));
    let sayac = 0;
    const alan = (etiketi, tag, deger, ornek) => {
      const g = el(tag), l = el("label", "kendi-alan");
      g.value = deger || ""; g.placeholder = ornek; g.spellcheck = false;
      g.addEventListener("input", () => { clearTimeout(sayac); sayac = setTimeout(goster, 250); });
      l.append(el("span", null, etiketi), g);
      p.govde.append(l);
      return g;
    };
    const isim = alan("Ad", "input", d?.ad, T.ad), html = alan("HTML", "textarea", d?.html, T.html), css = alan("CSS", "textarea", d?.css, ".ornek { … }");
    isim.maxLength = 40; html.maxLength = 4000; css.maxLength = 20000; css.rows = 9;
    let ornek;
    if (!T.yon) ornek = esit(dugme("Düğme", "", bos), dugme("Ana düğme", "ana", bos), dugme("Seçili", "secili", bos), dugme("Kaydet", "onay", bos), dugme("Sil", "tehlike", bos), Object.assign(dugme("Kapalı", "", bos), { disabled: true }));
    else {
      const k = kaydirici("Örnek", 0, 100, 60, x => "%" + x);
      ornek = el("div", "surgu-ornek " + T.yon);
      ornek.append(T.yon === "dikey" ? k.giris : k);
    }
    ornek.classList.add("kendi-ornek");
    p.govde.append(el("div", "baslik-alt", "Önizleme"), ornek, hata, el("div", "baslik-alt", "Neyi nasıl değiştirirsin"), rehber);
    const giydir = x => {
      if (T.yon) return surguYaz(T.yon, x, `.surgu-ornek.${T.yon} input[type=range]:not(#_)`);
      const stil = document.documentElement.style;
      return kendiYaz(ornek, "kendi-dene", x, { ...t, ...h, tema: Object.fromEntries(["--vurgu", "--onay", "--tehlike"].map(k => [k, stil.getPropertyValue(k)])) });
    };
    function goster() {
      const dolu_ = html.value.trim() && css.value.trim(), oldu = giydir(dolu_ ? { ad: isim.value.trim(), html: html.value, css: css.value } : null);
      ornekle.disabled = !!(html.value.trim() || css.value.trim());      // yazılanın üstüne yazmasın
      hata.textContent = dolu_ && !oldu ? T.bulunamadi : "";
      return oldu;
    }
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", async () => {
      if (html.value.trim() && css.value.trim() && !goster()) return;
      const r = await py("dugme_kaydet", d?.ad ?? null, isim.value, html.value, css.value, tur);
      if (r.hata) hata.textContent = r.hata; else p.kapat(r.dugme);
    }));
    goster();
    const yeni = await p.bitti;
    clearTimeout(sayac);
    giydir(null);
    if (!yeni) return;
    v = await py("temalar");
    if (d) tasarimDegis(tur, d.ad, yeni);
    else degis(tur, yeni, h);
    bitince();
  }
  function arkaPlan() {
    const d = el("div"), s = secim(arka(), "arkaplan", k => { if (k === "we") return duvarSec(goster); degis("arkaplan", k); goster(); });
    const gorunurluk = ayar("Duvar kağıdı görünürlüğü", "gorunurluk", 10, 100, x => "%" + x);
    const goster = () => { s.goster(); gorunurluk.hidden = t.arkaplan !== "we"; };
    goster();
    d.append(s, gorunurluk, ayar("Kartların arkasını bulandır", "bulaniklik", 0, 30, x => x + " px"));
    return d;
  }

  // ---- Animasyonlar: her yer bir satır (hareket, tür, süre, eğri); adları ve çizimleri hareket.js, hareket.css ----
  const cevir = l => Object.fromEntries(Object.entries(l).map(([k, a]) => [k, [a.h, a.t, a.ms, v.egriler[a.e]]]));
  // Düzenlenen takımla (PC ya da mobil) burada bir kez oynatır
  function oynat(h, yer, id) {
    const onceki = [anim, animSayfa];
    hareketYaz(cevir(h.anim), cevir(h.anim_sayfa));
    if (yer === "sayfa") sayfaGecis(() => document.getElementById("sayfa"), id, () => {});
    else if (yer === "acilis") acilisOynat();
    else if (yer === "kapanis") kapanisOynat().then(perdeKaldir);
    else if (yer === "kart") document.querySelectorAll(".tema-sekme:not([hidden]) > .kart").forEach((k, i) => gir(k, "kart", i * 120));
    else if (yer === "pencere") bilgi("Pencereler böyle açılıp kapanır.", "Örnek pencere");
    else if (yer === "menu") menuAc(...sonNokta, ["Örnek menü", ["Birinci", () => {}], ["İkinci", () => {}], ["Üçüncü", () => {}]]);
    else if (yer === "panel") gir(document.querySelector(".anim-tablo"), "panel");
    else bildir("Örnek bildirim", "", 2);
    setTimeout(() => hareketYaz(...onceki), 50);      // pencere ve menü eklendikten sonra
  }
  const acilir = (isim, secenek, secili, sec) => {
    const son = x => ["yok", "rastgele"].indexOf(x) + 1, s = el("select");
    s.append(...Object.entries(secenek).sort(([a, x], [b, y]) => son(b) - son(a) || x.localeCompare(y, "tr")).map(([k, ad]) => new Option(ad, k, false, k === secili)));
    s.setAttribute("aria-label", isim); s.addEventListener("change", () => sec(s.value));
    return s;
  };
  // a: dörtlü; yaz(alan, değer); dugmeler: satırın sonundakiler
  function animSatiri(isim, yer, a, yaz, ...dugmeler) {
    const turler = Object.fromEntries(Object.entries(TUR).filter(([k]) => !(["kart", "panel", "bildirim", "acilis"].includes(yer) ? ["git", "ikisi"] : yer === "kapanis" ? ["gel", "ikisi"] : []).includes(k)));      // yalnızca gelişi ya da gidişi olanlar
    const sure = kaydirici("", 100, 1500, a.ms, x => (x / 1000).toLocaleString("tr", { minimumFractionDigits: 2 }) + " sn", x => yaz("ms", x));
    sure.giris.step = 20; sure.giris.value = a.ms; dolu(sure.giris); sure.giris.setAttribute("aria-label", isim + ": süre");
    const s = el("div", "anim-satir");
    s.append(el("span", "ad", isim), acilir(isim + ": hareket", HAREKET[yer], a.h, x => yaz("h", x)), acilir(isim + ": tür", turler, a.t in turler ? a.t : yer === "kapanis" ? "git" : "gel", x => yaz("t", x)), sure,
      acilir(isim + ": hız eğrisi", Object.fromEntries(Object.entries(SEKIL).slice(1)), a.e, x => yaz("e", x)), ...dugmeler);
    return s;
  }
  let animMobil = false;                      // PC ve mobil ayrıyken hangisi düzenleniyor
  function animasyonlar() {
    const ust = el("div", "ikili"), tablo = el("div", "anim-tablo"), ozel = el("div", "anim-tablo");
    const cizAnim = () => {
      const ayri = "anim" in t.mobil, h = ayri && animMobil ? t.mobil : t;
      const kutucuk = onayKutusu("PC + mobil", !ayri, ortak => {
        for (const k of ["anim", "anim_sayfa"]) if (ortak) delete t.mobil[k]; else t.mobil[k] = t[k];
        kirlet(); cizAnim();
      });
      ust.replaceChildren(ayri ? secenekler([{ k: false, ad: "Bilgisayar" }, { k: true, ad: "Telefon" }], animMobil, x => { animMobil = x; cizAnim(); }) : el("span"), kutucuk);
      const baslik = el("div", "anim-satir anim-bas");
      baslik.append(...["", "Hareket", "Tür", "Süre", "Hız eğrisi", ""].map(x => el("span", null, x)));
      tablo.replaceChildren(baslik, ...Object.entries(YERLER).map(([yer, isim]) => animSatiri(isim, yer, h.anim[yer],
        (k, x) => degis("anim", { ...h.anim, [yer]: { ...h.anim[yer], [k]: x } }, h), dugme("▶  Oynat", "kucuk", () => oynat(h, yer, "")))));
      const pc = ayri && animMobil ? {} : Object.fromEntries(durumu.sayfalar.map(p => [p.id, p.ad])), tel = ayri && !animMobil ? {} : TEK, adlar = { ...pc, ...tel };
      const ek = acilir("Sayfa seç", {}, "", id => { degis("anim_sayfa", { ...h.anim_sayfa, [id]: { ...h.anim.sayfa } }, h); cizAnim(); });
      ek.append(new Option("＋  Sayfa ekle…", ""), ...[["Bilgisayar", pc], ["Telefon", tel]].map(([ad, l]) => {
        const g = el("optgroup"); g.label = ad;
        g.append(...Object.entries(l).filter(([id]) => !(id in h.anim_sayfa)).map(([id, x]) => new Option(x, id)));
        return g;
      }).filter(g => g.children.length));
      ek.value = "";
      ozel.replaceChildren(...Object.entries(h.anim_sayfa).filter(([id]) => id in adlar).map(([id, a]) => {
        const sil = dugme("✕", "kucuk", () => { const { [id]: _, ...kalan } = h.anim_sayfa; degis("anim_sayfa", kalan, h); cizAnim(); });
        sil.title = "Genel geçişe dön"; sil.setAttribute("aria-label", adlar[id] + ": genel geçişe dön");
        const oyna = dugme("▶", "kucuk", () => oynat(h, "sayfa", id)); oyna.title = "Oynat"; oyna.setAttribute("aria-label", adlar[id] + ": oynat");
        return animSatiri((id in TEK ? "Telefon: " : "") + adlar[id], "sayfa", a, (k, x) => degis("anim_sayfa", { ...h.anim_sayfa, [id]: { ...h.anim_sayfa[id], [k]: x } }, h), oyna, sil);
      }), ek);
    };
    cizAnim();
    const p = kart("Animasyonlar", ipucu("Hareket sayfanın ya da kutunun nasıl geldiğini, tür bu sırada nasıl belirip kaybolduğunu, hız eğrisi nasıl hızlanıp yavaşladığını seçer; üçü birbirinden bağımsızdır. Program tepsiden dönerken açılış yarı sürede oynar."), ust, tablo);
    if (azHareket.matches) p.insertBefore(aciklama("Windows'ta animasyon efektleri kapalı olduğu için hiçbiri oynamaz. Açmak için: Windows Ayarlar > Erişilebilirlik > Görsel efektler.", "uyari"), ust);
    return [p, kart("Sayfaya özel geçişler", ipucu("Eklemediğin sayfalar yukarıdaki Sayfa geçişi ile açılır. Gidilen sayfanın geçişi oynar."), ozel)];
  }

  function ciz() {
    const secili = v.temalar.find(x => x.ad === v.secili) || v.temalar.find(x => x.ad === "Mor");
    ad = secili.ad; benim = secili.benim; t = { ...secili.t, mobil: { ...secili.t.mobil } }; kirli = false;
    fontlariYukle(v.font_dosyalari);
    fontListeleri.clear(); kalinliklar.clear();

    liste = el("div", "tema-liste");
    const dugmeler = el("div", "tema-dugmeler");
    kaydetDugme = dugme("Kaydet", "onay", kaydet);
    vazgecDugme = dugme("Vazgeç", "tehlike", vazgec);
    const we = el("div", "tema-dugmeler tek");
    dugmeler.append(kaydetDugme, vazgecDugme,
      dugme("＋  Yeni tema", "", async () => { if (await ayril()) yeniTema("Temam", v.temalar.find(x => x.ad === "Mor").t); }),
      dugme("✎  Kopyala", "", () => yeniTema(ad + " kopya", t)),
      dugme("⇩  İçe aktar", "", iceAktar), dugme("⇪  Dışa aktar", "", async () => { if (await ayril()) disaAktar(); }));
    if (durumu.we_tema) weYolu(we);
    uyumKutu = el("div"); uyumKutu.id = "renk-uyumu";
    uyumNot = aciklama("Vurgu ve İkinci vurgu şu an duvar kağıdından geliyor (Renk uyumu). Burada seçtiklerin renk uyumu kapanınca görünür.");
    uyumNot.hidden = true;
    py("renk_uyumu").then(u => uyumCiz(uyumKutu, u));

    adGirisi = el("input");
    adGirisi.type = "text"; adGirisi.maxLength = 40; adGirisi.value = ad; adGirisi.disabled = !benim;
    adGirisi.setAttribute("aria-label", "Temanın adı");
    adGirisi.addEventListener("input", () => kirlet());
    const adSatiri = el("div", "dizi tema-ad");
    not = aciklama("");
    adSatiri.append(adGirisi, not);
    const silDugme = dugme("🗑  Sil", "tehlike", async () => {
      if (await onayla(`'${ad}' teması silinsin mi?`, "Sil", true)) sirala(async () => { gorunumYaz(await py("tema_sil", ad)); await tazele(); });
    });
    if (benim) adSatiri.append(silDugme);
    kirlet(false);

    const kose = x => x === 0 ? "Köşeli" : x === 100 ? "Yassı" : "%" + x, ms = x => x ? x + " ms" : "Kapalı";
    const dene = el("div", "dizi esit"), satir = el("div", "satir"), bos = () => {};
    dene.style.setProperty("--n", 3);
    dene.append(dugme("Ana düğme", "ana", bos), dugme("Düğme", "", bos), dugme("Seçili", "secili", bos), dugme("Kaydet", "onay", bos), dugme("Sil", "tehlike", bos), Object.assign(dugme("Kapalı", "", bos), { disabled: true }));
    satir.append(el("span", "sira", "1"), el("span", "ad", "Örnek satır"), el("span", "hal kullanilan", "Kullanılıyor"));
    const genis = k => { k.classList.add("genis"); return k; };
    const kendi = (tur, ...ek) => ikili(TASARIM[tur].baslik, [tur, ...ek], (h, ciz) => kendiBolum(tur, h, ciz), ciz => dugme(`＋  ${TASARIM[tur].yeni}…`, "", () => tasarimDuzenle(tur, null, ciz, t)));
    const SEKMELER = {
      "Renkler": [genis(kart("Renkler", uyumNot, renkler()))],
      "Tasarım": [
        kart("Kart tasarımı", ipucu("Panellerin ve pencerelerin yalnızca dış çizimi değişir, renkler temanınkidir. Köşenin şeklini çizim verir, aşağıdaki kart köşesi ayarı keskinliğini yumuşatır: Bilet'in delikleri Köşeli'de kare, Yassı'da yuvarlak kesilir."),
          ikiliSecim("Çizim", KART, "kart_tasarim")),
        kart("Başlık tasarımı", ikiliSecim("Çizim", BASLIKTA, "baslik_tasarim"), ikiliSecim("Yeri", YER, "baslik_yer")),
        genis(kart("Köşeler", ikiliAyar("Düğmeler ve satırlar", "dugme_kose", 0, 100, kose), ikiliAyar("Kartlar", "kart_kose", 0, 100, kose), ikiliAyar("Düğme çerçevesi", "outline", 0, 6, x => x + " px")))],
      "Yazı tipi": [
        yaziPaneli("Başlıklar", "baslik", "baslik_font", 22, ipucu("Panel ve pencere başlıkları. Büyüklük panel başlığınındır; sayfa başlığı onun bir buçuk katıdır.\n\nKalınlık, yalnızca birden çok kalınlığı olan yazı tiplerinde görünür.")),
        yaziPaneli("Yazılar", "yazi", "font", 18, ipucu("Başlık dışındaki bütün yazılar; Işıklar'daki oda çizimi de bunu kullanır. Düğmeler ve satır adları seçtiğin kalınlıktan bir kademe daha kalın yazılır.\n\nKalınlık, yalnızca birden çok kalınlığı olan yazı tiplerinde görünür.\n\nEklediğin yazı tipi Duvar kağıdı sayfasının listesinde de çıkar."))],
      "Düğmeler": [
        kart("Üzerine gelince", ipucu("Animasyon şekli hareketin nasıl hızlanıp yavaşladığıdır; Kendi hâli, her animasyonun kendi şeklidir. En uzun süre, durmadan tekrarlayan Nabız, Zıpla ve Gökkuşağı içindir: süre dolunca animasyon durur, düğmeye yeniden gelince baştan başlar."),
          ikiliSecim("Animasyon", USTUNE, "ustune"), ikiliListe("Animasyon şekli", SEKIL, "ustune_sekil"), ikiliAyar("Animasyon süresi", "anim_ms", 0, 400, ms),
          ikiliAyar("En uzun süre", "ustune_enuzun", 0, 30, x => x ? x + " sn" : "Sınırsız"), ikiliAyar("Parlama", "hover", 0, 100, yuzde)),
        kart("Tıklayınca", ikiliSecim("Animasyon", BASINCA, "basinca"), ikiliListe("Animasyon şekli", SEKIL, "basinca_sekil"), ikiliAyar("Animasyon süresi", "basinca_ms", 0, 400, ms), ikiliAyar("Koyulaşma", "press", 0, 100, yuzde)),
        kart("Dene", dene, satir),
        kart("Kendi düğmelerim", ipucu("HTML ve CSS ile kendi düğmeni ekle; bütün düğmeler o görünümü alır. Ekleme penceresinde hazır bir örnek ve neyi nasıl değiştireceğin yazar. Tasarım temayla birlikte saklanır ve paylaşılır."),
          kendi("kendi", "kendi_renk", "kendi_kose", "kendi_hareket"))],
      "Kaydırıcılar": [
        kart("Yatay kaydırıcılar", ipucu("Programdaki ve telefondaki yüzde kaydırıcıları. HTML ve CSS ile kendi kaydırıcını da ekleyebilirsin; ekleme penceresinde hazır bir örnek ve neyi nasıl değiştireceğin yazar."),
          ikiliSecim("Görünüm", SURGU, "surgu"), kendi("kendi_yatay")),
        kart("Dikey kaydırıcılar", ipucu("Listelerin ve sayfaların kaydırma çubukları. Kendi tasarımın bunlarla birlikte ekolayzırın bantlarında ve telefondaki yatay ızgaranın kaydırıcılarında da kullanılır."),
          ikiliSecim("Görünüm" + (t.kendi_dikey ? " (şimdi kendi tasarımın kullanılıyor)" : ""), SURGU, "cubuk"), kendi("kendi_dikey"))],
      "Animasyonlar": animasyonlar().map(genis),
      "Arka plan": [genis(kart("Arka plan", arkaPlan()))],
    };
    const duzen = el("div", "tema-sayfa"), sag = el("div", "tema-sag"), ust = el("section", "kart tema-ust"), sekmeler = el("div", "dizi esit tema-sekmeler"), icerik = {};
    const sekmeAc = ad => {
      acikSekme = ad;
      for (const [k, d] of Object.entries(icerik)) {
        d.hidden = k !== ad;
        d.sekme.classList.toggle("secili", k === ad); d.sekme.setAttribute("aria-selected", k === ad);
      }
    };
    sekmeler.setAttribute("role", "tablist"); sekmeler.style.setProperty("--n", Object.keys(SEKMELER).length);
    for (const [k, paneller] of Object.entries(SEKMELER)) {
      const d = icerik[k] = el("div", "tema-sekme"), b = d.sekme = dugme(k, "", () => sekmeAc(k));
      b.setAttribute("role", "tab"); d.setAttribute("role", "tabpanel"); d.setAttribute("aria-label", k);
      d.append(...paneller);
      d.addEventListener("ac", () => sekmeAc(k));      // aramadan gelindi (ortak.js: panelAc)
      sekmeler.append(b);
    }
    sekmeAc(acikSekme);
    ust.append(el("h2", null, "Seçili tema"), adSatiri,
      ipucu("PC + mobil kutucuğu açıkken ayar hem bilgisayarda hem telefonda geçerlidir. Kapatınca altında telefonun kendi ayarı açılır; o ayar burada önizlenmez, Kaydet'e basınca telefonda görünür."), sekmeler);
    sag.append(ust, ...Object.values(icerik));
    duzen.append(kart("Temalar", liste, dugmeler, uyumKutu, we), sag);
    kok.replaceChildren(duzen);
    listeCiz();
    liste.children[v.temalar.indexOf(secili)].scrollIntoView({ block: "nearest" });
  }
  const tazele = async () => { v = await py("temalar"); ciz(); };

  return { ayril, taslak: () => kirli && kok.isConnected, olay(ad) { if (ad === "gorunum" && uyumKutu) py("renk_uyumu").then(u => uyumCiz(uyumKutu, u)); }, ac(sayfa) { kok = sayfa.querySelector("#tm-govde"); tazele(); } };
})();
