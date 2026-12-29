"""Arayüzü pencere açmadan, sahte cihazlarla tarayıcıda dener (geliştirme aracı; test takımında değildir).

    python testler/arayuz_dene.py [port]   ->  http://127.0.0.1:8766/index.html
                                               http://127.0.0.1:8766/telefon   (telefon sayfası; ?sayfa=2: yatay ızgaranın o sayfası; ?kabuk: Android uygulamasındaymış gibi)

Ayarlar geçici klasördedir. Kopru gerçektir: sayfaya bakmak içindir, dosya seçen ve bilgisayarı değiştiren düğmelere basma."""
import json, os, shutil, sys, tempfile, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from sahte import kur, pompala

UI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar", "arayuz")
KOPRU = b"""<script>{ const kopru = on => new Proxy({}, { get: (_, ad) => ad === "duvar" ? kopru("duvar/") : async (...a) =>
  (await fetch("/api/" + on + ad, { method: "POST", body: JSON.stringify(a) })).json() }); window.pywebview = { api: kopru("") }; }
addEventListener("load", () => dispatchEvent(new Event("pywebviewready")));</script></body>"""


# telefon sayfası: eşleşmiş sayılır, bilgisayarda da dokunmatik görünür
TELEFON = b"""<script>localStorage.setItem("anahtar", "dene");
{ const eski = matchMedia.bind(window); window.matchMedia = (s) => s === "(pointer: coarse)" ? { matches: true, addEventListener() {} } : eski(s); }
if (location.search.includes("kabuk")) window.Kabuk = new Proxy({}, { get: (_, k) => k === "ios" ? undefined : k === "surum" ? () => 99 : (a) => k === "oku" && a === "anahtar" ? "dene" : "" });</script>
<script src="/gorunum.js">"""


class Istek(SimpleHTTPRequestHandler):
    kopru = eklenti = None

    def log_message(self, *a): pass

    def _yaz(self, govde, tur):
        self.send_response(200)
        self.send_header("Content-Type", tur + "; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):
        yol = self.path.split("?")[0]
        if yol == "/telefon":
            with open(os.path.join(UI, "telefon", "index.html"), "rb") as f:
                return self._yaz(f.read().replace(b'<script src="/gorunum.js">', TELEFON), "text/html")
        if os.path.isfile(os.path.join(UI, "telefon", yol[1:])) and yol != "/index.html":      # sayfa dosyalarını kökten ister
            self.path = "/telefon" + yol
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return super().do_GET()
        with open(os.path.join(UI, "index.html"), "rb") as f:
            self._yaz(f.read().replace(b"</body>", KOPRU), "text/html")

    def do_POST(self):
        if self.headers.get("Origin") not in (None, *(f"http://{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost"))):
            return self.send_error(403)            # açık başka bir site Kopru'yu çağıramasın
        if self.path.startswith("/eklenti/"):      # /eklenti/takili: kartın o hâline bakmak için
            self.eklenti["v"] = self.path.rsplit("/", 1)[-1]
            return self._yaz(b"null", "application/json")
        ad, arg = self.path.removeprefix("/api/"), json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "[]")
        sonuc = None
        try:
            if ad in ("duvar/fontlar", "duvar/ekranlar", "duvar/kutuphane"):       # yalnızca okuyanlar: kaydet gerçek Wallpaper Engine klasörüne yazar
                sonuc = getattr(self.kopru.duvar, ad[6:])(*arg)
            elif not ad.startswith(("_", "duvar/")):
                sonuc = getattr(self.kopru, ad)(*arg)
        except Exception as e:
            print("HATA", ad, repr(e), flush=True)
        self._yaz(json.dumps(sonuc, ensure_ascii=False, default=str).encode(), "application/json")


def sahte_ses(r, app):
    """Gerçek ses cihazlarına dokunulmaz: çıkışlar, girişler, varsayılanlar ve eklenti sahte."""
    import studio.kopru_ses as km, studio.ses_cikis as sc
    from studio import ses_eklenti as se
    varsayilan, mikrofon, hal = ["b"], ["m2"], {"v": "yok"}
    for m in (km, sc):
        m.list_speakers = lambda: {"a": "Hoparlör", "b": "Kulaklık", "c": "Monitör"}
        m.default_speaker_id, m.set_default_speaker = lambda: varsayilan[0], lambda dev: varsayilan.__setitem__(0, dev)
        m.list_mics = lambda: {"m1": "Mikrofon (Kulaklık)", "m2": "Mikrofon (Webcam)"}
        m.default_mic_id, m.set_default_mic = lambda: mikrofon[0], lambda dev: mikrofon.__setitem__(0, dev)
    sc.sanal = km.sanal = lambda dev: dev == "c"
    sc.mic_of = lambda cikis, mics: "m1" if cikis == "b" else None
    def calistir(adim, cikislar=()):
        time.sleep(2); hal["v"] = {"kur": "bekliyor", "onar": "yok"}[adim]; return ""
    se.calistir, se.kurulu, se.durum = calistir, lambda: hal["v"] != "yok", lambda dev: hal["v"]
    se.isliyor, se.engel = lambda: True, lambda: ""
    Istek.eklenti = hal
    o = r.OUTPUTS
    sc.list_speakers = km.list_speakers = lambda: {"a": "Hoparlör", "b": "Kulaklıklar (Arctis Nova 4)", "c": "Monitör"}
    o.heads, o.pil = {"Arctis Nova 4": True, "Arctis Nova 3P": False}, {"Arctis Nova 4": (75, False, time.monotonic() + 1e6)}
    o.refresh, o.get_s, o.on_change = o.step, lambda: app.s, lambda: None
    o.step()


