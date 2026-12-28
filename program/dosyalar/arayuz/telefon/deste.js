// Telefon yan çevrilince açılan tuş ızgarası (düzeni bilgisayarda: studio/deste.py). telefon.js'ten sonra yüklenir, onun işlevlerini kullanır.
// İş listesi, yerleşim, çizim, sürükleme, açılış ve kararma burada; widget'lar deste-widget.js'te, formlar deste-form.js'te.
"use strict";
let deste = null, desteAcik = false;      // deste: {yatay, gecis_dikey, boy, boylar, yan, acik, karart, titre, tuslar}; desteAcik: ızgara ekranda
let desteDuzen = false;                   // düzenleniyor: dokununca form açılır, sürükleyince yer değişir
const DESTE_SAYFA = 15;                   // deste.py EN_COK_SAYFA: yer değil sayfa sayılır, yoksa bir sayfa büyüyünce sondaki düşer
const EKRANLI = KABUK && !KABUK.ios && KABUK.surum() >= 9;      // uygulama ekranı açık tutabiliyor mu (2.6)
const IZIN_YOK = "Bilgisayarda izin ver: Telefon > Telefondan kontrol";
const SIMGELER = [..."💡🌙☀🔥❄🌈✨🎨🎮🕹🎬📺🎵🎧🎤🔊🔉🔇⏮⏯⏭⏹💻🖥⌨🖱🌐📁📷💬📞✉🔒💤⏻⚙⭐❤🏠☕🔵📶✈🔕"];

