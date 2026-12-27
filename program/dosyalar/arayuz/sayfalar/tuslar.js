// Tuşlar sayfası: klavye tuşlarını / fare düğmelerini başka tuşa, medya tuşuna, makroya, programa atama; makrolar;
// uygulamaya göre profiller; cihaza özel atama (birden çok klavye / fare), tuş tanılama ve çizimde olmayan ek tuşlar.
// Python tarafı: Kopru.tuslar*, makro_kayit, tus_tani*, program_sec (studio/tuslar.py).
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
  // Enter bölgesi klavyeye göre değişir. ISO (Türkçe Q / F, Avrupa): iki satırlık Enter, solunda ve sol Shift'in yanında birer tuş.
  // ANSI (ABD): tek satırlık Enter, üstünde \\ tuşu.
  const ana = iso => [
    [tus("01", "Esc"), B(1), ...F.slice(0, 4), B(.5), ...F.slice(4, 8), B(.5), ...F.slice(8)],
    [...harf(0x29, "`"), ...harf(0x02, "1234567890-="), tus("0E", "⌫", 2)],
    [tus("0F", "Tab", 1.5), ...harf(0x10, "QWERTYUIOP[]"), iso ? [...tus("1C", "Enter", 1.5), , "enter-ust"] : ["sc:2B", "\\", 1.5, 1]],
    [tus("3A", "Caps", 1.75), ...harf(0x1E, "ASDFGHJKL;'"), ...(iso ? [["sc:2B", "\\", 1, 1], [...tus("1C", "", 1.25), , "enter-alt"]] : [tus("1C", "Enter", 2.25)])],
    [...(iso ? [tus("2A", "Shift", 1.25), ["sc:56", "<", 1, 1]] : [tus("2A", "Shift", 2.25)]), ...harf(0x2C, "ZXCVBNM,./"), tus("36", "Shift", 2.75)],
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
  const HEPSI = [...ana(true), ...NAV, ...NUM].flat().filter(t => t[0] && t[4] !== "enter-alt");
  const TUS = Object.fromEntries(HEPSI.map(t => [t[0], t]));
  const HARFLER = HEPSI.filter(t => t[3]).map(t => t[0]);
  const NUMARA = new Set(NUM.flat().map(t => t[0]).filter(k => k && k !== "sc:E045"));
  const FARE = [["mouse:right", "Sağ tık"], ["mouse:middle", "Orta tık (tekerleğe basma)"], ["mouse:x2", "Yan düğme: ileri"],
                ["mouse:x1", "Yan düğme: geri"], ["wheel:up", "Tekerlek yukarı"], ["wheel:down", "Tekerlek aşağı"]];
  const OZEL = { ...Object.fromEntries(FARE), "mouse:left": "Sol tık", "sc:2A": "Sol Shift", "sc:36": "Sağ Shift", "sc:1D": "Sol Ctrl",
                 "sc:E01D": "Sağ Ctrl", "sc:38": "Sol Alt", "sc:E05B": "Sol Win", "sc:E05C": "Sağ Win", "sc:39": "Boşluk",
                 "sc:0E": "Geri sil", "sc:3A": "Caps Lock", "sc:E045": "Num Lock", "sc:E01C": "Num Enter", "sc:46": "Scroll Lock",
                 "sc:E037": "Print Screen", "sc:E052": "Insert", "sc:E053": "Delete", "sc:E049": "Page Up", "sc:E051": "Page Down" };
  const SEKMELER = [{ k: "klavye", ad: "⌨  Klavye" }, { k: "fare", ad: "🖱  Fare" }, { k: "dpi", ad: "🎯  DPI" }, { k: "makro", ad: "▶  Makrolar" }];
  const TURLER = [{ k: "", ad: "Varsayılan" }, { k: "key", ad: "Başka tuş" }, { k: "medya", ad: "Medya tuşu" }, { k: "macro", ad: "Makro" },
                  { k: "run", ad: "Program aç" }, { k: "dpi", ad: "DPI değiştir" }, { k: "off", ad: "Devre dışı" }];

  let v = null, sekme = "klavye", pi = 0, kayitta = false, makroAd = null;
  const cihaz = { klavye: "", fare: "" };      // sekmede seçili cihaz ("": bütün klavyeler / fareler)
  const HEPSI_AD = { klavye: "Bütün klavyeler", fare: "Bütün fareler" };

  // Sekmenin cihazları: takılı olanlar + bu profilde ataması olup şu an takılı olmayanlar.
  function cihazlar(tur) {
    const l = [...v.cihazlar[tur]];
    for (const [id, m] of Object.entries(v.profiller[pi].dev || {}))
      if (!l.some(c => c.k === id) && Object.keys(m).some(k => turu(k, tur, id) === tur)) l.push({ k: id, ad: id + " (takılı değil)" });
    return l;
  }
  const cihazAdi = id => ([...v.cihazlar.klavye, ...v.cihazlar.fare].find(c => c.k === id) || {}).ad || "";
  // Düzenlenen atamalar: seçili cihazınkiler ya da (cihaz seçili değilse) hepsinde geçerli olanlar.
  function harita() {
    const p = v.profiller[pi], c = cihaz[sekme];
    if (!c) return p.map;
    p.dev = p.dev || {};
    return p.dev[c] || (p.dev[c] = {});
  }
  // Aynı kodu iki cihaz gönderebilir (ikisi de F13): önce o cihazın kaydı, sonra cihazı bilinmeyen eski kayıt.
  // Cihaz verilmezse sekmede seçili olanınki, yoksa ilk bulunan.
  const ekOf = (k, c) => v.ekler.find(x => x.k === k && x.dev === c) || v.ekler.find(x => x.k === k && !x.dev);
  const ek = (k, c) => c ? ekOf(k, c) : ekOf(k, cihaz[sekme]) || v.ekler.find(x => x.k === k);
  // farenin gönderdiği klavye tuşu (ör. ek düğmelere yazılan F13) eklenirken "fare" diye kaydedilir: türü oradan
  const turu = (k, yoksa, c) => /^(mouse|wheel)/.test(k) ? "fare" : (ek(k, c) || {}).kind || (k.startsWith("hid:") ? yoksa : "klavye");
  // Sekmede görünen eklenmiş tuşlar: cihaz seçiliyse yalnızca onunkiler (cihazı bilinmeyen eski kayıtlar hepsinde).
  const ekleri = tur => v.ekler.filter(x => x.kind === tur && (!cihaz[tur] || !x.dev || x.dev === cihaz[tur]));
  // Türünde tek cihaz kalmışsa (ör. tek fare) ona özel atamalar genel atamalara katılır: cihaz menüsü yokken de görünsünler.
  function birlestir() {
    let degisti = false;
    for (const t of ["klavye", "fare"]) {
      if (v.cihazlar[t].length !== 1) continue;
      const id = v.cihazlar[t][0].k;
      for (const p of v.profiller) if (p.dev && p.dev[id]) { Object.assign(p.map, p.dev[id]); delete p.dev[id]; degisti = true; }
    }
    return degisti;
  }
  // Eklenmiş tuşların çizimdeki kareleri: tıklayınca atama açılır, sürükleyince yeri değişir (yer tuşla birlikte kaydedilir).
  function ekKareleri(kap, ekler, m, tikla, yer) {
    kap.classList.add("ek-zemin");
    ekler.forEach((x, i) => {
      const b = el("button", "ek-kare", x.name), e = m[x.k];
      let bas = null, tasindi = false;
      if (e) b.classList.add(e.t === "off" ? "kapali" : "atanmis");
      b.title = x.name + (e ? "   " + eylemYazi(e) : "") + "   (taşımak için sürükle)";
      if (x.x == null || x.y == null) [x.x, x.y] = yer(i);
      const koy = () => { b.style.left = x.x * 100 + "%"; b.style.top = x.y * 100 + "%"; };
      koy();
      b.addEventListener("pointerdown", ev => { b.setPointerCapture(ev.pointerId); bas = [ev.clientX, ev.clientY]; tasindi = false; });
      b.addEventListener("pointermove", ev => {
        if (!bas || (!tasindi && Math.abs(ev.clientX - bas[0]) + Math.abs(ev.clientY - bas[1]) < 5)) return;
        const r = kap.getBoundingClientRect(), oran = (a, n) => Math.max(0, Math.min(1, a / n));
        tasindi = true; x.x = oran(ev.clientX - r.left, r.width); x.y = oran(ev.clientY - r.top, r.height); koy();
      });
      b.addEventListener("pointerup", () => { if (!bas) return; bas = null; if (tasindi) kaydet(); else tikla(x.k); });
      kap.append(b);
    });
  }
  const biliniyor = (k, c) => !!(TUS[k] || FARE.some(f => f[0] === k) || ek(k, c));

  function duzenYazi(k) {                      // klavye düzenindeki yazı (ğ -> Ğ, i -> İ; ß tek harf kalır)
    const y = v.etiketler[k] || "", b = y.toLocaleUpperCase("tr");
    return b.length === 1 ? b : y;
  }
  function tusAdi(k, c) {
    if (OZEL[k]) return OZEL[k];
    if (ek(k, c)) return ek(k, c).name;
    const m = v.medya.find(x => x.k === k);
    if (m) return m.ad;
    const t = TUS[k];
    return t ? (NUMARA.has(k) ? "Num " : "") + ((t[3] && duzenYazi(k)) || t[1]) : k;
  }
  const dosyaAdi = yol => String(yol).split(/[\\/]/).pop();
  const eylemYazi = e => !e ? "" : e.t === "key" ? "→ " + tusAdi(e.k) : e.t === "macro" ? "▶ " + e.m : e.t === "run" ? "🗔 " + dosyaAdi(e.p) : e.t === "dpi" ? "🎯 DPI" : "✕ kapalı";

  async function kaydet() {
    const r = await py("tuslar_kaydet", { acik: v.acik, profiller: v.profiller, makrolar: v.makrolar, ekler: v.ekler, harfler: HARFLER, makro_ad: makroAd });
    makroAd = null;
    if (hataVarsa(r)) return;
    v = r;
    ciz();
  }

  // Klavye çizimi. harita: {kimlik: eylem} (atanmış tuşlar vurgulu); secili: seçili tuş.
  function klavye(tikla, harita, secili, ekler) {
    const kap = el("div", "klavye-kap"), kok = el("div", "klavye");
    for (const blok of [ana(v.iso), NAV, NUM]) {
      const b = el("div");
      for (const satir of blok) {
        const s = el("div", "kl-satir");
        for (const [kid, yazi, w, duzen, sinif] of satir) {
          const t = kid ? el("button", "tus " + (sinif || "")) : el("span", "tus bos");
          t.style.setProperty("--w", w);
          if (kid) {
            const e = harita && harita[kid];
            t.append(el("span", null, (duzen && duzenYazi(kid)) || yazi));
            if (e) { t.classList.add(e.t === "off" ? "kapali" : "atanmis"); if (sinif !== "enter-alt") t.append(el("small", null, eylemYazi(e))); }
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
    if (ekler) ekKareleri(kok, ekler, harita, tikla, i => [.835 + (i % 4) * .046, .075 + Math.floor(i / 4) % 6 * .167]);     // önce numara takımının boş üst sırası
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

  function fareResmi(harita, tikla, ekler) {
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
    ekKareleri(d, ekler, harita, tikla, i => [.56, Math.min(.95, .55 + i * .12)]);
    return d;
  }

  // ================= sayfa =================
  function ciz() {
    const ust = document.getElementById("tu-ust"), govde = document.getElementById("tu-govde");
    if (!ust || !v) return;
    pi = Math.min(pi, v.profiller.length - 1);
    const p = v.profiller[pi];
    const profiller = esit(...v.profiller.map((x, i) => dugme(x.name + (v.acik && x.name === v.etkin ? "  ●" : ""), i === pi ? "secili" : "", () => { pi = i; ciz(); })),
      dugme("＋  Yeni profil", "", async () => {
      const ad = await sor("Profilin adı (ör. oyunun adı)");
      if (!ad) return;
      v.profiller.push({ name: ad, apps: [], map: {} });
      pi = v.profiller.length - 1;
      kaydet();
    }));
    ust.replaceChildren(el("h2", null, "Tuş atamaları"),
      onayKutusu("Tuş atamaları ve makrolar açık", v.acik, a => { v.acik = a; kaydet(); }),
      ipucu("Bir tuşa ya da fare düğmesine başka bir tuş, medya tuşu, makro ya da program atarsın; istersen tuşu tümden kapatırsın. RGB Studio açıkken (tepside de) çalışır. ● şu an geçerli profili gösterir."),
      el("div", "baslik-alt", "Profil"), profiller);
    if (pi > 0) {
      ust.append(el("div", "baslik-alt", "Bu programlar öndeyken geçerli"), esit(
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
        })));
      if (!p.apps.length) ust.append(el("p", "aciklama uyari", "Program eklenmedikçe bu profil devreye girmez."));
    } else if (v.profiller.length > 1) ust.append(el("p", "aciklama", "Varsayılan profil: öteki profillerin programlarından hiçbiri önde değilken geçerlidir."));
    if (v.hata) ust.append(el("p", "kotu", v.hata));

    for (const t of ["klavye", "fare"]) if (cihaz[t] && !cihazlar(t).some(c => c.k === cihaz[t])) cihaz[t] = "";
    // Birden çok klavye / fare varsa sekme düğmesi hangisinin düzenlendiğini gösterir ve tıklanınca seçtirir.
    const cok = t => t !== "makro" && t !== "dpi" && cihazlar(t).length > 1;
    const sekmeler = secenekler(SEKMELER.map(s => ({ k: s.k, ad: s.ad + (cok(s.k) ? `:  ${cihazAdi(cihaz[s.k]) || cihaz[s.k] || HEPSI_AD[s.k]}  ▾` : "") })), sekme, k => {
      sekme = k; ciz();
      if (!cok(k)) return;
      const r = govde.querySelector(".dugme.secili").getBoundingClientRect();
      menuAc(r.left, r.bottom + 4, [{ k: "", ad: HEPSI_AD[k] }, ...cihazlar(k)].map(c => [(c.k === cihaz[k] ? "✓  " : "     ") + c.ad, () => { cihaz[k] = c.k; ciz(); }]));
    });
    const ata = k => ataPenceresi(k), m = harita(), n = Object.keys(m).length, ic = [sekmeler];
    const satir = (k, ad, sil) => {             // tuş satırı: ad, ataması, Değiştir (eklenmiş tuşta bir de ✕)
      const s = el("div", "satir"), e = m[k];
      s.append(el("span", "ad", ad), el("span", "hal" + (e ? "" : " soluk"), e ? eylemYazi(e) : "Varsayılan"), dugme("Değiştir", "kucuk", () => ata(k)));
      // ✕ her satırda durur (hizalı görünsün); yerleşik tuş listeden çıkarılamaz: gri ve tıklanmaz
      s.append(Object.assign(dugme("✕", "kucuk" + (sil ? " tehlike" : ""), sil || (() => {})), sil ? { title: "Listeden çıkar" } : { disabled: true, title: "Yerleşik tuş listeden çıkarılamaz" }));
      return s;
    };
    const ekTuslar = ekleri(sekme), ekler = ekTuslar.map(x => satir(x.k, x.name, async () => {
      if (!await onayla(`"${x.name}" listeden çıkarılsın mı? Ataması da silinir.`, "Çıkar", true)) return;
      v.ekler = v.ekler.filter(y => y !== x);
      const baska = v.ekler.some(y => y.k === x.k);        // aynı kodu gönderen öteki cihazın tuşu atamasını korur
      for (const pr of v.profiller) for (const h of baska ? [(pr.dev || {})[x.dev] || {}] : [pr.map, ...Object.values(pr.dev || {})]) delete h[x.k];
      kaydet();
    }));
    const tani = () => {
      const d = el("div", "dizi esit ust-bosluk");
      d.style.setProperty("--n", 3);
      d.append(dugme("🔍  Tuş tanıla", "", taniPenceresi), Object.assign(dugme("📋  Olay kaydı", "", async () => bilgi("Son basışlar ve programın onlarla ne yaptığı şuraya yazıldı:\n\n" + await py("tus_kayit"))),
        { title: "Bir atama çalışmıyorsa: düğmeye birkaç kez bas, sonra buna tıkla" }),
        Object.assign(dugme(`⟲  Bu profildeki ${n} atamayı sıfırla`, "tehlike", async () => {
          if (await onayla("Bu profildeki bütün tuşlar varsayılana dönsün mü?", "Sıfırla", true)) { if (cihaz[sekme]) delete p.dev[cihaz[sekme]]; else p.map = {}; kaydet(); }
        }), { disabled: !n }));
      return d;
    };
    const ozel = cihaz[sekme] ? `  Yalnızca "${cihazAdi(cihaz[sekme]) || cihaz[sekme]}" için atamalar: "${HEPSI_AD[sekme]}" atamalarının önüne geçer.` : "";
    if (sekme === "klavye") {
      ic.push(ipucu("Değiştirmek istediğin tuşa tıkla. Vurgulu tuşlar atanmış, soluk kırmızılar kapatılmış tuşlardır. Çizimde olmayan bir tuş için \"Tuş tanıla\"ya basıp o tuşa bas: listeye eklenir; çizimde beliren karesini sürükleyip istediğin yere koyabilirsin." + ozel),
        el("div", "baslik-alt", "Klavye düzeni"),
        secenekler(v.duzenler, v.duzen, async k => { const r = await py("klavye_duzeni", k, HARFLER); if (!hataVarsa(r)) { v = r; ciz(); } }),
        ipucu("Çizimdeki tuşlar, yazıları ve klavyedeki ışıkların yerleri seçtiğin düzene göre değişir. Windows'un yazma dilini değiştirmez; atamaların aynı tuşlarda kalır."),
        klavye(ata, m, null, ekTuslar), tani(), ...ekler);
    } else if (sekme === "fare") {
      const duzen = el("div", "fare-duzen"), liste = el("div");
      liste.append(...FARE.map(([k, ad]) => satir(k, ad)), ...ekler,
        ipucu("Sol tık atanamaz (kapatılırsa program fareyle düzeltilemez). Listede olmayan bir düğme için (DPI, ek yan düğmeler) \"Tuş tanıla\"ya basıp o düğmeye bas: listeye eklenir; çizimde beliren karesini sürükleyip istediğin yere koyabilirsin." + ozel), tani());
      duzen.append(fareResmi(m, ata, ekTuslar), liste);
      ic.push(duzen);
    } else if (sekme === "dpi") {
      ic.push(ipucu("Farenin DPI kademeleri (imleç hızı). \"Fareye yaz\" kademeleri farenin kendi belleğine kaydeder; farenin DPI düğmesi ve \"DPI değiştir\" atanmış tuşlar bu kademeler arasında gezer. ● etkin kademedir."));
      if (!v.dpi.length) ic.push(el("div", "bos", "Takılı farelerden DPI'ı ayarlanabilen yok. Şimdilik desteklenen: SteelSeries Rival 5."));
      for (const f of v.dpi) {
        const kart = el("div", "satir dik"), liste = el("div");
        const doldur = () => {
          liste.replaceChildren(...f.kademeler.map((d, i) => {
            const s = el("div", "satir"), g = el("input");
            g.type = "number"; g.min = f.en_az; g.max = f.en_ust; g.step = 100; g.value = d;
            g.addEventListener("change", () => { f.kademeler[i] = Math.max(f.en_az, Math.min(f.en_ust, Math.round((+g.value || f.en_az) / 100) * 100)); doldur(); });
            s.append(Object.assign(dugme(i === f.secili ? "●" : "○", "kucuk" + (i === f.secili ? " secili" : ""), () => { f.secili = i; doldur(); }), { title: "Etkin kademe yap" }),
              el("span", "ad", `Kademe ${i + 1}`), g, el("span", "hal soluk", "DPI"),
              Object.assign(dugme("✕", "kucuk tehlike", () => { f.kademeler.splice(i, 1); f.secili = Math.min(f.secili, f.kademeler.length - 1); doldur(); }), { disabled: f.kademeler.length < 2, title: "Kademeyi sil" }));
            return s;
          }));
          ekle.disabled = f.kademeler.length >= f.en_cok;
        };
        const ekle = dugme("＋  Kademe ekle", "", () => { f.kademeler.push(Math.min(f.en_ust, f.kademeler[f.kademeler.length - 1] * 2)); doldur(); });
        const d = el("div", "dizi esit ust-bosluk");
        d.append(ekle, dugme("✓  Fareye yaz", "onay", async () => {
          const r = await py("dpi_kaydet", f.k, f.kademeler, f.secili);
          if (hataVarsa(r)) return;
          v.dpi = r.dpi; ciz();
          bilgi(`DPI kademeleri "${f.ad}" faresine yazıldı.`);
        }));
        if (f.dugme_tuslar) d.append(Object.assign(dugme("🔓  Ek düğmeleri aç", "", async () => {
          if (!await onayla(`"${f.ad}" faresinin kapalı gelen ek düğmeleri ${f.dugme_tuslar} tuşları yapılsın mı?

Sonra Fare sekmesinde "Tuş tanıla"ya basıp her düğmeye bas: listeye eklenir, istediğin işi atarsın.

Farenin düğme ayarı kendi belleğine baştan yazılır: SteelSeries GG'de ek düğmelere verdiğin işler (ör. oynat / duraklat yapan düğme) silinir, o düğmeleri yeniden tanılaman gerekir. Sol / sağ / orta tık, yan düğmeler, tekerlek ve DPI düğmesi olduğu gibi kalır. Eski hâline yalnızca SteelSeries GG ile dönülür.`, "Düğmeleri aç", true)) return;
          if (!hataVarsa(await py("fare_dugme_ac", f.k))) bilgi(`Tamam. Şimdi Fare sekmesinde "Tuş tanıla"ya bas ve ek düğmelere tek tek bas.`);
        }), { title: "Windows'a hiç gelmeyen düğmeleri tanılanabilir yapar" }));
        d.style.setProperty("--n", d.children.length);
        doldur();
        kart.append(el("b", null, `${f.ad}  ·  en çok ${f.en_cok} kademe, ${f.en_az} – ${f.en_ust} DPI` + (f.yazildi ? "" : "  ·  henüz yazılmadı (farenin kendi ayarı geçerli)")), liste, d);
        ic.push(kart);
      }
    } else {
      ic.push(ipucu("Makro: sırayla basılan tuşlar ve aralarındaki beklemeler. Oluşturduktan sonra Klavye ya da Fare sekmesinden bir tuşa ata."));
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
    govde.replaceChildren(...ic);
  }

  // ---- bir tuşun ataması ----
  async function ataPenceresi(kid) {
    const m = harita(), w = pencereAc(`${tusAdi(kid)}${cihaz[sekme] ? "  (" + (cihazAdi(cihaz[sekme]) || cihaz[sekme]) + ")" : ""}: ne yapsın?`), g = w.govde;
    w.d.classList.add("klavyeli", "sabit");
    let e = m[kid] ? { ...m[kid] } : null;
    let tur = !e ? "" : e.t === "key" && v.medya.some(m => m.k === e.k) ? "medya" : e.t;
    const sec = k => { e = { t: "key", k }; icCiz(); };
    function icCiz() {
      const ic = [secenekler(TURLER, tur, k => { tur = k; e = k === "off" || k === "dpi" ? { t: k } : null; icCiz(); })];
      if (tur === "") ic.push(el("p", "aciklama", "Tuş kendi işini yapar."));
      else if (tur === "off") ic.push(el("p", "aciklama", "Tuşa basınca hiçbir şey olmaz."));
      else if (tur === "dpi") ic.push(el("p", "aciklama", "Basınca fare sıradaki DPI kademesine geçer (sonuncudan sonra ilkine döner). Kademeleri DPI sekmesinden ayarlarsın."));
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
      if (e) m[kid] = e; else delete m[kid];
      w.kapat(true);
    }));
    if (await w.bitti) kaydet();
  }

  // ---- tuş tanılama: basılan tuşu ve cihazını bulur; çizimde yoksa listeye ekler, sonra atama penceresini açar ----
  async function taniPenceresi() {
    if (hataVarsa(await py("tus_tani", true))) return;
    const tur = sekme, w = pencereAc("Tuş tanıla"), kutu = el("div", "tus-kutu", "Bekleniyor…"), not = el("p", "aciklama");
    const buCihaz = dugme("", "", () => w.kapat("cihaz")), hepsi = dugme("Bu tuşa ata", "onay", () => s ? w.kapat("hepsi") : bilgi("Önce bir tuşa bas."));
    let s = null;
    buCihaz.hidden = true;
    w.govde.append(ipucu("Tanımak istediğin tuşa ya da fare düğmesine bas. Hangi tuş olduğu ve hangi cihazdan geldiği burada görünür; çizimde olmayan tuş listeye eklenir. Bu sırada bastığın tuşlar Windows'a gitmez; seçimi fareyle yap."), kutu, not);
    w.alt.append(dugme("Vazgeç", "tehlike", () => w.kapat(null)), buCihaz, hepsi);
    const zaman = setInterval(async () => {
      const r = await py("tus_tani_durum");
      if (!r.k || (s && s.k === r.k && s.cihaz === r.cihaz)) return;
      s = r;
      const ad = cihazAdi(r.cihaz), bilinen = biliniyor(r.k, r.cihaz), t = !bilinen && v.cihazlar.fare.some(c => c.k === r.cihaz) ? "fare" : turu(r.k, tur, r.cihaz), hid = r.k.startsWith("hid:");
      kutu.textContent = (bilinen ? tusAdi(r.k, r.cihaz) : `Çizimde olmayan tuş  (${hid ? r.k.split(":").pop() : r.k})`) + (ad ? "   ·   " + ad : "");
      not.textContent = hid ? "Bu düğme cihazın kendi sinyalinden yakalandı: atadığın iş, düğmenin kendi işine ek olarak çalışır." : "";
      buCihaz.hidden = hid || cihazlar(t).length < 2 || !cihazlar(t).some(c => c.k === r.cihaz);
      buCihaz.textContent = `Yalnızca "${ad}" için ata`;
      hepsi.textContent = buCihaz.hidden ? "Bu tuşa ata" : `${HEPSI_AD[t]} için ata`;
    }, 150);
    const sonuc = await w.bitti;
    clearInterval(zaman);
    await py("tus_tani", false);
    if (!sonuc || !s) return;
    const yeni = !biliniyor(s.k, s.cihaz);
    const t = yeni && v.cihazlar.fare.some(c => c.k === s.cihaz) ? "fare" : turu(s.k, tur, s.cihaz);
    if (yeni) {
      const ad = await sor("Bu tuşa bir ad ver (ör. DPI düğmesi)");
      if (!ad) return;
      v.ekler.push({ k: s.k, name: ad, kind: t, dev: s.cihaz });
    }
    sekme = t;
    // Cihazın kendi tuşu (yeni eklenen ya da cihaz düğmesi) o cihazda açılır; ataması "Bütün ..."de duruyorsa orada.
    const ozel = sonuc === "cihaz" || yeni || (s.k.startsWith("hid:") && !v.profiller[pi].map[s.k]);
    cihaz[t] = ozel && cihazlar(t).length > 1 && cihazlar(t).some(c => c.k === s.cihaz) ? s.cihaz : "";
    await kaydet();
    if (!yeni) ataPenceresi(s.k);          // yeni tuş işlevsiz eklenir; "Değiştir" ile sonra atanır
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
    const ust = esit(kayitDugme, dugme("＋  Tuş ekle", "", ekle), dugme("🗑  Adımları temizle", "", () => { m.steps = []; adimCiz(); }));
    ust.classList.add("ust-bosluk");
    w.govde.append(ad, el("div", "baslik-alt", "Nasıl çalışsın?"), mod, el("div", "baslik-alt", "Adımlar"), durum, ust, adimlar);
    modCiz(); adimCiz(); kayitYaz();
    w.alt.append(dugme("Vazgeç", "tehlike", () => w.kapat(false)), dugme("Kaydet", "onay", () => {
      const yeniAd = ad.value.trim();
      if (!yeniAd) return bilgi("Makroya bir ad ver.");
      if (v.makrolar.some((x, j) => j !== i && x.name === yeniAd)) return bilgi("Bu adda bir makro var.");
      if (kayitta) return bilgi("Önce kaydı bitir.");
      if (eski && eski.name !== yeniAd) {             // ad değişti: bu makroya atanmış tuşlar yeni adı izler
        for (const pr of v.profiller) for (const e of Object.values(pr.map)) if (e.t === "macro" && e.m === eski.name) e.m = yeniAd;
        makroAd = [eski.name, yeniAd];                // telefondaki makro tuşu da izler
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
    async ac() { v = await py("tuslar", HARFLER); if (birlestir()) await kaydet(); else ciz(); },
    kapat() { if (kayitta) { kayitta = false; py("makro_kayit", false); } py("tus_tani", false); },
  };
})();
