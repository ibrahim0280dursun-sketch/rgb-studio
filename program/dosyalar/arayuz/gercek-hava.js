// Seçilen şehrin gerçek havası (Open-Meteo.com). Duvar kağıdının içine de kopyalanır (proje.py), telefon sayfası da yükler.
// Dışarıya yalnızca ilin 0,1 dereceye yuvarlanmış konumu gider (~10 km); şehri kullanıcı seçer, konum aranmaz.
// Veri CC BY 4.0: göründüğü yerde HAVA_KAYNAK yazılmalı.

const HAVA_KAYNAK = "Open-Meteo.com";
const HAVA_SURE = { tazele: 20 * 60e3, tekrar: 5 * 60e3, eski: 3 * 3600e3 };      // ms; tekrar: olmayan istekten sonra, eski: bundan sonra veri yok sayılır
const SEHIR = {                                              // il: [enlem, boylam]
  Adana: [37, 35.3], "Adıyaman": [37.8, 38.3], Afyonkarahisar: [38.8, 30.5], "Ağrı": [39.7, 43.1], Aksaray: [38.4, 34], Amasya: [40.7, 35.8], Ankara: [39.9, 32.9], Antalya: [36.9, 30.7], Ardahan: [41.1, 42.7],
  Artvin: [41.2, 41.8], "Aydın": [37.8, 27.8], "Balıkesir": [39.6, 27.9], "Bartın": [41.6, 32.3], Batman: [37.9, 41.1], Bayburt: [40.3, 40.2], Bilecik: [40.1, 30], "Bingöl": [38.9, 40.5], Bitlis: [38.4, 42.1],
  Bolu: [40.7, 31.6], Burdur: [37.7, 30.3], Bursa: [40.2, 29.1], "Çanakkale": [40.1, 26.4], "Çankırı": [40.6, 33.6], "Çorum": [40.5, 35], Denizli: [37.8, 29.1], "Diyarbakır": [37.9, 40.2], "Düzce": [40.8, 31.2],
  Edirne: [41.7, 26.6], "Elazığ": [38.7, 39.2], Erzincan: [39.7, 39.5], Erzurum: [39.9, 41.3], "Eskişehir": [39.8, 30.5], Gaziantep: [37.1, 37.4], Giresun: [40.9, 38.4], "Gümüşhane": [40.5, 39.5], "Hakkâri": [37.6, 43.7],
  Hatay: [36.2, 36.2], "Iğdır": [39.9, 44], Isparta: [37.8, 30.6], "İstanbul": [41, 29], "İzmir": [38.4, 27.1], "Kahramanmaraş": [37.6, 36.9], "Karabük": [41.2, 32.6], Karaman: [37.2, 33.2], Kars: [40.6, 43.1],
  Kastamonu: [41.4, 33.8], Kayseri: [38.7, 35.5], Kilis: [36.7, 37.1], "Kırıkkale": [39.8, 33.5], "Kırklareli": [41.7, 27.2], "Kırşehir": [39.1, 34.2], Kocaeli: [40.8, 29.9], Konya: [37.9, 32.5], "Kütahya": [39.4, 30],
  Malatya: [38.4, 38.3], Manisa: [38.6, 27.4], Mardin: [37.3, 40.7], Mersin: [36.8, 34.6], "Muğla": [37.2, 28.4], "Muş": [38.7, 41.5], "Nevşehir": [38.6, 34.7], "Niğde": [38, 34.7], Ordu: [41, 37.9], Osmaniye: [37.1, 36.2],
  Rize: [41, 40.5], Sakarya: [40.8, 30.4], Samsun: [41.3, 36.3], "Şanlıurfa": [37.2, 38.8], Siirt: [37.9, 41.9], Sinop: [42, 35.2], "Şırnak": [37.5, 42.5], Sivas: [39.7, 37], "Tekirdağ": [41, 27.5], Tokat: [40.3, 36.6],
  Trabzon: [41, 39.7], Tunceli: [39.1, 39.5], "Uşak": [38.7, 29.4], Van: [38.5, 43.4], Yalova: [40.7, 29.3], Yozgat: [39.8, 34.8], Zonguldak: [41.5, 31.8],
};
const sehirler = () => Object.keys(SEHIR).sort((a, b) => a.localeCompare(b, "tr"));
const sehirVar = (sehir) => Array.isArray(SEHIR[sehir]);

