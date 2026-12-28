// Tuş ızgarasının formları: tuş ekleme / düzenleme, ızgara ayarları, sayfalar ve şemalar. deste.js'ten sonra yüklenir, onun işlevlerini kullanır.
"use strict";
// ---- tuş formu ----
// eşit sütunlar (en çok 5); satırında tek kalan düğme satırı doldurur
function desteIzgara(...dugmeler) {
  const n = Math.min(5, dugmeler.length), d = el("div", { className: "deste-secim" }, ...dugmeler);
  d.style.setProperty("--n", n);
  if (dugmeler.length > 5 && dugmeler.length % 5 === 1) d.lastChild.style.gridColumn = "1 / -1";
  return d;
}
const desteSira = (l, secili, sec) => desteIzgara(...l.map(([d, ad]) => {
  const b = tus(ad, d === secili, () => sec(d));
  b.setAttribute("aria-pressed", d === secili);
  return b;
}));
// birden çok seçilebilen düğmeler: [[d, ad, alt yazı]]
const desteCoklu = (l, secili, cevir) => desteIzgara(...l.map(([d, ad, alt]) => { const b = tus(ad, secili.includes(d), () => cevir(d), alt); b.setAttribute("aria-pressed", secili.includes(d)); return b; }));
const cevrik = (l, d) => l.includes(d) ? l.filter((x) => x !== d) : [...l, d];
// tuşun / kaydırıcının işleyeceği cihazlar, fanlar ya da uygulamalar; yaz(yeni hedef)
function hedefSecimi(t, yaz) {
  const h = t.hedef || [], b = (yazi) => el("b", { textContent: yazi }), p = (yazi) => el("p", { className: "ipucu", textContent: yazi });
  if (t.d === "ses" && kayMi(t)) {
    const l = ["ana", ...new Set([...(sesDurum?.uygulamalar || []).map((u) => u.k), ...h.filter((k) => k !== "ana")])];
    return [b("Hangi sesleri ayarlasın?"), desteCoklu(l.map((k) => [k, sesAd(k)]), h, (k) => yaz(cevrik(h, k))), p("Birden çok seçebilirsin. Listede şu an ses çıkaran uygulamalar var; görünmüyorsa önce uygulamada bir ses çal.")];
  }
  if (t.d === "fan" && kayMi(t)) {
    return [b("Hangi fanları ayarlasın?"), desteSira([["", "Bütün fanlar"]], h.length ? null : "", () => yaz([])), desteCoklu(fanKontrol().map((f) => [f.ad, f.baslik]), h, (k) => yaz(cevrik(h, k))),
      p("Birden çok seçebilirsin. Izgarada simgesine dokununca fan sıfıra iner, yeniden dokununca eski ayarına döner.")];
  }
  if (t.d === "ekran" && kayMi(t)) {
    const l = (ekranIsik || []).filter((e) => e.v !== null), yok = ekranIsik && ekranIsik.length > l.length;
    return [b("Hangi ekranları ayarlasın?"), desteSira([["", "Bütün ekranlar"]], h.length ? null : "", () => yaz([])),
      desteCoklu([...l.map((e) => [e.k, e.ad]), ...h.filter((k) => !l.some((e) => e.k === k)).map((k) => [k, "Bağlı olmayan ekran"])], h, (k) => yaz(cevrik(h, k))),
      p("Birden çok seçebilirsin." + (yok ? " Parlaklığı buradan ayarlanamayan ekranlar listede yok." : ""))];
  }
  const parca = h.filter((x) => /^[zg]:/.test(x)), bolum = (ad, l) => l?.length ? [b(ad), desteCoklu(l, h, (k) => yaz(cevrik(parca, k)))] : [];
  return [desteSira([["", "Bütün cihazlar"], ["sec", "Seçili cihazlar"]], !h.length ? "" : h[0], (d) => yaz(d ? [d] : [])),
    ...(h[0] === "sec" ? [p("Işıklar sayfasında o an seçili olan cihazlar; hiçbiri seçili değilse hepsi.")] : []),
    ...bolum("Gruplar", isik.gruplar?.map((g) => ["g:" + g.id, g.ad])), ...bolum("Cihazlar", isik.bolgeler?.map((z) => ["z:" + z.id, z.ad])),
    ...(isik.semalar?.length ? [b("Şemalar"), desteSira(isik.semalar.map((x) => ["s:" + x.ad, x.ad]), h[0], (d) => yaz([d])), p("Şema yüklü değilse önce o yüklenir.")] : [])];
}
// tam ekran form: üstte sabit duran Vazgeç, sekmeler ve Kaydet; altta seçili bölüm. gizli(k): o sekme şu an yok
function formSekmeleri(adlar, bolumler, gizli) {
  const sekmeler = adlar.map(([k, yazi]) => { const b = tus(yazi, false, () => sekmeAc(k)); b.classList.add("sekme"); b.dataset.k = k; return b; });
  const sekmeAc = (k) => {
    for (const b of sekmeler) { b.hidden = gizli(b.dataset.k); b.setAttribute("aria-pressed", b.dataset.k === k); }
    for (const x in bolumler) bolumler[x].hidden = x !== k;
    $("deste-form").scrollTop = 0;
  };
  return [sekmeler, sekmeAc];
}
function formAc(dugmeler, hata, bolumler) {
  $("deste-form").replaceChildren(el("div", { className: "deste-bas" }, el("div", {}, ...dugmeler), hata), ...Object.values(bolumler));
  $("deste-form").hidden = false; $("deste-govde").hidden = true;
  $("deste-form").scrollTop = 0;
  uyandir();
}
function formKapat() { $("deste-form").hidden = true; $("deste-form").replaceChildren(); $("deste-govde").hidden = false; uyandir(); desteCiz(); }
const TURLER = [["tus", "Butonlar"], ["kaydirici", "Kaydırıcılar"], ["widget", "Widgetlar"]];
// tuşun sekmelerini belirleyen sorular
const secmeli = (t) => t.is === "widget" ? !!t.d : !kayMi(t) && (!!ISLER[t.is].hedefler || KLAVYELI.includes(t.is));
const hedefli = (t) => t.is === "efekt" || t.is === "parlaklik" || kayMi(t) && !!t.d && t.d !== "hiz";
const hazirSimge = (t) => kayMi(t) && t.d ? kayan(t.d, t.hedef).simge : t.is === "anahtar" && t.d ? ANAHTARLAR[t.d][1] : ISLER[t.is].simge;
// sekmelerin ortak durumu f (tusFormu kurar): {i, yan, eski, t: düzenlenen tuş, ad ve ara: yazı alanları, hata, adElle, uygulamaAd, hedefAd(), sonrakiSekme()}
// her sekme gövdesini döndürür, ötekilerin çağırdığını f'ye koyar: isCiz, secimCiz, sec(d), nereyeCiz, simgeCiz
function isSekmesi(f) {
  const { t, yan, ad, ara, hata } = f, isler = el("div", { className: "deste-sekme" });
  let tur = ["kaydirici", "widget"].includes(t.is) ? t.is : "tus";
  const isDegis = (k) => {
    if (t.simge === hazirSimge(t) || t.simge === IKON) t.simge = ISLER[k].simge;
    if (!f.adElle) ad.value = "";
    t.is = k; t.d = ""; t.hedef = []; ara.value = ""; hata.textContent = "";
  };
  f.isCiz = () => {
    isler.replaceChildren(...(yan ? [] : [desteSira(TURLER, tur, (k) => { tur = k; f.isCiz(); })]), tur === "tus"
      ? desteSira(Object.entries(ISLER).filter(([k]) => k !== "kaydirici" && k !== "widget").map(([k, v]) => [k, v.ad]), t.is, (k) => {
        if (k !== t.is) { isDegis(k); f.isCiz(); f.simgeCiz(); }
        f.sonrakiSekme();
      })
      : desteSira(ISLER[tur].hedefler().map((h) => [h.d, h.ad]), t.is === tur ? t.d : null, (d) => {
        if (t.is !== tur) isDegis(tur);
        f.sec(d); f.isCiz(); f.simgeCiz(); f.sonrakiSekme();
      }));
    f.nereyeCiz(); f.secimCiz();
    if ((t.is === "cikis" || t.is === "giris" || tur !== "tus") && !sesDurum) sesYokla(true).then(() => { if (sesDurum) f.isCiz(); });
    if (tur === "kaydirici" && !ekranIsik) ekranIsikOku().then(() => { if (ekranIsik) f.isCiz(); });
  };
  return el("div", { className: "deste-sekme" }, isler);
}
function secimSekmesi(f) {
  const { i, t, ad, ara, hata } = f;
  const hedefKart = el("div", { className: "deste-sekme" }), boyutKart = el("div", { className: "deste-ikili" }), gorunen = el("div", { className: "deste-sekme" });
  const sonuc = el("div", { className: "deste-sekme" }), ipucu = el("p", { className: "ipucu" });
  let liste = null, klavyeTaze = false;
  const sec = f.sec = (d) => {
    const hazir = t.simge === hazirSimge(t);
    if (d !== t.d && !f.adElle) ad.value = "";
    if (d !== t.d && (kayMi(t) || t.is === "widget")) { t.hedef = d === "ses" ? ["ana"] : []; t.goster = []; }
    t.d = d; hata.textContent = "";
    if (t.is === "widget") {
      const w = WIDGETLAR[d], { s, r } = sayfasi(i, deste);
      t.en = Math.max(w.en, Math.min(s, t.en || w.ilk[0])); t.boy = Math.min(r, t.boy || w.ilk[1]);
      boyutCiz();
    }
    if ((kayMi(t) || t.is === "anahtar") && hazir) { t.simge = hazirSimge(t); f.simgeCiz(); }      // simge elle seçilmediyse ayarladığı değerinki
    hedefCiz();
  };
  const boyutCiz = () => {
    const degerler = t.is === "widget" && t.d ? WIDGETLAR[t.d].degerler?.() : null, g = t.goster || [];
    gorunen.hidden = !degerler && t.d !== "muzik" && t.d !== "hava";
    if (degerler) {
      const l = [...degerler, ...g.filter((d) => !degerler.some((x) => x.d === d)).map((d) => ({ d, ad: d }))];
      gorunen.replaceChildren(el("b", { textContent: "Gösterilecekler" }), desteSira([["", "Hepsi"]], g.length ? null : "", () => { t.goster = []; boyutCiz(); }),
        desteCoklu(l.map((x) => [x.d, x.ad, g.includes(x.d) ? `${g.indexOf(x.d) + 1}. sırada` : "–"]), g, (d) => { t.goster = cevrik(g, d); boyutCiz(); }),
        el("p", { className: "ipucu", textContent: "Dokunduğun sırayla dizilir. Sırayı değiştirmek için çıkarıp yeniden dokun." }));
    } else if (t.d === "hava") {
      const s = el("select", { ariaLabel: "Şehir" }, ...["", ...sehirler()].map((x) => el("option", { value: x, textContent: x || "Şehir seç" })));
      s.value = t.sehir || ""; s.onchange = () => { t.sehir = s.value; };
      gorunen.replaceChildren(el("b", { textContent: "Şehir" }), s, el("p", { className: "ipucu", textContent: `Hava ${HAVA_KAYNAK} sitesinden gelir (CC BY 4.0). Siteye yalnızca ilin yaklaşık konumu gider.` }));
    } else if (t.d === "muzik") {
      const l = desteIzgara(desteAnahtar("Şarkının resmi", t.kapak !== false, () => { t.kapak = t.kapak === false; boyutCiz(); }), ...[["Şarkı sözleri", "soz"], ["Uygulama teması", "tema"], ["Şarkı rengi", "sarki_renk"], ["Video kapağı", "video"], ["Son kapak kalsın", "son_kapak"]].map(([yazi, k]) => desteAnahtar(yazi, !!t[k], () => { t[k] = !t[k]; boyutCiz(); })));
      l.style.setProperty("--n", 3); l.lastChild.style.gridColumn = "";      // altı eşit düğme: 3 x 2
      gorunen.replaceChildren(l,
      el("p", { className: "ipucu", textContent: "Uygulama teması Spotify, YouTube Music ve YouTube'da, şarkı rengi ilk ikisinde görünür; ikisi açıksa üst üste biner. Video kapağı, YouTube videosunda bütün widget'ı kaplar. Son kapak kalsın: şarkı ya da video kapanınca, yenisi çalana dek son görünüm durur." }),
      el("p", { className: "ipucu", textContent: "Sözler lrclib.net sitesinden gelir: şarkının adı, sanatçısı oraya gönderilir. Her şarkının sözü bulunmaz." }));
    }
    boyutKart.hidden = t.is !== "widget" || !t.d;
    if (boyutKart.hidden) return;
    const { s, r } = sayfasi(i, deste);
    boyutKart.replaceChildren(...[["En", "en", WIDGETLAR[t.d].en, s], ["Boy", "boy", 1, r]].map(([yazi, k, ilk, son]) => {
      const d = desteSira(Array.from({ length: son - ilk + 1 }, (_, j) => [ilk + j, ilk + j]), t[k], (x) => { t[k] = x; hata.textContent = ""; boyutCiz(); });
      d.style.setProperty("--n", son - ilk + 1); d.lastChild.style.gridColumn = "";
      for (const b of d.children) b.ariaLabel = `${yazi} ${b.textContent}`;
      return el("div", { className: "deste-satir" }, el("b", { textContent: yazi }), d);
    }));
  };
  const hedefCiz = () => {
    ad.placeholder = f.hedefAd() || "Tuşun adı";
    const y = kucuk(ara.value.trim());
    if (t.is === "ac") {
      const b = y ? adayBul(ara.value, liste, () => false) : { liste: [], ipucu: "" };
      const secilen = t.d ? [[t.d, f.hedefAd()]] : [];
      sonuc.replaceChildren(...(ekranlar.length > 1 ? [desteSira(ekranlar.map((e, j) => [j, e]), t.ekran ?? 0, (e) => { t.ekran = e; hedefCiz(); })] : []), desteSira([...secilen, ...b.liste.filter((u) => u.ac !== t.d).map((u) => [u.ac, u.ad])], t.d, (d) => {
        f.uygulamaAd = b.liste.find((u) => u.ac === d)?.ad || f.uygulamaAd;
        if (t.simge === ISLER.ac.simge) t.simge = IKON;      // simge elle seçilmediyse uygulamanınki
        sec(d); f.simgeCiz();
      }));
      ipucu.textContent = b.ipucu;
      return;
    }
    if (t.is === "tus") {                 // Ctrl, Shift, Alt, Windows açılıp kapanır, yanına bir tuş seçilir
      const [ekler, tuslar] = [klavye?.tuslar.slice(0, 4) || [], klavye?.tuslar.slice(4) || []], secili = t.d ? t.d.split("+") : [];
      const tek = secili.find((k) => !ekler.some((e) => e[0] === k)) || "";
      const yaz = (ek, k) => sec([...ekler.map((e) => e[0]).filter((e) => ek(e)), k].filter(Boolean).join("+"));
      const bulunan = tuslar.filter(([, a]) => kucuk(a).includes(y));
      sonuc.replaceChildren(desteIzgara(...ekler.map(([k, a]) => desteAnahtar(a, secili.includes(k), () => yaz((e) => secili.includes(e) !== (e === k), tek)))),
        el("b", { textContent: "Tuş" }), desteSira(bulunan, tek, (k) => yaz((e) => secili.includes(e), k === tek ? "" : k)));
      ipucu.textContent = klavye && !bulunan.length ? "Bulunamadı." : "";
      return;
    }
    const hepsi = (ISLER[t.is].hedefler?.() || []).map((h) => [h.d, h.ad]), bulunan = hepsi.filter(([, a]) => kucuk(a).includes(y));
    sonuc.replaceChildren(desteSira(bulunan, t.d, sec), ...(t.is === "bilgisayar" ? [el("b", { textContent: "Ne kadar sonra?" }), desteSira(PC_SURE, t.dk || 0, (dk) => { t.dk = dk; hedefCiz(); }),
      el("p", { className: "ipucu", textContent: "Zamanlayıcı kuruluyken tuşta kalan süre yazar; yeniden basınca iptal olur." })] : []));
    ipucu.textContent = bulunan.length ? "" : hepsi.length ? "Bulunamadı." : t.is !== "makro" ? "Bilgisayarda henüz yok." : !klavye ? "" : klavye.makrolar ? "Makroları bilgisayarda Tuşlar sayfasından kaydet." : MAKRO_KAPALI;
  };
  ara.oninput = hedefCiz;
  f.secimCiz = () => {
    const { hedefler } = ISLER[t.is], ac = t.is === "ac", klavyeli = t.is === "tus" || t.is === "makro";
    boyutCiz();
    ara.placeholder = ara.ariaLabel = ac ? "Uygulama adı ya da site (netflix.com)" : "Ara";
    const engel = KLAVYELI.includes(t.is) && !fareAcik;
    hedefKart.hidden = kayMi(t) || t.is === "widget";
    if (hedefKart.hidden) ad.placeholder = f.hedefAd() || "Tuşun adı"; else hedefKart.replaceChildren(...(engel ? [el("p", { className: "ipucu", textContent: IZIN_YOK })] : [...(ac || t.is === "tus" || (hedefler?.() || []).length > 12 ? [ara] : []), sonuc, ipucu]));
    if (ac && !engel && !liste) eylem("uygulamalar").then((l) => { liste = l || []; if (t.is === "ac") hedefCiz(); });
    if (klavyeli && !engel && !klavyeTaze) klavyeOku().then(() => {
      if (t.is !== "tus" && t.is !== "makro") return;
      klavyeTaze = !!klavye;
      if (klavye) f.isCiz(); else ipucu.textContent = "Tuşlar bilgisayardan okunamadı. Başka bir iş seçip yeniden dene.";
    });
    if (!hedefKart.hidden) hedefCiz();
  };
  return el("div", { className: "deste-sekme" }, hedefKart, boyutKart, gorunen);
}
function hedefSekmesi(f) {
  const { t, ad, hata } = f, nerede = el("div", { className: "deste-sekme" });
  f.nereyeCiz = () => nerede.replaceChildren(...(hedefli(t) ? hedefSecimi(t, (h) => {
    const hazir = t.simge === hazirSimge(t);
    t.hedef = h; hata.textContent = "";
    if (kayMi(t) && hazir) { t.simge = hazirSimge(t); f.simgeCiz(); }
    f.nereyeCiz(); ad.placeholder = f.hedefAd() || "Tuşun adı";
  }) : []));
  return nerede;
}
function gorunumSekmesi(f) {
  const { t, ad } = f, simgeler = el("div"), renk = el("div");
  f.simgeCiz = () => {
    const ikonlu = t.is === "ac" && t.d;
    simgeler.hidden = t.is === "widget";
    if (ikonMu(t)) t.simge = IKON;
    simgeler.replaceChildren(desteSira([["", "Yok"], ...(ikonlu ? [[IKON, ikonResmi(t.d)]] : []), ...[...new Set([t.simge, ...SIMGELER])].filter((x) => x && x !== IKON && !(ikonlu && siteMi(t.d) && x === ISLER.ac.simge)).map((x) => [x, x])], t.simge, (x) => { t.simge = x; f.simgeCiz(); }));
    simgeler.firstChild.classList.add("simgeler");
    if (ikonlu) simgeler.firstChild.children[1].ariaLabel = siteMi(t.d) ? "Sitenin simgesi" : "Uygulamanın simgesi";
  };
  const renkCiz = () => {
    const d = desteSira([["", "Temanın rengi"], ["sec", "Renk seç"]], t.renk ? "sec" : "", async (x) => {
      const yeni = x ? await renkSec(t.renk || "#8b5cf6") : "";
      if (yeni !== null) { t.renk = yeni; renkCiz(); }
    });
    if (t.renk) { const kare = el("i", { className: "kip-renk" }); kare.style.background = t.renk; d.lastChild.prepend(kare); }
    renk.replaceChildren(d);
  };
  renkCiz();
  return el("div", { className: "deste-sekme" }, el("div", { className: "deste-ikili" }, ad, renk), simgeler);
}
// yan: sağdaki sabit şeridin i. yeri (yalnızca kaydırıcı)
function tusFormu(i, yan = false) {
  const eski = (yan ? deste.yan : deste.tuslar)[i], t = eski ? { ...eski } : yan ? { ...yeniKay("parlaklik"), d: "", ad: "", simge: ISLER.kaydirici.simge } : { is: "efekt", d: "", ad: "", simge: ISLER.efekt.simge, renk: "", ekran: 0 };
  const f = { i, yan, eski, t, adElle: false, uygulamaAd: "" };      // adElle: hedef değişince eski ad kalmasın; bu formda elle yazılan kalır
  const hedefAd = f.hedefAd = () => kayMi(t) ? t.d && kayan(t.d, t.hedef).ad : t.is === "bilgisayar" && t.d ? PC[t.d][1] + (t.dk ? ` (${t.dk} dk)` : "") : t.is === "ac" ? (t.d === eski?.d ? eski.ad : f.uygulamaAd) : t.is === "tus" ? kisayolAd(t.d) : (ISLER[t.is].hedefler?.() || []).find((h) => h.d === t.d)?.ad || (ISLER[t.is].hedefler ? "" : ISLER[t.is].ad);
  const ad = f.ad = el("input", { type: "text", maxLength: 40, value: eski && eski.ad !== hedefAd() ? eski.ad : "", ariaLabel: "Tuşun adı", autocomplete: "off" });
  const ara = f.ara = el("input", { type: "search", enterKeyHint: "search", autocomplete: "off", spellcheck: false });
  const hata = f.hata = el("p", { className: "hata", role: "alert" });
  ad.oninput = () => { f.adElle = true; };
  for (const g of [ara, ad]) g.onkeydown = (o) => { if (o.key === "Enter") g.blur(); };      // klavye kapansın
  // sekmeler: iş seçilince Seçim'e geçilir; ad, simge ve renk hazır gelir, isteyen Görünüm'den değiştirir
  const bolumler = { is: isSekmesi(f), secim: secimSekmesi(f), nerede: hedefSekmesi(f), gorunum: gorunumSekmesi(f) };
  const [sekmeler, sekmeAc] = formSekmeleri([["is", "İş"], ["secim", "Seçim"], ["nerede", "Hedef"], ["gorunum", "Görünüm"]], bolumler, (k) => k === "secim" && !secmeli(t) || k === "nerede" && !hedefli(t));
  f.sonrakiSekme = () => sekmeAc(secmeli(t) ? "secim" : hedefli(t) ? "nerede" : "is");
  f.isCiz(); f.simgeCiz();
  if (eski) f.sonrakiSekme(); else sekmeAc("is");

  const yaz = async (yeni) => {
    const nerede = yan ? "yan" : "tuslar";
    let l = [...deste[nerede]];
    l[i] = yan || alan(yeni) === 1 ? yeni : null;
    if (!l[i] && yeni) {                  // önce i'yi içine alan boş bir yer; yoksa yolundaki tuşlar kenara geçer
      const b = deste, [en, boy] = olcu(yeni), { s } = sayfasi(i, b);
      const adaylar = Array.from({ length: en * boy }, (_, k) => i - Math.floor(k / en) * s - k % en).filter((x) => yerler(x, [en, boy], b)?.includes(i));
      l = desteKoy(l, yeni, b, adaylar) || desteYerlestir(l, i, yeni, b);
      if (!l) { hata.textContent = `${en} × ${boy} yer gerekiyor: bu sayfada yeterince boş yer yok.`; return; }
    }
    const j = l.indexOf(yeni);
    if (!await desteKaydet({ ...deste, [nerede]: doldur(l) })) return;
    if (yeni && !deste[nerede][j]) { hata.textContent = "Bu tuş kaydedilemedi: seçimi değiştirip yeniden dene."; return; }
    formKapat();
  };
  const kaydet = () => {
    if (!t.d && t.d !== 0 && (ISLER[t.is].hedefler || KLAVYELI.includes(t.is))) { hata.textContent = "Önce tuşun ne yapacağını seç."; return sekmeAc(secmeli(t) ? "secim" : "is"); }
    if (sesliKay(t) && !t.hedef.length) { hata.textContent = "En az bir ses seç."; return sekmeAc("nerede"); }
    yaz({ ...t, ad: ad.value.trim() || hedefAd() });
  };
  formAc([tus("Vazgeç", false, formKapat), ...sekmeler, ...(eski ? [tus("Sil", false, () => yaz(null))] : []), tus("Kaydet", true, kaydet)], hata, bolumler);
}

