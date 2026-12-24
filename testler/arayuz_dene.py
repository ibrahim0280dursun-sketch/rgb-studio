"""Arayüzü pencere açmadan, sahte cihazlarla tarayıcıda dener (geliştirme aracı; test takımında değildir).

    python testler/arayuz_dene.py [port]   ->  http://127.0.0.1:8766/index.html

Ayarlar geçici klasördedir. Kopru gerçektir: sayfaya bakmak içindir, dosya seçen ve bilgisayarı değiştiren düğmelere basma."""
import json, os, sys, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from sahte import kur, pompala

UI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar", "arayuz")
KOPRU = b"""<script>window.pywebview = { api: new Proxy({}, { get: (_, ad) => async (...a) =>
  (await fetch("/api/" + ad, { method: "POST", body: JSON.stringify(a) })).json() }) };
addEventListener("load", () => dispatchEvent(new Event("pywebviewready")));</script></body>"""


class Istek(SimpleHTTPRequestHandler):
    kopru = None

    def log_message(self, *a): pass

    def _yaz(self, govde, tur):
        self.send_response(200)
        self.send_header("Content-Type", tur + "; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return super().do_GET()
        with open(os.path.join(UI, "index.html"), "rb") as f:
            self._yaz(f.read().replace(b"</body>", KOPRU), "text/html")

    def do_POST(self):
        if self.headers.get("Origin") not in (None, *(f"http://{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost"))):
            return self.send_error(403)            # açık başka bir site Kopru'yu çağıramasın
        ad, arg = self.path.removeprefix("/api/"), json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "[]")
        sonuc = None
        try:
            if not ad.startswith("_"):
                sonuc = getattr(self.kopru, ad)(*arg)
        except Exception as e:
            print("HATA", ad, repr(e), flush=True)
        self._yaz(json.dumps(sonuc, ensure_ascii=False, default=str).encode(), "application/json")


class SahteEQ:
    hata, pid, hedef = "", None, None
    def calistir(self, bos, hedef, bant, yukselt=False): self.hedef = hedef
    def hazir(self, hedef): return hedef is not None and hedef == self.hedef
    def durdur(self, sure=0): self.hedef = None
    def unut(self): self.hata = ""


def sahte_ses(r, app):
    """Gerçek ses cihazlarına dokunulmaz: çıkışlar, varsayılan çıkış ve ekolayzırın yardımcısı sahte."""
    import studio.kopru as km, studio.ses_cikis as sc, studio.uygulama as uy
    varsayilan = ["b"]
    def yaz(dev, roller=(1, 0, 2)):
        if 0 in roller: varsayilan[0] = dev
    for m in (km, sc):
        m.list_speakers = lambda: {"a": "Hoparlör", "b": "Kulaklık", "c": "Monitör"}
        m.default_speaker_id, m.set_default_speaker = lambda: varsayilan[0], yaz
    km.EQ = sc.EQ = uy.EQ = SahteEQ()
    o = r.OUTPUTS
    o.refresh, o.get_s, o.on_change, o.kaydet = o.step, lambda: app.s, lambda: None, app._autosave
    o.step()


if __name__ == "__main__":
    r, app, _ = kur("dene")
    app.s["seen_version"] = r.APP_VERSION          # sürüm notu penceresi açılmasın
    sahte_ses(r, app)
    r.FAN.fans = [{"name": f"Fan {i}", "rpm": 900 + i * 130, "pct": 45 + i * 5, "can_control": True, "error": None} for i in range(1, 5)]
    r.FAN.temps = {"CPU": 54.0, "GPU": 47.0}
    Istek.kopru = r.Kopru(app)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), partial(Istek, directory=UI)).serve_forever, daemon=True).start()
    print(f"http://127.0.0.1:{port}/index.html", flush=True)
    while True:
        pompala(app)
        time.sleep(.05)