// WMO hava kodu -> [hava.js efekti, adı, simgesi]; tanınmayan kodda efekt yok
const HAVA_KODU = {};
for (const [kodlar, ...v] of [[[0], "yok", "Açık", "☀️"], [[1], "yok", "Az bulutlu", "🌤️"], [[2], "yok", "Parçalı bulutlu", "⛅"], [[3], "yok", "Kapalı", "☁️"], [[45, 48], "sis", "Sisli", "🌫️"],
  [[51, 53, 55, 56, 57], "yagmur", "Çisenti", "🌦️"], [[61, 63, 80, 81], "yagmur", "Yağmurlu", "🌧️"], [[65, 82], "yagmur", "Kuvvetli yağmur", "🌧️"], [[66, 67], "yagmur", "Donan yağmur", "🌧️"],
  [[71, 73, 77, 85], "kar", "Kar yağışlı", "🌨️"], [[75, 86], "kar", "Yoğun kar", "❄️"], [[95, 97], "firtina", "Fırtına", "⛈️"], [[96, 99], "firtina", "Dolulu fırtına", "⛈️"]])
  for (const k of kodlar) HAVA_KODU[k] = v;
const havaKodu = (kod) => HAVA_KODU[kod] || ["yok", "Bilinmiyor", "🌡️"];

const havaSimge = (h) => h.gunduz === false && h.kod < 2 ? "🌙" : havaKodu(h.kod)[2];

// Şehrin yerel saatiyle yazılmış tahminler; telefon yalnızca şu anı ister, onda listeler boştur
const havaListe = (l, alanlar) => (l?.time || []).map((z, i) => ({ z, ...Object.fromEntries(Object.entries(alanlar).map(([ad, k]) => [ad, l[k]?.[i]])) }));
function havaTahmin(g) {
  return { hissedilen: g.apparent_temperature, nem: g.relative_humidity_2m, ruzgar: g.wind_speed_10m, yon: g.wind_direction_10m,
    saatler: havaListe(g.hourly, { derece: "temperature_2m", kod: "weather_code", gunduz: "is_day", yagis: "precipitation_probability" }).map(s => ({ ...s, gunduz: s.gunduz !== 0 })),
    gunler: havaListe(g.daily, { kod: "weather_code", cok: "temperature_2m_max", az: "temperature_2m_min", dogus: "sunrise", batis: "sunset" }) };
}

const havaKayit = new Map();                                 // şehir -> {derece, kod, gunduz, an: okunduğu an, deneme: son isteğin anı, ...havaTahmin}
function havaKaydi(sehir) {
  let k = havaKayit.get(sehir);
  if (!k) {
    try { k = JSON.parse(localStorage.getItem("hava2-" + sehir)); } catch (e) { /* bozuk kayıt ya da depo kapalı */ }
    havaKayit.set(sehir, k = { an: 0, ...k, deneme: 0 });
  }
  return k;
}
const havaYas = (an) => Math.abs(Date.now() - an);           // saat geri alınırsa da veri sonsuza dek taze sayılmaz

// Şehrin son bilinen havası; hiç okunmadıysa ya da çok eskiyse null.
function havaSimdi(sehir) {
  const k = sehirVar(sehir) && havaKaydi(sehir);
  return k && havaYas(k.an) < HAVA_SURE.eski ? k : null;
}

async function havaGetir(enlem, boylam) {
  const y = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${enlem}&longitude=${boylam}&current=temperature_2m,weather_code,is_day,apparent_temperature,relative_humidity_2m,wind_speed_10m,wind_direction_10m`
    + "&hourly=temperature_2m,weather_code,is_day,precipitation_probability&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset&forecast_hours=28&forecast_days=7&timezone=auto", { credentials: "omit", referrerPolicy: "no-referrer" });
  if (!y.ok) throw new Error("Hava okunamadı: " + y.status);
  const { current, hourly, daily } = await y.json();
  return { ...current, hourly, daily };
}
// Sık çağrılabilir: yalnızca süresi gelince sorar. Olmazsa son bilinen hava kalır. getir: telefon bilgisayar üzerinden okur.
async function havaTazele(sehir, getir = havaGetir) {
  const k = sehirVar(sehir) && havaKaydi(sehir);
  if (!k || havaYas(k.an) < HAVA_SURE.tazele || havaYas(k.deneme) < HAVA_SURE.tekrar) return;
  k.deneme = Date.now();
  try {
    const g = await getir(...SEHIR[sehir]), { temperature_2m: derece, weather_code: kod, is_day } = g;
    if (!Number.isFinite(derece) || !Number.isInteger(kod)) return;
    Object.assign(k, { derece, kod, gunduz: is_day !== 0, ...havaTahmin(g), an: Date.now() });
    localStorage.setItem("hava2-" + sehir, JSON.stringify(k));
  } catch (e) { /* internet yok: HAVA_SURE.tekrar sonra yeniden denenir */ }
}

// Ekrana yazılacaklar
function havaYazi(sehir) {
  const h = havaSimdi(sehir);
  if (!h) return { derece: "–", ad: sehirVar(sehir) ? "Hava bilgisi yok" : "Şehir seç", simge: "" };
  const [, ad] = havaKodu(h.kod);
  return { derece: Math.round(h.derece) + "°", ad, simge: havaSimge(h), an: h.an };
}