// ---- ayarlar ----
const desteAnahtar = (ad, acik, tikla) => { const b = tus(ad, acik, tikla, acik ? "Açık" : "Kapalı"); b.setAttribute("aria-pressed", acik); return b; };
$("deste-ayar").onclick = () => {
  const no = desteSayfa(), eskiBoy = sayfalar(deste)[no], y = { ...SAAT, ...deste, boy: `${eskiBoy.s}x${eskiBoy.r}`, yan: !!deste.yan, gecis_dikey: !!deste.gecis_dikey, programlar: [...(deste.programlar || [])] };
  const baslik = (ad) => el("b", { textContent: ad }), ipucu = (yazi) => el("p", { className: "ipucu", textContent: yazi }), hata = el("p", { className: "hata", role: "alert" });
  const yaz = (k, d) => { y[k] = d; hata.textContent = ""; cizAyar(); };
  let acikOlan = null;                    // bilgisayarda açık programlar; null: henüz okunmadı
  const programlar = () => {
    const bagli = y.programlar[no] || [], l = [...new Set([...bagli, ...(acikOlan || [])])].sort();
    if (!l.length) return ipucu(!fareAcik ? IZIN_YOK : acikOlan ? "Bilgisayarda açık program yok. Önce programı aç." : "Okunuyor…");
    return desteIzgara(...l.map((ad) => desteAnahtar(ad.replace(/\.exe$/, ""), bagli.includes(ad), () => {
      const secili = bagli.includes(ad);
      yaz("programlar", Array.from({ length: Math.max(no + 1, y.programlar.length) }, (_, j) => {      // bir program tek sayfayı açar
        const kalan = (y.programlar[j] || []).filter((x) => x !== ad);
        return j === no && !secili ? [...kalan, ad] : kalan;
      }));
    })));
  };
  const satir = (ad, k, l) => el("div", { className: "deste-sekme" }, baslik(ad), desteSira(l, y[k], (d) => yaz(k, d)));
  const anahtar = (ad, k, acik = !!y[k]) => desteAnahtar(ad, acik, () => yaz(k, !acik));
  const bolumler = Object.fromEntries(["sayfa", "kullanim", "ekran", "saat"].map((k) => [k, el("div", { className: "deste-sekme" })]));
  const [sekmeler, sekmeAc] = formSekmeleri([["sayfa", "Bu sayfa"], ["kullanim", "Kullanım"], ["ekran", "Ekran"], ["saat", "Saat"]], bolumler,
    (k) => k === "ekran" && !EKRANLI || k === "saat" && !(EKRANLI && y.karart && y.karanlik_saat));
  const cizAyar = () => {
    const kaydi = $("deste-form").scrollTop;      // seçim yapınca liste başa atlamasın
    bolumler.sayfa.replaceChildren(
      baslik(`Tuş boyu (${no + 1}. sayfa)`), desteSira(["3x3", "4x2", "5x3", "6x3", "6x4"].map((b) => [b, b.replace("x", " × ")]), y.boy, (b) => yaz("boy", b)),
      baslik("Öndeyken bu sayfayı açan programlar"), programlar(),
      ipucu("Her sayfanın boyu ve programları ayrıdır: başka sayfa için önce o sayfaya geç."));
    bolumler.kullanim.replaceChildren(
      el("div", { className: "deste-ikili" }, satir("Sayfa geçişi", "gecis_dikey", [[false, "Yatay"], [true, "Dikey"]]), satir("Kaydırıcılar", "yan", [[false, "Izgarada"], [true, "Sağda sabit"]])),
      desteIzgara(anahtar("Sonsuz geçiş", "dongu", y.dongu !== false), anahtar("Kapatmadan önce sor", "onay", y.onay !== false)),
      desteIzgara(anahtar("Titreşim", "titre"), anahtar("Yatayda tuşlar açılsın", "yatay")),
      ipucu("Uyut ve kapat tuşları önce sorarken süreyi de seçtirir; zamanlayıcı kuruluyken aynı tuş iptal eder." + (y.yan ? "" : " Kaydırıcı eklemek için ızgarada boş bir yere dokun.")),
      ...(EKRANLI ? [] : [ipucu(KABUK && !KABUK.ios ? "Ekranın açık kalması için telefon uygulamasını güncelle." : "Ekranın açık kalması yalnızca Android uygulamasında çalışır.")]));
    bolumler.ekran.replaceChildren(
      baslik("Dokunulmayınca ekran kararsın"), desteSira([[0, "Hiç"], [1, "1 dk"], [5, "5 dk"], [15, "15 dk"]], y.karart, (d) => yaz("karart", d)),
      desteIzgara(...(y.karart ? [anahtar("Kararınca saat görünsün", "karanlik_saat")] : []), anahtar("Ekran açık kalsın", "acik")));
    bolumler.saat.replaceChildren(el("div", { className: "deste-ikili" },
      satir("Hareketi", "saat_kay", [["sabit", "Sabit"], ["yatay", "Sağa sola"], ["dikey", "Yukarı aşağı"]]),
      ...(y.saat_kay === "yatay" ? [] : [satir("Yatay yeri", "saat_x", [[0, "Sol"], [50, "Orta"], [100, "Sağ"]])]),
      ...(y.saat_kay === "dikey" ? [] : [satir("Dikey yeri", "saat_y", [[0, "Üst"], [50, "Orta"], [100, "Alt"]])]),
      satir("Boyu", "saat_boy", [[14, "Küçük"], [22, "Orta"], [36, "Büyük"]]),
      satir("Işığı", "saat_isik", [[30, "Sönük"], [54, "Orta"], [85, "Parlak"]]),
      ipucu(y.saat_kay === "sabit" ? "AMOLED ekranda saatlerce aynı yerde duran saat iz bırakabilir; sönük ışık bunu azaltır." : "Saat bir kenardan öteki kenara yavaşça gider, sonra döner.")));
    sekmeAc(sekmeler.find((b) => b.getAttribute("aria-pressed") === "true")?.dataset.k || "sayfa");
    $("deste-form").scrollTop = kaydi;
  };
  cizAyar();
  if (fareAcik) eylem("tel_programlar").then((l) => { acikOlan = l || []; cizAyar(); });
  const kaydet = async () => {
    const boylar = Array.from({ length: Math.max(no + 1, deste.boylar?.length || 0) }, (_, j) => j === no ? y.boy : deste.boylar?.[j] || deste.boy);
    const yeni = { ...y, boy: deste.boy, boylar };
    let l = desteDiz(deste.tuslar, deste, yeni, no), yan = deste.yan || null;
    if (l && y.yan && !yan) {               // ızgaradaki ilk iki kaydırıcı şeride geçer
      yan = l.filter(kayMi).slice(0, 2);
      l = l.map((t) => yan.includes(t) ? null : t);
      if (!yan.length) yan = [yeniKay("parlaklik"), yeniKay("ses")];
    } else if (!y.yan && yan) {
      for (const t of yan) if (t && l) l = desteKoy(l, t, yeni);
      yan = null;
    }
    if (!l) { hata.textContent = "Bütün tuşlar bu düzene sığmıyor."; return; }
    if (await desteKaydet({ ...yeni, tuslar: l, yan })) formKapat();
  };
  formAc([tus("Vazgeç", false, formKapat), ...sekmeler, tus("Kaydet", true, kaydet)], hata, bolumler);
};
// ---- sayfalar: temizleme ve şemalar (adla saklanan düzen; bilgisayarda durur) ----
$("deste-sayfa-is").onclick = async () => {
  let semalar = await eylem("deste_semalar"), tum = false, sil = false;
  if (!semalar) return;
  const no = desteSayfa(), p = sayfalar(deste)[no], buSayfa = { ...deste, boy: `${p.s}x${p.r}`, boylar: [], yan: null, tuslar: deste.tuslar.slice(p.bas, p.bas + p.n) };
  const dolu = () => (tum ? deste : buSayfa).tuslar.some(Boolean), neresi = () => tum ? "Bütün sayfalar" : `${no + 1}. sayfa`;
  const ad = el("input", { type: "text", maxLength: 40, ariaLabel: "Yeni şemanın adı", autocomplete: "off" }), govde = el("div", { className: "deste-ayarlar" });
  ad.onkeydown = (o) => { if (o.key === "Enter" && !o.repeat) { o.preventDefault(); $("pencere-evet").click(); } };
  let is = null;                          // seçilen iş, pencere kapanınca yapılır
  const sec = (f) => { is = f; pencereGitsin($("pencere"), ""); };
  const bizim = () => semalar.filter((x) => x.tum === tum);
  const temizle = async () => {
    if (!await pencere(tum ? "Bütün sayfalardaki tuşlar silinsin mi?" + (deste.yan ? " Sağdaki sabit kaydırıcılar kalır." : "") : `${no + 1}. sayfadaki tuşlar silinsin mi?`, "Temizle")) return;
    desteKaydet(tum ? { ...deste, tuslar: [] } : desteSayfaKoy(deste, no, { ...buSayfa, tuslar: [] }));
  };
  const yukle = async (x) => {
    if (dolu() && !await pencere(`${neresi()} silinip yerine "${x.ad}" gelsin mi?`, "Yükle")) return;
    const yeni = tum ? { ...deste, boy: x.boy, boylar: x.boylar, yan: x.yan, tuslar: x.tuslar } : desteSayfaKoy(deste, no, x);
    if (yeni) desteKaydet(yeni); else uyar(new Error("Sığmıyor: sonraki sayfalarda yer kalmıyor"));
  };
  const cizGovde = () => {
    const l = bizim();
    let n = l.length + 1;
    while (l.some((x) => x.ad === `Şema ${n}`)) n++;
    ad.placeholder = `Şema ${n}`;
    const temiz = tus("Tuşları temizle", false, () => sec(temizle));
    temiz.disabled = !dolu();
    govde.replaceChildren(
      desteSira([[false, `Bu sayfa (${no + 1}.)`], [true, "Tüm sayfalar"]], tum, (x) => { tum = x; sil = false; cizGovde(); }), temiz,
      el("b", { textContent: tum ? "Tüm sayfalar şemaları" : "Sayfa şemaları" }),
      ...(l.length ? [desteIzgara(...l.map((x) => tus((sil ? "✕  " : "") + x.ad, false, async () => {
        if (!sil) return sec(() => yukle(x));
        semalar = await eylem("deste_sema_sil", x.ad, x.tum) || semalar;
        sil = bizim().length > 0; cizGovde();
      }))), desteAnahtar("Şema sil", sil, () => { sil = !sil; cizGovde(); })] : [el("p", { className: "ipucu", textContent: "Henüz yok. Aşağıdan şu anki tuşları kaydedersen burada görünür, dokununca yüklenir." })]),
      el("b", { textContent: `Şu anki tuşları kaydet (${neresi().toLocaleLowerCase("tr")})` }), ad);
  };
  cizGovde();
  if (!await pencere("Sayfalar ve şemalar", "Şemayı kaydet", govde)) return is?.();
  const yeniAd = ad.value.trim() || ad.placeholder;
  if (bizim().some((x) => x.ad === yeniAd) && !await pencere(`"${yeniAd}" şemasının üstüne yazılsın mı?`, "Üstüne yaz")) return;
  if (await eylem("deste_sema_kaydet", yeniAd, tum, tum ? deste : buSayfa)) $("deste-sayfa-is").onclick();      // listede görünsün
};
$("deste-yatay").onclick = () => { if (deste) desteKaydet({ ...deste, yatay: !deste.yatay }); };
