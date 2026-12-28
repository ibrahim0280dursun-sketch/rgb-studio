// Modlar sayfası: her mod ışıkları, ekranların duvar kağıdını ve açılacakları birlikte ayarlar. Telefondaki Modlar sayfasıyla aynı liste.
// Python: Kopru.kipler, kip_ac, kip_kaydet, kip_sil, kip_uygulamalar, kip_programlar, ekran_parlaklik (studio/kipler.py). Kodda "kip": "mod" ışık efektidir.
"use strict";

sayfalar.modlar = (() => {
  let kok = null, v = null;            // v: {liste, acik, ekranlar, semalar, guc, oto: açık otomatik özellikler}

  function yaz(yeni) {
    if (hataVarsa(yeni)) return false;
    v = yeni; gucYaz(v.guc); ciz();
    return true;
  }

  async function duzenle(eski) {
    const k = eski ? structuredClone(eski) : { ad: "", isik: "ayni", duvar: [], ac: [] };
    const p = pencereAc(eski ? "Modu düzenle" : "Yeni mod", true), ad = el("input"), hata = el("p", "kotu"), govde = el("div", "kip-form");
    p.d.classList.add("kip-pencere");
    ad.type = "text"; ad.maxLength = 40; ad.value = k.ad; ad.placeholder = "ör. Film gecesi"; ad.setAttribute("aria-label", "Modun adı");
    let uygulamalar = null;
    const satir = (yazi, ...parca) => { const s = el("div", "kip-satir"); s.append(el("span", "ad", yazi), ...parca); return s; };

    const isik = el("div", "kip-form"), isikCiz = () => {
      const tur = k.isik.startsWith("sema:") ? "sema" : k.isik;
      isik.replaceChildren(secenekler([{ k: "ayni", ad: "Olduğu gibi" }, { k: "kisik", ad: "Kısık" }, { k: "kapali", ad: "Kapalı" }, { k: "sema", ad: "Şema" }], tur, t => {
        if (t === "sema" && !v.semalar.length) return bilgi("Kayıtlı şeman yok. Işıklar > Gruplar sekmesinde şu anki düzeni şema olarak kaydedebilirsin.");
        k.isik = t === "sema" ? "sema:" + v.semalar[0] : t; isikCiz();
      }));
      if (tur === "sema") isik.append(secenekler([...new Set([...v.semalar, k.isik.slice(5)])], k.isik.slice(5), s => { k.isik = "sema:" + s; isikCiz(); }));
    };

    const duvar = el("div", "kip-form"), duvarCiz = () => duvar.replaceChildren(...v.ekranlar.map((e, i) => {
      const r = k.duvar[i] || null, sec = x => { while (k.duvar.length < i) k.duvar.push(null); k.duvar[i] = x; duvarCiz(); };
      const d = secenekler([{ k: "ayni", ad: "Olduğu gibi" }, { k: "siyah", ad: "Siyah" }, { k: "renk", ad: "Renk seç" }], !r ? "ayni" : r === "#000000" ? "siyah" : "renk", async t => {
        if (t !== "renk") return sec(t === "siyah" ? "#000000" : null);
        const yeni = await renkSec(r || "#1a1030");
        if (yeni) sec(yeni);
      });
      if (r && r !== "#000000") d.lastChild.prepend(Object.assign(el("i", "kip-renk"), { style: `background:${r}` }));
      return satir(e, d);
    }));

    const parlakAcik = !durumu.kapali.includes("parlaklik"), parlak = k.parlak = k.parlak || {}, parlaklik = el("div", "kip-form");
    let isikli = null;
    const parlakCiz = () => parlaklik.replaceChildren(...(!isikli ? [el("p", "aciklama", "Ekranlar okunuyor…")] : kipIsikli(isikli, parlak).map(e => {
      if (e.v === null) return satir(e.ad, el("p", "aciklama", EKRAN_ISIK_YOK));
      const secim = el("div", "kip-form"), acik = e.k in parlak;
      secim.append(secenekler([{ k: false, ad: "Olduğu gibi" }, { k: true, ad: "Ayarla" }], acik, a => { if (a) parlak[e.k] = e.v; else delete parlak[e.k]; parlakCiz(); }));
      if (acik) {
        const kay = kaydirici("", 0, 100, parlak[e.k], x => "%" + x, x => { parlak[e.k] = x; });
        kay.giris.setAttribute("aria-label", e.ad + " parlaklığı");
        secim.append(kay);
      }
      return satir(e.ad, secim);
    })));
    if (parlakAcik) py("ekran_parlaklik").catch(() => []).then(l => { isikli = l || []; parlakCiz(); });

    const eq = el("div", "kip-form"), eqCiz = () => eq.replaceChildren(v.eqler.length
      ? secenekler([{ k: "", ad: "Olduğu gibi" }, ...[...new Set([...v.eqler, ...(k.eq ? [k.eq] : [])])].map(a => ({ k: a, ad: a }))], k.eq || "", a => { k.eq = a; eqCiz(); })
      : aciklama("Ekolayzır kurulu değil. Ses sayfasından açabilirsin."));

    const acilacak = el("div", "kip-form"), acCiz = () => {
      const secim = [...v.ekranlar.map((e, i) => ({ k: i, ad: e })), { k: "cikar", ad: "Çıkar" }];
      acilacak.replaceChildren(...k.ac.map((x, i) => satir(x.ad, secenekler(secim, x.ekran, e => { if (e === "cikar") k.ac.splice(i, 1); else x.ekran = e; acCiz(); adayCiz(); }))));
    };
    const ara = el("input"), adaylar = el("div", "dizi iki kip-adaylar"), ipucu = el("p", "aciklama");
    ara.type = "text"; ara.placeholder = "Eklemek için uygulama adı ya da site yaz (netflix.com)"; ara.setAttribute("aria-label", "Uygulama adı ya da site adresi");
    const adayCiz = () => {
      if (!ara.value.trim()) { adaylar.replaceChildren(); ipucu.textContent = ""; return; }
      const b = adayBul(ara.value, uygulamalar, ac => k.ac.some(x => x.ac === ac));
      adaylar.replaceChildren(...b.liste.map(u => dugme(u.alt ? `${u.ad}  (${u.alt})` : u.ad, "", () => {
        k.ac.push({ ad: u.ad, ac: u.ac, ekran: v.ekranlar.length > 1 ? 1 : 0 }); ara.value = ""; acCiz(); adayCiz();
      })));
      ipucu.textContent = b.ipucu;
    };
    ara.addEventListener("input", adayCiz);
    ara.addEventListener("keydown", e => { if (e.key === "Enter" && ara.value.trim()) e.stopPropagation(); });      // seçilmemiş arama varken Enter kaydetmesin
    py("kip_uygulamalar").then(l => { uygulamalar = l; adayCiz(); }).catch(() => { uygulamalar = []; adayCiz(); });

    const oto = k.oto = k.oto || { exe: [], bas: "", bit: "" }, otomatik = el("div", "kip-form"), acikOlan = el("div", "dizi iki kip-adaylar");
    const saat = (ad, yazi) => {
      const g = el("input"); g.type = "time"; g.value = oto[ad]; g.setAttribute("aria-label", yazi);
      g.addEventListener("input", () => { oto[ad] = g.value; });
      return g;
    };
    const otoEkle = exe => { if (!oto.exe.includes(exe)) oto.exe.push(exe); acikOlan.replaceChildren(); otoCiz(); };
    const otoCiz = () => {
      const programlar = el("div", "dizi iki"), saatler = el("div", "dizi iki");
      programlar.append(...oto.exe.map(x => Object.assign(dugme(x + "  ✕", "", () => { oto.exe = oto.exe.filter(y => y !== x); otoCiz(); }), { title: "Listeden çıkar" })),
        dugme("＋  Açık olanlardan", "", async () => {
          const l = (await py("kip_programlar")).filter(x => !oto.exe.includes(x));
          if (!l.length) return bilgi("Açık başka program bulunamadı. Oyunu açıp yeniden dene.");
          acikOlan.replaceChildren(...l.map(x => dugme(x, "", () => otoEkle(x))));
        }),
        dugme("＋  Dosyadan seç", "", async () => { const yol = await py("program_sec"); if (yol) otoEkle(yol.split(/[\\/]/).pop().toLowerCase()); }));
      saatler.append(saat("bas", "Başlangıç saati"), saat("bit", "Bitiş saati"));
      const saatli = !!(oto.bas || oto.bit);
      otomatik.replaceChildren(...(v.oto.includes("oto_program") ? [satir("Program açıkken", programlar), acikOlan] : []),
        ...(!v.oto.includes("oto_saat") ? [] : [satir("Saat aralığında", secenekler([{ k: false, ad: "Kapalı" }, { k: true, ad: "Açık" }], saatli, a => { [oto.bas, oto.bit] = a ? ["23:00", "07:00"] : ["", ""]; otoCiz(); })),
          ...(saatli ? [satir("Başlangıç - bitiş", saatler)] : [])]));
    };

    isikCiz(); duvarCiz(); parlakCiz(); eqCiz(); acCiz(); otoCiz();
    govde.append(el("div", "baslik-alt", "Adı"), ad, el("div", "baslik-alt", "Işıklar"), isik,
      el("div", "baslik-alt", "Duvar kağıdı"), duvar,
      ...(parlakAcik ? [el("div", "baslik-alt", "Ekran parlaklığı"), aciklama("Mod kapanınca ekran önceki parlaklığına döner.", "not"), parlaklik] : []),
      el("div", "baslik-alt", "Ekolayzır"), aciklama("Mod açılınca o an kullanılan ses çıkışına uygulanır, kapanınca önceki ayarın döner. Mod açıkken bantları elle değiştirirsen senin ayarın kalır.", "not"), eq,
      el("div", "baslik-alt", "Açılacaklar"), aciklama("Sırayla açılır, sonuncusu önde kalır. Mod kapanınca açık kalırlar.", "not"), acilacak, ara, adaylar, ipucu,
      el("div", "baslik-alt", "Otomatik"), aciklama("Mod kendiliğinden açılır, bitince kapanır. Program saatten önce gelir. Elle açtığın moda karışmaz. Açılacaklar listesi otomatikte açılmaz, oyunu bölmesin.", "not"),
      ...(v.oto.length ? [] : [el("p", "aciklama", "Kapalı. Modu programa ya da saate bağlamak için Sistem > Özellikler'den aç.")]), otomatik, hata);
    p.govde.append(govde);
    if (eski) {
      const sil = dugme("Sil", "tehlike sol", async () => { if (await onayla(`"${eski.ad}" modu silinsin mi?`, "Sil", true)) { p.kapat(null); yaz(await py("kip_sil", eski.id)); } });
      p.alt.append(sil);
    }
    p.alt.append(dugme("Vazgeç", "", () => p.kapat(null)), dugme("Kaydet", "onay", async () => {
      k.ad = ad.value.trim();
      if (!k.ad) { hata.textContent = "Moda bir ad ver."; return ad.focus(); }
      const r = await py("kip_kaydet", k);
      if (r.hata) { hata.textContent = r.hata; hata.scrollIntoView({ block: "nearest" }); return; }
      p.kapat(true); yaz(r);
    }));
    if (!eski) ad.focus();
  }

  function kipKarti(k) {
    const acik = k.id === v.acik, s = kart(k.ad, el("p", "aciklama", kipOzeti(k, v.ekranlar, v.oto, durumu.kapali)));
    const alt = el("div", "dizi esit");
    alt.append(dugme(acik ? "■  Kapat" : "▶  Aç", acik ? "secili" : "", async e => { e.target.disabled = true; if (!yaz(await py("kip_ac", k.id))) e.target.disabled = false; }),
      dugme("✎  Düzenle", "", () => duzenle(k)));
    s.classList.toggle("kip-acik", acik);
    s.append(alt);
    return s;
  }

  function ciz() {
    const izgara = el("div", "gc-izgara");
    izgara.append(...v.liste.map(kipKarti));
    const yeni = el("div", "dizi esit");
    yeni.append(dugme("＋  Yeni mod", "onay", () => duzenle(null)));
    yeni.style.setProperty("--n", 1);
    kok.replaceChildren(kart("Modlar", ipucu("Işıkları, ekranların duvar kağıdını ve açılacak uygulamaları tek tıkla ayarlar. Açık moda yeniden basınca önceki ışıklar ve duvar kağıdı döner. Sistem > Özellikler'den Otomatik modlar'ı açarsan programa ya da saate göre kendiliğinden açılıp kapanır. Aynı modlar telefondaki Modlar sayfasında da var."), yeni), izgara);
  }

  async function tazele() { v = await py("kipler"); ciz(); }
  return { ac(sayfa) { kok = sayfa.querySelector("#kip-govde"); tazele(); }, olay(ad) { if (ad === "yenile") tazele(); } };
})();
