// Tema sayfası: solda temalar, sağda seçili temanın bütün görünümü (renkler, yazı tipi, köşeler, animasyonlar, arka plan).
// Her değişiklik hemen uygulanır ve kaydedilir; hazır tema değişmez, kendi kopyası oluşur.
// Python: Kopru.temalar, tema_onizle / _kaydet / _uygula / _sil / _ice ..., font_ekle, duvar_kagitlari
"use strict";

sayfalar.tema = (() => {
  const USTUNE = { yuksel: "Yüksel", buyu: "Büyü", isilda: "Işılda", supur: "Süpür", dol: "Dol", cerceve: "Çerçeve", nabiz: "Nabız", salla: "Salla", egil: "Eğil", yok: "Yok" };
  const BASINCA = { kucul: "Küçül", bas: "Bas", sisir: "Şişir", cevir: "Çevir", halka: "Halka", dalga: "Dalga", yaylan: "Yaylan", titre: "Titre", flas: "Flaş", yok: "Yok" };
  const ARKA = { duz: "Düz", aurora: "Aurora", spektrum: "Spektrum", we: "Wallpaper Engine…" };
  let kok = null, v = null;                   // v: Python'daki liste (temalar, secili, fontlar)
  let ad = "", benim = false, t = null;       // düzenlenen tema; t: bütün ayarları (tema.theme_full)
  let liste, adGirisi, adSatiri, silDugme, not;

  const aciklama = (yazi, sinif) => el("p", "aciklama " + (sinif || ""), yazi);
  function kart(baslik, ...icerik) {
    const k = el("section", "kart");
    k.append(el("h2", null, baslik), ...icerik);
    return k;
  }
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

  // ---- kaydetme: sırayla (hızlı iki değişiklik hazır temadan iki kopya çıkarmasın) ----
  let sira = Promise.resolve();
  const sirala = is => (sira = sira.then(is).catch(h => console.error(h)));
  async function yaz(yeniAd, tema, eski) {
    const r = await py("tema_kaydet", eski, yeniAd, tema);
    if (hataVarsa(r)) return false;
    gorunumYaz(r);
    v = await py("temalar");
    return true;
  }
  function kaydet(yeniAd) {
    return sirala(async () => {
      const hedef = yeniAd || (benim ? ad : bosAd(ad + " (benim)"));
      if (await yaz(hedef, t, benim ? ad : null)) {
        if (!benim) not.textContent = "Hazır tema değişmez: değişikliğin bu kopyaya yazıldı.";
        ad = hedef; benim = true;
        adSatiri.append(silDugme);
      }
      adGirisi.value = ad; adGirisi.disabled = !benim;
      listeCiz();
    });
  }
  const degis = (k, deger) => { t[k] = deger; return kaydet(); };

  // sürüklerken: kaydetmeden göster; cevap gelmeden yeni istek gönderilmez, son değer kaçmaz
  let soruluyor = false, bekleyen = false;
  async function onizle() {
    if (soruluyor) { bekleyen = true; return; }
    soruluyor = true;
    do { bekleyen = false; temaYaz(await py("tema_onizle", t)); } while (bekleyen);
    soruluyor = false;
  }
  const ayar = (etiket, k, enAz, enCok, goster) =>
    kaydirici(etiket, enAz, enCok, t[k], goster, x => { t[k] = x; onizle(); }, x => degis(k, x));

  // seçenek düğmeleri yeniden çizilmez (tıklama animasyonu yarıda kesilmesin), yalnızca seçili olan değişir
  function secim(secenek, k, tikla) {
    const anahtarlar = Object.keys(secenek);
    const d = secenekler(anahtarlar.map(x => ({ k: x, ad: secenek[x] })), t[k], x => tikla(x));
    if (anahtarlar.length > 6) d.style.setProperty("--n", 5);
    d.goster = () => [...d.children].forEach((b, i) => b.classList.toggle("secili", anahtarlar[i] === t[k]));
    return d;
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
      b.addEventListener("click", () => sirala(async () => { gorunumYaz(await py("tema_uygula", x.ad)); await tazele(); }));
      return b;
    }));
  }
  const yeniTema = (isim, kaynak) => sirala(async () => { if (await yaz(bosAd(isim), kaynak, null)) ciz(); });

  async function disaAktar() {
    const kod = await py("tema_kod", ad), p = pencereAc(`“${ad}” temasını dışa aktar`, true), y = el("textarea");
    y.value = kod; y.readOnly = true;
    p.govde.append(aciklama("Paylaşım kodu. Arkadaşın Tema > İçe aktar ile ekleyebilir. Duvar kağıdı ve eklediğin yazı tipi dosyası koda girmez: onda yoksa düz arka plan ve Segoe UI kullanılır."), y);
    p.alt.append(dugme("Dosyaya kaydet…", "sol", async () => { const r = await py("tema_dosyaya", ad); if (!hataVarsa(r) && r) bilgi("Kaydedildi: " + r.yol); }),
      dugme("Kodu kopyala", "onay", () => { y.select(); document.execCommand("copy"); }), dugme("Kapat", "", () => p.kapat(null)));
  }
  async function iceAktar() {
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
      k.addEventListener("click", () => { t.arkaplan = "we"; t.duvar = d.id; kaydet(); p.kapat(true); });
      kutular.append(k);
    }
    p.govde.append(kagitlar.length ? kutular : aciklama("Wallpaper Engine bulunamadı ya da kütüphanende kullanılabilir duvar kağıdı yok."),
      aciklama("Video türündekiler hareketli oynar. Scene türündekileri yalnızca Wallpaper Engine çizebildiği için durağan önizleme resmi kullanılır; web türündekiler listelenmez."));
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
  function arkaPlan() {
    const d = el("div"), s = secim(ARKA, "arkaplan", k => { if (k === "we") return duvarSec(goster); degis("arkaplan", k); goster(); });
    const gorunurluk = ayar("Duvar kağıdı görünürlüğü", "gorunurluk", 10, 100, x => "%" + x);
    const goster = () => { s.goster(); gorunurluk.hidden = t.arkaplan !== "we"; };
    goster();
    d.append(s, gorunurluk, ayar("Kartların arkasını bulandır", "bulaniklik", 0, 30, x => x + " px"));
    return d;
  }

  function ciz() {
    const secili = v.temalar.find(x => x.ad === v.secili) || v.temalar.find(x => x.ad === "Mor");
    ad = secili.ad; benim = secili.benim; t = { ...secili.t };
    for (const [f, adres] of Object.entries(v.font_dosyalari)) fontYukle(f, adres);

    liste = el("div", "tema-liste");
    const dugmeler = el("div", "tema-dugmeler");
    dugmeler.append(dugme("＋  Yeni tema", "", () => yeniTema("Temam", v.temalar.find(x => x.ad === "Mor").t)),
      dugme("✎  Yeni tema olarak düzenle", "", () => yeniTema(ad + " kopya", t)),
      dugme("⇩  İçe aktar", "", iceAktar), dugme("⇪  Dışa aktar", "", disaAktar));

    adGirisi = el("input");
    adGirisi.type = "text"; adGirisi.maxLength = 40; adGirisi.value = ad; adGirisi.disabled = !benim;
    adGirisi.setAttribute("aria-label", "Temanın adı");
    adGirisi.addEventListener("change", () => kaydet(adGirisi.value.trim() || ad));
    adSatiri = el("div", "dizi tema-ad");
    adSatiri.append(adGirisi);
    silDugme = dugme("🗑  Sil", "tehlike", async () => {
      if (await onayla(`'${ad}' teması silinsin mi?`, "Sil", true)) sirala(async () => { gorunumYaz(await py("tema_sil", ad)); await tazele(); });
    });
    if (benim) adSatiri.append(silDugme);
    not = aciklama(benim ? "Değişiklikler hemen uygulanır ve kendiliğinden kaydedilir." : "Bu hazır bir tema. Bir ayarını değiştirirsen kendi kopyan oluşur.");

    const kose = x => x === 0 ? "Köşeli" : x === 100 ? "Yassı" : "%" + x, yuzde = x => "%" + x;
    const ustune = secim(USTUNE, "ustune", k => { degis("ustune", k); ustune.goster(); });
    const basinca = secim(BASINCA, "basinca", k => { degis("basinca", k); basinca.goster(); });
    const dene = el("div", "dizi"), satir = el("div", "satir"), bos = () => {};
    dene.append(dugme("Ana düğme", "ana", bos), dugme("Düğme", "", bos), dugme("Seçili", "secili", bos), dugme("Kaydet", "onay", bos), dugme("Sil", "tehlike", bos));
    satir.append(el("span", "sira", "1"), el("span", "ad", "Örnek satır"), el("span", "hal kullanilan", "Kullanılıyor"));
    const duzen = el("div", "tema-sayfa");
    duzen.append(kart("Temalar", liste, dugmeler), kart("Seçili tema", adSatiri, not,
      el("div", "baslik-alt", "Renkler"), renkler(),
      el("div", "baslik-alt", "Yazı tipi"), yaziTipi(),
      el("div", "baslik-alt", "Köşeler"),
      ayar("Düğmeler ve satırlar", "dugme_kose", 0, 100, kose), ayar("Kartlar ve başlıklar", "kart_kose", 0, 100, kose),
      ayar("Düğme çerçevesi", "outline", 0, 6, x => x + " px"),
      el("div", "baslik-alt", "Düğme animasyonları"),
      aciklama("Üzerine gelince", "etiket"), ustune, ayar("Parlama", "hover", 0, 100, yuzde),
      aciklama("Tıklayınca", "etiket"), basinca, ayar("Koyulaşma", "press", 0, 100, yuzde),
      ayar("Animasyon süresi", "anim_ms", 0, 400, x => x ? x + " ms" : "Kapalı"),
      el("div", "baslik-alt", "Arka plan"), arkaPlan(),
      el("div", "baslik-alt", "Dene: üzerine gel, tıkla"), dene, satir));
    kok.replaceChildren(duzen);
    listeCiz();
  }
  const tazele = async () => { v = await py("temalar"); ciz(); };

  return { ac(sayfa) { kok = sayfa.querySelector("#tm-govde"); tazele(); } };
})();