// bilgisayardaki tuşlar ve makrolar: {tuslar: [[kod, ad]] (ilk dördü Ctrl, Shift, Alt, Windows), makrolar: [ad] | null (özellik kapalı), calisan: [ad]}
let klavye = null;
async function klavyeOku() {
  if (!fareAcik) return;
  try { PARCALAR.tel_tuslar.yaz(await py("tel_tuslar")); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
const kisayolAd = (d) => d && klavye ? d.split("+").map((k) => klavye.tuslar.find((t) => t[0] === k)?.[1] || k).join(" + ") : "";
const KLAVYELI = ["ac", "tus", "makro", "anahtar"];      // bilgisayarda fare ve klavye izni isteyenler
const MAKRO_KAPALI = "Tuş atamaları bilgisayarda kapatılmış: Sistem > Özellikler";

// Windows'un anahtarları (studio/anahtarlar.py): {ad: açık mı | null (bu bilgisayarda yok)}
let anahtarlar = null;
const ANAHTARLAR = { bluetooth: ["Bluetooth", "🔵"], rahatsiz: ["Rahatsız etme", "🔕"], ucak: ["Uçak modu", "✈"], wifi: ["Wi-Fi", "📶"] };
async function anahtarOku() {
  if (!fareAcik) return;
  try { PARCALAR.tel_anahtarlar.yaz(await py("tel_anahtarlar")); } catch (e) { /* sonraki yoklamada yeniden denenir */ }
}
async function anahtarBas(d) {
  const acik = !anahtarlar?.[d];
  if (d === "wifi" && !acik || d === "ucak" && acik) {
    const is = acik ? "uçak modu açılsın" : "Wi-Fi kapatılsın";
    if (!await pencere(`Bilgisayarda ${is} mı? Bilgisayar internete Wi-Fi ile bağlıysa telefonla bağlantısı kesilir; geri almak için bilgisayarın başına geçmen gerekir.`, acik ? "Aç" : "Kapat")) return;
  }
  anahtarlar = await eylem("tel_anahtar", d, acik) || anahtarlar;
}

// uygulamanın / sitenin kendi simgesi: tuşta simge "ikon" yazar, resim bilgisayardan bir kez gelir
const IKON = "ikon", siteMi = (ac) => /^https?:/.test(ac), ikonlar = new Map();      // ikonlar: ac -> veri adresi ("": yok)
const ikonMu = (t) => t.is === "ac" && (t.simge === IKON || t.simge === ISLER.ac.simge && siteMi(t.d));      // 14.62 ve öncesinde sitelere hep 🌐 yazılırdı
function ikonResmi(ac) {
  const k = el("span", { className: "simge", ariaHidden: "true" }), koy = (v) => k.replaceChildren(v ? el("img", { src: v, alt: "" }) : ISLER.ac.simge);
  if (ikonlar.has(ac)) koy(ikonlar.get(ac));
  else {
    koy("");
    if (fareAcik) py("uygulama_simge", ac).then((v) => { ikonlar.set(ac, v); koy(v); }).catch(() => { /* sonraki çizimde yeniden denenir */ });
  }
  return k;
}

// kaydırıcının ayarladığı değer (hedef: hangi cihaz / fan / uygulama; boşsa hepsi):
// {ad, simge, oku() -> {v, kisik, yazi} (yoksa null), yolla(v, bitti), bas(): simgeye dokununca, basAd: onun adı, yok: neden çalışmaz}
const SES_KAPALI = "Ses çıkışı bilgisayarda kapatılmış: Sistem > Özellikler";
const ISIK_YOK = "Seçilen cihaz, grup ya da şema artık yok";
const oncekiDeger = new Map();            // simgesine dokunup sıfırlanan parlaklık / fan -> eski hâli (yeniden dokununca döner)
const KAYANLAR = {
  parlaklik: { ad: "Parlaklık", kur: (hedef) => {
    const k = "parlaklik" + hedef, tek = hedef.some((h) => /^[zg]:/.test(h));      // birkaç cihazınkinde bütün ışıklar kapanmasın
    const h = { ad: hedef.length ? "Parlaklık: " + isikHedefAd(hedef) : "Parlaklık", simge: "☀", yok: ISIK_YOK, basAd: tek ? "sıfırla" : "ışıkları aç / kapat",
      oku: () => isikYerler(hedef) && { v: isikParlaklik(hedef), kisik: !gucAcik, yazi: gucAcik ? "" : "Kapalı" },
      yolla: async (v, bitti) => { isikParlaklikYaz(hedef, v); await eylem("kaydirici", "parlaklik", v, bitti, hedef); if (bitti && !gucAcik) await $("guc-dugme").onclick(); },
      bas: () => {
        if (!tek) return $("guc-dugme").onclick();
        const v = isikParlaklik(hedef);
        if (v) oncekiDeger.set(k, v);
        return h.yolla(v ? 0 : oncekiDeger.get(k) || 100, true);
      } };
    return h;
  } },
  hiz: { ad: "Efekt hızı", kur: () => ({ ad: "Efekt hızı", simge: "⚡", oku: () => ({ v: isik.hiz ?? 1 }), yolla: (v, bitti) => { isik.hiz = v; return eylem("kaydirici", "hiz", v, bitti, []); } }) },
  ses: { ad: "Ses", kur: (hedef) => {
    const bul = (k) => k === "ana" ? sesDurum?.ana : sesDurum?.uygulamalar.find((u) => u.k === k), hepsi = () => hedef.map(bul).filter(Boolean);
    const sustu = () => hepsi().every((s) => s.sessiz);
    return { ad: hedef.length === 1 ? sesAd(hedef[0]) : "Ses", simge: hedef.includes("ana") ? "🔊" : "🎵", yok: "Seçilen uygulama şu an ses çıkarmıyor.", basAd: "sessiz",
      oku: () => { const l = hepsi(); return l.length ? { v: Math.max(...l.map((s) => s.duzey)), kisik: sustu(), yazi: sustu() ? "Sessiz" : "" } : null; },
      yolla: (v) => { for (const s of hepsi()) { s.duzey = v; s.sessiz = false; } return eylem("ses_ayar", hedef, v, false); },
      bas: async () => { const y = !sustu(); if (await eylem("ses_ayar", hedef, null, y) !== null) for (const s of hepsi()) s.sessiz = y; } };
  } },
  ekran: { ad: "Ekran parlaklığı", kur: (hedef) => {
    const secilen = () => (ekranIsik || []).filter((e) => e.v !== null && (!hedef.length || hedef.includes(e.k)));
    return { ad: hedef.length === 1 && secilen()[0] ? "Parlaklık: " + secilen()[0].ad : "Ekran parlaklığı", simge: "🔆", yok: hedef.length ? "Seçilen ekran bağlı değil ya da parlaklığı ayarlanamıyor." : EKRAN_ISIK_YOK,
      oku: () => { const l = secilen(); return l.length ? { v: Math.max(...l.map((e) => e.v)) } : null; },
      yolla: (v) => { const l = secilen(); for (const e of l) e.v = v; return eylem("ekran_parlaklik_ayar", l.map((e) => e.k), v); } };
  } },
  // sürerken değil bırakınca bir kez gider
  fan: { ad: "Fan hızı", kur: (hedef) => {
    const fanlar = () => fanKontrol().filter((f) => !hedef.length || hedef.includes(f.ad)), k = "fan" + hedef;
    const yaz = async (veri) => {
      const l = fanlar();
      for (const f of l) f.cfg = { ...f.cfg, ...veri(f) };
      await Promise.all(l.map((f) => eylem("fan_ayar", f.ad, veri(f))));
      await fanYokla();
    };
    const sifir = () => fanlar().every((f) => f.cfg?.mode === FAN_SABIT && f.cfg.pct === 0);
    return { ad: hedef.length === 1 && fanlar()[0]?.baslik || "Fan hızı", simge: "🌀", yok: hedef.length ? "Seçilen fan artık yok" : "Bu bilgisayarda ayarlanabilen fan bulunamadı.", basAd: "sıfırla",
      oku: () => { const l = fanlar(); return fanGorunur && l.length ? { v: l[0].cfg?.pct ?? 60, yazi: l.every((f) => f.cfg?.mode === FAN_SABIT) ? "" : "Otomatik" } : null; },
      yolla: (v, bitti) => bitti ? yaz(() => ({ mode: FAN_SABIT, pct: v })) : undefined,
      bas: () => {
        if (!sifir()) { oncekiDeger.set(k, Object.fromEntries(fanlar().map((f) => [f.ad, f.cfg]))); return yaz(() => ({ mode: FAN_SABIT, pct: 0 })); }
        const eski = oncekiDeger.get(k) || {};          // sayfa yenilendiyse bilinmez: anakartın kendi ayarı
        return yaz((f) => ({ mode: "BIOS", ...eski[f.ad] }));
      } };
  } },
};
const kayan = (d, hedef = []) => KAYANLAR[d].kur(hedef);
const sesAd = (k) => k === "ana" ? "Bilgisayar sesi" : sesDurum?.uygulamalar.find((u) => u.k === k)?.ad || k.replace(/\.exe$/, "") || "Sistem sesleri";
// aynı yazı yeniden yazılınca da tarayıcı yerleşimi baştan hesaplar: ızgara her turda bütün sayfalarıyla çizildiği için yalnızca değişen yazılır
const yaziKoy = (d, yazi) => { if (d.textContent !== yazi) d.textContent = yazi; };
const kayMi = (t) => t?.is === "kaydirici", sesliKay = (t) => kayMi(t) && t.d === "ses";
const yeniKay = (d) => { const hedef = d === "ses" ? ["ana"] : [], { ad, simge } = kayan(d, hedef); return { is: "kaydirici", d, ad, simge, renk: "", hedef }; };

// iş -> {ad, simge, hedefler() -> [{d, ad}] (bilinmiyorsa null), acikMi(d, tuş): tuş yansın mı, yap(tuş),
// simdi(): şu anki seçim (yanan tuşa yeniden basınca öncekine dönülür), tekrar(d): basılı tutunca yinelensin mi, tut(tuş): basılı tutunca bir kez yapılan}
const ISLER = {
  guc: { ad: "Işıkları aç / kapat", simge: "💡", acikMi: () => gucAcik, yap: () => $("guc-dugme").onclick() },
  efekt: { ad: "Işık efekti", simge: "🌈", hedefler: () => isik.bolumler?.flatMap((b) => b.modlar.map((m) => ({ d: m.k, ad: m.ad }))),
    acikMi: (d, t) => isikOyle(t.hedef, 0, d), yap: isikTusu },
  sema: { ad: "Işık şeması", simge: "🎨", hedefler: () => isik.semalar?.map((s) => ({ d: s.ad, ad: s.ad })), acikMi: (d) => d === isik.sema_acik,
    yap: async (t) => { isik = (await eylem("sema_degistir", t.d)) || isik; ciz(); } },
  parlaklik: { ad: "Parlaklık", simge: "☀", hedefler: () => [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((d) => ({ d, ad: "%" + d })),
    acikMi: (d, t) => isikOyle(t.hedef, 1, d), yap: isikTusu },
  kip: { ad: "Mod", simge: "🎮", hedefler: () => kipler?.liste.map((k) => ({ d: k.id, ad: k.ad })), acikMi: (d) => d === kipler?.acik,
    yap: (t) => kipAc(kipler.liste.find((k) => k.id === t.d)) },
  medya: { ad: "Medya", simge: "⏯", hedefler: () => [["oynat", "Oynat / Duraklat"], ["onceki", "Önceki"], ["sonraki", "Sonraki"], ["ses_ac", "Ses aç"], ["ses_kis", "Ses kıs"]].map(([d, ad]) => ({ d, ad })),
    tekrar: (d) => d === "ses_ac" || d === "ses_kis", yap: (t) => eylem("medya", t.d) },
  sessiz: { ad: "Sessiz", simge: "🔇", acikMi: () => !!sesDurum?.ana?.sessiz, yap: async () => { await eylem("ses_ayar", "ana", null, !sesDurum?.ana?.sessiz); sesYokla(); } },
  cikis: { ad: "Ses çıkışı", simge: "🎧", hedefler: () => sesDurum?.cihazlar.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.cihazlar.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.cihazlar.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_cihaz", t.d)) },
  giris: { ad: "Ses girişi", simge: "🎤", hedefler: () => sesDurum?.girisler?.map((c) => ({ d: c.id, ad: c.ad })),
    acikMi: (d) => !!sesDurum?.girisler?.find((c) => c.id === d)?.secili, simdi: () => sesDurum?.girisler?.find((c) => c.secili)?.id, yap: async (t) => sesCiz(await eylem("ses_giris", t.d)) },
  ac: { ad: "Uygulama ya da site", simge: "🌐", yap: async (t) => {
    if (await eylem("ekranda_ac", t.d, t.ekran < ekranlar.length ? t.ekran : 0, true) === false) uyar(new Error(`${t.ad} hâlâ açılıyor; penceresi gelince ekranına geçer.`));
  }, tut: async (t) => {
    if (await pencere(`${t.ad} kapatılsın mı?`, "Kapat") && await eylem("ekranda_kapat", t.d) === false) uyar(new Error(`${t.ad} hâlâ açık; bilgisayarda bir şey soruyor olabilir.`));
  } },
  tus: { ad: "Klavye kısayolu", simge: "⌨", yap: (t) => eylem("tel_kisayol", t.d),
    tekrar: (d) => !d.includes("+") && !["sc:1D", "sc:2A", "sc:38", "sc:E05B"].includes(d) },      // Alt + F4 gibi birleşimler ve tek başına Ctrl, Shift, Alt, Windows yinelenmez
  makro: { ad: "Makro", simge: "🔁", hedefler: () => klavye?.makrolar?.map((d) => ({ d, ad: d })), acikMi: (d) => !!klavye?.calisan.includes(d),
    yap: async (t) => { await eylem("tel_makro", t.d); await klavyeOku(); } },
  bilgisayar: { ad: "Bilgisayar", simge: "💤", hedefler: () => Object.entries(PC).map(([d, [, ad]]) => ({ d, ad })), acikMi: (d) => zaman?.is === d,
    yap: (t) => bilgisayar(t.d, deste.onay !== false || UZAK, t.dk) },
  anahtar: { ad: "Wi-Fi, Bluetooth…", simge: "📶", hedefler: () => Object.entries(ANAHTARLAR).map(([d, [ad]]) => ({ d, ad })), acikMi: (d) => !!anahtarlar?.[d], yap: (t) => anahtarBas(t.d) },
  kaydirici: { ad: "Kaydırıcı", simge: "🎚", hedefler: () => Object.entries(KAYANLAR).filter(([d]) => d === "ses" ? !$("medya").hidden : d !== "fan" || fanGorunur).map(([d, k]) => ({ d, ad: k.ad })) },
  widget: { ad: "Widget", simge: "📊", hedefler: () => Object.entries(WIDGETLAR).map(([d, w]) => ({ d, ad: w.ad })) },
};

async function isikTusu(t) {               // ikinci basışta öncekine dönmeyi bilgisayar yapar
  const y = await eylem("isik_tusu", t.is, t.d, t.hedef || []);
  if (y) { isik = y; gucAcik ||= t.d !== 0; }
  ciz();
}

// tuş şu an neden çalışmaz ("": çalışır)
function desteEngel(t) {
  const is = ISLER[t.is], hedefler = is.hedefler?.();
  const sesW = t.is === "widget" && WIDGETLAR[t.d].ses;
  if (!isik.bolumler) return "";                       // bilgisayarın durumu henüz okunmadı
  if (KLAVYELI.includes(t.is) && !fareAcik || t.is === "bilgisayar" && $("pc-bolum").hidden) return IZIN_YOK;
  if ((sesW || ["medya", "sessiz", "cikis", "giris"].includes(t.is)) && $("medya").hidden) return SES_KAPALI;
  if (kayMi(t)) {
    if (t.d === "ekran" && kapali.includes("parlaklik")) return "Ekran parlaklığı bilgisayarda kapatılmış: Sistem > Özellikler";
    if (sesliKay(t) ? $("medya").hidden : false) return SES_KAPALI;
    const k = kayan(t.d, t.hedef);
    return k.oku() || (sesliKay(t) ? !sesDurum : t.d === "fan" && !fan || t.d === "ekran" && !ekranIsik) ? "" : k.yok;      // henüz okunmadıysa soluk değil
  }
  if ((t.is === "efekt" || t.is === "parlaklik") && !isikYerler(t.hedef)) return ISIK_YOK;
  if (t.is === "kip" && !kipler) return "Modlar bilgisayarda kapatılmış: Sistem > Özellikler";
  if (t.is === "anahtar" && anahtarlar && anahtarlar[t.d] === null) return "Bu bilgisayarda yok";
  if (t.is === "makro" && klavye && !klavye.makrolar) return MAKRO_KAPALI;
  return hedefler && !hedefler.some((h) => h.d === t.d) ? "Artık yok" : "";
}

// yanan tuşa yeniden basınca dönülecek seçim: tuş -> basılmadan önceki (ışıklarda ve şemada bilgisayar hatırlar)
const oncekiler = JSON.parse(localStorage.getItem("deste-onceki")) || {};
function desteGeri(t) {
  const { simdi, acikMi, hedefler } = ISLER[t.is];
  if (!simdi) return t;
  const k = JSON.stringify([t.is, t.d]);
  if (!acikMi(t.d)) {
    oncekiler[k] = simdi();
    localStorage.setItem("deste-onceki", JSON.stringify(oncekiler));
    return t;
  }
  const d = oncekiler[k];
  return d == null || d === t.d || !hedefler().some((h) => h.d === d) ? null : { ...t, d };
}

const desteMesgul = new Set();            // yanıtı beklenen tuşlar: çift dokunuş iki kez çalışmasın
// false: çalışmadı (basılı tutma dursun)
async function desteBas(i) {
  const t = deste.tuslar[i], engel = desteEngel(t);
  if (engel) { uyar(new Error(engel)); return false; }
  if (desteMesgul.has(i)) return false;
  const yapilacak = desteGeri(t);
  if (!yapilacak) { uyar(new Error("Zaten açık; dönülecek önceki seçim yok")); return false; }
  if (deste.titre) navigator.vibrate?.(15);
  desteMesgul.add(i); desteCiz();
  try { return await ISLER[t.is].yap(yapilacak) !== null; } finally { desteMesgul.delete(i); desteCiz(); }
}

// ---- çizim ----
// her sayfanın tuş boyu ayrı (d.boylar; orada yoksa d.boy) -> [{no, bas: sayfanın ilk yeri, s: sütun, r: satır, n: yer sayısı}]
function sayfalar(d) {
  const y = [];
  for (let no = 0, bas = 0; no < DESTE_SAYFA; no++) {
    const [s, r] = (d.boylar?.[no] || d.boy).split("x").map(Number);
    y.push({ no, bas, s, r, n: s * r });
    bas += s * r;
  }
  return y;
}
const sayfasi = (i, d) => sayfalar(d).find((p) => i < p.bas + p.n);
// ---- düzen: kaydırıcı ve widget birden çok yer kaplar; listede sol üstteki yerdedir, kapladığı öteki yerler null ----
const olcu = (t) => t?.is === "kaydirici" ? [1, 2] : t?.is === "widget" ? [t.en, t.boy] : [1, 1];
const sigdir = (t, s, r) => t.is === "widget" ? { ...t, en: Math.min(t.en, s), boy: Math.min(t.boy, r) } : t;
const alan = (t) => { const [en, boy] = olcu(t); return en * boy; };
const doldur = (l) => Array.from(l, (t) => t ?? null);
const sayfaYerleri = ({ bas, n }) => Array.from({ length: n }, (_, k) => bas + k);
// sol üstü i'de olan en x boy karenin kapladığı yerler; sayfadan taşarsa null
function yerler(i, [en, boy], d) {
  const { bas, s, r } = sayfasi(i, d) || {};
  if (!(i >= 0) || !s || (i - bas) % s + en > s || Math.floor((i - bas) / s) + boy > r) return null;
  return Array.from({ length: en * boy }, (_, k) => i + k % en + Math.floor(k / en) * s);
}
// yer -> orayı kaplayan tuşun sırası (boşsa undefined)
function sahipler(l, b) {
  const y = [];
  l.forEach((t, i) => { if (t) for (const k of yerler(i, olcu(t), b) || [i]) y[k] = i; });
  return y;
}
// adaylardan ilk boş yere koyar; yer yoksa null
function desteKoy(l, t, b, adaylar = sayfalar(b).flatMap(sayfaYerleri)) {
  const dolu = sahipler(l, b), i = adaylar.find((x) => yerler(x, olcu(t), b)?.every((k) => dolu[k] === undefined));
  if (i === undefined) return null;
  const y = [...l]; y[i] = t;
  return doldur(y);
}
// t'yi i'ye (taşarsa sayfanın içine çekerek) koyar; yolundakiler önce `bosalan`a, sonra aynı sayfadaki boş yerlere geçer; sığmazlarsa null
function desteYerlestir(l, i, t, b, bosalan = []) {
  const [en, boy] = olcu(t), p = sayfasi(i, b), { bas, s, r } = p;
  i -= Math.max(0, (i - bas) % s + en - s) + s * Math.max(0, Math.floor((i - bas) / s) + boy - r);
  if (i < bas) return null;               // sayfanın tamamından büyük
  const h = yerler(i, [en, boy], b), dolu = sahipler(l, b);
  if (!h) return null;
  const giden = [...new Set(h.map((k) => dolu[k]))].filter((k) => k !== undefined).sort((x, z) => alan(l[z]) - alan(l[x]) || x - z);
  let y = [...l];
  for (const g of giden) y[g] = null;
  y[i] = t;
  for (const g of giden) y = y && desteKoy(y, l[g], b, [...bosalan, ...sayfaYerleri(p)]);
  return y && doldur(y);
}
// no. sayfanın boyu değişti (b0 -> b): tuşlar satırında ve sütununda kalır, sığmayan widget küçülür, yeri kalmayanlar önce bu sayfadaki,
// sonra öteki sayfalardaki boş yerlere geçer; hepsi sığmazsa null
function desteDiz(l, b0, b, no) {
  const p0 = sayfalar(b0)[no], p = sayfalar(b)[no], kalan = [];
  let y = Array.from({ length: p0.bas }, (_, i) => l[i]).concat(Array(p.n).fill(null), l.slice(p0.bas + p0.n));
  l.slice(p0.bas, p0.bas + p0.n).forEach((t, k) => {
    if (!t) return;
    t = sigdir(t, p.s, p.r);
    const x = k % p0.s, yer = x < p.s ? [p.bas + Math.floor(k / p0.s) * p.s + x].filter((i) => i < p.bas + p.n) : [];
    const z = desteKoy(y, t, b, yer);
    if (z) y = z; else kalan.push(t);
  });
  for (const t of kalan.sort((a, z) => alan(z) - alan(a))) y = y && (desteKoy(y, t, b, sayfaYerleri(p)) || desteKoy(y, t, b));
  if (!y || y.some((t, i) => t && !yerler(i, olcu(t), b))) return null;      // öteki sayfalar da sona kaymış olabilir
  while (y.length && !y.at(-1)) y.pop();
  return doldur(y);
}
// no. sayfanın yerine {boy, tuslar} koyar (boş liste: sayfayı temizler); öteki sayfalar yerinde kalır, sona sığmazlarsa null
function desteSayfaKoy(d, no, { boy, tuslar }) {
  const p = sayfalar(d)[no], boylar = Array.from({ length: Math.max(no + 1, d.boylar?.length || 0) }, (_, j) => j === no ? boy : d.boylar?.[j] || d.boy);
  const yeni = { ...d, boylar }, n = sayfalar(yeni)[no].n;
  const l = [...Array.from({ length: p.bas }, (_, i) => d.tuslar[i]), ...Array.from({ length: n }, (_, i) => tuslar[i]), ...d.tuslar.slice(p.bas + p.n)];
  if (l.some((t, i) => t && !yerler(i, olcu(t), yeni))) return null;
  while (l.length && !l.at(-1)) l.pop();
  return { ...yeni, tuslar: doldur(l) };
}
// i'deki tuşu j'ye taşır, yerler takas edilir; küçük tuş büyüğün üstüne bırakılınca büyük olan onun yerine geçer. Sayfadan büyük widget küçülür
function desteTasi(l, i, j, b) {
  const hedef = sahipler(l, b)[j];
  if (alan(l[hedef]) > alan(l[i])) [i, j] = [hedef, i];
  const y = [...l], { s, r } = sayfasi(j, b);
  y[i] = null;
  return desteYerlestir(y, j, sigdir(l[i], s, r), b, yerler(i, olcu(l[i]), b) || []);
}
// sayfalar yan yana ya da (ayar gecis_dikey) alt alta; yön kabın sınıfından okunur
const desteDikey = () => $("deste-sayfalar").classList.contains("dikey");
// sonsuz geçişte (ayar dongu) baştan önce son sayfanın, sondan sonra ilk sayfanın kopyası durur; kaydırma kopyada bitince asıl sayfaya atlanır (desteSar)
let ekSayfa = 0, sayfaSayisi = 1;         // ekSayfa: baştaki kopya sayısı (0 / 1)
const desteKonum = () => { const k = $("deste-sayfalar"); return desteDikey() ? k.scrollTop / k.clientHeight : k.scrollLeft / k.clientWidth; };
const desteSayfa = () => $("deste-sayfalar").clientWidth ? (Math.round(desteKonum()) - ekSayfa + sayfaSayisi) % sayfaSayisi : Math.max(0, sonSayfa);      // gizliyken son görülen
// yalnızca kaydırma bitince çağrılır: sürerken atlanırsa tarayıcının animasyonu eski yere geri çeker, iki sayfa birbirine karışır
function desteSar() {
  const j = desteSayfa();
  if (Math.abs(desteKonum() - ekSayfa - j) > .01) desteSayfaya(j, "instant");
}
function desteCiz() {
  if (!desteAcik || surukle) return;
  degistiyse("deste", [deste.boy, deste.boylar, deste.gecis_dikey, deste.dongu, deste.tuslar, deste.yan, desteDuzen, fareAcik], () => {
    const kap = $("deste-sayfalar"), acikSayfa = desteSayfa(), dolu = sahipler(deste.tuslar, deste);
    const son = deste.tuslar.length ? sayfasi(deste.tuslar.length - 1, deste).no + 1 : 0, liste = sayfalar(deste).slice(0, son + 1), sayfa = liste.length;      // sonda hep bir boş sayfa durur
    const dongu = deste.dongu !== false && !desteDuzen && sayfa > 1, cizilen = dongu ? [liste.at(-1), ...liste, liste[0]] : liste;
    ekSayfa = +dongu; sayfaSayisi = sayfa;
    kap.replaceChildren(...cizilen.map((p, no) => {
      const kare = el("div", { className: "deste-sayfa" + (p.r > 3 ? " sik" : "") }, ...sayfaYerleri(p).filter((i) => (dolu[i] ?? i) === i).map((i) => {
        const b = desteTusu(i), [en, boy] = olcu(deste.tuslar[i]);
        b.style.gridArea = `${Math.floor((i - p.bas) / p.s) + 1} / ${(i - p.bas) % p.s + 1} / span ${boy} / span ${en}`;
        return b;
      }));
      kare.style.setProperty("--s", p.s); kare.style.setProperty("--r", p.r);
      kare.inert = dongu && (!no || no > sayfa);
      return kare;
    }));
    $("deste-yan").hidden = !deste.yan;
    $("deste-yan").replaceChildren(...(deste.yan || []).map((t, i) => t ? desteKay(t, () => tusFormu(i, true)) : bosYer(() => tusFormu(i, true))));
    kap.classList.toggle("dikey", !!deste.gecis_dikey);
    desteSayfaya(acikSayfa, "instant");
    $("deste-noktalar").replaceChildren(...(sayfa < 2 ? [] : Array.from({ length: sayfa }, (_, j) => el("button", { ariaLabel: `${j + 1}. sayfa`, onclick: () => desteSayfaya(j) }))));
    desteNokta();
    $("deste").classList.toggle("duzen", desteDuzen);
    $("deste-duzenle").textContent = desteDuzen ? "Bitti" : "Düzenle";
    $("deste-duzenle").classList.toggle("secili", desteDuzen);
    $("deste-ayar").hidden = desteDuzen;
    $("deste-sayfa-is").hidden = !desteDuzen;
    $("deste-ek-ekran").hidden = desteDuzen || $("ek-ekran-bolum").hidden;
    $("deste-kamera").hidden = desteDuzen || $("kamera-bolum").hidden;
  });
  for (const b of $("deste-sayfalar").querySelectorAll(".deste-tus")) {
    const t = deste.tuslar[b.dataset.yer];
    if (!t) continue;
    const acikMi = ISLER[t.is].acikMi, engel = !!desteEngel(t), yanik = !desteDuzen && !engel && !!acikMi?.(t.d, t);
    b.classList.toggle("secili", yanik); b.classList.toggle("soluk", engel); b.classList.toggle("bekliyor", desteMesgul.has(+b.dataset.yer));
    if (acikMi) b.setAttribute("aria-pressed", yanik);
    if (t.is === "bilgisayar") yaziKoy(b.querySelector(".ad"), yanik ? `${zaman.dk} dk kaldı` : t.ad);
  }
  for (const b of $("deste-orta").querySelectorAll(".deste-kay, .deste-widget")) b.yenile();
}
function bosYer(ekle) {
  const b = el("button", { className: "dugme tus deste-tus bos-yer", textContent: "+", ariaLabel: "Tuş ekle" });
  b.onclick = ekle;
  return b;
}
// içindeki görünmez çubuk gerçektir: klavye, ekran okuyucu ve telefon.js kaydirici() onunla çalışır. Değer parmağın oynadığı kadar değişir
function desteKay(t, duzenle) {
  const h = kayan(t.d, t.hedef), ad = t.ad || h.ad, g = el("input", { type: "range", min: t.d === "hiz" ? 1 : 0, max: 100, ariaLabel: ad }), yazi = el("b");
  const simge = el(h.bas ? "button" : "span", { className: "kay-simge" }, el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
  const b = el("div", { className: "dugme tus deste-kay" }, el("i", { className: "dolgu" }), g, yazi, simge, el("span", { className: "ad", textContent: ad }));
  const goster = (metin) => { b.style.setProperty("--d", g.value + "%"); dolu(g); yaziKoy(yazi, metin || "%" + g.value); };
  if (t.renk) b.style.setProperty("--renk", t.renk);
  g.disabled = desteDuzen;
  if (desteDuzen) { b.tabIndex = 0; b.role = "button"; b.ariaLabel = ad; b.onkeydown = (o) => { if (o.key === "Enter" || o.key === " ") { o.preventDefault(); duzenle(); } }; }
  kaydirici(g, async (v, bitti) => { await h.yolla(v, bitti); if (bitti) desteCiz(); });
  g.addEventListener("input", () => goster());
  b.yenile = () => {
    if (surukleme) return;
    const engel = desteEngel(t), o = h.oku();
    b.classList.toggle("soluk", !!engel); b.classList.toggle("kisik", !!o?.kisik);
    if (!desteDuzen) g.disabled = !!engel || !o;
    if (o) g.value = o.v;
    goster(o ? o.yazi : "–");
    if (h.bas) { simge.ariaLabel = `${ad}: ${h.basAd}`; simge.setAttribute("aria-pressed", !!o?.kisik); }
  };
  if (h.bas) simge.onclick = async () => {
    if (desteDuzen || desteEngel(t)) return;            // tıklama kareye geçer: form ya da açıklama
    if (deste.titre) navigator.vibrate?.(15);
    await h.bas(); desteCiz();
  };
  b.onclick = () => {
    if (desteDuzen) { if (!surukleBitti()) duzenle(); return; }
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel));
  };
  b.addEventListener("pointerdown", (o) => {
    if (desteDuzen || !o.isPrimary || g.disabled) return;
    let y = o.clientY, v = +g.value, oynadi = false;
    b.onpointermove = (e) => {
      if (e.pointerId !== o.pointerId) return;
      if (!oynadi) {
        if (Math.abs(e.clientY - y) < DOKUNMA_PX) return;
        oynadi = true; y += Math.sign(e.clientY - y) * DOKUNMA_PX;      // eşik kadar sıçramasın
        b.setPointerCapture(o.pointerId);               // baştan alınsa simgenin tıklaması gelmezdi
      }
      const yeni = Math.round(Math.max(+g.min, Math.min(100, v + (y - e.clientY) / b.clientHeight * 100)));
      if (yeni !== +g.value) { g.value = yeni; g.dispatchEvent(new Event("input")); }
    };
    const birak = (e) => {
      if (e.pointerId !== o.pointerId) return;
      b.onpointermove = b.onpointerup = b.onpointercancel = b.onlostpointercapture = null;
      if (oynadi) g.dispatchEvent(new Event("change"));
    };
    b.onpointerup = b.onpointercancel = birak;
    b.onlostpointercapture = (e) => { if (oynadi && e.target === b) birak(e); };
  });
  return b;
}
function desteWidget(t, i) {
  const { ic, yenile } = WIDGETLAR[t.d].kur(t);
  const b = el("div", { className: `dugme tus deste-tus deste-widget w-${t.d}${t.boy > 1 ? " uzun" : WIDGETLAR[t.d].ses && t.d !== "pil" && sayfasi(i, deste).r > 3 ? " basik" : ""}`, role: desteDuzen ? "button" : "group", ariaLabel: t.ad }, ...ic);
  b.dataset.yer = i; b.yenile = yenile;
  if (t.renk) { b.classList.add("renkli"); b.style.setProperty("--renk", t.renk); }
  if (desteDuzen) {
    for (const d of ic) d.inert = true;   // düzenlerken içindeki düğmeler değil, widget'ın kendisi tutulur
    b.tabIndex = 0;
    b.onkeydown = (o) => { if (o.key === "Enter" || o.key === " ") { o.preventDefault(); tusFormu(i); } };
    b.onpointerdown = (o) => surukleBasla(o, b, i);
  }
  b.onclick = () => {
    if (desteDuzen) { if (!surukleBitti()) tusFormu(i); return; }
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel));
  };
  return b;
}
function desteTusu(i) {
  if (kayMi(deste.tuslar[i])) {
    const k = desteKay(deste.tuslar[i], () => tusFormu(i));
    k.classList.add("deste-tus"); k.dataset.yer = i;
    k.addEventListener("pointerdown", (o) => { if (desteDuzen) surukleBasla(o, k, i); });
    return k;
  }
  if (deste.tuslar[i]?.is === "widget") return desteWidget(deste.tuslar[i], i);
  if (!deste.tuslar[i]) { const k = bosYer(() => { if (!surukleBitti()) tusFormu(i); }); k.dataset.yer = i; return k; }
  const t = deste.tuslar[i], b = el("button", { className: "dugme tus deste-tus" });
  b.dataset.yer = i;
  if (ikonMu(t)) b.append(ikonResmi(t.d));
  else if (t.simge) b.append(el("span", { className: "simge", textContent: t.simge, ariaHidden: "true" }));
  b.append(el("span", { className: "ad", textContent: t.ad || ISLER[t.is].ad }));
  if (t.renk) { b.classList.add("renkli"); b.style.setProperty("--renk", t.renk); }
  b.onclick = () => { if (!surukleBitti() && !tutuldu()) (desteDuzen ? tusFormu : desteBas)(i); };
  if (!desteDuzen && ISLER[t.is].tekrar?.(t.d)) tekrarla(b, () => desteBas(i));
  if (!desteDuzen && ISLER[t.is].tut) tekrarla(b, () => {
    const engel = desteEngel(t);
    if (engel) uyar(new Error(engel)); else { if (deste.titre) navigator.vibrate?.(15); ISLER[t.is].tut(t); }
    return false;                         // yinelenmez
  });
  b.onpointerdown = (o) => { if (desteDuzen) surukleBasla(o, b, i); };
  return b;
}
function desteSayfaya(j, behavior = "smooth") { const k = $("deste-sayfalar"); k.scrollTo({ [desteDikey() ? "top" : "left"]: (j + ekSayfa) * (desteDikey() ? k.clientHeight : k.clientWidth), behavior }); }
// öndeki programın sayfası: gecis {no: programın açtığı sayfa, geri: önceki sayfa} | null; hedef: programın sayfası, bağlı değilse -1 -> [yeni gecis, gidilecek sayfa | null]
function desteGecisi(gecis, simdi, hedef) {
  if (hedef >= 0) return simdi === hedef ? [gecis?.no === hedef ? gecis : null, null] : [{ no: hedef, geri: gecis?.no === simdi ? gecis.geri : simdi }, hedef];
  return [null, gecis?.no === simdi ? gecis.geri : null];      // sayfa bu arada elle değiştiyse orada kalır
}
let ondeki = null, gecis = null;
function desteProgram(ad) {
  if (ad === ondeki || !desteAcik || desteDuzen || surukle || !$("deste-form").hidden || $("pencere").open) return;      // iş bitince sonraki yoklamada geçer
  ondeki = ad;
  const hedef = ad ? (deste.programlar || []).findIndex((l) => l.includes(ad)) : -1;
  let git;
  [gecis, git] = desteGecisi(gecis, desteSayfa(), hedef < sayfaSayisi ? hedef : -1);
  if (git !== null) desteSayfaya(git);
}
let sonSayfa = -1;
function desteNokta() {
  if (!$("deste-sayfalar").clientWidth) return;
  const j = desteSayfa();
  if (j !== sonSayfa) { sonSayfa = j; if (deste) desteTazele(); }      // gelinen sayfanın verisi beklemeden okunur
  [...$("deste-noktalar").children].forEach((b, k) => b.toggleAttribute("aria-current", j === k));
}
let sarBekle = 0;
$("deste-sayfalar").addEventListener("scroll", () => {
  desteNokta();
  if (!("onscrollend" in window)) { clearTimeout(sarBekle); sarBekle = setTimeout(desteSar, 150); }      // eski iPhone
}, { passive: true });
$("deste-sayfalar").addEventListener("scrollend", (o) => { if (o.target === o.currentTarget) desteSar(); });      // sayfadaki listelerinki değil
new ResizeObserver(() => { if ($("deste-sayfalar").clientWidth) desteSayfaya(Math.max(0, sonSayfa), "instant"); }).observe($("deste-sayfalar"));      // form kapanınca, telefon dönünce aynı sayfa
$("deste-duzenle").onclick = () => { desteDuzen = !desteDuzen; desteCiz(); };

// yanıt beklenmeden çizilir; kaydedilemezse eski düzene döner
// art arda kayıtlar sırayla gider: her biri öncekinin imzasını taşımalı, yoksa kendi değişikliği başka telefonunki sanılır
let desteImza = "", desteSon = Promise.resolve(), kayitNo = 0;
async function desteKaydet(yeni) {
  const eski = deste, no = ++kayitNo;
  deste = yeni; desteCiz();
  const is = desteSon = desteSon.then(() => eylem("deste_kaydet", { ...yeni, imza: desteImza })).then((d) => { if (d) desteImza = d.imza; return d; });
  const d = await is;
  if (no !== kayitNo) return !!d;         // arkasından yeni kayıt geldi: düzeni o yazar
  const guncel = d || await py("deste").catch(() => null);
  if (no !== kayitNo) return !!d;
  deste = guncel || eski;
  if (!d && guncel && guncel.imza !== desteImza) {      // başka telefonda değişmiş: açık form eski düzene göre
    desteImza = guncel.imza;
    if (!$("deste-form").hidden) formKapat();
  }
  desteYon();
  return !!d;
}

// ---- sürükleyip taşıma ----
let surukle = null, surukleSon = -1e9;    // surukle: {i, x, y, hayalet, kenar}
// ekrandaki noktanın ızgaradaki yeri; ızgaranın dışındaysa -1
function desteYeri(x, y) {
  const k = $("deste-sayfalar").getBoundingClientRect(), { bas, s, r } = sayfalar(deste)[desteSayfa()], sut = Math.floor((x - k.left) / k.width * s), sat = Math.floor((y - k.top) / k.height * r);
  return sut < 0 || sut >= s || sat < 0 || sat >= r ? -1 : bas + sat * s + sut;
}
// tuş bu kadar yaklaşınca komşu sayfaya geçilir; o kenar ışıldar
const kenarPayi = (k) => desteDikey() ? Math.max(48, k.height * .15) : Math.max(72, k.width * .11);
function kenarIsik(yon, k, pay) {
  const b = $("deste-kenar"), dikey = desteDikey(), var_ = !!yon && desteSayfa() + yon >= 0 && desteSayfa() + yon < sayfaSayisi;
  b.hidden = !var_;
  if (var_) Object.assign(b.style, { left: (dikey || yon < 0 ? k.left : k.right - pay) + "px", top: (!dikey || yon < 0 ? k.top : k.bottom - pay) + "px",
    width: (dikey ? k.width : pay) + "px", height: (dikey ? pay : k.height) + "px" });
  if (var_) b.style.setProperty("--yon", dikey ? yon < 0 ? "to top" : "to bottom" : yon < 0 ? "to left" : "to right");
}
const surukleBitti = () => performance.now() - surukleSon < 100;      // bırakınca gelen tıklama formu açmasın
function surukleBasla(o, b, i) {
  if (surukle || !o.isPrimary) return;    // ikinci parmak
  const tutulan = desteYeri(o.clientX, o.clientY);
  const s = { i, x: o.clientX, y: o.clientY, hayalet: null, kenar: 0 };
  b.setPointerCapture(o.pointerId);
  const kenar = () => {                   // kenarda bekleyince komşu sayfa
    const k = $("deste-sayfalar"), j = desteSayfa() + s.yon;
    if (j >= 0 && j < k.children.length) desteSayfaya(j);
    s.kenar = setTimeout(kenar, 900);
  };
  b.onpointermove = (e) => {
    if (e.pointerId !== o.pointerId) return;
    if (!s.hayalet) {
      if (Math.hypot(e.clientX - s.x, e.clientY - s.y) < DOKUNMA_PX) return;
      const k = b.getBoundingClientRect();
      surukle = s;
      s.hayalet = b.cloneNode(true);
      s.hayalet.classList.add("hayalet");
      Object.assign(s.hayalet.style, { left: k.left + "px", top: k.top + "px", width: k.width + "px", height: k.height + "px" });
      document.body.append(s.hayalet);
      b.classList.add("tasiniyor");
    }
    s.hayalet.style.transform = `translate(${e.clientX - s.x}px, ${e.clientY - s.y}px)`;
    const k = $("deste-sayfalar").getBoundingClientRect(), pay = kenarPayi(k), [yer, bas, son] = desteDikey() ? [e.clientY, k.top + pay, k.bottom - pay] : [e.clientX, k.left + pay, k.right - pay];
    const yon = yer < bas ? -1 : yer > son ? 1 : 0;
    if (yon !== s.yon) { clearTimeout(s.kenar); s.yon = yon; kenarIsik(yon, k, pay); if (yon) s.kenar = setTimeout(kenar, 600); }
  };
  const birak = (e) => {
    if (e.pointerId !== o.pointerId) return;
    b.onpointermove = b.onpointerup = b.onpointercancel = null;
    clearTimeout(s.kenar);
    if (!s.hayalet) return;
    s.hayalet.remove(); b.classList.remove("tasiniyor"); kenarIsik(0);
    surukle = null; surukleSon = performance.now();
    const yer = e.type === "pointerup" ? desteYeri(e.clientX, e.clientY) : -1;
    if (yer < 0 || yer === tutulan) return;
    // büyük kare neresinden tutulduysa oradan bırakılır: sol üst yeri bulunur, sayfanın soluna / üstüne taşmaz
    const kare = (k) => { const p = sayfasi(k, deste); return [(k - p.bas) % p.s, Math.floor((k - p.bas) / p.s), p]; };
    const [tx, ty] = kare(tutulan), [ix, iy] = kare(i), [hx, hy, p] = kare(yer);
    const j = p.bas + Math.max(0, hy - (ty - iy)) * p.s + Math.max(0, hx - (tx - ix));
    if (j === i) return;
    const l = desteTasi(deste.tuslar, i, j, deste);
    if (l) desteKaydet({ ...deste, tuslar: l });
    else uyar(new Error("Buraya sığmıyor: sayfada yeterince boş yer yok"));
  };
  b.onpointerup = b.onpointercancel = birak;
}

// ---- alt satırdaki geçişler: ek ekran ve kamera (telefon.js'teki kartların yaptığı) ----
$("deste-ek-ekran").onclick = () => $("ek-ekran-ac").onclick();
$("deste-kamera").onclick = async () => {
  if ($("deste-kamera").classList.contains("secili")) return KABUK.kamera("");
  let yon = localStorage.getItem("kamera-yon") || "on";
  const govde = el("div"), cizYon = () => govde.replaceChildren(desteSira([["on", "Ön kamera"], ["arka", "Arka kamera"]], yon, (d) => { yon = d; cizYon(); }));
  cizYon();
  if (!await pencere("Bu telefon bilgisayarın kamerası olsun", "Başlat", govde)) return;
  localStorage.setItem("kamera-yon", yon);
  KABUK.kamera(yon);
};
// ---- açılış: telefon yatayken ----
const DOKUNMATIK = matchMedia("(pointer: coarse)"), YATAY = matchMedia("(orientation: landscape)");
// görünür alana bakılmaz: dikeyde telefonun klavyesi açılınca o da "yatay" olur
const yatayMi = () => screen.orientation ? screen.orientation.type.startsWith("landscape") : YATAY.matches;
function desteYon() {
  const bagli = $("kod-ekran").hidden && !!anahtar, onceki = desteAcik;
  desteAcik = !!deste && deste.yatay && bagli && !ekEkranAcik && DOKUNMATIK.matches && yatayMi();
  if (desteAcik !== onceki) return void sayfaGecis(EKRAN, "", () => desteYerles(bagli));
  desteYerles(bagli);
}
function desteYerles(bagli) {
  $("deste").hidden = !desteAcik;
  document.body.classList.toggle("deste-acik", desteAcik);
  if (bagli) $("ana").hidden = $("alt-menu").hidden = desteAcik;
  $("deste-bolum").hidden = !deste || !DOKUNMATIK.matches;
  if (deste) {
    $("deste-yatay").classList.toggle("secili", deste.yatay); $("deste-yatay").setAttribute("aria-pressed", deste.yatay);
    $("deste-yatay-durum").textContent = deste.yatay ? "Açık" : "Kapalı";
  }
  uyandir();
  desteCiz();
  if (desteAcik) sesYokla();
}
screen.orientation?.addEventListener("change", desteYon);
YATAY.addEventListener("change", desteYon);

let desteOkunuyor = false;
async function desteOku() {
  if (deste || desteOkunuyor || !anahtar) return desteYon();
  desteOkunuyor = true;
  try { deste = await py("deste"); desteImza = deste.imza; } catch (e) { /* sonraki yoklamada yeniden denenir */ } finally { desteOkunuyor = false; }
  desteYon();
}
// başka telefonda ya da bilgisayarda değişen düzen: yarım iş bitince ve kararmış ekran uyanınca gelir
const desteYarim = () => desteDuzen || surukle || !$("deste-form").hidden || $("pencere").open || desteKaranlik();
async function desteYenile() {
  const no = kayitNo, d = await py("deste").catch(() => null);
  if (!d || no !== kayitNo || desteYarim()) return;
  deste = d; desteImza = d.imza;
  desteYon();
}
function desteYokla(imza) {
  if (imza === null) {                                 // bilgisayarda kapatıldı (Sistem > Özellikler)
    if (deste && !desteYarim()) { deste = null; desteYon(); }
    return;
  }
  if (!deste) return desteOku();
  if (imza && imza !== desteImza && !desteYarim()) desteYenile();
  desteCiz();
}
// yalnızca görünen sayfada onu kullanan tuş varken okunanlar
Object.assign(PARCALAR, {
  calan: { gerek: () => !$("medya").hidden && desteGorunen("muzik"), yaz: calanGeldi, iste: calanOku },
  tel_tuslar: { gerek: () => !!fareAcik && desteGorunur((t) => t.is === "makro"), yaz: (k) => { klavye = k; }, iste: klavyeOku },
  tel_anahtarlar: { gerek: () => !!fareAcik && desteGorunur((t) => t.is === "anahtar"), yaz: (a) => { anahtarlar = a; }, iste: anahtarOku },
});
// beklemeden okur (açılışta, sayfa değişince)
function desteVeri() {
  for (const ad of ["calan", "tel_tuslar", "tel_anahtarlar", "ekran_parlaklik"]) if (PARCALAR[ad].gerek()) PARCALAR[ad].iste().then(desteCiz);
}
function desteTazele() {
  desteVeri(); sesYokla();
  if (desteFanli()) fanYokla();
}
function desteKaranlik() { return !$("deste-karanlik").hidden; }
// şu an ekrandaki sayfada (sağdaki sabit şerit her sayfadadır) f'ye uyan tuş var mı
const desteGorunur = (f) => desteAcik && $("deste-form").hidden && !desteKaranlik()
  && (deste.tuslar.some((t, i) => t && f(t) && sayfasi(i, deste).no === desteSayfa()) || !!deste.yan?.some((t) => t && f(t)));
const desteGorunen = (...d) => desteGorunur((t) => t.is === "widget" && d.includes(t.d));
function desteFanli() { return desteGorunen("isi", "fanlar", "yuk"); }
function desteEkranli() { return desteGorunur((t) => kayMi(t) && t.d === "ekran"); }
function desteSesli() { return desteGorunen("ses", "cikislar", "girisler", "birlikte") || desteGorunur((t) => ["sessiz", "cikis", "giris"].includes(t.is) || sesliKay(t)); }
setInterval(() => { if (!document.hidden && desteAcik && desteGorunen("muzik")) for (const d of $("deste-sayfalar").querySelectorAll(".w-soz")) d.yenile(); }, 400);

// ---- kararma: ekran açık kalırken bir süre dokunulmazsa ----
let karartSayac = 0, kabukHali = "";
function kabukEkran(kisik) {
  // formda da tam ekran: geri tuşları çıkıp düzeni kaydırmasın (klavyenin yerini uygulama açar, 2.18)
  const hal = [desteAcik, desteAcik && deste.acik, desteAcik && kisik];
  if (!EKRANLI || kabukHali === String(hal)) return;
  kabukHali = String(hal);
  KABUK.ekran(...hal);
}
function uyandir() {
  clearTimeout(karartSayac);
  kabukEkran(false);
  if (!desteAcik) $("deste-karanlik").hidden = true;
  if (desteAcik && EKRANLI && deste.acik && deste.karart) karartSayac = setTimeout(karart, deste.karart * 60000);
}
// kararan ekranda loş saat; kayarsa AMOLED ekranda iz bırakmaz
const SAAT = { saat_kay: "yatay", saat_x: 50, saat_y: 50, saat_boy: 22, saat_isik: 54 };      // eski kayıtta olmayan ayarlar (deste.py `SAAT`)
const SAAT_TUR = 180000;                  // bir kenardan ötekine (ms)
// saatin yeri, % [x, y]: 0 bir kenara, 100 öteki kenara dayalı
function saatYeri(d, an) {
  const g = an / SAAT_TUR % 2, yol = 100 * (g > 1 ? 2 - g : g);
  return [d.saat_kay === "yatay" ? yol : d.saat_x, d.saat_kay === "dikey" ? yol : d.saat_y];
}
function karanlikSaat() {
  if (!desteKaranlik()) return;
  const t = $("deste-karanlik").firstChild, d = { ...SAAT, ...deste }, [x, y] = saatYeri(d, Date.now());
  t.textContent = d.karanlik_saat ? saatYazi() : "";
  Object.assign(t.style, { left: x + "%", top: y + "%", transform: `translate(${-x}%, ${-y}%)`, fontSize: d.saat_boy + "vh", color: `hsl(0 0% ${d.saat_isik}%)` });
}
setInterval(karanlikSaat, 1000);
function karart() {
  if ($("pencere").open || desteDuzen || !$("deste-form").hidden) return uyandir();
  $("deste-karanlik").hidden = false;
  karanlikSaat();
  kabukEkran(true);
}
document.addEventListener("pointerdown", () => { if (desteAcik) uyandir(); }, true);
// arkadayken sayaç durur, dönünce ekran aydınlık gelir
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return clearTimeout(karartSayac);
  $("deste-karanlik").hidden = true;
  uyandir();
});
// katman biraz geç kalkar: karanlıktaki dokunuşun tıklaması alttaki tuşa düşmesin
$("deste-karanlik").onpointerup = $("deste-karanlik").onpointercancel = () => setTimeout(() => {
  $("deste-karanlik").hidden = true;
  yokla(); if (deste) desteTazele();      // karanlıkta seyrek okunuyordu
}, 350);
