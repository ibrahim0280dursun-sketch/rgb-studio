// Görev çubuğu sayfası: Windows görev çubuğunun görünümü (TranslucentTB'nin bütün ayarları tek sayfada).
// Her değişiklik hemen yazılır ve uygulanır; "İlk hâline dön" sayfayı açtığın andaki ayarı geri yükler.
// Python: Kopru.gorev, gorev_yaz, gorev_calistir, gorev_magaza (studio/gorev_cubugu.py)
"use strict";

sayfalar.gorev = (() => {
  let kok = null, v = null, ilk = null;       // v: Python'daki durum; v.ayar: TranslucentTB'nin settings.json'ı

  function kart(baslik, ...icerik) {
    const k = el("section", "kart");
    k.append(el("h2", null, baslik), ...icerik);
    return k;
  }
  const aciklama = t => el("p", "aciklama", t);
  async function yaz() { hataVarsa(await py("gorev_yaz", v.ayar)); }
  async function tazele() { v = await py("gorev"); if (v.ayar && !ilk) ilk = structuredClone(v.ayar); ciz(); }

  // Bir görünümün alanları: tür, renk (şeffaflığıyla), bulanıklık, çizgi, masaüstünü göster düğmesi
  function form(g, degisti) {
    const d = el("div", "gc-form");
    const renk = el("button", "tema-renk"), kare = el("span", "damali"), boya = kare.appendChild(el("i")), kod = el("small");
    const yazi = el("span");
    yazi.append(el("b", null, "Renk"), kod);
    renk.append(kare, yazi);
    const bulanik = kaydirici("Bulanıklık", 0, 50, Math.min(50, g.blur_radius), x => x + " px", null, x => { g.blur_radius = x; degisti(); });
    const ciz = () => {
      turler.replaceChildren(secenekler(v.turler, g.accent, k => { g.accent = k; ciz(); degisti(); }, "kucuk"));
      boya.style.background = g.color; kod.textContent = g.color;
      renk.hidden = g.accent === "normal"; bulanik.hidden = g.accent !== "blur";
    };
    const turler = el("div");
    renk.addEventListener("click", async () => {
      const yeni = await renkSec(g.color, "Görev çubuğunun rengi");
      if (yeni) { g.color = yeni.length === 7 ? yeni + "ff" : yeni; ciz(); degisti(); }
    });
    ciz();
    d.append(turler, renk, bulanik,
      onayKutusu("Üstündeki ince çizgi görünsün", g.show_line, a => { g.show_line = a; degisti(); }),
      onayKutusu("Masaüstünü göster düğmesi görünsün", g.show_peek, a => { g.show_peek = a; degisti(); }));
    return d;
  }

  async function kuralPenceresi(anahtar, olcut, ad) {
    const kurallar = v.ayar[anahtar].rules, eski = ad != null;
    const g = eski ? structuredClone(kurallar[olcut][ad]) : { ...v.varsayilan, accent: "opaque" };
    const p = pencereAc(eski ? "Kuralı düzenle" : "Kural ekle", true), giris = el("input"), olcutler = el("div"), etkisiz = el("div");
    let o = olcut || "process_name";
    const olcutCiz = () => olcutler.replaceChildren(secenekler(v.olcutler, o, k => { o = k; olcutCiz(); }, "kucuk"));
    olcutCiz();
    giris.type = "text"; giris.value = ad || ""; giris.placeholder = "ör. chrome.exe";
    const etkisizCiz = () => etkisiz.replaceChildren(
      onayKutusu("Pencere öne alınmamışken başka görünsün", !!g.inactive, a => { if (a) g.inactive = { ...v.varsayilan }; else delete g.inactive; etkisizCiz(); }),
      ...(g.inactive ? [form(g.inactive, () => {})] : []));
    etkisizCiz();
    p.govde.append(el("div", "baslik-alt", "Hangi pencere"), olcutler, giris, el("div", "baslik-alt", "Görünüm"), form(g, () => {}), etkisiz);
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme("Kaydet", "onay", () => { if (giris.value.trim()) p.kapat(true); else giris.focus(); }));
    if (!(await p.bitti)) return;
    if (eski) delete kurallar[olcut][ad];
    kurallar[o][giris.value.trim()] = g;
    await yaz(); ciz();
  }

  function kurallar(anahtar) {
    const d = el("div"), r = v.ayar[anahtar].rules;
    for (const { k: o, ad: oAd } of v.olcutler) for (const ad of Object.keys(r[o])) {
      const s = el("div", "satir");
      s.append(el("span", "ad", ad), el("span", "bilgi", oAd + " · " + v.turler.find(t => t.k === r[o][ad].accent).ad),
        dugme("✎", "kucuk", () => kuralPenceresi(anahtar, o, ad)),
        dugme("Sil", "kucuk tehlike", async () => { delete r[o][ad]; await yaz(); ciz(); }));
      d.append(s);
    }
    d.append(dugme("＋  Kural ekle", "kucuk tam ust-bosluk", () => kuralPenceresi(anahtar)));
    return d;
  }

  function durumKarti([anahtar, ad]) {
    const g = v.ayar[anahtar], govde = el("div"), k = kart(ad);
    const icerik = () => {
      govde.replaceChildren();
      if (anahtar !== "desktop_appearance" && !g.enabled) return;
      govde.append(form(g, yaz));
      if (v.kuralli.includes(anahtar)) govde.append(el("div", "baslik-alt", "Programa özel kurallar"), kurallar(anahtar));
    };
    if (anahtar !== "desktop_appearance") k.append(onayKutusu("Bu durumda görünüm değişsin", g.enabled, a => { g.enabled = a; icerik(); yaz(); }));
    k.append(govde);
    icerik();
    return k;
  }

  function yoksayilanlar() {
    const d = el("div"), y = v.ayar.ignored_windows;
    for (const { k: o, ad } of v.olcutler) {
      const alan = el("textarea");
      alan.value = y[o].join("\n"); alan.setAttribute("aria-label", ad);
      alan.addEventListener("change", () => { y[o] = alan.value.split("\n").map(x => x.trim()).filter(Boolean); yaz(); });
      const s = el("div");
      s.append(el("b", null, ad), alan);
      d.append(s);
    }
    d.className = "gc-uc";
    return d;
  }

  function gelismis() {
    const a = v.ayar, secim = (etiket, liste, deger, degis) => {
      const s = el("label", "satir"), x = el("select");
      for (const [k, ad] of liste) { const o = el("option", null, ad); o.value = k; x.append(o); }
      x.value = deger;
      x.addEventListener("change", () => { degis(x.value); yaz(); });
      s.append(el("span", "ad", etiket), x);
      return s;
    };
    const kutu = (k, yazi) => onayKutusu(yazi, a[k], x => { a[k] = x; yaz(); });
    const diller = [["", "Windows'un dili"], ["tr", "Türkçe"], ["en", "İngilizce"], ["de", "Almanca"], ["fr", "Fransızca"], ["es", "İspanyolca"], ["it", "İtalyanca"], ["ru", "Rusça"]];
    if (a.language && !diller.some(([k]) => k === a.language)) diller.push([a.language, a.language]);
    const KAYIT = { trace: "En ayrıntılı", debug: "Ayrıntılı", info: "Bilgi", warn: "Uyarı", err: "Hata", critical: "Yalnızca çökme", off: "Kapalı" };
    const d = el("div", "gc-form");
    d.append(kutu("hide_tray", "TranslucentTB'nin saat yanındaki simgesini gizle"),
      kutu("use_xaml_context_menu", "Simge menüsü Windows 11 görünümünde olsun"),
      kutu("disable_saving", "TranslucentTB kendi menüsünden yapılan değişiklikleri dosyaya yazmasın"),
      secim("Menü dili", diller, a.language || "", x => { a.language = x; }),
      secim("Kayıt (log) düzeyi", v.kayitlar.map(k => [k, KAYIT[k]]), a.verbosity || "warn", x => { a.verbosity = x; }));
    return d;
  }

  function ciz() {
    const calis = async ac => { kok.querySelectorAll(".gc-ust .dugme").forEach(b => { b.disabled = true; }); const r = await py("gorev_calistir", ac); hataVarsa(r); await tazele(); };
    const ust = el("div", "dizi gc-ust");
    if (!v.kurulu) ust.append(dugme("Microsoft Store'da aç ve kur", "ana", () => py("gorev_magaza")), dugme("⟳  Kurdum, yenile", "", tazele));
    else {
      ust.append(v.acik ? dugme("⏻  Kapat", "tehlike", () => calis(false)) : dugme("▶  Aç", "ana", () => calis(true)));
      if (v.ayar) ust.append(dugme("⟲  İlk hâline dön", "", async () => { v.ayar = structuredClone(ilk); await yaz(); ciz(); }));
      else ust.append(dugme("⟳  Yenile", "", tazele));
    }
    const bas = kart("Windows görev çubuğu",
      aciklama("Görev çubuğunu saydam, bulanık ya da istediğin renkte yapar. Windows 11'de bunu TranslucentTB adlı ücretsiz program yapar; RGB Studio onu buradan yönetir. Değişiklikler hemen uygulanır."),
      el("p", v.acik ? "iyi" : "uyari", !v.kurulu ? "TranslucentTB kurulu değil." : v.acik ? "● Çalışıyor" : "● Kapalı: ayarlar açılınca uygulanır."), ust);
    if (v.hata) bas.append(el("p", "kotu", v.hata));
    if (v.kurulu) bas.append(onayKutusu("RGB Studio açılınca bunu da aç", v.otomatik, a => py("ayar", "ttb_auto", a)));
    if (v.kurulu && !v.ayar && !v.hata) bas.append(aciklama("Ayarları görmek için TranslucentTB'yi bir kez aç, sonra Yenile'ye bas."));
    const parca = [bas];
    if (v.ayar) {
      const izgara = el("div", "gc-izgara");
      izgara.append(...v.durumlar.map(durumKarti));
      parca.push(izgara, kart("Yok sayılan pencereler", aciklama("Bu pencereler açıkken ya da ekranı kaplarken görev çubuğu değişmez. Her satıra bir tane yaz."), yoksayilanlar()),
        kart("TranslucentTB'nin kendi ayarları", gelismis()));
    }
    kok.replaceChildren(...parca);
  }

  return { ac(sayfa) { kok = sayfa.querySelector("#gc-govde"); ilk = null; tazele(); } };
})();
