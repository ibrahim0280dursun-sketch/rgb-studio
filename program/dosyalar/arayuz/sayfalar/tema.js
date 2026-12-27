// Tema sayfası: solda temalar, sağda seçili temanın bütün görünümü (renkler, yazı tipi, köşeler, animasyonlar, arka plan).
// Değişiklikler taslaktır: ekranda hemen görünür, "Kaydet"e basınca yazılır, "Vazgeç" kayıtlı hâline döner.
// Hazır tema değişmez, kaydedince kendi kopyası oluşur.
// Python: Kopru.temalar, tema_onizle / _kaydet / _uygula / _sil / _ice ..., font_ekle, duvar_kagitlari
"use strict";

sayfalar.tema = (() => {
  const USTUNE = { yuksel: "Yüksel", buyu: "Büyü", isilda: "Işılda", supur: "Süpür", dol: "Dol", cerceve: "Çerçeve", nabiz: "Nabız", salla: "Salla", egil: "Eğil", altcizgi: "Alt çizgi", golge: "Sert gölge", ucboyut: "Üç boyut", zipla: "Zıpla", gokkusagi: "Gökkuşağı", yok: "Yok" };
  const BASINCA = { kucul: "Küçül", bas: "Bas", sisir: "Şişir", cevir: "Çevir", halka: "Halka", dalga: "Dalga", yaylan: "Yaylan", titre: "Titre", flas: "Flaş", gom: "Göm", don: "Dön", sek: "Sek", negatif: "Negatif", tara: "Tara", yok: "Yok" };
  const arka = () => ({ duz: "Düz", aurora: "Aurora", spektrum: "Spektrum", ...(durumu.we_tema ? { we: "Wallpaper Engine…" } : {}) });
  let kok = null, v = null;                   // v: Python'daki liste (temalar, secili, fontlar)
  let ad = "", benim = false, t = null;       // düzenlenen tema; t: bütün ayarları (tema.theme_full)
  const SURGU = { klasik: "Klasik", neon: "Neon", hap: "Hap", ince: "İnce", cam: "Cam", cizgili: "Çizgili", noktali: "Noktalı", basamak: "Basamak", kabartma: "Kabartma", halka: "Halka", elmas: "Elmas", isi: "Isı" };
  const KIMDEN = { tasarim: "Tasarımınki", tema: "Temanınki" };        // kendi düğmesinin rengi, köşesi, hareketi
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
    not.textContent = k ? "Kaydedilmemiş değişiklik var: solda Kaydet ya da Vazgeç."
      : benim ? "Değişiklikler ekranda hemen görünür; kalıcı olması için Kaydet'e bas." : "Bu hazır bir tema. Değiştirip kaydedersen kendi kopyan oluşur.";
  }
  const degis = (k, deger) => { t[k] = deger; kirlet(); return onizle(); };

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
  const ayar = (etiket, k, enAz, enCok, goster) =>
    kaydirici(etiket, enAz, enCok, t[k], goster, x => degis(k, x));

  // seçenek düğmeleri yeniden çizilmez (tıklama animasyonu yarıda kesilmesin), yalnızca seçili olan değişir
  function secim(secenek, k, tikla) {
    const anahtarlar = Object.keys(secenek);
    const d = secenekler(anahtarlar.map(x => ({ k: x, ad: secenek[x] })), t[k], x => tikla(x));
    if (anahtarlar.length > 6) d.style.setProperty("--n", anahtarlar.length % 6 ? 5 : 6);
    d.goster = () => [...d.children].forEach((b, i) => b.classList.toggle("secili", anahtarlar[i] === t[k]));
    return d;
  }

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
  function yaziTipi() {
    const d = el("div", "dizi tema-font"), s = el("select");
    s.setAttribute("aria-label", "Yazı tipi");
    const doldur = () => {
      const adlar = v.fontlar.includes(t.font) ? v.fontlar : [t.font, ...v.fontlar];
      s.replaceChildren(...adlar.map(f => {
        const o = el("option", null, v.fontlar.includes(f) ? f : f + " (bu bilgisayarda yok)");
        o.value = f; o.style.fontFamily = `"${f}"`;
        return o;
      }));
      s.value = t.font;
    };
    doldur();
    s.addEventListener("change", () => degis("font", s.value));
    d.append(s, dugme("＋  Font ekle…", "", async () => {
      const r = await py("font_ekle");
      if (!r || hataVarsa(r)) return;
      yukluFontlar.delete(r.ad);                // aynı adla yeni dosya eklendiyse yeniden yüklensin
      await degis("font", r.ad);
      doldur();
    }));
    return d;
  }
  // ---- kendi düğmelerim (Python: dugme_kaydet, dugme_sil; ayıklayan ve giydiren: gorunum.js kendiKur) ----
  // Bölüm ve penceresi .kendisiz: yapıştırılan tasarım ne olursa olsun buradaki düğmeler hep programınki
  function kendiBolum() {
    const kutu = el("div", "kendisiz");
    const sec = d => { degis("kendi", d); bolumCiz(); };
    function bolumCiz() {
      const liste = [...v.dugmeler, ...(t.kendi && !v.dugmeler.some(d => d.ad === t.kendi.ad) ? [t.kendi] : [])];
      const satir = (yazi, d, ...ek) => {
        const s = el("div", "satir"), secili = (t.kendi?.ad || null) === (d?.ad || null);
        s.append(el("span", "ad", yazi), ...ek, dugme(secili ? "✓ Seçili" : "Seç", "kucuk" + (secili ? " secili" : ""), () => sec(d)));
        return s;
      };
      kutu.replaceChildren(
        ipucu("Bir siteden (örneğin uiverse.io) kopyaladığın düğmenin HTML ve CSS'ini yapıştır; bütün düğmeler o görünümü alır. Boyları ve yazı boyunu program verir, tasarımın yalnızca görünüşü kullanılır. Tasarım temayla birlikte saklanır ve paylaşılır."),
        satir("Programın düğmesi", null),
        ...liste.map(d => satir(d.ad, d, dugme("Düzenle", "kucuk", () => dugmeDuzenle(d, bolumCiz)), dugme("Sil", "kucuk tehlike", async () => {
          if (!(await onayla(`'${d.ad}' düğmesi silinsin mi? Onu kullanan temalar programın düğmesine döner.`, "Sil", true))) return;
          await py("dugme_sil", d.ad);
          v = await py("temalar");
          if (t.kendi?.ad === d.ad) { t.kendi = null; onizle(); }
          bolumCiz();
        }))),
        esit(dugme("＋  Düğme ekle…", "", () => dugmeDuzenle(null, bolumCiz))));
      if (t.kendi) for (const [k, yazi] of [["kendi_renk", "Renkleri"], ["kendi_kose", "Köşesi ve çerçevesi"], ["kendi_hareket", "Üzerine gelince ve tıklayınca"]]) {
        const s = secim(KIMDEN, k, x => { degis(k, x); s.goster(); });
        kutu.append(aciklama(yazi, "etiket"), s);
      }
    }
    bolumCiz();
    return kutu;
  }
  async function dugmeDuzenle(d, bitince) {
    const p = pencereAc(d ? "Düğmeyi düzenle" : "Düğme ekle", true), hata = el("p", "uyari"), bos = () => {};
    p.d.classList.add("kendisiz");
    const alan = (etiketi, tur, deger, ornek) => {
      const g = el(tur), l = el("label", "kendi-alan");
      g.value = deger || ""; g.placeholder = ornek; g.spellcheck = false;
      g.addEventListener("input", () => { clearTimeout(sayac); sayac = setTimeout(goster, 250); });
      l.append(el("span", null, etiketi), g);
      p.govde.append(l);
      return g;
    };
    let sayac = 0;
    const isim = alan("Ad", "input", d?.ad, "Neon düğme"), html = alan("HTML", "textarea", d?.html, '<button class="btn"><span>Düğme</span></button>'), css = alan("CSS", "textarea", d?.css, ".btn { background: linear-gradient(45deg, #f06, #60f); }");
    isim.maxLength = 40; html.maxLength = 4000; css.maxLength = 20000;
    const ornek = esit(dugme("Düğme", "", bos), dugme("Ana düğme", "ana", bos), dugme("Seçili", "secili", bos), dugme("Kaydet", "onay", bos), dugme("Sil", "tehlike", bos), Object.assign(dugme("Kapalı", "", bos), { disabled: true }));
    ornek.classList.add("kendi-ornek");
    p.govde.append(el("div", "baslik-alt", "Önizleme"), ornek, hata);
    const tasarim = () => ({ ad: isim.value.trim(), html: html.value, css: css.value });
    function goster() {
      const dolu_ = html.value.trim() && css.value.trim(), stil = document.documentElement.style;
      const oldu = kendiYaz(ornek, "kendi-dene", dolu_ ? tasarim() : null, { ...t, tema: Object.fromEntries(["--vurgu", "--onay", "--tehlike"].map(k => [k, stil.getPropertyValue(k)])) });
      hata.textContent = dolu_ && !oldu ? "Bu HTML'de düğme bulunamadı." : "";
      return oldu;
    }
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", async () => {
      if (html.value.trim() && css.value.trim() && !goster()) return;
      const r = await py("dugme_kaydet", d?.ad ?? null, isim.value, html.value, css.value);
      if (r.hata) hata.textContent = r.hata; else p.kapat(r.dugme);
    }));
    goster();
    const yeni = await p.bitti;
    clearTimeout(sayac);
    kendiYaz(ornek, "kendi-dene", null);
    if (!yeni) return;
    v = await py("temalar");
    if (!d) degis("kendi", yeni);
    else if (t.kendi?.ad === d.ad) { t.kendi = yeni; onizle(); }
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

  function ciz() {
    const secili = v.temalar.find(x => x.ad === v.secili) || v.temalar.find(x => x.ad === "Mor");
    ad = secili.ad; benim = secili.benim; t = { ...secili.t }; kirli = false;
    for (const [f, adres] of Object.entries(v.font_dosyalari)) fontYukle(f, adres);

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
    adSatiri.append(adGirisi);
    const silDugme = dugme("🗑  Sil", "tehlike", async () => {
      if (await onayla(`'${ad}' teması silinsin mi?`, "Sil", true)) sirala(async () => { gorunumYaz(await py("tema_sil", ad)); await tazele(); });
    });
    if (benim) adSatiri.append(silDugme);
    not = aciklama("");
    kirlet(false);

    const kose = x => x === 0 ? "Köşeli" : x === 100 ? "Yassı" : "%" + x, yuzde = x => "%" + x;
    const ustune = secim(USTUNE, "ustune", k => { degis("ustune", k); ustune.goster(); });
    const basinca = secim(BASINCA, "basinca", k => { degis("basinca", k); basinca.goster(); });
    const cubuk = secim(SURGU, "cubuk", k => { degis("cubuk", k); cubuk.goster(); });
    const surgu = secim(SURGU, "surgu", k => { degis("surgu", k); surgu.goster(); });
    const dene = el("div", "dizi esit"), satir = el("div", "satir"), bos = () => {};
    dene.style.setProperty("--n", 5);
    dene.append(dugme("Ana düğme", "ana", bos), dugme("Düğme", "", bos), dugme("Seçili", "secili", bos), dugme("Kaydet", "onay", bos), dugme("Sil", "tehlike", bos));
    satir.append(el("span", "sira", "1"), el("span", "ad", "Örnek satır"), el("span", "hal kullanilan", "Kullanılıyor"));
    const duzen = el("div", "tema-sayfa");
    duzen.append(kart("Temalar", liste, dugmeler, uyumKutu, we), kart("Seçili tema", adSatiri, not,
      el("div", "baslik-alt", "Renkler"), uyumNot, renkler(),
      el("div", "baslik-alt", "Yazı tipi"), yaziTipi(),
      el("div", "baslik-alt", "Köşeler"),
      ayar("Düğmeler ve satırlar", "dugme_kose", 0, 100, kose), ayar("Kartlar", "kart_kose", 0, 100, kose),
      ayar("Düğme çerçevesi", "outline", 0, 6, x => x + " px"),
      el("div", "baslik-alt", "Düğme animasyonları"),
      aciklama("Üzerine gelince", "etiket"), ustune, ayar("Parlama", "hover", 0, 100, yuzde),
      aciklama("Tıklayınca", "etiket"), basinca, ayar("Koyulaşma", "press", 0, 100, yuzde),
      ayar("Animasyon süresi", "anim_ms", 0, 400, x => x ? x + " ms" : "Kapalı"),
      el("div", "baslik-alt", "Kendi düğmelerim"), kendiBolum(),
      el("div", "baslik-alt", "Kaydırıcılar"),
      aciklama("Dikey: sayfaların kaydırma çubuğu", "etiket"), cubuk,
      aciklama("Yatay: yüzde kaydırıcıları", "etiket"), surgu,
      el("div", "baslik-alt", "Arka plan"), arkaPlan(),
      el("div", "baslik-alt", "Dene: üzerine gel, tıkla"), dene, satir));
    kok.replaceChildren(duzen);
    listeCiz();
  }
  const tazele = async () => { v = await py("temalar"); ciz(); };

  return { ayril, taslak: () => kirli && kok.isConnected, olay(ad) { if (ad === "gorunum" && uyumKutu) py("renk_uyumu").then(u => uyumCiz(uyumKutu, u)); }, ac(sayfa) { kok = sayfa.querySelector("#tm-govde"); tazele(); } };
})();