def sahte_wled(app):
    """Gerçek ağ ve OpenRGB'nin ayarı kullanılmaz: ağda iki sahte WLED var, ekleme geçici dosyaya yazar."""
    from studio import wled as w
    agda = [{"ip": "192.168.1.50", "ad": "Masa şeridi", "led": 120}, {"ip": "192.168.1.51", "ad": "Uzun adlı bir raf şeridi (salon)", "led": 300}]
    w.AYAR = os.path.join(tempfile.mkdtemp(), "OpenRGB.json")
    w.bul, w.bilgi = lambda: time.sleep(1) or agda, lambda ip: next((x for x in agda if x["ip"] == ip), None)
    app._restart_openrgb = lambda wait=False, arada=None: time.sleep(1) or arada()


def sahte_monitor():
    """Gerçek monitörlerin parlaklığına dokunulmaz; üçüncüsü DDC/CI desteklemiyor."""
    from contextlib import contextmanager
    from studio import monitor as m
    deger = {"A": 80, "B": 45}

    @contextmanager
    def monitorler():
        yield [("A", (0, 0, 2560, 1440), "A"), ("B", (344, -1080, 2264, 0), "B"), ("C", (2560, 0, 3840, 720), "C")]

    def yaz(h, v):
        time.sleep(.06); deger[h] = v
        return True
    m._monitorler, m._oku, m._yaz = monitorler, lambda h: (0, deger[h], 100) if h in deger else None, yaz


