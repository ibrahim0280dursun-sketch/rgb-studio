// Görev çubuğu sayfası: Windows görev çubuğunun görünümü (TranslucentTB'nin bütün ayarları tek sayfada).
// Her değişiklik hemen yazılır ve uygulanır; "İlk hâline dön" sayfayı açtığın andaki ayarı geri yükler.
// Python: Kopru.gorev, gorev_yaz, gorev_calistir, gorev_belge (studio/gorev_cubugu.py)
"use strict";

sayfalar.gorev = (() => {
  let kok = null, v = null, ilk = null;       // v: Python'daki durum; v.ayar: TranslucentTB'nin settings.json'ı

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

  const icerik = anahtar => [form(v.ayar[anahtar], yaz),
    ...(v.kuralli.includes(anahtar) ? [el("div", "baslik-alt", "Programa özel kurallar"), kurallar(anahtar)] : [])];
  // Masaüstü dışındaki durumlar tek listede; işaretlenenin ayarları satırın altında açılır
  function durumSatiri([anahtar, ad]) {
    const g = v.ayar[anahtar], s = el("div", "satir dik gc-durum"), bas = el("label", "bas"), bilgi = el("span", "bilgi"), t = el("input"), govde = el("div");
    const ciz = () => { bilgi.textContent = g.enabled ? "" : "Masaüstü ile aynı"; govde.replaceChildren(...(g.enabled ? icerik(anahtar) : [])); };
    t.type = "checkbox"; t.className = "kutu-buyuk"; t.checked = g.enabled;
    t.addEventListener("change", () => { g.enabled = t.checked; ciz(); yaz(); });
    bas.append(el("span", "ad", ad), bilgi, t);
    s.append(bas, govde);
    ciz();
    return s;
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

  function ciz() {
    const calis = async ac => { kok.querySelectorAll(".gc-ust .dugme").forEach(b => { b.disabled = true; }); const r = await py("gorev_calistir", ac); hataVarsa(r); await tazele(); };
    const ust = el("div", "dizi gc-ust");
    ust.append(v.acik ? dugme("⏻  Kapat", "tehlike", () => calis(false)) : dugme("▶  Aç", "ana", () => calis(true)));
    if (v.ayar) ust.append(dugme("⟲  İlk hâline dön", "", async () => { v.ayar = structuredClone(ilk); await yaz(); ciz(); }));
    else ust.append(dugme("⟳  Yenile", "", tazele));
    const bas = kart("Windows görev çubuğu",
      ipucu("Görev çubuğunu saydam, bulanık ya da istediğin renkte yapar. RGB Studio ile birlikte açılıp kapanır; ayrıca bir şey kurman gerekmez. Değişiklikler hemen uygulanır."),
      el("p", v.acik ? "iyi" : "uyari", v.acik ? "● Açık" : "● Kapalı: ayarlar açılınca uygulanır."), ust);
    if (v.uyum) bas.append(aciklama("Renkler şu an renk uyumundan geliyor (Tema sayfası). Burada seçtiğin renk, uyum kapanınca kullanılır. Saydamlık şimdi de geçerlidir; tam saydamsa uyum açıkken hafif renk verilir."));
    if (v.hata) bas.append(el("p", "kotu", v.hata));
    const parca = [bas];
    if (v.ayar) {
      const izgara = el("div", "gc-izgara");
      const [masaustu, ...durumlar] = v.durumlar;
      izgara.append(kart(masaustu[1], ...icerik(masaustu[0])), kart("Duruma göre görünüm",
        ipucu("İşaretlediğin durumda görev çubuğu başka görünür; ayarları satırın altında açılır."), ...durumlar.map(durumSatiri)));
      parca.push(izgara, kart("Yok sayılan pencereler", ipucu("Bu pencereler açıkken ya da ekranı kaplarken görev çubuğu değişmez. Her satıra bir tane yaz."), yoksayilanlar()));
    }
    const belge = el("div", "dizi gc-ust");
    belge.append(dugme("Lisans metni", "", () => py("gorev_belge", "lisans")), dugme("Kaynak kodu", "", () => py("gorev_belge", "kaynak")));
    parca.push(kart("Lisans", ipucu(`Görev çubuğunu TranslucentTB ${v.surum} değiştirir: ayrı, açık kaynaklı bir programdır, RGB Studio ile değiştirilmeden dağıtılır (GNU GPL v3).`), belge));
    kok.replaceChildren(...parca);
  }

  return { ac(sayfa) { kok = sayfa.querySelector("#gc-govde"); ilk = null; tazele(); } };
})();
