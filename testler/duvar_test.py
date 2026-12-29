"""Duvar Kağıdı sayfası: ekranlar, kütüphane, scene.pkg, kaydet / aç, dosya sunucusu; Node varsa çizim ve video testleri de çalışır."""

import base64
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock
import urllib.error
import urllib.request

TEST = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(TEST), "program", "dosyalar"))
from PIL import Image
from studio import duvar, duvar_studio
from studio.duvar_studio import ekran, kutuphane, proje
from studio.kopru_gorunum import KopruGorunum


def _s(b):
    return struct.pack("<I", len(b)) + b


def paket(dosyalar):
    bas, govde = _s(b"PKGV0001") + struct.pack("<I", len(dosyalar)), b""
    for ad, d in dosyalar.items():
        bas += _s(ad.encode()) + struct.pack("<II", len(govde), len(d))
        govde += d
    return bas + govde


def doku(w, h, tw, th, veri, acik, bayrak=2):
    return (b"TEXV0005\0TEXI0001\0" + struct.pack("<7i", 0, bayrak, tw, th, w, h, 0) + b"TEXB0002\0"
            + struct.pack("<iiiiiII", 1, 1, tw, th, 1, acik, len(veri)) + veri)


def lz4_tekrar(oruntu, boyut):
    """oruntu'yu boyut kadar tekrarlayan LZ4 bloğu (sonu 5 düz bayt)."""
    n = boyut - len(oruntu) - 5 - 4
    c = bytes([len(oruntu) << 4 | 15]) + oruntu + struct.pack("<H", len(oruntu))
    n -= 15
    c += b"\xff" * (n // 255) + bytes([n % 255])
    return c + bytes([5 << 4]) + (oruntu * 3)[(boyut - 5) % len(oruntu):][:5]


EDGE = next((p for p in (os.path.join(os.environ.get(k, ""), r"Microsoft\Edge\Application\msedge.exe")
                         for k in ("ProgramFiles(x86)", "ProgramFiles")) if os.path.exists(p)), None)
# Gökyüzü 60 (solda dağa doğru kararır), dağ 20 (arada yumuşak geçiş), bir yıldız, sağda bir ton açık gökyüzü. [önceki adım, son adım] karşılaştırılır.
NET_DENE = r"""
let c; try {
  const k = document.createElement("canvas"); k.width = 240; k.height = 120; const x = k.getContext("2d"), kutu = (r, ...a) => { x.fillStyle = `rgb(${r},${r},${r})`; x.fillRect(...a); };
  kutu(60, 0, 0, 240, 120); kutu(62, 160, 0, 80, 80); for (let i = 0; i < 8; i++) kutu(88 - i * 4, 0, 72 + i, 150, 1);
  kutu(47, 0, 80, 240, 1); kutu(33, 0, 81, 240, 1); kutu(20, 0, 82, 240, 38); kutu(200, 50, 30, 1, 1);
  const n = new Net(document.createElement("canvas"), () => {}), g = n.g, en = 480, boy = 240;
  n.boyutla(en, boy); n.yukle(k); n.ciz([0, 0, 240, 120]);
  const al = c => { g.bindFramebuffer(g.FRAMEBUFFER, c); const p = new Uint8Array(en * boy * 4); g.readPixels(0, 0, en, boy, g.RGBA, g.UNSIGNED_BYTE, p); return (x, y) => p[((boy - 1 - y) * en + x) * 4]; };
  const iki = [al(n.aralar[1].cerceve), al(null)], son = iki[1], say = (a, b, f) => Array.from({ length: b - a }, (_, i) => f(a + i));
  const ort = (p, a, b) => { let t = 0; for (let y = 20; y < 120; y++) for (let x = a; x < b; x++) t += p(x, y); return t / 100 / (b - a); };
  c = JSON.stringify({ kenar: iki.map(p => Math.max(...say(150, 175, y => p(200, y - 1) - p(200, y)))), yildiz: iki.map(p => Math.max(...say(96, 107, x => Math.max(...say(56, 67, y => p(x, y)))))),
hale: Math.max(...say(148, 159, y => Math.max(...say(180, 280, x => son(x, y) - iki[0](x, y))))), enKoyu: Math.min(...say(0, 240, y => Math.min(...say(0, 480, x => son(x, y))))),
    basamak: iki.map(p => ort(p, 322, 328) - ort(p, 312, 318)) });
} catch (e) { c = e.message; }
document.body.innerHTML = "<pre>" + c + "</pre>";
"""


# Bütün modeller ve hava efektleri gerçek tarayıcıda, duvar kağıdındaki gibi kurulur; eski tasarımın öğeleri yeni ayarlardan etkilenmez.
MODEL_DENE = r"""
const sorun = []; addEventListener("error", e => sorun.push(e.message)); addEventListener("unhandledrejection", e => sorun.push(String(e.reason)));
(async () => { try {
  const R = "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="36"><path fill="#38bdf8" d="M0 0h64v36H0z"/></svg>');
  havaKayit.set("Ankara", { ...ornekHava(new Date(2026, 11, 28, 9)), an: Date.now(), deneme: 0, derece: 7, kod: 61, gunduz: true });
  const kok = document.body.appendChild(document.createElement("div")), s = new Sahne(kok, false), ses = Array.from({ length: 128 }, (_, i) => i % 7 / 7);
  const ogeler = Object.entries(MODEL).flatMap(([tur, m]) => Object.keys(m).map(model => ({ tur, model, ekran: 0, ...(tur === "resim" ? { dosya: R } : {}) })));
  ogeler.push({ tur: "metin", metin: "a b\nc", ekran: 0, egri: 40, canli: "dalga", ikirenk: true }, { tur: "resim", dosya: R, ekran: 0, maske: "kalp", cer: 5, erime: 20, sepya: 40 });
  await s.yukle({ ekranlar: [{ x: 0, y: 0, w: 1280, h: 720, yogunluk: 4 }], arka: { tur: "resim" }, parallax: 0, net: false, ogeler, hava: { sehir: "Ankara" } }, R);
  s.olay("MediaProperties", { title: "Şarkı", artist: "Kişi" }); s.olay("MediaThumbnail", { thumbnail: R }); s.olay("MediaPlayback", { state: 1 }); s.olay("MediaTimeline", { position: 30, duration: 120 }); s.olay("Audio", ses);
  s.olay("MediaPlayback", { state: 2 });
  await Promise.all([...kok.querySelectorAll("img")].map(i => i.decode().catch(() => 0)));
  s.t.ogeler.forEach((o, i) => { const e = s.ogeler[i]; if (e.offsetWidth < 8 || e.offsetHeight < 8) sorun.push(`${o.tur} ${o.model}: boş`); });
  const bul = (t, m) => s.ogeler[s.t.ogeler.findIndex(o => o.tur === t && o.model === m)], y = bul("metin", "duz"), r = bul("resim", "duz").querySelector("img");
  if (bul("muzik", "sure").querySelector(".sureler s").textContent !== "0:30") sorun.push("süre");
  if (y.firstChild.childElementCount || y.firstChild.className !== "ds-ic ds-metin ds-suz") sorun.push("düz yazı bölündü");
  const an = new Date(2026, 11, 28, 9, 5, 7), yazilar = i => ogeYaz(s.ogeler[i], s.t.ogeler[i], an, s.sarki), goz = new MutationObserver(() => 0);
  s.t.ogeler.forEach((o, i) => {                           // aynı anda ikinci yazış hiçbir yazıyı yeniden koymaz
    if (o.tur === "cubuk") return;
    yazilar(i); goz.observe(s.ogeler[i], { childList: true, characterData: true, subtree: true }); yazilar(i);
    if (goz.takeRecords().length) sorun.push(`${o.tur} ${o.model}: aynı yazı yeniden kondu`); goz.disconnect();
  });
  const asil = getComputedStyle, cb = s.ogeler[s.t.ogeler.findIndex(o => o.tur === "cubuk" && o.model === "cubuk")], bo = { ...OGE_ILK.cubuk, model: "cubuk", renk: "#ff0000" }; let sorulan = 0;
  window.getComputedStyle = (...a) => { sorulan++; return asil(...a); };
  const sor = ek => { sorulan = 0; sesCiz(cb, { ...bo, ...ek }, ses); return sorulan; }, r0 = [sor({ efekt: "gokkusagi" }), sor({ otoRenk: "sarki" }), sor({}), sor({ renk: "#00ff00" })];
  window.getComputedStyle = asil;
  if (r0.join() !== "1,1,0,0") sorun.push("ses rengi: " + r0);
  const cc = cb.querySelector("canvas"), pk = cc.getContext("2d").getImageData(0, 0, cc.width, cc.height).data; let yesil = 0;
  for (let i = 0; i < pk.length; i += 4) if (pk[i + 3] > 200) { if (pk[i] || pk[i + 1] < 250) { sorun.push("ses rengi ayarı izlemiyor"); break; } yesil++; }
  if (!yesil) sorun.push("ses çubuğu boş");
  if (golge_(OGE_ILK.metin) !== "drop-shadow(0em 0.03em 0.09em #000000bb)") sorun.push("eski gölge değişti");
  if (!golge_({ ...OGE_ILK.metin, golgeRenk: "#00000080" }).endsWith("#0000005e)")) sorun.push("gölgenin görünürlüğü işlenmedi");
  if (r.style.filter || r.style.transform || r.style.objectFit) sorun.push("düz resim değişti");
  if (bul("hava", "kart").innerText.replace(/\s+/g, " ") !== "7° Yağmurlu Ankara Open-Meteo.com") sorun.push("hava öğesi: " + bul("hava", "kart").innerText);
  for (const [m, parca] of Object.entries({ simge: "Yağmurlu", rozet: "7° Ankara", ayrinti: "%55", saatlik: "Şimdi", gunluk: "Bugün", hafta: "Pazar", egri: "Yağmurlu", yagis: "Yağış en çok", gunes: "13 sa 15 dk", ruzgar: "Kuzeybatıdan" })) {
    const yazi = bul("hava", m).textContent.replace(/\s+/g, " ");
    if (!yazi.includes(parca) || !yazi.includes("Ankara") || !yazi.endsWith("Open-Meteo.com") || /NaN|undefined|null|Infinity/.test(bul("hava", m).innerHTML)) sorun.push(`hava ${m}: ${yazi}`);
    const bos = ogeKur({ ...OGE_ILK.hava, model: m }); ogeYaz(bos, { ...OGE_ILK.hava, model: m }, an, { sehir: "" }); if (!bos.textContent.startsWith("Şehir seç")) sorun.push(`hava ${m} şehirsiz: ${bos.textContent}`);
  }
  for (const tur of Object.keys(HAVA)) { s.t.hava = { ...HAVA_ILK, sehir: "Ankara", yogunluk: 200, tur, renk: HAVA[tur].renk }; s.yerlestir(); if (tur === "yok") continue; s.hava.T = 40; while (tur === "firtina" && !simsek(s.hava.T)) s.hava.T += .05; s.hava.ciz();
    const c = s.hava.tuval[0]; if (!c.getContext("2d").getImageData(0, 0, c.width, c.height).data.some(v => v)) sorun.push("hava boş: " + tur); }
} catch (e) { sorun.push(e.stack); }
document.body.innerHTML = "<pre>" + JSON.stringify(sorun).replace(/</g, "&lt;") + "</pre>"; })();
"""


def edge_calistir(dosyalar, betik, *secenek):
    """Editörün js dosyalarını ve betiği Edge'de çalıştırır; betiğin <pre> içine yazdığını verir."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as k:
        kod = ""
        for js in dosyalar:
            with open(os.path.join(TEST, "..", "program", "dosyalar", "arayuz", "duvar", js), encoding="utf-8") as f:
                kod += f"<script>{f.read()}</script>"
        with open(os.path.join(k, "a.html"), "w", encoding="utf-8") as f:
            f.write(f"<!doctype html><meta charset=utf-8><body>{kod}<script>{betik}</script>")
        r = subprocess.run([EDGE, "--headless=new", "--inprivate", "--enable-automation", "--disable-extensions", "--no-first-run", "--enable-unsafe-swiftshader", "--user-data-dir=" + os.path.join(k, "p"), *secenek,
                            "--dump-dom", "file:///" + os.path.join(k, "a.html").replace("\\", "/")], capture_output=True, timeout=60)
    m = re.search(r"<pre>(.*?)</pre>", r.stdout.decode("utf-8", "replace"), re.S)
    assert m, r.stderr[-500:]
    return m[1]


class Testler(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.k = self._t.name

    def test_ekranlar_okunur(self):
        e = ekran.ekranlar()
        self.assertTrue(e and e[0]["birincil"] and all(x["w"] > 0 and x["h"] > 0 for x in e))

    def test_kutuphane(self):
        """Elle seçilen klasörden de Wallpaper Engine ve indirilenler bulunur."""
        we, atolye = os.path.join(self.k, "steamapps", "common", "wallpaper_engine"), os.path.join(self.k, "steamapps", "workshop", "content", "431960")
        for klasor, tur in ((os.path.join(we, "projects", "myprojects", "duvar-studio-1"), "web"), (os.path.join(atolye, "11"), "scene"), (os.path.join(atolye, "12"), "application")):
            os.makedirs(klasor)
            with open(os.path.join(klasor, "project.json"), "w") as f:
                json.dump({"type": tur, "title": tur}, f)
        for yol in (os.path.join(we, "wallpaper64.exe"), os.path.join(we, "projects", "myprojects", "duvar-studio-1", "tasarim.js")):
            open(yol, "w").close()
        eski, duvar.OZEL = duvar.OZEL, atolye
        self.addCleanup(setattr, duvar, "OZEL", eski)
        self.assertEqual(kutuphane.we_klasoru(), we)
        self.assertEqual([(d["ad"], d["tur"]) for d in kutuphane.liste()], [("web", "bizim"), ("scene", "scene")])

    def test_kapaninca_temizlik(self):
        k = duvar_studio.Duvar(None)
        k._kapat()                                                    # hiç kullanılmadıysa klasör kurulmaz
        self.assertNotIn("_gecici", vars(k))
        yol = k._gecici.name
        k._kapat()
        self.assertFalse(os.path.exists(yol))

    def _sahne(self, tex):
        yol = os.path.join(self.k, "scene.pkg")
        with open(yol, "wb") as f:
            f.write(paket({"scene.json": json.dumps({"objects": [{"text": "x"}, {"image": "models/a.json"}]}).encode(),
                           "models/a.json": b'{"material": "materials/a.json"}',
                           "materials/a.json": b'{"passes": [{"textures": ["a"]}]}', "materials/a.tex": tex}))
        return yol

    def test_sahne_gorseli(self):
        renk = bytes((10, 20, 30, 255))
        boy = 1024 * 512 * 4
        yol = kutuphane.sahne_gorseli(self._sahne(doku(1000, 500, 1024, 512, lz4_tekrar(renk, boy), boy)), os.path.join(self.k, "g"))
        with Image.open(yol) as im:
            self.assertEqual((im.size, im.getpixel((999, 499))), ((1000, 500), (10, 20, 30, 255)))

    def test_animasyon_kareleri_alinmaz(self):
        boy = 1024 * 512 * 4
        with self.assertRaises(ValueError):
            kutuphane.sahne_gorseli(self._sahne(doku(1000, 500, 1024, 512, lz4_tekrar(bytes((10, 20, 30, 255)), boy), boy, 6)), os.path.join(self.k, "a"))

    def test_sahne_adresi(self):
        """Temanın arka planı: sahnenin ana görseli JPEG verilir; çıkarılamıyorsa ya da sahne değilse 404 (sayfa önizlemede kalır)."""
        boy = 1024 * 512 * 4
        iyi = self._sahne(doku(1000, 500, 1024, 512, lz4_tekrar(bytes((10, 20, 30, 255)), boy), boy))
        bozuk = os.path.join(self.k, "bozuk.pkg")
        with open(bozuk, "wb") as f:
            f.write(b"abc")
        eski, duvar._son = duvar._son, {"1": {"paket": iyi}, "2": {"paket": bozuk}, "3": {"paket": None}}
        self.addCleanup(setattr, duvar, "_son", eski)
        with urllib.request.urlopen(duvar.adres("1", "gorsel")) as c:
            self.assertEqual(c.headers["Content-Type"], "image/jpeg")
            with Image.open(c) as im:
                self.assertEqual((im.format, im.size), ("JPEG", (1000, 500)))
        for kimlik in ("2", "3", "4"):
            with self.assertRaises(urllib.error.HTTPError) as h:
                urllib.request.urlopen(duvar.adres(kimlik, "gorsel"))
            self.assertEqual(h.exception.code, 404)

    def test_bozuk_sahne(self):
        for icerik in (b"", b"abc", b"\xff" * 64, paket({"scene.json": b"[]"}), paket({"scene.json": b"{}"})):
            yol = os.path.join(self.k, "b.pkg")
            with open(yol, "wb") as f:
                f.write(icerik)
            with self.assertRaises(ValueError):
                kutuphane.sahne_gorseli(yol, os.path.join(self.k, "b"))
        with self.assertRaises(ValueError):
            kutuphane.sahne_gorseli(self._sahne(doku(1000, 500, 1024, 512, b"\x1f\x00\x05\x00", 1024 * 512 * 4)), os.path.join(self.k, "c"))

    def test_kaydet_oku(self):
        a, b = os.path.join(self.k, "a.png"), os.path.join(self.k, "b.jpg")
        Image.new("RGB", (64, 32), "red").save(a)
        Image.new("RGB", (64, 32), "blue").save(b)
        t = {"ad": "Deneme ı", "ekranlar": [], "ogeler": [], "arka": {"x": 1}}
        k = proje.kaydet(t, a, kok=self.k)
        t2, arka = proje.oku(k)
        self.assertEqual((t2["ad"], t2["arka"]["x"], t2["arka"]["tur"]), ("Deneme ı", 1, "resim"))
        self.assertEqual(proje.kaydet(t2, arka, k), k)                # aynı görselle yeniden kayıt
        self.assertTrue(os.path.isfile(arka))
        proje.kaydet(t2, b, k)
        self.assertEqual(sum(d.startswith("arka-") for d in os.listdir(k)), 1)
        self.assertTrue(proje.oku(k)[1].endswith(".jpg"))
        with open(os.path.join(k, "index.html"), encoding="utf-8") as f:
            for js in re.findall(r'src="([^"]+)"', f.read()):
                self.assertTrue(os.path.isfile(os.path.join(k, js)), js)
        g = os.path.join(self.k, "g.gif")
        Image.new("RGB", (8, 8), "red").save(g, save_all=True, append_images=[Image.new("RGB", (8, 8), "blue")])
        self.assertEqual([proje.hareketli_mi(x) for x in (g, a, __file__)], [True, False, False])

    def test_ekler(self):
        a, r = os.path.join(self.k, "a.png"), os.path.join(self.k, "r.png")
        Image.new("RGB", (8, 8), "red").save(a)
        Image.new("RGBA", (8, 8), (0, 255, 0, 90)).save(r)
        k = duvar_studio.Duvar(None)
        self.addCleanup(k._kapat)
        e, f = k._ek(r), k._ek(a)
        os.remove(r)                                                  # asıl dosya silinse de kayıt çalışır
        t = {"ekranlar": [], "arka": {}, "on": {**f, "buyuk": 90}, "ogeler": [{"tur": "saat"}, {"tur": "resim", **e}, {"tur": "resim", **e}]}
        p = proje.kaydet(t, a, kok=self.k, ekler=k._dosyalar)
        ekler = lambda: sorted(d for d in os.listdir(p) if d.startswith("ek-"))
        self.assertEqual(len(ekler()), 2)                             # aynı resim bir kez
        t2 = proje.oku(p)[0]
        self.assertEqual([set(x) for x in proje.resimler(t2)], [{"tur", "dosya"}, {"tur", "dosya"}, {"dosya", "buyuk"}])
        k._liste = {"x": {"tur": "bizim", "klasor": p, "ad": "d"}}
        s = k.ac("x")
        self.assertEqual((len(s["tasarim"]["ogeler"]), s["eksik"]), (3, False))
        proje.kaydet({**t, "on": None, "ogeler": []}, a, p, ekler=k._dosyalar)
        self.assertEqual(ekler(), [])
        proje.kaydet(s["tasarim"], a, p, ekler=k._dosyalar)            # silip kaydettikten sonra geri alma
        self.assertEqual(len(ekler()), 2)
        os.remove(os.path.join(p, t2["on"]["dosya"]))
        s = k.ac("x")
        self.assertEqual((s["tasarim"]["on"], s["eksik"], len(s["tasarim"]["ogeler"])), (None, True, 3))
        with self.assertRaises(ValueError):
            k._ek(__file__)

    def test_fontlar(self):
        a, f, g = (os.path.join(self.k, x) for x in ("a.png", "Güzel.ttf", "gizli.txt"))
        Image.new("RGB", (8, 8), "red").save(a)
        for yol in (f, g):
            with open(yol, "wb") as d:
                d.write(b"\0\1\0\0" + yol.encode())
        t = {"ekranlar": [], "arka": {}, "ogeler": [{"tur": "saat", "font": x} for x in ("Güzel", "Güzel", "../gizli.txt", g, "Silinmiş", "Arial", None)]}
        p = proje.kaydet(t, a, kok=self.k, fontlar={"Güzel": f, "Silinmiş": f + ".yok", "Kullanılmayan": g})
        yazili, klasorde = lambda: proje.oku(p)[0]["fontlar"], lambda: [d for d in os.listdir(p) if d.startswith("font-")]
        self.assertEqual(([x[::2] for x in yazili()], klasorde()), ([["Güzel", False]], [yazili()[0][1]]))      # yalnızca eklenmiş ve kullanılan; yol gibi ad dosya kopyalatmaz
        proje.kaydet({**t, "ogeler": []}, a, p, fontlar={"Güzel": f})
        self.assertEqual((yazili(), klasorde()), ([], []))

    def test_web(self):
        w = os.path.join(self.k, "indirilen")
        os.makedirs(os.path.join(w, "alt"))
        for ad, d in (("project.json", b'{"type": "web", "file": "alt/index.html", "general": {"properties": {"a": {"type": "bool", "value": true}}}}'),
                      ("alt/index.html", b"<!DOCTYPE html><html><head lang='x'><title>a</title>"), ("gizli.txt", b"x")):
            with open(os.path.join(w, ad), "wb") as f:
                f.write(d)
        sayfa, ayar = kutuphane.web_sayfasi(w)
        self.assertEqual((sayfa, ayar["a"]["value"]), ("alt/index.html", True))
        g = os.path.join(self.k, "gecici")
        proje.web_hazirla(w, sayfa, g)
        k = proje.kaydet({"ekranlar": [], "ogeler": [], "arka": {"sayfa": sayfa}}, g, kok=self.k)
        t, arka = proje.oku(k)
        self.assertEqual((t["arka"]["tur"], os.path.isfile(os.path.join(k, t["arka"]["dosya"]))), ("web", True))
        with open(os.path.join(arka, sayfa), "rb") as f:
            self.assertIn(b"<head lang='x'><script src=\"../ds-kopru.js\"></script><title>", f.read())
        self.assertTrue(os.path.isfile(os.path.join(arka, "ds-kopru.js")))
        self.assertTrue(os.path.isfile(os.path.join(k, "web.js")))
        proje.kaydet(t, arka, k)                                      # aynı sayfayla yeniden kayıt
        self.assertEqual(sum(d.startswith("arka-") for d in os.listdir(k)), 1)
        self.assertFalse(os.path.exists(os.path.join(w, "ds-kopru.js")))
        yol = lambda a: duvar_studio._dosya_yolu({"k": arka}, a)
        self.assertTrue(yol("/k/alt/index.html?a=1").endswith("index.html"))
        for kotu in ("/k/../tasarim.js", "/k/..%2ftasarim.js", "/k/%2e%2e/project.json", "/k/C:/Windows/win.ini", "/x/alt/index.html"):
            self.assertEqual(yol(kotu), "", kotu)
        for kotu in ("../x.html", "yok.html", "C:/Windows/win.ini"):
            with open(os.path.join(w, "project.json"), "w") as f:
                json.dump({"file": kotu}, f)
            with self.assertRaises(ValueError):
                kutuphane.web_sayfasi(w)

    def _we(self):
        """Sahte Wallpaper Engine klasörü; içindeki projeler kutuphane.liste'den çıkar."""
        we = os.path.join(self.k, "steamapps", "common", "wallpaper_engine")
        os.makedirs(os.path.join(we, "projects", "myprojects"))
        open(os.path.join(we, "wallpaper64.exe"), "w").close()
        for ad, deger in (("steam_kutuphaneleri", lambda: [self.k]), ("OZEL", "")):
            y = mock.patch.object(duvar, ad, deger)
            y.start()
            self.addCleanup(y.stop)
        return we

    def test_onizleme(self):
        """Videolu tasarımın önizlemesini sayfa çeker; önizlemesiz kaydedilmiş olana listelenince sonradan konur."""
        self._we()
        a, v = os.path.join(self.k, "a.png"), os.path.join(self.k, "v.webm")
        Image.new("RGB", (640, 360), "red").save(a)
        with open(v, "wb") as f:
            f.write(b"video")
        with open(a, "rb") as f:
            kare = "data:image/png;base64," + base64.b64encode(f.read()).decode()
        k = duvar_studio.Duvar(None)
        self.addCleanup(k._kapat)
        t = {"ad": "V", "ekranlar": [{}, {}], "ogeler": [], "arka": {}}
        p = proje.kaydet(t, v)
        tasarim = proje.oku(p)[0]
        d, = k.kutuphane()
        self.assertEqual((d["onizleme"], d["ekran"], d["kare"]["video"]), ("", 2, True))
        k.onizleme(d["kimlik"], "data:,bozuk")
        k.onizleme(d["kimlik"], "")
        d, = k.kutuphane()
        self.assertEqual(d["onizleme"], "")
        k.onizleme(d["kimlik"], kare)
        d, = k.kutuphane()
        with urllib.request.urlopen(d["onizleme"]) as c, Image.open(c) as im:
            self.assertEqual(im.size, (512, 288))
        self.assertEqual((d["kare"], proje.oku(p)[0]), (None, tasarim))
        os.remove(os.path.join(p, "preview.jpg"))
        proje.kaydet(t, v, p, kare=k._resim(kare))                    # yeni kayıtta hemen
        self.assertTrue(k.kutuphane()[0]["onizleme"])
        # ekran sayısı değişince kaydedilen, ötekinin üstüne yazmaz; geri dönünce yine kendi klasörüne yazılır
        r = k.ac(k.kutuphane()[0]["kimlik"])
        kaydet = lambda n: k.kaydet({**r["tasarim"], "ekranlar": [{}] * n}, r["arka"]["kimlik"], False)["mesaj"]
        self.assertIn("3 ekranlı düzen ayrıca", kaydet(3))
        self.assertNotIn("ayrıca", kaydet(2) + kaydet(3))
        self.assertEqual(sorted(d["ekran"] for d in k.kutuphane()), [2, 3])
        self.assertEqual(len(proje.oku(p)[0]["ekranlar"]), 2)

    def test_sil(self):
        """Yalnızca kendi yaptığımız silinir; masaüstünde ya da düzenleyicide açık olan kalır."""
        we, a, atilan = self._we(), os.path.join(self.k, "a.png"), []
        Image.new("RGB", (8, 8)).save(a)
        t = {"ad": "A", "ekranlar": [{}], "ogeler": [], "arka": {}}
        acik, eski, bos = (proje.kaydet(t, a) for _ in range(3))
        k = duvar_studio.Duvar(None)
        self.addCleanup(k._kapat)
        k._liste = {"acik": {"tur": "bizim", "klasor": acik, "ad": "A"}, "eski": {"tur": "bizim", "klasor": eski, "ad": "A"},
                    "bos": {"tur": "bizim", "klasor": bos, "ad": "A"}, "inen": {"tur": "video", "klasor": self.k, "ad": "V"}}

        def sec(duzen):
            m = {f"Monitor{i}": {"file": p.replace("\\", "/") + "/index.html"} for i, p in enumerate((acik, eski))}
            with open(os.path.join(we, "config.json"), "w") as f:
                json.dump({"u": {"general": {"wallpaperconfig": {"layout": duzen, "selectedwallpapers": m}}}}, f)
        with mock.patch.object(proje, "cope_at", atilan.append):
            sec(0)                                                    # her ekranda ayrı: ikisi de masaüstünde
            for kimlik, neden in (("inen", "Yalnızca"), ("acik", "masaüstünde"), ("eski", "masaüstünde")):
                self.assertIn(neden, k.sil(kimlik)["hata"])
            k.ac("bos")
            self.assertIn("düzenleyicide", k.sil("bos")["hata"])
            self.assertEqual(atilan, [])
            k.yeni()
            sec(1)                                                    # uzatılmış: Monitor1 eskiden kalma
            self.assertIn("masaüstünde", k.sil("acik")["hata"])
            self.assertEqual([k.sil("eski"), k.sil("bos")], [None, None])
            self.assertEqual(atilan, [eski, bos])
        with mock.patch.object(proje, "cope_at", side_effect=OSError("Silinemedi")):
            self.assertEqual(k.sil("bos"), {"hata": "Silinemedi"})
        with self.assertRaises(OSError):
            proje.cope_at(os.path.join(self.k, "yok"))

    def test_ekran_takilinca(self):
        """Ekran sayısı değişince o düzene uyan tasarım açılır, geri dönünce önceki; başkasının duvar kağıdına dokunulmaz."""
        we = self._we()
        e = lambda x, y, w, h: {"x": x, "y": y, "w": w, "h": h, "birincil": not (x or y)}
        ana, ust, alt, sag = e(0, 0, 2560, 1440), e(344, -1080, 1920, 1080), e(495, 1440, 1560, 720), e(2560, 0, 1920, 1080)
        self.assertEqual(ekran.anahtar([ana, ust, alt]), "3:alt,üst")
        self.assertEqual(ekran.anahtar([e(0, 0, 1280, 720), ust]), ekran.anahtar([ana, ust]))
        self.assertEqual(ekran.uzaklik([ana, ust, alt], [ana, alt, ust]), 0)
        a = os.path.join(self.k, "a.png")
        Image.new("RGB", (8, 8)).save(a)

        def yap(ad, zaman, *ekranlar):
            p = proje.kaydet({"ad": ad, "ekranlar": ekranlar, "ogeler": [], "arka": {}}, a)
            os.utime(os.path.join(p, "tasarim.js"), (zaman, zaman))
            return p
        iki, eski, yeni, yanda, uc = yap("A", 1, ana, ust), yap("B", 2, ana, ust), yap("C", 3, ana, ust), yap("A", 9, ana, sag), yap("A", 4, ana, ust, alt)
        yan3 = yap("A", 9, ana, ust, sag)
        self.assertEqual([proje.uygun(x, acik, "") for x, acik in (([ana, ust], uc), ([ana, ust], ""), ([ana, sag], uc), ([ana], uc))], [iki, yeni, yanda, ""])
        self.assertEqual([proje.uygun([ana, ust], uc, os.path.basename(p)) for p in (eski, uc)], [eski, iki])      # son kullanılan; ekran sayısı tutmuyorsa sayılmaz

        simdi, acilan, acik, saat = [[ana, ust]], [], [True], [0]

        def sec(klasor, duzen=1):
            saat[0] += 1
            yol = os.path.join(we, "config.json")
            with open(yol, "w") as f:
                json.dump({"u": {"general": {"wallpaperconfig": {"layout": duzen, "selectedwallpapers": {"Monitor0": {"file": klasor + "/index.html"}}}}}}, f)
            os.utime(yol, (saat[0], saat[0]))

        def uygula(klasor):
            acilan.append(klasor)
            sec(klasor)
        s = {"duvar_oto": True, "duvar_duzen": {}}
        k = KopruGorunum()
        k._app, k._acik, k._kaydet, k._duzen_iz, k._duzen_son = types.SimpleNamespace(s=s), lambda ad: "duvar" not in s.get("kapali", ()), lambda: None, None, None

        def tak(*ekranlar):
            """Ekranlar değişti: bir tur beklenir, sonra ne açıldığı döner."""
            simdi[0] = list(ekranlar)
            acilan.clear()
            k._duzen_bak()
            self.assertEqual(acilan, [])
            for _ in range(3):
                k._duzen_bak()
            return acilan[:]
        for yer, ad, deger in ((ekran, "ekranlar", lambda: simdi[0]), (ekran, "iz", lambda: (len(simdi[0]), simdi[0][0]["w"])), (ekran, "ana_sira", lambda: 0),
                               (proje, "uygula", uygula), (proje, "acik_mi", lambda: acik[0]), (sys.modules["studio.kopru_gorunum"], "gunluk", lambda m: None)):
            y = mock.patch.object(yer, ad, deger)
            y.start()
            self.addCleanup(y.stop)
        sec(eski)
        self.assertEqual(tak(ana, ust), [])
        self.assertEqual(tak(e(0, 0, 1280, 720), ust), [])            # oyun çözünürlüğü değiştirdi
        self.assertEqual(tak(ana, ust, alt), [uc])
        self.assertEqual(tak(ana, ust), [eski])                       # en yakını değil, önceki
        sec(yan3)                                                     # iki ekranda üç ekranlıyı elle açtı: ekran sayısı değişmedikçe kalır
        self.assertEqual(tak(ana, ust), [])
        self.assertEqual(tak(ana, ust, alt), [])
        self.assertEqual(tak(ana, ust), [eski])
        self.assertEqual(tak(ana), [])                                # tek ekranlı tasarım yok
        self.assertEqual(tak(ana, ust), [])
        acik[0] = False
        self.assertEqual(tak(ana, ust, alt), [])
        acik[0] = True
        k._duzen_bak()                                                # Wallpaper Engine sonradan açıldı
        self.assertEqual(acilan, [yan3])
        for kapa in ({"duvar_oto": False}, {"kapali": ["duvar"]}):
            onceki = dict(s)
            s.update(kapa)
            self.assertEqual(tak(ana, ust), [])
            s.clear()
            s.update(onceki)
        sec(self.k + "/baskasi")
        self.assertEqual(tak(ana, ust), [])
        sec(eski, 0)                                                  # her ekranda ayrı duvar kağıdı
        self.assertEqual(tak(ana, ust, alt), [])

    def test_baskasinin_klasorune_yazmaz(self):
        a = os.path.join(self.k, "a.png")
        Image.new("RGB", (4, 4)).save(a)
        with self.assertRaises(ValueError):
            proje.kaydet({"ogeler": [], "ekranlar": [], "arka": {}}, a, self.k)
        self.assertEqual(os.listdir(self.k), ["a.png"])

    def test_duzen(self):
        for yazi, beklenen in (('{"u": {"general": {"wallpaperconfig": {"layout": 1}}}}', 1),
                               ('{"u": {"general": {"wallpaperconfig": {"layout": null}}}}', 0), ("{", None)):
            with open(os.path.join(self.k, "config.json"), "w") as f:
                f.write(yazi)
            self.assertEqual(proje.duzen(self.k), beklenen)

    @unittest.skipUnless(EDGE, "Edge yok")
    def test_netlestirme_gercek(self):
        """Gerçek WebGL: dağ kenarı keskinleşir; yıldız silinmez, kenarda hale ve kara nokta olmaz, renk basamağı yayılır."""
        m = edge_calistir(["net.js"], NET_DENE)
        if m == "WebGL2 yok":
            self.skipTest(m)
        s = json.loads(m)
        self.assertGreater(s["kenar"][1], s["kenar"][0] * 1.15, s)
        self.assertGreaterEqual(s["yildiz"][1], s["yildiz"][0] - 3, s)
        self.assertLessEqual(s["hale"], 3, s)
        self.assertGreaterEqual(s["enKoyu"], 17, s)
        self.assertLess(s["basamak"][1], s["basamak"][0] * .6, s)

    @unittest.skipUnless(EDGE, "Edge yok")
    def test_modeller_gercek(self):
        self.assertEqual(edge_calistir(["../gercek-hava.js", "ogeler.js", "hava.js", "net.js", "cizim.js"], MODEL_DENE, "--virtual-time-budget=8000"), "[]")

    @unittest.skipUnless(shutil.which("node"), "Node yok")
    def test_js(self):
        r = subprocess.run(["node", "--test", os.path.join(TEST, "duvar_cizim.test.js"), os.path.join(TEST, "duvar_video.test.js")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-1000:])


if __name__ == "__main__":
    unittest.main()
