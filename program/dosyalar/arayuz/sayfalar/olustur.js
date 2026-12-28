// Işıklar > Oluştur sekmesi (Efekt Atölyesi): katmanlı efekt düzenleyici. isiklar.js kurar: olusturSekmesi({ v, ciz, bitti }).
// Her değişiklik cihazlarda hemen denenir (Kopru.atolye_dene) ama Kaydet'e basılana kadar saklanmaz. Tarifin biçimi: studio/tarif.py.
"use strict";

function olusturSekmesi(sayfa) {
  let B = null, hata = "";                // py("atolye_bilgi"): desenler, karışımlar, paletler, şablonlar
  let kapsamlar = [];
  let acik = false;                       // sekme görünüyor: efekt cihazlarda deneniyor
  let E = null, taban = "", son = "";     // düzenlenen efekt {ad, id, sec, katman, adim}; son kaydedilen ve geçmişe son yazılan hâli
  let once = [], sonra = [], no = 1, durum = "";
  const kopya = o => JSON.parse(JSON.stringify(o)), baslik = t => el("div", "baslik-alt", t);
  const desen = k => B.desenler.find(d => d.k === k) || { k, ad: B.ses_adi, not: "Şarkı modları kapalı olduğu için bu katman yanmaz.", ayar: [], boyut: "", bas: {} };
  const secili = () => E.katman.find(k => k.id === E.sec) || E.katman.at(-1);
  const enAlt = () => E.katman.find(k => k.acik);

  // sayfadaki biçim (katmanların kimliği var, üstteki ışık listenin sonunda) <-> tarif (adımlar katmanı sıra numarasıyla bilir)
  const ac_ = (ad, t, id) => {
    const katman = t.katmanlar.map(k => ({ ...kopya(k), id: no++ }));
    return { ad, id: id || null, sec: katman.at(-1).id, katman, adim: t.adimlar.map(a => ({ ...a, katman: a.katman.map(i => katman[i].id) })) };
  };
  const tarif = () => ({ surum: 1, katmanlar: E.katman.map(({ id, ...k }) => k),
    adimlar: E.adim.map(a => ({ ...a, katman: a.katman.map(id => E.katman.findIndex(k => k.id === id)) })) });
  const icerik = e => JSON.stringify([e.ad, e.katman, e.adim]);

  // ---- cihazlarda deneme: sıradaki istek öncekini bekler, arada kalanlar atlanır ----
  const YOK = Symbol();
  let bekleyen = YOK, zincir = Promise.resolve();
  function dene(t = tarif()) {
    if (!acik && t) return zincir;
    bekleyen = [t, E && E.id];
    return zincir = zincir.then(async () => {
      if (bekleyen === YOK) return;
      const b = bekleyen;
      bekleyen = YOK;
      await py("atolye_dene", ...b);
    }).catch(() => {});
  }

  function isle() {                       // değişikliği geçmişe yazar
    const s = JSON.stringify(E);
    if (s === son) return;
    once.push(son);
    if (once.length > 80) once.shift();
    sonra = []; son = s; durum = "";
  }
  const degis = () => { isle(); dene(); sayfa.ciz(); };
  function gez(a, b) {
    if (!a.length) return;
    b.push(son); son = a.pop(); E = JSON.parse(son); durum = "";
    dene(); sayfa.ciz();
  }
  function baslat(ad, t, id) {            // başka efekti açar; Geri al öncekini getirir
    E = ac_(ad, t, id);
    taban = JSON.stringify(E);
    degis();
  }

  async function hazirla() {
    if (!B) {
      const b = await py("atolye_bilgi");
      if (b.hata) { hata = b.hata; return; }
      B = b;
    } else B = await py("atolye_bilgi");  // Şarkı modları bu arada açılıp kapanmış olabilir
    kapsamlar = await py("atolye_kapsamlar");
    if (!E) { E = ac_(B.sablonlar[0].ad, B.sablonlar[0].tarif); taban = son = JSON.stringify(E); }
  }

  // ---- pencereler ----
  async function sablonSec() {
    const p = pencereAc("Şablondan başla"), l = el("div", "modlar");
    for (const s of B.sablonlar) {
      const d = el("button", "mod"), n = s.tarif.adimlar.length;
      d.append(el("span", "ad", s.ad), el("span", "rozet-yazi", `${s.tarif.katmanlar.length} katman` + (n ? ` · ${n} adım` : "")));
      d.addEventListener("click", () => p.kapat(s));
      l.append(d);
    }
    p.govde.append(l);
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)));
    const s = await p.bitti;
    if (s) baslat(s.ad, s.tarif);
  }
  // Yazı isteyen pencere: komut(yazı) -> {ad, tarif} ya da {hata}; hata pencerede görünür, yazılan durur
  async function yazidan(ad, aciklama_, ornek, komut, evet) {
    const p = pencereAc(ad, true), y = el("textarea"), h = el("p", "kotu");
    y.placeholder = ornek; y.setAttribute("aria-label", ad); h.setAttribute("role", "alert");
    p.govde.append(el("p", "aciklama", aciklama_), y, h);
    p.alt.append(dugme("Vazgeç", "tehlike", () => p.kapat(null)), dugme(evet, "onay", async () => {
      const r = await py(komut, y.value);
      if (r.hata) h.textContent = r.hata; else p.kapat(r);
    }));
    y.focus();
    const r = await p.bitti;
    if (r) baslat(r.ad, r.tarif);
  }
  async function kodGoster() {
    const kod = await py("atolye_kod", E.ad, tarif()), p = pencereAc("Paylaşım kodu", true), y = el("textarea");
    y.value = kod; y.readOnly = true; y.setAttribute("aria-label", "Paylaşım kodu");
    p.govde.append(el("p", "aciklama", "Arkadaşın bu kodu Işıklar > Oluştur > Koddan aç ile kendi programına ekler. Gruplar bu bilgisayara özeldir, koda girmez."), y);
    const k = dugme("Kodu kopyala", "onay", () => { y.select(); if (document.execCommand("copy")) k.textContent = "Kopyalandı"; });
    p.alt.append(dugme("Kapat", "", () => p.kapat(null)), k);
  }

  // ---- parçalar ----
  // Eşit seçenekler; öğenin "not"u üzerine gelince görünür. sutun verilmezse panele göre üç - beş sütun
  function secim(liste, etkin, tikla, sutun) {
    const d = secenekler(liste, null, tikla, "kucuk");
    [...d.children].forEach((b, i) => {
      const e = etkin(liste[i].k);
      b.classList.toggle("secili", e);
      b.setAttribute("aria-pressed", e);
      if (liste[i].not) b.title = liste[i].not;
    });
    if (!sutun) return doldur(d, 88, 3, 5);
    d.style.setProperty("--n", sutun);
    return d;
  }
  const surgu = (L, alan, ad) => kaydirici(ad, 0, 100, L[alan], x => "%" + x, x => { L[alan] = x; dene(); }, () => { isle(); sayfa.ciz(); });

  function katmanListesi() {
    const kok = el("ol", "katmanlar"), alt = enAlt();
    const satirlar = [...E.katman].reverse();
    satirlar.forEach((k, r) => {
      const li = el("li", (k.id === E.sec ? "secili " : "") + (k.acik ? "" : "gizli")), ad = desen(k.desen).ad;
      const tut = dugme("⠿", "tut"), sec = el("button", "sec"), goz = dugme(k.acik ? "👁" : "–", ""), sil = dugme("✕", "tehlike");
      const serit = el("i", "serit");
      serit.style.background = k.renkler.length > 1 && k.desen !== "duz" ? `linear-gradient(90deg, ${k.renkler.join()})` : k.renkler[0];
      sec.append(el("b", null, `${E.katman.length - r}. ${ad}`), el("small", null, `${k === alt ? "En altta" : B.karisimlar.find(x => x.k === k.karisim).ad} · %${k.opaklik}` + (k.kapsam.length ? " · " + kapsamAdi(k) : "")), serit);
      tut.id = "kt-tut-" + k.id; sec.id = "kt-sec-" + k.id; goz.id = "kt-goz-" + k.id;
      sec.setAttribute("aria-pressed", k.id === E.sec);
      for (const [b, t] of [[tut, `${ad} katmanını taşı: sürükle ya da yukarı / aşağı ok`], [goz, `${ad} katmanını ${k.acik ? "gizle" : "göster"}`], [sil, `${ad} katmanını sil`]]) { b.title = t; b.setAttribute("aria-label", t); }
      sec.addEventListener("click", () => { E.sec = k.id; son = JSON.stringify(E); sayfa.ciz(); });
      goz.addEventListener("click", () => { k.acik = !k.acik; degis(); });
      sil.disabled = E.katman.length < 2;
      sil.addEventListener("click", () => {
        const i = E.katman.indexOf(k);
        E.katman.splice(i, 1);
        E.adim.forEach(a => { a.katman = a.katman.filter(x => x !== k.id); });
        if (E.sec === k.id) E.sec = E.katman[Math.max(0, i - 1)].id;
        degis();
      });
      tut.addEventListener("keydown", e => {
        const j = r + ({ ArrowUp: -1, ArrowDown: 1 }[e.key] || 0);
        if (j === r || j < 0 || j >= satirlar.length) return;
        e.preventDefault(); tasi(r, j);
      });
      li.append(tut, sec, goz, sil);
      li.addEventListener("pointerdown", e => { if (!e.button && e.target.closest(".tut, .sec")) surukle(e, kok, li, r); });
      kok.append(li);
    });
    return kok;
  }
  function tasi(i, j) {                   // liste terstir: ilk satır en üstteki katman
    const n = E.katman.length - 1, k = E.katman.splice(n - i, 1)[0];
    E.katman.splice(n - j, 0, k);
    E.sec = k.id;
    degis();
  }
  // Katmanı sürükleyerek sıralama: ötekiler yer açar, bırakınca sıra değişir
  function surukle(e, kok, li, i) {
    const lis = [...kok.children], y0 = e.clientY, boy = lis.length > 1 ? lis[1].offsetTop - lis[0].offsetTop : 0;
    let j = i, basladi = false;
    const oyna = o => {
      const dy = o.clientY - y0;
      if (!basladi && (Math.abs(dy) < 5 || !boy)) return;
      basladi = true;
      li.classList.add("suruklenen");
      j = Math.max(0, Math.min(lis.length - 1, i + Math.round(dy / boy)));
      li.style.transform = `translateY(${Math.max(-i * boy, Math.min((lis.length - 1 - i) * boy, dy))}px)`;
      lis.forEach((l, n) => { if (l !== li) l.style.transform = n > i && n <= j ? `translateY(${-boy}px)` : n < i && n >= j ? `translateY(${boy}px)` : ""; });
    };
    const bitir = o => {
      removeEventListener("pointermove", oyna); removeEventListener("pointerup", bitir); removeEventListener("pointercancel", bitir);
      if (!basladi) return;
      const yut = t => t.stopPropagation();             // bırakınca oluşan tıklama katmanı seçmesin
      addEventListener("click", yut, true);
      setTimeout(() => { removeEventListener("click", yut, true); if (o.type === "pointerup" && j !== i) tasi(i, j); else sayfa.ciz(); });
    };
    addEventListener("pointermove", oyna); addEventListener("pointerup", bitir); addEventListener("pointercancel", bitir);
  }

  const kapsamAdi = k => k.kapsam.map(x => kapsamlar.find(o => o.k === x)?.ad || "bulunmayan yer").join(", ");

  function katmanAyari() {
    const L = secili(), d = desen(L.desen), tek = L.desen === "duz", cikti = [];
    cikti.push(baslik("Desen: " + d.ad), ipucu("Işığın nasıl hareket edeceğini belirler. Ne yaptığını görmek için bir desenin üzerine gel.\n\n" + d.ad + ": " + d.not),
      secim(B.desenler, k => k === L.desen, k => {
        if (k === L.desen) return;
        if (L.yon && L.yon === d.bas.yon) L.yon = null;          // önceki desenin kendi yönü yenisine kalmasın
        Object.assign(L, { desen: k }, kopya(desen(k).bas));
        degis();
      }));

    const renkler = (tek ? L.renkler.slice(0, 1) : L.renkler).map(rgb => ({ rgb, on: true }));
    const yaz = l => l.map(r => r.rgb);
    cikti.push(baslik("Renkler"), ipucu("Renge tıkla, seçerken cihazlarda gör, Tamam ile onayla. Üzerine gelince çıkan çarpı yalnızca o rengi siler; sürükleyerek sıralanır. En çok 6 renk."),
      renkListesi(renkler, l => { L.renkler = yaz(l); degis(); }, { tik: false, sor: true, azami: tek ? 1 : 6,
        canli: l => { const t = tarif(); if (l) t.katmanlar[E.katman.indexOf(L)].renkler = yaz(l); dene(t); } }));
    if (!tek) {
      const p = el("div", "dizi esit paletler");
      p.style.setProperty("--n", B.paletler.length);
      for (const x of B.paletler) {
        const b = dugme("", "kucuk", () => { L.renkler = [...x.renkler]; degis(); });
        b.style.background = `linear-gradient(90deg, ${x.renkler.join()})`;
        b.title = x.ad; b.setAttribute("aria-label", x.ad + " paleti");
        p.append(b);
      }
      cikti.push(baslik("Hazır paletler"), p);
    }

    cikti.push(baslik("Ayarlar"), ipucu("Yalnızca seçili katmanı değiştirir. Opaklık katmanın ne kadar güçlü göründüğüdür." + (d.ayar.includes("fark") ? " Başlangıç hareketi ileri kaydırır: aynı desenden iki katmanı birbirinden ayırmaya yarar." : "")));
    if (d.ayar.includes("hiz")) cikti.push(surgu(L, "hiz", "Hız"));
    if (d.ayar.includes("boyut")) cikti.push(surgu(L, "boyut", d.boyut));
    cikti.push(surgu(L, "opaklik", "Opaklık"));
    if (d.ayar.includes("fark")) cikti.push(surgu(L, "fark", "Başlangıç"));

    if (d.ayar.includes("yon")) cikti.push(baslik("Bu katmanın yönü"), ipucu("Cihaz yönü seçiliyken katman, Yerleşim sekmesinde seçtiğin yönde akar. Bir yön seçersen yalnızca bu katman bütün cihazlarda o yönde akar."),
      dugme("Cihaz yönü", "kucuk tam" + (L.yon ? "" : " secili"), () => { L.yon = null; degis(); }),
      Object.assign(secim(B.yonler.map(k => ({ k, ad: k })), k => k === L.yon, k => { L.yon = k; degis(); }, 2), { className: "dizi esit ust-bosluk" }));

    cikti.push(baslik("Nerede yansın"), ipucu("Katman yalnızca seçtiğin cihaz türlerinde ya da gruplarda yanar; birden fazla seçebilirsin. Örnek: dalga her yerde, parıltı yalnızca klavyede."),
      secim([{ k: "", ad: "Hepsi" }, ...kapsamlar], k => k ? L.kapsam.includes(k) : !L.kapsam.length, k => {
        L.kapsam = !k ? [] : L.kapsam.includes(k) ? L.kapsam.filter(x => x !== k) : [...L.kapsam, k];
        degis();
      }));

    cikti.push(baslik("Alttaki katmanlarla karışım"), ipucu("Bu katmanın ışığı, altındaki katmanların ışığıyla nasıl birleşsin?\n\n" + B.karisimlar.map(k => k.ad + ": " + k.not).join("\n")),
      L === enAlt() ? el("p", "aciklama", "Bu katman en altta, karışacağı bir katman yok. Karışım için onu listede yukarı sürükle.")
        : secim(B.karisimlar, k => k === L.karisim, k => { L.karisim = k; degis(); }));
    return cikti;
  }

  function adimlar() {
    const cikti = [baslik("Zaman adımları"), ipucu("Efekt zamanla değişsin istersen adımlara böl: her adımda hangi katmanların yanacağını, adımın süresini ve sonrakine geçişi seçersin. Son adımdan sonra başa döner. Adım yoksa bütün katmanlar hep yanar.")];
    const sn = x => (x / 2).toLocaleString("tr") + " sn";
    E.adim.forEach((a, i) => {
      const s = el("div", "satir dik"), bas = el("div", "bas"), sil = dugme("✕", "kucuk tehlike kare-dugme", () => {
        E.adim.splice(i, 1);
        if (E.adim.length < 2) E.adim = [];
        degis();
      });
      sil.title = `${i + 1}. adımı sil`; sil.setAttribute("aria-label", sil.title);
      bas.append(el("b", "ad", `${i + 1}. adım`), sil);
      s.append(bas, secim(E.katman.map((k, n) => ({ k: k.id, ad: `${n + 1}. ${desen(k.desen).ad}` })), k => a.katman.includes(k), k => {
        a.katman = a.katman.includes(k) ? a.katman.filter(x => x !== k) : [...a.katman, k];
        degis();
      }, 2),
        kaydirici("Süre", B.sure[0] * 2, B.sure[1] * 2, a.sure * 2, sn, x => { a.sure = x / 2; }, degis),
        kaydirici("Geçiş", B.gecis[0] * 2, B.gecis[1] * 2, a.gecis * 2, x => x ? sn(x) : "Ani", x => { a.gecis = x / 2; }, degis));
      cikti.push(s);
    });
    const ekle = dugme(E.adim.length ? "＋  Adım ekle" : "＋  Adımlara böl", "tam", () => {
      const yeni = () => ({ sure: 5, gecis: 1, katman: E.katman.map(k => k.id) });
      if (!E.adim.length) E.adim.push(yeni());
      E.adim.push(yeni());
      degis();
    });
    ekle.disabled = E.adim.length >= 6;
    cikti.push(ekle);
    return cikti;
  }

  function katmanEkle(k, sira) {
    E.katman.splice(sira, 0, k);
    E.adim.forEach(a => a.katman.push(k.id));
    E.sec = k.id;
    degis();
  }

  function ciz() {
    if (hata) return [el("p", "aciklama", hata)];
    if (!B || !E) return [el("p", "aciklama", "Yükleniyor…")];
    const v = sayfa.v(), n = v.secili.length, dolu = E.katman.length >= B.azami;
    const ad = el("input");
    ad.type = "text"; ad.id = "kt-ad"; ad.maxLength = 40; ad.value = E.ad; ad.setAttribute("aria-label", "Efektin adı");
    ad.addEventListener("input", () => { E.ad = ad.value; });
    ad.addEventListener("change", () => { isle(); sayfa.ciz(); });
    const basla = el("div", "dizi iki"), islem = el("div", "dizi iki ust-bosluk"), alt = el("div", "olustur-alt"), dizi = el("div", "dizi esit");
    basla.append(dugme("Boş efekt", "kucuk", () => baslat("Yeni efekt", { katmanlar: [{ desen: "duz", renkler: ["#8B5CF6"], hiz: 50, boyut: 50, opaklik: 100, fark: 0, yon: null, karisim: "ustune", acik: true, kapsam: [] }], adimlar: [] })),
      dugme("Şablondan", "kucuk", sablonSec),
      dugme("Yazıyla tarif et", "kucuk", () => yazidan("Yazıyla tarif et", "İstediğin ışığı yaz, katmanlar kendiliğinden kurulsun. Renk, desen, hız, yön ve cihaz adlarını anlar; katmanları virgülle ya da “üstünde” diyerek ayır. İnternet gerekmez.", "mor ve mavi yavaş dalga, üstünde beyaz parıltı", "atolye_yazidan", "Kur")),
      dugme("Koddan aç", "kucuk", () => yazidan("Koddan aç", "Sana gönderilen paylaşım kodunu yapıştır. Beğenirsen Kaydet ile Modlarım'a eklersin.", "RGBSTUDIO-EFEKT:…", "atolye_koddan", "Aç")));
    const ekle = dugme(dolu ? `En çok ${B.azami} katman` : "＋  Katman ekle", "", () => katmanEkle({ desen: "parilti", renkler: ["#FFFFFF"], hiz: 50, boyut: 22, opaklik: 100, fark: 0, yon: null, karisim: "ekle", acik: true, kapsam: [], id: no++ }, E.katman.length));
    const cogalt = dugme("Katmanı çoğalt", "", () => katmanEkle({ ...kopya(secili()), id: no++ }, E.katman.indexOf(secili()) + 1));
    ekle.disabled = cogalt.disabled = dolu;
    islem.append(ekle, cogalt);
    const geri = dugme("Geri al", "kucuk", () => gez(once, sonra)), ileri = dugme("Yinele", "kucuk", () => gez(sonra, once));
    geri.disabled = !once.length; ileri.disabled = !sonra.length;
    geri.title = "Ctrl+Z"; ileri.title = "Ctrl+Y";
    dizi.append(geri, ileri, dugme("Vazgeç", "kucuk tehlike", vazgec), dugme("Kaydet", "kucuk onay", kaydet));
    dizi.style.setProperty("--n", 4);
    const bilgi_ = el("p", "aciklama", durum || (icerik(E) === icerik(JSON.parse(taban)) ? "" : "Kaydedilmedi: cihazlarda deneniyor."));
    bilgi_.setAttribute("role", "status"); bilgi_.hidden = !bilgi_.textContent;
    alt.append(bilgi_, dizi);
    return [
      el("p", "aciklama", (n ? `Yalnızca seçili ${n} cihazda deniyorsun.` : "Bütün cihazlarda deniyorsun. Belirli cihazlarda denemek için sahnede onlara tıkla.")
        + (!n && v.ozel ? `  Kendi modu olan cihaz: ${v.ozel}.` : "")),
      baslik("Yeni efekt"), basla,
      baslik("Efektin adı"), ad,
      baslik("Katmanlar"), ipucu("Efekt, üst üste konan ışık katmanlarından oluşur. Listede üstte duran, ışıkta da üsttedir. Sırayı değiştirmek için katmanı sürükle. Göz gizler, çarpı siler; yanlışlıkla silersen Geri al getirir."),
      katmanListesi(), islem, ...katmanAyari(), ...adimlar(),
      baslik("Paylaş"), dugme("Paylaşım kodunu göster", "tam", kodGoster), alt];
  }

  async function kaydet() {
    isle();
    await dene();
    const r = await py("atolye_kaydet", E.id, E.ad, tarif());
    E.id = r.kayit.id; E.ad = r.kayit.ad;
    taban = son = JSON.stringify(E);
    durum = `“${E.ad}” Modlarım'a kaydedildi ve çalışıyor.`;
    sayfa.ciz(r);
  }
  function vazgec() {                     // son kaydedilen hâline döner, cihazlar eski moduna geçer
    E = JSON.parse(taban);
    isle();
    sayfa.bitti();
  }

  return {
    ciz,
    async gir() { acik = true; await hazirla(); if (acik && E) { dene(); sayfa.ciz(); } },
    birak() { if (acik) { acik = false; if (B) dene(null); } },
    // seçili katmanlı modu düzenlemeye açar (değilse false)
    async duzenle() {
      const m = await py("atolye_ac");
      if (!m) return false;
      await hazirla();
      if (E && E.id !== m.id) { E = ac_(m.ad, m.tarif, m.id); taban = JSON.stringify(E); isle(); }
      return true;
    },
    silindi() { if (E && !sayfa.v().bolumler.some(b => b.modlar.some(m => m.k === "c:" + E.id))) E.id = null; },
    tus(e) {
      const k = e.key.toLowerCase();
      if (!acik || !E || !e.ctrlKey || (k !== "z" && k !== "y")) return;
      e.preventDefault();
      if (k === "y" || e.shiftKey) gez(sonra, once); else gez(once, sonra);
    },
  };
}
