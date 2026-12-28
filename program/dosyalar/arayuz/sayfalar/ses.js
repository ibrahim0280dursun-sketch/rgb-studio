// Ses sayfası: ses çıkışlarının öncelik sırası, gizleme, otomatik geçiş, ekolayzır, uygulama sesleri. Python tarafı: Kopru.ses*, eq*
"use strict";

sayfalar.ses = (() => {
  const HAL = { current: "●  Şu an kullanılan", together: "●  Birlikte çalıyor", failed: "Açılamadı, yeniden deneniyor", missing: "Bağlı değil", off: "Kapalı", ready: "Hazır" };

  function tekTek(gonder) {                               // sürüklerken aynı anda tek istek; son değer kaçmaz
    let bekleyen = null, suren = null;
    return x => {
      bekleyen = x;
      return suren ??= (async () => {
        while (bekleyen !== null) { const d = bekleyen; bekleyen = null; await gonder(d); }
        suren = null;
      })();
    };
  }

  function ciz(v) {
    const liste = document.getElementById("ses-liste"), gizli = document.getElementById("ses-gizli");
    if (!liste) return;                                   // sayfa değişmiş
    liste.replaceChildren();
    if (v === null) {                                     // cihazlar henüz okunmadı
      liste.append(el("div", "bos", "Ses cihazları okunuyor…"));
      return;
    }
    document.getElementById("ses-otomatik").checked = v.otomatik;
    const mik = document.getElementById("ses-mikrofon");
    mik.checked = v.mikrofon; mik.disabled = !v.otomatik;      // yalnızca otomatik geçişle çalışır
    eqIs("eq");
    document.getElementById("ses-pil").replaceChildren(secenekler([{ k: 0, ad: "Kapalı" }, ...[10, 25, 50].map(k => ({ k, ad: "%" + k }))], v.pil_uyari, async k => ciz(await py("pil_uyari", k))));
    v.shown.forEach((d, i) => {
      const s = el("div", "satir"), cal = dugme("Çal", "kucuk" + (d.birlikte ? " secili" : ""), async () => {
        const y = await py("ses_birlikte", d.id, !d.birlikte);
        if (!hataVarsa(y)) ciz(y);
      });
      cal.disabled = !d.eklenir;
      cal.setAttribute("aria-pressed", d.birlikte); cal.setAttribute("aria-label", d.name + " çalsın");
      s.append(el("span", "sira", (i + 1) + "."),
               el("span", "ad" + (d.active ? "" : " soluk"), d.name),
               el("span", "hal" + (["current", "together"].includes(d.state) ? " kullanilan" : d.state === "ready" ? "" : " soluk"), HAL[d.state]),
               ...(d.pil ? [el("span", "bilgi", "🔋 " + d.pil)] : []),
               cal,
               dugme("▲", "kucuk", async () => ciz(await py("ses_tasi", d.id, -1))),
               dugme("▼", "kucuk", async () => ciz(await py("ses_tasi", d.id, 1))),
               dugme("Gizle", "kucuk", async () => ciz(await py("ses_gizle", d.id, true))));
      liste.append(s);
    });
    if (!v.shown.length) liste.append(el("div", "bos", "Listede cihaz yok."));
    gizliPanel(gizli, "ses", "Gizlenen cihazlar", v.hidden.map(d => ({ id: d.id, ad: d.name })),
      async idler => { let r; for (const id of idler) r = await py("ses_gizle", id, false); ciz(r); },
      "Gizlenen cihaz yok. Gizlenen cihaza otomatik geçilmez.");
  }

  // ---- ekolayzır: kart bir kez kurulur, sonra yerinde yazılır (odak kaybolmaz) ----
  let eqBekle = "", eqSon = null, eqKart = null, eqSecim = "", eqNo = 0, eqSira = Promise.resolve();      // eqSecim: son tıklanan ayar, aynı bantlı iki ayardan hangisi
  const EQ_YANITSIZ = "Ekolayzır yanıt vermedi";
  async function eqCagir(...a) {
    try { return await py(...a); } catch (e) { console.error(e); return { hata: EQ_YANITSIZ + ": " + (e.message || e) }; }
  }
  // Köprü her çağrıyı ayrı iş parçacığında çalıştırır: eq* çağrıları sırayla gider; arkasından yenisi istendiyse yanıt yazılmaz
  function eqIs(ad, ...a) {
    const no = ++eqNo;
    return eqSira = eqSira.then(async () => {
      let v = await eqCagir(ad, ...a);
      if (v?.acik === undefined && ad !== "eq") { hataVarsa(v); v = await eqCagir("eq"); }      // işlem olmadı: gerçek duruma dön
      const okundu = v?.acik !== undefined;
      if (okundu) eqSon = v;
      if (no !== eqNo) return;
      if (okundu || eqSon) eqYaz(okundu ? v : { ...eqSon, yazi: v?.hata || EQ_YANITSIZ, sorun: true });      // okunamadı: son bilinen durum ve nedeni
      else document.getElementById("ses-eq")?.replaceChildren(el("div", "kotu", v?.hata || EQ_YANITSIZ));
    }).catch(e => console.error(e));                      // bir hata sonraki çağrıları durdurmasın
  }
  // hedef: bantları ekranda duran çıkış; ses bu arada başkasına geçtiyse (kulaklık açıldı) köprü yazmaz, güncel durumu verir
  const eqGonder = tekTek(a => eqIs("eq_bant", ...a));
  const eqBant = () => eqKart.bantlar.map(k => +k.giris.value);
  const eqGucGonder = tekTek(a => eqIs("eq_guc", ...a));
  function eqGucYolla(bitti) { eqNo++; eqGucGonder([+eqKart.guc.value, bitti, eqKart.hedef]); }
  function eqYolla(bitti) { eqNo++; eqIsaret(); eqGonder([eqBant(), bitti, eqKart.hedef]); }
  function eqBantYaz(bant) { eqKart.bantlar.forEach((k, i) => k.giris.value = bant[i]); eqCiz(eqKart); }
  function eqUygula(ad, bant) { eqSecim = ad; eqBantYaz(bant); eqYolla(true); }
  const isaretli = x => (x > 0 ? "+" : "") + x;

  // Dikey bantlar: gerçek kaydırıcılar (tek sıradakiler dar ara bant); arkalarında sesin eğrisi ve canlı çubuklar
  const EQ_CIZIM = `<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="ses-eq-canli"/>
    <linearGradient id="ses-eq-gecis" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="100"><stop offset="0" stop-color="currentColor" stop-opacity=".5"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient>
    <line x1="0" x2="100" y1="50" y2="50"/><polygon fill="url(#ses-eq-gecis)"/><polyline/></svg>`;
  function eqBantKur(f, i) {
    const kutu = el("div", "ses-eq-bant" + (i % 2 ? " ara" : "")), giris = el("input"), ad = el("span", "ses-eq-ad"), deger = el("span", "deger"), kisa = (f < 1000 ? f : f / 1000).toLocaleString("tr", { maximumFractionDigits: f < 10000 ? 1 : 0 });
    giris.type = "range"; giris.min = -12; giris.max = 12; giris.value = 0;
    giris.setAttribute("aria-label", kisa + (f < 1000 ? " Hz" : " kHz") + (i % 2 ? " ara bant" : "") + " (dB)");
    giris.addEventListener("input", () => { eqCiz(eqKart); eqYolla(false); });
    giris.addEventListener("change", () => eqYolla(true));
    giris.addEventListener("dblclick", () => { giris.value = 0; eqCiz(eqKart); eqYolla(true); });
    ad.append(el("span", "hz", kisa + (f < 1000 ? "" : "k")), deger);
    kutu.append(giris, ad);
    return { kutu, giris, deger, f };
  }
  function eqCiz({ bantlar, alan }) {
    const v = bantlar.map(k => +k.giris.value), n = v.length, nokta = [];
    bantlar.forEach(({ giris, deger }, i) => {
      deger.textContent = isaretli(v[i]);
      giris.setAttribute("aria-valuetext", isaretli(v[i]) + " dB");
      dolu(giris);                                       // yalnızca kullanıcının dikey tasarımı gösterir
    });
    for (let t = 0; t <= n - 1; t += .125) {              // ses tam kaydırıcılardan geçer (ekolayzir.filtre), arası yumuşak geçiş
      const i = Math.min(Math.floor(t), n - 2), k = (1 - Math.cos(Math.PI * (t - i))) / 2;
      nokta.push(`${(t + .5) * 100 / n},${(12 - v[i] - (v[i + 1] - v[i]) * k) / .24}`);
    }
    alan.querySelector("polyline").setAttribute("points", nokta.join(" "));
    alan.querySelector("polygon").setAttribute("points", `${nokta.join(" ")} ${100 - 50 / n},100 ${50 / n},100`);
  }

  // Canlı çubuklar: çalan sesin bantlardaki düzeyi. Yalnızca kart görünürken ve ekolayzır açıkken sorulur, sorulmayınca dinleme durur.
  let canliZaman = null, canliBoy = [];
  async function canliOku() {
    clearTimeout(canliZaman);
    const k = eqKart;
    if (!k?.kok.isConnected) return;
    const goster = eqSon?.acik && eqSon.hedef && !document.hidden && !matchMedia("(prefers-reduced-motion: reduce)").matches;
    let db = [];
    if (goster) try { db = await py("eq_canli") || []; } catch (e) { console.error(e); }
    const n = k.bantlar.length, g = 100 / n;
    canliBoy = k.bantlar.map((_, i) => goster ? Math.max(0, Math.min(100, ((db[i] ?? -90) + 66) / .66), (canliBoy[i] || 0) - 7) : 0);      // -66..0 dB; yavaş iner
    k.canli.setAttribute("d", canliBoy.map((b, i) => b ? `M${i * g + g * .14},100v${-b}h${g * .72}v${b}z` : "").join(""));
    if (k === eqKart && k.kok.isConnected) { clearTimeout(canliZaman); canliZaman = setTimeout(canliOku, goster ? 60 : 1000); }
  }
  const eqSecili = () => {
    const b = eqBant(), uyan = [...eqSon.hazir, ...eqSon.benim].filter(h => h.bant.every((x, i) => x === b[i]));
    return uyan.find(h => h.ad === eqSecim) || uyan[0];
  };
  function eqIsaret() {
    const { ayarlar, kaydet, sil } = eqKart, s = eqSecili();
    for (const b of ayarlar.children) { b.classList.toggle("secili", b.title === s?.ad); b.setAttribute("aria-pressed", b.title === s?.ad); }
    const silinir = !!eqSon.hedef && eqSon.benim.includes(s);
    if (!silinir && document.activeElement === sil) kaydet.focus();      // etkin olmayan düğmede klavye odağı kaybolur
    sil.disabled = !silinir;
  }

  // Windows'un ses motoruna eklenti kurulur: neyin değişeceği önce yazılır
  const EQ_ONAY = `Ekolayzır için Windows'un ses motoruna küçük bir RGB Studio eklentisi kurulacak.

•  Eklenti bağlı ses çıkışlarına takılır. Sürücünün kendi ses ayarları (Realtek ekolayzırı gibi) çalışmayı sürdürür.
•  Windows'un imzasız ses eklentilerini engelleyen koruması kapanır. Bundan sonra başka imzasız ses eklentileri de yüklenebilir, telif korumalı bazı yayınlar ses vermeyebilir.
•  Hile koruması olan oyunların buna ne diyeceği bilinmiyor.
•  Bilgisayarı bir kez yeniden başlatman gerekir.

"Eklentiyi kaldır" düğmesi hepsini eski hâline döndürür.`;
  const EQ_YENIDEN = "Eklenti yeniden takılacak. Bu sırada bütün sesler birkaç saniye kesilir.";
  async function eqKurSor(yeniden = eqSon.kurulu) {
    if (await onayla(yeniden ? EQ_YENIDEN : EQ_ONAY, yeniden ? "Tak" : "Kur")) return eqMesgul("Eklenti takılıyor…", "eq_kur");
    eqYaz(eqSon);                                         // vazgeçildi: kutu eski hâline döner
  }
  async function eqKaldir() {
    if (!await onayla("Ekolayzır eklentisi kaldırılsın mı? Ses birkaç saniye kesilir. Bant ayarların saklanır.", "Kaldır", true)) return;
    await eqMesgul("Eklenti kaldırılıyor…", "eq_kaldir");
    if (!eqSon.kurulu) bilgi("Eklenti kaldırıldı. Windows'un ses koruması bilgisayarı yeniden başlatınca açılır.");
  }
  async function eqMesgul(yazi, ad) {                     // yönetici izni ve ses hizmeti beklenirken kart kilitlenir
    eqBekle = yazi;
    eqYaz(eqSon);
    const v = eqIs(ad);
    v.then(() => { eqBekle = ""; if (eqSon) eqYaz(eqSon); });
    return v;
  }

  function eqKur(kok, v) {
    const ac = onayKutusu("Açık", v.acik, a => a && !eqSon.takili ? eqKurSor() : eqIs("eq_ac", a)), durum = el("p"), ayarlar = el("div", "ses-eq-izgara"), alt = el("div", "ses-eq-izgara");
    const bantlar = v.bantlar.map(eqBantKur), eksen = el("div", "ses-eq-eksen"), alan = el("div", "ses-eq-alan");
    eksen.setAttribute("aria-hidden", "true");
    eksen.append(...["+12", "0", "-12"].map(x => el("span", null, x)));
    alan.innerHTML = EQ_CIZIM;                            // sabit çizim; kullanıcı verisi yok
    alan.append(...bantlar.map(k => k.kutu));
    const kaydet = dugme("Kaydet", "onay", async () => { const bant = eqBant(), ad = await sor("Ayarın adı"); if (ad) { eqSecim = ad; eqIs("eq_kaydet", ad, bant); } });      // bantlar sormadan önce: pencere açıkken çıkış değişebilir
    const sil = dugme("Sil", "tehlike", async () => { const { ad } = eqSecili(); if (await onayla(`"${ad}" ayarı silinsin mi?`, "Sil", true)) eqIs("eq_sil", ad); });
    const sifirla = dugme("Sıfırla", "", () => eqUygula("Düz", eqSon.hazir[0].bant));
    const guc = kaydirici("Ses gücü", -12, 12, v.guc, x => isaretli(x) + " dB", () => eqGucYolla(false), () => eqGucYolla(true));
    guc.giris.setAttribute("aria-label", "Ses gücü (dB)");
    guc.giris.addEventListener("dblclick", () => { eqGucYaz(0); eqGucYolla(true); });
    const tak = dugme("", "onay", () => eqKurSor(true)), kaldir = dugme("Eklentiyi kaldır", "tehlike", eqKaldir);
    const sur = el("div", "ses-eq-bantlar");
    ac.querySelector("input").setAttribute("aria-label", "Ekolayzır açık");
    durum.setAttribute("role", "status");
    alt.append(kaydet, sil, sifirla);
    sur.append(eksen, alan);
    kok.replaceChildren(ac, durum, ayarlar, sur, guc, ipucu("Bütün sesi yükseltir ya da kısar, ton değişmez. Tam seviyeyi aşan yerler yumuşakça kısılır; çok açarsan ses yine de ezilir. Sıfırlamak için çift tıkla."), alt);
    eqKart = { kok, ac: ac.querySelector("input"), durum, ayarlar, sur, alan, bantlar, kaydet, sil, sifirla, tak, kaldir, guc: guc.giris, gucYazi: guc.yazi, canli: alan.querySelector(".ses-eq-canli") };
    canliOku();
  }
  function eqGucYaz(g) { eqKart.guc.value = g; eqKart.gucYazi.textContent = isaretli(g) + " dB"; dolu(eqKart.guc); }

  function eqYaz(v) {
    const kok = document.getElementById("ses-eq");
    if (!kok) return;                                     // sayfa değişmiş
    if (eqKart?.kok !== kok) eqKur(kok, v);
    const k = eqKart, yazi = eqBekle || (v.yazi && v.hedef ? `${v.hedef.ad}: ${v.yazi}` : v.yazi) || (v.hedef ? v.hedef.ad + " için" : "Ses çıkışı bulunamadı.");
    k.ac.checked = v.acik;
    k.durum.className = v.sorun && !eqBekle ? "kotu" : "aciklama";
    k.tak.textContent = v.dugme;
    if (k.tak.isConnected !== !!v.dugme) v.dugme ? k.sifirla.after(k.tak) : k.tak.remove();      // gizlenmez, çıkarılır: tek kalan düğme satırı doldursun
    if (k.kaldir.isConnected !== v.kurulu) v.kurulu ? k.sifirla.parentElement.append(k.kaldir) : k.kaldir.remove();
    if (k.durum.textContent !== yazi) k.durum.textContent = yazi;
    const ayarlar = [...v.hazir, ...v.benim], ayarOzu = JSON.stringify(ayarlar);
    if (k.ayarOzu !== ayarOzu) {
      k.ayarOzu = ayarOzu;
      k.ayarlar.replaceChildren(...ayarlar.map(h => Object.assign(dugme(h.ad, "", () => eqUygula(h.ad, h.bant)), { title: h.ad })));
    }
    if (!kok.querySelector("input[type=range]:active")) { eqBantYaz(v.bant); eqGucYaz(v.guc); k.hedef = v.hedef?.id ?? null; }      // sürüklenen kaydırıcı oynatılmaz
    for (const b of [...k.ayarlar.children, k.kaydet, k.sifirla, k.guc, ...k.bantlar.map(x => x.giris)]) b.disabled = !v.hedef;
    for (const b of [k.ac, k.tak, k.kaldir]) b.disabled = !!eqBekle;
    k.sur.classList.toggle("kapali", !v.hedef);
    eqIsaret();
  }

  // ---- uygulama sesleri: 2 saniyede bir okunur; dokunulan satırın üstüne eski değer yazılmaz ----
  let satirlar = {}, zaman = null, okunuyor = false, giden = 0, sonIs = 0;
  async function ayarla(...a) {
    giden++;
    try { await py("ses_ayar", ...a); } catch (e) { console.error(e); } finally { giden--; sonIs = performance.now(); }
  }
  function duzeySatiri(k) {
    const s = el("div", "satir ses-duzey"), ad = el("span", "ad");
    let sessiz = false;
    const yolla = tekTek(d => ayarla(k, d, false));       // sessizdeki uygulama, sesi ayarlanınca açılır
    const kay = kaydirici("", 0, 100, 0, x => "%" + x, yolla), kis = dugme("Sessiz", "kucuk", async () => { await ayarla(k, null, !sessiz); duzeyOku(); });
    s.append(ad, kay, kis);
    s.yaz = v => {
      sessiz = v.sessiz;
      ad.textContent = ad.title = v.ad;
      kay.giris.setAttribute("aria-label", v.ad + " sesi"); kis.setAttribute("aria-label", v.ad + " sessiz"); kis.setAttribute("aria-pressed", sessiz);
      kis.classList.toggle("secili", sessiz); s.classList.toggle("sessiz", sessiz);
      kay.giris.value = v.duzey; kay.yazi.textContent = "%" + v.duzey; dolu(kay.giris);
    };
    return s;
  }
  async function duzeyOku() {
    const kok = document.getElementById("ses-duzeyler"), basla = performance.now();
    if (!kok || okunuyor || giden || kok.querySelector("input:active")) return;
    okunuyor = true;
    let d = null;
    try { d = await py("ses_durum"); } catch (e) { console.error(e); }
    okunuyor = false;
    if (!kok.isConnected || giden || basla < sonIs || kok.querySelector("input:active")) return;
    const liste = d ? [...(d.ana ? [{ k: "ana", ad: "Ana ses", ...d.ana }] : []), ...d.uygulamalar] : [];
    const dugumler = liste.map(v => { const s = satirlar[v.k] ??= duzeySatiri(v.k); s.yaz(v); return s; });
    if (!liste.length) kok.replaceChildren(el("div", "bos", d ? "Ses çıkışı bulunamadı." : "Ses düzeyleri okunamadı."));
    else if (dugumler.length !== kok.children.length || dugumler.some((s, i) => s !== kok.children[i])) kok.replaceChildren(...dugumler);
  }

  return {
    async ac() {
      satirlar = {};
      clearInterval(zaman);
      zaman = setInterval(() => { duzeyOku(); eqIs("eq"); }, 2000);      // ekolayzır kendisi kapanınca "ses" olayı gelmeyebilir
      duzeyOku();
      document.getElementById("ses-otomatik").addEventListener("change", async e => ciz(await py("ses_otomatik", e.target.checked)));
      document.getElementById("ses-mikrofon").addEventListener("change", e => py("ayar", "audio_mic", e.target.checked));
      document.getElementById("ses-tara").addEventListener("click", async e => {
        const b = e.currentTarget;
        b.disabled = true;
        const v = await py("ses_tara");
        b.disabled = false;
        if (!hataVarsa(v)) ciz(v);
      });
      ciz(await py("ses"));
    },
    kapat() { clearInterval(zaman); clearTimeout(canliZaman); },
    async olay(ad) {                                      // cihaz takıldı / çıkarıldı / kulaklık açıldı
      if (ad === "ses") ciz(await py("ses"));
    },
  };
})();