def sahte_telefon(kopru):
    """Telefondan gelen işler bilgisayarda hiçbir şey yapmaz; ızgarada her tuş boyundan bir sayfa durur."""
    s, bos = kopru._app.s, [None]
    s["phone_mouse"] = s["phone_power"] = s["phone_files"] = True
    kopru._aktarim.ver(__file__)            # telefona verilmiş dosya; panoya dokunulmaz
    kopru.tel_pano_al, kopru.tel_pano_yolla = lambda: "Bilgisayarın panosu", lambda yazi: True
    for ad in ("bilgisayar", "girdi", "tel_kisayol", "tel_makro", "medya", "ekranda_ac", "ekranda_kapat", "ses_ayar", "oyuna_don"):
        setattr(kopru, ad, lambda *a: time.sleep(.6) or True)      # gecikme: bekleyen tuş görünsün
    anahtar = {"bluetooth": True, "rahatsiz": False, "ucak": False, "wifi": True}
    kopru.tel_anahtarlar, kopru.tel_anahtar = lambda: anahtar, lambda ad, acik: anahtar.update({ad: acik}) or anahtar
    kopru.uygulama_simge = lambda ac: ""
    kopru.tel_programlar = lambda: ["chrome.exe", "discord.exe", "fc27.exe", "spotify.exe"]
    onde = [""]                            # denerken: POST /api/dene_ondeki ["fc27.exe"]
    kopru.dene_ondeki, kopru._ondeki = lambda ad: onde.__setitem__(0, ad), lambda: onde[0]
    sesler = {"cihazlar": [{"id": "b", "ad": "Kulaklık (Arctis Nova 4 Wireless)", "secili": True, "birlikte": True, "eklenir": True, "pil": "%75"}, {"id": "h", "ad": "Hoparlör (Realtek)", "secili": False, "birlikte": False, "eklenir": True}, {"id": "v", "ad": "Voicemeeter (sanal)", "secili": False, "birlikte": False, "eklenir": False}], "eq": None,
              "piller": [{"ad": "Arctis Nova 4", "yuzde": 25, "sarj": False, "yazi": "%25"}, {"ad": "Arctis Nova 3P", "yuzde": None, "sarj": False, "yazi": "Kapalı"}],
              "girisler": [{"id": "m1", "ad": "Mikrofon (Arctis Nova 4 Wireless)", "secili": True}, {"id": "m2", "ad": "Mikrofon (Webcam)", "secili": False}], "ana": {"duzey": 42, "sessiz": False},
              "uygulamalar": [{"k": "discord.exe", "ad": "Discord", "duzey": 80, "sessiz": False}]}
    sec = lambda liste: lambda dev: [c.update(secili=c["id"] == dev) for c in sesler[liste]] and sesler
    kopru.ses_durum, kopru.ses_cihaz, kopru.ses_giris = lambda: sesler, sec("cihazlar"), sec("girisler")
    kopru.tel_birlikte = lambda dev, ac: [c.update(birlikte=ac) for c in sesler["cihazlar"] if c["id"] == dev] and sesler
    parca = {"ad": "Uzun adlı bir şarkı (Canlı Kayıt)", "sanatci": "Bir Sanatçı ve Arkadaşları", "caliyor": True, "kapak": "", "kapak_no": "", "kaynak": "", "renk": "", "sure": 200, "konum": 62}
    kopru.calan = lambda elde="": parca if parca["ad"] else None      # adı boş: çalan yok
    kopru.dene_calan = parca.update        # denerken: POST /api/dene_calan [{"kaynak": "spotify", "renk": "#246f80"}]
    kopru.sozler = lambda *a: [[i * 4, f"Söylenen {i}. satır biraz uzunca"] for i in range(50)]

    kopru.hava = lambda enlem, boylam: {"temperature_2m": -7.4, "weather_code": 51, "is_day": 1}

    def tus(is_, d="", ad="", simge="", **ek):
        return {"is": is_, "d": d, "ad": ad, "simge": simge, "renk": "", **ek}
    w = lambda d, en, boy, **ek: tus("widget", d, {"muzik": "Müzik", "isi": "Sıcaklık", "fanlar": "Fanlar", "ses": "Ses", "yuk": "Sistem yükü", "saat": "Saat", "hava": "Hava durumu", "cikislar": "Ses çıkışı", "girisler": "Ses girişi", "birlikte": "Aynı anda çalanlar", "pil": "Kulaklık pili"}[d], en=en, boy=boy, **ek)
    kay, guc, uzun = tus("kaydirici", "ses", "Bilgisayar sesi", "🔊"), tus("guc", ad="Işıklar", simge="💡"), tus("tus", "sc:1D+sc:32", "Mikrofonu aç / kapat uzun ad", "🎤", renk="#22c55e")
    s["deste"] = kopru._deste_temiz({"boylar": ["3x3", "4x2", "5x3", "6x3", "6x4", "6x4"], "tuslar":
        [w("muzik", 2, 2), None, kay, None, None, None, guc, uzun, tus("sessiz", ad="Sessiz", simge="🔇")]
        + [w("isi", 1, 1), w("fanlar", 1, 1), w("ses", 2, 1), None, guc, uzun, kay | {"d": "parlaklik"}, guc]
        + [w("muzik", 3, 2, soz=True), None, None, w("isi", 2, 2), None] + bos * 5 + [w("ses", 2, 1), None, w("fanlar", 2, 1), None, uzun]
        + [w("isi", 2, 1), None, w("fanlar", 2, 1), None, kay | {"d": "ekran", "ad": "Ekran parlaklığı", "simge": "🔆"}, guc, w("muzik", 2, 1), None, w("ses", 2, 1), None, None, guc] + [uzun] * 6
        + [w("muzik", 2, 1), None, w("ses", 2, 1), None, kay, guc, w("isi", 1, 1), w("fanlar", 1, 1), guc, uzun, None, guc] + [uzun] * 6 + [guc] * 6
        + [w("cikislar", 2, 2), None, w("isi", 2, 2, goster=["GPU", "CPU", "Anakart"]), None, w("saat", 1, 1), w("yuk", 1, 1)] + bos * 4 + [w("hava", 1, 1, sehir="İstanbul"), None] + [w("birlikte", 2, 1), None, w("yuk", 2, 1), None, w("girisler", 1, 2), w("hava", 1, 2, sehir="Afyonkarahisar"), w("pil", 2, 1), None, w("pil", 1, 1)]})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    tempfile.tempdir = os.path.join(tempfile.gettempdir(), f"rgb_arayuz_dene_{port}")      # araç zorla kapatılır, silemez: aynı klasör açılışta boşaltılır
    shutil.rmtree(tempfile.tempdir, ignore_errors=True); os.makedirs(tempfile.tempdir)
    r, app, _ = kur("dene")
    app.s["seen_version"] = r.APP_VERSION          # sürüm notu penceresi açılmasın
    sahte_ses(r, app)
    sahte_monitor()
    sahte_wled(app)
    app.s["bildirim"] = app.s["isi_uyari"] = app.s["oyun"] = app.s["bildirim_isik"]["acik"] = True
    app.s["bildirim_isik"]["uygulamalar"] = [{"k": x, "ad": x, "acik": x == "Discord", "renk": c, "cihazlar": None} for x, c in (("Discord", "#5865f2"), ("WhatsApp", "#25d366"))]
    r.FAN.fans = [{"name": f"Fan {i}", "rpm": 900 + i * 130, "pct": 45 + i * 5, "can_control": True, "error": None} for i in range(1, 5)]
    r.FAN.loads = {"CPU": 37.2, "Ekran kartı": 100.0}
    r.FAN.temps, r.FAN.okundu = {"CPU": 54.0, "GPU": 47.0}, float("inf")
    Istek.kopru = r.Kopru(app)
    Istek.kopru.dene_isi = r.FAN.temps.update      # denerken: POST /api/dene_isi [{"CPU": 90}]
    sahte_telefon(Istek.kopru)
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), partial(Istek, directory=UI)).serve_forever, daemon=True).start()
    print(f"http://127.0.0.1:{port}/index.html", flush=True)
    while True:
        pompala(app)
        time.sleep(.05)
