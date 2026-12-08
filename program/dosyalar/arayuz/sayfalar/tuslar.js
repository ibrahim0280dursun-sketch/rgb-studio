// Tuşlar sayfası: klavye tuşlarını / fare düğmelerini başka tuşa, medya tuşuna, makroya, programa atama; makrolar;
// uygulamaya göre profiller. Python tarafı: Kopru.tuslar*, makro_kayit, program_sec (studio/tuslar.py).
// Sayfa bütün yapıyı tutar ve her değişiklikte tuslar_kaydet ile geri yollar.
"use strict";

sayfalar.tuslar = (() => {
  // Tuş: [kimlik, yazı, genişlik, yazısı klavye düzeninden okunsun mu]; kimliği null olan boşluktur.
  // Kimlik tarama kodudur (tuşun fiziksel yeri): Türkçe Q / F düzeninde de aynı tuş aynı yerde durur.
  const sira = (bas, n) => Array.from({ length: n }, (_, i) => "sc:" + (bas + i).toString(16).toUpperCase().padStart(2, "0"));
  const harf = (bas, yazi) => sira(bas, yazi.length).map((k, i) => [k, yazi[i], 1, 1]);
  const tus = (k, yazi, w) => ["sc:" + k, yazi, w || 1];
  const B = w => [null, "", w];
  const F = [...sira(0x3B, 10), "sc:57", "sc:58"].map((k, i) => [k, "F" + (i + 1), 1]);
  const ANA = [
    [tus("01", "Esc"), B(1), ...F.slice(0, 4), B(.5), ...F.slice(4, 8), B(.5), ...F.slice(8)],
    [...harf(0x29, "`"), ...harf(0x02, "1234567890-="), tus("0E", "⌫", 2)],
    [tus("0F", "Tab", 1.5), ...harf(0x10, "QWERTYUIOP[]"), tus("1C", "Enter", 1.5)],
    [tus("3A", "Caps", 1.75), ...harf(0x1E, "ASDFGHJKL;'"), ["sc:2B", "\\", 2.25, 1]],
    [tus("2A", "Shift", 1.25), ["sc:56", "<", 1, 1], ...harf(0x2C, "ZXCVBNM,./"), tus("36", "Shift", 2.75)],
    [tus("1D", "Ctrl", 1.25), tus("E05B", "Win", 1.25), tus("38", "Alt", 1.25), tus("39", "", 6.25), tus("E038", "AltGr", 1.25),
     tus("E05C", "Win", 1.25), tus("E05D", "Menü", 1.25), tus("E01D", "Ctrl", 1.25)],
  ];
  const NAV = [
    [tus("E037", "PrtSc"), tus("46", "ScrLk"), tus("45", "Pause")],
    [tus("E052", "Ins"), tus("E047", "Home"), tus("E049", "PgUp")],
    [tus("E053", "Del"), tus("E04F", "End"), tus("E051", "PgDn")],
    [B(3)],
    [B(1), tus("E048", "↑"), B(1)],
    [tus("E04B", "←"), tus("E050", "↓"), tus("E04D", "→")],
  ];
  const NUM = [
    [B(4)],
    [tus("E045", "Num"), tus("E035", "/"), tus("37", "*"), tus("4A", "-")],
    [tus("47", "7"), tus("48", "8"), tus("49", "9"), tus("4E", "+")],
    [tus("4B", "4"), tus("4C", "5"), tus("4D", "6"), B(1)],
    [tus("4F", "1"), tus("50", "2"), tus("51", "3"), tus("E01C", "Ent")],
    [tus("52", "0", 2), tus("53", "."), B(1)],
  ];
  const HEPSI = [...ANA, ...NAV, ...NUM].flat().filter(t => t[0]);
  const TUS = Object.fromEntries(HEPSI.map(t => [t[0], t]));
  const HARFLER = HEPSI.filter(t => t[3]).map(t => t[0]);
  const NUMARA = new Set(NUM.flat().map(t => t[0]).filter(k => k && k !== "sc:E045"));
  const FARE = [["mouse:right", "Sağ tık"], ["mouse:middle", "Orta tık (tekerleğe basma)"], ["mouse:x2", "Yan düğme: ileri"],
                ["mouse:x1", "Yan düğme: geri"], ["wheel:up", "Tekerlek yukarı"], ["wheel:down", "Tekerlek aşağı"]];
  const OZEL = { ...Object.fromEntries(FARE), "mouse:left": "Sol tık", "sc:2A": "Sol Shift", "sc:36": "Sağ Shift", "sc:1D": "Sol Ctrl",
                 "sc:E01D": "Sağ Ctrl", "sc:38": "Sol Alt", "sc:E05B": "Sol Win", "sc:E05C": "Sağ Win", "sc:39": "Boşluk",
                 "sc:0E": "Geri sil", "sc:3A": "Caps Lock", "sc:E045": "Num Lock", "sc:E01C": "Num Enter", "sc:46": "Scroll Lock",
                 "sc:E037": "Print Screen", "sc:E052": "Insert", "sc:E053": "Delete", "sc:E049": "Page Up", "sc:E051": "Page Down" };
  const SEKMELER = [{ k: "klavye", ad: "⌨  Klavye" }, { k: "fare", ad: "🖱  Fare" }, { k: "makro", ad: "▶  Makrolar" }];
  const TURLER = [{ k: "", ad: "Varsayılan" }, { k: "key", ad: "Başka tuş" }, { k: "medya", ad: "Medya tuşu" }, { k: "macro", ad: "Makro" },
                  { k: "run", ad: "Program aç" }, { k: "off", ad: "Devre dışı" }];

  let v = null, sekme = "klavye", pi = 0, kayitta = false;

  const duzenYazi = k => (v.etiketler[k] || "").toLocaleUpperCase("tr");      // klavye düzenindeki yazı (ğ -> Ğ, i -> İ)
  function tusAdi(k) {
    if (OZEL[k]) return OZEL[k];
    const m = v.medya.find(x => x.k === k);
    if (m) return m.ad;
    const t = TUS[k];
    return t ? (NUMARA.has(k) ? "Num " : "") + ((t[3] && duzenYazi(k)) || t[1]) : k;
  }
  const dosyaAdi = yol => String(yol).split(/[\\/]/).pop();
  const eylemYazi = e => !e ? "" : e.t === "key" ? "→ " + tusAdi(e.k) : e.t === "macro" ? "▶ " + e.m : e.t === "run" ? "🗔 " + dosyaAdi(e.p) : "✕ kapalı";

  async function kaydet() {
    const r = await py("tuslar_kaydet", { acik: v.acik, profiller: v.profiller, makrolar: v.makrolar, harfler: HARFLER });
    if (hataVarsa(r)) return;
    v = r;
    ciz();
  }

  // Klavye çizimi. harita: {kimlik: eylem} (atanmış tuşlar vurgulu); secili: seçili tuş.
  function klavye(tikla, harita, secili) {
    const kap = el("div", "klavye-kap"), kok = el("div", "klavye");
    for (const blok of [ANA, NAV, NUM]) {
      const b = el("div");
      for (const satir of blok) {
        const s = el("div", "kl-satir");
        for (const [kid, yazi, w, duzen] of satir) {
          const t = kid ? el("button", "tus") : el("span", "tus bos");
          t.style.setProperty("--w", w);
          if (kid) {
            const e = harita && harita[kid];
            t.append(el("span", null, (duzen && duzenYazi(kid)) || yazi));
            if (e) { t.classList.add(e.t === "off" ? "kapali" : "atanmis"); t.append(el("small", null, eylemYazi(e))); }
            if (kid === secili) t.classList.add("secili");
            t.title = tusAdi(kid) + (e ? "   " + eylemYazi(e) : "");
            t.addEventListener("click", () => tikla(kid));
          }
          s.append(t);
        }
        b.append(s);
      }
      kok.append(b);
    }
    kap.append(kok);
    return kap;
  }

  // Tuş seçici (atama hedefi, makro adımı): klavye + fare düğmeleri.
  function tusSecici(secili, sec) {
    const d = el("div");
    d.append(klavye(sec, null, secili), el("div", "aciklama ust-bosluk", "Fare:"),
      secenekler([["mouse:left", "Sol tık"], ...FARE].map(([k, ad]) => ({ k, ad })), secili, sec, "kucuk"));
    return d;
  }

  function fareResmi(harita, tikla) {
    const d = el("div", "fare-resim");
    d.innerHTML = `<svg viewBox="0 0 200 300"><rect class="govde" x="30" y="10" width="140" height="280" rx="70"/>
      <path class="sol" d="M92 10C55 12 30 40 30 80V130H92Z"/><path data-k="mouse:right" d="M108 10C145 12 170 40 170 80V130H108Z"/>
      <rect data-k="mouse:middle" x="90" y="40" width="20" height="54" rx="10"/>
      <rect data-k="mouse:x2" x="16" y="140" width="18" height="42" rx="6"/><rect data-k="mouse:x1" x="16" y="188" width="18" height="42" rx="6"/></svg>`;
    for (const p of d.querySelectorAll("[data-k]")) {
      const e = harita[p.dataset.k];
      if (e) p.classList.add(e.t === "off" ? "kapali" : "atanmis");
      p.addEventListener("click", () => tikla(p.dataset.k));
    }
    return d;
  }

  // ================= sayfa =================
  function ciz() {
    const ust = document.getElementById("tu-ust"), govde = document.getElementById("tu-govde");
    if (!ust || !v) return;
    pi = Math.min(pi, v.profiller.length - 1);
    const p = v.profiller[pi];
    const profiller = secenekler(v.profiller.map((x, i) => ({ k: i, ad: x.name + (v.acik && x.name === v.etkin ? "  ●" : "") })), pi, i => { pi = i; ciz(); });
    profiller.classList.remove("esit");
    profiller.append(dugme("＋  Yeni profil", "", async () => {
      const ad = await sor("Profilin adı (ör. oyunun adı)");
      if (!ad) return;
      v.profiller.push({ name: ad, apps: [], map: {} });
      pi = v.profiller.length - 1;
      kaydet();
    }));
    ust.replaceChildren(el("h2", null, "Tuş atamaları"),
      onayKutusu("Tuş atamaları ve makrolar açık", v.acik, a => { v.acik = a; kaydet(); }),
      el("p", "aciklama", "Bir tuşa ya da fare düğmesine başka bir tuş, medya tuşu, makro ya da program atarsın; istersen tuşu tümden kapatırsın. RGB Studio açıkken (tepside de) çalışır. ● şu an geçerli profili gösterir."),
      el("div", "baslik-alt", "Profil"), profiller);
    if (pi > 0) {
      const u = el("div", "dizi ust-bosluk");
      u.append(el("span", "bilgi", "Bu programlar öndeyken geçerli:"),
        ...p.apps.map(a => Object.assign(dugme(a + "  ✕", "kucuk", () => { p.apps = p.apps.filter(x => x !== a); kaydet(); }), { title: "Listeden çıkar" })),
        dugme("＋  Program ekle", "kucuk onay", async () => {
          const yol = await py("program_sec");
          if (!yol) return;
          p.apps = [...new Set([...p.apps, dosyaAdi(yol).toLowerCase()])];
          kaydet();
        }),
        dugme("✎  Ad", "kucuk", async () => { const ad = await sor("Profilin adı", p.name); if (ad) { p.name = ad; kaydet(); } }),
        dugme("🗑  Profili sil", "kucuk tehlike", async () => {
          if (await onayla(`"${p.name}" profili silinsin mi?`, "Sil", true)) { v.profiller.splice(pi, 1); pi = 0; kaydet(); }
        }));
      ust.append(u);
      if (!p.apps.length) ust.append(el("p", "aciklama uyari", "Program eklenmedikçe bu profil devreye girmez."));
    } else if (v.profiller.length > 1) ust.append(el("p", "aciklama", "Varsayılan profil: öteki profillerin programlarından hiçbiri önde değilken geçerlidir."));
    if (v.hata) ust.append(el("p", "kotu", v.hata));

    const ata = k => ataPenceresi(k), n = Object.keys(p.map).length;
    const ic = [secenekler(SEKMELER, sekme, k => { sekme = k; ciz(); })];
    if (sekme === "klavye") {
      ic.push(el("p", "aciklama", "Değiştirmek istediğin tuşa tıkla. Vurgulu tuşlar atanmış, soluk kırmızılar kapatılmış tuşlardır."), klavye(ata, p.map));
    } else if (sekme === "fare") {
      const duzen = el("div", "fare-duzen"), liste = el("div");
      for (const [k, ad] of FARE) {
        const s = el("div", "satir"), e = p.map[k];
        s.append(el("span", "ad", ad), el("span", "hal" + (e ? "" : " soluk"), e ? eylemYazi(e) : "Varsayılan"), dugme("Değiştir", "kucuk", () => ata(k)));
        liste.append(s);
      }
      liste.append(el("p", "aciklama", "Sol tık atanamaz (kapatılırsa program fareyle düzeltilemez). DPI gibi Windows'a hiç ulaşmayan düğmeler ve bazı farelerin yan düğmeleri burada değiştirilemez; onlar farenin kendi yazılımından ayarlanır."));
      duzen.append(fareResmi(p.map, ata), liste);
      ic.push(duzen);
    } else {
      ic.push(el("p", "aciklama", "Makro: sırayla basılan tuşlar ve aralarındaki beklemeler. Oluşturduktan sonra Klavye ya da Fare sekmesinden bir tuşa ata."));
      v.makrolar.forEach((m, i) => {
        const s = el("div", "satir");
        s.append(el("span", "ad", m.name), el("span", "bilgi", `${m.steps.length} adım  ·  ${(v.modlar.find(x => x.k === m.mode) || {}).ad || ""}`),
          dugme("✎  Düzenle", "kucuk", () => makroPenceresi(i)),
          dugme("🗑  Sil", "kucuk tehlike", async () => { if (await onayla(`"${m.name}" makrosu silinsin mi? Atandığı tuşlar varsayılana döner.`, "Sil", true)) { v.makrolar.splice(i, 1); kaydet(); } }));
        ic.push(s);
      });
      if (!v.makrolar.length) ic.push(el("div", "bos", "Henüz makro yok."));
      ic.push(dugme("＋  Yeni makro", "onay ust-bosluk", () => makroPenceresi(null)));
    }
    if (sekme !== "makro" && n) ic.push(dugme(`⟲  Bu profildeki ${n} atamayı sıfırla`, "kucuk tehlike ust-bosluk", async () => {
      if (await onayla("Bu profildeki bütün tuşlar varsayılana dönsün mü?", "Sıfırla", true)) { p.map = {}; kaydet(); }
    }));
    govde.replaceChildren(...ic);
  }

  // ---- bir tuşun ataması ----
  async function ataPenceresi(kid) {
    const p = v.profiller[pi], w = pencereAc(`${tusAdi(kid)}: ne yapsın?`), g = w.govde;
    w.d.classList.add("klavyeli");
    let e = p.map[kid] ? { ...p.map[kid] } : null;
    let tur = !e ? "" : e.t === "key" && v.medya.some(m => m.k === e.k) ? "medya" : e.t;
    const sec = k => { e = { t: "key", k }; icCiz(); };
    function icCiz() {
      const ic = [secenekler(TURLER, tur, k => { tur = k; e = k === "off" ? { t: "off" } : null; icCiz(); })];
      if (tur === "") ic.push(el("p", "aciklama", "Tuş kendi işini yapar."));
      else if (tur === "off") ic.push(el("p", "aciklama", "Tuşa basınca hiçbir şey olmaz."));
      else if (tur === "key") ic.push(el("p", "aciklama", e ? `Basınca şu basılmış olur: ${tusAdi(e.k)}` : "Yerine basılacak tuşu seç:"), tusSecici(e && e.k, sec));
      else if (tur === "medya") ic.push(el("div", "ust-bosluk"), secenekler(v.medya, e && e.k, sec));
      else if (tur === "macro") ic.push(el("div", "ust-bosluk"), v.makrolar.length
        ? secenekler(v.makrolar.map(m => ({ k: m.name, ad: m.name })), e && e.m, m => { e = { t: "macro", m }; icCiz(); })
        : el("div", "bos", "Henüz makro yok: önce Makrolar sekmesinden oluştur."));
      else {
        const s = el("div", "dizi ust-bosluk"), yol = el("input");
        yol.type = "text"; yol.placeholder = "Program, kısayol ya da dosya yolu"; yol.value = e ? e.p : ""; yol.style.flex = "1"; yol.style.width = "auto";
        yol.addEventListener("input", () => { e = yol.value.trim() ? { t: "run", p: yol.value.trim() } : null; });
        s.append(yol, dugme("Seç…", "", async () => { const y = await py("program_sec"); if (y) { e = { t: "run", p: y }; icCiz(); } }));
        ic.push(s);
      }
      g.replaceChildren(...ic);
    }
    icCiz();
    w.alt.append(dugme("Vazgeç", "tehlike", () => w.kapat(false)), dugme("Kaydet", "onay", () => {
      if (tur && !e) return bilgi("Önce bir seçim yap.");
      if (e) p.map[kid] = e; else delete p.map[kid];
      w.kapat(true);
    }));
    if (await w.bitti) kaydet();
  }

  // ---- makro düzenleyici ----
  async function makroPenceresi(i) {
    const eski = i === null ? null : v.makrolar[i];
    const m = eski ? JSON.parse(JSON.stringify(eski)) : { name: "", mode: "once", steps: [] };
    const w = pencereAc(eski ? "Makroyu düzenle" : "Yeni makro", true), ad = el("input"), mod = el("div"), adimlar = el("div"),
      durum = el("p", "aciklama"), kayitDugme = dugme("", "", kayit);
    ad.type = "text"; ad.placeholder = "Makronun adı"; ad.value = m.name; ad.maxLength = 40;
    const modCiz = () => mod.replaceChildren(secenekler(v.modlar, m.mode, k => { m.mode = k; modCiz(); }, "kucuk"));
    function adimCiz() {
      adimlar.replaceChildren();
      if (!m.steps.length) adimlar.append(el("div", "bos", "Adım yok."));
      m.steps.forEach((s, j) => {
        const r = el("div", "satir"), b = el("input");
        b.type = "number"; b.min = 0; b.max = 60000; b.value = s.w; b.title = "Bu adımdan önce beklenecek süre (milisaniye)";
        b.addEventListener("change", () => { s.w = Math.max(0, Math.min(60000, Math.round(+b.value) || 0)); b.value = s.w; });
        r.append(el("span", "sira", (j + 1) + "."), b, el("span", "bilgi", "ms sonra"),
          dugme(s.d ? "▼  Bas" : "▲  Bırak", "kucuk" + (s.d ? " secili" : ""), () => { s.d = !s.d; adimCiz(); }),
          el("span", "ad", tusAdi(s.k)), dugme("✕", "kucuk tehlike", () => { m.steps.splice(j, 1); adimCiz(); }));
        adimlar.append(r);
      });
    }
    const kayitYaz = () => {
      kayitDugme.textContent = kayitta ? "⏹  Kaydı bitir" : "⏺  Kaydı başlat";
      kayitDugme.className = "dugme " + (kayitta ? "tehlike" : "onay");
      durum.textContent = kayitta ? "Kaydediliyor: tuşlara bas. Bu sırada bastığın tuşlar Windows'a gitmez; bitirmek için fareyle \"Kaydı bitir\"e tıkla (en çok 2 dakika)."
        : "Kaydı başlat, tuşlara bas, kaydı bitir: basışlar ve aralarındaki süreler adım olur. Adımları sonradan elle de düzenleyebilirsin.";
    };
    async function kayit() {
      if (!kayitta) {
        if (hataVarsa(await py("makro_kayit", true))) return;
        kayitta = true;
      } else {
        kayitta = false;
        const s = await py("makro_kayit", false);
        if (s.length) m.steps = s;
        adimCiz();
      }
      kayitYaz();
    }
    const ekle = async () => {
      const s = pencereAc("Eklenecek tuş");
      s.d.classList.add("klavyeli");
      s.govde.append(tusSecici(null, k => s.kapat(k)));
      s.alt.append(dugme("Vazgeç", "tehlike", () => s.kapat(null)));
      const k = await s.bitti;
      if (!k) return;
      m.steps.push({ k, d: true, w: m.steps.length ? 50 : 0 }, { k, d: false, w: 30 });
      adimCiz();
    };
    const ust = el("div", "dizi ust-bosluk");
    ust.append(kayitDugme, dugme("＋  Tuş ekle", "", ekle), dugme("🗑  Adımları temizle", "kucuk", () => { m.steps = []; adimCiz(); }));
    w.govde.append(ad, el("div", "baslik-alt", "Nasıl çalışsın?"), mod, el("div", "baslik-alt", "Adımlar"), durum, ust, adimlar);
    modCiz(); adimCiz(); kayitYaz();
    w.alt.append(dugme("Vazgeç", "tehlike", () => w.kapat(false)), dugme("Kaydet", "onay", () => {
      const yeniAd = ad.value.trim();
      if (!yeniAd) return bilgi("Makroya bir ad ver.");
      if (v.makrolar.some((x, j) => j !== i && x.name === yeniAd)) return bilgi("Bu adda bir makro var.");
      if (kayitta) return bilgi("Önce kaydı bitir.");
      if (eski && eski.name !== yeniAd) {             // ad değişti: bu makroya atanmış tuşlar yeni adı izler
        for (const pr of v.profiller) for (const e of Object.values(pr.map)) if (e.t === "macro" && e.m === eski.name) e.m = yeniAd;
      }
      m.name = yeniAd;
      if (eski) v.makrolar[i] = m; else v.makrolar.push(m);
      w.kapat(true);
    }));
    const tamam = await w.bitti;
    if (kayitta) { kayitta = false; py("makro_kayit", false); }
    if (tamam) kaydet();
  }

  return {
    async ac() { v = await py("tuslar", HARFLER); ciz(); },
    kapat() { if (kayitta) { kayitta = false; py("makro_kayit", false); } },
  };
})();
